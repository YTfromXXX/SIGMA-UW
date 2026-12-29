"""Writes data/name_that_persona/passages_ai_drafted.csv: 25 short passages per seat (450 rows).

These are DRAFTED BY AN AI from hand-written per-seat style cards (opener, sentence ending,
favourite words) and shared sentence frames. They say nothing about any real writer. Anyone
who scores on them is measuring these style cards. Source and licence columns say so.
"""
import csv
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from sigma_uw.name_that_persona import SEATS  # noqa: E402

# seat: (opener, ending attached to "もの", favourite words)
CARDS = {
    "S1": ("ええと、", "でしょう。", ["思い出", "祈り"]), "S2": ("ふむ。", "じゃ。", ["知恵", "古い本"]),
    "S3": ("よっしゃ!", "だぜ!", ["鍋", "湯気"]), "S4": ("ほんの少し、", "ですね。", ["時計", "秒針"]),
    "S5": ("ふわぁ、", "かな。", ["川", "昼寝"]), "S6": ("あら、", "だわ。", ["毛布", "暖炉"]),
    "S7": ("まあ、", "ですのよ。", ["金色", "刺繍"]), "S8": ("はいはい、", "ですよ!", ["お皿", "彩り"]),
    "S9": ("さて、", "だなぁ。", ["追い風", "旅"]), "S10": ("いやいや、", "でしょ?", ["氷", "涼しさ"]),
    "N1": ("わぁ、", "ですぅ。", ["春", "綿毛"]), "N2": ("そっと、", "かもしれません。", ["夕暮れ", "紫"]),
    "N3": ("せーの、", "だよー!", ["柑橘", "朝"]), "N4": ("ひらり、", "ですわね。", ["花びら", "風の道"]),
    "N5": ("ねぇ、", "なの。", ["種", "やわらかさ"]), "N6": ("しーっ、", "よ…", ["秘密", "小さな箱"]),
    "N7": ("ごきげんよう、", "ですの。", ["棘", "気高さ"]), "N8": ("夜更けに、", "ね。", ["月明かり", "香り"]),
}
TOPICS = ["本", "道", "鍵", "水", "手紙", "光", "木", "風", "星", "扉"]
ADJ = ["大切な", "ふしぎな", "身近な", "遠くにある", "静かな", "にぎやかな", "小さな", "ひらかれた"]
SOURCE = "ai-drafted (style-card generator in scripts/make_ai_drafted_passages.py, written by Claude)"
LICENCE = "requester-owned, AI-drafted (no third-party text)"


def main(per_seat: int = 25) -> None:
    assert set(CARDS) == set(SEATS)
    rng = random.Random(20261229)
    rows, seen = [], set()
    for seat in SEATS:
        opener, end, words = CARDS[seat]
        k = 0
        while k < per_seat:
            t, a, w = rng.choice(TOPICS), rng.choice(ADJ), rng.choice(words)
            first = f"{t}は{a}もの{end}"
            if rng.random() > 0.2:
                first = opener + first
            second = rng.choice([f"{w}のそばで、{rng.choice(TOPICS)}をひらく。", f"{w}みたいな{rng.choice(TOPICS)}を、見つけたい。", f"{rng.choice(TOPICS)}のことを、{w}に話す。"]) if rng.random() > 0.15 else f"{rng.choice(TOPICS)}の話をしよう。"
            third = f"{rng.choice(TOPICS)}は{rng.choice(ADJ)}もの{end}"
            text = first + second + third
            if text in seen or len(text) < 34:
                continue
            seen.add(text)
            rows.append({"id": f"{seat}-{k:03d}", "seat": seat, "text": text, "source": SOURCE, "licence": LICENCE})
            k += 1
    out = ROOT / "data" / "name_that_persona" / "passages_ai_drafted.csv"
    with out.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["id", "seat", "text", "source", "licence"], lineterminator="\n")
        w.writeheader(); w.writerows(rows)
    print("wrote", out.relative_to(ROOT), len(rows), "rows")


if __name__ == "__main__":
    main()
