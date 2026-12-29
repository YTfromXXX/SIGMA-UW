"""Original, procedurally drawn GIF backgrounds (the "GIF background set").

Nothing here comes from a photo or from third-party art: every picture is drawn by code from plain colours and
shapes, so it is safe to publish. The same call always draws the same picture (no randomness).

    python -m sigma_uw.backgrounds --out assets/backgrounds       # writes the four PNG files

Use one with the GIF tool:  python -m sigma_uw.gifgen --image subject.png --title "..." --background assets/backgrounds/honeycomb.png
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageOps

SIZE = 256
# "gemYellow" is the owner's colour name; these values are a provisional reading of it.
GEM_YELLOW = (247, 201, 72)
HONEY = (232, 163, 23)
CREAM = (255, 244, 214)
LEAF = (107, 170, 74)
PINK = (240, 140, 170)
TEAL = (70, 180, 170)
ORANGE = (240, 120, 40)


def _lerp(a, b, t):
    return tuple(round(a[i] + (b[i] - a[i]) * t) for i in range(3))


def gem_yellow_glow(size: int = SIZE) -> Image.Image:
    """Soft radial glow: pale gem yellow in the middle, honey at the edges."""
    ramp = Image.radial_gradient("L").resize((size, size))
    return ImageOps.colorize(ramp, black=(255, 236, 150), white=HONEY).convert("RGB")


def honeycomb(size: int = SIZE, cell: int = 28) -> Image.Image:
    """Hexagon tiling in two honey tones with cream outlines."""
    img = Image.new("RGB", (size, size), HONEY)
    d = ImageDraw.Draw(img)
    h = cell * math.sqrt(3) / 2
    row = 0
    y = -h
    while y < size + h:
        x = -cell * (1.5 if row % 2 else 0.0)
        col = 0
        while x < size + cell * 2:
            cx, cy = x + cell, y + h
            pts = [(cx + cell * math.cos(math.radians(60 * k)), cy + cell * math.sin(math.radians(60 * k))) for k in range(6)]
            tone = _lerp(GEM_YELLOW, HONEY, ((row + col) % 3) / 2)
            d.polygon(pts, fill=tone, outline=CREAM)
            x += cell * 3
            col += 1
        y += h
        row += 1
    return img


def bunting(size: int = SIZE) -> Image.Image:
    """A festival string of plain triangular flags over a soft sky."""
    img = Image.new("RGB", (size, size))
    d = ImageDraw.Draw(img)
    for y in range(size):
        d.line([(0, y), (size, y)], fill=_lerp((255, 247, 224), (250, 214, 120), y / (size - 1)))
    colours = [GEM_YELLOW, PINK, TEAL, CREAM, ORANGE]
    flags = 9
    for i in range(flags):
        t0, t1 = i / flags, (i + 1) / flags
        x0, x1 = t0 * size, t1 * size
        sag = lambda t: 0.16 * size * math.sin(math.pi * t) + 0.06 * size      # a hanging string
        p0, p1 = (x0, sag(t0)), (x1, sag(t1))
        d.line([p0, p1], fill=(120, 90, 40), width=2)
        mid = ((x0 + x1) / 2, (sag(t0) + sag(t1)) / 2 + 0.17 * size)
        d.polygon([p0, p1, mid], fill=colours[i % len(colours)], outline=(120, 90, 40))
    return img


def candy_spiral(size: int = SIZE, arms: int = 6) -> Image.Image:
    """Candy-swirl rays in gem yellow and cream."""
    img = Image.new("RGB", (size, size))
    px = img.load()
    c = (size - 1) / 2
    for y in range(size):
        for x in range(size):
            dx, dy = x - c, y - c
            r = math.hypot(dx, dy)
            turn = math.atan2(dy, dx) / (2 * math.pi) * arms + r / (size * 0.18)
            px[x, y] = GEM_YELLOW if (turn % 1.0) < 0.5 else CREAM
    return img


BACKGROUNDS = {
    "gem_yellow_glow": gem_yellow_glow,
    "honeycomb": honeycomb,
    "bunting": bunting,
    "candy_spiral": candy_spiral,
}
TAGS = {
    "gem_yellow_glow": ["glow", "calm"],
    "honeycomb": ["honey", "pattern"],
    "bunting": ["festival", "party"],
    "candy_spiral": ["candy", "spiral"],
}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--registry", type=Path, help="also write the registry JSON (ids, tags, who, SHA-256 of each file)")
    ap.add_argument("--who", default="fairy", help="character the set belongs to")
    a = ap.parse_args(argv)
    a.out.mkdir(parents=True, exist_ok=True)
    entries = []
    for name, fn in BACKGROUNDS.items():
        path = a.out / f"{name}.png"
        fn().save(path, optimize=True)
        print("wrote", path)
        entries.append({"id": name, "file": f"assets/backgrounds/{name}.png", "who": a.who, "tags": TAGS[name],
                        "size": SIZE, "generator": f"sigma_uw.backgrounds:{fn.__name__}",
                        "sha256": hashlib.sha256(path.read_bytes()).hexdigest()})
    if a.registry:
        registry = {"format": "gif-backgrounds/1", "isProvisional": True,
                    "note": "Original, code-drawn backgrounds (no photo or third-party art). 'API_Key' in the owner's notes is read as a name slot: no key is ever stored here.",
                    "api_key_label": None, "items": entries}
        a.registry.write_text(json.dumps(registry, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print("wrote", a.registry)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
