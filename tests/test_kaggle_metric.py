import csv
import importlib.util
import unittest
from pathlib import Path

try:
    import pandas as pd
except ImportError:  # the metric needs pandas; the rest of the repository does not
    pd = None

from sigma_uw import name_that_persona as n

ROOT = Path(__file__).resolve().parent.parent


@unittest.skipIf(pd is None, "pandas not installed")
class KaggleMetricTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        spec = importlib.util.spec_from_file_location("kaggle_metric", ROOT / "scripts" / "kaggle_metric_balanced_accuracy.py")
        cls.m = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cls.m)

    def test_matches_the_harness_scorer_on_random_guesses(self):
        import random
        rng = random.Random(3)
        sol = {f"p{i}": n.SEATS[i % 18] for i in range(180)}
        sub = {k: rng.choice(n.SEATS) for k in sol}
        a = self.m.score(pd.DataFrame({"id": list(sol), "seat": list(sol.values())}),
                         pd.DataFrame({"id": list(sub), "seat": list(sub.values())}), "id")
        self.assertAlmostEqual(a, n.balanced_accuracy(sol, sub))

    def test_perfect_and_invalid(self):
        sol = pd.DataFrame({"id": ["a", "b"], "seat": ["S1", "N2"]})
        self.assertEqual(self.m.score(sol, sol.copy(), "id"), 1.0)
        for bad in (pd.DataFrame({"id": ["a"], "seat": ["S1"]}),
                    pd.DataFrame({"id": ["a", "a"], "seat": ["S1", "S1"]}),
                    pd.DataFrame({"id": ["a", "b"], "seat": ["S1", "S99"]})):
            with self.assertRaises(self.m.ParticipantVisibleError):
                self.m.score(sol, bad, "id")

    def test_score_on_the_real_pack_matches(self):
        pack = Path("/home/user/kaggle_pack_v2")
        if not (pack / "release" / "solution.csv").exists():
            self.skipTest("pack not present")
        sol = pd.read_csv(pack / "release" / "solution.csv")
        sub = pd.read_csv(pack / "baseline_submission.csv")
        got = self.m.score(sol, sub, "id")
        want = n.balanced_accuracy(n.read_ids(pack / "release" / "solution.csv", "seat"), n.read_ids(pack / "baseline_submission.csv", "seat"))
        self.assertAlmostEqual(got, want)
        self.assertAlmostEqual(got, 0.386, places=3)


if __name__ == "__main__":
    unittest.main()
