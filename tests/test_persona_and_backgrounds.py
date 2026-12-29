import copy
import json
import shutil
from pathlib import Path

import pytest
from PIL import Image

from sigma_uw import backgrounds, data_check, gifgen

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"


@pytest.fixture
def persona():
    return json.loads((DATA / "persona_fairy_gemyellow.json").read_text(encoding="utf-8"))


@pytest.fixture
def registry():
    return json.loads((DATA / "gif_backgrounds.json").read_text(encoding="utf-8"))


BG_IDS = {"gem_yellow_glow", "honeycomb", "bunting", "candy_spiral"}


def test_shipped_persona_and_registry_pass(persona, registry):
    assert data_check.check_persona(persona, BG_IDS) == []
    assert data_check.check_backgrounds(registry, {"fairy"}) == []


def test_persona_key_follows_the_owners_naming_pattern(persona):
    assert persona["persona_key"] == "botanical_marigold_pippa_a_sneaker"
    assert persona["wig"]["type"] == "ponytail"      # the owner's request: a ponytail-type wig
    assert persona["mood"] == ["cheerful", "playful"]


@pytest.mark.parametrize("path,value,expect", [
    (("persona_key",), "botanical_rose_pippa_a_sneaker", "naming rule"),
    (("race",), "E", "race"),
    (("palette", "honey"), "yellow", "#RRGGBB"),
    (("wig", "base_arc", "weight_map", "crown"), 0.5, "add up to 1.0"),
    (("wig", "theme_bio", "palette"), ["gem_yellow", "neon"], "not in the palette"),
    (("costume", "third_party_marks"), True, "third_party_marks"),
    (("costume", "items", 1, "patch_text"), True, "icons only"),
    (("costume", "items", 0, "original"), False, "original must be true"),
    (("shoes", "stage", "original"), False, "original"),
    (("ui", "buttons"), ["wardrobe"], "ui.buttons"),
    (("gif_backgrounds",), ["gem_yellow_glow", "not_in_registry"], "not in the registry"),
    (("isProvisional",), False, "isProvisional"),
])
def test_persona_rules_catch_each_mistake(persona, path, value, expect):
    p = copy.deepcopy(persona)
    node = p
    for k in path[:-1]:
        node = node[k]
    node[path[-1]] = value
    errors = data_check.check_persona(p, BG_IDS)
    assert any(expect in e for e in errors), errors


@pytest.mark.parametrize("name", sorted(BG_IDS))
def test_each_background_is_drawn_the_same_way_every_time(name):
    fn = backgrounds.BACKGROUNDS[name]
    a, b = fn(), fn()
    assert a.size == (256, 256) and a.mode == "RGB"
    assert a.tobytes() == b.tobytes()


def test_the_four_backgrounds_are_different_pictures():
    hashes = {name: fn().tobytes() for name, fn in backgrounds.BACKGROUNDS.items()}
    assert len(set(hashes.values())) == 4


def test_registry_detects_a_changed_or_missing_file(registry, tmp_path):
    shutil.copytree(ROOT / "assets", tmp_path / "assets")
    assert data_check.check_backgrounds(registry, {"fairy"}, root=tmp_path) == []
    (tmp_path / "assets/backgrounds/honeycomb.png").write_bytes(b"not the same picture")
    (tmp_path / "assets/backgrounds/bunting.png").unlink()
    errors = data_check.check_backgrounds(registry, {"fairy"}, root=tmp_path)
    assert any("honeycomb" in e and "SHA-256" in e for e in errors)
    assert any("bunting" in e and "missing" in e for e in errors)


def test_registry_never_holds_a_key_and_needs_a_known_character(registry):
    r = copy.deepcopy(registry)
    r["api_key_label"] = "sk-anything"
    assert any("api_key_label" in e for e in data_check.check_backgrounds(r, {"fairy"}))
    r = copy.deepcopy(registry)
    r["items"][0]["who"] = "nobody"
    assert any("roster id" in e for e in data_check.check_backgrounds(r, {"fairy"}))


def test_regenerating_writes_a_matching_registry(tmp_path):
    reg = tmp_path / "reg.json"
    assert backgrounds.main(["--out", str(tmp_path / "bg"), "--registry", str(reg)]) == 0
    data = json.loads(reg.read_text(encoding="utf-8"))
    assert [i["id"] for i in data["items"]] == list(backgrounds.BACKGROUNDS)
    assert data["api_key_label"] is None
    assert all(i["who"] == "fairy" and len(i["sha256"]) == 64 for i in data["items"])


def test_a_background_works_with_the_gif_tool(tmp_path):
    subject = tmp_path / "s.png"
    Image.new("RGBA", (120, 120), (40, 90, 220, 255)).save(subject)
    meta = gifgen.make_versions(subject, "On honeycomb", "pulse", "fairy", tmp_path / "out",
                                background=ROOT / "assets/backgrounds/honeycomb.png", size=96)
    assert meta["background_sha256"] is not None
    assert meta["files"]["20s"]["duration_ms"] == 20000
