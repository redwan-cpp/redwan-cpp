"""Draws the profile SVGs in assets/ from live GitHub data. Needs only Python and the gh CLI."""
import json
import math
import pathlib
import subprocess
from html import escape

LOGIN = "redwan-cpp"
OUT = pathlib.Path(__file__).parent / "assets"
NAVY, INK, PANEL, RED, CREAM, AMBER, BLUE, MUTED = (
    "#0f1730", "#0a0f1f", "#141d3a", "#e5383b", "#f6e7cb", "#f2a541", "#3f62a8", "#8c9abf")
MONO = "ui-monospace,SFMono-Regular,Menlo,Consolas,'DejaVu Sans Mono',monospace"

# 5x7 pixel font: one string per glyph, rows separated by "/".
FONT = {k: v.split("|" if k == "/" else "/") for k, v in {
    "A": ".###./#...#/#...#/#####/#...#/#...#/#...#", "B": "####./#...#/#...#/####./#...#/#...#/####.",
    "C": ".####/#..../#..../#..../#..../#..../.####", "D": "####./#...#/#...#/#...#/#...#/#...#/####.",
    "E": "#####/#..../#..../####./#..../#..../#####", "F": "#####/#..../#..../####./#..../#..../#....",
    "G": ".####/#..../#..../#..##/#...#/#...#/.####", "H": "#...#/#...#/#...#/#####/#...#/#...#/#...#",
    "I": "#####/..#../..#../..#../..#../..#../#####", "J": "..###/...#./...#./...#./...#./#..#./.##..",
    "K": "#...#/#..#./#.#../##.../#.#../#..#./#...#", "L": "#..../#..../#..../#..../#..../#..../#####",
    "M": "#...#/##.##/#.#.#/#.#.#/#...#/#...#/#...#", "N": "#...#/##..#/#.#.#/#..##/#...#/#...#/#...#",
    "O": ".###./#...#/#...#/#...#/#...#/#...#/.###.", "P": "####./#...#/#...#/####./#..../#..../#....",
    "Q": ".###./#...#/#...#/#...#/#.#.#/#..#./.##.#", "R": "####./#...#/#...#/####./#.#../#..#./#...#",
    "S": ".####/#..../#..../.###./....#/....#/####.", "T": "#####/..#../..#../..#../..#../..#../..#..",
    "U": "#...#/#...#/#...#/#...#/#...#/#...#/.###.", "V": "#...#/#...#/#...#/#...#/#...#/.#.#./..#..",
    "W": "#...#/#...#/#...#/#.#.#/#.#.#/##.##/#...#", "X": "#...#/#...#/.#.#./..#../.#.#./#...#/#...#",
    "Y": "#...#/#...#/.#.#./..#../..#../..#../..#..", "Z": "#####/....#/...#./..#../.#.../#..../#####",
    "0": ".###./#...#/#..##/#.#.#/##..#/#...#/.###.", "1": "..#../.##../..#../..#../..#../..#../.###.",
    "2": ".###./#...#/....#/...#./..#../.#.../#####", "3": "####./....#/....#/.###./....#/....#/####.",
    "4": "#...#/#...#/#...#/#####/....#/....#/....#", "5": "#####/#..../####./....#/....#/#...#/.###.",
    "6": ".###./#..../#..../####./#...#/#...#/.###.", "7": "#####/....#/...#./..#../..#../..#../..#..",
    "8": ".###./#...#/#...#/.###./#...#/#...#/.###.", "9": ".###./#...#/#...#/.####/....#/....#/.###.",
    "#": ".#.#./.#.#./#####/.#.#./#####/.#.#./.#.#.", "!": "..#../..#../..#../..#../..#../...../..#..",
    ">": ".#.../..#../...#./....#/...#./..#../.#...", ".": "...../...../...../...../...../.##../.##..",
    "-": "...../...../...../####./...../...../.....", "_": "...../...../...../...../...../...../#####",
    "/": "....#|....#|...#.|..#..|.#...|#....|#....", " ": "...../...../...../...../...../...../.....",
}.items()}


def rect(x, y, w, h, fill, extra=""):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{fill}" {extra}/>'


def sprite(rows, colors, x, y, s):
    """Draw rows of characters as s-pixel squares, merging horizontal runs into one path per color."""
    paths = {}
    for r, row in enumerate(rows):
        c = 0
        while c < len(row):
            end = c
            while end < len(row) and row[end] == row[c]:
                end += 1
            if row[c] in colors:
                paths.setdefault(colors[row[c]], []).append(
                    f"M{x + c * s} {y + r * s}h{(end - c) * s}v{s}h-{(end - c) * s}z")
            c = end
    return "".join(f'<path fill="{k}" d="{"".join(v)}"/>' for k, v in paths.items())


def ptext(text, x, y, s, fill):
    rows = [".".join(FONT[ch][r] for ch in text.upper()) for r in range(7)]
    return sprite(rows, {"#": fill}, x, y, s)


def pwidth(text, s):
    return (len(text) * 6 - 1) * s


def svg(name, w, h, title, body, css=""):
    css += "@media (prefers-reduced-motion:reduce){*{animation:none!important}}"
    (OUT / name).write_text(
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" '
        f'role="img" aria-label="{escape(title, quote=True)}"><title>{escape(title)}</title>'
        f"<style>{css}</style>{body}</svg>\n")


def fetch():
    query = """query($login:String!){user(login:$login){
      repositories(privacy:PUBLIC,ownerAffiliations:OWNER,isFork:false){totalCount}
      contributionsCollection{contributionCalendar{totalContributions
        weeks{contributionDays{contributionCount}}}}}}"""
    raw = subprocess.run(["gh", "api", "graphql", "-f", f"query={query}", "-f", f"login={LOGIN}"],
                         check=True, capture_output=True, text=True, timeout=60).stdout
    user = json.loads(raw)["data"]["user"]
    cal = user["contributionsCollection"]["contributionCalendar"]
    weeks = [[d["contributionCount"] for d in w["contributionDays"]] for w in cal["weeks"]]
    best = run = 0
    for count in (d for w in weeks for d in w):
        run = run + 1 if count else 0
        best = max(best, run)
    return {"total": cal["totalContributions"], "weeks": [sum(w) for w in weeks], "streak": best,
            "active": sum(1 for w in weeks for d in w if d), "repos": user["repositories"]["totalCount"]}


def hero(data):
    u = 4  # one art pixel

    def r(x, y, w, h, fill, extra=""):
        return rect(x * u, y * u, w * u, h * u, fill, extra)

    b = [r(0, 0, 220, 90, NAVY)]
    b += [r(x, 0, 1, 76, "#131c39") for x in range(4, 220, 10)]
    b += [r(0, 74, 220, 2, "#26305a"), r(0, 76, 220, 14, "#21162c")]
    b += [r(0, y, 220, 1, "#2d1d38") for y in (80, 85)]

    # Window: the skyline is the last 28 weeks of contributions, one building per week.
    b += [r(8, 8, 66, 44, "#4a2c3a"), r(10, 10, 62, 40, "#080d20"), r(10, 34, 62, 16, "#1a1c46")]
    for i, (x, y) in enumerate([(14, 14), (22, 20), (29, 12), (36, 24), (44, 15), (50, 21), (18, 28), (68, 27)]):
        b.append(r(x, y, 1, 1, CREAM, f'class="tw" style="animation-delay:-{i * .7:.1f}s"'))
    b.append(sprite(["..###.", ".####.", "####..", "####..", ".#####", "..###."], {"#": CREAM}, 60 * u, 13 * u, u))
    weeks = data["weeks"][-28:]
    peak = max(weeks) or 1
    for i, n in enumerate(weeks):
        x, tall = 13 + i * 2, 2 + round(22 * math.sqrt(n / peak)) if n else 2
        b.append(r(x, 50 - tall, 2, tall, RED if n == peak else ("#33427c" if i % 2 else "#2a3668")))
        b += [r(x + (i + k) % 2, 50 - tall + k, 1, 1, AMBER) for k in range(2, tall - 1, 3)]
    b += [r(40, 10, 2, 40, "#4a2c3a"), r(6, 52, 70, 3, "#6a3f48")]

    # Neon name.
    name = ptext("REDWAN AMIN", 82 * u, 7 * u, 2 * u, RED)
    b.append(f'<g class="neon"><g filter="url(#glow)" opacity=".85">{name}</g>{name}</g>')

    # Plant.
    b.append(sprite(["....g.....", ".g..gg..g.", ".gg.gg.gg.", "..gggggg..", "g..gggg..g", "gggggggggg",
                     "...gggg...", "....gg....", ".rrrrrrrr.", ".rrrrrrrr.", "..rrrrrr..", "..rrrrrr.."],
                    {"g": "#3c7a63", "r": "#b3343a"}, 14 * u, 64 * u, u))

    # Desk, lamp, monitor, mug, computer.
    b.append(f'<path d="M{88 * u} {48 * u}h{10 * u}l{5 * u} {16 * u}h-{20 * u}z" fill="{AMBER}" opacity=".16"/>')
    b += [r(92, 44, 2, 20, "#59698f"), r(88, 42, 10, 6, RED), r(90, 40, 6, 2, RED), r(89, 62, 8, 2, "#59698f")]
    b += [r(82, 64, 96, 3, "#8a5148"), r(82, 67, 96, 1, "#5c343a"), r(86, 68, 3, 14, "#5c343a"), r(171, 68, 3, 14, "#5c343a")]
    b += [r(126, 58, 8, 5, "#39466f"), r(120, 62, 20, 2, "#4c5b8a"), r(100, 26, 60, 33, "#4c5b8a"), r(102, 28, 56, 29, "#070b18")]
    lines = [("> whoami", CREAM), ("  redwan", AMBER), ("> ship --all", CREAM), ("  4 projects up", RED)]
    screen, keys = [], []
    for i, (text, color) in enumerate(lines):
        y, start = 9 + i * 26, 4 + i * 16
        screen.append(ptext(text, 10, y, 2, color))
        screen.append(rect(0, y - 4, 224, 22, "#070b18", f'class="ln l{i}"'))
        keys.append(f"@keyframes l{i}{{0%,{start}%{{transform:translateX(0);animation-timing-function:steps({len(text)})}}"
                    f"{start + 11}%,97%{{transform:translateX(224px)}}100%{{transform:translateX(0)}}}}"
                    f".l{i}{{animation:l{i} 14s infinite}}")
    b.append(f'<svg x="{102 * u}" y="{28 * u}" width="224" height="116">{"".join(screen)}</svg>')
    b += [r(164, 58, 6, 6, CREAM), r(170, 59, 2, 1, CREAM), r(171, 60, 1, 2, CREAM), r(170, 62, 2, 1, CREAM)]
    b += [r(165 + k * 2, 54 - k, 1, 2, "#c9d2ea", f'class="steam" style="animation-delay:-{k * 1.1}s"') for k in range(3)]
    b += [r(154, 69, 12, 13, "#2b3660"), r(156, 71, 8, 1, "#4c5b8a"), r(156, 73, 8, 1, "#4c5b8a"), r(162, 78, 2, 2, RED, 'class="led"')]

    # Shelf.
    b.append(r(182, 46, 32, 2, "#8a5148"))
    for x, h, c in [(184, 10, RED), (187, 12, BLUE), (190, 9, CREAM), (193, 11, "#b3343a"), (196, 10, AMBER)]:
        b += [r(x, 46 - h, 3, h, c), r(x, 48 - h, 3, 1, NAVY)]
    b.append(sprite([".yyyyy.", "yyyyyyy", "y.yyy.y", ".yyyyy.", "..yyy..", "...y...", "..yyy.."],
                    {"y": AMBER}, 203 * u, 39 * u, u))

    # Sleeping cat.
    b.append(r(178, 82, 38, 3, "#b3343a") + r(182, 81, 30, 1, "#b3343a"))
    b.append('<g class="cat">' + sprite([
        ".k...k..................", ".kk.kk....kskkskk.......", ".kkkkk..kkkskkskkkk.....",
        "kkkkkkkkkkkskkskkskkk...", "keekeekkkkkkkkkkkskkkk..", "kkkpkkkkkkkkkkkkkkkkkk..",
        "kkkkkkkkkkkkkkkkkkkkkkk.", ".kkkkkkkkkkkkkssssssskk.", "..kkkkkkkkkksssssssskk.."],
        {"k": CREAM, "s": "#d99a5b", "e": "#3a2430", "p": RED}, 184 * u, 72 * u, u) + "</g>")
    b += [f'<g class="zz" style="animation-delay:-{k * 1.3:.1f}s">{ptext("Z", (181 - k * 2) * u, (64 - k * 6) * u, 2 + k, MUTED)}</g>'
          for k in range(3)]

    defs = ('<defs><filter id="glow" x="-10%" y="-60%" width="120%" height="220%"><feGaussianBlur stdDeviation="9"/></filter>'
            '<clipPath id="c"><rect width="880" height="360" rx="14"/></clipPath></defs>')
    css = "".join(keys) + (
        ".ln{transform:translateX(224px)}"
        "@keyframes tw{50%{opacity:.2}}.tw{animation:tw 4s ease-in-out infinite}"
        "@keyframes neon{0%,91%,94%,97%,100%{opacity:1}92%,95%{opacity:.55}}.neon{animation:neon 9s infinite}"
        "@keyframes steam{0%{opacity:0;transform:translateY(6px)}50%{opacity:.7}100%{opacity:0;transform:translateY(-10px)}}.steam{animation:steam 3.3s linear infinite}"
        "@keyframes led{50%{opacity:.25}}.led{animation:led 2s steps(1) infinite}"
        "@keyframes cat{50%{transform:scaleY(1.06)}}.cat{transform-origin:0 324px;animation:cat 3.6s ease-in-out infinite}"
        "@keyframes zz{0%,100%{opacity:0}50%{opacity:1}}.zz{animation:zz 3.9s ease-in-out infinite}")
    svg("room.svg", 880, 360, "Pixel-art room at night with a neon sign reading Redwan Amin, a terminal and a sleeping cat. "
        "The skyline outside is his weekly GitHub contributions.", f'{defs}<g clip-path="url(#c)">{"".join(b)}</g>', css)


def terminal(data):
    def line(y, text, fill, x=300, size=17, chars=54, weight=400):
        return (f'<text x="{x}" y="{y}" fill="{fill}" font-size="{size}" font-weight="{weight}" xml:space="preserve" '
                f'textLength="{len(text) * 10}" lengthAdjust="spacingAndGlyphs">{escape(text)}</text>')

    def row(y, key, value):
        dots = "." * (54 - len(key) - len(value) - 3)
        return (line(y, key + ":", RED, weight=600) + line(y, dots, "#3b486f", x=300 + (len(key) + 2) * 10)
                + line(y, value, CREAM, x=300 + (54 - len(value)) * 10))

    def head(y, text):
        x = 300 + (len(text) + 1) * 10
        return line(y, text, AMBER, weight=700) + rect(x, y - 6, 840 - x, 1, "#3b486f")

    b = [rect(.5, .5, 879, 399, INK, f'rx="14" stroke="#2a3559"'), f'<path d="M1 44V14a13 13 0 0 1 13-13h852a13 13 0 0 1 13 13v30z" fill="{PANEL}"/>']
    b += [f'<circle cx="{26 + i * 22}" cy="22" r="6.5" fill="{c}"/>' for i, c in enumerate([RED, AMBER, BLUE])]
    b.append(f'<text x="440" y="28" text-anchor="middle" font-size="15" fill="{MUTED}">redwan@github: ~</text>')

    # The letter R, typed out of the word "redwan".
    letters, k = "redwan", 0
    b.append(rect(28, 66, 236, 306, PANEL, 'rx="8"'))
    for i, glyph_row in enumerate(FONT["R"]):
        b += [rect(45 + c * 40, 84 + i * 36, 40, 36, "#7a1c22") for c, cell in enumerate(glyph_row) if cell == "#"]
        for half in range(2):
            y = 97 + (i * 2 + half) * 18
            for c, cell in enumerate(glyph_row):
                chunk = "".join(letters[(k + j) % 6] for j in range(4))
                k += 4
                b.append(f'<text x="{46 + c * 40}" y="{y}" font-size="16" textLength="38" lengthAdjust="spacingAndGlyphs" '
                         f'fill="{"#ff8b85" if cell == "#" else "#222c4d"}">{chunk}</text>')
            k += 1
    b.append(rect(28, 66, 236, 3, AMBER, 'class="scan" opacity=".55"'))

    b += [head(88, "redwan@github"), row(116, "Name", "M. Redwan Amin"), row(142, "Role", "Builder, end to end"),
          row(168, "Languages", "Go, Swift, TypeScript, Python"), row(194, "Uptime", "on GitHub since May 2024"),
          head(230, "about"), line(258, "I build things end to end and turn everyday", CREAM),
          line(282, "annoyances into software.", CREAM),
          head(318, "last 12 months"),
          row(346, "Contributions", f'{data["total"]:,} over {data["active"]} active days'),
          row(370, "Best streak", f'{data["streak"]} days')]
    svg("terminal.svg", 880, 400, f"M. Redwan Amin. Builder, end to end. Go, Swift, TypeScript and Python. "
        f'{data["total"]} contributions in the last 12 months.', f'<g font-family="{MONO}">{"".join(b)}</g>',
        "@keyframes scan{50%{transform:translateY(303px)}}.scan{animation:scan 7s ease-in-out infinite}")


def building():
    """Stacked, offset floors with lit windows."""
    grid = [["."] * 20 for _ in range(18)]
    for y0, x0, x1 in [(1, 7, 15), (5, 3, 13), (9, 6, 19), (13, 2, 16)]:
        for y in range(y0, y0 + 4):
            for x in range(x0, x1):
                grid[y][x] = "w" if y in (y0, y0 + 3) else ("y" if (x - x0) % 4 in (1, 2) else "n")
    grid[17] = ["r"] * 20
    return ["".join(g) for g in grid]


def chip():
    bolt = ["......yy", ".....yy.", "....yy..", "...yyyyy", ".....yy.", "....yy..", "...yy...", "...y...."]
    grid = [["."] * 18 for _ in range(18)]
    for i in range(18):
        for j in range(18):
            if 2 <= i < 16 and 2 <= j < 16:
                grid[i][j] = "w" if i in (2, 15) or j in (2, 15) else "n"
            elif (i in range(4, 15, 3) and 2 > j or j > 15 and i in range(4, 15, 3)) or j in range(4, 15, 3) and (i < 2 or i > 15):
                grid[i][j] = "w"
    for i, bolt_row in enumerate(bolt):
        for j, ch in enumerate(bolt_row):
            if ch == "y":
                grid[i + 5][j + 4] = "y"
    return ["".join(g) for g in grid]


CAT = ["..n..........n....", ".nkn........nkn...", ".nkkn......nkkn...", ".nkkknnnnnnkkkn...", ".nkkkkskkskkkkn...",
       "nkkkkkskkskkkkkn..", "nkkkkkkkkkkkkkkn..", "nkknnkkkkkknnkkn..", "nkknwkkkkkknwkkn..", "nkkkkkkrrkkkkkkn..",
       "nnnnnnnnnnnnnnnnnn", "nbbbbbbnnnnnnnnnnn", "nbbbbbbbbbbbbbbbbn", "nbbbbbbbbbbbbbbbbn", "nbbbbbbbbbbbbbbbbn",
       "nbbbbbbbbbbbbbbbbn", "nnnnnnnnnnnnnnnnnn"]
PENGUIN = [".....nnnnnn.......", "....nnnnnnnn...w..", "....nwwnnwwn...w..", "....nwnnwnnn...w..", "....nnyyyynn...w..",
           "....nnnyynnn...w..", "...nnwwwwwwnn..w..", "..nnwwwwwwwwnn.w..", "..nnwwwwwwwwnnrrr.", ".nnnwwwwwwwwnnnr..",
           ".nnnwwwwwwwwnn.r..", ".n.nwwwwwwwwn.....", "...nnwwwwwwnn.....", "....nnnnnnnn......", "...yyyy..yyyy.....",
           "..yyyyy..yyyyy...."]

COVERS = [
    ("microvm", "MICROVM", 5, RED, "#c42a30", chip(), ["Untrusted code?", "Give it its own", "tiny VM."], "20 MS!", "GO / FIRECRACKER"),
    ("kitty-finder", "KITTY FINDER", 4, AMBER, "#dd8c2b", CAT, ["Your whole Drive", "in Finder, and your", "Mac stays empty."], "FREE!", "SWIFT / MACOS"),
    ("linux-quest", "LINUX QUEST", 4, BLUE, "#33528f", PENGUIN, ["Learn the shell", "by fighting", "bosses with it."], "7 BOSSES!", "JAVASCRIPT / BROWSER RPG"),
    ("uthan", "UTHAN STUDIO", 4, "#b9c3dc", "#a3afcd", building(), ["An architecture", "studio site, drawn", "from scratch."], "CONCEPT!", "TYPESCRIPT / WEB DESIGN"),
]


def cover(number, slug, title, size, bg, ray, art, speech, burst, tech):
    cx, cy = 316, 168
    rays = "".join(
        f'<path fill="{ray}" d="M{cx} {cy}L{cx + 500 * math.cos(a):.0f} {cy + 500 * math.sin(a):.0f}L{cx + 500 * math.cos(a + .16):.0f} {cy + 500 * math.sin(a + .16):.0f}z"/>'
        for a in (i * math.tau / 20 for i in range(20)))
    dots = "".join(f'<circle cx="{x + (y // 12 % 2) * 6}" cy="{y}" r="{max(.6, (y - 170) / 26):.1f}"/>'
                   for y in range(188, 270, 12) for x in range(8, 430, 12))
    b = [rect(0, 0, 430, 300, bg), rays, f'<g fill="{INK}" opacity=".13">{dots}</g>']
    b += [rect(0, 0, 430, 60, INK), ptext(title, 23, 33 - size * 7 // 2, size, RED if bg != RED else "#7a1c22"), ptext(title, 20, 30 - size * 7 // 2, size, CREAM)]
    b += [rect(358, 12, 56, 36, AMBER), ptext(f"#{number}", 369, 20, 3, INK)]
    s = 9
    w, h = len(art[0]) * s, len(art) * s
    b.append('<g class="art">' + sprite(art, {"n": INK, "w": CREAM, "y": "#ffd166" if bg == AMBER else AMBER, "k": CREAM, "s": "#d99a5b", "r": RED, "b": BLUE},
                                        cx - w // 2 + 8, 262 - h, s) + "</g>")
    b.append(f'<path d="M28 76h172a10 10 0 0 1 10 10v24l22 12-22 6v22a10 10 0 0 1-10 10H28a10 10 0 0 1-10-10V86a10 10 0 0 1 10-10z" fill="#fffaf0" stroke="{INK}" stroke-width="3"/>')
    b += [f'<text x="114" y="{102 + i * 22}" text-anchor="middle" font-family="\'Trebuchet MS\',\'Segoe UI\',Verdana,sans-serif" font-size="17" font-weight="700" fill="{INK}">{t}</text>'
          for i, t in enumerate(speech)]
    bw = pwidth(burst, 3)
    bx, by, rx = 114, 214, bw / 2 + 30
    pts = " ".join(f"{bx + (rx if i % 2 else rx * .82) * math.cos(i * math.pi / 14):.0f},{by + (42 if i % 2 else 29) * math.sin(i * math.pi / 14):.0f}" for i in range(28))
    b.append(f'<g class="burst"><polygon points="{pts}" fill="{"#ffd166" if bg != AMBER else RED}" stroke="{INK}" stroke-width="3" stroke-linejoin="round"/>'
             + ptext(burst, round(bx - bw / 2), by - 10, 3, INK if bg != AMBER else CREAM) + "</g>")
    b += [rect(0, 268, 430, 32, INK), ptext(tech, 20, 277, 2, CREAM)]
    frame = f'<rect x="2" y="2" width="426" height="296" rx="10" fill="none" stroke="{INK}" stroke-width="4"/>'
    svg(f"{slug}.svg", 430, 300, f"{title.title()}, issue {number}: {' '.join(speech)}",
        f'<clipPath id="c"><rect width="430" height="300" rx="12"/></clipPath><g clip-path="url(#c)">{"".join(b)}</g>{frame}',
        "@keyframes art{50%{transform:translateY(-5px)}}.art{animation:art 4s ease-in-out infinite}"
        "@keyframes burst{0%,86%,100%{transform:scale(1)}93%{transform:scale(1.08)}}"
        f".burst{{transform-origin:{bx}px {by}px;animation:burst 5s ease-in-out {number * .6}s infinite}}")


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    stats = fetch()
    hero(stats)
    terminal(stats)
    for n, args in enumerate(COVERS, 1):
        cover(n, *args)
    print({k: v for k, v in stats.items() if k != "weeks"})
