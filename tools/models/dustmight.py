"""
The dustmight (Poupoussière of Dofus 3, monster 3939, bone 3063, look 100 %), the dust bunny the sacarid summons in
the Cache de Kankreblath, made after the Dofus 3 sprites (dofus-tools/monstres/cache_de_kankreblath/poupoussiere) in
the style of the field plants (field_plants.py): one texel per unit, box UV, flat planes for the thin parts.

A round fuzzy lump of grey dust, about half as tall as the other mobs: pale on its top, a dark band around its middle
like a mask, big round yellow-and-black eyes in dark sockets, a little snout, a wide open mouth and its red tongue,
stray hairs sticking out of it, tiny lumps of dust for paws. It hops.

When it attacks it turns green and puffs up (its AnimAttaque0): a green twin of its body hides inside it, its eyes
squinting, and swells out over it while the grey one shrinks inside, then shrinks back after the burst.

Writes:
- src/client/resources/assets/dofuscraft/geckolib/models/dustmight.geo.json
- src/client/resources/assets/dofuscraft/textures/entity/mob/dustmight.png
- src/client/resources/assets/dofuscraft/geckolib/animations/dustmight.animation.json: idle, walk, run (hops), attack
  (Nuage de Poupoussière: swells up green and bursts its cloud around itself) and spawn (springs up out of the ground
  when summoned); see RELEASES
- <models folder>/dustmight.bbmodel and .png, to edit it in Blockbench (not overwritten without --force)
- previews in --preview <folder>

Run with: python tools/models/dustmight.py [--models E:/Desktop/dofuscraft_models] [--preview <folder>] [--no-export]
[--force]. Needs numpy and Pillow.
"""
import math

import field_plants as fp
import gobball_family as fam
import pichons as pc
import sacarid as vil
from gobball_family import I, O, S, cell, noise, rgb

keys, once, only, swing = fp.keys, fp.once, fp.only, pc.swing


# --- palette ------------------------------------------------------------------------------------------------------

DUST = {
    "dust_hi": rgb("#e0e1e4"), "dust_light": rgb("#bfc0c6"), "dust": rgb("#9a9ba4"), "dust_shade": rgb("#7c7e86"),
    "mask": rgb("#686b73"), "socket": rgb("#4e5054"), "dust_dark": rgb("#5a5c62"), "fuzz": rgb("#d0d1d6"),
    "eye_white": rgb("#ffe680"), "eye_shade": rgb("#e0bc4c"), "ring": rgb("#32362a"), "pupil": rgb("#0e0e10"),
    "eye_shine": rgb("#ffffff"),
    "mouth": rgb("#121214"), "tongue": rgb("#b0282a"), "lip": rgb("#46484c"),
    "hair": rgb("#d8d9de"), "hair_dark": rgb("#a6a8af"),
    "green_hi": rgb("#bce462"), "green_light": rgb("#8fca3e"), "green": rgb("#62a62e"), "green_shade": rgb("#46862a"),
    "green_dark": rgb("#2c5c1a"), "squint": rgb("#18360e"),
}


# --- materials ----------------------------------------------------------------------------------------------------

def dust(p, eyes=(), seed=5):
    """Grey dust: a pale cloud on its top, lit above, a dark band around its middle (its mask) with darker sockets
    around the `eyes` (x, y, radius x, radius y) on its front, darker below with paler patches, pale specks of fuzz
    (the dashed outline of the Dofus sprite). Painted by the position in the model only, the same on every box of a
    rounded shape where they overlap."""

    def paint(ctx):
        x, y, z = cell(ctx)
        n = ctx.normal
        fine = noise(x, y, z, seed)
        if n[1] < -0.5:
            return p["dust_dark"]
        if n[1] > 0.5:
            r = math.hypot(ctx.model[0] * 0.8, ctx.model[2] + 0.5) + noise(x, 0, z, seed + 1) * 1.5
            if r < 2.5:
                return p["dust_hi"]
            return p["dust_light"] if r < 5 or fine > 0.3 else p["dust"]
        if n[2] < -0.3:
            for ex, ey, rx, ry in eyes:
                if ((ctx.model[0] - ex) / rx) ** 2 + ((ctx.model[1] - ey) / ry) ** 2 < 1:
                    return p["socket"]
        if fine > 0.96:
            return p["fuzz"]
        patch = noise(x // 2, y // 2, z // 2, seed + 2)
        band = ctx.cube.params.get("band", (4, 7))
        if y >= band[1] + 2:
            return p["dust_light"] if patch > 0.35 else p["dust"]
        if y >= band[1]:
            return p["dust"] if patch > 0.15 else p["dust_light"]
        if y >= band[0]:
            return p["mask"]
        return p["dust_shade"] if patch > 0.3 else p["dust"]

    return paint


def clump(p, seed=9):
    """A lump of dust (a paw): pale on top, specks of fuzz, dark below."""

    def paint(ctx):
        x, y, z = cell(ctx)
        fine = noise(x, y, z, seed)
        if ctx.normal[1] < -0.5:
            return p["dust_dark"]
        if ctx.normal[1] > 0.5:
            return p["dust_light"] if fine > 0.3 else p["dust"]
        if fine > 0.93:
            return p["fuzz"]
        return p["dust"] if fine > 0.5 else p["dust_shade"]

    return paint


# a big eye seen from the front, rows from the top, columns from -x (the same for both: the shine on the same side):
# Y yellow, y its shaded bottom, K the pupil, S the shine, R the dark rim
EYE = ["RYYR", "YSKY", "YKKY", "yKKy", "RyyR"]


def dust_eye(p, center, rows=EYE):
    """A big round eye, its front drawn by `rows` around `center` (x, y), its sides the dark rim."""
    colors = {"Y": p["eye_white"], "y": p["eye_shade"], "K": p["pupil"], "S": p["eye_shine"], "R": p["ring"]}
    top = center[1] + len(rows) / 2
    left = center[0] - len(rows[0]) / 2

    def paint(ctx):
        if ctx.normal[2] > -0.5:
            return p["socket"]
        row = int(math.floor(top - ctx.model[1]))
        column = int(math.floor(ctx.model[0] - left))
        return colors[rows[max(0, min(row, len(rows) - 1))][max(0, min(column, len(rows[0]) - 1))]]

    return paint


def green_twin(p, marks, seed=7):
    """The green twin of its body: green, lit above, a few pale bubbles, squinting eyes and a gaping mouth (marks:
    (x, y) of the model rounded down, on its front)."""

    def paint(ctx):
        x, y, z = cell(ctx)
        if ctx.normal[2] < -0.5 and (x, y) in marks:
            return p[marks[(x, y)]]
        fine = noise(x, y, z, seed)
        if ctx.normal[1] < -0.5:
            return p["green_dark"]
        if ctx.normal[1] > 0.5:
            return p["green_hi"] if fine > 0.7 else p["green_light"]
        if fine < 0.08:
            return p["green_light"]
        return p["green"] if noise(x // 2, y // 2, z // 2, seed + 1) > 0.3 else p["green_shade"]

    return paint


def hair(p):
    """A stray hair: pale, darker at its root (the bottom row of a hair standing up, or of the first piece of a curl)."""

    def paint(ctx):
        if ctx.cube.params.get("t0", 0) == 0 and ctx.j == ctx.h - 1 and ctx.face not in ("up", "down"):
            return p["hair_dark"]
        return p["hair"]

    return paint


# --- the dustmight ------------------------------------------------------------------------------------------------

EYES = ((3, 6, 3.2, 3.6), (-3, 6, 3.2, 3.6))


def dustmight():
    p = DUST
    model, root = fp.frame("dustmight")
    body = model.bone("body", (0, 0, 0), root)
    fluff = model.bone("fluff", (0, 1, 0), body)
    grey = dust(p, EYES)
    # its lump of dust: boxy below, a dome above
    pc.rounded(model, fluff, (0, 4, 0), (12, 6, 12), grey, power=3, name="dust")
    pc.rounded(model, fluff, (0, 6, 0), (12, 8, 12), grey, power=2.2, name="dome")
    # lumps of dust bulging out of its sides and back
    lumps = clump(p)
    # (their faces half a texel off the faces of the body, never in the same plane: they would flicker)
    for center, size in (((-6.5, 3, 1.5), (4, 4, 4)), ((6.5, 3, 0.5), (4, 4, 4)), ((0.5, 3, 6.5), (4, 4, 4)),
                         ((-4.5, 6, 4.5), (4, 3, 4))):
        pc.rounded(model, fluff, center, size, lumps, power=2.2, name="lump")
    # big round eyes looking a bit out, a little snout between them, a wide open mouth
    for bone_name, side in (("eye_left", -1), ("eye_right", 1)):
        center = (side * 3, 6.5, -6)
        bone = model.bone(bone_name, center, fluff)
        pc.rounded(model, bone, center, (4, 5, 2), dust_eye(p, center[:2]), power=2.2, name="eye")
    model.cube(fluff, (-1, 4, -7), (1, 6, -5), lambda ctx: p["dust"] if ctx.normal[1] > 0.5 else p["mask"],
               name="snout")
    mouth = model.bone("mouth", (0, 3, -6), fluff)
    model.cube(mouth, (-3, 1, -6.5), (3, 4, -5.5),
               vil.pattern({"D": p["mouth"], "R": p["tongue"], "L": p["lip"]}, ["LDDDDL", "DDRRDD", "LDRRDL"],
                           lambda ctx: p["lip"]), name="mouth")
    # stray hairs: thin crossed planes, a curly one
    hairs = model.bone("hair", (0, 10, 0), fluff)
    for x, z, length, tilt, turn in ((-1.5, -1, 4, (-10, 0, 12), 0), (1.5, 0.5, 5, (5, 0, -8), 40),
                                     (4, 1, 3, (10, 0, -35), 20)):
        y = 10 if abs(x) < 3 else 9
        fam.crossed_planes(model, hairs, (x, y - 0.5, z), 1, length, hair(p), hair(p), "hair",
                           rotation=(tilt[0], turn, tilt[2]))
    fam.chain(model, hairs, (-1, 9.5, 2.5), [(1, 2, 0, (-10, 0, 0), 0), (1, 2, 0, (-60, 0, 0), 0),
                                                   (1, 1, 0, (-130, 0, 0), 0)], hair(p), "curl")
    for side in (1, -1):
        model.cube(hairs, (side * 6, 4.5, -2.5), (side * 9, 5.5, -2.5), hair(p), rotation=(0, side * 25, side * 15),
                   origin=(side * 6, 5, -2.5), name="whisker")
    # tiny paws of dust under it
    for bone_name, x, z in (("paw_front_left", -4, -4), ("paw_front_right", 4, -4), ("paw_back_left", -4, 4),
                            ("paw_back_right", 4, 4)):
        bone = model.bone(bone_name, (x, 2, z), fluff)
        pc.rounded(model, bone, (x, 1, z), (3, 2, 3), lumps, power=2.2, name="paw")
    # its green twin, hidden inside it until it swells out (see the attack)
    swell = model.bone("swell", (0, 2.5, 0), body)
    # angry: yellow slits under brows slanting down to the middle, a wide open mouth (its texels centered on whole x
    # and y, its front from y 3 to 8)
    marks = {}
    for side in (1, -1):
        marks.update({(side * 3, 7): "squint", (side * 2, 7): "squint", (side * 1, 6): "squint",
                      (side * 2, 6): "eye_white", (side * 3, 6): "eye_white"})
    marks.update({(x, 4): "squint" for x in range(-2, 3)})
    marks.update({(-2, 3): "squint", (-1, 3): "mouth", (0, 3): "mouth", (1, 3): "mouth", (2, 3): "squint"})
    # (half a texel off the grey body, so that no face of it is in the plane of a face of the body)
    pc.rounded(model, swell, (0, 5.5, 0), (9, 6, 9), green_twin(p, marks), power=2.4, name="green")
    return model


# --- animations ---------------------------------------------------------------------------------------------------

PAWS = ("paw_front_left", "paw_front_right", "paw_back_left", "paw_back_right")


def idle(model, length=2.4):
    L = length
    bones = {
        "body": {"scale": [(0, [1, 1, 1], None), (L / 2, [1.04, 0.95, 1.04], S), (L, [1, 1, 1], S)]},
        "hair": {"rotation": swing(L, 6, axis=2)},
        "mouth": {"scale": [(0, [1, 1, 1], None), (L / 2, [1, 1.3, 1], S), (L, [1, 1, 1], S)]},
    }
    # it blinks
    for eye in ("eye_left", "eye_right"):
        bones[eye] = {"scale": [(0, [1, 1, 1], None), (L * 0.7, [1, 1, 1], None), (L * 0.73, [1, 0.15, 1], S),
                                (L * 0.78, [1, 1, 1], S)]}
    for k, paw in enumerate(PAWS):
        bones[paw] = {"position": swing(L, 0.2, k % 2 * 0.5, axis=1)}
    return only(model, {"length": L, "loop": "loop", "bones": bones})


def hop(model, length, height, lean, sound):
    """One hop a cycle, like its AnimMarche: squashed on landing (at 0, the sound), stretched as it springs, its paws
    dangling and its hairs trailing in the air."""
    L = length
    up, top, down = L * 0.25, L * 0.5, L * 0.85
    bones = {
        "body": {"position": [(0, [0, 0, 0], None), (L * 0.12, [0, 0, 0], None), (top, [0, height, 0], O),
                              (down, [0, 0, 0], I), (L, [0, 0, 0], None)],
                 "scale": [(0, [1.14, 0.84, 1.14], None), (up, [0.9, 1.14, 0.9], O), (top, [0.98, 1.04, 0.98], S),
                           (down, [0.96, 1.06, 0.96], S), (L, [1.14, 0.84, 1.14], I)],
                 "rotation": [(0, [lean, 0, 0], None), (up, [lean - 8, 0, 0], S), (down, [lean + 8, 0, 0], S),
                              (L, [lean, 0, 0], S)]},
        "hair": {"rotation": [(0, [-10, 0, 0], None), (up, [15, 0, 0], S), (down, [-15, 0, 0], S), (L, [-10, 0, 0], S)]},
        "mouth": {"scale": [(0, [1, 0.8, 1], None), (top, [1, 1.3, 1], S), (L, [1, 0.8, 1], S)]},
    }
    for paw in PAWS:
        bones[paw] = {"position": [(0, [0, 0.4, 0], None), (up, [0, -0.6, 0], S), (down, [0, -0.6, 0], S),
                                   (L, [0, 0.4, 0], S)]}
    return only(model, {"length": L, "loop": "loop", "sounds": [(0.0, sound)], "bones": bones})


def dust_cloud(model, release, length):
    """Nuage de Poupoussière, like its AnimAttaque0: squashes flat, turns green (its green twin swells out over it, the
    grey one shrinking inside) and shakes, then puffs up tall and bursts its dust cloud around itself at `release`,
    and shrinks back to grey."""
    green, back = 0.18, release + 0.3
    shakes = [green + 0.06 * (k + 1) for k in range(int(round((release - 0.12 - green) / 0.06)))]
    bones = {
        "body": {"scale": keys((0, [1, 1, 1]), (green, [1.2, 0.72, 1.2]), (release - 0.15, [1.16, 0.78, 1.16]),
                               (release, [0.95, 1.2, 0.95]), (release + 0.15, [1.05, 0.92, 1.05]), (back + 0.1, [1, 1, 1])),
                 "rotation": [(0, [0, 0, 0], None), (green, [0, 0, 0], None)] + fam.shiver([0, 0, 0], shakes, 4)
                 + [(release - 0.12, [0, 0, 0], S)],
                 "position": keys((0, [0, 0, 0]), (release - 0.15, [0, 0, 0]), (release, [0, 1, 0]),
                                  (release + 0.15, [0, 0, 0]))},
        # the grey dust hides inside the green twin while it is green, then comes back with a little bounce
        "fluff": {"scale": [(0, [1, 1, 1], None), (green - 0.06, [1, 1, 1], None), (green, [0.6, 0.6, 0.6], S),
                            (back - 0.08, [0.6, 0.6, 0.6], None), (back, [1.06, 1.06, 1.06], O),
                            (back + 0.12, [1, 1, 1], S)],
                  "position": [(0, [0, 0, 0], None), (green - 0.06, [0, 0, 0], None), (green, [0, 2, 0], S),
                               (back - 0.08, [0, 2, 0], None), (back, [0, 0, 0], I)]},
        # the twin swells from its bottom, brought down to the ground
        "swell": {"scale": [(0, [1, 1, 1], None), (green - 0.06, [1, 1, 1], None), (green, [1.42, 1.38, 1.42], O),
                            (release - 0.15, [1.46, 1.4, 1.46], S), (release, [1.38, 1.8, 1.38], O),
                            (release + 0.12, [1.5, 1.45, 1.5], S), (back - 0.08, [1.32, 1.3, 1.32], S),
                            (back, [0.9, 0.9, 0.9], I)],
                  "position": [(0, [0, 0, 0], None), (green - 0.06, [0, 0, 0], None), (green, [0, -1.6, 0], O),
                               (back - 0.08, [0, -1.6, 0], None), (back, [0, 0, 0], I)]},
        "mouth": {"scale": keys((0, [1, 1, 1]), (green, [0.6, 0.5, 1]), (back, [1.2, 1.4, 1]), (length, [1, 1, 1]))},
        "hair": {"rotation": keys((0, [0, 0, 0]), (green, [20, 0, 0]), (release, [-25, 0, 0]), (back, [10, 0, 0]),
                                  (length, [0, 0, 0]))},
    }
    for paw in PAWS:
        bones[paw] = {"scale": keys((0, [1, 1, 1]), (green, [0.4, 0.4, 0.4]), (back - 0.08, [0.4, 0.4, 0.4]),
                                    (back, [1, 1, 1]))}
    for eye in ("eye_left", "eye_right"):
        bones[eye] = {"scale": keys((0, [1, 1, 1]), (green - 0.06, [1, 0.3, 1]), (back, [1, 0.3, 1]),
                                    (back + 0.12, [1, 1.1, 1]), (length, [1, 1, 1]))}
    return once(model, length, bones)


def spring_up(model, length):
    """Summoned: it springs up out of the ground, stretched, its eyes shut, lands squashed, opens its eyes wide and
    settles."""
    out, landed = length * 0.4, length * 0.62
    bones = {
        "body": {"position": [(0, [0, -11, 0], None), (out, [0, 3, 0], O), (landed, [0, 0, 0], I), (length, [0, 0, 0], None)],
                 "scale": keys((0, [0.6, 1.3, 0.6]), (out, [0.88, 1.16, 0.88]), (landed, [1.22, 0.78, 1.22]),
                               (landed + 0.1, [0.95, 1.06, 0.95]), (length, [1, 1, 1]))},
        "hair": {"scale": keys((0, [0.5, 0.5, 0.5]), (out, [1.3, 1.3, 1.3]), (length, [1, 1, 1]))},
        "mouth": {"scale": keys((0, [0.6, 0.5, 1]), (landed, [1.2, 1.5, 1]), (length, [1, 1, 1]))},
    }
    for eye in ("eye_left", "eye_right"):
        bones[eye] = {"scale": keys((0, [1, 0.15, 1]), (landed - 0.05, [1, 0.15, 1]), (landed + 0.06, [1.15, 1.2, 1]),
                                    (length, [1, 1, 1]))}
    return once(model, length, bones)


# the times the spells leave or land in their animations (the entities cast them 2 ticks later), and their lengths;
# for the spawn, when it is out of the ground
RELEASES = {"attack": (0.6, 1.3), "spawn": (0.24, 0.6)}


def animations(model):
    release, length = RELEASES["attack"]
    anims = {"animation.model.idle": idle(model),
             "animation.model.walk": hop(model, 0.5, 3, 0, "walk"),
             "animation.model.run": hop(model, 0.36, 4.5, 10, "run"),
             "animation.model.attack": dust_cloud(model, release, length),
             "animation.model.spawn": spring_up(model, RELEASES["spawn"][1])}
    poses = [("animation.model.attack", 0.3), ("animation.model.attack", release),
             ("animation.model.attack", release + 0.2), ("animation.model.spawn", 0.24)]
    return anims, poses


def main():
    release = RELEASES["attack"][0]
    shots = [("animation.model.walk", 0.0, "walk: landing"), ("animation.model.walk", 0.25, "walk: hop"),
             ("animation.model.attack", 0.12, "attack"), ("animation.model.attack", 0.3, "attack: green"),
             ("animation.model.attack", release, "attack: burst (release)"),
             ("animation.model.attack", release + 0.45, "attack: grey again"),
             ("animation.model.spawn", 0.12, "spawn"), ("animation.model.spawn", 0.37, "spawn: landing")]
    vil.run("dustmight", dustmight, animations, "poupoussiere", 16, shots)


if __name__ == "__main__":
    main()
