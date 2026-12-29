"""Checks data/roster.json and data/catalog.json. Run: python -m sigma_uw.data_check

The catalog check is a deliberate gate: nothing may be marked as listed, priced for real money or
non-simulated until this file is changed on purpose, together with the legal and payment decisions
described in docs/SCOPE_AND_LIMITS.md.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / "data"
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


def main() -> int:
    problems = []
    for fname, check in (("roster.json", check_roster), ("catalog.json", check_catalog)):
        try:
            data = json.loads((DATA / fname).read_text(encoding="utf-8"))
        except (OSError, ValueError) as e:
            problems.append(f"{fname}: cannot read ({e})")
            continue
        problems += [f"{fname}: {m}" for m in check(data)]
    for p in problems:
        print("ERROR", p, file=sys.stderr)
    print("data check:", "FAILED" if problems else "ok")
    return 1 if problems else 0


if __name__ == "__main__":
    raise SystemExit(main())
