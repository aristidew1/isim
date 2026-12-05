"""Gives isim's UI fonts the line metrics of the iOS system fonts they stand in for:

    python3 buildlib/fontmetrics.py SRC.ttf DST.ttf

iOS lays text out with San Francisco, which cannot be redistributed; isim draws it with Adwaita Sans and Adwaita Mono
(fonts/, OFL 1.1, no Reserved Font Name). Their glyphs are kept, but a text line's height comes from the font's
vertical metrics, and those differ: Adwaita Sans has the same descender as SF Pro (494 of 2048 units per em) but a
taller ascender (1984 against 1950), so a 17 pt line was 20.57 pt high instead of iOS's 20.287 (UIFont.lineHeight of
the body style), and every label, button and row came out a few tenths of a point taller than on iOS.

This copies the font with SF Pro's / SF Mono's line metrics (ascender 1950, descender -494, no line gap, in 2048ths of
an em; SF Mono's are the same, as UIFont.monospacedSystemFont reports): hhea ascender / descender / lineGap, OS/2
sTypo* and usWin*, scaled to the font's own units per em. Only those fields change (plus the checksums), so Pango,
Core Text (FreeType) and Core Graphics all lay lines out with the same heights as iOS. Numbers are facts of the font
design (Apple's UIFont values: ascender 16.1865234375 = 17 * 1950 / 2048), not data copied from Apple's fonts."""
import struct
import sys

# San Francisco's line metrics, in units of a 2048-unit em (SF Pro Text / Display and SF Mono alike)
ASCENDER, DESCENDER, LINE_GAP, EM = 1950, -494, 0, 2048


def _checksum(data):
    data += b"\0" * (-len(data) % 4)
    return sum(struct.unpack(f">{len(data) // 4}I", data)) & 0xFFFFFFFF


def set_line_metrics(font, ascender=ASCENDER, descender=DESCENDER, line_gap=LINE_GAP, em=EM):
    """the TrueType/OpenType font `font` (bytes) with those line metrics, scaled to its unitsPerEm"""
    d = bytearray(font)
    num = struct.unpack(">H", d[4:6])[0]
    tables = {}
    for i in range(num):
        rec = 12 + 16 * i
        tag, _, off, length = struct.unpack(">4sIII", d[rec:rec + 16])
        tables[tag] = (rec, off, length)
    head, hhea, os2 = tables[b"head"][1], tables[b"hhea"][1], tables[b"OS/2"][1]
    upm = struct.unpack(">H", d[head + 18:head + 20])[0]
    asc, desc, gap = (round(v * upm / em) for v in (ascender, descender, line_gap))
    struct.pack_into(">hhh", d, hhea + 4, asc, desc, gap)                           # hhea ascender, descender, lineGap
    struct.pack_into(">hhhHH", d, os2 + 68, asc, desc, gap, asc, -desc)              # sTypo*, usWinAscent / Descent
    # table checksums, then the whole font's (head.checkSumAdjustment is computed with itself zeroed)
    struct.pack_into(">I", d, head + 8, 0)
    for tag in (b"hhea", b"OS/2", b"head"):
        rec, off, length = tables[tag]
        struct.pack_into(">I", d, rec + 4, _checksum(bytes(d[off:off + length])))
    struct.pack_into(">I", d, head + 8, (0xB1B0AFBA - _checksum(bytes(d))) & 0xFFFFFFFF)
    return bytes(d)


def main(argv):
    if len(argv) != 3:
        raise SystemExit("usage: fontmetrics.py SRC.ttf DST.ttf")
    with open(argv[1], "rb") as f:
        data = set_line_metrics(f.read())
    with open(argv[2], "wb") as f:
        f.write(data)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
