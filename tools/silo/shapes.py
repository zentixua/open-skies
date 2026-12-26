"""Curved thin things (beams, stretch fabric) at half-block resolution: which vanilla block shows which halves."""
from __future__ import annotations

import math


def beam_cells(points, thick: float):
    """{(a, h): quadrant set} for a curve given as points (a, h) in blocks in a vertical plane, `thick` wide. A
    quadrant is (0|1 along a, 0|1 up)."""
    out: dict = {}
    amin = min(p[0] for p in points) - thick; amax = max(p[0] for p in points) + thick
    hmin = min(p[1] for p in points) - thick; hmax = max(p[1] for p in points) + thick
    for i in range(math.floor(amin * 2), math.ceil(amax * 2) + 1):
        for j in range(math.floor(hmin * 2), math.ceil(hmax * 2) + 1):
            c = (i / 2 + 0.25, j / 2 + 0.25)
            if min(math.dist(c, p) for p in points) <= thick / 2:
                out.setdefault((i // 2, j // 2), set()).add((i % 2, j % 2))
    return out


def beam_block(quads: set, full: str, stairs: str, slab: str, plus: str, minus: str) -> str:
    """The block showing these quadrants of a cell. plus/minus: the facings toward +a and -a."""
    lb, rb, lt, rt = (q in quads for q in ((0, 0), (1, 0), (0, 1), (1, 1)))
    n = len(quads)
    if n == 4 or (n == 2 and (lb == lt or lb == rt)):
        return full
    if n == 3:
        half = "bottom" if lb and rb else "top"
        solid_right = rb and rt
        return f"{stairs}[facing={plus if solid_right else minus},half={half},shape=straight,waterlogged=false]"
    return f"{slab}[type={'bottom' if lb or rb else 'top'},waterlogged=false]"


def quarter_arc(foot: float, top: float, over: float = 0.6, straight: float = 0.0, n: int = 80):
    """A half-arch: from its foot at a = foot straight up for `straight`, then a quarter ellipse over a = 0 at height
    top, running on past the middle by `over`."""
    b = top - straight
    pts = [(foot, straight * i / 10) for i in range(11)]
    end = math.pi / 2 + math.asin(min(1, over / abs(foot)))
    pts += [(foot * math.cos(t), straight + b * math.sin(t)) for t in (end * i / n for i in range(n + 1))]
    return pts


def sheet(height, cols):
    """{(x, layer, z): "bottom" | "top" | "double"} for a fabric surface height(x, z) (None outside) over the columns:
    half-block steps, thickened down to the lowest neighbour so that a steep part has no gaps."""
    q = {}
    for x, z in cols:
        h = height(x + 0.5, z + 0.5)
        if h is not None:
            q[(x, z)] = round(h * 2)
    out: dict = {}
    for (x, z), t in q.items():
        nb = [q[c] for c in ((x + 1, z), (x - 1, z), (x, z + 1), (x, z - 1)) if c in q]
        lo = max(min([t] + [v + 1 for v in nb]), t - 4)
        halves = {}
        for j in range(lo, t + 1):
            halves.setdefault((j - 1) // 2, set()).add((j - 1) % 2)
        for layer, s in halves.items():
            out[(x, layer, z)] = "double" if len(s) == 2 else ("top" if 1 in s else "bottom")
    return out
