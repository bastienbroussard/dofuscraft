"""
The effect of Pression, the spell of the Iop, after the FX 8008 of Dofus 3 (see dofus-tools/sorts/iop/pression):
pressure_rocks, on the target, from the cast: nothing until the SHOT of the Iop (0.40 s), then blocks of brown rock
burst out of the ground, a column of light rises out of them and breaks into a spike, and the rocks sink back.
The column glows: see spell_fx.py. The sword of light of Dofus is the Iop's own here, planted by his animation; the
orange halo and the drops of magma of Dofus are left to a few particles (IopSpells#pressureHit): many colors would look
like confetti here.

Writes src/client/resources/assets/dofuscraft/geckolib/models/spell/pressure_rocks.geo.json,
textures/entity/spell/pressure_rocks.png and pressure_rocks_glowmask.png,
geckolib/animations/spell/pressure_rocks.animation.json (play), and <models folder>/pressure_rocks.bbmodel and .png
(not overwritten without --force); previews in --preview <folder>.

Run with: python tools/models/pressure.py [--models E:/Desktop/dofuscraft_models] [--preview <folder>] [--no-export]
[--force]. Needs numpy and Pillow.
"""
import math

import gobball_family as fam
import model_kit as kit
import spell_fx
from gobball_family import CLEAR, I, O, S, cell, mix, noise, rgb

# the earth bursts at 0.40 s, the SHOT of AnimAttaque802 of the Iop at 30 fps: PressureRocksEntity#SHOT_TICKS
SHOT = 0.40

ROCK = {"light": rgb("#b0642a"), "rock": rgb("#9e521b"), "mid": rgb("#7c4119"), "dark": rgb("#683515"),
        "crack": rgb("#3e1f0c")}
# the light of Dofus: white at its heart, then #FDD6A5 and #F1A03E at its edge
LIGHT = [(0.4, (255, 250, 236, 230)), (0.75, rgb("#fdd6a5")[:3] + (180,)), (1.0, rgb("#f1a03e")[:3] + (110,))]
# the FX 8008 lasts 0.83 s
ROCKS_LENGTH = SHOT + 0.85


def rock(seed=0):
    """Brown rock, lit on top, darker at its edges and below."""

    def paint(ctx):
        x, y, z = cell(ctx)
        n = noise(x, y, z, seed)
        if ctx.normal[1] > 0.5:
            color = ROCK["light"] if n > 0.3 else ROCK["rock"]
        elif ctx.normal[1] < -0.5:
            color = ROCK["dark"]
        else:
            color = ROCK["rock"] if n > 0.45 else ROCK["mid"]
        if min(ctx.w, ctx.h) >= 3 and (ctx.i in (0, ctx.w - 1) or ctx.j in (0, ctx.h - 1)):
            color = mix(color, ROCK["dark"], 0.55)
        elif noise(x, y, z, seed + 9) > 0.93:
            color = ROCK["crack"]
        return color

    return paint


# around the target: (angle in degrees, distance, width, height, depth, how far it leans out), in pixels
ROCKS = ((0, 7, 5, 11, 5, 18), (55, 8, 6, 8, 5, 25), (110, 7, 4, 13, 4, 15), (165, 8, 6, 9, 6, 22),
         (215, 7, 5, 12, 5, 12), (270, 8, 6, 7, 5, 28), (320, 7, 4, 10, 4, 20))


def rocks(model, root):
    for k, (angle, distance, w, h, d, lean) in enumerate(ROCKS):
        a = math.radians(angle)
        x, z = distance * math.cos(a), distance * math.sin(a)
        bone = model.bone(f"rock_{k}", (x, 0, z), parent=root)
        # leaning out: tilted toward +z, then turned toward its direction
        model.cube(bone, (x - w / 2, -3, z - d / 2), (x + w / 2, h - 3, z + d / 2), rock(k), rotation=(lean, 90 - angle, 0),
                   origin=(x, -3, z), name=f"rock_{k}")


def light(ctx):
    """The column of light: a flame, white at its heart, golden at its edge, rounded at its top."""
    flat_z = abs(ctx.cube.to[2] - ctx.cube.frm[2]) < 1e-6
    across = ctx.local[0] if flat_z else ctx.local[2]
    y = ctx.local[1]
    top, round_from, half = COLUMN_HEIGHT, COLUMN_HEIGHT - 10, COLUMN_WIDTH / 2
    width = half if y <= round_from else half * math.sqrt(max(0.0, 1 - ((y - round_from) / (top - round_from)) ** 2))
    if width <= 0 or abs(across) > width:
        return CLEAR
    ratio = abs(across) / width
    for limit, color in LIGHT:
        if ratio <= limit:
            return color
    return CLEAR


COLUMN_HEIGHT = 36
COLUMN_WIDTH = 10


def column(model, root):
    """Four walls of light crossed at the middle: the column out of the rocks."""
    bone = model.bone("column", (0, 0, 0), parent=root)
    h, w = COLUMN_HEIGHT, COLUMN_WIDTH / 2
    model.cube(bone, (-w, 0, 0), (w, h, 0), light, name="column_x", glow=True)
    model.cube(bone, (0, 0, -w), (0, h, w), light, name="column_z", glow=True)
    model.cube(bone, (-w, 0, 0), (w, h, 0), light, rotation=(0, 45, 0), origin=(0, 0, 0), name="column_xz", glow=True)
    model.cube(bone, (-w, 0, 0), (w, h, 0), light, rotation=(0, -45, 0), origin=(0, 0, 0), name="column_zx", glow=True)
    return bone


def pressure_rocks():
    model = kit.Model("pressure_rocks")
    root = model.bone("root", (0, 0, 0))
    rocks(model, root)
    column(model, root)
    return model


def rocks_animation():
    """Nothing in sight until the SHOT, the rocks under the ground; then, like the FX 8008 at 30 fps: the rocks burst
    out one after the other (f1-2), the column rises (f3-13) and breaks into a spike shooting up (f14-15), the rocks
    sink back (f16-24)."""
    def at(time):
        return SHOT + time

    bones = {}
    for k in range(len(ROCKS)):
        out = 0.03 + 0.012 * k
        bones[f"rock_{k}"] = {"position": [(0, [0, -14, 0], None), (at(0), [0, -14, 0], None), (at(out), [0, 1.5, 0], O),
                                           (at(out + 0.07), [0, 0, 0], S), (at(0.53), [0, 0, 0], None),
                                           (at(0.8), [0, -14, 0], I)]}
    bones["column"] = {"scale": [(0, [0, 0, 0], None), (at(0), [0, 0, 0], None), (at(0.1), [0.3, 0.1, 0.3], None),
                                 (at(0.2), [1, 1.1, 1], O), (at(0.27), [1, 1, 1], S), (at(0.43), [1.1, 1, 1.1], S),
                                 (at(0.5), [0.25, 1.3, 0.25], I), (at(0.55), [0, 1.35, 0], None)]}
    return {"length": ROCKS_LENGTH, "loop": "hold", "bones": bones}


def preview(name, times, scale):
    def run(model, anims, out):
        out.mkdir(parents=True, exist_ok=True)
        spell_fx.strip(model, anims, "animation.model.play", times, scale=scale).save(out / f"{name}_play.png")
        texture = model.texture
        texture.resize((texture.width * 6, texture.height * 6), 0).save(out / f"{name}_texture.png")

    return run


def main():
    times = tuple(SHOT + time for time in (0.05, 0.15, 0.3, 0.48, 0.65, 0.8))
    spell_fx.finish(fam.arguments(), pressure_rocks(), {"animation.model.play": rocks_animation()}, "pressure_rocks", 64,
                    (2, 3, (0, 1, 0)), (2, 3, 1), preview("pressure_rocks", times, 6))


if __name__ == "__main__":
    main()
