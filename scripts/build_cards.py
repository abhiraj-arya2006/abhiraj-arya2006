"""Builds every profile card into assets/. Standard library only.
Run: python scripts/build_cards.py        Real public numbers are fetched from GitHub each run.
Everything is fetched before anything is written, so a failed fetch leaves the old cards alone."""
import collections, datetime, json, math, os, random, re, urllib.error, urllib.request
from html import escape
from pathlib import Path

USER = "abhiraj-arya2006"
ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "assets"
ICONS = json.loads((ROOT / "scripts/icons.json").read_text())
W = 840
THEMES = {
    "dark": dict(bg="#0d0709", line="#3a171b", empty="#1f0f12", text="#f3e9e9", dim="#a58c8f", red="#f0444a",
                 lev=["#1f0f12", "#6e1218", "#a81c23", "#e5383b", "#ff8a7d"], flash="#ffd0c8", ink="#f3e9e9"),
    "light": dict(bg="#fff6f4", line="#f0cfca", empty="#f8e1dd", text="#2a1214", dim="#7d5d60", red="#c4262b",
                  lev=["#f8e1dd", "#f3b0a8", "#e8736c", "#c4262b", "#7d1117"], flash="#ff3b30", ink="#1b1b1b"),
}
SHOW = ["dark"]   # add "light" to build light cards again

# ---------- content: edit these ----------
ABOUT_ROWS = 6
NOTES = {  # git log text; a repo not listed here uses its GitHub description
    "Premier-League-Predictor": "win, draw and loss odds for matches",
    "Spotify-Companion": "AI curator that builds playlists",
    "FloodShield": "river flood early warning for two Indian basins",
    "gnnome-dh5alpha": "testing a graph neural net genome assembler",
    "FieryVision-AI": "industrial fire risk from NASA satellite data",
    "SAGA": "a 3D night walk through a Kyoto temple in Three.js",
    "abhii-portfolio": "my site in React, GSAP and Three.js",
}
STACK = [("python", "Python", "#4b8bbe"), ("typescript", "TypeScript", "#3178c6"), ("javascript", "JavaScript", "#e0b800"),
         ("react", "React", "#22a7c9"), ("threedotjs", "Three.js", None), ("gsap", "GSAP", "#5fa81f"),
         ("cplusplus", "C++", "#2f74b5"), ("html5", "HTML", "#e34f26"), ("css3", "CSS", "#2d7fd3")]
PROJECTS = [
    ("Spotify-Companion", ["Reads your listening history, maps your", "Music DNA and builds paced playlists."], "TypeScript  React  Gemini"),
    ("FloodShield", ["Forecasts river flow at 46 gauges four", "days ahead, for two Indian river basins."], "Python  TypeScript  STG-Mamba"),
    ("FieryVision-AI", ["Spots industrial fire risk worldwide from", "near-real-time NASA satellite data."], "Python  TypeScript  NASA FIRMS"),
    ("gnnome-dh5alpha", ["Checks a graph neural net genome", "assembler against Raven on E. coli."], "Python  GNN  Genomics"),
]
FONT = {"A": "01110 10001 10001 11111 10001 10001 10001", "B": "11110 10001 10001 11110 10001 10001 11110",
        "H": "10001 10001 10001 11111 10001 10001 10001", "I": "111 010 010 010 010 010 111",
        "R": "11110 10001 10001 11110 10100 10010 10001", "J": "00111 00010 00010 00010 00010 10010 01100"}

# ---------- data ----------
def get(url):
    head = {"User-Agent": "profile-cards"}
    if "api.github.com" in url and os.environ.get("GITHUB_TOKEN"):
        head["Authorization"] = "Bearer " + os.environ["GITHUB_TOKEN"]
    with urllib.request.urlopen(urllib.request.Request(url, headers=head), timeout=30) as r:
        return r.read().decode()

def parse_calendar(h):
    tips = dict(re.findall(r'<tool-tip[^>]* for="([\w-]+)"[^>]*>([^<]*)<', h))
    days = []
    for d, i, l in re.findall(r'data-date="([\d-]+)" id="([\w-]+)" data-level="(\d)"', h):
        n = re.match(r"[\d,]+", tips[i])
        days.append((datetime.date.fromisoformat(d), int(l), int(n[0].replace(",", "")) if n else 0))
    days.sort()
    total = int(re.search(r"([\d,]+)\s+contributions?\s+in the last year", h)[1].replace(",", ""))
    if len(days) < 360 or sum(d[2] for d in days) != total:
        raise SystemExit("GitHub's contribution page changed; keeping the old cards")
    return days, total

def streaks(counts):
    best = run = 0
    for n in counts:
        run = run + 1 if n else 0
        best = max(best, run)
    tail = counts[:-1] if counts and not counts[-1] else counts   # today may not have started yet
    cur = 0
    for n in reversed(tail):
        if not n: break
        cur += 1
    return cur, best

def last_commit(repo):
    """My latest commit, so a bot that commits daily doesn't keep a repo on top. None if the repo is empty."""
    url = f"https://api.github.com/repos/{USER}/{repo}/commits?per_page=1"
    try:
        found = json.loads(get(f"{url}&author={USER}")) or json.loads(get(url))
    except urllib.error.HTTPError as e:
        if e.code == 409:   # empty repository
            return None
        raise
    return (found[0]["commit"]["committer"]["date"], found[0]["sha"][:7]) if found else None

def git_log(repos):
    recent = sorted((r for r in repos if r["name"] != USER), key=lambda r: r["pushed_at"], reverse=True)[:15]
    rows = [(*c, r) for r in recent if (c := last_commit(r["name"]))]
    rows.sort(key=lambda x: x[0], reverse=True)
    log = []
    for i, (date, sha, r) in enumerate(rows[:ABOUT_ROWS]):
        note = NOTES.get(r["name"]) or " ".join((r["description"] or "").split())
        msg, room = f'{r["name"]}: {note}' if note else r["name"], 78 if i else 62   # the first row also holds (HEAD -> main)
        log.append((sha, msg if len(msg) <= room else msg[:room - 1].rstrip(" ,.:;") + "\u2026",
                    datetime.date.fromisoformat(date[:10]).strftime("%b %Y")))
    return log + [("", "init: joined GitHub", "Aug 2020")]

def fetch():
    count = lambda q: json.loads(get(f"https://api.github.com/search/{q}&per_page=1"))["total_count"]
    days, total = parse_calendar(get(f"https://github.com/users/{USER}/contributions"))
    repos = [r for r in json.loads(get(f"https://api.github.com/users/{USER}/repos?per_page=100")) if not r["fork"]]
    return dict(log=git_log(repos), days=days, total=total, commits=count(f"commits?q=author:{USER}"),
                prs=count(f"issues?q=author:{USER}+type:pr"), issues=count(f"issues?q=author:{USER}+type:issue"),
                repos=len(repos), stars=sum(r["stargazers_count"] for r in repos),
                langs=collections.Counter(r["language"] for r in repos if r["language"]))

# ---------- drawing ----------
CSS = """text{font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,'Liberation Mono',monospace}
.s{animation:sq 10s linear infinite both}.in{animation:in .5s ease-out both}
@keyframes sq{0%{opacity:0;fill:var(--f)}2%{opacity:1;fill:var(--f)}6%{opacity:1;fill:var(--c)}66%{opacity:1}70%,100%{opacity:0;fill:var(--c)}}
@keyframes nm{0%{opacity:0;fill:var(--f)}2%{opacity:1;fill:var(--f)}6%,30%{opacity:1;fill:var(--c)}33%{fill:var(--f)}38%,48%{fill:var(--c)}51%{fill:var(--f)}56%{fill:var(--c)}66%{opacity:1}70%,100%{opacity:0;fill:var(--c)}}
@keyframes in{from{opacity:0;transform:translateY(6px)}}
.n{animation-name:nm}@media (prefers-reduced-motion:reduce){.s,.in{animation:none}}"""

def text(x, y, s, fill, size=13, extra=""):
    return f'<text x="{x}" y="{y}" font-size="{size}" fill="{fill}" {extra}>{escape(str(s))}</text>'

def sq(x, y, size, color, delay, cls="s"):
    return f'<rect class="{cls}" style="--c:{color};animation-delay:{delay:.2f}s" fill="{color}" x="{x:g}" y="{y:g}" width="{size:g}" height="{size:g}" rx="1.5"/>'

def card(t, h, body, label, w=W):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-label="{escape(label)}">'
            f'<style>svg{{--f:{t["flash"]}}}{CSS}</style><rect x=".5" y=".5" width="{w-1}" height="{h-1}" rx="10" fill="{t["bg"]}" stroke="{t["line"]}"/>\n'
            + "\n".join(body) + "\n</svg>\n")

def title(t, name, cmd, x=24):
    return [f'<rect x="{x}" y="23" width="10" height="10" rx="2" fill="{t["red"]}"/>', text(x + 20, 33, name, t["text"], 15, 'font-weight="700"'),
            text(x + 32 + len(name) * 9.1, 33, cmd, t["dim"], 12.5)]

def header(t, theme, _):
    p = (OUT / f"portrait-{theme}.svg").read_text(encoding="utf-8")
    p = re.sub(r'width="\d+" height="\d+" role="img" aria-label="[^"]*"', 'x="14" y="14" width="272" height="272"', p, count=1)
    b, rnd, x, step = [p], random.Random(3), 316, 18
    for ch in "ABHII":
        rows = FONT[ch].split()
        for r, row in enumerate(rows):
            for c, on in enumerate(row):
                if on == "1":
                    px = x + c * step
                    b.append(sq(px, 62 + r * step, 15.5, rnd.choice(t["lev"][2:4] + [t["red"]]), (px - 316) / 500 * 1.8 + rnd.random() * .5, "s n"))
        x += (len(rows[0]) + 1) * step
    b += [text(317, 212, "Building AI, satellite and genomics tools,", t["text"], 14.5), text(317, 233, "and 3D sites for the web.", t["text"], 14.5)]
    return card(t, 300, b, "Abhii: pixel portrait and name made of contribution squares")

def about(t, _, d):
    log = d["log"]
    b = title(t, "about", "git log --graph")
    y0, gap = 66, 27
    b.append(f'<path d="M33 {y0} V{y0 + gap * (len(log) - 1)}" stroke="{t["red"]}" stroke-width="2"/>')
    for i, (sha, msg, when) in enumerate(log):
        y = y0 + i * gap
        dot = (f'<circle cx="33" cy="{y}" r="5" fill="{t["bg"]}" stroke="{t["red"]}" stroke-width="2"/>' if i == 0 else
               f'<rect x="28" y="{y-5}" width="10" height="10" rx="2" fill="{t["red"]}"/>')
        head = f'<tspan fill="{t["red"]}" font-weight="700">(HEAD -&gt; main) </tspan>' if i == 0 else ""
        sh = f'<tspan fill="{t["dim"]}">{sha} </tspan>' if sha else ""
        b.append(f'<g class="in" style="animation-delay:{i*.18:.2f}s">{dot}<text x="54" y="{y+4.5}" font-size="13" fill="{t["text"]}">{sh}{head}{escape(msg)}</text>'
                 + text(816, y + 4.5, when, t["dim"], 12, 'text-anchor="end"') + "</g>")
    return card(t, y0 + gap * len(log) + 2, b, "About: " + "; ".join(m for _, m, _ in log))

def stack(t, *_):
    b = title(t, "stack", f"ls ~/stack | wc -l  {len(STACK)}")
    for i, (k, name, col) in enumerate(STACK):
        cx = 24 + 88 * i + 44
        b.append(f'<g class="in" style="animation-delay:{i*.12:.2f}s"><rect x="{cx-29}" y="54" width="58" height="58" rx="8" fill="{t["empty"]}"/>'
                 + (f'<svg x="{cx-15}" y="68" width="30" height="30" viewBox="0 0 24 24"><path fill="{col or t["ink"]}" d="{ICONS[k]}"/></svg>' if k in ICONS else
                    text(cx, 88, name, col, 17, 'text-anchor="middle" font-weight="800"'))
                 + text(cx, 132, name, t["text"], 12, 'text-anchor="middle"') + "</g>")
    return card(t, 150, b, "Stack: " + ", ".join(s[1] for s in STACK))

def stats(t, _, d):
    b = title(t, "stats", "public activity")
    cols = [("commits", d["commits"]), ("PRs", d["prs"]), ("issues", d["issues"]), ("repos", d["repos"]), ("stars", d["stars"])]
    rnd = random.Random(5)
    for i, (name, n) in enumerate(cols):
        x, slabs = 34 + i * 88, 0 if n < 1 else max(1, min(10, round(math.log2(n + 1))))
        for s in range(slabs):
            y = 156 - s * 11
            col = t["lev"][3] if s < slabs - 1 else t["red"]
            b.append(f'<rect class="s" style="--c:{col};animation-delay:{i*.2+s*.12:.2f}s" fill="{col}" x="{x}" y="{y}" width="50" height="9" rx="2"/>')
        b += [text(x + 25, 156 - max(slabs - 1, 0) * 11 - 8, f"{n:,}", t["text"], 14, 'text-anchor="middle" font-weight="700"'),
              text(x + 25, 184, name, t["dim"], 12, 'text-anchor="middle"')]
    b.append(text(34, 206, "bar height uses a log scale", t["dim"], 10.5))
    b += title(t, "languages", "repos by main language", 490)
    top = d["langs"].most_common(5)
    for i, (l, n) in enumerate(top):
        y = 66 + i * 26
        b.append(text(490, y + 10, l, t["text"], 12.5))
        b += [sq(610 + k * 14, y, 11, t["lev"][3 if k % 3 else 2], i * .2 + k * .08) for k in range(min(n, 13))]
        b.append(text(816, y + 10, n, t["dim"], 12, 'text-anchor="end"'))
    return card(t, 222, b, "Stats: " + ", ".join(f"{n} {k}" for k, n in cols))

def streak(t, _, d):
    b, rnd = title(t, "streak", "last 12 months"), random.Random(9)
    first = d["days"][0][0]
    start = first - datetime.timedelta(days=(first.weekday() + 1) % 7)      # weeks begin on Sunday
    last_label = -9
    for day, lev, _n in d["days"]:
        wk, wd = divmod((day - start).days, 7)
        x, y = 54 + wk * 11.4, 68 + wd * 11.4
        if day.day == 1 and wk - last_label > 2:
            b.append(text(x, 59, day.strftime("%b"), t["dim"], 10.5)); last_label = wk
        b.append(sq(x, y, 9.4, t["lev"][lev], wk * .035 + rnd.random() * .4) if lev else
                 f'<rect x="{x:g}" y="{y:g}" width="9.4" height="9.4" rx="1.5" fill="{t["empty"]}"/>')
    b += [text(24, 68 + r * 11.4 + 8.5, n, t["dim"], 10.5) for r, n in ((1, "Mon"), (3, "Wed"), (5, "Fri"))]
    cur, best = streaks([x[2] for x in d["days"]])
    plural = lambda n: f"{n} day" + "s" * (n != 1)
    for y, v, lab, c in ((66, f'{d["total"]:,}', "contributions", t["red"]), (103, plural(cur), "current streak", t["text"]), (140, plural(best), "longest in 12 months", t["text"])):
        b += [text(684, y, v, c, 15, 'font-weight="700"'), text(684, y + 14, lab, t["dim"], 11)]
    return card(t, 172, b, f'Streak: {d["total"]} contributions in the last year, current streak {plural(cur)}, longest {plural(best)}')

def project(t, name, lines, tech):
    b = [f'<path d="M24 24h12v14l-6-4-6 4z" fill="{t["red"]}"/>', text(46, 36, name, t["red"], 16, 'font-weight="700"'),
         *[text(24, 66 + i * 20, l, t["text"], 13) for i, l in enumerate(lines)],
         f'<rect x="24" y="109" width="9" height="9" rx="2" fill="{t["red"]}"/>', text(42, 118, tech, t["dim"], 12)]
    rnd = random.Random(name)
    b += [sq(340 + c * 13, 24 + r * 13, 10.5, t["lev"][rnd.randint(1, 4)], rnd.random() * 1.6) for r in range(2) for c in range(4)]
    return card(t, 138, b, f"{name}: {' '.join(lines)}", 414)

def main():
    data, files = fetch(), {}
    for theme in SHOW:
        t = THEMES[theme]
        for f in (header, about, stack, stats, streak):
            files[f"{f.__name__}-{theme}.svg"] = f(t, theme, data)
        files[f"projects-title-{theme}.svg"] = card(t, 56, title(t, "projects", "gh repo list --pinned"), "Projects")
        for name, lines, tech in PROJECTS:
            files[f"project-{name.lower()}-{theme}.svg"] = project(t, name, lines, tech)
    for n, s in files.items():
        (OUT / n).write_text(s, encoding="utf-8", newline="\n")
    print({k: v for k, v in data.items() if k != "days"}, "streaks", streaks([x[2] for x in data["days"]]), len(files), "files")

if __name__ == "__main__":
    main()
