"""
The effects of the spells of the Vilinsekts, the insects of the Cache de Kankreblath, after Dofus 3 (see
dofus-tools/monstres/cache_de_kankreblath: <mob>/fx_sorts, and <mob>/sprites/poses for the effects drawn in the
attack of their caster), played by a SpellFxEntity:
- toothpick: the toothpick shot by the roarcher (Cafarcher, Tir de cure-dent, projectile 3064): a stick of light wood
  pointed at both ends, lying along -z (its flight), pale speed lines streaming behind it; idle, it spins on itself.
  Its middle is at the origin.
- toothpick_burst: its impact (3065): a flash, a ball of fire bursting into shards of flame that fly up and out, and
  puffs of grey-white smoke thrown around, swelling and thinning out.
- wax_glyph: the cerumen glyph of the gluwax (Céglumen, Badigeonnage de cérumen, glyph 3066), lasting 2 turns: a
  puddle of orange-brown wax with a lobed edge, as wide as its circle of 2 (2.5 blocks in radius), a glowing orange
  heart with a red core and a pale halo, pale yellow flakes of wax around it, sparks rising. spawn: it spreads out of
  its middle, its heart lighting up; idle: its heart, its core and its halo pulse slowly, sparks rise; fade: its
  sparks go out, its heart and its flakes shrink, the puddle shrinks and sinks away.
- dust_cloud: the Nuage de Poupoussière of the dustmight (its AnimAttaque0): puffs of grey-green dust burst out on the
  8 cells around it and over it, drift up and out, and thin away, motes of dust flying off.
- summon_puff: the Invocation de Poupoussière of the sacarid (FX 20001): a drop of light falls and blooms yellow, a
  green flame rises, pale green puffs burst out around it and break into green curls.
- sacarid_quake: the Frappe circulaire of the sacarid (its AnimAttaque1, frames 12 to 21): a cream ring of spikes
  spreads on the ground to its circle of 2 (2.5 blocks), the ground cracks under it, clods of earth are thrown up.
Their sizes are in their constants (1 block = 16 pixels at size 1); the Java side scales them.

Writes src/client/resources/assets/dofuscraft/geckolib/models/spell/<name>.geo.json, textures/entity/spell/<name>.png
and <name>_glowmask.png, geckolib/animations/spell/<name>.animation.json, and <models folder>/<name>.bbmodel and .png
(not overwritten without --force); previews in --preview <folder>, the parts that glow drawn in full light.

Run with: python tools/models/vilinsekt_spell_fx.py [--models E:/Desktop/dofuscraft_models] [--preview <folder>]
[--no-export] [--force]. Needs numpy and Pillow.
"""
import math

import numpy as np
from PIL import Image

import gobball_family as fam
import model_kit as kit
import spell_fx
from gobball_family import CLEAR, I, O, S, cell, mix, noise, rgb
from rogue import fire_color, flame, ground_coords, plane_coords


# --- shared -----------------------------------------------------------------------------------------------------------

def shift(dx, dy, dz):
    """An animation position moving a bone by (dx, dy, dz) in the coordinates of the model, whose x the animations
    mirror."""
    return [-dx, dy, dz]


def glowing(cubes):
    for cube in cubes:
        cube.params["glow"] = True


def glow_planes(model, bone, center, width, height, paint, name, rotation=(0, 0, 0)):
    """Two crossed vertical planes that glow."""
    fam.crossed_planes(model, bone, center, width, height, paint, paint, name, rotation=rotation)
    glowing(bone.cubes[-2:])


def speckled(colors, seed):
    """Small solid things (clods, flakes): their top light, their sides lighter at the top and shaded at the bottom,
    their bottom dark, a few specks."""

    def paint(ctx):
        n = noise(*cell(ctx), seed)
        if ctx.normal[1] > 0.5:
            return colors["high"] if n > 0.86 else colors["light"]
        if ctx.normal[1] < -0.5:
            return colors["dark"]
        t = ctx.j / max(ctx.h - 1, 1)
        color = colors["light"] if t < 0.3 else colors["mid"] if t < 0.75 else colors["shade"]
        return colors["high"] if n > 0.9 else color

    return paint


def lit(colors, glow=False):
    """A small cube: its top light, its sides mid, its bottom dark; glowing, its sides away from the light darker."""

    def paint(ctx):
        if ctx.normal[1] > 0.5:
            return colors["light"]
        if ctx.normal[1] < -0.5:
            return colors["dark"]
        return colors["shade"] if glow and (ctx.normal[0] > 0.5 or ctx.normal[2] > 0.5) else colors["mid"]

    return paint


def soft(colors, bottom, height, glow=False):
    """A puff of cloud: smooth, lighter as it rises (from bottom, height pixels high), its top light, its bottom dark.
    A glowing cube is not shaded by the game: its sides turned away from the light (east, south) are painted darker."""

    def paint(ctx):
        t = (ctx.model[1] - bottom) / height
        if ctx.normal[1] > 0.5:
            return colors["high"] if t > 0.75 else colors["light"]
        if ctx.normal[1] < -0.5:
            return colors["dark"]
        color = colors["light"] if t > 0.62 else colors["mid"] if t > 0.28 else colors["shade"]
        if glow and (ctx.normal[0] > 0.5 or ctx.normal[2] > 0.5):
            color = mix(color, colors["dark"], 0.3)
        return color

    return paint


def blob(model, bone, x, y, z, size, height, paint, name):
    """A rounded block from (x, y, z), the middle of its bottom: a block with a slab on each of its sides and on its
    top, like the bomb of rogue.py."""
    s, h = size, height
    cubes = [model.cube(bone, (x - s / 2, y, z - s / 2), (x + s / 2, y + h, z + s / 2), paint, name=name)]
    if s >= 4 and h >= 3:
        cubes.append(model.cube(bone, (x - s / 2 - 1, y + 1, z - s / 2 + 1), (x + s / 2 + 1, y + h - 1, z + s / 2 - 1),
                                paint, name=f"{name}_x"))
        cubes.append(model.cube(bone, (x - s / 2 + 1, y + 1, z - s / 2 - 1), (x + s / 2 - 1, y + h - 1, z + s / 2 + 1),
                                paint, name=f"{name}_z"))
        cubes.append(model.cube(bone, (x - s / 2 + 1, y + h, z - s / 2 + 1), (x + s / 2 - 1, y + h + 1, z + s / 2 - 1),
                                paint, name=f"{name}_top"))
    return cubes


def puff(model, bone, x, y, z, size, colors, name, side=1, glow=False):
    """A puff of cloud from (x, y, z), the middle of its bottom: a rounded block, a smaller dome on it, off to one side,
    and on a big one a lobe at its foot on the other side."""
    h = max(2, round(size * 0.55))
    top = max(2, size - 3)
    top_height = max(2, round(top * 0.7))
    paint = soft(colors, y, h + top_height, glow)
    cubes = blob(model, bone, x, y, z, size, h, paint, name)
    cubes += blob(model, bone, x + side * round(size / 6, 1), y + h - 1, z + round(size / 8, 1), top, top_height, paint,
                  f"{name}_dome")
    if size >= 7:
        lobe = size // 2
        cubes += blob(model, bone, x - side * size / 2, y + 0.5, z - round(size / 5, 1), lobe, max(2, round(lobe * 0.7)),
                      paint, f"{name}_lobe")
    if glow:
        glowing(cubes)
    return cubes


def cycle(keys, start, length):
    """The keyframes of a motion repeating every `length` seconds, begun `start` seconds into the loop: its keys
    (time from its beginning, vector, easing) are moved by start and wrapped around the loop, which begins and ends
    where the motion is at that time."""
    events = sorted((((t + start) % length), np.array(v, dtype=float), e) for t, v, e in keys)
    (t_last, v_last, _), (t_first, v_first, _) = events[-1], events[0]
    gap = t_first + length - t_last
    at_start = v_last + (v_first - v_last) * ((length - t_last) / gap) if gap > 1e-9 else v_first
    out = [] if t_first < 1e-6 else [(0, [round(c, 3) for c in at_start], None)]
    out += [(round(t, 4), [round(c, 3) for c in v], e) for t, v, e in events]
    if t_last < length - 1e-6:
        out.append((length, [round(c, 3) for c in at_start], None))
    return out


def at(keys, t):
    """The value of keys at a time, linearly."""
    keys = sorted(keys, key=lambda k: k[0])
    if t <= keys[0][0]:
        return list(keys[0][1])
    for (t0, v0, _), (t1, v1, _) in zip(keys, keys[1:]):
        if t0 <= t <= t1:
            f = (t - t0) / (t1 - t0) if t1 > t0 else 0
            return [round(a + (b - a) * f, 3) for a, b in zip(v0, v1)]
    return list(keys[-1][1])


def star(radius, core, ray, edge):
    """A flash on a vertical plane, at its middle: a disc of light with four rays."""

    def paint(ctx):
        across, up = plane_coords(ctx)
        h = ctx.cube.to[1] - ctx.cube.frm[1]
        up -= h / 2
        r = math.sqrt(across * across + up * up)
        thin = min(abs(across), abs(up))
        if r < radius * 0.35 or thin < 0.7 and r < radius:
            return core
        if r < radius * 0.55:
            return ray
        if thin < 1.2 and r < radius * 0.7:
            return edge
        return CLEAR

    return paint


# --- the toothpick ----------------------------------------------------------------------------------------------------

# 20 pixels long (1.25 blocks at size 1), a shaft 2 pixels thick: drawn at size 0.5 or so, it is a thin stick
TOOTHPICK_HALF = 10
SHAFT_HALF = 7
# the light wood of 3064, its grain, its sharpened points greying to their tip
WOOD = {"light": rgb("#e7aa6b"), "mid": rgb("#d69a52"), "dark": rgb("#a56521"), "grain": rgb("#b47838"),
        "pale": rgb("#dea873"), "tip": rgb("#cebead"), "point": rgb("#b5aca0")}
SPEED_LINE = (236, 200, 148)


def toothpick_wood(ctx):
    z = abs(ctx.model[2])
    if z > SHAFT_HALF:
        color = WOOD["pale"] if z < SHAFT_HALF + 1 else WOOD["tip"] if z < SHAFT_HALF + 2 else WOOD["point"]
        return mix(color, WOOD["dark"], 0.25) if ctx.normal[1] < -0.5 else color
    if abs(ctx.normal[2]) > 0.5:
        return WOOD["mid"]
    if ctx.normal[1] > 0.5:
        across = ctx.model[0]
        color = WOOD["light"]
    elif ctx.normal[1] < -0.5:
        return WOOD["dark"]
    else:
        across = ctx.model[1]
        color = WOOD["mid"]
    # streaks of grain along it
    if noise(int(math.floor(across * 2)), int(math.floor(ctx.model[2] / 3)), 0, 41) > 0.72:
        return WOOD["grain"]
    return color


def speed_lines(lines):
    """Thin pale lines streaming behind it (+z), fading as they go: (across, from z, to z)."""

    def paint(ctx):
        flat_x = abs(ctx.cube.to[0] - ctx.cube.frm[0]) < 1e-6
        across = ctx.local[1] if flat_x else ctx.local[0]
        along = ctx.local[2]
        for a, z0, z1 in lines:
            if abs(across - a) < 0.5 and z0 <= along <= z1:
                return SPEED_LINE + (int(225 - 90 * (along - z0) / (z1 - z0)),)
        return CLEAR

    return paint


def toothpick():
    model = kit.Model("toothpick")
    root = model.bone("root", (0, 0, 0))
    stick = model.bone("stick", (0, 0, 0), parent=root)
    model.cube(stick, (-1, -1, -SHAFT_HALF), (1, 1, SHAFT_HALF), toothpick_wood, name="shaft")
    model.cube(stick, (-0.5, -0.5, -TOOTHPICK_HALF), (0.5, 0.5, -SHAFT_HALF), toothpick_wood, name="point_front")
    model.cube(stick, (-0.5, -0.5, SHAFT_HALF), (0.5, 0.5, TOOTHPICK_HALF), toothpick_wood, name="point_back")
    # three lines streaming behind it: over it, under it and on its side
    trail = model.bone("trail", (0, 0, TOOTHPICK_HALF), parent=root)
    z0, z1 = TOOTHPICK_HALF, TOOTHPICK_HALF + 16
    model.cube(trail, (0, -2, z0), (0, 2, z1), speed_lines(((1.5, z0 + 1, z1), (-1.5, z0 + 5, z1 - 3))),
               name="trail_side", glow=True)
    model.cube(trail, (-2, 0, z0), (2, 0, z1), speed_lines(((-1.5, z0 + 3, z1 - 1),)), name="trail_flat", glow=True)
    return model


def toothpick_idle():
    """It spins on itself, its speed lines flickering."""
    length = 0.5
    return {"length": length, "loop": "loop", "bones": {
        "stick": {"rotation": [(0, [0, 0, 0], None), (length, [0, 0, 360], None)]},
        "trail": {"scale": [(0, [1, 1, 1], None), (0.12, [1, 1, 1.15], None), (0.25, [1, 1, 0.9], None),
                            (0.38, [1, 1, 1.1], None), (length, [1, 1, 1], None)]},
    }}


# --- its impact -------------------------------------------------------------------------------------------------------

BURST_LENGTH = 0.7
# 0.6 block wide, a block high, at size 1
SHARDS = 7
SMOKES = 10
SMOKE = {"high": rgb("#ffffff"), "light": rgb("#f1f0ea"), "mid": rgb("#d8d7d0"), "shade": rgb("#b9b8b0"),
         "dark": rgb("#9c9b94")}
# shards of flame: pale yellow at their foot, orange then red orange at their tips
SHARD_FIRE = [(0.35, (255, 240, 160, 235)), (0.6, (255, 205, 60, 225)), (0.85, (255, 150, 30, 215)),
              (1.0, (232, 96, 40, 205))]


def fireball(ctx):
    """The fire bursting at the hit: a bulb of puffs, white at its heart."""
    across, up = plane_coords(ctx)
    puffs = ((0, 6, 6), (-4.5, 5, 3.5), (4.5, 5.5, 3.5), (-2.2, 10, 3.5), (2.5, 10.5, 3), (0, 12.6, 2.2))
    best = max(1 - math.sqrt((across - px) ** 2 + (up - py) ** 2) / r for px, py, r in puffs)
    if best <= 0:
        return CLEAR
    return fire_color(1 - min(best * 1.6, 1) * 0.95)


def toothpick_burst():
    model = kit.Model("toothpick_burst")
    root = model.bone("root", (0, 0, 0))
    flash = model.bone("flash", (0, 6, 0), parent=root)
    light = star(7, (255, 255, 240, 250), (255, 240, 170, 220), (255, 210, 90, 200))
    glow_planes(model, flash, (0, -1, 0), 14, 14, light, "flash", rotation=(0, 45, 0))
    core = model.bone("core", (0, 0, 0), parent=root)
    for angle in (0, 45, 90, 135):
        model.cube(core, (-7, 0, 0), (7, 14, 0), fireball, rotation=(0, angle, 0), origin=(0, 0, 0),
                   name=f"core_{angle}", glow=True)
    for k in range(SHARDS):
        a = 2 * math.pi * (k + 0.3) / SHARDS
        x, z = round(3 * math.cos(a), 1), round(3 * math.sin(a), 1)
        shard = model.bone(f"shard_{k}", (x, 2, z), parent=root)
        height = 7 + k % 3
        paint = flame(4, height, k * 1.7, SHARD_FIRE)
        # leaning out of the middle
        glow_planes(model, shard, (x, 2, z), 4, height, paint, f"shard_{k}",
                    rotation=(35 + 6 * (k % 2), 90 - math.degrees(a), 0))
    for k in range(SMOKES):
        a = 2 * math.pi * (k + 0.5) / SMOKES
        x, z = round(6 * math.cos(a), 1), round(6 * math.sin(a), 1)
        y = 2 + (k * 3) % 6
        smoke = model.bone(f"smoke_{k}", (x, y, z), parent=root)
        puff(model, smoke, x, y, z, 3 + k % 2, SMOKE, f"smoke_{k}", side=1 if k % 2 else -1)
    return model


def burst_animation():
    """Like 3065: a flash (f0-2), the fire bursts up (f0-5) and breaks into shards of flame flying up and out (f4-13);
    the smoke is thrown around it in a ring (f1-4) and scatters into puffs thinning out (f4-13)."""
    bones = {
        "flash": {"scale": [(0, [0.4, 0.4, 0.4], None), (0.04, [1.3, 1.3, 1.3], O), (0.14, [0, 0, 0], I)]},
        "core": {"scale": [(0, [0.2, 0.2, 0.2], None), (0.08, [1, 1, 1], O), (0.18, [1.1, 1.05, 1.1], S),
                           (0.3, [0.55, 1.2, 0.55], I), (0.38, [0, 0, 0], I)]},
    }
    for k in range(SHARDS):
        a = 2 * math.pi * (k + 0.3) / SHARDS
        dx, dz = math.cos(a), math.sin(a)
        start = 0.04 + 0.015 * k
        end = 0.45 + 0.025 * k
        bones[f"shard_{k}"] = {
            "scale": [(0, [0, 0, 0], None), (start, [0.3, 0.3, 0.3], None), (start + 0.1, [1.1, 1.15, 1.1], O),
                      (end - 0.12, [0.9, 1, 0.9], None), (end, [0, 0, 0], I)],
            "position": [(0, [0, 0, 0], None), (start, [0, 0, 0], None),
                         (end, shift(5 * dx, 7 + 2 * (k % 3), 5 * dz), O)]}
    for k in range(SMOKES):
        a = 2 * math.pi * (k + 0.5) / SMOKES
        dx, dz = math.cos(a), math.sin(a)
        start = 0.03 + 0.008 * k
        end = 0.5 + 0.015 * k
        bones[f"smoke_{k}"] = {
            "scale": [(0, [0, 0, 0], None), (start, [0.5, 0.5, 0.5], None), (start + 0.1, [1.1, 1.1, 1.1], O),
                      (0.3, [0.8, 0.8, 0.8], S), (end, [0, 0, 0], I)],
            "position": [(0, shift(-3 * dx, -1, -3 * dz), None), (start, shift(-3 * dx, -1, -3 * dz), None),
                         (start + 0.1, [0, 0, 0], O), (end, shift(5 * dx, 4 + k % 3, 5 * dz), O)]}
    return {"length": BURST_LENGTH, "loop": "hold", "bones": bones}


# --- the cerumen glyph ------------------------------------------------------------------------------------------------

# its circle of 2: 2.5 blocks around its middle at size 1, its edge in lobes within it
GLYPH_RADIUS = 40
GLYPH_IDLE = 2.0
FLAKES = 9
SPARKS = 5
# the wax of 3066: a dark orange brown, mottled, a light ring around the heart
WAX = {"rim": rgb("#7e4204"), "dark": rgb("#985004"), "base": rgb("#b06000"), "light": rgb("#bc6c0c"),
       "ring": rgb("#c67c22"), "shine": rgb("#d6963e")}
# its heart: yellow orange at its edge, orange, red orange at its core
HEART = [(0.45, (242, 128, 60, 240)), (0.72, (244, 154, 64, 235)), (0.9, (242, 180, 70, 230)),
         (1.0, (240, 200, 86, 225))]
CORE = [(0.5, (226, 70, 44, 245)), (1.0, (236, 98, 52, 240))]
FLAKE = {"high": rgb("#fbecb4"), "light": rgb("#f4d67c"), "mid": rgb("#e8bd58"), "shade": rgb("#d6a442"),
         "dark": rgb("#b8862e")}
HEART_RX, HEART_RZ = 13, 10.5


def wax_edge(angle):
    """The edge of the puddle, in pixels from its middle: in lobes, never past its radius."""
    f = 0.5 * math.sin(3 * angle + 0.4) + 0.3 * math.sin(5 * angle + 2.1) + 0.2 * math.sin(8 * angle + 4.0)
    return GLYPH_RADIUS * (0.915 + 0.085 * f)


def wax_puddle(ctx):
    x, z = ctx.model[0], ctx.model[2]
    r = math.hypot(x, z)
    angle = math.atan2(z, x)
    edge = wax_edge(angle)
    if r > edge:
        return CLEAR
    fine = noise(int(math.floor(x)), 0, int(math.floor(z)), 32)
    if r > edge - 1.6:
        return WAX["rim"]
    if r > edge - 3.5 and fine > 0.45:
        return WAX["dark"]
    # the light ring around the heart, and glossy streaks on the wax
    ring = 22.5 + 1.2 * math.sin(4 * angle)
    if 19 < r < ring:
        return WAX["ring"] if r < ring - 1 else WAX["light"]
    # a gloss on the top left of the wax, lit like the rest of the mod
    if 27.5 < r < 29 and math.cos(angle + 2.3) > 0.8:
        return WAX["shine"]
    mottle = noise(int(math.floor(x / 2)), 0, int(math.floor(z / 2)), 31)
    return WAX["light"] if mottle > 0.86 else WAX["base"]


def wax_heart(ctx):
    x, z = ground_coords(ctx)
    angle = math.atan2(z, x)
    r = math.hypot(x / HEART_RX, z / HEART_RZ) / (1 + 0.08 * math.sin(3 * angle + 1) + 0.05 * math.sin(5 * angle + 0.3))
    return fire_color(r, HEART) if r <= 1 else CLEAR


def wax_core(ctx):
    x, z = ground_coords(ctx)
    angle = math.atan2(z, x)
    r = math.hypot(x, z) / (3.8 * (1 + 0.12 * math.sin(3 * angle)))
    return fire_color(r, CORE) if r <= 1 else CLEAR


def wax_halo(ctx):
    x, z = ground_coords(ctx)
    r = math.hypot(x, z)
    if 16.4 < r < 18:
        return (255, 222, 150, 160) if r < 17.2 else (255, 204, 120, 140)
    return CLEAR


def ember(ctx):
    """A spark: an orange ring around a pale heart, four pixels wide."""
    across, up = plane_coords(ctx)
    up -= 2
    if abs(across) > 1 and abs(up) > 1:
        return CLEAR
    if abs(across) < 1 and abs(up) < 1:
        return (255, 232, 160, 250)
    return (246, 128, 44, 235)


def flake_layout():
    """(x, z, turned, width, depth) of each flake of wax, in a ring around the heart."""
    flakes = []
    for k in range(FLAKES):
        a = 2 * math.pi * (k + 0.25 * noise(k, 0, 0, 3)) / FLAKES
        r = 20 + 3 * noise(k, 1, 0, 3)
        # lying across the ring, give or take
        turned = (90 - math.degrees(a) + 35 * (noise(k, 2, 0, 3) - 0.5)) % 180
        flakes.append((round(r * math.cos(a), 1), round(r * math.sin(a), 1), round(turned), 4 + k % 2,
                       2 + (k // 2) % 2))
    return flakes


def spark_layout():
    """(x, z) of the foot of each spark, over the heart."""
    return [(round(9 * math.cos(2.4 * k + 0.5), 1), round(7 * math.sin(2.4 * k + 0.5), 1)) for k in range(SPARKS)]


def wax_glyph():
    model = kit.Model("wax_glyph")
    root = model.bone("root", (0, 0, 0))
    puddle = model.bone("puddle", (0, 0, 0), parent=root)
    # in two halves: a plane 80 wide would not fit in a texture 256 wide
    model.cube(puddle, (-GLYPH_RADIUS, 0.2, -GLYPH_RADIUS), (GLYPH_RADIUS, 0.2, 0), wax_puddle, name="puddle_north")
    model.cube(puddle, (-GLYPH_RADIUS, 0.2, 0), (GLYPH_RADIUS, 0.2, GLYPH_RADIUS), wax_puddle, name="puddle_south")
    halo = model.bone("halo", (0, 0, 0), parent=root)
    model.cube(halo, (-19, 0.45, -19), (19, 0.45, 19), wax_halo, name="halo", glow=True)
    heart = model.bone("heart", (0, 0, 0), parent=root)
    model.cube(heart, (-13, 0.6, -13), (13, 0.6, 13), wax_heart, name="heart", glow=True)
    core = model.bone("core", (0, 0, 0), parent=heart)
    model.cube(core, (-4, 0.75, -4), (4, 0.75, 4), wax_core, name="core", glow=True)
    for k, (x, z, turned, w, d) in enumerate(flake_layout()):
        flake = model.bone(f"flake_{k}", (x, 0.3, z), parent=root)
        model.cube(flake, (x - w / 2, 0.3, z - d / 2), (x + w / 2, 1.3, z + d / 2), speckled(FLAKE, 60 + k),
                   rotation=(0, turned, 0), name=f"flake_{k}")
    for k, (x, z) in enumerate(spark_layout()):
        spark = model.bone(f"spark_{k}", (x, 3, z), parent=root)
        glow_planes(model, spark, (x, 1, z), 4, 4, ember, f"spark_{k}", rotation=(0, 45, 0))
    return model


def spark_cycle(k):
    """A spark rises out of the heart for 1.2 s, flickering out; its loop begins at a time of its own."""
    drift = [1.5, -2, 2.5, -1, 0.5][k % 5]
    position = [(0, [0, 0, 0], None), (1.2, shift(drift, 20, drift * 0.5), O), (1.25, [0, 0, 0], None)]
    scale = [(0, [0, 0, 0], None), (0.15, [1.2, 1.2, 1.2], O), (0.8, [0.9, 0.9, 0.9], None), (1.2, [0, 0, 0], I)]
    start = k * GLYPH_IDLE / SPARKS
    return cycle(position, start, GLYPH_IDLE), cycle(scale, start, GLYPH_IDLE)


HEART_IDLE = [(0, [1, 1, 1], None), (GLYPH_IDLE / 2, [1.06, 1, 1.06], S), (GLYPH_IDLE, [1, 1, 1], S)]
CORE_IDLE = [(0, [0.8, 1, 0.8], None), (GLYPH_IDLE / 2, [1.3, 1, 1.3], S), (GLYPH_IDLE, [0.8, 1, 0.8], S)]
HALO_IDLE = [(0, [0.88, 1, 0.88], None), (GLYPH_IDLE / 2, [1.12, 1, 1.12], S), (GLYPH_IDLE, [0.88, 1, 0.88], S)]


def glyph_idle():
    """Like the end of 3066, held: its heart breathes, its red core swells and its halo widens, slowly, sparks rise
    one after the other."""
    bones = {"heart": {"scale": HEART_IDLE}, "core": {"scale": CORE_IDLE}, "halo": {"scale": HALO_IDLE}}
    for k in range(SPARKS):
        position, scale = spark_cycle(k)
        bones[f"spark_{k}"] = {"position": position, "scale": scale}
    return {"length": GLYPH_IDLE, "loop": "loop", "bones": bones}


def glyph_spawn():
    """Like 3066 (f0-8): a dark blob of wax spreads out of its middle, the light ring and the heart come out of it, the
    flakes pop up around; it ends as its idle begins."""
    length = 0.4
    bones = {
        "puddle": {"scale": [(0, [0.08, 1, 0.08], None), (0.28, [1.04, 1, 1.04], O), (length, [1, 1, 1], S)]},
        "heart": {"scale": [(0, [0, 1, 0], None), (0.12, [0, 1, 0], None), (0.34, [1.1, 1, 1.1], O),
                            (length, HEART_IDLE[0][1], S)]},
        "core": {"scale": [(0, [0, 1, 0], None), (0.2, [0, 1, 0], None), (length, CORE_IDLE[0][1], O)]},
        "halo": {"scale": [(0, [0, 1, 0], None), (0.18, [0, 1, 0], None), (length, HALO_IDLE[0][1], O)]},
    }
    for k in range(FLAKES):
        start = 0.18 + 0.01 * k
        bones[f"flake_{k}"] = {"scale": [(0, [0, 0, 0], None), (start, [0, 0, 0], None),
                                         (start + 0.1, [1.25, 1.25, 1.25], O), (length, [1, 1, 1], S)]}
    for k in range(SPARKS):
        position, scale = spark_cycle(k)
        bones[f"spark_{k}"] = {"position": [(0, at(position, 0), None)],
                               "scale": [(0, [0, 0, 0], None), (0.3, [0, 0, 0], None), (length, at(scale, 0), None)]}
    return {"length": length, "loop": "hold", "bones": bones}


def glyph_fade():
    """Its sparks go out, its heart and its flakes shrink, the puddle shrinks and sinks into the ground."""
    length = 0.5
    bones = {
        "puddle": {"scale": [(0, [1, 1, 1], None), (0.12, [1.03, 1, 1.03], O), (length, [0, 1, 0], I)],
                   "position": [(0, [0, 0, 0], None), (0.3, [0, 0, 0], None), (length, [0, -0.3, 0], I)]},
        "heart": {"scale": [(0, [1, 1, 1], None), (0.08, [1.06, 1, 1.06], O), (0.32, [0, 1, 0], I)]},
        "core": {"scale": [(0, CORE_IDLE[0][1], None), (0.15, [0, 1, 0], I)]},
        "halo": {"scale": [(0, [1, 1, 1], None), (0.18, [1.35, 1, 1.35], O), (0.24, [0, 1, 0], I)]},
    }
    for k in range(FLAKES):
        start = 0.05 + 0.02 * k
        bones[f"flake_{k}"] = {"scale": [(0, [1, 1, 1], None), (start, [1, 1, 1], None), (start + 0.15, [0, 0, 0], I)]}
    for k in range(SPARKS):
        bones[f"spark_{k}"] = {"scale": [(0, [0, 0, 0], None)]}
    return {"length": length, "loop": "hold", "bones": bones}


# --- the dust cloud ---------------------------------------------------------------------------------------------------

DUST_LENGTH = 1.0
# the 8 cells around the dustmight (16 pixels each), and one puff over it
CELLS = [(dx, dz) for dx in (-1, 0, 1) for dz in (-1, 0, 1) if (dx, dz) != (0, 0)]
MOTES = 10
# the dust of the dustmight, a pale grey green (its clouds are mint in Dofus)
DUST = {"high": rgb("#e2eed6"), "light": rgb("#cbddbd"), "mid": rgb("#adc59f"), "shade": rgb("#8faa83"),
        "dark": rgb("#748e6a")}


def dust_layout():
    """(name, x, y, z, size) of each puff: on the cells around, a little off their middle, and one over it."""
    puffs = []
    for k, (dx, dz) in enumerate(CELLS):
        jx, jz = round(3 * noise(k, 0, 0, 7) - 1.5), round(3 * noise(k, 1, 0, 7) - 1.5)
        size = 9 if dx == 0 or dz == 0 else 8
        puffs.append((f"puff_{k}", 15 * dx + jx, 1 + (k * 2) % 3, 15 * dz + jz, size))
    puffs.append(("puff_top", 0, 12, 0, 10))
    return puffs


def dust_cloud():
    model = kit.Model("dust_cloud")
    root = model.bone("root", (0, 0, 0))
    for k, (name, x, y, z, size) in enumerate(dust_layout()):
        bone = model.bone(name, (x, y, z), parent=root)
        puff(model, bone, x, y, z, size, DUST, name, side=1 if k % 2 else -1)
    for k in range(MOTES):
        a = 2 * math.pi * (k + 0.5) / MOTES
        x, z = round(4 * math.cos(a), 1), round(4 * math.sin(a), 1)
        mote = model.bone(f"mote_{k}", (x, 6, z), parent=root)
        s = 1 + k % 2
        model.cube(mote, (x - s / 2, 6, z - s / 2), (x + s / 2, 6 + s, z + s / 2), lit(DUST), name=f"mote_{k}")
    return model


def dust_animation():
    """Like the AnimAttaque0 of the dustmight (f20-33): the clouds burst out of it onto the cells around and over it,
    drift up and out, and break into motes thinning away."""
    bones = {}
    for k, (name, x, y, z, size) in enumerate(dust_layout()):
        d = 0.012 * k
        if name == "puff_top":
            position = [(0, [0, -8, 0], None), (0.18, [0, 0, 0], O), (0.6, [0, 5, 0], S), (0.95, [0, 10, 0], I)]
        else:
            position = [(0, shift(-0.85 * x, -2, -0.85 * z), None), (0.16 + d, [0, 0, 0], O),
                        (0.6, shift(0.12 * x, 6, 0.12 * z), S), (0.95, shift(0.22 * x, 12, 0.22 * z), I)]
        bones[name] = {"position": position,
                       "scale": [(0, [0.25, 0.25, 0.25], None), (0.16 + d, [1.15, 1.1, 1.15], O),
                                 (0.35 + d, [1, 1, 1], S), (0.7, [1.12, 1.12, 1.12], None), (0.95, [0, 0, 0], I)]}
    for k in range(MOTES):
        a = 2 * math.pi * (k + 0.5) / MOTES
        dx, dz = math.cos(a), math.sin(a)
        start = 0.12 + 0.03 * (k % 4)
        end = 0.75 + 0.02 * k
        bones[f"mote_{k}"] = {
            "scale": [(0, [0, 0, 0], None), (start, [0, 0, 0], None), (start + 0.06, [1, 1, 1], O),
                      (end, [0, 0, 0], I)],
            "position": [(0, [0, 0, 0], None), (start, [0, 0, 0], None),
                         (end, shift(20 * dx, 14 + 4 * (k % 3), 20 * dz), O)]}
    return {"length": DUST_LENGTH, "loop": "hold", "bones": bones}


# --- the summoning puff -----------------------------------------------------------------------------------------------

SUMMON_LENGTH = 0.8
# a cell wide (radius 0.75 block at size 1)
SUMMON_PUFFS = 7
SUMMON_RADIUS = 8
PALE_GREEN = {"high": rgb("#fdffe6"), "light": rgb("#f2f7b6"), "mid": rgb("#d7ef98"), "shade": rgb("#b5e18c"),
              "dark": rgb("#90cc7e")}
# the light the drop blooms into
BLOOM = {"high": rgb("#fffee8"), "light": rgb("#fdf9b8"), "mid": rgb("#f4f48e"), "shade": rgb("#e2ee7c"),
         "dark": rgb("#c8e070")}
GREEN = {"high": rgb("#c8f8c4"), "light": rgb("#a2eeaa"), "mid": rgb("#66d488"), "shade": rgb("#4cba6c"),
         "dark": rgb("#3a9c58")}
# the green flame of 20001: dark green, its edge light
GREEN_FIRE = [(0.5, (72, 164, 84, 240)), (0.78, (92, 194, 104, 235)), (1.0, (168, 238, 150, 230))]
# a curl of green: its little cubes in a C, (across, up)
CURL = ((0, 0), (1, -0.5), (2, 0.5), (2.5, 1.8), (1.5, 2.8), (0.5, 2.6))


def drop(ctx):
    """A drop of light: round at its bottom, pointed at its top, white at its heart."""
    across, up = plane_coords(ctx)
    h = ctx.cube.to[1] - ctx.cube.frm[1]
    t = up / h
    half = 3 * math.sqrt(max(0, 1 - ((0.3 - t) / 0.3) ** 2)) if t < 0.3 else 3 * (1 - (t - 0.3) / 0.7) ** 0.8
    if abs(across) > half:
        return CLEAR
    ratio = abs(across) / max(half, 0.01)
    return (255, 254, 226, 245) if ratio < 0.45 and 0.15 < t < 0.7 else (250, 242, 140, 230)


def summon_puff():
    model = kit.Model("summon_puff")
    root = model.bone("root", (0, 0, 0))
    drop_bone = model.bone("drop", (0, 0, 0), parent=root)
    glow_planes(model, drop_bone, (0, 0, 0), 6, 14, drop, "drop", rotation=(0, 45, 0))
    # the drop blooms into a puff of light
    bloom_bone = model.bone("bloom", (0, 0, 0), parent=root)
    puff(model, bloom_bone, 0, 0, 0, 12, BLOOM, "bloom", glow=True)
    flame_bone = model.bone("flame", (0, 0, 0), parent=root)
    paint = flame(10, 16, 2.0, GREEN_FIRE)
    glow_planes(model, flame_bone, (0, 0, 0), 10, 16, paint, "flame", rotation=(0, 45, 0))
    for k in range(SUMMON_PUFFS):
        a = 2 * math.pi * k / SUMMON_PUFFS
        x, z = round(SUMMON_RADIUS * math.cos(a), 1), round(SUMMON_RADIUS * math.sin(a), 1)
        y = 1 + (k * 2) % 4
        bone = model.bone(f"puff_{k}", (x, y, z), parent=root)
        puff(model, bone, x, y, z, 5 + k % 2, PALE_GREEN, f"puff_{k}", side=1 if k % 2 else -1, glow=True)
        # a curl of green where it breaks up, in the plane across its way out
        curl = model.bone(f"curl_{k}", (x, y + 2, z), parent=root)
        tx, tz = -math.sin(a), math.cos(a)
        for c, (across, up) in enumerate(CURL):
            cx, cy, cz = x + across * tx - 1, y + 2 + up, z + across * tz - 1
            model.cube(curl, (cx - 0.5, cy - 0.5, cz - 0.5), (cx + 0.5, cy + 0.5, cz + 0.5), lit(GREEN, glow=True),
                       name=f"curl_{k}_{c}", glow=True)
    return model


def summon_animation():
    """Like 20001: a drop of light falls (f0), blooms yellow (f1-4) and lets a green flame rise (f2-8); pale green puffs
    burst around it (f3-8, its SHOT at 0.3 s) and break into green curls (f9-20) scattering into dots (f20-25)."""
    bones = {
        "drop": {"position": [(0, [0, 26, 0], None), (0.1, [0, 0, 0], I)],
                 "scale": [(0, [0.8, 1.2, 0.8], None), (0.1, [1, 1, 1], None), (0.13, [1.6, 0.4, 1.6], O),
                           (0.16, [0, 0, 0], I)]},
        "bloom": {"scale": [(0, [0, 0, 0], None), (0.09, [0, 0, 0], None), (0.1, [0.3, 0.2, 0.3], None),
                            (0.17, [1, 1, 1], O), (0.27, [1.08, 1.05, 1.08], S), (0.36, [0, 0, 0], I)]},
        "flame": {"scale": [(0, [0, 0, 0], None), (0.11, [0, 0, 0], None), (0.22, [1, 1.1, 1], O),
                            (0.4, [0.8, 1.3, 0.8], S), (0.5, [0, 0, 0], I)],
                  "position": [(0, [0, 0, 0], None), (0.2, [0, 0, 0], None), (0.5, [0, 4, 0], O)]},
    }
    for k in range(SUMMON_PUFFS):
        a = 2 * math.pi * k / SUMMON_PUFFS
        dx, dz = math.cos(a), math.sin(a)
        start = 0.12 + 0.01 * k
        bones[f"puff_{k}"] = {
            "scale": [(0, [0, 0, 0], None), (start - 0.02, [0, 0, 0], None), (start, [0.3, 0.3, 0.3], None),
                      (start + 0.12, [1.1, 1.1, 1.1], O), (0.42, [1, 1, 1], S), (0.56, [0, 0, 0], I)],
            "position": [(0, shift(-6 * dx, -1, -6 * dz), None), (start, shift(-5 * dx, -1, -5 * dz), None),
                         (start + 0.12, [0, 0, 0], O), (0.56, shift(3 * dx, 3, 3 * dz), None)]}
        bones[f"curl_{k}"] = {
            "scale": [(0, [0, 0, 0], None), (0.36 + 0.01 * k, [0, 0, 0], None), (0.46 + 0.01 * k, [1, 1, 1], O),
                      (0.68, [0.8, 0.8, 0.8], None), (0.78, [0, 0, 0], I)],
            "position": [(0, [0, 0, 0], None), (0.36, [0, 0, 0], None), (0.78, shift(6 * dx, 5, 6 * dz), O)],
            "rotation": [(0, [0, 0, 0], None), (0.36, [0, 0, 0], None), (0.78, [0, 60 if k % 2 else -60, 0], None)]}
    return {"length": SUMMON_LENGTH, "loop": "hold", "bones": bones}


# --- the sacarid's quake ----------------------------------------------------------------------------------------------

QUAKE_LENGTH = 0.6
# its circle of 2: the ring spreads to 2.5 blocks around its middle at size 1
QUAKE_RADIUS = 40
SEGMENTS = 18
SEGMENT_WIDTH = 14
SPIKE_HEIGHT = 10
CHUNKS = 8
CREAM = {"light": (255, 249, 226, 245), "mid": (247, 234, 198, 240), "shade": (232, 212, 168, 235)}
EARTH = {"high": rgb("#9a744a"), "light": rgb("#86603c"), "mid": rgb("#6b4a2e"), "shade": rgb("#5a3d25"),
         "dark": rgb("#432d1b")}
CRACK = {"crack": rgb("#2e2116"), "edge": rgb("#4a3626")}


def spikes(seed):
    """A stretch of the ring standing up: a band of cream jagged into three teeth, lit on their left side."""
    teeth = []
    for k in range(3):
        center = -4.7 + 4.7 * k + (noise(k, seed, 0, 13) - 0.5) * 1.5
        teeth.append((center, 2.6 + 1.0 * noise(k, seed, 1, 13), 4 + 5 * noise(k, seed, 2, 13)))

    def paint(ctx):
        across, up = plane_coords(ctx)
        best, side = 0, 0
        for c, w, h in teeth:
            v = h * (1 - abs(across - c) / w)
            if v > best:
                best, side = v, across - c
        if up > 1.5 + best:
            return CLEAR
        if up < 1.2:
            return CREAM["mid"]
        return CREAM["light"] if side < 0 else CREAM["mid"]

    return paint


def ground_band(seed):
    """Under it on the ground: a band of cream, ragged on its inner side (+z here)."""

    def paint(ctx):
        x, z = ground_coords(ctx)
        inner = 1.5 + 2 * noise(int(math.floor(x)), seed, 0, 17)
        if z > inner:
            return CLEAR
        return CREAM["shade"] if z > inner - 1 else CREAM["mid"]

    return paint


def cracks(ctx):
    """The ground cracked under the blow: dark cracks out of its middle, branching."""
    x, z = ground_coords(ctx)
    r = math.hypot(x, z)
    if r < 2.5:
        return CRACK["crack"]
    if r > 17.5:
        return CLEAR
    angle = math.atan2(z, x)
    for k in range(7):
        a = 2 * math.pi * k / 7 + 0.3 * math.sin(k * 2.3)
        # each crack zigzags out
        bend = a + 0.12 * math.sin(r * 0.6 + k)
        diff = (angle - bend + math.pi) % (2 * math.pi) - math.pi
        if abs(diff) * r < 0.85 + 0.5 * (r < 8) and r < 11 + 6 * noise(k, 0, 0, 19):
            return CRACK["crack"]
        if abs(diff) * r < 1.6 and r < 9:
            return CRACK["edge"]
        # a branch off its middle
        branch = bend + 0.5 * (1 if k % 2 else -1)
        diff = (angle - branch + math.pi) % (2 * math.pi) - math.pi
        if 7 < r < 13 and abs(diff) * r < 0.8:
            return CRACK["crack"]
    return CLEAR


def chunk_layout():
    """(angle, radius, size) of each clod of earth thrown up."""
    return [(2 * math.pi * (k + 0.4 * noise(k, 0, 0, 23)) / CHUNKS, 16 + 14 * noise(k, 1, 0, 23), 3 + k % 2)
            for k in range(CHUNKS)]


def sacarid_quake():
    model = kit.Model("sacarid_quake")
    root = model.bone("root", (0, 0, 0))
    crack = model.bone("cracks", (0, 0, 0), parent=root)
    model.cube(crack, (-18, 0.15, -18), (18, 0.15, 18), cracks, name="cracks")
    ring = model.bone("ring", (0, 0, 0), parent=root)
    half = SEGMENT_WIDTH / 2
    for k in range(SEGMENTS):
        angle = 360 * k / SEGMENTS
        angle = angle - 360 if angle > 180 else angle
        segment = model.bone(f"segment_{k}", (0, 0, 0), parent=ring, rotation=(0, angle, 0))
        # each stretch built on the north of the ring, turned to its place by its segment
        spike = model.bone(f"spike_{k}", (0, 0, -QUAKE_RADIUS), parent=segment)
        model.cube(spike, (-half, 0, -QUAKE_RADIUS), (half, SPIKE_HEIGHT, -QUAKE_RADIUS), spikes(k),
                   rotation=(-12 - 6 * (k % 3), 0, 0), origin=(0, 0, -QUAKE_RADIUS), name=f"spike_{k}", glow=True)
        y = 0.25 + 0.05 * (k % 2)
        model.cube(spike, (-half, y, -QUAKE_RADIUS - 3), (half, y, -QUAKE_RADIUS + 4), ground_band(k), name=f"band_{k}",
                   glow=True)
    for k, (a, r, size) in enumerate(chunk_layout()):
        x, z = round(r * math.cos(a), 1), round(r * math.sin(a), 1)
        chunk = model.bone(f"chunk_{k}", (x, size / 2, z), parent=root)
        model.cube(chunk, (x - size / 2, 0, z - size / 2), (x + size / 2, size, z + size / 2), speckled(EARTH, 140 + k),
                   name=f"chunk_{k}")
    return model


def quake_animation():
    """Like the AnimAttaque1 of the sacarid (f12-21): at the blow the ring of spikes bursts out of it and spreads to its
    circle of 2 (f12-15), the ground cracked under it, clods of earth thrown up; the spikes sink back one after the
    other (f16-21)."""
    bones = {
        "ring": {"scale": [(0, [0.15, 1, 0.15], None), (0.25, [1, 1, 1], "easeOutCubic"),
                           (QUAKE_LENGTH, [1.04, 1, 1.04], None)]},
        "cracks": {"scale": [(0, [0.2, 1, 0.2], None), (0.08, [1, 1, 1], O), (0.5, [1, 1, 1], None),
                             (QUAKE_LENGTH, [0, 1, 0], I)]},
    }
    for k in range(SEGMENTS):
        sink = 0.36 + 0.012 * ((k * 7) % SEGMENTS)
        bones[f"spike_{k}"] = {"scale": [(0, [1, 0.2, 1], None), (0.08, [1, 1.3, 1], O), (0.2, [1, 1, 1], S),
                                         (sink, [1, 0.9, 1], None), (min(sink + 0.18, QUAKE_LENGTH), [0, 0, 0], I)]}
    for k, (a, r, size) in enumerate(chunk_layout()):
        dx, dz = math.cos(a), math.sin(a)
        start = 0.03 + 0.25 * (r - 16) / 14 * 0.3
        land = start + 0.42
        bones[f"chunk_{k}"] = {
            "scale": [(0, [0, 0, 0], None), (start, [0, 0, 0], None), (start + 0.03, [1, 1, 1], None),
                      (land - 0.05, [1, 1, 1], None), (land, [0, 0, 0], I)],
            "position": [(0, [0, -1, 0], None), (start, [0, -1, 0], None),
                         (start + 0.2, shift(4 * dx, 12 + 5 * (k % 2), 4 * dz), O),
                         (land, shift(7 * dx, 0, 7 * dz), I)],
            "rotation": [(0, [0, 0, 0], None), (start, [0, 0, 0], None),
                         (land, [220 * (1 if k % 2 else -1), 90, 40], None)]}
    return {"length": QUAKE_LENGTH, "loop": "hold", "bones": bones}


# --- previews and export ----------------------------------------------------------------------------------------------

def _view(azimuth, elevation):
    az, el = math.radians(azimuth), math.radians(elevation)
    cam = np.array([math.sin(az) * math.cos(el), math.sin(el), math.cos(az) * math.cos(el)])
    right = np.cross(-cam, [0, 1, 0])
    right /= np.linalg.norm(right)
    return right, np.cross(right, -cam)


def _bounds(model, pose, azimuth, elevation):
    """Where the model is drawn on the screen, in pixels of the model, the way kit.render frames it (None if nothing
    shows)."""
    right, up = _view(azimuth, elevation)
    mats = kit.bone_matrices(model, pose)
    points = []
    for cube in model.cubes():
        m, o = mats[cube.bone.name]
        rot = kit.euler_matrix(*cube.rotation)
        origin = np.array(cube.origin)
        frm, to = np.array(cube.frm) - cube.inflate, np.array(cube.to) + cube.inflate
        for face in kit.FACES:
            if cube.uvs[face][2] == 0 or cube.uvs[face][3] == 0:
                continue
            if np.linalg.norm(m @ rot @ np.array(kit.NORMALS[face], dtype=float)) < 1e-9:
                continue
            points += [m @ (rot @ (np.array(p) - origin) + origin) + o for p in kit.face_corners(frm, to, face)]
    if not points:
        return None
    points = np.array(points)
    sx, sy = points @ right, points @ up
    return sx.min() - 2, sx.max() + 2, sy.min() - 2, sy.max() + 2


def _glow_mask(model):
    """The texture of the model, white where it glows, black elsewhere, its alpha kept."""
    full = np.asarray(model.texture.convert("RGBA")).copy()
    mask = full.copy()
    mask[..., :3] = 0
    for cube in model.cubes():
        if cube.params.get("glow"):
            w, h, d = (int(round(t - f)) for f, t in zip(cube.frm, cube.to))
            u, v = cube.box_uv
            mask[v:v + d + h, u:u + 2 * d + 2 * w, :3] = 255
    return full, Image.fromarray(mask, "RGBA")


def shot(model, pose, azimuth, elevation, scale, background=(46, 52, 64, 255)):
    """kit.render, the parts that glow in full light like in game (GeckoLib draws them without shading)."""
    lit = np.asarray(kit.render(model, azimuth, elevation, scale, pose, ground=False, background=background)).copy()
    if not any(c.params.get("glow") for c in model.cubes()):
        return Image.fromarray(lit, "RGBA")
    full, mask = _glow_mask(model)
    saved = kit.LIGHT0, kit.LIGHT1
    kit.LIGHT0 = kit.LIGHT1 = np.zeros(3)
    try:
        # without lights, every face is drawn at 0.4 of its color
        flat = np.asarray(kit.render(model, azimuth, elevation, scale, pose, ground=False, background=(0, 0, 0, 255)),
                          dtype=np.float32)
        glows = np.asarray(kit.render(model, azimuth, elevation, scale, pose, ground=False, background=(0, 0, 0, 255),
                                      texture=mask))[..., 0] > 50
    finally:
        kit.LIGHT0, kit.LIGHT1 = saved
    lit[glows, :3] = np.clip(flat[glows, :3] / 0.4, 0, 255).astype(np.uint8)
    return Image.fromarray(lit, "RGBA")


def strip(model, anims, name, times, azimuth=160, elevation=20, scale=8, background=(46, 52, 64, 255)):
    """The animation at these times, side by side, all framed alike so that what moves is seen to move."""
    poses = kit.animation_json(anims)["animations"][name]
    frames = []
    for t in times:
        pose = kit.pose_from_animation(poses, t)
        frames.append((pose, _bounds(model, pose, azimuth, elevation)))
    shown = [b for _, b in frames if b]
    x0, x1 = min(b[0] for b in shown), max(b[1] for b in shown)
    y0, y1 = min(b[2] for b in shown), max(b[3] for b in shown)
    width, height = int((x1 - x0) * scale) + 2, int((y1 - y0) * scale) + 2
    shots = []
    for pose, b in frames:
        canvas = Image.new("RGBA", (width, height), background)
        if b:
            canvas.paste(shot(model, pose, azimuth, elevation, scale, background),
                         (int((b[0] - x0) * scale), int((y1 - b[3]) * scale)))
        shots.append(canvas)
    return kit.sheet(shots, len(shots), background=background, labels=[f"{t:.2f} s" for t in times])


def preview(name, strips, scale, azimuth=160, elevation=20, texture_scale=3):
    """strips: (animation, times) for each animation to see."""

    def run(model, anims, out):
        out.mkdir(parents=True, exist_ok=True)
        for animation, times in strips:
            strip(model, anims, animation, times, azimuth, elevation, scale).save(
                out / f"{name}_{animation.split('.')[-1]}.png")
        texture = model.texture
        texture = texture.resize((texture.width * texture_scale, texture.height * texture_scale), Image.NEAREST)
        texture.save(out / f"{name}_texture.png")

    return run


def main():
    args = fam.arguments()
    spell_fx.finish(args, toothpick(), {"animation.model.idle": toothpick_idle()}, "toothpick", 64,
                    (2, 1, (0, 0, 0)), (2, 1, 0),
                    preview("toothpick", [("animation.model.idle", (0, 0.06, 0.12, 0.25))], 12, azimuth=120,
                            elevation=25, texture_scale=8))
    spell_fx.finish(args, toothpick_burst(), {"animation.model.play": burst_animation()}, "toothpick_burst", 64,
                    (2, 2, (0, 0.6, 0)), (2, 2, 0.6),
                    preview("toothpick_burst", [("animation.model.play", (0.03, 0.1, 0.2, 0.3, 0.42, 0.55, 0.66))], 8,
                            texture_scale=6))
    glyph_anims = {"animation.model.spawn": glyph_spawn(), "animation.model.idle": glyph_idle(),
                   "animation.model.fade": glyph_fade()}
    spell_fx.finish(args, wax_glyph(), glyph_anims, "wax_glyph", 256, (5.5, 2, (0, 0.7, 0)), (5.5, 2, 0.7),
                    preview("wax_glyph", [("animation.model.spawn", (0.05, 0.15, 0.25, 0.4)),
                                          ("animation.model.idle", (0, 0.5, 1.0, 1.5)),
                                          ("animation.model.fade", (0.05, 0.2, 0.35, 0.48))], 5, elevation=40))
    spell_fx.finish(args, dust_cloud(), {"animation.model.play": dust_animation()}, "dust_cloud", 128,
                    (4, 2.5, (0, 1, 0)), (4, 2.5, 1),
                    preview("dust_cloud", [("animation.model.play", (0.05, 0.15, 0.3, 0.5, 0.7, 0.85, 0.95))], 4,
                            elevation=25, texture_scale=4))
    spell_fx.finish(args, summon_puff(), {"animation.model.play": summon_animation()}, "summon_puff", 128,
                    (2.5, 2.5, (0, 1, 0)), (2.5, 2.5, 1),
                    preview("summon_puff", [("animation.model.play", (0.05, 0.12, 0.2, 0.3, 0.42, 0.55, 0.7))], 7,
                            elevation=15, texture_scale=4))
    spell_fx.finish(args, sacarid_quake(), {"animation.model.play": quake_animation()}, "sacarid_quake", 256,
                    (6, 2, (0, 0.5, 0)), (6, 2, 0.5),
                    preview("sacarid_quake", [("animation.model.play", (0.03, 0.1, 0.2, 0.3, 0.42, 0.52, 0.58))], 3,
                            elevation=35))


if __name__ == "__main__":
    main()
