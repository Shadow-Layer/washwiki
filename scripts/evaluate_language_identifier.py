import argparse
import csv
import json
from pathlib import Path

from joblib import load

from scripts.prepare_language_data import normalize_text


def evaluate_language_identifier(
    model_path: str,
    test_path: str,
    metadata_path: str,
    threshold: float,
    output_path: str,
) -> dict:
    texts = []
    labels = []
    with open(test_path, "r", newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        for row in reader:
            texts.append(normalize_text(row["text"]))
            labels.append(row["label"])
    if not texts:
        raise ValueError(f"No test rows found in {test_path}")

    model = load(model_path)
    predicted = []
    uncertain_count = 0
    for text in texts:
        probabilities = model.predict_proba([text])[0]
        classes = list(model.classes_)
        best_index = max(range(len(probabilities)), key=probabilities.__getitem__)
        if float(probabilities[best_index]) < threshold:
            predicted.append("uncertain")
            uncertain_count += 1
        else:
            predicted.append(classes[best_index])

    report = {
        "test_metrics": {},
        "coverage": (len(texts) - uncertain_count) / len(texts),
        "uncertain_count": uncertain_count,
        "test_count": len(texts),
        "threshold": threshold,
    }
    for label in ("sn", "en"):
        tp = sum(1 for truth, guess in zip(labels, predicted) if truth == label and guess == label)
        fp = sum(1 for truth, guess in zip(labels, predicted) if truth != label and guess == label)
        fn = sum(1 for truth, guess in zip(labels, predicted) if truth == label and guess != label)
        precision = tp / (tp + fp) if tp + fp else 0.0
        recall = tp / (tp + fn) if tp + fn else 0.0
        f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
        report["test_metrics"][label] = {
            "precision": precision,
            "recall": recall,
            "f1": f1,
        }

    metadata = json.loads(Path(metadata_path).read_text(encoding="utf-8"))
    report["metadata"] = metadata
    output = Path(output_path)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description="Evaluate a local language identifier on a held-out test split")
    parser.add_argument("--model", default="models/language_identifier.joblib")
    parser.add_argument("--test", default="data/test.csv")
    parser.add_argument("--metadata", default="models/language_identifier.metadata.json")
    parser.add_argument("--threshold", type=float, default=0.80)
    parser.add_argument("--output", default="models/evaluation.json")
    args = parser.parse_args()
    print(json.dumps(
        evaluate_language_identifier(
            args.model,
            args.test,
            args.metadata,
            args.threshold,
            args.output,
        ),
        indent=2,
    ))


if __name__ == "__main__":
    main()
