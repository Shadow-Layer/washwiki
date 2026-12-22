# Wash Wiki

Wash Wiki is a Bikita-focused sanitation education chatbot knowledge base for rural communities in Bikita District, Zimbabwe. It stores short, practical, culturally relevant guidance about water safety, handwashing, sanitation, and disease prevention in a structured bilingual format that can be consumed by a chatbot, API layer, or future intent-matching service.

The repository is designed around a Shona-first experience. Responses should default to Shona unless a user explicitly asks for English.

## Directory Structure

```text
.
|-- api/
|   `-- README.md
|-- content/
|   |-- disease_prevention.json
|   |-- handwashing.json
|   |-- sanitation.json
|   `-- water_safety.json
|-- logic/
|   `-- contentStore.js
|-- tests/
|   `-- content-store.test.js
|-- Bikita_Sanitation_Bot_Specs-e700e45f-6819-46ba-96b3-de3c7ad71dc8.txt
|-- package.json
`-- README.md
```

## Content Modules

`content/water_safety.json`
Contains the largest intent set covering safe drinking water, river water, home water treatment, boiling, microbial contamination, turbidity, Bikita-specific water quality concerns such as Matezva Dam and mining, and practical decision-based guidance for dirty or limited water access.

`content/handwashing.json`
Contains intents for why handwashing matters, when to wash hands, proper handwashing technique, what to do without soap, and action-oriented fallback guidance using ash.

`content/sanitation.json`
Contains intents for understanding sanitation, why it matters, disease links from poor sanitation, toilet use, open defecation risks, and toilet hygiene practices.

`content/disease_prevention.json`
Contains intents for rainy-season disease risk, cholera outbreak behavior, and broad prevention habits that reinforce water, sanitation, and hygiene actions.

## Intent Data Model

Each intent entry uses a stable schema so downstream intent-recognition and response systems can rely on a consistent contract.

```json
{
  "intent_id": "water_river_safe",
  "topic": "Water Safety",
  "language": "shona/en",
  "canonical_question": {
    "en": "Can I drink river water?",
    "shona": "Ndinganwa mvura yerwizi here?"
  },
  "sample_variations": {
    "en": ["...", "...", "..."],
    "shona": ["...", "...", "..."]
  },
  "answer_short": {
    "en": "...",
    "shona": "..."
  },
  "answer_steps": {
    "en": ["...", "..."],
    "shona": ["...", "..."]
  },
  "answer_warning": {
    "en": "...",
    "shona": "..."
  },
  "follow_up_question": {
    "en": "...",
    "shona": "..."
  },
  "tags": ["keyword1", "keyword2", "keyword3", "keyword4"]
}
```

Field notes:

- `intent_id` is the unique identifier used by retrieval and routing logic.
- `topic` groups the intent into one of the project modules.
- `language` marks the dataset entry as bilingual Shona and English content.
- `canonical_question` stores the normalized user question in both languages.
- `sample_variations` provides alternative phrasings for intent recognition and must include at least 3 English and 3 Shona examples.
- `answer_short` is the primary concise chatbot reply.
- `answer_steps` contains optional step-by-step guidance.
- `answer_warning` contains optional safety or escalation guidance.
- `follow_up_question` contains an optional clarifying or next-step question.
- `tags` provides retrieval keywords for matching and search.

`answer_steps`, `answer_warning`, and `follow_up_question` may be `null` when an intent does not require them.

## Project Purpose

This content store supports later chatbot phases that will:

- recognize user intent from Shona or English input
- retrieve the matching answer payload from the content module files
- keep responses concise and easy to understand in low-bandwidth or mobile-first channels
- preserve a Shona-first user experience for Bikita communities

## Validation

Run the content validation tests with:

```bash
npm test
```

## Deploying to Vercel

Import this repository into Vercel with the repository root as the project root.
Vercel detects the Flask application exposed by `wsgi.py`; `.python-version` and
`requirements.txt` select the Python runtime and dependencies. `vercel.json`
sets the function timeout. Configure any optional WhatsApp or OpenAI credentials
as Vercel environment variables; do not commit real credentials.

The application currently keeps conversation state in process memory, and its
analytics log is written to temporary storage on Vercel. Sessions may reset
between function instances and analytics are not durable. Use a shared
persistent store before relying on multi-turn conversations or analytics in
production.

Deploy with the Vercel CLI using `vercel` for a preview deployment and
`vercel --prod` for production.

## Python setup and tests

Install the API dependencies:

```bash
python -m pip install -r api/requirements.txt
python -m pytest -q
npm test
```

Run the app locally:

```bash
python api/app.py
```

The existing web chat is available at `http://localhost:5000`.

## Optional Shona/English language identification

The extension is disabled by default. Set:

```bash
export WASHWIKI_LANG_ID_ENABLED=true
export WASHWIKI_LANG_ID_MODEL=models/language_identifier.joblib
export WASHWIKI_LANG_ID_THRESHOLD=0.80
python api/app.py
```

Set `WASHWIKI_LANG_ID_ENABLED=false` (or omit it) to preserve the existing
behavior exactly. The application does not download a dataset or model at
startup. Missing or corrupt artifacts fall back to `Uncertain` and do not
interrupt chat.

The web chat may show an additive, user-controlled suggestion after answering
the original message. The user must accept or decline; the prediction never
changes the session language automatically. Declining suppresses repeated
suggestions for that session. Explicit language commands and the manual toggle
always take priority. Suggestions are not sent through WhatsApp.

Text is eligible only when it has at least 15 Unicode alphabetic characters and
three whitespace-separated words. Short text, greetings, explicit switch
commands, escalation responses, ambiguous or unsupported languages and model
errors remain without suggestions. Mixed-language text and two-class predictions
can be wrong.

## Local training and evaluation commands

These commands require verified, locally obtained data. They do not download
anything:

```bash
python scripts/prepare_language_data.py \
  --input /path/to/verified/input.csv \
  --output-dir data \
  --seed 42

python scripts/train_language_identifier.py \
  --data-dir data \
  --model models/language_identifier.joblib \
  --metadata models/language_identifier.metadata.json \
  --threshold 0.80 \
  --seed 42

python scripts/evaluate_language_identifier.py \
  --model models/language_identifier.joblib \
  --test data/test.csv \
  --metadata models/language_identifier.metadata.json \
  --threshold 0.80 \
  --output models/evaluation.json
```

Training input CSVs require `text` and `label` columns; `group_id` is optional
and strongly preferred. Preparation normalizes NFC/whitespace, maps labels,
removes exact duplicates, and creates grouped train/validation/test splits.
Threshold selection must use validation data, never the final test set.

No dataset or trained model is committed. The default flag is disabled.

## Data, review and evaluation status

See `docs/DATA_PROVENANCE.md`, `docs/annotation/ANNOTATION_GUIDE.md`, and
`docs/EVALUATION.md`. The Hugging Face candidate endpoints returned HTTP 401
in this environment, so exact revisions, licence and upstream rights remain
unverified. `docs/EVALUATION.md` says **Not yet evaluated**. Human review has
not occurred.

The annotation target is at least 50 consented examples per label, but this is
a target only. Private user messages should not be collected or used by
default.

## Privacy and existing data flows

The classifier runs locally and does not send classifier inputs to an external
inference service. This extension does not log raw input text or individual
predictions.

The existing application also has analytics in `logic/analytics.py`, a
temporary or file-backed event log, and an optional OpenAI fallback configured
through `OPENAI_API_KEY`/`AI_ENABLED`. WhatsApp integration sends messages
through the Meta WhatsApp API. This means the full WashWiki application is not
offline or private by default. Sessions are process-local, analytics storage
is temporary on Vercel/AWS-style deployments, and deployment operators remain
responsible for logging and third-party configuration.

Loading a serialized model uses `joblib`; load only a trusted, application-
controlled artifact. Untrusted serialized files can execute code in the Python
process.

## Project story

### 1. Existing WashWiki functionality

WashWiki already provides Shona-first multilingual sanitation content,
language switching, Flask chat, analytics, content matching, escalation,
fallback behavior and a WhatsApp webhook.

### 2. New work completed in this change

This change adds a disabled-by-default local classifier service, synthetic
tests, a web-only accept/decline suggestion, training/preparation/evaluation
scripts, and annotation/evaluation documentation.

### 3. Data and review completed versus pending

No verified real dataset, real model, evaluation metrics or human review have
been completed. The annotation pack is ready for external, consented review.
Candidate data-rights access remains pending.

### 4. Future improvements

Future work is a rights-cleared multilingual corpus, Shona-proficient human
review, threshold selection on validation data, untouched test evaluation,
and possible additional-language and mixed-language handling. None of these
are complete or implied by this change.
