"""Build the profile README and its SVGs from projects.json.

Usage:
    python scripts/build.py                      # uses counts from assets/dsa.json if present
    python scripts/build.py --leetcode path/to/LeetCode-DS-AA-Solutions

Every SVG is written twice, -dark and -light, so README.md can swap them
with <picture> when the viewer switches GitHub's theme.
"""
import argparse
import json
import os
from html import escape

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSETS = os.path.join(ROOT, "assets")

THEMES = {
    "dark":  {"card": "#161b22", "line": "#30363d", "fg": "#e6edf3", "mu": "#8b949e", "on": "#0d1117"},
    "light": {"card": "#f6f8fa", "line": "#d0d7de", "fg": "#1f2328", "mu": "#59636e", "on": "#ffffff"},
}
SANS = "-apple-system,'Segoe UI',Helvetica,Arial,sans-serif"
SERIF = "Georgia,'Times New Roman',serif"
MONO = "ui-monospace,SFMono-Regular,Menlo,Consolas,monospace"
ROW_H = 130  # every block shares this height, so blocks in one row line up


def anim(delay):
    return f"animation:in .5s ease-out {delay:.2f}s both"


def svg(w, h, body):
    return (
        f"<svg xmlns='http://www.w3.org/2000/svg' width='{w}' height='{h}' viewBox='0 0 {w} {h}'>"
        "<style>@keyframes in{from{opacity:0;transform:translateY(8px)}to{opacity:1;transform:none}}"
        "@media (prefers-reduced-motion:reduce){*{animation:none!important}}</style>"
        f"{body}</svg>"
    )


def wrap(text, max_chars):
    lines, cur = [], ""
    for word in text.split():
        if cur and len(cur) + 1 + len(word) > max_chars:
            lines.append(cur)
            cur = word
        else:
            cur = f"{cur} {word}".strip()
    return lines + [cur] if cur else lines


def header(cfg, t, theme):
    cats = cfg["categories"]
    x, chips = 0, []
    for c in cats.values():
        color = c[theme]
        chips.append(
            f"<rect x='{x}' y='212' width='14' height='14' rx='3' fill='{color}'/>"
            f"<text x='{x + 22}' y='224' font-family=\"{MONO}\" font-size='15' fill='{t['mu']}'>{escape(c['label'])}</text>"
        )
        x += 22 + len(c["label"]) * 9 + 30
    accent = cats["fs"][theme]
    line = escape(cfg["line"]).replace("malloc", f"<tspan fill='{accent}'>malloc</tspan>")
    body = (
        f"<g style='{anim(0)}'><text x='0' y='34' font-family=\"{MONO}\" font-size='20' fill='{t['mu']}'>{line}</text></g>"
        f"<g style='{anim(.25)}'><text x='0' y='118' font-family=\"{SANS}\" font-weight='700' font-size='76' "
        f"letter-spacing='-2.5' fill='{t['fg']}'>{escape(cfg['name'])}</text></g>"
        f"<g style='{anim(.45)}'><text x='0' y='164' font-family=\"{SERIF}\" font-style='italic' font-size='23' "
        f"fill='{t['mu']}'>{escape(cfg['sub'])}</text></g>"
        f"<g style='{anim(.65)}'>{''.join(chips)}</g>"
    )
    return svg(1000, 240, body)


def block(p, cfg, t, theme, delay):
    w, color = p["width"], cfg["categories"][p["cat"]][theme]
    kind = {"ml": "ml", "fs": "full-stack", "sy": "systems", "tl": "tools"}[p["cat"]]
    desc_lines = wrap(p["desc"], max(18, (w - 40) // 10))
    desc = "".join(
        f"<text x='18' y='{86 + i * 22}' font-family=\"{SERIF}\" font-size='18' fill='{t['mu']}'>{escape(s)}</text>"
        for i, s in enumerate(desc_lines[:2])
    )
    body = (
        f"<g style='{anim(delay)}'>"
        f"<rect x='1' y='1' width='{w - 2}' height='{ROW_H - 2}' rx='10' fill='{t['card']}' stroke='{t['line']}'/>"
        f"<path d='M1 11a10 10 0 0 1 10-10h{w - 22}a10 10 0 0 1 10 10v15H1z' fill='{color}'/>"
        f"<text x='14' y='19' font-family=\"{MONO}\" font-size='13' fill='{t['on']}'>{p['addr']} · {kind}</text>"
        f"<text x='{w - 14}' y='19' text-anchor='end' font-family=\"{MONO}\" font-size='13' fill='{t['on']}'>in use</text>"
        f"<text x='18' y='58' font-family=\"{SANS}\" font-weight='600' font-size='24' fill='{t['fg']}'>{escape(p['title'])}"
        f"<tspan dx='10' font-family=\"{MONO}\" font-weight='400' font-size='13' fill='{color}'>{escape(p['tags'])}</tspan></text>"
        f"{desc}</g>"
    )
    return svg(w, ROW_H, body)


def free(w, t):
    body = (
        "<defs><pattern id='h' width='8' height='8' patternUnits='userSpaceOnUse' patternTransform='rotate(45)'>"
        f"<line x1='0' y1='0' x2='0' y2='8' stroke='{t['line']}' stroke-width='1.5'/></pattern></defs>"
        f"<rect x='1' y='1' width='{w - 2}' height='{ROW_H - 2}' rx='10' fill='url(#h)' stroke='{t['line']}' stroke-dasharray='6 5'/>"
        f"<text x='14' y='{ROW_H - 14}' font-family=\"{MONO}\" font-size='13' fill='{t['mu']}'>free</text>"
    )
    return svg(w, ROW_H, body)


def count_leetcode(path):
    """Topic folder -> number of problem folders inside it."""
    counts = {}
    for topic in sorted(os.listdir(path)):
        full = os.path.join(path, topic)
        if topic.startswith(".") or not os.path.isdir(full):
            continue
        n = sum(1 for d in os.listdir(full) if os.path.isdir(os.path.join(full, d)))
        if n:
            counts[topic.replace("-", " ").lower()] = n
    return dict(sorted(counts.items(), key=lambda kv: -kv[1]))


def dsa(counts, cfg, t, theme):
    color, sq, gap = cfg["categories"]["ds"][theme], 18, 5
    x, y, parts, delay = 0, 44, [], 0.0
    for topic, n in counts.items():
        group_w = n * (sq + gap) + len(topic) * 9 + 36
        if x and x + group_w > 1000:
            x, y = 0, y + 34
        for i in range(n):
            parts.append(f"<rect x='{x + i * (sq + gap)}' y='{y}' width='{sq}' height='{sq}' rx='4' fill='{color}' style='{anim(delay)}'/>")
            delay += 0.05
        tx = x + n * (sq + gap) + 4
        parts.append(f"<text x='{tx}' y='{y + 14}' font-family=\"{MONO}\" font-size='15' fill='{t['mu']}'>{escape(topic)} {n}</text>")
        x += group_w
    total = sum(counts.values())
    head = (f"<text x='0' y='20' font-family=\"{MONO}\" font-size='14' letter-spacing='2' fill='{t['mu']}'>"
            f"SMALL ALLOCATIONS · LEETCODE · C++ · {total} SOLVED</text>")
    return svg(1000, y + 30, head + "".join(parts))


def picture(name, alt, width):
    return (
        "<picture>"
        f"<source media=\"(prefers-color-scheme: dark)\" srcset=\"assets/{name}-dark.svg\">"
        f"<img src=\"assets/{name}-light.svg\" alt=\"{escape(alt)}\" width=\"{width}\">"
        "</picture>"
    )


def readme(cfg, block_names):
    user, c = cfg["user"], cfg["contact"]
    out = [
        "<!-- Generated by scripts/build.py from projects.json. Edit those, then run the script. -->",
        "",
        picture("header", cfg["name"], "100%"),
        "",
    ]
    for row in cfg["rows"]:
        cells, row_w = [], sum(p["width"] for p in row)
        for p in row:
            # every row fills 98% of the width; the space between inline images takes ~0.5%
            pct = f"{p['width'] / row_w * 98 - (len(row) - 1) * 0.25:.1f}%"
            if p.get("free"):
                cells.append(picture(f"free-{p['width']}", "free memory", pct))
            else:
                link = f"https://github.com/{user}/{p['repo']}"
                cells.append(f"<a href=\"{link}\">{picture(block_names[p['repo']], p['title'], pct)}</a>")
        out += ["<p>", "\n".join(cells), "</p>", ""]
    out += [picture("dsa", "LeetCode patterns solved", "100%"), ""]
    langs = (f"https://github-readme-stats.vercel.app/api/top-langs/?username={user}"
             "&layout=compact&hide_border=true&langs_count=6")
    out += [
        "<picture>",
        f"<source media=\"(prefers-color-scheme: dark)\" srcset=\"{langs}&bg_color=0d1117&title_color=e6edf3&text_color=8b949e\">",
        f"<img src=\"{langs}&bg_color=ffffff&title_color=1f2328&text_color=59636e\" alt=\"Top languages\">",
        "</picture>",
        "",
        "<p>",
        f"<a href=\"mailto:{c['email']}\">{c['email']}</a> · <a href=\"{c['linkedin']}\">LinkedIn</a>",
    ]
    portfolio = f"<a href=\"{c['portfolio'] or '[your-portfolio-url]'}\">Portfolio</a>"
    out.append(f" · {portfolio}" if c["portfolio"] else f"<!-- · {portfolio} -->")
    snake = f"https://raw.githubusercontent.com/{user}/{user}/output"
    out += [
        "</p>",
        "",
        "<picture>",
        f"<source media=\"(prefers-color-scheme: dark)\" srcset=\"{snake}/github-snake-dark.svg\">",
        f"<img src=\"{snake}/github-snake.svg\" alt=\"Snake eating my contribution graph\" width=\"100%\">",
        "</picture>",
        "",
    ]
    return "\n".join(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--leetcode", help="path to a checkout of the LeetCode solutions repo")
    args = ap.parse_args()

    with open(os.path.join(ROOT, "projects.json"), encoding="utf-8") as f:
        cfg = json.load(f)
    os.makedirs(ASSETS, exist_ok=True)

    counts_file = os.path.join(ASSETS, "dsa.json")
    if args.leetcode:
        counts = count_leetcode(args.leetcode)
        with open(counts_file, "w", encoding="utf-8") as f:
            json.dump(counts, f, indent=2)
    elif os.path.exists(counts_file):
        with open(counts_file, encoding="utf-8") as f:
            counts = json.load(f)
    else:
        counts = {}

    def write(name, text):
        with open(os.path.join(ASSETS, name), "w", encoding="utf-8") as f:
            f.write(text)

    block_names, delay = {}, 0.8
    for theme, t in THEMES.items():
        write(f"header-{theme}.svg", header(cfg, t, theme))
        write(f"dsa-{theme}.svg", dsa(counts, cfg, t, theme))
        d = delay
        for row in cfg["rows"]:
            for p in row:
                if p.get("free"):
                    write(f"free-{p['width']}-{theme}.svg", free(p["width"], t))
                else:
                    name = "block-" + p["repo"].lower().strip("-").replace("_", "-")
                    block_names[p["repo"]] = name
                    write(f"{name}-{theme}.svg", block(p, cfg, t, theme, d))
                    d += 0.15

    with open(os.path.join(ROOT, "README.md"), "w", encoding="utf-8") as f:
        f.write(readme(cfg, block_names))


if __name__ == "__main__":
    main()
