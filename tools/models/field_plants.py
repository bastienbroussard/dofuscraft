"""The animations of the plants of the fields of Astrub (Plantes des champs of Dofus 3, race 10) and of their boss, made
after the Dofus 3 sprites: their models are the ones of field_plants_simple.py and flowers_simple.py, which play them.
See RELEASES for when the spells leave. It also holds what other mobs share: frame(), bounds(), only() and the leaves.

Their first models, much more detailed, were built here until the commit 720d1ff, where they can still be looked at.

Needs numpy and Pillow.
"""
from pathlib import Path

import numpy as np

import gobball_family as fam
import model_kit as kit
import pichons as pc
from gobball_family import I, O, S, cell, noise

fam.SPRITES = Path("E:/Desktop/dofus-tools/monstres/plantes_des_champs")


# --- materials ----------------------------------------------------------------------------------------------------

def lit(light, base, dark, speckle=None, amount=0.0, seed=1):
    """Lit from above: light on top, dark below, a few speckles of another color on the sides."""

    def paint(ctx):
        if ctx.normal[1] > 0.5:
            color = light
        elif ctx.normal[1] < -0.5:
            color = dark
        else:
            color = base
        if speckle and ctx.normal[1] > -0.5 and noise(*cell(ctx), seed) < amount:
            color = speckle
        return color

    return paint


# --- the plants ---------------------------------------------------------------------------------------------------

def frame(name):
    model = kit.Model(name)
    root = model.bone(name, (0, 0, 0))
    return model, root


# --- animations ---------------------------------------------------------------------------------------------------
# rotations like in Blockbench: +x lowers the front of a bone (a leg swings back), -x raises it; positions: -z forward

swing = pc.swing


def only(model, animation):
    animation["bones"] = {b: c for b, c in animation["bones"].items() if pc.has(model, b)}
    return animation


def gait(model, length, leg_swing, bounce, arm_swing=0.0, sway=3.0, nod=3.0, lean=0.0, sound="walk", hop=False):
    """A walk or a run on two legs (or hops on a pole): legs swinging, the body bobbing and swaying, the head
    nodding, the arms swinging against the legs."""
    h, q = length / 2, length / 4
    bones = {
        "body": {"position": [(0, [0, 0, 0], None), (q, [0, bounce, 0], O), (h, [0, 0, 0], I),
                              (3 * q, [0, bounce, 0], O), (length, [0, 0, 0], I)],
                 "rotation": [(0, [lean, 0, sway], None), (h, [lean, 0, -sway], S), (length, [lean, 0, sway], S)]},
        "head": {"rotation": [(0, [nod, 0, 0], None), (q, [-nod, 0, 0], S), (h, [nod, 0, 0], S),
                              (3 * q, [-nod, 0, 0], S), (length, [nod, 0, 0], S)]},
        "leg_left": {"rotation": swing(length, leg_swing, 0)},
        "leg_right": {"rotation": swing(length, leg_swing, 0.5)},
        "arm_left": {"rotation": swing(length, arm_swing, 0.5)},
        "arm_right": {"rotation": swing(length, arm_swing, 0)},
        "petals": {"rotation": swing(length, 4, 0.5, axis=2)},
        "leaf": {"rotation": swing(length, 10, 0.5)},
        "curl": {"rotation": swing(length, 8, 0.5)},
        "hair": {"rotation": swing(length, 8, 0.5, axis=2)},
        "sprout": {"rotation": swing(length, 10, 0.5)},
        "collar": {"rotation": swing(length, 3, 0.5, axis=2)},
    }
    if hop:
        bones["body"]["scale"] = [(0, [1.08, 0.9, 1.08], None), (q, [0.96, 1.06, 0.96], O), (h, [1.08, 0.9, 1.08], I),
                                  (3 * q, [0.96, 1.06, 0.96], O), (length, [1.08, 0.9, 1.08], I)]
    return only(model, {"length": length, "loop": "loop", "sounds": [(0.0, sound), (h, sound)], "bones": bones})


def idle(model, length=3.0):
    L = length
    return only(model, {"length": L, "loop": "loop", "bones": {
        "body": {"position": [(0, [0, 0, 0], None), (L / 2, [0, -0.3, 0], S), (L, [0, 0, 0], S)]},
        "head": {"rotation": [(0, [0, 0, 0], None), (L * 0.3, [-3, 8, 2], S), (L * 0.5, [-3, 8, 2], None),
                              (L * 0.8, [2, -6, -1], S), (L, [0, 0, 0], S)]},
        "petals": {"rotation": [(0, [0, 0, 0], None), (L / 2, [0, 0, 6], S), (L, [0, 0, 0], S)]},
        "leaf": {"rotation": swing(L, 6)},
        "curl": {"rotation": swing(L, 6)},
        "hair": {"rotation": swing(L, 5, axis=2)},
        "sprout": {"rotation": swing(L, 8, axis=2)},
        "arm_left": {"rotation": swing(L, 5, axis=2)},
        "arm_right": {"rotation": swing(L, 5, 0.5, axis=2)},
        "mouth": {"scale": [(0, [1, 1, 1], None), (L * 0.6, [1, 1, 1], None), (L * 0.66, [1.1, 1.3, 1], S),
                            (L * 0.75, [1, 1, 1], S)]},
    }})


def locomotion(model, walk=(0.5, 30, 0.5, 25), run=(0.32, 45, 1.0, 40), hop=False):
    """idle, walk and run: (length, leg swing, bounce, arm swing) of each."""
    wl, ws, wb, wa = walk
    rl, rs, rb, ra = run
    return {"animation.model.idle": idle(model),
            "animation.model.walk": gait(model, wl, ws, wb, wa, hop=hop),
            "animation.model.run": gait(model, rl, rs, rb, ra, sway=4, nod=5, lean=8, sound="run", hop=hop)}


def keys(*frames):
    """Keyframes from (time, vector) pairs, eased in and out, the first without easing."""
    return [(t, list(v), None if k == 0 else S) for k, (t, v) in enumerate(frames)]


def once(model, length, bones):
    return only(model, {"length": length, "loop": "once", "bones": bones})


# the times the spells leave or land in their animations (the entities cast them 2 ticks later), and their lengths
RELEASES = {
    "wild_sunflower": {"attack": (0.45, 1.0), "cast": (0.35, 0.9)},
    "demonic_rose": {"attack": (0.35, 0.8), "cast": (0.4, 0.9)},
    "evil_dandelion": {"attack": (0.35, 0.8), "cast": (0.35, 0.85)},
    "scarecro": {"attack": (0.4, 1.0), "cast": (0.5, 1.2)},
    "country_guardian": {"attack": (0.4, 1.0), "cast": (0.5, 1.3)},
    "famished_sunflower": {"attack": (0.4, 1.0), "cast": (0.5, 1.3), "summon": (0.6, 1.4), "lash": (0.45, 1.1),
                           "charge": (1.6, 2.3), "spin": (0.3, 1.5), "spawn": (1.2, 2.8)},
}


def sunflower_root(model, release, length):
    """Racine Pivotante: rears its head, lifts its right foot, stamps and twists it into the ground at `release`, its
    head thrown forward (a root bursts under its target)."""
    up = release - 0.2
    return once(model, length, {
        "head": {"rotation": keys((0, [0, 0, 0]), (up, [-22, 0, 0]), (release, [18, 0, 0]), (release + 0.25, [10, 0, 0]),
                                  (length, [0, 0, 0]))},
        "body": {"rotation": keys((0, [0, 0, 0]), (up, [-6, -15, 0]), (release, [6, 20, 0]), (release + 0.25, [4, 15, 0]),
                                  (length, [0, 0, 0])),
                 "position": keys((0, [0, 0, 0]), (up, [0, 0.8, 0]), (release, [0, -0.6, 0]), (length, [0, 0, 0]))},
        "leg_right": {"rotation": keys((0, [0, 0, 0]), (up, [-50, 0, 0]), (release, [5, 0, 0]), (release + 0.25, [0, 0, 0]),
                                       (length, [0, 0, 0])),
                      "position": keys((0, [0, 0, 0]), (up, [0, 2, 0]), (release, [0, 0, 0]))},
        "petals": {"rotation": keys((0, [0, 0, 0]), (release, [0, 0, 0]), (release + 0.1, [0, 0, 12]),
                                    (release + 0.25, [0, 0, -8]), (length, [0, 0, 0]))},
    })


def spit(model, release, length, rear=20, thrust=20):
    """Rears its head, then thrusts it forward and spits at `release`, its mouth puckered then wide."""
    up = release - 0.15
    return once(model, length, {
        "head": {"rotation": keys((0, [0, 0, 0]), (up, [-rear, 0, 0]), (release, [thrust, 0, 0]),
                                  (release + 0.2, [thrust * 0.6, 0, 0]), (length, [0, 0, 0])),
                 "position": keys((0, [0, 0, 0]), (up, [0, 0.5, 1]), (release, [0, -0.3, -1.5]), (length, [0, 0, 0]))},
        "mouth": {"scale": keys((0, [1, 1, 1]), (up, [0.7, 0.7, 1]), (release, [1.4, 1.6, 1.2]),
                                (release + 0.2, [1.2, 1.3, 1]), (length, [1, 1, 1]))},
        "body": {"rotation": keys((0, [0, 0, 0]), (up, [-6, 0, 0]), (release, [8, 0, 0]), (length, [0, 0, 0]))},
        "petals": {"scale": keys((0, [1, 1, 1]), (up, [0.92, 0.92, 1]), (release, [1.12, 1.12, 1]), (length, [1, 1, 1]))},
    })


def claw_swipe(model, release, length):
    """Rose Épineuse: both thorny arms raised behind, then swiped forward and down across its target at `release`."""
    up = release - 0.17
    return once(model, length, {
        "arm_left": {"rotation": keys((0, [0, 0, 0]), (up, [-140, 25, -20]), (release, [40, -30, 15]),
                                      (release + 0.2, [30, -20, 10]), (length, [0, 0, 0]))},
        "arm_right": {"rotation": keys((0, [0, 0, 0]), (up, [-140, -25, 20]), (release, [40, 30, -15]),
                                       (release + 0.2, [30, 20, -10]), (length, [0, 0, 0]))},
        "body": {"rotation": keys((0, [0, 0, 0]), (up, [-12, 0, 0]), (release, [18, 0, 0]), (release + 0.2, [12, 0, 0]),
                                  (length, [0, 0, 0])),
                 "position": keys((0, [0, 0, 0]), (up, [0, 0.5, 1]), (release, [0, -0.4, -1.5]), (length, [0, 0, 0]))},
        "head": {"rotation": keys((0, [0, 0, 0]), (up, [-10, 0, 0]), (release, [10, 0, 0]), (length, [0, 0, 0]))},
    })


def head_flick(model, release, length):
    """Pétale Empoisonné: throws its head back, then flicks it forward at `release`, a petal flying off its top."""
    up = release - 0.18
    return once(model, length, {
        "head": {"rotation": keys((0, [0, 0, 0]), (up, [-30, 0, 0]), (release, [28, 0, 0]), (release + 0.2, [14, 0, 0]),
                                  (length, [0, 0, 0]))},
        "curl": {"rotation": keys((0, [0, 0, 0]), (up, [-25, 0, 0]), (release, [40, 0, 0]), (release + 0.15, [-15, 0, 0]),
                                  (release + 0.3, [10, 0, 0]), (length, [0, 0, 0]))},
        "collar": {"scale": keys((0, [1, 1, 1]), (release, [1.25, 1, 1.25]), (length, [1, 1, 1]))},
        "body": {"rotation": keys((0, [0, 0, 0]), (up, [-8, 0, 0]), (release, [10, 0, 0]), (length, [0, 0, 0]))},
        "arm_left": {"rotation": keys((0, [0, 0, 0]), (up, [0, 0, -30]), (release, [0, 0, 10]), (length, [0, 0, 0]))},
        "arm_right": {"rotation": keys((0, [0, 0, 0]), (up, [0, 0, 30]), (release, [0, 0, -10]), (length, [0, 0, 0]))},
    })


def headbutt(model, release, length):
    """Zizou: rears back, then lunges its puffball forward into its target at `release`, squashed by the blow."""
    up = release - 0.17
    return once(model, length, {
        "body": {"rotation": keys((0, [0, 0, 0]), (up, [-22, 0, 0]), (release, [28, 0, 0]), (release + 0.2, [18, 0, 0]),
                                  (length, [0, 0, 0])),
                 "position": keys((0, [0, 0, 0]), (up, [0, 0.5, 1.5]), (release, [0, -0.5, -3]),
                                  (release + 0.2, [0, -0.3, -2]), (length, [0, 0, 0]))},
        "head": {"scale": keys((0, [1, 1, 1]), (up, [0.95, 1.06, 0.95]), (release, [1.1, 0.9, 0.85]),
                               (release + 0.15, [0.96, 1.04, 1.02]), (length, [1, 1, 1]))},
        "leg_left": {"rotation": keys((0, [0, 0, 0]), (up, [20, 0, 0]), (release, [-25, 0, 0]), (length, [0, 0, 0]))},
        "leg_right": {"rotation": keys((0, [0, 0, 0]), (up, [20, 0, 0]), (release, [-25, 0, 0]), (length, [0, 0, 0]))},
    })


def bow_and_glow(model, release, length):
    """Herbe Sauvage, like its AnimAttaque1 in Dofus: leans back, bows down low, squashed, then springs up at
    `release` in a flash of light (particles: EvilDandelionEntity#savageGrass), swollen, and settles."""
    back, low = release - 0.25, release - 0.1
    return once(model, length, {
        "head": {"rotation": keys((0, [0, 0, 0]), (back, [-14, 0, 0]), (low, [50, 0, 0]), (release - 0.04, [55, 0, 0]),
                                  (release + 0.06, [-10, 0, 0]), (release + 0.2, [4, 0, 0]), (length, [0, 0, 0])),
                 "scale": keys((0, [1, 1, 1]), (back, [1, 1.05, 1]), (low, [1.1, 0.85, 1.1]), (release, [1.15, 1.15, 1.15]),
                               (release + 0.25, [1, 1, 1]), (length, [1, 1, 1]))},
        "body": {"rotation": keys((0, [0, 0, 0]), (back, [-6, 0, 0]), (low, [22, 0, 0]), (release + 0.06, [-5, 0, 0]),
                                  (length, [0, 0, 0])),
                 "position": keys((0, [0, 0, 0]), (low, [0, -1, 0]), (release + 0.06, [0, 0.6, 0]), (length, [0, 0, 0]))},
        "mouth": {"scale": keys((0, [1, 1, 1]), (low, [0.7, 0.7, 1]), (release, [1.4, 1.5, 1]), (length, [1, 1, 1]))},
    })


def hook(model, release, length):
    """Protection des Champs: swings its sickle back, flings it forward at its target at `release`, and yanks it back
    toward itself, leaning back."""
    up = release - 0.2
    yank = release + 0.2
    return once(model, length, {
        "arm_right": {"rotation": keys((0, [0, 0, 0]), (up, [0, 40, 25]), (release, [0, -75, -10]),
                                       (yank, [0, 25, 15]), (length, [0, 0, 0]))},
        "sickle": {"rotation": keys((0, [0, 0, 0]), (up, [-30, 0, 0]), (release, [70, 0, 0]), (yank, [-20, 0, 0]),
                                    (length, [0, 0, 0]))},
        "body": {"rotation": keys((0, [0, 0, 0]), (up, [0, 25, 0]), (release, [12, -25, 0]), (yank, [-15, 10, 0]),
                                  (length, [0, 0, 0])),
                 "position": keys((0, [0, 0, 0]), (up, [0, 1, 0]), (release, [0, 0, -1]), (yank, [0, 0.5, 1]),
                                  (length, [0, 0, 0]))},
        "head": {"rotation": keys((0, [0, 0, 0]), (up, [-8, 10, 0]), (release, [10, -15, 0]), (length, [0, 0, 0]))},
    })


def scare(model, release, length):
    """Fuyez ! Pauvres fous !: crouches, then springs up spinning at `release`, arms flung up, head thrown back, its
    straw bristling, and lands."""
    down, land = release - 0.2, release + 0.35
    return once(model, length, {
        "body": {"position": keys((0, [0, 0, 0]), (down, [0, -1.2, 0]), (release, [0, 4, 0]), (land, [0, -0.6, 0]),
                                  (length, [0, 0, 0])),
                 "rotation": keys((0, [0, 0, 0]), (down, [0, -30, 0]), (release, [0, 180, 0]), (land, [0, 360, 0]),
                                  (length, [0, 360, 0])),
                 "scale": keys((0, [1, 1, 1]), (down, [1.12, 0.85, 1.12]), (release, [0.95, 1.1, 0.95]),
                               (land, [1.1, 0.9, 1.1]), (land + 0.15, [1, 1, 1]))},
        "arm_left": {"rotation": keys((0, [0, 0, 0]), (down, [0, 0, 20]), (release, [0, 0, -35]), (land, [0, 0, -30]),
                                      (length, [0, 0, 0]))},
        "arm_right": {"rotation": keys((0, [0, 0, 0]), (down, [0, 0, -20]), (release, [0, 0, 35]), (land, [0, 0, 30]),
                                       (length, [0, 0, 0]))},
        "head": {"rotation": keys((0, [0, 0, 0]), (down, [12, 0, 0]), (release, [-25, 0, 0]), (land, [-15, 0, 0]),
                                  (length, [0, 0, 0]))},
        "hair": {"scale": keys((0, [1, 1, 1]), (down, [0.9, 0.85, 0.9]), (release, [1.35, 1.3, 1.35]),
                               (land, [1.2, 1.2, 1.2]), (length, [1, 1, 1]))},
    })


def throw(model, release, length):
    """Désherbant: winds its right arm back, then throws overhand at `release`, leaning into it."""
    up = release - 0.2
    return once(model, length, {
        "arm_right": {"rotation": keys((0, [0, 0, 0]), (up, [60, 0, 20]), (release, [-150, 0, 10]),
                                       (release + 0.2, [-100, 0, 0]), (length, [0, 0, 0]))},
        "arm_left": {"rotation": keys((0, [0, 0, 0]), (up, [-30, 0, 0]), (release, [30, 0, 0]), (length, [0, 0, 0]))},
        "body": {"rotation": keys((0, [0, 0, 0]), (up, [-10, -25, 0]), (release, [15, 20, 0]), (release + 0.2, [10, 10, 0]),
                                  (length, [0, 0, 0]))},
        "head": {"rotation": keys((0, [0, 0, 0]), (up, [-10, 0, 0]), (release, [10, 0, 0]), (length, [0, 0, 0]))},
        "sprout": {"rotation": keys((0, [0, 0, 0]), (up, [-20, 0, 0]), (release, [30, 0, 0]), (release + 0.2, [-10, 0, 0]),
                                    (length, [0, 0, 0]))},
    })


def sprinkle(model, release, length):
    """Engrais: arms spread, spins around with a little hop, sprinkling at `release`, its sprout shaking."""
    start, end = release - 0.25, release + 0.35
    return once(model, length, {
        "arm_left": {"rotation": keys((0, [0, 0, 0]), (start, [0, 0, -80]), (end, [0, 0, -80]), (length, [0, 0, 0]))},
        "arm_right": {"rotation": keys((0, [0, 0, 0]), (start, [0, 0, 80]), (end, [0, 0, 80]), (length, [0, 0, 0]))},
        "body": {"rotation": [(0, [0, 0, 0], None), (start, [0, 0, 0], S), (end, [0, 360, 0], None),
                              (length, [0, 360, 0], None)],
                 "position": keys((0, [0, 0, 0]), (start, [0, -0.5, 0]), (release, [0, 2, 0]), (end, [0, 0, 0]),
                                  (length, [0, 0, 0]))},
        "sprout": {"rotation": [(0, [0, 0, 0], None)]
                   + fam.shiver([0, 0, 0], [release, release + 0.08, release + 0.16, release + 0.24], 20, axis=2)
                   + [(length, [0, 0, 0], S)]},
        "head": {"rotation": keys((0, [0, 0, 0]), (start, [-10, 0, 0]), (end, [-10, 0, 0]), (length, [0, 0, 0]))},
    })


def chomp(model, release, length):
    """Goinfrage: rears its head, its maw wide open, then lunges and snaps it shut on its target at `release`, and
    chews."""
    up = release - 0.2
    return once(model, length, {
        "head": {"rotation": keys((0, [0, 0, 0]), (up, [-25, 0, 0]), (release, [14, 0, 0]), (release + 0.25, [6, 0, 0]),
                                  (length, [0, 0, 0])),
                 "position": keys((0, [0, 0, 0]), (up, [0, 1, 2]), (release, [0, -1, -3]), (release + 0.25, [0, -0.5, -1.5]),
                                  (length, [0, 0, 0]))},
        "mouth": {"scale": keys((0, [1, 1, 1]), (up, [1.15, 1.45, 1.1]), (release, [1.05, 0.6, 1]),
                                (release + 0.12, [1.05, 1.2, 1]), (release + 0.24, [1, 0.7, 1]),
                                (release + 0.36, [1, 1.1, 1]), (length, [1, 1, 1]))},
        "body": {"rotation": keys((0, [0, 0, 0]), (up, [-8, 0, 0]), (release, [12, 0, 0]), (length, [0, 0, 0]))},
        "arm_left": {"rotation": keys((0, [0, 0, 0]), (up, [20, 0, -25]), (release, [-30, 0, 10]), (length, [0, 0, 0]))},
        "arm_right": {"rotation": keys((0, [0, 0, 0]), (up, [20, 0, 25]), (release, [-30, 0, -10]), (length, [0, 0, 0]))},
        "petals": {"scale": keys((0, [1, 1, 1]), (up, [0.92, 0.92, 1]), (release, [1.1, 1.1, 1]), (length, [1, 1, 1]))},
    })


def leafy_pulse(model, release, length):
    """Soin Feuillu: spreads its leafy arms, lifts its face to the sun, and its petals swell out in a pulse at
    `release` (its allies healed)."""
    up = release - 0.25
    return once(model, length, {
        "arm_left": {"rotation": keys((0, [0, 0, 0]), (up, [-40, 0, -100]), (release, [-20, 0, -70]),
                                      (release + 0.3, [-30, 0, -90]), (length, [0, 0, 0]))},
        "arm_right": {"rotation": keys((0, [0, 0, 0]), (up, [-40, 0, 100]), (release, [-20, 0, 70]),
                                       (release + 0.3, [-30, 0, 90]), (length, [0, 0, 0]))},
        "head": {"rotation": keys((0, [0, 0, 0]), (up, [-22, 0, 0]), (release, [-12, 0, 0]), (length, [0, 0, 0]))},
        "petals": {"scale": keys((0, [1, 1, 1]), (up, [0.9, 0.9, 1]), (release, [1.3, 1.3, 1]), (release + 0.2, [1.05, 1.05, 1]),
                                 (release + 0.35, [1.15, 1.15, 1]), (length, [1, 1, 1])),
                   "rotation": keys((0, [0, 0, 0]), (release, [0, 0, 20]), (length, [0, 0, 0]))},
        "body": {"position": keys((0, [0, 0, 0]), (up, [0, 1, 0]), (release, [0, 1.5, 0]), (length, [0, 0, 0]))},
        "mouth": {"scale": keys((0, [1, 1, 1]), (release, [1, 1.3, 1]), (length, [1, 1, 1]))},
    })


def call_of_the_fields(model, release, length):
    """Appel des Champs: crouches, raises both leafy fists high and roars, then slams them down with a stamp at
    `release`, calling the plants of the fields out of the ground."""
    down, up = release - 0.4, release - 0.15
    return once(model, length, {
        "arm_left": {"rotation": keys((0, [0, 0, 0]), (down, [-20, 0, -60]), (up, [-10, 0, -100]), (release, [20, 0, -10]),
                                      (release + 0.3, [10, 0, -5]), (length, [0, 0, 0]))},
        "arm_right": {"rotation": keys((0, [0, 0, 0]), (down, [-20, 0, 60]), (up, [-10, 0, 100]), (release, [20, 0, 10]),
                                       (release + 0.3, [10, 0, 5]), (length, [0, 0, 0]))},
        "body": {"position": keys((0, [0, 0, 0]), (down, [0, -1, 0]), (up, [0, 1.5, 0]), (release, [0, -1.5, 0]),
                                  (release + 0.3, [0, 0, 0]), (length, [0, 0, 0])),
                 "rotation": keys((0, [0, 0, 0]), (up, [-10, 0, 0]), (release, [12, 0, 0]), (length, [0, 0, 0]))},
        "head": {"rotation": keys((0, [0, 0, 0]), (up, [-25, 0, 0]), (release, [15, 0, 0]), (release + 0.3, [5, 0, 0]),
                                  (length, [0, 0, 0]))},
        "mouth": {"scale": keys((0, [1, 1, 1]), (up, [1.15, 1.45, 1.1]), (release, [1.1, 1.25, 1.05]), (release + 0.3, [1, 1, 1]))},
        "leg_right": {"rotation": keys((0, [0, 0, 0]), (up, [-35, 0, 0]), (release, [0, 0, 0])),
                      "position": keys((0, [0, 0, 0]), (up, [0, 2, 0]), (release, [0, 0, 0]))},
        "petals": {"rotation": [(0, [0, 0, 0], None), (release, [0, 0, 0], None)]
                   + fam.shiver([0, 0, 0], [release + 0.06, release + 0.12, release + 0.18, release + 0.24], 6, axis=2)
                   + [(length, [0, 0, 0], S)]},
    })


def lash(model, release, length):
    """Haie d'Épines: raises its right leafy fist high behind it, then whips it down to the ground in front of it at
    `release`, leaning into it, a line of brambles creeping out toward its target."""
    up = release - 0.2
    return once(model, length, {
        "arm_right": {"rotation": keys((0, [0, 0, 0]), (up, [-165, 0, 25]), (release, [45, 0, 5]), (release + 0.25, [35, 0, 5]),
                                       (length, [0, 0, 0]))},
        "arm_left": {"rotation": keys((0, [0, 0, 0]), (up, [20, 0, -40]), (release, [-15, 0, -20]), (length, [0, 0, 0]))},
        "body": {"rotation": keys((0, [0, 0, 0]), (up, [-10, -25, 0]), (release, [20, 15, 0]), (release + 0.25, [14, 8, 0]),
                                  (length, [0, 0, 0])),
                 "position": keys((0, [0, 0, 0]), (up, [0, 0.8, 1]), (release, [0, -1, -1.5]), (length, [0, 0, 0]))},
        "head": {"rotation": keys((0, [0, 0, 0]), (up, [-15, 0, 0]), (release, [12, 0, 0]), (length, [0, 0, 0]))},
        "mouth": {"scale": keys((0, [1, 1, 1]), (up, [1.1, 1.35, 1.05]), (release, [1.05, 0.8, 1]), (length, [1, 1, 1]))},
        "petals": {"rotation": [(0, [0, 0, 0], None), (release, [0, 0, 0], None)]
                   + fam.shiver([0, 0, 0], [release + 0.06, release + 0.12, release + 0.18], 6, axis=2)
                   + [(length, [0, 0, 0], S)]},
    })


def charge(model, release, length):
    """Étoile de Ronces: plants its feet wide, raises both leafy fists to the sky and gathers its strength, trembling,
    its maw wide open and its petals turning, then slams both fists into the ground at `release`: brambles burst out
    all around it."""
    rise, up = 0.4, release - 0.15
    trembles = [rise + 0.1 * (k + 1) for k in range(int(round((up - rise) / 0.1)) - 1)]
    return once(model, length, {
        "arm_left": {"rotation": keys((0, [0, 0, 0]), (rise, [-150, 0, -40]), (up, [-170, 0, -30]), (release, [40, 0, -10]),
                                      (release + 0.3, [30, 0, -5]), (length, [0, 0, 0]))},
        "arm_right": {"rotation": keys((0, [0, 0, 0]), (rise, [-150, 0, 40]), (up, [-170, 0, 30]), (release, [40, 0, 10]),
                                       (release + 0.3, [30, 0, 5]), (length, [0, 0, 0]))},
        "leg_left": {"rotation": keys((0, [0, 0, 0]), (rise, [0, 0, -12]), (release + 0.3, [0, 0, -12]), (length, [0, 0, 0]))},
        "leg_right": {"rotation": keys((0, [0, 0, 0]), (rise, [0, 0, 12]), (release + 0.3, [0, 0, 12]), (length, [0, 0, 0]))},
        "body": {"position": [(0, [0, 0, 0], None), (rise, [0, -1.5, 0], S), (up, [0, 1.5, 0], S), (release, [0, -2, 0], I),
                              (release + 0.3, [0, -0.5, 0], S), (length, [0, 0, 0], S)],
                 "rotation": [(0, [0, 0, 0], None), (rise, [-12, 0, 0], S)] + fam.shiver([-12, 0, 0], trembles, 3)
                 + [(up, [-15, 0, 0], S), (release, [18, 0, 0], I), (release + 0.3, [10, 0, 0], S), (length, [0, 0, 0], S)]},
        "head": {"rotation": keys((0, [0, 0, 0]), (rise, [-30, 0, 0]), (up, [-35, 0, 0]), (release, [18, 0, 0]),
                                  (release + 0.3, [8, 0, 0]), (length, [0, 0, 0]))},
        "mouth": {"scale": keys((0, [1, 1, 1]), (rise, [1.2, 1.5, 1.1]), (up, [1.2, 1.6, 1.1]), (release, [1.05, 0.7, 1]),
                                (release + 0.2, [1, 1.1, 1]), (length, [1, 1, 1]))},
        # a full turn of its petals while it gathers its strength, the same as none: back to 0 at once
        "petals": {"rotation": [(0, [0, 0, 0], None), (rise, [0, 0, 0], None), (up, [0, 0, 360], None),
                                (up + 0.001, [0, 0, 0], None)],
                   "scale": keys((0, [1, 1, 1]), (up, [1.15, 1.15, 1]), (release, [0.9, 0.9, 1]), (release + 0.2, [1.1, 1.1, 1]),
                                 (length, [1, 1, 1]))},
    })


def spin(model, start, length):
    """Tournoiement: crouches, its leafy fists spread wide, then spins twice on itself from `start`, its petals
    flying: brambles burst all around it."""
    end = start + 0.8
    root = model.name
    return once(model, length, {
        # two full turns, the same as none: back to 0 at once
        root: {"rotation": [(0, [0, 0, 0], None), (start, [0, -30, 0], S), (end, [0, 720, 0], O), (end + 0.001, [0, 0, 0], None)],
               "position": keys((0, [0, 0, 0]), (start, [0, -1.5, 0]), (start + 0.2, [0, 1.5, 0]), (end, [0, 0.5, 0]),
                                (end + 0.15, [0, -0.5, 0]), (length, [0, 0, 0]))},
        "arm_left": {"rotation": keys((0, [0, 0, 0]), (start, [-30, 0, -85]), (end, [-30, 0, -85]), (length, [0, 0, 0]))},
        "arm_right": {"rotation": keys((0, [0, 0, 0]), (start, [-30, 0, 85]), (end, [-30, 0, 85]), (length, [0, 0, 0]))},
        "head": {"rotation": keys((0, [0, 0, 0]), (start, [12, 0, 0]), (start + 0.2, [-15, 0, 0]), (end, [-15, 0, 0]),
                                  (length, [0, 0, 0]))},
        "petals": {"scale": keys((0, [1, 1, 1]), (start, [0.9, 0.9, 1]), (start + 0.2, [1.2, 1.2, 1]), (end, [1.2, 1.2, 1]),
                                 (length, [1, 1, 1]))},
        "mouth": {"scale": keys((0, [1, 1, 1]), (start + 0.2, [1.15, 1.4, 1.1]), (end, [1.15, 1.4, 1.1]), (length, [1, 1, 1]))},
    })


def sprout_out(model, cry, length):
    """Its entrance: buried to its petals, it heaves itself out of the ground, unfolds its petals, spreads its arms
    and cries out at `cry`, its maw wide open, then snaps it twice."""
    root = model.name
    risen, unfold = 0.6, 0.9
    snap1, snap2 = cry + 0.8, cry + 1.1
    return once(model, length, {
        root: {"position": [(0, [0, -24, 0], None), (0.15, [0, -24, 0], None), (risen, [0, 2, 0], O), (risen + 0.15, [0, 0, 0], I)],
               "rotation": [(0, [0, 0, 0], None)] + fam.shiver([0, 0, 0], [0.1, 0.2, 0.3, 0.4, 0.5], 6)
               + [(risen, [0, 0, 0], S)]},
        "head": {"rotation": keys((0, [45, 0, 0]), (risen, [40, 0, 0]), (unfold, [-10, 0, 0]), (cry, [-35, 0, 0]),
                                  (cry + 0.5, [-30, 0, 0]), (snap1 - 0.1, [-10, 0, 0]), (snap1, [8, 0, 0]), (snap2, [8, 0, 0]),
                                  (length, [0, 0, 0]))},
        "petals": {"scale": [(0, [0.3, 0.3, 1], None), (risen, [0.4, 0.4, 1], None), (unfold, [1.25, 1.25, 1], O),
                             (unfold + 0.2, [1, 1, 1], S), (length, [1, 1, 1], None)],
                   "rotation": [(0, [0, 0, 0], None), (cry, [0, 0, 0], None)]
                   + fam.shiver([0, 0, 0], [cry + 0.08 * (k + 1) for k in range(7)], 7, axis=2)
                   + [(cry + 0.75, [0, 0, 0], S)]},
        "mouth": {"scale": keys((0, [0.7, 0.6, 1]), (unfold, [0.8, 0.7, 1]), (cry, [1.25, 1.7, 1.15]), (cry + 0.5, [1.2, 1.6, 1.1]),
                                (snap1, [1.05, 0.6, 1]), (snap1 + 0.15, [1.1, 1.3, 1]), (snap2, [1.05, 0.6, 1]),
                                (snap2 + 0.2, [1, 1, 1]))},
        "arm_left": {"rotation": keys((0, [40, 0, 0]), (risen, [30, 0, 0]), (unfold, [-20, 0, -60]), (cry, [-40, 0, -100]),
                                      (cry + 0.5, [-40, 0, -100]), (snap1, [0, 0, -10]), (length, [0, 0, 0]))},
        "arm_right": {"rotation": keys((0, [40, 0, 0]), (risen, [30, 0, 0]), (unfold, [-20, 0, 60]), (cry, [-40, 0, 100]),
                                       (cry + 0.5, [-40, 0, 100]), (snap1, [0, 0, 10]), (length, [0, 0, 0]))},
        "body": {"rotation": keys((0, [20, 0, 0]), (risen, [10, 0, 0]), (cry, [-12, 0, 0]), (cry + 0.5, [-10, 0, 0]),
                                  (snap1, [8, 0, 0]), (snap2 + 0.2, [5, 0, 0]), (length, [0, 0, 0]))},
    })

# --- the six of them ------------------------------------------------------------------------------------------------


def animations(name, model):
    attack_release, attack_length = RELEASES[name]["attack"]
    cast_release, cast_length = RELEASES[name]["cast"]
    if name == "wild_sunflower":
        anims = locomotion(model, walk=(0.5, 28, 0.6, 0), run=(0.32, 42, 1.2, 0))
        attack = sunflower_root(model, attack_release, attack_length)
        cast = spit(model, cast_release, cast_length)
    elif name == "demonic_rose":
        anims = locomotion(model, walk=(0.45, 30, 0.4, 30), run=(0.3, 45, 0.9, 45))
        attack = claw_swipe(model, attack_release, attack_length)
        cast = head_flick(model, cast_release, cast_length)
    elif name == "evil_dandelion":
        anims = locomotion(model, walk=(0.45, 30, 0.6, 0), run=(0.3, 45, 1.2, 0))
        attack = headbutt(model, attack_release, attack_length)
        cast = bow_and_glow(model, cast_release, cast_length)
    elif name == "scarecro":
        anims = locomotion(model, walk=(0.6, 0, 1.6, 12), run=(0.4, 0, 2.6, 20), hop=True)
        attack = hook(model, attack_release, attack_length)
        cast = scare(model, cast_release, cast_length)
    elif name == "country_guardian":
        anims = locomotion(model, walk=(0.4, 35, 0.4, 30), run=(0.28, 50, 0.9, 45))
        attack = throw(model, attack_release, attack_length)
        cast = sprinkle(model, cast_release, cast_length)
    else:
        anims = locomotion(model, walk=(0.7, 25, 0.8, 25), run=(0.45, 38, 1.6, 40))
        attack = chomp(model, attack_release, attack_length)
        cast = leafy_pulse(model, cast_release, cast_length)
    anims["animation.model.attack"] = attack
    anims["animation.model.cast"] = cast
    poses = [("animation.model.attack", attack_release - 0.2), ("animation.model.attack", attack_release),
             ("animation.model.cast", cast_release - 0.25), ("animation.model.cast", cast_release)]
    if "summon" in RELEASES[name]:
        summon_release, summon_length = RELEASES[name]["summon"]
        anims["animation.model.summon"] = call_of_the_fields(model, summon_release, summon_length)
        poses += [("animation.model.summon", summon_release - 0.15), ("animation.model.summon", summon_release)]
    if name == "famished_sunflower":
        for key, make in (("lash", lash), ("charge", charge), ("spin", spin), ("spawn", sprout_out)):
            release, length = RELEASES[name][key]
            anims[f"animation.model.{key}"] = make(model, release, length)
        poses += [("animation.model.lash", 0.25), ("animation.model.lash", 0.45), ("animation.model.charge", 1.4),
                  ("animation.model.charge", 1.6), ("animation.model.spin", 0.6), ("animation.model.spawn", 0.2),
                  ("animation.model.spawn", 0.9), ("animation.model.spawn", 1.4), ("animation.model.spawn", 2.05)]
    return anims, poses


def bounds(model):
    """The size of the model at rest, in blocks: (height, width)."""
    points = []
    for cube in model.cubes():
        rot = kit.euler_matrix(*cube.rotation)
        origin = np.array(cube.origin)
        for corner in np.array(np.meshgrid(*zip(cube.frm, cube.to))).T.reshape(-1, 3):
            points.append(rot @ (corner - origin) + origin)
    points = np.array(points)
    size = points.max(0) - points.min(0)
    return points.max(0)[1] / 16, max(size[0], size[2]) / 16
