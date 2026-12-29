"""Name That Persona: a Kaggle-style benchmark harness (working title, DRAFT).

Task: name the seat (S1..S10 herbs, N1..N8 flowers) that wrote an unlabelled passage. Metric: balanced accuracy
(macro recall over seats). Chance level: 1/18. Split: fixed by a hash of the passage id.
Release: SHA-256 per file and a Merkle root over the files.

This module holds the harness only. The repository has NO real passages per seat yet, so the
only data it can build is a synthetic demo set. A score on that set checks the pipeline; it is
not a result about any model or person. It is separate from, and uses no data of, any Kaggle
competition.

Run:  python -m sigma_uw.name_that_persona demo OUT_DIR
      python -m sigma_uw.name_that_persona build PASSAGES.csv OUT_DIR   (real data; refuses on any problem)
"""
from __future__ import annotations

import csv
import hashlib
import json
import math
import random
import sys
from collections import Counter, defaultdict
from pathlib import Path

SEATS = [f"S{i}" for i in range(1, 11)] + [f"N{i}" for i in range(1, 9)]  # S1-S10 herbs, N1-N8 flowers (banquet/personas.json)
CHANCE = 1 / len(SEATS)
SPLIT_SALT = "name-that-persona/1"
TEST_ONE_IN = 5  # about 20 % of passages go to the test set


def split_of(passage_id: str) -> str:
    """Fixed split: depends only on the id and the salt, never on order or on a random seed."""
    h = int(hashlib.sha256(f"{SPLIT_SALT}:{passage_id}".encode()).hexdigest()[:8], 16)
    return "test" if h % TEST_ONE_IN == 0 else "train"


def merkle_root(leaves: list[bytes]) -> str:
    """SHA-256 Merkle root. An odd node is paired with itself."""
    if not leaves:
        raise ValueError("no leaves")
    level = [hashlib.sha256(x).digest() for x in leaves]
    while len(level) > 1:
        if len(level) % 2:
            level.append(level[-1])
        level = [hashlib.sha256(level[i] + level[i + 1]).digest() for i in range(0, len(level), 2)]
    return level[0].hex()


def balanced_accuracy(solution: dict[str, str], submission: dict[str, str]) -> float:
    """Macro recall over the seats that occur in the solution. Raises on an invalid submission."""
    missing = sorted(set(solution) - set(submission))
    extra = sorted(set(submission) - set(solution))
    if missing:
        raise ValueError(f"submission lacks {len(missing)} ids, e.g. {missing[:3]}")
    if extra:
        raise ValueError(f"submission has {len(extra)} unknown ids, e.g. {extra[:3]}")
    bad = sorted({s for s in submission.values() if s not in SEATS})
    if bad:
        raise ValueError(f"unknown seats in submission: {bad[:3]}")
    hit, total = Counter(), Counter()
    for pid, true_seat in solution.items():
        total[true_seat] += 1
        hit[true_seat] += submission[pid] == true_seat
    return sum(hit[s] / total[s] for s in total) / len(total)


def _write_csv(path: Path, header: list[str], rows: list[list[str]]) -> None:
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(header)
        w.writerows(rows)


def make_release(passages: list[dict], out: Path, *, synthetic_demo: bool) -> dict:
    """passages: [{"id","seat","text"}]. Writes train.csv, test.csv, sample_submission.csv,
    solution.csv (keep private) and MANIFEST.json (public files only, with the Merkle root)."""
    out.mkdir(parents=True, exist_ok=True)
    ids = [p["id"] for p in passages]
    if len(set(ids)) != len(ids):
        raise ValueError("passage ids must be unique")
    bad = sorted({p["seat"] for p in passages} - set(SEATS))
    if bad:
        raise ValueError(f"unknown seats: {bad[:3]}")
    train = sorted((p for p in passages if split_of(p["id"]) == "train"), key=lambda p: p["id"])
    test = sorted((p for p in passages if split_of(p["id"]) == "test"), key=lambda p: p["id"])
    _write_csv(out / "train.csv", ["id", "text", "seat"], [[p["id"], p["text"], p["seat"]] for p in train])
    _write_csv(out / "test.csv", ["id", "text"], [[p["id"], p["text"]] for p in test])
    _write_csv(out / "sample_submission.csv", ["id", "seat"], [[p["id"], SEATS[0]] for p in test])
    _write_csv(out / "solution.csv", ["id", "seat"], [[p["id"], p["seat"]] for p in test])
    public = ["sample_submission.csv", "test.csv", "train.csv"]
    files = {n: hashlib.sha256((out / n).read_bytes()).hexdigest() for n in public}
    manifest = {
        "format": "name-that-persona-release/1", "isProvisional": True, "synthetic_demo": synthetic_demo,
        "seats": len(SEATS), "chance_level": CHANCE, "metric": "balanced_accuracy",
        "split": {"salt": SPLIT_SALT, "test_one_in": TEST_ONE_IN},
        "rows": {"train": len(train), "test": len(test)},
        "files_sha256": files,
        "merkle_root": merkle_root([(out / n).read_bytes() for n in public]),
        "note": "Pipeline check only." if synthetic_demo else "Real release.",
    }
    (out / "MANIFEST.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return manifest


def verify_release(out: Path) -> bool:
    m = json.loads((out / "MANIFEST.json").read_text(encoding="utf-8"))
    names = sorted(m["files_sha256"])
    if any(hashlib.sha256((out / n).read_bytes()).hexdigest() != m["files_sha256"][n] for n in names):
        return False
    return merkle_root([(out / n).read_bytes() for n in names]) == m["merkle_root"]


def read_ids(path: Path, col: str) -> dict[str, str]:
    with path.open(encoding="utf-8", newline="") as f:
        return {r["id"]: r[col] for r in csv.DictReader(f)}


# ---- baseline: character 1-3 gram centroids, cosine similarity, standard library only ----
def _grams(text: str) -> Counter:
    c = Counter()
    for n in (1, 2, 3):
        for i in range(len(text) - n + 1):
            c[text[i:i + n]] += 1
    return c


def _cos(a: Counter, b: Counter, nb: float) -> float:
    na = math.sqrt(sum(v * v for v in a.values())) or 1.0
    return sum(v * b.get(k, 0) for k, v in a.items()) / (na * (nb or 1.0))


def baseline_predict(train: list[tuple[str, str]], test_texts: dict[str, str]) -> dict[str, str]:
    cent: dict[str, Counter] = defaultdict(Counter)
    for text, seat in train:
        cent[seat].update(_grams(text))
    norms = {s: math.sqrt(sum(v * v for v in c.values())) for s, c in cent.items()}
    return {pid: max(sorted(cent), key=lambda s: _cos(_grams(t), cent[s], norms[s])) for pid, t in test_texts.items()}


# ---- synthetic demo data (made up on the spot; says nothing about any real persona) ----
_WORDS = ["lamp", "river", "stone", "paper", "wire", "glass", "salt", "moss", "bell", "thread", "ember", "tide"]


def synthetic_passages(per_seat: int = 40, seed: int = 7) -> list[dict]:
    rng = random.Random(seed)
    out = []
    for si, seat in enumerate(SEATS):
        own = [f"{_WORDS[(si + k) % len(_WORDS)]}{si}" for k in range(3)]  # a fake per-seat habit
        for k in range(per_seat):
            toks = [rng.choice(_WORDS) for _ in range(8)] + [rng.choice(own) for _ in range(2)]
            rng.shuffle(toks)
            out.append({"id": f"{seat}-{k:03d}", "seat": seat, "text": " ".join(toks)})
    return out


def run_demo(out: Path) -> dict:
    m = make_release(synthetic_passages(), out, synthetic_demo=True)
    train = [(r["text"], r["seat"]) for r in csv.DictReader((out / "train.csv").open(encoding="utf-8"))]
    texts = read_ids(out / "test.csv", "text")
    solution = read_ids(out / "solution.csv", "seat")
    pred = baseline_predict(train, texts)
    return {"manifest": m, "baseline_balanced_accuracy": balanced_accuracy(solution, pred),
            "sample_submission_balanced_accuracy": balanced_accuracy(solution, read_ids(out / "sample_submission.csv", "seat")),
            "verified": verify_release(out), "meaning": "pipeline check on SYNTHETIC data; not a result"}


# ---- real data intake: validate first, build only when everything passes ----
REQUIRED_COLUMNS = ("id", "seat", "text", "source", "licence")


def load_passages(path: Path) -> list[dict]:
    """Read a .csv or .jsonl file with the columns id, seat, text, source, licence."""
    path = Path(path)
    if path.suffix == ".jsonl":
        rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    elif path.suffix == ".csv":
        with path.open(encoding="utf-8", newline="") as f:
            rows = list(csv.DictReader(f))
    else:
        raise ValueError("use a .csv or .jsonl file")
    return [{k: (str(r.get(k, "")) if r.get(k) is not None else "") for k in REQUIRED_COLUMNS} for r in rows]


def validate_passages(rows: list[dict], *, min_per_seat: int = 20, min_chars: int = 30) -> list[str]:
    """Return every problem found (an empty list means the data may be released)."""
    errors = []
    for i, r in enumerate(rows, 1):
        tag = f"row {i} ({r.get('id') or 'no id'})"
        for col in REQUIRED_COLUMNS:
            if not r.get(col, "").strip():
                errors.append(f"{tag}: {col} is empty (source and licence are required)")
        if r.get("seat") and r["seat"] not in SEATS:
            errors.append(f"{tag}: unknown seat {r['seat']!r}")
        if r.get("text") and len(r["text"].strip()) < min_chars:
            errors.append(f"{tag}: text is shorter than {min_chars} characters")
    ids = Counter(r["id"] for r in rows if r.get("id"))
    errors += [f"duplicate id {k!r}" for k, v in ids.items() if v > 1]
    by_text = defaultdict(set)
    for r in rows:
        if r.get("text") and r.get("seat"):
            by_text[r["text"].strip()].add(r["seat"])
    errors += [f"the same text appears under {len(v)} seats: {r[:20]!r}" for r, v in by_text.items() if len(v) > 1]
    per = Counter(r["seat"] for r in rows if r.get("seat") in SEATS)
    errors += [f"seat {s} has {per.get(s, 0)} passages (need at least {min_per_seat})" for s in SEATS if per.get(s, 0) < min_per_seat]
    return errors


def build_from_file(path: Path, out: Path, *, min_per_seat: int = 20) -> dict:
    rows = load_passages(path)
    errors = validate_passages(rows, min_per_seat=min_per_seat)
    if errors:
        raise ValueError("not released, %d problem(s):\n- " % len(errors) + "\n- ".join(errors[:30]))
    m = make_release([{"id": r["id"], "seat": r["seat"], "text": r["text"]} for r in rows], out, synthetic_demo=False)
    m["licences"] = dict(Counter(r["licence"] for r in rows))
    if any(w in (r["licence"] + r["source"]).lower() for r in rows for w in ("ai-drafted", "ai-written")):
        m["ai_drafted"] = True
        m["note"] = "AI-written passages: a score here measures how well the AI separated its own voices, not any real writer."
    (out / "MANIFEST.json").write_text(json.dumps(m, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return m


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "demo":
        r = run_demo(Path(sys.argv[2]))
        print(json.dumps({k: v for k, v in r.items() if k != "manifest"}, indent=2))
        print("merkle_root:", r["manifest"]["merkle_root"])
    elif len(sys.argv) == 4 and sys.argv[1] == "build":
        try:
            r = build_from_file(Path(sys.argv[2]), Path(sys.argv[3]))
        except ValueError as e:
            print(e, file=sys.stderr)
            raise SystemExit(1)
        print("released:", r["rows"], "merkle_root:", r["merkle_root"])
    else:
        print(__doc__)
        raise SystemExit(2)
