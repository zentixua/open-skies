"""What stands in a ring's berm cut and on its crest on opening day (S3E09 0:46:36, 0:45:35, 0:51:19, 0:52:02, 0:58:04):
golden half-arches over the path, the number post, flower boxes and low pillar lights where the path meets the ring
path, trees and bushes along the crest.

Arches. Each is half of an arch: one foot on the grass 2.7 m from the path's middle, a golden beam rising straight and
bending over the path to just past its middle, 3.5-4 m high, on a slanting grey steel strut; the next stands on the
other side, ~5 m on, so that from the junction they close into a ring. Beams are bamboo mosaic (its yellow-brown is
the brushed gold's, and it has slabs and stairs for the bend; gold blocks have neither).

Number post: brown slats 1 m wide and 1.9 m high, on the right as one walks in; the grey plate with the ring and the
silo's number is a map picture (pictures.py).

A cut's direction is a bearing (atan2(dz, dx), world). The things stand on block planes across its nearest axis; for
Silo 1's slanting path every arch is centred on the path where its plane meets it, its feet as much wider apart.
"""
from __future__ import annotations

import math
import random

from event import BARS, pot
from shapes import beam_block, beam_cells, quarter_arc

GOLD = ("minecraft:bamboo_mosaic", "minecraft:bamboo_mosaic_stairs", "minecraft:bamboo_mosaic_slab")
SLATS = "minecraft:stripped_spruce_log[axis=y]"
ARCHES = ((98, 1), (93, -1), (88, 1))         # distance from the ring's centre, side (+1: right as one walks in)
FOOT, TOP = 3.25, 4.6
POST_R, BOX_R = 105, 107
PLATE_BASE = 5100


def furnish(put, ground, clear, x: int, z: int, number: int, bearing: float, pics=None) -> dict:
    """put(x, y, z, state) in world blocks; ground(x, z): top block's y; clear(x, z): may something stand here."""
    from pictures import plate
    ux, uz = math.cos(bearing), math.sin(bearing)          # outward
    along_x = abs(ux) >= abs(uz)
    k = 1 / max(abs(ux), abs(uz))
    # the axis across the path: +a is the right hand of someone walking in (toward -u)
    vx, vz = uz, -ux                                       # right of -u
    if along_x:
        sg = 1 if vz > 0 else -1
        plus, minus = ("south", "north") if sg > 0 else ("north", "south")
    else:
        sg = 1 if vx > 0 else -1
        plus, minus = ("east", "west") if sg > 0 else ("west", "east")

    def cell(r, a):
        """World column of the plane that crosses the path r from the centre, a blocks to the right of the path."""
        px, pz = x + .5 + r * ux, z + .5 + r * uz
        if along_x:
            i = math.floor(px)
            c = z + .5 + (i + .5 - x - .5) / ux * uz
            return i, math.floor(c) + sg * a
        i = math.floor(pz)
        c = x + .5 + (i + .5 - z - .5) / uz * ux
        return math.floor(c) + sg * a, i
    out = {"arches": 0}
    for r, side in ARCHES:
        foot = FOOT * k
        pts = quarter_arc(foot, TOP, over=0.7, straight=0.8)
        cells = beam_cells([(side * p[0] + .5, p[1]) for p in pts], 0.72)
        base = min(ground(*cell(r, side * q)) for q in (round(foot - .25), round(foot - .25) - 1))
        for (a, h), q in sorted(cells.items()):
            if h < 0:
                continue
            cx, cz = cell(r, a)
            put(cx, base + 1 + h, cz, beam_block(q, *GOLD, plus, minus))
        a = side * (round(foot - .25) - 1)
        h = 0
        while (a, h) not in cells and h < 5:                 # the strut, up to the beam
            put(*_c(cell(r, a), base + 1 + h), "minecraft:iron_bars[north=false,east=false,south=false,west=false,waterlogged=false]")
            h += 1
        out["arches"] += 1
    # the number post, facing out
    px, pz = cell(POST_R, round(3.6 * k))
    g = ground(px, pz)
    for h in (1, 2):
        put(px, g + h, pz, SLATS)
    if pics is not None:
        face = (("east" if ux > 0 else "west") if along_x else ("south" if uz > 0 else "north"))
        fx, fz = {"east": (1, 0), "west": (-1, 0), "south": (0, 1), "north": (0, -1)}[face]
        pics.add_map(PLATE_BASE + number, plate(number))
        pics.frame(px + fx, g + 2, pz + fz, face, PLATE_BASE + number)
    rnd = random.Random(number * 7919)
    for side in (-1, 1):
        a = side * round(2.4 * k)
        cx, cz = cell(BOX_R - 1, a)
        if clear(cx, cz):
            put(cx, ground(cx, cz) + 1, cz, "minecraft:andesite_wall[up=true,north=none,east=none,south=none,west=none,waterlogged=false]")
        for i in range(3):                                   # a flower box 3 long beside the ring path
            cx, cz = cell(BOX_R, side * (round(3.6 * k) + 1 + i))
            if clear(cx, cz):
                g = ground(cx, cz)
                put(cx, g + 1, cz, "minecraft:white_terracotta")
                put(cx, g + 2, cz, LEAFY[int(rnd.random() * len(LEAFY))])
    return out


LEAFY = ("minecraft:flowering_azalea", "minecraft:azalea", "minecraft:flowering_azalea",
         "minecraft:flowering_azalea_leaves[distance=1,persistent=true,waterlogged=false]")


def _c(c, y):
    return c[0], y, c[1]


# the crest -----------------------------------------------------------------------------------------------------------

def young_tree(seed: int) -> dict:
    """An airy young tree of several thin stems (0:58:04, left; 0:45:00): 6-9 m tall, a narrow open crown."""
    rnd = random.Random(seed)
    leaf = "minecraft:birch_leaves[distance=1,persistent=true,waterlogged=false]" if rnd.random() < .5 else \
        "minecraft:oak_leaves[distance=1,persistent=true,waterlogged=false]"
    h = rnd.randint(6, 8)
    out = {}
    for dy in range(3, h + 2):
        q = (dy - 3) / (h - 2)
        r = 2.3 * math.sin(math.pi * min(1, 0.2 + 0.8 * q)) + 0.3
        for dx in range(-3, 4):
            for dz in range(-3, 4):
                if math.hypot(dx, dz) <= r - rnd.random() * 0.9 and rnd.random() < 0.86:
                    out[(dx, dy, dz)] = leaf
    for dy in range(h - 1):
        out[(0, dy, 0)] = "minecraft:oak_log[axis=y]"
    sx, sz = rnd.choice(((1, 0), (-1, 0), (0, 1), (0, -1)))
    post = "minecraft:oak_fence[north=false,east=false,south=false,west=false,waterlogged=false]"
    for dy in range(4):
        out[(sx, dy, sz)] = post
    return out


def bush(seed: int) -> dict:
    """A low round bush, 3-4 m across."""
    rnd = random.Random(seed)
    leaf = rnd.choice(("azalea", "oak", "azalea"))
    leaf = f"minecraft:{leaf}_leaves[distance=1,persistent=true,waterlogged=false]"
    out = {}
    rx, rz = rnd.uniform(1.4, 2.4), rnd.uniform(1.3, 1.9)
    for dx in range(-3, 4):
        for dz in range(-3, 4):
            for dy in range(2):
                if (dx / rx) ** 2 + (dz / rz) ** 2 + (dy / 1.7) ** 2 <= 1 + rnd.random() * 0.15:
                    out[(dx, dy, dz)] = leaf
    return out


def crest(number: int, cut: float, slot: float, keep=(), crest_r: float = 77) -> list:
    """[(dx, dz, blocks)] along the crest: 5-6 young trees and 6-8 bushes at uneven steps, clear of the cut and of
    `keep` (dx, dz, radius). Toward the slot's head, where people look out of the silo, a tree to the left and
    bushes at both sides (0:58:04)."""
    rnd = random.Random(number * 104729 + 5)
    out = []

    def add(b, r, blocks, room):
        if abs((b - cut + math.pi) % (2 * math.pi) - math.pi) < math.radians(13):
            return
        dx, dz = round(r * math.cos(b)), round(r * math.sin(b))
        if any(math.hypot(dx - a, dz - c) < room + q for a, c, q in keep) or \\
                any(math.hypot(dx - a, dz - c) < room + 3 for a, c, _ in out):
            return
        out.append((dx, dz, blocks))
    left = -1                                                # someone looking out along the slot: left is minus
    add(slot + left * math.radians(24), crest_r, young_tree(number * 31), 4)
    add(slot + left * math.radians(31), crest_r - 1, bush(number * 37), 2)
    add(slot - left * math.radians(17), crest_r - 1, bush(number * 41), 2)
    n = rnd.randint(4, 5)
    for i in range(n):
        add(rnd.random() * 0.6 + 2 * math.pi * i / n, crest_r + rnd.uniform(-3, 5), young_tree(number * 100 + i), 4)
    for i in range(rnd.randint(6, 8)):
        add(rnd.random() * 2 * math.pi, crest_r + rnd.uniform(-5, 8), bush(number * 200 + i), 2)
    return out
