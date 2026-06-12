"""Tokenisation helpers for the keyword index."""

from __future__ import annotations

import re
from pathlib import Path

WORD_RE = re.compile(r"[a-z0-9][a-z0-9'-]*")
SUPPORTED_SUFFIXES = {".md", ".txt", ".rst"}
STOPWORDS = frozenset(
    """
    a an and are as at be but by for from has have if in into is it its
    of on or that the their then there these this to was were will with
    """.split()
)


def tokenize(text):
    """Split text into lowercase keyword tokens."""
    tokens = []
    for raw in WORD_RE.findall(text.lower()):
        word = raw.strip("'-'")
        if len(word) < 2 or word in STOPWORDS:
            continue
        tokens.append(word)
    return tokens


def term_counts(tokens):
    """Count how often each token appears."""
    counts = {}
    for token in tokens:
        counts[token] = counts.get(token, 0) + 1
    return counts


def iter_note_files(root):
    """Yield supported note files below *root* in stable order."""
    root = Path(root)
    if not root.exists():
        raise FileNotFoundError(f"notes directory not found: {root}")
    for path in sorted(root.rglob("*")):
        if path.is_file() and path.suffix.lower() in SUPPORTED_SUFFIXES:
            yield path


def read_note(path):
    """Read a note as text, tolerating odd encodings."""
    return Path(path).read_text(encoding="utf-8", errors="replace")


def note_title(path, text):
    """Use the first Markdown heading, or fall back to the file stem."""
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith("# "):
            return stripped[2:].strip() or Path(path).stem
    return Path(path).stem
