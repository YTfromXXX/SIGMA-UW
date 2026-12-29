"""Checks the data files (roster, catalog, persona, GIF backgrounds). Run: python -m sigma_uw.data_check

The catalog check is a deliberate gate: nothing may be marked as listed, priced for real money or
non-simulated until this file is changed on purpose, together with the legal and payment decisions
described in docs/SCOPE_AND_LIMITS.md.
"""
from __future__ import annotations

import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
HEX_RE = re.compile(r"^#[0-9A-Fa-f]{6}$")
ID_RE = re.compile(r"^[a-z][a-z0-9_]{1,31}$")


def check_roster(d: dict) -> list[str]:
    errors = []
    chars = d.get("characters")
    if not isinstance(chars, list) or len(chars) != 6:
        return ["roster must list exactly 6 characters"]
    if sorted(c.get("slot") for c in chars) != [1, 2, 3, 4, 5, 6]:
        errors.append("slots must be 1..6, each used once")
    ids = [c.get("id") for c in chars]
    if len(set(ids)) != 6 or not all(isinstance(i, str) and ID_RE.match(i) for i in ids):
        errors.append("ids must be unique lowercase identifiers")
    for c in chars:
        if c.get("no_affiliation") is not True:
            errors.append(f"{c.get('id')}: no_affiliation must be true")
        if not c.get("name") or not c.get("source") or not c.get("field"):
            errors.append(f"{c.get('id')}: name, source and field are required")
        if c.get("role") not in ("main", "support"):
            errors.append(f"{c.get('id')}: role must be main or support")
    if not d.get("no_affiliation_notice"):
        errors.append("no_affiliation_notice is required")
    if d.get("isProvisional") is not True:
        errors.append("roster must stay isProvisional until the owner confirms it")
    return errors


def check_catalog(d: dict) -> list[str]:
    errors = []
    items = d.get("items")
    if not isinstance(items, list) or not items:
        return ["catalog needs at least one item"]
    ids = [i.get("id") for i in items]
    if len(set(ids)) != len(ids):
        errors.append("item ids must be unique")
    for i in items:
        name = i.get("id")
        if i.get("listing_status") != "draft":
            errors.append(f"{name}: listing_status must be 'draft' (see docs/SCOPE_AND_LIMITS.md)")
        if i.get("real_money") is not False:
            errors.append(f"{name}: real_money must be false")
        if i.get("simulation_only") is not True:
            errors.append(f"{name}: simulation_only must be true")
        price = i.get("price_hint_usd")
        if not isinstance(price, (int, float)) or isinstance(price, bool) or not 0 <= price <= 1:
            errors.append(f"{name}: price_hint_usd must be a number from 0 to 1")
        if "planned_partner" in i and i.get("partner_status") != "not_applied":
            errors.append(f"{name}: a partner may only be marked once an approval exists; keep not_applied until then")
    return errors


def check_backgrounds(d: dict, roster_ids=None, root: Path = ROOT) -> list[str]:
    errors = []
    items = d.get("items")
    if not isinstance(items, list) or not items:
        return ["registry needs at least one background"]
    ids = [i.get("id") for i in items]
    if len(set(ids)) != len(ids):
        errors.append("background ids must be unique")
    if d.get("api_key_label") is not None:
        errors.append("api_key_label must stay null: no key belongs in this repository")
    for i in items:
        name = i.get("id")
        f = root / str(i.get("file", ""))
        if not f.is_file():
            errors.append(f"{name}: file {i.get('file')} is missing")
        elif hashlib.sha256(f.read_bytes()).hexdigest() != i.get("sha256"):
            errors.append(f"{name}: file does not match its registered SHA-256 (regenerate with sigma_uw.backgrounds --registry)")
        if roster_ids is not None and i.get("who") not in roster_ids:
            errors.append(f"{name}: 'who' must be a roster id")
    return errors


def check_companions(c: dict, root: Path = ROOT) -> list[str]:
    """Hard-coded companion models: exactly three, fixed positions inside the canvas, original assets that exist."""
    errors = []
    if c.get("hardcoded") is not True:
        errors.append("companions.hardcoded must be true (positions are fixed on purpose)")
    if c.get("third_party_marks") is not False or c.get("original") is not True:
        errors.append("companions must be original with third_party_marks false")
    w, h = c.get("layout", {}).get("canvas", [0, 0])
    models = c.get("models", [])
    if len(models) != 3:
        errors.append(f"companions.models must hold exactly 3 models (found {len(models)})")
    if len({m.get("id") for m in models}) != len(models):
        errors.append("companion model ids must be distinct")
    if len({(m.get("x"), m.get("y")) for m in models}) != len(models):
        errors.append("companion models must not share a position")
    for m in models:
        if not (isinstance(m.get("x"), int) and isinstance(m.get("y"), int) and 0 <= m["x"] <= w and 0 <= m["y"] <= h):
            errors.append(f"companion {m.get('id')}: x and y must be integers inside the canvas")
        if not (root / m.get("asset", "missing")).is_file():
            errors.append(f"companion {m.get('id')}: asset file not found")
    if not (root / c.get("composition_asset", "missing")).is_file():
        errors.append("companions.composition_asset not found")
    return errors


def check_persona(d: dict, background_ids=None) -> list[str]:
    errors = []
    if d.get("isProvisional") is not True:
        errors.append("persona must stay isProvisional until the owner confirms it")
    try:
        key = f"botanical_{d['botanical']['seed_name']}_{d['persona_name'].lower()}_{d['race'].lower()}_{d['shoes']['default']['kind']}"
    except (KeyError, AttributeError):
        return errors + ["botanical.seed_name, persona_name, race and shoes.default.kind are required"]
    if d.get("persona_key") != key:
        errors.append(f"persona_key must follow the naming rule: expected {key}")
    if d.get("race") not in ("A", "B", "C", "D"):
        errors.append("race must be A, B, C or D")
    pal = d.get("palette", {})
    if not pal or not all(isinstance(v, str) and HEX_RE.match(v) for v in pal.values()):
        errors.append("palette values must be #RRGGBB")
    wig = d.get("wig", {})
    for section in ("theme_bio", "base_arc", "fit_fas"):
        if not wig.get(section):
            errors.append(f"wig.{section} is required (BIO, ARC, FAS)")
    for c in wig.get("theme_bio", {}).get("palette", []):
        if c not in pal:
            errors.append(f"wig palette colour {c!r} is not in the palette")
    weights = wig.get("base_arc", {}).get("weight_map", {})
    if not weights or abs(sum(weights.values()) - 1.0) > 1e-6:
        errors.append("wig.base_arc.weight_map must add up to 1.0")
    costume = d.get("costume", {})
    if costume.get("third_party_marks") is not False:
        errors.append("costume.third_party_marks must be false")
    for item in costume.get("items", []):
        if item.get("original") is not True:
            errors.append(f"costume item {item.get('slot')}: original must be true")
        if item.get("patches") is not None and item.get("patch_text") is not False:
            errors.append(f"costume item {item.get('slot')}: patches must be icons only (patch_text false)")
    for shoe in d.get("shoes", {}).values():
        if shoe.get("original") is not True:
            errors.append("every shoe must be original")
    if sorted(d.get("ui", {}).get("buttons", [])) != ["heel_rack", "wardrobe"]:
        errors.append("ui.buttons must be wardrobe and heel_rack")
    comp = d.get("companions")
    if comp is not None:
        errors += check_companions(comp)
    if background_ids is not None:
        for b in d.get("gif_backgrounds", []):
            if b not in background_ids:
                errors.append(f"gif_backgrounds: {b!r} is not in the registry")
    return errors


def main() -> int:
    problems = []
    loaded = {}
    for fname in ("roster.json", "catalog.json", "persona_fairy_gemyellow.json", "persona_fairy_gemred.json", "gif_backgrounds.json"):
        try:
            loaded[fname] = json.loads((DATA / fname).read_text(encoding="utf-8"))
        except (OSError, ValueError) as e:
            problems.append(f"{fname}: cannot read ({e})")
    roster_ids = {c["id"] for c in loaded.get("roster.json", {}).get("characters", []) if "id" in c}
    bg_ids = {i["id"] for i in loaded.get("gif_backgrounds.json", {}).get("items", []) if "id" in i}
    checks = (
        ("roster.json", lambda d: check_roster(d)),
        ("catalog.json", lambda d: check_catalog(d)),
        ("gif_backgrounds.json", lambda d: check_backgrounds(d, roster_ids)),
        ("persona_fairy_gemyellow.json", lambda d: check_persona(d, bg_ids)),
        ("persona_fairy_gemred.json", lambda d: check_persona(d, bg_ids)),
    )
    for fname, check in checks:
        if fname in loaded:
            problems += [f"{fname}: {m}" for m in check(loaded[fname])]
    for p in problems:
        print("ERROR", p, file=sys.stderr)
    print("data check:", "FAILED" if problems else "ok")
    return 1 if problems else 0


if __name__ == "__main__":
    raise SystemExit(main())
