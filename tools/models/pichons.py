"""The animations of the five snappers (Pichons of Dofus 3, monsters 920 to 924), made after the Dofus 3 sprites: their
models are the ones of pichons_simple.py, which plays them. It also holds the shapes and the paints other scripts
share: rounded(), plane(), eyeball(), fin(), glowmask().

Their first models, much more detailed, were built here until the commit 720d1ff, where they can still be looked at.

Needs numpy and Pillow.
"""
from pathlib import Path

import numpy as np
from PIL import Image

import gobball_family as fam
import model_kit as kit
from gobball_family import I, O, S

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
