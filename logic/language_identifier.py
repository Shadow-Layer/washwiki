import os
import math
import unicodedata
from typing import Callable


def normalize_text(text: str) -> str:
    normalized = unicodedata.normalize("NFC", text)
    return " ".join(normalized.split())


def map_model_label(label: object) -> str | None:
    if not isinstance(label, str):
        return None
    lowered = label.strip().lower()
    if lowered in ("sn", "shona"):
        return "shona"
    if lowered in ("en", "english"):
        return "en"
    return None


def is_eligible(text: str) -> bool:
    normalized = normalize_text(text)
    alphabetic_characters = sum(
        1 for character in normalized if character.isalpha()
    )
    word_count = len(normalized.split())
    return alphabetic_characters >= 15 and word_count >= 3


class LanguageIdentifier:
    def __init__(
        self,
        model_path: str | None,
        threshold: float = 0.80,
        model_loader: Callable[[str], object] | None = None,
    ) -> None:
        self.model_path = model_path
        self.threshold = threshold if math.isfinite(threshold) else 0.80
        self._model_loader = model_loader
        self._model = None
        self._load_attempted = False

    @classmethod
    def from_environment(cls) -> "LanguageIdentifier":
        model_path = os.environ.get("WASHWIKI_LANG_ID_MODEL")
        threshold_text = os.environ.get("WASHWIKI_LANG_ID_THRESHOLD", "0.80")
        try:
            threshold = float(threshold_text)
        except (TypeError, ValueError):
            threshold = 0.80
        if threshold < 0.0 or threshold > 1.0:
            threshold = 0.80
        return cls(model_path=model_path, threshold=threshold)

    def _load_model(self) -> bool:
        if self._load_attempted:
            return self._model is not None
        self._load_attempted = True

        if not self.model_path:
            return False

        try:
            loader = self._model_loader
            if loader is None:
                from joblib import load

                loader = load
            self._model = loader(self.model_path)
            return self._model is not None
        except Exception:
            self._model = None
            return False

    def predict(self, text: str) -> dict:
        normalized = normalize_text(text)
        if not is_eligible(normalized):
            return {"status": "uncertain"}
        if not self._load_model():
            return {"status": "uncertain"}

        try:
            probabilities = self._model.predict_proba([normalized])[0]
            classes = getattr(self._model, "classes_", [])
            if len(classes) != len(probabilities):
                return {"status": "uncertain"}

            best_index = max(range(len(probabilities)), key=probabilities.__getitem__)
            confidence = float(probabilities[best_index])
            if confidence < self.threshold:
                return {"status": "uncertain"}

            language = map_model_label(classes[best_index])
            if language is None:
                return {"status": "uncertain"}
            return {"status": language, "language": language}
        except Exception:
            return {"status": "uncertain"}
