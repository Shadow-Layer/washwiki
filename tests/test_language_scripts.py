import csv
import os
import tempfile
import unittest

from scripts.prepare_language_data import prepare_language_data
from scripts.train_language_identifier import train_language_identifier
from scripts.evaluate_language_identifier import evaluate_language_identifier


class LanguageScriptTests(unittest.TestCase):
    def test_prepare_removes_duplicates_and_keeps_split_separate(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            input_path = os.path.join(temp_dir, "input.csv")
            with open(input_path, "w", newline="", encoding="utf-8") as handle:
                writer = csv.DictWriter(handle, fieldnames=["text", "label", "group_id"])
                writer.writeheader()
                rows = [
                    {"text": "Ndinoda mvura yakachena", "label": "sn", "group_id": "a"},
                    {"text": "Mvura yakachena inofanira kubikwa", "label": "Shona", "group_id": "b"},
                    {"text": "I need clean water for drinking", "label": "en", "group_id": "c"},
                    {"text": "Clean drinking water is important", "label": "English", "group_id": "d"},
                    {"text": "Ndinoda mvura yakachena", "label": "sn", "group_id": "a"},
                ]
                writer.writerows(rows)

            report = prepare_language_data(input_path, temp_dir, seed=42)

            self.assertEqual(report["exact_duplicates_removed"], 1)
            self.assertEqual(report["normalized_label_counts"]["sn"], 2)
            self.assertEqual(report["normalized_label_counts"]["en"], 2)
            for split in ("train", "validation", "test"):
                self.assertTrue(os.path.exists(os.path.join(temp_dir, f"{split}.csv")))

    def test_synthetic_training_and_evaluation_are_reproducible(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            input_path = os.path.join(temp_dir, "input.csv")
            with open(input_path, "w", newline="", encoding="utf-8") as handle:
                writer = csv.DictWriter(handle, fieldnames=["text", "label", "group_id"])
                writer.writeheader()
                writer.writerows(
                    [
                        {"text": f"Ndinoda mvura yakachena {i}", "label": "sn", "group_id": f"s{i}"}
                        for i in range(8)
                    ]
                    + [
                        {"text": f"I need clean drinking water today {i}", "label": "en", "group_id": f"e{i}"}
                        for i in range(8)
                    ]
                )

            prepare_language_data(input_path, temp_dir, seed=42)
            model_path = os.path.join(temp_dir, "model.joblib")
            metadata_path = os.path.join(temp_dir, "metadata.json")
            metadata = train_language_identifier(
                temp_dir,
                model_path,
                metadata_path,
                threshold=0.60,
                seed=42,
            )

            report = evaluate_language_identifier(
                model_path,
                os.path.join(temp_dir, "test.csv"),
                metadata_path,
                threshold=0.60,
                output_path=os.path.join(temp_dir, "evaluation.json"),
            )

            self.assertEqual(metadata["class_mapping"], {"sn": "shona", "en": "en"})
            self.assertIn("training_timestamp", metadata)
            self.assertIn("dataset", metadata)
            self.assertIn("test_metrics", report)
            self.assertIn("coverage", report)


if __name__ == "__main__":
    unittest.main()
