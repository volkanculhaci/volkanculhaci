"""Draws the profile SVGs. Standard library only.

  python scripts/build.py            redraw from assets/data.json
  python scripts/build.py --fetch    refresh contributions from GitHub first (needs GH_TOKEN)

Private work appears only as totals: no repository names, no commit messages.
"""
import calendar, datetime as dt, json, math, os, sys, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "assets"
DATA = OUT / "data.json"
G = json.loads((ROOT / "scripts/glyphs.json").read_text("utf8"))
LOGIN = "volkanculhaci"

BLUE, DEEP, WHITE, SOFT, PEN = "#12379b", "#0c2874", "#ffffff", "#bccbff", "#ffd23f"


# ---------- data ----------
def query(q):
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        json.dumps({"query": q}).encode(),
        {"Authorization": "Bearer " + os.environ["GH_TOKEN"], "User-Agent": "profile-build"},
    )
    body = json.load(urllib.request.urlopen(req, timeout=30))
    if body.get("errors"):
        sys.exit(f"GitHub API error: {body['errors']}")
    return body["data"]


def fetch():
    c = query('{user(login:"%s"){contributionsCollection{restrictedContributionsCount '
              "contributionCalendar{totalContributions weeks{contributionDays{date contributionCount}}}}}}"
              % LOGIN)["user"]["contributionsCollection"]
    data = json.loads(DATA.read_text("utf8"))
    cal = c["contributionCalendar"]
    # If "include private contributions" is ever switched off, keep the last good drawing.
    if not c["restrictedContributionsCount"] and data["private"]:
        sys.exit("Private contributions are not visible to this token; leaving the images as they are.")
    data["total"] = cal["totalContributions"]
    data["private"] = c["restrictedContributionsCount"]
    data["days"] = [[d["date"], d["contributionCount"]] for w in cal["weeks"] for d in w["contributionDays"]]
    DATA.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")), "utf8")


# ---------- drawing helpers ----------
def n(v):
    return f"{v:.2f}".rstrip("0").rstrip(".")


def width(s, size):
    return len(s) * G["adv"] * size / G["upm"]


def text(s, x, y, size, fill=WHITE, weight="r", anchor="start", extra=""):
    """Text as outlines, so it looks the same on every machine."""
    x -= {"start": 0, "middle": .5, "end": 1}[anchor] * width(s, size)
    k = size / G["upm"]
    glyphs = "".join(
        f'<path transform="translate({i * G["adv"]})" d="{G[weight][ch]}"/>'
        for i, ch in enumerate(s) if ch != " ")
    return f'<g transform="translate({n(x)} {n(y)}) scale({k:.5f} {-k:.5f})" fill="{fill}" {extra}>{glyphs}</g>'


def sheet(w, h, title, desc, css, body, ground=True):
    back = f'<rect width="{w}" height="{h}" rx="10" fill="{BLUE}"/><rect width="{w}" height="{h}" rx="10" fill="url(#g)"/>' if ground else ""
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-labelledby="t d">
<title id="t">{title}</title><desc id="d">{desc}</desc>
<style>{css}
@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}.pen{{display:none}}}}</style>
<defs><pattern id="g" width="20" height="20" patternUnits="userSpaceOnUse"><path d="M20 0H0V20" fill="none" stroke="#fff" stroke-opacity=".055"/></pattern></defs>
{back}
{body}
</svg>'''


# ---------- 1. hero ----------
def arc(cx, cy, rx, ry, a, b, steps=40):
    return [(cx + rx * math.cos(math.radians(a + (b - a) * i / steps)),
             cy + ry * math.sin(math.radians(a + (b - a) * i / steps))) for i in range(steps + 1)]


# Single-stroke drafting capitals on a 60 x 90 body: (advance, strokes)
C = arc(32, 45, 32, 45, -48, -312)
LETTERS = {
    "V": (64, [[(0, 0), (32, 90), (64, 0)]]),
    "O": (68, [arc(34, 45, 34, 45, -90, 270)]),
    "L": (48, [[(0, 0), (0, 90), (48, 90)]]),
    "K": (56, [[(0, 0), (0, 90)], [(54, 0), (0, 54)], [(20, 36), (56, 90)]]),
    "A": (66, [[(0, 90), (33, 0), (66, 90)], [(12, 58), (54, 58)]]),
    "N": (60, [[(0, 90), (0, 0), (60, 90), (60, 0)]]),
    "Ç": (56, [C, [(32, 90), (32, 101)] + arc(30, 109, 9, 8, -80, 130, 12)]),
    "C": (56, [C]),
    "U": (58, [[(0, 0), (0, 61)] + arc(29, 61, 29, 29, 180, 0) + [(58, 0)]]),
    "H": (58, [[(0, 0), (0, 90)], [(58, 0), (58, 90)], [(0, 45), (58, 45)]]),
    "I": (0, [[(0, 0), (0, 90)]]),
}


def lettering(word, x, y, gap=21):
    strokes = []
    for ch in word:
        adv, parts = LETTERS[ch]
        strokes += [[(x + px, y + py) for px, py in s] for s in parts]
        x += adv + gap
    return strokes, x - gap


def hero():
    W, H = 880, 440
    s1, _ = lettering("VOLKAN", 46, 54)
    s2, _ = lettering("ÇULHACI", 46, 178)
    strokes, css, ink = s1 + s2, [], []
    lens = [sum(math.dist(a, b) for a, b in zip(s, s[1:])) for s in strokes]
    total, dur, at = sum(lens), 4.2, .4
    pen_frames, t = [], 0
    for i, (s, l) in enumerate(zip(strokes, lens)):
        d = l / total * dur
        ink.append(f'<path class="k" style="animation-delay:{n(at + t)}s;animation-duration:{n(d)}s" pathLength="1" {'stroke-width="5"' if min(y for _, y in s) > 260 else ''} '
                   f'd="M{"L".join(f"{n(x)} {n(y)}" for x, y in s)}"/>')
        # the pen follows the same points at the same speed
        run = 0
        pts = s if len(s) < 12 else s[::4] + [s[-1]]
        plen = sum(math.dist(a, b) for a, b in zip(pts, pts[1:]))
        for j, p in enumerate(pts):
            if j:
                run += math.dist(pts[j - 1], p)
            pen_frames.append(((t + d * run / plen) / dur * 100 + (.01 if j == 0 and i else 0), p))
        t += d
    css.append(".k{stroke-dasharray:1 1;animation:draw linear backwards}@keyframes draw{from{stroke-dashoffset:1}to{stroke-dashoffset:0}}")
    css.append("@keyframes pen{" + "".join(
        f"{min(p, 100):.2f}%{{transform:translate({n(x)}px,{n(y)}px)}}" for p, (x, y) in pen_frames) + "}")
    css.append(f".pen{{animation:pen {dur}s linear {at}s both,gone .4s {at + dur}s forwards}}@keyframes gone{{to{{opacity:0}}}}")

    guides = "".join(f'<path d="M30 {y}H560" stroke="{SOFT}" stroke-opacity=".38" stroke-dasharray="2 6"/>'
                     for y in (54, 144, 178, 268))

    # exploded view of the job: process on top, ERP in the middle, custom software below
    cx, S = 716, 146
    ux, uy = .866, .5
    plates = [(100, "Process", "how work runs"), (192, "ERP", "Canias, SAP"), (284, "Software", ".NET, React")]
    stack = ""
    for i in (2, 1, 0):
        y, a, b = plates[i]
        hw, hh, th = S * ux, S * uy, 9
        fill = ("#2a57d0", "#1f49b8", "#173da6")[i]
        stack += (
            f'<g class="f" style="animation-delay:{-i * .7}s">'
            f'<path d="M{n(cx - hw)} {y}v{th}L{cx} {n(y + hh + th)}L{n(cx + hw)} {y + th}v-{th}L{cx} {n(y + hh)}Z" fill="{DEEP}" stroke="#fff" stroke-width="1.5" stroke-linejoin="round"/>'
            f'<path d="M{cx} {n(y - hh)}L{n(cx + hw)} {y}L{cx} {n(y + hh)}L{n(cx - hw)} {y}Z" fill="{fill}" stroke="#fff" stroke-width="1.5" stroke-linejoin="round"/>'
            f'<g transform="matrix({ux} {uy} {-ux} {uy} {cx} {n(y - hh)})">'
            + text(a, 9, S - 29, 17, WHITE, "b") + text(b, 9, S - 10, 14, SOFT) + "</g></g>")
        if i:
            # requests go down, answers come back up
            for k, (dx, cls) in enumerate(((44, "dn"), (74, "up"))):
                top, bot = plates[i - 1][0] + 40, y - 8
                stack += f'<path d="M{cx + dx} {top}V{bot}" stroke="{PEN if k == 0 else WHITE}" stroke-opacity=".45" stroke-dasharray="2 4"/>'
                for q in range(2):
                    stack += (f'<circle class="{cls}" style="animation-delay:{n(-q * 1.1 - i * .5)}s" cx="{cx + dx}" cy="{top}" r="4" '
                              f'fill="{PEN if k == 0 else WHITE}"/>')
    css.append(".f{animation:f 5s ease-in-out infinite alternate}@keyframes f{from{transform:translateY(-3px)}to{transform:translateY(4px)}}"
               ".dn{animation:dn 2.2s linear infinite}.up{animation:dn 2.2s linear infinite reverse}"
               "@keyframes dn{from{transform:translateY(0)}to{transform:translateY(48px)}}")

    cells = [("CaniasERP", "3 years", 0), ("SAP", "1 year", 190),
             ("Go-lives", "3", 320), ("Projects", "20+", 440),
             ("Master's degree", "Software Engineering", 574)]
    y0 = 376
    block = f'<path d="M0 {y0}H{W}V430a10 10 0 0 1-10 10H10a10 10 0 0 1-10-10Z" fill="{DEEP}"/><path d="M0 {y0}H{W}" stroke="#fff" stroke-opacity=".5"/>'
    for a, b, x in cells:
        if x:
            block += f'<path d="M{x} {y0}V{H}" stroke="#fff" stroke-opacity=".28"/>'
        px = x + (46 if not x else 18)
        block += text(a, px, y0 + 24, 14, SOFT) + text(b, px, y0 + 50, 22, WHITE, "b")

    body = (guides + stack
            + f'<g fill="none" stroke="#fff" stroke-width="9" stroke-linecap="round" stroke-linejoin="round">{"".join(ink)}</g>'
            + text("Senior ERP Consultant", 42, 332, 34, PEN, "b") + text("I design the process, then I build the software.", 43, 359, 16)
            + block
            + f'<g class="pen"><circle r="15" fill="{PEN}" fill-opacity=".25"/><circle r="7" fill="{PEN}"/></g>')
    return sheet(W, H, "Volkan Çulhacı",
                 "Senior ERP Consultant, industrial engineer and software developer in Türkiye. A pen draws the name next to an "
                 "exploded view of the work: process, ERP and software. CaniasERP 3 years, SAP 1 year, 3 go-lives, 20+ projects. Master's degree in Software Engineering.", "".join(css), body)


# ---------- 2. activity and languages, on a transparent ground ----------
THEMES = {
    "light": dict(ink="#1f2328", soft="#59636e", mark="#1d4fc4", rule="#1f2328"),
    "dark": dict(ink="#f0f6fc", soft="#9da7b1", mark="#ffd23f", rule="#f0f6fc"),
}


def activity(data, theme):
    c = THEMES[theme]
    ink, soft, mark, rule = c["ink"], c["soft"], c["mark"], c["rule"]
    W, H = 880, 292
    days = [(dt.date.fromisoformat(d), k) for d, k in data["days"]]
    total, priv, end = data["total"], data["private"], days[-1][0]

    # left: running total
    x0, x1, y0, y1 = 36, 412, 84, 232
    first, span = days[0][0], (end - days[0][0]).days
    X = lambda d: x0 + (d - first).days / span * (x1 - x0)
    Y = lambda v: y1 - v / max(total, 1) * (y1 - y0)
    run, line = 0, f"M{x0} {y1}"
    for d, k in days:
        if k:
            run += k
            line += f"H{n(X(d))}V{n(Y(run))}"
    line += f"H{x1}"
    grid = ""
    step = next(s for s in (10, 20, 25, 50, 100, 200, 250, 500, 1000, 2000) if total / s <= 4.5)
    for v in range(0, total + 1, step):
        grid += f'<path d="M{x0} {n(Y(v))}H{x1}" stroke="{rule}" stroke-opacity="{.45 if v == 0 else .14}"/>'
        grid += text(str(v), x0 - 8, Y(v) + 5, 13, soft, anchor="end")
    months = [d for d, _ in days if d.day == 1]
    labels = "".join(text(calendar.month_abbr[d.month], X(d), y1 + 22, 13, soft)
                     for i, d in enumerate(months) if i % 2 == 0 and X(d) + 25 <= x1 + 8)
    left = (text("Last 12 months", 0, 24, 18, ink, "b")
            + text(f"{total} contributions, {priv} of them private", 0, 50, 14, soft) + grid
            + f'<path class="ar" d="{line}V{y1}H{x0}Z" fill="{mark}" fill-opacity=".12"/>'
            + f'<path class="ln" pathLength="1" d="{line}" fill="none" stroke="{mark}" stroke-width="2.5" stroke-linejoin="round"/>'
            + f'<g class="end"><circle class="pl" cx="{x1}" cy="{n(Y(run))}" r="5" fill="{mark}"/><circle cx="{x1}" cy="{n(Y(run))}" r="5" fill="{mark}"/></g>'
            + labels)

    # right: private code by language
    p = data["private_code"]
    rows = sorted(p["lines"].items(), key=lambda q: -q[1])
    rows = rows[:6] + [("Other", sum(v for _, v in rows[6:]))]
    bx, bmax, bars = 618, 812, ""
    for i, (lang, v) in enumerate(rows):
        y, w, t = 80 + i * 26, max((bmax - bx) * v / rows[0][1], 3), .4 + i * .12
        k = min(4, w / 2)
        bars += (text(lang, bx - 10, y + 12, 14, ink, anchor="end")
                 + f'<path class="b" style="animation-delay:{n(t)}s" fill="{mark}" d="M{bx} {y}h{n(w - k)}a{n(k)} {n(k)} 0 0 1 {n(k)} {n(k)}v{n(15 - 2 * k)}a{n(k)} {n(k)} 0 0 1 {n(-k)} {n(k)}H{bx}Z"/>'
                 + text(f"{v:,}", bx + w + 8, y + 12, 14, ink, "b", extra=f'class="v" style="animation-delay:{n(t + .6)}s"'))
    right = (text("Private code by language", 478, 24, 18, ink, "b")
             + text(f"{sum(p['lines'].values()):,} lines across {p['repos']} projects", 478, 50, 14, soft) + bars)
    foot = text(f"Updated {end.day} {calendar.month_abbr[end.month]} {end.year}", 0, 284, 13, soft)

    css = (".ln{stroke-dasharray:1 1;animation:draw 2.2s linear .4s backwards}@keyframes draw{from{stroke-dashoffset:1}to{stroke-dashoffset:0}}"
           "@keyframes in{from{opacity:0}to{opacity:1}}.ar{animation:in 1s 2.4s backwards}.end{animation:in .3s 2.6s backwards}.v{animation:in .4s backwards}"
           ".pl{transform-box:fill-box;transform-origin:center;animation:pl 2.4s ease-out 2.8s infinite}@keyframes pl{from{transform:scale(1);opacity:.6}to{transform:scale(3.4);opacity:0}}"
           f".b{{transform-origin:{bx}px 0;animation:g .9s cubic-bezier(.2,.8,.2,1) backwards}}@keyframes g{{from{{transform:scaleX(0)}}to{{transform:scaleX(1)}}}}")
    return sheet(W, H, "GitHub activity and private code by language",
                 f"{total} contributions in the last 12 months, {priv} in private repositories. Lines of private code: "
                 + ", ".join(f"{k} {v:,}" for k, v in rows) + ".", css, left + right + foot, ground=False)


if __name__ == "__main__":
    if "--fetch" in sys.argv:
        fetch()
    d = json.loads(DATA.read_text("utf8"))
    for name, svg in (("hero", hero()), ("activity-light", activity(d, "light")), ("activity-dark", activity(d, "dark"))):
        (OUT / f"{name}.svg").write_text(svg, "utf8", newline="\n")
        print(name, len(svg) // 1024, "KB")
