"""Rebuilds assets/solar-system.svg and assets/profile-cards.svg from your live GitHub data.

  python build_profile.py                       (works without a token for public data)
  GITHUB_TOKEN=xxx python build_profile.py      (also reads your pinned repos)

What updates automatically:
  - planets  = your languages (by code size across your own repos)
  - moons    = repos, orbiting the planet of their main language
  - comets   = the repos you pushed to most recently (name shown on the comet)
  - sun card = name, bio, followers, repositories, total stars  (+ your real avatar)
  - moon cards = your pinned repos (falls back to latest repos without a token)
"""
import os, re, json, base64, random, textwrap, urllib.request
from xml.sax.saxutils import escape as esc

USER = "saturn-16"
# Choose which repos appear on the four moon cards (exact repo names, max 4).
# Leave the list empty [] to use your pinned repos instead.
MOON_REPOS = ["Cyber-Sphere" , "RawTake" , "AI-Phishing-Detection-Web-App" , "Autonomous-Web-Testing-Agent"]   # example: ["RawTake", "GateKeep-RAG", "Cyber-Sphere", "my-other-repo"]
AUTO_WORKING_ON = True   # rewrites "Working on X right now" in your bio with your latest pushed repo
TOKEN = os.environ.get("GITHUB_TOKEN")
HDR = {"User-Agent": "profile-builder", "Accept": "application/vnd.github+json"}
if TOKEN:
    HDR["Authorization"] = "Bearer " + TOKEN


def get(url, data=None):
    h = dict(HDR)
    if data:
        h["Content-Type"] = "application/json"
    return json.load(urllib.request.urlopen(urllib.request.Request(url, data=data, headers=h), timeout=30))


# ---------------------------------------------------------------- data
user = get(f"https://api.github.com/users/{USER}")
repos = get(f"https://api.github.com/users/{USER}/repos?per_page=100&sort=pushed&type=owner")
own = [r for r in repos if not r["fork"]]
active = [r for r in own if not r["archived"]]
stars = sum(r["stargazers_count"] for r in own)

langs = {}
for r in own:
    try:
        for k, v in get(r["languages_url"]).items():
            langs[k] = langs.get(k, 0) + v
    except Exception:
        pass
total_bytes = sum(langs.values()) or 1
top = sorted(langs.items(), key=lambda kv: -kv[1])[:5]
top = [(k, round(v / total_bytes * 100)) for k, v in top]


def pinned():
    if not TOKEN:
        return []
    q = ("query($u:String!){user(login:$u){pinnedItems(first:6,types:REPOSITORY){nodes{... on Repository"
         "{name description stargazerCount forkCount primaryLanguage{name}}}}}}")
    try:
        d = get("https://api.github.com/graphql", json.dumps({"query": q, "variables": {"u": USER}}).encode())
        return [dict(name=n["name"], desc=n["description"], stars=n["stargazerCount"], forks=n["forkCount"],
                     lang=(n["primaryLanguage"] or {}).get("name"))
                for n in d["data"]["user"]["pinnedItems"]["nodes"]]
    except Exception as e:
        print("pinned repos unavailable:", e)
        return []


moons = pinned() or [dict(name=r["name"], desc=r["description"], stars=r["stargazers_count"],
                          forks=r["forks_count"], lang=r["language"]) for r in active[:4]]
if MOON_REPOS:
    by = {r["name"].lower(): r for r in repos}
    moons = [dict(name=by[n.lower()]["name"], desc=by[n.lower()]["description"], stars=by[n.lower()]["stargazers_count"],
                  forks=by[n.lower()]["forks_count"], lang=by[n.lower()]["language"])
             for n in MOON_REPOS if n.lower() in by]
    for n in MOON_REPOS:
        if n.lower() not in by:
            print("MOON_REPOS: repo not found (must be a public repo you own):", n)
moons = moons[:4]
recent = [r["name"] for r in active[:2]]

bio = user.get("bio") or ""
if AUTO_WORKING_ON and recent and re.search(r"working on .*? right now", bio, re.I):
    bio = re.sub(r"working on .*? right now", f"Working on {recent[0]} right now", bio, flags=re.I)


def avatar():
    try:
        url = user["avatar_url"] + ("&" if "?" in user["avatar_url"] else "?") + "s=160"
        resp = urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "profile-builder"}), timeout=20)
        return f"data:{resp.headers.get_content_type()};base64," + base64.b64encode(resp.read()).decode()
    except Exception as e:
        print("avatar unavailable, using emoji:", e)
        return None


AV = avatar()


def sun_face(cx, cy, r, cid, emoji_size):
    if AV:
        return (f'<clipPath id="{cid}"><circle cx="{cx}" cy="{cy}" r="{r}"/></clipPath>'
                f'<image href="{AV}" x="{cx-r}" y="{cy-r}" width="{2*r}" height="{2*r}" '
                f'preserveAspectRatio="xMidYMid slice" clip-path="url(#{cid})"/>')
    return f'<text x="{cx}" y="{cy+emoji_size*.35:.0f}" text-anchor="middle" font-size="{emoji_size}">🐱</text>'


LC = {"Python": "#3776ab", "TypeScript": "#3178c6", "JavaScript": "#f7df1e", "CSS": "#a78bca", "HTML": "#e34f26",
      "Java": "#b07219", "C++": "#f34b7d", "C": "#9aa4b2", "Shell": "#89e051", "Jupyter Notebook": "#da5b0b",
      "Go": "#00add8", "Rust": "#dea584", "PHP": "#4f5d95", "Dart": "#00b4ab", "Kotlin": "#a97bff",
      "SCSS": "#c6538c", "Vue": "#41b883", "Dockerfile": "#384d54"}
ABBR = {"TypeScript": "TS", "JavaScript": "JS", "Python": "Py", "HTML": "H5", "CSS": "C3"}
col = lambda n: LC.get(n, "#8b949e")
F = "ui-monospace,SFMono-Regular,Menlo,Consolas,monospace"
S = "-apple-system,Segoe UI,Helvetica,Arial,sans-serif"


def short(t, n):
    return t if len(t) <= n else t[:n - 1] + "…"


def wrap(t, w, n=2):
    ls = textwrap.wrap(t or "", w)
    if len(ls) > n:
        ls = ls[:n]
        ls[-1] = ls[-1][:w - 1].rstrip() + "…"
    return ls


# ---------------------------------------------------------------- solar system
random.seed(7)
W, H, cx, cy = 880, 520, 440, 265


def ell(rx, ry):
    return f"M{cx+rx},{cy} a{rx},{ry} 0 1,0 {-2*rx},0 a{rx},{ry} 0 1,0 {2*rx},0"


stars_svg = ''.join(
    f'<circle cx="{random.randint(5,W-5)}" cy="{random.randint(5,H-5)}" r="{random.choice([.6,.9,1.2])}" fill="#fff">'
    f'<animate attributeName="opacity" values=".1;.9;.1" dur="{random.uniform(2,6):.1f}s" '
    f'begin="-{random.uniform(0,6):.1f}s" repeatCount="indefinite"/></circle>' for _ in range(80))
RINGS = [(140, 58), (200, 82), (260, 106), (320, 130), (380, 155)]
DURS, OFFS = [18, 26, 34, 44, 56], [4, 12, 20, 30, 8]
rings = ''.join(f'<ellipse cx="{cx}" cy="{cy}" rx="{a}" ry="{b}" fill="none" stroke="#fff" stroke-opacity=".09" '
                f'stroke-dasharray="2 4"/>' for a, b in RINGS[:len(top)])


def glyph(lang):
    if lang in ("HTML", "CSS"):
        return (f'<path d="M-8,-9 L8,-9 L7,6 L0,9 L-7,6 Z" fill="#fff" fill-opacity=".92"/><text y="4" text-anchor="middle" '
                f'font-family="{S}" font-weight="800" font-size="10" fill="{col(lang)}">{"5" if lang=="HTML" else "3"}</text>')
    if lang in ("JavaScript", "TypeScript"):
        js = lang == "JavaScript"
        return (f'<rect x="-10" y="-10" width="20" height="20" rx="2" fill="{"#1b1b1b" if js else "#fff"}"/>'
                f'<text x="9" y="8" text-anchor="end" font-family="{S}" font-weight="800" font-size="9" '
                f'fill="{"#f7df1e" if js else "#3178c6"}">{"JS" if js else "TS"}</text>')
    if lang == "Python":
        return ('<rect x="-9" y="-10" width="11" height="11" rx="4" fill="#fff"/>'
                '<rect x="-2" y="-1" width="11" height="11" rx="4" fill="#ffd43b"/>')
    return f'<text y="4" text-anchor="middle" font-family="{S}" font-weight="800" font-size="10" fill="#fff">{esc(lang[:2])}</text>'


def moon(r, dur, off):
    return (f'<g><animateMotion dur="{dur}s" begin="-{off}s" repeatCount="indefinite" '
            f'path="M{r},0 a{r},{r} 0 1,0 {-2*r},0 a{r},{r} 0 1,0 {2*r},0"/><circle r="3" fill="#fff"/></g>')


planets = ''
for i, (lang, pct) in enumerate(top):
    r = min(22, round(12 + pct * .28))
    n_moons = min(3, sum(1 for x in own if x["language"] == lang))
    ms = ''.join(moon(r + 10 + 8 * k, 5 + 2 * k, k * 2) for k in range(n_moons))
    planets += (f'<g><animateMotion dur="{DURS[i]}s" begin="-{OFFS[i]}s" repeatCount="indefinite" path="{ell(*RINGS[i])}"/>'
                f'<circle r="{r}" fill="{col(lang)}"/><circle r="{r}" fill="url(#shine)"/>{glyph(lang)}'
                f'<text y="{r+14}" text-anchor="middle" font-family="{F}" font-size="10.5" fill="#e6edf3">{esc(lang)} {pct}%</text>{ms}</g>')

COMETS = [((-80, 60), (400, 300), 9, 0), ((960, 430), (560, 200), 12, 6)]
comets = ''
for name, ((x0, y0), (x1, y1), dur, off) in zip(recent, COMETS):
    dx, dy = x1 - x0, y1 - y0
    L = (dx * dx + dy * dy) ** .5
    ux, uy = dx / L, dy / L
    comets += (f'<g><animateMotion dur="{dur}s" begin="-{off}s" repeatCount="indefinite" path="M{x0},{y0} L{x1},{y1}"/>'
               f'<animate attributeName="opacity" values="0;1;1;0" keyTimes="0;.12;.85;1" dur="{dur}s" begin="-{off}s" repeatCount="indefinite"/>'
               f'<line x1="{-80*ux:.1f}" y1="{-80*uy:.1f}" x2="0" y2="0" stroke="url(#tail)" stroke-width="2" stroke-linecap="round"/>'
               f'<circle r="3.2" fill="#fff"/><text x="9" y="-8" font-family="{F}" font-size="10" fill="#e6edf3">{esc(short(name, 26))}</text></g>')

solar = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}">
<defs><radialGradient id="glow"><stop offset="0" stop-color="#ffd166" stop-opacity=".5"/><stop offset="1" stop-color="#ffd166" stop-opacity="0"/></radialGradient>
<radialGradient id="shine" cx=".35" cy=".3"><stop offset="0" stop-color="#fff" stop-opacity=".45"/><stop offset="1" stop-color="#000" stop-opacity=".25"/></radialGradient>
<linearGradient id="tail"><stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset="1" stop-color="#fff"/></linearGradient></defs>
<rect width="{W}" height="{H}" rx="16" fill="#02050d"/>{stars_svg}{rings}
<circle cx="{cx}" cy="{cy}" r="110" fill="url(#glow)"><animate attributeName="r" values="100;118;100" dur="5s" repeatCount="indefinite"/></circle>
<circle cx="{cx}" cy="{cy}" r="36" fill="#0b1020" stroke="#ffd166" stroke-width="3"/>
{sun_face(cx, cy, 33, "sun-clip", 32)}
{planets}{comets}
<text x="24" y="34" font-family="{F}" font-size="12" letter-spacing="2" fill="#c9d1d9">SOLAR SYSTEM · @{esc(USER.upper())}</text>
<text x="{W-24}" y="{H-18}" text-anchor="end" font-family="{F}" font-size="11" fill="#c9d1d9">planets = languages · moons = repos · comets = recent pushes</text></svg>'''

# ---------------------------------------------------------------- cards
def card(x, y, w, h):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="16" fill="#070b1f"/>'


c = card(0, 0, 880, 150)
c += f'<text x="36" y="38" font-family="{F}" font-size="11" font-weight="700" letter-spacing="2" fill="#ffd166">THE SUN</text>'
c += f'<text x="36" y="80" font-family="{S}" font-size="30" font-weight="800" fill="#e6edf3">{esc(user.get("name") or USER)}</text>'
for k, line in enumerate(wrap(bio, 84, 2)):
    c += f'<text x="36" y="{104+k*20}" font-family="{S}" font-size="15" fill="#aab4c3">{esc(line)}</text>'
c += (f'<text x="36" y="142" font-family="{F}" font-size="12" fill="#8b949e">{user["followers"]} followers · '
      f'{user["public_repos"]} repositories · ★ {stars} stars</text>')
c += f'<circle cx="790" cy="75" r="50" fill="#0b1020" stroke="#ffd166" stroke-width="4"/>{sun_face(790, 75, 48, "card-clip", 46)}'

for i, m in enumerate(moons):
    x, y = (i % 2) * 446, 166 + (i // 2) * 122
    ic = LC.get(m["lang"], "#8b949e")
    ir = 7 + min(5, m["stars"] // 4)
    d = wrap(m["desc"] or "No description yet.", 46, 2)
    c += card(x, y, 434, 106)
    c += (f'<ellipse cx="{x+398}" cy="{y+28}" rx="{ir+9}" ry="{(ir+9)/4:.1f}" fill="none" stroke="{ic}" stroke-opacity=".6"/>'
          f'<circle cx="{x+398}" cy="{y+28}" r="{ir}" fill="{ic}"/>'
          f'<text x="{x+26}" y="{y+28}" font-family="{F}" font-size="11" font-weight="700" letter-spacing="2" fill="#ffd166">MOON 0{i+1}</text>'
          f'<text x="{x+26}" y="{y+52}" font-family="{F}" font-size="15" font-weight="700" fill="#fff">{esc(short(m["name"], 30))}</text>')
    for k, line in enumerate(d):
        c += f'<text x="{x+26}" y="{y+70+k*15}" font-family="{S}" font-size="11.5" fill="#8b949e">{esc(line)}</text>'
    c += (f'<text x="{x+26}" y="{y+102}" font-family="{S}" font-size="11" fill="#9aa4b2">★ {m["stars"]}   forks {m["forks"]}   '
          f'<tspan fill="{ic}">●</tspan> {esc(m["lang"] or "—")}</text>')

rows = (len(moons) + 1) // 2
y0 = 166 + max(rows - 1, 0) * 122 + 106 + 22 if rows else 166
c += card(0, y0, 880, 190)
c += f'<text x="36" y="{y0+34}" font-family="{F}" font-size="11" font-weight="700" letter-spacing="2" fill="#ffd166">PLANETS</text>'
mx = max([p for _, p in top] + [1])
for i, (lang, pct) in enumerate(top):
    y = y0 + 64 + i * 28
    cc = col(lang)
    c += (f'<rect x="36" y="{y-12}" width="20" height="20" rx="4" fill="{cc}"/>'
          f'<text x="46" y="{y+3}" text-anchor="middle" font-family="{S}" font-size="9" font-weight="800" fill="#111">{esc(ABBR.get(lang, lang[:2]))}</text>'
          f'<text x="70" y="{y+4}" font-family="{S}" font-size="14" font-weight="700" fill="#fff">{esc(lang)}</text>'
          f'<rect x="210" y="{y-5}" width="570" height="10" rx="5" fill="#222633"/>'
          f'<rect x="210" y="{y-5}" width="{max(8, pct/mx*570):.0f}" height="10" rx="5" fill="{cc}"/>'
          f'<text x="844" y="{y+4}" text-anchor="end" font-family="{F}" font-size="12" fill="#aab4c3">{pct}%</text>')

os.makedirs("assets", exist_ok=True)
open("assets/solar-system.svg", "w", encoding="utf-8").write(solar)
open("assets/profile-cards.svg", "w", encoding="utf-8").write(
    f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 880 {y0+190}" width="880" height="{y0+190}">{c}</svg>')
print(f"profile built: {user['followers']} followers, {user['public_repos']} repos, {stars} stars, "
      f"comets={recent}, planets={top}")
