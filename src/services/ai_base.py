"""AI 服務抽象基底類別。

定義所有 AI provider 共用的介面與邏輯，包含：
- 提示詞建構（共用）
- JSON 回應清理（共用）
- 回應轉欄位記錄（共用）
- parse_pdf() 抽象方法（各 provider 自行實作）
"""

import json
import logging
from abc import ABC, abstractmethod
from pathlib import Path
from typing import Any

from src.services.document_types import (
    get_fields_for_type,
    get_field_meta_json,
)

logger = logging.getLogger(__name__)


class AIServiceError(Exception):
    """AI 服務的基礎例外。"""

    pass


def build_field_records(
    response: dict[str, Any],
    fields: list[dict[str, str]] | None = None,
    document_type: str = "simple_soil_water",
) -> list[dict[str, Any]]:
    """將回應字典轉換為欄位記錄列表（AI 解析路與智慧配置路共用）。

    把平面回應字典轉成適合存入 ParsedData 的記錄列表，含 label/group/order/meta。

    Args:
        response: 包含欄位值與信心度的平面字典。
        fields: 欄位定義列表，預設使用文件類型欄位。
        document_type: 文件類型識別碼。

    Returns:
        欄位記錄列表，包含 field_name、field_type、field_value、field_label、
        field_group、field_order、field_meta、confidence。
    """
    fields = fields or get_fields_for_type(document_type)

    records = []
    for field in fields:
        field_name = field["name"]
        field_type = field["type"]
        value = response.get(field_name)
        confidence = response.get(f"{field_name}_confidence", "medium")

        if value is not None:
            if field_type == "table" and isinstance(value, list):
                value = json.dumps(value, ensure_ascii=False)
            elif field_type == "boolean":
                value = str(value).lower()
            elif not isinstance(value, str):
                value = str(value)

        records.append({
            "field_name": field_name,
            "field_type": field_type,
            "field_value": value,
            "field_label": field.get("label"),
            "field_group": field.get("group"),
            "field_order": field.get("order"),
            "field_meta": get_field_meta_json(field),
            "confidence": confidence,
        })

    return records


class AIServiceBase(ABC):
    """所有 AI 解析服務的抽象基底類別。

    子類別只需實作 parse_pdf() 方法。
    共用的提示詞建構、回應清理、欄位轉換邏輯皆在此類別中。
    """

    provider_name: str = "base"

    @abstractmethod
    async def parse_pdf(
        self,
        pdf_path: str | Path,
        fields: list[dict[str, str]] | None = None,
        document_type: str = "simple_soil_water",
    ) -> dict[str, Any]:
        """解析 PDF 並回傳擷取的欄位字典。

        Args:
            pdf_path: PDF 檔案路徑。
            fields: 欄位定義列表，預設使用文件類型欄位。
            document_type: 文件類型識別碼。

        Returns:
            包含擷取欄位值與信心度的字典。

        Raises:
            AIServiceError: 解析失敗時。
            FileNotFoundError: PDF 檔案不存在時。
        """
        ...

    # =========================================================================
    # 提示詞建構（共用邏輯）
    # =========================================================================

    def _build_prompt(
        self,
        fields: list[dict[str, str]] | None = None,
        document_type: str = "simple_soil_water",
    ) -> str:
        """根據文件類型建構提示詞。

        Args:
            fields: 欄位定義列表。
            document_type: 文件類型識別碼。

        Returns:
            提示詞字串。
        """
        fields = fields or get_fields_for_type(document_type)

        if document_type == "simple_soil_water":
            return self._build_soil_water_prompt(fields)

        return self._build_generic_prompt(fields)

    def _build_soil_water_prompt(self, fields: list[dict[str, Any]]) -> str:
        """建構簡易水土保持申報書專用的提示詞。"""

        field_descriptions = []
        for f in fields:
            type_hint = ""
            if f["type"] == "boolean":
                type_hint = "（回傳 true 或 false）"
            elif f["type"] == "table":
                type_hint = "（回傳 JSON 陣列）"
            field_descriptions.append(
                f"- {f['name']} ({f['type']}): {f['label']} - {f['description']}{type_hint}"
            )

        field_desc_text = "\n".join(field_descriptions)

        prompt = f"""你是一個專業的文件辨識系統，專門處理台灣的「簡易水土保持申報書」。

請仔細分析此 PDF 文件，擷取以下欄位資訊，並以有效的 JSON 格式回傳結果。

注意：此文件可能包含封面頁和工程圖面，請只從「簡易水土保持申報書」主表（通常為正反兩面）中擷取資料。

需要擷取的欄位：
{field_desc_text}

重要指示：
1. 僅回傳有效的 JSON，不要加上 markdown code blocks 或其他文字
2. 無法從文件中判斷的欄位請使用 null
3. 日期欄位請保持文件中的民國年格式（如「113年4月8日」）
4. 布林值（boolean）欄位：表單上勾選「是」或打勾的項目回傳 true，勾選「否」或未勾選的回傳 false
5. 表格（table）欄位：回傳 JSON 陣列，每個元素為一個物件。只擷取有實際填寫資料的列
6. 開發種類（dev_type_* 欄位）：表單上有打勾（■ 或 ✓）的回傳 true，空白方框（□）回傳 false
7. 開發規模明細（scale_details）：只擷取有填入數值的項目，跳過空白的
8. 每個欄位額外提供信心度，加上 "_confidence" 後綴，值為 "very_high"、"high"、"medium"、"low" 或 "very_low"
   - very_high：非常確定（90% 以上），文字清晰且明確
   - high：相當確定（80~89%），文字清楚可辨識
   - medium：中等信心（60~79%），部分模糊但可推測
   - low：較不確定（40~59%），需人工確認
   - very_low：非常不確定（40% 以下），幾乎為猜測

範例輸出格式：
{{
    "report_date": "113年4月8日",
    "report_date_confidence": "very_high",
    "receiving_agency": "○○縣政府",
    "receiving_agency_confidence": "high",
    "obligor_name": "王小明",
    "obligor_name_confidence": "very_high",
    "dev_type_building": true,
    "dev_type_building_confidence": "high",
    "dev_type_farm_road": false,
    "dev_type_farm_road_confidence": "high",
    "land_parcels": [
        {{"section": "○○段", "lot_number": "9-1", "area": "", "ownership": "私有"}},
        {{"section": "○○段", "lot_number": "9-2", "area": "", "ownership": "私有"}}
    ],
    "land_parcels_confidence": "medium",
    "facilities": [
        {{"item_no": "1", "facility_name": "草溝", "location": "W1~W5", "design_quantity": "101.1m", "design_dimensions": "WxH=0.75~0.85mx0.25~0.35m", "remarks": ""}},
        {{"item_no": "2", "facility_name": "HDPE管", "location": "P1", "design_quantity": "10.8m", "design_dimensions": "D=0.14m(5\\")", "remarks": "固定於地面上"}}
    ],
    "facilities_confidence": "very_high",
    "scale_details": [
        {{"item": "開發建築用地-建築面積", "value": "1590", "unit": "平方公尺"}},
        {{"item": "設置公園等-開挖整地面積", "value": "718.15", "unit": "平方公尺"}}
    ],
    "scale_details_confidence": "low"
}}
"""
        return prompt

    def _build_generic_prompt(self, fields: list[dict[str, str]]) -> str:
        """建構通用文件的提示詞（向後相容）。"""
        field_descriptions = "\n".join(
            f"- {f['name']} ({f['type']}): {f.get('description', f.get('label', ''))}"
            for f in fields
        )

        prompt = f"""Analyze this PDF document and extract the following information.
Return the result as a valid JSON object with the exact field names specified.

Fields to extract:
{field_descriptions}

Important instructions:
1. Return ONLY valid JSON, no markdown code blocks or additional text
2. Use null for any field that cannot be determined from the document
3. For date fields, use YYYY-MM-DD format
4. For number fields, return integers only
5. For the confidence of each field, add a "_confidence" suffix field with value "very_high", "high", "medium", "low", or "very_low"

Example output format:
{{
    "report_title": "Annual Financial Report 2025",
    "report_title_confidence": "very_high",
    "report_date": "2025-01-15",
    "report_date_confidence": "medium"
}}
"""
        return prompt

    # =========================================================================
    # JSON 回應清理（共用邏輯）
    # =========================================================================

    @staticmethod
    def _clean_json_response(text: str) -> str:
        """清理 AI 回應中的 markdown code blocks，提取純 JSON 字串。

        Args:
            text: AI 回應的原始文字。

        Returns:
            清理後的 JSON 字串。
        """
        text = text.strip()
        if text.startswith("```"):
            lines = text.split("\n")
            # 移除第一行（```json）和最後一行（```）
            if len(lines) >= 3:
                text = "\n".join(lines[1:-1])
        return text

    @staticmethod
    def _parse_json_response(text: str, provider_name: str = "AI") -> dict[str, Any]:
        """清理並解析 AI 回應為 JSON 字典。

        Args:
            text: AI 回應的原始文字。
            provider_name: Provider 名稱，用於錯誤訊息。

        Returns:
            解析後的字典。

        Raises:
            ValueError: JSON 解析失敗時。
        """
        cleaned = AIServiceBase._clean_json_response(text)
        try:
            return json.loads(cleaned)
        except json.JSONDecodeError as e:
            logger.error(f"無效的 JSON 回應 ({provider_name}): {cleaned[:500]}")
            raise ValueError(f"{provider_name} 回傳無效的 JSON: {e}")

    # =========================================================================
    # 回應轉欄位記錄（共用邏輯）
    # =========================================================================

    def parse_response_to_fields(
        self,
        response: dict[str, Any],
        fields: list[dict[str, str]] | None = None,
        document_type: str = "simple_soil_water",
    ) -> list[dict[str, Any]]:
        """將 AI 回應字典轉換為欄位記錄列表（委派模組級 build_field_records）。

        Args:
            response: parse_pdf() 回傳的字典。
            fields: 欄位定義列表。
            document_type: 文件類型識別碼。

        Returns:
            欄位記錄列表，包含 name、type、value、label、group、order、meta、confidence。
        """
        return build_field_records(response, fields, document_type)
