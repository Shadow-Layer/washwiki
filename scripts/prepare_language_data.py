import argparse
import csv
import hashlib
import unicodedata
from collections import Counter
from pathlib import Path


LABEL_MAP = {
    "sn": "sn",
    "shona": "sn",
    "en": "en",
    "english": "en",
}


def normalize_text(text: str) -> str:
    return " ".join(unicodedata.normalize("NFC", text).split())


def prepare_language_data(input_path: str, output_dir: str, seed: int = 42) -> dict:
    input_file = Path(input_path)
    output = Path(output_dir)
    output.mkdir(parents=True, exist_ok=True)

    rows = []
    exact_duplicates_removed = 0
    with input_file.open("r", newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        if "text" not in (reader.fieldnames or []) or "label" not in (reader.fieldnames or []):
            raise ValueError("Input CSV must contain text and label columns")

        seen_text = set()
        for row in reader:
            text = normalize_text(row["text"])
            label = LABEL_MAP.get(row["label"].strip().lower())
            if not text or label is None:
                continue
            if text in seen_text:
                exact_duplicates_removed += 1
                continue
            seen_text.add(text)
            rows.append(
                {
                    "text": text,
                    "label": label,
                    "group_id": row.get("group_id") or text,
                }
            )

    if not rows:
        raise ValueError("No valid rows after text and label validation")

    group_labels = {}
    for row in rows:
        group_labels.setdefault(row["group_id"], Counter())[row["label"]] += 1

    groups_by_label = {}
    for group_id, label_counts in group_labels.items():
        dominant_label = label_counts.most_common(1)[0][0]
        groups_by_label.setdefault(dominant_label, set()).add(group_id)

    train_groups = set()
    validation_groups = set()
    test_groups = set()
    for label, label_groups in groups_by_label.items():
        ordered_groups = sorted(
            label_groups,
            key=lambda group: hashlib.sha256(
                f"{seed}:{label}:{group}".encode("utf-8")
            ).hexdigest(),
        )
        train_count = max(1, int(len(ordered_groups) * 0.70))
        validation_count = max(1, int(len(ordered_groups) * 0.15))
        train_groups.update(ordered_groups[:train_count])
        validation_groups.update(
            ordered_groups[train_count:train_count + validation_count]
        )
        test_groups.update(ordered_groups[train_count + validation_count:])

    splits = {"train": [], "validation": [], "test": []}
    for row in rows:
        if row["group_id"] in train_groups:
            split = "train"
        elif row["group_id"] in validation_groups:
            split = "validation"
        else:
            split = "test"
        splits[split].append(row)

    for split_name, split_rows in splits.items():
        with (output / f"{split_name}.csv").open(
            "w", newline="", encoding="utf-8"
        ) as handle:
            writer = csv.DictWriter(handle, fieldnames=["text", "label", "group_id"])
            writer.writeheader()
            writer.writerows(split_rows)

    return {
        "valid_rows": len(rows),
        "exact_duplicates_removed": exact_duplicates_removed,
        "normalized_label_counts": dict(Counter(row["label"] for row in rows)),
        "split_counts": {
            name: len(split_rows) for name, split_rows in splits.items()
        },
        "grouped_by": "group_id" if any(row["group_id"] != row["text"] for row in rows) else "text",
        "seed": seed,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Prepare local language-identification data")
    parser.add_argument("--input", required=True)
    parser.add_argument("--output-dir", required=True)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()
    print(prepare_language_data(args.input, args.output_dir, args.seed))


if __name__ == "__main__":
    main()
