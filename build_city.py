"""Builds assets/contribution-city.svg (isometric 3D contribution city).

  python build_city.py                     -> sample data
  GITHUB_TOKEN=ghp_xxx python build_city.py -> your real last-year contributions
     (a token with no extra scopes is enough for public contribution counts)
"""
import os, json, random, urllib.request

USER = "saturn-16"


def fetch():
    q = ("query($u:String!){user(login:$u){contributionsCollection{contributionCalendar"
         "{weeks{contributionDays{contributionCount}}}}}}")
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": q, "variables": {"u": USER}}).encode(),
        headers={"Authorization": "bearer " + os.environ["GITHUB_TOKEN"],
                 "Content-Type": "application/json", "User-Agent": "city"})
    wk = json.load(urllib.request.urlopen(req))["data"]["user"][
        "contributionsCollection"]["contributionCalendar"]["weeks"]
    return [[d["contributionCount"] for d in w["contributionDays"]] for w in wk]


def sample():
    random.seed(11)
    cells = set()
    while len(cells) < 115:
        r = random.random()
        w = random.gauss(13, 2) if r < .18 else random.gauss(36, 6) if r < .88 else random.uniform(0, 52)
        cells.add((min(52, max(0, int(round(w)))), random.randint(0, 6)))
    cells = sorted(cells)
    big = [c for c in cells if 26 <= c[0] <= 46]
    wt = {c: (random.paretovariate(1.4) if c in big else random.random() * .6 + .2) for c in cells}
    top = max(big, key=lambda c: wt[c])
    vals = {c: 1 for c in cells}
    vals[top] = 62
    rest = [c for c in cells if c != top]
    need = 924 - 62 - len(rest)
    tot = sum(wt[c] for c in rest)
    for c in rest:
        vals[c] = 1 + min(54, int(need * wt[c] / tot))
    diff, k = 924 - sum(vals.values()), 0
    order = sorted(rest, key=lambda c: -wt[c])
    while diff:
        c, step = order[k % len(order)], (1 if diff > 0 else -1)
        if 1 <= vals[c] + step <= 55:
            vals[c] += step
            diff -= step
        k += 1
    return [[vals.get((w, d), 0) for d in range(7)] for w in range(53)]


weeks = fetch() if os.environ.get("GITHUB_TOKEN") else sample()
weeks = [w + [0] * (7 - len(w)) for w in weeks]
total = sum(map(sum, weeks))
active = sum(1 for w in weeks for v in w if v)
busiest = max(max(w) for w in weeks)
vmax = max(busiest, 1)

A, B, OX, OY = 9.5, 4.7, 319, 78
W, H = 880, 430
F = "ui-monospace,SFMono-Regular,Menlo,Consolas,monospace"
S = "-apple-system,Segoe UI,Helvetica,Arial,sans-serif"


def P(i, j):
    return OX + (i - j) * A, OY + (i + j) * B


def mix(a, b, t):
    return "#%02x%02x%02x" % tuple(round(x + (y - x) * t) for x, y in zip(a, b))


a, b = A * .82, B * .82
ground, towers = [], []
for i, wk in enumerate(weeks):
    for j, v in enumerate(wk):
        cx, cy = P(i + .5, j + .5)
        ground.append(f'<path d="M{cx:.1f},{cy-B:.1f}L{cx+A:.1f},{cy:.1f}L{cx:.1f},{cy+B:.1f}L{cx-A:.1f},{cy:.1f}Z" '
                      f'fill="#135f58" stroke="#0e4a45" stroke-width=".6"/>')
        if v:
            t = (v / vmax) ** .7
            h = 7 + (v / vmax) ** .9 * 90
            top, lf, rt = mix((47, 212, 184), (170, 240, 228), t), mix((28, 160, 142), (96, 190, 180), t), mix((36, 186, 166), (140, 216, 207), t)
            begin = .25 + i * .035 + j * .01
            towers.append((i + j, f'<g transform="translate({cx:.1f},{cy:.1f})"><g transform="scale(1 0.001)">'
                f'<animateTransform attributeName="transform" type="scale" values="1 0.001;1 1" keyTimes="0;1" '
                f'calcMode="spline" keySplines="0.2 0.8 0.2 1" dur="1.1s" begin="{begin:.2f}s" fill="freeze"/>'
                f'<path d="M{-a:.1f},0L0,{b:.1f}L0,{b-h:.1f}L{-a:.1f},{-h:.1f}Z" fill="{lf}"/>'
                f'<path d="M{a:.1f},0L0,{b:.1f}L0,{b-h:.1f}L{a:.1f},{-h:.1f}Z" fill="{rt}"/>'
                f'<path d="M0,{-b-h:.1f}L{a:.1f},{-h:.1f}L0,{b-h:.1f}L{-a:.1f},{-h:.1f}Z" fill="{top}" stroke="#fff" stroke-opacity=".3" stroke-width=".5"/></g></g>'))
towers.sort(key=lambda x: x[0])

n = len(weeks)
(x0, y0), (x1, y1), (x2, y2), d = P(0, 7), P(n, 7), P(n, 0), 8
slab = (f'<path d="M{x0:.1f},{y0:.1f}L{x1:.1f},{y1:.1f}L{x1:.1f},{y1+d:.1f}L{x0:.1f},{y0+d:.1f}Z" fill="#0a423d"/>'
        f'<path d="M{x1:.1f},{y1:.1f}L{x2:.1f},{y2:.1f}L{x2:.1f},{y2+d:.1f}L{x1:.1f},{y1+d:.1f}Z" fill="#0d5249"/>')
svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}">
<defs><linearGradient id="bg" x1="1" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#145650"/><stop offset=".5" stop-color="#0b403c"/><stop offset="1" stop-color="#052a27"/></linearGradient></defs>
<rect x=".5" y=".5" width="{W-1}" height="{H-1}" rx="28" fill="url(#bg)" stroke="#22c1a8" stroke-opacity=".7"/>
<text x="34" y="48" font-family="{F}" font-size="11" font-weight="700" letter-spacing="3" fill="#3fe0c6">CONTRIBUTION CITY</text>
<text x="34" y="92" font-family="{S}" font-size="38" font-weight="800" fill="#c8fff3">{total}</text>
<text x="34" y="115" font-family="{S}" font-size="13" font-weight="600" fill="#5fe8d0">contributions in the last year</text>
<text x="34" y="148" font-family="{S}" font-size="12" font-weight="700" fill="#4fd9c2">{active} active days</text>
<text x="34" y="167" font-family="{S}" font-size="12" font-weight="700" fill="#4fd9c2">Busiest day: {busiest}</text>
<text x="34" y="388" font-family="{F}" font-size="11" font-weight="700" fill="#3fe0c6">@{USER}</text>
<text x="34" y="408" font-family="{S}" font-size="10" fill="#2fb3a0">Isometric view · last 52 weeks</text>
{slab}{''.join(ground)}{''.join(t[1] for t in towers)}</svg>'''
os.makedirs("assets", exist_ok=True)
open("assets/contribution-city.svg", "w", encoding="utf-8").write(svg)
print(f"city built: {total} contributions, {active} active days, busiest {busiest}")

if os.environ.get("STATIC"):
    import re
    st = re.sub(r"<animateTransform[^>]*/>", "", svg).replace("scale(1 0.001)", "scale(1 1)")
    open(os.environ["STATIC"], "w", encoding="utf-8").write(st)
