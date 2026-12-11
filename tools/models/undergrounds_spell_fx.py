"""
The effects of the spells of the four mobs of the undergrounds of Astrub, after Dofus 3 (see
dofus-tools/monstres/souterrains_astrub: <mob>/sprites/poses, all of them drawn in the attack of their caster), played by
a SpellFxEntity; the three projectiles are idle, their middle at the origin, flying along -z:
- beak_snap: the Béco Morveux of the sick tofu (its AnimAttaque0, f8-11): its beak, white, snaps shut on the hit, a
  white flash, beige feathers and drops of snot thrown out. Origin: the middle of the body hit, -z the way of the blow.
- feeble_flight: its Tentative d'Envol: beige feathers swirl up around it with thin strokes of air turning up. Origin:
  its feet.
- snotty_stomp: the Frappe Morveuse of the sick arachnee (its AnimAttaque0, f17-25): a crown of white and yellow light,
  rocks thrown up, the ground cracked to the edge of the zone (2.2 blocks), points of light turning green and falling
  back as drops. Origin: the ground under it, as it lands.
- snot_glob: its Glaire Obscure (its AnimAttaque1, f20-22): a gob, lime at its front, blue and lime behind, wobbling,
  drops left behind it.
- snot_splash: the gob bursting on the ground: a crown of drops, a puddle of 1.6 blocks. Origin: the ground.
- web_ball: the end of the thread of the Toile Fragile of the arachnausea (its AnimAttaque0): a small star of web.
  It rocks only, so that it can stay stuck on somebody. It doesn't glow.
- acid_jet: its Rejet Acide (its AnimAttaque1, f14-20), here spat ahead: a jet of vomit arcs out, forks, splashes 2 blocks
  ahead, 0.8 block lower. Origin: its mouth.
- dust_whirl: the Jet de Poussiere of the arachmutated (its AnimAttaque1, f5-17): dashes of white and blue dust turn
  around it, rise with it, then are thrown ahead. Origin: its feet.
- dust_gust: a tumbling ball of that dust.
- dread_flash: its Regard Effrayant (its AnimAttaque1, f19-29): as it slams down, a bolt of pale yellow light, its halo,
  and a low ring of dust spreading to 1.8 blocks. Origin: its feet.
- dread_gaze: two of its eyes open wide in front of the one it frightens, shake, and shut. Origin: the middle of the
  body of that one, the eyes 0.9 block ahead (-z), looking back at him.
- slime_burst: the arachmutated explodes (its AnimAttaque0, f12-30): a flash of fire, a cloud of slime swells and bursts,
  gouts of it and some eyes are thrown, a puddle of 2.5 blocks opens in holes, then shrinks away. Origin: the ground.
Their sizes are in their constants (1 block = 16 pixels at size 1); the Java side scales them.

Writes src/client/resources/assets/dofuscraft/geckolib/models/spell/<name>.geo.json, textures/entity/spell/<name>.png
and <name>_glowmask.png, geckolib/animations/spell/<name>.animation.json, and <models folder>/<name>.bbmodel and .png
(not overwritten without --force); previews in --preview <folder>, the parts that glow drawn in full light.

Run with: python tools/models/undergrounds_spell_fx.py [names] [--models E:/Desktop/dofuscraft_models]
[--preview <folder>] [--no-export] [--force]: only the effects named, all of them without. Needs numpy and Pillow.
"""
import math
import sys

import numpy as np
from PIL import Image, ImageDraw

import gobball_family as fam
import model_kit as kit
import spell_fx
from forest_spell_fx import (IDLE, NOTHING, PLAY, aim, between, from_middle, jagged, light_ball, preview, scale, shard,
                             teeth, thrown, toward)
from gobball_family import CLEAR, I, O, S, mix, noise, rgb
from rogue import plane_coords
from vilinsekt_spell_fx import cycle, glow_planes, glowing, lit, shift, soft


# --- shared -----------------------------------------------------------------------------------------------------------

def goo(colors):
    """Something wet, flat in color like in Dofus: its sides painted brighter than it is, as the game shades them, its upper
    edge lighter, its bottom dark."""
    side = tuple(min(255, round(1.22 * c)) for c in colors["mid"])

    def paint(ctx):
        if ctx.normal[1] > 0.5:
            return colors["light"]
        if ctx.normal[1] < -0.5:
            return colors["shade"]
        if ctx.h > 3 and ctx.j == ctx.h - 1:
            return colors["mid"]
        return colors["light"] if ctx.h > 2 and ctx.j == 0 else side

    return paint


def ball(model, bone, at, size, paint, name, **params):
    """Something round, its middle at this point: three blocks turned every way, the edges of a small one cut by a pixel."""
    cut = max(1, round(size * 0.2))
    less = size - 2 * cut
    shapes = ((size, size, less), (size, less, size), (less, size, size)) if size < 6 else \
        ((size, less, less), (less, size, less), (less, less, size))
    # each a hair smaller than the one before, as those of a small one share their sides
    return [model.cube(bone, tuple(c - s / 2 for c, s in zip(at, shape)), tuple(c + s / 2 for c, s in zip(at, shape)), paint,
                       inflate=-0.012 * (k + 1), name=f"{name}_{k}", **params) for k, shape in enumerate(shapes)]


def cloudlet(model, bone, at, size, height, paint, name):
    """A small lump, the middle of its bottom at this point: a block with its edges cut."""
    x, y, z = at
    for k, (w, low, high, d) in enumerate(((size, 1, height - 1, size - 2), (size - 2, 1, height - 1, size),
                                           (size - 2, 0, height, size - 2))):
        model.cube(bone, (x - w / 2, y + low, z - d / 2), (x + w / 2, y + high, z + d / 2), paint, name=f"{name}_{k}")


def droplet(model, bone, at, size, length, colors, name, glint=True):
    """A drop of something wet, its middle at this point, lying along -z (the way it flies): its head, its thinner tail
    behind it, a glint on it that glows."""
    x, y, z = at
    s = size / 2
    front = z - length / 2
    head = max(1, length - max(1, length // 3))
    model.cube(bone, (x - s, y - s, front), (x + s, y + s, front + head), goo(colors), name=name)
    if size > 1:
        t = (size - 1) / 2
        model.cube(bone, (x - t, y - t, front + head), (x + t, y + t, z + length / 2), goo(colors), name=f"{name}_tail")
    if glint:
        top = y + s + 0.06
        glowing([model.cube(bone, (x - s, top, front), (x - s + 1, top, front + 1), fam.solid(colors["glint"]),
                            name=f"{name}_glint")])


def splat(radius, lobes, seed, short=0.8):
    """The edge of a splash: how far from its middle it goes at an angle, uneven, some lobes thrown further out of it, thin
    or wide, the longest as far as its radius."""
    fingers = []
    for k in range(lobes):
        angle = 2 * math.pi * (k + 0.75 * (noise(k, seed, 0, 91) - 0.5)) / lobes
        length = 1 if k % 3 == 0 else short + (1 - short) * (0.35 + 0.6 * noise(k, seed, 1, 91))
        fingers.append((angle, length, (0.35 + 0.6 * noise(k, seed, 2, 91)) * math.pi / lobes))

    def edge(angle):
        inner = short * (1 + 0.05 * math.sin(3 * angle + seed) + 0.035 * math.sin(7 * angle + 2 * seed))
        best = inner
        for middle, length, half in fingers:
            off = abs((angle - middle + math.pi) % (2 * math.pi) - math.pi) / half
            if off < 1.6:
                # round at its end, its foot spread
                best = max(best, inner + (length - inner) * (math.sqrt(1 - off * off) if off < 0.85 else
                                                             0.53 * max(0, (1.6 - off) / 0.75) ** 2))
        return radius * min(1, best)

    return edge


def spots(radius, count, seed):
    """Drops fallen apart from a splash, near its edge: (x, z, size)."""
    out = []
    for k in range(count):
        a = 2 * math.pi * (k + 0.8 * noise(k, seed, 0, 92)) / count
        size = 1 + 1.2 * noise(k, seed, 1, 92)
        out.append(((radius - size - 0.5) * math.cos(a), (radius - size - 0.5) * math.sin(a), size))
    return out


def halves(model, bone, half, y, paint, name):
    """A plane on the ground, twice `half` wide, in two halves, as it would not fit in a texture 256 wide: paint(offset)
    of each, the middle of the half from the middle of the plane (see jagged)."""
    return [model.cube(bone, (-half, y, -half), (half, y, 0), paint((0, half / 2)), name=f"{name}_north"),
            model.cube(bone, (-half, y, 0), (half, y, half), paint((0, -half / 2)), name=f"{name}_south")]


def fence(model, bone, panels, width, height, paint, name, y=0, lean=0, only=None):
    """Panels standing in a ring around the middle, side by side, leaning out of it by so many degrees. paint(u, up): how
    far around it (in panels, going the way of the azimuths) and how far up (in pixels) a texel is."""
    radius = width / 2 / math.tan(math.pi / panels)

    def painted(k):
        def paint_panel(ctx):
            across, up = plane_coords(ctx)
            return paint((k - across / width) % panels, up)

        return paint_panel

    cubes = []
    for k in range(panels) if only is None else only:
        azimuth = 360 * k / panels
        dx, _, dz = toward(azimuth, 0)
        x, z = radius * dx, radius * dz
        cubes.append(model.cube(bone, (x - width / 2, y, z), (x + width / 2, y + height, z), painted(k),
                                rotation=(-lean, azimuth, 0), origin=(x, y, z), name=f"{name}_{k}"))
    return cubes


def burst(radius, hollow, count, seed, core, rim):
    """A flash: a star of uneven points, hollow: how far its middle goes, from 0 to 1."""

    def paint(ctx):
        across, up = from_middle(ctx)
        r = math.hypot(across, up)
        edge = radius * (hollow + (1 - hollow) * teeth(math.atan2(up, across), count, seed) ** 1.3)
        return CLEAR if r > edge else core if r < edge * 0.72 or r < edge - 2.5 else rim

    return paint


def rays(points, heart, core, rim, middle=(0, 0)):
    """A flash drawn cleanly: a round heart, straight rays thinning to their tips, (angle, length, half width at the heart)
    each. middle: where it is from the middle of the plane."""

    def paint(ctx):
        across, up = from_middle(ctx)
        across, up = across - middle[0], up - middle[1]
        inside = heart - math.hypot(across, up)
        for angle, length, half in points:
            a = math.radians(angle)
            along, off = across * math.cos(a) + up * math.sin(a), abs(up * math.cos(a) - across * math.sin(a))
            if 0 < along < length:
                inside = max(inside, half * (1 - along / length) + 0.35 - off)
        return CLEAR if inside < 0 else core if inside > 0.9 else rim

    return paint


def glow_disc(radius, color, alpha):
    """Light on the ground or in the air, see-through, fainter towards its edge, in three steps."""

    def paint(ctx):
        r = math.hypot(*from_middle(ctx)) / radius
        return CLEAR if r > 1 else color + (int(alpha * (1 if r < 0.45 else 0.72 if r < 0.75 else 0.45)),)

    return paint


# a feather from its tip to its root, half of it: light, mid, its shaft
FEATHER = ("L.", "LL", "LL", "LM", "SM", "S.", "S.")


def feather(model, bone, at, name):
    """A feather of down, 7 pixels long, lying along z, its middle at this point: two halves folded along its shaft, so that
    it is never quite seen from its edge."""
    x, y, z = at
    long = len(FEATHER)

    def paint(ctx):
        row = int(ctx.local[2] - (z - long / 2))
        across = abs(ctx.local[0] - x)
        east = ctx.local[0] > x
        mark = FEATHER[row][int(across)]
        # its shaft on one side of the fold
        if mark == "S" and east:
            return DOWN["mid"] if row < long - 2 else CLEAR
        return {"L": DOWN["light"], "M": DOWN["mid"], "S": DOWN["shade"], ".": CLEAR}[mark]

    for side in (1, -1):
        model.cube(bone, (x, y, z - long / 2), (x + 2 * side, y, z + long / 2), paint, rotation=(0, 0, 24 * side),
                   origin=(x, y, z), name=name)


# the wings of the sick tofu
DOWN = {"light": rgb("#f8eed2"), "mid": rgb("#ecdaae"), "shade": rgb("#d8b184")}
# the snot of the sick arachnee: lime, blue, and the green between them; its edge dark
SNOT = {"light": rgb("#aed41c"), "mid": rgb("#98c800"), "shade": rgb("#6f9c14"), "glint": (236, 250, 150, 245)}
SNOT_BLUE = {"light": rgb("#92bcc0"), "mid": rgb("#78a8a8"), "shade": rgb("#5c8a90"), "glint": (214, 238, 240, 245)}
SNOT_GREEN = {"light": rgb("#78c48a"), "mid": rgb("#5cae70"), "shade": rgb("#3f8c4c"), "glint": (206, 244, 190, 245)}


# --- the beak of the sick tofu ----------------------------------------------------------------------------------------

BEAK_LENGTH = 0.58
# the flash, 0.7 block around the hit
BEAK_FLASH = 11
BEAK_WHITE = {"light": (255, 255, 252, 250), "mid": (250, 244, 226, 250), "shade": (238, 224, 190, 245)}
BEAK_RAYS = [(0, 11, 2), (90, 11, 2.2), (180, 11, 2), (270, 10, 2)] + [(45 + 90 * k, 8, 1.6) for k in range(4)]
BEAK_FEATHERS = 5
BEAK_DROPS = 3


def beak_paint(ctx):
    """The white it turns to as it hits (f8), its beak a little yellow."""
    if abs(ctx.normal[1]) > 0.5:
        return BEAK_WHITE["light"] if ctx.normal[1] > 0 else BEAK_WHITE["shade"]
    return BEAK_WHITE["mid"]


def beak_snap():
    model = kit.Model("beak_snap")
    root = model.bone("root", (0, 0, 0))
    beak = model.bone("beak", (0, 0, 0), parent=root)
    for name, up, thick in (("upper", 1, 3), ("lower", -1, 2)):
        jaw = model.bone(f"beak_{name}", (0, 0, 7), parent=beak)
        glowing([model.cube(jaw, (-3.5, 0, 1), (3.5, thick * up, 7), beak_paint, name=f"beak_{name}"),
                 model.cube(jaw, (-2.5, 0, -4), (2.5, (thick - 1) * up, 1), beak_paint, name=f"beak_{name}_middle"),
                 model.cube(jaw, (-1.5, 0, -8), (1.5, up, -4), beak_paint, name=f"beak_{name}_tip")])
    flash = model.bone("flash", (0, 0, 0), parent=root)
    light_ball(model, flash, 8, (0, 0, 0), (255, 255, 250, 250), "flash")
    r = BEAK_FLASH
    for k, turn in enumerate((30, -60)):
        glowing([model.cube(flash, (-r, -r, 0), (r, r, 0), rays(BEAK_RAYS, 4.5, BEAK_WHITE["light"], (250, 238, 204, 235)),
                            rotation=(0, turn, 0), name=f"flash_star_{k}")])
    for k in range(BEAK_FEATHERS):
        plume = model.bone(f"feather_{k}", (0, 0, 0), parent=root, rotation=(20 * (k % 3) - 10, 72 * k, 15 * (k % 2)))
        feather(model, plume, (0, 0, 0), f"feather_{k}")
    for k in range(BEAK_DROPS):
        drop = model.bone(f"drop_{k}", (0, 0, 0), parent=root, rotation=aim(beak_drop(k)))
        droplet(model, drop, (0, 0, 0), 2, 4, SNOT, f"drop_{k}")
    return model


def beak_drop(k):
    """The velocity of a drop, in pixels a second: out of the hit, more the way of the blow."""
    return tuple(c * (36 + 6 * k) for c in toward((-58, 24, 80)[k], (46, 56, 40)[k]))


def beak_animation():
    """Like the AnimAttaque0 of the sick tofu (f7-11): it leaps beak first, all white, its beak stretched (f8), which snaps
    shut; the white fades while its feathers fly."""
    bones = {
        "beak": {"position": [(0, [0, 0, 7], None), (0.07, [0, 0, 0], "easeOutQuad"), (0.16, [0, 0, 3], None)],
                 "scale": between((0, [1, 1, 0.9], None), (0.06, [1.1, 1.1, 1.15], O), (0.16, [0.7, 0.5, 0.8], I))},
        "beak_upper": {"rotation": [(0, [-30, 0, 0], None), (0.06, NOTHING, "easeOutQuad")]},
        "beak_lower": {"rotation": [(0, [26, 0, 0], None), (0.06, NOTHING, "easeOutQuad")]},
        "flash": {"scale": scale((0.04, 0.4, None), (0.09, 1.1, O), (0.16, 0.85, S), (0.27, 0, I)),
                  "rotation": [(0, NOTHING, None), (0.27, [0, 0, 25], None)]},
    }
    for k in range(BEAK_FEATHERS):
        dx, dy, dz = toward(72 * k + 20, 24 + 14 * (k % 3))
        far = 13 + 3 * (k % 3)
        out = np.array([far * dx, far * dy, far * dz - 3])
        start, side = 0.05 + 0.01 * (k % 3), 1 if k % 2 else -1
        end = 0.52 + 0.015 * (k % 4)
        bones[f"feather_{k}"] = {
            "position": [(0, NOTHING, None), (start, NOTHING, None), (start + 0.14, shift(*out), "easeOutQuad"),
                         (0.36, shift(*(out * 1.08 + (2 * side, -3, 0))), S),
                         (end, shift(*(out * 1.12 + (-2 * side, -9, 0))), S)],
            "rotation": [(0, NOTHING, None), (start, NOTHING, None), (start + 0.14, [70, 150 * side, 40], O),
                         (0.36, [95, 190 * side, -20], S), (end, [60, 230 * side, 25], S)],
            "scale": scale((start, 0.4, None), (start + 0.07, 1.1, O), (0.42, 1, None), (end, 0, I))}
    for k in range(BEAK_DROPS):
        start = 0.05
        position, rotation, _ = thrown(beak_drop(k), 190, start, 0.55, steps=5)
        bones[f"drop_{k}"] = {"position": position, "rotation": rotation,
                              "scale": scale((start, 0.4, None), (0.12, [1.1, 1.1, 1.3], O), (0.4, 0.9, None),
                                             (0.53 + 0.01 * k, 0, I))}
    return {"length": BEAK_LENGTH, "loop": "hold", "bones": bones}


# --- the flight it tries ----------------------------------------------------------------------------------------------

FLIGHT_LENGTH = 1.15
# around a creature a block wide and high
FLIGHT_FEATHERS = 9
FLIGHT_RADIUS = 11.5
# the strokes of air: 10 panels 8 pixels wide make a ring of 12.3 pixels
AIR = [(255, 253, 244, 235), (238, 230, 206, 170)]
STROKES = ((0, 3.3, 1), (3.4, 2.8, 5), (6.7, 3.1, 3))


def air_stroke(begin, length, low, high, thick):
    """A stroke of air on a fence, thin at both ends, turning up: where it begins and how long it is, in panels."""

    def paint(u, up):
        t = ((u - begin) % 10) / length
        if t > 1:
            return CLEAR
        off = abs(up - low - (high - low) * t ** 1.8)
        half = thick * min(1, t / 0.45) ** 0.8 * min(1, (1 - t) / 0.3) ** 0.6
        return CLEAR if off > half + 0.15 else AIR[0] if off < half - 0.8 else AIR[1]

    return paint


def feeble_flight():
    model = kit.Model("feeble_flight")
    root = model.bone("root", (0, 0, 0))
    for k in range(FLIGHT_FEATHERS):
        azimuth = 360 * k / FLIGHT_FEATHERS
        swirl = model.bone(f"swirl_{k}", (0, 0, 0), parent=root, rotation=(0, azimuth, 0))
        place = (0, 2, -FLIGHT_RADIUS)
        plume = model.bone(f"feather_{k}", place, parent=swirl, rotation=(35, 70 + 25 * (k % 3), 0))
        feather(model, plume, place, f"feather_{k}")
    for k, (begin, length, y) in enumerate(STROKES):
        stroke = model.bone(f"stroke_{k}", (0, 0, 0), parent=root)
        only = sorted({int(round(begin + length * i / 8)) % 10 for i in range(9)})
        glowing(fence(model, stroke, 10, 8, 13, air_stroke(begin, length, 1.5, 11, 1.6), f"stroke_{k}", y=y, only=only))
    return model


def flight_animation():
    """Its feathers leave it one after the other and swirl up around it, strokes of air turning up with them: more
    stir than lift, they slow down and fall apart."""
    bones = {}
    for k in range(FLIGHT_FEATHERS):
        start = 0.02 + 0.045 * ((k * 4) % FLIGHT_FEATHERS)
        end = min(start + 0.75, 1.12)
        high = 15 + 3 * (k % 3)
        bones[f"swirl_{k}"] = {
            "rotation": [(0, NOTHING, None), (start, NOTHING, None), (end, [0, -230 - 20 * (k % 3), 0], "easeOutQuad")],
            "position": [(0, NOTHING, None), (start, NOTHING, None), (end - 0.12, [0, high, 0], "easeOutQuad"),
                         (end, [0, high - 1, 0], S)]}
        bones[f"feather_{k}"] = {
            "rotation": [(0, NOTHING, None), (start, NOTHING, None), (start + 0.3, [40, 90, 50], S),
                         (end, [-30, 200, -40], S)],
            "scale": scale((start, 0.3, None), (start + 0.1, 1.1, O), (end - 0.2, 1, None), (end, 0, I))}
    for k in range(len(STROKES)):
        start = 0.04 + 0.2 * k
        end = start + 0.58
        bones[f"stroke_{k}"] = {
            "rotation": [(0, [0, 60, 0], None), (start, [0, 60, 0], None), (end, [0, -190, 0], "easeOutQuad")],
            "position": [(0, NOTHING, None), (start, NOTHING, None), (end, [0, 8, 0], O)],
            "scale": scale((start, [0.75, 0.3, 0.75], None), (start + 0.16, [0.95, 1, 0.95], O),
                           (end - 0.2, [1.02, 1, 1.02], None), (end, [1.1, 0, 1.1], I), (end + 0.002, 0, None))}
    return {"length": FLIGHT_LENGTH, "loop": "hold", "bones": bones}


# --- the stomp of the sick arachnee -----------------------------------------------------------------------------------

STOMP_LENGTH = 0.97
# the zone that hurts: 2.2 blocks; its planes a little wider
STOMP_RADIUS = 35.2
STOMP_HALF = 36
# f17-25: pale, then yellow, lime in its last bits, green in the points that fly up
STOMP_LIGHT = [(255, 246, 190, 235), (255, 252, 214, 245), (255, 255, 232, 250)]
STOMP_LIME = [(226, 240, 84, 240), (232, 248, 96, 240), (238, 252, 130, 245)]
STOMP_YELLOW = {"core": (255, 255, 190, 250), "body": (250, 250, 84, 240), "edge": (222, 236, 60, 230)}
STOMP_GREEN = [(232, 255, 150, 250), (206, 246, 72, 245), (110, 196, 60, 225)]
ROCK = {"top": rgb("#7a6238"), "light": rgb("#685638"), "mid": rgb("#4a4232"), "dark": rgb("#383630"),
        "deep": rgb("#2a2b28")}
CRACK = {"edge": rgb("#56483f"), "crack": rgb("#352c2a"), "deep": rgb("#211c1c")}
STOMP_ROCKS = 6
PEBBLES = 8
STOMP_SHARDS = 6


def draw_cracks():
    """The cracked ground of f19-25, as wide as its planes: straight thin cracks out of the middle to the edge of the
    zone, each a little bent, forking once. Returns it as an array of 0 (nothing), 1 (edge), 2 (crack), 3 (deep)."""
    size = 2 * STOMP_HALF
    image = Image.new("L", (size, size), 0)
    draw = ImageDraw.Draw(image)
    middle = (size - 1) / 2
    far = STOMP_RADIUS - 0.5

    def at(angle, radius):
        return middle + radius * math.cos(angle), middle + radius * math.sin(angle)

    lines = []
    count = 13
    for k in range(count):
        a = 2 * math.pi * (k + 0.5 * (noise(k, 0, 0, 83) - 0.5)) / count
        end = far if k % 2 == 0 else far * (0.72 + 0.2 * noise(k, 1, 0, 83))
        bend = 0.13 * (1 if k % 3 else -1)
        knee = end * (0.4 + 0.2 * noise(k, 2, 0, 83))
        lines.append([at(a, 2), at(a + bend, knee * 0.55), at(a - 0.3 * bend, knee), at(a + 0.4 * bend, end)])
        fork = a + (0.2 if k % 2 else -0.22)
        lines.append([at(a - 0.3 * bend, knee), at(fork, min(far, knee + 11))])
    for points in lines:
        draw.line([(x + 1, y + 1) for x, y in points], fill=1, width=1)
    for points in lines:
        draw.line(points, fill=2, width=1)
    cells = np.asarray(image).copy()
    ys, xs = np.mgrid[0:size, 0:size]
    r = np.hypot(xs - middle, ys - middle)
    # wider under it
    for dy, dx in ((0, 1), (1, 0)):
        cells = np.where((np.roll(np.asarray(image), (dy, dx), (0, 1)) == 2) & (r < 12), 2, cells)
    cells = np.where((cells == 2) & (r < 13), 3, cells)
    cells[r < 4] = 3
    cells[r > far] = 0
    return cells


CRACKS = draw_cracks()


def cracks(ctx):
    column, row = int(math.floor(ctx.model[0])) + STOMP_HALF, int(math.floor(ctx.model[2])) + STOMP_HALF
    return (CLEAR, CRACK["edge"], CRACK["crack"], CRACK["deep"])[CRACKS[row, column]]


def rock_paint(ctx):
    """A rock broken in flat faces, ochre where the light falls, nearly black on the others."""
    if ctx.normal[1] < -0.4:
        return ROCK["deep"]
    corner = ctx.i + ctx.j < 0.45 * (ctx.w + ctx.h)
    if ctx.normal[1] > 0.4:
        return ROCK["top"] if corner else ROCK["light"]
    if ctx.normal[0] + ctx.normal[2] < 0:
        return ROCK["light"] if corner and ctx.j < 2 else ROCK["mid"]
    return ROCK["mid"] if corner else ROCK["dark"]


def rock(model, bone, at, size, turn, name):
    """A rock, its middle at this point: two blocks turned in one another."""
    x, y, z = at
    for k, (w, h, d) in enumerate(((size, size - 1, size - 2), (size - 2, size, size - 2))):
        model.cube(bone, (x - w / 2, y - h / 2, z - d / 2), (x + w / 2, y + h / 2, z + d / 2), rock_paint,
                   rotation=((12, -20)[k], turn + 40 * k, (18, -8)[k]), name=f"{name}_{k}")


def stomp_crown(u, up):
    """The crown of f17: pale points standing around the hit, of all heights, cream at their feet."""
    height = 14 * (0.3 + 0.7 * teeth(2 * math.pi * u / 10, 23, 6))
    return CLEAR if up > height else STOMP_LIGHT[2] if up < height - 3 or up > 8 else STOMP_LIGHT[0]


def stomp_flare(ctx):
    """The tall points of f18-19, over the hit: yellow, pale at their heart."""
    across, up = plane_coords(ctx)
    for at, tall, half in ((0, 22, 3.6), (-6, 17, 3), (6.4, 19, 3), (-11, 11, 2.6), (11.4, 12, 2.6)):
        wide = half * (1 - up / tall) ** 0.8 if up < tall else -1
        if abs(across - at * (0.6 + 0.4 * up / tall)) <= wide:
            off = abs(across - at * (0.6 + 0.4 * up / tall)) / max(wide, 0.5)
            return STOMP_YELLOW["core" if off < 0.45 and up < tall * 0.6 else "body" if up < tall * 0.8 else "edge"]
    return CLEAR


def stomp_rock(k):
    """(azimuth, size, velocity outwards, velocity up) of a rock, in pixels a second."""
    return 60 * k + 14 * (k % 2), 8 - (k * 2) % 3, 20 + 6 * (k % 3), 74 + 12 * ((k * 2) % 3)


def stomp_shard(k):
    """(azimuth, distance, how high it starts, how high it flies) of a point of green light."""
    return 60 * k + 25, 3 + 3 * (k % 2), 12 + 3 * (k % 3), 9 + 5 * ((k * 2) % 3)


def snotty_stomp():
    model = kit.Model("snotty_stomp")
    root = model.bone("root", (0, 0, 0))
    ground = model.bone("cracks", (0, 0, 0), parent=root)
    halves(model, ground, STOMP_HALF, 0.3, lambda offset: cracks, "cracks")
    light = model.bone("light", (0, 0, 0), parent=root)
    glowing([model.cube(light, (-24, 0.5, -24), (24, 0.5, 24), glow_disc(24, (255, 250, 170), 130), name="light")])
    r = STOMP_RADIUS
    for k, (name, inner, spike, count, gaps, colors) in enumerate((("thick", 19, 11, 19, 0, STOMP_LIGHT),
                                                                   ("broken", 26, 6, 19, 0.35, STOMP_LIME),
                                                                   ("bits", 30, 4, 23, 0.62, STOMP_LIME))):
        wave = model.bone(f"wave_{name}", (0, 0, 0), parent=root)
        glowing(halves(model, wave, STOMP_HALF, 0.7,
                       lambda offset: jagged(inner, r, spike, count, 31 + k, colors, gaps, offset), f"wave_{name}"))
    crown = model.bone("crown", (0, 0, 0), parent=root)
    glowing(fence(model, crown, 10, 10, 14, stomp_crown, "crown", lean=28))
    flare = model.bone("flare", (0, 0, 0), parent=root)
    glow_planes(model, flare, (0, 5, 0), 28, 22, stomp_flare, "flare", rotation=(0, 35, 0))
    for k in range(STOMP_SHARDS):
        azimuth, far, low, _ = stomp_shard(k)
        dx, _, dz = toward(azimuth, 0)
        foot = (round(far * dx, 1), low, round(far * dz, 1))
        point = model.bone(f"shard_{k}", foot, parent=root, rotation=(-16, azimuth, 0))
        shard(model, point, foot, 3, STOMP_GREEN, f"shard_{k}")
    for k in range(STOMP_ROCKS):
        azimuth, size, _, _ = stomp_rock(k)
        dx, _, dz = toward(azimuth, 0)
        place = (round(13 * dx, 1), size / 2, round(13 * dz, 1))
        rock(model, model.bone(f"rock_{k}", place, parent=root), place, size, 50 * k, f"rock_{k}")
    for k in range(PEBBLES):
        dx, _, dz = toward(360 * k / PEBBLES + 20, 0)
        place = (round(11 * dx, 1), 2, round(11 * dz, 1))
        pebble = model.bone(f"pebble_{k}", place, parent=root, rotation=(25 * k, 40 * k, 0))
        s = 1 + k % 2
        model.cube(pebble, tuple(c - s / 2 for c in place), tuple(c + s / 2 for c in place), rock_paint, name=f"pebble_{k}")
    return model


def stomp_animation():
    """Like the AnimAttaque0 of the sick arachnee: as it lands, a crown of pale light (f17), rocks burst up, tall yellow
    points over it (f18-19); the light runs to the edge of the zone and breaks into lime bits there (f19-25), the points
    fly up, green, and fall back as drops (f20-25), the rocks crumble over the cracked ground."""
    bones = {
        "cracks": {"scale": scale((0, [0.4, 1, 0.4], None), (0.1, [1, 1, 1], O), (0.72, [1, 1, 1], None),
                                  (0.95, [0, 1, 0], I))},
        "light": {"scale": between((0, [0.5, 1, 0.5], None), (0.06, [1, 1, 1], O), (0.16, [1.1, 1, 1.1], None))},
        "crown": {"scale": between((0, [0.55, 0.5, 0.55], None), (0.06, [1.05, 1.05, 1.05], O),
                                   (0.14, [1.5, 0.55, 1.5], None))},
        "flare": {"scale": between((0.03, [0.7, 0.4, 0.7], None), (0.1, [1.1, 1, 1.1], O), (0.19, [0.75, 1.1, 0.75], None))},
        "wave_thick": {"scale": between((0.02, [0.4, 1, 0.4], None), (0.14, [1, 1, 1], O))},
        "wave_broken": {"scale": between((0.142, [1, 1, 1], None), (0.3, [1, 1, 1], None))},
        "wave_bits": {"scale": between((0.302, [1, 1, 1], None), (0.6, [1, 1, 1], None))},
    }
    for k in range(STOMP_SHARDS):
        azimuth, far, low, high = stomp_shard(k)
        dx, _, dz = toward(azimuth, 0)
        start = 0.15 + 0.01 * (k % 3)
        end = 0.82 + 0.03 * (k % 3)
        # up, then down to the ground as a drop, at the height it started from
        bones[f"shard_{k}"] = {
            "position": [(0, shift(0, -6, 0), None), (start, shift(0, -6, 0), None),
                         (0.34, shift(3 * dx, high - 2, 3 * dz), "easeOutQuad"), (0.42, shift(5 * dx, high, 5 * dz), O),
                         (end, shift(11 * dx, 1 - low, 11 * dz), I)],
            "scale": scale((start, [0.7, 0.8, 0.7], None), (start + 0.08, [1, 2.4, 1], O), (0.34, [0.7, 1.7, 0.7], S),
                           (0.44, [0.55, 0.6, 0.55], S), (end - 0.1, [0.5, 0.75, 0.5], None), (end, 0, I))}
    for k in range(STOMP_ROCKS):
        azimuth, size, out, up = stomp_rock(k)
        dx, _, dz = toward(azimuth, 0)
        start = 0.02 + 0.01 * (k % 3)
        position, _, landed = thrown((out * dx, up, out * dz), 330, start, 0.8, steps=8)
        side = 1 if k % 2 else -1
        bones[f"rock_{k}"] = {
            "position": position,
            "scale": scale((start, 0.4, None), (start + 0.06, 1.05, O), (0.34, 1, None), (0.5, 0.6, S),
                           (0.64 + 0.02 * (k % 3), 0, I)),
            "rotation": [(0, NOTHING, None), (start, NOTHING, None), (0.66, [150 * side, 60, 90 * side], None)]}
    for k in range(PEBBLES):
        dx, _, dz = toward(360 * k / PEBBLES + 20, 0)
        out, up = 20 + 8 * (k % 3), 84 + 14 * ((k * 2) % 3)
        position, _, landed = thrown((out * dx, up, out * dz), 330, 0.1, 0.85, floor=-1.5)
        bones[f"pebble_{k}"] = {
            "position": position,
            "scale": scale((0.1, 0.5, None), (0.16, 1.1, O), (landed, 0.9, None), (min(landed + 0.08, 0.93), 0, I)),
            "rotation": [(0, NOTHING, None), (0.1, NOTHING, None), (landed, [260, 120, 0], None)]}
    return {"length": STOMP_LENGTH, "loop": "hold", "bones": bones}


# --- the gob ----------------------------------------------------------------------------------------------------------

GLOB_IDLE = 0.6
GLOB_DROPS = 5


def glob_paint(ctx):
    """The gob of f20: lime at its front, blue behind with streaks of lime running back, its underside darker."""
    x, y, z = ctx.model
    # lanes along it, around it: how far back each runs lime
    lane = int((math.atan2(y, x) + math.pi) / (2 * math.pi) * 12)
    run = -2.2 + 1.4 * noise(lane, 0, 0, 95) + (5 if lane % 4 == 1 else 0)
    return goo(SNOT if z < run else SNOT_BLUE)(ctx)


def snot_glob():
    model = kit.Model("snot_glob")
    root = model.bone("root", (0, 0, 0))
    glob = model.bone("glob", (0, 0, 0), parent=root)
    # round: 7 pixels across
    for name, half_x, half_y, z0, z1 in (("wide", 3.5, 2.5, -2, 3), ("tall", 2.5, 3.5, -2, 3), ("front", 2.5, 2.5, -4, 4)):
        model.cube(glob, (-half_x, -half_y, z0), (half_x, half_y, z1), glob_paint, name=name)
    glowing([model.cube(glob, (-2, 3.56, -2), (0, 3.56, -1), fam.solid(SNOT["glint"]), name="shine"),
             model.cube(glob, (-2, 1, -4.06), (0, 2, -4.06), fam.solid(SNOT["glint"]), name="shine_front")])
    tail = model.bone("tail", (0, 0, 3), parent=glob)
    model.cube(tail, (-2, -2, 4), (2, 2, 7), goo(SNOT_BLUE), name="tail")
    tail_end = model.bone("tail_end", (0, 0, 7), parent=tail)
    model.cube(tail_end, (-1, -1, 7), (1, 1, 11), goo(SNOT), name="tail_end")
    # ragged strands beside it
    for k, (x, y) in enumerate(((2.5, 1), (-2.5, 0), (0, -2.5))):
        model.cube(tail, (x - 0.5, y - 0.5, 2), (x + 0.5, y + 0.5, 8 + k % 2), goo((SNOT, SNOT_BLUE, SNOT_GREEN)[k]),
                   name=f"strand_{k}")
    for k in range(GLOB_DROPS):
        place = glob_drop(k)
        drop = model.bone(f"drop_{k}", place, parent=root)
        droplet(model, drop, place, 1 + k % 2, 3, (SNOT, SNOT_GREEN, SNOT_BLUE)[k % 3], f"drop_{k}", glint=k % 2 == 1)
    return model


def glob_drop(k):
    a = 2 * math.pi * k / GLOB_DROPS + 0.4
    return round(1.8 * math.cos(a), 1), round(1.8 * math.sin(a), 1), 6


def glob_animation():
    """It wobbles, squashed one way then the other, its tail swinging, drops left behind it."""
    length = GLOB_IDLE
    bones = {
        "glob": {"scale": [(0, [1.08, 0.94, 1], None), (length / 4, [1, 1, 1.12], S), (length / 2, [0.94, 1.1, 0.98], S),
                           (length * 3 / 4, [1.02, 1, 1.12], S), (length, [1.08, 0.94, 1], S)],
                 "rotation": [(0, [0, 0, -8], None), (length / 2, [0, 0, 8], S), (length, [0, 0, -8], S)]},
        "tail": {"rotation": [(0, [10, 8, 0], None), (length / 2, [-10, -8, 0], S), (length, [10, 8, 0], S)]},
        "tail_end": {"rotation": [(0, [-14, 12, 0], None), (length / 2, [14, -12, 0], S), (length, [-14, 12, 0], S)]},
    }
    for k in range(GLOB_DROPS):
        x, y, _ = glob_drop(k)
        start = k * length / GLOB_DROPS
        bones[f"drop_{k}"] = {
            "position": cycle([(0, NOTHING, None), (0.5, shift(1.2 * x, 1.2 * y - 3, 15), None), (0.51, NOTHING, None)],
                              start, length),
            "scale": cycle([(0, NOTHING, None), (0.08, [1, 1, 1], None), (0.5, NOTHING, None), (0.59, NOTHING, None)],
                           start, length)}
    return {"length": length, "loop": "loop", "bones": bones}


# --- the splash of the gob --------------------------------------------------------------------------------------------

SPLASH_LENGTH = 1.08
# the zone that hurts: 1.6 blocks
SPLASH_RADIUS = 25.6
SPLASH_EDGE = splat(SPLASH_RADIUS - 0.4, 10, 2, short=0.8)
SPLASH_SPOTS = spots(SPLASH_RADIUS - 0.4, 7, 2)
SPLASH_DROPS = 9
SPLASH_TONGUES = 9
SPLASH_COLORS = (SNOT, SNOT_BLUE, SNOT_GREEN)


def in_spots(places, x, z):
    return any(math.hypot(x - sx, z - sz) < size for sx, sz, size in places)


def snot_puddle(ctx):
    """Lime along its edge, blue in its middle, the lime running into it in streaks, green where they meet."""
    x, z = ctx.model[0], ctx.model[2]
    r, angle = math.hypot(x, z), math.atan2(z, x)
    edge = SPLASH_EDGE(angle)
    if r > edge:
        return SNOT["mid"] if in_spots(SPLASH_SPOTS, x, z) else CLEAR
    if r > edge - 1.2:
        return SNOT["shade"]
    lane = (angle / (2 * math.pi)) % 1 * 17
    k = int(lane)
    reach = edge - 3.5 - 2.5 * noise(k, 0, 0, 97)
    if k % 3 == 0 and abs(lane - k - 0.5) < 0.1 + 0.4 * r / SPLASH_RADIUS:
        reach = 7 + 5 * noise(k, 1, 0, 97)
    if r > reach:
        return SNOT["light"] if r < edge - 2.4 and noise(k, 2, 0, 97) > 0.6 else SNOT["mid"]
    if r > reach - 1.2:
        return SNOT_GREEN["mid"]
    return SNOT_BLUE["light"] if 5 < r < 6.4 and math.cos(angle + 2.3) > 0.1 else SNOT_BLUE["mid"]


def puddle_shine(ctx):
    """What shines on it: its wet edge, faintly, and short dashes on the side the light comes from."""
    x, z = ctx.model[0], ctx.model[2]
    r, angle = math.hypot(x, z), math.atan2(z, x)
    if 18 < r < 19.2 and math.cos(angle + 2.2) > 0.9 or 13 < r < 14 and math.cos(angle - 0.4) > 0.93:
        return SNOT["glint"]
    edge = SPLASH_EDGE(angle)
    return (214, 240, 96, 110) if edge - 2.4 < r < edge - 1.2 else CLEAR


def tongue(model, bone, foot, azimuth, lean, height, colors, name):
    """A tongue of a crown thrown up around a splash, leaning out of it: wide at its foot, a thin neck, a drop at its tip."""
    x, y, z = foot
    turned = {"rotation": (-lean, azimuth, 0), "origin": foot}
    model.cube(bone, (x - 2.5, y, z - 1), (x + 2.5, y + 3, z + 1), goo(colors), name=f"{name}_foot", **turned)
    model.cube(bone, (x - 1, y + 3, z - 1), (x + 1, y + height - 3, z + 1), goo(colors), inflate=-0.1,
               name=f"{name}_neck", **turned)
    model.cube(bone, (x - 1.5, y + height - 3, z - 1.5), (x + 1.5, y + height, z + 1.5), goo(colors),
               name=f"{name}_tip", **turned)


def splash_drop(k):
    """The velocity of a drop leaving the crown, in pixels a second, and where it leaves it."""
    out, up = 22 + 6 * (k % 3), 62 + 14 * ((k * 2) % 3)
    dx, _, dz = toward(360 * k / SPLASH_DROPS + 12, 0)
    return (out * dx, up, out * dz), (round(10 * dx, 1), 8, round(10 * dz, 1))


def snot_splash():
    model = kit.Model("snot_splash")
    root = model.bone("root", (0, 0, 0))
    puddle = model.bone("puddle", (0, 0, 0), parent=root)
    model.cube(puddle, (-26, 0.3, -26), (26, 0.3, 26), snot_puddle, name="puddle")
    glowing([model.cube(puddle, (-26, 0.6, -26), (26, 0.6, 26), puddle_shine, name="shine")])
    # the gob flattening in the middle
    mound = model.bone("mound", (0, 0, 0), parent=root)
    model.cube(mound, (-5, 0, -4), (5, 3, 4), goo(SNOT_BLUE), rotation=(0, 20, 0), name="mound")
    model.cube(mound, (-4, 0, -5), (4, 4, 5), goo(SNOT), rotation=(0, 55, 0), name="mound_top")
    crown = model.bone("crown", (0, 0, 0), parent=root)
    for k in range(SPLASH_TONGUES):
        azimuth = 360 * (k + 0.4 * noise(k, 5, 0, 97)) / SPLASH_TONGUES
        dx, _, dz = toward(azimuth, 0)
        tongue(model, crown, (round(8 * dx, 1), 0, round(8 * dz, 1)), azimuth, 24 + 5 * (k % 3), 8 + (k * 2) % 5,
               SPLASH_COLORS[k % 3], f"tongue_{k}")
    for k in range(SPLASH_DROPS):
        velocity, place = splash_drop(k)
        drop = model.bone(f"drop_{k}", place, parent=root, rotation=aim(velocity))
        droplet(model, drop, place, 2 + (k % 3 == 0), 4 + k % 2, SPLASH_COLORS[k % 3], f"drop_{k}")
    return model


def splash_animation():
    """The gob of f20-25 on the ground: it flattens, throws up a crown of tongues that break into drops, its puddle is
    spread at tick 4, then shrinks away from tick 14."""
    bones = {
        "puddle": {"scale": scale((0, [0.25, 1, 0.25], None), (0.2, [1, 1, 1], O), (0.7, [1, 1, 1], None),
                                  (1.05, [0, 1, 0], I))},
        "mound": {"scale": scale((0, [0.7, 1.5, 0.7], None), (0.08, [1.2, 0.9, 1.2], O), (0.26, [1.5, 0, 1.5], S),
                                 (0.262, 0, None))},
        "crown": {"scale": scale((0.02, [0.45, 0.15, 0.45], None), (0.12, [1, 1.1, 1], O), (0.2, [1.25, 0.9, 1.25], S),
                                 (0.32, [1.5, 0, 1.5], I), (0.322, 0, None))},
    }
    for k in range(SPLASH_DROPS):
        start = 0.1 + 0.01 * (k % 4)
        position, rotation, landed = thrown(splash_drop(k)[0], 420, start, 0.8, floor=-7.5)
        bones[f"drop_{k}"] = {
            "position": position, "rotation": rotation,
            "scale": scale((start, 0.4, None), (start + 0.06, [1, 1, 1.25], O), (landed, 1, None),
                           (landed + 0.06, [1.6, 0.2, 1.6], O), (landed + 0.14, 0, I))}
    return {"length": SPLASH_LENGTH, "loop": "hold", "bones": bones}


# --- the web ----------------------------------------------------------------------------------------------------------

WEB_IDLE = 1.2
WEB = {"light": rgb("#f6f4ea"), "mid": rgb("#e2dfd2"), "shade": rgb("#c3c0b4"), "dark": rgb("#a3a196")}


# the threads of the star: (its direction, its length), the longest ones 0.45 block from end to end
WEB_THREADS = ((0, 0, 8), (90, 0, 8), (0, 90, 8), (45, 34, 7), (-45, 34, 7), (135, 34, 6), (-135, 34, 7))


def web_knot(ctx):
    if ctx.normal[1] > 0.5:
        return WEB["light"]
    return WEB["shade"] if ctx.normal[1] < -0.5 else WEB["light"] if ctx.j == 0 else WEB["mid"]


def web_ball():
    model = kit.Model("web_ball")
    root = model.bone("root", (0, 0, 0))
    web = model.bone("web", (0, 0, 0), parent=root, rotation=(12, 20, 8))
    ball(model, web, (0, 0, 0), 3, web_knot, "knot")
    for k, (azimuth, elevation, length) in enumerate(WEB_THREADS):
        model.cube(web, (-0.5, -0.5, -length / 2), (0.5, 0.5, length / 2), lit(WEB), rotation=(elevation, azimuth, 0),
                   inflate=-0.16 - 0.03 * (k % 2), name=f"thread_{k}")
    # the web between them: threads across from one to the next, in the three planes of the star
    for k in range(4):
        a = 45 + 90 * k
        x, y = round(1.5 * math.cos(math.radians(a)) * 1.2, 2), round(1.5 * math.sin(math.radians(a)) * 1.2, 2)
        strand = {"inflate": -0.24}
        model.cube(web, (x - 2, y - 0.5, -0.5), (x + 2, y + 0.5, 0.5), lit(WEB), rotation=(0, 0, a + 90), name=f"web_{k}",
                   **strand)
        model.cube(web, (-0.5, y - 0.5, x - 2), (0.5, y + 0.5, x + 2), lit(WEB), rotation=(90 - a, 0, 0),
                   name=f"web_side_{k}", **strand)
    return model


def web_animation():
    """It rocks and stretches a little, sticky: it must do flying as well as stuck on somebody."""
    length = WEB_IDLE
    return {"length": length, "loop": "loop", "bones": {
        "web": {"rotation": [(0, [-5, 0, -7], None), (length / 2, [5, 0, 7], S), (length, [-5, 0, -7], S)],
                "scale": [(0, [1, 1, 1], None), (length / 4, [1.06, 0.95, 1.04], S), (length / 2, [1, 1, 1], S),
                          (length * 3 / 4, [0.96, 1.06, 0.97], S), (length, [1, 1, 1], S)]}}}


# --- the vomit of the arachnausea -------------------------------------------------------------------------------------

JET_LENGTH = 0.78
# where it falls: 2 blocks ahead, 0.8 block under its mouth
JET_AHEAD, JET_FALL = 32, 12.8
JET_FLIGHT = 0.28
JET_GRAVITY = 800
# f14-18: a yellow olive, its edge a brighter lime, its glints yellow
ACID = {"light": rgb("#b9c624"), "mid": rgb("#a8b620"), "shade": rgb("#86921a"), "side": rgb("#d0de32"),
        "streak": rgb("#dcf02e"), "glint": (244, 246, 70, 245)}
# the gobs of the jet: (when it leaves, width, length, azimuth, how much faster up)
JET = [(0.0, 3, 5, 0, 12), (0.025, 5, 6, 4, -4), (0.045, 4, 7, -5, 14), (0.07, 6, 6, 0, 2), (0.095, 4, 8, 5, 12),
       (0.12, 6, 6, -3, -6), (0.145, 4, 8, 3, 10), (0.17, 5, 6, -2, 0), (0.2, 3, 8, 1, 8), (0.225, 4, 5, -1, -2),
       (0.25, 2, 8, 0, 4), (0.28, 2, 7, 1, 0)]
# what it throws aside, like the curls of f15-17, and what drips under it: (when it leaves, width, length, its velocity:
# azimuth, ahead, up)
JET_FORKS = [(0.03, 3, 6, 24, 78, 128), (0.06, 3, 7, -26, 72, 146), (0.09, 3, 5, 14, 84, 160), (0.13, 2, 5, -15, 80, 130),
             (0.17, 2, 5, 33, 66, 120), (0.06, 2, 4, 5, 62, 40), (0.11, 1, 4, -8, 78, 30), (0.16, 2, 4, 4, 48, 50),
             (0.22, 1, 4, -3, 66, 46)]
JET_DROPS = 5
JET_EDGE = splat(11, 7, 5, short=0.66)
JET_SPOTS = spots(13, 6, 3)


def acid_paint(ctx):
    """The vomit: an olive yellow with lime streaks running along it, its lower half dark."""
    if ctx.normal[1] > 0.5:
        return ACID["streak"] if ctx.i % 3 == 1 and ctx.j % 5 < 3 else ACID["light"]
    if ctx.normal[1] < -0.5:
        return ACID["shade"]
    if ctx.j == 0:
        return ACID["streak"]
    return ACID["side"] if ctx.j < ctx.h - 1 else ACID["mid"]


def jet_gobs():
    """(when it leaves, width, length, velocity in pixels a second) of each gob, those of the jet falling at its end."""
    up = JET_GRAVITY * JET_FLIGHT / 2 - JET_FALL / JET_FLIGHT
    gobs = [(start, width, length, azimuth, JET_AHEAD / JET_FLIGHT, up + lift)
            for start, width, length, azimuth, lift in JET]
    out = []
    for start, width, length, azimuth, ahead, rise in gobs + JET_FORKS:
        dx, _, dz = toward(azimuth, 0)
        out.append((start, width, length, (ahead * dx, rise, ahead * dz)))
    return out


def acid_puddle(ctx):
    x, z = ctx.model[0], ctx.model[2] + JET_AHEAD
    r, angle = math.hypot(x, z), math.atan2(z, x)
    edge = JET_EDGE(angle)
    if r > edge:
        return ACID["mid"] if in_spots(JET_SPOTS, x, z) else CLEAR
    return ACID["light"] if r > edge - 1.2 else ACID["shade"] if 2.5 < r < 4 and math.cos(angle) > 0 else ACID["mid"]


def jet_drop(k):
    """The velocity of a drop of the splash at its end."""
    dx, _, dz = toward(360 * k / JET_DROPS + 10, 0)
    return 30 * dx, 62 + 12 * (k % 3), 30 * dz - 6


def acid_jet():
    model = kit.Model("acid_jet")
    root = model.bone("root", (0, 0, 0))
    for k, (_, width, length, velocity) in enumerate(jet_gobs()):
        gob = model.bone(f"gob_{k}", (0, 0, 0), parent=root, rotation=aim(velocity))
        w = width / 2
        t = w - 0.5 if width > 3 else w
        if width > 3:
            model.cube(gob, (-w, 0.5 - w, 1 - length / 2), (w, w - 0.5, length / 2 - 1), acid_paint, name=f"gob_{k}")
        model.cube(gob, (-t, -w, -length / 2), (t, w, length / 2), acid_paint, name=f"gob_{k}_long")
        if width > 1:
            glowing([model.cube(gob, (-t, w + 0.06, -length / 2), (1 - t, w + 0.06, length / 2 - 2),
                                fam.solid(ACID["glint"]), name=f"gob_{k}_glint")])
    end = (0, -JET_FALL, -JET_AHEAD)
    puddle = model.bone("puddle", end, parent=root)
    model.cube(puddle, (-13, 0.3 - JET_FALL, -13 - JET_AHEAD), (13, 0.3 - JET_FALL, 13 - JET_AHEAD), acid_puddle,
               name="puddle")
    for k in range(JET_DROPS):
        drop = model.bone(f"drop_{k}", end, parent=root, rotation=aim(jet_drop(k)))
        droplet(model, drop, end, 1 + k % 2, 3 + k % 2, ACID, f"drop_{k}")
    return model


def jet_animation():
    """Like the AnimAttaque1 of the arachnausea: it gushes out, thick (f14-15), throws curls aside (f16-17), thins down to
    a thread (f18) and its last drops fall (f19-21); where it falls, it splashes."""
    bones = {}
    for k, (start, _, _, velocity) in enumerate(jet_gobs()):
        position, rotation, landed = thrown(velocity, JET_GRAVITY, start, 0.7, floor=1 - JET_FALL, steps=7)
        bones[f"gob_{k}"] = {
            "position": position, "rotation": rotation,
            "scale": scale((start, [0.5, 0.5, 0.6], None), (start + 0.08, [0.85, 0.85, 1], O),
                           (start + 0.2, [1.1, 1.1, 1.05], None), (landed, [1, 1, 0.9], None), (landed + 0.05, 0, I))}
    bones["puddle"] = {"scale": scale((0.27, [0.3, 1, 0.3], None), (0.38, [0.9, 1, 0.9], O), (0.56, [1, 1, 1], None),
                                      (0.76, [0, 1, 0], I))}
    for k in range(JET_DROPS):
        start = 0.3 + 0.035 * k
        position, rotation, landed = thrown(jet_drop(k), 420, start, 0.74, floor=0.5)
        bones[f"drop_{k}"] = {"position": position, "rotation": rotation,
                              "scale": scale((start, 0.5, None), (start + 0.05, 1.1, O), (landed - 0.02, 0.9, None),
                                             (min(landed + 0.05, 0.77), 0, I))}
    return {"length": JET_LENGTH, "loop": "hold", "bones": bones}


# --- the dust of the arachmutated -------------------------------------------------------------------------------------

# white dust in a blue light (f9-17)
DUST = {"high": rgb("#ffffff"), "light": rgb("#eff0fb"), "mid": rgb("#d2d4f0"), "shade": rgb("#b0b3e2"),
        "dark": rgb("#9094cc")}
DASH = [(255, 255, 255, 245), (226, 228, 255, 235), (176, 178, 250, 220)]

WHIRL_LENGTH = 1.45
# 8 panels 9 pixels wide: a column 1.36 block wide; (its foot, its height, how fast it turns) of each of its bands
WHIRL_PANELS, WHIRL_WIDTH = 8, 9
BANDS = ((2, 9, 400), (12, 9, 330), (21, 9, 420))
# how each band leans: (x, z), like the flat rings of f13-17
BAND_LEANS = ((7, 4), (-6, 6), (5, -8))
MOTES = 10
WHIRL_PUFFS = 5
# what is thrown ahead with the whirl: (x, y, size, how much later)
WHIRL_GUSTS = ((0, 9, 7, 0), (-7, 15, 5, 0.06), (7, 18, 6, 0.1), (2, 22, 5, 0.16), (-5, 5, 5, 0.13))


def dashes(density, seed):
    """The dust of f7-17: short dashes one behind the other, in rows, some white, some blue. density: how many of them are
    there, from 0 to 1."""
    around = WHIRL_PANELS * WHIRL_WIDTH

    def paint(u, up):
        row = int(up)
        if row % 2:
            return CLEAR
        across = int(u * WHIRL_WIDTH + 5 * row) % around
        k, within = divmod(across, 8)
        if noise(k, row, seed, 99) > density or within >= 3 + 3 * noise(k, row, seed, 100):
            return CLEAR
        return DASH[int(2.99 * noise(k, row, seed, 101))]

    return paint


def mote(model, bone, at, size, colors, name):
    model.cube(bone, tuple(c - size / 2 for c in at), tuple(c + size / 2 for c in at), lit(colors), name=name)


def dust_whirl():
    model = kit.Model("dust_whirl")
    root = model.bone("root", (0, 0, 0))
    whirl = model.bone("whirl", (0, 0, 0), parent=root)
    for k, (y, height, _) in enumerate(BANDS):
        leaning = model.bone(f"lean_{k}", (0, y, 0), parent=whirl, rotation=(BAND_LEANS[k][0], 0, BAND_LEANS[k][1]))
        band = model.bone(f"band_{k}", (0, y, 0), parent=leaning)
        for name, density in (("thick", 0.7), ("thin", 0.38)):
            picture = model.bone(f"band_{k}_{name}", (0, y, 0), parent=band)
            glowing(fence(model, picture, WHIRL_PANELS, WHIRL_WIDTH, height, dashes(density, k), f"band_{k}_{name}", y=y,
                          lean=10))
    for k in range(MOTES):
        turn = model.bone(f"turn_{k}", (0, 0, 0), parent=whirl, rotation=(0, 360 * k / MOTES, 0))
        place = (0, 2, -10.5 - 2 * (k % 3))
        mote(model, model.bone(f"mote_{k}", place, parent=turn, rotation=(0, 45, 0)), place, 1 + k % 2, DUST, f"mote_{k}")
    for k in range(WHIRL_PUFFS):
        x, z = whirl_puff(k)
        puff = model.bone(f"puff_{k}", (x, 0, z), parent=root)
        cloudlet(model, puff, (x, 0, z), 6 + k % 2, 5, soft(DUST, 0, 5), f"puff_{k}")
    for k, (x, y, size, _) in enumerate(WHIRL_GUSTS):
        gust = model.bone(f"gust_{k}", (x, y, -8), parent=root, rotation=(0, 30 * k, 0))
        ball(model, gust, (x, y, -8), size, dust_paint(k), f"gust_{k}")
    return model


def dust_paint(k):
    """A lump of dust, each of its own white or blue, barely darker below: the game shades it enough."""
    top, side, below = (("high", "high", "light"), ("light", "light", "mid"), ("high", "light", "mid"),
                        ("mid", "mid", "shade"))[k % 4]
    return lambda ctx: DUST[top if ctx.normal[1] > 0.5 else below if ctx.normal[1] < -0.5 else side]


def whirl_puff(k):
    dx, _, dz = toward(360 * k / WHIRL_PUFFS, 0)
    return round(9 * dx, 1), round(9 * dz, 1)


def whirl_animation():
    """Like the AnimAttaque1 of the arachmutated: dust lifts around its feet (f5), turns faster and rises with it, blue
    (f7-17); from tick 14 it is thrown ahead, wider and thinner."""
    throw = 0.7
    bones = {"whirl": {
        "position": [(0, NOTHING, None), (throw, NOTHING, None), (WHIRL_LENGTH - 0.05, shift(0, 2, -34), I)],
        "scale": [(0, [1, 1, 1], None), (throw, [1, 1, 1], None), (WHIRL_LENGTH - 0.05, [1.25, 1.1, 1.3], None)]}}
    for k, (y, _, turn) in enumerate(BANDS):
        start = 0.06 * k
        end = 1.22 + 0.08 * ((k * 2) % 3)
        bones[f"band_{k}"] = {
            "rotation": [(0, NOTHING, None), (WHIRL_LENGTH, [0, -turn * WHIRL_LENGTH, 0], None)],
            "position": [(0, shift(0, -y, 0), None), (start, shift(0, -y, 0), None), (0.4 + 0.06 * k, NOTHING, O),
                         (WHIRL_LENGTH, shift(0, 2, 0), None)],
            "scale": scale((start, [0.75, 0.3, 0.75], None), (start + 0.24, [1.05, 1, 1.05], O),
                           (end - 0.14, [1, 1, 1], None),
                           (end, 0, I))}
        # fewer and fewer of them
        thin = throw + 0.1 + 0.07 * k
        bones[f"band_{k}_thick"] = {"scale": between((0, 1, None), (thin, 1, None))}
        bones[f"band_{k}_thin"] = {"scale": between((thin + 0.002, 1, None), (1.4, 1, None))}
    for k in range(MOTES):
        start = 0.05 * (k % 5)
        end = 1.1 + 0.07 * (k % 5)
        bones[f"turn_{k}"] = {"rotation": [(0, NOTHING, None), (end, [0, -480 * end, 0], None)],
                              "position": [(0, NOTHING, None), (start, NOTHING, None), (end, [0, 14 + 4 * (k % 4), 0], O)]}
        bones[f"mote_{k}"] = {"scale": scale((start, 0.3, None), (start + 0.1, 1.2, O), (end - 0.3, 1, None), (end, 0, I))}
    for k in range(WHIRL_PUFFS):
        x, z = whirl_puff(k)
        start, end = 0.02 * k, 0.5 + 0.03 * (k % 3)
        bones[f"puff_{k}"] = {
            "position": [(0, shift(-0.5 * x, 0, -0.5 * z), None), (start, shift(-0.5 * x, 0, -0.5 * z), None),
                         (end, shift(0.35 * x, 3, 0.35 * z), O)],
            "scale": scale((start, 0.3, None), (start + 0.14, 1.05, O), (end, 0, I))}
    for k, (x, y, _, late) in enumerate(WHIRL_GUSTS):
        start, end = throw - 0.04 + late, 1.26 + late
        bones[f"gust_{k}"] = {
            "position": [(0, NOTHING, None), (start, NOTHING, None), (end, shift(0.6 * x, 0.2 * y, -27), None)],
            "rotation": [(0, NOTHING, None), (start, NOTHING, None), (end, [-240, 60, 0], None)],
            "scale": scale((start, 0.2, None), (start + 0.16, 1.15, O), (start + 0.32, 1, S), (end, 0, I))}
    return {"length": WHIRL_LENGTH, "loop": "hold", "bones": bones}


# --- the gust of dust -------------------------------------------------------------------------------------------------

GUST_IDLE = 0.8
GUST_STREAKS = 6
GUST_CRUMBS = 4
# (x, y, z, size) of each lump of the ball, 0.7 block wide
GUST_LUMPS = ((0, 0, 0, 8), (2.8, 2.2, -2.3, 5), (-3.1, -1.7, -1.9, 5), (0.6, -2.9, 2.2, 5), (-1.8, 3.1, 1.6, 5),
              (3.4, -2.3, 2.1, 4))


def dust_gust():
    model = kit.Model("dust_gust")
    root = model.bone("root", (0, 0, 0))
    lean = model.bone("lean", (0, 0, 0), parent=root, rotation=(0, 0, 20))
    tumbling = model.bone("ball", (0, 0, 0), parent=lean)
    for k, (x, y, z, size) in enumerate(GUST_LUMPS):
        ball(model, tumbling, (x, y, z), size, dust_paint((1, 0, 3, 2, 0, 1)[k]), f"lump_{k}")
    # dashes of light turning around it, the way it tumbles
    around = model.bone("around", (0, 0, 0), parent=lean, rotation=(0, 0, 90))
    glowing(fence(model, around, 8, 5, 7, gust_dashes, "around", y=-3.5))
    for k in range(GUST_STREAKS):
        a = 2 * math.pi * k / GUST_STREAKS + 0.3
        x, y = round(3.8 * math.cos(a), 1), round(3.8 * math.sin(a), 1)
        streak = model.bone(f"streak_{k}", (x, y, 3), parent=root)
        glowing([model.cube(streak, (x - 0.5, y - 0.5, 3), (x + 0.5, y + 0.5, 11 + 2 * (k % 3)), fam.solid(DASH[k % 3]),
                            inflate=-0.15, name=f"streak_{k}")])
    for k in range(GUST_CRUMBS):
        a = 2 * math.pi * k / GUST_CRUMBS
        place = (round(3 * math.cos(a), 1), round(3 * math.sin(a), 1), 4)
        mote(model, model.bone(f"crumb_{k}", place, parent=root, rotation=(30, 40, 0)), place, 2, DUST, f"crumb_{k}")
    return model


def gust_dashes(u, up):
    row = int(up)
    across = int(u * 5 + 3 * row) % 40
    k, within = divmod(across, 8)
    if row % 2 or noise(k, row, 5, 103) > 0.6 or within >= 4:
        return CLEAR
    return DASH[int(2.99 * noise(k, row, 5, 104))]


def gust_animation():
    """It tumbles forward, streaks of dust left behind it."""
    length = GUST_IDLE
    bones = {
        "ball": {"rotation": [(0, NOTHING, None), (length, [360, 0, 0], None)],
                 "scale": [(0, [1, 1, 1], None), (length / 2, [1.07, 1.07, 1.07], S), (length, [1, 1, 1], S)]},
        "around": {"rotation": [(0, NOTHING, None), (length, [0, 360, 0], None)]},
    }
    for k in range(GUST_STREAKS):
        start = ((k * 5) % GUST_STREAKS) * length / GUST_STREAKS
        bones[f"streak_{k}"] = {
            "position": cycle([(0, NOTHING, None), (0.5, [0, 0, 9], None), (0.51, NOTHING, None)], start, length),
            "scale": cycle([(0, [1, 1, 0], None), (0.16, [1, 1, 1.1], None), (0.5, [0.4, 0.4, 0], None),
                            (0.79, [1, 1, 0], None)], start, length)}
    for k in range(GUST_CRUMBS):
        a = 2 * math.pi * k / GUST_CRUMBS
        start = k * length / GUST_CRUMBS
        bones[f"crumb_{k}"] = {
            "position": cycle([(0, NOTHING, None), (0.6, shift(2 * math.cos(a), 2 * math.sin(a), 13), None),
                               (0.61, NOTHING, None)], start, length),
            "scale": cycle([(0, NOTHING, None), (0.1, [1.1, 1.1, 1.1], None), (0.6, NOTHING, None), (0.79, NOTHING, None)],
                           start, length)}
    return {"length": length, "loop": "loop", "bones": bones}


# --- the flash of the Regard Effrayant --------------------------------------------------------------------------------

DREAD_LENGTH = 0.87
# the ring of dust goes 1.8 blocks around its feet
DREAD_RADIUS = 28.8
DREAD_PUFFS = 13
DREAD_SPARKS = 12
BOLT = {"core": (255, 255, 255, 252), "foot": (252, 232, 152, 248), "edge": (226, 226, 206, 150)}
DREAD_HALO = (244, 242, 176)
PALE_DUST = {"high": rgb("#ffffff"), "light": rgb("#fdfdf6"), "mid": rgb("#eeeee2"), "shade": rgb("#d8d8ca"),
             "dark": rgb("#bcbcae")}
# the star of the bolt (see rays), and its stem down to the ground: (up, across)
BOLT_STAR = ((92, 11, 2.6), (28, 9, 2.4), (188, 11, 2.4), (-38, 7, 2.2), (222, 8, 2))
STEM = ((0, -0.5), (4, 2.5), (8, -0.5), (13, 2), (18, 0), (23, 0))


def bolt_paint(ctx):
    """The bolt of f21-25: a star of white light over the arachmutated, a crooked stem down to the ground, yellow at its
    foot, a pale edge around it."""
    across, up = plane_coords(ctx)

    def reach(x, y):
        """How deep inside the bolt a point is, in pixels."""
        star = 3.6 - math.hypot(x, y - 23)
        for angle, length, half in BOLT_STAR:
            a = math.radians(angle)
            along, off = x * math.cos(a) + (y - 23) * math.sin(a), abs((y - 23) * math.cos(a) - x * math.sin(a))
            if 0 < along < length:
                star = max(star, half * (1 - along / length) + 0.3 - off)
        stem = -9
        for (y0, x0), (y1, x1) in zip(STEM, STEM[1:]):
            if y0 <= y <= y1:
                stem = 0.9 + 1.4 * (y / 23) ** 2 - abs(x - x0 - (x1 - x0) * (y - y0) / (y1 - y0))
        return max(star, stem)

    depth = reach(across, up)
    if depth > 0:
        return mix(BOLT["foot"], BOLT["core"], min(1, max(0, (up - 3) / 9)))
    return BOLT["edge"] if depth > -1.1 else CLEAR


def arcs(radius, seed, gaps):
    """The broken circles of f21-27: arcs of white light with a pale edge."""

    def paint(ctx):
        across, up = from_middle(ctx)
        r, angle = math.hypot(across, up), math.atan2(up, across)
        k = int((angle + math.pi) / (2 * math.pi) * 15)
        # none over the star
        if noise(k, seed, 0, 105) < gaps or math.sin(angle) > 0.8:
            return CLEAR
        off = abs(r - radius + 1.6 - 0.8 * math.sin(5 * angle + seed))
        return BOLT["core"] if off < 0.5 else BOLT["edge"] if off < 1.2 else CLEAR

    return paint


def dread_puff(k):
    """(direction, size) of a puff of the ring."""
    azimuth = 360 * (k + 0.35 * noise(k, 0, 0, 106)) / DREAD_PUFFS
    return azimuth, toward(azimuth, 0), 5 + (k * 2) % 3


def dread_flash():
    model = kit.Model("dread_flash")
    root = model.bone("root", (0, 0, 0))
    ground = model.bone("ground", (0, 0, 0), parent=root)
    glowing([model.cube(ground, (-22, 0.4, -22), (22, 0.4, 22), glow_disc(22, DREAD_HALO, 120), name="ground")])
    heart = model.bone("ball", (0, 8, 0), parent=root)
    light_ball(model, heart, 14, (0, 8, 0), (255, 250, 206, 235), "ball")
    halo = model.bone("halo", (0, 17, 0), parent=root)
    for k, turn in enumerate((20, 80, 140)):
        glowing([model.cube(halo, (-15, 2, 0), (15, 32, 0), glow_disc(15, DREAD_HALO, 80), rotation=(0, turn, 0),
                            name=f"halo_{k}")])
    bolt = model.bone("bolt", (0, 0, 0), parent=root)
    glow_planes(model, bolt, (0, 0, 0), 22, 34, bolt_paint, "bolt", rotation=(0, 25, 0))
    for k, (name, gaps) in enumerate((("thick", 0.45), ("thin", 0.68))):
        picture = model.bone(f"arcs_{name}", (0, 16, 0), parent=root)
        for j, turn in enumerate((28, -62)):
            glowing([model.cube(picture, (-17, -1, 0), (17, 33, 0), arcs(16, 3 * j + 1, gaps), rotation=(0, turn, 0),
                                name=f"arcs_{name}_{j}")])
    for k in range(DREAD_PUFFS):
        azimuth, (dx, _, dz), size = dread_puff(k)
        far = DREAD_RADIUS - size / 2
        x, z = round(far * dx, 1), round(far * dz, 1)
        # wider along the ring
        puff = model.bone(f"puff_{k}", (x, 0, z), parent=root, rotation=(0, azimuth, 0))
        cloudlet(model, puff, (x, 0, z), size, 4, soft(PALE_DUST, -1, 5), f"puff_{k}")
        cloudlet(model, puff, (x + (4 if k % 2 else -4), 0, z + 1), size - 2, 3, soft(PALE_DUST, -1, 5), f"puff_{k}_lobe")
    for k in range(DREAD_SPARKS):
        spark = model.bone(f"spark_{k}", (0, 6, 0), parent=root, rotation=aim(dread_spark(k)))
        cube = model.cube(spark, (-0.5, 5.5, -3), (0.5, 6.5, 0), fam.solid((252, 250, 196, 245)), inflate=-0.15,
                          name=f"spark_{k}")
        glowing([cube])
    return model


def dread_spark(k):
    return toward(360 * k / DREAD_SPARKS + 11, (4, 34, 18)[k % 3])


def dread_animation():
    """Like the AnimAttaque1 of the arachmutated: it slams down in a ball of pale light, dashes of light thrown out (f19),
    a bolt stands over it in a broken circle and a halo (f21-25), a low ring of dust spreads around (f21-31)."""
    bones = {
        "ground": {"scale": between((0, [0.4, 1, 0.4], None), (0.08, [1, 1, 1], O), (0.28, [1.05, 1, 1.05], None))},
        "ball": {"scale": scale((0, 0.6, None), (0.05, 1.15, O), (0.12, 0.7, S), (0.18, 0, I))},
        "bolt": {"scale": between((0.05, [0.8, 0.4, 0.8], None), (0.1, [1.05, 1.05, 1.05], O), (0.2, [0.95, 1, 0.95], S),
                                  (0.34, [0.3, 0.9, 0.3], I))},
        "halo": {"scale": scale((0.06, 0.5, None), (0.16, 1, O), (0.3, 1.1, S), (0.46, 0, I))},
        "arcs_thick": {"scale": between((0.06, 0.75, None), (0.18, 0.98, O))},
        "arcs_thin": {"scale": between((0.182, 0.98, None), (0.36, 1.08, None))},
    }
    for k in range(DREAD_PUFFS):
        _, (dx, _, dz), size = dread_puff(k)
        start = 0.03 + 0.005 * (k % 4)
        end = 0.74 + 0.03 * (k % 4)
        back = 9 - DREAD_RADIUS
        bones[f"puff_{k}"] = {
            "position": [(0, shift(back * dx, 0, back * dz), None), (start, shift(back * dx, 0, back * dz), None),
                         (0.4, NOTHING, "easeOutQuad"), (end, NOTHING, None)],
            "scale": scale((start, 0.4, None), (0.16, [1.1, 1.2, 1.1], O), (0.42, 1, S), (end, [0.2, 0, 0.2], I),
                           (end + 0.002, 0, None))}
    for k in range(DREAD_SPARKS):
        dx, dy, dz = dread_spark(k)
        far = 21 + 4 * (k % 3)
        bones[f"spark_{k}"] = {
            "position": [(0, shift(5 * dx, 5 * dy, 5 * dz), None),
                         (0.36, shift(far * dx, far * dy, far * dz), "easeOutQuad")],
            "scale": scale((0.01, [1, 1, 0.5], None), (0.08, [1.2, 1.2, 1.4], O), (0.3 + 0.02 * (k % 4), 0, I))}
    return {"length": DREAD_LENGTH, "loop": "hold", "bones": bones}


# --- its eyes ---------------------------------------------------------------------------------------------------------

GAZE_LENGTH = 0.77
# in front of the one it looks at: 0.9 block, and up from the middle of its body, for a player to see them without looking
# down, under what it aims at
GAZE_AHEAD, GAZE_UP = 14.4, 6
# the eyes of the arachmutated: yellowish white, ringed with dark violet, a small black pupil
EYE = {"white": (255, 252, 226, 252), "cream": (247, 237, 194, 250), "shade": (224, 210, 154, 250),
       "pupil": rgb("#0b0a10"), "ring": rgb("#3e2b47"), "ring_light": rgb("#58406a"),
       "fur": rgb("#505010"), "fur_dark": rgb("#26260a")}
# (across, up, size) of each, the one on its left (x > 0) a little bigger
GAZE_EYES = ((4.4, 0.5, 8), (-4.4, -0.5, 7))
GAZE_LINES = 6


def gaze_white(ctx):
    """Round, light on its top left, its edge darker."""
    x, y = ctx.local[0] - ctx.cube.params["x"], ctx.local[1] - ctx.cube.params["y"]
    if math.hypot(x + 1, y - 1) < 1.9:
        return EYE["white"]
    return EYE["shade"] if y < 0 and math.hypot(x, y) > ctx.cube.params["size"] / 2 - 1 else EYE["cream"]


def ring_paint(ctx):
    """Violet around the eye; behind, the fur it comes with, its lower half dark."""
    if ctx.normal[2] < -0.5:
        return EYE["fur"] if ctx.local[1] > ctx.cube.params["y"] + noise(ctx.i, 0, 0, 108) - 1 else EYE["fur_dark"]
    return EYE["ring_light"] if ctx.normal[1] > 0.5 else EYE["ring"]


def dread_gaze():
    model = kit.Model("dread_gaze")
    root = model.bone("root", (0, 0, 0))
    gaze = model.bone("gaze", (0, GAZE_UP, -GAZE_AHEAD), parent=root)
    for k, (x, up, size) in enumerate(GAZE_EYES):
        y, z, h = GAZE_UP + up, -GAZE_AHEAD, size / 2
        eye = model.bone(f"eye_{k}", (x, y, z), parent=gaze)
        where = {"x": x, "y": y, "size": size}
        # its ring, behind, and its white bulging towards the one it looks at (+z)
        for j, (w, t) in enumerate(((h + 1, h - 1), (h, h), (h - 1, h + 1))):
            model.cube(eye, (x - w, y - t, z - 1), (x + w, y + t, z), ring_paint, name=f"ring_{k}_{j}", y=y)
        for j, (w, t, out) in enumerate(((h, h - 1.5, 1), (h - 1.5, h, 1), (h - 1, h - 1, 2))):
            glowing([model.cube(eye, (x - w, y - t, z), (x + w, y + t, z + out), gaze_white, name=f"white_{k}_{j}",
                                **where)])
        pupil = model.bone(f"pupil_{k}", (x, y, z + 2), parent=eye)
        model.cube(pupil, (x - 1, y - 1, z + 2), (x + 1, y + 1, z + 3), fam.solid(EYE["pupil"]), name=f"pupil_{k}")
    for k in range(GAZE_LINES):
        # around them, standing in their plane
        angle = gaze_line(k)
        dx, dy = math.cos(math.radians(angle)), math.sin(math.radians(angle))
        place = (round(12.5 * dx, 1), GAZE_UP + round(9 * dy, 1), -GAZE_AHEAD)
        line = model.bone(f"line_{k}", place, parent=root, rotation=(0, 0, angle))
        x, y, z = place
        glowing([model.cube(line, (x - 1.5, y - 0.5, z - 0.5), (x + 1.5, y + 0.5, z + 0.5), fam.solid((252, 246, 190, 235)),
                            inflate=-0.1, name=f"line_{k}")])
    return model


def gaze_line(k):
    return (28, 62, 118, 152, 205, 335)[k]


def gaze_animation():
    """Its eyes open all at once, wider than they should, their pupils shrinking, shake, and shut."""
    shaking = [(0.2 + 0.035 * k, shift(*(0.7 * c for c in ((1, 0.4), (-0.9, -0.6), (0.6, 0.8), (-1, 0.1), (0.8, -0.7),
                                                           (-0.5, 0.6), (1, 0.2), (-0.8, -0.4), (0.4, 0.5))[k]), 0), None)
               for k in range(9)]
    bones = {"gaze": {"position": [(0, NOTHING, None), (0.17, NOTHING, None)] + shaking + [(0.54, NOTHING, None)],
                      "scale": scale((0, 0.8, None), (0.14, 1.12, O), (0.24, 1, S), (0.56, 1.04, None), (0.7, 0.9, I),
                                     (0.74, 0, I))}}
    for k in range(len(GAZE_EYES)):
        late = 0.03 * k
        bones[f"eye_{k}"] = {"scale": [(0, [0.9, 0.08, 1], None), (0.05 + late, [1, 0.12, 1], None),
                                       (0.13 + late, [1, 1.12, 1], O), (0.22, [1, 1, 1], S),
                                       (0.56 + late / 2, [1, 1, 1], None),
                                       (0.66 + late / 2, [1.05, 0.06, 1], I), (0.74, [1, 0, 1], None)]}
        bones[f"pupil_{k}"] = {"scale": [(0, [1.9, 1.9, 1], None), (0.1, [1.9, 1.9, 1], None), (0.2, [0.95, 0.95, 1], O)]}
    for k in range(GAZE_LINES):
        angle = math.radians(gaze_line(k))
        bones[f"line_{k}"] = {
            "scale": between((0.12, [0.3, 1, 1], None), (0.18, [1.3, 1, 1], O), (0.3 + 0.02 * (k % 3), [0.2, 0.6, 0.6], I)),
            "position": [(0, NOTHING, None), (0.12, NOTHING, None),
                         (0.34, shift(3 * math.cos(angle), 3 * math.sin(angle), 0), O)]}
    return {"length": GAZE_LENGTH, "loop": "hold", "bones": bones}


# --- the arachmutated bursting ----------------------------------------------------------------------------------------

BURST_LENGTH = 1.65
# the zone that hurts: 2.5 blocks
BURST_RADIUS = 40
BURST_EDGE = splat(BURST_RADIUS - 0.4, 14, 7, short=0.86)
BURST_SPOTS = spots(BURST_RADIUS - 0.4, 11, 7)
SLIME = {"light": rgb("#c6d052"), "mid": rgb("#b8c240"), "shade": rgb("#a2ac36"), "dark": rgb("#87922e"),
         "side": rgb("#ccd75a"), "glint": (232, 240, 140, 245)}
BURST_FIRE = [(255, 246, 204, 250), (255, 208, 92, 240), (232, 148, 44, 225)]
# (x, y, z, size) of each lump of the cloud it swells into (f14-18)
CLOUD = ((0, 10, 0, 18), (10, 7, 4, 13), (-8, 8, 7, 13), (5, 7, -10, 13), (-9, 6, -6, 12), (2, 18, 1, 12), (-5, 15, -5, 9),
         (12, 4, -4, 8))
GOUTS = 9
CLOTS = 9
EYEBALLS = 5


def burst_holes():
    """(x, z, size) of the holes the puddle opens in (f20-26): a wide one in its middle, others around it."""
    holes = [(-2, 2, 12)]
    for k in range(8):
        a = 2 * math.pi * (k + 0.4 * noise(k, 8, 0, 107)) / 8
        r = 19 + 5 * noise(k, 8, 1, 107)
        holes.append((r * math.cos(a), r * math.sin(a), 7.5 + 2.5 * noise(k, 8, 2, 107)))
    return holes


HOLES = burst_holes()


def slime_puddle(opened):
    """The slime on the ground, its holes opened so much, from 0 to 1: at first whole, at last strands and a ragged rim."""

    def paint(ctx):
        x, z = ctx.model[0], ctx.model[2]
        r, angle = math.hypot(x, z), math.atan2(z, x)
        edge = BURST_EDGE(angle)
        if r > edge:
            return SLIME["mid"] if in_spots(BURST_SPOTS, x, z) else CLEAR
        rim = r > edge - 1.2
        for k, (hx, hz, size) in enumerate(HOLES):
            wave = 1 + 0.16 * math.sin(3 * math.atan2(z - hz, x - hx) + k)
            off = math.hypot(x - hx, z - hz) - opened * size * wave
            if opened and off < 0:
                return CLEAR
            rim = rim or opened and off < 1
        if rim:
            return SLIME["shade"]
        # the folds of f18: arcs darker than the rest
        for k, (hx, hz, size) in enumerate(HOLES):
            a = math.atan2(z - hz, x - hx)
            if abs(math.hypot(x - hx, z - hz) - size - 2.2) < 0.55 and math.cos(a - k) > 0.25:
                return SLIME["shade"]
        return SLIME["light"] if math.cos(angle + 2.3) > 0.2 and 27 < r < 30 else SLIME["mid"]

    return paint


def slime_shine(ctx):
    x, z = ctx.model[0], ctx.model[2]
    r, angle = math.hypot(x, z), math.atan2(z, x)
    if any(abs(r - far) < 0.6 and math.cos(angle - a) > wide for far, a, wide in ((31, 3.9, 0.985), (30, 4.3, 0.995),
                                                                                  (32, 0.9, 0.99), (30.5, 5.6, 0.99))):
        return SLIME["glint"]
    # its wet edge, faintly
    edge = BURST_EDGE(angle)
    return (226, 236, 130, 100) if edge - 2.4 < r < edge - 1.2 else CLEAR


def slime_paint(ctx):
    """The cloud: flat, its folds drawn darker (f16-18), light on its tops."""
    if ctx.normal[1] > 0.5:
        return SLIME["light"]
    if ctx.normal[1] < -0.5:
        return SLIME["shade"]
    if ctx.j >= ctx.h - 1 or ctx.w > 6 and ctx.i in (2, 3) and ctx.j > ctx.h * 0.6:
        return SLIME["mid"]
    return SLIME["side"]


def eyeball(model, bone, at, size, name):
    """An eye that popped out, round, its pupil ahead (-z)."""
    x, y, z = at
    reach = 1 if size > 3 else 0.6

    def paint(ctx):
        if ctx.normal[2] < -0.5 and abs(ctx.local[0] - x) < reach and abs(ctx.local[1] - y) < reach:
            return EYE["pupil"]
        if ctx.normal[2] > 0.5:
            return EYE["ring"]
        return rgb("#fffbe2") if ctx.normal[1] > 0.5 else rgb("#d9cb98") if ctx.normal[1] < -0.5 else rgb("#f7edc2")

    ball(model, bone, at, size, paint, name)


def burst_gout(k):
    """(velocity of a gout, in pixels a second, its width): as high as 1.5 blocks, falling within the zone."""
    dx, _, dz = toward(360 * k / GOUTS + 8, 0)
    out = 44 + 9 * ((k * 2) % 3)
    return (out * dx, 138 + 11 * (k % 3), out * dz), 3 + k % 3


def burst_clot(k):
    """(x, z, size) of a clot left on the edge of the puddle (f22-30)."""
    dx, _, dz = toward(360 * (k + 0.3 * noise(k, 9, 0, 107)) / CLOTS + 15, 0)
    r = 30.5 + 2.5 * noise(k, 9, 1, 107)
    return round(r * dx, 1), round(r * dz, 1), 7 + k % 3


def burst_eye(k):
    """(direction, size, how far it falls, how far it rolls) of an eye."""
    return toward((20, 95, 160, 228, 300)[k], 0), (5, 4, 3, 5, 4)[k], (15, 19, 13, 17, 21)[k], (9, 6, 11, 7, 8)[k]


def slime_burst():
    model = kit.Model("slime_burst")
    root = model.bone("root", (0, 0, 0))
    for k, (name, opened) in enumerate((("whole", 0), ("opened", 0.55), ("torn", 1))):
        puddle = model.bone(f"puddle_{name}", (0, 0, 0), parent=root)
        halves(model, puddle, BURST_RADIUS, 0.3, lambda offset: slime_puddle(opened), f"puddle_{name}")
    shine = model.bone("shine", (0, 0, 0), parent=root)
    glowing(halves(model, shine, BURST_RADIUS, 0.6, lambda offset: slime_shine, "shine"))
    flash = model.bone("flash", (0, 9, 0), parent=root)
    light_ball(model, flash, 12, (0, 9, 0), BURST_FIRE[0], "flash")
    for k, turn in enumerate((35, -55)):
        glowing([model.cube(flash, (-18, -9, 0), (18, 27, 0), burst(18, 0.4, 11 - k, 21 + k, BURST_FIRE[0], BURST_FIRE[1]),
                            rotation=(0, turn, 0), name=f"flash_star_{k}")])
    for k in range(6):
        azimuth = 60 * k + 12
        flame = model.bone(f"flame_{k}", (0, 8, 0), parent=root, rotation=(-32 - 12 * (k % 2), azimuth, 0))
        shard(model, flame, (0, 8, 0), 4, BURST_FIRE, f"flame_{k}")
    for k, (x, y, z, size) in enumerate(CLOUD):
        puff = model.bone(f"cloud_{k}", (x, 0, z), parent=root, rotation=(0, 31 * k, 0))
        ball(model, puff, (x, y, z), size, slime_paint, f"cloud_{k}")
    for k in range(GOUTS):
        velocity, width = burst_gout(k)
        gout = model.bone(f"gout_{k}", (0, 5, 0), parent=root, rotation=aim(velocity))
        droplet(model, gout, (0, 5, 0), width, 7 + k % 2, SLIME, f"gout_{k}")
    for k in range(CLOTS):
        x, z, size = burst_clot(k)
        clot = model.bone(f"clot_{k}", (x, 0, z), parent=root)
        for j, (w, h, d) in enumerate(((size, 2, size - 3), (size - 4, 3, size - 2))):
            model.cube(clot, (x - w / 2, 0, z - d / 2), (x + w / 2, h, z + d / 2), goo(SLIME),
                       rotation=(0, 40 * k + 35 * j, 0), name=f"clot_{k}_{j}")
    for k in range(EYEBALLS):
        _, size, _, _ = burst_eye(k)
        popped = model.bone(f"eye_{k}", (0, size / 2, 0), parent=root, rotation=(0, (20, 95, 160, 228, 300)[k], 0))
        eyeball(model, popped, (0, size / 2, 0), size, f"eye_{k}")
    return model


def slime_animation():
    """Like the AnimAttaque0 of the arachmutated: a flash of fire (f12-14), a cloud of slime swells out of it (f14-18) and
    bursts, its gouts and its eyes flying; the puddle is spread at tick 5, opens in holes (f19-22), only strands and
    clots on its edge left (f24-29), which shrink away from tick 20."""
    last = [(1.0, [1, 1, 1], None), (1.62, [0, 1, 0], I)]
    bones = {
        "flash": {"scale": scale((0, 0.5, None), (0.05, 1.1, O), (0.1, 0.9, S), (0.2, 0, I))},
        "puddle_whole": {"scale": between((0.04, [0.25, 1, 0.25], None), (0.25, [1, 1, 1], O), (0.42, [1, 1, 1], None))},
        "puddle_opened": {"scale": between((0.422, [1, 1, 1], None), (0.62, [1, 1, 1], None))},
        "puddle_torn": {"scale": scale((0.622, [1, 1, 1], None), *last)},
        "shine": {"scale": scale((0.04, [0.25, 1, 0.25], None), (0.25, [1, 1, 1], O), *last)},
    }
    for k in range(6):
        dx, _, dz = toward(60 * k + 12, 0)
        bones[f"flame_{k}"] = {
            "scale": scale((0.02, [0.6, 0.6, 0.6], None), (0.08, [1.1, 2.4, 1.1], O), (0.17, [0.8, 1.8, 0.8], None),
                           (0.3 + 0.02 * (k % 3), 0, I)),
            "position": [(0, NOTHING, None), (0.08, NOTHING, None), (0.32, shift(13 * dx, 12 + 3 * (k % 2), 13 * dz), O)]}
    for k, (x, y, z, size) in enumerate(CLOUD):
        start = 0.05 + 0.012 * k
        end = 0.4 + 0.015 * ((k * 2) % 5)
        bones[f"cloud_{k}"] = {
            "scale": scale((start, 0.25, None), (start + 0.1, 1.08, O), (start + 0.17, [1.12, 0.95, 1.12], S),
                           (end, [1.5, 0, 1.5], I), (end + 0.002, 0, None)),
            "position": [(0, shift(-0.6 * x, 0, -0.6 * z), None), (start, shift(-0.6 * x, 0, -0.6 * z), None),
                         (start + 0.1, NOTHING, O), (end, shift(0.5 * x, 0, 0.5 * z), None)]}
    for k in range(GOUTS):
        velocity, width = burst_gout(k)
        start = 0.14 + 0.012 * (k % 4)
        position, rotation, landed = thrown(velocity, 520, start, 0.9, floor=width / 2 - 5, steps=8)
        bones[f"gout_{k}"] = {
            "position": position, "rotation": rotation,
            "scale": scale((start, 0.5, None), (start + 0.08, [1, 1, 1.35], O), (start + 0.3, [1.05, 1.05, 1], S),
                           (landed, [1, 1, 1.15], None), (landed + 0.07, [1.6, 0.2, 1.4], O), (landed + 0.2, 0, I))}
    for k in range(CLOTS):
        x, z, _ = burst_clot(k)
        gone = 1.4 + 0.03 * ((k * 2) % 6)
        away = [-(1 - 0.25) * x, 0, -(1 - 0.25) * z]
        bones[f"clot_{k}"] = {
            "scale": scale((0.1, 0.5, None), (0.27, [1.1, 1.3, 1.1], O), (0.4, 1, S), (1.0, 1, None), (gone, 0, I)),
            "position": [(0, shift(*away), None), (0.1, shift(*away), None), (0.25, NOTHING, O), (1.0, NOTHING, None),
                         (gone, shift(-0.45 * x, 0, -0.45 * z), I)]}
    for k in range(EYEBALLS):
        (dx, _, dz), size, far, rolls = burst_eye(k)
        start, land = 0.12 + 0.01 * k, 0.62 + 0.03 * (k % 3)
        high, hop = 15 + 3 * (k % 3), 4
        arc = []
        for j in range(1, 9):
            f = j / 8
            arc.append((round(start + (land - start) * f, 4),
                        shift(far * f * dx, high * 4 * f * (1 - f), far * f * dz), None))
        # a hop, then it rolls to a stop
        bounce = land + 0.2
        stop = bounce + 0.4
        arc += [(land + 0.1, shift((far + 3) * dx, hop, (far + 3) * dz), O),
                (bounce, shift((far + 6) * dx, 0, (far + 6) * dz), I),
                (stop, shift((far + 6 + rolls) * dx, 0, (far + 6 + rolls) * dz), O)]
        turned = 360 + math.degrees((6 + rolls) / (size / 2)) // 360 * 360
        bones[f"eye_{k}"] = {
            "position": [(0, NOTHING, None), (start, NOTHING, None)] + arc,
            "rotation": [(0, NOTHING, None), (start, NOTHING, None), (land, [200, 0, 0], None),
                         (stop, [200 + turned + (120 if k % 2 else 150), 0, 0], O)],
            "scale": scale((start, 0.4, None), (start + 0.1, 1.1, O), (1.4, 1, None), (1.54 + 0.02 * (k % 4), 0, I))}
    return {"length": BURST_LENGTH, "loop": "hold", "bones": bones}


# --- previews and export ----------------------------------------------------------------------------------------------

# name: (model, animation, its name, texture width, width and height of its bounds in blocks and their middle up; of the
# preview: times, pixels per unit, azimuth, elevation)
EFFECTS = {
    "beak_snap": (beak_snap, beak_animation, PLAY, 128, (2.5, 2.5, 0),
                  (0, 0.05, 0.1, 0.16, 0.24, 0.34, 0.44, 0.52), 11, 130, 18),
    "feeble_flight": (feeble_flight, flight_animation, PLAY, 128, (2.5, 2.5, 1),
                      (0.1, 0.22, 0.36, 0.5, 0.65, 0.8, 0.95, 1.08), 9, 145, 18),
    "snotty_stomp": (snotty_stomp, stomp_animation, PLAY, 256, (5, 3, 1),
                     (0.03, 0.08, 0.14, 0.22, 0.34, 0.5, 0.66, 0.84), 6, 145, 28),
    "snot_glob": (snot_glob, glob_animation, IDLE, 64, (2.5, 1.5, 0),
                  (0, 0.1, 0.2, 0.3, 0.4, 0.5), 16, 130, 20),
    "snot_splash": (snot_splash, splash_animation, PLAY, 256, (4, 2.5, 0.75),
                    (0.02, 0.08, 0.14, 0.2, 0.32, 0.5, 0.8, 0.96), 7, 145, 28),
    "web_ball": (web_ball, web_animation, IDLE, 64, (1, 1, 0),
                 (0, 0.3, 0.6, 0.9), 24, 140, 20),
    "acid_jet": (acid_jet, jet_animation, PLAY, 128, (6.5, 3, 0),
                 (0.06, 0.14, 0.22, 0.3, 0.38, 0.46, 0.56, 0.68), 8, 110, 14),
    "dust_whirl": (dust_whirl, whirl_animation, PLAY, 256, (6, 3.5, 1),
                   (0.1, 0.25, 0.45, 0.65, 0.85, 1.0, 1.15, 1.3), 7, 130, 16),
    "dust_gust": (dust_gust, gust_animation, IDLE, 64, (2.5, 1.5, 0),
                  (0, 0.13, 0.27, 0.4, 0.53, 0.67), 14, 130, 20),
    "dread_flash": (dread_flash, dread_animation, PLAY, 256, (4.5, 3.5, 1),
                    (0.03, 0.09, 0.15, 0.22, 0.32, 0.42, 0.56, 0.7), 6, 145, 22),
    "dread_gaze": (dread_gaze, gaze_animation, PLAY, 64, (3, 2, 0),
                   (0.04, 0.1, 0.16, 0.25, 0.4, 0.55, 0.64, 0.7), 13, 25, 10),
    "slime_burst": (slime_burst, slime_animation, PLAY, 256, (6, 4, 1),
                    (0.05, 0.12, 0.2, 0.3, 0.45, 0.7, 1.1, 1.4), 5.5, 145, 28),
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
