"""프로필 그림을 만든다. 글자는 윤곽선으로 바꿔 어디서나 같은 모양으로 보인다.

실행: uv run --with fonttools --with brotli --with uharfbuzz scripts/build_assets.py <SUIT-Variable.woff2>
"""
import io
import math
import sys
from pathlib import Path

import uharfbuzz as hb
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.ttLib import TTFont

OUT = Path(__file__).resolve().parent.parent / "assets"
THEMES = {
    "light": dict(ink="#181B22", muted="#5D6371", line="#D9DDE5", accent="#0B50D0", chip="#E6EEFB", panel="#F5F7FA", paper="#FFFFFF"),
    "dark": dict(ink="#E6E9EF", muted="#9BA2AE", line="#30363D", accent="#78A9FF", chip="#1E2C46", panel="#151B23", paper="#0D1117"),
}


class Type:
    """SUIT 글꼴로 글자를 재고 그린다."""

    def __init__(self, path):
        font = TTFont(path)
        font.flavor = None
        buf = io.BytesIO()
        font.save(buf)
        self.face = hb.Face(buf.getvalue())

    def _shape(self, text, weight):
        font = hb.Font(self.face)
        font.set_variations({"wght": weight})
        buf = hb.Buffer()
        buf.add_str(text)
        buf.guess_segment_properties()
        hb.shape(font, buf)
        return font, buf

    def width(self, text, size, weight):
        _, buf = self._shape(text, weight)
        return sum(p.x_advance for p in buf.glyph_positions) * size / self.face.upem

    def draw(self, text, x, y, size, weight, fill, anchor="start"):
        font, buf = self._shape(text, weight)
        k = size / self.face.upem
        total = sum(p.x_advance for p in buf.glyph_positions) * k
        x -= {"start": 0, "middle": total / 2, "end": total}[anchor]
        parts, cx = [], 0
        for info, pos in zip(buf.glyph_infos, buf.glyph_positions):
            pen = SVGPathPen(None, ntos=lambda v: f"{v:.0f}")
            font.draw_glyph_with_pen(info.codepoint, pen)
            d = pen.getCommands()
            if d:
                parts.append(f'<path transform="translate({cx + pos.x_offset})" d="{d}"/>')
            cx += pos.x_advance
        return f'<g fill="{fill}" transform="translate({x:.2f} {y:.2f}) scale({k:.5f} {-k:.5f})">{"".join(parts)}</g>'


def svg(w, h, title, body):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img">'
            f"<title>{title}</title>{body}</svg>\n")


def tangle(x0, x1, y, amp, end):
    """왼쪽에서 겹겹이 감긴 고리가 오른쪽으로 갈수록 풀려 곧은 선이 된다."""
    pts, n, loops = [], 600, 7
    for i in range(n + 1):
        t = i / n
        fade = (1 - t) ** 1.25
        a = 2 * math.pi * loops * t + math.pi
        size = amp * fade * (1 + 0.16 * math.sin(a * 0.37))
        px = x0 + amp * 1.2 + (x1 - x0 - amp * 1.2) * t ** 1.1 + size * math.cos(a)
        py = y + size * 0.94 * math.sin(a) + amp * 0.16 * fade * math.sin(a * 0.43)
        pts.append(f"{px:.1f} {py:.1f}")
    return "M" + "L".join(pts) + f"L{end} {y}"


def hero(t, c, small):
    w, h = (440, 300) if small else (880, 316)
    name, role, sub, lab = (46, 23, 19, 16) if small else (64, 28, 21, 18)
    y = [46, 84, 114] if small else [58, 106, 140]
    ly = 212 if small else 226
    nodes = [172, 254, 338, w - 9] if small else [330, 510, 690, w - 11]
    b = t.draw("Ethan Cheon", -2, y[0], name, 800, c["ink"])
    b += t.draw("Product Engineer", 0, y[1], role, 700, c["accent"])
    b += t.draw("Building products for AI transformation (AX)", 0, y[2], sub, 500, c["muted"])
    d = tangle(2, nodes[0] - 24, ly, 30 if small else 42, nodes[3])
    b += f'<path d="{d}" fill="none" stroke="{c["ink"]}" stroke-width="{2.2 if small else 2.6}" stroke-linecap="round" stroke-linejoin="round"/>'
    for x in nodes[:3]:
        b += f'<circle cx="{x}" cy="{ly}" r="{6 if small else 7}" fill="{c["paper"]}" stroke="{c["ink"]}" stroke-width="2.6"/>'
    b += f'<circle cx="{nodes[3]}" cy="{ly}" r="{8 if small else 10}" fill="{c["accent"]}"/>'
    yy = h - 18
    b += t.draw("Idea", 0, yy, lab, 600, c["muted"])
    for x, s in zip(nodes[:3], ["Plan", "Design", "Build"]):
        b += t.draw(s, x, yy, lab, 600, c["muted"], "middle")
    b += t.draw("Ship", w, yy, lab, 700, c["accent"], "end")
    return svg(w, h, "Ethan Cheon, Product Engineer", b)


def symbol(x, y, size, c):
    """setmo.link에 공개된 Setmo 심볼."""
    return (f'<g transform="translate({x} {y}) scale({size / 150})"><g fill="none" stroke="{c["ink"]}" stroke-width="9" stroke-linecap="round" stroke-linejoin="round">'
            '<path d="M79 28.5H36Q24 28.5 24 40.5V119.5Q24 133.5 38 133.5H60"/><path d="M79 28.5H112Q126 28.5 126 42.5V47.5"/><path d="M53 16.5V40.5 M97 16.5V40.5"/>'
            '<path d="M64 58.5 H95.75 M64 81.5 H79 M64 104.5 H79" stroke-width="7"/></g>'
            f'<g fill="{c["accent"]}"><circle cx="46" cy="58.5" r="5"/><circle cx="46" cy="81.5" r="5"/><circle cx="46" cy="104.5" r="5"/>'
            '<path d="M89.98 70.75 L127.48 57.1 Q130.5 56 130.5 59.21 L130.5 111.52 A14.3 9.9 -20 1 1 119.32 103.49 A2.25 2.25 0 0 0 121.5 101.24L121.5 73.99 Q121.5 70.78 118.48 71.87 L98.98 78.97 Q97.5 79.51 97.5 81.09 L97.5 123.53 A14.3 9.9 -20 1 1 86.32 115.5 A2.25 2.25 0 0 0 88.5 113.25L88.5 72.86 Q88.5 71.29 89.98 70.75Z"/></g></g>')


def setlist(t, c, x, y, w):
    """소개 사이트의 셋리스트 화면을 옮긴 그림."""
    songs = [("Let the Sunshine In", "A", "128"), ("Whispering Hope", "D", "66"), ("Only Remembered", "A", "76")]
    b = f'<rect x="{x}" y="{y}" width="{w}" height="272" rx="14" fill="{c["paper"]}" stroke="{c["line"]}"/>'
    b += t.draw("12.12", x + 22, y + 44, 28, 700, c["ink"])
    b += t.draw("Sat", x + 28 + t.width("12.12", 28, 700), y + 44, 16, 600, c["ink"])
    b += t.draw("3 songs", x + w - 22, y + 42, 15, 500, c["muted"], "end")
    for i, (name, key, bpm) in enumerate(songs):
        top = y + 65 + i * 69
        b += f'<path d="M{x + (0 if i == 0 else 22)} {top}H{x + w - (0 if i == 0 else 22)}" stroke="{c["line"]}"/>'
        b += t.draw(str(i + 1), x + 22, top + 41, 18, 600, c["muted"])
        b += t.draw(name, x + 52, top + 41, 18, 600, c["ink"])
        b += t.draw(bpm, x + w - 72, top + 41, 15, 500, c["muted"], "end")
        b += f'<rect x="{x + w - 58}" y="{top + 17}" width="36" height="36" rx="7" fill="{c["chip"]}"/>'
        b += t.draw(key, x + w - 40, top + 42, 19, 700, c["accent"], "middle")
    return b


def setmo(t, c, small):
    w, h = (440, 580) if small else (880, 336)
    b = f'<rect x=".5" y=".5" width="{w - 1}" height="{h - 1}" rx="18" fill="{c["panel"]}" stroke="{c["line"]}"/>'
    x = 26 if small else 36
    b += symbol(x - 7, 26 if small else 38, 62, c)
    b += t.draw("Setmo", x + 62, 72 if small else 84, 42, 800, c["ink"])
    b += t.draw(".", x + 62 + t.width("Setmo", 42, 800), 72 if small else 84, 42, 800, c["accent"])
    y = 128 if small else 150
    for i, s in enumerate(["Find any song your team has played,", "with the key, tempo, and sheet music", "you used that day."]):
        b += t.draw(s, x, y + i * 28, 19, 500, c["ink"])
    by = 208 if small else 252
    b += f'<rect x="{x}" y="{by}" width="160" height="44" rx="10" fill="{c["accent"]}"/>'
    b += t.draw("setmo.link", x + 20, by + 28, 18, 700, c["paper"])
    b += f'<path d="M{x + 128} {by + 27}l10-10m-8 0h8v8" fill="none" stroke="{c["paper"]}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>'
    b += setlist(t, c, *((26, 280, w - 52) if small else (456, 32, 392)))
    return svg(w, h, "Setmo, a shared setlist record for music teams", b)


def main():
    t = Type(sys.argv[1])
    OUT.mkdir(exist_ok=True)
    for name, draw in (("hero", hero), ("setmo", setmo)):
        for theme, c in THEMES.items():
            for small in (False, True):
                (OUT / f"{name}-{theme}{'-small' if small else ''}.svg").write_text(draw(t, c, small), encoding="utf-8")


if __name__ == "__main__":
    main()
