# Language Identifier Evaluation

## Current Status

**Not yet evaluated.**

No verified accessible dataset, held-out reviewed evaluation set, or trained
artifact is available in this repository. No accuracy or reviewer-agreement
score is claimed.

## Dataset and Rights Record

Candidate: `omanyasa/bantu-lang-id` and `omanyasa/zim-langid-v2`.

Both endpoints returned HTTP 401 and their exact revisions, licence and
underlying rights could not be verified. See `docs/DATA_PROVENANCE.md`.

## Evaluation Method for Future Real Data

Use a separate, reviewed test set that is not used for training or threshold
selection. Choose the threshold only on validation data. Report:

- dataset identity, revision, source and licence status;
- sample counts and class distribution;
- exact grouped split strategy and duplicate/leakage checks;
- Shona and English precision, recall and F1;
- a confusion matrix with `Uncertain` as an explicit outcome;
- prediction coverage;
- abstention and incorrect confident-prediction rates for mixed, other-language
  and unclear reviewed samples;
- results by input length and text domain where sample support exists;
- review coverage and inter-reviewer agreement if human annotations exist;
- known limitations and safe, permitted failure examples.

## Denominators

- Precision: true positives among predictions of the class.
- Recall: true positives among all true examples of the class.
- For Shona and English recall, an `Uncertain` prediction counts as a missed
  prediction.
- Coverage: the fraction of test examples receiving Shona or English predictions
  rather than `Uncertain`.
- Selective performance: model performance on the covered subset; report
  separately from coverage.

## Threshold

Threshold selection is experimental until performed on validation data from
verified data. It must not be selected or tuned on the final test set.
