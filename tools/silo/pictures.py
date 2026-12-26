"""Pictures finer than a block: the Project's emblem and the number plates, as filled maps in item frames.

A map holds 128 x 128 pixels on one block face, so the emblem on the stage (S3E09 0:54:05: 2.6 m across, lines 5 cm)
and the plate at a berm cut (0:46:36: a grey metal plate of 0.8 m on a slatted post) come out at the show's own size,
which gold blocks cannot do. The frames are invisible, so transparent pixels show the wall behind, and they are plain
hanging entities: a blast that takes the wall takes them too.

Maps are data/map_<id>.dat (ids from MAP_BASE, clear of the world's own), frames go to the entity region files.
"""
from __future__ import annotations

import math
import os
import uuid

import nbtlib
import numpy as np
from nbtlib import Byte, ByteArray, Compound, Double, Float, Int, IntArray, List, Long, Short, String

import regions

MAP_BASE = 5000                      # emblem maps 5000.., plates 5100 + silo number
DATA_VERSION = 3955
SHADE = (180 / 255, 220 / 255, 1.0, 135 / 255)
BRONZE, BRONZE_DARK = 40 * 4 + 2, 40 * 4 + 1           # yellow terracotta: brushed gold
PALE = 2 * 4 + 1                                       # sand: the thin gold on the white banners
STEEL, STEEL_DARK = 6 * 4 + 1, 6 * 4 + 3               # metal grey
SLAT, SLAT_DARK = 34 * 4 + 1, 26 * 4 + 1               # podzol brown, dark brown
RGB = {0: (0, 0, 0), 40: (186, 133, 36), 2: (247, 233, 163), 6: (167, 167, 167), 34: (129, 86, 49), 26: (102, 76, 51)}
FACING = {"down": 0, "up": 1, "north": 2, "south": 3, "west": 4, "east": 5}
STEP = {"north": (0, -1), "south": (0, 1), "west": (-1, 0), "east": (1, 0)}


def rgb(c: np.ndarray) -> np.ndarray:
    """Map colour bytes -> RGBA, for previews."""
    out = np.zeros(c.shape + (4,), np.uint8)
    for v in np.unique(c):
        if v >= 4:
            out[c == v] = tuple(int(q * SHADE[v & 3]) for q in RGB[int(v) >> 2]) + (255,)
    return out


# drawing: signed distances on a grid of pixel centres, x right, y up, in units of the emblem's outer radius ---------

def _seg(X, Y, x0, y0, x1, y1):
    dx, dy = x1 - x0, y1 - y0
    t = np.clip(((X - x0) * dx + (Y - y0) * dy) / (dx * dx + dy * dy + 1e-12), 0, 1)
    return np.hypot(X - x0 - t * dx, Y - y0 - t * dy)


def _rings(X, Y, w):
    """The broken ring: the mid circle on the left from 6 to 12 o'clock, on the right an inner and an outer arc, the
    outer going on under the bottom to 9 o'clock; short bars join them at 12, 6 and 9."""
    r = np.hypot(X, Y)
    a = np.degrees(np.arctan2(X, Y)) % 360                # clockwise from 12 o'clock
    inner, mid, outer = 0.76, 0.88, 1.0 - w
    m = (np.abs(r - mid) < w) & (a >= 180)
    m |= (np.abs(r - inner) < w) & (a <= 180)
    m |= (np.abs(r - outer) < w) & (a <= 270)
    m |= _seg(X, Y, 0, inner - 0.08, 0, outer) < w
    m |= _seg(X, Y, 0, -inner + 0.08, 0, -mid) < w
    m |= _seg(X, Y, -mid, 0, -outer, 0) < w
    return m


def _people(X, Y, w):
    """Twelve people round the ring, feet in, arms up; neighbours' feet meet and make the star."""
    m = np.zeros(X.shape, bool)
    for k in range(12):
        t = math.radians(30 * k)
        c, s = math.cos(t), math.sin(t)
        U, V = X * c - Y * s, X * s + Y * c                 # V outward along the figure
        m |= np.hypot(U, V - 0.615) < 0.045                  # head
        m |= _seg(U, V, 0, 0.50, 0, 0.42) < 0.05             # body
        for sg in (-1, 1):
            m |= _seg(U, V, sg * 0.02, 0.53, sg * 0.115, 0.67) < w * 0.95           # arms
            m |= _seg(U, V, sg * 0.025, 0.42, sg * 0.29 * math.sin(math.radians(15)) * 1.0, 0.29 * math.cos(math.radians(15))) < w * 0.95
    return m


def emblem(px: int, w: float = 0.021, colour: int = BRONZE) -> np.ndarray:
    """px x px map colours (rows from the top), 0 where the wall shows."""
    g = (np.arange(px) + 0.5) / px * 2 - 1
    X, Y = np.meshgrid(g * 1.01, -g * 1.01)
    out = np.zeros((px, px), np.uint8)
    out[_rings(X, Y, w) | _people(X, Y, w)] = colour
    return out


DIGITS = {                                                      # strokes on a 0..1 x 0..1 cell, as thin as the plate's
    "0": [("e", .5, .5, .42, .5)], "1": [("l", .2, .8, .55, 1), ("l", .55, 1, .55, 0)],
    "2": [("a", .5, .71, .38, .29, -100, 100), ("l", .82, .56, .1, 0), ("l", .1, 0, .9, 0)],
    "3": [("a", .45, .76, .36, .24, -90, 180), ("a", .45, .27, .42, .27, 0, 270)],
    "4": [("l", .7, 0, .7, 1), ("l", .7, 1, .05, .28), ("l", .05, .28, .95, .28)],
    "5": [("l", .85, 1, .2, 1), ("l", .2, 1, .15, .55), ("a", .45, .32, .42, .32, -60, 235)],
    "6": [("e", .5, .3, .4, .3), ("l", .12, .38, .62, 1)],
    "7": [("l", .08, 1, .92, 1), ("l", .92, 1, .35, 0)],
    "8": [("e", .5, .76, .32, .24), ("e", .5, .26, .42, .26)],
    "9": [("e", .5, .7, .4, .3), ("l", .88, .62, .38, 0)],
}


def _digit(X, Y, ch, x0, y0, w, h, t):
    m = np.zeros(X.shape, bool)
    for st in DIGITS[ch]:
        if st[0] == "l":
            m |= _seg(X, Y, x0 + st[1] * w, y0 + st[2] * h, x0 + st[3] * w, y0 + st[4] * h) < t
            continue
        a0, a1 = (st[5], st[6]) if st[0] == "a" else (0, 360)
        a = np.radians(np.linspace(a0, a1, 40))              # clockwise from the top
        px, py = x0 + (st[1] + st[3] * np.sin(a)) * w, y0 + (st[2] + st[4] * np.cos(a)) * h
        for i in range(39):
            m |= _seg(X, Y, px[i], py[i], px[i + 1], py[i + 1]) < t
    return m


def plate(number: int, px: int = 128) -> np.ndarray:
    """The upper block of a cut's post: brown slats with the grey plate let in, the broken ring and the number."""
    g = (np.arange(px) + 0.5) / px * 2 - 1
    X, Y = np.meshgrid(g, -g)
    out = np.where((np.arange(px) % 10) < 6, SLAT, SLAT_DARK).astype(np.uint8)[None, :].repeat(px, 0)
    inside = (np.abs(X) < 0.8) & (Y > -0.86) & (Y < 0.74)
    out[inside] = STEEL
    cy, R = -0.06, 0.66
    U, V = X / R, (Y - cy) / R
    out[inside & _rings(U, V, 0.022)] = STEEL_DARK
    txt = str(number)
    w, h, gap = 0.2, 0.42, 0.09
    x = -(len(txt) * w + (len(txt) - 1) * gap) / 2
    for ch in txt:
        out[_digit(X, Y, ch, x, cy - h / 2, w, h, 0.02)] = STEEL_DARK
        x += w + gap
    return out


# writing -------------------------------------------------------------------------------------------------------------

class Pictures:
    """Collects maps and frames, then writes them. A picture n x n blocks big takes n * n maps."""

    def __init__(self):
        self.maps: dict[int, np.ndarray] = {}
        self.frames: list[tuple[int, int, int, str, int]] = []

    def add_map(self, mid: int, colours: np.ndarray) -> None:
        self.maps[mid] = colours

    def frame(self, x: int, y: int, z: int, facing: str, mid: int) -> None:
        """A frame in the air block x, y, z on the wall behind it, looking `facing`."""
        self.frames.append((x, y, z, facing, mid))

    def picture(self, x: int, y: int, z: int, facing: str, colours: np.ndarray, base: int) -> None:
        """colours (n*128 square) with its lower left block (seen from the front) at x, y, z."""
        n = colours.shape[0] // 128
        fx, fz = STEP[facing]
        rx, rz = fz, -fx                                     # to the right of someone looking at the wall
        for j in range(n):
            for i in range(n):
                mid = base + j * n + i
                self.add_map(mid, colours[j * 128:(j + 1) * 128, i * 128:(i + 1) * 128])
                self.frame(x + i * rx, y + n - 1 - j, z + i * rz, facing, mid)

    def write(self, world: str) -> dict:
        os.makedirs(os.path.join(world, "data"), exist_ok=True)
        for mid, c in self.maps.items():
            nbtlib.File({"DataVersion": Int(DATA_VERSION), "data": Compound({
                "dimension": String("minecraft:overworld"), "xCenter": Int(0), "zCenter": Int(0), "scale": Byte(0),
                "trackingPosition": Byte(0), "unlimitedTracking": Byte(0), "locked": Byte(1),
                "banners": List[Compound]([]), "frames": List[Compound]([]),
                "colors": ByteArray(np.asarray(c, np.uint8).reshape(-1).view(np.int8))})},
                gzipped=True).save(os.path.join(world, "data", f"map_{mid}.dat"))
        idp = os.path.join(world, "data", "idcounts.dat")
        top = max(self.maps, default=0)
        if os.path.exists(idp):
            f = nbtlib.load(idp)
            f["data"]["map"] = Int(max(int(f["data"].get("map", -1)), top))
            f.save()
        else:
            nbtlib.File({"DataVersion": Int(DATA_VERSION), "data": Compound({"map": Int(top)})}, gzipped=True).save(idp)
        by: dict = {}
        for fr in self.frames:
            cx, cz = fr[0] >> 4, fr[2] >> 4
            by.setdefault((cx >> 5, cz >> 5), {}).setdefault((cx, cz), []).append(fr)
        os.makedirs(os.path.join(world, "entities"), exist_ok=True)
        for (rx, rz), chunks in by.items():
            path = os.path.join(world, "entities", f"r.{rx}.{rz}.mca")
            reg = regions.read_region(path)
            for (cx, cz), frs in chunks.items():
                i = (cx & 31) + (cz & 31) * 32
                if i in reg:
                    tag = regions.decode_chunk(reg[i][1])
                    root = tag if "Entities" in tag else tag[""]
                else:
                    tag = root = nbtlib.File({"DataVersion": Int(DATA_VERSION), "Position": IntArray([cx, cz]),
                                              "Entities": List[Compound]([])})
                at = {(x, y, z) for x, y, z, *_ in frs}
                ents = [e for e in root["Entities"] if not (str(e.get("id", "")).endswith("item_frame")
                        and (int(e["TileX"]), int(e["TileY"]), int(e["TileZ"])) in at)]
                root["Entities"] = List[Compound](ents + [self._entity(*f) for f in frs])
                reg[i] = (reg[i][0] if i in reg else 1, regions.encode_chunk(tag))
            regions.write_region(path, reg)
        return {"maps": len(self.maps), "frames": len(self.frames)}

    @staticmethod
    def _entity(x, y, z, facing, mid) -> Compound:
        fx, fz = STEP[facing]
        u = uuid.uuid5(uuid.NAMESPACE_OID, f"silo-frame {x} {y} {z}").int
        ints = [(u >> s) & 0xFFFFFFFF for s in (96, 64, 32, 0)]
        ints = [v - (1 << 32) if v >= 1 << 31 else v for v in ints]
        yaw = {"south": 0.0, "west": 90.0, "north": 180.0, "east": 270.0}[facing]
        return Compound({
            "id": String("minecraft:item_frame"), "UUID": IntArray(ints),
            "Pos": List[Double]([Double(x + .5 - fx * .46875), Double(y + .5), Double(z + .5 - fz * .46875)]),
            "Motion": List[Double]([Double(0), Double(0), Double(0)]),
            "Rotation": List[Float]([Float(yaw), Float(0)]),
            "TileX": Int(x), "TileY": Int(y), "TileZ": Int(z), "Facing": Byte(FACING[facing]),
            "Item": Compound({"id": String("minecraft:filled_map"), "count": Int(1),
                              "components": Compound({"minecraft:map_id": Int(mid)})}),
            "ItemRotation": Byte(0), "ItemDropChance": Float(0.0), "Invisible": Byte(1), "Fixed": Byte(0),
            "Air": Short(300), "Fire": Short(-1), "FallDistance": Float(0), "OnGround": Byte(0),
            "Invulnerable": Byte(0), "PortalCooldown": Int(0)})
