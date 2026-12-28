from unittest import TestCase
from monitor import connect, ingest


class PanelTests(TestCase):
    def setUp(self):
        self.db = connect()
        self.addCleanup(self.db.close)
        self.db.execute("INSERT INTO loans VALUES(42, 0)")
        self.db.commit()

    def summary(self):
        return self.db.execute("SELECT * FROM six_month").fetchone()

    def test_censoring_and_cure(self):
        ingest(self.db, [(42, m, days, 1) for m, days in enumerate([0, 30, 60, 90, 0], 1)])
        self.assertIsNone(self.summary()[-1])
        ingest(self.db, [(42, 6, 0, 1)])
        self.assertEqual(self.summary(), (0, 1, 1, 1, 1.0))
        self.assertEqual(self.db.execute("SELECT destination FROM rolls WHERE month=4").fetchone(),
                         ("0-29",))

    def test_gap(self):
        ingest(self.db, [(42, m, 0, 1) for m in [1, 3, 4, 5, 6, 7]])
        self.assertEqual(self.summary()[2], 0)
        self.assertFalse(self.db.execute("SELECT 1 FROM rolls WHERE month=1").fetchone())

    def test_correction_and_duplicate(self):
        row = (42, 1, 30, 1)
        self.assertEqual(ingest(self.db, [row, row]), 1)
        self.assertEqual(ingest(self.db, [(42, 1, 0, 2)]), 1)
        self.assertEqual(ingest(self.db, [row]), 0)
        self.assertEqual(self.db.execute("SELECT dpd FROM panel").fetchone()[0], 0)

    def test_atomic_rejection(self):
        for bad in [(42, 0, 0, 1), (42, 1, 30, 1), (81, 2, 0, 1), (42, 2, -1, 1)]:
            with self.assertRaises(ValueError):
                ingest(self.db, [(42, 1, 0, 1), bad])
            self.assertEqual(self.db.execute("SELECT count(*) FROM panel").fetchone()[0], 0)
