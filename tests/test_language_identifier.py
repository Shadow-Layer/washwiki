import os
import tempfile
import unittest
from unittest.mock import patch

from logic.language_identifier import (
    LanguageIdentifier,
    is_eligible,
    map_model_label,
    normalize_text,
)


class LanguageIdentifierTests(unittest.TestCase):
    def test_normalize_text_is_consistent(self):
        self.assertEqual(
            normalize_text("  Mangwanani,\tndinoda   mvura.\n"),
            "Mangwanani, ndinoda mvura.",
        )

    def test_model_label_mapping_is_explicit(self):
        self.assertEqual(map_model_label("sn"), "shona")
        self.assertEqual(map_model_label("shona"), "shona")
        self.assertEqual(map_model_label("en"), "en")
        self.assertEqual(map_model_label("english"), "en")
        self.assertIsNone(map_model_label("fr"))

    def test_short_message_is_not_eligible(self):
        self.assertFalse(is_eligible("Hello"))
        self.assertFalse(is_eligible("Hello there"))
        self.assertFalse(is_eligible("mvura yemusha"))
        self.assertFalse(is_eligible("A B C"))

    def test_synthetic_pipeline_predicts_label_and_uncertain(self):
        from joblib import dump
        from sklearn.feature_extraction.text import TfidfVectorizer
        from sklearn.linear_model import LogisticRegression
        from sklearn.pipeline import Pipeline

        training_text = [
            "Ndapota bvunza nezvemvura yakachena",
            "Mvura inofanira kubikwa nguva dzose",
            "Geza maoko ako nemvura nesevhisi",
            "Please tell me how to wash hands",
            "Clean water should be boiled before drinking",
            "What should I do about a dirty toilet",
        ]
        training_labels = ["sn", "sn", "sn", "en", "en", "en"]
        pipeline = Pipeline(
            [
                ("tfidf", TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 5))),
                ("classifier", LogisticRegression(random_state=42, max_iter=1000)),
            ]
        )
        pipeline.fit(training_text, training_labels)

        with tempfile.TemporaryDirectory() as temp_dir:
            model_path = os.path.join(temp_dir, "model.joblib")
            dump(pipeline, model_path)
            identifier = LanguageIdentifier(model_path=model_path, threshold=0.99)

            shona_result = identifier.predict(
                "Ndinoda kuziva nzira yekuchenesa mvura"
            )
            english_result = identifier.predict(
                "Please explain how to make the water safe"
            )

        self.assertIn(shona_result["status"], ("shona", "uncertain"))
        self.assertIn(english_result["status"], ("en", "uncertain"))

    def test_configurable_threshold_returns_uncertain(self):
        class HighConfidenceModel:
            classes_ = ["sn", "en"]

            def predict_proba(self, _text):
                return [[0.51, 0.49]]

        identifier = LanguageIdentifier(
            model_path="unused.joblib",
            threshold=0.80,
            model_loader=lambda _path: HighConfidenceModel(),
        )
        self.assertEqual(identifier.predict("This is enough English words")[ "status"], "uncertain")

    def test_missing_model_falls_back_to_uncertain(self):
        identifier = LanguageIdentifier(
            model_path="/definitely/missing/model.joblib",
            threshold=0.80,
        )
        self.assertEqual(
            identifier.predict("Please tell me about washing my hands safely"),
            {"status": "uncertain"},
        )

    def test_nan_threshold_falls_back_to_safe_uncertain(self):
        class LowConfidenceModel:
            classes_ = ["sn", "en"]

            def predict_proba(self, _text):
                return [[0.51, 0.49]]

        identifier = LanguageIdentifier(
            model_path="unused.joblib",
            threshold=float("nan"),
            model_loader=lambda _path: LowConfidenceModel(),
        )
        self.assertEqual(
            identifier.predict("Please explain clean drinking water today"),
            {"status": "uncertain"},
        )

    @patch.dict(
        os.environ,
        {
            "WASHWIKI_LANG_ID_MODEL": "/missing/model.joblib",
            "WASHWIKI_LANG_ID_THRESHOLD": "0.75",
        },
        clear=False,
    )
    def test_from_environment_defaults_safe(self):
        identifier = LanguageIdentifier.from_environment()
        self.assertEqual(identifier.threshold, 0.75)
        self.assertEqual(identifier.predict("A sufficiently long English sentence here"), {"status": "uncertain"})


if __name__ == "__main__":
    unittest.main()
