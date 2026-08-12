"""
train.py
--------
Trains and compares three classifiers for fake-news detection:
    1. PassiveAggressiveClassifier (preferred)
    2. Logistic Regression
    3. Multinomial Naive Bayes

Pipeline:
    Load Fake.csv / True.csv -> clean & dedupe -> TF-IDF vectorize ->
    train/test split -> cross-validation -> hyperparameter tuning (grid search)
    -> evaluate -> pick best model by F1 score -> save model + vectorizer
    with joblib -> print full metrics report (Accuracy, Precision, Recall,
    F1, Confusion Matrix).

Usage:
    python train.py
"""

from __future__ import annotations

import json
import logging
import os
import time
import warnings
from typing import Any, Dict

warnings.filterwarnings("ignore", category=FutureWarning)

import joblib
import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression, PassiveAggressiveClassifier
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
)
from sklearn.model_selection import GridSearchCV, StratifiedKFold, train_test_split
from sklearn.naive_bayes import MultinomialNB

from utils.text_preprocessing import clean_text

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)
logger = logging.getLogger(__name__)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATASET_DIR = os.path.join(BASE_DIR, "dataset")
MODEL_DIR = os.path.join(BASE_DIR, "model")
os.makedirs(MODEL_DIR, exist_ok=True)

RANDOM_STATE = 42


def load_dataset() -> pd.DataFrame:
    """Load Fake.csv and True.csv, label them, merge, and shuffle."""
    fake_path = os.path.join(DATASET_DIR, "Fake.csv")
    true_path = os.path.join(DATASET_DIR, "True.csv")

    if not (os.path.exists(fake_path) and os.path.exists(true_path)):
        raise FileNotFoundError(
            "Dataset files not found. Place Fake.csv and True.csv inside the "
            "'dataset/' folder. See README.md for download instructions, or run "
            "'python dataset/generate_sample_dataset.py' for a quick offline sample."
        )

    fake_df = pd.read_csv(fake_path)
    true_df = pd.read_csv(true_path)

    fake_df["label"] = 0  # 0 = FAKE
    true_df["label"] = 1  # 1 = REAL

    df = pd.concat([fake_df, true_df], ignore_index=True)

    # Combine title + text for richer features (fall back gracefully if a
    # column is missing in a custom dataset).
    title_col = df["title"] if "title" in df.columns else ""
    text_col = df["text"] if "text" in df.columns else ""
    df["content"] = (title_col.fillna("") + " " + text_col.fillna("")).str.strip()

    df = df[df["content"].str.len() > 0]
    df = df.drop_duplicates(subset=["content"])
    df = df.sample(frac=1, random_state=RANDOM_STATE).reset_index(drop=True)

    logger.info("Loaded dataset: %d rows (after dedup/cleanup)", len(df))
    return df[["content", "label"]]


def preprocess_dataset(df: pd.DataFrame) -> pd.DataFrame:
    """Apply the shared text-cleaning pipeline to every row."""
    logger.info("Cleaning text (lowercase, punctuation, stopwords, lemmatization)...")
    df["clean_content"] = df["content"].apply(clean_text)
    df = df[df["clean_content"].str.len() > 0]
    return df


def build_vectorizer() -> TfidfVectorizer:
    """Create the TF-IDF vectorizer used for all models."""
    return TfidfVectorizer(
        max_features=10_000,
        ngram_range=(1, 2),
        min_df=2,
        max_df=0.9,
        sublinear_tf=True,
    )


def evaluate_model(name: str, model: Any, X_test, y_test) -> Dict[str, Any]:
    """Compute Accuracy, Precision, Recall, F1 and Confusion Matrix for a model."""
    y_pred = model.predict(X_test)
    metrics = {
        "model": name,
        "accuracy": round(float(accuracy_score(y_test, y_pred)) * 100, 2),
        "precision": round(float(precision_score(y_test, y_pred)) * 100, 2),
        "recall": round(float(recall_score(y_test, y_pred)) * 100, 2),
        "f1": round(float(f1_score(y_test, y_pred)) * 100, 2),
        "confusion_matrix": confusion_matrix(y_test, y_pred).tolist(),
    }
    logger.info(
        "%-28s | Acc: %6.2f%% | Prec: %6.2f%% | Recall: %6.2f%% | F1: %6.2f%%",
        name, metrics["accuracy"], metrics["precision"], metrics["recall"], metrics["f1"],
    )
    return metrics


def tune_passive_aggressive(X_train, y_train) -> PassiveAggressiveClassifier:
    """Grid search over PassiveAggressiveClassifier hyperparameters."""
    param_grid = {"C": [0.1, 0.5, 1.0, 2.0], "max_iter": [1000]}
    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=RANDOM_STATE)
    grid = GridSearchCV(
        PassiveAggressiveClassifier(random_state=RANDOM_STATE),
        param_grid, cv=cv, scoring="f1", n_jobs=-1,
    )
    grid.fit(X_train, y_train)
    logger.info("Best PassiveAggressive params: %s (CV F1=%.4f)", grid.best_params_, grid.best_score_)
    return grid.best_estimator_


def tune_logistic_regression(X_train, y_train) -> LogisticRegression:
    """Grid search over Logistic Regression hyperparameters."""
    param_grid = {"C": [0.5, 1.0, 5.0, 10.0]}
    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=RANDOM_STATE)
    grid = GridSearchCV(
        LogisticRegression(max_iter=2000, random_state=RANDOM_STATE),
        param_grid, cv=cv, scoring="f1", n_jobs=-1,
    )
    grid.fit(X_train, y_train)
    logger.info("Best LogisticRegression params: %s (CV F1=%.4f)", grid.best_params_, grid.best_score_)
    return grid.best_estimator_


def tune_naive_bayes(X_train, y_train) -> MultinomialNB:
    """Grid search over Naive Bayes hyperparameters."""
    param_grid = {"alpha": [0.01, 0.1, 0.5, 1.0]}
    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=RANDOM_STATE)
    grid = GridSearchCV(MultinomialNB(), param_grid, cv=cv, scoring="f1", n_jobs=-1)
    grid.fit(X_train, y_train)
    logger.info("Best NaiveBayes params: %s (CV F1=%.4f)", grid.best_params_, grid.best_score_)
    return grid.best_estimator_


def main() -> None:
    start = time.time()

    df = load_dataset()
    df = preprocess_dataset(df)

    X_train_text, X_test_text, y_train, y_test = train_test_split(
        df["clean_content"], df["label"], test_size=0.2,
        random_state=RANDOM_STATE, stratify=df["label"],
    )

    vectorizer = build_vectorizer()
    logger.info("Fitting TF-IDF vectorizer...")
    X_train = vectorizer.fit_transform(X_train_text)
    X_test = vectorizer.transform(X_test_text)

    logger.info("Tuning PassiveAggressiveClassifier...")
    pac = tune_passive_aggressive(X_train, y_train)

    logger.info("Tuning LogisticRegression...")
    logreg = tune_logistic_regression(X_train, y_train)

    logger.info("Tuning MultinomialNB...")
    nb = tune_naive_bayes(X_train, y_train)

    candidates = {
        "PassiveAggressiveClassifier": pac,
        "LogisticRegression": logreg,
        "MultinomialNB": nb,
    }

    results = [evaluate_model(name, model, X_test, y_test) for name, model in candidates.items()]

    # Pick the best model by F1 score; ties broken in favor of PassiveAggressive
    # (the project's preferred algorithm) per requirements.
    best_result = max(
        results,
        key=lambda r: (r["f1"], r["model"] == "PassiveAggressiveClassifier"),
    )
    best_name = best_result["model"]
    best_model = candidates[best_name]

    logger.info("=" * 60)
    logger.info("BEST MODEL: %s (F1 = %.2f%%, Accuracy = %.2f%%)",
                best_name, best_result["f1"], best_result["accuracy"])
    logger.info("=" * 60)

    # Persist model, vectorizer, and metrics report
    joblib.dump(best_model, os.path.join(MODEL_DIR, "fake_news_model.pkl"))
    joblib.dump(vectorizer, os.path.join(MODEL_DIR, "tfidf.pkl"))

    report = {
        "best_model": best_name,
        "trained_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "training_rows": int(len(df)),
        "results": results,
        "training_seconds": round(time.time() - start, 2),
    }
    with open(os.path.join(MODEL_DIR, "metrics.json"), "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)

    logger.info("Model, vectorizer and metrics report saved to /model")
    logger.info("Total training time: %.2fs", report["training_seconds"])


if __name__ == "__main__":
    main()
