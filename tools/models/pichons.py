"""
The five snappers of the mod (Pichons of Dofus 3, monsters 920 to 924), made after the Dofus 3 sprites: round fish
standing on two little legs, big bulging eyes, fins cut out of flat planes. Amphibious: they walk and swim.
- brown_snapper (Pichon Orange, bone 4897): a lionfish, red with dark spots, spiky yellow fins, a mouth like a ring;
- blue_snapper (Pichon Bleu, 4896): a swordfish, a tall sail on its back, orange eyes, its long sword;
- white_snapper (Pichon Blanc, 4895): a beluga, a big dome with a blowhole, toothy grin, four flippers and a fluke;
- green_snapper (Pichon Vert, 4898): an anglerfish, fangs, its glowing lure (and nodules) in a glowmask;
- kloon_snapper (Pichon Kloune, 4894): a goldfish, cream patches on red, big pouting lips, frilly fins.

Writes, for each (all of them, or the ones named):
- src/client/resources/assets/dofuscraft/geckolib/models/<name>.geo.json
- src/client/resources/assets/dofuscraft/textures/entity/mob/<name>.png (and <name>_glowmask.png for what glows)
- src/client/resources/assets/dofuscraft/geckolib/animations/<name>.animation.json: idle, walk, run, swim, attack
  (its attack spell) and cast (its zone spell); dive and emerge for the white one
- <models folder>/<name>.bbmodel and .png, to edit it in Blockbench (not overwritten without --force)
- previews in --preview <folder>

Run with: python tools/models/pichons.py [names] [--models E:/Desktop/dofuscraft_models] [--preview <folder>]
[--no-export] [--force]. Needs numpy and Pillow.
"""
import argparse
import math
from pathlib import Path

import numpy as np
from PIL import Image

import gobball_family as fam
import model_kit as kit
from gobball_family import ASSETS, CLEAR, I, O, S, cell, mix, noise, rgb

fam.SPRITES = Path("E:/Desktop/dofus-tools/monstres/pichons")


# --- shapes -------------------------------------------------------------------------------------------------------

def rounded(model, bone, center, size, material, power=2.4, name="body", **params):
    """A round body: the texels of a superellipsoid of this size (whole texels; power 2 is an ellipsoid, higher is
    boxier), centered at `center`, made of the centered boxes reaching its corners: one per step of its surface in an
    octant, overlapping. Returns the boxes as (from, to)."""
    half = [s / 2 for s in size]

    def offsets(n):
        # the distance of the outer texel of each level from the center: level a covers a texels on each side
        return [a - 0.5 if n % 2 == 0 else a - 1 for a in range(1, (n + 1) // 2 + 1)]

    levels = [offsets(n) for n in size]

    def inside(a, b, c):
        # the texel at the corner of the levels, its center
        point = (levels[0][a], levels[1][b], levels[2][c])
        return sum((abs(p) / h) ** power for p, h in zip(point, half)) <= 1.0

    top = {}
    for a in range(len(levels[0])):
        for b in range(len(levels[1])):
            c = len(levels[2]) - 1
            while c >= 0 and not inside(a, b, c):
                c -= 1
            top[(a, b)] = c
    boxes = []
    for (a, b), c in top.items():
        if c < 0 or top.get((a + 1, b), -1) >= c or top.get((a, b + 1), -1) >= c:
            continue
        extent = [levels[0][a] + 0.5, levels[1][b] + 0.5, levels[2][c] + 0.5]
        frm = tuple(m - e for m, e in zip(center, extent))
        to = tuple(m + e for m, e in zip(center, extent))
        model.cube(bone, frm, to, material, name=name, **params)
        boxes.append((frm, to))
    return boxes


def plane(model, bone, frm, to, material, name, rotation=(0, 0, 0), origin=None, **params):
    return model.cube(bone, frm, to, material, rotation=rotation, origin=origin, name=name, **params)


# --- materials ----------------------------------------------------------------------------------------------------

def skin(p, seed=3, belly=None, spots=0.0, spot_size=2, stripes=None, patches=0.0):
    """The skin of a fish: lit on top, its belly paler below the height `belly` (or the cube param), dark below.
    spots: share of dark spots; stripes: (period along z, from height, to height) of dark bands; patches: share of
    big pale patches with a dark edge (the goldfish)."""

    def paint(ctx):
        x, y, z = cell(ctx)
        fine = noise(x, y, z, seed)
        color = p["skin"]
        if ctx.normal[1] > 0.5:
            color = p["skin_light"] if fine > 0.35 else p["skin"]
        under = ctx.cube.params.get("belly", belly)
        if under is not None and y < under and ctx.normal[1] < 0.5:
            color = p["belly"]
        if ctx.normal[1] < -0.5:
            color = p["belly_dark"]
        if stripes and ctx.normal[1] <= 0.5 and stripes[1] <= y < stripes[2] and (z + 64) % stripes[0] == 0:
            color = p["stripe"]
        if spots and ctx.normal[1] > -0.5 and noise(x // spot_size, y // spot_size, z // spot_size, seed + 1) < spots:
            color = p["spot"]
        if patches and ctx.normal[1] > -0.5:
            value = noise(x // 4, y // 4, z // 4, seed + 2)
            near = min(noise((x + dx) // 4, (y + dy) // 4, (z + dz) // 4, seed + 2)
                       for dx, dy, dz in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)))
            if value < patches and y > 7:
                color = p["patch_light"] if ctx.normal[1] > 0.5 or fine > 0.6 else p["patch"]
            elif near < patches and y > 7:
                color = p["patch_edge"]
        if fine > 0.93 and color in (p["skin"], p["skin_light"]):
            color = p["skin_shade"]
        return color

    return paint


def eyeball(p, look, pupil=36, iris=None, shine=16):
    """A round eye on a cube: white, the pupil (and the iris) where it looks, a shine above the pupil. look: where
    it looks, in the model; pupil, iris, shine: angular radii in degrees."""
    look = np.array(look, dtype=float)
    look /= np.linalg.norm(look)
    glint = look + np.array([0.15 * np.sign(look[0]), 0.75, 0.25])
    glint /= np.linalg.norm(glint)

    def paint(ctx):
        c = ctx.cube
        center = (np.array(c.frm) + np.array(c.to)) / 2
        d = ctx.local - center
        d /= np.linalg.norm(d)
        angle = math.degrees(math.acos(max(-1.0, min(1.0, float(d @ look)))))
        if math.degrees(math.acos(max(-1.0, min(1.0, float(d @ glint))))) < shine and angle < (iris or pupil) + 18:
            return p["eye_shine"]
        if angle < pupil:
            return p["pupil"]
        if iris and angle < iris:
            return p["iris"]
        if d[1] < -0.5:
            return p["eye_shade"]
        return p["eye_white"]

    return paint


def ring_mouth(p, center, inner=1.3):
    """Thick lips around a round dark hole, seen from the front (the lionfish): `center` (x, y) of the hole."""

    def paint(ctx):
        x, y = ctx.model[0] - center[0], ctx.model[1] - center[1]
        if ctx.face == "north":
            r = math.hypot(x, y)
            if r < inner:
                return p["mouth"]
            if r < inner + 0.8:
                return p["lip_dark"]
            return p["lip_light"] if y > 0.5 else p["lip"]
        if ctx.face == "up":
            return p["lip_light"]
        if ctx.face == "down":
            return p["lip_dark"]
        return p["lip"] if y > -1 else p["lip_dark"]

    return paint


def lips(p, upper):
    """A pouting lip of the goldfish: lit on its top, the dark of the mouth on the side facing the other lip."""

    def paint(ctx):
        inner = "down" if upper else "up"
        if ctx.face == inner:
            return p["mouth"]
        if ctx.face == ("up" if upper else "down"):
            return p["lip_light"] if upper else p["lip_dark"]
        if ctx.face == "north" and ctx.j == (ctx.h - 1 if upper else 0):
            return p["lip_dark"] if upper else p["lip"]
        return p["lip"] if upper else p["lip_light"]

    return paint


def teeth(p, gap=1):
    """A row of square teeth cut out of one cube, one texel wide, `gap` texels apart."""

    def paint(ctx):
        u = int(math.floor(ctx.model[0] - ctx.cube.frm[0]))
        if u % (gap + 1) != 0:
            return CLEAR
        if ctx.face == "down" or (ctx.face not in ("up", "down") and ctx.j == ctx.h - 1):
            return p["tooth_shadow"]
        return p["tooth"]

    return paint


def fin(p, spikes, along, height, from_low=True, web=0.6, lobes=False):
    """A fin cut out of a flat plane: spikes leaving its base (the low or the high side of the `height` axis, 0 1 2
    for x y z), each (position on the `along` axis from the start of the plane, length, half width at its base, lean
    in degrees towards +along), and a web between them up to `web` of their length; rounded lobes instead of
    pointed spikes with `lobes`. Colors fin_rib, fin_tip, fin_web, fin_web_dark of the palette."""

    def rib(a, h):
        for position, length, half, lean in spikes:
            r = math.radians(lean)
            da = a - position
            t = (da * math.sin(r) + h * math.cos(r)) / length
            across = da * math.cos(r) - h * math.sin(r)
            if not 0 <= t <= 1:
                continue
            width = half * (4 * t * (1 - t) + (1 - t) ** 2) ** 0.6 if lobes else half * (1 - t) ** 0.8
            if abs(across) <= width + 0.3:
                return t
        return None

    # the web: under the line through the points of the spikes at `web` of their length, between the first and last
    points = sorted((position + math.sin(math.radians(lean)) * length * web, math.cos(math.radians(lean)) * length * web)
                    for position, length, half, lean in spikes)

    def in_web(a, h):
        if h < 0 or not points or a < points[0][0] - 0.5 or a > points[-1][0] + 0.5:
            return False
        for (a0, h0), (a1, h1) in zip(points, points[1:]):
            if a0 <= a <= a1:
                return h <= h0 + (h1 - h0) * ((a - a0) / (a1 - a0) if a1 > a0 else 0)
        return h <= max(h for _, h in points)

    def paint(ctx):
        c = ctx.cube
        a = ctx.local[along] - c.frm[along]
        h = ctx.local[height] - c.frm[height] if from_low else c.to[height] - ctx.local[height]
        t = rib(a, h)
        if t is not None:
            return p["fin_tip"] if t > 0.65 else p["fin_rib"]
        if in_web(a, h):
            return p["fin_web_dark"] if h < 1 else p["fin_web"]
        return CLEAR

    return paint


def leg(p):
    """A little leg, its foot darker."""

    def paint(ctx):
        x, y, z = cell(ctx)
        if ctx.face == "down" or y == 0:
            return p["leg_dark"]
        return p["leg"] if noise(x, y, z, 4) > 0.2 else p["leg_dark"]

    return paint


def solid(color):
    return lambda ctx: color


def glow(p):
    """What glows (the lure of the anglerfish): light in its middle, darker on its edges and below."""

    def paint(ctx):
        if ctx.face == "down":
            return p["glow_dark"]
        edge = ctx.i in (0, ctx.w - 1) or ctx.j in (0, ctx.h - 1)
        return p["glow"] if edge else p["glow_light"]

    return paint


def blowhole(p, skin_paint):
    """The skin, with the blowhole on its top: a dark ring around a darker hole."""

    def paint(ctx):
        if ctx.face == "up":
            x, z = ctx.model[0], ctx.model[2] - ctx.cube.params.get("hole_z", 0)
            r = max(abs(x), abs(z))
            if r < 1:
                return p["hole"]
            if r < 2:
                return p["hole_ring"]
        return skin_paint(ctx)

    return paint


# --- the five snappers --------------------------------------------------------------------------------------------

EYE = {"eye_white": rgb("#fbf7ee"), "eye_shade": rgb("#d9cfbd"), "pupil": rgb("#1d120c"), "eye_shine": rgb("#ffffff")}

BROWN = dict(EYE, **{
    "skin_light": rgb("#e4552a"), "skin": rgb("#c93c1c"), "skin_shade": rgb("#a92f16"), "spot": rgb("#8e2410"),
    "belly": rgb("#de6a32"), "belly_dark": rgb("#8a2a12"),
    "fin_rib": rgb("#f29a1c"), "fin_tip": rgb("#ffd04a"), "fin_web": rgb("#e4701c"), "fin_web_dark": rgb("#b8501a"),
    "lip_light": rgb("#ffd060"), "lip": rgb("#f3a52a"), "lip_dark": rgb("#c07418"), "mouth": rgb("#4a1a08"),
    "leg": rgb("#e8781c"), "leg_dark": rgb("#b8501a"),
})
BLUE = dict(EYE, **{
    "skin_light": rgb("#3f9de2"), "skin": rgb("#2a78c8"), "skin_shade": rgb("#215fa6"), "stripe": rgb("#184a8c"),
    "belly": rgb("#84c8f0"), "belly_dark": rgb("#2a64a0"),
    "fin_rib": rgb("#164a90"), "fin_tip": rgb("#62b6f2"), "fin_web": rgb("#2f88d8"), "fin_web_dark": rgb("#1d5aa0"),
    "sword_light": rgb("#64aeea"), "sword": rgb("#2f74c0"), "sword_dark": rgb("#1a4f8a"),
    "iris": rgb("#e0782a"), "leg": rgb("#2a70bc"), "leg_dark": rgb("#1a4f8a"),
})
WHITE = dict(EYE, **{
    "skin_light": rgb("#fdf6e2"), "skin": rgb("#efe3c3"), "skin_shade": rgb("#dccb9f"), "belly": rgb("#e3d2a6"),
    "belly_dark": rgb("#b9a47a"), "hole_ring": rgb("#8a7252"), "hole": rgb("#4a3a2a"),
    "fin_rib": rgb("#e3d2a6"), "fin_tip": rgb("#efe3c3"), "fin_web": rgb("#efe3c3"), "fin_web_dark": rgb("#cdb98c"),
    "tooth": rgb("#fffdf4"), "tooth_shadow": rgb("#d9ccaa"), "mouth": rgb("#7a5a40"),
    "leg": rgb("#e6d6ae"), "leg_dark": rgb("#c4ae80"), "pupil": rgb("#2a2018"),
})
GREEN = dict(EYE, **{
    "skin_light": rgb("#36b874"), "skin": rgb("#1f9a5e"), "skin_shade": rgb("#177c4b"), "spot": rgb("#2cae6a"),
    "belly": rgb("#6fcf86"), "belly_dark": rgb("#14603a"),
    "fin_rib": rgb("#9fd84a"), "fin_tip": rgb("#d6f56a"), "fin_web": rgb("#5fbf4a"), "fin_web_dark": rgb("#2f9a4a"),
    "stalk": rgb("#1f8a58"), "glow": rgb("#9ee82e"), "glow_light": rgb("#eaff9a"), "glow_dark": rgb("#6cc020"),
    "tooth": rgb("#f4efd0"), "tooth_shadow": rgb("#c8c09a"), "mouth": rgb("#3a1616"),
    "eye_white": rgb("#d5dacb"), "eye_shade": rgb("#a8b0a0"), "pupil": rgb("#2a3026"), "iris": rgb("#7d8a74"),
    "leg": rgb("#1f8a58"), "leg_dark": rgb("#14603a"),
})
KLOON = dict(EYE, **{
    "skin_light": rgb("#cf5a2a"), "skin": rgb("#b8421e"), "skin_shade": rgb("#963416"), "belly": rgb("#c8562a"),
    "belly_dark": rgb("#6e2410"), "patch": rgb("#f0cf86"), "patch_light": rgb("#fbe6b0"), "patch_edge": rgb("#6e2c10"),
    "fin_rib": rgb("#8a3016"), "fin_tip": rgb("#e07a3a"), "fin_web": rgb("#bb4a22"), "fin_web_dark": rgb("#8a3016"),
    "lip_light": rgb("#ffd468"), "lip": rgb("#f6b33a"), "lip_dark": rgb("#c8801a"), "mouth": rgb("#5a1a0a"),
    "leg": rgb("#a83a1a"), "leg_dark": rgb("#6e2410"),
})


def frame(name, body_pivot=(0, 5, 0)):
    """The bones all of them have: body (round, its face included), mouth, tail, a fin on each side, two legs."""
    model = kit.Model(name)
    root = model.bone(name, (0, 0, 0))
    body = model.bone("body", body_pivot, root)
    return model, root, body


def legs(model, body, p, x, top, z, width=2, depth=2):
    for bone_name, side in (("leg_left", -1), ("leg_right", 1)):
        bone = model.bone(bone_name, (side * x, top, z), body)
        model.cube(bone, (side * x - width / 2, 0, z - depth / 2), (side * x + width / 2, top, z + depth / 2), leg(p),
                   name=bone_name)


def eyes(model, bone, p, center, size, look=(0.35, 0.05, -1), **kw):
    """Two round eyes, the one given on the right (+x) and its mirror, looking at `look` (mirrored)."""
    for side in (1, -1):
        direction = (look[0] * side, look[1], look[2])
        rounded(model, bone, (center[0] * side, center[1], center[2]), (size, size, size), eyeball(p, direction, **kw),
                power=2.2, name="eye")


def side_fins(model, body, p, x, frm_yz, to_yz, spikes, turn=25, pivot=None, lobes=False):
    """A pectoral fin on each side, a vertical plane leaving the body at x, turned out by `turn` degrees: spikes along
    y, leaving its front edge (towards +z)."""
    (y0, z0), (y1, z1) = frm_yz, to_yz
    for bone_name, side in (("fin_left", -1), ("fin_right", 1)):
        origin = (side * x, (y0 + y1) / 2, z0)
        bone = model.bone(bone_name, pivot and (side * pivot[0], pivot[1], pivot[2]) or origin, body)
        plane(model, bone, (side * x, y0, z0), (side * x, y1, z1), fin(p, spikes, 1, 2, lobes=lobes), bone_name,
              rotation=(0, side * turn, 0), origin=origin)


def brown_snapper():
    p = BROWN
    model, root, body = frame("brown_snapper", (0, 6, 0))
    rounded(model, body, (0, 8, 0), (10, 10, 10), skin(p, belly=6, spots=0.14, spot_size=3), power=2.3)
    eyes(model, body, p, (4, 12, -4), 5, pupil=44)
    mouth = model.bone("mouth", (0, 7, -5), body)
    ring = ring_mouth(p, (0, 7))
    model.cube(mouth, (-3, 5, -7), (3, 9, -4), ring, name="mouth")
    model.cube(mouth, (-2, 4, -7), (2, 10, -4), ring, name="mouth")
    dorsal = model.bone("dorsal", (0, 12, 0), body)
    plane(model, dorsal, (0, 11, -3), (0, 20, 7),
          fin(p, [(1, 8, 1.6, -5), (3.3, 9, 1.6, 10), (5.6, 8.5, 1.6, 25), (7.6, 7, 1.5, 40), (9.3, 5, 1.3, 55)], 2, 1,
              web=0.7),
          "dorsal")
    side_fins(model, body, p, 4.5, (3, -1), (10, 6), [(3.5, 6, 1.5, -40), (3.5, 6.5, 1.6, -12), (3.5, 6.5, 1.6, 14),
                                                       (3.5, 6, 1.5, 42)], turn=35)
    tail = model.bone("tail", (0, 8, 4), body)
    plane(model, tail, (0, 2, 4), (0, 14, 11),
          fin(p, [(6, 7, 1.7, -50), (6, 7, 1.7, -18), (6, 7, 1.7, 16), (6, 7, 1.7, 48)], 1, 2, web=0.7), "tail")
    legs(model, body, p, 2.5, 4, -0.5)
    return model


def blue_snapper():
    p = BLUE
    model, root, body = frame("blue_snapper", (0, 6, 0))
    rounded(model, body, (0, 8, 0), (8, 10, 12), skin(p, belly=6, stripes=(3, 7, 13)), power=2.3)
    eyes(model, body, p, (4, 11, -5), 5, pupil=24, iris=48)
    mouth = model.bone("mouth", (0, 7, -6), body)
    sword = {f: (lambda ctx, f=f: p["sword_light"] if f == "up" else p["sword_dark"] if f == "down" else p["sword"])
             for f in kit.FACES}
    model.cube(mouth, (-1, 6, -16), (1, 8, -5), sword, name="sword")
    model.cube(mouth, (-0.5, 6.5, -19), (0.5, 7.5, -16), sword, name="sword_tip")
    dorsal = model.bone("dorsal", (0, 12, 0), body)
    plane(model, dorsal, (0, 11, -4), (0, 23, 7),
          fin(p, [(0.5, 11, 1.2, 5), (2.5, 12, 1.2, 15), (4.5, 11.5, 1.2, 25), (6.5, 10, 1.2, 35), (8.5, 7, 1.2, 45),
                  (10.5, 4, 1.1, 55)], 2, 1, web=0.95), "dorsal")
    side_fins(model, body, p, 3.5, (3, 0), (9, 5), [(3, 5, 1.4, -30), (3, 5.5, 1.4, 0), (3, 5, 1.4, 30)], turn=35)
    tail = model.bone("tail", (0, 8, 5), body)
    plane(model, tail, (0, 1, 5), (0, 15, 11),
          fin(p, [(7, 7.5, 1.5, -55), (7, 5.5, 1.2, -28), (7, 5.5, 1.2, 28), (7, 7.5, 1.5, 55)], 1, 2, web=0.5),
          "tail")
    legs(model, body, p, 2, 4, 0)
    return model


def white_snapper():
    p = WHITE
    model, root, body = frame("white_snapper", (0, 6, 0))
    paint = skin(p, belly=5, seed=9)
    rounded(model, body, (0, 12, 0), (14, 10, 14), blowhole(p, paint), power=2.2, name="dome", hole_z=1)
    rounded(model, body, (0, 6, -0.5), (10, 8, 11), paint, power=2.4)
    eyes(model, body, p, (5, 7, -5), 5, (0.5, 0, -1), pupil=26)
    mouth = model.bone("mouth", (0, 4, -5), body)
    model.cube(mouth, (-4, 2, -7), (4, 4, -3), {f: (solid(p["mouth"]) if f == "up" else paint) for f in kit.FACES},
               name="jaw")
    model.cube(body, (-4, 4, -7), (4, 6, -6), teeth(p), name="teeth")
    # four flippers flat on the ground, turned out, and a fluke at the back
    # (its root, from where it goes forward (front) or back, turned out)
    for bone_name, side, front, turn in (("leg_front_left", -1, True, 35), ("leg_front_right", 1, True, -35),
                                         ("leg_back_left", -1, False, -40), ("leg_back_right", 1, False, 40)):
        root_z = -2 if front else 2
        origin = (side * 3, 0.5, root_z)
        bone = model.bone(bone_name, origin, body)
        z0, z1 = (root_z - 7, root_z) if front else (root_z, root_z + 6)
        model.cube(bone, (side * 3 - 1.5, 0, z0), (side * 3 + 1.5, 1, z1), paint, rotation=(0, turn, 0),
                   origin=origin, name=bone_name)
    tail = model.bone("tail", (0, 3, 6), body)
    plane(model, tail, (-6, 3, 6), (6, 3, 14), fin(p, [(6, 7.5, 3, -58), (6, 7.5, 3, 58)], 0, 2, web=0.5, lobes=True),
          "tail", rotation=(-15, 0, 0), origin=(0, 3, 6))
    return model


def green_snapper():
    p = GREEN
    model, root, body = frame("green_snapper", (0, 6, 0))
    rounded(model, body, (0, 8, 0), (10, 10, 10), skin(p, belly=6, spots=0.15, spot_size=2, seed=5), power=2.3)
    eyes(model, body, p, (4, 11, -4), 5, pupil=28, iris=46)
    # the big lower jaw, its fangs up, and the ones of the upper jaw hanging
    mouth = model.bone("mouth", (0, 6, -3), body)
    jaw_paint = skin(p, belly=5, seed=5)
    model.cube(mouth, (-4, 3, -7), (4, 6, -2), {f: (solid(p["mouth"]) if f == "up" else jaw_paint) for f in kit.FACES},
               name="jaw")
    fang = teeth(p, gap=0)
    for x in (-4, -1, 3):
        model.cube(mouth, (x, 6, -7), (x + 1, 8, -6), fang, name="fang")
    for x in (-3, 2):
        model.cube(body, (x, 5, -6), (x + 1, 7, -5), fang, name="fang")
    # the lure: a stalk arching forward from the top of the head, its bulb glowing
    lure = model.bone("lure", (0, 12, -1), body)
    end = fam.chain(model, lure, (0, 12, -1), [(1, 4, 1, (-8, 0, 0), 0), (1, 4, 1, (-35, 0, 0), 0.3),
                                               (1, 4, 1, (-75, 0, 0), 0.3), (1, 4, 1, (-115, 0, 0), 0.3),
                                               (1, 3, 1, (-150, 0, 0), 0.3)], solid(p["stalk"]), "stalk")
    bulb = tuple(round(c * 2) / 2 for c in end)
    model.cube(lure, (bulb[0] - 1.5, bulb[1] - 2.5, bulb[2] - 1.5), (bulb[0] + 1.5, bulb[1] + 0.5, bulb[2] + 1.5),
               glow(p), name="bulb", glow=True)
    # glowing nodules on short stalks on its sides
    for side in (1, -1):
        for y, z in ((11, 0), (8, 2)):
            x = 5 if side == 1 else -6
            model.cube(body, (x, y, z), (x + 1, y + 1, z + 1), solid(p["stalk"]), name="nodule_stalk")
            xn = x + side
            model.cube(body, (xn, y, z), (xn + 1, y + 1, z + 1), glow(p), name="nodule", glow=True)
    side_fins(model, body, p, 4, (3, 0), (8, 5), [(2.5, 4.5, 1, -25), (2.5, 5, 1, 10), (2.5, 4.5, 1, 40)], turn=30)
    tail = model.bone("tail", (0, 8, 4), body)
    plane(model, tail, (0, 3, 4), (0, 13, 9), fin(p, [(5, 5, 1.6, -45), (5, 5, 1.6, 0), (5, 5, 1.6, 45)], 1, 2,
                                                  web=0.7), "tail")
    legs(model, body, p, 2.5, 4, 0)
    return model


def kloon_snapper():
    p = KLOON
    model, root, body = frame("kloon_snapper", (0, 6, 0))
    rounded(model, body, (0, 8.5, 0), (12, 11, 11), skin(p, belly=6, patches=0.33, seed=11), power=2.3)
    eyes(model, body, p, (4.5, 11.5, -4.5), 6, pupil=46, shine=18)
    model.cube(body, (-3, 7, -8), (3, 9, -5), lips(p, upper=True), name="upper_lip")
    mouth = model.bone("mouth", (0, 6, -5), body)
    model.cube(mouth, (-3, 5, -8), (3, 7, -5), lips(p, upper=False), name="lower_lip")
    dorsal = model.bone("dorsal", (0, 13, 0), body)
    plane(model, dorsal, (0, 12, -3), (0, 18, 6), fin(p, [(2, 5, 2.4, 15), (5.5, 5.5, 2.6, 35), (8, 3.5, 2, 60)],
                                                       2, 1, web=0.85, lobes=True), "dorsal")
    side_fins(model, body, p, 5, (3, -1), (9, 5), [(3, 5, 2.2, -25), (3, 5.5, 2.3, 20)], turn=35, lobes=True)
    tail = model.bone("tail", (0, 8.5, 5), body)
    plane(model, tail, (0, 2, 5), (0, 15, 12),
          fin(p, [(6.5, 7, 3, -45), (6.5, 6, 2.6, 0), (6.5, 7, 3, 45)], 1, 2, web=0.8, lobes=True), "tail")
    legs(model, body, p, 3, 4, -0.5)
    return model


# --- animations ---------------------------------------------------------------------------------------------------
# rotations like in Blockbench: +x lowers the front of a bone (a leg swings back), -x raises it; +z raises a fin on
# the right (+x) and lowers one on the left; positions: -z forward

def swing(length, amount, phase=0.0, axis=0, base=(0, 0, 0)):
    """Keyframes going from -amount to amount and back over `length`, half a period later with phase 0.5."""
    sign = -1 if phase == 0 else 1
    keys = []
    for k, t in enumerate((0, length / 2, length)):
        v = list(base)
        v[axis] += amount * sign * (1 if k % 2 == 0 else -1)
        keys.append((t, v, None if k == 0 else S))
    return keys


def has(model, name):
    return any(b.name == name for b in model.bones)


def locomotion(model, walk_length=0.4, run_length=0.28, swing_amount=35, run_swing=50, bounce=0.4, run_bounce=1.2,
               waddle=5, tail_wag=14, fin_flap=12, idle_length=3.0, flippers=False):
    """idle, walk (a waddle on its two legs, or a crawl on its four flippers), run (hops) and swim (legs tucked, the
    tail driving it), for the bones it has."""
    legs_ = ["leg_front_left", "leg_back_right", "leg_front_right", "leg_back_left"] if flippers \
        else ["leg_left", "leg_right"]
    phases = [0, 0, 0.5, 0.5] if flippers else [0, 0.5]
    L = idle_length
    idle = {"length": L, "loop": "loop", "bones": {
        "body": {"position": [(0, [0, 0, 0], None), (L / 2, [0, 0.3, 0], S), (L, [0, 0, 0], S)]},
        "tail": {"rotation": swing(L, 8, axis=1)},
        "fin_left": {"rotation": [(0, [0, 0, 0], None), (L / 6, [0, 0, -12], S), (L / 3, [0, 0, 0], S),
                                  (L / 2, [0, 0, -12], S), (2 * L / 3, [0, 0, 0], S)]},
        "fin_right": {"rotation": [(0, [0, 0, 0], None), (L / 6, [0, 0, 12], S), (L / 3, [0, 0, 0], S),
                                   (L / 2, [0, 0, 12], S), (2 * L / 3, [0, 0, 0], S)]},
        # a bubble: the mouth puckers now and then
        "mouth": {"scale": [(0, [1, 1, 1], None), (L * 0.6, [1, 1, 1], None), (L * 0.65, [1.15, 1.15, 1.1], S),
                            (L * 0.75, [1, 1, 1], S)]},
        "dorsal": {"rotation": swing(L, 3)},
        "lure": {"rotation": [(0, [0, 0, 0], None), (L / 4, [6, 0, 4], S), (L / 2, [0, 0, 0], S),
                              (3 * L / 4, [-4, 0, -4], S), (L, [0, 0, 0], S)]},
    }}
    h, q = walk_length / 2, walk_length / 4
    walk = {"length": walk_length, "loop": "loop", "sounds": [(0.0, "walk"), (h, "walk")], "bones": {
        "body": {"position": [(0, [0, 0, 0], None), (q, [0, bounce, 0], O), (h, [0, 0, 0], I),
                              (3 * q, [0, bounce, 0], O), (walk_length, [0, 0, 0], I)],
                 "rotation": swing(walk_length, waddle, axis=2)},
        "tail": {"rotation": swing(walk_length, tail_wag, axis=1)},
        "fin_left": {"rotation": swing(walk_length, fin_flap, axis=2)},
        "fin_right": {"rotation": swing(walk_length, fin_flap, 0.5, axis=2)},
        "lure": {"rotation": swing(walk_length, 5, 0.5)},
    }}
    for bone, phase in zip(legs_, phases):
        walk["bones"][bone] = {"rotation": swing(walk_length, swing_amount, phase)}
    h, q = run_length / 2, run_length / 4
    run = {"length": run_length, "loop": "loop", "sounds": [(0.0, "run"), (h, "run")], "bones": {
        "body": {"position": [(0, [0, 0, 0], None), (q, [0, run_bounce, 0], O), (h, [0, 0, 0], I),
                              (3 * q, [0, run_bounce, 0], O), (run_length, [0, 0, 0], I)],
                 "rotation": [(0, [6, 0, waddle / 2], None), (h, [6, 0, -waddle / 2], S),
                              (run_length, [6, 0, waddle / 2], S)]},
        "tail": {"rotation": swing(run_length, tail_wag * 1.5, axis=1)},
        "fin_left": {"rotation": swing(run_length, fin_flap * 2, axis=2)},
        "fin_right": {"rotation": swing(run_length, fin_flap * 2, 0.5, axis=2)},
        "dorsal": {"rotation": [(0, [10, 0, 0], None)]},
        "lure": {"rotation": swing(run_length, 10, 0.5, base=(15, 0, 0))},
    }}
    for bone, phase in zip(legs_, phases):
        run["bones"][bone] = {"rotation": swing(run_length, run_swing, phase)}
    W = 0.8
    swim = {"length": W, "loop": "loop", "bones": {
        "body": {"rotation": swing(W, 6, 0.5, axis=1), "position": [(0, [0, 0, 0], None), (W / 2, [0, 0.4, 0], S),
                                                                     (W, [0, 0, 0], S)]},
        "tail": {"rotation": swing(W, 30, axis=1)},
        "fin_left": {"rotation": swing(W, 28, axis=2)},
        "fin_right": {"rotation": swing(W, 28, 0.5, axis=2)},
        "dorsal": {"rotation": [(0, [8, 0, 0], None)]},
        "lure": {"rotation": swing(W, 8, base=(20, 0, 0))},
    }}
    for bone, phase in zip(legs_, phases):
        if flippers:
            side = -1 if "left" in bone else 1
            swim["bones"][bone] = {"rotation": swing(W, 25 * side, phase, axis=2)}
        else:
            swim["bones"][bone] = {"rotation": swing(W, 12, phase, base=(70, 0, 0))}
    animations = {"animation.model.idle": idle, "animation.model.walk": walk, "animation.model.run": run,
                  "animation.model.swim": swim}
    # only the bones it has
    for animation in animations.values():
        animation["bones"] = {b: c for b, c in animation["bones"].items() if has(model, b)}
    return animations


def rear(model, length=1.3, release=0.5, lean=40, fins=50):
    """Its zone spell: rears up on its tail, fins spread, mouth wide at `release`, then comes back down. The legs
    stay on the ground."""
    up, back = release - 0.15, release + 0.35
    bones = {
        "body": {"rotation": [(0, [0, 0, 0], None), (up, [-lean, 0, 0], O), (release, [-lean - 5, 0, 0], S),
                              (back, [-lean, 0, 0], S), (length, [0, 0, 0], S)],
                 "position": [(0, [0, 0, 0], None), (up, [0, 2, 1], O), (back, [0, 2, 1], None),
                              (length, [0, 0, 0], S)]},
        "fin_left": {"rotation": [(0, [0, 0, 0], None), (up, [0, 0, -fins], O)]
                     + fam.shiver([0, 0, -fins], [release, release + 0.1, release + 0.2, back], 12)
                     + [(length, [0, 0, 0], S)]},
        "fin_right": {"rotation": [(0, [0, 0, 0], None), (up, [0, 0, fins], O)]
                      + fam.shiver([0, 0, fins], [release, release + 0.1, release + 0.2, back], 12)
                      + [(length, [0, 0, 0], S)]},
        "tail": {"rotation": [(0, [0, 0, 0], None), (up, [lean * 0.8, 0, 0], O), (back, [lean * 0.8, 0, 0], None),
                              (length, [0, 0, 0], S)]},
        "mouth": {"scale": [(0, [1, 1, 1], None), (up, [0.85, 0.85, 1], O), (release, [1.35, 1.35, 1.1], I),
                            (back, [1.2, 1.2, 1], S), (length, [1, 1, 1], S)]},
        "dorsal": {"rotation": [(0, [0, 0, 0], None), (up, [-12, 0, 0], O), (back, [-12, 0, 0], None),
                                (length, [0, 0, 0], S)]},
        "lure": {"rotation": [(0, [0, 0, 0], None), (up, [-20, 0, 0], O)]
                 + fam.shiver([-20, 0, 0], [release, release + 0.08, release + 0.16, release + 0.24], 10, axis=2)
                 + [(length, [0, 0, 0], S)]},
    }
    for bone in ("leg_left", "leg_right"):
        bones[bone] = {"rotation": [(0, [0, 0, 0], None), (up, [lean, 0, 0], O), (release, [lean + 5, 0, 0], S),
                                    (back, [lean, 0, 0], S), (length, [0, 0, 0], S)]}
    return {"length": length, "loop": "once", "bones": {b: c for b, c in bones.items() if has(model, b)}}


def spit(model, release=0.35, length=0.9):
    """Rears its head, then thrusts forward and spits at `release`, its mouth puckered then wide."""
    bones = {
        "body": {"rotation": [(0, [0, 0, 0], None), (0.25, [-15, 0, 0], O), (release, [10, 0, 0], I),
                              (release + 0.15, [6, 0, 0], S), (length, [0, 0, 0], S)],
                 "position": [(0, [0, 0, 0], None), (0.25, [0, 0.5, 0.8], O), (release, [0, -0.3, -0.8], I),
                              (length, [0, 0, 0], S)]},
        "mouth": {"scale": [(0, [1, 1, 1], None), (0.25, [0.75, 0.75, 1.1], O), (release, [1.4, 1.4, 1.2], I),
                            (release + 0.2, [1.1, 1.1, 1], S), (length, [1, 1, 1], S)]},
        "tail": {"rotation": [(0, [0, 0, 0], None), (0.25, [0, 20, 0], O), (release, [0, -15, 0], I),
                              (length, [0, 0, 0], S)]},
    }
    return {"length": length, "loop": "once", "bones": {b: c for b, c in bones.items() if has(model, b)}}


def thrust(model, release=0.4, length=1.0):
    """The swordfish: rears, then drives its sword into the ground in front of it at `release`."""
    return {"length": length, "loop": "once", "bones": {
        "body": {"rotation": [(0, [0, 0, 0], None), (0.25, [-25, 0, 0], O), (release, [28, 0, 0], I),
                              (release + 0.25, [28, 0, 0], None), (length, [0, 0, 0], S)],
                 "position": [(0, [0, 0, 0], None), (0.25, [0, 1, 1], O), (release, [0, -0.5, -1.5], I),
                              (release + 0.25, [0, -0.5, -1.5], None), (length, [0, 0, 0], S)]},
        "leg_left": {"rotation": [(0, [0, 0, 0], None), (0.25, [25, 0, 0], O), (release, [-28, 0, 0], I),
                                  (release + 0.25, [-28, 0, 0], None), (length, [0, 0, 0], S)]},
        "leg_right": {"rotation": [(0, [0, 0, 0], None), (0.25, [25, 0, 0], O), (release, [-28, 0, 0], I),
                                   (release + 0.25, [-28, 0, 0], None), (length, [0, 0, 0], S)]},
        "tail": {"rotation": [(0, [0, 0, 0], None), (0.25, [-20, 0, 0], O), (release, [25, 0, 0], I),
                              (length, [0, 0, 0], S)]},
        "dorsal": {"rotation": [(0, [0, 0, 0], None), (0.25, [10, 0, 0], O), (release, [-10, 0, 0], I),
                                (length, [0, 0, 0], S)]},
    }}


def puff(model, release=0.4, length=0.9):
    """The beluga: swells, then blows a puff of air out of its mouth at `release`, its head thrust forward."""
    return {"length": length, "loop": "once", "bones": {
        "body": {"scale": [(0, [1, 1, 1], None), (0.3, [1.12, 1.1, 1.08], O), (release, [0.94, 0.96, 1.04], I),
                           (length, [1, 1, 1], S)],
                 "rotation": [(0, [0, 0, 0], None), (0.3, [-8, 0, 0], O), (release, [6, 0, 0], I),
                              (length, [0, 0, 0], S)],
                 "position": [(0, [0, 0, 0], None), (0.3, [0, 0, 0.6], O), (release, [0, 0, -1], I),
                              (length, [0, 0, 0], S)]},
        "mouth": {"rotation": [(0, [0, 0, 0], None), (0.3, [0, 0, 0], None), (release, [30, 0, 0], I),
                               (release + 0.25, [25, 0, 0], S), (length, [0, 0, 0], S)]},
    }}


def lure_strike(model, release=0.4, length=1.0):
    """The anglerfish: raises its lure behind it, then slams it down in front of it at `release`, its jaw open."""
    return {"length": length, "loop": "once", "bones": {
        "lure": {"rotation": [(0, [0, 0, 0], None), (0.25, [-35, 0, 0], O), (release, [70, 0, 0], I),
                              (release + 0.15, [62, 0, 0], S), (length, [0, 0, 0], S)]},
        "body": {"rotation": [(0, [0, 0, 0], None), (0.25, [-10, 0, 0], O), (release, [12, 0, 0], I),
                              (length, [0, 0, 0], S)]},
        "mouth": {"rotation": [(0, [0, 0, 0], None), (0.25, [10, 0, 0], O), (release, [25, 0, 0], I),
                               (length, [0, 0, 0], S)]},
    }}


def dive(length=1.0):
    """The beluga diving into the sand: a crouch, a hop, nose down into the ground, gone under it (held there until
    it emerges)."""
    return {"length": length, "loop": "hold", "bones": {
        "body": {"position": [(0, [0, 0, 0], None), (0.2, [0, -1, 0], O), (0.45, [0, 7, -2], O), (0.7, [0, -4, -5], I),
                              (length, [0, -26, -6], I)],
                 "rotation": [(0, [0, 0, 0], None), (0.2, [-10, 0, 0], O), (0.45, [-20, 0, 0], S),
                              (0.7, [75, 0, 0], I), (length, [90, 0, 0], S)],
                 "scale": [(0, [1, 1, 1], None), (0.2, [1.1, 0.85, 1.1], O), (0.45, [0.92, 1.1, 0.92], O),
                           (length, [0.9, 1.1, 0.9], S)]},
    }}


def emerge(length=0.9):
    """The beluga coming out of the sand nose first, leaping, and landing."""
    return {"length": length, "loop": "once", "bones": {
        "body": {"position": [(0, [0, -26, 2], None), (0.35, [0, 6, 0], O), (0.65, [0, 0, 0], I),
                              (0.75, [0, -0.8, 0], O), (length, [0, 0, 0], S)],
                 "rotation": [(0, [-80, 0, 0], None), (0.35, [-35, 0, 0], O), (0.65, [5, 0, 0], I),
                              (length, [0, 0, 0], S)],
                 "scale": [(0, [0.9, 1.1, 0.9], None), (0.65, [1, 1, 1], S), (0.75, [1.12, 0.85, 1.12], O),
                           (length, [1, 1, 1], S)]},
    }}


def clown(model, release=0.7, length=1.6):
    """The goldfish's Klounerie: a hop and a landing on its tail at `release`, fins spread, lips wide, wiggling."""
    bones = {
        "body": {"position": [(0, [0, 0, 0], None), (0.15, [0, -1, 0], O), (0.45, [0, 8, 0], O),
                              (release, [0, 0.5, 0], I), (length - 0.25, [0, 0.5, 0], None), (length, [0, 0, 0], S)],
                 "rotation": [(0, [0, 0, 0], None), (0.45, [0, 180, 0], S), (release, [-20, 360, 0], S)]
                 + fam.shiver([-20, 360, 0], [release + 0.15, release + 0.35, release + 0.55, release + 0.7], 10)
                 + [(length, [0, 360, 0], S)],
                 "scale": [(0, [1, 1, 1], None), (0.15, [1.1, 0.85, 1.1], O), (0.3, [0.95, 1.08, 0.95], O),
                           (release, [1.12, 0.88, 1.12], I), (release + 0.15, [1, 1, 1], S)]},
        "fin_left": {"rotation": [(0, [0, 0, 0], None), (release, [0, 0, -70], S), (length - 0.2, [0, 0, -70], None),
                                  (length, [0, 0, 0], S)]},
        "fin_right": {"rotation": [(0, [0, 0, 0], None), (release, [0, 0, 70], S), (length - 0.2, [0, 0, 70], None),
                                   (length, [0, 0, 0], S)]},
        "mouth": {"rotation": [(0, [0, 0, 0], None), (release, [30, 0, 0], S), (length - 0.2, [30, 0, 0], None),
                               (length, [0, 0, 0], S)]},
        "tail": {"rotation": [(0, [0, 0, 0], None), (release, [30, 0, 0], S), (length - 0.2, [30, 0, 0], None),
                              (length, [0, 0, 0], S)]},
        "leg_left": {"rotation": [(0, [0, 0, 0], None), (release, [20, 0, -20], S), (length - 0.2, [20, 0, -20], None),
                                  (length, [0, 0, 0], S)]},
        "leg_right": {"rotation": [(0, [0, 0, 0], None), (release, [20, 0, 20], S), (length - 0.2, [20, 0, 20], None),
                                   (length, [0, 0, 0], S)]},
    }
    return {"length": length, "loop": "once", "bones": {b: c for b, c in bones.items() if has(model, b)}}


# the times of the spells in their animations: the entities cast them 2 ticks later, see their classes
SPIT_RELEASE = 0.35
THRUST_RELEASE = 0.4
PUFF_RELEASE = 0.4
STRIKE_RELEASE = 0.4
CAST_RELEASE = 0.5
CLOWN_RELEASE = 0.7

SNAPPERS = {
    "brown_snapper": (brown_snapper, "pichon_orange"),
    "blue_snapper": (blue_snapper, "pichon_bleu"),
    "white_snapper": (white_snapper, "pichon_blanc"),
    "green_snapper": (green_snapper, "pichon_vert"),
    "kloon_snapper": (kloon_snapper, "pichon_kloune"),
}


def animations(name, model):
    if name == "white_snapper":
        anims = locomotion(model, walk_length=0.5, run_length=0.34, swing_amount=22, run_swing=32, bounce=0.3,
                           run_bounce=0.9, waddle=3, flippers=True)
        anims["animation.model.attack"] = puff(model, PUFF_RELEASE)
        anims["animation.model.cast"] = dive()
        anims["animation.model.dive"] = dive()
        anims["animation.model.emerge"] = emerge()
        poses = [("animation.model.attack", 0.3), ("animation.model.attack", PUFF_RELEASE),
                 ("animation.model.dive", 0.45), ("animation.model.emerge", 0.35)]
        return anims, poses
    anims = locomotion(model)
    attack = {"brown_snapper": spit(model, SPIT_RELEASE), "blue_snapper": thrust(model, THRUST_RELEASE),
              "green_snapper": lure_strike(model, STRIKE_RELEASE), "kloon_snapper": spit(model, SPIT_RELEASE)}[name]
    release = {"brown_snapper": SPIT_RELEASE, "blue_snapper": THRUST_RELEASE, "green_snapper": STRIKE_RELEASE,
               "kloon_snapper": SPIT_RELEASE}[name]
    anims["animation.model.attack"] = attack
    if name == "kloon_snapper":
        anims["animation.model.cast"] = clown(model, CLOWN_RELEASE)
        cast_release = CLOWN_RELEASE
    else:
        anims["animation.model.cast"] = rear(model, release=CAST_RELEASE)
        cast_release = CAST_RELEASE
    poses = [("animation.model.attack", 0.25), ("animation.model.attack", release),
             ("animation.model.cast", cast_release - 0.25), ("animation.model.cast", cast_release)]
    return anims, poses


def glowmask(model):
    """The texture with only what glows (cubes with the param glow), for GeckoLib's AutoGlowingGeoLayer: None if
    nothing glows."""
    glowing = [c for c in model.cubes() if c.params.get("glow")]
    if not glowing:
        return None
    width, height = model.texture.size
    image = np.zeros((height, width, 4), dtype=np.uint8)
    for cube in glowing:
        for face in kit.FACES:
            kit._paint_face(image, cube, face)
    return Image.fromarray(image, "RGBA")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("names", nargs="*", help="some of " + ", ".join(SNAPPERS))
    parser.add_argument("--models", default="E:/Desktop/dofuscraft_models")
    parser.add_argument("--preview")
    parser.add_argument("--no-export", action="store_true")
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    unknown = [n for n in args.names if n not in SNAPPERS]
    if unknown:
        parser.error(f"unknown {unknown}")
    for name in args.names or SNAPPERS:
        build, sprite_folder = SNAPPERS[name]
        model = build()
        anims, poses = animations(name, model)
        shrunk = kit.separate_touching_faces(model)
        model.texture = kit.pack_box_uv_and_paint(model, 128)
        mask = glowmask(model)
        print(f"{name}: {len(model.cubes())} cubes, texture {model.texture_size}, {len(shrunk)} faces shrunk"
              + (", glowmask" if mask else ""))
        if args.preview:
            fam.preview(model, anims, args.preview, name, sprite_folder, 14, attack_poses=poses)
            swim = kit.animation_json(anims)["animations"]["animation.model.swim"]
            kit.render(model, 120, 15, 14, kit.pose_from_animation(swim, 0.2)).save(Path(args.preview) / f"{name}_swim.png")
        if args.no_export:
            continue
        if (Path(args.models) / f"{name}.bbmodel").exists() and not args.force:
            print(f"  {name}.bbmodel already exists, maybe edited in Blockbench: nothing written (--force to overwrite)")
            continue
        tall = name in ("green_snapper", "blue_snapper")
        fam.export(model, anims, name, args.models, (1.5, 1.6 if tall else 1.2, (0, 0.5, 0)), (1.5, 1.6 if tall else 1.2, 0.5))
        if mask:
            mask.save(ASSETS / f"textures/entity/mob/{name}_glowmask.png")


if __name__ == "__main__":
    main()
