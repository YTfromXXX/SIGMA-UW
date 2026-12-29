import copy
import json
import unittest
from pathlib import Path

from sigma_uw import data_check

ROOT = Path(__file__).resolve().parent.parent
PERSONA = json.loads((ROOT / "data" / "persona_fairy_gemred.json").read_text(encoding="utf-8"))


class GemRedTests(unittest.TestCase):
    def test_persona_passes_the_same_checks_as_gemyellow(self):
        self.assertEqual(data_check.check_persona(PERSONA, set()), [])

    def test_three_skeletons_at_fixed_positions(self):
        models = PERSONA["companions"]["models"]
        self.assertEqual([m["id"] for m in models], ["skeleton_pink", "skeleton_yellow", "skeleton_teal"])
        self.assertEqual([(m["x"], m["y"]) for m in models], [(330, 170), (420, 170), (510, 170)])

    def test_svg_uses_the_same_hardcoded_numbers(self):
        svg = (ROOT / PERSONA["companions"]["composition_asset"]).read_text(encoding="utf-8")
        for m in PERSONA["companions"]["models"]:
            self.assertIn(f'translate({m["x"]} {m["y"]})', svg)

    def test_check_rejects_two_skeletons_or_a_shared_position(self):
        two = copy.deepcopy(PERSONA)
        two["companions"]["models"].pop()
        self.assertTrue(any("exactly 3" in e for e in data_check.check_persona(two, set())))
        same = copy.deepcopy(PERSONA)
        same["companions"]["models"][1]["x"] = same["companions"]["models"][0]["x"]
        same["companions"]["models"][1]["y"] = same["companions"]["models"][0]["y"]
        self.assertTrue(any("share a position" in e for e in data_check.check_persona(same, set())))

    def test_check_rejects_a_missing_asset_and_an_outside_position(self):
        bad = copy.deepcopy(PERSONA)
        bad["companions"]["models"][0]["asset"] = "assets/gemred/nope.svg"
        bad["companions"]["models"][2]["x"] = 9999
        errs = data_check.check_persona(bad, set())
        self.assertTrue(any("asset file not found" in e for e in errs))
        self.assertTrue(any("inside the canvas" in e for e in errs))

    def test_costume_is_covered_and_has_no_third_party_marks(self):
        self.assertIs(PERSONA["costume"]["third_party_marks"], False)
        self.assertIn("knee length", json.dumps(PERSONA["costume"]))


if __name__ == "__main__":
    unittest.main()
