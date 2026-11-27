from __future__ import annotations

import re


def clean_text(text: str) -> str:
    """Normalise extracted text without altering substantive wording."""
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = "".join(char for char in text if char == "\n" or char == "\t" or ord(char) >= 32)
    text = re.sub(r"-\n(?=[a-z])", "", text)  # de-hyphenate line breaks
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def normalise_for_comparison(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip().lower()
