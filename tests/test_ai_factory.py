"""AI 工廠與 Fallback 鏈測試。

測試 AIServiceFactory 的 provider 建立、可用性檢測，
以及 AIServiceWithFallback 的 fallback 機制。
"""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch

from src.services.ai_base import AIServiceBase, AIServiceError
from src.services.ai_factory import AIServiceFactory, AIServiceWithFallback


# =========================================================================
# 輔助 mock
# =========================================================================


def _mock_settings(**overrides):
    """建立 mock settings。"""
    defaults = {
        "gemini_api_key": "test-gemini-key",
        "gemini_model": "gemini-test",
        "openai_api_key": "",
        "openai_model": "gpt-test",
        "anthropic_api_key": "",
        "anthropic_model": "claude-test",
        "ai_fallback_chain": "gemini,openai,anthropic",
        "ai_fallback_enabled": True,
    }
    defaults.update(overrides)
    mock = MagicMock()
    for key, value in defaults.items():
        setattr(mock, key, value)
    return mock


# =========================================================================
# AIServiceFactory 測試
# =========================================================================


class TestAIServiceFactory:
    """AIServiceFactory 測試。"""

    @patch("src.services.ai_factory.settings", _mock_settings(gemini_api_key="key"))
    @patch("src.services.gemini_service.settings", _mock_settings(gemini_api_key="key"))
    @patch("src.services.gemini_service.genai")
    def test_create_gemini(self, mock_genai):
        """應建立 GeminiService 實例。"""
        from src.services.gemini_service import GeminiService
        service = AIServiceFactory.create("gemini")
        assert isinstance(service, GeminiService)
        assert service.provider_name == "gemini"

    @patch("src.services.ai_factory.settings", _mock_settings(openai_api_key="key"))
    @patch("src.services.openai_service.settings", _mock_settings(openai_api_key="key"))
    def test_create_openai(self):
        """應建立 OpenAIService 實例。"""
        from src.services.openai_service import OpenAIService
        service = AIServiceFactory.create("openai")
        assert isinstance(service, OpenAIService)
        assert service.provider_name == "openai"

    @patch("src.services.ai_factory.settings", _mock_settings(anthropic_api_key="key"))
    @patch("src.services.anthropic_service.settings", _mock_settings(anthropic_api_key="key"))
    def test_create_anthropic(self):
        """應建立 AnthropicService 實例。"""
        from src.services.anthropic_service import AnthropicService
        service = AIServiceFactory.create("anthropic")
        assert isinstance(service, AnthropicService)
        assert service.provider_name == "anthropic"

    def test_create_unknown_provider_raises(self):
        """不支援的 provider 應拋出 ValueError。"""
        with pytest.raises(ValueError, match="不支援的 AI provider"):
            AIServiceFactory.create("unknown")

    @patch("src.services.ai_factory.settings", _mock_settings(
        gemini_api_key="key1",
        openai_api_key="key2",
        anthropic_api_key="",
    ))
    def test_get_available_providers(self):
        """應只回傳有設定 API key 的 provider。"""
        available = AIServiceFactory.get_available_providers()
        assert "gemini" in available
        assert "openai" in available
        assert "anthropic" not in available

    @patch("src.services.ai_factory.settings", _mock_settings(
        gemini_api_key="",
        openai_api_key="",
        anthropic_api_key="",
    ))
    def test_get_available_providers_empty(self):
        """無 API key 時應回傳空列表。"""
        available = AIServiceFactory.get_available_providers()
        assert available == []

    @patch("src.services.ai_factory.settings", _mock_settings(
        gemini_api_key="key1",
        openai_api_key="",
        anthropic_api_key="key3",
        ai_fallback_chain="anthropic,gemini,openai",
    ))
    def test_get_fallback_chain_custom_order(self):
        """應按自訂順序回傳，並過濾無 key 的 provider。"""
        chain = AIServiceFactory.get_fallback_chain()
        assert chain == ["anthropic", "gemini"]  # openai 無 key 被過濾

    @patch("src.services.ai_factory.settings", _mock_settings(
        gemini_api_key="key",
        openai_api_key="key",
        anthropic_api_key="key",
        ai_fallback_chain="",
    ))
    def test_get_fallback_chain_default(self):
        """未設定 chain 時應使用預設順序。"""
        chain = AIServiceFactory.get_fallback_chain()
        assert chain == ["gemini", "openai", "anthropic"]


# =========================================================================
# AIServiceWithFallback 測試
# =========================================================================


class TestAIServiceWithFallback:
    """AIServiceWithFallback Fallback 機制測試。"""

    @patch("src.services.ai_factory.settings", _mock_settings(
        gemini_api_key="",
        openai_api_key="",
        anthropic_api_key="",
    ))
    def test_init_raises_when_no_providers(self):
        """無可用 provider 時應拋出 RuntimeError。"""
        with pytest.raises(RuntimeError, match="沒有可用的 AI provider"):
            AIServiceWithFallback()

    @pytest.mark.asyncio
    @patch("src.services.ai_factory.settings", _mock_settings(
        gemini_api_key="key",
    ))
    async def test_fallback_first_provider_succeeds(self):
        """第一個 provider 成功時應直接回傳結果。"""
        mock_service = MagicMock(spec=AIServiceBase)
        mock_service.parse_pdf = AsyncMock(return_value={"report_date": "113年"})

        with patch.object(AIServiceFactory, "create", return_value=mock_service):
            fallback = AIServiceWithFallback()
            result, provider = await fallback.parse_pdf("/fake/path.pdf")

        assert result == {"report_date": "113年"}
        assert provider == "gemini"

    @pytest.mark.asyncio
    @patch("src.services.ai_factory.settings", _mock_settings(
        gemini_api_key="key1",
        openai_api_key="key2",
    ))
    async def test_fallback_second_provider_on_first_failure(self):
        """第一個 provider 失敗時應切換到第二個。"""
        # 建立兩個 mock service
        gemini_mock = MagicMock(spec=AIServiceBase)
        gemini_mock.parse_pdf = AsyncMock(side_effect=Exception("Gemini 掛了"))

        openai_mock = MagicMock(spec=AIServiceBase)
        openai_mock.parse_pdf = AsyncMock(return_value={"report_date": "113年"})

        call_count = 0

        def create_side_effect(provider):
            nonlocal call_count
            call_count += 1
            if provider == "gemini":
                return gemini_mock
            elif provider == "openai":
                return openai_mock
            raise ValueError(f"Unknown: {provider}")

        with patch.object(AIServiceFactory, "create", side_effect=create_side_effect):
            fallback = AIServiceWithFallback()
            result, provider = await fallback.parse_pdf("/fake/path.pdf")

        assert result == {"report_date": "113年"}
        assert provider == "openai"
        assert call_count == 2

    @pytest.mark.asyncio
    @patch("src.services.ai_factory.settings", _mock_settings(
        gemini_api_key="key1",
        openai_api_key="key2",
    ))
    async def test_fallback_all_providers_fail(self):
        """所有 provider 都失敗時應拋出 AIServiceError。"""
        mock_service = MagicMock(spec=AIServiceBase)
        mock_service.parse_pdf = AsyncMock(
            side_effect=Exception("全部都掛了")
        )

        with patch.object(AIServiceFactory, "create", return_value=mock_service):
            fallback = AIServiceWithFallback()

            with pytest.raises(AIServiceError, match="所有 AI provider 均解析失敗"):
                await fallback.parse_pdf("/fake/path.pdf")

    @pytest.mark.asyncio
    @patch("src.services.ai_factory.settings", _mock_settings(
        gemini_api_key="key1",
        openai_api_key="key2",
        anthropic_api_key="key3",
    ))
    async def test_fallback_third_provider_succeeds(self):
        """前兩個 provider 失敗，第三個成功。"""
        gemini_mock = MagicMock(spec=AIServiceBase)
        gemini_mock.parse_pdf = AsyncMock(side_effect=Exception("Gemini 錯誤"))

        openai_mock = MagicMock(spec=AIServiceBase)
        openai_mock.parse_pdf = AsyncMock(side_effect=Exception("OpenAI 錯誤"))

        anthropic_mock = MagicMock(spec=AIServiceBase)
        anthropic_mock.parse_pdf = AsyncMock(return_value={"key": "value"})

        def create_side_effect(provider):
            return {
                "gemini": gemini_mock,
                "openai": openai_mock,
                "anthropic": anthropic_mock,
            }[provider]

        with patch.object(AIServiceFactory, "create", side_effect=create_side_effect):
            fallback = AIServiceWithFallback()
            result, provider = await fallback.parse_pdf("/fake/path.pdf")

        assert result == {"key": "value"}
        assert provider == "anthropic"

    @patch("src.services.ai_factory.settings", _mock_settings(
        gemini_api_key="key",
    ))
    @patch("src.services.gemini_service.settings", _mock_settings(gemini_api_key="key"))
    @patch("src.services.gemini_service.genai")
    def test_parse_response_to_fields_delegates(self, mock_genai):
        """parse_response_to_fields 應委派給第一個 provider。"""
        fallback = AIServiceWithFallback()
        records = fallback.parse_response_to_fields(
            {"report_date": "113年"},
            document_type="simple_soil_water",
        )
        # 應回傳 34 個欄位（114 年版簡易水保申報書）
        assert len(records) == 34
