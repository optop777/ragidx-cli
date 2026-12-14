import tempfile
import unittest
from pathlib import Path

from ragidx.cli import main
from ragidx.store import build_index, connect, search
from ragidx.text import iter_note_files, term_counts, tokenize

NOTES = {
    "dns.md": "# DNS records\n\nA records map names to IPv4 addresses.\n",
    "mx.txt": "MX records point mail at a host.\nCNAME records alias names.\n",
    "ignore.pdf": "binary\n",
}


def make_notes(root: Path) -> Path:
    root.mkdir(parents=True, exist_ok=True)
    for name, body in NOTES.items():
        (root / name).write_text(body, encoding="utf-8")
    return root


class TokenizeTest(unittest.TestCase):
    def test_lowercases_and_drops_stopwords(self):
        self.assertEqual(tokenize("The Records of DNS"), ["records", "dns"])

    def test_counts_terms(self):
        self.assertEqual(term_counts(["a", "b", "a"]), {"a": 2, "b": 1})


class IndexTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = make_notes(Path(self.tmp.name) / "notes")
        self.db = Path(self.tmp.name) / "idx.db"

    def tearDown(self):
        self.tmp.cleanup()

    def test_iter_skips_unsupported_files(self):
        names = sorted(p.name for p in iter_note_files(self.root))
        self.assertEqual(names, ["dns.md", "mx.txt"])

    def test_build_reports_counts(self):
        stats = build_index(self.root, self.db)
        self.assertEqual(stats["documents"], 2)
        self.assertGreater(stats["terms"], 0)

    def test_search_ranks_matching_note_first(self):
        build_index(self.root, self.db)
        conn = connect(self.db)
        try:
            hits = search(conn, "mx mail", top_k=2)
        finally:
            conn.close()
        self.assertEqual(hits[0]["path"], "mx.txt")

    def test_search_without_terms_returns_empty(self):
        build_index(self.root, self.db)
        conn = connect(self.db)
        try:
            self.assertEqual(search(conn, "the of"), [])
        finally:
            conn.close()

    def test_rebuild_does_not_duplicate(self):
        build_index(self.root, self.db)
        stats = build_index(self.root, self.db)
        self.assertEqual(stats["documents"], 2)


class CliTest(unittest.TestCase):
    def test_build_then_query(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_notes(Path(tmp) / "notes")
            db = Path(tmp) / "idx.db"
            self.assertEqual(main(["build", str(root), "--db", str(db)]), 0)
            self.assertEqual(main(["query", "cname", "--db", str(db)]), 0)

    def test_missing_db_exits_two(self):
        with tempfile.TemporaryDirectory() as tmp:
            missing = Path(tmp) / "nope.db"
            self.assertEqual(main(["query", "dns", "--db", str(missing)]), 2)

    def test_zero_top_k_is_rejected(self):
        with self.assertRaises(SystemExit):
            main(["query", "dns", "--top-k", "0"])
