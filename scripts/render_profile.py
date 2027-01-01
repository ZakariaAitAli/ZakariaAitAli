# /// script
# requires-python = ">=3.12"
# dependencies = ["uharfbuzz==0.57.0", "fonttools==4.69.1"]
# ///
"""Render the profile's bento card and link pills as SVG files in assets/.

Text is converted to outlines because an SVG shown through <img> cannot load
web fonts. Animation is plain CSS and stops when the viewer prefers reduced
motion. Fonts and icons are downloaded from pinned commits, checked against
SHA-256 digests and cached in .cache/profile-render/.

Usage: uv run scripts/render_profile.py
"""

from __future__ import annotations

import hashlib
import re
import urllib.request
from html import escape
from pathlib import Path

import uharfbuzz as hb
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parent.parent
CACHE = ROOT / ".cache" / "profile-render"
OUT = ROOT / "assets"

FONTS_URL = "https://raw.githubusercontent.com/google/fonts/{sha}/ofl/{path}"
ICONS_URL = "https://raw.githubusercontent.com/tandpfun/skill-icons/7f7e691e71aec64e8354bf697835e009d1ad80f8/icons/{name}"
SOURCES = {  # file: (url, sha256)
    "BricolageGrotesque.ttf": (FONTS_URL.format(sha="f2b2c93db528b83e98aba39a5d17ca0decd5ca63",
                                                path="bricolagegrotesque/BricolageGrotesque%5Bopsz,wdth,wght%5D.ttf"),
                               "413e7357809ddd12fd80a96a8a396de0e401638d4acd3cb3e37532f0472ac682"),
}
ICON_SHA256 = {
    "AWS-Dark": "1bb4c4abd7cdc7bfddccc25e382059168f2fcee858b63676bdb3719ec743f4dd",
    "AWS-Light": "4dd42b7250b008011feff2143dec582f71808084c00d143dd3c6e0412eab44e5",
    "Kubernetes": "71d37b41dfb12157ab01e1f00db93695ad60c72636d9e36fac49acf1a947bbab",
    "Terraform-Dark": "0ca7ae17e7bda67166978ca965d0c7635c74cd69899feea90bf15c961181692b",
    "Terraform-Light": "70d07d35afc1e628bea9808825527a0c6521ffba5f5c53ca921cca85d8e4626c",
    "Docker": "5ba28ad86080ceed64ca88ce8bcb622fd463791644bdba756e4154ca307f0032",
    "GithubActions-Dark": "9def48666d9c6dacb9bd80d45caf8af244136555a12832f2fc1f9330b6033c0c",
    "GithubActions-Light": "5bc9ce04c96cf02cc74175192ee000edea8fbf228d97c5ebaa54825ac5be6304",
    "Prometheus": "c57da58c8f0991e5c2adde7017e4015931c798c8fc21995a7480508f49856b93",
    "Grafana-Dark": "4f97e9df96f2a8e369bc4f2af267c9b58957ef5259c8b7eebb3cdb7f7ba85e05",
    "Grafana-Light": "63d27bbc412b4c1538c883a4bf848319e1d4740f26467e76f4f10715bbf258c2",
    "GoLang": "59d0eac7ba0d980eec36438d5f3cfbb9e51c7e85ddc4b0f631257e2f24a0c859",
    "Python-Dark": "f81afb4418bbe97d9f7884c4d145f9c3da5df9acff60a5706c207fb338bb345f",
    "Python-Light": "3db16a3387312ffdb673a99370c7ee5a3fbec772cdba491f280014e4a7723903",
    "Linux-Dark": "bd32b38bb60e3132ec607dd0f4a40b3e70925f8f551ccfaaee6eb0f855e9ecb7",
    "Linux-Light": "8432d9720646dfd9c79a4746af1f8c2363cd358d7413039d24b1168ee2a47a43",
}
SOURCES |= {f"{n}.svg": (ICONS_URL.format(name=f"{n}.svg"), h) for n, h in ICON_SHA256.items()}

NAME = "Zakaria Ait Ali"
ROLE = "DevOps & Cloud Engineer"
TAGLINE = ("I build cloud infrastructure", "and break it on purpose.")
FOCUS = ("Cloud", "Delivery", "Reliability")
# (label, skill-icons file; "{t}" becomes Dark or Light)
STACK = [("AWS", "AWS-{t}"), ("Kubernetes", "Kubernetes"), ("Terraform", "Terraform-{t}"), ("Docker", "Docker"),
         ("GitHub Actions", "GithubActions-{t}"), ("Prometheus", "Prometheus"), ("Grafana", "Grafana-{t}"),
         ("Go", "GoLang"), ("Python", "Python-{t}"), ("Linux", "Linux-{t}")]
LINKS = {"linkedin": "LinkedIn", "email": "Email", "credly": "Verify on Credly"}

THEMES = {
    "dark": dict(t="Dark", card="#14171E", edge="#242935", tile="#1B1F28", ink="#F1F2F4", muted="#A3A9B6",
                 soft="#858C9B", dots="#2A303C", accent="#FFB547", mint="#5EE6A8", ring=("#FFB547", "#FF6F61", "#5EE6A8")),
    "light": dict(t="Light", card="#F6F8FA", edge="#E1E5EB", tile="#FFFFFF", ink="#14171E", muted="#4D5565",
                  soft="#646C7C", dots="#D3D8E0", accent="#D97F06", mint="#0B7F52", ring=("#F29A1F", "#EC5B4C", "#18B87A")),
}

ENTER = "cubic-bezier(.16,1,.3,1)"
WIPE = "cubic-bezier(.65,0,.35,1)"
# One load sequence: the ring draws itself, the cards settle in reading order,
# the tiles follow, the validity bar wipes and the full stops land last.
CSS = (f".card{{animation:settle .8s {ENTER} both}}"
       "@keyframes settle{from{opacity:0;transform:translateY(8px)}to{opacity:1;transform:none}}"
       f".ring{{animation:draw 1.6s {ENTER} .15s both}}"
       "@keyframes draw{from{stroke-dasharray:0 100}}"
       f".tile{{transform-box:fill-box;transform-origin:center;animation:tile .6s {ENTER} both}}"
       "@keyframes tile{from{opacity:0;transform:scale(.9)}to{opacity:1;transform:none}}"
       f".bar{{animation:wipe 1s {WIPE} .6s backwards}}"
       "@keyframes wipe{from{clip-path:inset(0 100% 0 0)}to{clip-path:inset(0 0 0 0)}}"
       f".stop{{animation:land .5s {ENTER} both}}"
       "@keyframes land{from{opacity:0}to{opacity:1}}")
STILL = "@media (prefers-reduced-motion:reduce){*{animation:none!important}}"
CREDIT = "<!-- Generated by scripts/render_profile.py. Icons: skill-icons by tandpfun (MIT). Font: Bricolage Grotesque (SIL OFL 1.1). -->"


def fetch(name: str) -> Path:
    url, digest = SOURCES[name]
    path = CACHE / name
    if not path.exists() or hashlib.sha256(path.read_bytes()).hexdigest() != digest:
        with urllib.request.urlopen(url, timeout=30) as r:
            data = r.read()
        if hashlib.sha256(data).hexdigest() != digest:
            raise SystemExit(f"checksum mismatch for {name}")
        CACHE.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
    return path


class Type:
    """One instance of the variable font that turns text into SVG path data."""

    def __init__(self, **axes: float) -> None:
        path = str(fetch("BricolageGrotesque.ttf"))
        self.font = hb.Font(hb.Face(hb.Blob.from_file_path(path)))
        self.font.set_variations(axes)
        tt = TTFont(path)
        self.glyphs = tt.getGlyphSet(location=axes)
        self.order = tt.getGlyphOrder()
        self.upem = tt["head"].unitsPerEm

    def _draw(self, text: str, x: float, y: float, size: float, tracking: float) -> tuple[str, float]:
        buf = hb.Buffer()
        buf.add_str(text)
        buf.guess_segment_properties()
        hb.shape(self.font, buf, {"kern": True, "liga": True, "tnum": True})
        s = size / self.upem
        pen = SVGPathPen(self.glyphs, lambda v: f"{v:.1f}".rstrip("0").rstrip("."))
        cur = 0.0
        for info, pos in zip(buf.glyph_infos, buf.glyph_positions):
            self.glyphs[self.order[info.codepoint]].draw(
                TransformPen(pen, (s, 0, 0, -s, x + (cur + pos.x_offset) * s, y - pos.y_offset * s)))
            cur += pos.x_advance + tracking * self.upem
        return pen.getCommands(), cur * s

    def width(self, text: str, size: float, tracking: float = 0) -> float:
        return self._draw(text, 0, 0, size, tracking)[1]

    def fit(self, text: str, size: float, room: float, tracking: float = 0) -> float:
        """The largest size up to `size` at which `text` fits in `room`."""
        return min(size, size * room / self.width(text, size, tracking))

    def text(self, text, x, y, size, fill, tracking=0.0, anchor="start", cls=""):
        if anchor != "start":
            x -= self.width(text, size, tracking) / (2 if anchor == "middle" else 1)
        c = f' class="{cls}"' if cls else ""
        return f'<path{c} d="{self._draw(text, x, y, size, tracking)[0]}" fill="{fill}"/>'


DISPLAY = Type(opsz=96, wght=620, wdth=100)
HEAD = Type(opsz=36, wght=600, wdth=100)
BODY = Type(opsz=16, wght=420, wdth=100)
SMALL = Type(opsz=12, wght=520, wdth=100)
NARROW = Type(opsz=12, wght=520, wdth=82)

NEUTRAL_TILE = re.compile(r'(<rect[^>]*?)fill="#(?:242938|F4F2ED|F4F4ED)"')


def icon(file: str, x: float, y: float, size: float, c: dict) -> str:
    """A skill-icons tile; its neutral background is retinted to sit on the card."""
    inner = re.sub(r"^<svg[^>]*>|</svg>\s*$", "", fetch(f"{file}.svg").read_text().strip())
    inner = NEUTRAL_TILE.sub(rf'\1fill="{c["tile"]}" stroke="{c["edge"]}" stroke-width="5"', inner, count=1)
    return f'<svg x="{x:.1f}" y="{y:.1f}" width="{size}" height="{size}" viewBox="0 0 256 256">{inner}</svg>'


def document(w: float, h: float, body: str, title: str, css: str = "") -> str:
    style = f"<style>{css}{STILL}</style>" if css else ""
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w:.0f}" height="{h:.0f}" viewBox="0 0 {w:.0f} {h:.0f}" '
            f'role="img" aria-labelledby="title">{CREDIT}<title id="title">{escape(title)}</title>{style}{body}</svg>\n')


def card(box, c, delay, radius):
    x, y, w, h = box
    return (f'<g class="card" style="animation-delay:{delay:.2f}s"><rect x="{x + .5}" y="{y + .5}" width="{w - 1}" '
            f'height="{h - 1}" rx="{radius}" fill="{c["card"]}" stroke="{c["edge"]}"/>')


# Geometry in near-display pixels: GitHub shows the wide file at about 880 px
# and the compact one at about 360 px, so sizes here are close to what is seen.
WIDE = dict(W=960, gap=12, pad=32, radius=22, ring=34, name=54, role=20, tag=16, meta=14, title=25,
            tile=52, label=13, per=5, word=40, lead=48,
            rows=((0, 0, 2, 256), (2, 0, 1, 256), (0, 1, 2, 236), (2, 1, 1, 236)))
COMPACT = dict(W=400, gap=10, pad=24, radius=18, ring=28, name=40, role=18, tag=15, meta=13, title=22,
               tile=44, label=11, per=5, word=30, lead=38,
               rows=((0, 0, 1, 252), (0, 1, 1, 184), (0, 2, 1, 176), (0, 3, 1, 84)))


def boxes(g):
    """Card rectangles: (col, row, span, height) on a 3-column grid, or one column."""
    W, gap, cols = g["W"], g["gap"], 3 if g is WIDE else 1
    cw = (W - (cols - 1) * gap) / cols
    heights, out = {}, []
    for col, row, span, h in g["rows"]:
        heights[row] = max(heights.get(row, 0), h)
    for col, row, span, h in g["rows"]:
        y = sum(heights[r] + gap for r in range(row))
        out.append((col * (cw + gap), y, span * cw + (span - 1) * gap, h))
    return out, sum(heights.values()) + gap * (len(heights) - 1)


def bento(c: dict, g: dict) -> str:
    (idb, certb, stackb, focusb), H = boxes(g)
    W, pad, R = g["W"], g["pad"], g["radius"]
    r0, r1, r2 = c["ring"]
    b = [f'<defs><linearGradient id="ring" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{r0}"/>'
         f'<stop offset=".5" stop-color="{r1}"/><stop offset="1" stop-color="{r2}"/></linearGradient>'
         f'<pattern id="dots" width="16" height="16" patternUnits="userSpaceOnUse"><circle cx="2" cy="2" r="1.1" fill="{c["dots"]}"/></pattern>'
         '<linearGradient id="fade" x1="0" x2="1"><stop offset=".35" stop-color="#fff" stop-opacity="0"/>'
         '<stop offset="1" stop-color="#fff" stop-opacity=".85"/></linearGradient></defs>']

    # Identity: the ring draws itself around the monogram; name, role, tagline.
    x, y, w, h = idb
    b.append(card(idb, c, 0, R))
    b.append(f'<mask id="dotmask"><rect x="{x}" y="{y}" width="{w}" height="{h}" fill="url(#fade)"/></mask>'
             f'<clipPath id="idclip"><rect x="{x + 1}" y="{y + 1}" width="{w - 2}" height="{h - 2}" rx="{R - 1}"/></clipPath>'
             f'<g clip-path="url(#idclip)"><rect x="{x}" y="{y}" width="{w}" height="{h}" fill="url(#dots)" mask="url(#dotmask)"/></g>')
    rr = g["ring"]
    cx, cy = x + pad + rr, y + pad + rr
    b.append(f'<circle class="ring" cx="{cx}" cy="{cy}" r="{rr}" pathLength="100" fill="none" stroke="url(#ring)" '
             f'stroke-width="2.5" stroke-dasharray="74 26" stroke-linecap="round" transform="rotate(-90 {cx} {cy})"/>')
    b.append(HEAD.text("ZA", cx, cy + rr * .26, rr * .72, c["ink"], -.01, "middle"))
    mw = SMALL.width("Morocco", g["meta"])
    b.append(f'<circle cx="{x + w - pad - mw - 10:.1f}" cy="{y + pad + rr - g["meta"] * .32:.1f}" r="3" fill="{c["mint"]}"/>')
    b.append(SMALL.text("Morocco", x + w - pad, y + pad + rr + g["meta"] * .04, g["meta"], c["muted"], 0, "end"))
    lines = [" ".join(TAGLINE)] if g is WIDE else list(TAGLINE)
    tl = g["tag"] * 1.45
    base = y + h - pad - (len(lines) - 1) * tl
    for i, line in enumerate(lines):
        b.append(BODY.text(line, x + pad, base + i * tl, g["tag"], c["soft"]))
    role_y = base - g["tag"] * 1.9
    b.append(BODY.text(ROLE, x + pad, role_y, g["role"], c["muted"]))
    name = DISPLAY.fit(NAME, g["name"], w - 2 * pad, -.025)
    b.append(DISPLAY.text(NAME, x + pad, role_y - g["role"] * 1.55, name, c["ink"], -.025))
    b.append("</g>")

    # Certification: AWS tile, title, validity window.
    x, y, w, h = certb
    b.append(card(certb, c, .06, R))
    ts = g["tile"]
    b.append(f'<g class="tile" style="animation-delay:.3s">{icon("AWS-" + c["t"], x + pad - 4, y + pad - 4, ts, c)}</g>')
    tsize = min(HEAD.fit(t, g["title"], w - 2 * pad, -.01) for t in ("AWS Certified", "Cloud Practitioner"))
    by = y + h - pad + 2
    meta_y = by - 12
    b.append(HEAD.text("Cloud Practitioner", x + pad, meta_y - g["meta"] * 2.3, tsize, c["ink"], -.01))
    b.append(HEAD.text("AWS Certified", x + pad, meta_y - g["meta"] * 2.3 - tsize * 1.2, tsize, c["ink"], -.01))
    b.append(f'<rect x="{x + pad}" y="{by}" width="{w - 2 * pad}" height="3" rx="1.5" fill="{c["edge"]}"/>'
             f'<rect class="bar" x="{x + pad}" y="{by}" width="{w - 2 * pad}" height="3" rx="1.5" fill="{c["mint"]}"/>')
    m = g["meta"]
    b.append(f'<path d="M{x + pad} {meta_y - m * .36:.1f}l{m * .28:.1f} {m * .28:.1f} {m * .5:.1f}-{m * .56:.1f}" fill="none" '
             f'stroke="{c["mint"]}" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/>')
    b.append(SMALL.text("Verified", x + pad + m * 1.1, meta_y, m, c["mint"]))
    b.append(SMALL.text("Oct 2024 – Oct 2027", x + w - pad, meta_y, m, c["muted"], 0, "end"))
    b.append("</g>")

    # Stack: ten full-colour tiles in two rows, centred in the card.
    x, y, w, h = stackb
    b.append(card(stackb, c, .12, R))
    per, ts, ls = g["per"], g["tile"], g["label"]
    colw = (w - 2 * pad + 16) / per
    label_font = SMALL if g is WIDE else NARROW
    row_h = ts + ls * 2.6
    top = y + (h - (2 * row_h - ls * .9)) / 2
    for i, (label, file) in enumerate(STACK):
        row, col = divmod(i, per)
        mx = x + pad - 8 + colw * col + colw / 2
        ty = top + row * row_h
        size = label_font.fit(label, ls, colw - 6)
        b.append(f'<g class="tile" style="animation-delay:{.32 + .03 * i:.2f}s">{icon(file.format(t=c["t"]), mx - ts / 2, ty, ts, c)}'
                 f'{label_font.text(label, mx, ty + ts + ls * 1.55, size, c["muted"], 0, "middle")}</g>')
    b.append("</g>")

    # Focus: three words; the accent lives in their full stops.
    x, y, w, h = focusb
    b.append(card(focusb, c, .18, R))
    fs, lead = g["word"], g["lead"]
    if g is WIDE:  # stacked, one word per line
        spots = [(x + pad, y + (h - 2 * lead) / 2 + fs * .34 + i * lead) for i in range(3)]
    else:  # a single line across the card
        fs = HEAD.fit(". ".join(FOCUS) + ".", fs, w - 2 * pad, -.02)
        gap, cur, spots = HEAD.width(" ", fs), x + pad, []
        for word in FOCUS:
            spots.append((cur, y + h / 2 + fs * .34))
            cur += HEAD.width(word + ".", fs, -.02) + gap
    for i, (word, (wx, wy)) in enumerate(zip(FOCUS, spots)):
        b.append(HEAD.text(word, wx, wy, fs, c["ink"], -.02))
        b.append(HEAD.text(".", wx + HEAD.width(word, fs, -.02), wy, fs, c["accent"], -.02, cls="stop")
                 .replace("<path ", f'<path style="animation-delay:{.9 + .12 * i:.2f}s" '))
    b.append("</g>")

    title = (f"{NAME}, {ROLE}, Morocco. {' '.join(TAGLINE)} AWS Certified Cloud Practitioner, valid October 2024 to "
             f"October 2027. Stack: {', '.join(s[0] for s in STACK)}. Focus: cloud, delivery, reliability.")
    return document(W, H, "".join(b), title, CSS)


def pill(c: dict, text: str) -> str:
    fs, h = 14, 38
    w = HEAD.width(text, fs) + 42
    body = (f'<rect x=".5" y=".5" width="{w - 1:.1f}" height="{h - 1}" rx="{(h - 1) / 2}" fill="{c["card"]}" stroke="{c["edge"]}"/>'
            f'<circle cx="17" cy="{h / 2}" r="3.5" fill="{c["accent"]}"/>'
            + HEAD.text(text, 28, h / 2 + fs * .35, fs, c["ink"]))
    return document(w, h, body, text)


def main() -> None:
    files = {}
    for theme, c in THEMES.items():
        files[f"profile-{theme}.svg"] = bento(c, WIDE)
        files[f"profile-compact-{theme}.svg"] = bento(c, COMPACT)
        for key, text in LINKS.items():
            files[f"link-{key}-{theme}.svg"] = pill(c, text)
    OUT.mkdir(exist_ok=True)
    for old in OUT.glob("*.svg"):
        if old.name not in files:
            old.unlink()
    for name, content in files.items():
        (OUT / name).write_text(content, encoding="utf-8")
    print(f"wrote {len(files)} files to {OUT.relative_to(ROOT)}/")


if __name__ == "__main__":
    main()
