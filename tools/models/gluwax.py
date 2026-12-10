"""The animations of the gluwax (Céglumen of Dofus 3, monster 3944, bone 3061), made after the Dofus 3 sprites: its model
is the one of gluwax_simple.py, which plays them. See RELEASES for when the spells leave.

Its first model, much more detailed, was built here until the commit 720d1ff, where it can still be looked at.

Needs numpy and Pillow.
"""
import crooket as ck
import gobball_family as fam
from crooket import keys, once, swing
from gobball_family import I, O, S


# --- animations -------------------------------------------------------------------------------------------------------

RELEASES = {"gluwax": {"attack": (0.55, 1.2), "cast": (0.6, 1.3), "strike": (0.5, 1.0)}}


def cotton_bud_catch(model, release, length):
    """Attrape coton-tige, like its AnimAttaque0 in Dofus: lifts the swab over its head, lays it flat and twirls it
    like a rotor, then harpoons it forward at `release`, its waxy end first, and pulls it back toward itself (its
    target pulled in), and stands it up again."""
    up, spun, pulled = 0.1, release - 0.1, release + 0.3
    return once(model, length, {
        # two turns while it twirls, the same as none: back to 0 at once
        "swab": {"rotation": [(0, [0, 0, 0], None), (up, [90, 0, 0], O), (spun, [90, 720, 0], None),
                              (spun + 0.001, [90, 0, 0], None), (pulled, [90, 0, 0], None),
                              (length - 0.05, [0, 0, 0], S)],
                 "position": [(0, [0, 0, 0], None), (up, [-12, 3.5, 2.5], O), (spun, [-12, 3.5, 2.5], None),
                              (release, [-1, -6, -10], I), (release + 0.08, [-1, -6, -9], S), (pulled, [-1, -5, -1.5], S),
                              (length - 0.05, [0, 0, 0], S)]},
        "arm_left": {"rotation": keys((0, [0, 0, 0]), (up, [0, 0, -55]), (spun, [0, 0, -60]), (release, [-10, 55, 10]),
                                      (pulled, [0, 15, 0]), (length, [0, 0, 0])),
                     "position": keys((0, [0, 0, 0]), (up, [0, 1, 0]), (release, [0, -1, -4]), (pulled, [0, 0, 1]),
                                      (length, [0, 0, 0]))},
        "arm_right": {"rotation": keys((0, [0, 0, 0]), (up, [0, 0, 70]), (spun, [0, 0, 75]), (release, [-10, -45, 10]),
                                       (pulled, [0, -10, 0]), (length, [0, 0, 0]))},
        "arm_right_upper": {"rotation": keys((0, [0, 0, 0]), (up, [0, 0, 40]), (spun, [0, 0, 45]), (release, [10, 0, 0]),
                                             (length, [0, 0, 0]))},
        "body": {"rotation": [(0, [0, 0, 0], None), (up, [-6, 0, 0], O)]
                 + fam.shiver([-6, 0, 0], [up + 0.09, up + 0.18, up + 0.27], 2)
                 + [(release, [14, 15, 0], I), (release + 0.08, [12, 12, 0], S), (pulled, [-10, -5, 0], S),
                    (length, [0, 0, 0], S)],
                 "position": keys((0, [0, 0, 0]), (up, [0, 0.8, 0]), (spun, [0, 0.8, 0]), (release, [0, -0.6, -1.5]),
                                  (pulled, [0, 0, 1]), (length, [0, 0, 0]))},
        "head": {"rotation": keys((0, [0, 0, 0]), (up, [-15, 0, 0]), (spun, [-15, 0, 0]), (release, [10, 0, 0]),
                                  (pulled, [-5, 0, 0]), (length, [0, 0, 0]))},
        # the antennae laid back out of the way of the rotor
        "antenna_left": {"rotation": keys((0, [0, 0, 0]), (up, [-75, 0, -20]), (spun, [-75, 0, -20]),
                                          (release, [10, 0, 0]), (length, [0, 0, 0]))},
        "antenna_right": {"rotation": keys((0, [0, 0, 0]), (up, [-75, 0, 20]), (spun, [-75, 0, 20]),
                                           (release, [10, 0, 0]), (length, [0, 0, 0]))},
        "leg_left": {"rotation": keys((0, [0, 0, 0]), (spun, [0, 0, 0]), (release, [-25, 0, 0]), (pulled, [5, 0, 0]),
                                      (length, [0, 0, 0]))},
        "leg_right": {"rotation": keys((0, [0, 0, 0]), (spun, [0, 0, 0]), (release, [15, 0, 0]), (pulled, [-5, 0, 0]),
                                       (length, [0, 0, 0]))},
        "mouth": {"scale": keys((0, [1, 1, 1]), (up, [1.1, 1.1, 1.2]), (release, [0.8, 0.8, 1.3]), (length, [1, 1, 1]))},
    })


def smear_wax(model, release, length):
    """Badigeonnage de cérumen, like its AnimAttaque1 in Dofus: flips the swab over, its waxy end coming forward and
    down, lowers it to the ground in front of itself at `release`, smears it there to and fro, and flips it back up."""
    over, done = release - 0.3, release + 0.35
    low = [-2, -2.5, 0]
    strokes = [release + 0.1, release + 0.2, release + 0.3]
    return once(model, length, {
        "swab": {"rotation": [(0, [0, 0, 0], None), (over, [95, 0, 10], O), (release, [125, 0, 20], I),
                              (strokes[0], [125, 12, 20], S), (strokes[1], [125, -12, 20], S), (strokes[2], [125, 8, 20], S),
                              (done, [125, 0, 20], S), (length, [0, 0, 0], S)],
                 "position": [(0, [0, 0, 0], None), (over, [-1, 1, 0], O), (release, low, I),
                              (strokes[0], [low[0] - 1.5, low[1], low[2] - 0.5], S),
                              (strokes[1], [low[0] + 1.5, low[1], low[2]], S),
                              (strokes[2], [low[0] - 1, low[1], low[2] - 0.5], S),
                              (done, [low[0], low[1] + 0.5, low[2]], S), (length, [0, 0, 0], S)]},
        "arm_left": {"rotation": keys((0, [0, 0, 0]), (over, [-20, 20, 0]), (release, [10, 40, 20]),
                                      (strokes[1], [10, 50, 20]), (done, [10, 40, 20]), (length, [0, 0, 0])),
                     "position": keys((0, [0, 0, 0]), (release, [0, -1, -2]), (done, [0, -1, -2]), (length, [0, 0, 0]))},
        "arm_right": {"rotation": keys((0, [0, 0, 0]), (over, [0, 0, 20]), (release, [10, -35, -10]),
                                       (done, [10, -35, -10]), (length, [0, 0, 0]))},
        "body": {"rotation": keys((0, [0, 0, 0]), (over, [-6, -6, 0]), (release, [14, 8, 0]), (strokes[1], [14, 4, 0]),
                                  (done, [12, 8, 0]), (length, [0, 0, 0])),
                 "position": keys((0, [0, 0, 0]), (over, [0, 0.5, 0]), (release, [0, -1, -1]), (done, [0, -1, -1]),
                                  (length, [0, 0, 0]))},
        "head": {"rotation": keys((0, [0, 0, 0]), (over, [-10, 0, 0]), (release, [14, 0, 0]), (done, [12, 0, 0]),
                                  (length, [0, 0, 0]))},
        "mouth": {"scale": keys((0, [1, 1, 1]), (over, [1.15, 1.15, 1.2]), (release, [0.85, 0.85, 1.3]),
                                (length, [1, 1, 1]))},
        "antenna_left": {"rotation": keys((0, [0, 0, 0]), (over, [-15, 0, 0]), (release, [20, 0, 0]), (length, [0, 0, 0]))},
        "antenna_right": {"rotation": keys((0, [0, 0, 0]), (over, [-15, 0, 0]), (release, [20, 0, 0]),
                                           (length, [0, 0, 0]))},
    })


def cotton_bud_blow(model, release, length):
    """Coup de coton-tige, not in Dofus, its gesture the one of the start of its AnimAttaque1: lifts the swab over its
    head, its waxy end tipped back, leaning back with it, holds it there a moment, then brings it down in front of
    itself at `release`, waxy end first, at the height of a player at its feet, bounces off and stands it up again."""
    up, drawn, bounce, hold = 0.3, release - 0.1, release + 0.06, release + 0.22
    return once(model, length, {
        "swab": {"rotation": [(0, [0, 0, 0], None), (up, [-35, 0, 0], O), (drawn, [-42, 0, 0], S),
                              (release, [68, 0, 0], I), (bounce, [58, 0, 0], O), (hold, [62, 0, 0], S),
                              (length - 0.05, [0, 0, 0], S)],
                 "position": [(0, [0, 0, 0], None), (up, [-6, 5, 3], O), (drawn, [-6, 5.5, 3.5], S),
                              (release, [-6, -1, -6], I), (bounce, [-6, -0.5, -5.5], O), (hold, [-6, -0.5, -5.5], S),
                              (length - 0.05, [0, 0, 0], S)]},
        "arm_left": {"rotation": keys((0, [0, 0, 0]), (up, [-30, 0, -50]), (drawn, [-35, 0, -55]), (release, [30, 20, 10]),
                                      (hold, [25, 15, 5]), (length, [0, 0, 0])),
                     "position": keys((0, [0, 0, 0]), (up, [0, 1, 1]), (release, [0, -1, -3]), (hold, [0, -1, -2.5]),
                                      (length, [0, 0, 0]))},
        "arm_right": {"rotation": keys((0, [0, 0, 0]), (up, [-10, 0, 30]), (release, [15, -20, 0]), (length, [0, 0, 0]))},
        "arm_right_upper": {"rotation": keys((0, [0, 0, 0]), (up, [-20, 0, 25]), (release, [10, 0, -5]),
                                             (length, [0, 0, 0]))},
        "body": {"rotation": [(0, [0, 0, 0], None), (up, [-8, -10, 0], O), (drawn, [-10, -12, 0], S),
                              (release, [16, 8, 0], I), (bounce, [13, 6, 0], O), (hold, [14, 6, 0], S),
                              (length, [0, 0, 0], S)],
                 "position": keys((0, [0, 0, 0]), (up, [0, 0.6, 1]), (drawn, [0, 0.8, 1.2]), (release, [0, -0.8, -1.5]),
                                  (hold, [0, -0.6, -1.2]), (length, [0, 0, 0]))},
        "head": {"rotation": keys((0, [0, 0, 0]), (up, [-12, 0, 0]), (drawn, [-14, 0, 0]), (release, [12, 0, 0]),
                                  (hold, [10, 0, 0]), (length, [0, 0, 0]))},
        "antenna_left": {"rotation": keys((0, [0, 0, 0]), (up, [-30, 0, -10]), (release, [20, 0, 0]), (length, [0, 0, 0]))},
        "antenna_right": {"rotation": keys((0, [0, 0, 0]), (up, [-30, 0, 10]), (release, [20, 0, 0]), (length, [0, 0, 0]))},
        "leg_left": {"rotation": keys((0, [0, 0, 0]), (up, [8, 0, 0]), (release, [-20, 0, 0]), (hold, [-18, 0, 0]),
                                      (length, [0, 0, 0]))},
        "leg_right": {"rotation": keys((0, [0, 0, 0]), (up, [-6, 0, 0]), (release, [12, 0, 0]), (hold, [10, 0, 0]),
                                       (length, [0, 0, 0]))},
        "mouth": {"scale": keys((0, [1, 1, 1]), (up, [1.1, 1.1, 1.2]), (release, [0.85, 0.85, 1.3]), (length, [1, 1, 1]))},
    })


def animations(model):
    attack_release, attack_length = RELEASES["gluwax"]["attack"]
    cast_release, cast_length = RELEASES["gluwax"]["cast"]
    strike_release, strike_length = RELEASES["gluwax"]["strike"]
    anims = {
        "animation.model.idle": ck.idle(model, extra={
            "swab": {"rotation": swing(3.0, 1.5, axis=2)},
            "arm_right": {"rotation": [(0, [0, 0, 0], None), (1.2, [0, 0, 0], None), (1.3, [-8, 0, 0], S),
                                       (1.4, [0, 0, 0], S), (1.5, [-8, 0, 0], S), (1.6, [0, 0, 0], S)]}}),
        "animation.model.walk": ck.gait(model, 0.55, 25, 0.6, 12, sway=4, still=("arm_left",)),
        "animation.model.run": ck.gait(model, 0.36, 40, 1.2, 20, lean=10, sound="run", sway=5, nod=5,
                                       still=("arm_left",)),
        "animation.model.attack": cotton_bud_catch(model, attack_release, attack_length),
        "animation.model.cast": smear_wax(model, cast_release, cast_length),
        "animation.model.strike": cotton_bud_blow(model, strike_release, strike_length),
    }
    shots = [("animation.model.walk", 0.0, "walk"),
             ("animation.model.attack", 0.28, "attack: twirl"),
             ("animation.model.attack", attack_release, "attack: release"),
             ("animation.model.attack", attack_release + 0.3, "attack: pulled back"),
             ("animation.model.cast", cast_release - 0.3, "cast: flipping over"),
             ("animation.model.cast", cast_release, "cast: release"),
             ("animation.model.strike", strike_release - 0.1, "strike: lifted"),
             ("animation.model.strike", strike_release, "strike: release")]
    return anims, shots
