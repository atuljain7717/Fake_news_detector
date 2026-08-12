"""
detector.py
-----------
Fake News Detection model loader and prediction engine.
"""

from __future__ import annotations

import logging
import os
import re
from typing import Any, Dict

import joblib


# ============================================================
# PATHS
# ============================================================

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

MODEL_DIR = os.path.join(BASE_DIR, "model")

MODEL_PATH = os.path.join(
    MODEL_DIR,
    "fake_news_model.pkl"
)

VECTORIZER_PATH = os.path.join(
    MODEL_DIR,
    "tfidf.pkl"
)


# ============================================================
# LOGGING
# ============================================================

logger = logging.getLogger(__name__)


# ============================================================
# TEXT PREPROCESSING
# ============================================================

def clean_text(text: Any) -> str:
    """
    Clean article text before sending it to the TF-IDF vectorizer.

    Never returns None.
    """

    if text is None:
        return ""

    if not isinstance(text, str):
        text = str(text)

    text = text.lower()

    # Remove URLs
    text = re.sub(
        r"https?://\S+|www\.\S+",
        " ",
        text
    )

    # Remove email addresses
    text = re.sub(
        r"\S+@\S+",
        " ",
        text
    )

    # Keep letters, numbers and spaces
    text = re.sub(
        r"[^a-z0-9\s]",
        " ",
        text
    )

    # Remove extra spaces
    text = re.sub(
        r"\s+",
        " ",
        text
    )

    return text.strip()


# ============================================================
# FAKE NEWS DETECTOR
# ============================================================

class FakeNewsDetector:
    """
    Loads the trained classifier and TF-IDF vectorizer.
    """

    def __init__(
        self,
        model_path: str = MODEL_PATH,
        vectorizer_path: str = VECTORIZER_PATH,
    ) -> None:

        self.model_path = model_path
        self.vectorizer_path = vectorizer_path

        self.model = None
        self.vectorizer = None

        self.ready = False
        self.error = None

        self._load()

    # ========================================================
    # LOAD MODEL
    # ========================================================

    def _load(self) -> None:
        """
        Load the trained model and TF-IDF vectorizer.
        """

        try:

            logger.info(
                "Loading Fake News Detector..."
            )

            # Check model file
            if not os.path.exists(self.model_path):

                raise FileNotFoundError(
                    f"Model file not found: {self.model_path}"
                )

            # Check vectorizer file
            if not os.path.exists(self.vectorizer_path):

                raise FileNotFoundError(
                    f"TF-IDF vectorizer not found: "
                    f"{self.vectorizer_path}"
                )

            # Load model
            self.model = joblib.load(
                self.model_path
            )

            logger.info(
                "Model loaded successfully: %s",
                self.model_path
            )

            # Load vectorizer
            self.vectorizer = joblib.load(
                self.vectorizer_path
            )

            logger.info(
                "TF-IDF vectorizer loaded successfully: %s",
                self.vectorizer_path
            )

            # Validate loaded objects
            if self.model is None:

                raise RuntimeError(
                    "Loaded model is None."
                )

            if self.vectorizer is None:

                raise RuntimeError(
                    "Loaded vectorizer is None."
                )

            self.ready = True
            self.error = None

            logger.info(
                "Fake News Detector is READY."
            )

        except Exception as exc:

            self.model = None
            self.vectorizer = None
            self.ready = False
            self.error = str(exc)

            logger.exception(
                "Failed to load Fake News Detector."
            )

    # ========================================================
    # STATUS
    # ========================================================

    def is_ready(self) -> bool:
        """
        Return True when both model and vectorizer are loaded.
        """

        return (
            self.ready
            and self.model is not None
            and self.vectorizer is not None
        )

    # ========================================================
    # PREDICTION
    # ========================================================

    def predict(
        self,
        text: str
    ) -> Dict[str, Any]:
        """
        Predict whether an article is FAKE or REAL.
        """

        # ----------------------------------------------------
        # Check model
        # ----------------------------------------------------

        if not self.is_ready():

            raise RuntimeError(
                "The AI model is not ready. "
                f"{self.error or 'Please check the model files.'}"
            )

        # ----------------------------------------------------
        # Validate input
        # ----------------------------------------------------

        if text is None:

            raise ValueError(
                "Article text cannot be empty."
            )

        if not isinstance(text, str):

            text = str(text)

        text = text.strip()

        if not text:

            raise ValueError(
                "Article text cannot be empty."
            )

        # ----------------------------------------------------
        # Clean text
        # ----------------------------------------------------

        cleaned = clean_text(text)

        if not cleaned:

            raise ValueError(
                "Article text contains no usable content."
            )

        # ----------------------------------------------------
        # TF-IDF transformation
        # ----------------------------------------------------

        try:

            features = self.vectorizer.transform(
                [cleaned]
            )

        except Exception as exc:

            logger.exception(
                "TF-IDF transformation failed."
            )

            raise RuntimeError(
                f"Unable to process article text: {exc}"
            ) from exc

        # ----------------------------------------------------
        # Model prediction
        # ----------------------------------------------------

        try:

            prediction = self.model.predict(
                features
            )[0]

        except Exception as exc:

            logger.exception(
                "Model prediction failed."
            )

            raise RuntimeError(
                f"Unable to make prediction: {exc}"
            ) from exc

        # ----------------------------------------------------
        # Format label
        # ----------------------------------------------------

        label = self._format_label(
            prediction
        )

        # ----------------------------------------------------
        # Confidence
        # ----------------------------------------------------

        confidence = self._get_confidence(
            features
        )

        # ----------------------------------------------------
        # Additional information
        # ----------------------------------------------------

        word_count = len(
            cleaned.split()
        )

        suspicious_words = self._find_suspicious_words(
            cleaned
        )

        keywords = self._extract_keywords(
            cleaned
        )

        # ----------------------------------------------------
        # Final result
        # ----------------------------------------------------

        result = {
            "label": label,
            "confidence": round(
                confidence,
                2
            ),
            "prediction": str(
                prediction
            ),
            "word_count": word_count,
            "suspicious_words": suspicious_words,
            "keywords": keywords,
            "model_name": self.model.__class__.__name__,
        }

        logger.info(
            "Prediction: %s | Confidence: %.2f",
            label,
            confidence
        )

        return result

    # ========================================================
    # FORMAT LABEL
    # ========================================================

    @staticmethod
    def _format_label(
        prediction: Any
    ) -> str:
        """
        Convert different model output formats into
        FAKE / REAL.
        """

        value = str(
            prediction
        ).strip().lower()

        # Fake labels
        if value in {
            "fake",
            "0",
            "false",
            "f",
        }:

            return "FAKE"

        # Real labels
        if value in {
            "real",
            "1",
            "true",
            "r",
        }:

            return "REAL"

        # Text containing fake
        if "fake" in value:

            return "FAKE"

        # Text containing real
        if "real" in value:

            return "REAL"

        # Unknown label
        return str(
            prediction
        ).upper()

    # ========================================================
    # CONFIDENCE
    # ========================================================

    def _get_confidence(
        self,
        features: Any
    ) -> float:
        """
        Get prediction confidence.

        Uses predict_proba when available.
        Falls back to decision_function when possible.
        """

        # ----------------------------------------------------
        # predict_proba
        # ----------------------------------------------------

        if hasattr(
            self.model,
            "predict_proba"
        ):

            try:

                probabilities = (
                    self.model.predict_proba(
                        features
                    )
                )

                confidence = float(
                    max(
                        probabilities[0]
                    )
                )

                return confidence * 100.0

            except Exception:

                logger.warning(
                    "predict_proba() failed.",
                    exc_info=True
                )

        # ----------------------------------------------------
        # decision_function
        # ----------------------------------------------------

        if hasattr(
            self.model,
            "decision_function"
        ):

            try:

                scores = (
                    self.model.decision_function(
                        features
                    )
                )

                if hasattr(
                    scores,
                    "__len__"
                ):

                    score = float(
                        abs(
                            scores[0]
                        )
                    )

                else:

                    score = float(
                        abs(scores)
                    )

                confidence = (
                    50.0
                    + min(
                        score * 10.0,
                        50.0
                    )
                )

                return confidence

            except Exception:

                logger.warning(
                    "decision_function() failed.",
                    exc_info=True
                )

        # ----------------------------------------------------
        # No confidence available
        # ----------------------------------------------------

        return 0.0

    # ========================================================
    # SUSPICIOUS WORDS
    # ========================================================

    @staticmethod
    def _find_suspicious_words(
        text: str
    ) -> list[str]:
        """
        Find common sensational/misleading words.
        """

        suspicious = {
            "shocking",
            "breaking",
            "urgent",
            "secret",
            "banned",
            "exposed",
            "unbelievable",
            "scandal",
            "conspiracy",
            "miracle",
            "destroy",
            "warning",
            "government",
            "doctors",
            "scientists",
            "click",
            "share",
            "viral",
            "truth",
            "hidden",
        }

        words = set(
            text.lower().split()
        )

        found = [
            word
            for word in suspicious
            if word in words
        ]

        return found[:10]

    # ========================================================
    # KEYWORDS
    # ========================================================

    @staticmethod
    def _extract_keywords(
        text: str
    ) -> list[str]:
        """
        Extract simple keywords from article text.
        """

        stop_words = {
            "the",
            "and",
            "that",
            "this",
            "with",
            "from",
            "have",
            "were",
            "they",
            "their",
            "there",
            "which",
            "about",
            "would",
            "could",
            "should",
            "into",
            "after",
            "before",
            "while",
            "where",
            "when",
            "what",
            "will",
            "been",
            "being",
            "than",
            "then",
            "also",
            "said",
            "more",
            "some",
            "such",
            "only",
            "over",
            "under",
            "your",
            "you",
            "for",
            "are",
            "was",
            "is",
            "of",
            "to",
            "in",
            "on",
            "a",
            "an",
            "as",
            "by",
            "it",
            "or",
        }

        words = re.findall(
            r"\b[a-z]{4,}\b",
            text.lower()
        )

        keywords = []

        for word in words:

            if word not in stop_words and word not in keywords:

                keywords.append(word)

            if len(keywords) >= 8:

                break

        return keywords


# ============================================================
# GLOBAL DETECTOR INSTANCE
# ============================================================

detector = FakeNewsDetector()


# ============================================================
# SIMPLE TEST
# ============================================================

if __name__ == "__main__":

    print("=" * 60)
    print("FAKE NEWS DETECTOR")
    print("=" * 60)

    print(
        f"Model path:      {MODEL_PATH}"
    )

    print(
        f"Vectorizer path: {VECTORIZER_PATH}"
    )

    print(
        f"Detector ready:  {detector.is_ready()}"
    )

    if detector.error:

        print(
            f"Error: {detector.error}"
        )

    print("=" * 60)

    if detector.is_ready():

        test_text = (
            "The city council approved a new public "
            "transportation budget after a public meeting "
            "on Tuesday."
        )

        try:

            result = detector.predict(
                test_text
            )

            print(
                "Test prediction:"
            )

            print(
                result
            )

        except Exception as exc:

            print(
                f"Prediction error: {exc}"
            )