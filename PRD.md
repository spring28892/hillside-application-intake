# PRD — Application Intake

## 1. Product Positioning

Automate structured extraction from paper application forms submitted to
public agencies. First target document: hillside soil-water conservation
declarations (31 fields, 8 groups). Architecture generalizes to any
structured form.

## 2. Problem Statement

Clerks currently transcribe 20–100 fields per form by hand. Bottleneck at
peak submission periods; transcription errors leak into downstream
enforcement, causing rework. Existing OCR tools handle text but not the
mixed-modality reality: checkboxes, tables, sub-forms, hand-written
annotations, provider-varying page layouts.

## 3. Objectives

- Accept PDF upload, return typed structured fields
- Per-field confidence for human review triage
- Multi-model fallback for resilience and cost control
- No vendor lock-in — swap providers via configuration

## 4. Non-Goals

- OCR of pure scanned images (delegated to upstream OCR)
- Handwriting recognition beyond form checkboxes
- Cross-form aggregation (delegated to downstream systems)
- Any single-vendor dependency

## 5. Core Use Cases

### 5.1 Single-form intake
User uploads a PDF; system returns structured fields with confidence scores
in under 30 seconds (typical).

### 5.2 Batch intake
Backend processes a queue of PDFs. Fallback chain ensures a single
provider hiccup does not stall the queue.

### 5.3 Human-in-the-loop review
Fields with `low` or `very_low` confidence are surfaced for manual review;
`high` and `very_high` may auto-commit if downstream policy allows.

## 6. Field Schema (Reference: Simple Soil-Water Declaration)

31 fields organized into 8 groups:

- 基本資料 (basic info): report date, receiving agency, obligor
- 開發種類 (development type): 6 boolean flags
- 開發規模明細 (scale details): tabular
- 土地地號 (land parcels): tabular
- 水土保持設施 (facilities): tabular
- 施工期程 (construction schedule)
- 主要材料 (main materials)
- 承辦簽認 (approvals)

Full schema in [`src/services/document_types.py`](./src/services/document_types.py).

## 7. Functional Requirements

- Accept PDF up to 50 MB, up to 100 pages
- Validate magic bytes (`%PDF-`)
- Multi-model fallback with configurable chain order
- Per-provider timeout and retry policy
- Structured JSON output matching field schema
- Per-field confidence score

## 8. Non-Functional Requirements

- No hard dependency on any single vendor
- Provider API keys via env vars only, never in code
- Sensitive prompts must not contain real PII (schema examples use synthetic data)
- Test coverage for fallback logic

## 9. Success Metrics

- Provider availability: any single-provider outage does not halt intake
- Extraction accuracy: ≥ 90% field-level accuracy on cleaned forms
- Fallback latency: p95 fallback trigger + retry < 20 seconds
- Test coverage: 100% of fallback branch logic
