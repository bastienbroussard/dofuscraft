"""
The effects of the spells of the four mobs of the forest of Astrub, after Dofus 3 (see
dofus-tools/monstres/foret_astrub: <mob>/fx_sorts, and <mob>/sprites/poses for the effects drawn in the attack of their
caster), played by a SpellFxEntity; the two projectiles are idle, their middle at the origin, flying along -z:
- prespic_quill: the quill the prespic whips off its tail (Moquerie, its AnimAttaque0): brown, thick in its middle, its
  tip on fire, flames and embers streaming back over it; idle, it spins on itself.
- mockery_burst: its impact (FX 20104): a white light, big beige petals thrown out of it that break into chips, then a
  round wave. Origin: the middle of the body hit.
- hide_burst: the Cache-cache of the prespic (its AnimAttaque1, f10-16): a white flash with two rays, a cream ring, and
  a burst of quills shot all around and up that fall back on the ground. Origin: its feet.
- acorn: the acorn the squirrol bats with its tail (Taie de Gland); idle, it tumbles.
- acorn_impact: its impact (FX 4944): white streaks, yellow sparks, a white ring thicker on one side, the acorn bouncing
  up and falling back. Origin: the impact.
- tusk_blow: the Perce-vessie of the boar (its AnimAttaque0, f10-18, and FX 20802): a flat yellow disc breaks into
  sparks and a cluster of stars is thrown the way of the push (-z). Origin: the middle of the body hit.
- rage_ring: the Charge Forcee of the boar (its AnimAttaque1, f8-22): a golden ring spreads on the ground and closes
  back, a sheaf of shards of energy shoots up out of it. Origin: its feet.
- pound_quake: the Deboyautage of the miliboowolf (its AnimAttaque0, f10-23): a flash, a short column of earth and
  clods, the ground cracked to the edge of its zone (2 blocks), a jagged wave of light running to it. Origin: under its
  fist.
- howl_breath: the Flair of the miliboowolf (its AnimAttaque1, f10-24): a breath in the colors of the rainbow, dulled,
  streams out of its muzzle, waves, and thins out into grey smoke. Origin: its muzzle.
- scent_ghost: what it leaves over each ally (FX 20611): a small grey ghost with big eyes, under a white hood, over a
  skirt of petals; it pops up, bobs, then stretches and thins out. Origin: just over the head.
- gust_crescent: the Rafale Venteuse of the squirrol (its AnimAttaque1, f8-18): a yellow-green crescent of wind, drawn
  with the brush of its tail, sweeping 4 blocks ahead, leaves carried along. Origin: the feet of the squirrol.
Their sizes are in their constants (1 block = 16 pixels at size 1); the Java side scales them.

Writes src/client/resources/assets/dofuscraft/geckolib/models/spell/<name>.geo.json, textures/entity/spell/<name>.png
and <name>_glowmask.png, geckolib/animations/spell/<name>.animation.json, and <models folder>/<name>.bbmodel and .png
(not overwritten without --force); previews in --preview <folder>, the parts that glow drawn in full light.

Run with: python tools/models/forest_spell_fx.py [names] [--models E:/Desktop/dofuscraft_models] [--preview <folder>]
[--no-export] [--force]: only the effects named, all of them without. Needs numpy and Pillow.
"""
import math
import sys

import numpy as np
from PIL import Image, ImageDraw

import gobball_family as fam
import model_kit as kit
import spell_fx
from gobball_family import CLEAR, I, O, S, mix, noise, rgb
from rogue import plane_coords
from vilinsekt_spell_fx import cycle, glow_planes, glowing, lit, shift, soft, speckled, strip

NOTHING = [0, 0, 0]


# --- shared -----------------------------------------------------------------------------------------------------------

def scale(*keys):
    """Keyframes of a scale, (time, scale or [x, y, z], easing), nothing until the first of them."""
    out = [(t, [s, s, s] if isinstance(s, (int, float)) else list(s), e) for t, s, e in keys]
    if out[0][0] > 0.002:
        out = [(0, NOTHING, None), (out[0][0] - 0.002, NOTHING, None)] + out
    return out


def between(*keys):
    """The same, gone at once after the last of them: one picture of a flipbook."""
    end = keys[-1][0]
    return scale(*keys) + [(end + 0.002, NOTHING, None)]


def aim(direction):
    """The rotation of a bone built along -z that turns it this way."""
    dx, dy, dz = direction
    return math.degrees(math.atan2(dy, math.hypot(dx, dz))), math.degrees(math.atan2(-dx, -dz)), 0


def toward(azimuth, elevation):
    """The direction at this azimuth, from -z, and this elevation, in degrees."""
    a, e = math.radians(azimuth), math.radians(elevation)
    return -math.sin(a) * math.cos(e), math.sin(e), -math.cos(a) * math.cos(e)


def thrown(velocity, gravity, start, end, floor=None, steps=6):
    """The keyframes of the position of something thrown at `start` at this velocity (pixels a second), falling, and of
    its rotation, kept pointing where it goes (for a bone turned by aim); it stops when it has fallen down to floor
    (from where it left). Returns them and the time it lands, or end."""
    vx, vy, vz = velocity
    flight = end - start
    if floor is not None:
        flight = min(flight, (vy + math.sqrt(vy * vy - 2 * gravity * floor)) / gravity)
    flat = math.hypot(vx, vz)
    rest = math.atan2(vy, flat)
    position, rotation = [(0, NOTHING, None)], [(0, NOTHING, None)]
    if start > 0:
        position.append((start, NOTHING, None))
        rotation.append((start, NOTHING, None))
    for k in range(1, steps + 1):
        t = flight * k / steps
        position.append((round(start + t, 4),
                         [round(c, 2) for c in shift(vx * t, vy * t - gravity * t * t / 2, vz * t)],
                         None))
        pitch = math.degrees(math.atan2(vy - gravity * t, flat) - rest)
        rotation.append((round(start + t, 4), [round(-pitch, 1), 0, 0], None))
    return position, rotation, start + flight


def from_middle(ctx):
    """Where a texel is on a flat plane, standing or on the ground, from the middle of the plane, in pixels: (to its
    right, up) or (x, -z)."""
    c = ctx.cube
    if abs(c.to[1] - c.frm[1]) < 1e-6:
        return ctx.local[0] - (c.frm[0] + c.to[0]) / 2, (c.frm[2] + c.to[2]) / 2 - ctx.local[2]
    across, up = plane_coords(ctx)
    return across, up - (c.to[1] - c.frm[1]) / 2


def band(radius, colors):
    """A round ring: its colors, a pixel each, from its edge inwards."""

    def paint(ctx):
        across, up = from_middle(ctx)
        k = int(math.floor(radius - math.hypot(across, up)))
        return colors[k] if 0 <= k < len(colors) else CLEAR

    return paint


def crescent(radius, thick, colors, towards):
    """A ring thickest towards this angle, thinning to nothing on the other side: colors from its edge inwards, whatever
    its thickness."""

    def paint(ctx):
        across, up = from_middle(ctx)
        depth = radius - math.hypot(across, up)
        width = thick * (0.5 + 0.5 * math.cos(math.atan2(up, across) - math.radians(towards))) ** 0.8
        if depth < 0 or depth > width or width < 0.8:
            return CLEAR
        return colors[min(int(depth / max(width, 1) * len(colors)), len(colors) - 1)]

    return paint


def teeth(angle, count, seed):
    """How far out a jagged edge is at this angle, from 0 to 1: pointed teeth, uneven."""
    turn = (angle / (2 * math.pi)) % 1 * count
    k = int(turn)
    skew = 0.3 + 0.4 * noise(k, seed, 1, 29)
    f = turn - k
    v = f / skew if f < skew else (1 - f) / (1 - skew)
    return v * (0.45 + 0.55 * noise(k, seed, 0, 29))


def jagged(inner, outer, spike, count, seed, colors, gaps=0.0, offset=(0, 0)):
    """A ring of light with pointed teeth on its outer edge (outer at the most) and bites on its inner one; with gaps,
    broken into fragments. colors: its inside, its middle, its points. offset: where the middle of the plane is from the
    middle of the ring."""

    def paint(ctx):
        across, up = from_middle(ctx)
        across, up = across + offset[0], up + offset[1]
        r, angle = math.hypot(across, up), math.atan2(up, across)
        edge = outer - spike * (1 - teeth(angle, count, seed))
        hollow = inner + spike * 0.5 * teeth(angle + 0.1, count + 3, seed + 1)
        if r > edge or r < hollow:
            return CLEAR
        if gaps and noise(int((angle + math.pi) / (2 * math.pi) * count * 1.7), seed, 2, 29) < gaps:
            return CLEAR
        return colors[0] if r < hollow + 1.2 else colors[2] if r > outer - spike * 0.6 else colors[1]

    return paint


def shard(model, bone, foot, size, colors, name):
    """A shard of light: two crossed squares standing on a corner, at its foot, to be stretched by the scale of its bone
    (1.4 times its size high before that). colors: its heart, its body, its edge."""
    x, y, z = foot
    half, middle = size / 2, y + size * math.sqrt(0.5)

    def paint(ctx):
        out = (abs(ctx.model[0] - x) + abs(ctx.model[1] - middle) + abs(ctx.model[2] - z)) / (size * math.sqrt(0.5))
        return colors[0] if out < 0.5 else colors[1] if out < 0.8 else colors[2]

    glowing([model.cube(bone, (x - half, middle - half, z), (x + half, middle + half, z), paint, rotation=(0, 0, 45),
                        name=name),
             model.cube(bone, (x, middle - half, z - half), (x, middle + half, z + half), paint, rotation=(45, 0, 0),
                        name=name)])


def bar(model, bone, start, end, color, name, thin=0.25, glow=True):
    """A thin bar one pixel wide along -z, between these z."""
    cube = model.cube(bone, (-0.5, -0.5, start), (0.5, 0.5, end), color if callable(color) else fam.solid(color),
                      inflate=-thin, name=name)
    if glow:
        glowing([cube])
    return cube


def twinkle(model, bone, at, size, core, ray, name, axes="xyz"):
    """A star seen from every side: thin rays crossing at this point, its heart white."""
    x, y, z = at
    cubes = [model.cube(bone, (x - 0.5, y - 0.5, z - 0.5), (x + 0.5, y + 0.5, z + 0.5), fam.solid(core), inflate=0.25,
                        name=name)]
    for axis in axes:
        reach = [0.5, 0.5, 0.5]
        reach["xyz".index(axis)] = size / 2
        cubes.append(model.cube(bone, (x - reach[0], y - reach[1], z - reach[2]),
                                (x + reach[0], y + reach[1], z + reach[2]),
                                lambda ctx: core if np.abs(ctx.local - np.array(at)).max() < 1.6 else ray,
                                inflate=-0.25, name=f"{name}_{axis}"))
    glowing(cubes)
    return cubes


def light_ball(model, bone, size, at, color, name):
    """A ball of light, its middle at this point: boxes with their corners on a sphere this wide."""
    boxes = [(0.58,) * 3] + [tuple(0.9 if i == axis else 0.32 for i in range(3)) for axis in range(3)] + \
            [tuple(0.3 if i == axis else 0.68 for i in range(3)) for axis in range(3)]
    cubes = []
    for k, box in enumerate(boxes):
        reach = [round(size * share) / 2 for share in box]
        cubes.append(model.cube(bone, tuple(c - r for c, r in zip(at, reach)), tuple(c + r for c, r in zip(at, reach)),
                                fam.solid(color), name=f"{name}_{k}"))
    glowing(cubes)


def lump(model, bone, at, size, height, turn, paint, name):
    """A lump of cloud or earth, at the middle of its bottom: three boxes turned in one another, so that it is round
    without being stepped."""
    x, y, z = at
    for k, (wide, low, high) in enumerate(((size, 0, height), (size, 1, height - 1), (size - 3, -1, height + 1))):
        model.cube(bone, (x - wide / 2, y + low, z - wide / 2), (x + wide / 2, y + high, z + wide / 2), paint,
                   rotation=(0, turn + (0, 45, 22)[k], 0), name=f"{name}_{k}")


# the waves drawn facing the eye in Dofus are stood across the way of the spell (z), turned by this so that they are
# never seen quite from their edge, from the front nor from the side
WAVE_TURN = (0, 28, 0)


# --- the quill of the prespic -----------------------------------------------------------------------------------------

# its length: 14 pixels, 0.9 block at size 1, its point at -z
QUILL_HALF = 7
QUILL = {"light": rgb("#d46c1c"), "mid": rgb("#b4621e"), "dark": rgb("#9a541a"), "shade": rgb("#7c4415"),
         "root": rgb("#603814"), "edge": rgb("#f48424")}
# the fire of AnimAttaque0: yellow at its heart, orange, red orange at the end of its tongues
QUILL_FIRE = {"heart": (255, 250, 190, 245), "yellow": (255, 236, 60, 240), "orange": (255, 176, 40, 235),
              "deep": (255, 130, 44, 230), "red": (242, 92, 44, 225)}
FLAME_WIDTH, FLAME_FROM, FLAME_TO = 6, -9, 4
EMBERS = 4


def quill_paint(ctx):
    """Brown, orange on its back, darker under it and at its root."""
    z = ctx.model[2]
    if z > 5:
        return QUILL["root"] if ctx.normal[1] < 0.5 else QUILL["shade"]
    if abs(ctx.normal[2]) > 0.5:
        return QUILL["dark"]
    if ctx.normal[1] < -0.5:
        return QUILL["shade"]
    if ctx.normal[1] > 0.5:
        return QUILL["edge"] if abs(ctx.model[0]) < 0.6 and z < 3 else QUILL["light"] if z < 2 else QUILL["mid"]
    return QUILL["mid"] if ctx.model[1] > 0 and z < 3 else QUILL["dark"]


def quill_flame(tongues, width):
    """A flame lying along the quill, sharp ahead of its point, its tongues streaming back: (across, length, half
    width)."""

    def paint(ctx):
        flat_x = abs(ctx.cube.to[0] - ctx.cube.frm[0]) < 1e-6
        across = ctx.local[1] if flat_x else ctx.local[0]
        z0, z1 = ctx.cube.frm[2], ctx.cube.to[2]
        along = ctx.local[2] - z0
        length = z1 - z0
        head = 5
        half = width / 2
        if along < head:
            edge = half * (along / head) ** 0.7
            if abs(across) > edge:
                return CLEAR
            inner = abs(across) / max(edge, 0.5)
            if inner < 0.4 and along > 1:
                return QUILL_FIRE["heart"]
            return QUILL_FIRE["yellow" if inner < 0.75 else "orange"]
        for at, tongue, thick in tongues:
            t = (along - head) / (tongue * (length - head))
            if t <= 1 and abs(across - at * half * (1 - 0.25 * t)) <= thick * (1 - t) + 0.3:
                return (QUILL_FIRE["yellow"] if t < 0.25 else QUILL_FIRE["orange"] if t < 0.55 else
                        QUILL_FIRE["deep"] if t < 0.8 else QUILL_FIRE["red"])
        return CLEAR

    return paint


def prespic_quill():
    model = kit.Model("prespic_quill")
    root = model.bone("root", (0, 0, 0))
    quill = model.bone("quill", (0, 0, 0), parent=root)
    for name, half, z0, z1 in (("front", 1, -5, -2), ("middle", 1.5, -2, 3), ("back", 1, 3, 5),
                               ("root_end", 0.5, 5, 7)):
        model.cube(quill, (-half, -half, z0), (half, half, z1), quill_paint, name=name)
    point = model.cube(quill, (-0.5, -0.5, -QUILL_HALF), (0.5, 0.5, -5),
                       lambda ctx: QUILL_FIRE["heart"] if ctx.model[2] < -6 else QUILL_FIRE["yellow"], name="point")
    glowing([point])
    shapes = (((-0.75, 0.8, 1.1), (0.8, 1.0, 1.1)), ((-0.7, 0.6, 0.9), (0.75, 0.9, 0.9)))
    half = FLAME_WIDTH / 2
    for k, turn in enumerate((0, 45)):
        flames = model.bone(f"flames_{k}", (0, 0, -QUILL_HALF), parent=root)
        z0, z1 = FLAME_FROM + 2 * k, FLAME_TO - k
        wide = half - k
        paint = quill_flame(shapes[k], 2 * wide)
        glowing([model.cube(flames, (0, -wide, z0), (0, wide, z1), paint, rotation=(0, 0, turn), origin=(0, 0, z0),
                            name=f"flame_{k}_up"),
                 model.cube(flames, (-wide, 0, z0), (wide, 0, z1), paint, rotation=(0, 0, turn), origin=(0, 0, z0),
                            name=f"flame_{k}_flat")])
    for k in range(EMBERS):
        a = math.radians(45 + 360 * k / EMBERS)
        x, y = round(2.5 * math.cos(a), 1), round(2.5 * math.sin(a), 1)
        ember = model.bone(f"ember_{k}", (x, y, -3), parent=root)
        color = QUILL_FIRE["orange"] if k % 2 else QUILL_FIRE["deep"]
        glowing([model.cube(ember, (x - 0.5, y - 0.5, -4), (x + 0.5, y + 0.5, -2), fam.solid(color),
                            name=f"ember_{k}")])
    return model


def quill_idle():
    """It spins on itself, its flames licking back one after the other, embers leaving them."""
    length = 0.5
    bones = {
        "quill": {"rotation": [(0, NOTHING, None), (length, [0, 0, 360], None)]},
        "flames_0": {"rotation": [(0, NOTHING, None), (length, [0, 0, 360], None)],
                     "scale": [(0, [1, 1, 1], None), (0.12, [0.9, 0.9, 1.15], S), (0.25, [1.05, 1.05, 0.95], S),
                               (0.38, [0.92, 0.92, 1.1], S), (length, [1, 1, 1], S)]},
        "flames_1": {"rotation": [(0, NOTHING, None), (length, [0, 0, 360], None)],
                     "scale": [(0, [0.9, 0.9, 1.15], None), (0.12, [1.1, 1.1, 0.9], S), (0.25, [0.9, 0.9, 1.2], S),
                               (0.38, [1.05, 1.05, 0.95], S), (length, [0.9, 0.9, 1.15], S)]},
    }
    for k in range(EMBERS):
        a = math.radians(45 + 360 * k / EMBERS)
        away = shift(1.5 * math.cos(a), 1.5 * math.sin(a) + 1, 14)
        start = k * length / EMBERS
        bones[f"ember_{k}"] = {
            "position": cycle([(0, NOTHING, None), (0.4, away, None), (0.41, NOTHING, None)], start, length),
            "scale": cycle([(0, NOTHING, None), (0.05, [1, 1, 1], None), (0.4, NOTHING, I), (0.49, NOTHING, None)],
                           start,
                           length)}
    return {"length": length, "loop": "loop", "bones": bones}


# --- the impact of the Moquerie ---------------------------------------------------------------------------------------

MOCKERY_LENGTH = 0.7
# a block around its middle at size 1
MOCKERY_RADIUS = 16
PETAL = {"light": rgb("#fcf2c2"), "mid": rgb("#dccc94"), "shade": rgb("#d0c088")}
CHIP = {"high": rgb("#fcf2c2"), "light": rgb("#eadfac"), "mid": rgb("#dccc94"), "shade": rgb("#c4b47c"),
        "dark": rgb("#a89a66")}
CHIPS = 12
# (azimuth, elevation, size) of each petal: a ring of seven, four over them, two under
PETALS = [(360 * k / 7 + 10, 8 if k % 2 else -14, 1.0 if k % 2 else 0.9) for k in range(7)] + \
         [(360 * k / 4 + 30, 52, 1.0 if k % 2 else 1.15) for k in range(4)] + [(70, -55, 0.8), (250, -50, 0.85)]
PETAL_ROLLS = (35, -50, 70, -20, 55, -65, 25, 20, -30, 40, -15, 60, -40)


def petal_paint(ctx):
    """A petal of 20104 lying flat, 12 pixels long, its foot at -2: narrow at its foot, widest past its middle, round at
    its end; flat beige, a pale edge along one side."""
    along, across = -ctx.local[2] - 2, ctx.local[0]
    t = along / 12
    half = 3.9 * math.sin(math.pi * min(1, t * 0.93 + 0.03) ** 1.35) ** 0.75
    if abs(across) > half:
        return CLEAR
    return PETAL["light"] if across < 1 - half or t < 0.2 else PETAL["mid"]


def petal_rib(ctx):
    """What gives it some thickness: a rib along its middle."""
    if ctx.face in ("up", "down"):
        return PETAL["light"] if ctx.local[0] < -0.5 or -ctx.local[2] < 6 else PETAL["mid"]
    return PETAL["light"] if ctx.face == "west" else PETAL["shade"]


def mockery_burst():
    model = kit.Model("mockery_burst")
    root = model.bone("root", (0, 0, 0))
    heart = model.bone("heart", (0, 0, 0), parent=root)
    light_ball(model, heart, 9, (0, 0, 0), (255, 255, 246, 250), "heart")
    for k, (azimuth, elevation, _) in enumerate(PETALS):
        petal = model.bone(f"petal_{k}", (0, 0, 0), parent=root, rotation=aim(toward(azimuth, elevation)))
        # each rolled its own way
        roll = {"rotation": (0, 0, PETAL_ROLLS[k]), "origin": (0, 0, 0)}
        model.cube(petal, (-4, 0, -14), (4, 0, -2), petal_paint, name=f"petal_{k}", **roll)
        model.cube(petal, (-1.5, -1, -11), (1.5, 1, -3), petal_rib, name=f"petal_{k}_rib", **roll)
    wave = model.bone("wave", (0, 0, 0), parent=root, rotation=WAVE_TURN)
    thick = model.bone("wave_thick", (0, 0, 0), parent=wave)
    golden = [(214, 190, 118, 220), (232, 212, 140, 235), (252, 240, 190, 245), (236, 218, 150, 230),
              (214, 196, 120, 210)]
    glowing([model.cube(thick, (-12, -12, 0), (12, 12, 0), band(12, golden), name="wave_thick")])
    thin = model.bone("wave_thin", (0, 0, 0), parent=wave)
    glowing([model.cube(thin, (-MOCKERY_RADIUS, -MOCKERY_RADIUS, 0), (MOCKERY_RADIUS, MOCKERY_RADIUS, 0),
                        band(MOCKERY_RADIUS, [(236, 220, 160, 225), (252, 244, 200, 240)]), name="wave_thin")])
    for k in range(CHIPS):
        x, y, z = (round(8 * c, 1) for c in toward(360 * k / CHIPS + 8, 45 - 80 * ((k * 5) % CHIPS) / CHIPS))
        chip = model.bone(f"chip_{k}", (x, y, z), parent=root, rotation=(0, 40 * k, 25 * (k % 3)))
        w, h, d = 2 + k % 2, 1 + (k // 2) % 2, 2
        model.cube(chip, (x - w / 2, y - h / 2, z - d / 2), (x + w / 2, y + h / 2, z + d / 2), speckled(CHIP, 20 + k),
                   name=f"chip_{k}")
    return model


def mockery_animation():
    """Like 20104: a white light (f1), petals of spray swelling out of it (f2-6), the light showing again in their
    middle (f6); they break into chips (f7-11) behind a golden wave that widens and thins (f8-13)."""
    bones = {
        "heart": {"scale": scale((0, 0.5, None), (0.05, 1.1, O), (0.12, 0.7, S), (0.24, 1.35, O), (0.36, 1.0, S),
                                 (0.48, 0.8, S), (0.6, 0, I))},
        "wave_thick": {"scale": between((0.24, 0.5, None), (0.37, 1.0, O))},
        "wave_thin": {"scale": between((0.372, 0.8, None), (0.62, 1.0, O))},
    }
    for k, (azimuth, elevation, size) in enumerate(PETALS):
        dx, dy, dz = toward(azimuth, elevation)
        d = 0.008 * (k % 4)
        bones[f"petal_{k}"] = {
            "scale": scale((0.03 + d, 0.15, None), (0.15 + d, size, O), (0.25 + d, 1.05 * size, S), (0.38 + d, 0, I)),
            "position": [(0, NOTHING, None), (0.22, NOTHING, None),
                         (0.38 + d, shift(4 * dx, 4 * dy - 1, 4 * dz), None)]}
    for k in range(CHIPS):
        dx, dy, dz = toward(360 * k / CHIPS + 8, 45 - 80 * ((k * 5) % CHIPS) / CHIPS)
        start = 0.24 + 0.01 * (k % 4)
        position, _, _ = thrown((26 * dx, 26 * dy + 14, 26 * dz), 70, start, 0.68, steps=4)
        bones[f"chip_{k}"] = {
            "position": position,
            "scale": scale((start, 0.5, None), (start + 0.06, 1.2, O), (0.5, 0.9, None), (0.6 + 0.02 * (k % 4), 0, I)),
            "rotation": [(0, NOTHING, None), (start, NOTHING, None), (0.68, [120, 160 if k % 2 else -160, 0], None)]}
    return {"length": MOCKERY_LENGTH, "loop": "hold", "bones": bones}


# --- the burst of quills of the Cache-cache ---------------------------------------------------------------------------

HIDE_LENGTH = 0.7
HIDE_RADIUS = 25.6
HIDE_QUILLS = 24
# the middle of the prespic rolled up in the air
HIDE_HEIGHT = 9
HIDE_GRAVITY = 300
# how far down they fall: their points in the ground
HIDE_FALL = 5 - HIDE_HEIGHT
# the quills of AnimAttaque1: red orange at their foot, yellow at their point
DART = {"foot": rgb("#e8582a"), "mid": rgb("#f07a24"), "light": rgb("#fa9428"), "shade": rgb("#c25418")}
DART_TIP = {"base": (255, 190, 40, 245), "point": (255, 232, 60, 250)}
CREAM = (248, 232, 178, 240)


def hide_quills():
    """The velocity of each quill, in pixels a second: shot all around, from a little under level to almost straight up,
    each as fast as it must be to fall within the radius of the burst."""
    quills = []
    for k in range(HIDE_QUILLS):
        up = (k + 0.5) / HIDE_QUILLS
        rise = -14 + 88 * up
        flight = (rise + math.sqrt(rise * rise - 2 * HIDE_GRAVITY * HIDE_FALL)) / HIDE_GRAVITY
        far = (HIDE_RADIUS - 9) * (1 - 0.65 * up ** 3) * (0.82 + 0.18 * noise(k, 0, 0, 5))
        dx, _, dz = toward(137.5 * k, 0)
        quills.append((dx * far / flight, rise, dz * far / flight))
    return quills


def dart_paint(ctx):
    along = -ctx.model[2]
    if ctx.normal[1] < -0.5:
        return DART["shade"]
    color = DART["foot"] if along < 5 else DART["mid"] if along < 6 else DART["light"]
    return color if ctx.normal[1] > 0.5 else mix(color, DART["shade"], 0.35)


def hide_burst():
    model = kit.Model("hide_burst")
    root = model.bone("root", (0, 0, 0))
    middle = (0, HIDE_HEIGHT, 0)
    flash = model.bone("flash", middle, parent=root)
    light_ball(model, flash, 16, middle, (255, 255, 252, 250), "flash")
    rays = model.bone("rays", middle, parent=root, rotation=(0, -15, 45))
    for k, (length, up) in enumerate(((50, 0), (36, 1.5))):
        x, y = 0, HIDE_HEIGHT + up
        glowing([model.cube(rays, (x - length / 2, y - 0.5, -0.5), (x + length / 2, y + 0.5, 0.5),
                            fam.solid((255, 255, 250, 240)), inflate=-0.25, name=f"ray_{k}")])
    wave = model.bone("wave", middle, parent=root, rotation=WAVE_TURN)
    glowing([model.cube(wave, (-14, HIDE_HEIGHT - 14, 0), (14, HIDE_HEIGHT + 14, 0),
                        band(14, [(240, 214, 160, 225), CREAM]), name="wave")])
    for k, velocity in enumerate(hide_quills()):
        quill = model.bone(f"quill_{k}", middle, parent=root, rotation=aim(velocity))
        y = HIDE_HEIGHT
        model.cube(quill, (-1, y - 1, -7), (1, y + 1, -4), dart_paint, name=f"quill_{k}")
        glowing([model.cube(quill, (-0.5, y - 0.5, -10), (0.5, y + 0.5, -7),
                            lambda ctx: DART_TIP["point"] if ctx.model[2] < -8 else DART_TIP["base"], name=f"tip_{k}")])
    return model


def hide_animation():
    """Like the AnimAttaque1 of the prespic (f10-16): it vanishes in a ball of white light crossed by two rays (f10), a
    cream ring widens around it while the quills burst out (f11-12); they fly all around (f13-16), here falling to the
    ground."""
    bones = {
        "flash": {"scale": scale((0, 0.5, None), (0.05, 1.15, O), (0.1, 1.0, S), (0.2, 0, I))},
        "rays": {"scale": between((0.02, [0.5, 1, 1], None), (0.07, [1, 1, 1], O), (0.12, [0.2, 0.6, 0.6], I))},
        "wave": {"scale": between((0.04, 0.6, None), (0.2, 1.1, O))},
    }
    for k, velocity in enumerate(hide_quills()):
        start = 0.05 + 0.006 * (k % 5)
        position, rotation, landed = thrown(velocity, HIDE_GRAVITY, start, 0.6, floor=HIDE_FALL)
        gone = min(landed + 0.1, 0.69)
        bones[f"quill_{k}"] = {
            "position": position, "rotation": rotation,
            "scale": scale((start, 0.3, None), (start + 0.06, 1.1, O), (landed, 1.0, None), (gone, 0, I))}
    return {"length": HIDE_LENGTH, "loop": "hold", "bones": bones}


# --- the acorn --------------------------------------------------------------------------------------------------------

NUT = {"high": rgb("#d4a470"), "light": rgb("#bc8454"), "mid": rgb("#a46a38"), "shade": rgb("#84502a"),
       "dark": rgb("#683c1e")}
CUP = {"light": rgb("#8a8444"), "mid": rgb("#6c6a32"), "shade": rgb("#545c2c"), "dark": rgb("#3e4220"),
       "stem": rgb("#748444")}


def nut_paint(ctx):
    """The nut: a light on each side, darker to its point."""
    if ctx.normal[1] < -0.5:
        return NUT["dark"]
    if ctx.h < 3:
        return NUT["shade"]
    if ctx.i == 1:
        return NUT["high"] if ctx.j == 1 else NUT["light"]
    return NUT["mid"] if ctx.j < 2 else NUT["shade"]


def cup_paint(ctx):
    """Its cup: olive, its scales in two rows."""
    if ctx.normal[1] < -0.5:
        return CUP["dark"]
    if ctx.normal[1] > 0.5:
        return CUP["light"]
    return CUP["mid"] if ctx.j == 0 else CUP["shade"] if ctx.i % 2 else CUP["mid"]


def add_acorn(model, bone):
    """The acorn, its middle at the origin: its nut and its cup, 0.35 block across, its point and its stem."""
    model.cube(bone, (-1, -3.5, -1), (1, -2.5, 1), nut_paint, name="point")
    model.cube(bone, (-2, -2.5, -2), (2, 0.5, 2), nut_paint, name="nut")
    model.cube(bone, (-2.5, -0.5, -2.5), (2.5, 1.5, 2.5), cup_paint, name="cup")
    model.cube(bone, (-1.5, 1.5, -1.5), (1.5, 2.5, 1.5), cup_paint, name="cup_top")
    model.cube(bone, (-0.5, 2.5, -0.5), (0.5, 3.5, 0.5), fam.solid(CUP["stem"]), name="stem")


def acorn():
    model = kit.Model("acorn")
    # leaning, so that it does not turn quite flat
    root = model.bone("root", (0, 0, 0), rotation=(0, 0, 18))
    nut = model.bone("acorn", (0, 0, 0), parent=root)
    add_acorn(model, nut)
    return model


def acorn_idle():
    """It tumbles forward, head over heels."""
    length = 0.5
    return {"length": length, "loop": "loop", "bones": {
        "acorn": {"rotation": [(0, NOTHING, None), (length, [360, 0, 0], None)]}}}


# --- its impact -------------------------------------------------------------------------------------------------------

ACORN_LENGTH = 0.8
# the ring, 0.8 block around the impact
ACORN_RING = 13
STREAKS = 10
SPARKS = 7
# 4944: white, its shadow and the halo of its sparks yellow olive
ACORN_RING_COLORS = [(255, 255, 255, 245), (244, 246, 226, 240), (214, 216, 150, 225), (166, 168, 92, 200)]
SPARK = ((255, 255, 252, 250), (255, 250, 190, 245), (236, 222, 96, 225))


def acorn_impact():
    model = kit.Model("acorn_impact")
    root = model.bone("root", (0, 0, 0))
    wave = model.bone("wave", (0, 0, 0), parent=root, rotation=WAVE_TURN)
    disc = model.bone("disc", (0, 0, 0), parent=wave)
    glowing([model.cube(disc, (-5, -5, -1), (5, 5, -1), band(5, [(255, 244, 150, 245), (250, 226, 96, 235),
                                                               (226, 206, 110, 215), (206, 190, 110, 200),
                                                               (206, 190, 110, 200)]), name="disc")])
    for name, thick, colors in (("thick", 5.5, ACORN_RING_COLORS), ("thin", 2.4, ACORN_RING_COLORS[:3])):
        ring = model.bone(f"ring_{name}", (0, 0, 0), parent=wave)
        glowing([model.cube(ring, (-ACORN_RING, -ACORN_RING, 0.6), (ACORN_RING, ACORN_RING, 0.6),
                            crescent(ACORN_RING, thick, colors, -35), name=f"ring_{name}")])
    for k in range(STREAKS):
        streak = model.bone(f"streak_{k}", (0, 0, 0), parent=wave, rotation=aim(streak_direction(k)))
        bar(model, streak, -9 - k % 3, -5, (255, 255, 255, 245), f"streak_{k}", thin=0.15)
    for k in range(SPARKS):
        # standing around the hit, pointing out of it
        a = math.radians(spark_angle(k))
        foot = (round(-6 * math.sin(a), 1), round(6 * math.cos(a), 1), 0)
        spark = model.bone(f"spark_{k}", foot, parent=wave, rotation=(0, 0, spark_angle(k)))
        shard(model, spark, foot, 3 + k % 2, SPARK, f"spark_{k}")
    nut = model.bone("acorn", (0, 0, 0), parent=root)
    add_acorn(model, nut)
    return model


def streak_direction(k):
    a = 2 * math.pi * (k + 0.35 * noise(k, 0, 0, 11)) / STREAKS
    return math.cos(a), math.sin(a), 0.25 * (-1) ** k


def spark_angle(k):
    """Around the ring, two close together at the top like in 4944."""
    return (-72, -34, -8, 22, 74, 125, 205)[k]


def acorn_impact_animation():
    """Like 4944: the blow (a yellow disc, white streaks, f0), a white ring and yellow sparks bursting out of it (f1-3),
    thinning (f4-8) while the acorn, thrown up, turns over and falls back (f1-16)."""
    bones = {
        "disc": {"scale": between((0, 0.5, None), (0.04, 1.0, O), (0.1, 1.25, None))},
        "ring_thick": {"scale": between((0.04, 0.45, None), (0.16, 1.0, O))},
        "ring_thin": {"scale": between((0.162, 1.0, None), (0.36, 1.12, O))},
    }
    for k in range(STREAKS):
        dx, dy, dz = streak_direction(k)
        far = 7 + 3 * (k % 3)
        bones[f"streak_{k}"] = {
            "scale": scale((0, [1, 1, 0.4], None), (0.05, [1, 1, 1.1], O), (0.24 + 0.02 * (k % 3), 0, I)),
            "position": [(0, shift(-3 * dx, -3 * dy, -3 * dz), None), (0.24, shift(far * dx, far * dy, far * dz), O)]}
    for k in range(SPARKS):
        a = math.radians(spark_angle(k))
        dx, dy = -math.sin(a), math.cos(a)
        bones[f"spark_{k}"] = {
            "scale": scale((0.03, [0.4, 0.5, 0.4], None), (0.1, [1.1, 2.2 + 0.3 * (k % 3), 1.1], O),
                           (0.2, [0.7, 1.8, 0.7], None),
                           (0.36 + 0.02 * (k % 4), [0, 0.8, 0], I)),
            "position": [(0, NOTHING, None), (0.36, shift(9 * dx, 9 * dy, 0), O)]}
    position, _, _ = thrown((14, 78, 24), 270, 0, 0.74, steps=10)
    bones["acorn"] = {"position": position, "rotation": [(0, NOTHING, None), (0.74, [-520, 0, 60], None)],
                      "scale": scale((0, 1, None), (0.64, 1, None), (0.76, 0, I))}
    return {"length": ACORN_LENGTH, "loop": "hold", "bones": bones}


# --- the blow of the tusks --------------------------------------------------------------------------------------------

TUSK_LENGTH = 0.7
# the disc 0.9 block around the hit, the stars thrown 2.5 blocks
TUSK_DISC = 15
TUSK_REACH = 42
TUSK_SHARDS = 9
# 7 big stars, each with the streak it leaves, and 7 small ones, in a cluster: (x, y)
STARS = [(0, 1), (4, 3), (-4, 2), (1, 6), (-2, -4), (4, -3), (-6, -2)]
MOTES = [(2, 4), (-3, 5), (6, 0), (-1, -1), (2, -6), (-5, 4), (6, 5)]
STAR = {"core": (255, 255, 255, 250), "ray": (255, 250, 190, 245), "small": (246, 226, 88, 245),
        "orange": (250, 178, 112, 240), "streak": (255, 246, 190, 225)}
YELLOW = {"rim": (255, 250, 150, 245), "bright": (252, 238, 60, 240), "mid": (236, 206, 48, 225),
          "dull": (190, 160, 44, 205)}


def blow_disc(ctx):
    """The disc of AnimAttaque0: a bright rim, its inside dull, a burst of light in its middle."""
    across, up = from_middle(ctx)
    r = math.hypot(across, up)
    if r > TUSK_DISC:
        return CLEAR
    if r > TUSK_DISC - 1.3:
        return YELLOW["rim"]
    if r > TUSK_DISC - 2.6:
        return YELLOW["bright"]
    burst = 5 + 5.5 * teeth(math.atan2(up, across), 11, 3)
    if r < burst:
        return YELLOW["rim"] if r < burst * 0.6 else YELLOW["bright"]
    return YELLOW["mid"] if r > TUSK_DISC - 4.5 else YELLOW["dull"]


def blow_rim(ctx):
    """The same breaking up: its rim, and the burst torn into shards."""
    across, up = from_middle(ctx)
    r, angle = math.hypot(across, up), math.atan2(up, across)
    if TUSK_DISC - 1.2 < r <= TUSK_DISC:
        return YELLOW["bright"]
    tooth = teeth(angle, 13, 5)
    if 5 + 4 * teeth(angle + 0.15, 9, 6) < r < 6 + 7 * tooth:
        return YELLOW["rim"] if r < 9 else YELLOW["bright"]
    return CLEAR


def blow_bits(ctx):
    """Its last bits: dashes of its rim."""
    across, up = from_middle(ctx)
    r, angle = math.hypot(across, up), math.atan2(up, across)
    k = int((angle + math.pi) / (2 * math.pi) * 22)
    if TUSK_DISC - 1.2 < r <= TUSK_DISC and noise(k, 0, 0, 43) > 0.55:
        return YELLOW["bright"]
    if 10 < r < 12.5 and noise(k, 1, 0, 43) > 0.7:
        return YELLOW["mid"]
    return CLEAR


def tusk_blow():
    model = kit.Model("tusk_blow")
    root = model.bone("root", (0, 0, 0))
    # leaning like the blow of its tusks, going up
    disc = model.bone("disc", (0, 0, 0), parent=root, rotation=(-14, 12, 0))
    for k, (name, paint) in enumerate((("full", blow_disc), ("rim", blow_rim), ("bits", blow_bits))):
        picture = model.bone(f"disc_{name}", (0, 0, 0), parent=disc)
        glowing([model.cube(picture, (-TUSK_DISC, -TUSK_DISC, 0), (TUSK_DISC, TUSK_DISC, 0), paint,
                            name=f"disc_{name}")])
    for k in range(TUSK_SHARDS):
        shard = model.bone(f"shard_{k}", (0, 0, 0), parent=root, rotation=aim(shard_direction(k)))
        bar(model, shard, -8 - k % 3, -3, YELLOW["rim"] if k % 2 else YELLOW["bright"], f"shard_{k}", thin=0.1)
    for k, (x, y) in enumerate(STARS):
        star_bone = model.bone(f"star_{k}", (x, y, 0), parent=root)
        # the streak behind it is its third ray
        twinkle(model, star_bone, (x, y, 0), 7 - 2 * (k % 2), STAR["core"], STAR["ray"], f"star_{k}", axes="xy")
        streak = model.bone(f"streak_{k}", (x, y, 0), parent=star_bone)
        glowing([model.cube(streak, (x - 0.5, y - 0.5, -3), (x + 0.5, y + 0.5, 11), fam.solid(STAR["streak"]),
                            inflate=-0.3,
                            name=f"streak_{k}")])
    for k, (x, y) in enumerate(MOTES):
        mote = model.bone(f"mote_{k}", (x, y, 0), parent=root, rotation=(45, 0, 45))
        glowing([model.cube(mote, (x - 1, y - 1, -1), (x + 1, y + 1, 1),
                            fam.solid(STAR["orange" if k % 3 == 1 else "small"]),
                            inflate=-0.35, name=f"mote_{k}")])
    return model


def shard_direction(k):
    """Out of the hit and forward, all around the push."""
    a = 2 * math.pi * (k + 0.4 * noise(k, 0, 0, 47)) / TUSK_SHARDS
    v = np.array([math.cos(a), math.sin(a), -0.55 - 0.3 * (k % 2)])
    return tuple(v / np.linalg.norm(v))


def tusk_animation():
    """Like the AnimAttaque0 of the boar (f10-18): the disc bursts out of the hit (f10-12), breaks up (f14) and
    scatters; and like 20802: the stars leave together with their streaks (f2-10), slow down, scatter and twinkle out
    (f12-27), here in half the time."""
    bones = {
        "disc_full": {"scale": between((0, 0.3, None), (0.07, 0.85, O), (0.14, 1.0, None))},
        "disc_rim": {"scale": between((0.142, 1.0, None), (0.23, 1.08, None)),
                     "position": [(0, NOTHING, None), (0.14, NOTHING, None), (0.34, [0, 0, -5], None)]},
        "disc_bits": {"scale": between((0.232, 1.08, None), (0.32, 1.16, None)),
                      "position": [(0, NOTHING, None), (0.14, NOTHING, None), (0.34, [0, 0, -5], None)]},
    }
    for k in range(TUSK_SHARDS):
        dx, dy, dz = shard_direction(k)
        far = 12 + 3 * (k % 3)
        bones[f"shard_{k}"] = {
            "scale": scale((0.02, [1, 1, 0.4], None), (0.1, [1.2, 1.2, 1.2], O), (0.3 + 0.02 * (k % 4), 0, I)),
            "position": [(0, NOTHING, None), (0.32, shift(far * dx, far * dy, far * dz), O)]}
    for k, (x, y) in enumerate(STARS + MOTES):
        big = k < len(STARS)
        start = 0.05 + 0.008 * (k % 5)
        rest = -(TUSK_REACH - 3) + 18 * ((k * 5) % 7) / 6
        spread = 0.7
        position = [(0, shift(-0.6 * x, -0.6 * y, 0), None), (start, shift(-0.6 * x, -0.6 * y, 0), None),
                    (0.3, shift(0, 0, rest * 0.82), "easeOutQuad"),
                    (0.66, shift(spread * x, spread * y + (0 if big else -2), rest), O)]
        end = 0.56 + 0.12 * noise(k, 1, 0, 53)
        bones[f"star_{k}" if big else f"mote_{k - len(STARS)}"] = {
            "position": position,
            "scale": scale((start, 0.4, None), (start + 0.08, 1.0, O), (0.34, 0.8, S), (0.42 + 0.02 * (k % 3), 1.15, S),
                           (end, 0, I))}
        if big:
            bones[f"streak_{k}"] = {"scale": [(0, [1, 1, 0.1], None), (start, [1, 1, 0.1], None),
                                              (0.18, [1, 1, 1.2], O),
                                             (0.4, [1, 1, 0.3], I)]}
    return {"length": TUSK_LENGTH, "loop": "hold", "bones": bones}


# --- the rage of the boar ---------------------------------------------------------------------------------------------

RAGE_LENGTH = 0.8
# the ring goes 1.4 blocks around its feet
RAGE_RADIUS = 22
BLADES = 10
SLIVERS = 8
GOLD = [(206, 130, 24, 200), (248, 178, 34, 230), (252, 208, 64, 240), (255, 240, 160, 245), (226, 166, 54, 200)]
ENERGY = {"heart": (255, 255, 226, 250), "body": (254, 246, 150, 245), "edge": (250, 202, 92, 235)}


def rage_ring():
    model = kit.Model("rage_ring")
    root = model.bone("root", (0, 0, 0))
    ring = model.bone("ring", (0, 0, 0), parent=root)
    r = RAGE_RADIUS
    glowing([model.cube(ring, (-r, 0.3, -r), (r, 0.3, r), band(r, GOLD), name="ring")])
    colors = (ENERGY["edge"], ENERGY["body"], ENERGY["heart"])
    for k, (name, paint) in enumerate((("thick", jagged(11, r - 1, 7, 15, 1, colors)),
                                       ("thin", jagged(15.5, r - 1, 5, 17, 2, (ENERGY["body"],) * 3)),
                                       ("bits", jagged(17, r - 1, 4, 19, 3, (ENERGY["body"],) * 3, gaps=0.5)))):
        surge = model.bone(f"surge_{name}", (0, 0, 0), parent=root)
        y = 0.6 + 0.2 * k
        glowing([model.cube(surge, (-r, y, -r), (r, y, r), paint, name=f"surge_{name}")])
    # the sheaf: blades leaning out, a tall one in their middle
    for k in range(BLADES):
        azimuth, radius, size = blade_layout(k)
        dx, _, dz = toward(azimuth, 0)
        x, z = round(radius * dx, 1), round(radius * dz, 1)
        blade = model.bone(f"blade_{k}", (x, 0, z), parent=root, rotation=(-13 - 4 * (k % 3), azimuth, 0))
        shard(model, blade, (x, 0, z), size, tuple(ENERGY.values()), f"blade_{k}")
    tall = model.bone("tall", (0, 0, 0), parent=root, rotation=(0, 20, 0))
    shard(model, tall, (0, 0, 0), 5, (ENERGY["heart"], ENERGY["heart"], ENERGY["body"]), "tall")
    glow = model.bone("glow", (0, 0, 0), parent=root)
    shard(model, glow, (0, 0, 0), 10, (ENERGY["heart"], ENERGY["heart"], ENERGY["body"]), "glow")
    for k in range(SLIVERS):
        x, z = sliver_foot(k)
        sliver = model.bone(f"sliver_{k}", (x, 4, z), parent=root, rotation=(0, 35 * k, 0))
        glowing([model.cube(sliver, (x - 0.5, 2, z - 0.5), (x + 0.5, 6, z + 0.5),
                            fam.solid(ENERGY["body" if k % 2 else "heart"]), name=f"sliver_{k}")])
    for k, at in enumerate(RAGE_STARS):
        star_bone = model.bone(f"star_{k}", at, parent=root)
        twinkle(model, star_bone, at, 7, (255, 255, 255, 250), (232, 250, 214, 240), f"star_{k}")
    return model


# the white stars left around the boar: where, when
RAGE_STARS = [(-9, 13, -7), (9, 17, 3), (3, 8, -13)]


def blade_layout(k):
    """(azimuth, distance from the middle, size) of each blade, at rest."""
    return 360 * k / BLADES + 8 * (k % 2), 8 + 4 * (k % 2), 4 + k % 2


def blade_height(k):
    """How many times its size a blade stretches up."""
    return 2.4 + 0.5 * ((k * 3) % 4)


def sliver_foot(k):
    dx, _, dz = toward(360 * (k + 0.5) / SLIVERS, 0)
    r = 7 + 5 * (k % 2)
    return round(r * dx, 1), round(r * dz, 1)


def rage_animation():
    """Like the AnimAttaque1 of the boar: a crown of light bursts under it, one tall point of it straight up (f8-9); a
    jagged wave runs out on the ground (f10-12) and breaks up (f14-16), stars twinkling on it, the golden ring widening
    with it (f8-18), then closing back on it (f18-22)."""
    bones = {
        "ring": {"scale": scale((0, [0.3, 1, 0.3], None), (0.32, [1, 1, 1], "easeOutCubic"), (0.52, [1, 1, 1], None),
                                (0.78, [0, 1, 0], I))},
        "surge_thick": {"scale": between((0.03, [0.3, 1, 0.3], None), (0.14, [0.85, 1, 0.85], O))},
        "surge_thin": {"scale": between((0.142, [0.85, 1, 0.85], None), (0.26, [1.0, 1, 1.0], O))},
        "surge_bits": {"scale": between((0.262, [1.0, 1, 1.0], None), (0.42, [1.05, 1, 1.05], None))},
        "tall": {"scale": scale((0, [1, 0.5, 1], None), (0.07, [1, 5.4, 1], O), (0.14, [0.6, 5.8, 0.6], None),
                                (0.22, [0, 5, 0], I))},
        "glow": {"scale": scale((0, 0.4, None), (0.06, [1.3, 1.1, 1.3], O), (0.15, [1.6, 0, 1.6], I))},
    }
    for k in range(BLADES):
        dx, _, dz = toward(blade_layout(k)[0], 0)
        start = 0.02 + 0.02 * ((k * 3) % 4)
        tall = blade_height(k)
        bones[f"blade_{k}"] = {
            "scale": scale((start, [0.8, 0.3, 0.8], None), (start + 0.1, [1, tall, 1], O),
                           (start + 0.2, [0.8, 1.05 * tall, 0.8], None),
                           (start + 0.4, [0, 0.4 * tall, 0], I)),
            "position": [(0, NOTHING, None), (start + 0.1, NOTHING, None), (start + 0.4, shift(dx, 16, dz), None)]}
    for k in range(SLIVERS):
        x, z = sliver_foot(k)
        start = 0.12 + 0.04 * (k % 4)
        bones[f"sliver_{k}"] = {
            "scale": scale((start, [1, 0.3, 1], None), (start + 0.08, [1.2, 1.3, 1.2], O), (start + 0.4, 0, I)),
            "position": [(0, NOTHING, None), (start, NOTHING, None),
                         (start + 0.4, shift(0.3 * x, 22 + 4 * (k % 3), 0.3 * z), O)]}
    for k in range(len(RAGE_STARS)):
        start = 0.22 + 0.09 * k
        bones[f"star_{k}"] = {"scale": scale((start, 0.2, None), (start + 0.08, 1.2, O), (start + 0.16, 0.7, S),
                                             (start + 0.28, 0, I)),
                              "rotation": [(0, NOTHING, None), (start, NOTHING, None),
                                           (start + 0.28, [0, 0, 60], None)]}
    return {"length": RAGE_LENGTH, "loop": "hold", "bones": bones}


# --- the fist of the miliboowolf --------------------------------------------------------------------------------------

POUND_LENGTH = 0.8
# the zone of the spell: 2 blocks around its fist
POUND_RADIUS = 32
POUND_PUFFS = 6
CLODS = 9
# the earth it throws up (f11-18), ochre, a little duller; its clods; its cracks
DUST = {"high": rgb("#b68a48"), "light": rgb("#a97d3d"), "mid": rgb("#9c7034"), "shade": rgb("#8a612b"),
        "dark": rgb("#6e4c21")}
CLOD = {"high": rgb("#7a4826"), "light": rgb("#683a1c"), "mid": rgb("#522a12"), "shade": rgb("#43200c"),
        "dark": rgb("#331708")}
FISSURE = {"deep": rgb("#241207"), "crack": rgb("#3c1e0a"), "edge": rgb("#5c3614")}
POUND_LIGHT = [(250, 240, 150, 235), (253, 250, 176, 245), (255, 255, 226, 250)]
# the column: (x, y, z, size, height) of each lump
COLUMN = [(0, 1, 0, 14, 8), (-3, 6, 2, 10, 8), (3, 8, -2, 10, 8), (0, 14, 0, 9, 8), (1, 20, 0, 6, 8)]


def draw_fissures():
    """The cracked ground, 64 pixels wide: cracks zigzagging out of the middle to the edge of the zone, some forking,
    a broken ring of cracks across them. Returns it as an array of 0 (nothing), 1 (edge), 2 (crack), 3 (deep)."""
    size = 2 * POUND_RADIUS
    image = Image.new("L", (size, size), 0)
    draw = ImageDraw.Draw(image)
    middle = (size - 1) / 2

    def at(angle, radius):
        return middle + radius * math.cos(angle), middle + radius * math.sin(angle)

    lines, crossings = [], []
    count = 9
    for k in range(count):
        a = 2 * math.pi * k / count + 0.35 * noise(k, 0, 0, 61)
        far = POUND_RADIUS - 0.5 - (0 if k % 3 == 0 else 7 * noise(k, 1, 0, 61))
        points, r, side = [at(a, 1)], 5, 1
        while r < far:
            wander = side * (1.2 + 1.3 * noise(k, int(r), 1, 61)) / r * 1.6
            points.append(at(a + wander, r))
            if 17 < r < 22 and len(crossings) <= k:
                crossings.append((a + wander, r))
            r += 4.5 + 2 * noise(k, int(r), 2, 61)
            side = -side
        points.append(at(a, far))
        if len(crossings) <= k:
            crossings.append((a, 19))
        lines.append(points)
        # a fork halfway out
        fork = a + 0.32 * (1 if k % 2 else -1)
        lines.append([points[len(points) // 2], at(fork, 19 + 2 * (k % 2)),
                      at(fork + 0.1, 25 + 3 * noise(k, 3, 0, 61))])
    for k, (a, r) in enumerate(crossings):
        b, r2 = crossings[(k + 1) % count]
        if k % 4 != 3:
            b = b if b > a else b + 2 * math.pi
            lines.append([at(a, r), at((a + b) / 2, (r + r2) / 2 + 2), at(b, r2)])
    for points in lines:
        shadow = [(x + 1, y + 1) for x, y in points]
        draw.line(shadow, fill=1, width=1)
    for points in lines:
        draw.line(points, fill=2, width=1)
    cells = np.asarray(image).copy()
    ys, xs = np.mgrid[0:size, 0:size]
    r = np.hypot(xs - middle, ys - middle)
    # wider near the fist
    grown = cells.copy()
    for dy, dx in ((0, 1), (1, 0)):
        moved = np.roll(cells, (dy, dx), (0, 1))
        grown = np.where((moved == 2) & (r < 15), 2, grown)
    cells = np.where((r < 15), grown, cells)
    cells = np.where((cells == 2) & (r < 9), 3, cells)
    cells[r < 3.5] = 3
    cells[r > POUND_RADIUS] = 0
    return cells


FISSURES = draw_fissures()


def fissures(ctx):
    column, row = int(math.floor(ctx.model[0])) + POUND_RADIUS, int(math.floor(ctx.model[2])) + POUND_RADIUS
    return (CLEAR, FISSURE["edge"], FISSURE["crack"], FISSURE["deep"])[FISSURES[row, column]]


def ground_halves(model, bone, y, paint, name):
    """A plane as wide as the zone, in two halves (64 pixels wide, it would not fit in a texture 256 wide):
    paint(offset) of each, the middle of the half from the middle of the zone."""
    r = POUND_RADIUS
    return [model.cube(bone, (-r, y, -r), (r, y, 0), paint((0, r / 2)), name=f"{name}_north"),
            model.cube(bone, (-r, y, 0), (r, y, r), paint((0, -r / 2)), name=f"{name}_south")]


def pound_flash(ctx):
    """The light of the blow: a star of points, one tall, over the ground."""
    across, up = plane_coords(ctx)
    angle = math.atan2(up - 8, across)
    r = math.hypot(across, up - 8)
    edge = 8 + 6 * teeth(angle, 11, 8)
    tall = up > 8 and abs(across) < 4.5 * (1 - (up - 8) / 30) ** 2 + 0.3
    if r > edge and not tall:
        return CLEAR
    return (255, 255, 236, 250) if r < edge - 2.5 or abs(across) < 1 else (254, 232, 160, 240)


def pound_quake():
    model = kit.Model("pound_quake")
    root = model.bone("root", (0, 0, 0))
    crack = model.bone("cracks", (0, 0, 0), parent=root)
    ground_halves(model, crack, 0.3, lambda offset: fissures, "cracks")
    r = POUND_RADIUS
    for k, (name, inner, spiked, count, gaps) in enumerate((("thick", 20, 9, 17, 0), ("bits", 27, 4.5, 21, 0.4))):
        wave = model.bone(f"wave_{name}", (0, 0, 0), parent=root)
        glowing(ground_halves(model, wave, 0.6 + 0.3 * k,
                              lambda offset: jagged(inner, r, spiked, count, 11 + k, POUND_LIGHT, gaps, offset),
                              f"wave_{name}"))
    flash = model.bone("flash", (0, 0, 0), parent=root)
    glow_planes(model, flash, (0, 0, 0), 28, 38, pound_flash, "flash", rotation=(0, 45, 0))
    for k, (x, y, z, size, height) in enumerate(COLUMN):
        puff = model.bone(f"column_{k}", (x, y, z), parent=root)
        lump(model, puff, (x, y, z), size, height, 33 * k, soft(DUST, y - 2, height + 3), f"column_{k}")
    for k in range(POUND_PUFFS):
        x, z = pound_puff(k)
        size = 7 + k % 2
        puff = model.bone(f"puff_{k}", (x, 1, z), parent=root)
        lump(model, puff, (x, 1, z), size, 5 + k % 3, 50 * k, soft(DUST, 0, 7), f"puff_{k}")
    for k in range(CLODS):
        (x, y, z), size = clod_layout(k)
        clod = model.bone(f"clod_{k}", (x, y, z), parent=root, rotation=(20 * (k % 3), 37 * k, 0))
        w = size + k % 2
        model.cube(clod, (x - w / 2, y - size / 2, z - size / 2), (x + w / 2, y + size / 2, z + size / 2),
                   speckled(CLOD, 70 + k),
                   name=f"clod_{k}")
    return model


def pound_puff(k):
    dx, _, dz = toward(360 * k / POUND_PUFFS + 20, 0)
    return round(9 * dx, 1), round(9 * dz, 1)


def clod_layout(k):
    """Where each clod is at first, out of the face of the column, and its size."""
    dx, _, dz = toward(360 * k / CLODS + 5, 0)
    return (round(8 * dx, 1), 5 + 3 * (k % 3), round(8 * dz, 1)), 2 + (k * 2) % 3


def pound_animation():
    """Like the AnimAttaque0 of the miliboowolf: a star of light where its fist lands (f10), the earth bursting up in a
    column, its clods with it (f11-14), a jagged wave of light running to the edge of the zone and breaking up there
    (f11-18); the column scatters in puffs thinning away (f16-23) over the cracked ground."""
    bones = {
        "flash": {"scale": between((0, [0.6, 0.5, 0.6], None), (0.05, [1.1, 1.1, 1.1], O),
                                   (0.11, [0.6, 0.9, 0.6], None))},
        "cracks": {"scale": scale((0, [0.25, 1, 0.25], None), (0.12, [1, 1, 1], O), (0.64, [1, 1, 1], None),
                                  (0.79, [0, 1, 0], I))},
        "wave_thick": {"scale": between((0.02, [0.35, 1, 0.35], None), (0.2, [1, 1, 1], O))},
        "wave_bits": {"scale": between((0.202, [1, 1, 1], None), (0.42, [1, 1, 1], None))},
    }
    for k, (x, y, z, size, height) in enumerate(COLUMN):
        start = 0.04 + 0.025 * k
        end = 0.56 + 0.03 * ((k * 2) % 5)
        bones[f"column_{k}"] = {
            "scale": scale((start, [0.5, 0.2, 0.5], None), (start + 0.1, [1.05, 1.15, 1.05], O),
                           (0.3, [1.05, 1, 1.05], S),
                           (0.42, [0.85, 0.9, 0.85], None), (end, 0, I)),
            "position": [(0, shift(-x, -y * 0.7, -z), None), (start, shift(-x, -y * 0.7, -z), None),
                         (start + 0.1, NOTHING, O), (end, shift(2 * x, 3 + 1.5 * k, 2 * z), O)]}
    for k in range(POUND_PUFFS):
        x, z = pound_puff(k)
        start = 0.07 + 0.01 * (k % 3)
        end = 0.6 + 0.03 * (k % 4)
        bones[f"puff_{k}"] = {
            "scale": scale((start, 0.3, None), (start + 0.12, 1.1, O), (0.38, 1.0, S), (end, 0, I)),
            "position": [(0, shift(-0.6 * x, 0, -0.6 * z), None), (start, shift(-0.6 * x, 0, -0.6 * z), None),
                         (start + 0.12, NOTHING, O), (end, shift(1.1 * x, 5 + 2 * (k % 3), 1.1 * z), O)]}
    for k in range(CLODS):
        (x, y, z), size = clod_layout(k)
        dx, _, dz = toward(360 * k / CLODS + 5, 0)
        start = 0.05 + 0.01 * (k % 3)
        fast = 22 + 8 * (k % 3)
        position, _, landed = thrown((fast * dx, 54 + 12 * ((k * 2) % 3), fast * dz), 300, start, 0.64,
                                     floor=size / 2 - y)
        bones[f"clod_{k}"] = {
            "position": position,
            "scale": scale((start, 0.4, None), (start + 0.05, 1, O), (landed, 1, None),
                           (min(landed + 0.12, 0.76), 0, I)),
            "rotation": [(0, NOTHING, None), (start, NOTHING, None), (landed, [200 if k % 2 else -240, 90, 40], None)]}
    return {"length": POUND_LENGTH, "loop": "hold", "bones": bones}


# --- the breath of the miliboowolf ------------------------------------------------------------------------------------

HOWL_LENGTH = 1.3
# it goes up this much
HOWL_PITCH = 18
# the colors of AnimAttaque1 (f11-20), dulled, from the top of the breath to its bottom: (light, mid, dark)
RAINBOW = [tuple(rgb(c) for c in colors) for colors in (
    ("#c48e86", "#ac746e", "#87544f"), ("#cdae86", "#b8966c", "#92734c"), ("#b6bf88", "#9aa46c", "#757f4c"),
    ("#94bda8", "#78a58e", "#56806b"), ("#94b0c8", "#7896b2", "#567290"), ("#b494bf", "#9a78a6", "#745680"))]
SMOKE = {"high": rgb("#d8dadc"), "light": rgb("#c2c5c8"), "mid": rgb("#a9adb1"), "shade": rgb("#8f9398"),
         "dark": rgb("#777b81")}
# of each stretch of a ribbon from the muzzle: its length, width, thickness; with its torn end, 2 blocks in all
STRETCHES = ((6, 2, 1), (7, 6, 2), (7, 10, 3), (6, 12, 3))
TORN = 6
WHISPS = 5
CURLS = 7


def ribbon_shape(k):
    """(angle up from the middle of the breath, how wide, how long) of a ribbon: the middle ones wider and longer, so
    that they make a round bunch."""
    off = k - (len(RAINBOW) - 1) / 2
    return -6.6 * off, 1 - 0.08 * off * off, 1 - 0.08 * off * off


def ribbon_paint(colors, seed):
    """A ribbon of breath: its color, lighter streaks flowing along it; its last stretch, flat, torn in points, grey at
    their ends."""
    light, mid, dark = colors

    def paint(ctx):
        along = -ctx.model[2]
        across = ctx.model[0]
        lane = int(math.floor(across))
        if ctx.cube.params.get("torn"):
            width = (ctx.cube.to[0] - ctx.cube.frm[0]) / 2
            end = -ctx.cube.frm[2]
            end -= 3 * noise(lane // 2, seed, 0, 67) + 1.8 * (lane % 2) + 2 * (abs(across) / width) ** 2
            if along > end:
                return CLEAR
            if along > end - 2:
                return SMOKE["light"][:3] + (220,)
            return mix(light, SMOKE["light"], 0.3)[:3] + (228,)
        color = light if ctx.normal[1] > 0.5 else dark if ctx.normal[1] < -0.5 else mid
        if abs(ctx.normal[1]) > 0.5 and noise(lane, seed, int(along // 7), 68) > 0.74:
            color = mix(color, (236, 238, 240, 255), 0.35)
        return color[:3] + (228,)

    return paint


def howl_breath():
    model = kit.Model("howl_breath")
    root = model.bone("root", (0, 0, 0))
    breath = model.bone("breath", (0, 0, 0), parent=root, rotation=(HOWL_PITCH, 0, 0))
    for k, colors in enumerate(RAINBOW):
        pitch, wide, long = ribbon_shape(k)
        ribbon = model.bone(f"ribbon_{k}", (0, 0, 0), parent=breath, rotation=(pitch, 0, 0))
        parent, z = ribbon, 0
        for j, (length, width, thick) in enumerate(STRETCHES):
            length = max(2, round(length * long)) if j == len(STRETCHES) - 1 else length
            width = max(2, 2 * round(width * wide / 2))
            bone = model.bone(f"ribbon_{k}_{j}", (0, 0, -z), parent=parent)
            # each a hair thinner than the next, so that they don't share their sides
            glowing([model.cube(bone, (-width / 2, -thick / 2, -z - length), (width / 2, thick / 2, -z),
                                ribbon_paint(colors, k),
                                inflate=-0.05 * (k * 2 % 3) - 0.01 * j, name=f"ribbon_{k}_{j}")])
            parent, z = bone, z + length
        glowing([model.cube(parent, (-width / 2, 0, -z - TORN), (width / 2, 0, -z), ribbon_paint(colors, k),
                            name=f"ribbon_{k}_end", torn=True)])
    for k in range(WHISPS):
        whisp = model.bone(f"whisp_{k}", (0, 0, 0), parent=breath, rotation=aim(whisp_direction(k)))
        bar(model, whisp, -7 - k % 2, 0, (250, 252, 252, 240), f"whisp_{k}", thin=0.2)
    for k in range(CURLS):
        x, y, z = curl_place(k)
        curl = model.bone(f"curl_{k}", (x, y, z), parent=breath, rotation=(0, 30 * k, 0))
        # a comma: a thick bit, a thin one turning down from it
        s = 2 + k % 2
        model.cube(curl, (x - s / 2, y, z - 0.5), (x + s / 2, y + 1, z + 0.5), lit(SMOKE), inflate=0.15,
                   name=f"curl_{k}")
        model.cube(curl, (x + s / 2, y - 1, z - 0.5), (x + s / 2 + 1, y + 1, z + 0.5), lit(SMOKE),
                   name=f"curl_{k}_hook")
    return model


def whisp_direction(k):
    return toward(-14 + 7 * k, 12 - 9 * ((k * 2) % 3))


def curl_place(k):
    a = 2 * math.pi * k / CURLS
    return round(6 * math.cos(a), 1), round(6 * math.sin(a), 1), -22 - 5 * (k % 2)


def howl_animation():
    """Like the AnimAttaque1 of the miliboowolf: the breath shoots out of its muzzle (f10-12), widening, streaks of
    white light along it; it waves, its colors changing places (f12-17), then leaves the muzzle, curls up (f18-20) and
    thins out into grey smoke (f20-24)."""
    bones = {"breath": {"scale": [(0, [0.3, 0.3, 0.08], None), (0.14, [0.8, 0.8, 0.9], O), (0.24, [1, 1, 1], S)]}}
    beat = 0.5
    steps = 13
    for k in range(len(RAINBOW)):
        leave = 0.75 + 0.015 * ((k * 2) % 5)
        gone = leave + 0.36
        bones[f"ribbon_{k}"] = {
            "scale": [(0, [1, 1, 1], None), (leave, [1, 1, 1], None), (leave + 0.18, [0.75, 0.6, 0.95], S),
                      (gone, [0, 0, 0.6], I)],
            "position": [(0, NOTHING, None), (leave, NOTHING, None), (gone, [0, 2, -10], I)]}
        for j in range(len(STRETCHES)):
            keys = []
            for s in range(steps + 1):
                t = 1.17 * s / steps
                phase = 2 * math.pi * (t / beat - 0.2 * j + 0.1 * k)
                # still while it shoots out, waving more and more, curling up at the end
                sway = min(1, max(0, (t - 0.12) / 0.25)) * (0.5 + 0.5 * j)
                curl = 9 * max(0, (t - leave) / 0.36) ** 1.5 * (j > 0)
                keys.append((round(t, 4), [round(-(7 * sway * math.sin(phase) + curl), 2),
                                           round(4.5 * sway * math.sin(phase + 1.3 + 0.4 * k), 2),
                                           round(5 * sway * math.sin(phase + 0.6), 2)], None))
            bones[f"ribbon_{k}_{j}"] = {"rotation": keys}
    for k in range(WHISPS):
        dx, dy, dz = whisp_direction(k)
        start = 0.08 + 0.11 * k
        bones[f"whisp_{k}"] = {
            "scale": scale((start, [1, 1, 0.2], None), (start + 0.1, [1, 1, 1], O), (start + 0.26, 0, I)),
            "position": [(0, NOTHING, None), (start, shift(2 * dx, 2 * dy, 2 * dz), None),
                         (start + 0.26, shift(27 * dx, 27 * dy, 27 * dz), O)]}
    for k in range(CURLS):
        x, y, z = curl_place(k)
        start = 0.86 + 0.03 * (k % 4)
        bones[f"curl_{k}"] = {
            "scale": scale((start, 0.2, None), (start + 0.12, 1.1, O), (1.28, 0, I)),
            "position": [(0, NOTHING, None), (start, NOTHING, None), (1.28, shift(0.4 * x, 6 + 0.3 * y, -5), O)],
            "rotation": [(0, NOTHING, None), (start, NOTHING, None), (1.28, [0, 50 if k % 2 else -50, 40], None)]}
    return {"length": HOWL_LENGTH, "loop": "hold", "bones": bones}


# --- the ghost of the Flair -------------------------------------------------------------------------------------------

GHOST_LENGTH = 1.5
# 0.6 block high, its hood on its head
GHOST = {"light": rgb("#d6e2e4"), "mid": rgb("#b2bfc4"), "shade": rgb("#8a979f"), "dark": rgb("#626e78"),
         "deep": rgb("#49545e")}
HOOD = {"white": rgb("#fbfbfb"), "light": rgb("#e6e8ea"), "grey": rgb("#b4b8bc"), "dark": rgb("#7e848a")}
GHOST_EYE = {"W": (250, 250, 250, 255), "K": (14, 12, 18, 255), "G": (196, 204, 212, 255), "g": (184, 192, 188, 255),
             ".": CLEAR}
EYE = (".WW.", "WGKW", "WKKW", ".gg.")
PETAL_WHITE = {"white": rgb("#fbfcf8"), "green": rgb("#d4e4c2"), "line": rgb("#d2d8ca")}


def ghost_body(ctx):
    """A grey egg, light on the top, dark at its bottom, like a bead."""
    if ctx.normal[1] > 0.5:
        return GHOST["light"]
    if ctx.normal[1] < -0.5:
        return GHOST["deep"]
    y = ctx.model[1]
    return GHOST["light"] if y > 6 else GHOST["mid"] if y > 5 else GHOST["shade"] if y > 3 else GHOST["dark"]


def hood_paint(ctx):
    """White, falling into the shade at its edge."""
    if ctx.normal[1] > 0.5:
        return HOOD["white"]
    if ctx.normal[1] < -0.5:
        return HOOD["dark"]
    y = ctx.model[1] - ctx.cube.params["hood"]
    return HOOD["white"] if y > 2 else HOOD["light"] if y > 1 else HOOD["grey"]


def ghost_petal(ctx):
    """A pointed petal hanging: pale green at its top, white down to its point, one of its edges in the shade."""
    across, up = plane_coords(ctx)
    height = ctx.cube.to[1] - ctx.cube.frm[1]
    t = 1 - up / height
    half = 2.6 if t < 0.5 else 1.6 if t < 0.75 else 0.6
    if abs(across) > half:
        return CLEAR
    if t < 0.25:
        return PETAL_WHITE["green"]
    return PETAL_WHITE["line"] if across > half - 1 and t < 0.75 else PETAL_WHITE["white"]


def eye_paint(ctx):
    """An eye on two crossed boxes, four pixels wide: a big pupil, a glint in it on the same side of both."""
    if ctx.face != "north":
        return GHOST["shade"]
    return GHOST_EYE[EYE[ctx.j + (4 - ctx.h) // 2][ctx.i + (4 - ctx.w) // 2]]


def scent_ghost():
    model = kit.Model("scent_ghost")
    root = model.bone("root", (0, 0, 0))
    for k, radius in enumerate((9, 12)):
        ring = model.bone(f"ring_{k}", (0, 0, 0), parent=root)
        glowing([model.cube(ring, (-radius, 0.2 + 0.2 * k, -radius), (radius, 0.2 + 0.2 * k, radius),
                            band(radius, [(255, 255, 255, 235 - 45 * k)]), name=f"ring_{k}")])
    ghost = model.bone("ghost", (0, 2, 0), parent=root)
    # its head: an egg, rounded
    head = model.bone("head", (0, 3, 0), parent=ghost)
    model.cube(head, (-3, 2, -3), (3, 7, 3), ghost_body, name="head")
    model.cube(head, (-4, 3, -2), (4, 6, 2), ghost_body, name="head_side")
    model.cube(head, (-2, 3, -4), (2, 6, 4), ghost_body, name="head_front")
    model.cube(head, (-2, 7, -2), (2, 8, 2), ghost_body, name="head_top")
    # its big eyes, round, standing out of its face and almost touching
    for side, name in ((-1, "left"), (1, "right")):
        x = 2.2 * side
        eye = model.bone(f"eye_{name}", (x, 4.5, -4), parent=head, rotation=(0, -9 * side, 0))
        for w, h in ((4, 2), (2, 4)):
            glowing([model.cube(eye, (x - w / 2, 4.5 - h / 2, -5), (x + w / 2, 4.5 + h / 2, -4), eye_paint,
                                name=f"eye_{name}")])
    # the hood floats over it
    hood = model.bone("hood", (0, 8, 0), parent=ghost)
    y = 5.5
    model.cube(hood, (-2, y + 4, -1), (2, y + 5, 3), hood_paint, name="hood_top", hood=y)
    model.cube(hood, (-3, y + 3, -2), (3, y + 4, 4), hood_paint, name="hood_crown", hood=y)
    for name, frm, to in (("left", (-4.2, y, -1), (-3.2, y + 3, 4)), ("right", (3.2, y, -1), (4.2, y + 3, 4)),
                          ("back", (-3, y, 4.2), (3, y + 3, 5.2))):
        # a little off the head it comes down on, so that they never share a side
        model.cube(hood, frm, to, hood_paint, inflate=0.15, name=f"hood_{name}", hood=y)
    # its skirt of petals
    for k, azimuth in enumerate((0, 68, -68, 138, -138)):
        dx, _, dz = toward(azimuth, 0)
        x, z = round(2.4 * dx, 1), round(2.4 * dz, 1)
        petal = model.bone(f"petal_{k}", (x, 3, z), parent=ghost, rotation=(0, azimuth, 0))
        model.cube(petal, (x - 2.5, -1, z), (x + 2.5, 3, z), ghost_petal, rotation=(42 if k else 30, 0, 0),
                   origin=(x, 3, z),
                   name=f"petal_{k}")
    return model


def ghost_animation():
    """Like 20611: white waves spread over the head (f0-8), the ghost pops up out of them (f1-2), its hood rising off
    its head (f2-26) as it bobs and looks around; at last it stretches up (f27-29) and thins out to nothing."""
    bones = {
        "ring_0": {"scale": between((0, [0.2, 1, 0.2], None), (0.26, [1, 1, 1], O))},
        "ring_1": {"scale": between((0.08, [0.3, 1, 0.3], None), (0.36, [1, 1, 1], O))},
        "ghost": {
            "scale": scale((0.04, 0.1, None), (0.16, [1.15, 1.1, 1.15], O), (0.24, [0.97, 0.95, 0.97], S), (0.32, 1, S),
                           (1.16, 1, None),
                           (1.26, [1.1, 0.82, 1.1], S), (1.38, [0.6, 1.5, 0.6], O), (1.48, [0, 1.9, 0], I)),
            "position": [(0, [0, -3, 0], None), (0.16, [0, 1.5, 0], O), (0.32, [0, 1, 0], S), (0.58, [0, 2.6, 0], S),
                         (0.84, [0, 1, 0], S),
                         (1.1, [0, 2.6, 0], S), (1.26, [0, 1.4, 0], S), (1.48, [0, 8, 0], I)],
            "rotation": [(0, NOTHING, None), (0.32, NOTHING, None), (0.58, [0, 9, 4], S), (0.84, [0, 0, 0], S),
                         (1.1, [0, -9, -4], S),
                         (1.26, NOTHING, S)]},
        "hood": {"position": [(0, [0, -1.3, 0], None), (0.16, [0, -1.3, 0], None), (0.45, [0, 0, 0], S),
                              (0.7, [0, -0.6, 0], S),
                              (1.0, [0, 0.6, 0], S), (1.26, [0, -1, 0], S)]},
    }
    for k in range(5):
        side = 1 if k % 2 else -1
        bones[f"petal_{k}"] = {"rotation": [(0, NOTHING, None), (0.32, [0, 0, 0], None), (0.58, [8, 0, 3 * side], S),
                                            (0.84, [-6, 0, 0], S), (1.1, [8, 0, -3 * side], S), (1.26, [-12, 0, 0], S),
                                            (1.42, [22, 0, 0], S)]}
    return {"length": GHOST_LENGTH, "loop": "hold", "bones": bones}


# --- the wind of the squirrol -----------------------------------------------------------------------------------------

GUST_LENGTH = 0.7
# 2.4 blocks wide, carried 4 blocks ahead
GUST_RADIUS = 19
GUST_REACH = 64
GUST_PANELS = 5
PANEL = 8
LEAVES = 6
# the brush stroke of AnimAttaque1, from its tail end to its head
WIND = [(122, 140, 80, 205), (150, 166, 88, 220), (186, 196, 102, 232), (218, 222, 116, 242), (246, 246, 146, 248)]
ECHO = [(104, 124, 78, 190), (116, 136, 80, 200), (132, 152, 86, 205), (148, 166, 92, 210), (160, 176, 100, 215)]
LEAF = {"light": rgb("#c6d670"), "mid": rgb("#a8bc5a"), "dark": rgb("#809844")}


def stroke(thick, begin, end, colors):
    """The crescent, a stroke of the brush of its tail drawn around (0, 20) from its left to its right through the
    bottom: thin and faint where it begins, thickest near its end, split in points. begin, end: the part of the stroke
    still there, from 0 to 1."""

    def paint(ctx):
        c = ctx.cube
        x = c.params["across"] + (ctx.local[0] - (c.frm[0] + c.to[0]) / 2) * PANEL / (c.to[0] - c.frm[0])
        y = ctx.local[1] - 20.5
        r = math.hypot(x, y)
        angle = math.degrees(math.atan2(x, -y))
        p = (angle + 105) / 215
        if not begin <= p <= end:
            return CLEAR
        # thickest towards its head, both ends pointed
        width = thick * min(1, (p - begin) / 0.5 + 0.12) ** 0.9 * min(1, (end - p) / 0.22 + 0.12) ** 0.7
        depth = GUST_RADIUS - r
        if depth < 0 or depth > max(width, 1):
            return CLEAR
        # the hairs of the brush: a lane of it stops short now and then at its head, and leaves gaps where it is faint
        lane = int(depth)
        if lane in (2, 5) and p > end - 0.2 - 0.05 * noise(lane, 0, 0, 71):
            return CLEAR
        if lane % 3 == 1 and p < 0.5 and noise(lane, int(p * 10), 0, 71) > p * 1.8:
            return CLEAR
        bright = min(1, max(0, p * 1.15 - (0.16 if lane % 3 == 2 else 0) + (0.1 if lane == 0 else 0)))
        spot = round(bright * 10) / 10 * (len(colors) - 1)
        k = min(int(spot), len(colors) - 2)
        return mix(colors[k], colors[k + 1], spot - k)

    return paint


def bent(model, bone, paint, name, curve=9.0):
    """The stroke on panels standing side by side along an arc, its middle ahead, its ends trailing."""
    edges = [PANEL * (k - GUST_PANELS / 2) for k in range(GUST_PANELS + 1)]

    def behind(x):
        return curve * (x / GUST_RADIUS) ** 2

    for k in range(GUST_PANELS):
        x0, x1 = edges[k], edges[k + 1]
        z0, z1 = behind(x0), behind(x1)
        x, z = (x0 + x1) / 2, (z0 + z1) / 2
        length = round(math.hypot(x1 - x0, z1 - z0) + 0.2)
        yaw = -math.degrees(math.atan2(z1 - z0, x1 - x0))
        glowing([model.cube(bone, (x - length / 2, 0, z), (x + length / 2, 24, z), paint, rotation=(0, yaw, 0),
                            origin=(x, 12, z), name=f"{name}_{k}", across=x)])


def wind_leaf(ctx):
    """A small leaf, pointed at both ends, its vein dark."""
    across, up = from_middle(ctx)
    half = 1.6 * (1 - (abs(across) / 2.8) ** 2)
    if abs(up) > half:
        return CLEAR
    return LEAF["dark"] if abs(up) < 0.4 and across < 1.5 else LEAF["light"] if up > 0 else LEAF["mid"]


def gust_crescent():
    model = kit.Model("gust_crescent")
    root = model.bone("root", (0, 0, 0))
    gust = model.bone("gust", (0, 1, 0), parent=root)
    # standing, leaning back a little, and turned in its plane like the stroke of its tail
    lean = model.bone("lean", (0, 12, 0), parent=gust, rotation=(16, 0, 8))
    for name, paint in (("thick", stroke(8.5, 0, 1, WIND)), ("mid", stroke(5.2, 0.16, 1, WIND)),
                        ("thin", stroke(2.4, 0.4, 0.97, WIND))):
        picture = model.bone(f"stroke_{name}", (0, 12, 0), parent=lean)
        bent(model, picture, paint, f"stroke_{name}")
    echo = model.bone("echo", (0, 12, 0), parent=lean, rotation=(0, 0, -24))
    bent(model, echo, stroke(4.2, 0.1, 0.93, ECHO), "echo", curve=6)
    for k, (x, y) in enumerate(DRAFTS):
        draft = model.bone(f"draft_{k}", (x, y, 8), parent=gust)
        bar_paint = fam.solid(WIND[2] if k % 2 else WIND[3])
        glowing([model.cube(draft, (x - 0.5, y - 0.5, 8), (x + 0.5, y + 0.5, 18 + 2 * (k % 3)), bar_paint,
                            inflate=-0.25,
                            name=f"draft_{k}")])
    for k in range(LEAVES):
        x, y, z = leaf_place(k)
        leaf = model.bone(f"leaf_{k}", (x, y, z), parent=gust, rotation=(50 + 25 * (k % 3), 60 * k, 0))
        model.cube(leaf, (x - 2.5, y, z - 1.5), (x + 2.5, y, z + 1.5), wind_leaf, name=f"leaf_{k}")
    return model


# the lines of air drawn behind it
DRAFTS = ((-14, 11), (-6, 4), (3, 2), (11, 7), (16, 15))


def leaf_place(k):
    return (-13, 5, 12, -6, 16, 1)[k], (8, 4, 12, 17, 19, 10)[k], (10, 4, 7, 3, 13, 14)[k]


def gust_animation():
    """Like the AnimAttaque1 of the squirrol (f8-18): its tail draws the stroke in front of it (f8-13), the wind flies
    off ahead (f14-17), thinner and thinner, and is gone (f18-20); a fainter stroke follows it."""
    bones = {
        "gust": {"position": [(0, [0, 0, -3], None), (0.1, [0, 0, -9], None),
                              (0.56, [0, 0, 5 - GUST_REACH], "easeOutQuad"),
                              (0.68, [0, 0, 3 - GUST_REACH], None)],
                 "scale": [(0, [0.45, 0.5, 0.45], None), (0.14, [0.9, 0.95, 0.9], O), (0.3, [1, 1, 1], S),
                           (0.5, [1, 1, 1], None),
                           (0.68, [1, 0.9, 1], None)]},
        "stroke_thick": {"scale": between((0, 1, None), (0.36, 1, None)),
                         "rotation": [(0, [0, 0, -55], None), (0.14, [0, 0, 0], O)]},
        "stroke_mid": {"scale": between((0.362, 1, None), (0.5, 1, None)),
                       "rotation": [(0, NOTHING, None), (0.36, NOTHING, None), (0.5, [0, 0, 8], None)]},
        "stroke_thin": {"scale": between((0.502, 1, None), (0.6, 1, None), (0.66, [1, 0.85, 1], None)),
                        "rotation": [(0, [0, 0, 8], None), (0.5, [0, 0, 8], None), (0.66, [0, 0, 18], None)]},
        "echo": {"scale": between((0.06, 0.7, None), (0.2, 0.86, O), (0.44, 0.8, None)),
                 "position": [(0, [0, 0, 5], None), (0.2, [0, 0, 8], None), (0.44, [0, 0, 14], None)],
                 "rotation": [(0, [0, 0, -60], None), (0.2, [0, 0, 0], O), (0.44, [0, 0, 14], None)]},
    }
    for k in range(len(DRAFTS)):
        start = 0.12 + 0.05 * ((k * 2) % 5)
        bones[f"draft_{k}"] = {"scale": scale((start, [1, 1, 0.1], None), (start + 0.12, [1, 1, 1.1], O),
                                              (start + 0.28, [0.3, 0.3, 0.1], I), (start + 0.29, 0, None))}
    for k in range(LEAVES):
        start = 0.06 + 0.03 * (k % 3)
        end = 0.6 + 0.02 * (k % 4)
        turn = 1 if k % 2 else -1
        bones[f"leaf_{k}"] = {
            "scale": scale((start, 0.3, None), (start + 0.08, 1.1, O), (end - 0.12, 1, None), (end, 0, I)),
            "position": [(0, NOTHING, None), (0.3, shift(2 * turn, 3, 2), S),
                         (end, shift(-2 * turn, -1 + 2 * (k % 3), 8), S)],
            "rotation": [(0, NOTHING, None), (end, [260 * turn, 300, 90 * turn], None)]}
    return {"length": GUST_LENGTH, "loop": "hold", "bones": bones}


# --- previews and export ----------------------------------------------------------------------------------------------

EASINGS = {S: lambda f: 0.5 - 0.5 * math.cos(math.pi * f), O: lambda f: math.sin(math.pi / 2 * f),
           I: lambda f: 1 - math.cos(math.pi / 2 * f), "easeOutQuad": lambda f: 1 - (1 - f) ** 2,
           "easeOutCubic": lambda f: 1 - (1 - f) ** 3}


def eased(animation):
    """The animation with its easings turned into keyframes, the previews of the kit ignoring them."""
    bones = {}
    for bone, channels in animation["bones"].items():
        bones[bone] = {}
        for channel, keys in channels.items():
            out = keys[:1]
            for (t0, v0, _), (t1, v1, easing) in zip(keys, keys[1:]):
                if easing:
                    for k in range(1, 8):
                        f = EASINGS[easing](k / 8)
                        out.append((t0 + (t1 - t0) * k / 8, [a + (b - a) * f for a, b in zip(v0, v1)], None))
                out.append((t1, v1, None))
            bones[bone][channel] = out
    return {**animation, "bones": bones}


def preview(name, animation, times, pixels, azimuth, elevation, columns=4):
    """The animation at these times, in rows of four, all framed alike, and the texture."""

    def run(model, anims, out):
        out.mkdir(parents=True, exist_ok=True)
        row = strip(model, {animation: eased(anims[animation])}, animation, times, azimuth, elevation, pixels)
        width, height = row.width // len(times), row.height
        sheet = Image.new("RGBA", (width * columns, height * math.ceil(len(times) / columns)), (46, 52, 64, 255))
        for k in range(len(times)):
            sheet.paste(row.crop((k * width, 0, (k + 1) * width, height)), (k % columns * width, k // columns * height))
        sheet.save(out / f"{name}.png")
        texture = model.texture
        texture.resize((texture.width * 4, texture.height * 4), Image.NEAREST).save(out / f"{name}_texture.png")

    return run


PLAY, IDLE = "animation.model.play", "animation.model.idle"
# name: (model, animation, its name, texture width, width and height of its bounds in blocks and their middle up; of the
# preview: times, pixels per unit, azimuth, elevation)
EFFECTS = {
    "prespic_quill": (prespic_quill, quill_idle, IDLE, 64, (2, 1, 0), (0, 0.06, 0.12, 0.18, 0.25, 0.38), 18, 125, 22),
    "mockery_burst": (mockery_burst, mockery_animation, PLAY, 128, (2.5, 2.5, 0),
                      (0.04, 0.1, 0.18, 0.26, 0.34, 0.42, 0.52, 0.6), 12, 145, 18),
    "hide_burst": (hide_burst, hide_animation, PLAY, 128, (4, 3, 1), (0.04, 0.09, 0.14, 0.22, 0.32, 0.42, 0.52, 0.62),
                   8, 145, 18),
    "acorn": (acorn, acorn_idle, IDLE, 64, (1, 1, 0), (0, 0.08, 0.16, 0.24, 0.32, 0.4), 24, 135, 20),
    "acorn_impact": (acorn_impact, acorn_impact_animation, PLAY, 128, (3, 3, 0),
                     (0.03, 0.08, 0.14, 0.22, 0.32, 0.44, 0.58, 0.7), 11, 145, 18),
    "tusk_blow": (tusk_blow, tusk_animation, PLAY, 128, (6, 2.5, 0), (0.03, 0.09, 0.15, 0.22, 0.3, 0.4, 0.5, 0.6), 7,
                  125, 18),
    "rage_ring": (rage_ring, rage_animation, PLAY, 256, (3.5, 3, 1), (0.04, 0.1, 0.18, 0.26, 0.36, 0.48, 0.6, 0.72), 8,
                  145, 28),
    "pound_quake": (pound_quake, pound_animation, PLAY, 256, (5, 3, 1), (0.04, 0.1, 0.18, 0.28, 0.38, 0.5, 0.62, 0.74),
                    6.5, 145, 30),
    "howl_breath": (howl_breath, howl_animation, PLAY, 128, (5.5, 3, 0.5), (0.08, 0.2, 0.4, 0.6, 0.8, 0.94, 1.06, 1.2),
                    10, 120, 18),
    "scent_ghost": (scent_ghost, ghost_animation, PLAY, 128, (2, 1.5, 0.5),
                    (0.08, 0.16, 0.4, 0.7, 1.0, 1.26, 1.36, 1.44), 14, 155, 12),
    "gust_crescent": (gust_crescent, gust_animation, PLAY, 128, (9, 2.5, 0.75),
                      (0.04, 0.1, 0.18, 0.28, 0.4, 0.52, 0.58, 0.64), 6, 130, 22),
}


def main():
    names = [a for a in sys.argv[1:] if a in EFFECTS]
    sys.argv = [a for a in sys.argv if a not in EFFECTS]
    args = fam.arguments()
    for name in names or EFFECTS:
        build, animate, animation, width, (wide, high, middle), *view = EFFECTS[name]
        spell_fx.finish(args, build(), {animation: animate()}, name, width, (wide, high, (0, middle, 0)),
                        (wide, high, middle), preview(name, animation, *view))


if __name__ == "__main__":
    main()
