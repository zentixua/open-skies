"""The opening-day set at Silo 1 (S3E09, 2052): stage, stretch tents, seats, sofas, flower beds, carts, plaque.

Sources: the episode's stills with time codes (project files, media/silo-ref/4k/kadry): the stage 0:51:57, 0:51:37,
0:54:05, 0:54:21; the view from it 0:52:02, 0:54:46, 0:54:59; tents and sofas 0:53:00, 0:53:55; and the 2052 aerial.

Placement. The aerial puts the audience ~21 m toward the gate from the ring's centre, the stage beyond it. In the
view from the stage the path to the berm's cut leaves the seats at an angle, to the right, not on the stage's axis: so
the set stands square to the block grid (its nearest axis to the show's north is east; the stage's back is east, the
audience looks east) while the path keeps the show's bearing (layout rotation), 38 degrees to the right as seen from
the stage. Built square, every rib, seat and panel is whole; the first version was drawn in the show's frame and
resampled at 128 degrees, which broke the emblem and the ribs into crumbs.

Local axes: f metres in front of the stage's edge (toward the audience, world -x), s metres to the right as seen from
the stage (world -z), h blocks over the lawn (1 = first block above it).

Sizes from the stills (people as the ruler): opening 13 m between the rib columns, deck 0.9 m, truss 5-6 m over the
deck, middle panel 5 x 2.6 m, emblem 2.6 m, seats in rows on a tan gravel patch with a planted edge, the big cream
tent ~14 m across and 6 m high behind them with a bar inside, white sofas along the gravel, a second tent to the left.
Ours: rib heights at half-block steps, the panel 7 x 5 (one block per slat group), flower species.
"""
from __future__ import annotations

import math
import random

from shapes import beam_block, beam_cells, sheet
from volume import Volume

FLOOR_R = 55
RING_PATH_R = 110
FRONT_X, AXIS_Z = 31, 11          # the stage's front edge and axis, world offsets from the ring's centre
AUDIENCE = (18.4, 10.6)           # the seats' middle: the aerial's (-3, -21) in the show's frame, turned 128 degrees
DECK_D, HALF_W = 9, 10            # deck depth and half width
ROT_DEG = 128.0

AIR = "minecraft:air"
DECK, DECK_SLAB = "minecraft:mangrove_planks", "minecraft:mangrove_slab[type=bottom,waterlogged=false]"
RIBS = ("minecraft:dark_oak_planks", "minecraft:dark_oak_stairs", "minecraft:dark_oak_slab")
SLAT = "minecraft:stripped_spruce_log[axis=y]"
SLAT_PALE = "minecraft:stripped_oak_log[axis=y]"
CLOTH = ("minecraft:brown_wool", "minecraft:terracotta")
CLOTH_LIT = ("minecraft:orange_terracotta", "minecraft:orange_wool")
FABRIC = "minecraft:smooth_quartz_slab"
POLE = "minecraft:spruce_fence"
BARS = "minecraft:iron_bars"
LAMP = "minecraft:lantern[hanging=true,waterlogged=false]"
SOFA = "minecraft:smooth_quartz_stairs"
CUSHION = "minecraft:cherry_stairs"
LEAF = "minecraft:azalea_leaves[distance=1,persistent=true,waterlogged=false]"
LEAF_PINK = "minecraft:flowering_azalea_leaves[distance=1,persistent=true,waterlogged=false]"
EMBLEM_BASE, BANNER_BASE = 5000, 5020


def set_rotation(deg: float) -> None:
    global ROT_DEG
    ROT_DEG = deg


def to_world(dx: float, dz: float) -> tuple[float, float]:
    c, s = math.cos(math.radians(ROT_DEG)), math.sin(math.radians(ROT_DEG))
    return dx * c - dz * s, dx * s + dz * c


def path_dist(x: float, z: float) -> tuple[float, float]:
    """(along, across) of a point (offsets from the ring's centre) about the path from the seats to the cut."""
    ux, uz = to_world(0, 1)
    dx, dz = x - AUDIENCE[0], z - AUDIENCE[1]
    return dx * ux + dz * uz, -dx * uz + dz * ux


def gravel(x: int, z: int) -> bool:
    """The tan patch under the seats with rounded far corners, and the path from it."""
    f, s = FRONT_X - x - 0.5, AXIS_Z - z
    if 0 <= f <= 19 and abs(s) <= 10.5:
        if f > 14 and abs(s) > 5.5:
            return math.hypot(f - 14, abs(s) - 5.5) <= 5
        return True
    t, w = path_dist(x + 0.5, z + 0.5)
    return t >= 0 and abs(w) <= 1.6


def flower(rnd: random.Random):
    """One planted column: the show's magenta spires over green, some white and pale pink low down."""
    r = rnd.random()
    if r < 0.22:
        return ["minecraft:lilac[half=lower]", "minecraft:lilac[half=upper]"]
    if r < 0.36:
        return ["minecraft:peony[half=lower]", "minecraft:peony[half=upper]"]
    return [("minecraft:allium", "minecraft:pink_tulip", "minecraft:allium", "minecraft:fern",
             "minecraft:flowering_azalea", "minecraft:white_tulip", "minecraft:oxeye_daisy")[int((r - .36) / .64 * 7)]]


class Event:
    def __init__(self, ring_x: int, ring_z: int, floor_y: int):
        self.rx, self.rz, self.fy = ring_x, ring_z, floor_y
        self.R = 54
        self.v = Volume((ring_x - self.R, floor_y, ring_z - self.R), (2 * self.R + 1, 18, 2 * self.R + 1))
        self.rnd = random.Random(2052)

    def put(self, f: int, h: int, s: int, state: str) -> None:
        self.v.set(FRONT_X - f + self.R, h, AXIS_Z - s + self.R, state)

    def at(self, f: int, h: int, s: int):
        return self.v.get(FRONT_X - f + self.R, h, AXIS_Z - s + self.R)

    def box(self, f0, f1, h0, h1, s0, s1, state) -> None:
        for f in range(f0, f1 + 1):
            for s in range(s0, s1 + 1):
                for h in range(h0, h1 + 1):
                    self.put(f, h, s, state)

    def build(self) -> Volume:
        self.stage()
        self.seats()
        self.lounge()
        self.big_tent(28.5, -5.5)
        self.side_tent(13.5, -22.5)
        self.side_tent(9.5, 23.5)
        self.beds()
        self.cart(24, 16)
        self.plaque()
        self.backstage()
        import connect
        connect.connect(self.v)                               # rails and posts join up; the ribs stand free
        self.ribs()
        return self.v

    # the stage: f < 0 -------------------------------------------------------------------------------------------
    def stage(self) -> None:
        W, D = HALF_W, DECK_D
        self.box(-D, -1, 1, 1, -W, W, DECK)
        # steps along the front, slatted cheeks at their ends, the big planter in the middle (0:54:21)
        self.box(0, 0, 1, 1, -W + 1, W - 1, DECK_SLAB)
        for s in (-W, W, -4, 4):
            self.put(0, 1, s, SLAT_PALE)
        self.planter(0, 1, -3, 3, low=True)
        self.planter(0, 1, -W - 4, -W - 1)
        self.planter(0, 1, W + 1, W + 4)
        # the cloth: the back and the two sides, in folds; the middle is lit from below (0:51:57)
        for s in range(-W, W + 1):
            top = 9 if abs(s) < W - 1 else 8
            for h in range(2, top + 1):
                lit = abs(s) <= 3
                self.put(-D, h, s, (CLOTH_LIT if lit else CLOTH)[s % 2])
        for f in range(-D + 1, -4):
            for s in (-W, W):
                for h in range(2, 9):
                    self.put(f, h, s, CLOTH[f % 2])
        # slatted panels: the middle one forward, the outer ones set back (0:51:57, 0:54:21)
        self.box(-D + 2, -D + 2, 2, 6, -3, 3, SLAT)
        for a in (-1, 1):
            self.box(-D + 1, -D + 1, 2, 4, min(4 * a, 7 * a), max(4 * a, 7 * a), SLAT)
            for s in (5, 6):                                 # flowers on the deck before them
                self.column(-D + 2, 2, a * (s + 2), flower(self.rnd)) if s == 5 else None
        for s in (-2, 0, 2):                                 # the light behind the middle panel, under the cloth
            self.put(-D + 1, 2, s, "minecraft:shroomlight")
        for f in (-3, -6):
            for s in (-5, 0, 5):
                self.put(f, 7, s, "minecraft:light[level=13,waterlogged=false]")
        # lectern, keyboard, monitors
        self.put(-4, 2, 5, "minecraft:lectern[facing=west,has_book=false,powered=false]")
        for s in (-6, -5):
            self.put(-4, 2, s, "minecraft:polished_blackstone_slab[type=top,waterlogged=false]")
        self.put(-5, 2, -6, "minecraft:dark_oak_stairs[facing=east,half=bottom,shape=straight,waterlogged=false]")
        for s in (-3, 3):
            self.put(-1, 2, s, "minecraft:polished_blackstone_slab[type=bottom,waterlogged=false]")
        self.roof()
        self.towers()

    def ribs(self) -> None:
        """Bent dark timber on both sides: each side three thin ribs that part like a tree's branches, the inner ones
        bending in lower and shorter, the outer ones going up and over; two rows deep (0:51:57). A straight part is a
        fence post, standing free of its neighbours, a bent part slabs and stairs."""
        for f, cut in ((-1, 0), (-3, 1)):
            for a in (-1, 1):
                for foot, top, reach in ((6.5, 5.4, 3.0), (8.5, 7.2, 4.4), (9.5, 9.0, 5.0))[cut:]:
                    b = reach * 0.75
                    y0 = top - b
                    for h in range(2, math.ceil(y0) + 1):
                        self.put(f, h, round(a * foot - 0.5 * a), "minecraft:dark_oak_fence[north=false,east=false,south=false,west=false,waterlogged=false]")
                    pts = [(foot - 0.05 - reach * (1 - math.cos(t)), y0 + b * math.sin(t))
                           for t in (math.pi / 2 * k / 60 for k in range(8, 61))]
                    for (c, h), q in beam_cells([(a * (p[0] - .5) + 0.5, p[1] + 1) for p in pts], 0.5).items():
                        if h >= 2:
                            self.put(f, h, c, beam_block(q, *RIBS, "north", "south"))

    def roof(self) -> None:
        """Stretch fabric over the stage on a ridge, its front lip rising outward (0:51:37)."""
        W, D = HALF_W + 1, DECK_D

        def height(a, b):                                    # a = f, b = s
            if not (-D - 0.6 <= a <= 2.2 and abs(b - .5) <= W + .3):
                return None
            return 9.6 + 2.4 * (1 - (abs(b - .5) / W) ** 1.4) + 0.12 * (a + D) * (1 - abs(b - .5) / W)
        cols = [(f, s) for f in range(-D - 1, 3) for s in range(-W - 1, W + 2)]
        for (f, h, s), t in sheet(height, cols).items():
            self.put(f, h, s, f"{FABRIC}[type={t},waterlogged=false]")
        for s in range(-W + 1, W):                           # the lighting truss and its lamps
            self.put(-2, 9, s, BARS) if self.at(-2, 9, s) is None else None
            if s % 2 == 0 and abs(s) <= 6 and self.at(-2, 8, s) is None:
                self.put(-2, 8, s, LAMP)

    def towers(self) -> None:
        """Truss towers beside the opening; white banners with the emblem outside them (0:51:57)."""
        W = HALF_W
        for a in (-1, 1):
            for f in (0, -DECK_D):
                for h in range(1, 11):
                    self.put(f, h, a * (W + 1), BARS) if f else self.put(f, h, a * (W + 1), BARS)
            s0, s1 = sorted((a * (W + 3), a * (W + 6)))
            self.box(-1, -1, 1, 8, s0, s1, "minecraft:white_wool")
            for s in (s0 - 1, s1 + 1):
                for h in range(1, 10):
                    if self.at(-1, h, s) is None:
                        self.put(-1, h, s, BARS)

    def planter(self, f0, f1, s0, s1, low: bool = False) -> None:
        """A slatted timber box of flowers."""
        for f in range(f0, f1 + 1):
            for s in range(s0, s1 + 1):
                if f == f1:
                    self.put(f, 1, s, SLAT_PALE)
                    self.put(f, 2, s, self.rnd.choice(("minecraft:moss_carpet", "minecraft:allium", "minecraft:pink_tulip") if low else
                                                      ("minecraft:flowering_azalea", "minecraft:azalea", "minecraft:moss_carpet")))
                    if low:                                   # what grows on the box needs soil under it
                        self.put(f, 1, s, "minecraft:moss_block")
                else:
                    self.put(f, 1, s, "minecraft:moss_block")
                    self.column(f, 2, s, flower(self.rnd) if not low else [self.rnd.choice(("minecraft:allium", "minecraft:pink_tulip", "minecraft:allium", "minecraft:fern"))])

    def column(self, f, h, s, states) -> None:
        for i, st in enumerate(states):
            self.put(f, h + i, s, st)

    # in front of it ---------------------------------------------------------------------------------------------
    def seats(self) -> None:
        """Beige folding chairs in rows on the gravel (0:54:46): a low seat and a thin back; an aisle in the middle
        and every second place free, so a row reads as chairs."""
        for f in (4, 6, 8, 10, 12, 14):
            for s in range(-8, 9):
                if s % 2 == 0:
                    continue
                self.put(f, 1, s, "minecraft:birch_slab[type=bottom,waterlogged=false]")
                self.put(f + 1, 1, s, "minecraft:birch_sign[rotation=4,waterlogged=false]")
        for s, n in ((-10, 1), (-11, 2), (-11, 1)):           # folded ones in stacks beside the rows
            self.put(5 - (s == -10), n, s, "minecraft:birch_slab[type=double,waterlogged=false]" if n == 1
                     else "minecraft:birch_slab[type=bottom,waterlogged=false]")

    def sofa(self, f: int, s0: int, s1: int, back: str = "west", cushion: int | None = None) -> None:
        """A white sofa along s (its back toward `back`), a pink cushion on one seat."""
        for s in range(s0, s1 + 1):
            st = CUSHION if s == cushion else SOFA
            self.put(f, 1, s, f"{st}[facing={back},half=bottom,shape=straight,waterlogged=false]")

    def table(self, f: int, s: int, lamp: bool = False) -> None:
        """A high round table on one leg, some with a small lamp (0:51:37)."""
        self.put(f, 1, s, "minecraft:dark_oak_fence")
        self.put(f, 2, s, "minecraft:lantern[hanging=false,waterlogged=false]" if lamp else "minecraft:spruce_pressure_plate[powered=false]")

    def lounge(self) -> None:
        self.sofa(18, -8, -5, "west", -6)
        self.sofa(18, -3, 0, "west", -1)
        self.sofa(20, 5, 7, "west", 6)
        self.sofa(8, -14, -11, "west", -12)                    # on the lawn to the left (0:54:46)
        self.sofa(4, -16, -13, "west")
        for f, s in ((6, -13), (6, -14)):
            self.put(f, 1, s, "minecraft:birch_trapdoor[facing=west,half=top,open=false,powered=false,waterlogged=false]")
        self.sofa(8, 13, 16, "west", 14)
        self.sofa(12, 13, 15, "west")
        for f, s, l in ((20, -1, False), (20, -4, True), (21, -9, False), (6, 14, True), (10, 15, False)):
            self.table(f, s, l)

    def big_tent(self, cf: float, cs: float) -> None:
        """The cream stretch tent (0:54:46, 0:54:59): one high peak, six drawn-down tips and high open bays between
        them on timber poles; a bar, sofas and a curtain inside."""
        R0, PEAK = 8.6, 7.2

        def shape(a, b):
            d = math.hypot(a - cf, b - cs)
            t = math.atan2(b - cs, a - cf)
            c = math.cos(6 * t)                               # a bay toward the stage, tips between the bays
            r = R0 * (1 - 0.10 * c)
            edge = 3.3 + 1.0 * c
            return d / r, edge

        def height(a, b):
            q, edge = shape(a, b)
            return None if q > 1 else edge + (PEAK - edge) * (1 - q) ** 1.7
        cols = [(f, s) for f in range(int(cf) - 11, int(cf) + 12) for s in range(int(cs) - 11, int(cs) + 12)]
        cells = sheet(height, cols)
        for f, s in cols:                                    # a timber floor under it
            q, _ = shape(f + .5, s + .5)
            if q < 0.86 and f > cf - 4:
                self.put(f, 0, s, "minecraft:spruce_planks")
        # inside: a curtain at the back, the bar before it, bottles behind
        b = int(cf) + 5
        for s in range(int(cs) - 4, int(cs) + 5):
            top = 4 if abs(s - cs) < 3 else 3
            for h in range(1, min(top, int(height(b + .5, s + .5) or 1) - 1) + 1):
                self.put(b, h, s, "minecraft:brown_wool" if s % 2 else "minecraft:brown_terracotta")
        for s in range(int(cs) - 3, int(cs) + 4):
            self.put(b - 3, 1, s, "minecraft:dark_oak_planks")
            self.put(b - 1, 1, s, "minecraft:barrel[facing=up,open=false]")
            self.put(b - 1, 2, s, "minecraft:potted_azalea_bush" if s % 3 == 0 else "minecraft:brown_candle[candles=4,lit=false,waterlogged=false]")
        self.put(b - 3, 2, int(cs) + 3, "minecraft:lantern[hanging=false,waterlogged=false]")
        self.put(b - 3, 2, int(cs) - 3, "minecraft:lantern[hanging=false,waterlogged=false]")
        self.sofa(int(cf) - 3, int(cs) - 5, int(cs) - 3, "south", None)
        self.sofa(int(cf) - 2, int(cs) + 3, int(cs) + 5, "west", int(cs) + 4)
        for (f, h, s), t in cells.items():
            if self.at(f, h, s) is None:
                self.put(f, h, s, f"{FABRIC}[type={t},waterlogged=false]")
        self.poles(height, [(cf, cs)] + [(cf + R0 * .86 * math.cos(math.radians(60 * k + d)),
                                          cs + R0 * .86 * math.sin(math.radians(60 * k + d)))
                                         for k in range(6) for d in (-13, 13)])
        for k in range(6):                                   # the tips tied down
            t = math.radians(30 + 60 * k)
            f, s = int(cf + R0 * 1.12 * math.cos(t)), int(cs + R0 * 1.12 * math.sin(t))
            if self.at(f, 1, s) is None:
                self.put(f, 1, s, POLE)

    def poles(self, height, feet) -> None:
        for a, b in feet:
            f, s = math.floor(a), math.floor(b)
            h = height(f + .5, s + .5)
            if h is None:
                continue
            for y in range(1, int(h) + 1):
                cur = self.at(f, y, s)
                if cur is not None and "quartz" in cur:
                    break
                if cur is None:
                    self.put(f, y, s, POLE)

    def side_tent(self, cf: float, cs: float) -> None:
        """A smaller sail of the same fabric at the side (left edge of 0:54:46, 0:53:00): a ridge between two poles,
        four tips."""
        def height(a, b):
            u, w = abs(a - cf) / 5.5, abs(b - cs) / 4.5
            if u > 1 or w > 1 or u * u + w * w > 1.45 or (u > .55 and w < .2 * u and u > .97):
                return None
            return 4.8 - 2.2 * w ** 1.3 * (0.55 + 0.45 * u) - 0.8 * u * u
        cols = [(f, s) for f in range(int(cf) - 7, int(cf) + 8) for s in range(int(cs) - 6, int(cs) + 7)]
        for (f, h, s), t in sheet(height, cols).items():
            self.put(f, h, s, f"{FABRIC}[type={t},waterlogged=false]")
        self.poles(height, [(cf - 4, cs), (cf + 4, cs), (cf - 3.6, cs - 3.8), (cf - 3.6, cs + 3.8), (cf + 3.6, cs - 3.8), (cf + 3.6, cs + 3.8)])
        a = 1 if cs > 0 else -1
        self.sofa(int(cf) + 1, int(cs) - 2, int(cs), "west", int(cs) - 1)
        self.table(int(cf) - 2, int(cs) + a)

    def beds(self) -> None:
        """Flowers along both sides of the path where it leaves the seats (0:52:02), a hedge deep at the bend, then
        boxes every five metres on to the cut; low pillar lights at the edge of the gravel."""
        R = self.R
        for i in range(2 * R + 1):
            for k in range(2 * R + 1):
                x, z = i - R, k - R
                if math.hypot(x, z) > FLOOR_R - 2 or gravel(x, z):
                    continue
                t, w = path_dist(x + .5, z + .5)
                if 7.5 <= t <= 21 and 1.6 < abs(w) <= 3.6 and self.v.get(i, 1, k) is None:
                    self.v.set(i, 0, k, "minecraft:moss_block")
                    for j, st in enumerate(flower(self.rnd)):
                        self.v.set(i, 1 + j, k, st)
        for t in range(26, 71, 6):
            for a in (-1, 1):
                ux, uz = to_world(0, 1)
                x = math.floor(AUDIENCE[0] + t * ux - a * 2.9 * uz); z = math.floor(AUDIENCE[1] + t * uz + a * 2.9 * ux)
                if math.hypot(x, z) <= FLOOR_R - 2:
                    pot(self.v, x + R, 1, z + R, self.rnd)
        for f, s in ((3, -12), (12, -12), (3, 12), (14, 12), (20, -11)):
            if self.at(f, 1, s) is None:
                self.put(f, 1, s, "minecraft:andesite_wall")
        for f, s in ((22, 5), (3, -20)):                      # the small signs on posts (0:53:00)
            for h in (1, 2):
                self.put(f, h, s, POLE)
            self.put(f, 3, s, "minecraft:spruce_trapdoor[facing=east,half=bottom,open=true,powered=false,waterlogged=false]")

    def cart(self, f: int, s: int) -> None:
        """A dark golf cart by the path (0:54:46), its nose to the seats: 2 wide, 3 long, a roof on thin posts."""
        for ds in (0, 1):
            self.put(f, 1, s + ds, "minecraft:polished_blackstone_stairs[facing=west,half=bottom,shape=straight,waterlogged=false]")
            self.put(f + 1, 1, s + ds, "minecraft:dark_oak_stairs[facing=west,half=bottom,shape=straight,waterlogged=false]")
            self.put(f + 2, 1, s + ds, "minecraft:black_concrete")
            for df in (0, 2):
                self.put(f + df, 2, s + ds, BARS)
            for df in (0, 1, 2):
                self.put(f + df, 3, s + ds, "minecraft:polished_blackstone_slab[type=bottom,waterlogged=false]")

    def plaque(self) -> None:
        """The founders' plaque beside the path: a slanted metal plate on a waist-high stand."""
        f, s = 26, 20
        for ds in (-1, 0, 1):
            self.put(f, 1, s + ds, "minecraft:polished_deepslate_wall")
            self.put(f, 2, s + ds, "minecraft:waxed_cut_copper_stairs[facing=west,half=bottom,shape=straight,waterlogged=false]")

    def backstage(self) -> None:
        """Flight cases and grey crates behind the cloth."""
        D = DECK_D
        for f, s, n in ((-D - 3, -3, 2), (-D - 3, -2, 1), (-D - 3, 3, 2), (-D - 4, 3, 1), (-D - 3, 6, 1)):
            for h in range(1, n + 1):
                self.put(f, h, s, "minecraft:light_gray_concrete" if (s + h) % 2 else "minecraft:polished_blackstone")

    def pictures(self, pics) -> None:
        """The emblem on the middle panel and on both banners."""
        from pictures import PALE, emblem
        x = self.rx + FRONT_X + DECK_D - 2 - 1
        pics.picture(x, self.fy + 3, self.rz + AXIS_Z - 1, "west", emblem(384), EMBLEM_BASE)
        for a in (-1, 1):
            s0 = min(a * (HALF_W + 4), a * (HALF_W + 5))
            pics.picture(self.rx + FRONT_X, self.fy + 5, self.rz + AXIS_Z - s0 - 1, "west", emblem(256, 0.03, PALE - 1), BANNER_BASE)


def pot(v: Volume, i: int, y: int, k: int, rnd: random.Random) -> None:
    """A pinkish-beige box of flowers, one block (0:52:02)."""
    v.set(i, y, k, "minecraft:white_terracotta")
    v.set(i, y + 1, k, rnd.choice(("minecraft:flowering_azalea", "minecraft:allium", "minecraft:pink_tulip", "minecraft:flowering_azalea")))


def build(ring_x: int, ring_z: int, floor_y: int) -> Volume:
    return Event(ring_x, ring_z, floor_y).build()


def ground_paths(ring_x: int, ring_z: int) -> tuple[set, set]:
    """(path, apron) columns in world x, z: the gravel under the seats and the straight path from it over the berm's
    cut to the pale apron on the ring path (~50 m along it, 16 m deep: the depth is ours)."""
    path, apron = set(), set()
    ux, uz = to_world(0, 1)
    for x in range(-125, 126):
        for z in range(-125, 126):
            if gravel(x, z):
                r = math.hypot(x, z)
                if r <= RING_PATH_R + 2:
                    path.add((x + ring_x, z + ring_z))
            along, across = x * ux + z * uz, -x * uz + z * ux
            r = math.hypot(x, z)
            if along > 0 and abs(across) <= 25 and RING_PATH_R - 8 <= r <= RING_PATH_R + 8:
                apron.add((x + ring_x, z + ring_z))
    return path - apron, apron
