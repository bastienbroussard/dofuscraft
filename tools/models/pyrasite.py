"""
The pyrasite (Pyrasite of Dofus 3, bone 3047, 80 %), a Vilinsekt of the Cache de Kankreblath, made after the Dofus 3
sprites (dofus-tools/monstres/cache_de_kankreblath/pyrasite) with what roarcher.py shares: a pill bug standing up,
grey-beige shell plates on its back under a grey helmet, a dark segmented belly, a pink mouth full of big teeth, two
long antennae, four thin arms; its upper arms carry a big matchstick over its head like a club, its red head on its
left.

Writes (with fam.export, like field_plants.py):
- src/client/resources/assets/dofuscraft/geckolib/models/pyrasite.geo.json
- src/client/resources/assets/dofuscraft/textures/entity/mob/pyrasite.png, and pyrasite_glowmask.png (the flame)
- src/client/resources/assets/dofuscraft/geckolib/animations/pyrasite.animation.json: idle, walk, run (little hops),
  attack (Souffle brûlant: strikes the match head on the ground, raises the lit match, holds it in front of its mouth
  and blows the flame forward) and cast (Cri de l'insecte ardent: rears up and screams, shaking); see RELEASES. The
  flame is the bone "flame", its cubes glowing, scaled 0 but in the attack, from the strike to the end of the blow.
- <models folder>/pyrasite.bbmodel and .png, to edit it in Blockbench (not overwritten without --force)
- previews in --preview <folder>

Run with: python tools/models/pyrasite.py [--models E:/Desktop/dofuscraft_models] [--preview <folder>] [--no-export]
[--force]. Needs numpy and Pillow.
"""
import math

import numpy as np

import gobball_family as fam
import model_kit as kit
import pichons as pc
import roarcher as rc
from gobball_family import CLEAR, I, O, S, cell, noise, rgb
from roarcher import at, chain, dome, ease, hidden, keys, lit, once, only, reach, rod, solid

PILL = {
    "chitin_light": rgb("#4d4336"), "chitin": rgb("#332b22"), "chitin_dark": rgb("#1f1a15"),
    "limb_light": rgb("#4a4034"), "limb": rgb("#2e271f"),
    "shell_shine": rgb("#dcd8cc"), "shell_light": rgb("#bdb5a2"), "shell": rgb("#a2967f"), "shell_dark": rgb("#7e725e"),
    "shell_line": rgb("#4f4537"), "brim": rgb("#6f6553"),
    "pink_light": rgb("#f8c6dc"), "pink": rgb("#ec98bf"), "pink_dark": rgb("#bd6c90"),
    "tooth": rgb("#fbf2d2"), "tooth_shade": rgb("#cfa94a"), "mouth": rgb("#3a1814"),
    "wood_light": rgb("#eec28c"), "wood": rgb("#dca66a"), "wood_dark": rgb("#b07a44"), "wood_end": rgb("#8e5c30"),
    "match_shine": rgb("#d8483c"), "match_light": rgb("#a8140e"), "match": rgb("#820605"), "match_dark": rgb("#520200"),
    "flame_core": rgb("#fffbd8"), "flame_light": rgb("#ffe86a"), "flame": rgb("#ffc020"), "flame_dark": rgb("#ff8c14"),
    "flame_edge": rgb("#e8561c"),
}

MATCH_PIVOT = np.array([0.0, 17.5, 0.5])
MATCH_HEAD = np.array([-13.5, 17.5, 0.5])  # the middle of its red head, toward -x at rest
HEAD_REACH = 13.5  # from the pivot to the head
GRIP_LEFT = (-6.5, 17.5, 0.5)  # the upper left hand, 7 from the head
GRIP_RIGHT = (4.0, 17.5, 0.5)  # the upper right hand
GRIP_LOWER = (-2.5, 17.5, 0.5)  # the lower left hand, in the attack, 11 from the head
FLAME_LENGTH = 10.0  # the flame planes, from 1 under the head to 9 above it
# the mouth, by rows from the top: P pink, T tooth, S the line between the teeth; its upper plate the first three
# rows, its jaw the last two
MOUTH = ["PPPPPPPPP", "PTTTTTTTP", "PTDTDTDTP", "PDTDTDTDP", "PPPPPPPPP"]


# --- materials ----------------------------------------------------------------------------------------------------

def shell_plate(p, seed=2):
    """A plate of the shell: lit on top, its lowest row shadowed, a few shiny texels, its underside a dark line."""

    def paint(ctx):
        c = ctx.cube
        x, y, z = cell(ctx)
        if ctx.normal[1] < -0.5:
            return p["shell_line"]
        if ctx.normal[1] > 0.5:
            return p["shell_shine"] if noise(x, y, z, seed) > 0.75 else p["shell_light"]
        bottom = c.params.get("plate_bottom", c.frm[1])
        if ctx.model[1] < bottom + 1:
            return p["shell_dark"]
        if ctx.model[1] > c.params.get("plate_top", c.to[1]) - 1:
            return p["shell_light"]
        return p["shell"] if noise(x, y, z, seed + 1) > 0.12 else p["shell_dark"]

    return paint


def belly(p):
    """The dark belly, its segments ridged: a lighter row every other texel on its front."""

    def paint(ctx):
        x, y, z = cell(ctx)
        if ctx.normal[1] > 0.5:
            return p["chitin_light"]
        if ctx.normal[1] < -0.5:
            return p["chitin_dark"]
        if y % 2 == 0:
            return p["chitin_light"] if ctx.normal[2] < -0.3 else p["chitin"]
        return p["chitin"] if noise(x, y, z, 6) > 0.15 else p["chitin_dark"]

    return paint


def mouth_plate(p, rows, top, left):
    """A pink plate of the mouth, its teeth drawn on its front by the rows of the whole mouth (its top at the height
    `top`, its left edge at x = `left`): P pink, T tooth, D the dark between the teeth."""
    colors = {"T": p["tooth"], "D": p["mouth"]}

    def paint(ctx):
        if ctx.face == "north":
            row = min(max(int(math.floor(top - ctx.model[1])), 0), len(rows) - 1)
            column = min(max(int(math.floor(ctx.model[0] - left)), 0), len(rows[0]) - 1)
            key = rows[row][column]
            if key != "P":
                return colors[key]
            return p["pink_light"] if row == 0 else p["pink_dark"] if row == len(rows) - 1 else p["pink"]
        if ctx.face == "up":
            return p["pink_light"]
        if ctx.face == "down":
            return p["pink_dark"]
        return p["pink"]

    return paint


def match_head(p):
    """The red head of the match: shiny on top toward its tip, dark below."""

    def paint(ctx):
        x, y, z = ctx.model
        if ctx.normal[1] < -0.5:
            return p["match_dark"]
        if ctx.normal[1] > 0.5:
            return p["match_shine"] if x < MATCH_HEAD[0] - 0.5 else p["match_light"]
        return p["match"] if ctx.model[1] > MATCH_HEAD[1] - 1 else p["match_dark"]

    return paint


def match_stick(p):
    """The square wooden stick of the match, its end grain darker."""

    def paint(ctx):
        if ctx.face in ("east", "west"):
            return p["wood_end"]
        if ctx.normal[1] > 0.5:
            return p["wood_light"]
        if ctx.normal[1] < -0.5:
            return p["wood_dark"]
        return p["wood"] if ctx.face == "north" else p["wood_dark"]

    return paint


def flame_shape(u, h, height):
    """Inside the flame at (across u, up h) for a flame `height` tall: None outside, else how far toward its
    edge (0 at its heart, 1 at its edge) and how high (0 to 1)."""
    tongues = ((0.0, 1.0, 3.2), (-1.8, 0.72, 1.7), (1.9, 0.8, 1.6))
    best = None
    for offset, tall, half in tongues:
        t = h / (height * tall)
        if not 0 <= t <= 1:
            continue
        width = half * (min(1.0, t / 0.3) ** 0.5) * ((1 - t) / 0.7 if t > 0.3 else 1.0) ** 0.9 + 0.35
        edge = abs(u - offset * t ** 0.7) / width
        if edge <= 1 and (best is None or edge < best[0]):
            best = (edge, t)
    return best


def flame(p, height):
    """A cut out flame on a plane through the head of the match: white at its heart, yellow, orange at its edge and
    its tips."""

    def paint(ctx):
        c = ctx.cube
        across = 0 if abs(c.to[0] - c.frm[0]) > 1e-6 else 2
        u = ctx.local[across] - (c.frm[across] + c.to[across]) / 2
        h = ctx.local[1] - c.frm[1]
        found = flame_shape(u, h, height)
        if found is None:
            return CLEAR
        edge, t = found
        if edge > 0.78 or t > 0.82:
            return p["flame_edge"] if t > 0.55 else p["flame_dark"]
        if edge > 0.5:
            return p["flame"]
        if edge < 0.3 and t < 0.5:
            return p["flame_core"]
        return p["flame_light"]

    return paint


def ember(p):
    """The fire wrapping the top of the head of the match: bright on top, licking down its sides in tongues."""

    def paint(ctx):
        c = ctx.cube
        x, y, z = cell(ctx)
        if ctx.face == "up":
            return p["flame_core"] if noise(x, y, z, 3) > 0.4 else p["flame_light"]
        if ctx.face == "down":
            return CLEAR
        h = ctx.local[1] - c.frm[1]
        reach_down = 1.0 + 2.2 * noise(x, 0, z, 5)
        if h < (c.to[1] - c.frm[1]) - reach_down:
            return CLEAR
        return p["flame"] if noise(x, y, z, 4) > 0.35 else p["flame_dark"]

    return paint


# --- the pyrasite --------------------------------------------------------------------------------------------------

def pyrasite():
    p = PILL
    model = kit.Model("pyrasite")
    root = model.bone("pyrasite", (0, 0, 0))
    body = model.bone("body", (0, 3.5, 0), root)
    dark = rc.chitin(p, 3)
    for name, side in (("leg_left", -1), ("leg_right", 1)):
        x = side * 2.5
        leg = model.bone(name, (x, 4, 0), body)
        model.cube(leg, (x - 1, 1, -1), (x + 1, 4, 1), dark, name=name)
        model.cube(leg, (x - 1, 0, -2.5), (x + 1, 1, 1.5), dark, name="foot")
        for dx in (-0.5, 0.5):
            rod(model, leg, (x + dx, 0.5, -2.5), (x + dx * 2.5, 0.5, -4.3), solid(p["chitin_dark"]), inflate=-0.25,
                name="toe")
    # the dark segmented belly in front, the shell of overlapping plates on its back and sides
    pc.rounded(model, body, (0, 7.5, -0.5), (10, 9, 9), belly(p), power=2.4, name="belly")
    for k, (y, size) in enumerate(((10.5, (12, 4, 8)), (7.5, (12, 4, 8)), (4.5, (11, 4, 7)))):
        pc.rounded(model, body, (0, y, 2.5 if k < 2 else 3.0), size, shell_plate(p, k + 2), power=2.8, name="shell",
                   plate_bottom=y - 2, plate_top=y + 2)
    # the head: a grey helmet with a flared brim over the dark face, the pink mouth under the brim
    head = model.bone("head", (0, 10, -1), body)
    pc.rounded(model, head, (0, 9, -2.5), (9, 5, 7), dark, power=2.6, name="face")
    helmet_paint = rc.helmet(p, 11, ("shell_shine", "shell_light", "shell", "brim", "shell_line"))
    dome(model, head, (0, 11, -1), (13, 5, 13), helmet_paint, power=2.2, name="helmet")
    pc.rounded(model, head, (0, 11.5, -1), (14, 1, 14), helmet_paint, power=2.4, name="brim")
    model.cube(head, (-4.5, 8, -7), (4.5, 11, -6), mouth_plate(p, MOUTH, 11, -4.5), name="mouth")
    model.cube(head, (-3.5, 6.5, -6.5), (3.5, 9.5, -5.5), solid(p["mouth"]), name="throat")
    jaw = model.bone("jaw", (0, 8, -6), head)
    model.cube(jaw, (-4.5, 6, -7), (4.5, 8, -6), mouth_plate(p, MOUTH, 11, -4.5), name="jaw")
    for name, side in (("antenna_left", -1), ("antenna_right", 1)):
        base = (side * 1.5, 15, -4.5)
        bone = model.bone(name, base, head)
        points = [base, (side * 2, 18.5, -6), (side * 3.5, 21.5, -6.5), (side * 5.5, 23, -5.5)]
        chain(model, bone, points, rc.limb(p), inflate=-0.25, name=name, joint=rc.limb(p), joint_inflate=-0.05)
    # the match over its head, its big red head on its left; the flame on it (glowing): two crossed planes and the
    # fire wrapping the top of the head
    match = model.bone("match", tuple(MATCH_PIVOT), body)
    mx, my, mz = MATCH_PIVOT
    hx, hy, hz = MATCH_HEAD
    model.cube(match, (hx + 2.5, my - 1, mz - 1), (7, my + 1, mz + 1), match_stick(p), name="match")
    pc.rounded(model, match, (hx, hy, hz), (6, 5, 5), match_head(p), power=2.2, name="match_head")
    fire = model.bone("flame", tuple(MATCH_HEAD), match)
    model.cube(fire, (hx - 3, hy, hz - 2.5), (hx + 3, hy + 3, hz + 2.5), ember(p), name="ember", glow=True)
    jet = model.bone("flame_jet", tuple(MATCH_HEAD), fire)  # the tongues of the flame, stretched when it is blown
    paint = flame(p, FLAME_LENGTH)
    for turn in (45, -45):
        model.cube(jet, (hx - 3.5, hy - 1, hz), (hx + 3.5, hy - 1 + FLAME_LENGTH, hz), paint, rotation=(0, turn, 0),
                   origin=tuple(MATCH_HEAD), name="flame", glow=True)
    # four thin arms: the upper ones up on the match, the lower ones out, clawed
    model.arms = {
        "arm_left": rc.arm(model, body, "arm_left", (-5, 10.5, 0.5), GRIP_LEFT, 5, 5, (-1, 0, 0.3), p),
        "arm_right": rc.arm(model, body, "arm_right", (5, 10.5, 0.5), GRIP_RIGHT, 5, 5, (1, 0, 0.3), p),
        "arm_left_lower": rc.arm(model, body, "arm_left_lower", (-4.5, 7, -1.5), (-9.5, 7.5, -3.5), 4, 4.5,
                                 (-0.3, -1, 0.6), p, claws=3),
        "arm_right_lower": rc.arm(model, body, "arm_right_lower", (4.5, 7, -1.5), (9.5, 7.5, -3.5), 4, 4.5,
                                  (0.3, -1, 0.6), p, claws=3),
    }
    return model


# --- its animations ------------------------------------------------------------------------------------------------
# rotations like in Blockbench: +x lowers the front of a bone (the jaw opens), -x raises it; positions: -z forward

RELEASES = {
    # the times the spells leave or land in their animations (the entity casts them 2 ticks later), and the lengths;
    # the blow of the attack lasts from its release to "blow_end"
    "pyrasite": {"attack": (0.75, 1.5), "cast": (0.4, 1.0), "blow_end": 1.2},
}


def head_at(head, direction):
    """Where to put the match (its pivot, its direction) for its head at `head`, pointing along `direction`."""
    d = np.array(direction, dtype=float)
    d /= np.linalg.norm(d)
    return tuple(np.array(head, dtype=float) - HEAD_REACH * d), tuple(d)


def oriented(model, anim, bone, axis_rest, frames):
    """Rotation keyframes turning a bone's axis_rest to a direction of the model at each frame (time, direction or
    None for the rest, easing), its parent posed by the keys already in the animation."""
    out, prev = [], None
    for t, direction, easing in frames:
        if direction is None:
            r = [0, 0, 0]
        else:
            mats = rc.pose_at(model, anim, t)
            parent = next(b for b in model.bones if b.name == bone).parent
            m, _ = mats[parent.name]
            local = np.linalg.solve(m, np.array(direction, dtype=float))
            r = rc.euler_anim(rc.rotation_between(axis_rest, local), prev)
        prev = r
        out.append((t, r, easing))
    return out


def blow(model, release, length, blow_end):
    """Souffle brûlant, after its AnimAttaque0: swings the match up and down on its left, strikes its head on the
    ground in front of it and scrapes it (it lights), raises it like a torch, then holds it in front of its mouth with
    its two left hands, breathes in and blows the flame forward from `release` to `blow_end`, and the match goes back
    over its head."""
    wind, strike, scrape, raised, hold = 0.18, 0.34, 0.44, 0.58, release - 0.08
    out, back = blow_end + 0.1, blow_end + 0.18
    anim = {"length": length, "loop": "once", "bones": {}}
    bones = anim["bones"]
    shakes = [release + 0.09 * (k + 1) for k in range(int(round((blow_end - release) / 0.09)) - 1)]
    bones["body"] = {
        "rotation": [(0, [0, 0, 0], None), (wind, [-8, 10, -6], S), (strike, [14, 18, 10], S), (scrape, [12, 10, 8], S),
                     (raised, [-4, 4, 2], S), (hold, [-10, 0, 0], S), (release, [10, 0, 0], O)]
                    + fam.shiver([10, 0, 0], shakes, 1.5) + [(blow_end, [8, 0, 0], S), (back, [0, 0, 0], S),
                                                             (length, [0, 0, 0], S)],
        "position": ease([(0, [0, 0, 0]), (wind, [0, 0.8, 0.5]), (strike, [0, -1, -1]), (scrape, [0, -0.8, -1]),
                          (raised, [0, 0.5, 0]), (hold, [0, 0.3, 0.8]), (release, [0, 0, -1]), (blow_end, [0, 0, -0.8]),
                          (back, [0, 0, 0]), (length, [0, 0, 0])]),
        "scale": ease([(0, [1, 1, 1]), (raised, [1, 1, 1]), (hold, [1.07, 1.05, 1.07]), (release, [0.95, 0.98, 0.95]),
                       (blow_end, [0.97, 0.99, 0.97]), (back, [1, 1, 1])])}
    bones["head"] = {"rotation": ease([(0, [0, 0, 0]), (wind, [-10, 10, 0]), (strike, [14, 10, 0]), (raised, [-12, 0, 0]),
                                       (hold, [-10, 0, 0]), (release, [8, 0, 0]), (blow_end, [6, 0, 0]),
                                       (back, [0, 0, 0])])}
    bones["jaw"] = {"rotation": ease([(0, [0, 0, 0]), (hold, [0, 0, 0]), (release, [16, 0, 0]), (blow_end, [14, 0, 0]),
                                      (out, [0, 0, 0])])}
    # the match: its head swung up, down on the ground, scraped, raised, then held level in front of its mouth
    frames = [(0, None, None)]
    for t, head, direction in ((wind, None, (-0.55, 0.75, 0.3)), (strike, (-12, 2.5, -6.5), (-0.4, -0.85, -0.35)),
                               (scrape, (-9.5, 2.5, -9.5), (-0.3, -0.85, -0.45)), (raised, (-5, 25, -6), (0.1, 0.97, -0.2)),
                               (hold, (-4.5, 9, -12), (0.25, 0.04, -0.97)),
                               (release, (-4.5, 9, -13), (0.25, 0.04, -0.97)),
                               (blow_end, (-4.5, 9, -12.5), (0.25, 0.04, -0.97)),
                               (out, (-5, 18, -7), (0.05, 0.95, -0.3))):
        if head is None:
            frames.append((t, (-1, 19, 1.5), direction))
        else:
            pivot, d = head_at(head, direction)
            frames.append((t, pivot, d))
    frames += [(back, (0, 19, 0.5), (-0.95, 0.3, 0)), (length, None, None)]
    bones["match"] = rc.placed_in_world(model, anim, "match", MATCH_PIVOT, (-1, 0, 0), ease(frames))
    # the flame: none until the scrape, up while it is held up, blown forward (stretched, flickering), then out
    flicker = [(t, [1.1, 2.3 if k % 2 == 0 else 1.9, 1.1], S) for k, t in enumerate(shakes)]
    bones["flame"] = {
        "scale": [(0, [0, 0, 0], None), (scrape - 0.02, [0, 0, 0], None), (scrape + 0.04, [1.35, 1.35, 1.35], O),
                  (scrape + 0.12, [1, 1, 1], S), (hold, [1, 1, 1], None), (release, [1.15, 1.15, 1.15], O),
                  (blow_end, [1.1, 1.1, 1.1], S), (out, [0, 0, 0], I), (length, [0, 0, 0], None)],
        "rotation": oriented(model, anim, "flame", (0, 1, 0), [
            (0, None, None), (scrape, (0, 1, 0), None), (raised, (0, 1, 0), S), (hold, (0, 1, 0.15), S),
            (release, (0, 0.12, -1), O), (blow_end, (0, 0.1, -1), S), (out, (0, 1, 0), S), (length, None, None)])}
    bones["flame_jet"] = {"scale": [(0, [1, 1, 1], None), (hold, [1, 1, 1], None), (release, [1.1, 2.2, 1.1], O)]
                          + flicker + [(blow_end, [1.05, 2.0, 1.05], S), (out, [1, 1, 1], S)]}
    for name in ("antenna_left", "antenna_right"):
        bones[name] = {"rotation": ease([(0, [0, 0, 0]), (strike, [20, 0, 0]), (strike + 0.1, [-10, 0, 0]),
                                         (hold, [-15, 0, 0]), (release, [12, 0, 0]), (blow_end, [8, 0, 0]),
                                         (length, [0, 0, 0])])}
    # the hands: the upper left one keeps its grip, the lower left one takes the match for the strike and the blow,
    # the upper right one lets go, then fans the flame
    times = [0, wind, strike, scrape, raised, hold, release, blow_end, out, back, length]
    rest_ends = (0, back, length)
    reach(model, anim, model.arms["arm_left"],
          ease([(t, None if t in (0, length) else at("match", GRIP_LEFT)) for t in times]))
    lower = [(t, None if t in (0, wind, back, length) else at("match", GRIP_LOWER)) for t in times]
    reach(model, anim, model.arms["arm_left_lower"], ease(lower))
    right = [(0, None), (wind, at("match", GRIP_RIGHT)), (strike, at("body", (9, 13, -3))),
             (scrape, at("body", (9, 12, -3))), (raised, at("body", (8.5, 13, -2))), (hold, at("body", (6, 11, -6))),
             (release, at("body", (4, 10, -10))), (blow_end, at("body", (5, 10.5, -9))), (out, at("body", (7, 14, -2))),
             (back, at("match", GRIP_RIGHT)), (length, None)]
    reach(model, anim, model.arms["arm_right"], ease(right))
    assert all(t in times for t in rest_ends)
    return only(model, anim)


def scream(model, release, length):
    """Cri de l'insecte ardent, after its AnimAttaque1: rears up, its mouth wide open, its lower claws raised, and
    screams at `release`, its whole body shaking, then settles."""
    up, end = release - 0.18, release + 0.42
    shakes = [release + 0.05 * (k + 1) for k in range(int((end - release) / 0.05))]
    anim = {"length": length, "loop": "once", "bones": {}}
    bones = anim["bones"]
    bones["body"] = {
        "rotation": [(0, [0, 0, 0], None), (up, [-14, 0, 0], O), (release, [-18, 0, 0], S)]
                    + fam.shiver([-18, 0, 0], shakes, 4) + [(end + 0.05, [-12, 0, 0], S), (length, [0, 0, 0], S)],
        "position": ease([(0, [0, 0, 0]), (up, [0, 1.5, 1]), (release, [0, 2, 1]), (end, [0, 1.5, 1]),
                          (length, [0, 0, 0])]),
        "scale": ease([(0, [1, 1, 1]), (up, [0.96, 1.06, 0.96]), (release, [1.06, 1.04, 1.06]), (end, [1.03, 1.02, 1.03]),
                       (length, [1, 1, 1])])}
    bones["head"] = {"rotation": [(0, [0, 0, 0], None), (up, [-14, 0, 0], O), (release, [-20, 0, 0], S)]
                     + fam.shiver([-20, 0, 0], shakes, 5, axis=1) + [(length, [0, 0, 0], S)]}
    bones["jaw"] = {"rotation": ease([(0, [0, 0, 0]), (up, [30, 0, 0]), (release, [48, 0, 0]), (end, [42, 0, 0]),
                                      (length, [0, 0, 0])])}
    for name, sign in (("antenna_left", 1), ("antenna_right", -1)):
        bones[name] = {"rotation": [(0, [0, 0, 0], None), (up, [-20, 0, sign * 12], O)]
                       + fam.shiver([-20, 0, sign * 12], shakes, 10) + [(length, [0, 0, 0], S)]}
    bones.update(hidden(model, ["flame"], length))
    times = [0, up, release, end, length]
    for name, point in (("arm_left_lower", (-9.5, 14, -3)), ("arm_right_lower", (9.5, 14, -3))):
        reach(model, anim, model.arms[name], ease([(t, None if t in (0, length) else at("body", point)) for t in times]))
    return only(model, anim)


def pyrasite_animations(model):
    attack_release, attack_length = RELEASES["pyrasite"]["attack"]
    cast_release, cast_length = RELEASES["pyrasite"]["cast"]
    free = ("arm_left_lower", "arm_right_lower")
    anims = {"animation.model.idle": rc.idle(model, free_arms=free),
             "animation.model.walk": rc.hop(model, 0.5, 1.2, 25, free_arms=free, arm_swing=20),
             "animation.model.run": rc.hop(model, 0.34, 2.2, 40, lean=10, sound="run", sway=4, nod=5, free_arms=free,
                                           arm_swing=35)}
    anims["animation.model.attack"] = blow(model, attack_release, attack_length, RELEASES["pyrasite"]["blow_end"])
    anims["animation.model.cast"] = scream(model, cast_release, cast_length)
    poses = [("animation.model.attack", 0.34), ("animation.model.attack", 0.58), ("animation.model.attack", 0.67),
             ("animation.model.attack", attack_release + 0.1), ("animation.model.cast", cast_release - 0.18),
             ("animation.model.cast", cast_release)]
    return anims, poses


def release_points(model, anims):
    """Where the flame is at the release of the attack, in blocks from the feet: x to its right, y up, z forward."""
    release = RELEASES["pyrasite"]["attack"][0]
    mats = rc.pose_at(model, anims["animation.model.attack"], release)
    hx, hy, hz = MATCH_HEAD
    return {"attack: the flame (head of the match)": rc.world(mats, "flame", MATCH_HEAD),
            "attack: the tip of the blown flame": rc.world(mats, "flame_jet", (hx, hy - 2 + FLAME_LENGTH, hz))}


def main():
    attack_release = RELEASES["pyrasite"]["attack"][0]
    cast_release = RELEASES["pyrasite"]["cast"][0]
    rc.run("pyrasite", pyrasite, pyrasite_animations, "pyrasite", release_points, [
        ("animation.model.walk", 0.125, 210),
        ("animation.model.attack", 0.18, 230), ("animation.model.attack", 0.34, 230),
        ("animation.model.attack", 0.58, 230), ("animation.model.attack", attack_release - 0.08, 230),
        ("animation.model.attack", attack_release + 0.1, 250), ("animation.model.attack", attack_release + 0.1, 130),
        ("animation.model.cast", cast_release, 200),
    ])


if __name__ == "__main__":
    main()
