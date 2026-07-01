# hillside-application-intake

> Provider-neutral multi-model fallback reference implementation for structured
> extraction from paper application forms — a reference companion to
> [hillside-case-governance](https://github.com/spring28892/hillside-case-governance).

---

## What this is

Public sector application processing is dominated by **paper forms**:
building permits, hillside soil-water conservation declarations, land-use
applications, environmental assessments. Each form has 20–100 structured
fields that clerks manually transcribe into internal systems — a slow,
error-prone process that scales poorly.

This repo is a **reference implementation** of a provider-neutral pipeline
that:

1. Accepts paper application PDFs (upload or batch)
2. Runs structured extraction via a **multi-model fallback chain**
3. Returns typed field records with per-field confidence scores
4. Falls back to a secondary / tertiary model when the primary fails

It is designed to be the **application-intake stage** of a broader hillside
governance platform — see the [Product Family](#product-family) section.

## Why multi-model fallback

Public sector systems cannot tolerate single-vendor lock-in:

- **Availability:** A single provider outage cannot halt a whole business
  line. Each provider in the chain is independent — Provider A → B → C.
- **Cost:** Different providers have different price points for different
  document types. A production deployment can put the cheapest capable
  model at the front of the chain.
- **Procurement:** Different agencies have different approved-vendor lists.
  The same code deploys against any subset.
- **Sovereignty:** Any of the three concrete adapters can be swapped for a
  self-hosted OpenAI-compatible endpoint (vLLM, Ollama, on-premise) without
  code changes.

This repo ships **three reference adapters** (Gemini, OpenAI, Anthropic) to
demonstrate the pattern. Adding a fourth is a ~50-line file.

## Design highlights

### The fallback chain (`src/services/ai_factory.py`)

```python
from src.services.ai_factory import AIServiceWithFallback

# Wire up automatically from environment (chain order + which providers
# have keys set)
service = AIServiceWithFallback()

# Parse. If provider 1 fails, provider 2 tries. If 2 fails, 3 tries.
result = await service.parse_pdf(pdf_path)
```

- Chain order is env-configurable: `AI_FALLBACK_CHAIN=openai,anthropic,gemini`
- Providers without keys are silently dropped from the chain
- `AI_FALLBACK_ENABLED=false` pins to the first available provider only
- Every fallback event is logged for post-mortem

### The abstract base (`src/services/ai_base.py`)

`AIServiceBase` handles the parts that don't vary between providers:

- Prompt construction from typed field schemas
- JSON response cleaning (stripping markdown fences, tolerating trailing commas)
- Response → typed field records with per-field confidence
- Field metadata attachment (label / group / order)

Concrete adapters only implement `parse_pdf()` — everything else is inherited.

### The document type registry (`src/services/document_types.py`)

Fields are declared as data, not hardcoded in prompts:

```python
SIMPLE_SOIL_WATER_FIELDS = [
    {"name": "report_date", "type": "date", "label": "申報日期", "group": "基本資料"},
    {"name": "receiving_agency", "type": "text", "label": "受理機關", "group": "基本資料"},
    # ... 31 fields, 8 groups
]
```

Adding a new document type is a data change, not a code change.

## Quick start

```bash
# 1. Install
pip install -e .
pip install anthropic openai google-genai pymupdf pytest pytest-asyncio

# 2. Configure — set at least one provider's API key
cp .env.example .env
# edit .env

# 3. Run tests
pytest tests/ -v

# 4. Use in your app
python -c "
import asyncio
from src.services.ai_factory import AIServiceWithFallback

async def main():
    service = AIServiceWithFallback()
    result = await service.parse_pdf('your.pdf')
    print(result)

asyncio.run(main())
"
```

## Product Family

This repo is one layer of a three-tier hillside governance platform:

| Layer | Repo | Role |
|---|---|---|
| **Application intake** | **hillside-application-intake** (this) | Paper form → structured fields via multi-model fallback |
| **Case governance** | [hillside-case-governance](https://github.com/spring28892/hillside-case-governance) | Enforcement case files → structured RAG, timeline reconstruction, privacy layering |
| **Spatial integration** | *(private — GIS-sensitive)* | Legal applications + enforcement cases converge into unified GIS layer |

All three layers share the same design philosophy: **provider-neutral,
privacy-tiered, auditable.** They can be deployed independently or together.

## Adding a new provider

1. Create `src/services/your_provider_service.py`
2. Subclass `AIServiceBase`, implement `async def parse_pdf(pdf_path, ...)`
3. Register in `src/services/ai_factory.py::AIServiceFactory.create()`
4. Add settings fields for API key + model
5. Add to `AI_FALLBACK_CHAIN`

## License

MIT. See [LICENSE](./LICENSE).

## Disclaimer

Reference implementation. Contains no real case data. Any agency adopting
this system is responsible for its own data pre-processing, security
review, personal-data compliance, and vendor procurement.
