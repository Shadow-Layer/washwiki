# Language Annotation Guide

## Purpose

Create a consented, documented held-out review set for Shona/English language
identification. Do not collect private WashWiki user messages by default.

## Labels

- **Shona**: the text is primarily or clearly identifiable as Shona.
- **English**: the text is primarily or clearly identifiable as English.
- **Shona-English mixed**: both Shona and English are substantively represented.
- **Other language**: the text is in another identifiable language.
- **Unclear**: the annotator cannot make a confident label decision.

## Review Method

Use two Shona-proficient reviewers independently where possible. Record
independent labels, then adjudicate disagreements. The target held-out set is
at least 50 examples per label where suitable consented examples can be
obtained. This is a target, not a claim that the data or reviewers exist.

Include sanitation-domain and informal examples. Do not infer a language from a
person's location or identity.

## Difficult Cases

### Borrowed words and names

Treat borrowed words and personal/place names according to the surrounding
language. A borrowed word alone is not enough to change a text to English or
Shona. Mark mixed only when both languages are substantively represented.

### Code-switching

Mark Shona-English mixed when both languages occur in a meaningful way. Do not
infer mixed just because a technical or sanitation term is borrowed.

### Short or ambiguous utterances

If a short utterance could reasonably belong to multiple languages or has
insufficient context, mark it Unclear. Do not invent context.

### Dialect and spelling variation

Shona spelling and dialect variation should not be corrected or used to infer
uncertainty. Record a note when uncertainty comes from spelling or a rare
borrowed term.

### Reviewer uncertainty

When a reviewer is not confident, mark Unclear and add a short note explaining
the reason. No reviewer name or agreement score should be invented.

## Rights and Privacy

Record `consent_or_licence` for every sample. Exclude private or personal
messages unless appropriate permission and documented rights exist. Do not
put raw private text into public repository issues or model metadata.
