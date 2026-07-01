"""OpenAI AI 服務模組。

使用 OpenAI SDK 進行 PDF 分析，支援 GPT-5 Mini 等模型。
OpenAI Chat Completions API 已原生支援 PDF 檔案輸入（base64 或 file upload），
不需要額外將 PDF 轉換為圖片。

優勢：
- 原生 PDF 輸入（自動提取文字 + 頁面圖片）
- JSON 結構化輸出穩定（response_format: json_object）
- GPT-5 Mini 成本低、速度快
"""

import base64
import logging
from pathlib import Path
from typing import Any

from openai import AsyncOpenAI

from src.core.config import settings
from src.services.ai_base import AIServiceBase, AIServiceError

logger = logging.getLogger(__name__)


class OpenAIServiceError(AIServiceError):
    """OpenAI 服務專用例外。"""

    pass


class OpenAIService(AIServiceBase):
    """使用 OpenAI API 解析 PDF 的服務。

    利用 OpenAI Chat Completions API 的原生 PDF 支援，
    直接以 base64 傳送 PDF 檔案，無需轉換為圖片。
    支援 response_format: json_object 確保回傳合法 JSON。
    """

    provider_name = "openai"

    def __init__(self, api_key: str | None = None, model: str | None = None):
        """初始化 OpenAI 服務。

        Args:
            api_key: OpenAI API key，預設使用 settings.openai_api_key。
            model: 模型名稱，預設使用 settings.openai_model。
        """
        self.api_key = api_key or settings.openai_api_key
        self.model = model or settings.openai_model

        if not self.api_key:
            raise OpenAIServiceError("OPENAI_API_KEY 未設定")

        self.client = AsyncOpenAI(api_key=self.api_key)

    async def parse_pdf(
        self,
        pdf_path: str | Path,
        fields: list[dict[str, str]] | None = None,
        document_type: str = "simple_soil_water",
    ) -> dict[str, Any]:
        """使用 OpenAI 解析 PDF 並擷取結構化資料。

        流程：PDF → base64 → OpenAI Chat Completions（原生 PDF）→ JSON

        OpenAI 會自動從 PDF 中提取文字與每頁圖片，
        放入模型的 context 中進行分析。

        Args:
            pdf_path: PDF 檔案路徑。
            fields: 欄位定義列表，預設使用文件類型欄位。
            document_type: 文件類型識別碼。

        Returns:
            包含擷取欄位值與信心度的字典。

        Raises:
            OpenAIServiceError: 解析失敗時。
            FileNotFoundError: PDF 檔案不存在時。
        """
        pdf_path = Path(pdf_path)

        if not pdf_path.exists():
            raise FileNotFoundError(f"PDF 檔案不存在: {pdf_path}")

        logger.info(
            f"[OpenAI] 開始解析 PDF: {pdf_path} "
            f"(document_type={document_type})"
        )

        try:
            # 讀取 PDF 並轉為 base64
            pdf_bytes = pdf_path.read_bytes()
            pdf_b64 = base64.standard_b64encode(pdf_bytes).decode("utf-8")
            logger.info(
                f"[OpenAI] PDF 已轉為 base64 "
                f"({len(pdf_bytes)} bytes)"
            )

            # 建構提示詞
            prompt = self._build_prompt(fields, document_type)

            # 組裝 content（PDF 檔案 + 文字提示）
            # 使用 OpenAI 原生 PDF 輸入格式（type: "file"）
            content: list[dict[str, Any]] = [
                {
                    "type": "file",
                    "file": {
                        "filename": pdf_path.name,
                        "file_data": f"data:application/pdf;base64,{pdf_b64}",
                    },
                },
                {
                    "type": "text",
                    "text": prompt,
                },
            ]

            # 呼叫 OpenAI API（強制 JSON 輸出）
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=[{"role": "user", "content": content}],
                max_tokens=8192,
                response_format={"type": "json_object"},
            )

            result_text = response.choices[0].message.content or ""
            logger.debug(f"[OpenAI] 回應: {result_text[:200]}...")

            result = self._parse_json_response(result_text, "OpenAI")
            logger.info(f"[OpenAI] 解析完成，共 {len(result)} 個欄位")
            return result

        except (FileNotFoundError, ValueError):
            raise
        except Exception as e:
            logger.error(f"[OpenAI] 解析失敗: {e}")
            raise OpenAIServiceError(f"OpenAI 解析 PDF 失敗: {e}") from e
