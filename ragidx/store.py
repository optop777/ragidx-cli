"""SQLite storage and scoring for the keyword index."""

from __future__ import annotations

import math
import sqlite3
from pathlib import Path

from .text import iter_note_files, note_title, read_note, term_counts, tokenize

SCHEMA = """
CREATE TABLE IF NOT EXISTS documents (
    doc_id INTEGER PRIMARY KEY,
    path TEXT NOT NULL UNIQUE,
    title TEXT NOT NULL,
    n_terms INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS postings (
    term TEXT NOT NULL,
    doc_id INTEGER NOT NULL,
    tf INTEGER NOT NULL,
    PRIMARY KEY (term, doc_id)
);
CREATE INDEX IF NOT EXISTS postings_term_idx ON postings(term);
"""


def connect(db_path):
    """Open a connection with row access by name."""
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def create_schema(conn):
    conn.executescript(SCHEMA)
    conn.commit()


def reset(conn):
    """Drop any previous index so rebuilds stay idempotent."""
    conn.executescript(
        "DROP TABLE IF EXISTS postings;"
        "DROP TABLE IF EXISTS documents;"
    )
    create_schema(conn)


def _insert_document(conn, rel_path, title, counts):
    cursor = conn.execute(
        "INSERT INTO documents (path, title, n_terms) VALUES (?, ?, ?)",
        (rel_path, title, sum(counts.values())),
    )
    doc_id = cursor.lastrowid
    rows = [(term, doc_id, tf) for term, tf in sorted(counts.items())]
    conn.executemany("INSERT INTO postings (term, doc_id, tf) VALUES (?, ?, ?)", rows)


def build_index(root, db_path, conn=None):
    """Index every supported note under *root* into *db_path*."""
    root = Path(root)
    if not root.exists():
        raise FileNotFoundError(f"notes directory not found: {root}")
    own_conn = conn is None
    conn = conn or connect(db_path)
    documents = 0
    terms = set()
    try:
        reset(conn)
        for path in iter_note_files(root):
            text = read_note(path)
            counts = term_counts(tokenize(text))
            if not counts:
                continue
            rel_path = path.relative_to(root).as_posix()
            _insert_document(conn, rel_path, note_title(path, text), counts)
            terms.update(counts)
            documents += 1
        conn.commit()
    finally:
        if own_conn:
            conn.close()
    return {"documents": documents, "terms": len(terms)}


def search(conn, query, top_k=5):
    """Return the best matching documents for a free-text query."""
    tokens = tokenize(query)
    if not tokens:
        return []
    total = conn.execute("SELECT COUNT(*) FROM documents").fetchone()[0]
    if not total:
        return []
    scores = {}
    for term in sorted(set(tokens)):
        rows = conn.execute(
            "SELECT doc_id, tf FROM postings WHERE term = ?", (term,)
        ).fetchall()
        if not rows:
            continue
        idf = math.log(1 + total / len(rows))
        for row in rows:
            weight = (1 + math.log(row["tf"])) * idf
            scores[row["doc_id"]] = scores.get(row["doc_id"], 0.0) + weight
    ranked = sorted(scores.items(), key=lambda item: (-item[1], item[0]))[:top_k]
    results = []
    for doc_id, score in ranked:
        row = conn.execute(
            "SELECT path, title FROM documents WHERE doc_id = ?", (doc_id,)
        ).fetchone()
        results.append(
            {"path": row["path"], "title": row["title"], "score": round(score, 4)}
        )
    return results
