"""
build.py - generates index.html for my GitHub Pages portfolio.

How it works:
  1. Reads all the text from content.json
  2. Draws a small SVG chart for each project (pure Python, no extra libraries)
  3. Fills template.html with Jinja2 and writes index.html

Usage:
  pip install jinja2
  python build.py
Then upload index.html (and cv.pdf) to the SunnyShedgeDS.github.io repo.
"""

import json
import math
import random
from pathlib import Path

from jinja2 import Environment, FileSystemLoader

HERE = Path(__file__).parent
W, H = 320, 120          # size of every project chart
PAD = 10


# ---------- tiny helpers ----------

def scale(values, lo, hi):
    """Map a list of numbers onto the pixel range lo..hi."""
    vmin, vmax = min(values), max(values)
    span = (vmax - vmin) or 1
    return [lo + (v - vmin) / span * (hi - lo) for v in values]


def polyline(xs, ys):
    return " ".join(f"{x:.1f},{y:.1f}" for x, y in zip(xs, ys))


# ---------- one function per chart type ----------

def chart_forecast(rng):
    """Actual sales vs forecast, with the forecast window shaded."""
    n, split = 60, 45
    actual = [100 + 25 * math.sin(2 * math.pi * d / 7) + d * 0.6 + rng.gauss(0, 5) for d in range(n)]
    fitted = [100 + 25 * math.sin(2 * math.pi * d / 7) + d * 0.6 for d in range(n)]
    lo, hi = min(actual + fitted), max(actual + fitted)
    xs = scale(range(n), PAD, W - PAD)
    ya = [H - PAD - (v - lo) / (hi - lo) * (H - 2 * PAD) for v in actual]
    yf = [H - PAD - (v - lo) / (hi - lo) * (H - 2 * PAD) for v in fitted]
    sx = xs[split]
    return f"""
    <rect x="{sx:.1f}" y="0" width="{W - sx:.1f}" height="{H}" class="c-shade"/>
    <polyline points="{polyline(xs, ya)}" class="c-line"/>
    <polyline points="{polyline(xs[split:], yf[split:])}" class="c-pred"/>
    <text x="{sx + 6:.1f}" y="16" class="c-label">forecast</text>"""


def chart_shap(rng):
    """Horizontal SHAP-style bars: positive and negative feature impact."""
    feats = [("floor area", 0.9), ("location", 0.7), ("property type", 0.35),
             ("year built", -0.25), ("distance to station", -0.45)]
    mid = W * 0.55
    bar_h, gap = 14, 8
    out = [f'<line x1="{mid}" y1="4" x2="{mid}" y2="{H - 4}" class="c-axis"/>']
    for i, (name, v) in enumerate(feats):
        y = 10 + i * (bar_h + gap) * 0.95
        length = abs(v) * (W - mid - PAD)
        x = mid if v > 0 else mid - length
        cls = "c-pos" if v > 0 else "c-neg"
        out.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{length:.1f}" height="{bar_h}" rx="3" class="{cls}"/>')
        tx = mid - 6 if v > 0 else mid + 6
        anchor = "end" if v > 0 else "start"
        out.append(f'<text x="{tx:.1f}" y="{y + 11:.1f}" text-anchor="{anchor}" class="c-label">{name}</text>')
    return "".join(out)


def chart_scatter(rng):
    """Scatter with a fitted trend line."""
    pts = []
    for _ in range(45):
        x = rng.uniform(0, 1)
        y = 0.25 + 0.55 * x + rng.gauss(0, 0.09)
        pts.append((x, min(max(y, 0), 1)))
    out = []
    for x, y in pts:
        cx = PAD + x * (W - 2 * PAD)
        cy = H - PAD - y * (H - 2 * PAD)
        out.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="3.2" class="c-dot"/>')
    # least-squares line, done by hand
    n = len(pts)
    mx = sum(p[0] for p in pts) / n
    my = sum(p[1] for p in pts) / n
    slope = sum((p[0] - mx) * (p[1] - my) for p in pts) / sum((p[0] - mx) ** 2 for p in pts)
    icpt = my - slope * mx
    y0 = H - PAD - icpt * (H - 2 * PAD)
    y1 = H - PAD - (icpt + slope) * (H - 2 * PAD)
    out.append(f'<line x1="{PAD}" y1="{y0:.1f}" x2="{W - PAD}" y2="{y1:.1f}" class="c-pred"/>')
    out.append(f'<text x="{PAD}" y="16" class="c-label">deprivation → case rate</text>')
    return "".join(out)


def chart_bars(rng):
    """Spend by category, like a parsed receipt."""
    cats = ["Dairy", "Veg", "Bakery", "Meat", "Snacks", "Drinks"]
    vals = [rng.uniform(2, 12) for _ in cats]
    vmax = max(vals)
    bw = (W - 2 * PAD) / len(cats)
    out = []
    for i, (c, v) in enumerate(zip(cats, vals)):
        h = v / vmax * (H - 38)
        x = PAD + i * bw + 6
        out.append(f'<rect x="{x:.1f}" y="{H - 20 - h:.1f}" width="{bw - 12:.1f}" height="{h:.1f}" rx="3" class="c-bar"/>')
        out.append(f'<text x="{x + (bw - 12) / 2:.1f}" y="{H - 6}" text-anchor="middle" class="c-label">{c}</text>')
    return "".join(out)


CHARTS = {
    "forecast": chart_forecast,
    "shap": chart_shap,
    "scatter": chart_scatter,
    "bars": chart_bars,
}


def make_svg(kind, seed):
    rng = random.Random(seed)          # fixed seed = same chart every build
    body = CHARTS[kind](rng)
    return f'<svg viewBox="0 0 {W} {H}" class="chart" role="img" aria-hidden="true">{body}</svg>'


# ---------- build ----------

def main():
    content = json.loads((HERE / "content.json").read_text(encoding="utf-8"))

    for i, p in enumerate(content["projects"]):
        p["svg"] = make_svg(p["chart"], seed=i + 7)

    env = Environment(loader=FileSystemLoader(HERE), autoescape=True)
    html = env.get_template("template.html").render(**content)

    (HERE / "index.html").write_text(html, encoding="utf-8")
    print(f"Built index.html with {len(content['projects'])} projects.")


if __name__ == "__main__":
    main()
