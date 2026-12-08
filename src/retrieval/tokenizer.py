"""Deterministic English tokenization; preserves negation, numbers and articles."""
import re
import unicodedata


def tokenize(text):
    if not isinstance(text, str):
        raise ValueError("text must be a string")
    return re.findall(r"[a-z]+(?:'[a-z]+)?|\d+(?:\.\d+)?",
                      unicodedata.normalize("NFKC", text).lower().replace("’", "'"))
