from unittest import TestCase
import numpy as np
from validation import bands, load, metrics, prior_shift


class ScoreTests(TestCase):
    def test_label_and_columns(self):
        x, y = load()
        self.assertEqual(y.sum(), 300)
        self.assertFalse({"age", "personal_status_sex", "credit_risk"} & set(x.columns))

    def test_prior_changes_levels_only(self):
        p = np.array([.1, .2, .3, .8])
        adj = prior_shift(p, .3, .1)
        self.assertAlmostEqual(adj[2], .1)
        self.assertTrue((adj < p).all())
        np.testing.assert_array_equal(adj.argsort(), p.argsort())
        with self.assertRaises(ValueError):
            prior_shift(p, 1, .1)

    def test_direction(self):
        y = np.repeat([0, 1], 5)
        self.assertEqual(metrics(y, y)["ks"], 1)
        self.assertEqual(bands(y, y)[0]["bad"], 2)
