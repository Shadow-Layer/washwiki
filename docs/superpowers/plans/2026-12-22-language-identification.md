# Language Identification Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add a safe, optional, locally running Shona/English language suggestion to the existing web chat.

**Architecture:** A small `LanguageIdentifier` service owns normalization, label mapping, artifact loading, short-input eligibility, and threshold decisions. The existing `FlowManager` and `/message` endpoint remain authoritative for answers and manual language selection; they add an optional suggestion only on eligible web messages.

**Tech Stack:** Python, Flask, scikit-learn, char TF-IDF, LogisticRegression, unittest/pytest, existing HTML/JavaScript.

**Spec:** `docs/superpowers/specs/2026-12-22-language-identification-design.md`

## Global Constraints

- Preserve the existing Shona-first default and explicit language-switch behavior.
- `WASHWIKI_LANG_ID_ENABLED=false` is the default flag; its exact name is `WASHWIKI_LANG_ID_ENABLED`.
- Skip classification for fewer than 15 Unicode alphabetic characters or fewer than three whitespace-separated words.
- Never change the language automatically or suggest in greetings, explicit switches, escalation, or WhatsApp.
- Never log raw user text or classifier predictions for individuals.
- Existing `/message` fields remain present; new fields are optional and additive.
- Do not download datasets or models during startup or ordinary tests.

## Review Focus

- Mixed-language or unsupported text must remain Uncertain rather than confidently switch; owner: `LanguageIdentifier`.
- Missing/corrupt model and incompatible dependencies must fail safely; owner: artifact loading tests.
- A declined suggestion must suppress repeated prompts per session; owner: API/session tests.
- An accepted explicit command must override a prior prediction; owner: `FlowManager` tests.
- An escalation or greeting must finish normally and show no suggestion; owner: API and flow tests.

---

### Task 1: Language identifier service and synthetic tests

**Files:**
- Create: `logic/language_identifier.py`
- Create: `tests/test_language_identifier.py`
- Modify: `requirements.txt`
- Modify: `api/requirements.txt`

**Interfaces:**
- `normalize_text(text: str) -> str`
- `map_model_label(label: object) -> str | None`, where `sn`/`shona` map to `shona`, `en`/`english` map to `en`, unknown maps to `None`.
- `is_eligible(text: str) -> bool`
- `LanguageIdentifier.from_environment() -> LanguageIdentifier`
- `LanguageIdentifier.predict(text: str) -> dict`
- Result keys: `status` (`shona`, `en`, or `uncertain`) and optional `language`.

- [ ] **Step 1:** Add failing tests for Unicode/whitespace normalization, label mapping, 15-character/3-word eligibility, synthetic pipeline training/prediction, threshold Uncertain behavior, and missing/corrupt model fallback.
- [ ] **Step 2:** Run `python -m pytest tests/test_language_identifier.py -q`; verify failures are for missing implementation.
- [ ] **Step 3:** Implement `logic/language_identifier.py` with package availability guards, model loading from `WASHWIKI_LANG_ID_MODEL`, threshold from `WASHWIKI_LANG_ID_THRESHOLD`, normalization, `sn` mapping, and no raw-text logging.
- [ ] **Step 4:** Run `python -m pytest tests/test_language_identifier.py -q`; expected pass.

### Task 2: Session suggestion policy and FlowManager integration

**Files:**
- Modify: `logic/flow_manager.py`
- Modify: `tests/test_flow_manager.py`

**Interfaces:**
- Session fields: `language_suggestion_declined: bool`
- `FlowManager.process_message(...)` remains the same return shape and never adds or removes existing keys.
- Explicit switch sets the session language and clears any active suggestion policy.

- [ ] **Step 1:** Add failing tests: short message is still answered, escalation has no suggestion, greeting and explicit switch have no suggestion, and decline state avoids repeated prompting.
- [ ] **Step 2:** Run targeted flow tests; verify failures.
- [ ] **Step 3:** Extend session state and add a web-only suggestion helper boundary, but do not classify in `FlowManager`/WhatsApp.
- [ ] **Step 4:** Run targeted flow tests; expected pass.

### Task 3: Web API and UI suggestion

**Files:**
- Modify: `api/app.py`
- Modify: `api/templates/index.html`
- Modify: `tests/test_app.py`

**Interfaces:**
- `POST /message` may add `language_suggestion: {"language": "shona"|"en", "message": "..."} | null`.
- Add `POST /language-selection` with `{session_id, language, action}` or an additive decline/accept control that sends explicit language commands.
- Existing response fields and status codes remain unchanged.

- [ ] **Step 1:** Add failing tests for disabled flag, missing model, no automatic change, explicit accept/decline, original message processed, escalation no suggestion, API compatibility, and no classifier input logging.
- [ ] **Step 2:** Run targeted API tests; verify failures.
- [ ] **Step 3:** Implement lazy service loading, web-only classification after normal response, session policy, and UI controls. The UI must explain experimental limitations and never display confidence percentages.
- [ ] **Step 4:** Run targeted API tests; expected pass.

### Task 4: Training, preparation, and evaluation scripts

**Files:**
- Create: `scripts/prepare_language_data.py`
- Create: `scripts/train_language_identifier.py`
- Create: `scripts/evaluate_language_identifier.py`
- Create: `data/.gitkeep`
- Create: `models/.gitkeep`
- Modify: `requirements.txt`

- [ ] **Step 1:** Add small deterministic synthetic-fixture unit tests for script helpers and metadata.
- [ ] **Step 2:** Implement CSV/JSONL ingestion with schema validation, normalization, duplicate removal, split-group planning, model training, metadata JSON, threshold validation, and untouched test evaluation.
- [ ] **Step 3:** Run synthetic local tests and training/evaluation commands without network access.
- [ ] **Step 4:** Verify missing data exits clearly and does not fabricate evaluation.

### Task 5: Annotation and evaluation documentation

**Files:**
- Create: `docs/annotation/ANNOTATION_GUIDE.md`
- Create: `docs/annotation/ANNOTATION_TEMPLATE.csv`
- Create: `docs/annotation/REVIEWER_CHECKLIST.md`
- Create: `docs/EVALUATION.md`
- Create: `docs/DATA_PROVENANCE.md`

- [ ] **Step 1:** Write annotation fields and 50-per-label held-out review target as pending targets only.
- [ ] **Step 2:** Record candidate Hugging Face 401 status and unresolved rights/provenance; do not report dataset availability or review.
- [ ] **Step 3:** Write evaluation template with “Not yet evaluated” and metric denominators.
- [ ] **Step 4:** Verify no placeholder scores or invented reviewer results are present.

### Task 6: README and privacy documentation

**Files:**
- Modify: `README.md`
- Modify: `api/README.md`
- Modify: `.env.example`
- Modify: `requirements.txt`
- Modify: `api/requirements.txt`

- [ ] **Step 1:** Add exact setup, test, training, evaluation, and run commands plus flag/artifact locations.
- [ ] **Step 2:** Document existing analytics/AI logging/deployment data flows and that this extension adds no raw-text logging.
- [ ] **Step 3:** Add project story: existing functionality, completed work, pending data/review, and future work.
- [ ] **Step 4:** Run documentation-only checks available in the repo and inspect final diff.

### Task 7: Full verification and final evidence

**Files:**
- No new source files unless failures require them.

- [ ] **Step 1:** Run `python -m pytest -q`.
- [ ] **Step 2:** Run `npm test`.
- [ ] **Step 3:** Start Flask, probe `/health`, `/message`, and the web UI, and verify flag-disabled behavior.
- [ ] **Step 4:** Inspect git diff and existing WhatsApp tests; run only targeted failures before full rerun.
