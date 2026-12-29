"""Cross-check every score against the per-run flags and original input."""
import csv
import unittest
from collections import defaultdict
from itertools import product

import numpy as np

from experiment import DELAYS, METHODS, OUT, ROOT, TASKS, TYPES, prior_medians


def read(path):
    with path.open(newline="") as file:
        return list(csv.DictReader(file))


class TestStudy(unittest.TestCase):
    def test_history_is_causal(self):
        # Unsorted rows and an interleaved second machine.
        times = np.array([99, 1, 2, 3, 4, 5, 12, 10])
        previous = prior_medians(times, list("aaaaaaba"), [6, 1, 2, 3, 4, 5, 1, 7])
        np.testing.assert_allclose(previous, [3] + [np.nan]*6 + [4])

    def test_partition_and_metrics(self):
        source = read(ROOT / "runs.csv")
        results = read(OUT / "scores.csv")
        self.assertEqual(len(source), 22270)
        self.assertEqual(len(results), 2016)
        machines = {}
        counts = defaultdict(lambda: [0, 0, 0, 0])
        for task in TASKS:
            predictions = read(OUT / f"{task}_predictions.csv")
            original = [r for r in source if r["task"] == task]
            self.assertEqual(len(predictions), 11135)
            self.assertEqual(len(original), len(predictions))
            by_node = {}
            for r, raw in zip(predictions, original):
                self.assertEqual(raw, {key: r[key] for key in raw})
                node, family, fold = r["node"], r["hardware"], r["fold"]
                self.assertIn(family, TYPES)
                self.assertIn(fold, ("0", "1", "2", "3", "4"))
                self.assertEqual(by_node.setdefault(node, (family, fold)), (family, fold))
                for method in METHODS:
                    flags = [int(r[f"{method} +{d}%"]) for d in DELAYS]
                    self.assertTrue(set(flags) <= {0, 1})
                    if "forest" not in method:
                        self.assertEqual(flags, sorted(flags))
                    quiet = 1 - flags[0]
                    for delay, flag in zip(DELAYS, flags):
                        for group, k in product([family, "all"], [fold, "all"]):
                            c = counts[task, method, group, k, str(delay)]
                            c[0] += 1
                            c[1] += flag
                            c[2] += quiet
                            c[3] += flag * quiet
            self.assertEqual(len(by_node), 505)
            if machines:
                self.assertEqual(machines, by_node)
            machines = by_node
        for row in results:
            key = tuple(row[k] for k in ("task", "method", "hardware", "fold", "delay"))
            actual = counts.pop(key)
            runs, flags, quiet, new = actual
            self.assertEqual(actual, [int(row[k]) for k in ("runs", "flags", "quiet", "new_flags")])
            self.assertAlmostEqual(float(row["pct"]), 100 * flags / runs, delta=0.000051)
            self.assertAlmostEqual(float(row["new_pct"]), 100 * new / quiet, delta=0.000051)
        self.assertFalse(counts)


if __name__ == "__main__":
    unittest.main(verbosity=2)
