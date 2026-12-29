"""Looping GIFs from one still image: a 5-second and a 20-second version, every version kept and tagged.

    python -m sigma_uw.gifgen --image subject.png --title "Luna-6 swim" --motion float --out out

What it does
  * The subject (a PNG/JPEG; transparency is kept, so a cut-out silhouette works best) moves over a
    background: a plain colour, or a picture given with --background (the "GIF background set").
  * Five motion presets: float, pulse, sway, orbit, glow. All of them are periodic with a 5-second period,
    so the 5 s clip loops once and the 20 s clip loops four times, and both loop seamlessly.
  * Nothing is overwritten: every run writes out/<title-slug>/vNNN/{5s.gif,20s.gif,meta.json} and adds the
    version to out/index.json, with tags  title:<slug>  silhouette:<name>  motion:<name>.
  * meta.json keeps the SHA-256 of the source image (never the image itself, never its path).

Use only art you own or have licensed: the tool does not check rights.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import re
import sys
import tempfile
from pathlib import Path

from PIL import Image, ImageEnhance

FPS = 10
SHORT_S, LONG_S, PERIOD_S = 5, 20, 5
MOTIONS = ("float", "pulse", "sway", "orbit", "glow")
MAX_PIXELS = 25_000_000          # refuse absurdly large inputs before decoding them
PALETTE_COLOURS = 64


def slugify(title: str) -> str:
    """Safe folder name from any title. Non-ASCII titles get a short hash so they stay distinct."""
    clean = "".join(ch for ch in title if ch.isprintable()).strip()
    if not clean or len(clean) > 80:
        raise ValueError("title must be 1-80 printable characters")
    ascii_part = re.sub(r"[^a-z0-9]+", "-", clean.lower()).strip("-")
    if clean.isascii() and ascii_part:
        return ascii_part
    return f"{ascii_part or 'title'}-{hashlib.sha1(clean.encode('utf-8')).hexdigest()[:6]}"


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _open_checked(path: Path) -> Image.Image:
    with Image.open(path) as probe:
        w, h = probe.size
    if w * h > MAX_PIXELS:
        raise ValueError(f"{path.name}: {w}x{h} is too large (limit {MAX_PIXELS:,} pixels)")
    img = Image.open(path)
    img.load()
    return img


def load_subject(path: Path, size: int) -> Image.Image:
    """The subject fitted inside a size x size transparent canvas (about 70% of it), centred."""
    img = _open_checked(path).convert("RGBA")
    box = int(size * 0.7)
    scale = min(box / img.width, box / img.height)
    img = img.resize((max(1, round(img.width * scale)), max(1, round(img.height * scale))), Image.LANCZOS)
    canvas = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    canvas.paste(img, ((size - img.width) // 2, (size - img.height) // 2))
    return canvas


def load_background(path: Path | None, size: int, colour: str) -> Image.Image:
    if path is None:
        return Image.new("RGBA", (size, size), colour)
    img = _open_checked(path).convert("RGB")
    scale = max(size / img.width, size / img.height)          # cover, then centre-crop
    img = img.resize((max(size, round(img.width * scale)), max(size, round(img.height * scale))), Image.LANCZOS)
    left, top = (img.width - size) // 2, (img.height - size) // 2
    return img.crop((left, top, left + size, top + size)).convert("RGBA")


def render(subject: Image.Image, background: Image.Image, motion: str, phase: float, slow_phase: float) -> Image.Image:
    """One frame. `phase` is the position inside the 5 s period (0..1); `slow_phase` is 0..1 over the whole clip."""
    size = subject.width
    theta = 2 * math.pi * phase
    dx = dy = 0.0
    scale, angle, bright = 1.0, 0.0, 1.0
    if motion == "float":
        dy = -0.06 * size * math.sin(theta)
    elif motion == "pulse":
        scale = 1 + 0.05 * math.sin(theta)
    elif motion == "sway":
        dx = 0.05 * size * math.sin(theta)
        angle = 4.0 * math.sin(theta)
    elif motion == "orbit":
        dx, dy = 0.05 * size * math.cos(theta), 0.05 * size * math.sin(theta)
    elif motion == "glow":
        bright = 1 + 0.25 * math.sin(theta)
    else:
        raise ValueError(f"unknown motion {motion!r}; choose from {MOTIONS}")
    # Round away float noise (sin(2*pi) is -2e-16, not 0) so a full period reproduces the first frame exactly.
    angle, scale, bright = round(angle, 6), round(scale, 6), round(bright, 6)

    layer = subject
    if bright != 1.0:
        rgb = ImageEnhance.Brightness(subject.convert("RGB")).enhance(bright)
        layer = rgb.convert("RGBA")
        layer.putalpha(subject.getchannel("A"))
    if angle:
        layer = layer.rotate(angle, resample=Image.BICUBIC)
    if scale != 1.0:
        n = max(1, round(size * scale))
        scaled = layer.resize((n, n), Image.BICUBIC)
        canvas = Image.new("RGBA", (size, size), (0, 0, 0, 0))
        canvas.paste(scaled, ((size - n) // 2, (size - n) // 2))
        layer = canvas
    if dx or dy:
        moved = Image.new("RGBA", (size, size), (0, 0, 0, 0))
        moved.paste(layer, (round(dx), round(dy)))
        layer = moved

    bg = background
    slow = 1 + 0.08 * math.sin(2 * math.pi * slow_phase)          # the background breathes once per clip
    if abs(slow - 1) > 1e-9:
        bg = ImageEnhance.Brightness(background.convert("RGB")).enhance(slow).convert("RGBA")
    return Image.alpha_composite(bg, layer)


def make_gif(subject: Image.Image, background: Image.Image, motion: str, seconds: int, out: Path) -> dict:
    n = seconds * FPS
    frames = []
    for i in range(n):
        phase = (i / FPS / PERIOD_S) % 1.0
        frame = render(subject, background, motion, phase, i / n).convert("RGB")
        frames.append(frame.quantize(colors=PALETTE_COLOURS, method=Image.MEDIANCUT))
    frames[0].save(out, save_all=True, append_images=frames[1:], duration=int(1000 / FPS), loop=0, optimize=False)
    # Pillow stores runs of identical frames as one frame with a longer duration, so the stored count can be
    # lower than the rendered count; the total duration is what must stay exact.
    with Image.open(out) as check:
        stored = check.n_frames
        total = 0
        for k in range(stored):
            check.seek(k)
            total += check.info.get("duration", 0)
    return {"frames_rendered": n, "frames_stored": stored, "duration_ms": total,
            "bytes": out.stat().st_size, "sha256": sha256_file(out)}


def next_version(folder: Path) -> int:
    found = [int(p.name[1:]) for p in folder.glob("v[0-9][0-9][0-9]") if p.is_dir()]
    return max(found, default=0) + 1


def _atomic_write_json(path: Path, data: dict) -> None:
    fd, tmp = tempfile.mkstemp(dir=path.parent, suffix=".tmp")
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2, sort_keys=True)
        f.write("\n")
    os.chmod(tmp, 0o644)  # mkstemp creates 0600; these files are meant to be read by other tools
    os.replace(tmp, path)


def make_versions(image: Path, title: str, motion: str, silhouette: str, out_dir: Path,
                  background: Path | None = None, size: int = 256, bg_colour: str = "#0b1a5e") -> dict:
    if motion not in MOTIONS:
        raise ValueError(f"unknown motion {motion!r}; choose from {MOTIONS}")
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,32}", silhouette):
        raise ValueError("silhouette name must be 1-32 letters, digits, - or _")
    if not 64 <= size <= 1024:
        raise ValueError("size must be 64-1024")
    slug = slugify(title)
    subject = load_subject(image, size)
    bg = load_background(background, size, bg_colour)

    folder = out_dir / slug
    folder.mkdir(parents=True, exist_ok=True)
    version = next_version(folder)
    vdir = folder / f"v{version:03d}"
    vdir.mkdir()
    files = {f"{s}s": make_gif(subject, bg, motion, s, vdir / f"{s}s.gif") for s in (SHORT_S, LONG_S)}
    meta = {
        "title": title, "slug": slug, "version": version,
        "tags": [f"title:{slug}", f"silhouette:{silhouette}", f"motion:{motion}"],
        "motion": motion, "silhouette": silhouette,
        "source_sha256": sha256_file(image),
        "background_sha256": sha256_file(background) if background else None,
        "params": {"fps": FPS, "size": size, "period_s": PERIOD_S, "palette_colours": PALETTE_COLOURS,
                   "background_colour": None if background else bg_colour},
        "files": files,
    }
    _atomic_write_json(vdir / "meta.json", meta)

    index_path = out_dir / "index.json"
    index = json.loads(index_path.read_text(encoding="utf-8")) if index_path.exists() else {"format": "gif-index/1", "titles": {}}
    entry = index["titles"].setdefault(slug, {"title": title, "versions": []})
    entry["versions"].append({"version": version, "tags": meta["tags"], "path": f"{slug}/v{version:03d}"})
    _atomic_write_json(index_path, index)
    return meta


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--image", required=True, type=Path, help="subject image (use art you own or have licensed)")
    ap.add_argument("--title", required=True)
    ap.add_argument("--motion", choices=MOTIONS, default="float")
    ap.add_argument("--silhouette", default="main", help="name of the silhouette whose motion this is")
    ap.add_argument("--background", type=Path, default=None, help="background picture (default: a plain colour)")
    ap.add_argument("--bg-color", default="#0b1a5e")
    ap.add_argument("--size", type=int, default=256)
    ap.add_argument("--out", type=Path, default=Path("out"))
    a = ap.parse_args(argv)
    try:
        meta = make_versions(a.image, a.title, a.motion, a.silhouette, a.out, a.background, a.size, a.bg_color)
    except (ValueError, OSError) as e:
        print("error:", e, file=sys.stderr)
        return 1
    print(f"wrote {a.out}/{meta['slug']}/v{meta['version']:03d}  tags: {' '.join(meta['tags'])}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
