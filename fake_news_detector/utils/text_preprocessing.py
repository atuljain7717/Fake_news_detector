"""
utils/text_preprocessing.py
----------------------------
Shared text-cleaning utilities used by both train.py and detector.py.

Design notes:
- Uses a built-in English stopword list (no NLTK corpus download required,
  so the app works fully offline / behind a firewall).
- Implements a small rule-based lemmatizer (suffix stripping) which is good
  enough for TF-IDF feature normalization without needing WordNet data files.
- All functions are pure and type-hinted for clarity and testability.
"""

from __future__ import annotations

import re
import string
from typing import List

# A compact, well-tested English stopword list (subset of NLTK's list).
STOPWORDS: set[str] = {
    "a", "about", "above", "after", "again", "against", "all", "am", "an", "and",
    "any", "are", "aren't", "as", "at", "be", "because", "been", "before", "being",
    "below", "between", "both", "but", "by", "can", "could", "did", "do", "does",
    "doing", "don't", "down", "during", "each", "few", "for", "from", "further",
    "had", "has", "have", "having", "he", "her", "here", "hers", "herself", "him",
    "himself", "his", "how", "i", "if", "in", "into", "is", "it", "its", "itself",
    "just", "me", "more", "most", "my", "myself", "no", "nor", "not", "now", "of",
    "off", "on", "once", "only", "or", "other", "our", "ours", "ourselves", "out",
    "over", "own", "same", "she", "should", "so", "some", "such", "than", "that",
    "the", "their", "theirs", "them", "themselves", "then", "there", "these",
    "they", "this", "those", "through", "to", "too", "under", "until", "up", "very",
    "was", "we", "were", "what", "when", "where", "which", "while", "who", "whom",
    "why", "will", "with", "would", "you", "your", "yours", "yourself", "yourselves",
}

_PUNCT_TABLE = str.maketrans("", "", string.punctuation)
_URL_RE = re.compile(r"https?://\S+|www\.\S+")
_HTML_RE = re.compile(r"<.*?>")
_NON_ALPHA_RE = re.compile(r"[^a-z\s]")
_MULTI_SPACE_RE = re.compile(r"\s+")

# Simple suffix-stripping rules used as a lightweight lemmatizer.
_LEMMA_RULES: list[tuple[str, str]] = [
    ("ies", "y"), ("sses", "ss"), ("ing", ""), ("edly", ""), ("ed", ""),
    ("ly", ""), ("es", ""), ("s", ""),
]


def lowercase(text: str) -> str:
    """Convert text to lowercase."""
    return text.lower()


def remove_urls_and_html(text: str) -> str:
    """Strip URLs and HTML tags from text."""
    text = _URL_RE.sub(" ", text)
    text = _HTML_RE.sub(" ", text)
    return text


def remove_punctuation(text: str) -> str:
    """Remove punctuation characters from text."""
    return text.translate(_PUNCT_TABLE)


def remove_non_alpha(text: str) -> str:
    """Remove digits and any remaining non-alphabetic characters."""
    return _NON_ALPHA_RE.sub(" ", text)


def remove_stopwords(tokens: List[str]) -> List[str]:
    """Filter out common English stopwords from a list of tokens."""
    return [t for t in tokens if t not in STOPWORDS and len(t) > 1]


def lemmatize_token(token: str) -> str:
    """Apply simple suffix-stripping rules to approximate lemmatization."""
    for suffix, replacement in _LEMMA_RULES:
        if token.endswith(suffix) and len(token) - len(suffix) > 2:
            return token[: -len(suffix)] + replacement
    return token


def lemmatize(tokens: List[str]) -> List[str]:
    """Lemmatize a list of tokens."""
    return [lemmatize_token(t) for t in tokens]


def clean_text(text: str) -> str:
    """
    Full preprocessing pipeline:
    lowercase -> strip URLs/HTML -> remove punctuation -> remove non-alpha
    -> tokenize -> remove stopwords -> lemmatize -> rejoin.
    """
    if not isinstance(text, str):
        return ""
    text = lowercase(text)
    text = remove_urls_and_html(text)
    text = remove_punctuation(text)
    text = remove_non_alpha(text)
    text = _MULTI_SPACE_RE.sub(" ", text).strip()

    tokens = text.split()
    tokens = remove_stopwords(tokens)
    tokens = lemmatize(tokens)
    return " ".join(tokens)


def extract_keywords(text: str, top_n: int = 10) -> List[str]:
    """Return the most frequent non-stopword tokens in a cleaned text."""
    cleaned = clean_text(text)
    tokens = cleaned.split()
    freq: dict[str, int] = {}
    for tok in tokens:
        freq[tok] = freq.get(tok, 0) + 1
    sorted_tokens = sorted(freq.items(), key=lambda kv: kv[1], reverse=True)
    return [tok for tok, _ in sorted_tokens[:top_n]]
