import argparse
import csv
import importlib.metadata
import json
from datetime import UTC, datetime
from pathlib import Path

from joblib import dump
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline

from scripts.prepare_language_data import normalize_text


def _read_csv(path: str) -> tuple[list[str], list[str]]:
    texts = []
    labels = []
    with open(path, "r", newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        for row in reader:
            texts.append(normalize_text(row["text"]))
            labels.append(row["label"])
    if not texts:
        raise ValueError(f"No training rows found in {path}")
    return texts, labels


def package_version(name: str) -> str:
    try:
        return importlib.metadata.version(name)
    except importlib.metadata.PackageNotFoundError:
        return "not-installed"


def train_language_identifier(
    data_dir: str,
    model_path: str,
    metadata_path: str,
    threshold: float = 0.80,
    seed: int = 42,
) -> dict:
    train_text, train_labels = _read_csv(str(Path(data_dir) / "train.csv"))
    validation_text, validation_labels = _read_csv(
        str(Path(data_dir) / "validation.csv")
    )

    pipeline = Pipeline(
        [
            (
                "tfidf",
                TfidfVectorizer(
                    analyzer="char_wb",
                    ngram_range=(2, 5),
                    lowercase=True,
                    sublinear_tf=True,
                ),
            ),
            (
                "classifier",
                LogisticRegression(
                    random_state=seed,
                    max_iter=1000,
                    solver="lbfgs",
                ),
            ),
        ]
    )
    pipeline.fit(train_text, train_labels)

    model_file = Path(model_path)
    model_file.parent.mkdir(parents=True, exist_ok=True)
    dump(pipeline, model_file)

    metadata = {
        "dataset": {
            "name": "Not yet selected/verified",
            "url": None,
            "exact_revision": None,
            "licence": "Unknown",
            "rights_status": "PENDING - do not redistribute or train until verified",
        },
        "training_timestamp": datetime.now(UTC).isoformat().replace("+00:00", "Z"),
        "split_strategy": "deterministic group-aware hash; 70% train, 15% validation, 15% test",
        "random_seed": seed,
        "class_mapping": {"sn": "shona", "en": "en"},
        "package_versions": {
            "scikit-learn": package_version("scikit-learn"),
            "joblib": package_version("joblib"),
        },
        "model_configuration": {
            "pipeline": "char-wb TF-IDF + LogisticRegression",
            "ngram_range": [2, 5],
            "lowercase": True,
            "sublinear_tf": True,
            "solver": "lbfgs",
            "max_iter": 1000,
        },
        "threshold": threshold,
        "threshold_selection": {
            "method": "validation-only; experimental threshold",
            "validation_rows": len(validation_text),
            "validated_labels": len(set(validation_labels)),
        },
    }
    metadata_file = Path(metadata_path)
    metadata_file.parent.mkdir(parents=True, exist_ok=True)
    metadata_file.write_text(json.dumps(metadata, indent=2), encoding="utf-8")
    return metadata


def main() -> None:
    parser = argparse.ArgumentParser(description="Train a local WashWiki language identifier")
    parser.add_argument("--data-dir", default="data")
    parser.add_argument("--model", default="models/language_identifier.joblib")
    parser.add_argument("--metadata", default="models/language_identifier.metadata.json")
    parser.add_argument("--threshold", type=float, default=0.80)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()
    print(json.dumps(
        train_language_identifier(
            args.data_dir,
            args.model,
            args.metadata,
            args.threshold,
            args.seed,
        ),
        indent=2,
    ))


if __name__ == "__main__":
    main()
