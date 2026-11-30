#!/usr/bin/env python3
"""Check a candidate colour scheme for greyscale and colour-blind separation.

Usage:
    palette_check.py '#332288' '#999933' '#882255' [--names ours baseline reaction]
                     [--sheet OUT.png] [--min-normal 15] [--min-cvd 8] [--min-grey 10]
    palette_check.py --selftest

For every colour it prints the lightness L* (all that survives greyscale printing) and the
contrast on white (4.5:1 or more means the colour can be used for text). Then it gives the
closest pair under normal vision, in greyscale, and under simulated protanopia, deuteranopia
and tritanopia, and lists every pair closer than the thresholds. The exit status is 1 when any
pair is too close.

Distances are CIEDE2000 (about 1 is barely visible, 10 or more reads as clearly different).
The greyscale distance is the difference in L*. Colour blindness is simulated with the
Machado, Oliveira & Fernandes (2009) matrices at full severity, applied in linear RGB.
The thresholds are starting points; pass only the colours that are drawn together.

The numbers need only the standard library. --sheet also draws a swatch sheet (normal,
greyscale and the three simulations, as fills and as thin lines with markers); that part needs
matplotlib, so run it with a project venv's python.
"""
import argparse
import math
import sys
from itertools import combinations

MACHADO = {  # severity 1.0, linear RGB
    "protanopia": ((0.152286, 1.052583, -0.204868),
                   (0.114503, 0.786281, 0.099216),
                   (-0.003882, -0.048116, 1.051998)),
    "deuteranopia": ((0.367322, 0.860646, -0.227968),
                     (0.280085, 0.672501, 0.047413),
                     (-0.011820, 0.042940, 0.968881)),
    "tritanopia": ((1.255528, -0.076749, -0.178779),
                   (-0.078411, 0.930809, 0.147602),
                   (0.004733, 0.691367, 0.303900)),
}
VIEWS = ("normal", "greyscale", "protanopia", "deuteranopia", "tritanopia")


def hex_to_rgb(h):
    h = h.strip().lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    if len(h) != 6:
        raise ValueError(f"not a hex colour: #{h}")
    return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))


def to_linear(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def to_srgb(c):
    c = min(max(c, 0.0), 1.0)
    return 12.92 * c if c <= 0.0031308 else 1.055 * c ** (1 / 2.4) - 0.055


def luminance(lin):
    r, g, b = lin
    return 0.2126729 * r + 0.7151522 * g + 0.0721750 * b


def lab(lin):
    r, g, b = (min(max(c, 0.0), 1.0) for c in lin)
    x = (0.4124564 * r + 0.3575761 * g + 0.1804375 * b) / 0.95047
    y = 0.2126729 * r + 0.7151522 * g + 0.0721750 * b
    z = (0.0193339 * r + 0.1191920 * g + 0.9503041 * b) / 1.08883

    def f(t):
        return t ** (1 / 3) if t > (6 / 29) ** 3 else t / (3 * (6 / 29) ** 2) + 4 / 29

    fx, fy, fz = f(x), f(y), f(z)
    return (116 * fy - 16, 500 * (fx - fy), 200 * (fy - fz))


def simulate(lin, view):
    if view == "normal":
        return lin
    if view == "greyscale":
        y = luminance(lin)
        return (y, y, y)
    m = MACHADO[view]
    return tuple(min(max(sum(m[i][j] * lin[j] for j in range(3)), 0.0), 1.0) for i in range(3))


def de2000(lab1, lab2):
    l1, a1, b1 = lab1
    l2, a2, b2 = lab2
    cbar = (math.hypot(a1, b1) + math.hypot(a2, b2)) / 2
    g = 0.5 * (1 - math.sqrt(cbar ** 7 / (cbar ** 7 + 25 ** 7)))
    a1p, a2p = (1 + g) * a1, (1 + g) * a2
    c1p, c2p = math.hypot(a1p, b1), math.hypot(a2p, b2)
    h1p = math.degrees(math.atan2(b1, a1p)) % 360 if (a1p or b1) else 0.0
    h2p = math.degrees(math.atan2(b2, a2p)) % 360 if (a2p or b2) else 0.0
    dlp, dcp = l2 - l1, c2p - c1p
    if c1p * c2p == 0:
        dhp = 0.0
    else:
        dhp = h2p - h1p
        if dhp > 180:
            dhp -= 360
        elif dhp < -180:
            dhp += 360
    dhp_big = 2 * math.sqrt(c1p * c2p) * math.sin(math.radians(dhp) / 2)
    lbp, cbp = (l1 + l2) / 2, (c1p + c2p) / 2
    if c1p * c2p == 0:
        hbp = h1p + h2p
    elif abs(h1p - h2p) <= 180:
        hbp = (h1p + h2p) / 2
    elif h1p + h2p < 360:
        hbp = (h1p + h2p + 360) / 2
    else:
        hbp = (h1p + h2p - 360) / 2
    t = (1 - 0.17 * math.cos(math.radians(hbp - 30)) + 0.24 * math.cos(math.radians(2 * hbp))
         + 0.32 * math.cos(math.radians(3 * hbp + 6)) - 0.20 * math.cos(math.radians(4 * hbp - 63)))
    dtheta = 30 * math.exp(-(((hbp - 275) / 25) ** 2))
    rc = 2 * math.sqrt(cbp ** 7 / (cbp ** 7 + 25 ** 7))
    sl = 1 + 0.015 * (lbp - 50) ** 2 / math.sqrt(20 + (lbp - 50) ** 2)
    sc = 1 + 0.045 * cbp
    sh = 1 + 0.015 * cbp * t
    rt = -math.sin(math.radians(2 * dtheta)) * rc
    return math.sqrt((dlp / sl) ** 2 + (dcp / sc) ** 2 + (dhp_big / sh) ** 2
                     + rt * (dcp / sc) * (dhp_big / sh))


def selftest():
    # Sharma, Wu & Dalal (2005) CIEDE2000 test pairs
    cases = [((50.0, 2.6772, -79.7751), (50.0, 0.0, -82.7485), 2.0425),
             ((50.0, 0.0, 0.0), (50.0, -1.0, 2.0), 2.3669),
             ((50.0, 2.5, 0.0), (73.0, 25.0, -18.0), 27.1492),
             ((60.2574, -34.0099, 36.2677), (60.4626, -34.1751, 39.4387), 1.2644)]
    ok = True
    for p, q, want in cases:
        got = de2000(p, q)
        ok &= abs(got - want) < 1e-3
        print(f"dE2000 {got:.4f} (expected {want:.4f})")
    print("selftest", "passed" if ok else "FAILED")
    return 0 if ok else 1


def draw_sheet(colours, names, path):
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        print("\n(no matplotlib here: rerun with a project venv's python to draw the sheet)")
        return
    n = len(colours)
    fig, axes = plt.subplots(len(VIEWS), 1, figsize=(max(4.0, 1.1 * n + 1.4), 1.0 * len(VIEWS)))
    for ax, view in zip(axes, VIEWS):
        for k, hx in enumerate(colours):
            rgb = tuple(to_srgb(c) for c in simulate(tuple(map(to_linear, hex_to_rgb(hx))), view))
            ax.add_patch(plt.Rectangle((k + 0.08, 0.45), 0.84, 0.5, color=rgb))
            ax.plot([k + 0.1, k + 0.9], [0.22, 0.22], color=rgb, lw=1.5, marker="o", ms=4,
                    markevery=[1], mec="black", mew=0.5)
        ax.set_xlim(0, n)
        ax.set_ylim(0, 1)
        ax.set_yticks([])
        ax.set_xticks([])
        ax.set_ylabel(view, rotation=0, ha="right", va="center", color="black")
        for s in ax.spines.values():
            s.set_visible(False)
    for k, name in enumerate(names):
        axes[0].text(k + 0.5, 1.05, name, ha="center", va="bottom", fontsize=8, color="black")
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    print(f"\nswatch sheet: {path}")


def main():
    p = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    p.add_argument("colours", nargs="*", help="hex colours, e.g. '#332288'")
    p.add_argument("--names", nargs="*", help="a name per colour (roles), same order")
    p.add_argument("--sheet", help="write a swatch sheet PNG here (needs matplotlib)")
    p.add_argument("--min-normal", type=float, default=15.0, help="CIEDE2000, normal vision")
    p.add_argument("--min-cvd", type=float, default=8.0, help="CIEDE2000, each simulation")
    p.add_argument("--min-grey", type=float, default=10.0, help="difference in L*")
    p.add_argument("--selftest", action="store_true", help="check the CIEDE2000 code")
    a = p.parse_args()
    if a.selftest:
        return selftest()
    if len(a.colours) < 2:
        p.error("give at least two colours")
    names = a.names or [c if c.startswith("#") else "#" + c for c in a.colours]
    if len(names) != len(a.colours):
        p.error("--names needs one name per colour")

    lin = [tuple(map(to_linear, hex_to_rgb(c))) for c in a.colours]
    width = max(len(nm) for nm in names)
    print(f"{'colour':<{width}}  hex      L*    contrast on white")
    for nm, c, li in zip(names, a.colours, lin):
        y = luminance(li)
        contrast = 1.05 / (y + 0.05)
        note = "" if contrast >= 4.5 else "  (too light for text: use a darker shade)"
        print(f"{nm:<{width}}  #{c.lstrip('#').upper():6}  {lab(li)[0]:5.1f}  {contrast:4.1f}:1{note}")

    limits = {"normal": a.min_normal, "greyscale": a.min_grey}
    limits.update({v: a.min_cvd for v in MACHADO})
    failed = []
    print(f"\nclosest pair per view (CIEDE2000; greyscale is the difference in L*)")
    for view in VIEWS:
        labs = [lab(simulate(li, view)) for li in lin]
        dist = []
        for i, j in combinations(range(len(lin)), 2):
            d = abs(labs[i][0] - labs[j][0]) if view == "greyscale" else de2000(labs[i], labs[j])
            dist.append((d, names[i], names[j]))
        dist.sort()
        d, x, y = dist[0]
        status = "ok" if d >= limits[view] else f"TOO CLOSE (< {limits[view]:g})"
        print(f"  {view:<12} {d:5.1f}  {x} / {y}  {status}")
        close = [t for t in dist if t[0] < limits[view]]
        if close:
            failed.append((view, close))
    if failed:
        print("\npairs below the threshold:")
        for view, close in failed:
            print(f"  {view}: " + ", ".join(f"{x} / {y} {d:.1f}" for d, x, y in close))
    print("\nRESULT:", "FAIL (" + ", ".join(v for v, _ in failed) + ")" if failed else "PASS")
    if a.sheet:
        draw_sheet(a.colours, names, a.sheet)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
