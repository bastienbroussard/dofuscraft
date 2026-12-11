"""
The effects of the spells of the mobs of the sewers of Astrub (strubian milirat, raeman, sickrat and kolerat, sewer
arachnee and tiny arachnee), after Dofus 3 (see dofus-tools/monstres/egouts_astrub: <mob>/fx_sorts, and
<mob>/sprites/poses for the effects drawn in the attack of their caster), played by a SpellFxEntity; the two
projectiles are idle, their middle at the origin, flying along -z:
- milirat_lance: the lance of strubian_milirat.py (Lancer de Lance), its point at -z; idle, it stays still: it also
  stays planted where it lands.
- lance_impact: its impact: white streaks and drops of water. Origin: the middle of the body hit.
- poisoned_air: the Air Empoisonne of the milirat (FX 1454 and 877): a white column, rings of pale green air spreading
  on the ground to 3 blocks (0.3 s), hoops of air rising, thin green smoke, pieces of cheese falling. Origin: the ground.
- ancestral_roblochon: the Roblochon ancestral of the raeman (FX 876): a giant roblochon falls from 7 blocks high,
  touches the ground at 0.5 s, melts in a puddle of cream spreading to 3.5 blocks (0.7 s), green fumes rising off it.
  Origin: the ground.
- emmental_rain: the Trou d'Emmental of the raeman (FX 877) on each rat: pieces of emmental raining around it, a violet
  halo rising. Origin: its feet.
- emmental_wheel: the emmental the kolerat jumps out of: falls, lands at 0.3 s, shakes, two eyes in its hole, bursts at
  0.8 s. Origin: the ground, its hole at -z.
- raeman_halo: the light of its staff (its AnimAttaque0, f4-14). Origin: the knob of the staff.
- nibble_snap: the Mordillage of the sickrat: a small bite. Origin: the middle of the body hit.
- chomp_snap: its Coup de dents: its green halo (its AnimAttaque0, f3-9), a big bite, orange sparks. Same origin.
- giant_mandibles: the Mandibules of the sewer arachnee (its AnimAttaque0, f7-17): two giant white jaws rising on the
  left and on the right, snapping shut at 0.3 s. Origin: the ground.
- brood_fireball: the Mere Porteuse of the sewer arachnee (its AnimAttaque1, f11): a ball of fire, a pale egg in it.
- brood_burst: its ball of fire blooming where it lands (f14-23). Origin: the ground.
- spider_egg: the egg the tiny arachnee comes out of, cracking open at 1.2 s. Origin: the ground.
- morstrubian_snap: the Morstrubien of the kolerat (its AnimAttaque0, f11-14): pale lightning, a wide bite. Origin: the
  middle of the body hit.
- hypnosis_rings: the Hypnose Brulante of the kolerat (its AnimAttaque2, f11-25): three rings leaving its eyes. Origin:
  between its eyes.
- burning_column: what it does to its target (FX 918): a blue glow on the ground, then at 0.9 s a column of orange and
  violet fire and its ring of dust. Origin: the ground.
- fire_whirl: the Mandibules Toxiques of the tiny arachnee (its AnimAttaque1, f10-20): a whirl of fire, three turns.
  Origin: its feet.
They are drawn at size 1 (1 block = 16 pixels).

Writes src/client/resources/assets/dofuscraft/geckolib/models/spell/<name>.geo.json, textures/entity/spell/<name>.png
and <name>_glowmask.png (the lance has none), geckolib/animations/spell/<name>.animation.json, and
<models folder>/<name>.bbmodel and .png (not overwritten without --force); previews in --preview <folder>, the parts
that glow drawn in full light.

Run with: python tools/models/sewers_spell_fx.py [names] [--models E:/Desktop/dofuscraft_models] [--preview <folder>]
[--no-export] [--force]: only the effects named, all of them without. Needs numpy and Pillow.
"""
import math
import sys

import numpy as np
from PIL import Image, ImageDraw

import gobball_family as fam
import model_kit as kit
import spell_fx
import strubian_milirat as milirat
from forest_spell_fx import (IDLE, NOTHING, PLAY, aim, bar, between, from_middle, jagged, light_ball, lump, preview,
                             scale, teeth, thrown, toward)
from gobball_family import CLEAR, I, O, S, mix, noise, rgb
from vilinsekt_spell_fx import cycle, glowing, shift, soft


# --- shared -----------------------------------------------------------------------------------------------------------

BLOCK = 16


def played(length, bones):
    return {"length": length, "loop": "hold", "bones": bones}


def start_of(name):
    """An effect: its model, its first bone and the channels of its animation, to be filled."""
    model = kit.Model(name)
    return model, model.bone("root", (0, 0, 0)), {}


def ground(model, bone, radius, y, paint, name):
    """A flat square on the ground, 2 radius wide, in four tiles so that it fits in the texture: paint(x, z)."""
    cubes = []
    for k, (x, z) in enumerate(((-radius, -radius), (0, -radius), (-radius, 0), (0, 0))):
        cubes.append(model.cube(bone, (x, y, z), (x + radius, y, z + radius),
                                lambda ctx: paint(ctx.model[0], ctx.model[2]), name=f"{name}_{k}"))
    return cubes


def side_width(radius, sides):
    return math.ceil(2 * radius * math.sin(math.pi / sides) - 0.05)


def hoop(model, bone, radius, y, height, sides, paint, name, arc=None):
    """A standing ring of vertical planes, its corners at this radius: paint(along, up), along counted from -z towards
    -x, in pixels; with arc, that many of its sides only."""
    width = side_width(radius, sides)
    near = radius * math.cos(math.pi / sides)
    cubes = []
    for k in range(arc or sides):
        def side(ctx, k=k):
            return paint(k * width + width / 2 - ctx.local[0], ctx.local[1] - y)

        cubes.append(model.cube(bone, (-width / 2, y, -near), (width / 2, y + height, -near), side,
                                rotation=(0, 360 * k / sides, 0), origin=(0, y, 0), name=f"{name}_{k}"))
    glowing(cubes)
    return cubes


def drawn(width, height, layers):
    """A small picture from polygons, the last over the others: [(color, [(x, up)...])...]; returns read(x, up)."""
    fine = 4
    pixels = {}
    for color, points in layers:
        image = Image.new("L", (width * fine, height * fine), 0)
        ImageDraw.Draw(image).polygon([(x * fine, (height - up) * fine) for x, up in points], fill=255)
        cover = np.asarray(image).reshape(height, fine, width, fine).mean((1, 3)) > 118
        for row, column in np.argwhere(cover):
            pixels[int(column), height - 1 - int(row)] = color
    return lambda x, up: pixels.get((int(math.floor(x)), int(math.floor(up))), CLEAR)


def star_planes(model, bone, half, paint, name, axes="xyz", at=(0, 0, 0)):
    """A light seen from every side: planes crossing at this point, one across each of these axes."""
    for axis in axes:
        reach = [half] * 3
        reach["xyz".index(axis)] = 0
        glowing([model.cube(bone, tuple(c - r for c, r in zip(at, reach)), tuple(c + r for c, r in zip(at, reach)),
                            paint, name=f"{name}_{axis}")])


def flash_star(radius, points, colors, seed=3):
    """A light with pointed rays: colors, its heart and its points."""

    def paint(ctx):
        across, up = from_middle(ctx)
        r = math.hypot(across, up)
        edge = radius * (0.42 + 0.58 * teeth(math.atan2(up, across), points, seed))
        return CLEAR if r > edge else colors[0] if r < edge * 0.62 else colors[1]

    return paint


def toss(model, parent, bones, name, at, velocity, start, end, shape, gravity=300, floor=None, tumble=None, fade=0.1):
    """Something small thrown from there at this velocity (pixels a second), made by shape(bone), falling, kept there
    once on the floor (the height of its middle then), shrinking away at the end. tumble: how it turns, pointing where
    it goes without."""
    bone = model.bone(name, at, parent=parent, rotation=(0, 0, 0) if tumble else aim(velocity))
    shape(bone)
    position, rotation, landed = thrown(velocity, gravity, start, end, None if floor is None else floor - at[1])
    landed = min(landed, end)
    if tumble:
        rotation = [(0, NOTHING, None), (start, NOTHING, None), (landed, list(tumble), None)]
    full = min(start + 0.04, end - 0.02)
    bones[name] = {"position": position, "rotation": rotation,
                   "scale": scale((start, 0.4, None), (full, 1, O), (max(end - fade, full + 0.01), 1, None),
                                  (end, 0, I))}
    return bone


WATER = {"light": (196, 232, 246, 240), "mid": (112, 178, 218, 235), "shade": (72, 134, 186, 235),
         "dark": (54, 104, 156, 235)}


def water_drop(model, at, size, name):
    """A drop of water flying along -z, its tail thin."""
    x, y, z = at

    def paint(ctx):
        if ctx.normal[1] > 0.5 or ctx.normal[2] < -0.5:
            return WATER["light"]
        return WATER["dark"] if ctx.normal[1] < -0.5 else WATER["mid"] if ctx.normal[0] < 0.5 else WATER["shade"]

    def shape(bone):
        h = size / 2
        glowing([model.cube(bone, (x - h, y - h, z - h), (x + h, y + h, z + h), paint, name=name),
                 model.cube(bone, (x - 0.5, y - 0.5, z + h), (x + 0.5, y + 0.5, z + h + 2), paint, name=f"{name}_tail")])

    return shape


# the emmental of FX 877, a little lighter: its top, its sides, its holes
EMMENTAL = {"top": rgb("#f0cc3a"), "high": rgb("#f8e070"), "side": rgb("#e4b02c"), "shade": rgb("#d89e20"),
            "dark": rgb("#b47e12"), "hole": rgb("#a06e0c"), "deep": rgb("#54360a")}


def emmental(seed, holes=0.1):
    """Its top bright yellow, its sides gold, a few holes of one pixel with a shadow over them."""

    def paint(ctx):
        n = noise(*fam.cell(ctx), seed)
        if ctx.normal[1] > 0.5:
            return EMMENTAL["side"] if n < holes else EMMENTAL["high"] if n > 0.85 else EMMENTAL["top"]
        if ctx.normal[1] < -0.5:
            return EMMENTAL["dark"]
        if n < holes:
            return EMMENTAL["hole"]
        return EMMENTAL["side"] if abs(ctx.normal[2]) > 0.5 else EMMENTAL["shade"]

    return paint


def wedge(model, bone, at, size, seed, name):
    """A piece of emmental, its point at -z, from the middle of its bottom: rows narrower and narrower."""
    x, y, z = at
    high = max(2, round(size * 0.6))
    width, back = size, z + size / 2
    while width > 0:
        model.cube(bone, (x - width / 2, y, back - (2 if width > 1 else 1)), (x + width / 2, y + high, back),
                   emmental(seed), name=name)
        back -= 2
        width -= 2


def fall(height, start, time, hop, drift=(0, 0)):
    """The keyframes of the position of something falling from this height to where it was made, in this time, hopping
    on this much and drifting aside; and when it is still."""
    keys = [(0, [0, height, 0], None)]
    if start > 0:
        keys.append((start, [0, height, 0], None))
    for k in range(1, 5):
        keys.append((round(start + time * k / 4, 4), [0, round(height * (1 - (k / 4) ** 2), 2), 0], None))
    t = start + time
    high = hop
    along = 0
    while high > 0.8:
        long = 0.19 * math.sqrt(high / 6)
        share = 0.7 if high == hop else 0.3
        for k in range(1, 5):
            f = k / 4
            x, z = (d * (along + share * f) for d in drift)
            keys.append((round(t + long * f, 4), [round(c, 2) for c in shift(x, 4 * high * f * (1 - f), z)], None))
        t += long
        along += share
        high *= 0.25
    return keys, t


# the smoke of FX 876 and 877, green, thin: see-through
FUME = {"high": (180, 200, 140, 82), "light": (160, 184, 122, 78), "mid": (140, 164, 106, 74),
        "shade": (120, 144, 92, 70), "dark": (102, 124, 80, 66)}
AIR = {"high": (204, 230, 206, 76), "light": (186, 216, 190, 72), "mid": (164, 200, 172, 68),
       "shade": (144, 182, 152, 64), "dark": (126, 164, 136, 60)}


def smoke(model, parent, bones, name, at, size, colors, start, end, rise, swell=1.4, turn=0):
    """A puff of see-through smoke swelling out of there, rising this far (x, y, z), thinning away."""
    bone = model.bone(name, at, parent=parent)
    paint = soft(colors, at[1], size * 0.75)
    lump(model, bone, at, size, round(size * 0.75), turn, paint, name)
    x, y, z = at
    for k, (dx, dy, dz) in enumerate(((0.45, 0.4, 0.2), (-0.4, -0.1, 0.35))):
        wide = size - 3 - k
        at_x, at_y, at_z = (round(c + size * d, 1) for c, d in zip(at, (dx, dy, dz)))
        model.cube(bone, (at_x - wide / 2, at_y, at_z - wide / 2), (at_x + wide / 2, at_y + wide - 1, at_z + wide / 2), paint,
                   rotation=(0, turn + 20, 0), name=f"{name}_side_{k}")
    glowing(bone.cubes)
    half = start + (end - start) * 0.45
    bones[name] = {
        "scale": scale((start, 0.25, None), (half, swell * 0.85, O), (start + (end - start) * 0.7, swell, None),
                       (end, 0, I)),
        "position": [(0, NOTHING, None), (start, NOTHING, None), (end, shift(*rise), None)],
        "rotation": [(0, NOTHING, None), (start, NOTHING, None), (end, [0, 60 if turn % 2 else -70, 0], None)]}


# --- the lance of the milirat -----------------------------------------------------------------------------------------

# half its length: 2.1 blocks in all, its shaft a little shorter than in the hand of the milirat
LANCE_HALF = 17


def milirat_lance():
    model, root, bones = start_of("milirat_lance")
    lance = model.bone("lance", (0, 0, 0), parent=root)
    for wide, tall, z0, z1, paint, name in (
            (1, 1, 2, LANCE_HALF, milirat.lit(milirat.SHAFT), "shaft"), (2, 2, -3, 3, milirat.grip, "grip"),
            (3, 4, -6, -3, milirat.ring, "ring"), (3, 5, -11, -6, milirat.blade, "blade"),
            (2, 3, -15, -11, milirat.blade, "blade"), (1, 1, -LANCE_HALF, -15, milirat.blade, "blade_tip")):
        model.cube(lance, (-wide / 2, -tall / 2, z0), (wide / 2, tall / 2, z1), paint, name=name)
    # still: it is also the lance left planted
    bones["lance"] = {"rotation": [(0, NOTHING, None)]}
    return model, {"length": 1.0, "loop": "loop", "bones": bones}


# --- its impact -------------------------------------------------------------------------------------------------------

def lance_impact():
    """A white flash where the lance goes in, white streaks shooting out of it, most of them thrown back, and a few
    drops of water falling."""
    model, root, bones = start_of("lance_impact")
    # on the side it comes from, out of the body
    flash = model.bone("flash", (0, 0, 5), parent=root, rotation=(0, 20, 0))
    star_planes(model, flash, 8, flash_star(8, 7, ((255, 255, 255, 245), (206, 230, 242, 215))), "flash", at=(0, 0, 5))
    bones["flash"] = {"scale": between((0, 0.4, None), (0.05, 1.15, O), (0.15, 0.5, I)),
                      "rotation": [(0, NOTHING, None), (0.15, [0, 0, 25], None)]}
    ways = [(0, 0, 1.0)] + [(180 + a, e, s) for a, e, s in ((-64, 6, 1.0), (-30, 42, 0.85), (24, 54, 0.95), (60, 16, 1.0),
                                                            (40, -28, 0.8), (-42, -34, 0.85))]
    for k, (azimuth, elevation, size) in enumerate(ways):
        way = toward(azimuth, elevation)
        streak = model.bone(f"streak_{k}", (0, 0, 0), parent=root, rotation=aim(way))
        bar(model, streak, -14, -8, (255, 255, 255, 245), f"streak_{k}", thin=-0.15)
        bar(model, streak, -8, -4, (220, 236, 244, 225), f"streak_{k}_tail", thin=0.2)
        start = 0.02 + 0.015 * (k % 3)
        bones[f"streak_{k}"] = {
            "scale": scale((start, [1, 1, 0.4], None), (start + 0.07, [size, size, size], O),
                           (start + 0.16, [0.8, 0.8, size], None), (start + 0.3, [0, 0, 0.9], I)),
            "position": [(0, NOTHING, None), (start, NOTHING, None),
                         (start + 0.3, shift(*(4 * size * c for c in way)), O)]}
    for k, (azimuth, up) in enumerate(((150, 62), (215, 74), (265, 46), (95, 50), (185, 40))):
        dx, _, dz = toward(azimuth, 0)
        at = (round(5 * dx, 1), 1, round(5 * dz, 1))
        toss(model, root, bones, f"drop_{k}", at, (26 * dx, up, 26 * dz), 0.03 + 0.01 * k, 0.44 + 0.01 * k,
             water_drop(model, at, 2 - (k % 2), f"drop_{k}"), gravity=340)
    return model, played(0.5, bones)


# --- the poisoned air of the milirat ----------------------------------------------------------------------------------

# its zone: 3 blocks around the lance
AIR_RADIUS = 3 * BLOCK
AIR_SPREAD = 0.3


def ripples(x, z):
    """The discs of 1454 (f10-12): rings of light one in another, pale green, the air between them barely seen."""
    r = math.hypot(x, z)
    for far, thick, color in ((AIR_RADIUS, 2.6, (206, 242, 216, 225)), (38, 1.8, (190, 230, 204, 190)),
                              (28, 1.8, (196, 234, 212, 180)), (18, 1.6, (214, 242, 228, 180))):
        if far - thick < r <= far:
            return color
        if far - thick - 2.5 < r <= far - thick:
            return color[:3] + (color[3] // 3,)
    return (196, 232, 206, 34) if r < AIR_RADIUS else CLEAR


def thin_ripples(x, z):
    """The same breaking up."""
    r, angle = math.hypot(x, z), math.atan2(z, x)
    for k, (far, thick) in enumerate(((AIR_RADIUS, 1.4), (39, 1.2), (30, 1.2))):
        if far - thick < r <= far and noise(int((angle + math.pi) * 3.5), k, 0, 5) > 0.35:
            return 200, 236, 212, 170 - 25 * k
    return CLEAR


def air_wall(height, colors, seed):
    """Air rolling on the ground: its top ragged, see-through."""

    def paint(along, up):
        top = height * (0.45 + 0.55 * noise(int(along // 3), seed, 0, 81)) * (0.8 + 0.2 * math.sin(along / 5))
        if up > top:
            return CLEAR
        return colors[0] if up < top * 0.4 else colors[1] if up < top * 0.75 else colors[2]

    return paint


def poisoned_air():
    """Like 1454: a white line falls and stands in a short column (f4-8), rings of air rise around it, widening (f7-12),
    the ripples run on the ground (f8-12) and thin out; like 877, pieces of cheese fall in it, green smoke rising."""
    model, root, bones = start_of("poisoned_air")

    def light(ctx):
        up = ctx.model[1] / 30
        return (255, 255, 255, int(235 * (1 - up) ** 0.7))

    column = model.bone("column", (0, 0, 0), parent=root)
    glowing([model.cube(column, (-1.5, 0, -1.5), (1.5, 30, 1.5), light, name="column")])
    foot = model.bone("foot", (0, 0, 0), parent=root)
    glowing([model.cube(foot, (-3, 0, -3), (3, 8, 3), lambda ctx: (236, 250, 242, int(170 - 17 * ctx.model[1])),
                        name="foot")])
    bones["column"] = {"scale": between((0, [0.5, 1.15, 0.5], None), (0.1, [1.1, 1, 1.1], O), (0.22, [1, 0.6, 1], S),
                                        (0.4, [0.4, 0, 0.4], I))}
    bones["foot"] = {"scale": between((0, [0.6, 0.6, 0.6], None), (0.1, [1.2, 1.1, 1.2], O), (0.45, [0.9, 0.05, 0.9], I))}

    ring = model.bone("ripples", (0, 0, 0), parent=root)
    glowing(ground(model, ring, AIR_RADIUS, 0.4, ripples, "ripples"))
    thin = model.bone("ripples_thin", (0, 0, 0), parent=root)
    glowing(ground(model, thin, AIR_RADIUS, 0.4, thin_ripples, "ripples_thin"))
    bones["ripples"] = {"scale": between((0, [0.12, 1, 0.12], None), (AIR_SPREAD, [1, 1, 1], O), (0.62, [1, 1, 1], None))}
    bones["ripples_thin"] = {"scale": between((0.622, [1, 1, 1], None), (0.95, [1, 1, 1], None))}

    pale = ((208, 238, 214, 130), (190, 226, 198, 105), (222, 244, 226, 80))
    for k, (radius, height, start, end) in enumerate(((AIR_RADIUS, 8, 0, AIR_SPREAD), (36, 6, 0.1, 0.42))):
        wall = model.bone(f"wall_{k}", (0, 0, 0), parent=root)
        hoop(model, wall, radius, 0, height, 16, air_wall(height, pale, 7 + k), f"wall_{k}")
        bones[f"wall_{k}"] = {
            "scale": scale((start, [0.12, 0.8, 0.12], None), (end, [1, 1, 1], O), (end + 0.14, [1, 0.8, 1], None),
                           (end + 0.42, [1, 0, 1], I)),
            "rotation": [(0, NOTHING, None), (end + 0.42, [0, 24 if k else -24, 0], None)]}

    # the rings of air around the column: (radius, height it goes to, start)
    for k, (radius, high, start) in enumerate(((13, 10, 0.06), (18, 19, 0.12), (11, 27, 0.18))):
        rise = model.bone(f"rise_{k}", (0, 0, 0), parent=root)
        hoop(model, rise, radius, 0, 2, 12, lambda along, up: (240, 252, 244, 200 if up > 1 else 130), f"rise_{k}")
        bones[f"rise_{k}"] = {
            "position": [(0, [0, 1, 0], None), (start, [0, 1, 0], None), (start + 0.5, [0, high, 0], O)],
            "scale": scale((start, [0.4, 1, 0.4], None), (start + 0.2, [1, 1.2, 1], O),
                           (start + 0.5, [1.35, 0.4, 1.35], None), (start + 0.56, [1.4, 0, 1.4], None))}

    for k in range(6):
        dx, _, dz = toward(60 * k + 25, 0)
        far = 13 + 15 * ((k * 2) % 3) / 2 + 3 * (k % 2)
        start = 0.16 + 0.07 * k
        smoke(model, root, bones, f"smoke_{k}", (round(far * dx, 1), 1, round(far * dz, 1)), 6 + k % 2, AIR, start,
              start + 0.8 + 0.06 * (k % 3), (3 * dx, 18 + 4 * (k % 3), 3 * dz), turn=35 * k)
    # (azimuth, how far it lands, size, start)
    for k, (azimuth, far, size, start) in enumerate(((20, 12, 5, 0.1), (140, 18, 5, 0.16), (255, 14, 7, 0.06),
                                                     (320, 25, 5, 0.24), (75, 25, 7, 0.2), (200, 27, 5, 0.3))):
        dx, _, dz = toward(azimuth, 0)
        at = (round(far * dx, 1), 0, round(far * dz, 1))
        cheese_falls(model, root, bones, k, at, size, start, 0.3, 38, 1.42 - 0.02 * k, (3 * dx, 3 * dz))
    return model, played(1.5, bones)


def cheese_falls(model, root, bones, k, at, size, start, time, height, end, drift, hop=6):
    """A piece of emmental falls there, hops, rolls over, stays a little and shrinks away."""
    x, y, z = at
    turn = 70 * k
    bone = model.bone(f"cheese_{k}", at, parent=root, rotation=(0, turn, 0))
    # it turns around its middle
    roll = model.bone(f"cheese_{k}_roll", (x, y + size * 0.3, z), parent=bone)
    wedge(model, roll, at, size, 30 + k, f"cheese_{k}")
    position, still = fall(height, start, time, hop, drift)
    side = 1 if k % 2 else -1
    bones[f"cheese_{k}"] = {
        "position": position,
        "scale": scale((start, 0.3, None), (start + 0.08, 1, O), (end - 0.14, 1, None), (end, 0, I))}
    bones[f"cheese_{k}_roll"] = {"rotation": [(0, [200 * side, 0, 130], None), (start, [200 * side, 0, 130], None),
                                              (start + time, [70 * side, 0, 30], None), (still, NOTHING, None)]}


# --- the ancestral roblochon of the raeman ----------------------------------------------------------------------------

ROBLOCHON_LANDS, ROBLOCHON_SPREAD = 0.5, 0.7
# its zone: 3.5 blocks; the cheese: 2.2 blocks wide, 0.75 high
ROBLOCHON_RADIUS = 56
CHEESE_HIGH = 12
# the rows of its round shape from its front to its back: (depth, width)
CHEESE_ROWS = ((4, 16), (4, 26), (4, 32), (12, 36), (4, 32), (4, 26), (4, 16))
# FX 876, its rind a little pinker: the rind, the moldy skin on its top, its heart
RIND = {"light": rgb("#e89a4a"), "mid": rgb("#da8238"), "shade": rgb("#c06a2a"), "dark": rgb("#96501e")}
SKIN = {"light": rgb("#f0cf82"), "mid": rgb("#e2b65e"), "mold": rgb("#b9b060"), "spot": rgb("#a2823c")}
HEART = {"light": rgb("#faecb8"), "mid": rgb("#f0d98e"), "hole": rgb("#c9a54e")}
CREAM = {"light": rgb("#f4e29a"), "mid": rgb("#e6cb6a"), "shade": rgb("#d0b04a"), "edge": rgb("#b3923a")}


def roblochon_paint(ctx):
    """Its rind in bands, its skin over it, spots of mold on it; the sides of the slice cut out of it, its heart."""
    x, y, z = ctx.model
    if ctx.normal[1] > 0.5:
        n = noise(int(math.floor(x / 2)), 0, int(math.floor(z / 2)), 91)
        if math.hypot(x, z) > 15.5:
            return RIND["light"] if n < 0.7 else RIND["mid"]
        moldy = math.hypot(x + 6, z - 4) < 6.5 + 2 * n
        return SKIN["mold"] if moldy else SKIN["spot"] if n > 0.93 else SKIN["light"] if n > 0.5 else SKIN["mid"]
    if ctx.normal[1] < -0.5:
        return RIND["dark"]
    if ctx.cube.params.get("cut") and x > 0 and (ctx.normal[2] * z < 0 or ctx.normal[0] > 0.5 and x < 17.9):
        if y > CHEESE_HIGH - 1:
            return SKIN["mid"]
        n = noise(int(x), int(y), int(z), 92)
        return HEART["hole"] if n > 0.84 else HEART["light"] if n > 0.4 else HEART["mid"]
    return RIND["light"] if y > 9 else RIND["mid"] if y > 5 else RIND["shade"] if y > 1 else RIND["dark"]


def puddle_edge(angle):
    """How far the puddle of 876 goes at this angle, as a share: arms with a round end, from 0.6 to 1."""
    best = 0.6 + 0.05 * math.sin(3 * angle + 0.6) + 0.03 * math.sin(7 * angle)
    for at, wide, far in ((0.35, 0.17, 1.0), (1.25, 0.13, 0.86), (2.05, 0.2, 0.98), (2.95, 0.14, 0.88), (3.75, 0.16, 1.0),
                          (4.6, 0.19, 0.92), (5.45, 0.13, 1.0)):
        off = abs((angle - at + math.pi) % (2 * math.pi) - math.pi) / wide
        if off < 1:
            best = max(best, 0.62 + (far - 0.62) * math.sqrt(1 - off * off))
    return best


# the holes in the puddle and the drops thrown off it: (x, z, radius)
PUDDLE_HOLES = ((27, 9, 3.2), (-25, 16, 3.8), (-12, -27, 3.4), (16, -24, 2.6), (8, 29, 3.0), (-33, -8, 2.6), (30, -12, 2.2),
                (-8, 35, 2.0), (38, 17, 1.8), (-38, -27, 2.0))
PUDDLE_DROPS = ((47, -20, 4), (13, 49, 3.4), (-50, 5, 3), (-22, -46, 3.6), (-29, 43, 3), (21, -48, 2.6))


def cream_puddle(x, z):
    """A thin puddle: an edge darker, shining streaks, holes in it, drops around it."""
    r, angle = math.hypot(x, z), math.atan2(z, x) % (2 * math.pi)
    for dx, dz, size in PUDDLE_DROPS:
        d = math.hypot(x - dx, z - dz)
        if d < size:
            return CREAM["edge"] if d > size - 1 else CREAM["light"] if x < dx and z < dz else CREAM["mid"]
    edge = puddle_edge(angle) * ROBLOCHON_RADIUS
    if r > edge:
        return CLEAR
    for dx, dz, size in PUDDLE_HOLES:
        d = math.hypot((x - dx) * 0.8, z - dz)
        if d < size:
            return CLEAR
        if d < size + 1:
            return CREAM["shade"]
    if r > edge - 1.3:
        return CREAM["edge"]
    if r > edge - 3:
        return CREAM["shade"]
    streak = noise(int(math.floor(x / 5)), int(math.floor(z / 2)), 0, 95)
    return CREAM["light"] if streak > 0.8 else CREAM["shade"] if streak < 0.1 else CREAM["mid"]


def ancestral_roblochon():
    """Like 876: the cheese falls, its image trailing over it (f0-2), squashes in its cream that bursts around it (f3),
    sinks in it slowly, puffs of green smoke rising off it (f3-18); all sinks in the ground (f20-29)."""
    model, root, bones = start_of("ancestral_roblochon")
    land = ROBLOCHON_LANDS

    puddle = model.bone("puddle", (0, 0, 0), parent=root)
    ground(model, puddle, ROBLOCHON_RADIUS, 0.5, cream_puddle, "puddle")
    bones["puddle"] = {"scale": scale((land, [0.25, 1, 0.25], None), (ROBLOCHON_SPREAD, [1, 1, 1], "easeOutCubic"),
                                      (1.75, [1, 1, 1], None), (2.1, [0.72, 1, 0.72], I), (2.36, [0, 1, 0], None))}
    # its shadow growing as it comes
    shadow = model.bone("shadow", (0, 0, 0), parent=root)
    glowing([model.cube(shadow, (-18, 0.3, -18), (18, 0.3, 18),
                        lambda ctx: (20, 16, 10, 105) if math.hypot(ctx.model[0], ctx.model[2]) < 18 else CLEAR,
                        name="shadow")])
    bones["shadow"] = {"scale": between((0, [0.3, 1, 0.3], None), (land, [1, 1, 1], I), (land + 0.05, [1, 1, 1], None))}

    cheese = model.bone("cheese", (0, 0, 0), parent=root)
    body = model.bone("cheese_body", (0, 0, 0), parent=cheese, rotation=(0, 35, 0))
    z = -18
    for k, (depth, width) in enumerate(CHEESE_ROWS):
        if k == 3:
            # the row in its middle, a slice cut out of its right side, wider and wider
            model.cube(body, (-18, 0, z), (2, CHEESE_HIGH, z + depth), roblochon_paint, name="cheese_middle", cut=True)
            for x0, x1, gap in ((2, 7, 2), (7, 12, 3), (12, 18, 5)):
                for z0, z1 in ((-6, -gap), (gap, 6)):
                    model.cube(body, (x0, 0, z0), (x1, CHEESE_HIGH, z1), roblochon_paint, name="cheese_cut", cut=True)
        else:
            model.cube(body, (-width / 2, 0, z), (width / 2, CHEESE_HIGH, z + depth), roblochon_paint, name=f"cheese_{k}")
        z += depth
    drops = [(round(land * k / 8, 4), [0, round(112 * (1 - (k / 8) ** 2), 2), 0], None) for k in range(9)]
    bones["cheese"] = {
        "position": drops,
        "scale": scale((0, 0.5, None), (0.08, 1, O), (land - 0.06, [0.96, 1.08, 0.96], None), (land, [1, 1, 1], None),
                       (land + 0.06, [1.2, 0.5, 1.2], O), (land + 0.15, [0.97, 1.08, 0.97], S),
                       (land + 0.25, [1.08, 0.82, 1.08], S), (1.2, [1.12, 0.6, 1.12], S), (1.8, [1.16, 0.28, 1.16], S),
                       (2.2, [0.9, 0.06, 0.9], S), (2.3, 0, None))}
    bones["cheese_body"] = {"rotation": [(0, [14, -40, 8], None), (land, NOTHING, None)]}
    # what trails over it as it falls
    trail = model.bone("trail", (0, CHEESE_HIGH, 0), parent=cheese)

    def streaks(along, up):
        lane = int(along // 2)
        high = 34 * (0.35 + 0.65 * noise(lane, 3, 0, 97))
        if noise(lane, 4, 0, 97) < 0.35 or up > high:
            return CLEAR
        return 236, 190, 110, int(150 * (1 - up / high) ** 0.8)

    hoop(model, trail, 15, CHEESE_HIGH, 34, 8, streaks, "trail")
    bones["trail"] = {"scale": between((0.06, [1, 0.3, 1], None), (0.3, [1, 1, 1], None), (land - 0.02, [0.9, 1, 0.9], None),
                                       (land + 0.06, [0.8, 0.05, 0.8], None))}

    # the cream bulging out at its foot
    for k in range(7):
        dx, _, dz = toward(360 * k / 7 + 12, 0)
        x, z = round(18 * dx, 1), round(18 * dz, 1)
        bulge = model.bone(f"bulge_{k}", (x, 0, z), parent=root)
        lump(model, bulge, (x, 0, z), 11 + k % 2, 3, 360 * k / 7 + 30, soft({**CREAM, "high": CREAM["light"],
                                                                             "dark": CREAM["edge"]}, -1, 5), f"bulge_{k}")
        away = shift(7 * dx, 0, 7 * dz)
        bones[f"bulge_{k}"] = {
            "position": [(0, shift(-8 * dx, 0, -8 * dz), None), (land, shift(-8 * dx, 0, -8 * dz), None),
                         (land + 0.14, NOTHING, O), (1.8, away, None)],
            "scale": scale((land, [0.6, 0.4, 0.6], None), (land + 0.12, [1.1, 1.6, 1.1], O), (1.0, [1.1, 1, 1.1], S),
                           (1.8, [1.2, 0.5, 1.2], None), (2.2 + 0.02 * (k % 3), 0, I))}
    for k in range(10):
        dx, _, dz = toward(36 * k + 10 * (k % 3), 0)
        size = 2 + k % 3
        at = (round(16 * dx, 1), 4, round(16 * dz, 1))
        fast = 32 + 12 * ((k * 2) % 3)
        toss(model, root, bones, f"splash_{k}", at, (fast * dx, 80 + 16 * (k % 3), fast * dz), land + 0.01,
             land + 0.75, cream_drop(model, at, size, f"splash_{k}"), gravity=330, floor=size / 2)
    for k in range(6):
        dx, _, dz = toward(137 * k, 0)
        start = land + 0.12 + 0.2 * k
        smoke(model, root, bones, f"fume_{k}", (round(8 * dx, 1), 8, round(8 * dz, 1)), 9 + (k * 2) % 4, FUME, start,
              min(start + 0.95, 2.38), (9 * dx - 4, 28 + 4 * (k % 3), 9 * dz), swell=1.5, turn=40 * k + k % 2)
    return model, played(2.4, bones)


def cream_drop(model, at, size, name):
    x, y, z = at

    def paint(ctx):
        return CREAM["light"] if ctx.normal[1] > 0.5 else CREAM["shade"] if ctx.normal[1] < -0.5 else CREAM["mid"]

    def shape(bone):
        h = size / 2
        model.cube(bone, (x - h, y - h, z - h), (x + h, y + h, z + h), paint, name=name)
        model.cube(bone, (x - h + 0.5, y - h + 0.5, z + h), (x + h - 0.5, y + h - 0.5, z + h + 2), paint,
                   name=f"{name}_tail")

    return shape


# --- the rain of emmental ---------------------------------------------------------------------------------------------

# the halo of the raeman (its AnimAttaque0, f4-14), from its heart outwards: pink violet, then blue violet
HALO = {"core": (246, 168, 250, 240), "heart": (214, 108, 214, 150), "glow": (158, 72, 156, 72), "ring": (150, 108, 200, 190),
        "edge": (104, 84, 186, 110), "spark": (228, 170, 246, 240)}


def emmental_rain():
    """Like 877 around one rat: pieces of emmental falling around it, hopping, rolling over, while two rings of violet
    light rise around it."""
    model, root, bones = start_of("emmental_rain")
    for k, (azimuth, far, size, start) in enumerate(((15, 12, 5, 0.0), (190, 13, 7, 0.05), (95, 14, 5, 0.14), (285, 12, 5, 0.2),
                                                     (235, 18, 5, 0.3), (50, 17, 7, 0.34), (330, 17, 5, 0.42),
                                                     (140, 17, 5, 0.5))):
        dx, _, dz = toward(azimuth, 0)
        at = (round(far * dx, 1), 0, round(far * dz, 1))
        cheese_falls(model, root, bones, k, at, size, start, 0.32, 40, 1.26 + 0.015 * k, (3 * dx, 3 * dz))
    for k, (start, radius) in enumerate(((0.02, 12), (0.3, 14))):
        halo = model.bone(f"halo_{k}", (0, 0, 0), parent=root)
        hoop(model, halo, radius, 0, 5, 12, halo_side, f"halo_{k}")
        bones[f"halo_{k}"] = {
            "position": [(0, [0, 1, 0], None), (start, [0, 1, 0], None), (start + 0.85, [0, 26, 0], None)],
            "scale": scale((start, [0.6, 0.5, 0.6], None), (start + 0.2, [1.05, 1.2, 1.05], O),
                           (start + 0.6, [1, 0.9, 1], None), (start + 0.85, [0.7, 0.2, 0.7], I), (start + 0.9, 0, None)),
            "rotation": [(0, NOTHING, None), (start + 0.85, [0, 40, 0], None)]}
    disc = model.bone("disc", (0, 0, 0), parent=root)
    glowing([model.cube(disc, (-13, 0.5, -13), (13, 0.5, 13), halo_disc, name="disc")])
    bones["disc"] = {"scale": between((0, [0.3, 1, 0.3], None), (0.18, [1, 1, 1], O), (0.45, [1.1, 1, 1.1], None),
                                      (0.8, [0.1, 1, 0.1], I))}
    for k in range(5):
        dx, _, dz = toward(72 * k + 30, 0)
        violet_spark(model, root, bones, f"spark_{k}", (round(11 * dx, 1), 4, round(11 * dz, 1)), 0.15 + 0.12 * k, 0.5,
                     (0, 22, 0))
    return model, played(1.4, bones)


def halo_side(along, up):
    """A band of violet light, its middle bright, its edges blue violet."""
    return HALO["ring"] if 1 < up < 4 and not 2 <= up < 3 else HALO["spark"][:3] + (205,) if 2 <= up < 3 else HALO["edge"]


def halo_disc(ctx):
    r = math.hypot(ctx.model[0], ctx.model[2])
    if 10.5 < r < 13:
        return HALO["ring"] if 11.2 < r < 12.4 else HALO["edge"]
    return HALO["glow"] if r < 8.5 else CLEAR


def violet_spark(model, root, bones, name, at, start, time, away):
    x, y, z = at
    bone = model.bone(name, at, parent=root, rotation=(45, 0, 45))
    glowing([model.cube(bone, (x - 1, y - 1, z - 1), (x + 1, y + 1, z + 1), fam.solid(HALO["spark"]), inflate=-0.2,
                        name=name)])
    bones[name] = {"scale": scale((start, 0.2, None), (start + 0.1, 1.1, O), (start + time * 0.6, 0.7, None),
                                  (start + time, 0, I)),
                   "position": [(0, NOTHING, None), (start, NOTHING, None), (start + time, shift(*away), O)],
                   "rotation": [(0, NOTHING, None), (start + time, [90, 120, 0], None)]}


# --- the emmental of the kolerat --------------------------------------------------------------------------------------

WHEEL_LANDS, WHEEL_BURSTS = 0.3, 0.8
WHEEL_HIGH = 13
# its hole, at the front: from -4 to 4, from 2 to 10 up, 7 pixels deep
HOLE = (4, 2, 10, -2)


def wheel_paint(ctx):
    """The emmental, big holes in it, dark inside the one at its front."""
    x, y, z = ctx.model
    wide, low, high, deep = HOLE
    if z < deep + 0.01 and abs(x) < wide + 0.01 and low - 0.01 < y < high + 0.01 and (
            abs(ctx.normal[2]) < 0.5 or z > deep - 0.5):
        depth = (z + 9) / 7
        return mix(EMMENTAL["hole"], rgb("#2e1a06"), 0.35 + 0.75 * depth)
    side, up = (x, y) if abs(ctx.normal[2]) > 0.5 else (z, y) if abs(ctx.normal[0]) > 0.5 else (x, z)
    for k, (a, b, r) in enumerate(WHEEL_HOLES["up" if ctx.normal[1] > 0.5 else "side"]):
        d = math.hypot(side - a, up - b)
        if d < r:
            return EMMENTAL["hole"] if up > b - r * 0.3 or ctx.normal[1] > 0.5 else EMMENTAL["dark"]
    if ctx.normal[1] > 0.5:
        return EMMENTAL["high"] if noise(int(x), 0, int(z), 98) > 0.85 else EMMENTAL["top"]
    if ctx.normal[1] < -0.5:
        return EMMENTAL["dark"]
    if ctx.normal[2] < -0.5 and max(abs(x) - wide, low - y, y - high) < 1:
        return EMMENTAL["high"]
    return EMMENTAL["top"] if y > WHEEL_HIGH - 1 else EMMENTAL["side"] if y > 3 else EMMENTAL["shade"]


WHEEL_HOLES = {"up": ((-5, 1, 1.9), (3, 4, 1.4), (4.5, -4, 1.6), (-2, -5, 1.1)),
               "side": ((-6.5, 8, 1.6), (6, 4.5, 1.8), (1, 9.5, 1.3), (-2, 3.5, 1.5), (7, 10, 1.1))}


def emmental_wheel():
    """A thick emmental pops down, squashes, shakes more and more, two eyes moving in its hole, then bursts in pieces
    that fly and fall back."""
    model, root, bones = start_of("emmental_wheel")
    wheel = model.bone("wheel", (0, 0, 0), parent=root)
    wide, low, high, deep = HOLE
    for z0, z1, half in ((-9, -7, 6), (-7, -4, 8), (-4, deep, 9)):
        for x0, y0, x1, y1 in ((-half, 0, -wide, WHEEL_HIGH), (wide, 0, half, WHEEL_HIGH), (-wide, 0, wide, low),
                               (-wide, high, wide, WHEEL_HIGH)):
            model.cube(wheel, (x0, y0, z0), (x1, y1, z1), wheel_paint, name="wheel_front")
    for z0, z1, half in ((deep, 4, 9), (4, 7, 8), (7, 9, 6)):
        model.cube(wheel, (-half, 0, z0), (half, WHEEL_HIGH, z1), wheel_paint, name="wheel")
    land, burst = WHEEL_LANDS, WHEEL_BURSTS
    shakes = [(0, [12, 0, 6], None), (land, NOTHING, None), (0.4, NOTHING, None)]
    hops = [(round(land * k / 6, 4), [0, round(24 * (1 - (k / 6) ** 2), 2), 0], None) for k in range(7)] + \
           [(0.4, NOTHING, None)]
    for k in range(8):
        t = round(0.4 + 0.05 * (k + 0.5), 4)
        much = 3 + 1.1 * k
        side = 1 if k % 2 else -1
        shakes.append((t, [much * 0.4 * (-1 if k % 4 < 2 else 1), side * much * 0.6, side * much], None))
        hops += [(t, [side * 0.6, 0.25 * k if k % 2 else 0, 0], None)]
    bones["wheel"] = {
        "position": hops, "rotation": shakes,
        "scale": between((0, 0.4, None), (0.06, 1, O), (land, [0.96, 1.06, 0.96], None), (land + 0.05, [1.18, 0.72, 1.18], O),
                         (land + 0.1, [0.97, 1.05, 0.97], S), (0.74, [1, 1, 1], None), (burst, [1.16, 1.14, 1.16], I))}
    eyes = model.bone("eyes", (0, 6, -4), parent=wheel)
    glowing([model.cube(eyes, (x - 1, 5, -4), (x + 1, 7, -3), lambda ctx: rgb("#2a1404") if abs(ctx.local[0]) < 1.6 and
                        ctx.local[1] < 6 else rgb("#f4c23c"), name="eye") for x in (-2, 2)])
    bones["eyes"] = {
        "scale": between((0.42, [1, 0.1, 1], None), (0.47, 1, None), (0.6, 1, None), (0.62, [1, 0.1, 1], None), (0.65, 1, None),
                         (burst - 0.01, 1.1, None)),
        "position": [(0, [1.5, 0, 0], None), (0.45, [1.5, 0, 0], None), (0.52, [-1.2, 0.5, 0], S), (0.6, [1, 0, 0], S),
                     (0.7, [-0.5, 1, 0], S), (burst, [0, 0.5, -3], I)]}

    flash = model.bone("flash", (0, 7, 0), parent=root, rotation=(0, 20, 0))
    star_planes(model, flash, 14, flash_star(14, 10, ((255, 250, 222, 235), (250, 226, 136, 200)), 5), "flash",
                at=(0, 7, 0))
    bones["flash"] = {"scale": between((burst, 0.5, None), (burst + 0.05, 1.1, O), (burst + 0.12, 0.5, I))}
    for k in range(11):
        dx, _, dz = toward(360 * k / 11 + 12, 0)
        size = (6, 4, 5, 3)[k % 4]
        at = (round(6 * dx, 1), 4 + 3 * (k % 3), round(6 * dz, 1))
        fast = 24 + 8 * ((k * 2) % 3)

        def piece(bone, at=at, size=size, k=k):
            x, y, z = at
            w, h, d = size, max(2, size - 1 - k % 2), max(2, size - k % 2)
            model.cube(bone, (x - w / 2, y - h / 2, z - d / 2), (x + w / 2, y + h / 2, z + d / 2), emmental(50 + k, 0.16),
                       name=f"piece_{k}")

        turn = 1 if k % 2 else -1
        toss(model, root, bones, f"piece_{k}", at, (fast * dx, 78 + 20 * ((k * 2) % 3), fast * dz), burst,
             1.5 + 0.02 * (k % 5), piece, gravity=330, floor=max(2, size - 1 - k % 2) / 2, tumble=(270 * turn, 90, 180 * turn),
             fade=0.16)
        bones[f"piece_{k}"]["scale"] = scale((burst, 0.9, None), (1.36, 1, None), (1.5 + 0.02 * (k % 5), 0, I))
    return model, played(1.65, bones)


# --- the halo of the staff of the raeman ------------------------------------------------------------------------------

def light_box(model, bone, size, color, name, edge=None):
    """A cube of light around the middle, a pixel of its edges left out so that it is round."""
    h = size / 2

    def paint(ctx):
        off = sorted(abs(c) for c in ctx.local)
        return CLEAR if off[1] > h - 1 and size > 4 else color

    glowing([model.cube(bone, (-h, -h, -h), (h, h, h), paint, name=name)])


def raeman_halo():
    """Like its AnimAttaque0: a pink violet light swells at once (f4-5), a ring around it, then both shrink and fade
    (f6-14), a few sparks leaving them."""
    model, root, bones = start_of("raeman_halo")
    core = model.bone("core", (0, 0, 0), parent=root)
    light_ball(model, core, 4, (0, 0, 0), HALO["core"], "core")
    heart = model.bone("heart", (0, 0, 0), parent=root)
    light_box(model, heart, 7, HALO["heart"], "heart")
    glow = model.bone("glow", (0, 0, 0), parent=root)
    light_box(model, glow, 11, HALO["glow"], "glow")
    for name, big, gone in (("core", 1.3, 0.8), ("heart", 1.15, 0.68), ("glow", 1.1, 0.56)):
        bones[name] = {"scale": scale((0, 0.2, None), (0.08, big, O), (0.3, big * 0.85, S), (gone, 0, I)),
                       "rotation": [(0, NOTHING, None), (gone, [0, 45, 0], None)]}
    # a ring standing both ways: seen round from every side
    ring = model.bone("ring", (0, 0, 0), parent=root)

    def halo_ring(ctx):
        across, up = from_middle(ctx)
        r = math.hypot(across, up)
        return HALO["ring"] if 7 < r <= 8 else HALO["edge"] if 6 < r <= 9 else CLEAR

    star_planes(model, ring, 9, halo_ring, "ring", axes="xz")
    bones["ring"] = {"scale": scale((0, 0.3, None), (0.1, 1.05, O), (0.4, 0.9, S), (0.82, 0.3, None), (0.9, 0, None)),
                     "rotation": [(0, NOTHING, None), (0.9, [0, 100, 0], None)]}
    for k in range(6):
        way = toward(60 * k + 20, (25, -20, 50)[k % 3])
        violet_spark(model, root, bones, f"spark_{k}", tuple(round(4 * c, 1) for c in way), 0.08 + 0.07 * k, 0.45,
                     tuple(5 * c + (5 if i == 1 else 0) for i, c in enumerate(way)))
    return model, played(0.95, bones)


# --- the bites --------------------------------------------------------------------------------------------------------

WHITE_TOOTH = {"light": (255, 255, 252, 250), "mid": (234, 238, 238, 245), "shade": (186, 196, 202, 240)}
CREAM_TOOTH = {"light": (255, 252, 232, 250), "mid": (246, 238, 206, 245), "shade": (222, 208, 166, 240)}


def dimmed(colors):
    """The same teeth in the shade: those of the lower row, so that the rows are told apart once closed."""
    return {key: mix(color, (110, 116, 124, color[3]), 0.22) for key, color in colors.items()}


def tooth(model, bone, at, width, length, way, turn, colors, name, deep=2):
    """A tooth, the middle of its root at this point, going up (way 1) or down (-1), turned around: its root, then its
    point, a pixel narrower on each side."""
    x, y, z = at
    root = max(1, math.ceil(length * 0.55))

    def paint(ctx):
        if abs(ctx.normal[1]) > 0.5:
            return colors["shade"]
        across = ctx.local[0] - x
        if abs(ctx.local[1] - y) < 1 and length > 2 or ctx.face in ("east", "west") or across > width / 2 - 1 and width > 1:
            return colors["shade"]
        return colors["light"]

    parts = [(width, deep, 0, root)]
    if length > root:
        parts.append((max(1, width - 2), max(1, deep - 1), root, length))
    for w, d, y0, y1 in parts:
        glowing([model.cube(bone, (x - w / 2, y + way * y0, z - d / 2), (x + w / 2, y + way * y1, z + d / 2), paint,
                            rotation=(0, turn, 0), origin=(x, y, z), inflate=-0.1, name=name)])


def jaw(model, parent, bones, name, way, teeth_row, shut, keys, colors):
    """A row of teeth going up or down, their roots `shut` away from the line where the rows meet once closed, its
    teeth (azimuth from the side the blow comes from, distance, width, length); keys: (time, how far open, size,
    easing)."""
    bone = model.bone(name, (0, 0, 0), parent=parent)
    for k, (azimuth, far, width, length) in enumerate(teeth_row):
        dx, _, dz = toward(180 + azimuth, 0)
        tooth(model, bone, (round(far * dx, 2), -way * shut, round(far * dz, 2)), width, length, way, 180 + azimuth,
              colors if way < 0 else dimmed(colors), f"{name}_{k}")
    bones[name] = {"position": [(t, [0, round(-way * gape, 2), 0], e) for t, gape, _, e in keys],
                   "scale": scale(*((t, size, e) for t, _, size, e in keys))}


def nibble_snap():
    """Two short rows of teeth, their incisors longer, close once, quickly, on the side the blow comes from; a few blue
    drops fall."""
    model, root, bones = start_of("nibble_snap")
    # nearly flat: (across, out, width, length)
    row = [(-4, 5.2, 2, 2), (-2, 6, 2, 2), (0, 6.4, 2, 4), (2, 6, 2, 4), (4, 5.2, 2, 2)]
    for name, way, aside in (("upper", -1, 0), ("lower", 1, 1)):
        teeth_row = [(math.degrees(math.atan2(x + aside, z - aside)), math.hypot(x, z - aside), w, h) for x, z, w, h in row]
        jaw(model, root, bones, name, way, teeth_row, 2,
            ((0, 3.5, 0.7, None), (0.04, 4, 1, O), (0.12, 0, 1, I), (0.2, 0.2, 1, None), (0.24, 0, 1, None),
             (0.32, 0.6, 0.9, None), (0.37, 0.6, 0, I)), WHITE_TOOTH)
    for k, (azimuth, up) in enumerate(((150, 44), (205, 58), (235, 36))):
        dx, _, dz = toward(azimuth, 0)
        at = (round(5 * dx, 1), 0, round(7 * dz, 1))
        toss(model, root, bones, f"drop_{k}", at, (18 * dx, up, 18 * dz), 0.12 + 0.01 * k, 0.38,
             water_drop(model, at, 1, f"drop_{k}"), gravity=330, fade=0.08)
    return model, played(0.4, bones)


# the green light the sickrat runs in (its AnimAttaque0, f3-9): brighter at its front, low
SWOOSH = (198, 222, 138)
FIRE_SPARK = ((255, 214, 96, 245), (255, 166, 52, 240), (240, 112, 40, 235))


# its shape along the blow: (from, to, how wide, how bright)
HALO_PARTS = ((-11, -9, 8, 125), (-9, -2, 12, 105), (-2, 4, 10, 80), (4, 9, 7, 58), (9, 14, 3, 40))


def green_halo(model, bone):
    """A long drop of light lying along the blow, its front round and bright, its tail fading."""
    for z0, z1, wide, bright in HALO_PARTS:
        def paint(ctx, z0=z0, bright=bright):
            if abs(ctx.normal[2]) > 0.5:
                return SWOOSH + (bright,) if ctx.normal[2] < 0 and z0 < -2 else CLEAR
            return SWOOSH + (bright + (16 if ctx.normal[1] > 0.5 else 0),)

        glowing([model.cube(bone, (-wide / 2, -wide / 2, z0), (wide / 2, wide / 2, z1), paint, name="halo")])


def chomp_snap():
    """Like its AnimAttaque0: the green halo it runs in strikes through (f3-7), its long incisors close on it, sparks of
    fire flying out."""
    model, root, bones = start_of("chomp_snap")
    halo = model.bone("halo", (0, 0, -8), parent=root, rotation=(-10, 0, 0))
    green_halo(model, halo)
    bones["halo"] = {
        "scale": between((0, [0.5, 0.5, 0.7], None), (0.07, [1, 1, 1], O), (0.18, [1.05, 1.05, 0.8], None),
                         (0.36, [0.9, 0.9, 0.05], I)),
        "position": [(0, [0, 2, 4], None), (0.07, NOTHING, O)]}
    sides = [(a * s, 8.5, 2, h) for a, h in ((32, 4), (58, 5), (84, 4), (108, 3)) for s in (-1, 1)]
    upper = [(-10, 9, 3, 7), (10, 9, 3, 7)] + sides
    lower = [(-9, 8, 3, 6), (9, 8, 3, 6)] + [(a * 0.93, 8, 2, h) for a, _, _, h in sides]
    for name, way, row in (("upper", -1, upper), ("lower", 1, lower)):
        jaw(model, root, bones, name, way, row, 4,
            ((0.02, 4, 0.6, None), (0.08, 5.5, 1, O), (0.18, -0.5, 1, I), (0.22, 0.4, 1.04, None), (0.26, 0, 1, None),
             (0.42, 0, 1, None), (0.54, 1.5, 0, I)), WHITE_TOOTH)
    for k in range(9):
        way = toward(40 * k + 12, (30, -8, 52)[k % 3])
        at = tuple(round(7 * c, 1) for c in way)
        fast = 34 + 8 * (k % 3)

        def spark(bone, at=at, k=k):
            x, y, z = at
            glowing([model.cube(bone, (x - 0.5, y - 0.5, z - 2), (x + 0.5, y + 0.5, z + 2), fam.solid(FIRE_SPARK[k % 3]),
                                inflate=0 if k % 2 else -0.15, name=f"spark_{k}")])

        toss(model, root, bones, f"spark_{k}", at, tuple(fast * c for c in way), 0.17 + 0.01 * (k % 3),
             0.44 + 0.03 * (k % 4), spark, gravity=160, fade=0.14)
    return model, played(0.6, bones)


# --- the giant mandibles of the sewer arachnee ------------------------------------------------------------------------

MANDIBLES_SHUT = 0.3
# the jaws of AnimAttaque0 (f7-17), white and grey, see-through a little, their teeth cream
JAW = {"streak": (255, 255, 255, 250), "light": (226, 228, 232, 240), "mid": (204, 208, 214, 240),
       "shade": (170, 176, 186, 240), "edge": (140, 148, 160, 240)}
# the arc of a jaw: where its middle is, its radius; (angle along it, 180 at its middle, its thickness, its depth)
JAW_MIDDLE, JAW_RADIUS = (3.5, 12), 13
JAW_PARTS = ((117, 2, 4), (138, 4, 6), (159, 5, 7), (180, 6, 8), (201, 5, 7), (222, 4, 6), (243, 2, 4))


def jaw_paint(ctx):
    """White streaks along it, its outer side darker, like in Dofus."""
    c = ctx.cube
    out = c.to[0] - ctx.local[0]
    if abs(ctx.normal[2]) > 0.5:
        wide = c.to[0] - c.frm[0]
        return JAW["edge"] if ctx.local[0] - c.frm[0] < 1 and wide > 2 else JAW["streak"] if wide / 3 < out < wide * 2 / 3 else \
            JAW["light"]
    across = abs(ctx.local[2])
    if ctx.face == "west":
        return JAW["streak"] if across < 1 else JAW["mid"] if across < 2.6 else JAW["shade"]
    return JAW["light"] if ctx.face == "up" else JAW["shade"] if ctx.face == "down" else JAW["mid"]


def giant_mandibles():
    """Two jaws, each a crescent with two big teeth, rise out of the ground open, snap shut on the target (f11) in a
    burst of white splinters, tremble, then sink and are gone."""
    model, root, bones = start_of("giant_mandibles")
    shut = MANDIBLES_SHUT
    (cx, cy), r = JAW_MIDDLE, JAW_RADIUS
    for name, side in (("left", -1), ("right", 1)):
        # both are built as the left one, the right one turned half around
        hold = model.bone(f"side_{name}", (0, 0, 0), parent=root, rotation=(0, 12 if side < 0 else 192, 0))
        bone = model.bone(f"jaw_{name}", (-3, 0, 0), parent=hold)
        for angle, thick, deep in JAW_PARTS:
            a = math.radians(angle)
            x, y = cx + r * math.cos(a), cy + r * math.sin(a)
            glowing([model.cube(bone, (x - thick / 2, y - 3, -deep / 2), (x + thick / 2, y + 3, deep / 2), jaw_paint,
                                rotation=(0, 0, angle - 180), name=f"jaw_{name}_{angle}")])
        for k, angle in enumerate((146, 205) if side < 0 else (158, 217)):
            a = math.radians(angle)
            x, y = cx + (r - 2) * math.cos(a), cy + (r - 2) * math.sin(a)
            for x0, x1, half in ((0, 3, 2.5), (3, 6, 1.5), (6, 8, 0.5)):
                glowing([model.cube(bone, (x + x0, y - half, -half), (x + x1, y + half, half),
                                    lambda ctx: CREAM_TOOTH["light"] if ctx.normal[1] > 0.3 else CREAM_TOOTH["shade"]
                                    if ctx.normal[1] < -0.3 else CREAM_TOOTH["mid"],
                                    rotation=(0, 0, (angle - 180) * 0.5), origin=(x, y, 0), name=f"tooth_{name}_{k}")])
        # leaning out around its foot: shut when straight
        bones[f"jaw_{name}"] = {
            "rotation": [(0, [0, 0, 18], None), (0.1, [0, 0, 34], O), (0.2, [0, 0, 38], S), (shut, [0, 0, -3], I),
                         (0.34, [0, 0, 3], None), (0.38, [0, 0, -1], None), (0.44, [0, 0, 1], None), (0.5, NOTHING, None),
                         (0.64, NOTHING, None), (0.84, [0, 0, 12], I)],
            "position": [(0, [0, -20, 0], None), (0.1, shift(-4, 1, 0), O), (0.2, shift(-4, 0, 0), S), (shut, NOTHING, I),
                         (0.64, NOTHING, None), (0.84, [0, -18, 0], I)],
            "scale": scale((0, 0.5, None), (0.1, 1, O), (0.66, 1, None), (0.84, [0.5, 0.2, 0.5], I), (0.86, 0, None))}

    for k in range(8):
        azimuth = 45 * k + 14
        way = toward(azimuth, (12, 38, -2, 24)[k % 4])
        splinter = model.bone(f"splinter_{k}", (0, 12, 0), parent=root, rotation=aim(way))
        long = 8 + 2 * (k % 3)

        def white(ctx, long=long):
            flat_x = abs(ctx.cube.to[0] - ctx.cube.frm[0]) < 1e-6
            across = abs(ctx.local[1] - 12 if flat_x else ctx.local[0])
            along = -ctx.local[2] / long
            return (255, 255, 255, 250) if across < 2.6 * (1 - along) ** 0.8 * min(1, along * 4 + 0.3) else CLEAR

        glowing([model.cube(splinter, (-2, 12, -long), (2, 12, 0), white, name=f"splinter_{k}"),
                 model.cube(splinter, (0, 10, -long), (0, 14, 0), white, name=f"splinter_{k}")])
        start = shut - 0.01 + 0.01 * (k % 2)
        bones[f"splinter_{k}"] = {
            "position": [(0, shift(*(4 * c for c in way)), None), (start, shift(*(4 * c for c in way)), None),
                         (start + 0.22, shift(*((14 + 3 * (k % 2)) * c for c in way)), O)],
            "scale": scale((start, [0.8, 0.8, 0.4], None), (start + 0.05, [1.2, 1.2, 1.1], O),
                           (start + 0.12, [0.8, 0.8, 1], None), (start + 0.22, 0, I))}
    return model, played(0.9, bones)


# --- the bite of the kolerat ------------------------------------------------------------------------------------------

LIGHTNING = {"core": (255, 255, 248, 250), "pale": (253, 247, 190, 245), "edge": (236, 220, 110, 120)}


def edged(read, color):
    """A picture with a pixel of this color all around."""

    def around(x, up):
        here = read(x, up)
        near = any(read(x + dx, up + dy)[3] for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))
        return here if here[3] else color if near else CLEAR

    return around


# a bolt of f11, from its root, 14 pixels long and 10 wide, and what is left of it (f12)
BOLT = edged(drawn(14, 10, [
    (LIGHTNING["core"], [(0, 3.4), (3.4, 5.4), (4.8, 2.4), (8.2, 4.9), (9.4, 2.2), (14, 4.6), (9.9, 4.2), (8.8, 7.2),
                         (5.2, 5), (3.8, 8), (0, 6)]),
    (LIGHTNING["core"], [(3.4, 7.8), (7.5, 9.6), (4.8, 6.2)])]), LIGHTNING["edge"])
PIECES = drawn(14, 10, [
    (LIGHTNING["core"], [(5, 3), (7.6, 5.4), (8.8, 2.6), (13.4, 5.6), (9.3, 4.4), (7.8, 7.4)]),
    (LIGHTNING["pale"], [(3, 7), (5.6, 8.8), (4.4, 6.6)]), (LIGHTNING["core"], [(10, 8), (13, 9), (12, 7.4)]),
    (LIGHTNING["core"], [(2, 2), (4.6, 1), (4, 2.6)])])


def bolt(model, bone, at, read, out, name):
    """A flat picture of lightning lying along -z, upright, from this far."""
    x, y, z = at
    glowing([model.cube(bone, (x, y - 5, z - out - 14), (x, y + 5, z - out),
                        lambda ctx: read(z - out - ctx.local[2], ctx.local[1] - y + 5), name=name)])


def morstrubian_snap():
    """Like its AnimAttaque0: its mouth closes, wide, and pale lightning cracks out of the hit (f11), breaks into pieces
    flying out (f12), little ones curling away (f14)."""
    model, root, bones = start_of("morstrubian_snap")
    glow = model.bone("glow", (0, 0, 0), parent=root)

    def halo(ctx):
        r = math.hypot(*from_middle(ctx))
        return (214, 200, 84, 95) if r < 7 else (190, 176, 60, 55) if r < 11 else CLEAR

    star_planes(model, glow, 11, halo, "glow")
    bones["glow"] = {"scale": scale((0.1, 0.3, None), (0.17, 1, O), (0.42, 0, I))}
    side = [(a * s, 8, 2, h) for a, h in ((14, 4), (70, 4), (98, 3)) for s in (-1, 1)]
    upper = [(42 * s, 8.5, 3, 8) for s in (-1, 1)] + side
    lower = [(28 * s, 7.5, 3, 6) for s in (-1, 1)] + [(0, 7.5, 2, 3)] + \
            [(a * s, 7.5, 2, 3) for a in (56, 84) for s in (-1, 1)]
    for name, way, row in (("upper", -1, upper), ("lower", 1, lower)):
        jaw(model, root, bones, name, way, row, 4,
            ((0, 4, 0.6, None), (0.06, 6, 1, O), (0.15, -0.5, 1, I), (0.19, 0.4, 1.05, None), (0.23, 0, 1, None),
             (0.36, 0, 1, None), (0.5, 1.5, 0, I)), CREAM_TOOTH)
    # most of them spread across the blow, where it comes from; the others along it, seen from the sides
    for k, (azimuth, elevation) in enumerate(((90, 62), (90, 12), (90, -38), (270, 84), (270, 36), (270, -10),
                                              (270, -58), (180, 42), (180, -14), (0, 34), (0, -20))):
        at = (0, 0, 5) if k < 7 else (0, 0, 0)
        ends = model.bone(f"bolt_{k}", at, parent=root, rotation=aim(toward(azimuth, elevation)))
        whole = model.bone(f"bolt_{k}_whole", at, parent=ends)
        bolt(model, whole, at, BOLT, 1, f"bolt_{k}")
        left = model.bone(f"bolt_{k}_left", at, parent=ends)
        bolt(model, left, at, PIECES, 3, f"bolt_{k}_left")
        start = 0.13 + 0.012 * (k % 3)
        size = (1, 0.85, 1.05)[k % 3]
        bones[f"bolt_{k}_whole"] = {"scale": between((start, size * 0.5, None), (start + 0.045, size, O),
                                                     (start + 0.1, size * 1.05, None))}
        bones[f"bolt_{k}_left"] = {
            "scale": between((start + 0.102, size * 0.9, None), (start + 0.2, size * 1.02, None)),
            "position": [(0, NOTHING, None), (start + 0.1, NOTHING, None), (start + 0.2, [0, 0, -2], None)]}
    for k in range(7):
        way = toward(360 * k / 7 + 30, (20, -24, 44)[k % 3])
        at = tuple(round(11 * c, 1) for c in way)
        curl = model.bone(f"curl_{k}", at, parent=root, rotation=(40 * k, 70 * k, 0))
        x, y, z = at
        for frm, to in (((0, 0), (2, 1)), ((1, 1), (2, 3)), ((0, 2), (1, 3))):
            glowing([model.cube(curl, (x + frm[0], y + frm[1], z - 0.5), (x + to[0], y + to[1], z + 0.5),
                                fam.solid(LIGHTNING["pale"]), inflate=-0.2, name=f"curl_{k}")])
        start = 0.3 + 0.015 * (k % 3)
        bones[f"curl_{k}"] = {"scale": scale((start, 1.1, None), (start + 0.12, 0.9, None), (start + 0.22, 0, I)),
                              "position": [(0, NOTHING, None), (start, NOTHING, None),
                                           (start + 0.22, shift(*(4 * c for c in way)), O)],
                              "rotation": [(0, NOTHING, None), (start, NOTHING, None), (start + 0.22, [0, 0, 120], None)]}
    return model, played(0.6, bones)


# --- the rings of the kolerat -----------------------------------------------------------------------------------------

HYPNOSIS_REACH = 3 * BLOCK


def eight_sided(model, bone, radius, thick, deep, color, name):
    """A round ring of eight bars standing across -z."""
    wide = math.ceil(2 * radius * math.tan(math.pi / 8) - 0.35)
    for k in range(8):
        glowing([model.cube(bone, (-wide / 2, radius - thick, -deep / 2), (wide / 2, radius, deep / 2),
                            lambda ctx: color[1] if abs(ctx.normal[2]) > 0.5 else color[0], rotation=(0, 0, 45 * k),
                            origin=(0, 0, 0), name=name)])


def hypnosis_rings():
    """Like its AnimAttaque2: a red ring leaves its eyes (f11-18), turns orange as it widens, then red again, thin
    and faded (f19-25), two others after it."""
    model, root, bones = start_of("hypnosis_rings")
    red = ((168, 20, 14, 225), (212, 34, 22, 225))
    orange = ((206, 84, 34, 180), (236, 118, 48, 190))
    faded = ((188, 62, 34, 105), (214, 84, 46, 120))
    for k in range(3):
        start = 0.14 * k
        away = 0.54
        ring = model.bone(f"ring_{k}", (0, 0, 0), parent=root)
        bones[f"ring_{k}"] = {
            "position": [(0, NOTHING, None), (start, NOTHING, None), (start + away, [0, 0, 1 - HYPNOSIS_REACH], None)],
            "rotation": [(0, NOTHING, None), (start, NOTHING, None), (start + away, [0, 0, 50], None)]}
        # what it looks like one after the other: (radius made, thickness, depth, colors, from, to, size from, size to)
        for j, (radius, thick, deep, color, t0, t1, s0, s1) in enumerate((
                (5, 2, 2, red, 0, 0.2, 0.35, 1.0), (8, 2, 2, orange, 0.2, 0.38, 0.65, 1.05),
                (10, 1, 1, faded, 0.38, away, 0.85, 1.05))):
            picture = model.bone(f"ring_{k}_{j}", (0, 0, 0), parent=ring)
            eight_sided(model, picture, radius, thick, deep, color, f"ring_{k}_{j}")
            bones[f"ring_{k}_{j}"] = {"scale": between((start + t0 + (0.002 if j else 0), s0, None), (start + t1, s1, None))}
    return model, played(0.85, bones)


# --- the brood of the sewer arachnee ----------------------------------------------------------------------------------

# the fire of its AnimAttaque1 (f11-20): white at its heart, yellow, orange, red orange
BLAZE = {"white": (255, 255, 222, 250), "yellow": (255, 230, 70, 245), "orange": (255, 158, 28, 240),
         "deep": (250, 100, 24, 230), "red": (222, 58, 22, 215)}
SHELL = {"light": rgb("#e6e4dc"), "mid": rgb("#cfccc2"), "shade": rgb("#aeaaa0"), "dark": rgb("#8c887e"),
         "thread": rgb("#f6f4ec"), "inside": rgb("#5a4a3c"), "deep": rgb("#3a2e26")}


def shell_paint(ctx):
    """A pale grey egg, threads wound around it."""
    x, y, z = ctx.model
    around = (z, x + z, x)[int(np.argmax(np.abs(ctx.normal)))]
    if int(math.floor(y + around * 0.5)) % 5 == 0 or int(math.floor(y - around * 0.7 + 40)) % 8 == 0:
        return SHELL["thread"]
    if ctx.normal[1] > 0.5:
        return SHELL["light"]
    if ctx.normal[1] < -0.5:
        return SHELL["dark"]
    return SHELL["mid"] if ctx.local[1] > ctx.cube.frm[1] + 2 else SHELL["shade"]


def blaze_tail(ctx):
    """The fire streaming behind the ball (+z) on a plane along its way, its middle left open on the egg."""
    flat_x = abs(ctx.cube.to[0] - ctx.cube.frm[0]) < 1e-6
    across, along = ctx.local[1] if flat_x else ctx.local[0], ctx.local[2]
    r = math.hypot(across, along)
    if along < 1:
        return CLEAR if r > 4.8 or r < 3.3 else BLAZE["yellow"] if r < 4.1 else BLAZE["orange"]
    lane = min(max(int(math.floor(across + 5)), 0), 9)
    far = (3, 6, 9.4, 7, 11, 11, 8, 10, 5, 3)[lane]
    if along > far or abs(across) > 4.6 * (1 - along / 22) or r < 3.6:
        return CLEAR
    share = along / far
    return BLAZE["yellow"] if share < 0.35 else BLAZE["orange"] if share < 0.7 else BLAZE["deep"]


def brood_fireball():
    """The egg tumbles in a see-through ball of fire, its flames licking back, embers leaving it."""
    model, root, bones = start_of("brood_fireball")
    egg = model.bone("egg", (0, 0, 0), parent=root)

    def pale(ctx):
        return (250, 246, 232, 255) if ctx.normal[1] > 0.5 or ctx.local[1] > 1 else (206, 198, 182, 255) \
            if ctx.normal[1] < -0.5 or ctx.local[1] < -1.5 else (232, 226, 210, 255)

    glowing([model.cube(egg, (-2, -3, -2), (2, 3, 2), pale, name="egg"),
             model.cube(egg, (-2.5, -2, -2.5), (2.5, 1, 2.5), pale, name="egg_middle")])
    ball = model.bone("ball", (0, 0, 0), parent=root)
    for size in ((9, 6, 6), (6, 9, 6), (6, 6, 9)):
        glowing([model.cube(ball, tuple(-c / 2 for c in size), tuple(c / 2 for c in size),
                            fam.solid((255, 176, 48, 40)), name="ball")])
    tail = model.bone("tail", (0, 0, 0), parent=root)
    for turn in (0, 45):
        for frm, to in (((0, -5, -5), (0, 5, 11)), ((-5, 0, -5), (5, 0, 11))):
            glowing([model.cube(tail, frm, to, blaze_tail, rotation=(0, 0, turn), origin=(0, 0, 0), name="tail")])
    length = 0.5
    bones["egg"] = {"rotation": [(0, NOTHING, None), (length, [360, 0, 0], None)]}
    bones["ball"] = {"scale": [(0, [1, 1, 1], None), (0.12, [1.08, 0.95, 1.06], S), (0.25, [0.95, 1.06, 1], S),
                               (0.38, [1.05, 1, 0.95], S), (length, [1, 1, 1], S)],
                     "rotation": [(0, NOTHING, None), (length, [0, 0, 90], None)]}
    bones["tail"] = {"scale": [(0, [1, 1, 1], None), (0.1, [1.05, 1.05, 1.15], S), (0.2, [0.96, 0.96, 0.92], S),
                               (0.35, [1.04, 1.04, 1.12], S), (length, [1, 1, 1], S)],
                     "rotation": [(0, NOTHING, None), (length, [0, 0, 180], None)]}
    for k in range(3):
        a = 2 * math.pi * k / 3 + 0.5
        at = (round(3 * math.cos(a), 1), round(3 * math.sin(a), 1), 3)
        ember = model.bone(f"ember_{k}", at, parent=root)
        speck(model, ember, at, (1, 1, 2), BLAZE["orange"], f"ember_{k}")
        start = k * length / 3
        away = shift(1.5 * math.cos(a), 1.5 * math.sin(a), 11)
        bones[f"ember_{k}"] = {
            "position": cycle([(0, NOTHING, None), (0.42, away, None), (0.43, NOTHING, None)], start, length),
            "scale": cycle([(0, NOTHING, None), (0.05, [1, 1, 1], None), (0.42, NOTHING, I), (0.49, NOTHING, None)],
                           start, length)}
    return model, {"length": length, "loop": "loop", "bones": bones}


def speck(model, bone, at, size, color, name):
    """A small box of light, its middle at this point."""
    glowing([model.cube(bone, tuple(c - s / 2 for c, s in zip(at, size)), tuple(c + s / 2 for c, s in zip(at, size)),
                        fam.solid(color), name=name)])


# where it blooms: 1.2 block around
BROOD_RADIUS = 19
# a wing of flame of f14, then of f17, standing along the ray it goes out on, 16 pixels long, 13 high
WING_YELLOW = drawn(16, 13, [
    (BLAZE["orange"], [(0, 0), (0, 5), (4, 5), (7, 8), (10, 8), (16, 12.5), (14, 6), (12, 5), (13, 2), (10, 2.5),
                       (8, 0)]),
    (BLAZE["yellow"], [(0, 0), (0, 4), (5, 4), (8, 7), (10, 6.6), (14, 10), (12, 5.6), (10.4, 4), (10, 2.6), (8, 1),
                       (7, 0)])])
WING_ORANGE = drawn(16, 13, [
    (BLAZE["deep"], [(0, 0), (1, 4), (4, 4.5), (4, 9), (6.4, 6), (8, 8), (8.6, 13), (11, 7.6), (12, 8), (16, 11),
                     (14.6, 5), (16, 2), (12, 2.4), (10, 0)]),
    (BLAZE["orange"], [(2, 0.4), (3, 3.4), (5, 4), (6.6, 4.6), (9, 6.4), (9, 9.6), (10.6, 6), (13, 6.4), (13, 4),
                       (10, 2.4), (9, 1)])])


def brood_burst():
    """Like its AnimAttaque1: a white column of fire on the ground, four wings of flame spreading, yellow then orange
    (f14-17), rolls of fire on the ground between them, all breaking in red pieces (f20-23)."""
    model, root, bones = start_of("brood_burst")
    for name, size, high, color, gone in (("core", 8, 9, BLAZE["white"], 0.32),
                                          ("bulb", 13, 7, BLAZE["yellow"][:3] + (170,), 0.4)):
        bone = model.bone(name, (0, 0, 0), parent=root)
        lump(model, bone, (0, 1, 0), size, high, 15, fam.solid(color), name)
        glowing(bone.cubes)
        bones[name] = {"scale": scale((0, 0.4, None), (0.07, [1.15, 1.3, 1.15], O), (0.16, [1.15, 0.9, 1.15], S),
                                      (gone - 0.01, [0.5, 0.2, 0.5], I), (gone, 0, None)),
                       "rotation": [(0, NOTHING, None), (gone, [0, 70, 0], None)]}
    pictures = (
        ("yellow", WING_YELLOW, between((0.03, [0.5, 0.4, 0.4], None), (0.14, [1, 1, 0.95], O), (0.22, [1, 1, 1], None))),
        ("orange", WING_ORANGE, between((0.222, [1, 0.95, 0.95], None), (0.34, [1, 1.1, 1.05], O),
                                        (0.46, [1, 0.8, 1.02], None))))
    for k in range(4):
        for picture, read, keys in pictures:
            wing = model.bone(f"wing_{k}_{picture}", (0, 0, 0), parent=root, rotation=(0, 45 + 90 * k, 0))
            # two of them leaning apart, so that it has some body
            for lean in (-22, 22):
                glowing([model.cube(wing, (0, 0, -18), (0, 13, -2),
                                    lambda ctx, read=read: read(-2 - ctx.local[2], ctx.local[1]), rotation=(0, 0, lean),
                                    origin=(0, 0, 0), name=f"wing_{k}_{picture}")])
            bones[f"wing_{k}_{picture}"] = {"scale": keys}
    r = BROOD_RADIUS
    for name, y, paint, keys in (
            ("ring", 0.5, jagged(7, r, 6, 13, 4, (BLAZE["yellow"], BLAZE["orange"], BLAZE["deep"])),
             between((0.04, [0.3, 1, 0.3], None), (0.24, [1, 1, 1], O), (0.36, [1, 1, 1], None))),
            ("bits", 0.5, jagged(13, r, 4, 15, 9, (BLAZE["deep"], BLAZE["red"], BLAZE["red"]), gaps=0.45),
             between((0.362, [1, 1, 1], None), (0.6, [1, 1, 1], None)))):
        bone = model.bone(name, (0, 0, 0), parent=root)
        glowing([model.cube(bone, (-r, y, -r), (r, y, r), paint, name=name)])
        bones[name] = {"scale": keys}

    def rolls(along, up):
        high = 2 + 3.4 * abs(math.sin(along * math.pi / 9)) + noise(int(along), 1, 0, 111)
        return CLEAR if up > high else BLAZE["yellow"] if up < high - 1.6 else BLAZE["orange"]

    curls = model.bone("curls", (0, 0, 0), parent=root)
    hoop(model, curls, 12, 0, 6, 10, rolls, "curls")
    bones["curls"] = {"scale": scale((0.1, [0.4, 0.5, 0.4], None), (0.26, [1.1, 1.1, 1.1], O),
                                     (0.42, [1.25, 0.8, 1.25], None), (0.56, [1.35, 0.1, 1.35], I), (0.57, 0, None)),
                      "rotation": [(0, NOTHING, None), (0.56, [0, 60, 0], None)]}
    for k in range(10):
        dx, _, dz = toward(36 * k + 14, 0)
        at = (round(7 * dx, 1), 4 + 2 * (k % 3), round(7 * dz, 1))
        size, color = ((2, 1, 3), "deep") if k % 3 == 0 else ((1, 1, 2), "orange" if k % 3 == 1 else "red")
        toss(model, root, bones, f"ember_{k}", at, (14 * dx, 26 + 8 * (k % 3), 14 * dz), 0.2 + 0.02 * (k % 4),
             0.78 + 0.015 * (k % 5),
             lambda bone, at=at, size=size, color=color, k=k: speck(model, bone, at, size, BLAZE[color], f"ember_{k}"),
             gravity=70, tumble=(160, 90, 120), fade=0.22)
    return model, played(0.9, bones)


# --- its egg ----------------------------------------------------------------------------------------------------------

EGG_CRACKS = 1.2
# the layers of the egg: (from, to, half its width)
EGG = ((0, 10, 2), (0.5, 9.5, 3), (1.5, 7.5, 4))


def spider_egg():
    """An egg wound in threads, tied to the ground by some; it wobbles, more and more, a crack runs down it, then it
    opens in two halves falling aside, some warm light in it."""
    model, root, bones = start_of("spider_egg")
    egg = model.bone("egg", (0, 0, 0), parent=root)
    crack = EGG_CRACKS
    for name, side in (("left", -1), ("right", 1)):
        half = model.bone(f"half_{name}", (side * 2, 0, 0), parent=egg)

        def paint(ctx, side=side):
            # the inside of the shell, where it opens
            if ctx.normal[0] * side < -0.5:
                y, z = ctx.local[1], abs(ctx.local[2])
                edge = max((h - z for y0, y1, h in EGG if y0 <= y < y1), default=0)
                return SHELL["light"] if edge < 1 or y < 1 or y > 9 else SHELL["inside"] if edge < 2 else SHELL["deep"]
            return shell_paint(ctx)

        for y0, y1, wide in EGG:
            model.cube(half, (0, y0, -wide), (side * wide, y1, wide), paint, name=f"shell_{name}")
        fallen = side * -84
        bones[f"half_{name}"] = {
            "rotation": [(0, NOTHING, None), (crack, NOTHING, None), (crack + 0.12, [0, 0, fallen * 0.7], O),
                         (crack + 0.2, [0, 0, fallen], I), (crack + 0.25, [0, 0, fallen * 0.93], None),
                         (crack + 0.3, [0, 0, fallen], None)],
            "position": [(0, NOTHING, None), (crack, NOTHING, None), (crack + 0.2, shift(side * 4, 0.2, 0), O)],
            "scale": [(0, [1, 1, 1], None), (1.48, [1, 1, 1], None), (1.64, NOTHING, I)]}
    # it wobbles, more and more
    rock = [(0, NOTHING, None)]
    for k in range(17):
        much = (2 + 11 * (k / 16) ** 1.6) * (1 if k % 2 else -1)
        rock.append((round(0.1 + 0.064 * k, 3),
                     [round(much * 0.4 * (1 if k % 4 < 2 else -1), 1), 0, round(much, 1)], S))
    rock.append((crack, NOTHING, None))
    bones["egg"] = {"rotation": rock,
                    "scale": [(0, [0.85, 0.85, 0.85], None), (0.08, [1.04, 1, 1.04], O), (0.16, [1, 1, 1], S),
                              (crack - 0.1, [1, 1, 1], None), (crack - 0.03, [0.94, 1.08, 0.94], None),
                              (crack, [1.06, 0.98, 1.06], None), (crack + 0.1, [1, 1, 1], None)]}
    # the crack running down, before it opens: on its front, its back and its top
    split = model.bone("crack", (0, 10, 0), parent=egg)
    zigzag = (0, 1, 0, -1, 0, 1, 1, 0, -1, 0)

    def crack_line(ctx):
        along = ctx.local[2] if abs(ctx.normal[1]) > 0.5 else ctx.local[1]
        return SHELL["deep"] if int(math.floor(ctx.local[0])) == zigzag[int(along) % 10] else CLEAR

    for way in (-1, 1):
        model.cube(split, (-2, 2.5, 4.1 * way), (2, 7.5, 4.1 * way), crack_line, name="crack")
        model.cube(split, (-2, 7.5, 3.1 * way), (2, 9.5, 3.1 * way), crack_line, name="crack")
    model.cube(split, (-2, 10.1, -2), (2, 10.1, 2), crack_line, name="crack")
    bones["crack"] = {"scale": between((0.7, [1, 0.4, 1], None), (0.9, [1, 0.7, 1], None), (1.1, [1, 1, 1], None),
                                       (crack, [1.2, 1, 1], None))}
    # threads from its sides to the ground
    for k in range(5):
        dx, _, dz = toward(72 * k + 20, 0)
        x, z = round(8 * dx, 1), round(8 * dz, 1)
        thread = model.bone(f"thread_{k}", (x, 0, z), parent=root, rotation=aim((-5 * dx, 6 + k % 2, -5 * dz)))
        model.cube(thread, (x - 0.5, -0.5, z - 7), (x + 0.5, 0.5, z), fam.solid(SHELL["thread"]), inflate=-0.3,
                   name=f"thread_{k}")
        bones[f"thread_{k}"] = {"scale": [(0, [1, 1, 1], None), (crack - 0.02, [1, 1, 1], None),
                                          (crack + 0.1, [1, 1, 0.1], I), (crack + 0.12, NOTHING, None)]}
    for k in range(6):
        dx, _, dz = toward(60 * k + 10, 0)
        at = (round(3 * dx, 1), 7, round(3 * dz, 1))

        def bit(bone, at=at, k=k):
            x, y, z = at
            deep = (1 + k % 2) / 2
            model.cube(bone, (x - 1, y - 0.5, z - deep), (x + 1, y + 0.5, z + deep),
                       fam.solid(SHELL["light" if k % 2 else "mid"]), name=f"bit_{k}")

        toss(model, root, bones, f"bit_{k}", at, (22 * dx, 44 + 8 * (k % 3), 22 * dz), crack, 1.6, bit, gravity=300,
             floor=0.5, tumble=(300, 120, 200), fade=0.12)
    # the light there is in it
    light = model.bone("light", (0, 5, 0), parent=root)
    light_box(model, light, 5, (255, 206, 124, 90), "light")
    light_box(model, light, 3, (255, 236, 190, 130), "light_heart")
    bones["light"] = {"scale": scale((crack, 0.5, None), (crack + 0.06, 1.1, O), (crack + 0.2, 0, I))}
    return model, played(1.65, bones)


# --- the fire of the Hypnose Brulante ---------------------------------------------------------------------------------

COLUMN_FIRES = 0.9
# its zone: 1.2 blocks around; it goes 3 blocks up
COLUMN_RADIUS = 1.2 * BLOCK
COLUMN_HIGH = 48
# FX 918: the blue light (f0), the fire from its heart to its edge (f3-10), the dust (f3-9)
BLUE = {"heart": (176, 240, 255, 225), "bright": (94, 206, 248, 190), "mid": (64, 162, 226, 125),
        "edge": (58, 132, 206, 80)}
EMBER = {"heart": (255, 226, 152, 235), "orange": (255, 162, 84, 180), "coral": (246, 112, 100, 165),
         "pink": (206, 80, 124, 140), "violet": (158, 76, 146, 100), "dim": (112, 72, 140, 76),
         "streak": (255, 112, 112, 235)}
DUST = {"high": rgb("#fff0dc"), "light": rgb("#fde2c2"), "mid": rgb("#f2cfa8"), "shade": rgb("#d8b48c"),
        "dark": rgb("#bc9870")}


def tongues(height, seed, colors, count):
    """A wall of fire: its top in this many pointed tongues, its colors from its foot to its points."""

    def paint(along, up):
        angle = 2 * math.pi * along / count
        if up > height * (0.5 + 0.5 * teeth(angle, 1, seed + int(along // count))):
            return CLEAR
        streak = noise(int(along // 2), seed, 0, 121)
        color = colors[min(int(up / height * len(colors) + 0.9 * streak), len(colors) - 1)]
        return color if streak > 0.35 else color[:3] + (color[3] * 2 // 5,)

    return paint


def rays_at(x, z):
    """The star of rays on the ground (f3), uneven."""
    r, turn = math.hypot(x, z), (math.atan2(z, x) + math.pi) / (2 * math.pi) * 9
    if r > 19 + 7 * noise(int(turn) % 9, 2, 0, 123) or abs(turn % 1 - 0.5) > max(0.07, 1.2 / max(r, 1)) and r > 3:
        return CLEAR
    return (255, 228, 152, 235) if r < 11 else (250, 188, 98, 190)


def burning_column():
    """Like 918: a blue light pulses on the ground, its edge the edge of the zone (f0); then the fire shoots up, orange
    in violet, over a star of light (f3), the ring of dust running out of it and crumbling (f3-9); it burns out from
    its edge to its heart (f10-20)."""
    model, root, bones = start_of("burning_column")
    fires = COLUMN_FIRES
    zone = model.bone("zone", (0, 0, 0), parent=root)

    def rim(ctx):
        inside = COLUMN_RADIUS - math.hypot(ctx.model[0], ctx.model[2])
        return CLEAR if inside < 0 else BLUE["bright"] if inside < 1.3 else BLUE["mid"] if inside < 2.4 else \
            BLUE["edge"][:3] + (52,)

    glowing([model.cube(zone, (-20, 0.4, -20), (20, 0.4, 20), rim, name="zone")])
    low = model.bone("low", (0, 0, 0), parent=zone)
    hoop(model, low, COLUMN_RADIUS, 0, 6, 16, lambda along, up: BLUE["bright"][:3] + (int(150 * (1 - up / 6) ** 1.3),),
         "low")
    bones["zone"] = {"scale": between((0, [0.7, 0.5, 0.7], None), (0.06, [1, 1, 1], O), (fires + 0.04, [1, 1, 1], None))}
    bones["low"] = {"scale": [(0, [1, 1, 1], None)] + [(round(0.15 * k, 2), [1, 0.5 if k % 2 else 1.25, 1], S)
                                                       for k in range(1, 7)]}
    pulse = model.bone("pulse", (0, 0, 0), parent=root)

    def light(ctx):
        r = math.hypot(ctx.model[0], ctx.model[2])
        return BLUE["heart"] if r < 4 else BLUE["bright"] if r < 8 else BLUE["mid"] if r < 12 else \
            BLUE["edge"] if r < 16 else CLEAR

    glowing([model.cube(pulse, (-16, 0.7, -16), (16, 0.7, 16), light, name="pulse")])
    ray = model.bone("ray", (0, 0, 0), parent=root)

    def blue_ray(ctx):
        across, up = from_middle(ctx)
        share = (up + 17) / 34
        wide = 4.4 * math.sin(math.pi * min(1, share + 0.12)) ** 0.7 if share < 0.88 else 0
        if abs(across) > wide:
            return CLEAR
        return BLUE["heart"][:3] + (170,) if abs(across) < 1 else BLUE["bright"][:3] + (90,) if abs(across) < 2 else \
            BLUE["edge"][:3] + (48,)

    for frm, to in (((-5, 0, 0), (5, 34, 0)), ((0, 0, -5), (0, 34, 5))):
        glowing([model.cube(ray, frm, to, blue_ray, name="ray")])
    beats, beams = [(0, [0.3, 1, 0.3], None)], [(0, [0.3, 0.2, 0.3], None)]
    for k in range(3):
        beats += [(0.3 * k + 0.15, [1.15, 1, 1.15], O), (0.3 * k + 0.3, [0.55, 1, 0.55], S)]
        beams += [(0.3 * k + 0.15, [1, 0.8 + 0.1 * k, 1], O), (0.3 * k + 0.3, [0.6, 0.6 + 0.1 * k, 0.6], S)]
    bones["pulse"] = {"scale": beats + [(fires + 0.02, NOTHING, None)]}
    bones["ray"] = {"scale": beams + [(fires + 0.02, NOTHING, None)]}

    # the fire, three walls one in another: (radius, height, sides, seed, its colors, when it is gone, how it turns)
    for name, radius, high, sides, seed, colors, gone, turn in (
            ("outer", COLUMN_RADIUS, 36, 12, 3, ("violet", "violet", "dim", "dim"), 1.86, 50),
            ("inner", 13, COLUMN_HIGH, 10, 5, ("orange", "orange", "coral", "pink"), 1.76, -70),
            ("heart", 6.5, 42, 6, 8, ("heart", "heart", "heart", "orange"), 1.62, 90)):
        wall = model.bone(name, (0, 0, 0), parent=root)
        hoop(model, wall, radius, 0, high, sides, tongues(high, seed, [EMBER[c] for c in colors], 7), name)
        bones[name] = {
            "scale": scale((fires, [0.7, 0.05, 0.7], None), (fires + 0.09, [1, 1.08, 1], O),
                           (fires + 0.2, [0.96, 0.9, 0.96], S), (fires + 0.32, [1, 0.95, 1], S),
                           (fires + 0.5, [0.95, 0.72, 0.95], S), (gone - 0.06, [0.8, 0.16, 0.8], I), (gone, 0, None)),
            "rotation": [(0, NOTHING, None), (fires, NOTHING, None), (gone, [0, turn, 0], None)]}
    star = model.bone("star", (0, 0, 0), parent=root)
    glowing(ground(model, star, 26, 0.9, rays_at, "star"))
    bones["star"] = {"scale": between((fires, [0.4, 1, 0.4], None), (fires + 0.06, [1, 1, 1], O),
                                      (fires + 0.2, [1.04, 1, 1.04], None)),
                     "rotation": [(0, NOTHING, None), (fires + 0.2, [0, 12, 0], None)]}
    # streaks of red light rising in it
    for k in range(6):
        dx, _, dz = toward(60 * k + 10, 0)
        far = 9 + 4 * (k % 2)
        at = (round(far * dx, 1), 12, round(far * dz, 1))
        streak = model.bone(f"streak_{k}", (at[0], 6, at[2]), parent=root)
        speck(model, streak, at, (1, 12, 1), EMBER["streak"], f"streak_{k}")
        start = fires + 0.06 + 0.06 * ((k * 2) % 5)
        bones[f"streak_{k}"] = {"scale": scale((start, [1, 0.2, 1], None), (start + 0.1, [1, 1.1, 1], O),
                                               (start + 0.42, [0.4, 0.2, 0.4], I), (start + 0.44, 0, None)),
                                "position": [(0, NOTHING, None), (start, NOTHING, None), (start + 0.44, [0, 24, 0], O)]}
    for k in range(14):
        turn = 360 * k / 14 + 5 * (k % 3)
        dx, _, dz = toward(turn, 0)
        x, z = round(17 * dx, 1), round(17 * dz, 1)
        wide, high = 7 - 2 * (k % 2), 3 + k % 2
        dust = model.bone(f"dust_{k}", (x, 0, z), parent=root, rotation=(0, turn, 0))
        for frm, to in (((-wide / 2, 0.5, -1.5), (wide / 2, high - 0.5, 1.5)), ((1 - wide / 2, 0, -1), (wide / 2 - 1, high, 1)),
                        ((1 - wide / 2, 0.5, -2.5), (wide / 2 - 1, high - 0.5, 2.5))):
            model.cube(dust, (x + frm[0], frm[1], z + frm[2]), (x + to[0], to[1], z + to[2]), soft(DUST, 0, high),
                       name=f"dust_{k}")
        start = fires + 0.02
        gone = fires + 0.46 + 0.05 * (k % 4)
        bones[f"dust_{k}"] = {
            "position": [(0, shift(-9 * dx, 0, -9 * dz), None), (start, shift(-9 * dx, 0, -9 * dz), None),
                         (start + 0.16, shift(5 * dx, 0.5, 5 * dz), O), (gone, shift(11 * dx, 1.5, 11 * dz), O)],
            "scale": scale((start, [0.6, 0.6, 0.8], None), (start + 0.12, [1.1, 1.1, 1.1], O),
                           (start + 0.26, [0.8, 0.8, 0.9], None), (gone, 0, I))}
    return model, played(1.9, bones)


# --- the whirl of fire of the tiny arachnee ---------------------------------------------------------------------------

WHIRL_RADIUS = 1.3 * BLOCK
# its AnimAttaque1 (f10-20): strokes of a brush, yellow and orange, redder at their ends and at the bottom
FLAMES = {"white": (255, 252, 190, 250), "yellow": (255, 226, 36, 245), "amber": (255, 190, 24, 240),
          "orange": (255, 156, 30, 238), "coral": (255, 126, 52, 235), "deep": (236, 98, 34, 230),
          "red": (196, 70, 26, 215), "brown": (140, 62, 34, 190)}
# (radius, from, height, how many of the 14 sides of its circle, turned, its colors: its heart, its back, its ends)
STROKES = ((15, 0, 6, 11, 0, ("deep", "red", "brown")), (WHIRL_RADIUS, 3, 8, 10, 150, ("amber", "orange", "deep")),
           (18.5, 8, 7, 9, 290, ("yellow", "amber", "orange")), (WHIRL_RADIUS, 11, 5, 7, 60, ("white", "yellow", "amber")),
           (16.5, 13, 6, 9, 210, ("orange", "coral", "deep")))


def stroke_paint(length, height, seed, colors):
    """A stroke of a brush along a hoop: pointed ahead (at 0), its rows ending unevenly behind, gaps between them."""

    def paint(along, up):
        row = int(up)
        off = abs(up - height / 2) / (height / 2)
        head = 14 * off ** 1.5 + 8 * noise(row, seed, 0, 131)
        tail = length - 5 - 40 * noise(row, seed, 1, 131) * (0.3 + off)
        gap = noise(row, seed, 2 + int((along + 5 * (row % 3)) // 8), 131) < 0.1 + 0.2 * off
        if not head < along < tail or gap and along > head + 10:
            return CLEAR
        if along < head + 2.5 or along > tail - 5 or off > 0.82:
            return FLAMES[colors[2]]
        return FLAMES[colors[0]] if off < 0.5 and along < length * 0.6 else FLAMES[colors[1]]

    return paint


def fire_whirl():
    """Like its AnimAttaque1: strokes of fire turn around it, yellow and orange, redder at the bottom (f10-20), thrown
    in at once, three turns, thinning out; embers fly off."""
    model, root, bones = start_of("fire_whirl")
    # they turn the way the arachnee does
    turns = [(0, NOTHING, None), (0.85, [0, 1080, 0], None)]
    for k, (radius, y, height, sides, turned, colors) in enumerate(STROKES):
        stroke = model.bone(f"stroke_{k}", (0, 0, 0), parent=root, rotation=(0, turned, 0))
        paint = stroke_paint(sides * side_width(radius, 14), height, 40 + k, colors)
        hoop(model, stroke, radius, y, height, 14, paint, f"stroke_{k}", arc=sides)
        start = 0.02 * k
        gone = 0.72 + 0.03 * ((k * 2) % 5)
        bones[f"stroke_{k}"] = {
            "rotation": turns,
            "scale": scale((start, [0.4, 0.6, 0.4], None), (start + 0.1, [1, 1, 1], O), (0.5, [1, 1.04, 1], S),
                           (gone - 0.12, [0.97, 0.8, 0.97], None), (gone, [0.8, 0.1, 0.8], I), (gone + 0.01, 0, None)),
            "position": [(0, NOTHING, None), (0.25, [0, 0.8 * (k % 2), 0], S), (0.5, NOTHING, S),
                         (gone, [0, 2 * (k % 3), 0], I)]}
    floor = model.bone("floor", (0, 0, 0), parent=root)

    def swirl(ctx):
        x, z = ctx.model[0], ctx.model[2]
        r = math.hypot(x, z)
        arm = (math.atan2(z, x) / (2 * math.pi) * 3 + r * 0.07) % 1
        if not 4 < r < 15 or arm > 0.55 + 0.1 * noise(int(r), 3, 0, 133):
            return CLEAR
        return FLAMES["orange"] if arm < 0.12 else FLAMES["deep"] if arm < 0.34 else FLAMES["red"]

    glowing([model.cube(floor, (-15, 0.6, -15), (15, 0.6, 15), swirl, name="floor")])
    bones["floor"] = {"rotation": turns,
                      "scale": between((0, [0.3, 1, 0.3], None), (0.12, [1.1, 1, 1.1], O), (0.6, [1, 1, 1], None),
                                       (0.8, [0.2, 1, 0.2], I))}
    for k in range(8):
        dx, _, dz = toward(45 * k + 10, 0)
        at = (round(13 * dx, 1), 3 + 2.5 * (k % 5), round(13 * dz, 1))
        start = 0.12 + 0.07 * k
        # off the whirl, the way it turns
        toss(model, root, bones, f"ember_{k}", at, (12 * dx - 20 * dz, 12 + 6 * (k % 3), 12 * dz + 20 * dx), start,
             min(start + 0.3, 0.86),
             lambda bone, at=at, k=k: speck(model, bone, at, (1, 1, 2), FLAMES["amber" if k % 2 else "coral"],
                                            f"ember_{k}"), gravity=40, fade=0.16)
    return model, played(0.9, bones)


# --- previews and export ----------------------------------------------------------------------------------------------

# name: (what makes it, the name of its animation, texture width, width and height of its bounds in blocks and their
# middle up; of the preview: times, pixels per unit, azimuth, elevation)
EFFECTS = {
    "milirat_lance": (milirat_lance, IDLE, 64, (3, 1, 0), (0,), 14, 125, 22),
    "lance_impact": (lance_impact, PLAY, 64, (2.5, 2.5, 0), (0.03, 0.08, 0.13, 0.2, 0.27, 0.34, 0.4, 0.45), 10, 125,
                     18),
    "poisoned_air": (poisoned_air, PLAY, 256, (6.5, 3, 1), (0.05, 0.15, 0.3, 0.45, 0.65, 0.9, 1.15, 1.4), 4.5, 145,
                     28),
    "ancestral_roblochon": (ancestral_roblochon, PLAY, 512, (8, 9, 4), (0.15, 0.4, 0.5, 0.56, 0.7, 1.1, 1.7, 2.15), 3,
                            145, 30),
    "emmental_rain": (emmental_rain, PLAY, 128, (3, 3.5, 1.5), (0.06, 0.2, 0.35, 0.5, 0.7, 0.95, 1.2, 1.34), 7, 145, 18),
    "emmental_wheel": (emmental_wheel, PLAY, 128, (4, 3, 1), (0.12, 0.3, 0.36, 0.55, 0.78, 0.85, 1.05, 1.45), 8, 160, 18),
    "raeman_halo": (raeman_halo, PLAY, 64, (2, 2, 0), (0.04, 0.1, 0.2, 0.35, 0.5, 0.65, 0.78, 0.88), 12, 145, 18),
    "nibble_snap": (nibble_snap, PLAY, 64, (1.5, 1.5, 0), (0.02, 0.06, 0.1, 0.13, 0.18, 0.24, 0.3, 0.35), 16, 20, 12),
    "chomp_snap": (chomp_snap, PLAY, 128, (3, 2.5, 0), (0.03, 0.08, 0.13, 0.18, 0.24, 0.34, 0.44, 0.52), 10, 35, 15),
    "giant_mandibles": (giant_mandibles, PLAY, 128, (4, 3, 1), (0.04, 0.1, 0.2, 0.27, 0.3, 0.36, 0.5, 0.76), 8, 20, 14),
    "morstrubian_snap": (morstrubian_snap, PLAY, 128, (3, 3, 0), (0.04, 0.1, 0.15, 0.2, 0.26, 0.33, 0.42, 0.5), 10, 35,
                         15),
    "hypnosis_rings": (hypnosis_rings, PLAY, 64, (6.5, 2.5, 0), (0.06, 0.15, 0.25, 0.35, 0.45, 0.55, 0.68, 0.78), 7, 130,
                       15),
    "brood_fireball": (brood_fireball, IDLE, 64, (2, 1.5, 0), (0, 0.08, 0.16, 0.25, 0.33, 0.42), 22, 125, 20),
    "brood_burst": (brood_burst, PLAY, 256, (3.5, 2, 0.6), (0.03, 0.1, 0.17, 0.25, 0.34, 0.45, 0.58, 0.72), 8, 150, 28),
    "spider_egg": (spider_egg, PLAY, 64, (3, 1.5, 0.5), (0.05, 0.5, 0.9, 1.15, 1.22, 1.3, 1.42, 1.56), 14, 165, 20),
    "burning_column": (burning_column, PLAY, 256, (4.5, 4, 1.5), (0.05, 0.15, 0.5, 0.92, 1.0, 1.2, 1.5, 1.75), 6, 150,
                       20),
    "fire_whirl": (fire_whirl, PLAY, 128, (4, 2, 0.6), (0.04, 0.12, 0.22, 0.34, 0.46, 0.58, 0.7, 0.78), 8, 150, 20),
}


def main():
    names = [a for a in sys.argv[1:] if a in EFFECTS]
    sys.argv = [a for a in sys.argv if a not in EFFECTS]
    args = fam.arguments()
    for name in names or EFFECTS:
        build, animation, width, (wide, high, middle), *view = EFFECTS[name]
        model, animated = build()
        spell_fx.finish(args, model, {animation: animated}, name, width, (wide, high, (0, middle, 0)),
                        (wide, high, middle), preview(name, animation, *view))


if __name__ == "__main__":
    main()
