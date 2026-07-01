"""AI 基底類別測試。

測試 AIServiceBase 的共用邏輯：JSON 清理、提示詞建構、回應轉換。
"""

import json
import pytest

from src.services.ai_base import AIServiceBase


class ConcreteAIService(AIServiceBase):
    """用於測試的具體實作。"""

    provider_name = "test"

    async def parse_pdf(self, pdf_path, fields=None, document_type="simple_soil_water"):
        return {}


class TestCleanJsonResponse:
    """JSON 回應清理測試。"""

    def test_clean_plain_json(self):
        """純 JSON 應原樣回傳。"""
        text = '{"key": "value"}'
        result = AIServiceBase._clean_json_response(text)
        assert result == '{"key": "value"}'

    def test_clean_json_with_markdown_code_block(self):
        """應移除 markdown code blocks。"""
        text = '```json\n{"key": "value"}\n```'
        result = AIServiceBase._clean_json_response(text)
        assert result == '{"key": "value"}'

    def test_clean_json_with_whitespace(self):
        """應清除前後空白。"""
        text = '  \n{"key": "value"}\n  '
        result = AIServiceBase._clean_json_response(text)
        assert result == '{"key": "value"}'

    def test_clean_json_with_triple_backticks_only(self):
        """只有 ``` 標記也應處理。"""
        text = '```\n{"key": "value"}\n```'
        result = AIServiceBase._clean_json_response(text)
        assert result == '{"key": "value"}'


class TestParseJsonResponse:
    """JSON 回應解析測試。"""

    def test_parse_valid_json(self):
        """有效的 JSON 應成功解析。"""
        text = '{"report_date": "113年4月8日"}'
        result = AIServiceBase._parse_json_response(text)
        assert result["report_date"] == "113年4月8日"

    def test_parse_json_with_markdown(self):
        """含 markdown 的 JSON 應成功解析。"""
        text = '```json\n{"key": "value"}\n```'
        result = AIServiceBase._parse_json_response(text, "TestProvider")
        assert result["key"] == "value"

    def test_parse_invalid_json_raises(self):
        """無效的 JSON 應拋出 ValueError。"""
        with pytest.raises(ValueError, match="無效的 JSON"):
            AIServiceBase._parse_json_response("not json", "TestProvider")


class TestBuildPrompt:
    """提示詞建構測試。"""

    def test_build_soil_water_prompt(self):
        """簡易水保申報書應使用專用提示詞。"""
        service = ConcreteAIService()
        prompt = service._build_prompt(document_type="simple_soil_water")

        assert "簡易水土保持申報書" in prompt
        assert "report_date" in prompt
        assert "JSON" in prompt

    def test_build_generic_prompt_for_unknown_type(self):
        """未知文件類型應使用通用提示詞。"""
        fields = [
            {"name": "title", "type": "text", "description": "Document title"},
        ]
        service = ConcreteAIService()
        prompt = service._build_prompt(fields=fields, document_type="unknown")

        assert "Analyze this PDF" in prompt
        assert "title" in prompt


class TestParseResponseToFields:
    """回應轉欄位記錄測試。"""

    def test_text_field_conversion(self):
        """文字欄位應正確轉換。"""
        response = {
            "report_date": "113年4月8日",
            "report_date_confidence": "high",
        }
        service = ConcreteAIService()
        records = service.parse_response_to_fields(response)

        date_record = next(r for r in records if r["field_name"] == "report_date")
        assert date_record["field_value"] == "113年4月8日"
        assert date_record["confidence"] == "high"
        assert date_record["field_label"] == "申報日期"
        assert date_record["field_group"] == "basic_info"
        assert date_record["field_order"] == 1

    def test_boolean_field_conversion(self):
        """布林欄位應轉為 "true" / "false" 字串。"""
        response = {
            "dev_type_building": True,
            "dev_type_building_confidence": "high",
            "dev_type_farm_road": False,
            "dev_type_farm_road_confidence": "medium",
        }
        service = ConcreteAIService()
        records = service.parse_response_to_fields(response)

        building = next(r for r in records if r["field_name"] == "dev_type_building")
        assert building["field_value"] == "true"

        farm_road = next(r for r in records if r["field_name"] == "dev_type_farm_road")
        assert farm_road["field_value"] == "false"

    def test_table_field_conversion(self):
        """表格欄位應轉為 JSON 字串。"""
        response = {
            "land_parcels": [
                {"section": "○○段", "lot_number": "9-1"},
            ],
            "land_parcels_confidence": "medium",
        }
        service = ConcreteAIService()
        records = service.parse_response_to_fields(response)

        parcels = next(r for r in records if r["field_name"] == "land_parcels")
        assert parcels["field_type"] == "table"

        # 值應為 JSON 字串
        parsed = json.loads(parcels["field_value"])
        assert len(parsed) == 1
        assert parsed[0]["section"] == "○○段"

        # 應有 field_meta（columns 定義）
        assert parcels["field_meta"] is not None
        meta = json.loads(parcels["field_meta"])
        assert "columns" in meta

    def test_null_field_value(self):
        """null 值欄位應保持為 None。"""
        response = {"report_date": None}
        service = ConcreteAIService()
        records = service.parse_response_to_fields(response)

        date_record = next(r for r in records if r["field_name"] == "report_date")
        assert date_record["field_value"] is None

    def test_missing_field_defaults_to_none(self):
        """缺少的欄位應為 None。"""
        response = {}  # 空回應
        service = ConcreteAIService()
        records = service.parse_response_to_fields(response)

        # 所有欄位值應為 None
        for record in records:
            assert record["field_value"] is None

    def test_default_confidence_is_medium(self):
        """未提供信心度時預設為 medium。"""
        response = {"report_date": "113年4月8日"}
        service = ConcreteAIService()
        records = service.parse_response_to_fields(response)

        date_record = next(r for r in records if r["field_name"] == "report_date")
        assert date_record["confidence"] == "medium"

    def test_all_34_fields_returned(self):
        """簡易水保申報書應回傳 34 個欄位記錄（114 年版開發種類 13 款）。"""
        response = {}
        service = ConcreteAIService()
        records = service.parse_response_to_fields(response)
        assert len(records) == 34


def test_build_field_records_is_module_level():
    """build_field_records 可直接 import 呼叫（不需 AI 類別），回 34 筆同形狀記錄。"""
    from src.services.ai_base import build_field_records

    records = build_field_records(
        {"report_date": "113年4月8日", "report_date_confidence": "high",
         "dev_type_slope_work": True},
        document_type="simple_soil_water",
    )
    assert len(records) == 34
    date_rec = next(r for r in records if r["field_name"] == "report_date")
    assert date_rec["field_value"] == "113年4月8日"
    assert date_rec["confidence"] == "high"
    slope = next(r for r in records if r["field_name"] == "dev_type_slope_work")
    assert slope["field_value"] == "true"
