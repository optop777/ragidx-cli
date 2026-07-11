# ragidx-cli

A small keyword index for local notes. `ragidx` walks a directory of
Markdown and text files, stores term frequencies in SQLite, and answers
top-k lookups with a simple TF-IDF score. No embeddings, no network calls.

## Why

Sometimes you just want to know which note mentions a word. This started
as a way to search a folder of DNS notes without opening every file.

## What it does

- Walks `notes/` recursively and reads `.md`, `.txt`, and `.rst` files.
- Lowercases text, drops stopwords and one-letter tokens.
- Stores one row per (term, document) pair in a SQLite file.
- Scores matches with `(1 + log tf) * log(1 + N / df)`.
- Returns the top-k notes as path, title, and score.

Edge cases worth knowing:

- An empty or stopword-only query returns no rows and exit code 1.
- Rebuilding the same database replaces the previous index.
- Files with odd encodings are read with `errors="replace"`.

## Usage

```
python -m ragidx build notes/ --db idx.db
python -m ragidx query "cname alias" --db idx.db --top-k 3
python -m ragidx query "mx" --db idx.db --json
```

Sample output:

```
1. MX records  (1.204)
   mx.txt
```

## Tests

```
python -m unittest discover -s tests
```

## Caveats

No stemming and no phrase queries. Very common words still land in the
index, they just score low against rarer terms.
