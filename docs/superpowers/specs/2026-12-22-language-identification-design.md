# Shona/English Language Identification Design

## Intent

Add an optional, locally running language-identification hint to WashWiki's
existing web chat. The feature supports the Shona-first experience without
changing manual language selection or silently changing the response language.

## Approaches

1. Use an external language-identification API. Rejected: it conflicts with the
   local-classifier and privacy requirements and adds a network dependency.
2. Add UI-only heuristics. Rejected: it would not provide a reproducible
   scikit-learn model, metadata, training, or evaluation workflow.
3. Add a local character-n-gram TF-IDF + logistic-regression pipeline behind a
   disabled-by-default flag. Selected: it reuses the existing Flask architecture,
   supports reproducible training, and can fail safely to Uncertain.

## Behavior

- The existing Shona-first `LanguageManager` remains authoritative.
- Explicit language-switch commands and the manual toggle continue to set
  `shona` or `en`.
- The web API may return additive `language_suggestion` data after processing
  and answering the original message.
- Suggestions are omitted for greetings, explicit language commands,
  escalations, follow-ups, and messages that do not meet the 15-alphabetic-
  character and three-word eligibility rule.
- The feature is never added to the WhatsApp webhook.
- A decline is remembered per session and suppresses later suggestions.
- Model errors, missing/corrupt artifacts, short inputs, and Uncertain
  predictions do not alter the normal chat response.
- Existing API fields and WhatsApp behavior remain compatible.

## File Structure

- `logic/language_identifier.py`: normalization, eligibility, label mapping,
  model loading, threshold decisions, and a small session suggestion state
  helper.
- `scripts/train_language_identifier.py`: reproducible local pipeline training.
- `scripts/evaluate_language_identifier.py`: validation/test evaluation.
- `scripts/prepare_language_data.py`: developer-run candidate data preparation.
- `tests/test_language_identifier.py`: classifier and state tests.
- `tests/test_app.py`: API and additive-response tests.
- `tests/test_flow_manager.py`: escalation, explicit-selection, and
  short-message tests.
- `docs/annotation/`: reviewer guide, blank CSV, and checklist.
- `docs/EVALUATION.md`: honest not-yet-evaluated or eventual results.
- `api/templates/index.html`: optional additive suggestion controls and notice.

## Dataset and Review Status

No real dataset or model has been verified or committed. The candidate Hugging
Face endpoints returned 401 in this environment. Human review is pending.
