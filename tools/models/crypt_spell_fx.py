"""
The effects of the spells of the chafers, of the kardorib and of Kardorim, after the frames of Dofus 3 (see
dofus-tools/monstres/incarnam: <mob>/fx_sorts, and <mob>/sprites/poses for the effects drawn in the attack of their
caster), played by a SpellFxEntity; the two projectiles are idle, their middle at the origin, flying along -z:
- spectral_breath: the Souffle Spectral of the chafers in flight (FX 3203): a blob of cyan flame, its tail behind it,
  flashing yellow then green.
- spectral_burst (25 ticks): its impact (FX 3202): a yellow spark, a splash, then a cyan flame turning in a vortex that
  rises as it breaks into pieces. Origin: the ground.
- chafer_arrow: the arrow of the chafer scout (its AnimAttaque2 and 901): thin orange shaft, big pale feathers, steel
  point; the fire of the Fleche de Feu around its point is all in the bone "fire".
- fire_arrow_burst (19 ticks): the Fleche de Feu on its target (FX 946): a white flash, a beam going through, orange
  and gold trails turning as a ball in a red glow. Origin: the middle of the one hit, -z the way of the arrow.
- critical_arrows (30 ticks): the Fleches Critiques of the scout (FX 20904): a heart of pale gold pierced by an arrow
  over its head, a thin circle on the ground, then columns of light. Origin: its feet.
- chafer_slash, sergeant_slash (6 ticks): the big white crescent of their swords (AnimAttaque0 of the novice, cyan, and
  of the sergeant, yellow-green). Origin: the middle of the caster, 1 block high, -z ahead.
- pike_thrust (10 ticks): the thrust of the pikeman (its AnimAttaque1): a white ring around the spear, shards of light
  thrown ahead to 4 blocks. Origin: the hands, -z the way of the thrust.
- euphoria (16 ticks): the Euphorie of the pikeman on an ally (its FX_2): a ring of light over the head, flames of gold
  light on the ground breaking into embers. Origin: the feet of a chafer 1.8 block high.
- euphoria_wave (16 ticks): the spear striking the ground (its AnimAttaque0): grey rings and dust running on the ground,
  a flame of gold rising. Origin: the ground.
- frenzy_blades (8 ticks): the Frenesie of the sergeant (its AnimAttaque1): four ghost swords stabbing ahead and down.
  Origin: the middle of the caster, -z ahead.
- skewering (25 ticks): the Embrochement of the kardorib (FX 20802): an orange and white star, a spray of steel
  splinters, then sparkles falling. Origin: its horns, -z ahead.
- head_cracker (10 ticks): the Casse-crane of Kardorim (his AnimAttaque0): the yellow crescent of his sword, earth
  thrown up. Origin: the ground where the sword lands, -z away from him.
- bone_aura (28 ticks, its burst at 23): Kardorim tensing up (his AnimAttaque1): flames climbing around him, orange then
  white, then shards. Origin: his feet.
- bone_cracking (22 ticks): the Craquement d'Os (FX 7470): a field of teeth of bone, 3 x 3 blocks, coming out of pale
  blue flames. Origin: the ground.
- bone_spike (24 ticks): one tooth of it alone, 1.6 block high. Light: placed many times at once. Origin: the ground.
- kardorib_call (14 ticks): the Appel de Kardorib (his AnimAttaque2): a thin beam going up from his sword, then a whip
  of yellow lightning. Origin: his feet, the tip of his sword 4 blocks high.
- skull_ghost (26 ticks): the death of Kardorim (his AnimMort): yellow flames swallow him, the ghost of his skull rises
  out of them. Origin: his feet.
They are drawn at size 1 (1 block = 16 pixels).

Writes src/client/resources/assets/dofuscraft/geckolib/models/spell/<name>.geo.json, textures/entity/spell/<name>.png
and <name>_glowmask.png, geckolib/animations/spell/<name>.animation.json, and <models folder>/<name>.bbmodel and .png
(not overwritten without --force); in --preview <folder>, 6 frames of Dofus 3 and under them the effect at the same
moments, seen from the same side.

Run with: python tools/models/crypt_spell_fx.py [names] [--models E:/Desktop/dofuscraft_models] [--preview <folder>]
[--no-export] [--force]: only the effects named, all of them without. Needs numpy and Pillow.
"""
import math
import sys
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

import gobball_family as fam
import model_kit as kit
import spell_fx
from forest_spell_fx import IDLE, NOTHING, PLAY, aim, between, eased, scale, teeth, toward
from gobball_family import CLEAR, I, O, S, mix, noise, rgb
from sewers_spell_fx import drawn, played, speck, start_of, toss
from vilinsekt_spell_fx import cycle, glowing, shift

WHITE = (255, 255, 255, 250)


# --- shared: planes and pictures --------------------------------------------------------------------------------------

def angles(m):
    """The rotation of a cube, in degrees, from its matrix."""
    return (math.degrees(math.atan2(m[2, 1], m[2, 2])), math.degrees(-math.asin(max(-1, min(1, m[2, 0])))),
            math.degrees(math.atan2(m[1, 0], m[0, 0])))


def plane(model, bone, at, width, height, draw, name, way="xy", rotation=(0, 0, 0), origin=None, glow=True):
    """A plane with its middle there, painted by draw(a, b), in pixels from its middle: way "xy", standing across z, a
    along x; "zy", standing along z, a ahead (-z); "xz", lying, a along x and b ahead. All are made across z and turned:
    it is how they take the least room in the texture."""
    turn = kit.euler_matrix(*rotation)
    middle, pivot = np.array(at, dtype=float), np.array(origin or at, dtype=float)
    x, y, z = (round(float(c), 3) for c in turn @ (middle - pivot) + pivot)
    facing = kit.euler_matrix(*{"xy": (0, 0, 0), "zy": (0, 90, 0), "xz": (-90, 0, 0)}[way])
    cube = model.cube(bone, (x - width / 2, y - height / 2, z), (x + width / 2, y + height / 2, z),
                      lambda ctx: draw(ctx.local[0] - x, ctx.local[1] - y), rotation=angles(turn @ facing),
                      origin=(x, y, z), name=name)
    if glow:
        glowing([cube])
    return cube


def picture(width, height, layers):
    """What plane() draws, from polygons, the last over the others: [(color, [(a, b)...])...]."""
    read = drawn(width, height, [(color, [(a + width / 2, b + height / 2) for a, b in points])
                                 for color, points in layers])
    return lambda a, b: read(a + width / 2, b + height / 2)


def letters(rows, colors):
    """What plane() draws, from rows of letters, the top one first."""
    width, height = len(rows[0]), len(rows)

    def draw(a, b):
        row, column = int(height / 2 - b), int(a + width / 2)
        inside = 0 <= row < height and 0 <= column < width
        return colors[rows[row][column]] if inside and rows[row][column] != "." else CLEAR

    return draw


def curved(points, steps=8):
    """A smooth line going through these points."""
    points = [np.array(p, dtype=float) for p in points]
    ends = [2 * points[0] - points[1]] + points + [2 * points[-1] - points[-2]]
    out = []
    for p0, p1, p2, p3 in zip(ends, ends[1:], ends[2:], ends[3:]):
        for k in range(steps):
            t = k / steps
            out.append(0.5 * (2 * p1 + (p2 - p0) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t +
                              (3 * p1 - p0 - 3 * p2 + p3) * t ** 3))
    return out + [points[-1]]


def stroke(points, widths, steps=8):
    """The outline of the stroke of a brush along a smooth line: widths, spread along it."""
    line = curved(points, steps)
    spread = np.linspace(0, len(line) - 1, len(widths))
    left, right = [], []
    for k, p in enumerate(line):
        way = line[min(k + 1, len(line) - 1)] - line[max(k - 1, 0)]
        side = np.array((-way[1], way[0])) / max(np.hypot(*way), 1e-6)
        half = np.interp(k, spread, widths) / 2
        left.append(tuple(p + half * side))
        right.append(tuple(p - half * side))
    return left + right[::-1]


def brushed(points, widths, edge, heart, rim=1.2, steps=8):
    """The layers of a stroke, its edge of one color and its heart of another."""
    return [(edge, stroke(points, widths, steps)), (heart, stroke(points, [max(w - rim, 0) for w in widths], steps))]


def around(radius, start, end, count=12, tail=None):
    """The points of an arc around the middle, from an angle to another in degrees: spiralling to the radius `tail`."""
    out = []
    for k in range(count + 1):
        angle = math.radians(start + (end - start) * k / count)
        r = radius + ((tail if tail is not None else radius) - radius) * k / count
        out.append((r * math.cos(angle), r * math.sin(angle)))
    return out


def disc(radius, *steps):
    """A round light in steps: (how far out, from 0 to 1, color), from its middle."""

    def draw(a, b):
        out = math.hypot(a, b) / radius
        return next((color for share, color in steps if out < share), CLEAR)

    return draw


def broken(draw, kept, seed, size=2.5):
    """The same picture in pieces: only this share of its patches left."""

    def left(a, b):
        patch = noise(int(math.floor(a / size)) + 40, int(math.floor(b / size)) + 40, 0, seed)
        return draw(a, b) if patch < kept else CLEAR

    return left


# --- shared: shapes in space ------------------------------------------------------------------------------------------

def turned_to(x_axis, y_axis):
    """The rotation bringing the axes x and y of a cube to these directions (the second made square to the first)."""
    x = np.array(x_axis, dtype=float)
    x /= np.linalg.norm(x)
    y = np.array(y_axis, dtype=float)
    y -= x * (x @ y)
    y /= np.linalg.norm(y)
    return angles(np.column_stack((x, y, np.cross(x, y))))


def band(model, bone, points, height, draw, name, across=(0, 1, 0)):
    """A strip following a line in space, of planes end to end, as wide as `height` towards `across` (or across(k), for
    the plane k): painted by draw(along, b), along from 0 to 1 and b in pixels from its middle."""
    points = [np.array(p, dtype=float) for p in points]
    longs = [float(np.linalg.norm(b - a)) for a, b in zip(points, points[1:])]
    total = sum(longs)
    cubes, gone = [], 0
    for k, (a, b, long) in enumerate(zip(points, points[1:], longs)):
        wide = math.ceil(long + 0.3)
        middle = (a + b) / 2
        x, y, z = (round(float(c), 3) for c in middle)

        def paint(ctx, x=x, y=y, gone=gone, long=long):
            along = gone + long / 2 + ctx.local[0] - x
            return draw(min(max(along / total, 0), 1), ctx.local[1] - y)

        way = across(k) if callable(across) else across
        cubes.append(model.cube(bone, (x - wide / 2, y - height / 2, z), (x + wide / 2, y + height / 2, z), paint,
                                rotation=turned_to(b - a, way), origin=(x, y, z), name=f"{name}_{k}"))
        gone += long
    glowing(cubes)
    return cubes


def winding(radius, start, end, low, high, count, last=None):
    """The points of a spiral around the axis y, from an azimuth (from -z, towards -x) and a height to others."""
    out = []
    for k in range(count + 1):
        t = k / count
        dx, _, dz = toward(start + (end - start) * t, 0)
        r = radius + ((radius if last is None else last) - radius) * t
        out.append((r * dx, low + (high - low) * t, r * dz))
    return out


def swoosh(height, edge, heart, rim=1.2, full=0.35, gaps=0.0, seed=1, cells=14):
    """What band() draws: a strip thickest at this share of its length, pointed at both ends; with gaps, broken."""

    def draw(along, b):
        half = height / 2 * (math.sin(math.pi / 2 * along / full) if along < full else
                             math.cos(math.pi / 2 * (along - full) / (1 - full))) ** 0.75
        if abs(b) > half:
            return CLEAR
        if gaps:
            cell = int(along * cells)
            hole = noise(cell, int(math.floor(b / 2.2)) + 20, 3, seed)
            if hole < gaps:
                return CLEAR
        return heart if abs(b) < half - rim else edge

    return draw


def fence(model, bone, panels, radius, height, draws, name, lean=0, y=0, turn=0, wide=None):
    """Planes standing in a ring, leaning out by so many degrees: draws, the pictures they take in turn, drawing from
    the middle of their bottom (a, up)."""
    width = wide or math.ceil(2 * radius * math.tan(math.pi / panels))
    cubes = []
    for k in range(panels):
        azimuth = 360 * k / panels + turn
        dx, _, dz = toward(azimuth, 0)
        x, z = round(radius * dx, 2), round(radius * dz, 2)
        draw = draws[k % len(draws)]
        cubes.append(plane(model, bone, (x, y + height / 2, z), width, height,
                           lambda a, b, draw=draw: draw(a, b + height / 2), f"{name}_{k}",
                           rotation=(-lean, azimuth, 0), origin=(x, y, z)))
    return cubes


def tongues(width, height, flames, edge, heart, rim=1.4):
    """A row of flames, for fence(): (foot, tip, height, width), the foot and the tip across from the middle."""
    layers = []
    for share, color in ((0, edge), (rim, heart)):
        for foot, tip, high, wide in flames:
            line = [(foot, -1), (foot + 0.35 * (foot - tip), high * 0.35), (foot + 0.4 * (tip - foot), high * 0.7),
                    (tip, high - share)]
            layers.append((color, stroke(line, [max(w * wide - share, 0) for w in (1, 1.05, 0.7, 0.35, 0)])))
    read = drawn(width, height, [(color, [(a + width / 2, b) for a, b in points]) for color, points in layers])
    return lambda a, up: read(a + width / 2, up)


def soft_light(model, bone, at, radius, steps, name, ways=("xy", "zy", "xz"), turn=0):
    """A glow seen from every side: round planes crossing there."""
    size = 2 * radius
    for way in ways:
        plane(model, bone, at, size, size, disc(radius, *steps), f"{name}_{way}", way,
              rotation=(0, turn if way != "xz" else 0, 0))


def alpha(color, value):
    return tuple(color[:3]) + (value,)


# --- the breath of the chafers ----------------------------------------------------------------------------------------

CYAN = {"rim": (0, 240, 255, 250), "heart": (178, 255, 255, 250)}
YELLOW = {"rim": (228, 250, 44, 250), "heart": (255, 255, 92, 250)}
GREEN = {"rim": (0, 246, 132, 250), "heart": (174, 255, 136, 250)}


def flame_blob(model, bone, colors, tail, name):
    """A blob of flame 9 pixels wide, its heart pale in the middle of each of its sides, then its tail, narrower and
    narrower: (width, length, how much higher), and the bit which leaves it: a width of None skips its length."""

    def paint(ctx):
        across = [abs(c) for k, c in enumerate(ctx.local) if abs(ctx.normal[k]) < 0.5]
        return colors["heart"] if sum(across) < 3.8 else colors["rim"]

    boxes = [((9, 5, 5), 0), ((5, 9, 5), 0), ((7, 7, 7), 0), ((5, 5, 9), 0)]
    for k, ((w, h, d), z) in enumerate(boxes):
        glowing([model.cube(bone, (-w / 2, -h / 2, z - d / 2), (w / 2, h / 2, z + d / 2), paint, inflate=-0.02 * k,
                            name=f"{name}_{k}")])
    z, y = 3.5, 0
    for k, (wide, long, up) in enumerate(tail):
        y += up
        if wide is None:
            z += long
            continue
        color = colors["rim"]
        glowing([model.cube(bone, (-wide / 2, y - wide / 2, z), (wide / 2, y + wide / 2, z + long), fam.solid(color),
                            name=f"{name}_tail_{k}")])
        z += long


def spectral_breath():
    """Four pictures of it in turn, cyan, yellow and swollen, green with a long tail, cyan, nearly as fast as in
    Dofus; a bit of flame leaves its tail."""
    model, root, bones = start_of("spectral_breath")
    length = 0.4
    looks = (("cyan", CYAN, ((5, 1, 0.5), (3, 1, 0.5), (None, 1, 0), (2, 2, 0.5)), 0, 0.12, [1, 1, 1]),
             ("yellow", YELLOW, ((6, 2, 0), (4, 2, 0.5), (2, 1, 0.5), (None, 2, 0), (2, 2, 0)), 0.12, 0.2,
              [1.2, 1.25, 1.1]),
             ("green", GREEN, ((5, 1, 1), (4, 2, 0.5), (2, 3, 0.5), (None, 2, 0), (1, 2, -1)), 0.2, 0.28,
              [0.9, 1.05, 0.9]),
             ("pale", CYAN, ((5, 1, 0), (4, 1, -0.5), (3, 2, -0.5)), 0.28, 0.4, [0.95, 0.95, 1]))
    for name, colors, tail, start, end, big in looks:
        bone = model.bone(name, (0, 0, 0), parent=root)
        flame_blob(model, bone, colors, tail, name)
        keys = [] if start == 0 else [(0, NOTHING, None), (start - 0.002, NOTHING, None)]
        keys += [(start, big, None), (end, [big[0] * 0.93, big[1] * 0.93, big[2] * 1.12], None)]
        if end < length:
            keys += [(end + 0.002, NOTHING, None), (length, NOTHING, None)]
        bones[name] = {"scale": keys}
    return model, {"length": length, "loop": "loop", "bones": bones}


# --- the impact of the breath -----------------------------------------------------------------------------------------

SPARK = {"white": (255, 255, 236, 250), "light": (255, 255, 130, 250), "deep": (246, 246, 44, 245)}
# the cyan of the vortex, its edge and its pieces, bluer as they leave
VORTEX = {"light": (40, 255, 255, 250), "mid": (6, 226, 255, 250), "edge": (6, 174, 255, 235),
          "blue": (6, 140, 255, 235)}


def ragged_ring(radius, wide, colors, seed, bite=0.0):
    """A thin ring lying on the ground, its line wavy and uneven like a splash."""

    def draw(a, b):
        r, angle = math.hypot(a, b), math.atan2(b, a)
        line = radius * (0.9 + 0.1 * teeth(angle, 11, seed))
        thick = wide * (0.6 + 0.9 * teeth(angle + 0.3, 7, seed + 1))
        if bite and noise(int((angle + math.pi) * 5.1), seed, 0, 17) < bite:
            return CLEAR
        return CLEAR if abs(r - line) > thick / 2 else colors[0] if abs(r - line) < thick / 2 - 0.6 else colors[1]

    return draw


def spectral_burst():
    """The spark stands up, splashes, opens in cyan petals; the flame turns on itself on the ground, then its end rises
    and goes around, thins out into pieces."""
    model, root, bones = start_of("spectral_burst")
    spark = model.bone("spark", (0, 0, 0), parent=root)
    flame = picture(8, 24, [(SPARK["deep"], [(-0.8, -12), (-2.6, -6), (-2, 1.8), (-0.8, 0), (0, 12), (2, 9), (1.4, 2),
                                             (2.6, -5), (1, -12)]),
                            (SPARK["white"], stroke([(0, -12), (-0.2, -5), (0.4, 1)], (2, 2.4, 0.6)))])
    splash = model.bone("splash", (0, 0, 0), parent=root)
    drops = picture(18, 20, [(SPARK["deep"], [(-4, -10), (-7, -6), (-7.5, -3), (-5.5, -2.5), (-4, 3), (-1.5, 1),
                                              (-0.3, 2), (0.2, 10), (1.6, 9), (1.2, 1), (4, 1.5), (7, -3), (5.5, -8),
                                              (2, -10)]),
                             (SPARK["light"], [(-3, -10), (-5, -5), (-3, 0), (0, -1.5), (3, -1), (5, -5), (3, -9.5)]),
                             (SPARK["white"], [(-1.5, -10), (-3, -6), (0, -3), (2.6, -6), (1.6, -10)])])
    for turn in (0, 90):
        plane(model, spark, (0, 12, 0), 8, 24, flame, f"spark_{turn}", rotation=(0, turn + 30, 0))
        plane(model, splash, (0, 10, 0), 18, 20, drops, f"splash_{turn}", rotation=(0, turn + 30, 0))
    plane(model, splash, (0, 0.5, 0), 24, 24, ragged_ring(11, 1.8, (SPARK["deep"], SPARK["deep"]), 3), "splash_ring",
          "xz")
    bones["spark"] = {"scale": between((0, [0.7, 0.75, 0.7], None), (0.05, [1, 1, 1], O),
                                       (0.08, [1.2, 0.85, 1.2], None))}
    bones["splash"] = {"scale": between((0.082, [0.75, 1, 0.75], None), (0.16, [1.1, 0.92, 1.1], O))}

    petals = model.bone("petals", (0, 0, 0), parent=root)
    colors = VORTEX["mid"], VORTEX["light"]
    draws = [tongues(12, 16, flames, *colors) for flames in
             (((-1, 3, 15, 9),), ((1, -2, 11, 8), (-3, -4, 7, 4)), ((0, 4, 13, 8), (3, 5, 6, 4)))]
    fence(model, petals, 6, 4, 16, draws, "petal", lean=32, wide=12)
    plane(model, petals, (0, 0.4, 0), 36, 36, ragged_ring(17, 3.2, (VORTEX["light"], VORTEX["mid"]), 5), "petal_ring",
          "xz")
    bones["petals"] = {
        "scale": between((0.162, [0.7, 0.8, 0.7], None), (0.22, [1, 1.05, 1], O), (0.27, [1.12, 0.7, 1.12], None)),
        "rotation": [(0, NOTHING, None), (0.16, NOTHING, None), (0.27, [0, 50, 0], None)]}

    # the vortex, lying, drawn with two strokes of a brush
    looks = (("turn_0", 0.27, 0.42, [(around(12, 200, 520, 14, 4), (2, 8, 10, 7, 1.5)),
                                   (around(15.5, 10, 160, 8), (0.5, 4, 0.5))]),
             ("turn_1", 0.42, 0.56, [(around(11, 60, 560, 18, 1), (1, 7, 8, 7, 4)),
                                    (around(15, 180, 330, 8), (0.5, 3.6, 0.5))]))
    for name, start, end, lines in looks:
        bone = model.bone(name, (0, 5, 0), parent=root, rotation=(-16, 20, 15))
        layers = [layer for line, wide in lines for layer in brushed(line, wide, VORTEX["edge"], VORTEX["light"])]
        plane(model, bone, (0, 5, 0), 36, 36, picture(36, 36, layers), name, "xz")
        bones[name] = {"scale": between((start, 0.9, None), (end, 1.05, None)),
                       "rotation": [(0, NOTHING, None), (start, NOTHING, None), (end, [0, 150, 0], None)]}
    # what is thrown around it on the ground
    for k, (start, end, radius, bite) in enumerate(((0.27, 0.42, 16, 0.35), (0.42, 0.62, 18, 0.55),
                                                    (0.62, 0.86, 19, 0.78))):
        bone = model.bone(f"drops_{k}", (0, 0.6, 0), parent=root)
        colors = (VORTEX["light"] if k < 2 else VORTEX["edge"], VORTEX["edge" if k < 2 else "blue"])
        plane(model, bone, (0, 0.6 + 1.5 * k, 0), 40, 40, ragged_ring(radius, 3.4 - 0.6 * k, colors, 9 + k, bite),
              f"drops_{k}", "xz")
        bones[f"drops_{k}"] = {"scale": between((start, 0.92, None), (end, 1.05, None)),
                               "rotation": [(0, NOTHING, None), (start, NOTHING, None), (end, [0, 40, 0], None)]}

    # its end rising around, whole, then in lines, then in pieces
    arcs = (("sweep", 0.27, 0.42, 150, 370, 1, 8, 7, 13, 0.0, None), ("arc_0", 0.42, 0.56, -60, 170, 1, 17, 10, 12, 0.0,
                                                                      None),
            ("arc_1", 0.56, 0.7, -20, 230, 1, 23, 10, 12.5, 0.0, None),
            ("arc_2", 0.7, 0.86, 10, 270, 2, 25, 8, 12, 0.12, 1.3),
            ("arc_3", 0.86, 1.04, 40, 290, 3, 27, 7, 13, 0.42, 1.2), ("arc_4", 1.04, 1.25, 80, 300, 8, 28, 7, 13, 0.72,
                                                                      1.2))
    for k, (name, start, end, a0, a1, low, high, wide, radius, gaps, hollow) in enumerate(arcs):
        bone = model.bone(name, (0, 0, 0), parent=root)
        colors = (VORTEX["edge"], VORTEX["light"]) if k < 3 else (VORTEX["blue"], VORTEX["mid"])
        if hollow:
            colors = (colors[0], CLEAR)
        band(model, bone, winding(radius, a0, a1, low, high, 8, radius + 1), wide,
             swoosh(wide, *colors, rim=hollow or 1.2, full=0.7, gaps=gaps, seed=20 + k, cells=22), name)
        bones[name] = {"scale": between((start, 1, None), (end, [1.05, 1.04, 1.05], None)),
                       "rotation": [(0, NOTHING, None), (start, NOTHING, None), (end, [0, 45, 0], None)]}

    glow = model.bone("glow", (0, 1, 0), parent=root)
    soft_light(model, glow, (0, 5, 0), 14, ((0.25, alpha(SPARK["light"], 120)), (0.6, alpha(SPARK["deep"], 70)),
                                           (1, alpha(SPARK["deep"], 34))), "glow", ("xy", "zy"), 30)
    plane(model, glow, (0, 0.3, 0), 28, 28, disc(14, (0.5, alpha(SPARK["light"], 120)), (1, alpha(SPARK["deep"], 50))),
          "glow_ground", "xz")
    bones["glow"] = {"scale": between((0, 0.6, None), (0.08, 0.8, None), (0.15, 1.1, O), (0.17, 1.1, None))}
    return model, played(1.25, bones)


# --- the arrow of the scout -------------------------------------------------------------------------------------------

ARROW = {"shaft": rgb("#d08a1c"), "shaft_dark": rgb("#9a5f10"), "feather": rgb("#fdf0bd"),
         "feather_dark": rgb("#dcc27a"),
         "steel": rgb("#dcdcde"), "steel_dark": rgb("#a2a2a8"), "ring": rgb("#b4b4cc")}
FIRE = {"white": (255, 252, 214, 250), "yellow": (255, 226, 60, 250), "gold": (255, 190, 46, 245),
        "orange": (255, 132, 24, 240)}
# seen flat, flying to the left: its barbed point, its feathers in jagged barbs
ARROW_POINT = ("....SS.", "..SSSD.", "SSSSSDD", "..SSDD.", "....DD.")
ARROW_FEATHERS = ("..PP.PPP", ".PPPPPP.", "PPPPPPPp", "pppppppp", "PPPPPPPp", ".pPPpPP.", "..pp.pPP")


def chafer_arrow():
    """It stays still; behind its point, a flame licking back in three beats."""
    model, root, bones = start_of("chafer_arrow")
    length = 0.6
    # turned so that the light falls on both of its planes
    arrow = model.bone("arrow", (0, 0, 0), parent=root, rotation=(0, 0, 225))

    def shaft(ctx):
        return ARROW["shaft_dark"] if ctx.normal[1] < -0.5 or abs(ctx.normal[0]) > 0.5 else ARROW["shaft"]

    model.cube(arrow, (-0.5, -0.5, -4), (0.5, 0.5, 9), shaft, inflate=-0.1, name="shaft")
    model.cube(arrow, (-0.5, -0.5, -6), (0.5, 0.5, -4), fam.solid(ARROW["ring"]), inflate=0.25, name="socket")
    point = letters(ARROW_POINT, {"S": ARROW["steel"], "D": ARROW["steel_dark"]})
    feathers = letters(ARROW_FEATHERS, {"P": ARROW["feather"], "p": ARROW["feather_dark"]})
    for way in ("zy", "xz"):
        # the rows of letters are along z
        def along(draw, way=way):
            return (lambda a, b: draw(-a, b)) if way == "zy" else (lambda a, b: draw(-b, a))

        size = (7, 5) if way == "zy" else (5, 7)
        plane(model, arrow, (0, 0, -8.5), *size, along(point), f"point_{way}", way, glow=False)
        size = (8, 7) if way == "zy" else (7, 8)
        plane(model, arrow, (0, 0, 6), *size, along(feathers), f"feathers_{way}", way, glow=False)
    fire = model.bone("fire", (0, 0, -10), parent=root)
    looks = (((((0, 6), (0.4, 1), (-1.4, -6)), (4, 6, 2.6, 0)), (((1, 5), (2.4, 0), (1.6, -3.5)), (2, 3, 0))),
             ((((0, 6), (-0.4, 1), (1.6, -7)), (4, 6.4, 2.4, 0)), (((-1, 5), (-2.4, 1), (-2.6, -3)), (2, 2.6, 0))),
             ((((0, 6), (0.2, 0), (0.2, -4.5)), (4, 6, 3.4, 0)), (((-1, 4), (-2.6, -1), (-1.8, -5)), (2, 3, 0)),
              (((1, 4), (2.6, 0), (2.8, -4)), (2, 2.4, 0))))
    for k, strokes in enumerate(looks):
        bone = model.bone(f"flame_{k}", (0, 0, -10), parent=fire)
        layers = []
        for rim, color in ((0, "orange"), (1.1, "gold"), (2.6, "yellow"), (4.2, "white")):
            for line, wide in strokes:
                layers.append((FIRE[color], stroke([(a, b - 0.2 * rim * (b > 4)) for a, b in line],
                                                   [max(w - rim, 0) for w in wide])))
        draw = picture(8, 14, layers)
        for way, size, read in (("zy", (14, 8), lambda a, b: draw(b, a)), ("xz", (8, 14), draw)):
            plane(model, bone, (0, 0, -3), *size, read, f"flame_{k}_{way}", way)
        start, end = length * k / 3, length * (k + 1) / 3
        keys = [] if k == 0 else [(0, NOTHING, None), (start - 0.002, NOTHING, None)]
        keys += [(start, [1, 1, 0.94], None), (end, [0.95, 0.95, 1.08], None)]
        if k < 2:
            keys += [(end + 0.002, NOTHING, None), (length, NOTHING, None)]
        bones[f"flame_{k}"] = {"scale": keys}
    for k in range(2):
        at = ((1.5, 1.5, -3), (-1.5, -0.5, -2))[k]
        ember = model.bone(f"ember_{k}", at, parent=fire)
        speck(model, ember, at, (1, 1, 1), FIRE["orange" if k else "gold"], f"ember_{k}")
        bones[f"ember_{k}"] = {
            "position": cycle([(0, NOTHING, None), (0.5, shift(at[0], at[1] + 1, 12), None), (0.51, NOTHING, None)],
                              k * length / 2, length),
            "scale": cycle([(0, NOTHING, None), (0.05, [1.2] * 3, None), (0.5, NOTHING, I), (0.58, NOTHING, None)],
                           k * length / 2, length)}
    return model, {"length": length, "loop": "loop", "bones": bones}


# --- the arrow of fire on its target ----------------------------------------------------------------------------------

TRAIL = {"white": (255, 255, 246, 250), "yellow": (255, 232, 70, 250), "gold": (255, 204, 48, 245),
         "orange": (255, 156, 36, 240), "red": (196, 52, 12, 165)}


def fire_arrow_burst():
    """The flash where the arrow enters, its beam leaving on the other side, two threads left along its way; trails turn
    around the middle like the lines of a ball, gold, then orange, break up, and the red glow sinks."""
    model, root, bones = start_of("fire_arrow_burst")
    wires = model.bone("wires", (0, 0, 0), parent=root)
    for k, tilt in enumerate(((78, 20, 0), (20, 70, 64), (-25, 40, 30))):
        plane(model, wires, (0, 0, 0), 30, 30,
              lambda a, b, k=k: TRAIL["red"] if abs(math.hypot(a, b) - 13.6 - 0.8 * math.sin(5 * math.atan2(b, a) + k))
              < 0.55 else CLEAR, f"wire_{k}", rotation=tilt)
    bones["wires"] = {"scale": scale((0.06, 0.7, None), (0.2, 1, O), (0.6, 1.02, None), (0.8, 0.7, I)) +
                      [(0.802, NOTHING, None)],
                      "rotation": [(0, NOTHING, None), (0.8, [0, 80, 0], None)]}
    # the threads: two waves crossing along the way it came, seen from above and from the side
    strings = model.bone("threads", (0, 0, 8), parent=root)
    layers = []
    for side in (1, -1):
        line = [(-15, 1.6 * side), (-9, 3 * side), (-2, -1.4 * side), (5, -2.8 * side), (11, -0.8 * side), (15, 0)]
        layers.append((alpha(TRAIL["orange"] if side > 0 else TRAIL["red"], 225), stroke(line, (1.1, 1.1))))
    draw = picture(30, 8, layers)
    plane(model, strings, (0, 0, 23), 30, 8, draw, "thread_up", "zy")
    plane(model, strings, (0, 0, 23), 8, 30, lambda a, b, draw=draw: draw(b, a), "thread_flat", "xz")
    bones["threads"] = {"scale": between((0, [1, 1, 1], None), (0.5, [0.9, 0.9, 1], None), (0.66, [0.5, 0.5, 0.8], I))}

    # the trails: each look is a few strokes of a brush on four planes looking four ways: (plane, from, to, width, how
    # far out it begins and ends)
    ways = [turned_to(np.cross((0, 1, 0), way), (0, 1, 0)) for way in ((1, 1, 1), (-1, 1, 1), (1, -1, 1), (-1, -1, 1))]
    looks = (("trail_0", 0.02, 0.09, ((0, -30, 190, 5, 8, 10), (1, 150, 340, 4.4, 10, 8), (3, 20, 150, 3, 9, 6))),
             ("trail_1", 0.09, 0.2, ((0, 0, 170, 7, 12, 14), (0, 200, 320, 4.5, 13, 12), (1, 120, 330, 6.4, 14, 11),
                                     (2, 30, 200, 5, 12, 14),
                                     (3, 210, 350, 5.4, 14, 12), (3, 60, 120, 3, 9, 12))),
             ("trail_2", 0.2, 0.34, ((0, 40, 220, 6, 14, 12.5), (0, 250, 350, 3.6, 10, 14), (1, 170, 370, 5.4, 12, 14),
                                     (2, 90, 260, 4.6, 14, 13),
                                     (3, 260, 420, 5, 13, 14), (3, 100, 190, 3, 8, 11))),
             ("trail_3", 0.34, 0.5, ((0, 80, 270, 3.4, 14, 14), (1, 210, 410, 3, 13, 14.5),
                                     (2, 130, 300, 2.8, 14.5, 13), (3, 300, 450, 3, 14, 14))))
    for j, (name, start, end, strokes) in enumerate(looks):
        bone = model.bone(name, (0, 0, 0), parent=root)
        colors = ((TRAIL["gold"], TRAIL["yellow"]) if j < 2 else (TRAIL["orange"], TRAIL["gold"]) if j == 2 else
                  (TRAIL["orange"], TRAIL["orange"]))
        for side, tilt in enumerate(ways):
            layers = [layer for way, a0, a1, wide, r0, r1 in strokes if way == side
                      for layer in brushed(around(r0, a0, a1, 8, r1), (0.3, wide * 0.7, wide, wide * 0.5, 0.3), *colors,
                                           rim=1.5)]
            if not layers:
                continue
            draw = picture(32, 32, layers)
            if j == 3:
                draw = broken(draw, 0.62, 40 + side, 2.2)
            plane(model, bone, (0, 0, 0), 32, 32, draw, f"{name}_{side}", rotation=tilt)
        bones[name] = {"scale": between((start, 0.92, None), (end, 1.05, None)),
                       "rotation": [(0, NOTHING, None), (start, [0, -200 * start, 0], None),
                                    (end, [8, -200 * end, 0], None)]}
    for k in range(9):
        way = toward(40 * k + 13, (28, -24, 5)[k % 3])
        at = tuple(round(12.5 * c, 1) for c in way)
        spark = model.bone(f"spark_{k}", at, parent=root, rotation=(30, 40 * k, 20))
        speck(model, spark, at, (1, 1, 2 if k % 2 else 1), TRAIL["orange" if k % 3 else "gold"], f"spark_{k}")
        start = 0.4 + 0.03 * (k % 4)
        bones[f"spark_{k}"] = {"scale": scale((start, 1.2, None), (start + 0.25, 0.8, None),
                                              (start + 0.36 + 0.02 * (k % 3), 0, I)),
                               "position": [(0, NOTHING, None), (start, NOTHING, None),
                                            (0.9, shift(4 * way[0], 4 * way[1] - 2, 4 * way[2]), O)]}

    # the flash where it enters, and the beam going through
    flash = model.bone("flash", (0, 0, 8), parent=root, rotation=(0, 20, 12))

    def spikes(a, b):
        r, angle = math.hypot(a, b), math.atan2(b, a)
        edge = 10 * (0.25 + 0.75 * teeth(angle, 9, 6))
        return CLEAR if r > edge else TRAIL["white"] if r < edge - 1.3 or r < 2 else TRAIL["yellow"]

    for way in ("xy", "zy", "xz"):
        plane(model, flash, (0, 0, 8), 20, 20, spikes, f"flash_{way}", way)
    bones["flash"] = {"scale": between((0, 0.6, None), (0.04, 1.05, O), (0.1, 0.9, None), (0.16, 0.3, I))}
    beam = model.bone("beam", (0, 0, 8), parent=root)
    for way in ("zy", "xz"):
        draw = picture(44, 7, [(TRAIL["gold"], stroke([(-22, 0), (0, 0), (22, 0)], (1, 4, 6.4, 3, 0))),
                               (TRAIL["yellow"], stroke([(-22, 0), (0, 0), (21, 0)], (1, 2.6, 4, 2, 0))),
                               (TRAIL["white"], stroke([(-22, 0), (0, 0), (18, 0)], (1, 1.4, 1.8, 1, 0)))])
        plane(model, beam, (0, 0, -14), *((44, 7) if way == "zy" else (7, 44)),
              draw if way == "zy" else lambda a, b, draw=draw: draw(b, a), f"beam_{way}", way)
    bones["beam"] = {"scale": between((0.03, [0.6, 0.6, 0.4], None), (0.07, [1, 1, 1], O), (0.12, [0.8, 0.8, 1], None),
                                      (0.2, [0.15, 0.15, 0.7], I)),
                     "position": [(0, NOTHING, None), (0.09, NOTHING, None), (0.2, [0, 0, -12], None)]}
    for name, radius, start, end, colors in (
            ("glow_0", 11, 0, 0.1, ((255, 170, 40, 70), (236, 110, 20, 50), (222, 84, 12, 30))),
            ("glow_1", 17, 0.1, 0.5, ((214, 58, 14, 84), (176, 40, 10, 58), (150, 30, 8, 30))),
            ("glow_2", 17, 0.5, 0.95, ((170, 34, 10, 60), (146, 26, 8, 42), (130, 22, 8, 22)))):
        bone = model.bone(name, (0, 0, 0), parent=root)
        soft_light(model, bone, (0, 0, 0), radius, tuple(zip((0.45, 0.75, 1), colors)), name, ("xy", "zy"), 28)
        bones[name] = {"scale": between((start, 0.8 if name != "glow_2" else 1, None), (start + 0.08, 1, O),
                                        (end - 0.1, 1, None),
                                        (end, 1 if name != "glow_2" else 0.4, I))}
    return model, played(0.95, bones)


# --- the critical arrows ----------------------------------------------------------------------------------------------

HEART = {"line": (255, 240, 122, 250), "fill": (255, 226, 70, 58), "pale": (255, 255, 206, 110),
         "white": (255, 255, 224, 250), "glow": (255, 226, 62, 34)}
CIRCLE = {"white": (238, 238, 246, 235), "gold": (255, 226, 150, 225), "faint": (190, 182, 200, 110)}
# its middle: over the head of an archer 1.8 high
HEART_UP = 38


def heart_shape(t, size):
    """A point of the outline of a heart, size wide."""
    a = 2 * math.pi * t
    k = size / 32
    up = 13 * math.cos(a) - 5 * math.cos(2 * a) - 2 * math.cos(3 * a) - math.cos(4 * a) + 2
    return 16 * math.sin(a) ** 3 * k, up * k


def critical_arrows():
    """The heart appears with its arrow, breathes, whitens and swells, then fades in the light of the columns; the
    circle is drawn on the ground, from a star; the columns go up one after the other and thin out."""
    model, root, bones = start_of("critical_arrows")
    middle = (0, HEART_UP, 0)
    outline = [heart_shape(k / 40, 19) for k in range(40)]
    curls = (around(3.6, 210, -170, 8, 1.2), around(2.4, -20, 300, 8, 0.8))

    def heart(line, fill):
        layers = [(line, outline), (fill, [heart_shape(k / 40, 16.6) for k in range(40)])]
        for points, (x, y) in zip(curls, ((-3.4, 0.6), (3.6, 1.4))):
            layers.append((alpha(line, 150), stroke([(a + x, b + y) for a, b in points], (1, 1))))
        for points in (((-0.2, 5.6), (1, 1), (-0.6, -4.4)), ((1, -2.5), (3, -3.4), (6.6, -0.6))):
            layers.append((alpha(line, 150), stroke(points, (1, 1))))
        return picture(22, 20, layers)

    feather = [(HEART["line"], stroke(points, (1, 1))) for points in (
        [(8, 0), (3, 1.4), (-2, 3.6), (-6, 2.6), (-6.4, 0.2), (-4, 0.4)],
        [(8, 0), (4, -1.6), (0, -3.6), (-3.2, -2.4), (-2, -0.8)], [(5, 0.8), (3.4, 4), (1.4, 4)])]
    point = [(HEART["line"], [(6, 0), (-4, 4), (-2, 0), (-4, -4)]), (HEART["white"],
                                                                     [(4, 0), (-2, 2), (-1, 0), (-2, -2)])]
    for name, start, end, line, fill, big in (("heart", 0.04, 0.5, "line", "fill", 1),
                                              ("heart_pale", 0.5, 0.64, "white", "pale", 1.18),
                                              ("heart_end", 0.64, 0.86, "line", "fill", 1.05)):
        bone = model.bone(name, middle, parent=root, rotation=(0, 170, 0))
        plane(model, bone, middle, 22, 20, heart(HEART[line], HEART[fill]), name)
        # its thickness: the same one behind it and before it, smaller, only its glass
        for z in (-1.6, 1.6):
            glass = picture(22, 20, [(HEART[fill], [heart_shape(k / 40, 16) for k in range(40)])])
            plane(model, bone, (0, HEART_UP, z), 22, 20, glass, f"{name}_glass")
        arrow = model.bone(f"{name}_arrow", middle, parent=bone, rotation=(0, 0, -33))
        color = HEART[line]
        for x0, x1 in ((-17, -9), (8, 17)):
            glowing([model.cube(arrow, (x0, HEART_UP - 0.5, -0.5), (x1, HEART_UP + 0.5, 0.5), fam.solid(color),
                                inflate=-0.1,
                                name="shaft")])
        for turn in (0, 90):
            plane(model, arrow, (19, HEART_UP, 0), 12, 10, picture(12, 10, point), "point", rotation=(turn, 0, 0))
        plane(model, arrow, (-21, HEART_UP, 0), 16, 10, picture(16, 10, feather), "feather", rotation=(0, 0, 0))
        keys = {"heart": [(start, 0.8, None), (0.14, 1.04, O), (0.26, 0.97, S), (0.4, 1.03, S), (end, 1, None)],
                "heart_pale": [(start, 1.02, None), (start + 0.06, big, O), (end, 1.12, None)],
                "heart_end": [(start, 1.08, None), (start + 0.1, 1, None), (end, [0, 1.1, 1], I)]}[name]
        bones[name] = {"scale": between(*keys),
                       "rotation": [(0, [0, 25, 0], None), (1.0, [0, -45, 0], None)]}

    def web(colors, star=0.0):
        """The circle on the ground: two thin lines, between them a star with eight points, its sides bent inwards."""

        def draw(a, b):
            r, angle = math.hypot(a, b), math.atan2(b, a)
            if not star and abs(r - 16.2) < 0.55:
                return colors[0]
            turn = (angle / (math.pi / 4)) % 1
            for reach, deep in ((15.6, 4.6), (10.4, 3.2)):
                edge = reach - deep * math.sin(math.pi * turn) ** 0.6
                if abs(r - edge) < 0.75:
                    return colors[0 if reach > 12 else 1]
            return CLEAR

        return draw

    for name, start, end, draw, keys in (
            ("star", 0.06, 0.2, web((CIRCLE["white"], CIRCLE["white"]), 1), (0.25, 0.95)),
            ("circle", 0.2, 0.55, web((CIRCLE["gold"], alpha(CIRCLE["gold"], 150))), (0.96, 1)),
            ("circle_pale", 0.55, 0.84, web((CIRCLE["white"], alpha(CIRCLE["white"], 140))), (1, 1.06)),
            ("circle_faint", 0.84, 1.16, web((CIRCLE["faint"], alpha(CIRCLE["faint"], 70))), (1.06, 1.08)),
            ("circle_last", 1.16, 1.46, web((alpha(CIRCLE["faint"], 54), alpha(CIRCLE["faint"], 36))), (1.08, 1.1))):
        bone = model.bone(name, (0, 0.5, 0), parent=root)
        plane(model, bone, (0, 0.5, 0), 34, 34, draw, name, "xz")
        bones[name] = {"scale": between((start, [keys[0], 1, keys[0]], None), (end, [keys[1], 1, keys[1]], O)),
                       "rotation": [(0, NOTHING, None), (1.46, [0, 48, 0], None)]}

    # the columns: (azimuth, how far, width, height, start, end, white)
    for k, (azimuth, far, wide, high, start, end, pale) in enumerate((
            (10, 8, 3, 46, 0.46, 0.84, 0), (95, 8, 2, 36, 0.52, 0.84, 0), (215, 11, 2, 20, 0.5, 0.78, 1),
            (50, 13, 2, 18, 0.52, 0.86, 1), (300, 12, 2, 24, 0.58, 0.96, 0), (150, 12, 2, 18, 0.62, 1.0, 0),
            (255, 8, 1, 46, 0.6, 1.2, 0))):
        dx, _, dz = toward(azimuth, 0)
        x, z = round(far * dx, 1), round(far * dz, 1)
        bone = model.bone(f"column_{k}", (x, 0, z), parent=root)

        def paint(ctx, high=high, pale=pale):
            up = ctx.local[1] / high
            foot, top = ((255, 255, 250), (246, 246, 255)) if pale else ((255, 255, 214), (255, 240, 92))
            return mix(foot + (0,), top + (0,), up)[:3] + (int(240 * (1 - up) ** 0.6 + 10) if up > 0.04 else 120,)

        glowing([model.cube(bone, (x - wide / 2, 0, z - wide / 2), (x + wide / 2, high, z + wide / 2), paint,
                            name=f"column_{k}")])
        bones[f"column_{k}"] = {"scale": scale((start, [1, 0.1, 1], None), (start + 0.1, [1, 1, 1], O),
                                               (end - 0.14, [0.8, 1.1, 0.8], None), (end, [0.1, 1.3, 0.1], I)) +
                                [(end + 0.002, NOTHING, None)]}
    glow = model.bone("glow", middle, parent=root)
    soft_light(model, glow, middle, 15, ((0.5, alpha(HEART["glow"], 46)), (1, alpha(HEART["glow"], 22))), "glow",
               ("xy", "zy"), 20)
    bones["glow"] = {"scale": between((0.06, 0.6, None), (0.2, 1, O), (0.5, 1, None), (0.58, 1.2, O), (0.84, 0.4, I))}
    return model, played(1.5, bones)


# --- the slashes of the swords ----------------------------------------------------------------------------------------

SLASH = {"white": (255, 255, 255, 250), "cyan": (40, 255, 255, 245), "cyan_edge": (176, 255, 255, 130),
         "cyan_late": (70, 170, 170, 200), "green": (176, 255, 44, 245), "green_edge": (236, 255, 190, 130),
         "green_late": (110, 168, 44, 200)}
# the outer line of the crescent, from over the head to the ground: (ahead, up)
SLASH_LINE = ((-3, 14.5), (5, 15), (12, 12.5), (17, 7.5), (19, 1), (18, -5), (14.5, -10.5), (10, -14))


def slash(name, blade, edge, late):
    """The crescent is there at once, two points at its top, the light of the blade under it; then two thin lines, then
    splinters of them further down. A thin strip follows its edge, so that it is seen from in front too."""
    model, root, bones = start_of(name)
    outer = [tuple(p) for p in curved(SLASH_LINE, 5)]
    crescent = outer + [(8, -11), (12, -6.5), (14, -1), (13.6, 4), (11, 8), (6.5, 10), (0, 10.4), (6, 11.6), (3, 12.6)]
    rim = [(a * 1.06 + 0.2, b * 1.06) for a, b in outer] + [(7, -11.5), (11, -7), (12.8, -1), (12.4, 3.6), (10, 7),
                                                           (6, 9.2), (-2, 9.6), (4.5, 11.6), (2, 12)]
    light = [(9.6, 6), (11, 1), (10.8, -4), (8.5, -8.8), (5, -9.6), (2, -7), (6, -7), (8, -3.5), (9, 0)]
    looks = (
        ("crescent", 0, 0.07, [(edge, rim), (SLASH["white"], crescent), (blade, light)]),
        ("lines", 0.07, 0.13, [(edge, stroke(SLASH_LINE[:6], (1.5, 3.4, 4, 3, 1.5))), (late, light[:6]),
                               (SLASH["white"], stroke(SLASH_LINE[:6], (0, 2, 2.6, 1.6, 0))),
                               (SLASH["white"], stroke([(12.5, 5), (14.6, 0), (14, -6), (11, -13)], (0, 2.2, 3, 0))),
                               (SLASH["white"], stroke([(0, 11.4), (6, 10.6), (10, 7)], (0, 1.8, 0)))]),
        ("threads", 0.13, 0.19, [(SLASH["white"], stroke([(13.5, 10.5), (17, 6), (18.4, 0)], (0, 1.7, 0))),
                                 (SLASH["white"], stroke([(8, 11.4), (11.4, 8)], (0, 1.4, 0))),
                                 (SLASH["white"], stroke([(16, -3), (14, -8.5), (10.4, -13.6)], (0, 2.4, 0.3)))]),
        ("splinters", 0.19, 0.25, [(SLASH["white"], stroke([(17.4, 4.6), (18.6, 0)], (0.3, 1.5, 0.3))),
                                   (SLASH["white"], stroke([(15.5, -7), (12.5, -12)], (0.3, 1.8, 0.3)))]),
        ("last", 0.25, 0.3, [(SLASH["white"], stroke([(18, 1.6), (18.4, -1.6)], (0.3, 1.2, 0.3))),
                             (SLASH["white"], stroke([(14.4, -10.4), (12.4, -13)], (0.3, 1.4, 0.3)))]))
    for name, start, end, layers in looks:
        # leaning a little, like the arm
        bone = model.bone(name, (0, 0, 0), parent=root, rotation=(0, 0, 9))
        plane(model, bone, (0, 0, -8), 26, 34, picture(26, 34, [(c, [(a - 8, b) for a, b in points])
                                                                for c, points in layers]), name, "zy")
        wide = {"crescent": 5, "lines": 3}.get(name)
        if wide:
            line = [(0, b, -a) for a, b in curved(SLASH_LINE, 1)]
            band(model, bone, line, wide, swoosh(wide, edge, SLASH["white"], rim=0.8, full=0.6), f"{name}_strip",
                 across=(1, 0, 0))
        bones[name] = {"scale": between((start, 1, None), (end, 1.03, None)),
                       "rotation": [(0, NOTHING, None), (start, [-6 if start == 0 else 0, 0, 0], None),
                                    (end, [6, 0, 0], None)]}
    return model, played(0.3, bones)


def chafer_slash():
    return slash("chafer_slash", SLASH["cyan"], SLASH["cyan_edge"], SLASH["cyan_late"])


def sergeant_slash():
    return slash("sergeant_slash", SLASH["green"], SLASH["green_edge"], SLASH["green_late"])


# --- the thrust of the pikeman ----------------------------------------------------------------------------------------

PIKE = {"white": (255, 255, 255, 250), "pale": (255, 255, 255, 84)}
# where the ring is, ahead of the hands, and how far the shards go
PIKE_RING, PIKE_REACH = 24, 64


def ragged_hoop(outer, wide, veil, seed, gaps=0.0):
    """The ring around the spear: a white line, and its veil inside, torn."""

    def draw(a, b):
        r, angle = math.hypot(a, b), math.atan2(b, a)
        if wide and outer - wide * (1 if not gaps else 0.4 + 0.6 * teeth(angle, 5, seed)) < r <= outer:
            if not gaps or noise(int((angle + math.pi) * 2.2), seed, 0, 21) > gaps:
                return PIKE["white"]
        if veil:
            high, low = veil
            hollow = low + (high - low) * 0.8 * teeth(angle, 9, seed + 1)
            if hollow < r <= high and (gaps < 0.5 or noise(int((angle + math.pi) * 3), seed, 1, 21) > gaps):
                return PIKE["pale"]
        return CLEAR

    return draw


def pike_thrust():
    """A small ring and a bulb of light at the point; then the ring opens around the spear, wide and thick, and shards
    shoot ahead; the shards are gone first, the ring thins to a line, its veil tears and falls in bits."""
    model, root, bones = start_of("pike_thrust")
    at = (0, 0, -PIKE_RING)
    for name, start, end, draw, keys in (
            ("ring_0", 0, 0.05, ragged_hoop(7, 2.4, None, 1), (0.6, 0.9)),
            ("ring_1", 0.05, 0.14, ragged_hoop(15, 3.6, (12, 0), 2), (0.72, 1)),
            ("ring_2", 0.14, 0.23, ragged_hoop(16.5, 1.6, (13.4, 5), 3, 0.16), (0.97, 1.04)),
            ("ring_3", 0.23, 0.33, ragged_hoop(17, 1.3, (16, 9), 4, 0.36), (1, 1.04)),
            ("ring_4", 0.33, 0.43, ragged_hoop(17.5, 1, (16.6, 12), 5, 0.62), (1.02, 1.06)),
            ("ring_5", 0.43, 0.5, ragged_hoop(17.5, 0, (17, 13.6), 6, 0.82), (1.06, 1.1))):
        bone = model.bone(name, at, parent=root)
        plane(model, bone, at, 36, 36, draw, name)
        bones[name] = {"scale": between((start, keys[0], None), (end, keys[1], O)),
                       "position": [(0, NOTHING, None), (start, NOTHING, None), (end, [0, 0, -1], None)]}
    # the shards, seen from the side: pointed flakes out of one point
    flakes = ((17, 2.2, 5.6), (11, 7.4, 4.4), (9, -6.4, 4.4), (4, 10.6, 3), (2, -10.4, 3.4), (20, -3, 4))
    looks = (("bulb", 0, 0.05, [(-20, 0), (-12, 6.4), (-4, 6.6), (-1, 1.6), (12, 1.2), (14, 0), (12, -1), (-1, -2),
                                (-5, -6), (-12, -5.4)], (0.7, 1)),
             ("shards", 0.05, 0.14, None, (0.6, 1.02)),
             ("shreds", 0.14, 0.21, None, (0.62, 0.5)))
    for name, start, end, shape, keys in looks:
        bone = model.bone(name, (0, 0, -PIKE_RING), parent=root)
        for j, (way, turn) in enumerate((("zy", 0), ("xz", 0), ("zy", 45), ("zy", -45))):
            if shape and j > 1:
                continue
            side = 1 if j % 2 else -1
            layers = [(PIKE["white"], shape)] if shape else [
                (PIKE["white"], [(-20, -1.4), (tip - 14, side * up - wide / 2), (tip, side * up * 1.1),
                                 (tip - 11, side * up + wide / 2),
                                 (-20, 1.4)]) for tip, up, wide in (flakes if j < 2 else flakes[2:5])]
            draw = picture(40, 26, layers)
            plane(model, bone, (0, 0, -PIKE_RING - 20), *((40, 26) if way == "zy" else (26, 40)),
                  draw if way == "zy" else lambda a, b, draw=draw: draw(b, a), f"{name}_{j}", way,
                  rotation=(0, 0, turn))
        bones[name] = {"scale": between((start, [1, 1, keys[0]], None),
                                        (end, [1 if name != "shreds" else 0.7] * 2 + [keys[1]], O))}
    return model, played(0.5, bones)


# --- the euphoria of the pikeman --------------------------------------------------------------------------------------

GOLD = {"white": (255, 255, 232, 250), "light": (255, 255, 190, 245), "yellow": (255, 236, 104, 235),
        "ring": (255, 226, 136, 245), "ring_in": (232, 180, 96, 150), "streak": (255, 208, 72, 92),
        "ember": (255, 224, 128, 250), "deep": (240, 176, 66, 235)}
RING_UP = 36


def golden_ring(radius, wide, colors):
    def draw(a, b):
        r = radius - math.hypot(a, b)
        return CLEAR if not 0 <= r < wide else colors[0] if r < 1.1 else colors[1]

    return draw


def euphoria():
    """The ring closes on a light over the head; as it stops, flames of light jump from the ground all around, higher in
    front and behind, tear into embers that rise; the ring opens and is gone."""
    model, root, bones = start_of("euphoria")
    middle = (0, RING_UP, 0)
    for name, start, end, radius, colors, keys in (
            ("ring_0", 0, 0.14, 13, (GOLD["ring"], GOLD["ring_in"]), (1.35, 0.95)),
            ("ring_1", 0.14, 0.42, 12, (GOLD["ring"], alpha(GOLD["ring_in"], 90)), (1.02, 1)),
            ("ring_2", 0.42, 0.62, 12, ((236, 226, 70, 235), (226, 190, 80, 110)), (1, 1.12)),
            ("ring_3", 0.62, 0.8, 13, ((236, 226, 90, 110), (226, 190, 80, 50)), (1.04, 1.2))):
        bone = model.bone(name, middle, parent=root, rotation=(0, 10, 0))
        plane(model, bone, middle, 28, 28, golden_ring(radius, 2.4, colors), name)
        bones[name] = {"scale": between((start, keys[0], None), (end, keys[1], O)),
                       "rotation": [(0, NOTHING, None), (0.8, [0, 110, 0], None)]}
    for name, start, end, radius, steps, keys in (
            ("heart_0", 0, 0.17, 8, ((0.4, GOLD["white"]), (0.7, alpha(GOLD["light"], 130)),
                                     (1, alpha(GOLD["light"], 60))), (0.3, 1.1)),
            ("heart_1", 0.17, 0.4, 5, ((0.45, GOLD["white"]), (1, alpha(GOLD["light"], 90))), (1, 0.6))):
        bone = model.bone(name, middle, parent=root, rotation=(0, 28, 0))
        soft_light(model, bone, middle, radius, steps, name, ("xy", "zy"))
        bones[name] = {"scale": between((start, keys[0], None), (end, keys[1], O))}
    star = model.bone("star", middle, parent=root, rotation=(0, 28, 20))
    for size, way in (((11, 1), "xy"), ((1, 9), "xy"), ((9, 1), "zy")):
        plane(model, star, middle, *size, lambda a, b: GOLD["white"], "star", way)
    bones["star"] = {"scale": between((0.22, 0.5, None), (0.3, 1.1, O), (0.5, 0.5, None), (0.56, 0, I)),
                     "rotation": [(0, NOTHING, None), (0.56, [0, 0, 60], None)]}

    # the flames on the ground: (foot, tip, height, width)
    rows = (((-4, -5, 11, 6), (1, 0, 20, 7), (5, 6, 9, 5)), ((-3, -2, 15, 7), (3, 5, 12, 6), (-6, -7, 6, 4)),
            ((-5, -6, 8, 5), (0, 1, 13, 7), (4, 4, 17, 5)))
    whole = [tongues(14, 22, flames, GOLD["yellow"], GOLD["white"], 2) for flames in rows]
    torn = [broken(draw, 0.62, 61 + k, 2) for k, draw in enumerate(whole)]
    bits = [broken(draw, 0.22, 71 + k, 1.6) for k, draw in enumerate(whole)]

    def embers(draw):
        def glowing_out(a, b):
            if draw(a, b) == CLEAR:
                return CLEAR
            return GOLD["ember"] if noise(int(a + 30), int(b), 5, 3) > 0.35 else GOLD["deep"]

        return glowing_out

    for name, start, end, draws, keys in (
            ("flames_0", 0.16, 0.28, whole, ([1, 0.5, 1], [1.02, 1.05, 1.02])),
            ("flames_1", 0.28, 0.4, torn, ([1.02, 1, 1.02], [1.05, 1.1, 1.05])),
            ("flames_2", 0.4, 0.56, [embers(d) for d in bits], ([1.05, 1.05, 1.05], [1.1, 1.18, 1.1])),
            ("flames_3", 0.56, 0.7, [broken(embers(d), 0.5, 81, 1.6) for d in bits],
             ([1.1, 1.2, 1.1], [1.12, 1.3, 1.12]))):
        bone = model.bone(name, (0, 0, 0), parent=root)
        fence(model, bone, 6, 11, 22, draws, name, lean=8, wide=14)
        bones[name] = {"scale": between((start, keys[0], None), (end, keys[1], O))}
    # the streaks of light around them, going up
    streaks = model.bone("streaks", (0, 0, 0), parent=root)

    def streak(a, up):
        lane = int(math.floor((a + 10) / 2.5))
        top = 14 + 14 * noise(lane, 3, 0, 31)
        half = 1.3 * (1 - up / top) + 0.3
        if noise(lane, 1, 0, 31) < 0.3 or up > top or abs((a + 10) % 2.5 - 1.25) > half:
            return CLEAR
        return GOLD["streak"]

    fence(model, streaks, 6, 14, 28, [streak], "streak", lean=10, wide=17, turn=30)
    bones["streaks"] = {"scale": between((0.16, [1, 0.4, 1], None), (0.24, [1, 1, 1], O),
                                         (0.36, [1.04, 1.1, 1.04], None),
                                         (0.5, [1.06, 0, 1.06], I))}
    for k in range(8):
        dx, _, dz = toward(45 * k + 12, 0)
        far = 8 + 3 * (k % 3)
        at = (round(far * dx, 1), 6 + 3 * (k % 4), round(far * dz, 1))
        bone = model.bone(f"ember_{k}", at, parent=root, rotation=(30, 45 * k, 45))
        speck(model, bone, at, (1, 1, 1), GOLD["ember"], f"ember_{k}")
        start = 0.36 + 0.03 * (k % 3)
        bones[f"ember_{k}"] = {"scale": scale((start, 1.3, None), (0.62, 1, None), (0.78, 0, I)),
                               "position": [(0, NOTHING, None), (start, NOTHING, None),
                                            (0.8, shift(dx, 13 + 2 * (k % 3), dz), O)]}
    return model, played(0.8, bones)


# --- the spear on the ground ------------------------------------------------------------------------------------------

DUST = {"pale": (232, 236, 244, 120), "thin": (232, 236, 244, 66), "puff": (212, 218, 230, 130),
        "puff_shade": (184, 192, 208, 120)}
PRIDE = {"deep": (234, 186, 18, 215), "light": (246, 222, 90, 165)}


def puff_paint(ctx):
    return DUST["puff"] if ctx.normal[1] > 0.5 or ctx.local[1] > ctx.cube.to[1] - 1.2 else DUST["puff_shade"]


def euphoria_wave():
    """A thin ring runs out on the ground, 2 blocks around, dust jumping before it and falling; a flame of gold leaves
    his feet, turns around him as it rises, and breaks into splinters over his head."""
    model, root, bones = start_of("euphoria_wave")
    for name, start, end, r0, r1, wide, color in (("ring_0", 0, 0.28, 10, 25, 3.2, DUST["pale"]),
                                                  ("ring_1", 0.28, 0.5, 26, 33, 3, DUST["thin"]),
                                                  ("ring_2", 0.5, 0.64, 33, 34.5, 2.4, alpha(DUST["thin"], 36))):
        bone = model.bone(name, (0, 0.4, 0), parent=root)
        size = 2 * math.ceil(r1) + 2

        def draw(a, b, r1=r1, wide=wide, color=color):
            return color if 0 <= r1 - math.hypot(a, b) < wide else CLEAR

        plane(model, bone, (0, 0.4, 0), size, size, draw, name, "xz")
        bones[name] = {"scale": between((start, [r0 / r1, 1, r0 / r1], None),
                                        (end, [1, 1, 1], "easeOutQuad" if start == 0 else O))}
    inner = model.bone("inner", (0, 0.6, 0), parent=root)
    plane(model, inner, (0, 0.6, 0), 26, 26, disc(13, (0.6, (255, 246, 190, 70)), (0.86, (255, 246, 190, 34)),
                                                  (1, DUST["pale"])), "inner", "xz")
    bones["inner"] = {"scale": between((0, [0.5, 1, 0.5], None), (0.2, [1, 1, 1], O), (0.4, [1.05, 1, 1.05], None),
                                       (0.5, [0.6, 1, 0.6], I))}
    for k in range(9):
        azimuth = 40 * k + 9 * (k % 2)
        dx, _, dz = toward(azimuth, 0)
        wide, high = 3 + k % 3, 3 + k % 2
        at = (round(13 * dx, 1), high / 2, round(13 * dz, 1))

        def shape(bone, at=at, wide=wide, high=high, azimuth=azimuth, k=k):
            x, y, z = at
            glowing([model.cube(bone, (x - wide / 2, y - high / 2, z - 1), (x + wide / 2, y + high / 2, z + 1),
                                puff_paint,
                                rotation=(-20, azimuth, 0), origin=at, name=f"dust_{k}")])

        out = 18 + 5 * (k % 3)
        toss(model, root, bones, f"dust_{k}", at, (out * dx, 20 + 9 * (k % 3), out * dz), 0.01 * (k % 3),
             0.5 + 0.04 * (k % 3), shape, gravity=80, floor=high / 2, tumble=(15, 20, 10), fade=0.3)

    # the flame of gold: at his feet, around him, then in splinters going up
    feet = model.bone("feet", (0, 0, 0), parent=root)
    rows = (((-2, 5, 12, 7),), ((1, -3, 7, 6), (4, 6, 5, 3)), ((-1, 4, 9, 7),))
    fence(model, feet, 6, 7, 14, [tongues(12, 14, flames, PRIDE["deep"], PRIDE["deep"]) for flames in rows], "feet",
          lean=24, wide=12)
    bones["feet"] = {"scale": between((0, [0.5, 0.5, 0.5], None), (0.1, [1, 1, 1], O), (0.2, [1.1, 1.2, 1.1], None)),
                     "rotation": [(0, NOTHING, None), (0.2, [0, 60, 0], None)]}
    for j, (name, start, end, a0, a1, low, high, wide) in enumerate((("gold_0", 0.2, 0.32, 0, 250, 3, 17, 12),
                                                                     ("gold_1", 0.32, 0.44, 60, 330, 6, 27, 14))):
        bone = model.bone(name, (0, 0, 0), parent=root)
        for side in range(2):
            band(model, bone, winding(11, a0 + 180 * side, a1 - 60 + 180 * side, low, high - 5 * side, 6, 10), wide,
                 swoosh(wide, PRIDE["light"], PRIDE["light"], full=0.35), f"{name}_{side}")
        bones[name] = {"scale": between((start, [0.94, 0.95, 0.94], None), (end, [1.04, 1.06, 1.04], None)),
                       "rotation": [(0, NOTHING, None), (start, NOTHING, None), (end, [0, 60, 0], None)]}
    rows = (((-3, 1, 32, 7), (4, 3, 18, 5)), ((0, -4, 24, 8), (5, 6, 12, 3)), ((3, 0, 36, 7), (-4, -5, 15, 5)))
    for name, start, end, kept, low, high in (("torn_0", 0.44, 0.56, 0.66, 0, 5), ("torn_1", 0.56, 0.68, 0.36, 8, 15)):
        bone = model.bone(name, (0, 0, 0), parent=root)
        draws = [broken(tongues(13, 36, flames, PRIDE["light"], PRIDE["light"]), kept, 95 + k, 4)
                 for k, flames in enumerate(rows)]
        fence(model, bone, 6, 9, 36, draws, name, lean=-4, wide=13, turn=20)
        bones[name] = {"scale": between((start, [1, 0.94, 1], None), (end, [0.97, 1.06, 0.97], None)),
                       "position": [(0, NOTHING, None), (start, [0, low, 0], None), (end, [0, high, 0], None)]}
    for k in range(6):
        dx, _, dz = toward(60 * k + 20, 0)
        at = (round(7 * dx, 1), 32 + 4 * (k % 4), round(7 * dz, 1))
        bone = model.bone(f"splinter_{k}", at, parent=root, rotation=(0, 60 * k + 20, 0))
        high = 15 - 2 * (k % 3)
        draw = picture(5, high, [(PRIDE["light"], stroke([(-1, -high / 2), (1, 0), (-0.4, high / 2)],
                                                         (0, 3.4, 2.4, 0)))])
        plane(model, bone, at, 5, high, draw, f"splinter_{k}")
        bones[f"splinter_{k}"] = {"scale": scale((0.56, [1, 0.6, 1], None), (0.64, 1, O), (0.8, [0.3, 0.5, 0.3], I)),
                                  "position": [(0, NOTHING, None), (0.56, NOTHING, None), (0.8, shift(0, 9, 0), O)]}
    return model, played(0.8, bones)


# --- the frenzy of the sergeant ---------------------------------------------------------------------------------------

# his sword as a ghost, lying, its point to the right: Y yellow, y pale, W white
GHOST_SWORD = (".....Y.......yy....", "....YY......yyWW...", "..W.Y.......yWWWW..", "YWWWYYyyyyyyWWWWWW.",
               "YWWWYYyyyyWWWWWWWWW", "..W.YWWWWWWWWWWWWWW",
               "..YYY..WWWWWWWWWW..", "...YY.....WWW......")
# where they stab: (across, up, ahead), how they are turned, when
STABS = (((-5, 1, -13), (-30, 10), 0.0), ((6, -3, -15), (-32, -8), 0.03), ((-9, -8, -10), (-36, 14), 0.08),
         ((2, -11, -14), (-34, 2), 0.12))


def frenzy_blades():
    """One after the other, the four swords shoot out, yellow, whiten as they stop, and thin away in the same order."""
    model, root, bones = start_of("frenzy_blades")
    colors = {"Y": (255, 246, 92, 250), "y": (255, 255, 168, 250), "W": (255, 255, 255, 250)}
    warm = {"Y": (255, 222, 40, 250), "y": (255, 240, 92, 250), "W": (255, 255, 150, 250)}
    for k, (at, (pitch, yaw), start) in enumerate(STABS):
        aimed = model.bone(f"aim_{k}", at, parent=root, rotation=(pitch, yaw, 12 - 8 * k))
        for name, palette, t0, t1 in (("warm", warm, start, start + 0.06),
                                      ("white", colors, start + 0.06, 0.3 + 0.033 * k)):
            bone = model.bone(f"{name}_{k}", at, parent=aimed)
            plane(model, bone, at, 19, 8, letters(GHOST_SWORD, palette), f"{name}_{k}", "zy")
            # its guard and its handle, thick
            x, y, z = at
            glowing([model.cube(bone, (x - 1.5, y - 1, z + 4), (x + 1.5, y + 2, z + 5), fam.solid(palette["Y"]),
                                name="guard"),
                     model.cube(bone, (x - 1, y - 1, z + 6), (x + 1, y + 1, z + 8), fam.solid(palette["W"]),
                                name="knob")])
            keys = [(t0, [1, 1, 0.8], None), (t1, [1, 1, 1], None)]
            if name == "white":
                keys = [(t0, [1, 1, 1.05], None), (t1 - 0.06, [1, 1, 1], None), (t1, [0.6, 0.4, 1.1], I)]
            bones[f"{name}_{k}"] = {"scale": between(*keys)}
        way = np.array((0, math.sin(math.radians(pitch)), -math.cos(math.radians(pitch))))
        back = shift(*(-9 * way))
        bones[f"aim_{k}"] = {"position": [(0, back, None)] + ([(start, back, None)] if start else []) +
                             [(start + 0.06, shift(*(2 * way)), O), (start + 0.1, NOTHING, None),
                              (0.4, shift(*(2 * way)), None)]}
    return model, played(0.4, bones)


# --- the horns of the kardorib ----------------------------------------------------------------------------------------

STEEL = {"white": (255, 255, 255, 250), "pale": (226, 232, 240, 235), "line": (210, 218, 230, 150),
         "gold": (255, 214, 84, 250),
         "orange": (240, 148, 26, 235), "deep": (214, 104, 12, 150),
         "straw": (252, 250, 150, 250),
         "rose": (255, 188, 160, 250)}


def glint(model, bone, at, size, color, name):
    """A little star with four points, its heart white, on two planes."""
    half = size / 2

    def draw(a, b):
        out = abs(a) + abs(b)
        thin = min(abs(a), abs(b))
        return STEEL["white"] if out < 1.1 else color if thin < 0.6 and out < half + 0.5 or out < 2.1 else CLEAR

    plane(model, bone, at, size, size, draw, name)
    plane(model, bone, at, size, size, draw, name, "zy")


def skewering():
    """The star bursts at the horns in an orange light that closes into a crescent running ahead; splinters of steel
    shoot out of it side by side, stop, flash white, straw and rose, then scatter in sparkles that fall."""
    model, root, bones = start_of("skewering")
    star = model.bone("star", (0, 0, 0), parent=root)
    for k, (azimuth, elevation, long) in enumerate(((20, 62, 24), (-75, 22, 19), (150, 60, 17), (75, -28, 15),
                                                    (200, -30, 16), (-30, -20, 15),
                                                    (110, 14, 15), (-120, -50, 13))):
        way = toward(azimuth, elevation)
        bone = model.bone(f"ray_{k}", (0, 0, 0), parent=star, rotation=aim(way))
        # a needle: thicker and white near the middle
        glowing([model.cube(bone, (-0.5, -0.5, -round(long * 0.45)), (0.5, 0.5, 0), fam.solid((255, 250, 214, 250)),
                            inflate=0.22, name=f"ray_{k}"),
                 model.cube(bone, (-0.5, -0.5, -long), (0.5, 0.5, -round(long * 0.45)), fam.solid(STEEL["gold"]),
                            inflate=-0.14, name=f"ray_{k}_end")])
    for way in ("xy", "zy", "xz"):
        plane(model, star, (0, 0, 0), 8, 8, disc(4, (0.6, STEEL["white"]), (1, alpha(STEEL["white"], 150))),
              f"star_{way}", way)
    bones["star"] = {"scale": scale((0, 0.8, None), (0.05, 1.1, O), (0.12, 0.95, None), (0.24, 0.7, None),
                                    (0.4, 0.2, I)) + [(0.402, NOTHING, None)],
                     "rotation": [(0, NOTHING, None), (0.4, [0, 12, 10], None)]}
    for name, start, end, radius, steps, keys in (
            ("glow_0", 0, 0.1, 13, ((0.5, (240, 236, 226, 170)), (0.8, (246, 170, 40, 150)),
                                    (1, alpha(STEEL["deep"], 90))), (0.65, 1.1)),
            ("glow_1", 0.1, 0.32, 9, ((0.4, (240, 240, 244, 130)), (1, (226, 226, 234, 50))), (1.1, 1)),
            ("glow_2", 0.32, 0.56, 9, ((0.4, (240, 240, 244, 70)), (1, (226, 226, 234, 28))), (1, 0.8))):
        bone = model.bone(name, (0, 0, 0), parent=root)
        soft_light(model, bone, (0, 0, 0), radius, steps, name, ("xy", "zy"), 30)
        bones[name] = {"scale": between((start, keys[0], None), (end, keys[1], O))}
    # the crescent of light pushed ahead
    moon = model.bone("moon", (0, 0, -4), parent=root)
    for turn in (0, 90):
        plane(model, moon, (0, 0, -8), 10, 16, picture(10, 16, [(STEEL["deep"],
                                                                 stroke([(-2, 7.6), (3, 4), (3, -4), (-2, -7.6)],
                                                                        (0, 5, 6, 5, 0))),
                                                               (STEEL["orange"],
                                                                stroke([(-2, 7), (2.4, 4), (2.4, -4), (-2, -7)],
                                                                       (0, 3, 4, 3, 0))),
                                                               (STEEL["straw"],
                                                                stroke([(-2, 6), (0.6, 3), (0.6, -3), (-2, -6)],
                                                                       (0, 1, 1.4, 1, 0)))]),
              f"moon_{turn}", "zy", rotation=(0, 0, turn))
    bones["moon"] = {"scale": between((0.04, 0.5, None), (0.2, 1, O), (0.3, [0.7, 0.7, 1], None),
                                      (0.4, [0.1, 0.1, 1.6], I)),
                     "position": [(0, NOTHING, None), (0.04, NOTHING, None), (0.4, [0, -6, -34], None)]}
    # the splinters, each a thread and its star; then what each one becomes
    spots = ((0, 5), (-4.5, 3), (4, 2.4), (-8, 0), (0.5, 0), (8, -0.6), (-4, -3), (4.5, -3.6), (-0.5, -5.6), (-8, -5),
             (8, -6))
    ahead, drop = 36, 8
    for k, (x, y) in enumerate(spots):
        z = -2 + 5 * noise(k, 1, 0, 7)
        bone = model.bone(f"splinter_{k}", (x, y, z), parent=root, rotation=(-12, 0, 0))
        glowing([model.cube(bone, (x - 0.5, y - 0.5, z), (x + 0.5, y + 0.5, z + 9), fam.solid(STEEL["line"]),
                            inflate=-0.22, name="thread"),
                 model.cube(bone, (x - 0.5, y - 0.5, z - 3), (x + 0.5, y + 0.5, z), fam.solid(STEEL["white"]),
                            inflate=0.05, name="steel")])
        start, stop = 0.06 + 0.008 * (k % 5), 0.42 + 0.01 * (k % 4)
        there = (0.45 * x, -drop + 0.1 * y, -ahead)
        bones[f"splinter_{k}"] = {
            "position": [(0, shift(0, 0, 5), None), (start, shift(0, 0, 5), None),
                         (stop, shift(*there), "easeOutQuad")],
            "scale": between((start, [1, 1, 0.5], None), (start + 0.1, [1, 1, 1.3], None),
                             (stop - 0.06, [1, 1, 1], None), (stop, [1, 1, 0.2], None))}
        at = (x + there[0], y + there[1], z + there[2])
        colors = (STEEL["pale"], STEEL["straw"], STEEL["rose"])
        for j, (t0, t1) in enumerate(((stop, 0.52), (0.52, 0.6), (0.6, 0.7))):
            if j and k % 2 != j % 2 and k % 3:
                continue
            flash = model.bone(f"flash_{k}_{j}", at, parent=root, rotation=(0, 24, 0))
            glint(model, flash, at, 7 if j == 0 else 5, colors[j], f"flash_{k}_{j}")
            bones[f"flash_{k}_{j}"] = {"scale": between((t0, 0.6, None), ((t0 + t1) / 2, 1.1, O), (t1, 0.8, None))}
        if k % 3 == 2:
            continue
        # the sparkles falling, scattered
        color = (STEEL["straw"], STEEL["pale"])[k % 2]
        size = 7 if k % 4 == 1 else 5
        fall = model.bone(f"fall_{k}", at, parent=root, rotation=(0, 24, 0))
        glint(model, fall, at, size, color, f"fall_{k}")
        end = 1.0 + 0.035 * (k % 8)
        away = shift(0.7 * x, 2 + 0.3 * y, 4 * noise(k, 4, 0, 7) - 2)
        low = shift(1.1 * x, -9 - 4 * noise(k, 5, 0, 7), 6 * noise(k, 4, 0, 7) - 3)
        bones[f"fall_{k}"] = {"position": [(0, NOTHING, None), (0.7, NOTHING, None), (0.86, away, O), (end, low, I)],
                              "scale": scale((0.7, 0.8, None), (0.8, 1.1, None), (0.88, 0.5, None), (0.96, 1.05, None),
                                             (end, 0, I))}
    return model, played(1.25, bones)


# --- the sword of Kardorim on the ground ------------------------------------------------------------------------------

SMASH = {"yellow": (255, 255, 22, 250), "light": (255, 255, 150, 250), "veil": (206, 206, 70, 110),
         "olive": (182, 182, 12, 245),
         "olive_light": (214, 214, 34, 245)}
EARTH = {"light": rgb("#5a3712"), "mid": rgb("#432608"), "dark": rgb("#2c1804")}


def earth_paint(ctx):
    return EARTH["light"] if ctx.normal[1] > 0.5 else EARTH["dark"] if ctx.normal[1] < -0.5 else EARTH["mid"]


def head_cracker():
    """The crescent comes down from over his head, its light behind it; it shrinks to the ground as thorns of light
    burst along the sword and clods of earth are thrown up."""
    model, root, bones = start_of("head_cracker")
    # the edge of the blade, from over his head to the ground: (ahead, up)
    line = ((-24, 52), (-13, 51), (-1, 45), (9, 34), (15.5, 21), (18, 9), (17, 0))
    looks = (
        ("crescent_0", 0, 0.07, line, (1, 2, 4, 6, 9, 13, 9), [(-24, 51), (-10, 46), (-1, 35), (3, 20), (-1, 6),
                                                               (-8, 0), (14, 0), (15, 14), (9, 31), (-2, 44)]),
        ("crescent_1", 0.07, 0.14, line[2:], (0.6, 2, 5, 10, 12, 8), [(-1, 44), (4, 30), (4, 14), (-4, 2), (12, 0),
                                                                      (15, 12), (10, 30)]),
        ("crescent_2", 0.14, 0.21, line[2:], (0.4, 1.2, 2, 6, 9, 7), [(6, 33), (9, 20), (6, 7), (-4, 0), (14, 0),
                                                                      (16, 12)]),
        ("crescent_3", 0.21, 0.29, ((17, 24), (18, 14), (17.6, 6), (15, 0)), (0.3, 2, 4, 6),
         [(15, 15), (12, 6), (2, 0), (14, 0), (17, 8)]),
        ("crescent_4", 0.29, 0.36, None, None, [(17, 18), (16, 8), (8, 0), (15, 0), (18, 7)]))
    for name, start, end, edge, widths, veil in looks:
        bone = model.bone(name, (0, 0, 0), parent=root, rotation=(0, 0, -6))
        layers = [(SMASH["veil"], veil)]
        if edge:
            # its outer side stays on the line, its width going inwards
            outer = curved(edge, 6)
            spread = np.linspace(0, len(outer) - 1, len(widths))
            inner = [(p[0] - 0.95 * np.interp(k, spread, widths), p[1] - 0.3 * np.interp(k, spread, widths)) for k,
                     p in enumerate(outer)]
            layers.append((SMASH["yellow"], [tuple(p) for p in outer] + inner[::-1]))
        if name == "crescent_3":
            layers.append((SMASH["yellow"], stroke([(-2, 44), (4, 38), (9, 30)], (0.3, 1.5, 0.3))))
        plane(model, bone, (0, 27, 3), 44, 54, picture(44, 54, [(c, [(a + 3, max(b, 0.2) - 27) for a, b in points])
                                                                for c, points in layers]),
              name, "zy")
        if name in ("crescent_0", "crescent_1", "crescent_2"):
            wide = (6, 5, 4)[int(name[-1])]
            band(model, bone, [(0, b, -a) for a, b in curved(edge, 1)], wide,
                 swoosh(wide, SMASH["yellow"], SMASH["light"], full=0.75),
                 f"{name}_strip", across=(1, 0, 0))
        bones[name] = {"scale": between((start, 1, None), (end, [1, 0.97, 1], None)),
                       "rotation": [(0, [-9, 0, 0] if start == 0 else NOTHING, None),
                                    (0.04, NOTHING, I if start == 0 else None)]}

    # the thorns of light: lying along the sword, and standing around
    def thorns(reach):
        def draw(a, b):
            r = math.hypot(a / 0.62, b)
            edge = reach * (0.3 + 0.7 * teeth(math.atan2(b, a / 0.62), 15, 8))
            return CLEAR if r > edge else SMASH["olive_light"] if r < edge * 0.55 else SMASH["olive"]

        return draw

    rows = (((-3, -5, 9, 4), (1, 1, 13, 4), (4, 6, 7, 3)), ((-4, -6, 6, 3), (0, -1, 10, 4), (3, 5, 11, 4)),
            ((-2, -3, 12, 4), (3, 4, 8, 4)))
    for name, start, end, share, keys in (("thorns_0", 0.02, 0.11, 1, ([0.6, 0.5, 0.6], [1.02, 1, 1.02])),
                                          ("thorns_1", 0.11, 0.2, 0.66, ([1.04, 0.9, 1.04], [1.12, 0.75, 1.12])),
                                          ("thorns_2", 0.2, 0.28, 0.3, ([1.14, 0.75, 1.14], [1.2, 0.5, 1.2]))):
        bone = model.bone(name, (0, 0, 0), parent=root)
        flat = thorns(21)
        draws = [tongues(12, 14, flames, SMASH["olive"], SMASH["olive_light"], 1.8) for flames in rows]
        if share < 1:
            flat, draws = broken(flat, share, 5, 3), [broken(d, share, 12 + k, 2.4) for k, d in enumerate(draws)]
        plane(model, bone, (0, 0.5, 3), 30, 44, flat, name, "xz")
        fence(model, bone, 8, 10, 14, draws, name, lean=30, wide=12)
        bones[name] = {"scale": between((start, keys[0], None), (end, keys[1], O))}
    for k in range(13):
        azimuth = 360 * k / 13 + 14 * (k % 2)
        dx, _, dz = toward(azimuth, 0)
        size = (4, 2, 3, 1, 2)[k % 5]
        at = (round(6 * dx, 1), 3, round(7 * dz + 1, 1))

        def shape(bone, at=at, size=size, k=k):
            x, y, z = at
            w, h, d = size, size + k % 2, max(1, size - 1)
            model.cube(bone, (x - w / 2, y - h / 2, z - d / 2), (x + w / 2, y + h / 2, z + d / 2), earth_paint,
                       name=f"clod_{k}")

        out = 34 + 13 * (k % 4)
        toss(model, root, bones, f"clod_{k}", at, (out * dx, 120 + 22 * ((k * 3) % 5), out * dz), 0.015 * (k % 3), 0.5,
             shape,
             gravity=330, floor=size / 2, tumble=(200 * (-1) ** k, 90, 120), fade=0.12)
    return model, played(0.5, bones)


# --- the aura of Kardorim ---------------------------------------------------------------------------------------------

AURA = (((232, 84, 4, 240), (255, 122, 14, 240)), ((255, 138, 22, 240), (255, 182, 74, 240)),
        ((255, 206, 112, 240), (255, 238, 170, 245)), ((255, 244, 196, 245), (255, 255, 246, 250)))
CLOUD = {"light": (255, 212, 142, 250), "shade": (224, 176, 116, 250)}


def bone_aura():
    """Flames lick around him, orange and low, higher and paler each time, a tuft of them over his head, white at last;
    then they burst in shards of light and the dust around his feet is blown away."""
    model, root, bones = start_of("bone_aura")
    rows = ((((-3, -6, 0.75, 7), (4, 3, 0.95, 7)), ((0, 4, 0.6, 8), (-5, -5, 0.4, 5)), ((2, -2, 1, 9),)),
            (((-2, 2, 1, 9), (5, 6, 0.55, 5)), ((1, -4, 0.8, 8),), ((-4, -3, 0.65, 6), (3, 5, 0.9, 7))))
    beats = ((0.05, 0.2, 0.38), (0.38, 0.55, 0.72), (0.72, 0.84, 0.96), (0.96, 1.06, 1.15))
    for k, ((edge, heart), high, top, times) in enumerate(zip(AURA, (15, 26, 35, 42), (5, 9, 13, 17), beats)):
        for j in range(2):
            name = f"flames_{k}_{j}"
            start, end = times[j], times[j + 1]
            bone = model.bone(name, (0, 0, 0), parent=root)
            draws = [tongues(14, high, [(a, b, up * high, wide) for a, b, up, wide in flames], edge, heart, 1.8)
                     for flames in rows[j]]
            fence(model, bone, 6, 13, high, draws, name, lean=3, wide=14, turn=30 * j)
            # the tuft over his head
            tuft = tongues(16, top + 4, ((-2, -6 + 10 * j, top, 7), (3, 6 - 8 * j, 0.75 * top, 6)), edge, heart, 1.8)
            for turn in (25, 115):
                plane(model, bone, (0, 39 + top / 2 + 2, 0), 16, top + 4, lambda a, b, tuft=tuft,
                      top=top: tuft(a, b + top / 2 + 2),
                      f"tuft_{k}_{j}", rotation=(0, turn, 0))
            # beating: they jump from one side to the other
            bones[name] = {"scale": between((start, [0.97, 0.9, 0.97], None), (end, [1.02, 1.06, 1.02], O))}
            middle = (start + end) / 2
            bones[name]["rotation"] = [(0, NOTHING, None), (middle - 0.002, NOTHING, None), (middle, [0, 60, 0], None)]
    for k in range(6):
        dx, _, dz = toward(60 * k + 25, 0)
        at = (round(12 * dx, 1), 22 + 5 * (k % 3), round(12 * dz, 1))
        bone = model.bone(f"spark_{k}", at, parent=root, rotation=(0, 40 * k, 45))
        speck(model, bone, at, (2, 2, 1), AURA[1 + k % 3][1], f"spark_{k}")
        start = 0.12 + 0.15 * k
        bones[f"spark_{k}"] = {"scale": scale((start, 1, None), (start + 0.3, 0, I)),
                               "position": [(0, NOTHING, None), (start, NOTHING, None),
                                            (start + 0.3, shift(0, 18, 0), O)]}

    # the burst: big licks of light around him, shards of it flying away
    for j, (a0, side, low, high) in enumerate(((10, 120, 9, 38), (120, 110, 30, 12), (215, 115, 8, 33),
                                               (320, 90, 26, 40))):
        for name, start, end, big, gaps in ((f"lick_{j}", 1.15, 1.22, 1, 0.0), (f"lick_{j}_end", 1.22, 1.32, 1.3, 0.4)):
            bone = model.bone(name, (0, 14, 0), parent=root)
            band(model, bone, winding(15, a0, a0 + side, low, high, 5, 21), 11,
                 swoosh(11, *AURA[2], rim=1, full=0.35, gaps=gaps, seed=50 + j, cells=8), name)
            bones[name] = {"scale": between((start, big * 0.9, None), (end, big * 1.15, O))}
    for k in range(14):
        way = toward(26 * k + 8, (58, 12, 35, -5, 22)[k % 5])
        at = (round(12 * way[0], 1), 20 + round(13 * way[1], 1), round(12 * way[2], 1))
        bone = model.bone(f"shard_{k}", at, parent=root, rotation=aim(way))
        long = 17 - 3 * (k % 3)
        draw = picture(6, long, [(AURA[2][1], stroke([(-1.5, -long / 2), (1, -1), (-0.6, long / 2)],
                                                     (0, 3.4, 4, 2, 0)))])
        plane(model, bone, at, 6, long, draw, f"shard_{k}", "xz", rotation=(0, 0, 70 * k))
        bones[f"shard_{k}"] = {"scale": scale((1.15, 0.7, None), (1.2, 1.2, O),
                                              (1.39, [0.3, 0.3, 0.2], I)) + [(1.392, NOTHING, None)],
                               "position": [(0, NOTHING, None), (1.15, NOTHING, None),
                                            (1.39, shift(*(20 * c for c in way)), O)]}
    for k in range(8):
        dx, _, dz = toward(45 * k + 18, 0)
        size = 5 - k % 2
        at = (round(15 * dx, 1), 2, round(15 * dz, 1))
        bone = model.bone(f"cloud_{k}", at, parent=root, rotation=(0, 45 * k + 18, 0))
        x, y, z = at

        def paint(ctx):
            return CLOUD["light"] if ctx.normal[1] > 0.5 or ctx.j == 0 else CLOUD["shade"]

        glowing([model.cube(bone, (x - size / 2 - 1, 0, z - 2), (x + size / 2 + 1, 3, z + 2), paint, name=f"cloud_{k}"),
                 model.cube(bone, (x - size / 2 + 1, 2, z - 3), (x + size / 2, 5, z + 1), paint,
                            name=f"cloud_{k}_top")])
        bones[f"cloud_{k}"] = {"scale": scale((1.15, 0.5, None), (1.2, 1.15, O), (1.28, [0.9, 0.9, 0.9], None),
                                              (1.4, 0, I)),
                               "position": [(0, NOTHING, None), (1.15, NOTHING, None),
                                            (1.4, shift(11 * dx, 4, 11 * dz), O)]}
    return model, played(1.4, bones)


# --- the teeth of bone ------------------------------------------------------------------------------------------------

# a little paler than in Dofus: the shadows of the game darken them
TOOTH = {"light": rgb("#eeeedc"), "mid": rgb("#e0e4ce"), "shade": rgb("#a6b4b0"), "dark": rgb("#869694")}
SOUL = {"flame": (178, 248, 250, 250), "edge": (116, 214, 226, 215), "glow": (70, 236, 226, 120),
        "dim": (70, 226, 220, 58)}
ROT = {"brown": rgb("#4e2a12"), "ochre": rgb("#5a4206")}


def tooth(model, bone, foot, steps, azimuth, name):
    """A curved tooth, fat at its foot: (width, height, how much it leans to that azimuth, in degrees) for each of its
    boxes; it begins 2 pixels under the ground."""
    at = np.array((foot[0], -2.0, foot[2]))
    side = np.array(toward(azimuth + 90, 0))
    for k, (wide, high, lean) in enumerate(steps):
        way = np.array(toward(azimuth, 90 - lean))
        under = 1 if k else 0

        def paint(ctx, k=k, wide=wide):
            """Pale; the side it leans to in the shadow, with a straight edge, its foot darker."""
            if ctx.normal[2] > 0.5 or ctx.normal[0] > 0.5 and ctx.i < wide * 0.4:
                return TOOTH["dark"] if k == 0 and ctx.j >= ctx.h - 3 else TOOTH["shade"]
            if ctx.normal[1] > 0.5:
                return TOOTH["mid"]
            return TOOTH["shade"] if k == 0 and ctx.j >= ctx.h - 3 else TOOTH["mid"] if k == 0 else TOOTH["light"]

        x, y, z = (round(float(c), 2) for c in at)
        box = (x - wide / 2, y - under, z - wide / 2), (x + wide / 2, y + high, z + wide / 2)
        placed = {"rotation": turned_to(side, way), "origin": (x, y, z)}
        model.cube(bone, *box, paint, name=f"{name}_{k}", **placed)
        # half lit by itself: it stays pale in the dark of the crypt
        glowing([model.cube(bone, *box, lambda ctx, paint=paint: alpha(paint(ctx), 135), inflate=0.04,
                            name=f"{name}_{k}_pale",
                            **placed)])
        at = at + high * way
    return float(at[1])


def soul_jet(model, bone, foot, high, name):
    """The pale flame a tooth comes out of: round at its foot, ragged at its top."""
    half = high / 2
    layers = [(SOUL["edge"], [(-2.6, -half), (-3.8, -half * 0.75), (-2.6, -half * 0.2), (-2, half * 0.5),
                              (-1, half * 0.35), (-0.4, half),
                              (0.5, half * 0.45), (1.3, half * 0.75), (2, -half * 0.1), (3.8, -half * 0.7),
                              (2.6, -half)]),
              (SOUL["flame"], [(-2, -half), (-2.8, -half * 0.75), (-1.6, -half * 0.2), (-1, half * 0.2),
                               (0, half * 0.5), (0.8, 0),
                               (2.6, -half * 0.7), (2, -half)])]
    for turn in (20, 110):
        plane(model, bone, (foot[0], half, foot[2]), 8, high, picture(8, high, layers), name, rotation=(0, turn, 0))


def burst_out(deep, start, up, sink, end):
    """The keyframes of a tooth coming out of the ground by so much, then going back in."""
    return [(0, [0, -deep, 0], None)] + ([(start, [0, -deep, 0], None)] if start else []) + \
           [(up, [0, 1.6, 0], O), (up + 0.06, NOTHING, S), (sink, NOTHING, None), (end, [0, -deep, 0], I)]


# the middle of each clump, its size, which way its big tooth bends
CLUMPS = ((-7, -6, 1.0, 60), (8, -7, 0.8, -70), (-8, 8, 0.8, 100), (7, 7, 1.1, 20), (0, -19, 1.0, 45),
          (-20, 1, 0.75, 80), (20, 0, 0.8, -60),
          (1, 20, 0.85, 120), (-19, -18, 1.1, 70), (19, -19, 1.2, -50), (-18, 19, 0.9, 110), (19, 18, 1.25, 30))


def bone_cracking():
    """The teeth come out of pale flames, from the middle to the corners, a clump after the other, earth thrown around
    them; they stay, then sink in the same order, their light last."""
    model, root, bones = start_of("bone_cracking")
    for k, (x, z, size, azimuth) in enumerate(CLUMPS):
        start = 0.02 * (k % 4) if k < 4 else 0.09 + 0.02 * (k % 4) if k < 8 else 0.17 + 0.02 * (k % 4)
        sink = 0.46 + start
        clump = model.bone(f"clump_{k}", (x, 0, z), parent=root)
        big = model.bone(f"big_{k}", (x, 0, z), parent=clump)
        steps = [(6, 5, -8), (5, 4, 4), (4, 4, 16), (2, 4, 28)] if size >= 1 else [(5, 5, -4), (4, 3, 10), (2, 4, 26)]
        high = tooth(model, big, (x, 0, z), steps, azimuth, f"big_{k}")
        deep = high + 3
        bones[f"big_{k}"] = {"position": burst_out(deep, start + 0.05, start + 0.12, sink, sink + 0.2),
                             "scale": scale((start + 0.048, [size if size > 1 else 1] * 3, None),
                                            (sink + 0.2, size if size > 1 else 1, None)) +
                             [(sink + 0.202, NOTHING, None)]}
        dx, _, dz = toward(azimuth + (150 if k % 2 else 215), 0)
        at = (round(x + 5 * dx, 1), 0, round(z + 5 * dz, 1))
        small = model.bone(f"small_{k}", at, parent=clump)
        tooth(model, small, at, [(4, 4, 4), (2, 3 + k % 2, 24)], azimuth + 180, f"small_{k}")
        bones[f"small_{k}"] = {"position": burst_out(8, start + 0.08, start + 0.15, sink - 0.06, sink + 0.1),
                               "scale": scale((start + 0.078, 1, None),
                                              (sink + 0.1, 1, None)) + [(sink + 0.102, NOTHING, None)]}
        jet = model.bone(f"jet_{k}", (x, 0, z), parent=clump)
        soul_jet(model, jet, (x, 0, z), 18 + 4 * (k % 3), f"jet_{k}")
        bones[f"jet_{k}"] = {"scale": between((start, [0.7, 0.25, 0.7], None), (start + 0.05, [1.1, 1.1, 1.1], O),
                                              (start + 0.12, [0.9, 0.9, 0.9], None),
                                              (start + 0.18, [0.3, 0.2, 0.3], I))}
        for j in range(1 if k % 3 else 2):
            dx, _, dz = toward(azimuth + 120 + 130 * j, 0)
            at_dirt = (round(x + 3 * dx, 1), 2, round(z + 3 * dz, 1))

            def shape(bone, at=at_dirt, j=j):
                ax, ay, az = at
                model.cube(bone, (ax - 1, ay - 1, az - 1), (ax + 1, ay + 1 + j, az + 1),
                           fam.solid(ROT["ochre" if j else "brown"]), name="dirt")

            toss(model, clump, bones, f"dirt_{k}_{j}", at_dirt, (22 * dx, 84 + 20 * j, 22 * dz), start, start + 0.42,
                 shape, gravity=420, floor=1,
                 tumble=(160, 90, 60), fade=0.08)
        light = model.bone(f"light_{k}", (x, 0.4, z), parent=clump)
        wide = 14 if size > 0.9 else 12
        plane(model, light, (x, 0.3 + 0.03 * k, z), wide, wide, disc(wide / 2, (0.6, SOUL["glow"]), (1, SOUL["dim"])),
              f"light_{k}", "xz")
        bones[f"light_{k}"] = {"scale": scale((start, [0.5, 1, 0.5], None), (start + 0.1, [1.1, 1, 1.1], O),
                                              (sink, [1, 1, 1], None),
                                              (min(sink + 0.4, 1.09), [0, 1, 0], I))}
    return model, played(1.1, bones)


def bone_spike():
    """The flame jumps, the tooth is out in 3 ticks, its little one after it; they stay until 1 s and sink back."""
    model, root, bones = start_of("bone_spike")
    big = model.bone("big", (0, 0, 0), parent=root)
    high = tooth(model, big, (1.5, 0, 1.5), [(9, 7, -10), (8, 6, 0), (6, 6, 12), (4, 6, 23), (2, 5, 32)], 45, "big")
    bones["big"] = {"position": burst_out(high + 3, 0, 0.13, 1.0, 1.18),
                    "scale": [(0, [1, 1, 1], None), (1.18, [1, 1, 1], None), (1.19, NOTHING, None)],
                    "rotation": [(0, NOTHING, None), (0.13, NOTHING, None), (0.17, [-3, 0, 3], O),
                                 (0.24, [1, 0, -1], S), (0.32, NOTHING, S)]}
    small = model.bone("small", (6, 0, -2), parent=root)
    tooth(model, small, (6, 0, -2), [(5, 5, 2), (4, 3, 16), (2, 4, 30)], -110, "small")
    bones["small"] = {"position": burst_out(14, 0.05, 0.17, 0.96, 1.1),
                      "scale": [(0, [1, 1, 1], None), (1.1, [1, 1, 1], None), (1.11, NOTHING, None)]}
    jet = model.bone("jet", (0, 0, 0), parent=root)
    soul_jet(model, jet, (0, 0, 0), 26, "jet")
    bones["jet"] = {"scale": between((0, [1.2, 0.5, 1.2], None), (0.06, [1.7, 1.1, 1.7], O),
                                     (0.14, [1.5, 0.9, 1.5], None), (0.24, [0.4, 0.2, 0.4], I))}
    for k in range(2):
        dx, _, dz = toward(130 + 170 * k, 0)
        at = (round(4 * dx, 1), 2, round(4 * dz, 1))

        def shape(bone, at=at, k=k):
            x, y, z = at
            model.cube(bone, (x - 1, y - 1, z - 1), (x + 1, y + 1 + k, z + 1),
                       fam.solid(ROT["ochre" if k else "brown"]), name="dirt")

        toss(model, root, bones, f"dirt_{k}", at, (30 * dx, 100, 30 * dz), 0.01, 0.5, shape, gravity=430, floor=1,
             tumble=(160, 90, 60), fade=0.08)
    light = model.bone("light", (0, 0.4, 0), parent=root)
    plane(model, light, (0, 0.4, 0), 18, 18, disc(9, (0.6, SOUL["glow"]), (1, SOUL["dim"])), "light", "xz")
    bones["light"] = {"scale": scale((0, [0.5, 1, 0.5], None), (0.1, [1.1, 1, 1.1], O), (0.25, [1, 1, 1], None),
                                     (1.0, [1, 1, 1], None),
                                     (1.19, [0, 1, 0], I))}
    return model, played(1.2, bones)


# --- the call of the kardoribs ----------------------------------------------------------------------------------------

BOLT = {"white": (255, 255, 222, 250), "light": (255, 255, 150, 250), "yellow": (255, 250, 62, 250),
        "glow": (255, 248, 70, 48)}


def lightning(height, edge, heart, full, seed, gaps=0.0, rim=1.3, cells=16):
    """What band() draws: a whip of lightning, barbs along it."""
    plain = swoosh(height, edge, heart, rim, full, gaps, seed, cells)

    def draw(along, b):
        # barbs: it swells sharply on one side, then on the other
        turn = along * 7
        barb = max(0, 1 - 3.2 * (turn % 1)) * (1 if int(turn) % 2 else -1)
        return plain(along, b - 0.34 * height * barb * math.sin(math.pi * along))

    return draw


def kardorib_call():
    """A thin beam stands on the sword, sparks of lightning around its hilt; then the whip unrolls from the hand up to
    the sky, thins, parts in two, and only splinters of it are left."""
    model, root, bones = start_of("kardorib_call")
    beam = model.bone("beam", (0, 40, 0), parent=root)

    def ray(ctx):
        return BOLT["white"] if ctx.local[1] < 80 else BOLT["light"]

    for wide, low, high in ((2, 40, 64), (1, 64, 94), (1, 94, 124)):
        glowing([model.cube(beam, (-wide / 2, low, -wide / 2), (wide / 2, high, wide / 2), ray, name="beam")])
    halo = picture(10, 48, [(BOLT["glow"], [(0, 24), (4.4, 6), (4.6, -10), (2, -24), (-2, -24), (-4.6, -10),
                                            (-4.4, 6)])])
    for turn in (20, 110):
        plane(model, beam, (0, 58, 0), 10, 48, halo, "beam_glow", rotation=(0, turn, 0))
    bones["beam"] = {"scale": between((0, [1.3, 0.5, 1.3], None), (0.04, [1, 1, 1], O), (0.09, [0.6, 1, 0.6], None),
                                      (0.16, [0.1, 0.9, 0.1], I))}
    # the crooked line of lightning around its hilt
    crooked = (((4.5, 15), (-11.8, -0.4), (-6.5, -2.6), (-7.5, -6.5)), ((4.5, 15), (5, 6.5), (10, 0.6), (7, -7.5),
                                                                        (-0.6, -9.2)))
    layers = [(color, stroke(line, [w - thin for w in (1.6, 2.2, 2.4, 1.4)], 1))
              for thin, color in ((0, BOLT["yellow"]), (1, BOLT["light"])) for line in crooked]
    draw = picture(28, 32, layers)
    for name, start, end, turn in (("crooked_0", 0, 0.06, -45), ("crooked_1", 0.13, 0.2, 50)):
        bone = model.bone(name, (0, 45, 0), parent=root, rotation=(0, turn, 0))
        plane(model, bone, (0, 45, 0), 28, 32, draw, name)
        plane(model, bone, (0, 45, 0), 28, 32, lambda a, b, draw=draw: draw(-a, b), f"{name}_side", rotation=(0, 90, 0))
        bones[name] = {"scale": between((start, 0.9, None), (end, 1.08, None))}
    # the whip: (from, to, azimuths, heights, radiuses, width, colors, gaps)
    looks = (("whip_0", 0.2, 0.3, -20, 330, 38, 110, 2, 14, 12, (BOLT["yellow"], BOLT["white"]), 0.22, 0.0),
             ("whip_1", 0.3, 0.37, 0, 345, 40, 108, 3, 16, 7, (BOLT["yellow"], BOLT["light"]), 0.25, 0.0),
             ("whip_2", 0.37, 0.44, 170, 350, 72, 104, 12, 17, 6, (BOLT["yellow"], BOLT["light"]), 0.5, 0.0),
             ("whip_2_low", 0.37, 0.44, 20, 190, 46, 62, 6, 12, 6, (BOLT["yellow"], BOLT["white"]), 0.4, 0.0),
             ("whip_3", 0.44, 0.54, 165, 400, 74, 96, 15, 18, 5, (BOLT["yellow"], BOLT["yellow"]), 0.5, 0.5),
             ("whip_3_low", 0.44, 0.54, 20, 230, 48, 64, 8, 12, 5, (BOLT["yellow"], BOLT["light"]), 0.5, 0.5),
             ("whip_4", 0.54, 0.64, 170, 410, 75, 95, 16, 19, 4, (BOLT["yellow"], BOLT["yellow"]), 0.5, 0.72))
    for k, (name, start, end, a0, a1, low, high, r0, r1, wide, colors, full, gaps) in enumerate(looks):
        bone = model.bone(name, (0, 40, 0), parent=root)
        count = 11 if a1 - a0 > 300 else 7
        points = winding(r0, a0, a1, low, high, count, r1)
        bolt = lightning(wide, *colors, full=full, seed=33 + k, gaps=gaps)
        band(model, bone, points, wide, bolt, name)
        if k < 2:
            # a second strip, square to the first, narrower: it is seen from every side
            away = [np.cross(np.subtract(b, a), (0, 1, 0)) for a, b in zip(points, points[1:])]
            narrow = round(0.6 * wide)
            bolt = lightning(narrow, *colors, full=full, seed=33 + k, gaps=gaps)
            band(model, bone, points, narrow, bolt, f"{name}_side", across=lambda i, away=away: away[i])
        bones[name] = {"scale": between((start, [0.95, 0.85 if k == 0 else 1, 0.95], None),
                                        (end, [1.05, 1.02, 1.05], O)),
                       "rotation": [(0, NOTHING, None), (start, NOTHING, None), (end, [0, 35, 0], None)]}
    for k in range(6):
        dx, _, dz = toward(60 * k + 10, 0)
        at = (round(17 * dx, 1), 76 + 5 * (k % 4), round(17 * dz, 1))
        if k % 3 == 0:
            at = (round(11 * dx, 1), 52, round(11 * dz, 1))
        bone = model.bone(f"bit_{k}", at, parent=root, rotation=(0, 60 * k + 10, 20 - 12 * (k % 4)))
        speck(model, bone, at, (4, 1, 1), BOLT["yellow"], f"bit_{k}")
        bones[f"bit_{k}"] = {"scale": scale((0.55, 1, None), (0.62, [0.8, 1, 1], None), (0.7, NOTHING, I))}
    glow = model.bone("glow", (0, 40, 0), parent=root)
    soft_light(model, glow, (0, 40, 0), 15, ((0.35, (255, 252, 130, 90)), (0.7, (255, 248, 70, 54)),
                                             (1, (255, 248, 70, 26))), "glow", ("xy", "zy"), 25)
    bones["glow"] = {"scale": between((0.2, 0.6, None), (0.26, 1.05, O), (0.36, 1, None), (0.48, 0.4, I))}
    return model, played(0.7, bones)


# --- the death of Kardorim --------------------------------------------------------------------------------------------

BLAZE = {"gold": (255, 198, 8, 250), "pink": (255, 222, 246, 250)}
WRAITH = {"light": (206, 210, 62, 176), "mid": (184, 190, 46, 160), "shade": (150, 156, 36, 150),
          "hole": (52, 58, 22, 190)}


def blaze_band(height, seed, gaps=0.0):
    """What band() draws: a thick wave of yellow flame, licks of pink inside, its top edge in curls."""

    def draw(along, b):
        half = height / 2 * math.sin(math.pi * min(max(along * 1.06, 0.02), 0.98)) ** 0.5
        crest = 0.75 + 0.25 * math.sin(along * 21 + seed)
        if not -half < b < half * crest:
            return CLEAR
        if gaps and noise(int(along * 13), int(math.floor(b / 4)) + 9, seed, 23) < gaps:
            return CLEAR
        # the licks: long, slanted
        lick = (along * 5.2 + b * 0.045 + 0.13 * seed) % 1
        high = b / half
        inside = 0.18 < lick < 0.82 and abs(high - 0.5 * math.sin(math.pi * lick) + 0.1) < 0.3
        return BLAZE["pink"] if inside else BLAZE["gold"]

    return draw


def skull_ghost():
    """The flames jump at his feet, wind around him up to his shoulders, part in rings that thin out; out of them his
    skull rises, a green ghost dripping, its jaw stretching, and it thins to a few lines; a bowl of fire dies on the
    ground."""
    model, root, bones = start_of("skull_ghost")
    rows = (((-3, -2, 11, 9), (4, 7, 8, 8)), ((0, -5, 9, 10), (5, 5, 6, 6)), ((-3, 2, 12, 10),))
    feet = model.bone("feet", (0, 0, 0), parent=root)
    fence(model, feet, 8, 13, 12, [tongues(13, 12, flames, BLAZE["gold"], BLAZE["pink"], 3) for flames in rows], "feet",
          lean=16, wide=13)
    bones["feet"] = {"scale": between((0, [0.7, 0.6, 0.7], None), (0.11, [1.05, 1.15, 1.05], O)),
                     "rotation": [(0, NOTHING, None), (0.11, [0, 60, 0], None)]}
    # the rings around him: (from, to, (azimuths, heights, radius, width), gaps)
    looks = (("rise", 0.11, 0.2, ((0, 300, 5, 8, 14, 12), (70, 380, 12, 18, 15, 13), (190, 480, 20, 25, 14, 9)), 0.0,
              4),
             ("rings_0", 0.2, 0.34, ((-20, 290, 4, 14, 14, 13), (70, 380, 15, 25, 15, 13), (160, 450, 28, 35, 14, 10)),
              0.0, 0),
             ("rings_1", 0.34, 0.5, ((10, 290, 5, 12, 14, 11), (130, 400, 18, 27, 15, 10), (220, 500, 32, 38, 14, 8)),
              0.0, 1),
             ("rings_2", 0.5, 0.68, ((40, 200, 20, 26, 14, 7), (250, 450, 32, 38, 14, 7)), 0.2, 2),
             ("rings_3", 0.68, 0.86, ((60, 200, 22, 27, 14, 5), (250, 440, 35, 40, 14, 5)), 0.5, 3))
    for name, start, end, strips, gaps, seed in looks:
        bone = model.bone(name, (0, 0, 0), parent=root)
        for k, (a0, a1, low, high, radius, wide) in enumerate(strips):
            band(model, bone, winding(radius, a0, a1, low, high, max(4, round((a1 - a0) / 42)), radius + 1), wide,
                 blaze_band(wide, seed * 3 + k, gaps), f"{name}_{k}")
        bones[name] = {"scale": between((start, [0.98, 0.97, 0.98], None), (end, [1.04, 1.04, 1.04], None)),
                       "rotation": [(0, NOTHING, None), (start, NOTHING, None), (end, [0, 60, 0], None)]}
    # what is left on the ground: a bowl of fire, shrinking
    bowl = model.bone("bowl", (0, 0, 0), parent=root)
    petals = (((-2, -5, 8, 8), (3, 6, 6, 6)), ((1, 5, 9, 9),), ((-3, 0, 6, 8),))
    fence(model, bowl, 6, 5, 10, [tongues(12, 10, flames, BLAZE["gold"], BLAZE["pink"], 3) for flames in petals],
          "bowl", lean=38, wide=12)
    plane(model, bowl, (0, 0.5, 0), 14, 14, disc(7, (0.5, BLAZE["pink"]), (1, BLAZE["gold"])), "bowl_ground", "xz")
    bones["bowl"] = {"scale": scale((0.48, [1.35, 1.2, 1.35], None), (0.7, [1.2, 1, 1.2], None),
                                    (0.95, [0.95, 0.8, 0.95], S), (1.15, [0.6, 0.6, 0.6], None), (1.26, 0, I)),
                     "rotation": [(0, NOTHING, None), (1.26, [0, 140, 0], None)]}
    for k in range(7):
        dx, _, dz = toward(51 * k, 0)
        at = (round(14 * dx, 1), 14 + 5 * (k % 5), round(14 * dz, 1))
        bone = model.bone(f"lick_{k}", at, parent=root, rotation=(0, 51 * k, 15))
        speck(model, bone, at, (4 if k % 2 else 3, 1, 1), BLAZE["gold"], f"lick_{k}")
        start = 0.6 + 0.04 * (k % 4)
        bones[f"lick_{k}"] = {"scale": scale((start, 1, None), (start + 0.2, [0.9, 1, 1], None), (start + 0.36, 0, I)),
                              "position": [(0, NOTHING, None), (start, NOTHING, None),
                                           (start + 0.36, shift(0, 5, 0), O)]}

    # the skull: (from, to), what is left of it
    ghost = model.bone("ghost", (0, 26, 0), parent=root)
    holes = ((-3.4, 4.6, 2.3, 2.6), (3.4, 4.6, 2.3, 2.6))

    def bone_of(look):
        def paint(ctx):
            x, y = ctx.local[0], ctx.local[1] - 24
            front = ctx.normal[2] < -0.5
            hole = front and (any(((x - hx) / w) ** 2 + ((y - hy) / h) ** 2 < 1 for hx, hy, w, h in holes) or
                              abs(x) < 1.1 * (2.3 - y) / 2 and 0 < y < 2.2)
            edge = ctx.i in (0, ctx.w - 1) or ctx.j in (0, ctx.h - 1)
            patch = noise(ctx.i // 2, ctx.j // 2, int(ctx.normal[0] + 5), 4)
            if look == 1:
                return WRAITH["mid"] if edge else CLEAR if hole or patch < 0.6 else alpha(WRAITH["shade"], 90)
            if look == 2:
                return WRAITH["mid"] if edge and patch < 0.4 else CLEAR
            if hole:
                return WRAITH["hole"]
            return WRAITH["light"] if ctx.normal[1] > 0.5 else WRAITH["mid"] if front else WRAITH["shade"]

        return paint

    for look, (start, end) in enumerate(((0.38, 1.0), (1.0, 1.16), (1.16, 1.28))):
        bone = model.bone(f"skull_{look}", (0, 26, 0), parent=ghost)
        paint = bone_of(look)
        glowing([model.cube(bone, (-7, 25, -6), (7, 35, 7), paint, name="cranium"),
                 model.cube(bone, (-5, 35, -4), (5, 37, 5), paint, name="top"),
                 model.cube(bone, (-5, 21, -6), (5, 25, 3), paint, name="jaw")])
        bones[f"skull_{look}"] = {"scale": between((start, 1, None), (end, 1, None))}
        # the drips: its teeth, stretching
        drip = model.bone(f"drips_{look}", (0, 21, 0), parent=bone)
        for x, long in ((-4, 5), (-1.5, 8), (1.5, 6), (4, 9)):
            def dripping(a, b, long=long, look=look):
                beside = a > 0 and b < 2 - long / 2
                return CLEAR if beside or noise(int(a + 2), int(b + 9), look, 2) < 0.4 * look else WRAITH["mid"]

            plane(model, drip, (x, 21 - long / 2, -5.6), 2, long, dripping, "drip")
        bones[f"drips_{look}"] = {"scale": [(0, [1, 0.5, 1], None), (0.5, [1, 0.5, 1], None), (0.95, [1, 1.1, 1], None),
                                            (1.28, [1, 1.5, 1], None)]}
    bones["ghost"] = {"position": [(0, NOTHING, None), (0.38, [0, -4, 0], None), (0.62, [0, 12, 0], S),
                                   (0.9, [0, 25, 0], O), (1.28, [0, 31, 0], None)],
                      "scale": [(0, [0.8, 0.8, 0.8], None), (0.38, [0.8, 0.8, 0.8], None), (0.6, [1, 1, 1], O),
                                (1.28, [1.02, 1.06, 1.02], None)],
                      "rotation": [(0, NOTHING, None), (0.38, [0, 0, -6], None), (0.7, [0, 0, 5], S),
                                   (1.0, [0, 0, -3], S), (1.28, NOTHING, S)]}
    return model, played(1.3, bones)


# --- previews ---------------------------------------------------------------------------------------------------------

SPRITES = Path("E:/Desktop/dofus-tools/monstres/incarnam")
BACKGROUND = (62, 70, 86)


def quads_of(model, pose=None):
    """The faces of a model in this pose: their corners, where they are in the texture, how lit they are, their texture,
    whether they glow."""
    texture = np.asarray(model.texture.convert("RGBA"), dtype=np.float32)
    mats = kit.bone_matrices(model, pose)
    quads = []
    for cube in model.cubes():
        m, o = mats[cube.bone.name]
        if abs(np.linalg.det(m)) < 1e-12 and np.abs(m).max() < 1e-3:
            continue
        rot, origin = kit.euler_matrix(*cube.rotation), np.array(cube.origin)
        frm, to = np.array(cube.frm) - cube.inflate, np.array(cube.to) + cube.inflate
        glows = cube.params.get("glow", False)
        for face in kit.FACES:
            u, v, w, h = cube.uvs[face]
            if w == 0 or h == 0:
                continue
            points = [m @ (rot @ (np.array(p) - origin) + origin) + o for p in kit.face_corners(frm, to, face)]
            normal = m @ rot @ np.array(kit.NORMALS[face], dtype=float)
            long = np.linalg.norm(normal)
            if long < 1e-9:
                continue
            normal = normal / long
            lit = min(1.0, 0.4 + 0.6 * (max(0, normal @ kit.LIGHT0) + max(0, normal @ kit.LIGHT1)))
            quads.append((points, (u, v, w, h), 1.0 if glows else lit, texture, glows))
    return quads


def view(quads, azimuth, elevation, pixels, frame, floor=None):
    """The faces seen from there, its origin where `frame` says, in blocks: (left, right, down, up) of it. Like in game:
    what glows is drawn after the rest, far to near, each face over the ones before it. floor: how far around a grid of
    blocks is drawn on the ground, and its height."""
    az, el = math.radians(azimuth), math.radians(elevation)
    cam = np.array([math.sin(az) * math.cos(el), math.sin(el), math.cos(az) * math.cos(el)])
    right = np.array([math.cos(az), 0, -math.sin(az)])
    up = np.cross(cam, right)
    left, wide, low, high = (16 * c for c in frame)
    x0, y1 = -left, high
    width, height = int((left + wide) * pixels), int((low + high) * pixels)
    ys, xs = np.mgrid[0:height, 0:width]
    color = np.empty((height, width, 3), dtype=np.float32)
    color[:] = BACKGROUND
    depth = np.full((height, width), -1e9)
    if floor:
        reach, level = floor
        across, upward = x0 + (xs + 0.5) / pixels, y1 - (ys + 0.5) / pixels
        away = (level - upward * up[1]) / cam[1]
        gx = across * right[0] + upward * up[0] + away * cam[0]
        gz = across * right[2] + upward * up[2] + away * cam[2]
        there = (abs(gx) < reach * 16) & (abs(gz) < reach * 16)
        color[there & ((np.floor(gx / 16) + np.floor(gz / 16)) % 2 == 0)] = (70, 78, 95)
        depth[there] = away[there] - 0.05

    def draw(points, uv, lit, texture, glows):
        a, b, c = (np.array([(p @ right - x0) * pixels, (y1 - p @ up) * pixels, p @ cam]) for p in points)
        e1, e2 = b - a, c - a
        det = e1[0] * e2[1] - e1[1] * e2[0]
        if abs(det) < 1e-6:
            return
        px, py = [a[0], b[0], c[0], b[0] + e2[0]], [a[1], b[1], c[1], b[1] + e2[1]]
        bx0, bx1 = max(0, int(min(px))), min(width, int(max(px)) + 1)
        by0, by1 = max(0, int(min(py))), min(height, int(max(py)) + 1)
        if bx0 >= bx1 or by0 >= by1:
            return
        area = (slice(by0, by1), slice(bx0, bx1))
        dx, dy = xs[area] + 0.5 - a[0], ys[area] + 0.5 - a[1]
        s, t = (dx * e2[1] - dy * e2[0]) / det, (e1[0] * dy - e1[1] * dx) / det
        u, v, w, h = uv
        tu = np.clip(np.floor(u + s * w - (1e-4 if w < 0 else 0)).astype(int), 0, texture.shape[1] - 1)
        tv = np.clip(np.floor(v + t * h - (1e-4 if h < 0 else 0)).astype(int), 0, texture.shape[0] - 1)
        texel, z = texture[tv, tu], a[2] + s * e1[2] + t * e2[2]
        inside = (s >= 0) & (s < 1) & (t >= 0) & (t < 1) & (z > depth[area])
        seen_there = inside & (texel[..., 3] > 25)
        if glows:
            part = texel[seen_there, 3:4] / 255
            color[area][seen_there] = color[area][seen_there] * (1 - part) + texel[seen_there, :3] * part
        else:
            color[area][seen_there] = texel[seen_there, :3] * lit
            depth[area][seen_there] = z[seen_there]

    def away_of(quad):
        # the middle of the face: of two of its opposite corners
        return float((quad[0][1] + quad[0][2]) @ cam)

    for quad in [q for q in quads if not q[4]] + sorted((q for q in quads if q[4]), key=away_of):
        draw(*quad)
    return Image.fromarray(np.clip(color, 0, 255).astype(np.uint8), "RGB")


def stand_in(wide, high, low=0):
    """The creature it is around: a plain box, dark."""
    model = kit.Model("body")
    model.cube(model.bone("body", (0, 0, 0)), (-wide / 2, low, -wide / 2), (wide / 2, low + high, wide / 2),
               lambda ctx: rgb("#5b5f6e") if (ctx.i // 4 + ctx.j // 4) % 2 else rgb("#646878"))
    kit.pack_box_uv_and_paint(model, 128)
    return model


@dataclass
class Shown:
    """What the preview shows: 6 frames of Dofus, where its origin is in them (pixels) and how many of their pixels make
    a block; the same moments of the effect (seconds), what is framed around its origin (blocks: left, right, down, up),
    who it is around (width, height and foot, in pixels), from where it is seen, the height of the ground (blocks)."""
    folder: str
    frames: tuple
    middle: tuple
    block: float
    times: tuple
    frame: tuple
    body: tuple = None
    azimuth: float = 135
    elevation: float = 30
    ground: float = 0


def preview(name, animation, shown, width=300):
    """The frames of Dofus, under them the effect at the same moments, from the same side, then from lower in front and
    from the side."""

    def run(model, anims, out):
        out.mkdir(parents=True, exist_ok=True)
        poses = kit.animation_json({animation: eased(anims[animation])})["animations"][animation]
        left, right, down, up = shown.frame
        pixels = width / (left + right) / 16
        height = int((down + up) * 16 * pixels)
        sheet = Image.new("RGB", (6 * (width + 4), 4 * (height + 4) + 18), (30, 34, 42))
        pen = ImageDraw.Draw(sheet)
        pen.text((4, 3), f"{name}: Dofus 3, then ours at the same moments; in front, low; from its side",
                 fill=(255, 230, 120))
        files = sorted((SPRITES / shown.folder).glob("*.png"))
        around_it = quads_of(stand_in(*shown.body)) if shown.body else []
        for k, (frame, t) in enumerate(zip(shown.frames, shown.times)):
            if files:
                x, y = shown.middle
                box = (x - left * shown.block, y - up * shown.block, x + right * shown.block, y + down * shown.block)
                cell = Image.new("RGBA", (width, height), BACKGROUND + (255,))
                sprite = Image.open(files[frame]).convert("RGBA")
                cell.alpha_composite(sprite.transform((width, height), Image.AFFINE,
                                                      ((box[2] - box[0]) / width, 0, box[0], 0,
                                                       (box[3] - box[1]) / height,
                                                       box[1]), Image.BICUBIC))
                sheet.paste(cell.convert("RGB"), (k * (width + 4), 18))
                pen.text((k * (width + 4) + 4, 20), f"frame {frame}", fill=(200, 210, 225))
            quads = around_it + quads_of(model, kit.pose_from_animation(poses, t))
            for row, (azimuth, elevation) in enumerate(((shown.azimuth, shown.elevation), (172, 12), (95, 12)), 1):
                image = view(quads, azimuth, elevation, pixels, shown.frame, (3, 16 * shown.ground))
                sheet.paste(image, (k * (width + 4), 18 + row * (height + 4)))
            pen.text((k * (width + 4) + 4, 20 + height + 4), f"{t * 20:.0f} ticks", fill=(200, 210, 225))
        sheet.save(out / f"{name}.png")

    return run


NOVICE, SCOUT, PIKEMAN, SERGEANT = "chafer_novice/", "chafer_scout/", "chafer_pikeman/", "chafer_sergeant/"
POSES = "sprites/poses/"
# name: (what makes it, the name of its animation, texture width, width and height of its bounds in blocks and their
# middle up, its preview)
EFFECTS = {
    "spectral_breath": (spectral_breath, IDLE, 64, (2, 1.5, 0), Shown(
        NOVICE + "fx_sorts/souffle_spectral_missile_3203/poses/FX_0", (0, 1, 2, 3, 4, 0), (138, 90), 180,
        (0.02, 0.15, 0.22, 0.3, 0.36, 0.1), (0.9, 0.7, 0.6, 0.6), None, 90, 5, -2)),
    "spectral_burst": (spectral_burst, PLAY, 128, (3, 2.5, 0.8), Shown(
        NOVICE + "fx_sorts/souffle_spectral_3202/poses/FX_0", (0, 3, 5, 8, 12, 18), (235, 332), 180,
        (0.03, 0.12, 0.21, 0.33, 0.5, 0.74), (1.5, 1.5, 0.9, 1.9))),
    "chafer_arrow": (chafer_arrow, IDLE, 64, (2, 1.5, 0), Shown(
        SCOUT + POSES + "AnimAttaque2_1", (5, 10, 14, 18, 22, 23), (350, 160), 180, (0, 0.1, 0.2, 0.3, 0.4, 0.5),
        (1.1, 1.1, 0.8, 0.8), None, 90, 8, -2)),
    "fire_arrow_burst": (fire_arrow_burst, PLAY, 256, (5, 3, 0), Shown(
        SCOUT + "fx_sorts/fleche_de_feu_946/poses/FX_1", (1, 2, 4, 8, 12, 16), (516, 324), 180,
        (0.04, 0.08, 0.16, 0.32, 0.48, 0.64), (2.4, 1.8, 1.5, 1.5), None, 135, 30, -1)),
    "critical_arrows": (critical_arrows, PLAY, 256, (4, 4.5, 2), Shown(
        SCOUT + "fx_sorts/fleches_critiques_20904/poses/FX_0", (4, 9, 12, 16, 18, 22), (375, 655), 180,
        (0.15, 0.36, 0.54, 0.66, 0.74, 0.9), (1.8, 1.8, 0.9, 4), (10, 29))),
    "chafer_slash": (chafer_slash, PLAY, 64, (4, 3, 0), Shown(
        NOVICE + POSES + "AnimAttaque0_1", (8, 9, 10, 11, 12, 12), (324, 333), 180, (0.03, 0.1, 0.16, 0.22, 0.27, 0.29),
        (1.4, 1.9, 1.5, 1.9), (10, 29, -16), 110, 20, -1)),
    "sergeant_slash": (sergeant_slash, PLAY, 64, (4, 3, 0), Shown(
        SERGEANT + POSES + "AnimAttaque0_1", (8, 9, 10, 11, 12, 12), (347, 420), 180,
                                                                  (0.03, 0.1, 0.16, 0.22, 0.27, 0.29),
        (1.4, 1.9, 1.5, 2.2), (10, 30, -16), 110, 20, -1)),
    "pike_thrust": (pike_thrust, PLAY, 128, (9, 3, 0), Shown(
        PIKEMAN + POSES + "AnimAttaque1_1", (17, 18, 20, 22, 24, 26), (269, 271), 180,
                                                             (0.03, 0.1, 0.18, 0.28, 0.38, 0.46),
        (1, 3.4, 2, 1.3), (10, 27, -14), 120, 25, -0.9)),
    "euphoria": (euphoria, PLAY, 128, (3.5, 4, 1.5), Shown(
        PIKEMAN + POSES + "FX_2", (0, 2, 5, 8, 10, 13), (997, 1500), 180, (0.02, 0.1, 0.24, 0.34, 0.46, 0.62),
        (1.6, 1.6, 0.6, 3.7), (10, 29))),
    "euphoria_wave": (euphoria_wave, PLAY, 128, (4.5, 4, 1.7), Shown(
        PIKEMAN + POSES + "AnimAttaque0_1", (11, 13, 16, 18, 23, 26), (446, 684), 180,
                                                                       (0.03, 0.12, 0.26, 0.38, 0.5, 0.64),
        (2.4, 2.4, 1.2, 3), (9, 27))),
    "frenzy_blades": (frenzy_blades, PLAY, 64, (4.5, 3, 0), Shown(
        SERGEANT + POSES + "AnimAttaque1_1", (8, 9, 11, 13, 14, 15), (326, 340), 180,
                                                                  (0.04, 0.1, 0.2, 0.31, 0.35, 0.38),
        (1.4, 2.2, 1.6, 1.6), (10, 28, -15), 135, 25, -0.95)),
    "skewering": (skewering, PLAY, 64, (7, 3.5, -0.3), Shown(
        "kardorib/fx_sorts/embrochement_20802/poses/FX_1", (1, 4, 8, 13, 17, 26), (363, 399), 170,
                                                             (0.05, 0.16, 0.32, 0.5, 0.66, 0.9),
        (1.8, 3, 1.9, 1.9), None, 125, 25, -1)),
    "head_cracker": (head_cracker, PLAY, 128, (5.5, 4.5, 2), Shown(
        "kardorim/" + POSES + "AnimAttaque0_1", (14, 15, 16, 17, 18, 19), (634, 575), 130,
        (0.04, 0.1, 0.17, 0.24, 0.32, 0.4), (3, 1.9, 1, 3.6), None, 115, 20, 0)),
    "bone_aura": (bone_aura, PLAY, 256, (4.5, 4.5, 2), Shown(
        "kardorim/" + POSES + "AnimAttaque1_1", (7, 16, 25, 30, 33, 38), (375, 461), 120,
        (0.14, 0.5, 0.9, 1.17, 1.25, 1.34), (2, 2, 0.9, 3.7), (20, 42))),
    "bone_cracking": (bone_cracking, PLAY, 128, (4, 2.5, 0.7), Shown(
        "kardorim/fx_sorts/craquement_d_os_7470/poses/FX_0", (1, 3, 5, 7, 13, 17), (527, 575), 195,
        (0.05, 0.14, 0.24, 0.36, 0.56, 0.72), (2.2, 2.2, 1.3, 1.8))),
    "bone_spike": (bone_spike, PLAY, 64, (2, 3, 0.5), Shown(
        "kardorim/fx_sorts/craquement_d_os_7470/poses/FX_0", (1, 3, 5, 7, 13, 15), (527, 345), 195,
        (0.04, 0.1, 0.2, 0.6, 1.07, 1.13), (1.3, 1.3, 0.6, 2))),
    "kardorib_call": (kardorib_call, PLAY, 128, (4, 8.5, 3.5), Shown(
        "kardorim/" + POSES + "AnimAttaque2_1", (6, 7, 11, 13, 15, 18), (157, 1184), 154,
        (0.03, 0.07, 0.26, 0.34, 0.42, 0.58), (1.6, 1.8, 0.8, 7.2), (20, 42))),
    "skull_ghost": (skull_ghost, PLAY, 128, (4, 5, 2), Shown(
        "kardorim/" + POSES + "AnimMort_1", (5, 8, 12, 18, 22, 27), (171, 578), 140,
        (0.06, 0.15, 0.33, 0.62, 0.85, 1.14), (1.7, 1.7, 0.8, 4.2))),
}


def main():
    names = [a for a in sys.argv[1:] if a in EFFECTS]
    sys.argv = [a for a in sys.argv if a not in EFFECTS]
    args = fam.arguments()
    for name in names or EFFECTS:
        build, animation, width, (wide, high, middle), shown = EFFECTS[name]
        model, animated = build()
        spell_fx.finish(args, model, {animation: animated}, name, width, (wide, high, (0, middle, 0)),
                        (wide, high, middle), preview(name, animation, shown))


if __name__ == "__main__":
    main()
