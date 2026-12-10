"""The animations of the dustmight (Poupoussière of Dofus 3, monster 3939, bone 3063), made after the Dofus 3 sprites:
its model is the one of dustmight_simple.py, which plays them. See RELEASES for when the spells leave. When it attacks
it turns green and puffs up (its AnimAttaque0): a green twin of its body, hidden inside it, swells out over it while
the grey one shrinks inside, then shrinks back after the burst.

Its first model, much more detailed, was built here until the commit 720d1ff, where it can still be looked at.

Needs numpy and Pillow.
"""

import field_plants as fp
import gobball_family as fam
import pichons as pc
from gobball_family import I, O, S

keys, once, only, swing = fp.keys, fp.once, fp.only, pc.swing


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
