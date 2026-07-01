# IMPLEMENTATION

## 1. Principles

- Provider-neutral by construction; concrete adapters are pluggable
- Fallback logic is centralized; provider adapters only implement `parse_pdf`
- Sensitive data never appears in prompts (schema examples use synthetic values)
- All provider API keys via environment variables

## 2. Module Structure

```
src/
├── core/
│   └── config.py                  Settings from env vars
└── services/
    ├── ai_base.py                 Abstract base + shared prompt / parsing logic
    ├── ai_factory.py              Factory + AIServiceWithFallback wrapper
    ├── document_types.py          Document schemas as data
    ├── pdf_converter.py           PDF → base64 image / base64 PDF helpers
    ├── gemini_service.py          Reference adapter — Google Gemini
    ├── openai_service.py          Reference adapter — OpenAI
    └── anthropic_service.py       Reference adapter — Anthropic
```

## 3. Fallback Chain — Design

### 3.1 Chain Resolution

```
env AI_FALLBACK_CHAIN=gemini,openai,anthropic
     │
     ▼
AIServiceFactory.get_fallback_chain()
     │  (drops any provider without API key set)
     ▼
[available providers, in order]
     │
     ▼
AIServiceWithFallback(chain=[...])
```

### 3.2 Runtime Behavior

```
service.parse_pdf(pdf)
     │
     ▼
try provider[0]
     │
     ├── success → return
     └── fail → log fallback event
                     │
                     ▼
                 try provider[1]
                     │
                     ├── success → return
                     └── fail → log fallback event
                                     │
                                     ▼
                                 try provider[2]
                                     │
                                     ├── success → return
                                     └── fail → raise AIServiceError
```

### 3.3 Trigger Conditions

Fallback triggers on any `AIServiceError` from an adapter, including:

- SDK-level errors (network, auth, rate limit)
- Response validation failures (invalid JSON, missing required fields)
- Provider-specific policy blocks

## 4. Adding a New Adapter

Concrete adapter contract:

```python
class MyProviderService(AIServiceBase):
    provider_name = "my_provider"

    def __init__(self, api_key: str | None = None, model: str | None = None):
        # Read from settings, or raise AIServiceError if missing
        ...

    async def parse_pdf(
        self,
        pdf_path: Path,
        fields: list[dict[str, str]] | None = None,
        document_type: str = "simple_soil_water",
    ) -> dict[str, Any]:
        # 1. Build prompt via self._build_prompt(fields, document_type)
        # 2. Call your provider's SDK with pdf + prompt
        # 3. Clean response via self._clean_json_response(text)
        # 4. Parse via self._parse_json_response(text, self.provider_name)
        # 5. Return the parsed dict
        ...
```

Register in the factory:

```python
elif provider == "my_provider":
    from src.services.my_provider_service import MyProviderService
    return MyProviderService()
```

Add environment variables to `.env.example` and `src/core/config.py`.

## 5. Testing

The test suite (40 tests, all passing) covers:

- Factory: provider creation, availability detection, chain resolution
- Fallback: first-succeeds, second-succeeds, third-succeeds, all-fail
- Base class: prompt building, JSON cleaning, response → field records
- Document types: schema completeness, field metadata

Run with:

```bash
pytest tests/ -v
```

## 6. Extension Points

- **New document types:** Add to `document_types.py` — data change only
- **New providers:** Add adapter file + factory branch + settings
- **Custom fallback policy:** Subclass `AIServiceWithFallback`
- **Non-PDF inputs:** Add pre-processing before `parse_pdf`
