"""
The decor of the Cache de Kankreblath, the dungeon of tiny ones in the attic of Kerubim (see Miniature and
tools/structures/cache_de_kankreblath.py), after the maps of Dofus 3 (dofus-tools/cartes/cache_de_kankreblath):

- the small objects lying around the attic, seen by a player shrunk to an eighth of his size: nail heads, bottle caps,
  matchboxes and matches, pencils, dice, letter blocks, buttons, kamas, stamps and a paperclip, playing cards, a
  ruler, a spool of thread, marbles and a ball, puzzle pieces, gems, a gear, a magnifying glass, a toy rocket, the
  pennant of Kankreblath, a ladder of pencils, sprigs of leaves, a chestnut burr, the book of Kerubim, a poster, and
  the mouse hole the tiny ones go through; and what a tiny one hides under, shade from the sun in the room of the boss:
  a pair of cards leaning as a tent, a card on two dice, a book open face down. (The candles and the cobwebs of the
  attic are the ones of vanilla.) Each is a block (CacheDecorBlock) whose model is drawn here, a few pixels big,
  with a texture of TEXELS texels per pixel so that it stays fine when one is that small. Its collision boxes are
  written to the Java enum CacheDecor, the outline to pick it too.
  Some faces have a texture of their own instead (Texture): each face of a letter block its letter, 16x16 (a different
  letter on each face, as on real ones), and the mouse hole the planks of the attic, chestnut, the inside of its hole
  ebony. A block or item texture drawn here is 16x16 at most from now on (the user's rule).
- the cobweb that seals the rooms, a full block (DofusBlockRegistry): its texture is 64 texels wide. The rest of the
  attic is of planks of the woods of Dofus (see tools/structures/cache_de_kankreblath.py).

Every model faces north (the blockstate turns it): the objects are a little off the middle of the block, so that
turned they lie at four different places. Writes models/block, textures/block, blockstates, items, the loot tables,
src/main/java/com/dofuscraft/block/CacheDecor.java and, with --lang <file>, the names to add to the lang files.
With --preview <png>, a sheet of all the objects.

Run from tools/models: python cache_decor.py [--preview out.png] [--lang out.json]. Needs numpy and Pillow.
"""
import argparse
import json
import math
import random
from pathlib import Path

import numpy as np
from PIL import Image

import model_kit as kit
from gobball_family import ASSETS, REPO, mix, noise, rgb

TEXELS = 4  # texels per pixel of the block
BLOCK_TEXTURES = ASSETS / "textures/block"
LOOT = REPO / "src/main/resources/data/dofuscraft/loot_table/blocks"
JAVA = REPO / "src/main/java/com/dofuscraft/block/CacheDecor.java"
CLEAR = (0, 0, 0, 0)
WHITE = (255, 255, 255, 255)
BLACK = (0, 0, 0, 255)


# --- colors and paints ----------------------------------------------------------------------------------------------

def shade(color, factor):
    return tuple(max(0, min(255, round(c * factor))) for c in color[:3]) + (color[3] if len(color) > 3 else 255,)


def tex(ctx):
    """Integer texel coordinates on the face (u, v) and in the model (x, y, z), at TEXELS per pixel."""
    return tuple(int(math.floor(c * TEXELS)) for c in ctx.model)


def plain(color, grain=0.05, seed=0):
    """A color with a little noise."""

    def paint(ctx):
        x, y, z = tex(ctx)
        return shade(color, 1 + (noise(x, y, z, seed) - 0.5) * 2 * grain)

    return paint


def wood(light, dark, along="x", seed=0, rings=1.6):
    """Wood: wavy darker streaks along its length."""

    def paint(ctx):
        x, y, z = ctx.model
        a = {"x": x, "y": y, "z": z}[along]
        b, c = [v for k, v in (("x", x), ("y", y), ("z", z)) if k != along]
        t = math.sin((b + c * 0.6) * rings + math.sin(a * 0.35 + seed) * 1.3) * 0.5 + 0.5
        n = noise(*tex(ctx), seed) * 0.25
        return mix(light, dark, t * 0.55 + n)

    return paint


def per_face(**faces):
    """A paint per face, `other` for the faces not named."""
    other = faces.pop("other", None)

    def paint(ctx):
        return (faces.get(ctx.face) or other)(ctx)

    return paint


def face_uv(ctx):
    """Where the texel is on its face, from 0 to 1 (u to the right, v down, as seen from outside)."""
    return (ctx.i + 0.5) / ctx.w, (ctx.j + 0.5) / ctx.h


def circle(paint, rim=None, rim_width=0.12):
    """Cut round on its face: clear outside the circle, a rim along its edge."""

    def masked(ctx):
        u, v = face_uv(ctx)
        d = math.hypot(u - 0.5, v - 0.5) * 2
        if d > 1:
            return CLEAR
        if rim is not None and d > 1 - rim_width:
            return rim(ctx) if callable(rim) else rim
        return paint(ctx)

    return masked


def ring(paint, inner):
    """Cut as a ring: clear outside and in its hole (inner: its radius, the outer one being 1)."""

    def masked(ctx):
        u, v = face_uv(ctx)
        d = math.hypot(u - 0.5, v - 0.5) * 2
        return CLEAR if d > 1 or d < inner else paint(ctx)

    return masked


# a 5x5 font for the letters of the letter blocks (drawn twice as big on their faces), a 3x5 one for small labels
FONT_BLOCK = {
    "A": [".XXX.", "X...X", "XXXXX", "X...X", "X...X"], "B": ["XXXX.", "X...X", "XXXX.", "X...X", "XXXX."],
    "C": [".XXXX", "X....", "X....", "X....", ".XXXX"], "D": ["XXXX.", "X...X", "X...X", "X...X", "XXXX."],
    "E": ["XXXXX", "X....", "XXXX.", "X....", "XXXXX"], "F": ["XXXXX", "X....", "XXXX.", "X....", "X...."],
    "I": ["XXXXX", "..X..", "..X..", "..X..", "XXXXX"], "K": ["X...X", "X..X.", "XXX..", "X..X.", "X...X"],
    "L": ["X....", "X....", "X....", "X....", "XXXXX"], "M": ["X...X", "XX.XX", "X.X.X", "X...X", "X...X"],
    "N": ["X...X", "XX..X", "X.X.X", "X..XX", "X...X"], "O": [".XXX.", "X...X", "X...X", "X...X", ".XXX."],
    "P": ["XXXX.", "X...X", "XXXX.", "X....", "X...."], "R": ["XXXX.", "X...X", "XXXX.", "X..X.", "X...X"],
    "S": [".XXXX", "X....", ".XXX.", "....X", "XXXX."], "U": ["X...X", "X...X", "X...X", "X...X", ".XXX."],
}
FONT3 = {
    "K": ["101", "101", "110", "101", "101"], "E": ["111", "100", "110", "100", "111"],
    "R": ["110", "101", "110", "101", "101"], "U": ["101", "101", "101", "101", "111"],
    "B": ["110", "101", "110", "101", "110"], "I": ["111", "010", "010", "010", "111"],
    "M": ["101", "111", "111", "101", "101"], "P": ["110", "101", "110", "100", "100"],
}


def glyph(font, letter, u, v, box):
    """Whether (u, v) on a face falls on the letter drawn in box (u0, v0, u1, v1), all from 0 to 1."""
    rows = font[letter]
    u0, v0, u1, v1 = box
    if not (u0 <= u < u1 and v0 <= v < v1):
        return False
    col = int((u - u0) / (u1 - u0) * len(rows[0]))
    row = int((v - v0) / (v1 - v0) * len(rows))
    return rows[min(row, len(rows) - 1)][min(col, len(rows[0]) - 1)] == "1"


def text(font, word, u, v, box, gap=0.25):
    """Whether (u, v) falls on the word drawn in box, its letters side by side with a gap between them."""
    u0, v0, u1, v1 = box
    count = len(word)
    width = (u1 - u0) / (count + gap * (count - 1))
    for k, letter in enumerate(word):
        left = u0 + k * width * (1 + gap)
        if glyph(font, letter, u, v, (left, v0, left + width, v1)):
            return True
    return False


# --- pieces ---------------------------------------------------------------------------------------------------------

class Texture:
    """
    The paint of a face drawn with a texture of its own, not in the texture its piece packs its faces in (give a cube
    a dict face -> paint or Texture): an image of 16x16 at most written as textures/block/<name>.png, or with no image
    a texture there is already (name: its id, e.g. dofuscraft:block/chestnut_planks). key: its name in the model. uv:
    the part of it on the face, None for that of the face on its block (as on a full block).
    """

    def __init__(self, key, name, image=None, uv=None):
        assert image is None or max(image.size) <= 16, f"{name}: a texture drawn here is 16x16 at most"
        self.key, self.name, self.image, self.uv = key, name, image, uv
        self.id = name if ":" in name else f"dofuscraft:block/{name}"

    def picture(self):
        """Its image (for the preview)."""
        if self.image is not None:
            return self.image
        namespace, path = self.id.split(":")
        return Image.open(ASSETS.parent / namespace / "textures" / f"{path}.png").convert("RGBA").crop((0, 0, 16, 16))


def own_texture(cube, face):
    """The Texture of that face, None if it is painted in the texture of its piece."""
    paint = cube.material_for(face)
    return paint if isinstance(paint, Texture) else None


class Piece:
    """A small object: its model (cubes and flat planes in pixels of the block), its collision boxes, its sounds."""

    def __init__(self, name, fr, en, sound="wood", collides=True, climbable=False):
        self.name, self.fr, self.en = name, fr, en
        self.sound, self.collides, self.climbable = sound, collides, climbable
        self.model = kit.Model(name)
        self.root = self.model.bone("root", (8, 0, 8))
        self.solids = []
        self.only = {}  # id(cube) -> faces drawn (planes: the faces seen)
        self.particle = None

    def box(self, frm, to, paint, rotation=(0, 0, 0), origin=None, faces=None, solid=False):
        cube = self.model.cube(self.root, frm, to, paint, rotation=rotation, origin=origin)
        if faces is not None:
            self.only[id(cube)] = tuple(faces)
        if solid:
            self.solid(frm, to)
        return cube

    def solid(self, frm, to):
        self.solids.append(tuple(min(a, b) for a, b in zip(frm, to)) + tuple(max(a, b) for a, b in zip(frm, to)))

    def plane(self, axis, at, a0, a1, b0, b1, paint, faces, rotation=(0, 0, 0), origin=None):
        """A flat rectangle across axis at `at`, from a0 to a1 and b0 to b1 along the two other axes (in order x, y,
        z), drawn on the faces given."""
        others = [k for k in range(3) if k != axis]
        frm, to = [0, 0, 0], [0, 0, 0]
        frm[axis] = to[axis] = at
        frm[others[0]], to[others[0]] = a0, a1
        frm[others[1]], to[others[1]] = b0, b1
        return self.box(frm, to, paint, rotation, origin, faces=faces)

    def cylinder(self, axis, center, radius, start, end, side, cap=None, sides=12, yaw=0.0, caps=(True, True),
                 tilt=0.0, phase=None):
        """
        A cylinder along axis ("x", "y" or "z") through center (x, y, z: its position along the axis ignored), from
        start to end along it: `sides` flat sides, round caps cut in planes (cap: their paint). yaw turns the whole of
        it around the vertical through center, tilt (for a cylinder along y) leans it around x. phase turns its sides
        around its axis (by default a half side: no side straight up, down nor to the sides; 0: flat below).
        """
        c = list(center)
        if axis == "z":
            # along x, turned a quarter to the right: +x goes to +z
            self.cylinder("x", center, radius, c[0] + start - c[2], c[0] + end - c[2], side, cap, sides, yaw - 90,
                          caps, tilt, phase)
            return
        apothem = radius * math.cos(math.pi / sides)
        width = 2 * radius * math.sin(math.pi / sides)
        origin = tuple(c)
        for n in range(sides):
            angle = 360.0 * n / sides + (180.0 / sides if phase is None else phase)
            if axis == "y":
                # a plane facing south at z + apothem, turned around y
                self.plane(2, c[2] + apothem, c[0] - width / 2, c[0] + width / 2, start, end, side, ("south",),
                           rotation=(tilt, angle + yaw, 0), origin=origin)
            elif axis == "x":
                # a plane facing up at y + apothem, turned around x
                self.plane(1, c[1] + apothem, start, end, c[2] - width / 2, c[2] + width / 2, side, ("up",),
                           rotation=(angle, yaw, 0), origin=origin)
        cap = circle(cap or side)
        if axis == "y":
            if caps[1]:
                self.plane(1, end, c[0] - radius, c[0] + radius, c[2] - radius, c[2] + radius, cap, ("up",),
                           rotation=(tilt, yaw, 0), origin=origin)
            if caps[0]:
                self.plane(1, start, c[0] - radius, c[0] + radius, c[2] - radius, c[2] + radius, cap, ("down",),
                           rotation=(tilt, yaw, 0), origin=origin)
        elif axis == "x":
            for at, face, on in ((start, "west", caps[0]), (end, "east", caps[1])):
                if on:
                    self.plane(0, at, c[1] - radius, c[1] + radius, c[2] - radius, c[2] + radius, cap, (face,),
                               rotation=(0, yaw, 0), origin=origin)

    def disc(self, x, z, radius, y0, y1, top, side=None, sides=12, yaw=0.0, solid=True, bottom=False, tilt=0.0):
        """A flat round thing lying on its face: a cylinder along y, its collision a square inside it."""
        self.cylinder("y", (x, 0, z), radius, y0, y1, side or top, cap=top, sides=sides, yaw=yaw,
                      caps=(bottom, True), tilt=tilt)
        if solid:
            r = radius * 0.8
            self.solid((x - r, y0, z - r), (x + r, y1, z + r))

    def ball(self, x, y, z, radius, paint, sides=10, solid=True):
        """A ball: drums from pole to pole (more for a bigger ball), flat rings between them."""
        count = 5 if radius < 2.5 else 9
        edges = [math.sin(math.pi * (k / count - 0.5)) for k in range(count + 1)]
        bands = tuple((lo, hi, math.cos(math.asin((lo + hi) / 2)) * 1.02) for lo, hi in zip(edges, edges[1:]))
        bands = tuple((-1.0 if k == 0 else lo, 1.0 if k == count - 1 else hi, r) for k, (lo, hi, r) in enumerate(bands))
        for lo, hi, r in bands:
            self.cylinder("y", (x, 0, z), radius * r, y + lo * radius, y + hi * radius, paint, sides=sides,
                          caps=(lo == -1.0, hi == 1.0))
        for (_, at, r0), (_, _, r1) in zip(bands, bands[1:]):
            big, small = max(r0, r1), min(r0, r1)
            face = "up" if r1 < r0 else "down"
            self.plane(1, y + at * radius, x - radius * big, x + radius * big, z - radius * big, z + radius * big,
                       ring(paint, small / big), (face,))
        if solid:
            r = radius * 0.75
            self.solid((x - r, y - radius, z - r), (x + r, y + radius, z + r))


# --- the objects ----------------------------------------------------------------------------------------------------

COPPER = rgb("#94603c")
COPPER_LIGHT = rgb("#c08b5e")
COPPER_DARK = rgb("#5a3823")
MATCH_WOOD = rgb("#e2c48b")
MATCH_HEAD = rgb("#b5302a")
IRON = rgb("#b9bec4")
IRON_DARK = rgb("#7d838b")
GOLD = rgb("#e9b13c")
GOLD_LIGHT = rgb("#f8dc7c")
GOLD_DARK = rgb("#a76f1b")
KAMA = rgb("#e58a2a")
KAMA_LIGHT = rgb("#f7bf62")
KAMA_DARK = rgb("#a8561a")
PAPER = rgb("#efe5cc")
CARD_RED = rgb("#b8262c")
LEAF = rgb("#6f9431")
LEAF_DARK = rgb("#3e6322")


def radial(center, edge, seed=0):
    """Lighter in the middle of the face, darker at its edge."""

    def paint(ctx):
        u, v = face_uv(ctx)
        d = min(1.0, math.hypot(u - 0.42, v - 0.42) * 2)
        return shade(mix(center, edge, d), 1 + (noise(ctx.i, ctx.j, 0, seed) - 0.5) * 0.08)

    return paint


def nail_head():
    p = Piece("nail_head", "Tête de clou", "Nail Head", sound="metal")
    p.disc(5.5, 6, 3.3, 0, 0.9, radial(COPPER_LIGHT, COPPER_DARK, 1), plain(COPPER_DARK, 0.08, 2))
    p.disc(5.5, 6, 2.1, 0.9, 1.15, radial(COPPER_LIGHT, COPPER, 3), plain(COPPER, 0.08, 4), solid=False)
    return p


def bottle_cap_top(ctx):
    """The top of a cap: teal, a white ring and the dots of its brand."""
    u, v = face_uv(ctx)
    d = math.hypot(u - 0.5, v - 0.5) * 2
    teal, light = rgb("#2b8a86"), rgb("#62c2b6")
    if 0.62 < d < 0.74:
        return rgb("#e8f1ea")
    if d < 0.5 and text(FONT3, "PIRE", u, v, (0.27, 0.42, 0.73, 0.58), gap=0.3):
        return rgb("#e8f1ea")
    return mix(light, teal, d)


def crimped(ctx):
    """The crimped edge of a cap: light and dark folds."""
    teal = rgb("#2b8a86")
    return shade(teal, 1.15 if (ctx.i // 2) % 2 else 0.75)


def bottle_cap():
    p = Piece("bottle_cap", "Capsule", "Bottle Cap", sound="metal")
    p.disc(9.5, 9.5, 3.4, 0, 1.6, bottle_cap_top, crimped, sides=16)
    return p


def bottle_cap_standing():
    p = Piece("bottle_cap_standing", "Capsule debout", "Standing Bottle Cap", sound="metal")
    # on its edge, its top to the south, against something behind
    p.cylinder("z", (8, 3.4, 0), 3.4, 7, 8.6, crimped, cap=bottle_cap_top, sides=16, yaw=-20)
    p.solid((5, 0, 5.5), (11, 6.8, 10))
    return p


def match_stick(p, x, z, yaw, length=7.0, y=0.0):
    """A match lying on the floor (or at height y) along x, its head at +x."""
    origin = (x, y, z)
    p.box((x - length / 2, y, z - 0.3), (x + length / 2, y + 0.6, z + 0.3), plain(MATCH_WOOD, 0.08, 7),
          rotation=(0, yaw, 0), origin=origin)
    p.box((x + length / 2 - 0.2, y - 0.05, z - 0.45), (x + length / 2 + 1.0, y + 0.75, z + 0.45),
          plain(MATCH_HEAD, 0.1, 8), rotation=(0, yaw, 0), origin=origin)


def matchbox_sleeve(ctx):
    if ctx.face == "up":
        u, v = face_uv(ctx)
        if 0.08 < u < 0.92 and 0.12 < v < 0.88:
            if 0.2 < u < 0.8 and 0.38 < v < 0.62:
                return rgb("#f1e3bd")
            return rgb("#b9322a")
        return rgb("#f1e3bd")
    if ctx.face in ("north", "south"):
        # the striking strips
        x, y, z = tex(ctx)
        return shade(rgb("#5b3524"), 0.8 + noise(x, y, z, 9) * 0.4)
    return rgb("#e9dcb7")


def matchbox_drawer(ctx):
    if ctx.face == "up":
        # the match heads in rows
        x, y, z = tex(ctx)
        if (x // 3 + z // 2) % 2 == 0 and z % 2 == 0:
            return MATCH_HEAD
        return shade(MATCH_WOOD, 0.85 + noise(x, y, z, 10) * 0.2)
    return rgb("#d9c79a")


def matchbox():
    p = Piece("matchbox", "Boîte d'allumettes", "Matchbox", sound="wood")
    p.box((3, 0, 5), (10.5, 2.6, 10), matchbox_sleeve, solid=True)
    p.box((10.5, 0.15, 5.3), (13.5, 2.35, 9.7), matchbox_drawer, solid=True)
    match_stick(p, 7.2, 3.6, 12, length=6.5)
    return p


def matches():
    p = Piece("matches", "Allumettes", "Matches", sound="wood", collides=False)
    match_stick(p, 6, 6, 25)
    match_stick(p, 9, 9, -40)
    match_stick(p, 7.5, 11.5, 70)
    return p


def pencil_body(color):
    light = shade(color, 1.2)

    def paint(ctx):
        # a lighter edge along each side
        return light if ctx.j == 0 or ctx.j == ctx.h - 1 else color

    return paint


def pencil(name, fr, en, color, x0=2.0, x1=14.0, z=8.5, yaw=0.0, y=0.0, tilt=None, p=None):
    """A pencil lying along x, its tip at x0. With p, added to that piece."""
    piece = p or Piece(name, fr, en, sound="wood")
    r = 0.9
    cy = y + r * math.cos(math.pi / 6)
    center = (x0 + 1.5, cy, z)
    side = pencil_body(color)
    shaved = plain(rgb("#e4c08a"), 0.06, 11)
    piece.cylinder("x", center, r, x0 + 1.6, x1 - 2.3, side, cap=side, sides=6, yaw=yaw, phase=0)
    piece.cylinder("x", center, r * 0.98, x1 - 2.3, x1 - 1.3, plain(IRON, 0.1, 12), sides=6, yaw=yaw, phase=0)
    piece.cylinder("x", center, r * 0.9, x1 - 1.3, x1, plain(rgb("#e58fa0"), 0.06, 13), sides=6, yaw=yaw, phase=0)
    piece.cylinder("x", center, r * 0.7, x0 + 0.7, x0 + 1.6, shaved, sides=6, yaw=yaw, phase=0)
    piece.cylinder("x", center, r * 0.4, x0 + 0.2, x0 + 0.7, shaved, sides=6, yaw=yaw, phase=0)
    piece.cylinder("x", center, r * 0.2, x0 - 0.2, x0 + 0.2, plain(rgb("#3a3a40"), 0.05, 14), sides=6, yaw=yaw, phase=0)
    if p is None:
        piece.solid((x0, y, z - 1), (x1, y + 1.6, z + 1))
    return piece


def die_face(number, body, pip, rim):
    spots = {1: [(0.5, 0.5)], 2: [(0.27, 0.27), (0.73, 0.73)], 3: [(0.25, 0.25), (0.5, 0.5), (0.75, 0.75)],
             4: [(0.27, 0.27), (0.73, 0.27), (0.27, 0.73), (0.73, 0.73)],
             5: [(0.25, 0.25), (0.75, 0.25), (0.5, 0.5), (0.25, 0.75), (0.75, 0.75)],
             6: [(0.27, 0.22), (0.73, 0.22), (0.27, 0.5), (0.73, 0.5), (0.27, 0.78), (0.73, 0.78)]}[number]

    def paint(ctx):
        u, v = face_uv(ctx)
        for su, sv in spots:
            if math.hypot(u - su, v - sv) < 0.11:
                return pip
        if min(u, v, 1 - u, 1 - v) < 0.07:
            return rim
        return body

    return paint


def die_paint(body, pip, rim, first=None):
    numbers = {"up": 1, "north": 2, "east": 3, "west": 4, "south": 5, "down": 6}
    faces = {face: die_face(n, body, first if n == 1 and first else pip, rim) for face, n in numbers.items()}
    return per_face(**faces)


def die(name="die", fr="Dé", en="Die", body=rgb("#f1ede4"), pip=rgb("#26232a"), rim=rgb("#cfc8bb"), first=rgb("#c2302b")):
    p = Piece(name, fr, en, sound="bone")
    p.box((5, 0, 5.4), (9.6, 4.6, 10), die_paint(body, pip, rim, first), rotation=(0, 18, 0), origin=(7.3, 0, 7.7))
    p.solid((4.5, 0, 4.9), (10.1, 4.6, 10.5))
    return p


def letter_texture(letter, body, ink):
    """A face of a letter block, 16x16: a dark edge, a frame, the letter (its 5x5 glyph twice as big) standing out in
    the middle, its shadow below on the right."""
    frame, edge, shadow = shade(body, 0.8), shade(body, 0.62), shade(body, 0.74)
    rows = FONT_BLOCK[letter]

    def on(i, j):
        u, v = i - 3, j - 3
        return 0 <= u < 10 and 0 <= v < 10 and rows[v // 2][u // 2] == "X"

    img = Image.new("RGBA", (16, 16))
    px = img.load()
    for j in range(16):
        for i in range(16):
            ring = min(i, j, 15 - i, 15 - j)
            if ring == 0:
                color = edge
            elif ring == 1:
                color = frame
            elif on(i, j):
                color = ink
            elif on(i - 1, j - 1):
                color = shadow
            else:
                color = shade(body, 0.97 + noise(i, j, 0, 15) * 0.06)
            px[i, j] = color
    return img


# its own letter on top, the others around it and below
LETTER_FACES = ("up", "south", "east", "north", "west", "down")


def letter_block(letter, others, body, ink):
    """A wooden letter block, a different letter on each face: each face a texture of its own, 16x16."""
    name = f"letter_block_{letter.lower()}"
    p = Piece(name, f"Cube à lettre {letter}", f"Letter Block {letter}", sound="wood")
    assert len(set(letter + others)) == 6, name
    faces = {face: Texture(glyph_name.lower(), f"{name}_{glyph_name.lower()}", letter_texture(glyph_name, body, ink),
                           uv=[0, 0, 16, 16])
             for face, glyph_name in zip(LETTER_FACES, letter + others)}
    p.box((4, 0, 4), (12, 8, 12), faces, rotation=(0, 8, 0), origin=(8, 0, 8))
    p.solid((3.5, 0, 3.5), (12.5, 8, 12.5))
    p.particle = faces["up"].id
    return p


def button_top(ctx):
    u, v = face_uv(ctx)
    red, light, dark = rgb("#b8322b"), rgb("#de5a48"), rgb("#6d1914")
    d = math.hypot(u - 0.5, v - 0.5) * 2
    for hu in (0.38, 0.62):
        if math.hypot(u - hu, v - 0.5) < 0.09:
            return dark
    if d > 0.78:
        return light
    if d > 0.68:
        return shade(red, 0.8)
    return red


def sewing_button():
    p = Piece("sewing_button", "Bouton de couture", "Sewing Button", sound="wood")
    p.disc(6.5, 9.5, 3.2, 0, 1.0, button_top, plain(rgb("#9a2a24"), 0.06, 16), sides=14)
    return p


def kama_top(ctx):
    u, v = face_uv(ctx)
    d = math.hypot(u - 0.5, v - 0.5) * 2
    if d > 0.8:
        return KAMA_DARK
    # the cross of the kama, embossed
    if (abs(u - 0.5) < 0.08 and abs(v - 0.5) < 0.38) or (abs(v - 0.5) < 0.08 and abs(u - 0.5) < 0.38):
        return KAMA_LIGHT
    return mix(KAMA_LIGHT, KAMA, d)


def kama():
    p = Piece("kama", "Kama", "Kama", sound="metal")
    p.disc(9, 6, 2.6, 0, 0.7, kama_top, plain(KAMA_DARK, 0.1, 17), sides=14)
    return p


def kama_stack():
    p = Piece("kama_stack", "Pile de kamas", "Stack of Kamas", sound="metal")
    for k in range(6):
        dx, dz = (0.35 if k % 2 else -0.25), (0.2 if k % 3 == 0 else -0.2)
        p.disc(7 + dx, 8 + dz, 2.8, k * 0.75, k * 0.75 + 0.75, kama_top, plain(KAMA_DARK, 0.12, 18 + k), sides=14,
               yaw=k * 11, solid=False)
    p.solid((4.4, 0, 5.4), (9.8, 4.5, 10.6))
    # one more on its edge, leaning against the stack
    p.cylinder("x", (10.5, 2.8, 8), 2.8, 10.2, 10.9, plain(KAMA_DARK, 0.1, 25), cap=kama_top, sides=14, yaw=-15)
    p.solid((9.8, 0, 5.2), (11.6, 5.6, 10.8))
    return p


def blobs(palette, seed, scale=1.6):
    """A picture of patches of colors (the puzzles, the stamps): a few colors in soft blobs."""

    def paint(ctx):
        u, v = face_uv(ctx)
        best, color = 9, palette[0]
        rng = random.Random(seed)
        for k in range(7):
            cu, cv, c = rng.random(), rng.random(), palette[k % len(palette)]
            d = math.hypot(u - cu, v - cv) * scale + noise(ctx.i, ctx.j, k, seed) * 0.15
            if d < best:
                best, color = d, c
        return color

    return paint


def stamp(picture, frame):
    """A stamp: perforated edge, white margin, a frame and its picture."""

    def paint(ctx):
        u, v = face_uv(ctx)
        teeth = 6
        edge = min(u, v, 1 - u, 1 - v)
        if edge < 0.07:
            along = v if min(u, 1 - u) < min(v, 1 - v) else u
            if (along * teeth) % 1 < 0.45:
                return CLEAR
        if edge < 0.16:
            return rgb("#f4efe2")
        if edge < 0.21:
            return frame
        return picture(ctx)

    return paint


def stamps():
    p = Piece("stamps", "Timbres et trombone", "Stamps and Paperclip", sound="wool", collides=False)
    p.plane(1, 0.06, 3, 7.5, 5, 10.5, stamp(blobs([rgb("#d9453b"), rgb("#f2d16b"), rgb("#4b8ac9"), WHITE], 3), rgb("#a3302a")),
            ("up",), rotation=(0, 14, 0), origin=(5, 0, 8))
    p.plane(1, 0.1, 6.5, 11, 7, 12.5, stamp(blobs([rgb("#7bb661"), rgb("#f3efe0"), rgb("#4f7d3a"), rgb("#e9c46a")], 4), rgb("#3f6b33")),
            ("up",), rotation=(0, -22, 0), origin=(9, 0, 10))
    # the paperclip: two loops of wire
    wire = plain(IRON, 0.12, 30)
    yaw, origin = -35, (9, 0, 6)
    for frm, to in (((6, 0.15, 4), (12, 0.45, 4.35)), ((6, 0.15, 6.4), (12, 0.45, 6.75)), ((7, 0.15, 5.0), (11.3, 0.45, 5.35)),
                    ((12, 0.15, 4), (12.35, 0.45, 6.75)), ((6, 0.15, 5.0), (6.35, 0.45, 6.75)), ((11.3, 0.15, 5.0), (11.65, 0.45, 5.7))):
        p.box(frm, to, wire, rotation=(0, yaw, 0), origin=origin)
    return p


def card_back(ctx):
    """The back of a card: red, a white border, a lattice of diamonds."""
    u, v = face_uv(ctx)
    if min(u, v, 1 - u, 1 - v) < 0.07:
        return rgb("#f4efe6")
    if min(u, v, 1 - u, 1 - v) < 0.1:
        return CARD_RED
    a, b = (u * 9 + v * 6) % 1, (u * 9 - v * 6) % 1
    if a < 0.12 or b < 0.12:
        return rgb("#e9cfc4")
    return CARD_RED


def card_front(ctx):
    """The face of a card: white, the symbol of Ecaflip in red in the middle and in two corners."""
    u, v = face_uv(ctx)
    for cu, cv, size in ((0.5, 0.5, 0.2), (0.17, 0.12, 0.07), (0.83, 0.88, 0.07)):
        du, dv = abs(u - cu), abs(v - cv)
        if du + dv * 0.8 < size:
            return CARD_RED
    return rgb("#f6f3ec")


def card_edge(ctx):
    return rgb("#e8e2d6")


def playing_card():
    p = Piece("playing_card", "Carte à jouer", "Playing Card", sound="wool", collides=False)
    p.box((3, 0, 2), (12, 0.2, 14), per_face(up=card_back, down=card_front, other=card_edge), rotation=(0, 16, 0),
          origin=(7.5, 0, 8))
    return p


def card_standing():
    p = Piece("card_standing", "Carte à jouer debout", "Standing Playing Card", sound="wool")
    # leaning back against what is north of it, its face to the south
    p.box((3.5, 0, 2.2), (12.5, 13, 2.5), per_face(north=card_back, south=card_front, other=card_edge),
          rotation=(-12, 0, 0), origin=(8, 0, 2.5))
    p.solid((3.5, 0, 0), (12.5, 12.7, 2.6))
    return p


def card_tent():
    """Two cards leaning on each other: a tent, open to the east and the west, a tiny one stands under it."""
    p = Piece("card_tent", "Tente de cartes", "Card Tent", sound="wool")
    lean = math.degrees(math.asin(6 / 13))
    p.box((3, 0, 2), (13, 13, 2.25), per_face(north=card_back, south=card_front, other=card_edge),
          rotation=(lean, 0, 0), origin=(8, 0, 2))
    p.box((3, 0, 13.75), (13, 13, 14), per_face(south=card_back, north=card_front, other=card_edge),
          rotation=(-lean, 0, 0), origin=(8, 0, 14))
    # its collision: steps along the two cards, open below in the middle
    slope = math.tan(math.radians(lean))
    for y0, y1 in ((0, 2), (2, 4), (4, 6), (6, 8), (8, 10), (10, 11.6)):
        reach = 2 + y1 * slope + 0.3
        p.solid((3, y0, 2 + y0 * slope - 0.2), (13, y1, min(8, reach)))
        p.solid((3, y0, max(8, 16 - reach)), (13, y1, 14 - y0 * slope + 0.2))
    return p


def card_shelter():
    """A card lying on two dice: a low roof, a tiny one stands under it (shade from the sun in the room of the boss), a
    third of a block high."""
    p = Piece("card_shelter", "Abri de carte", "Card Shelter", sound="wool")
    white = die_paint(rgb("#f1ede4"), rgb("#26232a"), rgb("#cfc8bb"), rgb("#c2302b"))
    red = die_paint(rgb("#c3342e"), rgb("#f3ece2"), rgb("#8e221d"))
    side, under = 5.3, 5.35
    p.box((0.9, 0, 4.8), (0.9 + side, side, 4.8 + side), white, solid=True)
    p.box((10, 0, 5.8), (10 + side, side, 5.8 + side), red, rotation=(0, 12, 0), origin=(10 + side / 2, 0, 5.8 + side / 2))
    p.solid((9.6, 0, 5.4), (10.4 + side, side, 6.2 + side))
    p.box((1.5, under, 2), (14.5, under + 0.2, 14), per_face(up=card_back, down=card_front, other=card_edge), rotation=(0, -4, 0),
          origin=(8, under, 8))
    p.solid((1.2, side, 1.7), (14.8, under + 0.2, 14.3))
    return p


def ruler_top(ctx):
    x, y, z = ctx.model
    tick = (x * 1.0) % 1
    long_tick = (x % 5) < 0.35
    if z > 8.2 - (1.0 if long_tick else 0.45) and tick < 0.28:
        return rgb("#3b2a1c")
    t = tex(ctx)
    return shade(rgb("#d9b072"), 0.94 + noise(*t, 31) * 0.12)


def ruler():
    p = Piece("ruler", "Règle", "Ruler", sound="wood")
    p.box((1, 0, 5.4), (15, 0.8, 8.6), per_face(up=ruler_top, other=wood(rgb("#d9b072"), rgb("#a87a43"), "x", 32)),
          solid=True)
    return p


def thread(color):
    light = shade(color, 1.25)

    def paint(ctx):
        return light if ctx.j % 3 == 0 else color

    return paint


def spool():
    p = Piece("spool", "Bobine de fil", "Spool of Thread", sound="wool")
    end = wood(rgb("#d6a565"), rgb("#9b6b37"), "y", 33)
    hole = circle(end, rim=None)

    def top(ctx):
        u, v = face_uv(ctx)
        return rgb("#3a2716") if math.hypot(u - 0.5, v - 0.5) < 0.12 else end(ctx)

    p.disc(6, 7, 3.3, 0, 0.8, top, end, sides=14)
    p.cylinder("y", (6, 0, 7), 2.6, 0.8, 6.2, thread(rgb("#b72f34")), sides=14, caps=(False, False))
    p.disc(6, 7, 3.3, 6.2, 7, top, end, sides=14, solid=False)
    p.solid((3, 0, 4), (9, 7, 10))
    return p


def marble_paint(base, swirl):
    def paint(ctx):
        x, y, z = ctx.model
        if ctx.face in ("up",) and noise(*tex(ctx), 40) > 0.93:
            return WHITE
        s = math.sin(x * 1.7 + z * 1.3 + y * 2.1)
        return swirl if abs(s) < 0.25 else base

    return paint


def marbles():
    p = Piece("marbles", "Billes", "Marbles", sound="glass")
    p.ball(5, 1.6, 10, 1.6, marble_paint(rgb("#e9efe9"), rgb("#d0483c")), sides=10)
    p.ball(10.5, 1.4, 6, 1.4, marble_paint(rgb("#6fb3d8"), rgb("#f2f2f2")), sides=10)
    p.ball(11.5, 1.2, 11, 1.2, marble_paint(rgb("#3f8a4a"), rgb("#e8d36a")), sides=10)
    return p


def ball_paint(ctx):
    x, y, z = ctx.model
    # the seam: a wave around the ball, stitched in red
    seam = math.sin(math.atan2(z - 8, x - 8) * 2) * 2.6 + 4.5
    if abs(y - seam) < 0.45:
        return rgb("#c0392b") if (ctx.i % 3) else rgb("#efe8dc")
    t = tex(ctx)
    return shade(rgb("#efe8dc"), 0.95 + noise(*t, 41) * 0.08)


def ball():
    p = Piece("ball", "Balle", "Ball", sound="wool")
    p.ball(8, 4.5, 8, 4.5, ball_paint, sides=14)
    return p


def puzzle_piece(picture, seed):
    """A puzzle piece: its knobs out on two sides, holes in the two others, a dark outline."""
    rng = random.Random(seed)
    out = rng.sample(["n", "e", "s", "w"], 2)

    def inside(u, v):
        core = 0.17 <= u <= 0.83 and 0.17 <= v <= 0.83
        knobs = {"n": (0.5, 0.1), "s": (0.5, 0.9), "w": (0.1, 0.5), "e": (0.9, 0.5)}
        for side, (ku, kv) in knobs.items():
            d = math.hypot(u - ku, v - kv)
            if side in out and d < 0.11:
                return True
            if side not in out and d < 0.11:
                # a hole: the knob of the next piece goes in, (ku, kv) moved inward
                pass
        for side, (ku, kv) in knobs.items():
            if side not in out:
                hu, hv = ku + (0.5 - ku) * 0.66, kv + (0.5 - kv) * 0.66
                if math.hypot(u - hu, v - hv) < 0.11:
                    return False
        return core

    def paint(ctx):
        u, v = face_uv(ctx)
        if not inside(u, v):
            return CLEAR
        step = 1.0 / ctx.w
        if not all(inside(u + du, v + dv) for du, dv in ((step, 0), (-step, 0), (0, step), (0, -step))):
            return rgb("#5a4632")
        return picture(ctx)

    return paint


PUZZLE = [rgb("#e98a3a"), rgb("#f3e6cf"), rgb("#7bb24d"), rgb("#d2493d"), rgb("#f0c75e"), rgb("#6aa2c8")]


def puzzle():
    p = Piece("puzzle", "Pièces de puzzle", "Puzzle Pieces", sound="wool", collides=False)
    for k, (x, z, yaw) in enumerate(((5, 5, 10), (10.5, 7, -25), (6.5, 11, 40))):
        p.plane(1, 0.06 + k * 0.03, x - 3, x + 3, z - 3, z + 3, puzzle_piece(blobs(PUZZLE, 50 + k, 2.2), 60 + k),
                ("up", "down"), rotation=(0, yaw, 0), origin=(x, 0, z))
    return p


def puzzle_standing():
    p = Piece("puzzle_standing", "Pièce de puzzle debout", "Standing Puzzle Piece", sound="wool")
    p.plane(2, 2.5, 2, 13, 0, 11, puzzle_piece(blobs(PUZZLE, 70, 2.0), 71), ("south", "north"),
            rotation=(-14, 0, 0), origin=(8, 0, 2.5))
    p.solid((3, 0, 0), (12, 10.5, 2.8))
    return p


def gem(color):
    light, dark = mix(color, WHITE, 0.45), mix(color, BLACK, 0.3)

    def paint(ctx):
        if ctx.face == "up":
            return WHITE if ctx.i == 1 and ctx.j == 1 else light
        if ctx.face in ("north", "west"):
            return color
        return dark

    return paint


def gems():
    p = Piece("gems", "Gemmes", "Gems", sound="amethyst")
    for x, z, size, color, yaw in ((5, 6, 2.2, rgb("#ef8fb6"), 45), (9.5, 9.5, 2.6, rgb("#2fa35c"), 30),
                                   (11, 4.5, 1.8, rgb("#5874e0"), 60), (5.5, 11.5, 1.6, rgb("#d8e03a"), 15)):
        h = size * 1.1
        p.box((x - size / 2, 0, z - size / 2), (x + size / 2, h * 0.6, z + size / 2), gem(color),
              rotation=(0, yaw, 0), origin=(x, 0, z))
        p.box((x - size / 3, h * 0.6, z - size / 3), (x + size / 3, h, z + size / 3), gem(color),
              rotation=(0, yaw + 45, 0), origin=(x, 0, z))
        p.solid((x - size / 2, 0, z - size / 2), (x + size / 2, h, z + size / 2))
    return p


def gear():
    p = Piece("gear", "Engrenage", "Gear", sound="metal")
    gold = radial(GOLD_LIGHT, GOLD, 42)

    def top(ctx):
        u, v = face_uv(ctx)
        d = math.hypot(u - 0.5, v - 0.5) * 2
        if d < 0.22:
            return rgb("#4a3412")
        if 0.5 < d < 0.62:
            return GOLD_DARK
        return gold(ctx)

    p.disc(8, 8, 3.6, 0, 1.2, top, plain(GOLD_DARK, 0.08, 43), sides=16)
    for k in range(10):
        p.box((11.2, 0, 7.4), (12.6, 1.2, 8.6), per_face(up=plain(GOLD, 0.05, 44), other=plain(GOLD_DARK, 0.08, 45)),
              rotation=(0, k * 36, 0), origin=(8, 0, 8))
    p.solid((3.6, 0, 3.6), (12.4, 1.2, 12.4))
    return p


def magnifier():
    """A magnifying glass lying on the floor: a brass ring, its lens, a wooden handle."""
    p = Piece("magnifier", "Loupe", "Magnifying Glass", sound="glass")
    brass = per_face(up=plain(GOLD_LIGHT, 0.06, 46), other=plain(GOLD, 0.08, 47))
    cx, cz, radius = 6.5, 8, 4.6
    segments = 16
    length = 2 * math.pi * radius / segments + 0.15
    for k in range(segments):
        p.box((cx - length / 2, 0, cz + radius - 0.45), (cx + length / 2, 1.1, cz + radius + 0.45), brass,
              rotation=(0, k * 360 / segments, 0), origin=(cx, 0, cz))

    def lens(ctx):
        u, v = face_uv(ctx)
        if math.hypot(u - 0.5, v - 0.5) * 2 > 1:
            return CLEAR
        if math.hypot(u - 0.32, v - 0.32) < 0.09:
            return (255, 255, 255, 170)
        return (190, 225, 240, 70)

    p.plane(1, 0.8, cx - radius, cx + radius, cz - radius, cz + radius, lens, ("up", "down"))
    p.box((cx + radius + 0.4, 0.15, cz - 0.6), (cx + radius + 1.5, 0.95, cz + 0.6), brass)
    p.cylinder("x", (0, 0.55, cz), 0.62, cx + radius + 1.5, 15.8, wood(rgb("#8c4f2a"), rgb("#5a2f17"), "x", 48),
               sides=8)
    p.solid((cx - radius - 0.5, 0, cz - radius - 0.5), (cx + radius + 0.5, 1.1, cz + radius + 0.5))
    p.solid((cx + radius, 0, cz - 0.7), (15.8, 1.2, cz + 0.7))
    return p


def rocket_body(ctx):
    x, y, z = ctx.model
    if 5.6 < x < 6.4 or 8.8 < x < 9.4:
        return rgb("#f0c64b")
    t = tex(ctx)
    return shade(rgb("#c9652f"), 0.92 + noise(*t, 49) * 0.14)


def toy_rocket():
    p = Piece("toy_rocket", "Fusée en bois", "Wooden Rocket", sound="wood")
    cy, cz = 1.9, 8
    p.cylinder("x", (0, cy, cz), 1.9, 3, 11, rocket_body, cap=plain(rgb("#7d3a18"), 0.05, 50), sides=10)
    p.cylinder("x", (0, cy, cz), 1.35, 11, 12.4, plain(rgb("#f0c64b"), 0.06, 51), sides=10)
    p.cylinder("x", (0, cy, cz), 0.7, 12.4, 13.5, plain(rgb("#f0c64b"), 0.06, 52), sides=10)
    fin = per_face(other=plain(rgb("#2f6f9f"), 0.06, 53))
    p.box((2.2, cy + 1.2, cz - 0.2), (5, cy + 3.2, cz + 0.2), fin)
    p.box((2.2, 0, cz - 3.3), (5, 0.4, cz - 1.4), fin)
    p.box((2.2, 0, cz + 1.4), (5, 0.4, cz + 3.3), fin)

    def window(ctx):
        u, v = face_uv(ctx)
        d = math.hypot(u - 0.5, v - 0.5) * 2
        return CLEAR if d > 1 else (rgb("#f0c64b") if d > 0.7 else rgb("#8fd0ea"))

    p.plane(2, cz - 1.95, 6.8, 8.4, cy - 0.8, cy + 0.8, window, ("north",))
    p.plane(2, cz + 1.95, 6.8, 8.4, cy - 0.8, cy + 0.8, window, ("south",))
    p.solid((2.2, 0, cz - 2), (13.5, 3.8, cz + 2))
    return p


def pennant_paint(ctx):
    """The pennant of Kankreblath: red, the white skull of an insect."""
    u, v = face_uv(ctx)
    if ctx.face == "south":
        u = 1 - u
    # a triangle from the pole (u = 0) to its tip (u = 1)
    if abs(v - 0.5) > 0.5 * (1 - u):
        return CLEAR
    du, dv = u - 0.33, v - 0.5
    if math.hypot(du * 1.2, dv) < 0.16:
        if math.hypot(du + 0.04, dv - 0.06) < 0.045 or math.hypot(du + 0.04, dv + 0.06) < 0.045:
            return rgb("#1d1a1c")
        return rgb("#f1ece2")
    if 0.33 < u < 0.5 and abs(abs(dv) - 0.09 - (u - 0.33)) < 0.03:
        return rgb("#f1ece2")
    return rgb("#c22a2a")


def pennant():
    p = Piece("pennant", "Fanion de Kankreblath", "Kankreblath's Pennant", sound="wood")
    p.disc(6, 6, 1.3, 0, 0.6, radial(rgb("#d8cfc0"), rgb("#a99f8c"), 61), plain(rgb("#a99f8c"), 0.05, 62), sides=10)
    p.cylinder("y", (6, 0, 6), 0.35, 0.6, 12, wood(MATCH_WOOD, rgb("#b8955a"), "y", 63), sides=6)
    p.plane(2, 6, 6.3, 12.5, 7, 11.8, pennant_paint, ("north", "south"), rotation=(0, -10, 0), origin=(6, 0, 6))
    p.solid((5.4, 0, 5.4), (6.6, 12, 6.6))
    return p


def pencil_ladder():
    """Two pencils tied with string to matches as rungs, leaning against the wall north of it."""
    p = Piece("pencil_ladder", "Échelle de crayons", "Pencil Ladder", sound="wood")
    lean, origin = -14, (8, 0, 4.5)
    for x, color in ((4.2, rgb("#6aa3b8")), (11.8, rgb("#e5c13a"))):
        body = pencil_body(color)
        p.cylinder("y", (x, 0, 4.5), 0.85, 0, 13.5, body, sides=6, tilt=lean)
        p.cylinder("y", (x, 0, 4.5), 0.6, 13.5, 14.6, plain(rgb("#e4c08a"), 0.06, 64), sides=6, tilt=lean)
        p.cylinder("y", (x, 0, 4.5), 0.25, 14.6, 15.3, plain(rgb("#3a3a40"), 0.05, 65), sides=6, tilt=lean,
                   caps=(False, True))
        # each pencil keeps its own origin on its axis for the lean to be the same for all
    for k in range(5):
        y = 1.8 + k * 2.6
        p.box((3.4, y, 4.2), (12.6, y + 0.6, 4.8), plain(MATCH_WOOD, 0.08, 66 + k), rotation=(lean, 0, 0), origin=origin)
        for x in (4.2, 11.8):
            p.box((x - 0.95, y - 0.25, 3.95), (x + 0.95, y + 0.85, 5.05), plain(rgb("#efe3c8"), 0.1, 70 + k),
                  rotation=(lean, 0, 0), origin=origin)
    p.solid((3.2, 0, 0.5), (12.8, 15, 5.5))
    return p


def leaf(ctx):
    u, v = face_uv(ctx)
    # an oval leaf from its stalk (u = 0) to its tip
    half = math.sin(math.pi * min(1.0, u)) * 0.5 * (1 - 0.25 * u)
    if abs(v - 0.5) > half:
        return CLEAR
    if abs(v - 0.5) < 0.05:
        return shade(LEAF, 1.25)
    return mix(LEAF, LEAF_DARK, abs(v - 0.5) * 1.6 + noise(ctx.i, ctx.j, 0, 75) * 0.2)


def sprig():
    p = Piece("sprig", "Brin de feuilles", "Leafy Sprig", sound="grass", collides=False)
    stem = plain(rgb("#5d7a2a"), 0.08, 76)
    p.box((7.8, 0, 7.8), (8.3, 11, 8.3), stem, rotation=(6, 0, -5), origin=(8, 0, 8))
    for k, (y, yaw, size) in enumerate(((2.5, 20, 4.5), (4.5, 150, 5), (6.5, 260, 4.8), (8.5, 60, 4.2), (10.2, 200, 3.4))):
        p.plane(1, y, 8, 8 + size, 8 - size * 0.32, 8 + size * 0.32, leaf, ("up", "down"),
                rotation=(0, yaw, -28), origin=(8, y, 8))
    return p


def chestnut_burr():
    p = Piece("chestnut_burr", "Bogue de châtaigne", "Chestnut Burr", sound="grass")
    cx, cy, cz = 9, 2.4, 7
    p.ball(cx, cy, cz, 2.4, plain(rgb("#2c2a2f"), 0.12, 77), sides=10)
    spike = plain(rgb("#56525e"), 0.1, 78)
    tip = plain(rgb("#e3ddd0"), 0.05, 79)
    rng = random.Random(80)
    for k in range(22):
        yaw, pitch = rng.uniform(0, 360), rng.uniform(-75, 80)
        p.box((cx - 0.25, cy + 1.9, cz - 0.25), (cx + 0.25, cy + 3.3, cz + 0.25), spike,
              rotation=(pitch, yaw, 0), origin=(cx, cy, cz))
        p.box((cx - 0.15, cy + 3.3, cz - 0.15), (cx + 0.15, cy + 4.2, cz + 0.15), tip,
              rotation=(pitch, yaw, 0), origin=(cx, cy, cz))
    return p


def book_cover(ctx):
    """The cover of the book of Kerubim: red, its cream label with his name, a paw print, green drips below."""
    u, v = face_uv(ctx)
    red = rgb("#b5372b")
    if 0.15 < u < 0.85 and 0.2 < v < 0.42:
        if text(FONT3, "KERUBIM", u, v, (0.2, 0.25, 0.8, 0.37), gap=0.35):
            return rgb("#7a4a2a")
        return rgb("#efe0bd")
    for pu, pv, r in ((0.5, 0.62, 0.07), (0.41, 0.53, 0.03), (0.47, 0.5, 0.03), (0.53, 0.5, 0.03), (0.59, 0.53, 0.03)):
        if math.hypot(u - pu, (v - pv) * 1.3) < r:
            return rgb("#efe0bd")
    drip = 0.88 - 0.06 * (1 + math.sin(u * 23)) - (0.08 if (u * 7) % 1 < 0.15 else 0)
    if v > drip:
        return mix(rgb("#7a9a2c"), rgb("#4f6e1f"), noise(ctx.i, ctx.j, 0, 81))
    if min(u, v, 1 - u, 1 - v) < 0.04:
        return shade(red, 0.75)
    return shade(red, 0.95 + noise(ctx.i, ctx.j, 0, 82) * 0.1)


def book_pages(ctx):
    return rgb("#efe3c4") if ctx.j % 2 else rgb("#d9cba6")


def kerubim_book():
    p = Piece("kerubim_book", "Livre de Kerubim", "Kerubim's Book", sound="wool")
    cover = per_face(south=book_cover, north=plain(rgb("#9c2f25"), 0.06, 83), up=book_pages, east=book_pages,
                     west=plain(rgb("#7d241c"), 0.06, 84), down=book_pages)
    p.box((2, 0, 1), (14, 15.5, 4), cover, rotation=(-8, 0, 0), origin=(8, 0, 4))
    p.solid((2, 0, 0), (14, 15.4, 4.2))
    return p


def book_cover_texture(image_size=16):
    """The cover of an open book, 16x16: red, a darker edge, a cream label and the paw print of Kerubim."""
    red, label, paw = rgb("#b5372b"), rgb("#efe0bd"), rgb("#7a4a2a")
    img = Image.new("RGBA", (image_size, image_size))
    px = img.load()
    for j in range(16):
        for i in range(16):
            color = shade(red, 0.95 + noise(i, j, 0, 91) * 0.1)
            if min(i, j, 15 - i, 15 - j) == 0:
                color = shade(red, 0.72)
            elif 4 <= i <= 11 and 4 <= j <= 10:
                color = shade(label, 0.82) if i in (4, 11) or j in (4, 10) else label
                if (i, j) in ((6, 6), (7, 5), (8, 5), (9, 6)) or 7 <= i <= 8 and 7 <= j <= 8:
                    color = paw
            px[i, j] = color
    return img


def book_page_texture():
    """A page of the book, 16x16: cream, its lines of text, a small drawing."""
    ink = rgb("#8a7558")
    img = Image.new("RGBA", (16, 16))
    px = img.load()
    for j in range(16):
        for i in range(16):
            color = mix(PAPER, rgb("#dccfa8"), noise(i, j, 0, 92) * 0.5)
            if 2 <= i <= 13 and j in (2, 4, 6, 12) and (i * 7 + j * 5) % 6:
                color = ink
            elif 5 <= i <= 10 and 8 <= j <= 10:
                color = rgb("#a9543f") if (i, j) in ((6, 9), (9, 9), (7, 8), (8, 8)) else shade(PAPER, 0.85)
            px[i, j] = color
    return img


def book_tent():
    """A book of Kerubim open face down: a tent of leather and pages, open to the east and the west, a tiny one stands
    under it, in the shade."""
    p = Piece("book_tent", "Livre ouvert en tente", "Open Book Tent", sound="wool")
    cover = Texture("cover", "book_tent_cover", book_cover_texture(), uv=[0, 0, 16, 16])
    page = Texture("page", "book_tent_page", book_page_texture(), uv=[0, 0, 16, 16])
    edge = Texture("edge", "dofuscraft:block/stripped_ash_log", uv=[0, 0, 1, 16])
    # each half leans on the other, their spines together on top
    foot, length, thick = 1.2, 12.0, 1.3
    lean = math.degrees(math.asin((8 - foot) / length))
    for side in (1, -1):
        z = foot if side == 1 else 16 - foot
        near, far = (z, z + 0.4) if side == 1 else (z - 0.4, z)
        out, inner = ("north", "south") if side == 1 else ("south", "north")
        p.box((1, 0, near), (15, length, far), {out: cover, inner: cover, "up": cover, "down": cover, "east": cover,
                                                "west": cover}, rotation=(side * lean, 0, 0), origin=(8, 0, z))
        near, far = (z + 0.4, z + thick) if side == 1 else (z - thick, z - 0.4)
        p.box((1.6, 0.5, near), (14.4, length - 0.9, far), {inner: page, out: page, "up": edge, "down": edge, "east": edge,
                                                            "west": edge}, rotation=(side * lean, 0, 0), origin=(8, 0, z))
    # its collision: steps along the two halves, open below in the middle
    slope = math.tan(math.radians(lean))
    top = length * math.cos(math.radians(lean))
    deep = thick / math.cos(math.radians(lean))
    steps = [k * top / 8 for k in range(9)]
    for y0, y1 in zip(steps, steps[1:]):
        z0, z1 = foot + y0 * slope - 0.1, min(8, foot + y1 * slope + deep - 0.4)
        p.solid((1, y0, z0), (15, y1, z1))
        p.solid((1, y0, 16 - z1), (15, y1, 16 - z0))
    p.particle = cover.id
    return p


def poster(ctx):
    """A wanted poster: torn paper, the drawing of an insect in a circle, lines of text."""
    u, v = face_uv(ctx)
    if ctx.face == "north":
        u = 1 - u
    edge = min(u, v, 1 - u, 1 - v)
    if edge < 0.05 + 0.04 * noise(ctx.i, ctx.j, 0, 85):
        return CLEAR
    ink = rgb("#3b2b22")
    d = math.hypot(u - 0.5, (v - 0.38) * 1.1)
    if abs(d - 0.22) < 0.025:
        return ink
    if d < 0.16 and (abs(u - 0.5) < 0.05 or math.hypot(u - 0.5, v - 0.3) < 0.06 or abs(v - 0.45 - abs(u - 0.5) * 0.6) < 0.025):
        return ink
    if 0.7 < v < 0.9 and 0.18 < u < 0.82 and (v * 18) % 1 < 0.35:
        return shade(ink, 1.6)
    return mix(PAPER, rgb("#d8c9a2"), noise(ctx.i, ctx.j, 0, 86) * 0.6)


def wanted_poster():
    p = Piece("wanted_poster", "Avis de recherche", "Wanted Poster", sound="wool", collides=False)
    p.plane(2, 0.25, 4, 12, 3.5, 13, poster, ("south",), rotation=(0, 0, 4), origin=(8, 8, 0.25))
    p.cylinder("z", (8, 12, 0), 0.9, 0.25, 0.9, plain(COPPER, 0.08, 87), cap=radial(COPPER_LIGHT, COPPER_DARK, 88),
               sides=10, caps=(False, True))
    return p


def mouse_hole():
    """A full block of chestnut planks (those of the attic), an arched hole at the bottom, along z: a tiny one goes
    through, nobody else. Its outside has the texture of the planks, the inside of its hole that of the ebony (almost
    black)."""
    p = Piece("mouse_hole", "Trou de souris", "Mouse Hole", sound="wood")
    planks = Texture("planks", "dofuscraft:block/chestnut_planks")
    dark = Texture("inside", "dofuscraft:block/ebony_planks")
    for frm, to in (((0, 0, 0), (5, 16, 16)), ((11, 0, 0), (16, 16, 16)), ((5, 8, 0), (11, 16, 16)),
                    ((5, 6.4, 0), (6, 8, 16)), ((10, 6.4, 0), (11, 8, 16)), ((6, 7.4, 0), (7, 8, 16)),
                    ((9, 7.4, 0), (10, 8, 16))):
        faces = {}
        for face in kit.FACES:
            outward = face in ("south", "east", "up")
            at = (to if outward else frm)[AXIS[face]]
            faces[face] = planks if at == (16 if outward else 0) else dark
        p.box(frm, to, faces, solid=True)
    p.particle = planks.id
    return p


PIECES = [
    nail_head, bottle_cap, bottle_cap_standing, matchbox, matches,
    lambda: pencil("pencil_green", "Crayon vert", "Green Pencil", rgb("#4e9a3c")),
    lambda: pencil("pencil_blue", "Crayon bleu", "Blue Pencil", rgb("#3f73b8"), z=6.0),
    lambda: pencil("pencil_yellow", "Crayon jaune", "Yellow Pencil", rgb("#e3b92e"), x0=3, x1=15, z=10.5),
    die, lambda: die("red_die", "Dé rouge", "Red Die", rgb("#c3342e"), rgb("#f3ece2"), rgb("#8e221d"), None),
    # their letters around: DOFUS, those of KERUBIM, of ECAFLIP, of KANKREBLATH
    lambda: letter_block("A", "DOFUS", rgb("#e7d4ab"), rgb("#7a4424")),
    lambda: letter_block("B", "ERUIM", rgb("#2f6492"), rgb("#efe0bd")),
    lambda: letter_block("P", "ECAFL", rgb("#93402a"), rgb("#efe0bd")),
    lambda: letter_block("K", "ANREB", rgb("#4a7f3b"), rgb("#efe0bd")),
    sewing_button, kama, kama_stack, stamps, playing_card, card_standing, card_tent, card_shelter, ruler, spool, marbles, ball,
    puzzle, puzzle_standing, gems, gear, magnifier, toy_rocket, pennant, pencil_ladder, sprig,
    chestnut_burr, kerubim_book, book_tent, wanted_poster, mouse_hole,
]


# --- the full blocks ------------------------------------------------------------------------------------------------

def image(size, color_at):
    """A square texture: color_at(u, v) with u, v in pixels of the block (0 to 16)."""
    img = Image.new("RGBA", (size, size))
    px = img.load()
    for j in range(size):
        for i in range(size):
            px[i, j] = tuple(color_at((i + 0.5) * 16 / size, (j + 0.5) * 16 / size))
    return img


def web_seal_at(u, v):
    """Thick cobweb: threads from several centers and their arcs, crossing."""
    for cu, cv, turn in ((3, 4, 0.0), (12, 11, 0.7), (13, 2, 1.9), (4, 13, 2.6), (8.5, 7.5, 1.1)):
        du, dv = u - cu, v - cv
        r, a = math.hypot(du, dv), math.atan2(dv, du) + turn
        spoke = (a / (2 * math.pi) * 10) % 1
        if r < 7.5 and (spoke < 0.035 * (4 / max(r, 1)) + 0.015 or abs((r * 0.9) % 1.6 - 0.8) < 0.06):
            return (238, 238, 232, 230)
    if noise(int(u * 4), int(v * 4), 0, 92) > 0.97:
        return (225, 225, 220, 160)
    return CLEAR


FULL_BLOCKS = {
    # name: (fr, en, faces: {face or "all": color_at}, sound)
    "web_seal": ("Sceau de toile", "Web Seal", {"all": web_seal_at}, "wool"),
}


# --- export ---------------------------------------------------------------------------------------------------------

OPPOSITE = {"north": "south", "south": "north", "east": "west", "west": "east", "up": "down", "down": "up"}
AXIS = {"north": 2, "south": 2, "east": 0, "west": 0, "up": 1, "down": 1}


def plane_of(cube, face):
    axis = AXIS[face]
    return axis, (cube.to if face in ("south", "east", "up") else cube.frm)[axis]


def is_flat(cube):
    return any(abs(t - f) < 1e-6 for f, t in zip(cube.frm, cube.to))


def hidden(cube, face, cubes):
    """Whether another unturned cube lies against the whole face (the face of an unturned cube)."""
    if any(cube.rotation) or is_flat(cube):
        return False
    axis, at = plane_of(cube, face)
    others = [a for a in range(3) if a != axis]
    for other in cubes:
        if other is cube or any(other.rotation) or is_flat(other):
            continue
        other_axis, other_at = plane_of(other, OPPOSITE[face])
        if other_axis == axis and abs(other_at - at) < 1e-6 and all(
                other.frm[a] <= cube.frm[a] + 1e-6 and other.to[a] >= cube.to[a] - 1e-6 for a in others):
            return True
    return False


def faces_of(piece, cube):
    """The faces drawn: those given for a plane, the ones not hidden for a cube (none of a flat cube's sides)."""
    if id(cube) in piece.only:
        return piece.only[id(cube)]
    faces = []
    for face in kit.FACES:
        w, h = kit.face_size_units(cube, face)
        if w < 1e-6 or h < 1e-6:
            continue
        faces.append(face)
    return faces


def paint_face(image_array, cube, face, uv):
    """Paints the rectangle of a face (both sides of a flat plane are painted, unlike for GeckoLib)."""
    u, v, w, h = uv
    rot = kit.euler_matrix(*cube.rotation)
    origin = np.array(cube.origin)
    a, b, c = (np.array(p) for p in kit.face_corners(cube.frm, cube.to, face))
    normal = rot @ np.array(kit.NORMALS[face], dtype=float)
    paint = cube.material_for(face)
    for j in range(h):
        for i in range(w):
            local = a + (b - a) * ((i + 0.5) / w) + (c - a) * ((j + 0.5) / h)
            ctx = kit.TexelContext(cube, face, local, rot @ (local - origin) + origin, normal, i, j, w, h)
            image_array[v + j, u + i] = paint(ctx)


def own_textures(piece):
    """The Textures of the faces that have their own, each once, in order."""
    found = {}
    for cube in piece.model.cubes():
        for face in faces_of(piece, cube):
            texture = own_texture(cube, face)
            if texture is not None:
                found.setdefault(texture.id, texture)
    return list(found.values())


def auto_uv(cube, face):
    """Where the face is on its block, as Minecraft maps a face with no uv: u0, v0, u1, v1 in pixels."""
    (fx, fy, fz), (tx, ty, tz) = cube.frm, cube.to
    return {
        "north": (16 - tx, 16 - ty, 16 - fx, 16 - fy), "south": (fx, 16 - ty, tx, 16 - fy),
        "east": (16 - tz, 16 - ty, 16 - fz, 16 - fy), "west": (fz, 16 - ty, tz, 16 - fy),
        "up": (fx, fz, tx, tz), "down": (fx, 16 - tz, tx, 16 - fz),
    }[face]


def pack(piece):
    """Packs the faces painted in the smallest square texture holding them and paints them (none if they all have a
    texture of their own). Returns {(cube, face): uv}."""
    cubes = piece.model.cubes()
    rects = []
    for cube in cubes:
        for face in faces_of(piece, cube):
            if own_texture(cube, face) is not None or hidden(cube, face, cubes):
                continue
            wu, hu = kit.face_size_units(cube, face)
            rects.append((cube, face, max(1, math.ceil(wu * TEXELS - 1e-6)), max(1, math.ceil(hu * TEXELS - 1e-6))))
    rects.sort(key=lambda r: (-r[3], -r[2]))
    places, size = {}, 0
    if rects:
        for size in (16, 32, 64, 128, 256, 512, 1024):
            x = y = shelf = 0
            places = {}
            for cube, face, w, h in rects:
                if x + w > size:
                    x, y, shelf = 0, y + shelf, 0
                places[(id(cube), face)] = (x, y, w, h)
                x += w
                shelf = max(shelf, h)
            if y + shelf <= size:
                break
        array = np.zeros((size, size, 4), dtype=np.uint8)
        for cube, face, w, h in rects:
            paint_face(array, cube, face, places[(id(cube), face)])
        piece.texture = Image.fromarray(array, "RGBA")
    else:
        piece.texture = None
    piece.size = size
    # for the preview (model_kit.render): the packed texture, the textures of their own on its right, 16 pixels each
    owns = own_textures(piece)
    sheet = Image.new("RGBA", (size + 16 * len(owns), max(size, 16)))
    if piece.texture is not None:
        sheet.paste(piece.texture, (0, 0))
    spots = {}
    for k, texture in enumerate(owns):
        sheet.paste(texture.picture(), (size + 16 * k, 0))
        spots[texture.id] = size + 16 * k
    for cube in cubes:
        cube.uvs = {}
        for face in kit.FACES:
            texture = own_texture(cube, face)
            if texture is not None and face in faces_of(piece, cube) and not hidden(cube, face, cubes):
                u0, v0, u1, v1 = texture.uv or auto_uv(cube, face)
                cube.uvs[face] = (spots[texture.id] + u0, v0, u1 - u0, v1 - v0)
            else:
                cube.uvs[face] = places.get((id(cube), face), (0, 0, 0, 0))
    piece.preview = sheet
    return places


def number(value):
    value = round(float(value), 4)
    return int(value) if value == int(value) else value


def bounds(piece):
    """The box holding the whole model (its cubes turned), in pixels."""
    points = []
    for cube in piece.model.cubes():
        rot = kit.euler_matrix(*cube.rotation)
        origin = np.array(cube.origin)
        for x in (cube.frm[0], cube.to[0]):
            for y in (cube.frm[1], cube.to[1]):
                for z in (cube.frm[2], cube.to[2]):
                    points.append(rot @ (np.array((x, y, z)) - origin) + origin)
    points = np.array(points)
    return points.min(axis=0), points.max(axis=0)


def display(piece):
    """How its item looks: in the inventory, on the ground and in a frame, scaled up to fill as much as a block."""
    low, high = bounds(piece)
    size = max(high - low)
    scale = min(1.0, 0.95 * 16 / max(size, 1)) * 0.625
    center = (low + high) / 2 - 8

    def transform(rotation, scale_value):
        rx, ry, rz = (math.radians(a) for a in rotation)
        mx = np.array([[1, 0, 0], [0, math.cos(rx), -math.sin(rx)], [0, math.sin(rx), math.cos(rx)]])
        my = np.array([[math.cos(ry), 0, math.sin(ry)], [0, 1, 0], [-math.sin(ry), 0, math.cos(ry)]])
        mz = np.array([[math.cos(rz), -math.sin(rz), 0], [math.sin(rz), math.cos(rz), 0], [0, 0, 1]])
        moved = -(mx @ my @ mz) @ (center * scale_value)
        return {"rotation": list(rotation), "translation": [number(max(-80, min(80, t))) for t in moved],
                "scale": [number(scale_value)] * 3}

    return {
        "gui": transform((30, 225, 0), scale),
        "ground": transform((0, 0, 0), scale * 0.5),
        "fixed": transform((0, 0, 0), scale * 0.8),
        "thirdperson_righthand": transform((75, 45, 0), scale * 0.6),
        "firstperson_righthand": transform((0, 45, 0), scale * 0.64),
    }


def block_model(piece, places):
    elements = []
    cubes = piece.model.cubes()
    for cube in cubes:
        faces = {}
        for face in faces_of(piece, cube):
            texture = own_texture(cube, face)
            if texture is not None:
                if hidden(cube, face, cubes):
                    continue
                entry = ({"uv": texture.uv} if texture.uv else {}) | {"texture": f"#{texture.key}"}
            else:
                key = (id(cube), face)
                if key not in places:
                    continue
                u, v, w, h = places[key]
                entry = {"uv": [number(c * 16 / piece.size) for c in (u, v, u + w, v + h)], "texture": "#all"}
            axis, at = plane_of(cube, face)
            if not any(cube.rotation) and not is_flat(cube) and at in (0, 16) and (at == 16) == (face in ("south", "east", "up")):
                entry["cullface"] = face
            faces[face] = entry
        if not faces:
            continue
        element = {"from": [number(c) for c in cube.frm], "to": [number(c) for c in cube.to]}
        if any(cube.rotation):
            rx, ry, rz = cube.rotation
            element["rotation"] = {"origin": [number(c) for c in cube.origin], "x": number(rx), "y": number(ry),
                                   "z": number(rz)}
        element["faces"] = faces
        elements.append(element)
    textures = {"all": f"dofuscraft:block/{piece.name}"} if piece.texture is not None else {}
    textures |= {texture.key: texture.id for texture in own_textures(piece)}
    textures["particle"] = piece.particle or f"dofuscraft:block/{piece.name}"
    return {
        "ambientocclusion": False,
        "textures": textures,
        "elements": elements,
        "display": display(piece),
    }


def write_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2) + "\n", "utf-8", newline="\n")


def loot(name):
    return {"type": "minecraft:block", "pools": [{"rolls": 1, "entries": [{"type": "minecraft:item", "name": f"dofuscraft:{name}"}],
                                                   "conditions": [{"condition": "minecraft:survives_explosion"}]}],
            "random_sequence": f"dofuscraft:blocks/{name}"}


def export_piece(piece):
    places = pack(piece)
    if piece.texture is not None:
        piece.texture.save(BLOCK_TEXTURES / f"{piece.name}.png")
    for texture in own_textures(piece):
        if texture.image is not None:
            texture.image.save(BLOCK_TEXTURES / f"{texture.name}.png")
    write_json(ASSETS / f"models/block/{piece.name}.json", block_model(piece, places))
    model = f"dofuscraft:block/{piece.name}"
    write_json(ASSETS / f"blockstates/{piece.name}.json", {"variants": {
        f"facing={facing}": {"model": model} | ({"y": y} if y else {})
        for facing, y in (("north", 0), ("east", 90), ("south", 180), ("west", 270))}})
    write_json(ASSETS / f"items/{piece.name}.json", {"model": {"type": "minecraft:model", "model": model}})
    write_json(LOOT / f"{piece.name}.json", loot(piece.name))


def export_full_block(name, faces):
    textures = {}
    for face, color_at in faces.items():
        texture = name if face == "all" else f"{name}_{face}"
        image(64, color_at).save(BLOCK_TEXTURES / f"{texture}.png")
        textures[face] = f"dofuscraft:block/{texture}"
    if "all" in textures:
        model = {"parent": "minecraft:block/cube_all", "textures": {"all": textures["all"]}}
    else:
        model = {"parent": "minecraft:block/cube", "textures": textures | {"particle": textures["north"]}}
    write_json(ASSETS / f"models/block/{name}.json", model)
    write_json(ASSETS / f"blockstates/{name}.json", {"variants": {"": {"model": f"dofuscraft:block/{name}"}}})
    write_json(ASSETS / f"items/{name}.json", {"model": {"type": "minecraft:model", "model": f"dofuscraft:block/{name}"}})
    if name != "web_seal":
        write_json(LOOT / f"{name}.json", loot(name))


SOUNDS = {"wood": "WOOD", "metal": "METAL", "bone": "BONE_BLOCK", "wool": "WOOL", "glass": "GLASS",
          "amethyst": "AMETHYST_CLUSTER", "grass": "GRASS"}


def write_java(pieces):
    lines = [
        "package com.dofuscraft.block;",
        "",
        "import net.minecraft.world.level.block.SoundType;",
        "",
        "/**",
        " * The small objects of the attic of Kerubim, in the Cache de Kankreblath: their names, their sounds, and",
        " * their collision boxes in pixels as they face north (see CacheDecorBlock). Their models are drawn by",
        " * tools/models/cache_decor.py, which writes this file too: change them there and run it again.",
        " */",
        "public enum CacheDecor {",
    ]
    entries = []
    for piece in pieces:
        boxes = ", ".join("{" + ", ".join(str(number(c)) for c in box) + "}" for box in piece.solids)
        entries.append(f"    {piece.name.upper()}(\"{piece.name}\", SoundType.{SOUNDS[piece.sound]}, "
                       f"{str(piece.collides).lower()}, new double[][]{{{boxes}}})")
    lines.append(",\n".join(entries) + ";")
    lines += [
        "",
        "    /** Its id, in the namespace of the mod. */",
        "    public final String id;",
        "    public final SoundType sound;",
        "    /** Whether it stops what moves (the tiny ones), else one goes through it. */",
        "    public final boolean collides;",
        "    /** Its collision boxes facing north: x, y, z from, x, y, z to, in pixels. */",
        "    final double[][] boxes;",
        "",
        "    CacheDecor(String id, SoundType sound, boolean collides, double[][] boxes) {",
        "        this.id = id;",
        "        this.sound = sound;",
        "        this.collides = collides;",
        "        this.boxes = boxes;",
        "    }",
        "}",
        "",
    ]
    JAVA.write_text("\n".join(lines), "utf-8", newline="\n")


def lang(pieces):
    fr, en = {}, {}
    for piece in pieces:
        fr[f"block.dofuscraft.{piece.name}"] = piece.fr
        en[f"block.dofuscraft.{piece.name}"] = piece.en
    for name, (f, e, _, _) in FULL_BLOCKS.items():
        fr[f"block.dofuscraft.{name}"] = f
        en[f"block.dofuscraft.{name}"] = e
    return {"fr_fr": fr, "en_us": en}


def preview(pieces, out):
    images, labels = [], []
    for piece in pieces:
        img = kit.render(piece.model, azimuth=150, elevation=30, scale=12, ground=False, cull=True,
                         texture=piece.preview)
        images.append(img)
        labels.append(piece.name)
    kit.sheet(images, columns=8, labels=labels).save(out)
    print("preview:", out)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--preview")
    parser.add_argument("--lang")
    parser.add_argument("--only", help="names of the pieces to make, separated by commas")
    args = parser.parse_args()
    pieces = [make() for make in PIECES]
    names = set(args.only.split(",")) if args.only else None
    for piece in pieces:
        if names is None or piece.name in names:
            export_piece(piece)
            owns = own_textures(piece)
            print(f"{piece.name}: {len(piece.model.cubes())} elements"
                  + (f", texture {piece.size}x{piece.size}" if piece.texture is not None else "")
                  + (f", {len(owns)} textures of their own" if owns else ""))
    if names is None:
        for name, (_, _, faces, _) in FULL_BLOCKS.items():
            export_full_block(name, faces)
        write_java(pieces)
    if args.lang:
        Path(args.lang).write_text(json.dumps(lang(pieces), indent=2, ensure_ascii=False), "utf-8")
    if args.preview:
        preview([p for p in pieces if names is None or p.name in names], args.preview)


if __name__ == "__main__":
    main()
