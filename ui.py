"""RozgarAI visual design: colours, fonts, CSS, original illustrations and small HTML components.

Design idea
-----------
Calm deep-green "Margalla hills" base, with the vivid colours of Pakistani truck art (marigold,
vermilion, turquoise, magenta) used sparingly as accents. The hero scene is the one bold moment:
a dawn over the Margalla hills with the Faisal Mosque, Islamabad towers, a construction crane and a
textile mill. Six industry cards (IT, textile, telecom, energy, agriculture, construction) make the
page feel like Pakistan's real job market and work as one-click searches.

All illustrations are original vector art drawn in code. They load offline, are free of copyright
issues, and stay sharp on every screen. To use a real photograph instead, put a file called
hero.jpg (or .png / .webp) in the assets/ folder and it replaces the hero illustration.

This module only builds HTML/CSS strings. app.py decides where they appear.
"""

import base64
from functools import lru_cache
from pathlib import Path

import config

OWNER_NAME = "Engr. Umer Hayat Khan"
COPYRIGHT_YEAR = 2026
ASSETS_DIR = config.BASE_DIR / "assets"

# ----------------------------------------------------------------------------- palette
DEEP = "#0B3D36"        # Margalla green: hero, sidebar
FOREST = "#0F5F4F"
EMERALD = "#0F7A5F"     # primary actions, links
MINT = "#E3F2EC"        # soft surfaces
MARIGOLD = "#F2A20C"    # main call to action
VERMILION = "#E4572E"
TURQUOISE = "#1FA3A3"
MAGENTA = "#D9488B"
INK = "#14201D"
MUTED = "#566660"
LINE = "#D9E5DF"
PAPER = "#F4F7F5"


# ----------------------------------------------------------------------------- helpers
def _html(text):
    """Collapse HTML to one line so Markdown never mistakes indented tags for a code block."""
    return "".join(line.strip() for line in text.splitlines())


def _data_uri(svg):
    return "data:image/svg+xml;base64," + base64.b64encode(svg.encode("utf-8")).decode("ascii")


def _svg(width, height, inner, defs=""):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" '
            f'width="{width}" height="{height}"><defs>{defs}</defs>{inner}</svg>')


def _img(svg, css_class="", alt=""):
    return f'<img class="{css_class}" src="{_data_uri(svg)}" alt="{alt}"/>'


def _windows(x, y, w, h, cols, rows, lit="#F2A20C", seed=0):
    """A grid of small windows, some lit, in a repeatable pattern."""
    cell_w, cell_h = w / cols, h / rows
    out = []
    for r in range(rows):
        for c in range(cols):
            on = ((r * 7 + c * 3 + seed) % 5) in (0, 2)
            out.append(f'<rect x="{x + c * cell_w + cell_w * 0.28:.1f}" y="{y + r * cell_h + cell_h * 0.25:.1f}" '
                       f'width="{cell_w * 0.44:.1f}" height="{cell_h * 0.5:.1f}" rx="1" '
                       f'fill="{lit if on else DEEP}" opacity="{0.95 if on else 0.22}"/>')
    return "".join(out)


def _minaret(x, top, base):
    return (f'<rect x="{x - 4}" y="{top + 24}" width="8" height="{base - top - 24}" fill="#E6F0EC"/>'
            f'<rect x="{x + 1}" y="{top + 24}" width="3" height="{base - top - 24}" fill="#C5DAD3"/>'
            f'<rect x="{x - 6.5}" y="{top + 44}" width="13" height="3.5" rx="1" fill="#E6F0EC"/>'
            f'<polygon points="{x - 5.5},{top + 24} {x},{top} {x + 5.5},{top + 24}" fill="#E6F0EC"/>'
            f'<circle cx="{x}" cy="{top - 3}" r="2.4" fill="{MARIGOLD}"/>')


# ----------------------------------------------------------------------------- truck-art stripe
TRUCK_TILE = _svg(56, 14, (
    f'<rect width="56" height="14" fill="{DEEP}"/>'
    f'<polygon points="28,1 37,7 28,13 19,7" fill="{MARIGOLD}"/>'
    f'<polygon points="28,4 33,7 28,10 23,7" fill="{VERMILION}"/>'
    f'<circle cx="8" cy="7" r="2.6" fill="{TURQUOISE}"/>'
    f'<circle cx="48" cy="7" r="2.6" fill="{MAGENTA}"/>'
    f'<rect x="0" y="0" width="56" height="1.4" fill="{MARIGOLD}" opacity=".55"/>'
    f'<rect x="0" y="12.6" width="56" height="1.4" fill="{MARIGOLD}" opacity=".55"/>'))


# ----------------------------------------------------------------------------- hero scene
@lru_cache(maxsize=1)
def hero_svg():
    """Dawn over the Margalla hills: Faisal Mosque, Islamabad towers, crane and textile mill."""
    defs = (
        '<radialGradient id="halo" cx="50%" cy="50%" r="50%">'
        f'<stop offset="0" stop-color="{MARIGOLD}" stop-opacity=".55"/>'
        f'<stop offset="1" stop-color="{MARIGOLD}" stop-opacity="0"/></radialGradient>'
    )
    # drawn for a 700x440 box (ground at y=372), then moved right and up inside a 1440x380 canvas
    scene = []
    # sun and halo
    scene.append('<circle cx="430" cy="190" r="118" fill="url(#halo)"/>')
    scene.append(f'<circle cx="430" cy="190" r="50" fill="{MARIGOLD}"/>')
    # faisal mosque
    scene.append('<polygon points="185,372 230,262 275,372" fill="#E6F0EC"/>')
    scene.append('<polygon points="185,372 230,262 230,372" fill="#C5DAD3"/>')
    scene.append('<polygon points="209,372 230,296 251,372" fill="none" stroke="#B3CDC4" stroke-width="1.5"/>')
    scene.append(f'<path d="M217 372 V352 Q230 336 243 352 V372Z" fill="{FOREST}"/>')
    scene.append('<rect x="156" y="340" width="29" height="32" fill="#D6E6E0"/>')
    scene.append('<rect x="275" y="340" width="29" height="32" fill="#D6E6E0"/>')
    scene.append(f'<path d="M163 372 V356 Q170 348 177 356 V372Z M283 372 V356 Q290 348 297 356 V372Z" fill="{FOREST}" opacity=".8"/>')
    for x in (148, 172, 288, 312):
        scene.append(_minaret(x, 250, 372))
    # islamabad towers
    for (x, y, w, h, seed) in ((335, 306, 26, 66, 0), (364, 272, 32, 100, 2), (399, 312, 24, 60, 4), (426, 290, 28, 82, 1)):
        scene.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="#CFE2DB"/>')
        scene.append(f'<rect x="{x + w - 5}" y="{y}" width="5" height="{h}" fill="#B3CDC4"/>')
        scene.append(_windows(x + 2, y + 6, w - 8, h - 12, 3 if w < 30 else 4, max(3, int(h / 14)), seed=seed))
    # crane + building frame
    scene.append(f'<rect x="486" y="176" width="8" height="196" fill="{MARIGOLD}"/>')
    zig = " ".join(f"{486 if i % 2 == 0 else 494},{176 + i * 14}" for i in range(15))
    scene.append(f'<polyline points="{zig}" fill="none" stroke="#B87800" stroke-width="1.2"/>')
    scene.append(f'<polygon points="484,176 490,148 496,176" fill="{MARIGOLD}"/>')
    scene.append(f'<rect x="410" y="170" width="160" height="7" fill="{MARIGOLD}"/>')
    scene.append('<rect x="556" y="177" width="22" height="15" fill="#4B5B57"/>')
    scene.append(f'<line x1="490" y1="148" x2="412" y2="170" stroke="{MARIGOLD}" stroke-width="1.5"/>')
    scene.append(f'<line x1="490" y1="148" x2="566" y2="170" stroke="{MARIGOLD}" stroke-width="1.5"/>')
    scene.append('<line x1="440" y1="177" x2="440" y2="238" stroke="#E6F0EC" stroke-width="1.4"/>')
    scene.append(f'<rect x="434" y="238" width="12" height="9" rx="2" fill="{VERMILION}"/>')
    scene.append(f'<rect x="420" y="247" width="40" height="9" fill="{TURQUOISE}"/>')
    for k in range(4):
        y = 340 - k * 22
        scene.append(f'<rect x="504" y="{y}" width="52" height="3" fill="#E6F0EC"/>')
    for x in (504, 528, 553):
        scene.append(f'<rect x="{x}" y="274" width="3" height="98" fill="#CFE2DB"/>')
    scene.append('<rect x="504" y="318" width="52" height="54" fill="#B3CDC4" opacity=".55"/>')
    # textile mill
    scene.append('<rect x="574" y="334" width="116" height="38" fill="#D6E6E0"/>')
    for i in range(4):
        x = 574 + i * 29
        scene.append(f'<polygon points="{x},334 {x},312 {x + 29},334" fill="#C5DAD3"/>')
    scene.append('<rect x="592" y="270" width="12" height="64" fill="#E6F0EC"/>')
    scene.append(f'<rect x="592" y="286" width="12" height="6" fill="{VERMILION}"/>')
    scene.append(f'<rect x="592" y="298" width="12" height="6" fill="{VERMILION}"/>')
    scene.append('<rect x="642" y="284" width="11" height="50" fill="#E6F0EC"/>')
    scene.append(f'<rect x="642" y="298" width="11" height="5" fill="{VERMILION}"/>')
    for (cx, cy, r) in ((598, 256, 9), (607, 240, 12), (621, 222, 15), (648, 270, 8), (657, 256, 11)):
        scene.append(f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="#fff" opacity=".2"/>')
    scene.append(_windows(578, 340, 106, 26, 8, 2, seed=3))

    group = f'<g transform="translate(740,-60)">{"".join(scene)}</g>'

    # hills across the whole width (canvas 1440x380)
    hills = (
        f'<path d="M0 238 C150 178 270 214 420 178 C560 146 650 206 790 190 C930 174 1010 226 1150 204 '
        f'C1290 182 1370 214 1440 198 V380 H0Z" fill="#1E7A68" opacity=".5"/>'
        f'<path d="M0 282 C140 238 300 276 450 250 C610 222 720 270 880 258 C1040 246 1210 284 1440 250 V380 H0Z" '
        f'fill="#14695A" opacity=".85"/>'
    )
    # wind turbines on the far hills
    turbines = ""
    for (x, y, s) in ((792, 198, 0.95), (846, 208, 0.7)):
        blades = "".join(
            f'<g transform="rotate({a} {x} {y - 40 * s})"><polygon points="{x - 2},{y - 40 * s} {x + 2},{y - 40 * s} {x},{y - 40 * s - 30 * s}" fill="#E6F0EC" opacity=".85"/></g>'
            for a in (0, 120, 240))
        turbines += (f'<polygon points="{x - 2.2},{y} {x + 2.2},{y} {x + 1},{y - 40 * s} {x - 1},{y - 40 * s}" fill="#E6F0EC" opacity=".85"/>'
                     f'{blades}<circle cx="{x}" cy="{y - 40 * s}" r="3" fill="#fff"/>')
    ground = (f'<path d="M0 322 C200 306 420 330 700 318 C980 306 1200 328 1440 314 V380 H0Z" fill="{DEEP}"/>')
    return _svg(1440, 380, hills + turbines + group + ground, defs)


# ----------------------------------------------------------------------------- industry cards
def _arc(cx, cy, r, a1, a2):
    import math
    x1, y1 = cx + r * math.cos(math.radians(a1)), cy + r * math.sin(math.radians(a1))
    x2, y2 = cx + r * math.cos(math.radians(a2)), cy + r * math.sin(math.radians(a2))
    return f"M{x1:.1f} {y1:.1f} A{r} {r} 0 0 1 {x2:.1f} {y2:.1f}"


def _industry_scene(key):
    if key == "it":
        bg = "#DDF1EC"
        body = (
            '<rect x="0" y="120" width="40" height="80" fill="#B9DED3"/><rect x="34" y="96" width="34" height="104" fill="#A8D5CA"/>'
            '<rect x="72" y="132" width="30" height="68" fill="#B9DED3"/><rect x="256" y="104" width="38" height="96" fill="#A8D5CA"/>'
            '<rect x="298" y="128" width="30" height="72" fill="#B9DED3"/><rect x="326" y="92" width="34" height="108" fill="#A8D5CA"/>'
            '<circle cx="278" cy="58" r="12" fill="#fff"/><circle cx="294" cy="50" r="16" fill="#fff"/>'
            '<circle cx="312" cy="58" r="12" fill="#fff"/><rect x="278" y="58" width="34" height="12" fill="#fff"/>'
            f'<rect x="96" y="40" width="168" height="104" rx="9" fill="{DEEP}"/><rect x="104" y="48" width="152" height="88" rx="5" fill="{FOREST}"/>'
            f'<rect x="114" y="60" width="62" height="6" rx="3" fill="{MARIGOLD}"/><rect x="114" y="74" width="92" height="6" rx="3" fill="#fff" opacity=".85"/>'
            f'<rect x="126" y="88" width="70" height="6" rx="3" fill="{TURQUOISE}"/><rect x="126" y="102" width="46" height="6" rx="3" fill="{VERMILION}"/>'
            '<rect x="114" y="116" width="82" height="6" rx="3" fill="#fff" opacity=".85"/>'
            '<path d="M78 144 H282 L272 160 H88 Z" fill="#14695A"/><rect x="160" y="144" width="40" height="5" rx="2" fill="#0B3D36" opacity=".4"/>')
    elif key == "textile":
        bg = "#FBE3DC"
        body = (
            '<path d="M0 182 C60 162 120 198 180 180 S300 162 360 184 V200 H0Z" fill="#F2A20C"/>'
            '<path d="M0 192 C70 176 130 202 190 190 S310 176 360 194 V200 H0Z" fill="#D9488B"/>'
            '<rect x="20" y="120" width="132" height="62" fill="#E4572E"/>'
            + "".join(f'<polygon points="{20 + i * 33},120 {20 + i * 33},92 {53 + i * 33},120" fill="#D0431F"/>' for i in range(4))
            + '<rect x="44" y="58" width="14" height="40" fill="#B93A22"/><rect x="44" y="70" width="14" height="5" fill="#FBE3DC"/>'
            '<circle cx="54" cy="46" r="9" fill="#fff" opacity=".7"/><circle cx="64" cy="32" r="12" fill="#fff" opacity=".5"/>'
            + "".join(f'<rect x="{30 + c * 20}" y="{134 + r * 20}" width="12" height="10" rx="1" fill="#FBE3DC"/>' for c in range(6) for r in range(2))
            + '<rect x="206" y="80" width="62" height="74" rx="6" fill="#D9488B"/>'
            + "".join(f'<line x1="206" y1="{92 + i * 12}" x2="268" y2="{92 + i * 12}" stroke="#fff" stroke-opacity=".45" stroke-width="2"/>' for i in range(5))
            + '<rect x="198" y="72" width="78" height="11" rx="5" fill="#8A2D5F"/><rect x="198" y="151" width="78" height="11" rx="5" fill="#8A2D5F"/>'
            '<rect x="292" y="108" width="44" height="52" rx="5" fill="#1FA3A3"/>'
            + "".join(f'<line x1="292" y1="{118 + i * 11}" x2="336" y2="{118 + i * 11}" stroke="#fff" stroke-opacity=".45" stroke-width="2"/>' for i in range(4))
            + '<rect x="286" y="101" width="56" height="9" rx="4" fill="#0F6E6E"/><rect x="286" y="157" width="56" height="9" rx="4" fill="#0F6E6E"/>')
    elif key == "telecom":
        bg = "#E3E9F7"
        legs = ""
        for i, y in enumerate((86, 108, 130, 152)):
            half = 30 * (y - 50) / 120
            legs += f'<line x1="{180 - half:.1f}" y1="{y}" x2="{180 + half:.1f}" y2="{y}" stroke="#3B5BA9" stroke-width="2"/>'
            if i < 3:
                nh = 30 * (y + 22 - 50) / 120
                legs += f'<line x1="{180 - half:.1f}" y1="{y}" x2="{180 + nh:.1f}" y2="{y + 22}" stroke="#3B5BA9" stroke-width="1.4"/>'
        arcs = "".join(f'<path d="{_arc(180, 46, r, -62, 62)}" fill="none" stroke="#3B5BA9" stroke-width="3" stroke-linecap="round" opacity="{o}"/>'
                       f'<path d="{_arc(180, 46, r, 118, 242)}" fill="none" stroke="#3B5BA9" stroke-width="3" stroke-linecap="round" opacity="{o}"/>'
                       for r, o in ((16, 1), (28, .7), (40, .4)))
        body = (
            '<path d="M0 168 C60 150 130 176 200 160 S320 150 360 164 V200 H0Z" fill="#C9D5F0"/>'
            '<path d="M0 184 C80 170 160 192 240 180 S330 172 360 182 V200 H0Z" fill="#B3C3E8"/>'
            f'<line x1="150" y1="172" x2="180" y2="50" stroke="#3B5BA9" stroke-width="3"/><line x1="210" y1="172" x2="180" y2="50" stroke="#3B5BA9" stroke-width="3"/>'
            f'{legs}<rect x="178" y="30" width="4" height="22" fill="#3B5BA9"/><circle cx="180" cy="28" r="4" fill="{MARIGOLD}"/>'
            f'<circle cx="164" cy="108" r="8" fill="#fff" stroke="#3B5BA9" stroke-width="2.5"/><circle cx="198" cy="132" r="8" fill="#fff" stroke="#3B5BA9" stroke-width="2.5"/>'
            f'{arcs}'
            '<rect x="40" y="104" width="44" height="72" rx="9" fill="#3B5BA9"/><rect x="46" y="114" width="32" height="48" rx="3" fill="#fff"/>'
            f'<rect x="52" y="148" width="5" height="8" fill="{TURQUOISE}"/><rect x="60" y="142" width="5" height="14" fill="{TURQUOISE}"/>'
            f'<rect x="68" y="134" width="5" height="22" fill="{MARIGOLD}"/><circle cx="62" cy="124" r="4" fill="{VERMILION}"/>'
            '<rect x="296" y="124" width="4" height="48" fill="#3B5BA9" opacity=".6"/><polygon points="288,172 298,126 308,172" fill="none" stroke="#3B5BA9" stroke-width="2" opacity=".6"/>')
    elif key == "energy":
        bg = "#FFF1CF"
        rays = "".join(f'<line x1="{60 + 30 * __import__("math").cos(__import__("math").radians(a)):.1f}" y1="{56 + 30 * __import__("math").sin(__import__("math").radians(a)):.1f}" '
                       f'x2="{60 + 40 * __import__("math").cos(__import__("math").radians(a)):.1f}" y2="{56 + 40 * __import__("math").sin(__import__("math").radians(a)):.1f}" '
                       f'stroke="{MARIGOLD}" stroke-width="3" stroke-linecap="round"/>' for a in range(0, 360, 30))
        def turbine(x, base, s):
            top = base - 80 * s
            blades = "".join(f'<g transform="rotate({a} {x} {top})"><polygon points="{x - 2.5},{top} {x + 2.5},{top} {x},{top - 46 * s}" fill="#fff"/></g>' for a in (10, 130, 250))
            return (f'<polygon points="{x - 3.5},{base} {x + 3.5},{base} {x + 1.5},{top} {x - 1.5},{top}" fill="#fff"/>{blades}'
                    f'<circle cx="{x}" cy="{top}" r="4.5" fill="#fff" stroke="#E3C07A" stroke-width="1.5"/>')
        panels = ""
        for i, (x, y) in enumerate(((30, 160), (112, 156), (194, 160))):
            panels += (f'<polygon points="{x},{y} {x + 66},{y - 12} {x + 80},{y + 18} {x + 14},{y + 30}" fill="#1C6E9A"/>'
                       f'<line x1="{x + 22}" y1="{y - 4}" x2="{x + 36}" y2="{y + 26}" stroke="#fff" stroke-opacity=".6" stroke-width="1.5"/>'
                       f'<line x1="{x + 44}" y1="{y - 8}" x2="{x + 58}" y2="{y + 22}" stroke="#fff" stroke-opacity=".6" stroke-width="1.5"/>'
                       f'<line x1="{x + 7}" y1="{y + 12}" x2="{x + 73}" y2="{y}" stroke="#fff" stroke-opacity=".6" stroke-width="1.5"/>')
        body = (
            '<path d="M0 140 C80 118 160 148 240 130 S330 120 360 132 V200 H0Z" fill="#FFE2A0"/>'
            f'<circle cx="60" cy="56" r="22" fill="{MARIGOLD}"/>{rays}'
            f'{turbine(236, 148, 1.0)}{turbine(300, 140, 0.72)}{panels}')
    elif key == "agriculture":
        bg = "#EAF3D2"
        stalks = ""
        for i, x in enumerate(range(8, 360, 16)):
            h = 54 + (i * 7) % 18
            stalks += f'<line x1="{x}" y1="200" x2="{x}" y2="{200 - h}" stroke="#B89A22" stroke-width="2"/>'
            for k in range(4):
                y = 200 - h + k * 7
                stalks += (f'<ellipse cx="{x - 4}" cy="{y + 2}" rx="3.2" ry="6" fill="#E3B93C" transform="rotate(-28 {x - 4} {y + 2})"/>'
                           f'<ellipse cx="{x + 4}" cy="{y + 2}" rx="3.2" ry="6" fill="#E3B93C" transform="rotate(28 {x + 4} {y + 2})"/>')
        body = (
            '<path d="M0 120 C70 96 150 128 230 108 S330 98 360 112 V200 H0Z" fill="#CFE3A6"/>'
            '<path d="M0 144 C80 126 170 150 250 136 S330 128 360 138 V200 H0Z" fill="#B9D68A"/>'
            f'<circle cx="64" cy="52" r="24" fill="{MARIGOLD}"/>'
            f'{stalks}'
            f'<rect x="224" y="106" width="76" height="32" rx="7" fill="{VERMILION}"/><rect x="262" y="76" width="34" height="36" rx="5" fill="{DEEP}"/>'
            '<rect x="268" y="82" width="22" height="20" rx="3" fill="#CFE3A6"/><rect x="236" y="88" width="4.5" height="22" fill="#14201D"/>'
            '<circle cx="278" cy="140" r="24" fill="#14201D"/><circle cx="278" cy="140" r="11" fill="#8A8F8D"/><circle cx="278" cy="140" r="4" fill="#14201D"/>'
            '<circle cx="236" cy="150" r="15" fill="#14201D"/><circle cx="236" cy="150" r="7" fill="#8A8F8D"/>')
    else:  # construction
        bg = "#F6E7D6"
        zig = " ".join(f"{66 if i % 2 == 0 else 74},{38 + i * 10}" for i in range(14))
        floors = "".join(f'<rect x="188" y="{150 - k * 24}" width="116" height="4" fill="#fff"/>' for k in range(5))
        cols = "".join(f'<rect x="{x}" y="58" width="4" height="116" fill="#fff"/>' for x in (188, 226, 264, 300))
        body = (
            '<rect x="0" y="172" width="360" height="28" fill="#D9C3A5"/>'
            '<rect x="188" y="126" width="116" height="46" fill="#B7C9C2"/><rect x="188" y="102" width="116" height="24" fill="#B7C9C2" opacity=".55"/>'
            f'{cols}{floors}{_windows(190, 128, 112, 42, 6, 2, seed=1)}'
            f'<rect x="66" y="38" width="8" height="136" fill="{MARIGOLD}"/><polyline points="{zig}" fill="none" stroke="#B87800" stroke-width="1.2"/>'
            f'<polygon points="64,38 70,14 76,38" fill="{MARIGOLD}"/><rect x="12" y="34" width="190" height="7" fill="{MARIGOLD}"/>'
            '<rect x="2" y="41" width="22" height="15" fill="#4B5B57"/>'
            f'<line x1="70" y1="14" x2="14" y2="34" stroke="{MARIGOLD}" stroke-width="1.5"/><line x1="70" y1="14" x2="200" y2="34" stroke="{MARIGOLD}" stroke-width="1.5"/>'
            '<line x1="150" y1="41" x2="150" y2="96" stroke="#14201D" stroke-width="1.4"/>'
            f'<rect x="144" y="96" width="12" height="9" rx="2" fill="{VERMILION}"/><rect x="128" y="105" width="44" height="9" fill="{TURQUOISE}"/>'
            f'<path d="M296 66 A24 24 0 0 1 344 66 Z" fill="{MARIGOLD}"/><rect x="290" y="66" width="60" height="7" rx="3.5" fill="#D98E00"/>'
            f'<rect x="314" y="36" width="12" height="30" rx="3" fill="#D98E00"/>')
    return _svg(360, 200, f'<rect width="360" height="200" fill="{bg}"/>{body}')


INDUSTRIES = [
    ("it", "IT and software",
     "Software houses, AI teams and startups in Islamabad, Lahore and Karachi.",
     "Explore IT jobs", "Find entry-level IT and software jobs in Pakistan."),
    ("textile", "Textile and apparel",
     "Mills and export houses in Faisalabad, Sialkot and Karachi.",
     "Explore textile jobs", "Find entry-level jobs in the textile and apparel industry in Pakistan."),
    ("telecom", "Telecom and networks",
     "Network, data centre and engineering roles across the country.",
     "Explore telecom jobs", "Find entry-level telecom and networking jobs in Pakistan."),
    ("energy", "Energy and solar",
     "Solar, wind and power companies building the new grid.",
     "Explore energy jobs", "Find entry-level jobs in the energy and solar industry in Pakistan."),
    ("agriculture", "Agriculture and food",
     "Agri-tech, food processing and farming businesses.",
     "Explore agriculture jobs", "Find entry-level jobs in agriculture and food processing in Pakistan."),
    ("construction", "Construction and civil",
     "Civil, site and project roles on roads, housing and CPEC projects.",
     "Explore construction jobs", "Find entry-level construction and civil engineering jobs in Pakistan."),
]


def industry_art(key):
    return _img(_industry_scene(key), "rz-industry-art", alt=key)


# ----------------------------------------------------------------------------- page-banner icons
def _spot(key):
    if key == "search":
        inner = (
            '<path d="M70 96 V70 L84 60 L84 96Z M88 96 V50 L104 46 V96Z M108 96 V64 L126 58 V96Z" fill="#1B6F5E"/>'
            f'<circle cx="62" cy="46" r="26" fill="#fff" fill-opacity=".1" stroke="{MARIGOLD}" stroke-width="6"/>'
            f'<line x1="82" y1="66" x2="102" y2="86" stroke="{MARIGOLD}" stroke-width="8" stroke-linecap="round"/>'
            f'<path d="M62 56 C56 48 52 44 52 40 A10 10 0 0 1 72 40 C72 44 68 48 62 56Z" fill="#fff"/><circle cx="62" cy="40" r="3.6" fill="{DEEP}"/>')
    elif key == "cv":
        inner = (
            '<rect x="46" y="10" width="64" height="82" rx="7" fill="#fff"/>'
            f'<circle cx="64" cy="30" r="8" fill="{TURQUOISE}"/><rect x="78" y="24" width="24" height="5" rx="2.5" fill="#B9CCC5"/><rect x="78" y="34" width="16" height="5" rx="2.5" fill="#B9CCC5"/>'
            '<rect x="56" y="50" width="44" height="4" rx="2" fill="#D3E0DA"/><rect x="56" y="60" width="44" height="4" rx="2" fill="#D3E0DA"/><rect x="56" y="70" width="28" height="4" rx="2" fill="#D3E0DA"/>'
            f'<circle cx="104" cy="78" r="15" fill="{MARIGOLD}"/><path d="M96 78 L102 84 L113 72" fill="none" stroke="#fff" stroke-width="4" stroke-linecap="round" stroke-linejoin="round"/>')
    elif key == "match":
        inner = (
            f'<path d="{_arc(80, 76, 46, 180, 240)}" fill="none" stroke="{VERMILION}" stroke-width="13"/>'
            f'<path d="{_arc(80, 76, 46, 240, 300)}" fill="none" stroke="{MARIGOLD}" stroke-width="13"/>'
            f'<path d="{_arc(80, 76, 46, 300, 360)}" fill="none" stroke="#5FD3A8" stroke-width="13"/>'
            '<line x1="80" y1="76" x2="108" y2="46" stroke="#fff" stroke-width="5" stroke-linecap="round"/>'
            f'<circle cx="80" cy="76" r="8" fill="#fff"/><circle cx="80" cy="76" r="3" fill="{DEEP}"/>')
    elif key == "roadmap":
        inner = (
            f'<path d="M18 82 C48 82 40 52 70 52 S96 24 128 26" fill="none" stroke="{MARIGOLD}" stroke-width="5" stroke-dasharray="2 10" stroke-linecap="round"/>'
            f'<circle cx="22" cy="82" r="9" fill="#fff"/><circle cx="70" cy="52" r="9" fill="#fff"/>'
            f'<circle cx="22" cy="82" r="4" fill="{TURQUOISE}"/><circle cx="70" cy="52" r="4" fill="{TURQUOISE}"/>'
            f'<line x1="130" y1="14" x2="130" y2="46" stroke="#fff" stroke-width="3"/><polygon points="130,14 150,21 130,28" fill="{VERMILION}"/>'
            f'<circle cx="130" cy="48" r="4" fill="#fff"/>')
    elif key == "interview":
        inner = (
            '<path d="M24 18 H94 a8 8 0 0 1 8 8 V54 a8 8 0 0 1 -8 8 H52 L38 76 V62 H24 a8 8 0 0 1 -8 -8 V26 a8 8 0 0 1 8 -8Z" fill="#fff"/>'
            '<rect x="28" y="30" width="58" height="5" rx="2.5" fill="#B9CCC5"/><rect x="28" y="42" width="38" height="5" rx="2.5" fill="#B9CCC5"/>'
            f'<path d="M72 50 H130 a8 8 0 0 1 8 8 V82 a8 8 0 0 1 -8 8 H120 V102 L106 90 H72 a8 8 0 0 1 -8 -8 V58 a8 8 0 0 1 8 -8Z" fill="{MARIGOLD}" transform="translate(0,-14)"/>'
            f'<rect x="76" y="48" width="50" height="5" rx="2.5" fill="{DEEP}" opacity=".6"/><rect x="76" y="60" width="32" height="5" rx="2.5" fill="{DEEP}" opacity=".6"/>')
    else:  # tracker
        cards = ((20, ((12, TURQUOISE), (40, MARIGOLD), (68, MARIGOLD))), (66, ((12, VERMILION), (40, TURQUOISE))), (112, ((12, "#5FD3A8"),)))
        inner = "".join(
            f'<rect x="{x}" y="6" width="38" height="88" rx="6" fill="#fff" fill-opacity=".14"/>'
            + "".join(f'<rect x="{x + 5}" y="{y + 6}" width="28" height="22" rx="4" fill="{c}"/>' for y, c in items)
            for x, items in cards)
    return _svg(160, 104, inner)


# ----------------------------------------------------------------------------- logo
def logo_svg():
    return _svg(64, 64, (
        f'<rect width="64" height="64" rx="15" fill="{EMERALD}"/>'
        f'<circle cx="41" cy="25" r="9" fill="{MARIGOLD}"/>'
        f'<path d="M0 50 C12 34 26 44 36 34 C46 24 56 38 64 36 V64 H0Z" fill="{DEEP}"/>'
        f'<path d="M0 58 C14 48 28 56 40 48 C50 42 58 50 64 48 V64 H0Z" fill="{FOREST}"/>'))


# ----------------------------------------------------------------------------- components
def _hero_photo():
    for name in ("hero.jpg", "hero.jpeg", "hero.png", "hero.webp"):
        path = ASSETS_DIR / name
        if path.is_file() and path.stat().st_size < 6 * 1024 * 1024:
            mime = {"jpg": "jpeg", "jpeg": "jpeg", "png": "png", "webp": "webp"}[name.rsplit(".", 1)[1]]
            return f"data:image/{mime};base64," + base64.b64encode(path.read_bytes()).decode("ascii")
    return None


def hero():
    photo = _hero_photo()
    art = (f'<div class="rz-hero-photo" style="background-image:url({photo})"></div>' if photo
           else _img(hero_svg(), "rz-hero-art", alt="Dawn over the Margalla hills with Pakistani industry"))
    return _html(f"""
        <section class="rz-hero">
          {art}
          <div class="rz-hero-copy">
            <h1>Find work that fits. Know where you stand.</h1>
            <p>Search live openings across Pakistan, check your CV against any role, and keep track of every application in one place.</p>
            <div class="rz-pills"><span>Live job search</span><span>CV and match analysis</span><span>Interview practice</span></div>
          </div>
          <div class="rz-stripe"></div>
        </section>""")


def page_banner(title, subtitle, spot):
    return _html(f"""
        <section class="rz-banner">
          <div class="rz-banner-copy"><h2>{title}</h2><p>{subtitle}</p></div>
          {_img(_spot(spot), "rz-banner-art", alt="")}
          <div class="rz-stripe rz-stripe-thin"></div>
        </section>""")


_STAT_ICONS = {
    "saved": '<path d="M7 3h10v18l-5-3.5L7 21z"/>',
    "applied": '<path d="M3 11.5 21 4l-7.5 17-2.5-7.5z"/>',
    "interview": '<rect x="4" y="5" width="16" height="15" rx="2"/><path d="M4 10h16M9 3v4M15 3v4"/>',
    "selected": '<circle cx="12" cy="12" r="9"/><path d="m8 12.5 3 3 5-6"/>',
    "interested": '<path d="m12 3 2.7 5.6 6.1.9-4.4 4.3 1 6.1L12 17l-5.4 2.9 1-6.1-4.4-4.3 6.1-.9z"/>',
    "preparing": '<path d="M4 20l1-4L16 5l3 3L8 19z"/>',
    "rejected": '<circle cx="12" cy="12" r="9"/><path d="m9 9 6 6M15 9l-6 6"/>',
}

_STAT_COLOURS = {"saved": EMERALD, "applied": TURQUOISE, "interview": MARIGOLD, "selected": "#2E9E5B",
                 "interested": EMERALD, "preparing": MAGENTA, "rejected": VERMILION}


def stat_tiles(items, columns=4):
    """items: list of (label, value, icon_key)."""
    tiles = "".join(
        f'<div class="rz-tile" style="--tile:{_STAT_COLOURS[key]}">'
        f'<span class="rz-tile-icon"><svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" '
        f'stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">{_STAT_ICONS[key]}</svg></span>'
        f'<span class="rz-tile-value">{value}</span><span class="rz-tile-label">{label}</span></div>'
        for label, value, key in items)
    return _html(f'<div class="rz-tiles" style="--cols:{columns}">{tiles}</div>')


def industry_card_body(key, title, blurb):
    return _html(f'{industry_art(key)}<div class="rz-industry-text"><h4>{title}</h4><p>{blurb}</p></div>')


def sidebar_brand():
    return _html(f"""
        <div class="rz-brand">
          <img src="{_data_uri(logo_svg())}" alt="RozgarAI logo"/>
          <div><div class="rz-wordmark">RozgarAI</div><div class="rz-urdu">روزگار</div></div>
        </div>
        <div class="rz-brand-tag">Your career assistant for Pakistan</div>""")


def sidebar_footer():
    return _html(f"""
        <div class="rz-side-footer">
          <div>&copy; {COPYRIGHT_YEAR} RozgarAI. All rights reserved.</div>
          <div>Owner: {OWNER_NAME}</div>
        </div>""")


def footer():
    return _html(f"""
        <footer class="rz-footer">
          <div class="rz-stripe rz-stripe-thin"></div>
          <div class="rz-footer-body">
            <div>
              <strong>RozgarAI</strong>
              <span>RozgarAI helps you search, prepare and track. It never applies to jobs or sends messages for you.</span>
            </div>
            <div class="rz-footer-rights">
              <div>&copy; {COPYRIGHT_YEAR} RozgarAI. All rights reserved.</div>
              <div>Owner: {OWNER_NAME}</div>
            </div>
          </div>
        </footer>""")


# ----------------------------------------------------------------------------- CSS
CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Bricolage+Grotesque:opsz,wght@12..96,600;12..96,700&family=Plus+Jakarta+Sans:wght@400;500;600;700&family=Noto+Nastaliq+Urdu:wght@500&display=swap');

:root{
  --deep:__DEEP__; --forest:__FOREST__; --emerald:__EMERALD__; --mint:__MINT__;
  --marigold:__MARIGOLD__; --vermilion:__VERMILION__; --turquoise:__TURQUOISE__;
  --ink:__INK__; --muted:__MUTED__; --line:__LINE__; --paper:__PAPER__;
  --display:'Bricolage Grotesque','Segoe UI',system-ui,sans-serif;
  --body:'Plus Jakarta Sans','Segoe UI',system-ui,sans-serif;
  --truck:url("__TRUCK__");
}

/* ---- page frame ---- */
.stApp{background:var(--paper);}
.block-container{max-width:1180px;padding:1.4rem 2rem 7rem;}
header[data-testid="stHeader"]{background:transparent;}
div[data-testid="stToolbar"],#MainMenu,footer[data-testid="stFooter"],.stDeployButton{display:none!important;}
.stApp p,.stApp li,.stApp label,.stApp input,.stApp textarea,.stApp button,.stApp td,.stApp th,.stApp caption{font-family:var(--body);}
.stApp h1,.stApp h2,.stApp h3,.stApp h4{font-family:var(--display);color:var(--ink);letter-spacing:-.01em;}
.stApp h3{font-size:1.35rem;margin:0 0 .5rem;padding:0;}
:focus-visible{outline:3px solid var(--marigold)!important;outline-offset:2px;}

/* ---- truck-art stripe ---- */
.rz-stripe{position:absolute;left:0;right:0;bottom:0;height:14px;background:var(--truck) repeat-x;}
.rz-stripe-thin{height:10px;background-size:auto 10px;}

/* ---- hero ---- */
.rz-hero{position:relative;overflow:hidden;border-radius:24px;min-height:510px;padding:58px 52px 0;color:#fff;
  background:linear-gradient(to top,#0B3D36 50px,rgba(11,61,54,0) 50px),linear-gradient(160deg,#08302B 0%,#0F5F4F 58%,#1E8A72 100%);}
.rz-hero>.rz-stripe{bottom:50px;}
.rz-hero-copy{position:relative;z-index:2;max-width:640px;}
.rz-hero h1{font-size:clamp(2rem,3.9vw,3.05rem);line-height:1.08;color:#fff!important;margin:0 0 16px;padding:0;font-weight:700;}
.rz-hero p{color:#D3E8E0;font-size:1.06rem;line-height:1.6;max-width:44ch;margin:0 0 22px;}
.rz-pills span{display:inline-block;padding:7px 14px;border:1px solid rgba(255,255,255,.3);border-radius:999px;margin:0 8px 8px 0;font-size:.86rem;color:#EAF5F1;background:rgba(255,255,255,.07);}
.rz-hero-art{position:absolute;left:0;right:0;bottom:64px;width:100%;height:70%;object-fit:cover;object-position:right bottom;z-index:1;}
.rz-hero-photo{position:absolute;inset:0;background-size:cover;background-position:center;z-index:1;}
.rz-hero-photo::after{content:"";position:absolute;inset:0;background:linear-gradient(90deg,rgba(8,48,43,.92) 0%,rgba(8,48,43,.55) 55%,rgba(8,48,43,.15) 100%);}

/* ---- page banner ---- */
.rz-banner{position:relative;overflow:hidden;border-radius:18px;padding:30px 34px 38px;margin-bottom:20px;color:#fff;
  background:linear-gradient(120deg,#0B3D36 0%,#0F5F4F 100%);display:flex;align-items:center;justify-content:space-between;gap:20px;}
.rz-banner h2{color:#fff!important;font-size:1.9rem;margin:0 0 6px;padding:0;}
.rz-banner p{color:#CFE6DE;margin:0;max-width:52ch;font-size:1rem;line-height:1.55;}
.rz-banner-art{width:150px;height:auto;flex:none;}

/* ---- search card that overlaps the hero ---- */
.st-key-hero_search{position:relative;z-index:5;width:calc(100% - 56px)!important;box-sizing:border-box;margin:-44px auto 0;padding:18px 20px 12px;background:#fff;border:1px solid var(--line);
  border-radius:16px;box-shadow:0 18px 40px -14px rgba(11,61,54,.38);}
.st-key-hero_search [data-testid="stForm"]{border:0;padding:0;}
.st-key-chips [data-testid="stHorizontalBlock"]{flex-wrap:wrap;gap:8px;}
.st-key-chips [data-testid="stColumn"]{flex:0 0 auto!important;width:auto!important;min-width:0!important;}
.st-key-chips button{border-radius:999px;font-size:.84rem;padding:4px 14px;min-height:0;background:var(--mint);border:1px solid #BFE0D4;color:var(--deep);}
.st-key-chips button:hover{background:#D3EBE1;border-color:var(--emerald);color:var(--deep);}

/* ---- stat tiles ---- */
.rz-tiles{display:grid;grid-template-columns:repeat(var(--cols,4),minmax(0,1fr));gap:14px;margin:24px 0 26px;}
.rz-tile{position:relative;background:#fff;border:1px solid var(--line);border-left:5px solid var(--tile);border-radius:12px;padding:14px 16px;
  display:grid;grid-template-columns:auto 1fr;column-gap:12px;align-items:center;}
.rz-tile-icon{grid-row:1 / span 2;color:var(--tile);background:color-mix(in srgb,var(--tile) 12%,#fff);width:42px;height:42px;border-radius:10px;display:grid;place-items:center;}
.rz-tile-value{font-family:var(--display);font-size:1.7rem;font-weight:700;line-height:1;color:var(--ink);}
.rz-tile-label{font-size:.84rem;color:var(--muted);}

/* ---- section headings and cards ---- */
.rz-section{margin:30px 0 4px;}
.rz-section h3{margin:0;}
.rz-section p{color:var(--muted);margin:2px 0 0;}
.st-key-cv_card,.st-key-next_card{background:#fff;border:1px solid var(--line);border-radius:14px;padding:20px 22px;min-height:250px;}
[class*="st-key-ind_"]{background:#fff;border:1px solid var(--line);border-radius:16px;overflow:hidden;padding:0;gap:0;}
[class*="st-key-ind_"] [data-testid="stElementContainer"]:has(.rz-industry-art){margin:0;}
.rz-industry-art{display:block;width:100%;height:auto;}
.rz-industry-text{padding:14px 18px 6px;}
.rz-industry-text h4{font-size:1.1rem;margin:0 0 4px;padding:0;}
.rz-industry-text p{color:var(--muted);font-size:.9rem;line-height:1.5;margin:0;min-height:2.8em;}
[class*="st-key-ind_"] [data-testid="stButton"]{padding:6px 18px 18px;}

/* ---- buttons ---- */
.stButton>button,[data-testid="stFormSubmitButton"]>button,[data-testid="stDownloadButton"]>button{border-radius:10px;font-weight:600;border:1px solid #BFD3CB;background:#fff;color:var(--deep);transition:background .15s,border-color .15s;}
.stButton>button:hover,[data-testid="stDownloadButton"]>button:hover{border-color:var(--emerald);color:var(--emerald);background:var(--mint);}
button[data-testid^="stBaseButton-primary"]{background:var(--marigold);border:1px solid #D98E00;color:#2B1D00;box-shadow:0 2px 0 #C98100;}
button[data-testid^="stBaseButton-primary"]:hover{background:#FFB421;border-color:#D98E00;color:#2B1D00;}
button[data-testid^="stBaseButton-primary"]:active{box-shadow:none;transform:translateY(1px);}

[data-testid="stFormSubmitButton"]>button{width:100%;}

/* ---- inputs ---- */
div[data-baseweb="input"],div[data-baseweb="textarea"],div[data-baseweb="select"]>div{background:#fff!important;border-radius:10px!important;border-color:var(--line)!important;}
div[data-baseweb="input"]:focus-within,div[data-baseweb="textarea"]:focus-within,div[data-baseweb="select"]>div:focus-within{border-color:var(--emerald)!important;box-shadow:0 0 0 3px rgba(15,122,95,.16)!important;}
[data-testid="stFileUploaderDropzone"]{background:var(--mint);border:1.5px dashed var(--emerald);border-radius:14px;}
[data-testid="stForm"]{border-radius:14px;border-color:var(--line);background:#fff;}
[data-testid="stExpander"]{border-radius:12px;border-color:var(--line);background:#fff;}
[data-testid="stStatusWidget"],[data-testid="stStatus"]{border-radius:12px;border-color:var(--line);background:#fff;}
[data-testid="stDataFrame"]{border:1px solid var(--line);border-radius:12px;overflow:hidden;}
button[data-baseweb="tab"][aria-selected="true"]{color:var(--deep);}
div[data-baseweb="tab-highlight"]{background:var(--marigold)!important;height:3px;}

/* ---- chat ---- */
[data-testid="stChatMessage"]{border-radius:14px;padding:14px 18px;margin-bottom:10px;background:#fff;border:1px solid var(--line);}
[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]){background:var(--mint);border-color:#BFE0D4;}
[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarAssistant"]){border-left:5px solid var(--emerald);}
[data-testid="stChatInput"]{border-radius:14px;border:1.5px solid var(--emerald);background:#fff;}
[data-testid="stChatMessageAvatarUser"]{background:var(--turquoise)!important;}
[data-testid="stChatMessageAvatarAssistant"]{background:var(--emerald)!important;}
.rz-chat-title{margin:34px 0 10px;}

/* ---- sidebar ---- */
[data-testid="stSidebar"]{background:linear-gradient(180deg,#0B3D36 0%,#08302B 100%);border-right:0;}
[data-testid="stSidebar"] *{color:#DDEEE8;}
[data-testid="stSidebar"] hr{border-color:rgba(255,255,255,.14);}
.rz-brand{display:flex;align-items:center;gap:12px;margin:6px 0 4px;}
.rz-brand img{width:46px;height:46px;}
.rz-wordmark{font-family:var(--display);font-size:1.6rem;font-weight:700;color:#fff!important;line-height:1.05;}
.rz-urdu{font-family:'Noto Nastaliq Urdu','Segoe UI',serif;font-size:1rem;color:var(--marigold)!important;line-height:1.7;}
.rz-brand-tag{font-size:.84rem;color:#A9CBC0!important;margin:0 0 14px;}
[data-testid="stSidebar"] [role="radiogroup"]{gap:2px;}
/* radio options: new Streamlit markup (stRadioOption) and older markup (baseweb) */
[data-testid="stSidebar"] label[data-testid="stRadioOption"],[data-testid="stSidebar"] label[data-baseweb="radio"]{padding:9px 12px;border-radius:10px;width:100%;margin:0;border-left:4px solid transparent;cursor:pointer;}
[data-testid="stSidebar"] label[data-testid="stRadioOption"]>div>div:first-child{display:none;}
[data-testid="stSidebar"] label[data-baseweb="radio"]>div:first-child{display:none;}
[data-testid="stSidebar"] label[data-testid="stRadioOption"]:hover,[data-testid="stSidebar"] label[data-baseweb="radio"]:hover{background:rgba(255,255,255,.07);}
[data-testid="stSidebar"] label[data-testid="stRadioOption"]:has(input:checked),[data-testid="stSidebar"] label[data-baseweb="radio"]:has(input:checked){background:rgba(242,162,12,.16);border-left-color:var(--marigold);}
[data-testid="stSidebar"] label[data-testid="stRadioOption"]:has(input:checked) p,[data-testid="stSidebar"] label[data-baseweb="radio"]:has(input:checked) p{color:#fff!important;font-weight:700;}
[data-testid="stSidebar"] .stButton>button{background:rgba(255,255,255,.08);border:1px solid rgba(255,255,255,.2);color:#fff;}
[data-testid="stSidebar"] .stButton>button:hover{background:rgba(255,255,255,.16);border-color:var(--marigold);color:#fff;}
[data-testid="stSidebar"] [data-testid="stCaptionContainer"] *{color:#A9CBC0!important;font-size:.8rem;}
.rz-side-footer{margin-top:18px;padding-top:14px;border-top:1px solid rgba(255,255,255,.14);font-size:.78rem;line-height:1.6;color:#A9CBC0!important;}

/* ---- footer ---- */
.rz-footer{position:relative;margin-top:46px;background:#fff;border:1px solid var(--line);border-radius:16px;overflow:hidden;}
.rz-footer .rz-stripe{top:0;bottom:auto;}
.rz-footer-body{display:flex;justify-content:space-between;gap:24px;flex-wrap:wrap;padding:30px 28px 22px;font-size:.88rem;color:var(--muted);}
.rz-footer-body strong{display:block;font-family:var(--display);font-size:1.1rem;color:var(--ink);margin-bottom:4px;}
.rz-footer-body span{display:block;max-width:46ch;line-height:1.55;}
.rz-footer-rights{text-align:right;line-height:1.7;color:var(--ink);}

/* ---- small screens ---- */
@media (max-width:760px){
  .block-container{padding:1rem 1rem 7rem;}
  .rz-hero{padding:34px 22px 0;min-height:560px;}
  .rz-hero-art{height:52%;}
  .rz-banner{flex-direction:column;align-items:flex-start;padding:24px 22px 34px;}
  .rz-banner-art{width:110px;}
  .rz-tiles{grid-template-columns:repeat(2,minmax(0,1fr));}
  .st-key-hero_search{width:calc(100% - 20px)!important;margin:-36px auto 0;}
  .rz-footer-rights{text-align:left;}
}
@media (prefers-reduced-motion:reduce){*{transition:none!important;animation:none!important;}}
</style>
"""


def css():
    """Return the full <style> block with the palette and stripe filled in."""
    return (CSS.replace("__DEEP__", DEEP).replace("__FOREST__", FOREST).replace("__EMERALD__", EMERALD)
            .replace("__MINT__", MINT).replace("__MARIGOLD__", MARIGOLD).replace("__VERMILION__", VERMILION)
            .replace("__TURQUOISE__", TURQUOISE).replace("__INK__", INK).replace("__MUTED__", MUTED)
            .replace("__LINE__", LINE).replace("__PAPER__", PAPER).replace("__TRUCK__", _data_uri(TRUCK_TILE)))
