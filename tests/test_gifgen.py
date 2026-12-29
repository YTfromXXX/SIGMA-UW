import hashlib
import json

import pytest
from PIL import Image, ImageDraw

from sigma_uw import gifgen


def make_subject(path, size=300):
    """A made-up silhouette (a candy-like blob with a transparent surround), so no third-party art is needed."""
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.ellipse([60, 60, size - 60, size - 60], fill=(40, 90, 220, 255), outline=(255, 255, 255, 255), width=4)
    d.polygon([(20, size // 2), (70, size // 2 - 40), (70, size // 2 + 40)], fill=(255, 210, 90, 255))
    d.polygon([(size - 20, size // 2), (size - 70, size // 2 - 40), (size - 70, size // 2 + 40)], fill=(255, 210, 90, 255))
    img.save(path)
    return path


@pytest.fixture(scope="module")
def subject_path(tmp_path_factory):
    return make_subject(tmp_path_factory.mktemp("src") / "subject.png")


@pytest.fixture(scope="module")
def first_run(tmp_path_factory, subject_path):
    out = tmp_path_factory.mktemp("out")
    meta = gifgen.make_versions(subject_path, "Luna-6 swim", "float", "luna", out)
    return out, meta


def test_five_and_twenty_second_clips_loop_with_exact_duration(first_run):
    out, meta = first_run
    vdir = out / "luna-6-swim" / "v001"
    for name, seconds in (("5s.gif", 5), ("20s.gif", 20)):
        with Image.open(vdir / name) as g:
            assert seconds * gifgen.FPS // 2 <= g.n_frames <= seconds * gifgen.FPS   # identical frames are merged
            assert g.info["loop"] == 0
            total = 0
            for k in range(g.n_frames):
                g.seek(k)
                total += g.info["duration"]
            assert total == seconds * 1000
    assert meta["files"]["5s"]["frames_rendered"] == 50 and meta["files"]["20s"]["frames_rendered"] == 200
    assert meta["files"]["5s"]["duration_ms"] == 5000 and meta["files"]["20s"]["duration_ms"] == 20000


def test_versions_are_kept_and_tagged_never_overwritten(tmp_path, subject_path):
    gifgen.make_versions(subject_path, "Luna-6 swim", "float", "luna", tmp_path)
    first = (tmp_path / "luna-6-swim" / "v001" / "5s.gif").read_bytes()
    meta2 = gifgen.make_versions(subject_path, "Luna-6 swim", "pulse", "luna", tmp_path)
    assert meta2["version"] == 2
    assert (tmp_path / "luna-6-swim" / "v001" / "5s.gif").read_bytes() == first   # v001 untouched
    index = json.loads((tmp_path / "index.json").read_text(encoding="utf-8"))
    versions = index["titles"]["luna-6-swim"]["versions"]
    assert [v["version"] for v in versions] == [1, 2]
    assert versions[1]["tags"] == ["title:luna-6-swim", "silhouette:luna", "motion:pulse"]


def test_meta_keeps_source_hash_but_never_the_path(first_run, subject_path):
    out, meta = first_run
    assert meta["source_sha256"] == hashlib.sha256(subject_path.read_bytes()).hexdigest()
    text = (out / "luna-6-swim" / "v001" / "meta.json").read_text(encoding="utf-8")
    assert str(subject_path) not in text and "subject.png" not in text


def test_same_input_gives_identical_files(tmp_path, subject_path):
    a = gifgen.make_versions(subject_path, "Same", "sway", "a", tmp_path / "x")
    b = gifgen.make_versions(subject_path, "Same", "sway", "a", tmp_path / "y")
    assert a["files"]["20s"]["sha256"] == b["files"]["20s"]["sha256"]


@pytest.mark.parametrize("motion", gifgen.MOTIONS)
def test_every_motion_moves_and_loops_seamlessly(motion, subject_path):
    subject = gifgen.load_subject(subject_path, 128)
    bg = gifgen.load_background(None, 128, "#0b1a5e")
    start = gifgen.render(subject, bg, motion, 0.0, 0.0)
    quarter = gifgen.render(subject, bg, motion, 0.25, 0.25)
    end = gifgen.render(subject, bg, motion, 1.0, 1.0)
    assert start.tobytes() != quarter.tobytes(), "the motion must change the picture"
    assert start.tobytes() == end.tobytes(), "a full period must return to the first frame"


@pytest.mark.parametrize("title", ["ルナ・6 の游泳", "../../etc/passwd", "a/b\\c", "   ", "x" * 81])
def test_titles_become_safe_folder_names_or_are_refused(title, tmp_path, subject_path):
    if not title.strip() or len(title) > 80:
        with pytest.raises(ValueError):
            gifgen.slugify(title)
        return
    meta = gifgen.make_versions(subject_path, title, "glow", "m", tmp_path)
    slug = meta["slug"]
    assert slug.isascii() and "/" not in slug and "\\" not in slug and ".." not in slug
    assert (tmp_path / slug / "v001" / "5s.gif").exists()
    assert meta["title"] == title


def test_bad_inputs_are_refused(tmp_path, subject_path):
    with pytest.raises(ValueError):
        gifgen.make_versions(subject_path, "t", "spin", "m", tmp_path)            # unknown motion
    with pytest.raises(ValueError):
        gifgen.make_versions(subject_path, "t", "float", "bad name!", tmp_path)   # unsafe silhouette tag
    with pytest.raises(ValueError):
        gifgen.make_versions(subject_path, "t", "float", "m", tmp_path, size=32)  # too small
    huge = tmp_path / "huge.png"
    Image.new("L", (6000, 6000)).save(huge)                                        # 36 million pixels
    with pytest.raises(ValueError):
        gifgen.make_versions(huge, "t", "float", "m", tmp_path)


def test_background_picture_is_used_and_hashed(tmp_path, subject_path):
    bg = tmp_path / "bg.png"
    Image.new("RGB", (500, 300), (200, 30, 30)).save(bg)
    meta = gifgen.make_versions(subject_path, "With bg", "orbit", "m", tmp_path / "o", background=bg)
    assert meta["background_sha256"] == hashlib.sha256(bg.read_bytes()).hexdigest()
    with Image.open(tmp_path / "o" / "with-bg" / "v001" / "5s.gif") as g:
        g.seek(0)
        r, gr, b = g.convert("RGB").getpixel((5, 5))
        assert r > 150 and gr < 80 and b < 80       # the corner shows the red background


def test_cli_reports_errors_without_a_traceback(tmp_path, capsys):
    code = gifgen.main(["--image", str(tmp_path / "missing.png"), "--title", "t", "--out", str(tmp_path)])
    assert code == 1
    assert "error:" in capsys.readouterr().err
