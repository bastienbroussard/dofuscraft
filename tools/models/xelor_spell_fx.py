"""
The effects of the Water spells of the Xelor, after Dofus 3 (see dofus-tools/sorts/xelor/<spell>/sprites), played by a
SpellFxEntity. The spells strike at 0.6 s (12 ticks), what the effects cast on a target wait for:
- frostbite_box: Gelure (FX 8133 and 8134): blocks of light put together into a hollow box around the target, whole at
  0.5 s, which bursts as it strikes into two columns of small blocks going up. Origin: the feet of the target.
- time_jump: someone leaving or coming back in time (FX 8854, and the bars of AnimAttaque509): two columns of blocks of
  light, there at once, breaking up as they rise. Origin: the feet.
- slow_hourglass: Ralentissement (FX 8105): an hourglass spinning, tipping over, then standing up at once as it strikes,
  and breaking up into blocks of light. Origin: the top of the head of the target.
- clock_dial: the dial on the ground of AnimAttaque507, with the roman numerals of FX 8105: it spreads, its star turning
  one way and its hours the other. Origin: the ground. Faded out by its renderer.
- petrification_crystals: Petrification (FX 8127 and 8128): crystals of ice growing out of a light on the ground, around
  the target, whitening from their foot, shattering as it strikes. Origin: the feet.
- xelor_gear: the gear the Xelor casts through (AnimAttaque503), standing, its axis along z. Origin: its middle. Faded
  out by its renderer.
- telefrag_gear: the gear of the state Telefrag (icon of spell 24510), lying, golden, rising around a creature as it
  turns. Origin: the feet. Faded out by its renderer.
They are drawn at size 1 (1 block = 16 pixels), for a creature 0.9 blocks wide and 1.9 high.

Writes src/client/resources/assets/dofuscraft/geckolib/models/spell/<name>.geo.json, textures/entity/spell/<name>.png
and <name>_glowmask.png, geckolib/animations/spell/<name>.animation.json, and <models folder>/<name>.bbmodel and .png
(not overwritten without --force); previews in --preview <folder>, the parts that glow drawn in full light.

Run with: python tools/models/xelor_spell_fx.py [names] [--models E:/Desktop/dofuscraft_models] [--preview <folder>]
[--no-export] [--force]: only the effects named, all of them without. Needs numpy and Pillow.
"""
import math
import sys

import gobball_family as fam
import spell_fx
from forest_spell_fx import NOTHING, PLAY, aim, preview, scale, toward
from gobball_family import CLEAR, I, O, S, mix, noise
from sewers_spell_fx import drawn, ground, played, start_of
from vilinsekt_spell_fx import glowing, shift

# when the spells strike, in seconds: 12 ticks
SHOT = 0.6

# the light of the Xelor: white, lavender blue on its edges, a few touches of pink
WHITE = (255, 255, 255, 250)
BLUE = (196, 212, 255, 250)
SOFT = (214, 226, 255, 250)
EDGE = (160, 186, 250, 240)
LAVENDER = (190, 184, 255, 240)
PINK = (224, 168, 244, 240)


def still(t=0):
    return [(0, NOTHING, None)] + ([(t, NOTHING, None)] if t else [])


def light(ctx):
    """A block of light: white, its edges a little blue where it is wide enough, its sides turned away bluer."""
    if ctx.normal[1] < -0.5:
        return EDGE
    rim = min(ctx.w, ctx.h) > 4 and (ctx.i in (0, ctx.w - 1) or ctx.j in (0, ctx.h - 1))
    if abs(ctx.normal[0]) > 0.5:
        return BLUE if rim else SOFT
    return SOFT if rim else WHITE


def block(model, bone, x, y, z, w, h, d, name, paint=light):
    """A glowing box of this size, from the middle of its bottom."""
    cube = model.cube(bone, (x - w / 2, y, z - d / 2), (x + w / 2, y + h, z + d / 2), paint, name=name)
    glowing([cube])
    return cube


def rising_blocks(model, parent, bones, blocks, name):
    """Blocks of light going up as they get thinner, each its own way: (x, y, z, width, height, when it comes, whole at,
    when it starts to go, when it is gone, how high it goes)."""
    for k, (x, y, z, wide, high, start, full, leave, end, rise) in enumerate(blocks):
        bone = model.bone(f"{name}_{k}", (x, y + high / 2, z), parent=parent)
        block(model, bone, x, y, z, wide, high, wide, f"{name}_{k}")
        grown = [(start, 1, None)] if full <= start else [(start, [0.3, 0.2, 0.3], None), (full, 1, O)]
        bones[f"{name}_{k}"] = {
            "scale": scale(*grown, (leave, 1, None), (leave + (end - leave) * 0.55, [0.8, 0.45, 0.8], None), (end, 0, I)),
            "position": still(start) + [(end, shift(0, rise, 0), I)] if start else [(0, NOTHING, None), (end, shift(0, rise, 0), I)]}


# --- Gelure -----------------------------------------------------------------------------------------------------------

# the box: half its width, its height, the thickness of its walls
BOX, BOX_HIGH, WALL = 10, 32, 1
# how a wall is cut in blocks: (from, to) along it and up
PANELS = (((0, 7), (0, 12)), ((7, 20), (0, 5)), ((7, 13), (5, 20)), ((13, 20), (5, 13)), ((0, 7), (12, 26)),
          ((13, 20), (13, 32)), ((0, 13), (26, 32)), ((7, 13), (20, 26)))


def arc(points, color):
    """A thin crooked thread of light, one pixel wide, drawn through these points (x, up)."""
    cells = set()
    for (x0, y0), (x1, y1) in zip(points, points[1:]):
        steps = max(abs(x1 - x0), abs(y1 - y0)) * 2
        for k in range(steps + 1):
            cells.add((round(x0 + (x1 - x0) * k / steps), round(y0 + (y1 - y0) * k / steps)))

    def paint(ctx):
        return color if (ctx.i, ctx.h - 1 - ctx.j) in cells else CLEAR

    return paint


def light_on_ground(radius, heart, rim):
    """A soft round light lying on the ground, in three steps."""

    def paint(x, z):
        r = math.hypot(x, z) / radius
        if r > 1:
            return CLEAR
        color = heart if r < 0.45 else mix(heart, rim, 0.5) if r < 0.75 else rim
        return color

    return paint


def frostbite_box():
    """Its walls put together block by block, the back ones first and from the ground up, whole at 0.5 s; then two columns
    of blocks going up from where it was."""
    model, root, bones = start_of("frostbite_box")
    for side in range(4):
        # the back, the two sides, then the front: -z
        turn = (180, 90, 270, 0)[side]
        wall = model.bone(f"wall_{side}", (0, 0, 0), parent=root, rotation=(0, turn, 0))
        for k, ((a0, a1), (y0, y1)) in enumerate(PANELS):
            if side % 2:
                # the other way round, between the two others
                a0, a1 = 2 * BOX - min(a1, 2 * BOX - WALL), 2 * BOX - max(a0, WALL)
            x0, x1 = a0 - BOX, a1 - BOX
            middle = ((x0 + x1) / 2, (y0 + y1) / 2, -BOX)
            name = f"panel_{side}_{k}"
            bone = model.bone(name, middle, parent=wall)
            glowing([model.cube(bone, (x0, y0, -BOX), (x1, y1, -BOX + WALL), light, name=name)])
            start = 0.03 * k + (0, 0.08, 0.05, 0.16)[side] + 0.05 * noise(side, k, 3)
            whole = min(start + 0.14, 0.5)
            # drawn together on the line between the two columns as it bursts
            bones[name] = {
                "scale": scale((start, [0.2, 0.2, 1], None), (whole, 1, O), (SHOT, 1, None), (SHOT + 0.1, 0, I)),
                "position": still(start) if k % 3 else
                [(0, shift(0, 4, 0), None), (start, shift(0, 4, 0), None), (whole, NOTHING, S)]}
    # the threads of pink light around it
    for k, (turn, points) in enumerate(((35, ((1, 0), (2, 6), (5, 9), (8, 7), (9, 3), (12, 5))),
                                        (215, ((1, 0), (1, 5), (4, 10), (9, 10), (11, 6))))):
        bone = model.bone(f"thread_{k}", (0, 0, 0), parent=root, rotation=(0, turn, 0))
        glowing([model.cube(bone, (9, 0, 0), (22, 12, 0), arc(points, (240, 214, 252, 240)), name=f"thread_{k}")])
        bones[f"thread_{k}"] = {"scale": scale((0.18 + 0.1 * k, [1, 0.2, 1], None), (0.34 + 0.1 * k, 1, O), (0.7, [1, 0.9, 1], None),
                                               (0.82, 0, I))}
    glow = model.bone("glow", (0, 0.3, 0), parent=root)
    glowing(ground(model, glow, 15, 0.3, light_on_ground(15, (206, 234, 255, 150), (160, 170, 245, 60)), "glow"))
    bones["glow"] = {"scale": scale((0.3, [0.3, 1, 0.3], None), (SHOT, 1, O), (0.8, [1.1, 1, 1.1], None), (1.0, 0, I))}
    rising_blocks(model, root, bones, (
        (-2, 2, 0, 3, 14, SHOT, 0.66, 0.8, 1.15, 10), (2, 0, 0, 3, 9, SHOT, 0.66, 0.78, 1.05, 8),
        (2, 11, 0, 4, 12, SHOT, 0.68, 0.84, 1.2, 12), (-2, 18, 0, 3, 4, 0.62, 0.7, 0.86, 1.25, 14),
        (2, 25, 0, 2, 5, 0.62, 0.72, 0.9, 1.3, 14), (-2, 24, 0, 3, 13, 0.64, 0.74, 0.9, 1.34, 12),
        (-4, 8, 2, 2, 3, 0.64, 0.74, 0.84, 1.22, 18), (4, 18, -1, 2, 2, 0.66, 0.76, 0.9, 1.36, 20)), "column")
    return model, played(1.4, bones)


# --- the jump in time -------------------------------------------------------------------------------------------------

def time_jump():
    """Two columns as high as a player, whole at once, their blocks parting as they rise; thin bars of lavender and pink
    across them at first, like a picture out of tune."""
    model, root, bones = start_of("time_jump")
    rising_blocks(model, root, bones, (
        (-2, 0, 0.5, 4, 9, 0, 0, 0.1, 0.42, 8), (2, 0, -0.5, 4, 13, 0, 0, 0.06, 0.4, 6), (-2, 10, 0.5, 4, 4, 0, 0, 0.12, 0.5, 14),
        (2, 14, -0.5, 4, 8, 0, 0, 0.14, 0.54, 12), (-2, 15, 0.5, 4, 14, 0, 0, 0.12, 0.6, 12), (2, 23, -0.5, 3, 4, 0, 0, 0.16, 0.62, 16),
        (-2, 30, 0.5, 3, 3, 0, 0, 0.18, 0.66, 14), (4, 8, -2, 2, 3, 0, 0, 0.12, 0.48, 18)), "column")
    for k, (x, y, z, long, color, turn) in enumerate(((-3, 27, 2, 10, LAVENDER, 20), (4, 21, -2, 8, PINK, 20),
                                                      (2, 15, 3, 12, LAVENDER, 110), (-4, 10, -3, 12, PINK, 20),
                                                      (3, 5, 1, 9, PINK, 110))):
        bone = model.bone(f"bar_{k}", (x, y, z), parent=root, rotation=(0, turn, 0))
        glowing([model.cube(bone, (x - long / 2, y, z - 0.5), (x + long / 2, y + 1, z + 0.5), fam.solid(color),
                            name=f"bar_{k}")])
        away = shift((5 if k % 2 else -5) * math.cos(math.radians(turn)), 0, (-5 if k % 2 else 5) * math.sin(math.radians(turn)))
        end = 0.2 + 0.03 * k
        bones[f"bar_{k}"] = {"scale": [(0, [0.6, 1, 1], None), (0.06, [1.2, 1, 1], O), (end, [0, 0.6, 0.6], I)],
                             "position": [(0, NOTHING, None), (end, away, O)]}
    return model, played(0.7, bones)


# --- Ralentissement ---------------------------------------------------------------------------------------------------

HOURGLASS = {"light": (150, 236, 255, 255), "plate": (62, 190, 240, 255), "shade": (36, 148, 214, 255),
             "dark": (22, 106, 178, 255), "glass": (206, 240, 255, 70), "rim": (232, 248, 255, 240),
             "sand": (84, 76, 146, 255), "sand_light": (142, 130, 204, 255)}


def plate(ctx):
    """The two gears of the hourglass: cyan, light on top, a darker heart."""
    if ctx.normal[1] > 0.5:
        return HOURGLASS["plate"] if 1 < ctx.i < ctx.w - 2 and 1 < ctx.j < ctx.h - 2 else HOURGLASS["light"]
    if ctx.normal[1] < -0.5:
        return HOURGLASS["dark"]
    return HOURGLASS["plate"] if abs(ctx.normal[2]) > 0.5 else HOURGLASS["shade"]


def glass(ctx):
    """Only its edges and where it narrows: the sand is seen through it."""
    if ctx.w < 3 or ctx.i in (0, ctx.w - 1):
        return HOURGLASS["rim"]
    edge = ctx.j in (0, ctx.h - 1) if abs(ctx.normal[1]) > 0.5 else abs(ctx.local[1] - 8.5) < 2
    return HOURGLASS["rim"] if edge else HOURGLASS["glass"]


def sand(ctx):
    return HOURGLASS["sand_light"] if ctx.normal[1] > 0.5 else HOURGLASS["sand"]


def slow_hourglass():
    """It spins as it appears, tips over on its side, then stands up at once as it strikes; the sand has run to its other
    end. Then it whitens and breaks up."""
    model, root, bones = start_of("slow_hourglass")
    middle = 8.5
    body = model.bone("hourglass", (0, middle, 0), parent=root)
    for y, teeth in ((2.5, 2.5), (12.5, 12.5)):
        glowing([model.cube(body, (-4, y, -4), (4, y + 2, 4), plate, name="plate")])
        # its teeth, two bars across it, a little thinner
        for turn in (0, 90):
            glowing([model.cube(body, (-5, y, -1), (5, y + 2, 1), plate, rotation=(0, turn, 0), origin=(0, y, 0),
                                inflate=-0.1 - turn / 900, name="teeth")])
    for y0, y1, wide in ((4.5, 7.5, 6), (7.5, 9.5, 2), (9.5, 12.5, 6)):
        glowing([model.cube(body, (-wide / 2, y0, -wide / 2), (wide / 2, y1, wide / 2), glass, name="glass")])
    for x, z in ((-3.5, -3.5), (3.5, 3.5)):
        glowing([model.cube(body, (x - 0.5, 4.5, z - 0.5), (x + 0.5, 12.5, z + 0.5), fam.solid((240, 252, 255, 250)),
                            inflate=-0.05, name="post")])
    # the point on top: a diamond
    point = fam.solid((232, 250, 255, 250))
    glowing([model.cube(body, (-1, 15, -1), (1, 17, 1), point, rotation=(0, 0, 45), name="point"),
             model.cube(body, (-0.5, 14.5, -0.5), (0.5, 18.5, 0.5), point, inflate=-0.1, name="point_tip")])
    # the sand: all of it in the top first, then all in the bottom
    top, bottom = (model.bone(n, (0, y, 0), parent=body) for n, y in (("sand_top", 9.5), ("sand_bottom", 4.5)))
    model.cube(top, (-2, 9.7, -2), (2, 11.7, 2), sand, name="sand_top")
    model.cube(bottom, (-2, 4.7, -2), (2, 6.7, 2), sand, name="sand_bottom")
    bones["sand_top"] = {"scale": [(0, [1, 1, 1], None), (0.65, [1, 1, 1], None), (1.15, [0.6, 0.02, 0.6], None)]}
    bones["sand_bottom"] = {"scale": [(0, [0.6, 0.02, 0.6], None), (0.65, [0.6, 0.02, 0.6], None), (1.15, [1, 1, 1], None)]}
    bones["hourglass"] = {
        "scale": [(0, [0.25] * 3, None), (0.12, [1.1] * 3, O), (0.2, [1] * 3, None), (0.55, [0.95] * 3, None),
                  (SHOT, [1.3] * 3, I), (0.72, [1] * 3, O), (1.2, [1] * 3, None), (1.3, [1.12, 1.12, 1.12], O),
                  (1.4, [0.2, 1.2, 0.2], I), (1.42, NOTHING, None)],
        "rotation": [(0, [0, 0, -300], None), (0.2, [0, 20, 0], O), (0.28, [0, 30, 0], None), (0.42, [0, 50, 100], S),
                     (0.55, [0, 60, 128], None), (SHOT, [0, 70, 360], I), (1.2, [0, 160, 360], None), (1.4, [0, 190, 360], None)],
        "position": [(0, NOTHING, None), (0.5, shift(0, -1.5, 0), S), (SHOT, shift(0, 2.5, 0), I), (0.74, NOTHING, O)]}
    # the sparks of the strike, then what it breaks up into
    for k in range(6):
        dx, dy, dz = toward(60 * k + 20, 12 + 20 * (k % 2))
        bone = model.bone(f"spark_{k}", (0, 3, 0), parent=root, rotation=aim((dx, dy, dz)))
        glowing([model.cube(bone, (-0.5, 2.5, -9), (0.5, 3.5, -5), fam.solid(WHITE if k % 2 else (150, 226, 255, 245)),
                            inflate=-0.15, name=f"spark_{k}")])
        bones[f"spark_{k}"] = {"scale": scale((SHOT, [1, 1, 0.3], None), (SHOT + 0.08, 1, O), (SHOT + 0.24, [0.2, 0.2, 0.8], I))
                               + [(SHOT + 0.242, NOTHING, None)],
                               "position": still(SHOT) + [(SHOT + 0.24, shift(6 * dx, 6 * dy, 6 * dz), O)]}
    rising_blocks(model, root, bones, (
        (-1.5, 3, 0, 3, 7, 1.3, 1.38, 1.42, 1.62, 6), (1.5, 7, 0, 3, 8, 1.3, 1.38, 1.44, 1.68, 9),
        (-1.5, 11, 0, 3, 5, 1.32, 1.4, 1.46, 1.72, 12), (1.5, 16, 0, 2, 4, 1.34, 1.42, 1.48, 1.76, 13),
        (-1.5, 17, 0, 2, 6, 1.36, 1.44, 1.5, 1.8, 12)), "piece")
    return model, played(1.8, bones)


# --- the dial on the ground -------------------------------------------------------------------------------------------

DIAL = 19
# the roman numerals of the quarters, drawn upright: up is away from the middle
NUMERALS = {0: ("X.X.I.I", ".X..I.I", "X.X.I.I"), 3: ("I.I.I", "I.I.I", "I.I.I"), 6: ("X.X.I", "X.X.I", ".X..I"),
            9: ("I.X.X", "I..X.", "I.X.X")}


def numerals():
    """The pixels (x, z) of the hours: the numeral of each quarter, a mark for the others."""
    cells = set()
    for hour, rows in NUMERALS.items():
        a = math.radians(30 * hour)
        out, along = (math.sin(a), -math.cos(a)), (math.cos(a), math.sin(a))
        for row, line in enumerate(rows):
            for k, c in enumerate(line):
                if c != ".":
                    r, t = 17.5 - row, k - (len(line) - 1) / 2
                    cells.add((round(out[0] * r + along[0] * t - 0.5), round(out[1] * r + along[1] * t - 0.5)))
    for hour in range(12):
        if hour % 3:
            a = math.radians(30 * hour)
            for r in (15.8, 16.8):
                cells.add((math.floor(math.sin(a) * r), math.floor(-math.cos(a) * r)))
    return cells


def star_line(x, z, points, skip, radius, thick):
    """Whether this is on the star drawn by joining every skip-th of these points of a circle."""
    for k in range(points):
        a, b = (math.radians(360 * n / points) for n in (k, k + skip))
        ax, az, bx, bz = (radius * f(c) for c in (a, b) for f in (math.sin, math.cos))
        dx, dz = bx - ax, bz - az
        t = max(0, min(1, ((x - ax) * dx + (z - az) * dz) / (dx * dx + dz * dz)))
        if math.hypot(x - ax - t * dx, z - az - t * dz) < thick:
            return True
    return False


def clock_dial():
    """Its hours and their ring turning slowly one way, its star the other, its two hands running backwards; a few blocks of
    light rising from its edge."""
    model, root, bones = start_of("clock_dial")
    hours_at = numerals()

    def hours(x, z):
        if (math.floor(x), math.floor(z)) in hours_at:
            return (246, 252, 255, 250)
        r = math.hypot(x, z)
        if 13.2 < r <= 14.4:
            return (214, 238, 255, 245)
        if 12 < r <= 13.2:
            return (104, 178, 250, 170)
        return CLEAR

    def star(x, z):
        r = math.hypot(x, z)
        if 4 < r <= 5.1 or r <= 11.6 and star_line(x, z, 8, 3, 11.4, 0.62):
            return (226, 242, 255, 240)
        if r <= 12:
            return (74, 190, 236, 84) if r > 4 else (130, 222, 246, 120)
        return CLEAR

    for name, paint, y, turn in (("hours", hours, 0.6, 1), ("star", star, 0.4, -1)):
        bone = model.bone(name, (0, y, 0), parent=root)
        glowing(ground(model, bone, DIAL if name == "hours" else 12, y, paint, name))
        bones[name] = {"scale": [(0, [0.1, 1, 0.1], None), (0.2, [1.08, 1, 1.08], O), (0.3, [1, 1, 1], S)],
                       "rotation": [(0, [0, turn * 120, 0], None), (0.3, NOTHING, O), (1.5, [0, turn * -50, 0], None)]}
    for name, long, y, way in (("minute", 11, 0.9, -540), ("hour", 7, 1.1, -120)):
        bone = model.bone(name, (0, y, 0), parent=root)
        wide = 1 if name == "minute" else 2
        glowing([model.cube(bone, (-wide / 2, y, -long), (wide / 2, y, 1), fam.solid((255, 255, 255, 250)), name=name)])
        bones[name] = {"scale": [(0, [1, 1, 0.1], None), (0.1, [1, 1, 0.1], None), (0.3, [1, 1, 1], O)],
                       "rotation": [(0, [0, wide * 35, 0], None), (1.2, [0, way + wide * 35, 0], O)]}
    for k in range(5):
        dx, _, dz = toward(72 * k + 25, 0)
        x, z = round(13 * dx, 1), round(13 * dz, 1)
        high = 5 + 2 * (k % 3)
        bone = model.bone(f"ray_{k}", (x, 0, z), parent=root)
        block(model, bone, x, 0, z, 1, high, 1, f"ray_{k}")
        start = 0.22 + 0.08 * k
        bones[f"ray_{k}"] = {"scale": scale((start, [1, 0.1, 1], None), (start + 0.16, 1, O), (start + 0.5, [1, 0.4, 1], None),
                                            (start + 0.66, 0, I)),
                             "position": still(start + 0.16) + [(start + 0.66, shift(0, 14, 0), I)]}
    return model, played(1.5, bones)


# --- Petrification ----------------------------------------------------------------------------------------------------

ICE = ((250, 255, 255, 255), (196, 246, 252, 255), (116, 226, 244, 255), (44, 196, 232, 255))
ICE_DEEP = (26, 118, 196, 255)
# the crystals around the target: their azimuth, how far their foot is, how they lean outwards, width, height, when they
# grow; the tallest behind and on its side, the small ones in front
CRYSTALS = ((150, 9, 26, 6, 21, 0.05), (215, 9, 20, 5, 16, 0.12), (100, 9, 32, 5, 14, 0.16), (285, 9, 28, 6, 18, 0.08),
            (250, 10, 46, 4, 12, 0.2), (60, 10, 44, 4, 11, 0.22), (20, 10, 34, 4, 9, 0.18), (330, 10, 40, 3, 10, 0.24))


def ice(foot, high, seed):
    """Ice: white at its foot, then cyan, deeper at its tip, one of its sides dark blue inside."""

    def paint(ctx):
        t = (ctx.local[1] - foot) / high + 0.1 * (noise(*fam.cell(ctx), seed) - 0.5)
        step = 0 if t < 0.25 else 1 if t < 0.5 else 2 if t < 0.78 else 3
        if ctx.face == "up":
            return ICE[2]
        if ctx.face in ("north", "south"):
            # a vein of deep blue up its middle
            if 0.12 < t < 0.6 and ctx.w > 3 and ctx.i == ctx.w // 2 + (ctx.j // 3) % 2:
                return ICE_DEEP
            return ICE[step]
        return mix(ICE[min(step + 1, 3)], ICE_DEEP, 0.2 if ctx.face == "east" else 0.36)

    return paint


def petrification_crystals():
    """A light on the ground, the crystals growing out of it around the target, whitening from their foot; they shatter as
    it strikes, their splinters flying off."""
    model, root, bones = start_of("petrification_crystals")
    glow = model.bone("glow", (0, 0.4, 0), parent=root)
    glowing(ground(model, glow, 15, 0.4, light_on_ground(15, (240, 255, 255, 225), (110, 226, 240, 110)), "glow"))
    bones["glow"] = {"scale": scale((0, [0.4, 1, 0.4], None), (0.2, 1, O), (SHOT, [1.05, 1, 1.05], None), (0.9, 0, I))}
    for k, (azimuth, out, lean, wide, high, start) in enumerate(CRYSTALS):
        dx, _, dz = toward(azimuth, 0)
        foot = (round(out * dx, 1), -1, round(out * dz, 1))
        # leaning away from the target: turned that way, then tilted
        bone = model.bone(f"crystal_{k}", foot, parent=root, rotation=(-lean, azimuth, 0))
        white = model.bone(f"white_{k}", foot, parent=bone)
        x, y, z = foot
        tip = max(2, round(high * 0.25))
        parts = [("", wide, y, y + high), ("_tip", wide - 2, y + high, y + high + tip)]
        if wide > 4:
            parts.append(("_point", wide - 4, y + high + tip, y + high + tip + 2))
        for part, w, y0, y1 in parts:
            frm, to = (x - w / 2, y0, z - w / 2), (x + w / 2, y1, z + w / 2)
            turned = {"rotation": (0, 20 + 25 * (k % 3), 0), "origin": foot}
            glowing([model.cube(bone, frm, to, ice(y, high + tip, k), name=f"crystal_{k}{part}", **turned),
                     model.cube(white, frm, to, light, inflate=0.2, name=f"white_{k}{part}", **turned)])
        grown = start + 0.22
        bones[f"crystal_{k}"] = {"scale": scale((start, [0.5, 0.05, 0.5], None), (start + 0.12, [0.95, 0.85, 0.95], O), (grown, 1, None),
                                                (SHOT, 1.04, None), (SHOT + 0.05, 0, I))}
        bones[f"white_{k}"] = {"scale": scale((0.4, [1, 0.02, 1], None), (0.58, 1, S))}
    for k in range(18):
        azimuth, elevation = 137.5 * k, 8 + 62 * noise(k, 2, 5)
        way = toward(azimuth, elevation)
        radius = 6 + 5 * noise(k, 7, 1)
        at = (round(radius * way[0], 1), round(5 + 18 * noise(k, 4, 9), 1), round(radius * way[2], 1))
        wide, long = (1, 2, 2)[k % 3], (3, 4, 5)[(k // 3) % 3]
        bone = model.bone(f"splinter_{k}", at, parent=root, rotation=aim(way))
        frm, to = (tuple(c + s * h for c, h in zip(at, (wide / 2, wide / 2, long / 2))) for s in (-1, 1))
        color = (WHITE, (196, 244, 252, 250), (110, 214, 240, 250))[k % 3]
        cube = model.cube(bone, frm, to, lambda ctx, color=color: color if ctx.normal[1] > -0.5 else mix(color, ICE_DEEP, 0.35),
                          name=f"splinter_{k}")
        glowing([cube])
        far = 10 + 10 * noise(k, 11, 2)
        end = 1.05 + 0.33 * noise(k, 1, 8)
        bones[f"splinter_{k}"] = {
            "scale": scale((SHOT, 0.6, None), (SHOT + 0.06, 1.15, O), (SHOT + (end - SHOT) * 0.5, 0.85, None), (end, 0, I)),
            "position": still(SHOT) + [(SHOT + 0.2, shift(*(0.75 * far * c for c in way)), O), (end, shift(*(far * c for c in way)), O)],
            "rotation": still(SHOT) + [(end, [0, 0, 120 if k % 2 else -120], None)]}
    return model, played(1.4, bones)


# --- the gears --------------------------------------------------------------------------------------------------------

def gear(model, bone, sides, radius, thick, deep, tooth, paint, name):
    """A hollow gear standing in the plane x-y, its middle at the origin: a ring of bars around it, this far (the middle of
    the bars), this thick and deep, a tooth (width, height) on the middle of each."""
    long = math.ceil(2 * (radius + thick / 2) * math.tan(math.pi / sides) - 0.3)
    cubes = []
    for k in range(sides):
        turn = {"rotation": (0, 0, 360 * k / sides), "origin": (0, 0, 0)}
        cubes.append(model.cube(bone, (-long / 2, radius - thick / 2, -deep / 2), (long / 2, radius + thick / 2, deep / 2),
                                paint, inflate=-0.04 * (k % 2), name=f"{name}_{k}", **turn))
        wide, high = tooth
        cubes.append(model.cube(bone, (-wide / 2, radius + thick / 2 - 0.5, -deep / 2), (wide / 2, radius + thick / 2 + high - 0.5, deep / 2),
                                paint, inflate=-0.1, name=f"{name}_tooth_{k}", **turn))
    glowing(cubes)
    return cubes


def metal(light_color, color, dark):
    """A gear seen from its sides: its two faces light, its edges darker."""

    def paint(ctx):
        if ctx.face in ("north", "south"):
            return light_color
        return color if ctx.face == "up" else dark

    return paint


def xelor_gear():
    """It grows as it starts turning, then slows down."""
    model, root, bones = start_of("xelor_gear")
    bone = model.bone("gear", (0, 0, 0), parent=root)
    gear(model, bone, 12, 5.5, 2, 2, (2, 2), metal((240, 247, 255, 240), (150, 196, 255, 235), (104, 160, 246, 235)), "gear")
    bones["gear"] = {"scale": [(0, [0.1] * 3, None), (0.16, [1.03] * 3, O), (0.24, [0.92] * 3, S)],
                     "rotation": [(0, NOTHING, None), (0.6, [0, 0, 150], O), (1.1, [0, 0, 200], None)]}
    return model, played(1.1, bones)


def telefrag_gear():
    """It rises from the feet to the chest as it turns."""
    model, root, bones = start_of("telefrag_gear")
    lift = model.bone("lift", (0, 0, 0), parent=root)
    bone = model.bone("gear", (0, 0, 0), parent=lift, rotation=(90, 0, 0))
    gear(model, bone, 10, 10, 2, 2, (4, 3), metal((255, 222, 112, 245), (226, 160, 52, 240), (176, 106, 24, 240)), "gear")
    bones["lift"] = {"position": [(0, shift(0, 3, 0), None), (0.7, shift(0, 19, 0), O)],
                     "scale": [(0, [0.5, 0.5, 0.5], None), (0.15, [1.08] * 3, O), (0.25, [1] * 3, S)],
                     "rotation": [(0, NOTHING, None), (1.0, [0, 300, 0], O)]}
    return model, played(1.0, bones)


# --- previews and export ----------------------------------------------------------------------------------------------

# name: (what makes it, texture width, width and height of its bounds in blocks and their middle up; of the preview:
# times, pixels per unit, azimuth, elevation)
EFFECTS = {
    "frostbite_box": (frostbite_box, 256, (3, 4, 1.5), (0.1, 0.22, 0.36, 0.56, 0.66, 0.78, 0.96, 1.2), 7, 150, 20),
    "time_jump": (time_jump, 64, (2.5, 4, 1.5), (0, 0.06, 0.14, 0.22, 0.32, 0.42, 0.52, 0.62), 9, 150, 18),
    "slow_hourglass": (slow_hourglass, 128, (3, 3, 0.75), (0.06, 0.2, 0.42, 0.55, 0.6, 0.75, 1.1, 1.5), 9, 150, 18),
    "clock_dial": (clock_dial, 256, (3, 2, 0.5), (0.06, 0.14, 0.3, 0.5, 0.7, 0.9, 1.15, 1.45), 8, 160, 40),
    "petrification_crystals": (petrification_crystals, 256, (4, 3.5, 1), (0.1, 0.25, 0.42, 0.52, 0.59, 0.68, 0.85, 1.1), 7,
                               155, 18),
    "xelor_gear": (xelor_gear, 64, (1.5, 1.5, 0), (0.04, 0.12, 0.24, 0.4, 0.6, 1.0), 16, 150, 18),
    "telefrag_gear": (telefrag_gear, 128, (2.5, 2, 0.75), (0.04, 0.12, 0.25, 0.4, 0.6, 0.9), 9, 150, 25),
}


def main():
    names = [a for a in sys.argv[1:] if a in EFFECTS]
    sys.argv = [a for a in sys.argv if a not in EFFECTS]
    args = fam.arguments()
    for name in names or EFFECTS:
        build, width, (wide, high, middle), *view = EFFECTS[name]
        model, animated = build()
        spell_fx.finish(args, model, {PLAY: animated}, name, width, (wide, high, (0, middle, 0)), (wide, high, middle),
                        preview(name, PLAY, *view))


if __name__ == "__main__":
    main()
