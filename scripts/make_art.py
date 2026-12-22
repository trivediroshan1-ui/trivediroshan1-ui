"""Draws every picture on the profile page, dark and light. Run: python3 scripts/make_art.py
Marks come from the site's case catalogue, so a picture can't disagree with the results.
Needs only the standard library. Text is drawn as DM Sans outlines (SIL Open Font License), because GitHub
doesn't load web fonts inside pictures. Every picture has a text description, and the README repeats the facts in words."""
import json, os, sys, urllib.request
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.environ.get("CATALOGUE", "https://roshantrivedi.co.in/data/catalogue.json")
F = json.load(open(os.path.join(ROOT, "scripts", "dmsans-glyphs.json"), encoding="utf-8"))
THEMES = {
    "dark": dict(bg="#05061a", card="#0a0f2b", line="#24304f", ink="#f1f5ff", sub="#b4c0dc", ok=".62", red="#ff6b81", cyan="#4de2ff", violet="#a78bfa", green="#34d399", amber="#f7c873", blue="#6ea8ff"),
    "light": dict(bg="#f7f9ff", card="#ffffff", line="#d5dcec", ink="#0b1230", sub="#465272", ok=".55", red="#d6304c", cyan="#0a86a6", violet="#6d3fe0", green="#0b7d53", amber="#a5650c", blue="#1f5fd0"),
}
LABS = [  # key in the catalogue, file, title, what it found, colour, icon
    ("pam", "pam", "Privileged access lab", "One default, \"fail open\", gave six people admin with no check during an outage. Closing it stopped that.", "blue",
     '<circle cx="22" cy="32" r="13"/><path d="M35 32h23M50 32v9M58 32v7"/>'),
    ("ca", "ca", "Sign-in, MFA and AI agent lab", "MFA alone doesn't hold. One weak link, before or after sign-in, lets the attacker through.", "amber",
     '<path d="M32 6c9 6 17 7 22 7 0 22-7 36-22 45C17 49 10 35 10 13c5 0 13-1 22-7z"/><path d="M22 32l8 8 13-15"/>'),
    ("nhi", "nhi", "Machine identity lab", "In 20 cases a control was switched off and nothing noticed.", "green",
     '<rect x="12" y="20" width="40" height="32" rx="8"/><path d="M32 20V9M4 32v10M60 32v10M25 43h14"/><circle cx="24" cy="33" r="2.6"/><circle cx="40" cy="33" r="2.6"/>'),
    ("agl", "agl", "AI governance lab", "Telling a model \"do not reveal this\" changed nothing. Checking live permissions first worked.", "violet",
     '<path d="M15 6h24l11 11v41H15z"/><path d="M39 6v11h11M24 30h17M24 39h17M24 48h9"/>'),
    ("mcp", "mcp", "MCP approval gateway", "The gate held. I was the weak point: 40 production deploys approved in under half a second.", "cyan",
     '<circle cx="32" cy="32" r="25"/><path d="M25 22v20M39 22v20"/>'),
]

def width(t, size, w="r"):
    f = F[w]; return sum(f["g"].get(c, f["g"]["?"])[0] for c in t) * size / f["upm"] + (len(t) - 1) * TRACK[w] * size
TRACK = {"r": 0, "b": -.018}

def text(t, x, y, size, fill, w="r", anchor="start"):
    f = F[w]; k = size / f["upm"]
    if anchor != "start": x -= width(t, size, w) * (1 if anchor == "end" else .5)
    out, at = [], 0
    for c in t:
        adv, d = f["g"].get(c, f["g"]["?"])
        if d: out.append(f'<path transform="translate({at})" d="{d}"/>')
        at = round(at + adv + TRACK[w] * f["upm"], 1)
    return f'<g transform="translate({x:.1f} {y}) scale({k:.5f} {-k:.5f})" fill="{fill}">{"".join(out)}</g>'

def wrap(t, size, room, w="r"):
    lines, cur = [], ""
    for word in t.split():
        if cur and width(cur + " " + word, size, w) > room: lines.append(cur); cur = word
        else: cur = (cur + " " + word).strip()
    return lines + [cur]

def frame(w, h, title, desc, style, body, c, r=22):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-labelledby="t d"><title id="t">{esc(title)}</title><desc id="d">{esc(desc)}</desc>'
            f'<style>{style}@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}.dot{{display:none}}}}</style>'
            f'<rect x=".75" y=".75" width="{w-1.5}" height="{h-1.5}" rx="{r}" fill="{c["bg"]}" stroke="{c["line"]}" stroke-width="1.5"/>{body}</svg>\n')
esc = lambda s: s.replace("&", "&amp;").replace("<", "&lt;").replace('"', "&quot;")

def field(rows, c, x0, y0, w, cols, gap):
    """One dot per result, lab by lab. A ring marks a wrong guess."""
    p = w / cols; o = []
    for i, (lab, guess) in enumerate(rows):
        col, row = divmod(i, gap)
        x, y = x0 + p * (col + .5), y0 + p * (row + .5)
        hue = c[next(l[4] for l in LABS if l[0] == lab)]
        if guess == "Guess was wrong":
            o.append(f'<g class="w" style="animation-delay:{1.2 + col * .03:.2f}s"><circle cx="{x:.1f}" cy="{y:.1f}" r="{p*.47:.1f}" fill="{c["red"]}"/></g>')
        else:
            o.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{p*.25:.1f}" fill="{hue}" fill-opacity="{c["ok"]}"/>')
    return "".join(o)
# Everything is visible from the first frame; only the wrong guesses move, once, so nothing depends on the animation.
SWEEP = '.w{transform-box:fill-box;transform-origin:50% 100%;animation:p .8s ease-out}@keyframes p{0%,100%{transform:scale(1)}45%{transform:scale(1.35)}}'

def results(cases):
    order = [l[0] for l in LABS]
    rows = [(x["lab"], x["guess"]) for x in cases if x["guess"] in ("As guessed", "Guess was wrong")]
    return sorted(rows, key=lambda r: order.index(r[0]))          # stable: keeps each lab's own order

def header(cases, c, site=False):
    rows = results(cases); wrong = sum(g == "Guess was wrong" for _, g in rows); rr = 7; cols = -(-len(rows) // rr)
    b = []
    if site:
        b += [text("roshantrivedi.co.in", 40, 62, 24, c["cyan"], "b"), text("Identity security,", 40, 122, 56, c["ink"], "b"), text("tested in public.", 40, 180, 56, c["ink"], "b"), text("Five labs, five free books, 22 case studies.", 40, 222, 23, c["sub"])]
    else:
        b += [text("Roshan Trivedi", 40, 84, 60, c["ink"], "b"), text("I test whether identity and AI controls hold.", 40, 132, 27, c["ink"], "b"), text("In public, with my wrong guesses left in.", 40, 166, 27, c["cyan"], "b"),
              text("14+ years in privileged access and identity. Bengaluru.", 40, 207, 22, c["sub"])]
    y = 250; w = 720; p = w / cols
    b.append(f'<g class="f">{field(rows, c, 40, y, w, cols, rr)}</g>')
    yb = y + p * rr + 40
    x = 40
    b.append(text(f"{len(rows)} results against a guess written first.", x, yb, 22, c["sub"])); x += width(f"{len(rows)} results against a guess written first.", 22) + 12
    b.append(text(f"{wrong} wrong.", x, yb, 22, c["red"], "b"))
    d = f"{len(rows)} results from four labs, one dot each, checked against a guess written first. {wrong} guesses were wrong and are drawn as larger red dots."
    return frame(800, round(yb + 30), "roshantrivedi.co.in" if site else "Roshan Trivedi", ("Identity security, tested in public. " if site else "I test whether identity and AI controls hold, in public, with my wrong guesses left in. ") + d, SWEEP, "".join(b), c, 24)

def card(lab, cases, c):
    key, _, title, found, hue, icon = lab; col = c[hue]; g = [x["guess"] for x in cases if x["lab"] == key]; wrong = g.count("Guess was wrong"); recorded = "No guess recorded" not in g
    lines = wrap(found, 23, 652); y = 122; b = [f'<rect x="1.5" y="1.5" width="797" height="6" rx="3" fill="none"/>']
    b.append(f'<g transform="translate(32 30)"><rect width="68" height="68" rx="18" fill="{col}" fill-opacity=".14"/><g transform="translate(11 11) scale(.72)" fill="none" stroke="{col}" stroke-width="4.6" stroke-linecap="round" stroke-linejoin="round">{icon}</g></g>')
    b.append(text(title, 120, 60, 33, c["ink"], "b"))
    big = f"{len(g)} {'results' if key == 'pam' else 'cases'}" if recorded else f"{len(g)} use cases"
    b.append(text(big, 120, 92, 22, col, "b"))
    if recorded: b.append(text(f"{wrong} wrong guesses", 120 + width(big, 22, "b") + 14, 92, 22, c["red"], "b"))
    else: b.append(text("210 scripted checks", 120 + width(big, 22, "b") + 14, 92, 22, c["sub"]))
    b.append(f'<path d="M744 52l10 10-10 10" fill="none" stroke="{col}" stroke-width="4" stroke-linecap="round" stroke-linejoin="round"/>')
    for i, l in enumerate(lines): b.append(text(l, 32, 134 + i * 30, 23, c["sub"]))
    ys = 134 + len(lines) * 30 + 14; n = len(g); s = 736 / n; bw = min(s * .62, 9); m = []
    for i, k in enumerate(g):
        x = 32 + i * s
        if k == "Guess was wrong": m.append(f'<rect class="w" style="animation-delay:{.9+i/n:.2f}s" x="{x:.1f}" y="{ys-12}" width="{max(bw,4.4):.1f}" height="26" rx="1.6" fill="{c["red"]}"/>')
        elif k == "Not run here": m.append(f'<rect x="{x:.1f}" y="{ys+.6}" width="{bw:.1f}" height="12.8" rx="1.2" fill="none" stroke="{c["sub"]}" stroke-width=".9"/>')
        else: m.append(f'<rect x="{x:.1f}" y="{ys}" width="{bw:.1f}" height="14" rx="1.2" fill="{col}" fill-opacity="{c["ok"]}"/>')
    b.append(f'<g class="f">{"".join(m)}</g>')
    return frame(800, ys + 40, title, f"{found} " + (f"{len(g)} results, {wrong} wrong guesses, one bar each; tall red bars are the wrong ones." if recorded else f"{len(g)} documented use cases, one bar each. This lab recorded no guesses."), SWEEP, "".join(b), c)

def method(c):
    S = [("1", "Guess", "before any code"), ("2", "Lock it", "hashed, committed"), ("3", "Run it", "keep every result"), ("4", "Break it", "one control off"), ("5", "Compare", "did anything notice?"), ("6", "Publish", "mistakes included")]
    X = [40, 287, 534]; b = [text("How every case is tested", 40, 56, 33, c["ink"], "b")]
    b.append(f'<path d="M153 137H647M647 137V265M647 265H153" fill="none" stroke="{c["cyan"]}" stroke-width="3" stroke-opacity=".45"/>')
    for i, (n, a, t) in enumerate(S):
        x = X[i] if i < 3 else X[5 - i]; y = 84 if i < 3 else 212; last = i == 5; col = c["amber"] if last else c["cyan"]
        b.append(f'<rect class="k" style="animation-delay:{i*1.0:.1f}s" x="{x}" y="{y}" width="226" height="106" rx="16" fill="{c["card"]}" stroke="{col}" stroke-width="2"/>')
        b.append(f'<circle cx="{x+32}" cy="{y+37}" r="16" fill="{col}" fill-opacity=".18"/>' + text(n, x + 32, y + 44.5, 21, col, "b", "middle") + text(a, x + 58, y + 46, 27, c["ink"], "b") + text(t, x + 18, y + 84, 20.5, c["sub"]))
    st = '.k{animation:k 6s ease-out 2 both}@keyframes k{0%{stroke-width:2}4%{stroke-width:6}16%,100%{stroke-width:2}}'
    return frame(800, 346, "How every case is tested", " ".join(f"{n}. {a}: {t}." for n, a, t in S), st, "".join(b), c)

def load():
    if SRC.startswith("http"):
        return json.loads(urllib.request.urlopen(urllib.request.Request(SRC, headers={"User-Agent": "profile-art"}), timeout=30).read())["cases"]
    return json.load(open(SRC, encoding="utf-8"))["cases"]

if __name__ == "__main__":
    cases = load(); A = os.path.join(ROOT, "assets"); n = 0
    site = sys.argv[sys.argv.index("--site") + 1] if "--site" in sys.argv else None      # also draw the website repo's banner into this folder
    for t, c in THEMES.items():
        pics = {"header": header(cases, c), "lab-method": method(c), **{f"lab-{l[1]}": card(l, cases, c) for l in LABS}}
        for name, s in pics.items(): open(os.path.join(A, f"{name}-{t}.svg"), "w", encoding="utf-8").write(s); n += 1
        if site: open(os.path.join(site, f"banner-{t}.svg"), "w", encoding="utf-8").write(header(cases, c, True))
    print(n, "pictures drawn from", len(cases), "cases")
