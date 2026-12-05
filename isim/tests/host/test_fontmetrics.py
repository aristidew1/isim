"""isim's UI fonts carry San Francisco's line metrics (buildlib/fontmetrics.py): the installed Adwaita Sans and Mono
have SF's ascender 1950, descender -494 and no line gap per 2048 units (scaled to their own units per em) in hhea and
OS/2, valid checksums, and their glyph tables unchanged, so a 17 pt line is 20.287 pt high as on iOS
(UIFont.lineHeight of the body style)."""
import struct
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from buildlib import fontmetrics  # noqa: E402

FONTS = sorted((ROOT / "fonts").glob("*.ttf"))


def tables(d):
    n = struct.unpack(">H", d[4:6])[0]
    return {d[12 + 16 * i:16 + 16 * i]: struct.unpack(">III", d[16 + 16 * i:28 + 16 * i]) for i in range(n)}


def checksum(data):
    data += b"\0" * (-len(data) % 4)
    return sum(struct.unpack(f">{len(data) // 4}I", data)) & 0xFFFFFFFF


@pytest.mark.parametrize("src", FONTS, ids=lambda p: p.name)
def test_line_metrics(src):
    before = src.read_bytes()
    after = fontmetrics.set_line_metrics(before)
    t = tables(after)
    head, hhea, os2 = t[b"head"][1], t[b"hhea"][1], t[b"OS/2"][1]
    upm = struct.unpack(">H", after[head + 18:head + 20])[0]
    asc, desc = round(1950 * upm / 2048), round(-494 * upm / 2048)
    assert struct.unpack(">hhh", after[hhea + 4:hhea + 10]) == (asc, desc, 0), "hhea ascender / descender / lineGap"
    assert struct.unpack(">hhhHH", after[os2 + 68:os2 + 78]) == (asc, desc, 0, asc, -desc), "OS/2 typo and win metrics"
    if upm == 2048:
        assert (asc - desc) * 17 / upm == 20.287109375, "a 17 pt line is as tall as iOS's"
    for tag, (cs, off, length) in t.items():
        if tag != b"head":
            assert checksum(after[off:off + length]) == cs, f"{tag} checksum"
    assert checksum(after) == 0xB1B0AFBA, "head.checkSumAdjustment"
    tb = tables(before)
    for tag in (b"glyf", b"hmtx", b"cmap", b"GSUB", b"GPOS"):
        if tag in t:
            off, length = t[tag][1:]
            assert after[off:off + length] == before[tb[tag][1]:tb[tag][1] + tb[tag][2]], f"{tag} unchanged"


def test_installed_fonts_are_patched():
    out = ROOT / "out" / "share" / "fonts"
    if not out.is_dir():
        pytest.skip("isim is not built")
    for src in FONTS:
        assert (out / src.name).read_bytes() == fontmetrics.set_line_metrics(src.read_bytes()), f"{src.name} installed with SF's line metrics"
