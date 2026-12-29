import tempfile
import unittest
from pathlib import Path

from sigma_uw import name_that_persona as n


class NameThatPersonaTests(unittest.TestCase):
    def test_split_depends_only_on_the_id(self):
        a = [n.split_of(f"id-{i}") for i in range(500)]
        b = [n.split_of(f"id-{i}") for i in reversed(range(500))][::-1]
        self.assertEqual(a, b)
        share = a.count("test") / len(a)
        self.assertTrue(0.1 < share < 0.3, share)

    def test_chance_level_is_one_in_eighteen(self):
        self.assertAlmostEqual(n.CHANCE, 1 / 18)

    def test_perfect_and_constant_predictions(self):
        sol = {f"p{i}": n.SEATS[i % 18] for i in range(180)}
        self.assertEqual(n.balanced_accuracy(sol, dict(sol)), 1.0)
        const = {k: "S1" for k in sol}
        self.assertAlmostEqual(n.balanced_accuracy(sol, const), 1 / 18)

    def test_balanced_accuracy_ignores_class_imbalance(self):
        sol = {"a": "S1", "b": "S1", "c": "S1", "d": "S2"}
        always_s1 = {k: "S1" for k in sol}
        self.assertAlmostEqual(n.balanced_accuracy(sol, always_s1), 0.5)  # raw accuracy would be 0.75

    def test_invalid_submissions_are_rejected(self):
        sol = {"a": "S1", "b": "S2"}
        for sub in ({"a": "S1"}, {"a": "S1", "b": "S2", "c": "S1"}, {"a": "S1", "b": "S99"}):
            with self.assertRaises(ValueError):
                n.balanced_accuracy(sol, sub)

    def test_merkle_root_changes_with_any_byte(self):
        base = [b"a", b"b", b"c"]
        self.assertNotEqual(n.merkle_root(base), n.merkle_root([b"a", b"b", b"d"]))
        self.assertEqual(n.merkle_root(base), n.merkle_root(list(base)))
        self.assertEqual(len(n.merkle_root([b"x"])), 64)

    def test_release_is_verifiable_and_detects_tampering(self):
        with tempfile.TemporaryDirectory() as d:
            out = Path(d)
            r = n.run_demo(out)
            self.assertTrue(r["verified"])
            self.assertTrue(r["manifest"]["synthetic_demo"])
            self.assertAlmostEqual(r["sample_submission_balanced_accuracy"], 1 / 18, places=6)
            self.assertGreater(r["baseline_balanced_accuracy"], 0.5)
            (out / "test.csv").write_text((out / "test.csv").read_text(encoding="utf-8") + "x", encoding="utf-8")
            self.assertFalse(n.verify_release(out))

    def test_release_rejects_duplicate_ids_and_unknown_seats(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(ValueError):
                n.make_release([{"id": "a", "seat": "S1", "text": "x"}, {"id": "a", "seat": "S2", "text": "y"}], Path(d), synthetic_demo=True)
            with self.assertRaises(ValueError):
                n.make_release([{"id": "a", "seat": "S19", "text": "x"}], Path(d), synthetic_demo=True)

    def test_demo_is_reproducible(self):
        with tempfile.TemporaryDirectory() as d1, tempfile.TemporaryDirectory() as d2:
            self.assertEqual(n.run_demo(Path(d1))["manifest"]["merkle_root"], n.run_demo(Path(d2))["manifest"]["merkle_root"])


if __name__ == "__main__":
    unittest.main()
