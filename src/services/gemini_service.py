"""Gemini AI 服務模組。

使用 google-genai SDK 進行 PDF 分析，支援 Gemini 3 Flash。
針對簡易水土保持申報書等台灣政府文件進行結構化資料擷取。

優勢：原生 PDF 上傳，不需轉換為圖片。
"""

import logging
from pathlib import Path
from typing import Any

from google import genai
from google.genai import types

from src.core.config import settings
from src.services.ai_base import AIServiceBase, AIServiceError
from src.services.document_types import SIMPLE_SOIL_WATER_FIELDS

logger = logging.getLogger(__name__)

# 保留舊的 DEFAULT_FIELDS 以向後相容
DEFAULT_FIELDS = SIMPLE_SOIL_WATER_FIELDS


class GeminiServiceError(AIServiceError):
    """Gemini 服務專用例外。"""

    pass


class GeminiService(AIServiceBase):
    """使用 Google Gemini API 解析 PDF 的服務。

    Gemini 支援原生 PDF 上傳，不需要額外的圖片轉換步驟。
    """

    provider_name = "gemini"

    def __init__(self, api_key: str | None = None, model: str | None = None):
        """初始化 Gemini 服務。

        Args:
            api_key: Gemini API key，預設使用 settings.gemini_api_key。
            model: Gemini 模型名稱，預設使用 settings.gemini_model。
        """
        self.api_key = api_key or settings.gemini_api_key
        self.model = model or settings.gemini_model

        if not self.api_key:
            raise GeminiServiceError("GEMINI_API_KEY 未設定")

        self.client = genai.Client(api_key=self.api_key)

    async def parse_pdf(
        self,
        pdf_path: str | Path,
        fields: list[dict[str, str]] | None = None,
        document_type: str = "simple_soil_water",
    ) -> dict[str, Any]:
        """使用 Gemini 解析 PDF 並擷取結構化資料。

        Args:
            pdf_path: PDF 檔案路徑。
            fields: 欄位定義列表，預設使用文件類型欄位。
            document_type: 文件類型識別碼。

        Returns:
            包含擷取欄位值與信心度的字典。

        Raises:
            GeminiServiceError: 解析失敗時。
            FileNotFoundError: PDF 檔案不存在時。
        """
        pdf_path = Path(pdf_path)

        if not pdf_path.exists():
            raise FileNotFoundError(f"PDF 檔案不存在: {pdf_path}")

        logger.info(
            f"[Gemini] 開始解析 PDF: {pdf_path} "
            f"(document_type={document_type})"
        )

        try:
            # 原生 PDF 上傳至 Gemini
            uploaded_file = self.client.files.upload(file=pdf_path)
            logger.debug(f"[Gemini] 已上傳檔案: {uploaded_file.name}")

            # 建構提示詞
            prompt = self._build_prompt(fields, document_type)

            # 使用非同步 API 生成內容
            # Gemini 3 注意事項：
            # - 溫度使用預設值 1.0（低溫度可能導致迴圈問題）
            # - 使用 thinking_level="low" 降低延遲（結構化擷取不需要深度推理）
            response = await self.client.aio.models.generate_content(
                model=self.model,
                contents=[prompt, uploaded_file],
                config=types.GenerateContentConfig(
                    max_output_tokens=8192,
                    thinking_config=types.ThinkingConfig(
                        thinking_level="low",
                    ),
                ),
            )

            # 解析回應
            result_text = response.text.strip()
            logger.debug(f"[Gemini] 回應: {result_text[:200]}...")

            result = self._parse_json_response(result_text, "Gemini")
            logger.info(f"[Gemini] 解析完成，共 {len(result)} 個欄位")
            return result

        except (FileNotFoundError, ValueError):
            raise
        except Exception as e:
            logger.error(f"[Gemini] 解析失敗: {e}")
            raise GeminiServiceError(f"Gemini 解析 PDF 失敗: {e}") from e
