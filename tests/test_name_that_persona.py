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



class IntakeTests(unittest.TestCase):
    def _rows(self, per_seat=20):
        return [{"id": f"{s}-{k}", "seat": s, "text": f"{s} writes passage number {k} with enough characters here", "source": "own", "licence": "own"}
                for s in n.SEATS for k in range(per_seat)]

    def test_good_data_passes(self):
        self.assertEqual(n.validate_passages(self._rows()), [])

    def test_missing_source_or_licence_is_refused(self):
        rows = self._rows(); rows[0]["licence"] = " "; rows[1]["source"] = ""
        errs = n.validate_passages(rows)
        self.assertTrue(any("licence is empty" in e for e in errs) and any("source is empty" in e for e in errs))

    def test_short_unknown_duplicate_and_leaky_rows_are_refused(self):
        rows = self._rows()
        rows[0]["text"] = "short"
        rows[1]["seat"] = "S99"
        rows[2]["id"] = rows[3]["id"]
        rows[4]["text"] = rows[5]["text"]; rows[4]["seat"] = "S1"; rows[5]["seat"] = "S2"
        text = "\n".join(n.validate_passages(rows))
        for needle in ("shorter than", "unknown seat", "duplicate id", "appears under 2 seats"):
            self.assertIn(needle, text)

    def test_too_few_per_seat_is_refused(self):
        errs = n.validate_passages(self._rows(per_seat=5))
        self.assertEqual(sum("need at least" in e for e in errs), 18)

    def test_build_from_file_csv_and_jsonl(self):
        import csv as _csv, json as _json
        with tempfile.TemporaryDirectory() as d:
            d = Path(d); rows = self._rows()
            with (d / "p.csv").open("w", newline="", encoding="utf-8") as f:
                w = _csv.DictWriter(f, fieldnames=list(n.REQUIRED_COLUMNS), lineterminator="\n"); w.writeheader(); w.writerows(rows)
            (d / "p.jsonl").write_text("\n".join(_json.dumps(r, ensure_ascii=False) for r in rows), encoding="utf-8")
            m1 = n.build_from_file(d / "p.csv", d / "o1"); m2 = n.build_from_file(d / "p.jsonl", d / "o2")
            self.assertFalse(m1["synthetic_demo"]); self.assertEqual(m1["merkle_root"], m2["merkle_root"])
            self.assertTrue(n.verify_release(d / "o1"))

    def test_build_refuses_and_writes_nothing_when_invalid(self):
        import csv as _csv
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            with (d / "p.csv").open("w", newline="", encoding="utf-8") as f:
                w = _csv.DictWriter(f, fieldnames=list(n.REQUIRED_COLUMNS), lineterminator="\n"); w.writeheader(); w.writerows(self._rows(per_seat=2))
            with self.assertRaises(ValueError):
                n.build_from_file(d / "p.csv", d / "out")
            self.assertFalse((d / "out").exists())

    def test_ai_drafted_data_is_flagged_in_the_manifest(self):
        import csv as _csv
        with tempfile.TemporaryDirectory() as d:
            d = Path(d); rows = self._rows()
            for r in rows: r["licence"] = "requester-owned, AI-drafted"
            with (d / "p.csv").open("w", newline="", encoding="utf-8") as f:
                w = _csv.DictWriter(f, fieldnames=list(n.REQUIRED_COLUMNS), lineterminator="\n"); w.writeheader(); w.writerows(rows)
            m = n.build_from_file(d / "p.csv", d / "o")
            self.assertTrue(m["ai_drafted"]); self.assertIn("style cards", m["note"])


if __name__ == "__main__":
    unittest.main()
