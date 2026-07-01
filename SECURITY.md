# SECURITY

## 1. Provider Keys

- Provider API keys are read from environment variables only
- Never commit `.env` to version control (see `.gitignore`)
- Rotate keys immediately if suspected compromise

## 2. Data Boundary

The extraction pipeline sends **only the uploaded PDF and the field schema
prompt** to the selected provider. It does not:

- Send historical PDFs alongside the current one
- Send other users' data
- Persist provider responses beyond the caller's session

## 3. Prompt Hygiene

The abstract base class prompt (`src/services/ai_base.py`) contains a
JSON example block used as a few-shot hint. All values in this example
are **synthetic placeholders** (`王小明`, `○○縣政府`, `○○段`) — no real
PII appears in code. When adapting this template for your own document
type, retain this discipline: **never embed real case data in prompts.**

## 4. Field-Level Confidence

Every extracted field carries a confidence score:

- `very_high` (≥90%): may auto-commit
- `high` (80–89%): recommended auto-commit
- `medium` (60–79%): recommend human review
- `low` (40–59%): require human review
- `very_low` (<40%): require human review

Downstream systems must respect confidence in autocommit policies.
Field-level review is the last line of defense against extraction errors.

## 5. Provider Selection

The three reference adapters (Gemini / OpenAI / Anthropic) are one option.
For agencies requiring data sovereignty, replace any adapter with a
self-hosted OpenAI-compatible endpoint (vLLM, on-premise deployment).
The core code does not care which endpoint answers.

## 6. Responsible Disclosure

For suspected vulnerabilities, contact the maintainer privately.
Do not open a public issue with exploit details.

## 7. Disclaimer

Reference implementation. Ships no real case data, no real keys, no
production endpoints. Adopting agencies retain full responsibility for
security review, compliance, and operational readiness.
