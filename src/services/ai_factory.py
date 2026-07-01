"""AI 服務工廠與 Fallback 鏈管理模組。

提供：
- AIServiceFactory: 根據 provider 名稱建立對應的 AI 服務實例
- AIServiceWithFallback: 帶 Fallback 功能的 AI 服務包裝器，
  主模型失敗時自動切換備選模型
"""

import logging
from pathlib import Path
from typing import Any

from src.core.config import settings
from src.services.ai_base import AIServiceBase, AIServiceError

logger = logging.getLogger(__name__)


class AIServiceFactory:
    """AI 服務工廠，負責根據 provider 名稱建立服務實例。"""

    # 預設 fallback 順序
    DEFAULT_CHAIN = ["gemini", "openai", "anthropic"]

    @staticmethod
    def create(provider: str) -> AIServiceBase:
        """根據 provider 名稱建立對應的 AI 服務實例。

        使用延遲匯入以避免未安裝的 SDK 造成匯入錯誤。

        Args:
            provider: AI provider 名稱（gemini / openai / anthropic）。

        Returns:
            對應的 AI 服務實例。

        Raises:
            ValueError: 不支援的 provider 名稱。
            AIServiceError: API key 未設定等初始化錯誤。
        """
        if provider == "gemini":
            from src.services.gemini_service import GeminiService
            return GeminiService()
        elif provider == "openai":
            from src.services.openai_service import OpenAIService
            return OpenAIService()
        elif provider == "anthropic":
            from src.services.anthropic_service import AnthropicService
            return AnthropicService()
        else:
            raise ValueError(
                f"不支援的 AI provider: {provider}。"
                f"支援的 provider: gemini, openai, anthropic"
            )

    @staticmethod
    def get_available_providers() -> list[str]:
        """取得已設定 API key 的可用 provider 列表。

        Returns:
            可用的 provider 名稱列表。
        """
        available = []
        if settings.gemini_api_key:
            available.append("gemini")
        if settings.openai_api_key:
            available.append("openai")
        if settings.anthropic_api_key:
            available.append("anthropic")
        return available

    @staticmethod
    def get_fallback_chain() -> list[str]:
        """取得 fallback 鏈（僅包含有設定 API key 的 provider）。

        優先使用環境變數 AI_FALLBACK_CHAIN 的設定，
        否則使用預設順序 gemini → openai → anthropic。

        Returns:
            經過篩選的 provider 名稱列表。
        """
        if settings.ai_fallback_chain:
            chain = [p.strip() for p in settings.ai_fallback_chain.split(",")]
        else:
            chain = AIServiceFactory.DEFAULT_CHAIN

        available = AIServiceFactory.get_available_providers()
        return [p for p in chain if p in available]


class AIServiceWithFallback:
    """帶 Fallback 功能的 AI 服務包裝器。

    依序嘗試 fallback 鏈中的 provider，
    直到某個 provider 成功或全部失敗。
    """

    def __init__(self):
        """初始化 Fallback 服務。

        Raises:
            RuntimeError: 沒有可用的 AI provider。
        """
        self.chain = AIServiceFactory.get_fallback_chain()
        if not self.chain:
            raise RuntimeError(
                "沒有可用的 AI provider，請至少設定一組 API key "
                "（GEMINI_API_KEY / OPENAI_API_KEY / ANTHROPIC_API_KEY）"
            )
        logger.info(f"AI Fallback 鏈初始化: {' → '.join(self.chain)}")

    async def parse_pdf(
        self,
        pdf_path: str | Path,
        fields: list[dict[str, str]] | None = None,
        document_type: str = "simple_soil_water",
    ) -> tuple[dict[str, Any], str]:
        """解析 PDF，自動 fallback。

        依序嘗試 fallback 鏈中的每個 provider，
        第一個成功的結果會被回傳。

        Args:
            pdf_path: PDF 檔案路徑。
            fields: 欄位定義列表。
            document_type: 文件類型識別碼。

        Returns:
            (解析結果字典, 實際使用的 provider 名稱) 的 tuple。

        Raises:
            AIServiceError: 所有 provider 均失敗時。
        """
        errors: list[str] = []

        for provider_name in self.chain:
            try:
                logger.info(f"嘗試使用 {provider_name} 解析 PDF...")
                service = AIServiceFactory.create(provider_name)
                result = await service.parse_pdf(pdf_path, fields, document_type)
                logger.info(f"使用 {provider_name} 解析成功")
                return result, provider_name

            except Exception as e:
                error_msg = f"{provider_name}: {e}"
                logger.warning(f"{provider_name} 解析失敗: {e}")
                errors.append(error_msg)
                continue

        # 所有 provider 都失敗
        error_detail = " | ".join(errors)
        raise AIServiceError(f"所有 AI provider 均解析失敗: {error_detail}")

    def parse_response_to_fields(
        self,
        response: dict[str, Any],
        fields: list[dict[str, str]] | None = None,
        document_type: str = "simple_soil_water",
    ) -> list[dict[str, Any]]:
        """將 AI 回應轉換為欄位記錄列表。

        使用第一個可用的 provider 實例來執行共用的轉換邏輯。

        Args:
            response: parse_pdf() 回傳的字典。
            fields: 欄位定義列表。
            document_type: 文件類型識別碼。

        Returns:
            欄位記錄列表。
        """
        # 共用邏輯在 AIServiceBase 中，任一 provider 都可以用
        service = AIServiceFactory.create(self.chain[0])
        return service.parse_response_to_fields(response, fields, document_type)
