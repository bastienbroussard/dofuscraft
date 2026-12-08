"""
The effects of two spells of the plants of the fields, after their FX in Dofus 3 (see
dofus-tools/monstres/plantes_des_champs/<mob>/fx_sorts), played once by a PlantSpellFxEntity:
- savage_grass: Herbe Sauvage of the evil dandelion (FX 109, the Herbes Folles of the Sadida): curly blades of olive
  grass sprout around its target one after the other, from the middle out, all leap up at the SHOT (0.63 s, the frame
  19 of 45 at 30 fps), then curl up and sink back;
- pivoting_root: Racine Pivotante of the wild sunflower (FX 21002, the Ronce of the Sadida): a green root rises out of
  the ground under its target turning on itself, draws back, and whips forward (-z, turned toward the sunflower, see
  WildSunflowerEntity#pivotingRoot) at its SHOT, then sinks back. Its SHOT comes later than in Dofus (0.6 s for
  0.47 s): the cracking ground before it is the time to step off the spot.
The burst of earth, the slash of the whip and the green glow of the ground of Dofus are left to a few particles.

Writes src/client/resources/assets/dofuscraft/geckolib/models/spell/<name>.geo.json, textures/entity/spell/<name>.png,
geckolib/animations/spell/<name>.animation.json (play), and <models folder>/<name>.bbmodel and .png (not overwritten
without --force); previews in --preview <folder>.

Run with: python tools/models/plant_spell_fx.py [--models E:/Desktop/dofuscraft_models] [--preview <folder>]
[--no-export] [--force]. Needs numpy and Pillow.
"""
import math

import gobball_family as fam
import model_kit as kit
import spell_fx
from gobball_family import I, O, S, rgb

# --- Herbe Sauvage ----------------------------------------------------------------------------------------------------

# the hit: PlantSpellFxEntity / EvilDandelionEntity#SAVAGE_GRASS_SHOT_TICKS
GRASS_SHOT = 0.65
GRASS_LENGTH = 1.5
# the olive grass of Dofus, from #4F540C to #9AA02C, two-tone
GRASS = {"light": rgb("#9aa02c"), "mid": rgb("#7c8018"), "dark": rgb("#5a5e0e"), "edge": rgb("#43460a")}
BLADES = 11
# the blades within this radius of the target, in pixels: EvilDandelionEntity#SAVAGE_GRASS_RADIUS
GRASS_RADIUS = 18


def two_tone(colors):
    """Flat cartoon shading: the broad faces light on one half, mid on the other, dark at their edges; the narrow
    faces dark, the ends mid."""

    def paint(ctx):
        if abs(ctx.normal[1]) > 0.5:
            return colors["mid"]
        if ctx.w < 3:
            return colors["dark"]
        if ctx.i in (0, ctx.w - 1):
            return colors["edge"]
        return colors["light"] if ctx.i < ctx.w / 2 else colors["mid"]

    return paint


def blade_layout():
    """(x, z, turned, segments) of each blade, from the middle out (a sunflower spiral): its segments from the ground
    up, (width, height, curl), bending one way then curling the other way into a hook, an S."""
    blades = []
    for k in range(BLADES):
        r = GRASS_RADIUS * math.sqrt((k + 0.4) / BLADES)
        a = math.radians(k * 137.5)
        x, z = round(r * math.cos(a), 1), round(r * math.sin(a), 1)
        turned = (k * 97 + 40) % 360
        lean = 8 + 5 * (k % 3)
        hook = 1 + 0.15 * (k % 2)
        segments = ((2, 4 + k % 2, lean), (2, 3, lean), (2, 3, -22 * hook), (1, 3, -32 * hook), (1, 2, -40 * hook))
        blades.append((x, z, turned, segments))
    return blades


def savage_grass():
    model = kit.Model("savage_grass")
    parent_of_all = model.bone("grass", (0, 0, 0))
    paint = two_tone(GRASS)
    for k, (x, z, turned, segments) in enumerate(blade_layout()):
        parent, y = parent_of_all, 0
        for s, (w, h, curl) in enumerate(segments):
            name = f"blade_{k}" if s == 0 else f"blade_{k}_{s}"
            bone = model.bone(name, (x, y, z), parent=parent, rotation=(curl, turned if s == 0 else 0, 0))
            model.cube(bone, (x - w / 2, y, z - 0.5), (x + w / 2, y + h, z + 0.5), paint, name=name)
            parent, y = bone, y + h
    return model


def grass_animation():
    """Like the FX 109: the blades sprout one after the other from the middle out (the warning), all leap up at the
    SHOT, hold, then curl up and sink back one after the other."""
    bones = {}
    for k in range(BLADES):
        start = 0.03 + 0.045 * k
        fade = 0.8 + 0.035 * k
        bones[f"blade_{k}"] = {
            "scale": [(0, [0, 0, 0], None), (start, [0, 0, 0], None), (start + 0.15, [1, 0.65, 1], O),
                      (GRASS_SHOT - 0.04, [1, 0.9, 1], S), (GRASS_SHOT + 0.03, [1.2, 1.3, 1.2], O),
                      (GRASS_SHOT + 0.12, [1, 1, 1], S), (fade, [1, 1, 1], None), (fade + 0.3, [0.3, 0, 0.3], I),
                      (fade + 0.31, [0, 0, 0], None)],
            "rotation": [(0, [0, 0, 0], None), (GRASS_SHOT, [0, 0, 0], None), (GRASS_SHOT + 0.1, [0, 0, 6 - 4 * (k % 3)], O),
                         (fade + 0.3, [0, 0, 0], S)]}
        # the hook curls up as it goes
        for seg in range(2, 5):
            bones[f"blade_{k}_{seg}"] = {"rotation": [(0, [0, 0, 0], None), (GRASS_SHOT, [4 * seg, 0, 0], S),
                                                      (fade + 0.3, [12 * seg, 0, 0], I)]}
    return {"length": GRASS_LENGTH, "loop": "hold", "bones": bones}


# --- Racine Pivotante -------------------------------------------------------------------------------------------------

# the whip: WildSunflowerEntity#ROOT_SHOT_TICKS
ROOT_SHOT = 0.6
ROOT_LENGTH = 1.25
# the yellow green root of Dofus, from #435A08 to #A6C42A, its brown thorns
ROOT = {"light": rgb("#a6c42a"), "mid": rgb("#83a313"), "dark": rgb("#5f7d0b"), "edge": rgb("#435a08")}
THORN = rgb("#6b4a1e")
# its segments from the ground up: (width, length) in pixels, 1.8 blocks in all
SEGMENTS = ((4, 6), (4, 5), (3, 5), (3, 4), (2, 4), (2, 3), (1, 3))
# how much each segment bends of the whole bend: the base stays upright, the tip whips
BEND = (0.9, 1.0, 1.0, 1.0, 1.0, 1.0, 0.8)


def pivoting_root():
    model = kit.Model("pivoting_root")
    parent = model.bone("root", (0, 0, 0))
    paint = two_tone(ROOT)
    y = 0
    for k, (w, length) in enumerate(SEGMENTS):
        bone = model.bone(f"vine_{k}", (0, y, 0), parent=parent)
        h = w / 2
        model.cube(bone, (-h, y, -h), (h, y + length, h), paint, name=f"vine_{k}")
        if 1 <= k <= 4:
            # a thorn on one side then the other
            side = 1 if k % 2 else -1
            tx = side * (h + 0.5)
            model.cube(bone, (tx - 0.5, y + length / 2 - 0.5, -0.5), (tx + 0.5, y + length / 2 + 0.5, 0.5),
                       lambda ctx: THORN, name=f"thorn_{k}")
        parent = bone
        y += length
    return model


def root_animation():
    """Like the FX 21002: out of the ground the root rises turning on itself and curling (0 to 0.3 s), draws back
    (to 0.52 s), whips forward at the SHOT, the tip striking the ground in front, then sinks back."""
    def bend(angle, k):
        return [round(angle * BEND[k], 2), 0, 0]

    bones = {"vine_0": {"position": [(0, [0, -32, 0], None), (0.04, [0, -32, 0], None), (0.3, [0, 0, 0], O),
                                     (0.85, [0, 0, 0], None), (1.2, [0, -34, 0], I)]}}
    for k in range(len(SEGMENTS)):
        wiggle = 10 if k % 2 else -10
        rotation = [(0, [bend(25, k)[0], 0, wiggle], None), (0.18, [bend(-8, k)[0], 0, -wiggle], S),
                    (0.3, [bend(10, k)[0], 0, 0], S), (0.52, bend(-16, k), S), (ROOT_SHOT, bend(26, k), "easeInCubic"),
                    (ROOT_SHOT + 0.08, bend(21, k), O), (0.85, bend(16, k), S), (1.2, bend(30, k), I)]
        if k == 0:
            # turning on itself as it rises
            rotation = [(t, [v[0], v[1] + (-120 if t == 0 else -40 if t == 0.18 else 0), v[2]], e) for t, v, e in rotation]
        bones.setdefault(f"vine_{k}", {})["rotation"] = rotation
    return {"length": ROOT_LENGTH, "loop": "hold", "bones": bones}


# --- export -----------------------------------------------------------------------------------------------------------

def preview(name, times, scale, views=((160, 20), (90, 10))):
    def run(model, anims, out):
        out.mkdir(parents=True, exist_ok=True)
        for azimuth, elevation in views:
            spell_fx.strip(model, anims, "animation.model.play", times, azimuth=azimuth, elevation=elevation,
                           scale=scale).save(out / f"{name}_play_{azimuth}.png")
        texture = model.texture
        texture.resize((texture.width * 6, texture.height * 6), 0).save(out / f"{name}_texture.png")

    return run


def main():
    args = fam.arguments()
    grass_times = (0.1, 0.3, 0.55, GRASS_SHOT + 0.03, 0.9, 1.1, 1.3)
    spell_fx.finish(args, savage_grass(), {"animation.model.play": grass_animation()}, "savage_grass", 64,
                    (3, 1.5, (0, 0.5, 0)), (3, 1.5, 0.5), preview("savage_grass", grass_times, 6))
    root_times = (0.1, 0.2, 0.3, 0.52, ROOT_SHOT, ROOT_SHOT + 0.08, 0.9, 1.1)
    spell_fx.finish(args, pivoting_root(), {"animation.model.play": root_animation()}, "pivoting_root", 64,
                    (4, 3, (0, 1, 0)), (4, 3, 1), preview("pivoting_root", root_times, 5))


if __name__ == "__main__":
    main()
