import copy
import json
from pathlib import Path

import pytest

from sigma_uw import data_check

DATA = Path(__file__).resolve().parent.parent / "data"


@pytest.fixture
def roster():
    return json.loads((DATA / "roster.json").read_text(encoding="utf-8"))


@pytest.fixture
def catalog():
    return json.loads((DATA / "catalog.json").read_text(encoding="utf-8"))


def test_shipped_data_passes():
    assert data_check.main() == 0


def test_roster_needs_exactly_six_distinct_slots(roster):
    assert data_check.check_roster(roster) == []
    r = copy.deepcopy(roster)
    r["characters"].pop()
    assert data_check.check_roster(r)
    r = copy.deepcopy(roster)
    r["characters"][5]["slot"] = 1
    assert any("slots" in e for e in data_check.check_roster(r))


def test_roster_requires_the_no_affiliation_flag(roster):
    r = copy.deepcopy(roster)
    r["characters"][2]["no_affiliation"] = False
    assert any("no_affiliation" in e for e in data_check.check_roster(r))


@pytest.mark.parametrize("field,value", [
    ("listing_status", "live"), ("real_money", True), ("simulation_only", False),
    ("price_hint_usd", 5), ("price_hint_usd", True), ("partner_status", "approved"),
])
def test_catalog_gate_blocks_going_live_by_accident(catalog, field, value):
    c = copy.deepcopy(catalog)
    c["items"][0][field] = value
    assert data_check.check_catalog(c), f"changing {field} to {value!r} must be refused"


def test_catalog_ids_are_unique(catalog):
    c = copy.deepcopy(catalog)
    c["items"][1]["id"] = c["items"][0]["id"]
    assert any("unique" in e for e in data_check.check_catalog(c))
