"""
The arachmutated (Arakmuté of Dofus 3, monster 4818, bone 3137), made after its Dofus 3 sprites (dofus-tools/monstres/
souterrains_astrub/arakmute) in the Minecraft style of the gobball and of the piwi: few big boxes, axis aligned, two or
three close tones per material.

What tells it apart: a dark olive ball of fur, almost black below, the lower edges of its two layers cut in teeth,
covered with cream eyes of all sizes ringed with dark violet which all look somewhere else, one of them much bigger than
the others in front; six long thin legs, up then down, dark with stripes of dull yellow and blue, which carry it high.

Writes:
- src/client/resources/assets/dofuscraft/geckolib/models/arachmutated.geo.json
- src/client/resources/assets/dofuscraft/textures/entity/mob/arachmutated.png
- src/client/resources/assets/dofuscraft/geckolib/animations/arachmutated.animation.json: idle, walk, run (leaps, as in
  Dofus), dust (Jet de Poussière), look (Regard Effrayant) and burst (it blows itself up, its AnimAttaque0)
- <models folder>/arachmutated.bbmodel and .png, to edit it in Blockbench (not overwritten without --force)
- previews in --preview <folder>

Run with: python tools/models/arachmutated.py [--models E:/Desktop/dofuscraft_models] [--preview <folder>]
[--no-export] [--force]. Needs numpy and Pillow.
"""
import math
from pathlib import Path

import numpy as np

import field_plants as fp
import gobball_family as fam
import model_kit as kit
import prespic as pr
import sacarid as sc
from gobball_family import I, O, S, rgb

fam.SPRITES = Path("E:/Desktop/dofus-tools/monstres/souterrains_astrub")

cast, only = pr.cast, fp.only

PALETTE = {
    # its fur: (light, base, dark) of its two layers
    "mantle": (rgb("#505010"), rgb("#46460c"), rgb("#3b3b09")),
    "belly": (rgb("#26260a"), rgb("#1f1f08"), rgb("#171706")),
    "eye": rgb("#f7edc2"), "eye_dark": rgb("#d9cb98"), "pupil": rgb("#0b0a10"),
    "ring": rgb("#3e2b47"),
    "leg": rgb("#17181c"), "leg_yellow": rgb("#615a18"), "leg_blue": rgb("#23455c"),
}


# --- materials ----------------------------------------------------------------------------------------------------

AXES = {"north": (0, 1), "south": (0, 1), "east": (2, 1), "west": (2, 1), "up": (0, 2)}


def fur(colors, depth=2, tooth=3):
    """A layer of fur, open below, its lower edge cut in teeth."""
    return pr.quills((*colors, colors[1]), depth=depth, tooth=tooth)


def eyed(p, coat, eyes):
    """A coat of fur with eyes painted on it, ringed with violet, the small ones only above and on one side. `eyes`: for
    each face, its eyes as (column, row, size, the column and the row of the pupil in the eye), counted from the lowest
    coordinates of the face (from its front on its sides and on top)."""
    def paint(ctx):
        u, v = (int(ctx.local[axis] - ctx.cube.frm[axis]) for axis in AXES.get(ctx.face, (0, 2)))
        for column, row, size, look_u, look_v in eyes.get(ctx.face, ()):
            du, dv = u - column, v - row
            if 0 <= du < size and 0 <= dv < size:
                return p["pupil"] if (du, dv) == (look_u, look_v) else p["eye"]
            above, aside = 0 <= du < size and dv == size, 0 <= dv < size and du == (size if look_u == 0 else -1)
            if above or aside or size > 2 and (0 <= du < size and dv == -1 or 0 <= dv < size and du in (-1, size)):
                return p["ring"]
        return coat(ctx)

    return paint


def bulging(p, face, pupil, rounded=False):
    """A bulging eye: a box whose `face` holds its pupil, a set of (column, row) texels, the corners of the biggest one
    cut round; a dark ring where it comes out of the fur."""
    axis = {"north": 2, "south": 2, "up": 1}[face]

    def paint(ctx):
        c = ctx.cube
        if ctx.face == face:
            a, b = AXES[face]
            u, v = (int(ctx.local[k] - c.frm[k]) for k in (a, b))
            last = (round(c.to[a] - c.frm[a]) - 1, round(c.to[b] - c.frm[b]) - 1)
            if rounded and u in (0, last[0]) and v in (0, last[1]):
                return p["ring"]
            if (u, v) in pupil:
                return p["pupil"]
            return p["eye"]
        out = c.to[1] - ctx.local[1] if face == "up" else ctx.local[2] - c.frm[2] if face == "north" else \
            c.to[2] - ctx.local[2]
        return p["eye_dark"] if out < 1 and ctx.normal[axis] == 0 else p["ring"]

    return paint


def striped(p, pattern):
    """A leg striped along its length, from its top or its hip: D dark, Y dull yellow, B blue."""
    colors = {"D": p["leg"], "Y": p["leg_yellow"], "B": p["leg_blue"]}

    def paint(ctx):
        c = ctx.cube
        along = c.to[2] - ctx.local[2] if c.to[2] - c.frm[2] > 1.5 else c.to[1] - ctx.local[1]
        return colors[pattern[min(int(along), len(pattern) - 1)]]

    return paint


# --- the model ----------------------------------------------------------------------------------------------------

# its legs: the side (-1 left), how far back the hip is, the yaw from straight ahead
LEGS = {"front_left": (-1, -2.5, 58), "middle_left": (-1, 0, 90), "back_left": (-1, 2.5, 122),
        "front_right": (1, -2.5, 58), "middle_right": (1, 0, 90), "back_right": (1, 2.5, 122)}
HIP, THIGH, SHIN = 6, 5, 9.5  # the height of its hips, the lengths of a leg to its knee and from it to the ground
RAISED = 40  # its thighs at rest, in degrees above the horizontal


def shin_angle(raised, height=HIP):
    """The angle from the vertical a shin must have to reach the ground, its thigh `raised`, its hip at `height`."""
    return math.degrees(math.acos(max(-1.0, min(1.0, (height + THIGH * math.sin(math.radians(raised)) - 0.1) / SHIN))))


BIG_EYE = (-2.5, 8.5, -6)  # the middle of the biggest eye


def build():
    p = PALETTE
    model, root = fp.frame("arachmutated")
    spider = model.bone("spider", (0, 8, 0), root)

    # its legs, built pointing forward then turned: a thigh going up, a shin going down
    for name, (side, back, yaw) in LEGS.items():
        x = 3 * side
        leg = model.bone(f"leg_{name}", (x, HIP, back), spider, rotation=(RAISED, -side * yaw, 0))
        model.cube(leg, (x - 0.5, HIP - 0.5, back - THIGH - 0.5), (x + 0.5, HIP + 0.5, back + 0.5),
                   striped(p, "DDDDYB"), name="thigh")
        shin = model.bone(f"shin_{name}", (x, HIP, back - THIGH), leg, rotation=(shin_angle(RAISED) - RAISED, 0, 0))
        model.cube(shin, (x - 0.5, HIP - SHIN, back - THIGH - 0.5), (x + 0.5, HIP + 0.5, back - THIGH + 0.5),
                   striped(p, "BDYYDDBYDD"), name="shin")

    # its body: a layer of dark fur under one of olive fur, and one more texel on top
    body = model.bone("body", (0, 8, 0), spider)
    model.cube(body, (-4.5, 4, -4), (4.5, 11, 4), eyed(p, fur(p["belly"]), {
        "north": [(5, 2, 2, 0, 0)], "south": [(5, 1, 3, 2, 1)]}), name="belly")
    model.cube(body, (-5.5, 9, -5), (5.5, 14, 5), eyed(p, fur(p["mantle"]), {
        "east": [(2, 1, 3, 0, 1), (7, 2, 2, 1, 1)], "west": [(6, 1, 3, 1, 0), (2, 1, 2, 0, 1)],
        "south": [(8, 2, 2, 0, 1)]}), name="mantle")
    model.cube(body, (-4, 14, -4), (4, 15, 4), eyed(p, pr.patches(*p["mantle"]), {"up": [(3, 1, 2, 1, 0)]}), name="top")

    # its bulging eyes: the biggest one, off centre, and four others; the pupils of the two in front move
    for name, center, frm, to, face, pupil in (
            ("eye_big", (-2.5, 8.5, -4), (-5, 6, -6), (0, 11, -4), "north", ()),
            ("eye_small", (3, 11.5, -5), (1.5, 10, -6), (4.5, 13, -5), "north", ()),
            ("eye_top_left", (-4, 14, 3), (-5.5, 14, 1.5), (-2.5, 16, 4.5), "up", {(0, 1)}),
            ("eye_top_right", (4, 14, 3), (2.5, 14, 1.5), (5.5, 16, 4.5), "up", {(2, 0)}),
            ("eye_back", (-2, 9.5, 5), (-4, 8, 5), (0, 12, 6), "south", {(1, 1)})):
        model.cube(model.bone(name, center, body), frm, to, bulging(p, face, pupil, name == "eye_big"), name="eye")
    for name, frm, to in (("big", (-4, 7, -6.1), (-3, 9, -5.1)), ("small", (3.4, 11, -6.1), (4.4, 12, -5.1))):
        eye = next(bone for bone in model.bones if bone.name == f"eye_{name}")
        pupil = model.bone(f"pupil_{name}", tuple((a + b) / 2 for a, b in zip(frm, to)), eye)
        model.cube(pupil, frm, to, lambda ctx: p["pupil"], name="pupil")
    return model


# --- animations ---------------------------------------------------------------------------------------------------
# rotations like in Blockbench: +x lowers the front of a bone, -x raises it, +y turns it to its left; positions: -z
# forward

def legs(raised=RAISED, shin=None, forward=0, height=HIP, only=None):
    """A pose of its legs: their thighs `raised` in degrees above the horizontal, their shins `shin` degrees out of the
    vertical (on the ground, the hips at `height`, if not given), swung `forward` in degrees."""
    shin = shin_angle(raised, height) if shin is None else shin
    pose = {}
    for name, (side, _, _) in LEGS.items():
        if only is None or name in only:
            pose[f"leg_{name}"] = {"rotation": [round(RAISED - raised, 2), -side * forward, 0]}
            pose[f"shin_{name}"] = {"rotation": [round(shin_angle(RAISED) - RAISED - (shin - raised), 2), 0, 0]}
    return pose


TRIPODS = (("front_left", "middle_right", "back_left"), ("front_right", "middle_left", "back_right"))


def track(frames):
    """The channels of an animation from poses: frames (time, pose, easing), every pose giving the same channels."""
    bones = {}
    for k, (t, pose, easing) in enumerate(frames):
        for bone, channels in pose.items():
            for channel, value in channels.items():
                bones.setdefault(bone, {}).setdefault(channel, []).append((t, value, None if k == 0 else easing))
    return bones


def idle(model, length=4.0):
    """It breathes, its pupils jumping from one side to the other, its other eyes jerking and blinking one after the
    other, its body twitching, a leg lifted now and then."""
    L = length

    def jumps(*looks):
        """The positions of a pupil, or the jerks of an eye, which stay until the next one: (time, x, y)."""
        keys, at = [(0, [0, 0, 0], None)], [0, 0, 0]
        for t, x, y in (*looks, (L - 0.2, 0, 0)):
            keys.append((t, at, None))
            at = [x, y, 0]
            keys.append((round(t + 0.07, 3), at, S))
        return keys + [(L, [0, 0, 0], None)]

    def blinks(axis, *times):
        """An eye shut for an instant."""
        shut = [1, 1, 1]
        shut[axis] = 0.2
        keys = [(0, [1, 1, 1], None)]
        for t in times:
            keys += [(t, [1, 1, 1], None), (round(t + 0.07, 3), shut, S), (round(t + 0.18, 3), [1, 1, 1], S)]
        return keys + [(L, [1, 1, 1], None)]

    def steps(name, at):
        down, up = legs(only=[name]), legs(62, 5, 14, only=[name])
        return track([(0, down, None), (at, down, None), (at + 0.1, up, S), (at + 0.2, down, S), (L, down, None)])

    bones = {
        "body": {
            "position": [(0, [0, 0, 0], None), (L * 0.2, [0, -0.6, 0], S), (L * 0.4, [0, 0, 0], S),
                         (L * 0.6, [0, -0.6, 0], S), (L * 0.8, [0, 0, 0], S), (L, [0, 0, 0], S)],
            "rotation": [(0, [0, 0, 0], None), (0.5, [0, 0, 0], None), (0.56, [0, 7, 2], S), (0.62, [0, 2, -2], S),
                         (0.7, [0, 8, 0], S), (1.5, [2, 8, 0], S), (1.56, [0, -9, -2], S), (1.64, [0, -4, 2], S),
                         (1.72, [0, -8, 0], S), (2.7, [0, -8, 0], S), (2.8, [0, 0, 0], S), (3.3, [0, 0, 0], None),
                         (3.35, [0, 0, 5], S), (3.41, [0, 0, -5], S), (3.47, [0, 0, 4], S), (3.53, [0, 0, -3], S),
                         (3.6, [0, 0, 0], S), (L, [0, 0, 0], None)]},
        # the pupil of the big eye from its lower left to its right, up, down to the middle
        "pupil_big": {"position": jumps((0.45, -2, 0), (0.95, -2, 1), (1.5, 0, 1), (2.1, -1, -1), (2.7, -2, 0.5), (3.3, -1, 0))},
        "pupil_small": {"position": jumps((0.7, 1.8, 0), (1.25, 0.9, 0.9), (1.9, 0, 0.9), (2.4, 1.8, -0.9), (3.0, 0.9, 0))},
        "eye_big": {"scale": [(0, [1, 1, 1], None), (3.3, [1, 1, 1], None), (3.4, [1.15, 1.15, 1.3], S),
                              (3.62, [1, 1, 1], S), (L, [1, 1, 1], None)]},
        "eye_small": {"scale": blinks(1, 1.18)},
        "eye_back": {"position": jumps((0.7, 0.6, 0.3), (1.6, -0.5, -0.3), (2.6, 0.3, 0.5)), "scale": blinks(1, 2.1)},
        "eye_top_left": {"position": jumps((0.3, 0, -0.5), (1.3, 0, 0.4), (2.2, 0, -0.4)), "scale": blinks(1, 1.85)},
        "eye_top_right": {"position": jumps((0.9, 0, -0.5), (1.9, 0, 0.4), (2.9, 0, -0.5)), "scale": blinks(1, 0.5, 2.5)},
    }
    for name, at in (("front_right", 0.55), ("back_left", 1.6), ("middle_left", 2.3), ("front_left", 2.75)):
        bones.update(steps(name, at))
    return only(model, {"length": L, "loop": "loop", "bones": bones})


def scuttle(model, length=0.36):
    """Its walk: three legs on the ground, the three others thrown forward, in turn, its body shaking on them."""
    h, q = length / 2, length / 4
    bones = {"body": {"position": [(0, [0, -0.3, 0], None), (q, [0, 0.5, 0], S), (h, [0, -0.3, 0], S),
                                   (3 * q, [0, 0.5, 0], S), (length, [0, -0.3, 0], S)],
                      "rotation": [(0, [2, 4, 3], None), (h, [2, -4, -3], S), (length, [2, 4, 3], S)]}}
    for k, tripod in enumerate(TRIPODS):
        back, air, front = legs(forward=-24, only=tripod), legs(64, 8, 0, only=tripod), legs(forward=18, only=tripod)
        middle = legs(only=tripod)
        bones.update(track([(0, back, None), (q, air, S), (h, front, S), (3 * q, middle, None), (length, back, None)]
                           if k == 0 else
                           [(0, front, None), (q, middle, None), (h, back, None), (3 * q, air, S), (length, front, S)]))
    return only(model, {"length": length, "loop": "loop", "sounds": [(0.0, "walk"), (h, "walk")], "bones": bones})


def leaps(model, length=0.5):
    """Its run, as in Dofus: low leaps one after the other, its legs trailing behind it, then thrown forward."""
    L = length

    def pose(height, sink, tilt, stretch, limbs):
        return {"spider": {"position": [0, height, 0]}, **limbs,
                "body": {"position": [0, sink, 0], "rotation": [tilt, 0, 0],
                         "scale": [1 - stretch / 2, 1 + stretch, 1 - stretch / 2]}}

    landed = pose(-1.5, -0.8, 6, -0.1, legs(34, height=HIP - 1.5, forward=8))
    pushing = pose(0, 0.8, -8, 0.06, legs(20, forward=-25))
    trailing = pose(5.5, 0, 4, 0, legs(-5, 38, -38))
    reaching = pose(4, 0, 10, 0, legs(25, 15, 26))
    return only(model, {"length": L, "loop": "loop", "sounds": [(0.0, "run"), (0.1, "run")], "bones": track([
        (0, landed, None), (L * 0.22, pushing, S), (L * 0.5, trailing, O), (L * 0.78, reaching, S), (L, landed, I)])})


# the times the spells leave in their animations (the entity casts them 2 ticks later), and their lengths
RELEASES = {"dust": (0.55, 1.3), "look": (0.7, 1.6), "burst": (0.6, 1.0)}

CROUCHED = {"spider": {"position": [0, -2, 0]}, "body": {"position": [0, -1, 0], "scale": [1.08, 0.88, 1.08]},
            **legs(34, height=HIP - 2)}


def eyes(scale, depth=None):
    """Its bulging eyes grown by `scale`."""
    depth = depth or scale
    pose = {name: {"scale": [scale, scale, depth]} for name in ("eye_big", "eye_small", "eye_back")}
    pose.update({name: {"scale": [scale, (1 + depth) / 2, scale]} for name in ("eye_top_left", "eye_top_right")})
    return pose


def dust(model, release, length):
    """Jet de Poussière: crouches, rises a little turning on itself twice, its legs hanging, rears up, then jerks its
    whole body forward at `release`: the dust flies off its front. It drops back on its legs."""
    up = {"spider": {"position": [0, 6, 0]}, "body": {"scale": [0.95, 1.06, 0.95]}, **legs(10, 12)}
    reared = {"spider": {"position": [0, 7.5, 1.5], "rotation": [-20, 0, 0]}, **legs(30, 30, -10)}
    thrown = {"spider": {"position": [0, 5.5, -4], "rotation": [24, 0, 0]}, "body": {"scale": [1.05, 0.95, 1.12]},
              **legs(50, 45, 32), **eyes(1.12)}
    after = {"spider": {"position": [0, 5, -3], "rotation": [14, 0, 0]}, **legs(30, 25, 10)}
    anim = cast(model, length, [(0, {}, None), (0.15, CROUCHED, S), (0.28, up, O), (release - 0.1, reared, S),
                                (release, thrown, I), (release + 0.14, after, S), (release + 0.3, CROUCHED, I),
                                (release + 0.46, {"body": {"position": [0, 0.6, 0]}}, S), (length, {}, S)])
    # two turns in the air, dropped at once when it faces its target again (or it would unwind them)
    start, end = 0.17, release - 0.1
    turn = anim["bones"]["spider"]["rotation"]
    anim["bones"]["spider"]["rotation"] = [k for k in turn if k[0] < start] + [
        (start, [0, 0, 0], None), (round(end - 0.001, 3), [-20, 720, 0], S), (end, [-20, 0, 0], None)] + [
        k for k in turn if k[0] > end]
    return anim


def look(model, release, length):
    """Regard Effrayant: crouches, rises a block up in the air and hangs there trembling, its legs dangling, its eyes
    growing, then drops and slams on the ground at `release`, its legs spread, its eyes bulging at its target."""
    top, drop = 0.36, release - 0.1
    hanging = {"spider": {"position": [0, 15, 0]}, "body": {"scale": [0.95, 1.07, 0.95]}, **legs(-42, 8), **eyes(1.1)}
    slam = {"spider": {"position": [0, -2, 0]}, "body": {"position": [0, -1.2, 0], "rotation": [-6, 0, 0],
                                                         "scale": [1.16, 0.8, 1.16]},
            **legs(14, height=HIP - 2), **eyes(1.45, 1.9)}
    staring = {**slam, "body": {"position": [0, -0.4, -0.5], "rotation": [-8, 0, 0], "scale": [1.04, 0.97, 1.04]},
               **eyes(1.35, 1.6)}
    rising = {"spider": {"position": [0, -1, 0]}, "body": {"position": [0, -0.5, 0]}, **legs(30, height=HIP - 1),
              **eyes(1.1)}
    frames = [(0, {}, None), (0.18, CROUCHED, S), (top - 0.06, {**hanging, "spider": {"position": [0, 13.5, 0]}}, O)]
    count = int(round((drop - top) / 0.04))
    for k in range(count + 1):
        side, grown = 1 if k % 2 == 0 else -1, 1.1 + 0.3 * k / count
        frames.append((round(top + 0.04 * k, 3), {
            **hanging, "spider": {"position": [0.5 * side, 15 + 1.5 * k / count, 0], "rotation": [0, 4 * side, 3 * side]},
            **eyes(grown)}, S))
    return cast(model, length, frames + [(release, slam, I), (release + 0.12, staring, S),
                                         (release + 0.5, staring, None), (release + 0.68, rising, S), (length, {}, S)])


def burst(model, release, length):
    """Its AnimAttaque0: crouches, shakes and swells, then leaps forward, its legs trailing behind it, and bursts at
    `release`: nothing is left of it until the end, which it holds (it may be the way it dies)."""
    swollen, leap = 0.18, release - 0.18
    frames = [(0, {}, None), (0.12, CROUCHED, S)]
    count = int(round((leap - swollen) / 0.04))
    for k in range(count + 1):
        side, grown = 1 if k % 2 == 0 else -1, 1.08 + 0.22 * k / count
        frames.append((round(swollen + 0.04 * k, 3), {
            "spider": {"position": [0, -1.5, 1.5 * k / count]},
            "body": {"position": [0.5 * side, 0.8, 0], "rotation": [-5, 3 * side, 5 * side],
                     "scale": [grown, grown * (1.04 if side > 0 else 0.94), grown]},
            **legs(36, height=HIP - 1.5), **eyes(1 + 0.3 * k / count)}, S))
    leaping = {"spider": {"position": [0, 6, -12], "rotation": [8, 0, 0]}, "body": {"scale": [1.25, 1.2, 1.4]},
               **legs(0, 50, -42), **eyes(1.35)}
    last = {**leaping, "spider": {"position": [0, 6.5, -15], "rotation": [14, 0, 0], "scale": [1.15, 1.15, 1.15]},
            "body": {"scale": [1.5, 1.5, 1.5]}}
    gone = {**last, "spider": {**last["spider"], "scale": [0, 0, 0]}}
    return {**cast(model, length, frames + [(release - 0.06, leaping, O), (round(release - 0.001, 3), last, None),
                                            (release, gone, None), (length, gone, None)]), "loop": "hold"}


def animations(model):
    anims = {"animation.model.idle": idle(model), "animation.model.walk": scuttle(model),
             "animation.model.run": leaps(model), "animation.model.dust": dust(model, *RELEASES["dust"]),
             "animation.model.look": look(model, *RELEASES["look"]),
             "animation.model.burst": burst(model, *RELEASES["burst"])}
    return anims, [(animation, time) for animation, time, _ in SHOTS]


def placed(model, pose, bone, point):
    """Where a point of a bone is in a pose, in units from the feet."""
    m, o = kit.bone_matrices(model, pose)[bone]
    return m @ np.array(point, dtype=float) + o


def corners(model, pose):
    """The corners of all its cubes in a pose."""
    matrices = kit.bone_matrices(model, pose)
    points = []
    for cube in model.cubes():
        m, o = matrices[cube.bone.name]
        rot, origin = kit.euler_matrix(*cube.rotation), np.array(cube.origin)
        for corner in np.array(np.meshgrid(*zip(cube.frm, cube.to))).T.reshape(-1, 3):
            points.append(m @ (rot @ (corner - origin) + origin) + o)
    return np.array(points)


def report(model, anims):
    """Its size, where the spells leave, in units from the feet: x to its right, y up, z forward; the lowest point of
    each animation."""
    size = corners(model, None)
    print("  from", size.min(0).round(1), "to", size.max(0).round(1))
    poses = kit.animation_json(anims)["animations"]
    for label, spell, bone, point in (("dust: the middle of its front", "dust", "body", (0, 9.5, -5)),
                                      ("look: its biggest eye", "look", "eye_big", BIG_EYE),
                                      ("look: the ground under it", "look", "spider", (0, 2, 0)),
                                      ("burst: its middle", "burst", "spider", (0, 8, 0))):
        pose = kit.pose_from_animation(poses[f"animation.model.{spell}"], RELEASES[spell][0])
        x, y, z = placed(model, pose, bone, point)
        print(f"  {label} at the release: x {x:+.1f}, y {y:+.1f}, z {-z:+.1f} units from the feet")
    for name, animation in poses.items():
        low = min((corners(model, kit.pose_from_animation(animation, t))[:, 1].min(), round(float(t), 2))
                  for t in np.linspace(0, animation["animation_length"], 60))
        print(f"  {name}: lowest point {low[0]:+.2f} at {low[1]}")


DUST, LOOK, BURST = (RELEASES[spell][0] for spell in ("dust", "look", "burst"))
SHOTS = [("animation.model.idle", 0.6, "idle"), ("animation.model.idle", 3.4, "idle: twitching"),
         ("animation.model.walk", 0.09, "walk"), ("animation.model.walk", 0.18, "walk"),
         ("animation.model.run", 0.11, "run: pushing"), ("animation.model.run", 0.25, "run: leaping"),
         ("animation.model.run", 0.39, "run: reaching"), ("animation.model.run", 0.0, "run: landed"),
         ("animation.model.dust", 0.15, "dust: crouch"), ("animation.model.dust", 0.31, "dust: turning"),
         ("animation.model.dust", DUST - 0.1, "dust: rearing up"), ("animation.model.dust", DUST, "dust (release)"),
         ("animation.model.look", 0.3, "look: rising"), ("animation.model.look", LOOK - 0.1, "look: hanging"),
         ("animation.model.look", LOOK, "look: slam (release)"), ("animation.model.look", LOOK + 0.3, "look: staring"),
         ("animation.model.burst", 0.12, "burst: crouch"), ("animation.model.burst", 0.4, "burst: swelling"),
         ("animation.model.burst", BURST - 0.06, "burst: leap"),
         ("animation.model.burst", BURST - 0.002, "burst: just before the release")]


def main():
    sc.run("arachmutated", build, animations, "arakmute", 12, SHOTS, texture_width=64, report=report)


if __name__ == "__main__":
    main()
