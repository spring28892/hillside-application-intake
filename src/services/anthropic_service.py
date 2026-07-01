"""Anthropic AI 服務模組。

使用 Anthropic SDK 進行 PDF 分析，支援 Claude Haiku 等模型。
Anthropic 支援直接傳送 base64 PDF，不需要轉換為圖片。

優勢：速度快、成本低、PDF 直傳。
"""

import logging
from pathlib import Path
from typing import Any

from anthropic import AsyncAnthropic

from src.core.config import settings
from src.services.ai_base import AIServiceBase, AIServiceError
from src.services.pdf_converter import PdfConverter

logger = logging.getLogger(__name__)


class AnthropicServiceError(AIServiceError):
    """Anthropic 服務專用例外。"""

    pass


class AnthropicService(AIServiceBase):
    """使用 Anthropic API 解析 PDF 的服務。

    Anthropic 支援直接傳送 base64 編碼的 PDF 文件，
    不需要額外的圖片轉換步驟。
    """

    provider_name = "anthropic"

    def __init__(self, api_key: str | None = None, model: str | None = None):
        """初始化 Anthropic 服務。

        Args:
            api_key: Anthropic API key，預設使用 settings.anthropic_api_key。
            model: 模型名稱，預設使用 settings.anthropic_model。
        """
        self.api_key = api_key or settings.anthropic_api_key
        self.model = model or settings.anthropic_model

        if not self.api_key:
            raise AnthropicServiceError("ANTHROPIC_API_KEY 未設定")

        self.client = AsyncAnthropic(api_key=self.api_key)
        self.converter = PdfConverter()

    async def parse_pdf(
        self,
        pdf_path: str | Path,
        fields: list[dict[str, str]] | None = None,
        document_type: str = "simple_soil_water",
    ) -> dict[str, Any]:
        """使用 Anthropic 解析 PDF 並擷取結構化資料。

        流程：PDF → base64 → Anthropic Messages API → JSON

        Args:
            pdf_path: PDF 檔案路徑。
            fields: 欄位定義列表，預設使用文件類型欄位。
            document_type: 文件類型識別碼。

        Returns:
            包含擷取欄位值與信心度的字典。

        Raises:
            AnthropicServiceError: 解析失敗時。
            FileNotFoundError: PDF 檔案不存在時。
        """
        pdf_path = Path(pdf_path)

        if not pdf_path.exists():
            raise FileNotFoundError(f"PDF 檔案不存在: {pdf_path}")

        logger.info(
            f"[Anthropic] 開始解析 PDF: {pdf_path} "
            f"(document_type={document_type})"
        )

        try:
            # PDF → base64（Anthropic 支援直接傳 PDF）
            pdf_b64 = self.converter.to_base64_pdf(pdf_path)
            logger.info(f"[Anthropic] PDF 已轉換為 base64")

            # 建構提示詞
            prompt = self._build_prompt(fields, document_type)

            # 呼叫 Anthropic Messages API
            response = await self.client.messages.create(
                model=self.model,
                max_tokens=8192,
                messages=[{
                    "role": "user",
                    "content": [
                        {
                            "type": "document",
                            "source": {
                                "type": "base64",
                                "media_type": "application/pdf",
                                "data": pdf_b64,
                            },
                        },
                        {
                            "type": "text",
                            "text": prompt,
                        },
                    ],
                }],
            )

            # 取得文字回應
            result_text = ""
            for block in response.content:
                if block.type == "text":
                    result_text = block.text
                    break

            logger.debug(f"[Anthropic] 回應: {result_text[:200]}...")

            result = self._parse_json_response(result_text, "Anthropic")
            logger.info(f"[Anthropic] 解析完成，共 {len(result)} 個欄位")
            return result

        except (FileNotFoundError, ValueError):
            raise
        except Exception as e:
            logger.error(f"[Anthropic] 解析失敗: {e}")
            raise AnthropicServiceError(
                f"Anthropic 解析 PDF 失敗: {e}"
            ) from e
