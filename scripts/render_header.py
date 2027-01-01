# /// script
# requires-python = ">=3.12"
# dependencies = ["uharfbuzz==0.57.0", "fonttools==4.69.1"]
# ///
"""Render the profile header as two static SVG files (dark and light).

Text is converted to outlines so the header looks the same on every system:
an SVG shown through an <img> tag cannot load web fonts. The animation is
plain CSS inside the SVG and stops when the viewer prefers reduced motion.

Usage:  uv run scripts/render_header.py
Fonts:  Inter 4 and JetBrains Mono 2.304 (Ubuntu: fonts-inter, fonts-jetbrains-mono).
        Both are SIL Open Font License; only glyph outlines end up in the SVG.
"""

from __future__ import annotations

import sys
from html import escape
from dataclasses import dataclass
from pathlib import Path

import uharfbuzz as hb
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parent.parent
FONTS = {
    "sans-semibold": Path("/usr/share/fonts/opentype/inter/Inter-SemiBold.otf"),
    "sans-regular": Path("/usr/share/fonts/opentype/inter/Inter-Regular.otf"),
    "mono-medium": Path("/usr/share/fonts/truetype/jetbrains-mono/JetBrainsMono-Medium.ttf"),
}

NAME = "Zakaria Ait Ali"
ROLE = "DevOps & Cloud Engineer"
KICKER = "CLOUD INFRASTRUCTURE · DELIVERY · RELIABILITY"
STAGES = ["plan", "build", "test", "scan", "deploy", "observe"]

PULSE = 48  # length of the travelling segment
CYCLE = 7.0  # seconds
TRAVEL = 0.8  # share of the cycle spent travelling; the rest is a pause


@dataclass(frozen=True)
class Layout:
    """Geometry of one header variant; sizes are in SVG user units."""

    name: str
    w: int
    h: int
    kicker: tuple[float, float, float]  # x, baseline, size
    title: tuple[float, float, float]
    role: tuple[float, float, float]
    pipe_x0: float
    pipe_step: float
    pipe_y: float
    label_size: float
    motif: bool

    @property
    def pipe_len(self) -> float:
        return self.pipe_step * (len(STAGES) - 1)


WIDE = Layout("", 1200, 320, (86, 78, 13), (62, 150, 64), (64, 194, 26), 64, 124, 252, 13, True)
# Narrow screens: no motif, larger type, so text stays legible at ~360 px wide.
COMPACT = Layout("-compact", 720, 372, (92, 78, 18), (60, 162, 68), (62, 210, 30), 64, 112, 288, 19, False)


@dataclass(frozen=True)
class Palette:
    name: str
    card: str
    border: str
    grid: str
    ink: str
    muted: str
    faint: str
    accent: str
    accent2: str
    tint: str


DARK = Palette("dark", "#0F1623", "#263041", "#2A3547", "#E6EDF3", "#8D9AAE",
               "#3A4659", "#2DD4BF", "#F5B94A", "#2DD4BF")
LIGHT = Palette("light", "#F6F8FA", "#D0D7DE", "#D3DAE2", "#0F1726", "#57657A",
                "#B8C2CE", "#0E7C70", "#B4540A", "#0E7C70")


class Typesetter:
    """Shape text with HarfBuzz and return SVG path data in pixel units."""

    def __init__(self, path: Path) -> None:
        if not path.is_file():
            sys.exit(f"missing font: {path}")
        blob = hb.Blob.from_file_path(str(path))
        self.hb_font = hb.Font(hb.Face(blob))
        self.tt = TTFont(str(path))
        self.glyphs = self.tt.getGlyphSet()
        self.order = self.tt.getGlyphOrder()
        self.upem = self.tt["head"].unitsPerEm

    def path(self, text: str, x: float, y: float, size: float, tracking: float = 0.0) -> tuple[str, float]:
        buf = hb.Buffer()
        buf.add_str(text)
        buf.guess_segment_properties()
        hb.shape(self.hb_font, buf, {"kern": True, "liga": True})
        scale = size / self.upem
        pen = SVGPathPen(self.glyphs, lambda v: f"{v:.2f}".rstrip("0").rstrip("."))
        cursor = 0.0
        for info, pos in zip(buf.glyph_infos, buf.glyph_positions):
            name = self.order[info.codepoint]
            gx = x + (cursor + pos.x_offset) * scale
            gy = y - pos.y_offset * scale
            self.glyphs[name].draw(TransformPen(pen, (scale, 0, 0, -scale, gx, gy)))
            cursor += pos.x_advance + tracking * self.upem
        return pen.getCommands(), cursor * scale


def pipeline_css(lay: Layout) -> str:
    """Keyframes: a pulse travels the pipeline, each stage lights as it passes."""
    PIPE_LEN, PIPE_STEP = lay.pipe_len, lay.pipe_step
    head_end = PIPE_LEN + PULSE
    rules = [
        f".pulse{{stroke-dasharray:{PULSE} {PIPE_LEN + 200};stroke-dashoffset:{PULSE};"
        f"animation:travel {CYCLE}s linear infinite}}",
        f"@keyframes travel{{0%{{stroke-dashoffset:{PULSE}}}{TRAVEL * 100:.1f}%,100%{{stroke-dashoffset:-{PIPE_LEN}}}}}",
    ]
    for i in range(len(STAGES)):
        hit = (PIPE_STEP * i + PULSE * 0.5) / head_end * TRAVEL * 100
        before, after = max(hit - 2.5, 0.0), min(hit + 14, 97.0)
        rules.append(
            f".s{i}{{fill-opacity:0;animation:s{i} {CYCLE}s linear infinite}}"
            f"@keyframes s{i}{{0%,{before:.1f}%{{fill-opacity:0}}{hit:.1f}%{{fill-opacity:1}}"
            f"{after:.1f}%{{fill-opacity:.35}}100%{{fill-opacity:0}}}}"
        )
    deploy = (PIPE_STEP * STAGES.index("deploy") + PULSE * 0.5) / head_end * TRAVEL * 100
    rules.append(
        f".released{{opacity:.15;animation:release {CYCLE}s ease-out infinite}}"
        f"@keyframes release{{0%,{deploy:.1f}%{{opacity:.15}}{deploy + 4:.1f}%,94%{{opacity:1}}100%{{opacity:.15}}}}"
    )
    return "".join(rules)


def iso_plate(cx: float, cy: float, hw: float, hh: float) -> str:
    return f"M{cx - hw} {cy}L{cx} {cy - hh}L{cx + hw} {cy}L{cx} {cy + hh}Z"


def iso_cube(cx: float, cy: float, s: float) -> tuple[str, str, str]:
    """Top, left and right faces of a small isometric cube whose base centre is (cx, cy)."""
    h = s * 0.5
    top = f"M{cx - s} {cy - s}L{cx} {cy - s - h}L{cx + s} {cy - s}L{cx} {cy - s + h}Z"
    left = f"M{cx - s} {cy - s}L{cx} {cy - s + h}L{cx} {cy + h}L{cx - s} {cy}Z"
    right = f"M{cx + s} {cy - s}L{cx} {cy - s + h}L{cx} {cy + h}L{cx + s} {cy}Z"
    return top, left, right


def render(p: Palette, lay: Layout) -> str:
    W, H = lay.w, lay.h
    PIPE_X0, PIPE_STEP, PIPE_Y, PIPE_LEN = lay.pipe_x0, lay.pipe_step, lay.pipe_y, lay.pipe_len
    sans_b = Typesetter(FONTS["sans-semibold"])
    sans = Typesetter(FONTS["sans-regular"])
    mono = Typesetter(FONTS["mono-medium"])

    name_d, _ = sans_b.path(NAME, *lay.title, tracking=-0.012)
    role_d, _ = sans.path(ROLE, *lay.role)
    kicker_d, _ = mono.path(KICKER, *lay.kicker, tracking=0.08)
    kx, ky, ks = lay.kicker
    bx, by, br = kx - 14 - ks * 0.2, ky - ks * 0.36, 4 + ks * 0.05

    stage_labels = []
    for i, stage in enumerate(STAGES):
        cx = PIPE_X0 + PIPE_STEP * i
        _, width = mono.path(stage, 0, 0, lay.label_size)
        d, _ = mono.path(stage, cx - width / 2, PIPE_Y + 17 + lay.label_size, lay.label_size)
        stage_labels.append(d)

    # Infrastructure motif: network, cluster and service layers
    mx, my, hw, hh, gap = 968, 168, 132, 60, 62
    layers = [("network", my + gap), ("cluster", my), ("service", my - gap)]
    motif = []
    for idx, (label, cy) in enumerate(layers):
        stroke = p.accent if label == "service" else p.faint
        opacity = ("0.10" if label == "service" else "0.05")
        motif.append(f'<path d="{iso_plate(mx, cy, hw, hh)}" fill="{p.tint}" fill-opacity="{opacity}" '
                     f'stroke="{stroke}" stroke-width="1.5"/>')
        lx = mx + hw + 18
        d, _ = mono.path(label, lx + 10, cy + 4, 12)
        motif.append(f'<path d="M{mx + hw + 4} {cy}H{lx + 4}" stroke="{p.faint}" stroke-width="1"/>')
        motif.append(f'<path d="{d}" fill="{p.muted}"/>')
        if idx < 2:
            nxt = layers[idx + 1][1]
            for ox in (-hw, 0, hw):
                y0 = cy + (hh if ox == 0 else 0)
                y1 = nxt + (hh if ox == 0 else 0)
                motif.append(f'<path d="M{mx + ox} {y1}V{y0}" stroke="{p.faint}" stroke-width="1" '
                             f'stroke-dasharray="3 5"/>')
    # Network: a route across the bottom plate; cluster: a node grid
    ny = layers[0][1]
    motif.append(f'<path d="M{mx - 70} {ny}L{mx} {ny - 32}L{mx + 70} {ny}" fill="none" stroke="{p.muted}" '
                 f'stroke-width="1.2" stroke-opacity=".6"/>')
    cy_ = layers[1][1]
    for gx, gy in [(-56, 0), (0, -28), (56, 0), (0, 28), (0, 0)]:
        motif.append(f'<circle cx="{mx + gx}" cy="{cy_ + gy}" r="3" fill="{p.muted}" fill-opacity=".8"/>')
    # Service: three containers, the newest one appears at "deploy"
    sy = layers[2][1]
    for n, (ox, oy) in enumerate([(-58, 6), (0, -20), (58, 6)]):
        top, left, right = iso_cube(mx + ox, sy + oy + 10, 18)
        cls = ' class="released"' if n == 2 else ""
        col = p.accent if n == 2 else p.muted
        motif.append(f'<g{cls}><path d="{left}" fill="{col}" fill-opacity=".55"/>'
                     f'<path d="{right}" fill="{col}" fill-opacity=".35"/>'
                     f'<path d="{top}" fill="{col}" fill-opacity=".85"/></g>')

    if not lay.motif:
        motif = []

    nodes = []
    for i in range(len(STAGES)):
        cx = PIPE_X0 + PIPE_STEP * i
        nodes.append(f'<circle cx="{cx}" cy="{PIPE_Y}" r="6.5" fill="{p.card}" stroke="{p.faint}" stroke-width="2"/>')
        nodes.append(f'<circle class="s{i}" cx="{cx}" cy="{PIPE_Y}" r="6.5" fill="{p.accent}"/>')

    css = (
        pipeline_css(lay)
        + f".beacon{{transform-origin:{bx:.1f}px {by:.1f}px;animation:beacon 2.8s ease-out infinite}}"
        + "@keyframes beacon{0%{transform:scale(1);opacity:.55}70%,100%{transform:scale(2.6);opacity:0}}"
        + "@media (prefers-reduced-motion:reduce){*{animation:none!important}"
        + ".s0,.s1,.s2,.s3,.s4,.s5{fill-opacity:1}.released{opacity:1}.pulse{stroke-dashoffset:-9999}}"
    )

    title = f"{NAME}, {ROLE}"
    desc = ("A delivery pipeline of six stages, plan, build, test, scan, deploy and observe, "
            "next to three stacked infrastructure layers: network, cluster and service.")
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-labelledby="t d">
<title id="t">{escape(title)}</title>
<desc id="d">{escape(desc)}</desc>
<style>{css}</style>
<defs>
<pattern id="grid" width="24" height="24" patternUnits="userSpaceOnUse"><circle cx="1" cy="1" r="1" fill="{p.grid}"/></pattern>
<linearGradient id="fade" x1="0" x2="1"><stop offset=".35" stop-color="#fff" stop-opacity="0"/><stop offset="1" stop-color="#fff" stop-opacity="1"/></linearGradient>
<mask id="gridmask"><rect width="{W}" height="{H}" fill="url(#fade)"/></mask>
<clipPath id="card"><rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" rx="14"/></clipPath>
</defs>
<rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" rx="14" fill="{p.card}" stroke="{p.border}"/>
<g clip-path="url(#card)"><rect width="{W}" height="{H}" fill="url(#grid)" mask="url(#gridmask)"/></g>
<circle class="beacon" cx="{bx:.1f}" cy="{by:.1f}" r="{br + 1:.1f}" fill="{p.accent}"/>
<circle cx="{bx:.1f}" cy="{by:.1f}" r="{br:.1f}" fill="{p.accent}"/>
<path d="{kicker_d}" fill="{p.muted}"/>
<path d="{name_d}" fill="{p.ink}"/>
<path d="{role_d}" fill="{p.muted}"/>
<path d="M{PIPE_X0} {PIPE_Y}H{PIPE_X0 + PIPE_LEN}" stroke="{p.border}" stroke-width="2"/>
<path class="pulse" d="M{PIPE_X0} {PIPE_Y}H{PIPE_X0 + PIPE_LEN}" stroke="{p.accent}" stroke-width="2.5" stroke-linecap="round" fill="none"/>
{''.join(nodes)}
<g fill="{p.muted}">{''.join(f'<path d="{d}"/>' for d in stage_labels)}</g>
{''.join(motif)}
</svg>
"""


def main() -> None:
    out = ROOT / "assets"
    out.mkdir(exist_ok=True)
    for layout in (WIDE, COMPACT):
        for palette in (DARK, LIGHT):
            target = out / f"header{layout.name}-{palette.name}.svg"
            target.write_text(render(palette, layout), encoding="utf-8")
            print(f"wrote {target.relative_to(ROOT)} ({target.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
