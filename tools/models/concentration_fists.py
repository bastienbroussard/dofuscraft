"""
The two fists of rock of Concentration, the spell of the Iop (FX 8029 of Dofus 3, see
dofus-tools/sorts/iop/concentration): they form out of pebbles on both sides of the target, hold a moment, draw back
and close on it at 0.53 s, then crumble.

The model is centered on the target, at mid-height: its fists along x, their knuckles facing each other, meeting at
x = 0 at the hit. ConcentrationFistsRenderer moves them apart by half the width of the target and draws them bigger
for big targets.

Writes:
- src/client/resources/assets/dofuscraft/geckolib/models/spell/concentration_fists.geo.json
- src/client/resources/assets/dofuscraft/textures/entity/spell/concentration_fists.png
- src/client/resources/assets/dofuscraft/geckolib/animations/spell/concentration_fists.animation.json: strike
- <models folder>/concentration_fists.bbmodel and .png, to edit it in Blockbench (not overwritten without --force), see
  spell_fx.py
- previews in --preview <folder>

Run with: python tools/models/concentration_fists.py [--models E:/Desktop/dofuscraft_models] [--preview <folder>]
[--no-export] [--force]. Needs numpy and Pillow.
"""
from pathlib import Path

import gobball_family as fam
import model_kit as kit
import spell_fx
from gobball_family import I, O, S, cell, mix, noise, rgb

NAME = "concentration_fists"

# the brown rock of the fists of Dofus, from #453216 to #8D652B
P = {
    "light": rgb("#a8803c"), "rock": rgb("#8d652b"), "mid": rgb("#6e4e20"), "dark": rgb("#453216"),
    "crack": rgb("#2c1f0e"),
}

# the knuckles this far from the middle while the fists hold, in pixels: they close by as much at the hit
GAP = 12
# the time of the hit: ConcentrationFistsEntity#HIT_TICKS. Later than the SHOT of the FX of Dofus (its frame 16 at
# 30 fps, 0.53 s), on the second shock of its sound and the shock of the sound of the Iop (0.75 to 0.92 s), heard as
# the blow
HIT = 0.8
LENGTH = HIT + 0.42


def rock(seed=0):
    """Brown rock: lit on top, dark below, its edges darker like the cracks between the stones of the fists of Dofus,
    a few dark cracks."""

    def paint(ctx):
        x, y, z = cell(ctx)
        n = noise(x, y, z, seed)
        if ctx.normal[1] > 0.5:
            color = P["light"] if n > 0.3 else P["rock"]
        elif ctx.normal[1] < -0.5:
            color = P["dark"] if n > 0.3 else P["mid"]
        else:
            color = P["rock"] if n > 0.4 else P["mid"]
        if min(ctx.w, ctx.h) >= 3 and (ctx.i in (0, ctx.w - 1) or ctx.j in (0, ctx.h - 1)):
            color = mix(color, P["dark"], 0.6)
        elif noise(x, y, z, seed + 9) > 0.93:
            color = P["crack"]
        return color

    return paint


def fist(model, root, side):
    """A fist standing up (its thumb on top), its knuckles facing the middle: at -x for side -1, +x for side 1.
    Its parts are given by how far back from the knuckles they go (d), up (y) and across (z)."""
    bone = model.bone("fist_left" if side < 0 else "fist_right", (side * (GAP + 5), 0, 0), parent=root)

    def part(d0, d1, y0, y1, z0, z1, name, seed):
        model.cube(bone, (side * (GAP + d0), y0, z0), (side * (GAP + d1), y1, z1), rock(seed), name=name)

    # the back of the hand, and the wrist behind it
    part(3, 9, -4, 4, -4, 4, "hand", 1)
    part(9, 12, -3, 3, -3, 3, "wrist", 2)
    # the four fingers curled, stacked down from the index: each a band of rock, the lower ones a bit back
    for k, (back, width) in enumerate(((0, 8), (0, 8), (0.5, 7), (1, 6))):
        part(back, back + 4, 2 - 2 * k, 4 - 2 * k, -width / 2, width / 2, f"finger_{k}", 3 + k)
    # the thumb lying over the index, from its base on the back of the hand
    part(1, 6, 4, 6, -2, 2, "thumb", 7)
    part(5, 9, 4, 7, -3, 2, "thumb_base", 8)
    # stones sticking out of it
    part(5, 7, 0, 2, 4, 5, "stone_0", 9)
    part(6, 8, -3, -1, -5, -4, "stone_1", 10)
    return bone


def pebbles(model, root, side):
    """The pebbles the fist is made of, around it: drawn together to make it, then left floating around it."""
    center = side * (GAP + 5)
    bone = model.bone("pebbles_left" if side < 0 else "pebbles_right", (center, 0, 0), parent=root)
    for k, (x, y, z, size) in enumerate(((3, 7, 5, 2), (-6, 4, -6, 2), (5, -6, -4, 2), (-4, -7, 6, 1), (8, 1, 7, 1),
                                        (-8, -2, 2, 1))):
        at = (center + side * x, y, z)
        model.cube(bone, tuple(a - size / 2 for a in at), tuple(a + size / 2 for a in at), rock(20 + k), name=f"pebble_{k}")
    return bone


def concentration_fists():
    model = kit.Model(NAME)
    root = model.bone("fists", (0, 0, 0))
    for side in (-1, 1):
        fist(model, root, side)
        pebbles(model, root, side)
    return model


def strike():
    """Out of nothing, the fists grow and the pebbles swirl in (0 to 0.3 s), the fists slowly draw back and close on
    the target (HIT), squashed by the blow, then crumble down."""

    def side_keys(side):
        # toward the middle: the position of a bone moves it the other way along x (see model_kit#bone_matrices),
        # so a negative x for the fist at -x
        def x(value):
            return side * value

        fists = {
            "position": [(0, [x(-5), -5, 0], None), (0.2, [x(0), 1, 0], O), (0.3, [0, 0, 0], S),
                         (HIT - 0.1, [x(-3), 1, 0], S), (HIT - 0.06, [x(-3), 1, 0], None),
                         (HIT, [x(GAP), 0, 0], "easeInCubic"), (HIT + 0.09, [x(GAP - 1), 0, 0], O),
                         (HIT + 0.13, [x(GAP - 1), 0, 0], None), (HIT + 0.37, [x(GAP - 3), -6, 0], I)],
            "rotation": [(0, [0, 0, 0], None), (HIT - 0.1, [0, 0, x(-8)], S), (HIT, [0, 0, 0], "easeInCubic"),
                         (HIT + 0.13, [0, 0, 0], None), (HIT + 0.37, [0, x(10), x(25)], I)],
            "scale": [(0, [0, 0, 0], None), (0.2, [1.15, 1.15, 1.15], O), (0.3, [1, 1, 1], S), (HIT, [1, 1, 1], None),
                      (HIT + 0.04, [0.8, 1.15, 1.15], O), (HIT + 0.11, [1, 1, 1], S), (HIT + 0.13, [1, 1, 1], None),
                      (HIT + 0.37, [0, 0, 0], I)],
        }
        stones = {
            "rotation": [(0, [0, 0, 0], None), (0.25, [0, x(120), 0], O), (HIT, [0, x(160), 0], None)],
            "scale": [(0, [0, 0, 0], None), (0.04, [1.8, 1.8, 1.8], None), (0.25, [0.75, 0.75, 0.75], O),
                      (HIT - 0.06, [0.75, 0.75, 0.75], None), (HIT - 0.01, [0, 0, 0], I)],
        }
        return fists, stones

    bones = {}
    for side, name in ((-1, "left"), (1, "right")):
        bones[f"fist_{name}"], bones[f"pebbles_{name}"] = side_keys(side)
    return {"length": LENGTH, "loop": "hold", "bones": bones}


def animations():
    return {"animation.model.strike": strike()}


def preview(model, anims, out):
    out.mkdir(parents=True, exist_ok=True)
    poses = kit.animation_json(anims)["animations"]["animation.model.strike"]
    times = (0.1, 0.3, HIT - 0.1, HIT - 0.03, HIT, HIT + 0.22)
    shots = [kit.render(model, 160, 20, 8, kit.pose_from_animation(poses, t), ground=False) for t in times]
    kit.sheet(shots, 3).save(out / f"{NAME}_strike.png")
    rest = kit.pose_from_animation(poses, 0.35)
    views = [kit.render(model, az, el, 10, rest, ground=False) for az, el in ((160, 20), (90, 10), (200, 60))]
    kit.sheet(views, 3).save(out / f"{NAME}_views.png")
    model.texture.resize((model.texture.width * 8, model.texture.height * 8), 0).save(out / f"{NAME}_texture.png")


def main():
    model = concentration_fists()
    spell_fx.finish(fam.arguments(), model, animations(), NAME, 64, (4, 1.5, (0, 0, 0)), (4, 1.5, 0), preview)


if __name__ == "__main__":
    main()
