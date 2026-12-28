from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

import pandas as pd

from reconcile import FIELDS, generate, read_feed, reconcile


class MatchingTests(TestCase):
    def setUp(self):
        work = TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.root = Path(work.name)

    def test_all_paths_and_retries(self):
        generate(self.root, 100)
        left = self.root / "ledger.parquet"
        right = self.root / "bank.parquet"
        result = reconcile(left, right).set_index("ref")
        self.assertEqual(len(read_feed(left)), 101)
        self.assertEqual(result.loc["p0", "status"], "fully_reversed")
        self.assertEqual(result.loc["p1", "status"], "ledger_only")
        self.assertEqual(result.loc["p2", "status"], "multiple_transfers")
        self.assertEqual(result.loc["p2", "delta"], 0)
        self.assertEqual(result.loc["p3", "delta"], -50)
        self.assertEqual(result.loc["external", "status"], "bank_only")
        self.assertEqual((result.status == "matched").sum(), 96)

    def test_reject_conflicts_and_floats(self):
        path = self.root / "bad.parquet"
        for rows in [[("x", "a", 10), ("x", "a", 20)], [("a", "b", 2.5)], [("", "b", 10)]]:
            pd.DataFrame(rows, columns=FIELDS).to_parquet(path, index=False)
            with self.assertRaises(ValueError):
                read_feed(path)
