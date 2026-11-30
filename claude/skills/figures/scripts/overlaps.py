"""Find overlapping text and markers in a matplotlib figure.

Use it in a check run after building the figure (it needs the Figure object, not the PDF):

    import os, sys; sys.path.insert(0, os.path.expanduser("~/.claude/skills/figures/scripts"))
    from overlaps import find_overlaps
    problems = find_overlaps(fig)
    print("\\n".join(problems) or "no overlaps")

It draws the figure once and reports:
- text that collides with other text (tick labels, legend entries, annotations, titles,
  axis labels), using each text's rotated outline, so tilted tick labels are not flagged
  just because their bounding boxes overlap;
- text that sticks out of the figure (it would be cut off, or widen the saved figure);
- markers of different artists that touch (lines with markers, scatters, box-plot fliers
  and medians). Markers of one artist touching each other (e.g. dense fliers) are only
  reported with same_artist=True.

Distances are in points. tol is how far two things may overlap before it counts.
Lines with markevery set are checked at every data point, so they can over-report.
"""
import math
from collections import defaultdict
from itertools import combinations

import matplotlib.text as mtext
from matplotlib.collections import PathCollection


def _drawn_texts(fig):
    """Draw the figure and return the Text artists that were actually drawn."""
    drawn = []
    original = mtext.Text.draw

    def recording_draw(self, renderer):
        original(self, renderer)
        if self.get_visible() and self.get_text().strip():
            drawn.append(self)

    recording_draw._supports_rasterization = True
    mtext.Text.draw = recording_draw
    try:
        fig.canvas.draw()
    finally:
        mtext.Text.draw = original
    seen, unique = set(), []
    for t in drawn:
        if id(t) not in seen:
            seen.add(id(t))
            unique.append(t)
    return unique


def _quad(text, renderer):
    """Corners of the text's rotated outline, in display pixels."""
    bb = text.get_window_extent(renderer)
    rot = text.get_rotation()
    if rot % 180 == 0:
        return [(bb.x0, bb.y0), (bb.x1, bb.y0), (bb.x1, bb.y1), (bb.x0, bb.y1)]
    text.set_rotation(0)
    try:
        flat = text.get_window_extent(renderer)
    finally:
        text.set_rotation(rot)
    w, h = flat.width, flat.height
    cx, cy = (bb.x0 + bb.x1) / 2, (bb.y0 + bb.y1) / 2  # a rotated box's bounding box shares its centre
    th = math.radians(rot)
    ux, uy, vx, vy = math.cos(th), math.sin(th), -math.sin(th), math.cos(th)
    return [(cx + sx * w / 2 * ux + sy * h / 2 * vx, cy + sx * w / 2 * uy + sy * h / 2 * vy)
            for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]


def _overlap_depth(p, q):
    """Separating-axis test for two convex quads: 0 if apart, else the smallest overlap."""
    depth = math.inf
    for poly in (p, q):
        for i in range(4):
            (x1, y1), (x2, y2) = poly[i], poly[(i + 1) % 4]
            nx, ny = y1 - y2, x2 - x1
            norm = math.hypot(nx, ny)
            if norm == 0:
                continue
            nx, ny = nx / norm, ny / norm
            pa = [x * nx + y * ny for x, y in p]
            qa = [x * nx + y * ny for x, y in q]
            d = min(max(pa), max(qa)) - max(min(pa), min(qa))
            if d <= 0:
                return 0.0
            depth = min(depth, d)
    return depth


def _tidy(value, limits):
    """Print round-off next to zero (2.2e-16 on a 0..5 axis) as 0."""
    span = abs(limits[1] - limits[0]) or 1.0
    return 0.0 if abs(value) < 1e-9 * span else value


def _name(artist, kind, ax_index):
    label = artist.get_label() if hasattr(artist, "get_label") else ""
    if label and not label.startswith("_"):
        return f"'{label}'"
    return f"unlabeled {kind}"


def _markers(fig):
    """(artist, name, axes index, x, y, radius) for every drawn marker, in display pixels."""
    px = fig.dpi / 72
    out = []
    for i, ax in enumerate(fig.axes):
        for line in ax.get_lines():
            if not line.get_visible() or line.get_marker() in (None, "None", "none", "", " "):
                continue
            if line.get_markersize() <= 0:
                continue
            r = (line.get_markersize() + line.get_markeredgewidth()) / 2 * px
            name = _name(line, "line markers", i)
            for x, y in line.get_transform().transform(line.get_xydata()):
                if math.isfinite(x) and math.isfinite(y) and (not line.get_clip_on() or ax.bbox.contains(x, y)):
                    out.append((line, name, i, x, y, r))
        for coll in ax.collections:
            if not isinstance(coll, PathCollection) or not coll.get_visible():
                continue
            offsets = coll.get_offsets()
            if len(offsets) == 0:
                continue
            sizes, widths = coll.get_sizes(), coll.get_linewidths()
            name = _name(coll, "scatter", i)
            for k, (x, y) in enumerate(coll.get_offset_transform().transform(offsets)):
                s = sizes[k % len(sizes)] if len(sizes) else 36.0
                e = widths[k % len(widths)] if len(widths) else 0.0
                r = (math.sqrt(s) + e) / 2 * px
                if math.isfinite(x) and math.isfinite(y) and (not coll.get_clip_on() or ax.bbox.contains(x, y)):
                    out.append((coll, name, i, x, y, r))
    return out


def find_overlaps(fig, tol=0.5, same_artist=False):
    """Return a list of readable problem descriptions; empty when nothing collides."""
    problems = []
    texts = _drawn_texts(fig)
    renderer = fig.canvas.get_renderer()
    pt = 72 / fig.dpi
    quads = [(t, _quad(t, renderer)) for t in texts]

    fb = fig.bbox
    for t, q in quads:
        xs, ys = [x for x, _ in q], [y for _, y in q]
        spill = max(fb.x0 - min(xs), max(xs) - fb.x1, fb.y0 - min(ys), max(ys) - fb.y1)
        if spill * pt > tol:
            problems.append(f"text {t.get_text()!r} sticks out of the figure by {spill * pt:.1f} pt")

    for (a, qa), (b, qb) in combinations(quads, 2):
        d = _overlap_depth(qa, qb) * pt
        if d > tol:
            problems.append(f"text {a.get_text()!r} overlaps text {b.get_text()!r} by {d:.1f} pt")

    marks = _markers(fig)
    if marks:
        cell = 2 * max(m[5] for m in marks) or 1.0
        grid = defaultdict(list)
        for idx, (_, _, i, x, y, _) in enumerate(marks):
            grid[(i, math.floor(x / cell), math.floor(y / cell))].append(idx)
        clashes = {}
        for idx, (art, name, i, x, y, r) in enumerate(marks):
            gx, gy = math.floor(x / cell), math.floor(y / cell)
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    for jdx in grid.get((i, gx + dx, gy + dy), ()):
                        if jdx <= idx:
                            continue
                        art2, name2, _, x2, y2, r2 = marks[jdx]
                        if art2 is art and not same_artist:
                            continue
                        depth = (r + r2 - math.hypot(x - x2, y - y2)) * pt
                        if depth > tol:
                            key = (i, name, name2) if name <= name2 else (i, name2, name)
                            n, where = clashes.get(key, (0, (x, y)))
                            clashes[key] = (n + 1, where)
        for (i, n1, n2), (n, (x, y)) in sorted(clashes.items()):
            ax = fig.axes[i]
            dx, dy = ax.transData.inverted().transform((x, y))
            dx, dy = _tidy(dx, ax.get_xlim()), _tidy(dy, ax.get_ylim())
            who = f"within {n1}" if n1 == n2 else f"between {n1} and {n2}"
            problems.append(f"{n} marker overlap(s) {who} in axes {i}, "
                            f"first near data ({dx:.3g}, {dy:.3g})")
    return problems
