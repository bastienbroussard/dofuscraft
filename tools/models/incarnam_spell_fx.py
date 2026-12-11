"""
The effects of the spells and of the deaths of the mobs of the islands of Incarnam, redrawn from the frames of Dofus 3
(dofus-tools/monstres/incarnam: <mob>/fx_sorts for the effects put on the one hit, <mob>/sprites/poses for the ones
drawn in the attack or the death of the mob). Played by a SpellFxEntity; a frame of Dofus is 0.04 s, so 0.8 tick. The
pictures of Dofus are flat: here each one is drawn again in pixels, on planes that cross, on rings of panels, flat on
the ground, or on blocks for what is round or solid, and they follow each other like in a flipbook. (length in ticks)
- light_burn (10): Brulure Legere (high_heat, FX 129): a small orange flame flies 1.2 block ahead (-z) and licks up.
  Origin: the middle of the front of the caster.
- high_heat_ball (idle): the cyan fire the tigrimas throws (its AnimAttaque0), the one of incarnam_fires.py: alive, its
  eyes in front, its flame behind it. Origin: its middle, flying along -z.
- high_heat_burst (16): its impact (FX 3313): a pale cyan cloud bursting into curls. Origin: the ground of the target.
- celestial_recovery (27): Recuperation Celeste (tigrimas, its AnimAttaque2): a star of cyan rays leaving the fire over
  its head, a teal glow around it. Origin: its feet, the cat being 1.6 high.
- celestial_breath (24): Souffle Celeste (acrocat, its AnimAttaque0): mint then yellow-green flames curling and rolling
  ahead (-z), then in pieces. Origin: the ground under the caster.
- spirit_glyph (240): Particules Spirituelles (acrocat, FX 150): a pale seed jumps out of a dark hole and opens as a
  round flat glyph, 3 blocks around, that stays; drawn in its first 18 ticks, pale in its last 12. Origin: the ground.
- purr_column (15): Ron-Ron (purrsnikit, FX 3148): a pink and mauve column of smoke, then brown puffs. Origin: the
  ground of the target.
- belly_smash (14): the smash of the purrsnikit (its AnimAttaque1): a ring of puffs, yellow, orange, pink, then blue,
  to 3 blocks around. Origin: the ground.
- fire_swirl, fire_swirl_lime (22): the death of the fires (high_heat) and of the cats (purrsnikit), their AnimMort: a
  spike of flame, then a spiral swirling away. Origin: their feet.
- cap_smash (10): the cap of the aminita (its AnimAttaque0): a yellow star, sparks, a green toothed ring. Origin: the
  point hit, -z the way of the blow.
- spore_burst (14): the death of the aminita: a mint mushroom cloud, rings of yellow sparks. Origin: its feet.
- water_spout (34): the FX_0 of the lil gloot: a pointed column of water 3 blocks high in a crown of white splashes,
  then a puddle and its rings. Origin: the ground.
- water_splash (16): the same without the column, 3 blocks around. Origin: the ground.
- splotch (13): the slap of the splatch fountain (its AnimAttaque0): cyan jets, a white broken ring, drops. Origin: the
  ground.
- tongue_impact (6): where the lil gloot strikes (its AnimAttaque0): a white burst. Origin: the point hit.
- barbed_root (26): Racine Barbelee (small_sunflower, FX 21002): a thorned root out of a green light, beside the target
  (+z), whips the ground under him, brown smoke bursts. Origin: the ground of the target.
- poison_drip (24): Empoisonnement (fragile_rose, FX 21004): a green drop opens in a crown on the head of the target,
  1.8 high, and drips down. Origin: the ground of the target.
- sunflower_ring (12): the attack of the small sunflower (its AnimAttaque0): a gold ring closes on it, yellow flames
  around it. Origin: its feet, its body being 1.3 high.
- fury_impact (16): Fureur (ethereal_gobbalator, FX 3385): a white and gold spark, a brown column of earth, its smoke, a
  crater. Origin: the ground of the target.
- gobball_bite (18): Morsure (ethereal_gobbalator, FX 3710): the shadow of the head of a gobball bites, then goes in
  black shreds. Origin: the middle of the one hit, -z the way of the blow.

Writes src/client/resources/assets/dofuscraft/geckolib/models/spell/<name>.geo.json, textures/entity/spell/<name>.png
and <name>_glowmask.png, geckolib/animations/spell/<name>.animation.json, and <models folder>/<name>.bbmodel and .png
(not overwritten without --force). Each run also draws build/incarnam/fx/<name>.png (or in --preview <folder>): frames
of Dofus, under them the effect at the same moments, then seen from further round. The glowing faces are drawn there as
the game does it: sorted from the furthest, see-through, hidden by what is solid.

Run with: python tools/models/incarnam_spell_fx.py [names] [--models E:/Desktop/dofuscraft_models] [--preview <folder>]
[--no-export] [--force]: only the effects named, all of them without. Needs numpy and Pillow.
"""
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

import gobball_family as fam
import incarnam_fires as fires
import model_kit as kit
import spell_fx
from forest_spell_fx import IDLE, NOTHING, PLAY, between, eased, scale, thrown, toward
from gobball_family import CLEAR, I, O, S, noise, rgb
from sewers_spell_fx import BLOCK, played, start_of
from vilinsekt_spell_fx import glowing, shift

# a frame of Dofus, in seconds
FRAME = 0.04


# --- drawings ---------------------------------------------------------------------------------------------------------

class Drawing:
    """A small picture made of flat shapes, the last over the others, a pixel per unit. Its points: x from its middle,
    up from its bottom, or from its middle when it is centered. With wrap, its left goes on at its right: it is rolled
    into a ring. A color of None cuts the shape out of what is under it."""
    FINE = 8

    def __init__(self, width, height, wrap=False, centered=False):
        self.width, self.height, self.wrap, self.centered = width, height, wrap, centered
        self.pixels = np.zeros((height, width, 4), dtype=np.uint8)

    def _stamp(self, draw, color, cover):
        image = Image.new("L", (self.width * self.FINE, self.height * self.FINE), 0)
        pen = ImageDraw.Draw(image)
        for turn in (-1, 0, 1) if self.wrap else (0,):
            draw(pen, lambda x, up, turn=turn: ((x + (0.5 + turn) * self.width) * self.FINE,
                                                (self.height * (0.5 if self.centered else 1) - up) * self.FINE))
        share = np.asarray(image).reshape(self.height, self.FINE, self.width, self.FINE).mean((1, 3)) / 255
        self.pixels[share > cover] = CLEAR if color is None else tuple(color) + (255,) * (4 - len(color))
        return self

    def shape(self, points, color, cover=0.5):
        return self._stamp(lambda pen, at: pen.polygon([at(*p) for p in points], fill=255), color, cover)

    def oval(self, x, up, rx, ry, color, cover=0.5):
        def draw(pen, at):
            (x0, y0), (x1, y1) = at(x - rx, up + ry), at(x + rx, up - ry)
            pen.ellipse((x0, y0, x1, y1), fill=255)

        return self._stamp(draw, color, cover)

    def stroke(self, points, color, cover=0.45):
        """A brush stroke along a smooth curve through these points (x, up, its width there)."""
        path = smooth(points)

        def draw(pen, at):
            for x, up, wide in path:
                px, py = at(x, up)
                r = max(wide / 2 * self.FINE, 0.5)
                pen.ellipse((px - r, py - r, px + r, py + r), fill=255)

        return self._stamp(draw, color, cover)

    def rim(self, color):
        """A line around everything drawn until now, in the free pixels that touch it."""
        full = self.pixels[..., 3] > 0
        around = np.zeros_like(full)
        around[1:] |= full[:-1]
        around[:-1] |= full[1:]
        around[:, 1:] |= full[:, :-1]
        around[:, :-1] |= full[:, 1:]
        if self.wrap:
            around[:, 0] |= full[:, -1]
            around[:, -1] |= full[:, 0]
        self.pixels[around & ~full] = color
        return self

    def colored(self, change):
        """The same picture in other colors: change(color, x, up) gives the new one."""
        out = Drawing(self.width, self.height, self.wrap, self.centered)
        for row, column in np.argwhere(self.pixels[..., 3] > 0):
            up = self.height * (0.5 if self.centered else 1) - row - 0.5
            out.pixels[row, column] = change(tuple(int(c) for c in self.pixels[row, column]),
                                             column + 0.5 - self.width / 2, up)
        return out

    def faded(self, share):
        """The same picture, only this share of it seen."""
        return self.colored(lambda color, x, up: color[:3] + (round(color[3] * share),))

    def at(self, column, row):
        if self.wrap:
            column %= self.width
        if 0 <= column < self.width and 0 <= row < self.height:
            return tuple(int(c) for c in self.pixels[row, column])
        return CLEAR


def smooth(points, steps=24):
    """Points along a smooth curve through these ones (Catmull-Rom), whatever else they hold following along."""
    p = [np.array(q, dtype=float) for q in points]
    p = [2 * p[0] - p[1]] + p + [2 * p[-1] - p[-2]]
    out = []
    for a, b, c, d in zip(p, p[1:], p[2:], p[3:]):
        for k in range(steps):
            t = k / steps
            q = 0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3)
            # the rest doesn't go past its values
            q[2:] = np.clip(q[2:], np.minimum(b, c)[2:], np.maximum(b, c)[2:])
            out.append(tuple(q))
    return out + [tuple(p[-2])]


def arc(radius, begin, end, widths, middle=(0, 0), end_radius=None, flat=1.0):
    """The points of a stroke turning around a point from an angle to another (degrees, from the right, upwards), its
    radius going to end_radius: a crescent, or a curl when it turns more than once. flat: how squashed it is."""
    count = max(len(widths), int(abs(end - begin) / 25) + 2)
    points = []
    for k in range(count):
        f = k / (count - 1)
        a = math.radians(begin + (end - begin) * f)
        r = radius + ((radius if end_radius is None else end_radius) - radius) * f
        wide = np.interp(f, np.linspace(0, 1, len(widths)), widths)
        points.append((middle[0] + r * math.cos(a), middle[1] + flat * r * math.sin(a), wide))
    return points


def card(model, bone, drawing, at, name, turns=(0, 90), lean=0, roll=0, glow=True):
    """The drawing stood on upright planes turned these ways around the vertical line through this point (the middle of
    its bottom, or its middle when centered), leaning back by so many degrees."""
    x, y, z = at
    low = y - drawing.height / 2 if drawing.centered else y
    half = drawing.width / 2

    def paint(ctx):
        return drawing.at(int(math.floor(ctx.local[0] - ctx.cube.frm[0])),
                          int(math.floor(ctx.cube.to[1] - ctx.local[1])))

    cubes = [model.cube(bone, (x - half, low, z), (x + half, low + drawing.height, z), paint,
                        rotation=(lean, turn, roll),
                        origin=at, name=f"{name}_{k}" if len(turns) > 1 else name) for k, turn in enumerate(turns)]
    if glow:
        glowing(cubes)
    return cubes


def lying(model, bone, drawing, y, name, at=(0, 0), tiles=2, glow=True):
    """The drawing (centered) flat on the ground, its up towards -z, in tiles x tiles squares so that it fits in the
    texture, and so that the game puts what stands on it over it."""
    size, part = drawing.width, drawing.width // tiles
    cubes = []
    for k in range(tiles * tiles):
        x, z = at[0] - size / 2 + part * (k % tiles), at[1] - size / 2 + part * (k // tiles)
        cubes.append(model.cube(bone, (x, y, z), (x + part, y, z + part),
                                lambda ctx: drawing.at(int(math.floor(ctx.local[0] - at[0] + size / 2)),
                                                       int(math.floor(ctx.local[2] - at[1] + size / 2))),
                                name=f"{name}_{k}"))
    if glow:
        glowing(cubes)
    return cubes


def ring_radius(drawing, panels):
    return drawing.width / panels / 2 / math.tan(math.pi / panels)


def rolled(model, bone, drawing, panels, name, y=0, lean=0, glow=True):
    """The drawing (wrapped) rolled into a ring of upright panels around the vertical axis, its foot at this height,
    leaning out by so many degrees."""
    wide = drawing.width // panels
    radius = ring_radius(drawing, panels)
    cubes = []
    for k in range(panels):
        azimuth = 360 * k / panels
        dx, _, dz = toward(azimuth, 0)
        x, z = radius * dx, radius * dz

        def paint(ctx, k=k):
            return drawing.at(int(math.floor(k * wide + ctx.cube.to[0] - ctx.local[0])),
                              int(math.floor(ctx.cube.to[1] - ctx.local[1])))

        # nothing for a panel where nothing is drawn
        columns = [(k * wide + c) % drawing.width for c in range(wide)]
        if not drawing.pixels[:, columns, 3].any():
            continue
        cubes.append(model.cube(bone, (x - wide / 2, y, z), (x + wide / 2, y + drawing.height, z), paint,
                                rotation=(-lean, azimuth, 0), origin=(x, y, z), name=f"{name}_{k}"))
    if glow:
        glowing(cubes)
    return cubes


# --- solid things -----------------------------------------------------------------------------------------------------

def cel(tones, low, high, seed=5):
    """Flat cartoon shading: the top and most of the sides in the first tone, their foot in the second one, its edge
    in round steps, the bottom in the third; the top in the fourth, if there is one."""

    def paint(ctx):
        if ctx.normal[1] > 0.7:
            return tones[3] if len(tones) > 3 else tones[0]
        if ctx.normal[1] < -0.7:
            return tones[2]
        t = (ctx.model[1] - low) / max(high - low, 1)
        along = ctx.model[0] + ctx.model[2]
        edge = 0.55 + 0.17 * math.sin(along * 0.8 + seed)
        return tones[0] if t > edge else tones[1] if t > 0.12 + 0.08 * math.sin(along * 0.8 + seed + 2) else tones[2]

    return paint


def puff(model, bone, at, size, height, tones, name, turn=0, glow=True, seed=5):
    """A round lump of cloud, its middle at this point: three blocks, each with its edges cut on another side."""
    x, y, z = at
    cut = 1 if size < 7 else 2
    paint = cel(tones, y - height / 2, y + height / 2, seed)
    cubes = []
    for k, (w, h, d) in enumerate(((size, height - 2 * cut, size - 2 * cut), (size - 2 * cut, height, size - 2 * cut),
                                   (size - 2 * cut, height - 2 * cut, size))):
        if min(w, h, d) > 0:
            cubes.append(model.cube(bone, (x - w / 2, y - h / 2, z - d / 2), (x + w / 2, y + h / 2, z + d / 2), paint,
                                    rotation=(0, turn, 0), origin=at, inflate=-0.012 * k, name=f"{name}_{k}"))
    if glow:
        glowing(cubes)
    return cubes


def bit(model, bone, at, size, color, name, glow=True):
    """A small block of one color, its middle at this point."""
    size = (size,) * 3 if isinstance(size, (int, float)) else size
    cube = model.cube(bone, tuple(c - s / 2 for c, s in zip(at, size)), tuple(c + s / 2 for c, s in zip(at, size)),
                      color if callable(color) else fam.solid(color), name=name)
    if glow:
        glowing([cube])
    return cube


# --- keyframes --------------------------------------------------------------------------------------------------------

def moved(*keys):
    """Keyframes of a position: (time, where in the coordinates of the model, easing)."""
    out = [(t, [round(c, 3) for c in shift(*v)], e) for t, v, e in keys]
    return out if out[0][0] == 0 else [(0, out[0][1], None)] + out


def turned(*keys):
    out = [(t, list(v), e) for t, v, e in keys]
    return out if out[0][0] == 0 else [(0, out[0][1], None)] + out


def thrown_bit(model, root, bones, name, at, velocity, start, end, size, color, gravity=260, floor=None, glow=True,
               tumble=(200, 120, 0)):
    """Something small thrown from there at this velocity (pixels a second), tumbling, falling, kept on the floor once
    down, shrinking away at its end."""
    bone = model.bone(name, at, parent=root)
    bit(model, bone, at, size, color, name, glow)
    position, _, landed = thrown(velocity, gravity, start, end, None if floor is None else floor - at[1])
    landed = min(landed, end)
    full = round(start + min(0.05, (end - start) * 0.3), 4)
    bones[name] = {"position": position, "scale": scale((start, 0.4, None), (full, 1, O),
                                                        (round(max(end - 0.12, full + 0.01), 4), 0.9, None),
                                                        (end, 0, I)),
                   "rotation": [(0, NOTHING, None), (start, NOTHING, None), (round(landed, 4), list(tumble), None)]}
    return bone


def nested(drawing, points, middle, colors, shares=(1, 0.74, 0.46)):
    """The same outline several times, smaller and smaller around this point: a flame, its edge, its body, its heart."""
    for color, share in zip(colors, shares):
        drawing.shape([(middle[0] + (x - middle[0]) * share, middle[1] + (up - middle[1]) * share) for x, up in points],
                      color)
    return drawing


def one_bone(model, root, bones, name, at=(0, 0, 0), **channels):
    """A bone and its channels."""
    bone = model.bone(name, at, parent=root)
    bones[name] = channels
    return bone


# --- Brulure Legere ---------------------------------------------------------------------------------------------------

EMBER = {"edge": (255, 110, 0, 250), "body": (255, 162, 17, 250), "heart": (255, 208, 8, 255), "halo": (255, 100, 33)}
BLAZE = {"edge": (255, 165, 0, 250), "body": (255, 214, 6, 250), "heart": (255, 255, 40, 255), "halo": (255, 187, 33)}
# the five pictures of the FX 129: the outline of the flame, the middle it shrinks around, the piece that left it
BURNS = ((((0.5, 5.5), (4.5, 2), (5, -2), (2, -6), (-1.5, -6), (-5, -3), (-4.5, 1.5), (-2.5, 2)), (-0.2, -1.6),
          ((-3, 6.2, 1.2), (-1, 8, 2.4), (2, 7.6, 1))),
         (((0.5, 7.5), (3.5, 3.5), (7, -1.5), (4.5, -5.5), (0, -7.5), (-5, -5.5), (-7.4, -1), (-6, 2), (-3.5, 1.2)),
          (0, -3), ((0.2, 8.6, 1.2), (1, 10.4, 2.2), (1.2, 11.6, 1.2))),
         (((1, 6.5), (2.2, 1), (5.5, -1.8), (3.5, -5.5), (0, -6.8), (-4, -5), (-5.6, -1.2), (-3.5, -0.6), (-1, -0.2)),
          (0.4, -3), ((-2.4, 10.8, 1), (-1.2, 9.6, 2), (0, 9, 1))),
         (((-5, 2.5), (-4.4, 5.6), (-0.5, 7.2), (4, 5.8), (5.4, 1.4), (4, 1), (2.6, 2.6), (1.6, -2), (0.8, -6.4),
           (-1.2, -5.6), (-1, 0), (-2.4, 1.6)), (0.2, 2.8), ((0.8, 10, 1), (2, 11.2, 2), (3, 11.4, 1))),
         (((0, 5), (4.2, 1.4), (3.4, -3.6), (0.5, -5.4), (-3.4, -4), (-4.4, 0)), (0, -1),
          ((-4, 4.2, 1), (-2, 5.6, 2.4), (0.5, 4.8, 1.4))))


def burn(k):
    colors = BLAZE if k == 1 else EMBER
    outline, middle, piece = BURNS[k]
    drawing = Drawing(22, 26, centered=True)
    for r, alpha in ((9.5, 34), (6.8, 62)):
        drawing.oval(0, -0.5, r, r, colors["halo"] + (alpha,))
    nested(drawing, outline, middle, (colors["edge"], colors["body"], colors["heart"]))
    return drawing.stroke(piece, colors["edge"])


def light_burn():
    """The little flame of the FX 129, its five pictures one after the other: it flies 1.2 block ahead in 4 ticks,
    flares up on the one it hits and goes out licking up, little flames leaving it."""
    model, root, bones = start_of("light_burn")
    hit = 0.2
    away = -1.2 * BLOCK
    flight = one_bone(model, root, bones, "flight", position=moved((0, (0, 0, 0), None), (hit, (0, 0, away), None),
                                                                   (0.5, (0, 5, away), O)))
    steps = ((0, 0.04, 0, 0.8, 0.85), (0.04, 0.08, 1, 0.8, 0.8), (0.08, 0.12, 2, 0.85, 0.85),
             (0.12, 0.16, 3, 0.85, 0.85),
             (0.16, hit, 4, 0.9, 0.95), (hit, 0.29, 1, 0.95, 1.45), (0.29, 0.36, 2, 1.4, 1.35),
             (0.36, 0.43, 3, 1.25, 1.05),
             (0.43, 0.5, 0, 0.85, 0.3))
    for k, (begin, end, picture, s0, s1) in enumerate(steps):
        bone = one_bone(model, flight, bones, f"burn_{k}", scale=between((begin, s0, None), (end - 0.002, s1, O)))
        card(model, bone, burn(picture), (0, 0, 0), f"burn_{k}", turns=(25, 115))
    for k in range(5):
        azimuth = 72 * k + 20
        dx, _, dz = toward(azimuth, 0)
        at = (round(3 * dx, 1), -2, round(away + 3 * dz, 1))
        thrown_bit(model, root, bones, f"spark_{k}", at, (30 * dx, 48 + 9 * (k % 3), 30 * dz), hit + 0.01 * k,
                   0.46 + 0.01 * k,
                   1 if k % 2 else 2, EMBER["body"] if k % 2 else BLAZE["body"], gravity=40)
    return model, played(0.5, bones)


# --- Lancer de Feu Vif ------------------------------------------------------------------------------------------------

VIVID = {"white": (224, 255, 255, 255), "light": (187, 255, 255, 255), "edge": (148, 223, 242, 255),
         "streak": (167, 226, 255, 235)}


def high_heat_ball():
    """The living fire of the tigrimas once thrown: the same one (incarnam_fires.py), its eyes in front, staring, its
    flame laid down behind it, the top of it coming off, a little flame in its wake."""
    model, root, bones = start_of("high_heat_ball")
    length = 0.6
    fires.fire(model, root, (0, -4.5, 0), "thrown", "will_o_the_wisp")
    bones.update(fires.flicker("thrown", length, 1, back=86))
    bones["fire"] = {"scale": [(0, [1.04, 0.96, 1], None), (length / 4, [0.98, 0.98, 1.1], S),
                               (length / 2, [0.96, 1.04, 1], S),
                               (length * 3 / 4, [1.02, 1.02, 0.96], S), (length, [1.04, 0.96, 1], S)],
                     "rotation": [(0, [0, 0, -5], None), (length / 2, [0, 0, 5], S), (length, [0, 0, -5], S)]}
    return model, {"length": length, "loop": "loop", "bones": bones}


def curl(size, color, shade=None, turns=1.3, wide=2.4, hand=1):
    """A curl of smoke rolled up on itself, its tail thin, its outside in the other color."""
    drawing = Drawing(size, size, centered=True)
    begin, sweep, far, near = 215, 360 * turns * hand, size / 2 - wide / 2, wide * 0.55
    drawing.stroke(arc(far, begin, begin + sweep, (0.8, wide, wide, wide * 0.8, wide * 1.1), end_radius=near,
                       flat=0.86),
                   color)
    if shade:
        drawing.stroke(arc(far + wide * 0.25, begin + 20 * hand, begin + sweep * 0.42, (0.6, wide * 0.55, 0.6),
                           end_radius=far - (far - near) * 0.35, flat=0.86), shade)
    return drawing


def facing(model, root, bones, name, at, azimuth, spin, start, end, away, s0=0.5, s1=1.0, s2=0.0, hold=0.5):
    """A bone for a small picture seen from outside, at this azimuth: it appears, drifts away, spinning on itself, and
    shrinks. Its cards are upright, across the x axis."""
    holder = model.bone(f"{name}_way", at, parent=root, rotation=(0, azimuth, 0))
    bone = model.bone(name, at, parent=holder)
    bones[f"{name}_way"] = {"position": moved((0, (0, 0, 0), None), (start, (0, 0, 0), None), (end, away, O))}
    middle = round(start + (end - start) * hold, 4)
    bones[name] = {"rotation": [(0, NOTHING, None), (start, NOTHING, None), (end, [0, 0, spin], None)],
                   "scale": scale((start, s0, None), (round(start + (end - start) * 0.2, 4), s1, O),
                                  (middle, s1 * 0.95, None),
                                  (end, s2, I))}
    return bone


def high_heat_burst():
    """The FX 3313: a thick pale cyan cloud bursts out of the ground, lines of light shooting flat around it, rolls up
    to 1.6 block, opens in holes from the top, its pieces left as curls turning on themselves and shrinking."""
    model, root, bones = start_of("high_heat_burst")
    lines = Drawing(52, 52, centered=True)
    for k in range(13):
        a = 2 * math.pi * (k + 0.35 * noise(k, 1, 0, 31)) / 13
        near, far = 10 + 3 * noise(k, 2, 0, 31), 20 + 5.5 * noise(k, 3, 0, 31)
        lines.stroke([(near * math.cos(a), near * math.sin(a), 2.2), (far * math.cos(a), far * math.sin(a), 0.7)],
                     VIVID["streak"])
    bone = one_bone(model, root, bones, "lines", scale=between((0, [0.45, 1, 0.45], None), (0.12, [0.95, 1, 0.95], O),
                                                               (0.26, [1.08, 1, 1.08], None)))
    lying(model, bone, lines, 0.6, "lines")
    tones = (VIVID["white"], VIVID["light"], VIVID["edge"])
    cloud = one_bone(model, root, bones, "cloud",
                     scale=[(0, [0.45, 0.4, 0.45], None), (0.08, [0.75, 0.8, 0.75], O), (0.18, [1.02, 1.06, 1.02], O),
                            (0.5, [1.12, 1.02, 1.12], None)])
    # (its middle, its width, its height, how it is turned, when it opens)
    lumps = (((0, 8, 0), 15, 12, 20, 0.4), ((-6, 13, 4), 11, 10, 50, 0.27), ((6, 14, -3), 12, 10, 10, 0.32),
             ((0, 20, 1), 12, 9, 35, 0.24), ((8, 6, 4), 10, 8, 0, 0.36), ((-8, 5, -3), 11, 8, 70, 0.46),
             ((1, 4.5, -8), 10, 8, 30, 0.5))
    for k, (at, size, height, turn, gone) in enumerate(lumps):
        lump = one_bone(model, cloud, bones, f"lump_{k}", at=at,
                        scale=scale((0, 0.8, None), (0.16, 1, O), (gone - 0.06, 1.04, None), (gone, 0.55, I),
                                    (gone + 0.002, 0, None)))
        puff(model, lump, at, size, height, tones, f"lump_{k}", turn=turn, seed=k)
    pictures = [curl(16, VIVID["white"], VIVID["light"]), curl(11, VIVID["white"], turns=1.1, wide=2, hand=-1),
                curl(13, VIVID["light"], VIVID["edge"], turns=1.1, hand=-1)]
    # (azimuth, how far from the middle, how high, which picture, when it appears and goes)
    curls = ((30, 6, 23, 0, 0.2, 0.46), (150, 8, 20, 1, 0.22, 0.5), (270, 7, 21, 2, 0.22, 0.48),
             (90, 11, 15, 0, 0.26, 0.6),
             (210, 11, 14, 0, 0.28, 0.66), (330, 11, 13, 1, 0.28, 0.62), (0, 12, 7, 2, 0.34, 0.64),
             (55, 13, 7, 1, 0.36, 0.7),
             (120, 12, 6, 0, 0.38, 0.68), (180, 13, 5, 1, 0.4, 0.72), (240, 12, 7, 0, 0.42, 0.74),
             (300, 13, 6, 0, 0.44, 0.78))
    for k, (azimuth, far, high, picture, start, end) in enumerate(curls):
        dx, _, dz = toward(azimuth, 0)
        at = (round(far * dx, 1), high, round(far * dz, 1))
        bone = facing(model, root, bones, f"curl_{k}", at, azimuth, 150 if k % 2 else -150, start, end,
                      (4 * dx, 3, 4 * dz), s0=0.7, s1=1.1)
        card(model, bone, pictures[picture], at, f"curl_{k}", turns=(0,))
    return model, played(0.8, bones)


# --- the death of the fires and of the cats ---------------------------------------------------------------------------

GREEN_FIRE = {"body": (87, 241, 183, 255), "pale": (170, 250, 222, 255), "white": (255, 255, 255, 255),
              "rim": (87, 241, 183, 110), "halo": (110, 255, 190)}


def swirl_stroke(drawing, points, colors, heart=0.45):
    """A brush stroke of fire: its body, its white heart along its thickest part."""
    drawing.stroke(points, colors["body"])
    thick = max(p[2] for p in points)
    inner = [(x, up, w * heart) for x, up, w in points if w > thick * 0.5]
    if len(inner) > 1 and heart:
        drawing.stroke([(x, up, w * 1.5) for x, up, w in inner], colors["pale"])
        drawing.stroke(inner, colors["white"])
    return drawing


def swirl_pictures(c):
    """The pictures of the death of the high heat: the flame standing, splashing, its cup (on crossed planes), then the
    rings it turns in (rolled up), from whole to crumbs."""
    spike = Drawing(22, 30)
    for r, alpha in ((9.5, 36), (6.5, 60)):
        spike.oval(0, 8, r, min(r, 7.9), c["halo"] + (alpha,))
    spike.stroke([(-0.8, 2, 2.4), (-1, 10, 5), (0.2, 18, 4.4), (1.2, 25, 3), (0.8, 28.6, 1)], c["body"])
    spike.stroke([(-0.6, 3, 1.6), (-0.6, 9, 2.4), (0, 14, 1)], c["white"])
    splash = Drawing(24, 26)
    for r, alpha in ((11, 36), (8, 60)):
        splash.oval(0, 8.5, r, min(r, 8.4), c["halo"] + (alpha,))
    splash.shape([(1.5, 25), (3, 13), (7.5, 11), (7, 5), (2, 1.5), (-4, 2.5), (-8, 6), (-7.5, 11), (-5, 10.5),
                  (-4, 16), (-1, 14)],
                 c["body"])
    splash.shape([(1, 13), (2.4, 8.5), (5, 8), (4, 4.6), (-1, 3.6), (-4.6, 7), (-1, 8)], c["white"])
    cup = Drawing(28, 24)
    swirl_stroke(cup, [(-9.5, 19, 1), (-10, 13, 4.4), (-7, 6, 5.4), (0, 3.4, 5), (7, 6.6, 6), (10.5, 13, 5),
                       (11.5, 17, 1.4)], c)
    cup.stroke([(-0.5, 10, 1), (0.6, 14, 2.4), (0.8, 17, 1)], c["body"]).oval(1, 21, 1.1, 1.8, c["body"])
    # rolled up, 60 around
    whole = Drawing(60, 16, wrap=True)
    swirl_stroke(whole, [(-29, 2, 1), (-20, 3, 3.6), (-8, 4, 5), (6, 5.5, 6.4), (18, 8, 6.8), (27, 11, 4.4),
                         (33, 13.6, 1)], c)
    core = Drawing(40, 10, wrap=True)
    swirl_stroke(core, [(-17, 3, 1.4), (-8, 4, 5), (4, 5, 6.4), (14, 6, 4.6), (19, 8, 1)], c, heart=0.6)
    rising = Drawing(60, 22, wrap=True)
    swirl_stroke(rising, [(-27, 2, 1), (-18, 2.6, 3), (-6, 4.5, 4.6), (7, 8.5, 6.6), (17, 13.5, 6.6), (24, 18, 3.8),
                          (28, 21, 1)], c)
    rising.stroke([(-22, 9, 0.8), (-17, 10.5, 2.4), (-12, 10, 0.8)], c["body"])
    open_arc = Drawing(60, 22, wrap=True)
    swirl_stroke(open_arc, [(-6, 4, 0.8), (4, 8, 3.6), (13, 13, 5), (20, 17, 5), (26, 20, 1.6)], c, heart=0.35)
    for x, up, long, wide in ((-24, 2.6, 2.4, 1.6), (-17, 2, 3, 2), (-10, 2.8, 2, 1.6), (-20, 10, 1.6, 1.8),
                              (10, 5, 1.4, 1.6)):
        open_arc.stroke([(x - long, up - 0.4, 0.8), (x, up, wide), (x + long, up + 0.5, 0.8)], c["body"])
    crumbs = Drawing(60, 22, wrap=True)
    for x, up, long, wide in ((-18, 3, 1.4, 1.6), (-8, 3.4, 1.4, 1.4), (4, 7, 1.6, 2), (10, 11, 2, 2.4),
                              (16, 14, 2.4, 2.6),
                              (21, 18, 2.6, 2), (25, 15, 1.4, 1.8), (28, 19, 1.4, 1.6), (19, 10.5, 1, 1.4)):
        crumbs.stroke([(x - long, up - 0.8, 0.8), (x, up, wide), (x + long, up + 0.8, 0.8)], c["body"])
    return spike, splash, cup, whole, core, rising, open_arc, crumbs


def fire_swirl_in(name, colors, gradient=None):
    """A flame stands up straight, splashes, opens as a cup, then turns in a ring of fire which rises, opens and breaks
    up, its last pieces carried away."""
    model, root, bones = start_of(name)
    pictures = [p.rim(colors["rim"]) for p in swirl_pictures(colors)]
    if gradient:
        pictures = [p.colored(lambda c, x, up, p=p: gradient(c, x / p.width * 2, p.wrap)) for p in pictures]
    spike, splash, cup, whole, core, rising, open_arc, crumbs = pictures
    for key, drawing, begin, end, s0, s1 in (("spike", spike, 0, 0.06, (0.7, 0.75, 0.7), (1, 1.02, 1)),
                                             ("splash", splash, 0.06, 0.12, (0.85, 1.05, 0.85), (1.1, 0.9, 1.1)),
                                             ("cup", cup, 0.12, 0.2, (0.85, 0.8, 0.85), (1.05, 1.0, 1.05))):
        bone = one_bone(model, root, bones, key, scale=between((begin, s0, None), (end - 0.002, s1, O)))
        card(model, bone, drawing, (0, 0.2, 0), key, turns=(20, 110))
    # the ring leans, and turns on itself faster than it rises
    lean = model.bone("lean", (0, 8, 0), parent=root, rotation=(10, 0, -8))
    bones["lean"] = {"position": moved((0, (0, 0, 0), None), (0.2, (0, 0, 0), None), (0.6, (0, 2, 0), None),
                                       (1.1, (0, 7, 0), O))}
    for key, drawing, panels, foot, begin, end, s0, s1, spin in (
            ("whole", whole, 10, 2, 0.2, 0.42, (0.85, 0.9, 0.85), (1, 1, 1), (40, -110)),
            ("core", core, 8, 4, 0.22, 0.44, (0.6, 0.8, 0.6), (1, 1, 1), (0, -230)),
            ("rising", rising, 10, 0, 0.42, 0.6, (0.95, 0.9, 0.95), (1.02, 1, 1.02), (-110, -190)),
            ("open", open_arc, 10, 0, 0.6, 0.82, (1.02, 1, 1.02), (1.08, 1, 1.08), (-190, -250)),
            ("crumbs", crumbs, 10, 0, 0.82, 1.1, (1.08, 1, 1.08), (1.2, 0.5, 1.2), (-250, -290))):
        bone = one_bone(model, lean, bones, key, at=(0, 8, 0), scale=between((begin, s0, None),
                                                                             (end - 0.002, s1, None)),
                        rotation=turned((begin, (0, spin[0], 0), None), (end, (0, spin[1], 0), None)))
        rolled(model, bone, drawing, panels, key, y=foot)
    return model, played(1.1, bones)


def fire_swirl():
    return fire_swirl_in("fire_swirl", GREEN_FIRE)


LIME = {"left": (122, 255, 150), "middle": (222, 255, 126), "right": (140, 255, 226)}


def lime(color, x, wrap):
    """The fire of the purrsnikit: green on one side, yellow in the middle, cyan on the other."""
    if color[:3] == (255, 255, 255):
        return (255, 255, 224, color[3])
    t = math.cos(math.pi * x) if wrap else 1 - 2 * abs(x)
    side = LIME["left"] if x < 0 else LIME["right"]
    f = min(1, max(0, 0.5 + 0.9 * t))
    tone = tuple(round(a + (b - a) * f) for a, b in zip(side, LIME["middle"]))
    if color[:3] == GREEN_FIRE["pale"][:3]:
        tone = tuple(round(c + (255 - c) * 0.5) for c in tone)
    return tone + (color[3],)


def fire_swirl_lime():
    return fire_swirl_in("fire_swirl_lime", GREEN_FIRE, lime)


# --- Recuperation Celeste ---------------------------------------------------------------------------------------------

RAY = (190, 246, 246)
GLOW = ((6.5, (60, 224, 208, 84)), (12, (80, 244, 213, 62)), (16.5, (110, 255, 200, 44)), (21, (149, 255, 183, 30)))


def celestial_recovery():
    """While the tigrimas stands under its fire: a teal glow around it, and a star of thin rays shooting out of the fire
    over its head, every way, leaving it, longer and longer upwards, the last of them going away alone."""
    model, root, bones = start_of("celestial_recovery")
    halo = Drawing(42, 42, centered=True)
    for r, color in reversed(GLOW):
        halo.oval(0, 0, r, r, color)
    # its middle is hidden in the cat: seen around it only
    glow = one_bone(model, root, bones, "glow", at=(0, 13, 0),
                    scale=scale((0, 0.6, None), (0.08, 1.04, O), (0.3, 0.97, S), (0.55, 1.04, S), (0.8, 0.98, S),
                                (0.92, 0.8, None),
                                (1.04, 0, I)))
    card(model, glow, halo, (0, 13, 0), "glow", turns=(10, 70, 130))
    fire = (0, 31, 0)
    rays = {}
    for long in (12, 18, 26):
        ray = Drawing(3, long)
        ray.stroke([(0, 0.5, 1.4), (0, long * 0.35, 2.6), (0, long * 0.7, 1.4), (0, long - 0.5, 0.8)], RAY, cover=0.3)
        rays[long] = ray.colored(lambda c, x, up, long=long: c[:3] + (70 if up < long * 0.2 else 130 if up < long * 0.4
                                                                      else 215,))
    # (azimuth, elevation, how long, when it leaves)
    ways = [(20, 78, 26, 0.02), (200, 72, 26, 0.05), (115, 50, 26, 0.03), (290, 46, 18, 0.0), (60, 26, 12, 0.02),
            (340, 18, 18, 0.04),
            (160, 12, 18, 0.0), (235, 8, 18, 0.03), (100, -8, 18, 0.05), (310, -22, 12, 0.02), (30, -40, 18, 0.06),
            (180, -48, 18, 0.08),
            (255, -42, 12, 0.05)]
    ways += [((a + 35) % 360, e * 0.85 + 6, 18 if long == 26 else long, t + 0.36) for a, e, long, t in ways if e > -30]
    ways += [(45, 80, 26, 0.64), (135, 35, 18, 0.66), (285, 38, 18, 0.65), (200, 12, 12, 0.68), (350, 30, 12, 0.66)]
    for k, (azimuth, elevation, long, start) in enumerate(ways):
        way = model.bone(f"way_{k}", fire, parent=root, rotation=(elevation - 90, azimuth, 0))
        far = 9 + 0.5 * long
        ray = one_bone(model, way, bones, f"ray_{k}", at=fire,
                       position=moved((0, (0, 0, 0), None), (start, (0, 3, 0), None), (start + 0.2, (0, 6, 0), O),
                                      (start + 0.5, (0, 6 + far, 0), None)),
                       scale=scale((start, [0.66, 0.1, 0.66], None), (start + 0.14, [0.66, 1, 0.66], O),
                                   (start + 0.3, [0.5, 1.1, 0.5], None),
                                   (start + 0.5, [0, 0.7, 0], I)))
        card(model, ray, rays[long], fire, f"ray_{k}")
    return model, played(1.35, bones)


# --- Souffle Celeste --------------------------------------------------------------------------------------------------

BREATH_CREAM = (255, 255, 221, 255)
# its color from one picture to the next: mint, then yellow-green
BREATH = ((191, 255, 227, 255), (191, 255, 230, 255), (185, 255, 235, 255), (205, 255, 205, 255), (209, 255, 197, 255),
          (221, 255, 179, 255))


def breath_pictures():
    """The breath seen from its side, the cat at its left: the jet, the curl, the great rolling mass, the mass torn."""
    size = (48, 36)
    out = []
    # the jet, thrown down
    jet = Drawing(*size).stroke([(-20, 22, 1), (-16, 17, 4), (-11, 11, 7), (-6, 7, 11), (0, 6, 11.4)], BREATH[0])
    jet.oval(1, 10, 5, 5, BREATH[0])
    for points in (((-12, 13, 0.8), (-10, 11, 1.8), (-7, 11, 0.8)), ((-8, 7.5, 0.8), (-4, 7, 1.8), (1, 8.4, 0.9)),
                   ((-5, 4, 0.9), (0, 4, 2.8), (3, 7, 1.2))):
        jet.stroke(points, BREATH_CREAM)
    out.append(jet)
    # it curls back
    c = BREATH[1]
    roll = Drawing(*size).stroke([(-9, 5, 4), (0, 6, 11), (9, 8, 13)], c).oval(4, 6, 12, 5.8, c)
    roll.stroke(arc(8, 80, 265, (4, 5, 4.5, 5), middle=(-9, 12)), c).oval(-6, 20.5, 4.4, 4,
                                                                          c).stroke([(-14, 24, 1), (-7, 17, 4),
                                                                                     (-2, 11, 5)], c)
    roll.stroke(arc(8.4, 130, 240, (0.8, 1.8, 0.8), middle=(-9, 12)), BREATH_CREAM)
    for points in (((-5, 5, 0.8), (0, 4, 2.2), (5, 4.6, 0.8)), ((-1, 12, 0.8), (2, 10, 2.4), (3.5, 7.5, 0.8)),
                   ((7, 4, 0.8), (12, 5, 2.4), (13.6, 9, 0.8)),
                   ((-8, 21, 0.8), (-6, 21.8, 2), (-4, 20, 0.8))):
        roll.stroke(points, BREATH_CREAM)
    out.append(roll)
    # the great mass
    c = BREATH[2]
    mass = Drawing(*size)
    for x, up, rx, ry in ((1, 12, 13, 10), (9, 16, 9, 11), (-6, 8, 9, 7), (5, 6, 11, 5.6), (14, 10, 7, 7.5),
                          (-2, 19, 7, 6)):
        mass.oval(x, up, rx, ry, c)
    mass.stroke(arc(16, 165, 20, (0.8, 3.4, 5, 4), middle=(2, 15)), c).stroke(arc(12, 150, 60, (0.8, 2.6, 3),
                                                                                  middle=(1, 13)), c)
    mass.stroke(arc(19, 190, 232, (0.8, 2.6, 0.8), middle=(1, 15)), c).stroke(arc(20.5, 12, -22, (0.8, 2, 0.8),
                                                                                  middle=(2, 15)), c)
    mass.stroke(arc(15, 196, 250, (0.8, 2.8, 2), middle=(-1, 14)), c).oval(21, 4, 1.4, 1.6, c).oval(-20, 5, 1, 1.4, c)
    mass.stroke([(-9, 21, 0.8), (-10, 16, 2.4), (-8, 12, 0.9)], None).stroke([(-13, 8, 0.8), (-9, 5, 2), (-5, 5, 0.7)],
                                                                             None)
    mass.stroke([(-4, 28, 0.8), (1, 26.4, 2.2), (6, 23, 0.8)], None)
    for points in (arc(15.6, 130, 40, (0.8, 2, 0.8), middle=(2, 14)), arc(11, 60, -30, (0.8, 2.6, 0.8), middle=(3, 13)),
                   arc(16, 25, -30, (0.8, 2, 0.8), middle=(3, 13)), arc(8, 250, 320, (0.8, 2.6, 0.8), middle=(2, 13)),
                   ((-6, 17, 0.8), (-3, 18.6, 2.6), (1, 17, 0.8)), ((-7, 12, 0.8), (-3, 11, 2.2), (0, 13, 0.8)),
                   ((-10, 6, 0.8), (-6, 3.6, 2), (-2, 4, 0.8)), ((10, 5, 0.8), (14, 5, 2), (17, 8, 0.8))):
        mass.stroke(points, BREATH_CREAM)
    out.append(mass)
    # it opens in holes, yellower
    c = BREATH[3]
    torn = Drawing(*size).stroke([(-6, 25, 3), (-8, 20, 6.4), (-2, 17, 6), (3, 12, 7), (-1, 6, 7), (-6, 3.4, 4)], c)
    torn.stroke([(-11, 12, 3), (-6, 11, 5), (-2, 13, 4)], c).stroke(arc(14, 78, -35, (1.4, 5, 6.4, 5), middle=(1, 13)),
                                                                    c)
    torn.stroke(arc(19.5, 50, -15, (1, 4, 4.4, 1.4), middle=(0, 13)), c).stroke([(6, 3, 3), (11, 4, 6), (16, 8, 4)], c)
    torn.stroke(arc(19, 128, 100, (0.8, 2.6, 0.8), middle=(0, 14)), c).stroke(arc(17, 100, 66, (0.8, 3, 0.9),
                                                                                  middle=(2, 15)), c)
    for x, up, rx, ry in ((-17, 15, 0.9, 1.6), (-16, 5, 1, 1.3), (20, 24, 0.8, 1.6), (-13, 3, 1.2, 1), (19, 3, 1, 1.4)):
        torn.oval(x, up, rx, ry, c)
    for points in (arc(14, 60, 0, (0.8, 2.2, 0.8), middle=(1, 13)), ((-8, 22, 0.8), (-5, 20, 2), (-3, 18, 0.8)),
                   ((0, 14, 0.8), (3, 11, 2.2), (1, 7, 0.8)),
                   arc(19.5, 35, 0, (0.8, 1.6, 0.8), middle=(0, 13)), ((7, 3.4, 0.8), (11, 4.4, 2), (14, 7, 0.8))):
        torn.stroke(points, BREATH_CREAM)
    out.append(torn)
    return out


def breath_pieces():
    """What is left of it: (the piece, where its middle is: aside, up, ahead of the middle of the breath, how it is
    turned, when it goes)."""
    c, d = BREATH[4], BREATH[5]
    tall = Drawing(12, 18, centered=True).stroke([(2, 8, 2), (-1, 4, 6), (-2, -1, 5), (1, -5, 3.4), (3, -7.6, 1)], c)
    tall.stroke([(-2, 5, 0.8), (-2.4, 1, 1.8), (-0.6, -3, 0.8)], BREATH_CREAM)
    hook = Drawing(16, 14, centered=True).stroke(arc(4.6, 160, -70, (1, 5, 5.4, 1), middle=(0.6, -0.6)), c)
    hook.stroke(arc(5.6, 80, -20, (0.8, 1.8, 0.8), middle=(0.6, -0.6)), BREATH_CREAM)
    blade = Drawing(12, 20, centered=True).stroke(arc(15, 48, -32, (1, 5, 5, 1), middle=(-10.4, -1)), d)
    blade.stroke(arc(15.6, 34, -10, (0.8, 1.8, 0.8), middle=(-10.4, -1)), BREATH_CREAM)
    thin = Drawing(10, 16, centered=True).stroke(arc(13, 40, -30, (0.8, 3, 0.8), middle=(-9.6, -1)), d)
    foot = Drawing(18, 12, centered=True).stroke([(-6, 3, 1), (-3, -2.6, 4.6), (3, -2.6, 5), (6.6, 1.6, 3),
                                                  (6.4, 4.4, 1)], c)
    foot.stroke([(-2.6, -2, 0.8), (1.4, -3, 1.6), (5, -0.6, 0.8)], BREATH_CREAM)
    drop = Drawing(6, 5, centered=True).stroke([(-2, 1.2, 0.8), (0, -0.4, 2.4), (2, 0.6, 0.8)], d)
    return ((tall, -5, 20, -10, 75, 1.06), (hook, 4, 11, -5, 110, 1.18), (hook, -8, 8, 0, 50, 1.0),
            (blade, 6, 18, 8, 62, 1.12),
            (blade, -6, 15, 11, 118, 1.16), (blade, 10, 13, 2, 20, 1.0), (thin, -2, 18, 17, 95, 1.04),
            (thin, 12, 19, -3, 140, 0.94),
            (foot, 5, 4.5, 12, 80, 1.2), (foot, -9, 4.5, 5, 130, 1.1), (drop, -3, 3, -12, 90, 0.96),
            (drop, 9, 24, 4, 60, 0.92),
            (drop, 2, 3, 2, 40, 1.04), (drop, -10, 22, -2, 120, 0.98))


def celestial_breath():
    """The four first pictures of the breath, each on three planes opening ahead like a fan, so that it has its body
    from every side: it goes from under the cat to 3 blocks ahead, rolling forward; then its pieces, crescents thinning
    out."""
    model, root, bones = start_of("celestial_breath")
    # (when it is seen, where its middle is ahead, its scale)
    steps = ((0, 0.06, -15, -17, 0.8, 1.0), (0.06, 0.16, -16, -18, 0.95, 1.05), (0.16, 0.36, -19, -22, 0.96, 1.08),
             (0.36, 0.52, -22, -24, 1.04, 1.06))
    for k, (picture, (begin, end, z0, z1, s0, s1)) in enumerate(zip(breath_pictures(), steps)):
        bone = one_bone(model, root, bones, f"breath_{k}", scale=between((begin, s0, None), (end - 0.002, s1, O)),
                        position=moved((begin, (0, 0, z0), None), (end, (0, 0, z1), None)),
                        rotation=turned((begin, (-4, 0, 0), None), (end, (3, 0, 0), None)))
        card(model, bone, picture, (0, 0.2, 0), f"breath_{k}", turns=(90, 38, 142))
    for k, (picture, x, up, ahead, turn, gone) in enumerate(breath_pieces()):
        at = (x, up, -25 - ahead)
        # thinner and thinner, going on ahead
        piece = one_bone(model, root, bones, f"piece_{k}", at=at,
                         scale=scale((0.52, 1.2, None), (0.74, [1.15, 1.1, 1], None),
                                     (round(gone - 0.1, 3), [0.75, 0.85, 1], None),
                                     (gone, [0.1, 0.3, 1], I)),
                         position=moved((0, (0, 0, 0), None), (0.52, (0, 0, 0), None), (gone, (0.15 * x, 1, -5), O)))
        card(model, piece, picture, at, f"piece_{k}", turns=(turn,))
    return model, played(1.2, bones)


# --- Particules Spirituelles ------------------------------------------------------------------------------------------

GLYPH = {"fill": (156, 182, 148, 236), "cut": (91, 114, 99, 246), "edge": (91, 112, 99, 244),
         "far": (137, 141, 161, 142),
         "faint": (126, 152, 124, 240)}
GLYPH_RADIUS = 3 * BLOCK


def glyph_fill(drawing):
    r = GLYPH_RADIUS
    for far, color in ((r - 0.3, GLYPH["far"]), (r - 4.4, GLYPH["edge"]), (r - 7.4, GLYPH["fill"])):
        drawing.oval(0, 0, far, far, color)
    return drawing


def glyph_cuts(drawing):
    """The dark pieces cut out of it: ten teeth along its edge, two flowers in its middle."""
    for k in range(10):
        a = 36 * k
        drawing.shape([(r * math.cos(math.radians(a + t)), r * math.sin(math.radians(a + t)))
                       for r, t in ((41, -8), (41, 0), (41, 8), (33, 6.5), (33, -6.5))], GLYPH["cut"])
    for side in (-1, 1):
        for x, up in ((0, 3.4), (-3.6, 0), (3.6, 0), (-2, -3.6), (2, -3.6), (0, 0)):
            drawing.oval(x, side * (10 + up), 3, 3, GLYPH["cut"])
    return drawing


def glyph_tree(drawing):
    """What it shows first: a tree on a mound, paler pieces along its edge."""
    for k in range(10):
        a = 36 * k + 18
        drawing.shape([(r * math.cos(math.radians(a + t)), r * math.sin(math.radians(a + t)))
                       for r, t in ((37, -7), (37, 0), (37, 7), (31, 6), (31, -6))], GLYPH["faint"])
    for x, up, r in ((0, 14, 5), (-5, 11, 4), (5, 11, 4), (0, 9, 4)):
        drawing.oval(x, up, r, r, GLYPH["faint"])
    drawing.stroke([(0, 8, 2), (0, 0, 2.4), (0, -5, 3.4)], GLYPH["faint"])
    return drawing.stroke([(-18, -5, 1), (-9, -8, 3.6), (0, -9, 4.4), (9, -8, 3.6), (18, -5, 1)], GLYPH["faint"])


VEIL = ((20, 12, 12), (12, 20, 12), (12, 12, 20), (16, 16, 12), (12, 16, 16), (16, 12, 16))


def seed_paint(ctx):
    """The seed: grey-green, its top and the side of the light pale."""
    x, y, z = ctx.local - np.array((0, 8, 0))
    lit = y - 0.5 * x - 0.5 * z
    if ctx.normal[1] < -0.5:
        return 133, 158, 126, 255
    return (244, 242, 232, 255) if lit > 5 else (206, 216, 196, 255) if lit > 1.5 else (159, 184, 151, 255)


def shell_paint(ctx):
    """The veil around it: a net of hexagons, its inside barely seen. Only the outside of its three blocks is
    painted."""
    point = abs(ctx.local + 0.2 * ctx.normal - np.array((0, 8, 0)))
    for size in VEIL:
        if size != tuple(b - a for a, b in zip(ctx.cube.frm, ctx.cube.to)) and all(p < s / 2
                                                                                   for p, s in zip(point, size)):
            return CLEAR
    flat = abs(ctx.normal[1]) > 0.5
    u, v = (ctx.local[0], ctx.local[2]) if flat else (ctx.local[0] + ctx.local[2], ctx.local[1] - 8)
    row = math.floor(v / 5)
    a, b = (u + 4 * (row % 2)) % 8, v % 5
    line = b < 1 and 1 <= a < 8 or b >= 1 and a < 1
    return (206, 232, 212, 92) if line else (190, 214, 196, 38)


def spirit_glyph():
    """A white light on the ground, a seed in its veil jumps out of it, leaving a dark hole which closes; it falls back
    and opens as a round flat glyph, 3 blocks around, a ring leaving it; a tree shows on it, then its ten teeth and its
    two flowers. The glyph stays, turning very slowly and breathing, then goes pale."""
    model, root, bones = start_of("spirit_glyph")
    length, pale = 12.0, 11.4
    white = Drawing(40, 40, centered=True)
    for r, alpha in ((19.5, 45), (16, 85), (12.5, 135), (9, 200)):
        white.oval(0, 0, r, r, (250, 250, 246, alpha))
    bone = one_bone(model, root, bones, "light", scale=between((0.02, [0.3, 1, 0.3], None), (0.08, [1.2, 1, 1.2], O),
                                                               (0.2, [0.95, 1, 0.95], None)))
    lying(model, bone, white, 0.5, "light")
    hole = Drawing(40, 40, centered=True)
    for r, color in ((19.5, (211, 185, 76, 60)), (16.5, (165, 134, 55, 120)), (13.5, (112, 78, 32, 185)),
                     (10, (54, 14, 5, 250))):
        hole.oval(0, 0, r, r, color)
    bone = one_bone(model, root, bones, "hole", scale=between((0.2, [0.95, 1, 0.95], None), (0.26, [1.1, 1, 1.1], O),
                                                              (0.4, [0.7, 1, 0.7], None),
                                                              (0.5, [0.1, 1, 0.1], None)))
    lying(model, bone, hole, 0.55, "hole")
    seed = one_bone(model, root, bones, "seed", at=(0, 8, 0),
                    position=moved((0.06, (0, -6, 0), None), (0.12, (0, 2, 0), None), (0.2, (0, 16, 0), None),
                                   (0.28, (0, 27, 0), O),
                                   (0.36, (0, 24, 0), I), (0.44, (0, 12, 0), None), (0.52, (0, -5, 0), None)),
                    scale=between((0.06, [1.2, 0.5, 1.2], None), (0.12, [1.05, 0.95, 1.05], None),
                                  (0.2, [0.85, 1.35, 0.85], S),
                                  (0.28, [1.05, 0.95, 1.05], S), (0.44, [1, 1.1, 1], S), (0.52, [1.3, 0.7, 1.3], None)))
    glowing([model.cube(seed, (-w / 2, 8 - h / 2, -d / 2), (w / 2, 8 + h / 2, d / 2), seed_paint, inflate=-0.012 * k,
                        name=f"seed_{k}")
             for k, (w, h, d) in enumerate(((10, 8, 6), (6, 12, 6), (6, 8, 10), (8, 10, 8)))])
    veil = one_bone(model, seed, bones, "veil", at=(0, 8, 0), rotation=[(0, NOTHING, None), (0.52, [0, 120, 0], None)])
    glowing([model.cube(veil, (-w / 2, 8 - h / 2, -d / 2), (w / 2, 8 + h / 2, d / 2), shell_paint, name=f"veil_{k}")
             for k, (w, h, d) in enumerate(VEIL)])
    ring = Drawing(64, 64, centered=True).oval(0, 0, 31.6, 31.6, (165, 255, 181, 150)).oval(0, 0, 30.2, 30.2, None)
    bone = one_bone(model, root, bones, "ring", scale=between((0.5, [0.3, 1, 0.3], None), (0.74, [1.9, 1, 1.9], O)))
    lying(model, bone, ring, 0.7, "ring")
    size = 2 * GLYPH_RADIUS
    full = glyph_cuts(glyph_fill(Drawing(size, size, centered=True)))
    breath = [(0.802, [1, 1, 1], None)]
    beats = 5
    for k in range(beats):
        t, half = 0.9 + (pale - 0.9) * (k + 0.5) / beats, (pale - 0.9) / beats / 2
        breath += [(round(t, 3), [0.985, 1, 0.985], S), (round(t + half - 0.004, 3), [1, 1, 1], S)]
    for name, drawing, keys in (
            ("tree", glyph_tree(glyph_fill(Drawing(size, size, centered=True))),
             between((0.5, [0.12, 1, 0.12], None), (0.68, [1.04, 1, 1.04], O), (0.8, [1, 1, 1], S))),
            ("glyph", full, between(*breath)),
            ("pale", full.faded(0.55), between((pale, [1, 1, 1], None), (11.7, [1, 1, 1], None))),
            ("paler", full.faded(0.25), between((11.704, [1, 1, 1], None), (length - 0.004, [1, 1, 1], None)))):
        bone = one_bone(model, root, bones, name, scale=keys, rotation=[(0, NOTHING, None), (length, [0, 45, 0], None)])
        lying(model, bone, drawing, 0.5, name)
    return model, played(length, bones)


# --- the columns of smoke ---------------------------------------------------------------------------------------------

def crescents(size, color, seed):
    """What is left of a puff: the round pieces of its edge."""
    drawing = Drawing(size, size, centered=True)
    far = size / 2 - 1.3
    for k in range(3):
        begin = 110 * k + 70 * noise(k, seed, 0, 61)
        long = 55 + 40 * noise(k, seed, 1, 61)
        drawing.stroke(arc(far, begin, begin + long, (0.9, 2.4, 0.9)), color)
    return drawing


# the lumps of a column: their middle, their width, their height, how they are turned
COLUMN = (((0, 5, 0), 13, 9, 20), ((-8, 6, 3), 10, 8, 50), ((8, 7, -2), 10, 8, 15), ((3, 5, 8), 10, 8, 70),
          ((-3, 6, -8), 10, 8, 35),
          ((-5, 14, 1), 10, 9, 0), ((5, 15, -2), 10, 9, 40), ((1, 15, 5), 9, 8, 65), ((0, 23, 0), 10, 9, 25),
          ((1, 31, 0), 8, 8, 50))


def column_of_smoke(model, parent, bones, key, start, colors, frame=FRAME, solid=False, opens=8, chunks=12, size=1.0,
                    at=(0, 0, 0),
                    first=0):
    """The burst of smoke of the FX 3148, 3385 and 21002, the same one in other colors: a pointed jet with big dark
    chunks in it, its lobes filling out into a heap of round smoke as high as 2.3 blocks, opening at its frame `opens`
    into the crescents of its edges, which thin out. colors: jet, chunk, smoke, shade, late (two). first: 1 without
    the small jet it begins with. solid: its chunks are earth, lit by the world."""
    def t(f):
        return round(start + f * frame, 4)

    holder = model.bone(key, at, parent=parent)
    bones[key] = {"scale": [(0, [size] * 3, None)]}
    ox, oy, oz = at

    def shown(f0, f1, s0, s1):
        return between((t(f0), s0, None), (t(f1) - 0.002, s1, O))

    # the jet: two pictures on crossed planes
    small = ((0, 2, 0, 27, 6), (-3, 2, -7, 12, 5), (3, 2, 7, 13, 5))
    tall = ((0, 4, 0.5, 40, 12), (-4, 4, -6, 31, 8), (5, 4, 8, 26, 8), (-7, 4, -11, 19, 7), (8, 4, 12.4, 16, 7),
            (0, 5, 0, 12, 20))
    for k, (f0, f1, tongues) in enumerate(((0, 2, small), (2 - 0.2 * first, 5, tall))):
        if k < first:
            continue
        jet = Drawing(28, 42)
        for x, up, tip, high, wide in tongues:
            jet.stroke([(x, up, wide * 0.8), (x + (tip - x) * 0.4, up + (high - up) * 0.45, wide),
                        (tip, high - 0.6, 1)], colors["jet"])
        if k:
            for x, up, rx, ry in ((0, 9, 3.4, 5.6), (-5, 12, 2.2, 2.8), (5.4, 8, 2.4, 3), (2.6, 17, 1.8, 2.6),
                                  (-3, 21, 1.2, 1.8),
                                  (-8, 7, 1.4, 1.8), (9, 13, 1.1, 1.5)):
                jet.oval(x, up, rx, ry, colors["chunk"])
        bone = model.bone(f"{key}_jet_{k}", at, parent=holder)
        bones[bone.name] = {"scale": shown(f0, f1, (0.75, 0.5 if k == 0 else 0.75, 0.75), (1, 1.04, 1))}
        card(model, bone, jet, at, bone.name, turns=(15, 75, 135))
    tones = (colors["smoke"], colors["smoke"], colors["shade"],
             tuple(round(c + (255 - c) * 0.16) for c in colors["smoke"][:3]) + (255,))
    for k, ((x, y, z), wide, high, turn) in enumerate(COLUMN):
        middle = (ox + x, oy + y, oz + z)
        # the top opens first
        gone = opens + (0 if y > 20 else 1 if y > 10 else 1.6) + 0.5 * (k % 3)
        bone = model.bone(f"{key}_puff_{k}", middle, parent=holder)
        bones[bone.name] = {"scale": scale((t(3.6 + 0.1 * k), 0.6, None), (t(6), 1.02, O), (t(gone), 1.1, None),
                                           (t(gone + 0.7), 0.6, I),
                                           (t(gone + 0.7) + 0.002, 0, None)),
                            "position": moved((0, (0, 0, 0), None), (t(5), (0, 0, 0), None),
                                              (t(gone + 0.7), (0.12 * x, 1.2, 0.12 * z), None))}
        puff(model, bone, middle, wide, high, tones, bone.name, turn=turn, seed=k)
        for j in range(2):
            if y < 10 or j == 0 or y > 20:
                azimuth = (math.degrees(math.atan2(-x, -z)) if abs(x) + abs(z) > 2 else 60 * k) + (0 if j == 0 else 105)
                dx, _, dz = toward(azimuth, 0)
                place = tuple(round(c, 1) for c in (middle[0] + 4 * dx, middle[1] + (1.5 if j else 0),
                                                    middle[2] + 4 * dz))
                bit_bone = facing(model, holder, bones, f"{key}_edge_{k}_{j}", place, azimuth, 25 if j else -20,
                                  t(gone + 0.3 * j),
                                  t(min(gone + 7.5 + (k * 3 + j) % 4, 18.2)), (1.5 * dx, 2.5, 1.5 * dz), s0=1.05,
                                  s1=1.15, hold=0.45)
                card(model, bit_bone, crescents(wide + 2 - (wide % 2), colors["late"][j], 3 * k + j),
                     place, bit_bone.name, turns=(0,))
    for k in range(chunks):
        azimuth = 360 * k / chunks + 14
        dx, _, dz = toward(azimuth, 0)
        place = (round(ox + 5 * dx, 1), oy + 5 + 3 * (k % 3), round(oz + 5 * dz, 1))
        out = 42 + 16 * ((k * 5) % 4)
        thrown_bit(model, holder, bones, f"{key}_chunk_{k}", place, (out * dx, 70 + 24 * ((k * 7) % 4), out * dz),
                   t(1.2 + 0.2 * (k % 3)),
                   t(9 + (k % 4)), (3, 2, 3) if k % 3 == 0 else (2, 2, 2), colors["chunk"], gravity=330, floor=oy + 1,
                   glow=not solid)
    return holder


# --- Ron-Ron ----------------------------------------------------------------------------------------------------------

PURR = {"jet": (240, 134, 209, 255), "chunk": (129, 49, 123, 255), "smoke": (212, 130, 160, 255),
        "shade": (190, 112, 136, 255),
        "late": ((185, 125, 112, 255), (159, 119, 76, 255))}


def purr_column():
    """The FX 3148: the pink and mauve column of smoke under the one it heals, its pieces turning to brown puffs, a
    yellow-green round of light on the ground as it opens."""
    model, root, bones = start_of("purr_column")
    light = Drawing(34, 34, centered=True)
    for r, color in ((16.6, (174, 173, 30, 235)), (15.4, None), (14.4, (174, 173, 30, 240)),
                     (12.6, (246, 247, 109, 180))):
        light.oval(0, 0, r, r, color)
    thin = Drawing(34, 34, centered=True).oval(0, 0, 16.6, 16.6, (174, 173, 30, 200)).oval(0, 0, 15.2, 15.2, None)
    for name, drawing, begin, end, s0, s1 in (("light", light, 0.24, 0.44, 0.5, 1), ("light_thin", thin, 0.44, 0.6, 1,
                                                                                     1.06)):
        bone = one_bone(model, root, bones, name, scale=between((begin, [s0, 1, s0], None), (end, [s1, 1, s1], O)))
        lying(model, bone, drawing, 0.5, name)
    column_of_smoke(model, root, bones, "smoke", 0, PURR, opens=6.2)
    return model, played(0.75, bones)


# --- Ecrasement -------------------------------------------------------------------------------------------------------

# its puffs, from one color to the next: (frame it begins at, the color, its shade)
SMASH = ((22, (255, 255, 112, 255), (246, 232, 84, 255)), (25.5, (253, 206, 124, 255), (244, 182, 100, 255)),
         (28.5, (251, 169, 155, 255), (236, 146, 142, 255)), (31, (236, 140, 172, 245), (206, 128, 178, 245)),
         (33, (170, 150, 188, 220), (146, 140, 190, 220)), (35.5, (110, 150, 188, 120), (96, 138, 184, 120)))


def belly_smash():
    """The ring of puffs thrown out by the belly of the purrsnikit: yellow, then orange, pink, mauve and blue, thinning
    out, to 3 blocks around, a ring of gold light inside it."""
    model, root, bones = start_of("belly_smash")
    first, count = 22, 13

    def far(f):
        return float(np.interp(f, (22, 23, 24, 26, 30, 34, 40), (15, 24, 30, 34, 37, 39, 40)))

    def t(f):
        return round((f - first) * FRAME, 4)

    gold = Drawing(80, 80, centered=True)
    for r, color in ((39.6, (255, 221, 100, 250)), (36, (255, 215, 94, 190)), (33, (255, 210, 88, 130)),
                     (30, (255, 205, 84, 80)),
                     (27, (255, 205, 84, 40)), (24, None)):
        gold.oval(0, 0, r, r, color)
    for name, drawing, begin, end in (("gold", gold, 22.5, 33), ("gold_pale", gold.faded(0.45), 33, 35.5)):
        keys = [(t(f), [far(f) / 41, 1, far(f) / 41], None) for f in (begin, *(x for x in (23, 24, 26, 30) if x > begin
                                                                               and x < end))]
        bone = one_bone(model, root, bones, name,
                        scale=between(*keys, (t(end) - 0.002, [far(end) / 41, 1, far(end) / 41], None)))
        lying(model, bone, drawing, 0.5, name)
    for s, (begin, color, shade) in enumerate(SMASH):
        end = SMASH[s + 1][0] if s + 1 < len(SMASH) else 39.5
        stage = one_bone(model, root, bones, f"ring_{s}")
        tones = (color, color, shade, tuple(round(c + (255 - c) * 0.4) for c in color[:3]) + color[3:])
        for k in range(count):
            azimuth = 360 * (k + 0.3 * noise(k, 0, 0, 71)) / count
            dx, _, dz = toward(azimuth, 0)
            wide, high = ((13, 11), (9, 7), (11, 9), (8, 7), (12, 8))[k % 5]
            off = (2, -2, 1, 3, -1)[k % 5]
            bone = model.bone(f"puff_{s}_{k}", (0, high / 2, 0), parent=stage)
            keys = [(t(f), ((far(f) + off) * dx, 0.5 * (f - 22) / 3, (far(f) + off) * dz), None)
                    for f in (begin, *(x for x in (23, 24, 26, 30, 34) if begin < x < end), end)]
            big = [min(1.15, 0.55 + 0.2 * (f - 22)) for f in (begin, end)]
            bones[bone.name] = {"position": moved(*keys), "scale": between((t(begin), big[0], None),
                                                                           (t(end) - 0.002, big[1], None))}
            puff(model, bone, (0, high / 2, 0), wide, high, tones, bone.name, turn=40 * k, seed=k)
    return model, played(0.7, bones)


def star_burst(drawing, middle, radius, hollow, points, seed, color, bite=0.0):
    """A star with curved rays, pointed, uneven; hollow: how far out its sides come back, from 0 to 1; bite: how big the
    hole in its middle is."""
    outline = []
    for k in range(points):
        a0, a1 = 360 * k / points, 360 * (k + 1) / points
        tip = a0 + 360 / points * (0.35 + 0.3 * noise(k, seed, 0, 81))
        long = radius * (0.68 + 0.32 * noise(k, seed, 1, 81))
        low = radius * hollow
        for f, r in ((0, low), (0.55, low + (long - low) * 0.22), (1, long)):
            outline.append((a0 + (tip - a0) * f, r))
        outline.append((tip + (a1 - tip) * 0.45, low + (long - low) * 0.22))
    x0, up0 = middle
    place = [(x0 + r * math.cos(math.radians(a)), up0 + r * math.sin(math.radians(a))) for a, r in outline]
    drawing.shape(place, color)
    if bite:
        drawing.oval(x0, up0, radius * bite, radius * bite, None)
    return drawing


# --- the smash of the aminita -----------------------------------------------------------------------------------------

SPARK = {"heart": (255, 255, 255, 255), "light": (255, 255, 222, 255), "rim": (255, 255, 176, 120)}
TOOTH = (167, 255, 178, 118)


def cap_smash():
    """The cap hits: a yellow and white star, then long sparks every way around the blow and a ring of light breaking
    up, and behind it a flat green see-through ring, across the blow, its teeth turned inwards, opening and thinning
    down to them."""
    model, root, bones = start_of("cap_smash")

    def t(f):
        return round((f - 15) * FRAME, 4)

    star = Drawing(19, 19, centered=True)
    star_burst(star, (0, 0), 8, 0.6, 11, 4, SPARK["light"]).oval(0, 0, 4.4, 4.4, SPARK["heart"]).rim(SPARK["rim"])
    bone = one_bone(model, root, bones, "star", scale=between((0, 0.7, None), (t(16), 1.15, O), (t(16.9), 0.55, I)))
    for name, turns, lean in (("star", (0, 90), 0), ("star_flat", (0,), 90)):
        card(model, bone, star, (0, 0, 0), name, turns=turns, lean=lean)
    # everything else turns around the way of the blow: up is -z in there
    front = model.bone("front", (0, 0, 0), parent=root, rotation=(-90, 0, 0))
    spike = Drawing(5, 16).stroke([(0, 0.6, 1), (0.3, 5, 3), (-0.2, 10, 1.8), (0.2, 15, 0.8)], SPARK["light"])
    spike.stroke([(0, 2, 0.8), (0.2, 5, 1.4), (0, 8, 0.8)], SPARK["heart"]).rim(SPARK["rim"])
    dashes = Drawing(5, 16)
    for up, long in ((3.4, 2.2), (8.6, 2), (13, 1.4)):
        dashes.stroke([(0, up - long, 0.8), (0.1, up, 1.2), (0, up + long, 0.8)], SPARK["light"])
    dashes.rim(SPARK["rim"])
    ways = ((5, 12, 1.0), (75, 25, 0.8), (140, 5, 0.75), (187, 14, 1.15), (262, 20, 0.9), (0, 90, 1.1))
    for k, (azimuth, elevation, size) in enumerate(ways):
        way = model.bone(f"way_{k}", (0, 0, 0), parent=front, rotation=(elevation - 90, azimuth, 0))
        for name, drawing, begin, end, out0, out1, s0, s1 in (("spike", spike, 15.8, 18.6, 3, 7, 0.4, 1),
                                                              ("dashes", dashes, 18.6, 21.4, 7, 10, 1, 1.05)):
            bone = one_bone(model, way, bones, f"{name}_{k}",
                            scale=between((t(begin), [size, size * s0, size], None), (t(begin + 0.8), [size] * 3, O),
                                          (t(end), [size * 0.8, size * s1, size * 0.8], None)),
                            position=moved((t(begin), (0, out0, 0), None), (t(end), (0, out1, 0), O)))
            card(model, bone, drawing, (0, 0, 0), bone.name)
    # a ring of light across the blow, in pieces, drops of light in it
    for name, begin, end, s0, s1, wide, pieces, drops in (
            ("ring", 16, 18.6, 0.6, 1.0, 2.6, ((20, 75), (100, 128), (150, 200), (218, 262), (285, 345)), 9),
            ("ring_thin", 18.6, 21.2, 1.0, 1.12, 1.4, ((28, 62), (104, 122), (160, 192), (228, 252), (300, 336)), 7)):
        ring = Drawing(32, 32, centered=True)
        for a, b in pieces:
            ring.stroke(arc(11.6, a, b, (0.8, wide, 0.8), end_radius=12.4), SPARK["light"])
        for k in range(drops):
            a = 2 * math.pi * (k + 0.5 * noise(k, 1, 0, 82)) / drops
            r = 3.6 + 4 * noise(k, 2, 0, 82)
            ring.oval(r * math.cos(a), r * math.sin(a), 0.9 * wide / 2, 0.7 * wide / 2 + 0.3, SPARK["light"])
        bone = one_bone(model, front, bones, name, scale=between((t(begin), [s0, 1, s0], None),
                                                                 (t(end) - 0.002, [s1, 1, s1], O)))
        lying(model, bone, ring.rim(SPARK["rim"]), 1, name)
    # the green ring across the blow: whole, then bitten by its teeth, then its teeth alone, pointing to its middle
    far = 22
    whole = Drawing(48, 48, centered=True).oval(0, 0, far, far, TOOTH).oval(0, 0, far - 7, far - 7, None)
    bitten = Drawing(48, 48, centered=True).oval(0, 0, far, far, TOOTH).oval(0, 0, far - 2.6, far - 2.6, None)
    alone = Drawing(48, 48, centered=True)
    for k in range(13):
        a, b = 360 * k / 13, 360 / 13
        deep = (8.6, 6, 7.4)[k % 3]
        for drawing, foot, tip, half in ((bitten, far - 2, far - 1.4 - deep, 0.36), (alone, far, far - 0.7 * deep,
                                                                                     0.2)):
            points = [(foot, a - half * b), (tip, a), (foot, a + half * b)]
            drawing.shape([(r * math.cos(math.radians(c)), r * math.sin(math.radians(c))) for r, c in points], TOOTH)
    for name, drawing, begin, end, s0, s1 in (("green", whole, 15, 17, 0.36, 0.72), ("green_bitten", bitten, 17, 20.4,
                                                                                     0.74, 0.97),
                                              ("green_teeth", alone, 20.4, 25, 0.97, 1.08)):
        bone = one_bone(model, front, bones, name, rotation=[(0, NOTHING, None), (0.5, [0, -16, 0], None)],
                        scale=between((t(begin), [s0, 1, s0], None), (t(end) - 0.002, [s1, 1, s1], O)))
        lying(model, bone, drawing, -4, name)
    return model, played(0.5, bones)


# --- the death of the aminita -----------------------------------------------------------------------------------------

SPORE = {"young": (46, 255, 185, 255), "young_top": (110, 255, 208, 255), "young_shade": (36, 219, 150, 255),
         "old": (92, 255, 217, 255), "old_top": (160, 255, 234, 255), "old_shade": (74, 226, 192, 255),
         "cream": (255, 255, 214, 255), "lime": (206, 255, 188, 255), "green": (125, 245, 183, 255),
         "rim": (255, 255, 169, 104), "stem": (72, 188, 150, 255)}


def spark_band(drawing, strokes):
    """Ribbons of sparks: lime with a cream heart, or green, a see-through yellow line around them."""
    for points, green in strokes:
        drawing.stroke(points, SPORE["green"] if green else SPORE["lime"])
        if not green:
            drawing.stroke([(x, up, max(0.7, w * 0.5)) for x, up, w in points], SPORE["cream"])
    return drawing.rim(SPORE["rim"])


def spore_burst():
    """A round mint cloud swells out of the aminita, rises on its stem like a mushroom and goes up alone, shrinking,
    while ribbons of yellow sparks turn around it near the ground, open to 1.6 block and break up."""
    model, root, bones = start_of("spore_burst")

    def t(f):
        return round((f - 17) * FRAME, 4)

    rise = [(17, 5), (18, 8), (19, 14), (20, 19), (22, 24), (24, 29), (27, 34), (30, 39), (33, 42)]
    middle = float(np.interp(21.5, *zip(*rise))) - 12
    first = [(t(f), (0, up - 12, 0), None) for f, up in rise if f < 21.5] + [(t(21.5), (0, middle, 0), None)]
    second = [(t(21.5), (0, middle, 0), None)] + [(t(f), (0, up - 12, 0), None) for f, up in rise if f > 21.5]
    for name, tones, keys, size in (
            ("young", ("young", "young", "young_shade", "young_top"), first,
             between((0, [0.55, 0.45, 0.55], None), (t(19), [1, 1, 1], O), (t(21.5) - 0.002, [1.04, 1, 1.04], None))),
            ("old", ("old", "old", "old_shade", "old_top"), second,
             scale((t(21.5), [1.04, 1, 1.04], None), (t(24), 0.86, None), (t(28), 0.6, None), (t(31), 0.3, None),
                   (t(33), 0, None)))):
        cloud = one_bone(model, root, bones, f"cloud_{name}", at=(0, 12, 0), position=moved(*keys), scale=size)
        lumps = (((0, 14, 0), 15, 12, 15), ((-7, 11, 2), 10, 9, 50), ((7, 11, -2), 11, 9, 5), ((1, 19, 1), 11, 9, 40),
                 ((1, 9, 6), 9, 8, 70), ((-2, 9, -6), 9, 8, 25))
        for k, (at, wide, high, turn) in enumerate(lumps):
            puff(model, cloud, at, wide, high, tuple(SPORE[c] for c in tones), f"cloud_{name}_{k}", turn=turn, seed=k)
    stem = Drawing(16, 20).stroke([(0, 19, 8), (0, 14, 7), (0, 9, 5), (0, 4, 8), (0, 1.5, 13)], SPORE["young"])
    stem.stroke([(-6, 1.4, 2), (0, 2, 4), (6, 1.4, 2)], SPORE["stem"])
    for x, up, r in ((0.4, 16, 2.2), (-0.6, 12, 1.7), (0.6, 8, 2), (0, 4.4, 1.4)):
        stem.oval(x, up, r, r * 1.2, SPORE["cream"])
    tear = Drawing(12, 20).stroke([(0, 18, 5), (0, 14, 8), (0.4, 9, 4), (0, 4, 1.6), (0.4, 0.5, 0.8)], SPORE["old"])
    tear.stroke([(0, 17, 1), (0.4, 13, 2), (0, 9, 1)], SPORE["cream"])
    wisp = Drawing(12, 18).stroke([(-2, 13, 1), (0, 16.6, 2.4), (2, 13, 3), (1, 8, 2), (0, 3, 0.8)], SPORE["old_shade"])
    for name, drawing, begin, end, up0, up1 in (("stem", stem, 18, 21.5, -2, 2), ("tear", tear, 21.5, 24.5, 1, 6),
                                                ("wisp", wisp, 24.5, 28, 5, 10)):
        bone = one_bone(model, root, bones, name,
                        scale=between((t(begin), [0.9, 0.9, 0.9], None), (t(end) - 0.002, [0.95, 1.06, 0.95], None)),
                        position=moved((t(begin), (0, up0, 0), None), (t(end), (0, up1, 0), None)))
        card(model, bone, drawing, (0, 0, 0), name, turns=(10, 70, 130))
    # the sparks: two rings, whole, then broken, then crumbs
    wide = 96
    bands = {
        "whole": spark_band(Drawing(wide, 10, wrap=True), (
            (((-44, 2, 0.9), (-28, 3, 2.6), (-10, 4, 3.4), (8, 3.4, 2.8), (24, 4.4, 1)), False),
            (((14, 6, 0.8), (28, 7.4, 2.4), (42, 6.6, 2.8), (54, 5, 1)), False),
            (((-30, 6.6, 0.8), (-18, 7.6, 1.8), (-6, 7, 0.8)), True))),
        "broken": spark_band(Drawing(wide, 10, wrap=True), (
            (((-44, 3, 0.8), (-36, 3.4, 2.4), (-27, 3, 0.8)), False), (((-20, 4, 0.8), (-10, 5, 2.4), (-2, 4, 0.8)),
                                                                       False),
            (((4, 3, 0.8), (12, 3.6, 2), (18, 3, 0.8)), True), (((24, 5.4, 0.8), (32, 6.6, 2.4), (40, 6, 0.8)), False),
            (((-31, 7, 0.8), (-25, 7.6, 1.5), (-20, 7, 0.8)), True), (((8, 7, 0.8), (14, 7.4, 1.4), (19, 7, 0.8)),
                                                                      False))),
        "crumbs": spark_band(Drawing(wide, 10, wrap=True), tuple(
            (((x - 2.2, 3 + k % 3, 0.8), (x, 3.6 + k % 3, 1.8), (x + 2.2, 3.2 + k % 3, 0.8)), k % 3 == 1)
            for k, x in enumerate((-42, -30, -21, -8, 3, 17, 29, 40))))}
    for r, (lean, foot, spin, small) in enumerate(((7, 4, -120, 0.84), (-9, 1, -170, 1.0))):
        holder = model.bone(f"sparks_{r}", (0, 0, 0), parent=root, rotation=(lean, 0, lean * 0.7))
        for name, begin, end, s0, s1 in (("whole", 17.6, 21.5, 0.62, 1.0), ("broken", 21.5, 25, 1.0, 1.14),
                                         ("crumbs", 25, 31.5, 1.14, 1.26)):
            flat = 0.6 if name == "crumbs" else 1
            bone = one_bone(model, holder, bones, f"{name}_{r}", at=(0, foot, 0),
                            scale=between((t(begin), [s0 * small, 1, s0 * small], None),
                                          (t(end) - 0.002, [s1 * small, flat, s1 * small], O)),
                            rotation=turned((t(17), (0, 130 * r, 0), None), (t(31), (0, 130 * r + spin, 0), O)))
            rolled(model, bone, bands[name], 12, f"{name}_{r}", y=foot, lean=12)
    return model, played(0.7, bones)


# --- the water of the gloots ------------------------------------------------------------------------------------------

BLUE = {"light": (77, 201, 255, 255), "deep": (35, 113, 190, 255), "foot": (16, 132, 198, 255),
        "cyan": (0, 205, 255, 255),
        "white": (255, 255, 255, 255)}


def water_jet(stage):
    """The column of FX_0 of the lil gloot: a tall blade of light blue with two points, dark blue blades in it; then
    thinner, then a needle with drops over it."""
    jet = Drawing(16, 50)
    if stage == 0:
        jet.shape([(-6.6, 0), (-6.2, 12), (-4.6, 26), (-2.6, 38), (-1, 45), (0, 46), (0.8, 50), (2.2, 44), (4, 32),
                   (5.8, 18), (6.6, 0)], BLUE["light"])
        for x, low, top, r in ((-2.9, -2, 31, 2.1), (2.4, -2, 35, 2.3), (-0.2, 28, 39, 1)):
            jet.stroke([(x * 1.15, low, r * 2), (x, (low + top) / 2, r * 2), (x * 0.6, top, 0.8)], BLUE["deep"])
    elif stage == 1:
        jet.shape([(-4.4, 0), (-3, 4), (-2.6, 20), (-1.6, 36), (-0.6, 42), (0.4, 47), (1.4, 41), (2.4, 26), (3, 4),
                   (4.4, 0)], BLUE["light"])
        jet.stroke([(-0.9, -1, 2.8), (-0.8, 14, 2.2), (-0.4, 27, 0.8)], BLUE["deep"])
        jet.stroke([(1, -1, 2.6), (0.9, 14, 2), (0.4, 31, 0.8)], BLUE["deep"])
    else:
        jet.shape([(-3.4, 0), (-1.5, 3), (-1.2, 16), (-0.5, 30), (0.5, 30), (1.2, 14), (1.5, 3), (3.4, 0)],
                  BLUE["light"])
        jet.stroke([(0, -1, 2), (0, 9, 1.2), (0, 16, 0.8)], BLUE["deep"])
        jet.oval(0, 34, 0.8, 1.8, BLUE["light"]).oval(-0.8, 39.6, 0.7, 1.4,
                                                      BLUE["light"]).oval(0.4, 45, 0.7, 1.2, BLUE["light"])
    return jet


def crown_picture(wide, stage, seed):
    """The crown of splashes unrolled, `wide` pixels around: at first a sheet of water, dark at its foot, cyan, edged
    with white and drawn out in fingers; then torn, all white but a few patches; then drops falling."""
    crown = Drawing(wide, 22, wrap=True)
    white, cyan, foot = BLUE["white"], BLUE["cyan"], BLUE["foot"]
    count = wide // 10
    step = wide / count
    fingers = []
    for k in range(count):
        x = (k + 0.5) * step - wide / 2
        fingers.append((k, x, (21, 12, 16, 9, 19, 13)[(k + seed) % 6], x + (2.6 if k % 2 else -2.2)))
    for k, x, tall, tip in fingers:
        if stage == 0:
            crown.shape([(x - step * 0.62, 0), (x - step * 0.62, 6.4), (x - 2.4, 8), (tip - 0.9, tall),
                         (tip + 0.9, tall),
                         (x + 2.6, 8.4), (x + step * 0.62, 6.4), (x + step * 0.62, 0)], white)
            if k % 3 == 0:
                crown.oval(tip + 2.6, tall - 2, 0.9, 1.3, white)
        elif stage == 1:
            crown.stroke([(x - 2, 1, 4), (x - 0.4, 6, 3), (tip, tall * 0.72, 1.6), (tip + 0.6, tall * 0.86, 0.8)],
                         white)
            crown.stroke([(x - step * 0.5, 3.4, 2.6), (x, 2, 3.4), (x + step * 0.5, 4, 2.6)], white)
            crown.oval(tip + (1.6 if k % 2 else -1.4), min(tall + 0.4, 20.6), 0.8, 1.4, white)
            if k % 2:
                crown.oval(x + 3, 9 + tall * 0.2, 1, 1.5, white)
        else:
            crown.oval(x, 2.2, 3.4 - (k % 3) * 0.7, 1.3, white).oval(x + 3.6, 5 + (k * 5) % 7, 0.9, 1.3, white)
            if k % 2:
                crown.stroke([(x - 3, 4, 0.8), (x - 2, 7, 1.8), (x - 2.6, 10, 0.8)], white)
    for k, x, tall, tip in fingers:
        if stage == 0:
            crown.shape([(x - step * 0.42, 4), (x - 1.2, 8), (x + (tip - x) * 0.5, tall * 0.62), (x + 1.6, 8),
                         (x + step * 0.42, 4)], cyan)
            crown.shape([(x - step * 0.55, -1), (x - step * 0.55, 2 + k % 2), (x, 3.6 - k % 2),
                         (x + step * 0.55, 2 + (k + 1) % 2), (x + step * 0.55, -1)], foot)
        elif stage == 1 and k % 2 == 0:
            crown.oval(x - 1, 3, 1.8, 1.5, cyan).shape([(x - 4, -1), (x - 3, 1), (x + 3, 1.2), (x + 4, -1)], foot)
    return crown


def puddle_picture(radius, seed):
    """The water left on the ground: a ragged white ring, cyan and dark blue inside it, splashes thrown further out."""
    def around(points, share):
        return [(d * share * math.cos(math.radians(a)), d * share * math.sin(math.radians(a))) for a, d in points]

    puddle = Drawing(2 * radius, 2 * radius, centered=True)
    r = radius * 0.78
    edge = [(a, r * (0.84 + 0.1 * math.sin(math.radians(5 * a + 40 * seed)) + 0.12 * noise(a // 24, seed, 0, 92)))
            for a in range(0, 360, 6)]
    puddle.shape(around(edge, 1), BLUE["white"]).shape(around(edge, 0.8), BLUE["cyan"])
    puddle.stroke(arc(r * 0.64, 200, 330, (0.8, r * 0.12, 0.8)), BLUE["foot"])
    for a in (20, 95, 160, 250):
        puddle.oval(r * 0.72 * math.cos(math.radians(a)), r * 0.72 * math.sin(math.radians(a)), r * 0.2, r * 0.17,
                    BLUE["white"])
    inner = [(a, r * (0.5 + 0.05 * math.sin(math.radians(4 * a)))) for a in range(0, 360, 10)]
    puddle.shape(around(inner, 1.16), BLUE["white"]).shape(around(inner, 1), None)
    for k in range(11):
        a = 2 * math.pi * (k + 0.6 * noise(k, seed, 1, 92)) / 11
        d = radius * (0.82 + 0.1 * noise(k, seed, 2, 92))
        puddle.oval(d * math.cos(a), d * math.sin(a), radius * 0.07, radius * 0.05, BLUE["white"])
    return puddle


def splashes(model, root, bones, panels, reach, puddle_radius, length, rings):
    """What is the same in the two effects of water: the crown, its drops, the puddle going pale, rings on it. panels:
    how many of 10 pixels the crown has; reach: how far out its drops fall."""
    def t(f):
        return round(f * FRAME, 4)

    stages = ((7, 24, ((0, [0.35, 0.25, 0.35]), (2, [0.62, 0.7, 0.62]), (4, [0.85, 0.95, 0.85]), (7, [0.98, 1, 0.98]))),
              (11.5, 34, ((7, [0.95, 1.1, 0.95]), (9, [1.02, 1.08, 1.02]), (11.5, [1.1, 0.8, 1.1]))),
              (15.5, 46, ((11.5, [1.04, 0.95, 1.04]), (15.5, [1.12, 0.3, 1.12]))))
    for k, (end, lean, keys) in enumerate(stages):
        bone = one_bone(model, root, bones, f"crown_{k}",
                        scale=between(*[(t(f), s, None) for f, s in keys[:-1]], (t(end) - 0.002, keys[-1][1], None)))
        rolled(model, bone, crown_picture(10 * panels, k, k), panels, f"crown_{k}", lean=lean)
    puddle = puddle_picture(puddle_radius, 3)
    last = length / FRAME
    steps = ((11.5, 15, 1.0), (15, min(19, last * 0.8), 0.66), (min(19, last * 0.8), min(24, last * 0.9), 0.38),
             (min(24, last * 0.9), min(33, last), 0.18))
    for k, (begin, end, share) in enumerate(steps):
        s = 0.9 + 0.03 * k
        bone = one_bone(model, root, bones, f"puddle_{k}",
                        scale=between((t(begin), [s, 1, s], None), (t(end) - 0.002, [s + 0.03, 1, s + 0.03], None)))
        lying(model, bone, puddle if share == 1 else puddle.faded(share), 0.5, f"puddle_{k}")
    ring = Drawing(30, 30, centered=True).oval(0, 0, 14.4, 14.4, BLUE["light"]).oval(0, 0, 13, 13, None)
    for a in (40, 170, 290):
        ring.stroke(arc(13.8, a, a + 34, (2.6, 2.6)), None)
    for k, (begin, end, s0, s1) in enumerate(rings):
        bone = one_bone(model, root, bones, f"ring_{k}", scale=between((t(begin), [s0, 1, s0], None),
                                                                       (t(end), [s1, 1, s1], O)))
        lying(model, bone, ring, 0.75, f"ring_{k}", tiles=1)
    count = panels + 4
    for k in range(count):
        dx, _, dz = toward(360 * k / count + 9, 0)
        near = 0.55 * reach
        at = (round(near * dx, 1), 13, round(near * dz, 1))
        out = (reach * (0.75 + 0.25 * noise(k, 5, 0, 93)) - near) / 0.42
        thrown_bit(model, root, bones, f"drop_{k}", at, (out * dx, 45 + 30 * noise(k, 6, 0, 93), out * dz),
                   t(5 + 0.6 * (k % 4)),
                   t(17 + (k % 3)), (2, 3, 2) if k % 3 == 0 else (1, 2, 1), BLUE["cyan"] if k % 4 == 1
                   else BLUE["white"],
                   gravity=330, floor=1, tumble=(0, 0, 0))


def water_spout():
    """The FX_0 of the lil gloot: a tall pointed column of water shoots up 3 blocks out of a crown of white splashes,
    thins down to a needle and drops while the crown falls back in a puddle, pale rings on it."""
    model, root, bones = start_of("water_spout")

    def t(f):
        return round(f * FRAME, 4)

    stages = ((14, ((0, [0.5, 0.24, 0.5]), (2, [0.95, 0.62, 0.95]), (4, [1.12, 0.82, 1.12]), (6, [1.04, 0.94, 1.04]),
                    (9, [1, 1, 1]), (14, [0.78, 0.98, 0.78]))),
              (21, ((14, [1.15, 1, 1.15]), (18, [0.95, 0.96, 0.95]), (21, [0.75, 0.9, 0.75]))),
              (29, ((21, [1.15, 1, 1.15]), (25, [0.9, 0.78, 0.9]), (28, [0.7, 0.4, 0.7]), (29, [0.4, 0.1, 0.4]))))
    for k, (end, keys) in enumerate(stages):
        bone = one_bone(model, root, bones, f"jet_{k}",
                        scale=between(*[(t(f), s, None) for f, s in keys[:-1]], (t(end) - 0.002, keys[-1][1], None)))
        card(model, bone, water_jet(k), (0, 0, 0), f"jet_{k}", turns=(0, 45, 90, 135))
    splashes(model, root, bones, 10, 24, 26, 1.7, ((15, 22, 0.35, 0.8), (21, 28, 0.2, 0.62), (27, 36, 0.15, 0.6)))
    return model, played(1.7, bones)


def water_splash():
    """The same crown, splashes and puddle, without the column, 3 blocks around."""
    model, root, bones = start_of("water_splash")
    splashes(model, root, bones, 20, 44, 46, 0.8, ((9, 19, 0.5, 1.9), (13, 19.9, 0.3, 1.2)))
    return model, played(0.8, bones)


# --- the slap of the splatch fountain ---------------------------------------------------------------------------------

SLAP = {"blue": (24, 209, 255, 255), "deep": (57, 160, 255, 255), "pool": (93, 223, 255, 255),
        "white": (255, 255, 255, 255),
        "pale": (219, 252, 255, 255), "glow": (102, 255, 255)}


def splotch():
    """The hand of water bursting on the ground: jets of cyan water spouting every way, a white ring around them, broken
    little by little, pale water thrown on the ground, drops, a soft cyan glow."""
    model, root, bones = start_of("splotch")

    def t(f):
        return round((f - 26) * FRAME, 4)

    glow = Drawing(48, 48, centered=True)
    for r, alpha in ((23.6, 30), (18, 48), (12, 74)):
        glow.oval(0, 0, r, r, SLAP["glow"] + (alpha,))
    bone = one_bone(model, root, bones, "glow", scale=between((0, [0.7, 1, 0.7], None), (t(28), [1, 1, 1], O),
                                                              (t(34), [1, 1, 1], None), (t(37), [0.5, 1, 0.5], I)))
    lying(model, bone, glow, 0.4, "glow")
    pool = Drawing(30, 30, centered=True)
    star_burst(pool, (0, 0), 14.6, 0.66, 9, 2, SLAP["pale"])
    pool.oval(0, 0, 8, 7.4, SLAP["pool"])
    bone = one_bone(model, root, bones, "pool", scale=between((0, [0.6, 1, 0.6], None), (t(28), [1.08, 1, 1.08], O),
                                                              (t(29.4), [1.12, 1, 1.12], None)))
    lying(model, bone, pool, 0.6, "pool")
    # the ring, round as a ball seen from every side: upright on crossed planes
    white = SLAP["white"]
    ring = Drawing(42, 42, centered=True).stroke(arc(17.4, 200, -70, (0.9, 4.4, 5.6, 4, 1.4)), white)
    ring.stroke(arc(18, 190, 290, (0.9, 2.6, 0.9)), white).stroke(arc(14.4, 160, 20, (0.8, 1.6, 0.8)), white)
    thin = Drawing(42, 42, centered=True).stroke(arc(18.4, 150, 20, (0.8, 3, 0.8)), white)
    thin.stroke(arc(18.8, 8, -50, (0.8, 1.8, 0.8)), white).stroke(arc(18.8, 215, 170, (0.8, 1.8, 0.8)), white)
    thin.stroke(arc(15.6, 120, 60, (0.8, 1.4, 0.8)), white)
    rest = Drawing(42, 42, centered=True).stroke(arc(19, 92, 48, (0.8, 2, 0.8)), white)
    rest.stroke(arc(19, -10, -34, (0.8, 1.6, 0.8)), white).stroke(arc(19, 200, 178, (0.8, 1.6, 0.8)), white)
    for name, drawing, begin, end, s0, s1 in (("ring", ring, 26, 28.2, 0.72, 0.94), ("ring_thin", thin, 28.2, 30.6,
                                                                                     0.96, 1.02),
                                              ("ring_rest", rest, 30.6, 34.5, 1.02, 1.06)):
        bone = one_bone(model, root, bones, name, at=(0, 15, 0), rotation=[(0, NOTHING, None),
                                                                           (t(35), [0, 30, 0], None)],
                        scale=between((t(begin), s0, None), (t(end) - 0.002, s1, O)))
        card(model, bone, drawing, (0, 15, 0), name, turns=(20,))
        card(model, bone, drawing, (0, 15, 0), f"{name}_side", turns=(110,), roll=0 if name == "ring" else 30)
    # the jets
    low = Drawing(30, 24)
    for x, tip, high, wide in ((-1, -5, 21, 5), (1, 1.6, 18, 5.4), (4, 8, 15, 4), (-4, -11, 12, 3.6), (6, 12.6, 10, 3)):
        low.stroke([(x, 1, wide * 0.8), ((x + tip) / 2, high * 0.5, wide), (tip, high - 1, 0.9)], SLAP["deep"])
        low.stroke([(x, 2, wide * 0.5), ((x + tip) / 2, high * 0.5, wide * 0.5), (x + (tip - x) * 0.8, high * 0.8,
                                                                                  0.8)],
                   SLAP["blue"])
    tall = Drawing(46, 34)
    for points in (((0, 6, 3), (-2, 14, 5), (-3, 22, 3), (-5, 29, 1.4)), ((2, 5, 3), (4, 13, 4.6), (7, 20, 2.6),
                                                                          (9, 25, 1.2)),
                   ((-4, 7, 2.6), (-9, 12, 3), (-15, 14, 1.6), (-19, 17, 2.8)), ((-2, 12, 2), (-9, 20, 2),
                                                                                 (-12, 27, 1.4)),
                   ((6, 9, 2), (11, 14, 2.6), (15, 20, 1.6), (18.6, 29, 1.4), (20, 31, 3)),
                   ((8, 6, 2), (14, 9, 2.4), (18, 10, 1))):
        tall.stroke(points, SLAP["deep"])
        tall.stroke([(x, up, max(0.7, w * 0.5)) for x, up, w in points], SLAP["blue"])
    for x, up, r in ((-16, 24, 1), (3, 30, 1.1), (13, 26, 1), (-7, 32, 0.9), (20, 22, 1.1)):
        tall.oval(x, up, r, r * 1.2, SLAP["blue"])
    for name, drawing, begin, end, s0, s1 in (("jets_low", low, 26, 27.8, 0.7, 1.1), ("jets_tall", tall, 27.8, 30,
                                                                                      0.86, 1.05)):
        bone = one_bone(model, root, bones, name, scale=between((t(begin), s0, None), (t(end) - 0.002, s1, O)))
        card(model, bone, drawing, (0, 0, 0), name, turns=(50, 110, 170))
    # the pale water thrown out
    short, branches = Drawing(96, 12, wrap=True), Drawing(96, 12, wrap=True)
    for k in range(12):
        x = 8 * k - 44
        tip = x + (2.4 if k % 2 else -2)
        high = (10, 6, 8)[k % 3]
        short.shape([(x - 4.4, 0), (x - 4.4, 3), (x - 1.6, 4), (tip, high), (x + 1.8, 4), (x + 4.4, 3), (x + 4.4, 0)],
                    SLAP["pale"])
        if k % 3 != 1:
            branches.stroke([(x, 0.6, 2.2), (x, 4, 1.8), (tip, high, 1.6)], SLAP["pale"])
            branches.stroke([(x, 3, 1.4), (2 * x - tip, high * 0.7, 1.2)], SLAP["pale"])
        branches.stroke([(x - 2.6, 1, 1.2), (x + 2.6, 1.4, 1.2)], SLAP["pale"])
    for name, drawing, begin, end, first, last, lean in (("pale", short, 26, 28.4, [0.62, 0.6, 0.62], [0.92, 1, 0.92],
                                                          30),
                                                         ("pale_torn", branches, 28.4, 33, [0.96, 1.1, 0.96],
                                                          [1.16, 0.5, 1.16], 44)):
        bone = one_bone(model, root, bones, name, scale=between((t(begin), first, None), (t(end) - 0.002, last, O)))
        rolled(model, bone, drawing, 12, name, lean=lean)
    for k in range(26):
        dx, _, dz = toward(360 * k / 13 + 8, 0)
        at = (round(6 * dx, 1), 10 + 4 * (k % 3), round(6 * dz, 1))
        out = 20 + 36 * noise(k, 1, 0, 95)
        color = SLAP["pale"] if k % 4 == 2 else SLAP["blue"] if k % 3 else SLAP["deep"]
        thrown_bit(model, root, bones, f"drop_{k}", at, (out * dx, 30 + 80 * noise(k, 2, 0, 95), out * dz),
                   t(28 + 0.5 * (k % 3)),
                   t(37 + (k % 5)), ((1, 2, 1), (1, 1, 1), (2, 2, 2), (1, 1, 1))[k % 4], color, gravity=300, floor=1,
                   tumble=(90, 60, 0))
    return model, played(0.65, bones)


# --- the tongue of the lil gloot --------------------------------------------------------------------------------------

def tongue_impact():
    """Where the body of the lil gloot strikes: a white burst, its rays curved between their points, opening into a ring
    of spiky pieces which thin out."""
    model, root, bones = start_of("tongue_impact")
    white = (255, 255, 255, 250)
    small = star_burst(Drawing(26, 26, centered=True), (0, 0), 12.6, 0.46, 8, 1, white)

    def crown_of_shards(radius, hollow, hole, cuts):
        """The burst opened: a hole with curved sides, cut in pieces."""
        size = 2 * math.ceil(radius + 0.5)
        drawing = star_burst(Drawing(size, size, centered=True), (0, 0), radius, hollow, 9, 6, white)
        star_burst(drawing, (0, 0), hole, 0.82, 7, 3, None)
        for a, b in cuts:
            edge = [(0, 0)] + [(1.5 * radius * math.cos(math.radians(c)), 1.5 * radius * math.sin(math.radians(c)))
                               for c in (a, b)]
            drawing.shape(edge, None)
        return drawing

    wide = crown_of_shards(18, 0.6, 8.4, ((62, 74), (186, 196)))
    thin = crown_of_shards(20, 0.66, 12.2, ((58, 80), (126, 136), (182, 204), (262, 274)))
    for name, drawing, begin, end, s0, s1 in (("burst", small, 0, 0.06, 0.6, 1.05), ("burst_open", wide, 0.06, 0.13,
                                                                                     0.85, 1.0),
                                              ("burst_thin", thin, 0.13, 0.2, 0.96, 1.08)):
        bone = one_bone(model, root, bones, name, scale=between((begin, s0, None), (end - 0.002, s1, O)))
        card(model, bone, drawing, (0, 0, 0), name, turns=(0,), roll=10)
        card(model, bone, drawing, (0, 0, 0), f"{name}_side", turns=(80,), roll=-25)
    for k, (azimuth, elevation) in enumerate(((20, 60), (110, 25), (200, 50), (285, 10), (330, -35), (150, -40),
                                              (60, -15))):
        way = toward(azimuth, elevation)
        at = tuple(round(13 * c, 1) for c in way)
        holder = model.bone(f"shard_way_{k}", at, parent=root, rotation=(elevation - 90, azimuth, 0))
        bone = one_bone(model, holder, bones, f"shard_{k}", at=at,
                        scale=between((0.12, [0.8, 0.6, 0.8], None), (0.18, [1, 1.1, 1], O),
                                      (0.29, [0.2, 0.9, 0.2], None)),
                        position=moved((0.12, (0, 0, 0), None), (0.29, (0, 5, 0), O)))
        bit(model, bone, at, (1, 5, 2), white, f"shard_{k}")
    return model, played(0.3, bones)


# --- Fureur -----------------------------------------------------------------------------------------------------------

FURY = {"jet": (181, 131, 42, 255), "chunk": (78, 40, 16, 255), "smoke": (157, 109, 38, 255),
        "shade": (128, 86, 30, 255),
        "late": ((133, 90, 34, 255), (100, 62, 28, 255))}
FLASH = {"white": (255, 255, 255, 255), "cream": (255, 255, 225, 255), "gold": (254, 164, 41), "pale": (255, 224, 140)}


def cracks(size, color, count, seed, near=0.0, width=2.2):
    """Broken lines running out of the middle of the ground, some of them in two."""
    drawing = Drawing(size, size, centered=True)
    half = size / 2 - 0.6
    for k in range(count):
        a = 2 * math.pi * (k + 0.55 * noise(k, seed, 0, 97)) / count
        long = half * (0.62 + 0.38 * noise(k, seed, 1, 97))
        points, turn = [], a
        for j in range(5):
            r = near * half + (long - near * half) * j / 4
            turn = a + (0.22 if j % 2 else -0.16) * (1 if k % 2 else -1) * (1 - 0.3 * j / 4)
            points.append((r * math.cos(turn), r * math.sin(turn), max(0.8, width * (1 - 0.7 * j / 4))))
        for p, q in zip(points, points[1:]):
            drawing.stroke([p, q], color)
        if k % 2 == 0:
            x, up, w = points[2]
            drawing.stroke([(x, up, w), (x + 0.3 * half * math.cos(a + 0.8), up + 0.3 * half * math.sin(a + 0.8),
                                         0.8)], color)
    return drawing


def jagged_ring(size, color, outer, inner, points, seed, keep=1.0):
    """A ring of light on the ground, pointed outwards, uneven; keep: how much of it is left."""
    drawing = star_burst(Drawing(size, size, centered=True), (0, 0), outer, inner / outer + 0.1, points, seed, color)
    drawing.oval(0, 0, inner, inner, None)
    for k in range(points):
        if noise(k, seed, 2, 97) > keep:
            drawing.stroke(arc((outer + inner) / 2, 360 * k / points, 360 * (k + 0.8) / points,
                               (outer - inner + 3,) * 2), None)
    return drawing


def fury_impact():
    """The FX 3385: a white star of light in a gold halo, a long point going up, then a brown column of earth and big
    clods bursts out of the ground in a jagged yellow ring, opens in round smoke and thins out over a cracked crater."""
    model, root, bones = start_of("fury_impact")

    def t(f):
        return round(f * FRAME, 4)

    def halo():
        picture = Drawing(42, 46)
        for r, alpha in ((20.5, 34), (16, 50), (11.5, 74)):
            picture.oval(0, 16, r, r * 1.14, (FLASH["gold"] if r > 12 else FLASH["pale"]) + (alpha,))
        return picture

    low = star_burst(halo(), (0, 9), 15.5, 0.42, 9, 3, FLASH["white"])
    high = star_burst(halo(), (0, 13), 17, 0.6, 9, 5, FLASH["cream"])
    high.shape([(-4.6, 20), (-1.6, 28), (0, 45.5), (1.6, 28), (4.6, 20)], FLASH["cream"])
    for name, drawing, begin, end, s0, s1 in (("star", low, 0, 1, 0.85, 1), ("star_high", high, 1, 2, 0.95, 1.05)):
        bone = one_bone(model, root, bones, name, scale=between((t(begin), s0, None), (t(end) - 0.002, s1, O)))
        card(model, bone, drawing, (0, 0, 0), name, turns=(15, 105))
    yellow = (253, 253, 161, 255)
    for name, drawing, begin, end, s0, s1 in (
            ("wave", jagged_ring(52, yellow, 24.6, 15, 16, 2), 2, 4, 0.8, 1.0),
            ("wave_thin", jagged_ring(52, (255, 255, 134, 255), 25.4, 20.6, 16, 2, 0.85), 4, 5.6, 1.0, 1.04),
            ("wave_rest", jagged_ring(52, (255, 255, 120, 255), 25.6, 22.4, 16, 2, 0.5), 5.6, 8.4, 1.04, 1.1)):
        bone = one_bone(model, root, bones, name, scale=between((t(begin), [s0, 1, s0], None),
                                                                (t(end) - 0.002, [s1, 1, s1], O)))
        lying(model, bone, drawing, 0.6, name)
    brown = (82, 46, 0, 255)
    crater = cracks(44, brown, 11, 4, near=0.62, width=1.6)
    crater.stroke([(x, up, w * (1.7 + 0.8 * math.sin(k))) for k, (x, up, w) in enumerate(arc(15.4, 0, 360, (1, 1)))],
                  brown)
    crater.stroke([(-4, -3, 0.8), (3, -2, 1.2), (5, 3, 0.8)], brown).stroke([(-5, 2, 0.8), (-1, 4, 1), (2, 8, 0.8)],
                                                                            brown)
    for name, drawing, begin, end in (("crater", crater, 4, 13.5), ("crater_pale", crater.faded(0.55), 13.5, 16.5),
                                      ("crater_last", crater.faded(0.25), 16.5, 19)):
        bone = one_bone(model, root, bones, name, scale=between((t(begin), [0.97, 1, 0.97], None),
                                                                (t(end) - 0.002, [1, 1, 1], None)))
        lying(model, bone, drawing, 0.4, name)
    column_of_smoke(model, root, bones, "earth", 0, FURY, solid=True, opens=7, first=1)
    return model, played(0.8, bones)


# --- Racine Barbelee --------------------------------------------------------------------------------------------------

BARK = {"light": (160, 204, 34, 255), "mid": (134, 186, 14, 255), "dark": (100, 144, 14, 255),
        "thorn": (122, 77, 32, 255)}
DUST = {"jet": (201, 145, 82, 255), "chunk": (101, 55, 13, 255), "smoke": (184, 130, 72, 255),
        "shade": (156, 106, 54, 255),
        "late": ((147, 96, 46, 255), (133, 84, 36, 255))}
VINES = ((126, 186, 75, 255), (123, 150, 41, 255), (74, 109, 8, 255))
# the root, from the ground up: the width and the length of its parts
ROOT_PARTS = ((5, 5), (5, 5), (4, 5), (4, 4), (3, 4), (2, 4), (1, 3))
# how each part bends on the one under it, degrees, ahead (-z) when positive; (frame, how deep it still is, the bends)
ROOT_POSES = ((0, -31, (0, 4, 8, 8, 8, 6, 4)), (2, -15, (-6, -4, 4, 10, 8, -10, -14)),
              (4, -5, (-4, 2, 8, 12, 14, 12, 8)),
              (6, 0, (6, 10, 12, 8, 0, -14, -18)), (8.4, 0, (8, 12, 10, 4, -6, -16, -16)),
              (11, 0, (-4, -10, -18, -28, -32, -30, -22)),
              (12.2, 0, (64, 22, 6, 2, 0, -4, -4)), (14.5, 0, (62, 24, 6, 0, 2, -4, -8)),
              (18, 0, (10, 16, 22, 28, 30, 24, 16)),
              (20, 0, (2, 8, 18, 26, 28, 26, 20)), (22.4, 0, (8, 10, 10, 2, -8, -18, -20)),
              (24.4, -1, (8, 10, 6, 0, -8, -14, -10)),
              (26, -15, (0, -4, 4, 8, 8, -6, -10)), (28, -31, (0, 4, 8, 8, 8, 6, 4)))


def barbed_root():
    """The FX 21002. Beside the one hit (+z) the ground lights up green, small leaves around it; a thorned root rises
    out of it with smaller ones at its foot, rears back, whips the ground under him in a yellow fan, and a column of
    brown smoke bursts there on cracks of light going black. The root straightens, then sinks, the light after it."""
    model, root, bones = start_of("barbed_root")

    def t(f):
        return round(f * FRAME, 4)

    foot = (0, 0, 17)
    light = Drawing(26, 26, centered=True)
    for r, color in ((12.6, (32, 210, 61, 60)), (9.8, (40, 224, 50, 120)), (7, (90, 250, 40, 190)),
                     (4.2, (200, 255, 70, 235)),
                     (1.9, (255, 255, 200, 255))):
        light.oval(0, 0, r, r, color)
    bone = one_bone(model, root, bones, "light", at=foot,
                    scale=scale((0, [0.2, 1, 0.2], None), (t(3), [0.9, 1, 0.9], O), (t(9), [1.1, 1, 1.1], S),
                                (t(25), [1.05, 1, 1.05], None),
                                (t(29), [0.75, 1, 0.75], S), (1.3, [0, 1, 0], I)))
    lying(model, bone, light, 0.5, "light", at=(0, 17))
    leaves = Drawing(32, 32, centered=True)
    for k in range(8):
        a = 2 * math.pi * k / 8 + 0.2
        x, up = 13 * math.cos(a), 13 * math.sin(a)
        leaves.shape([(x - 2, up - 0.4), (x, up + 1.4), (x + 2, up + 0.4), (x, up - 1.4)], (16, 178, 52, 255))
    bone = one_bone(model, root, bones, "leaves", at=foot, rotation=[(0, NOTHING, None), (1.3, [0, 60, 0], None)],
                    scale=scale((0, [0.5, 1, 0.5], None), (t(4), [1, 1, 1], O), (t(9), [0.86, 1, 0.86], S),
                                (t(25), [0.86, 1, 0.86], None),
                                (t(28), [1.05, 1, 1.05], S), (t(31), [1.05, 1, 1.05], None), (1.3, [0, 1, 0], None)))
    lying(model, bone, leaves, 0.6, "leaves", at=(0, 17))
    # the root: each part on the one under it

    def bark(ctx):
        if ctx.normal[1] > 0.7:
            return BARK["light"]
        side = ctx.normal[2] - 0.6 * ctx.normal[0]
        return BARK["light"] if side > 0.8 else BARK["dark"] if side < -0.8 else BARK["mid"]

    parent, y = root, 0
    for k, (wide, long) in enumerate(ROOT_PARTS):
        part = model.bone(f"root_{k}", (0, y, 17), parent=parent)
        # each part a little longer, so that nothing opens between them when it bends
        model.cube(part, (-wide / 2, y - (1 if k else 0), 17 - wide / 2), (wide / 2, y + long, 17 + wide / 2), bark,
                   name=part.name,
                   inflate=-0.02 * (k % 2))
        if 1 <= k <= 5:
            side = 1 if k % 2 else -1
            x, z = (side * (wide / 2 + 0.5), 17) if k % 3 else (0, 17 + side * (wide / 2 + 0.5))
            model.cube(part, (x - 0.5, y + 1, z - 0.5), (x + 0.5, y + 3, z + 0.5), fam.solid(BARK["thorn"]),
                       name=f"thorn_{k}")
        bones[part.name] = {"rotation": [(t(f), [bends[k], (-150 + 20 * f if f < 7 else 0) if k == 0 else 0, 0],
                                          None if f == 0 else I if 11 < f < 12.5 else S)
                                         for f, _, bends in ROOT_POSES]}
        if k == 0:
            bones[part.name]["position"] = moved(*[(t(f), (0, deep, 0), None if f == 0 else S)
                                                   for f, deep, _ in ROOT_POSES])
            bones[part.name]["scale"] = between((0, 1, None), (t(28), 1, None))
        parent, y = part, y + long
    # the small ones at its foot
    loop = Drawing(14, 10).stroke(arc(4.4, 200, -10, (2.4, 3, 2), middle=(0, 1), flat=1.2), VINES[0])
    curl_up = Drawing(12, 14).stroke([(-3, 0, 2.4), (2, 2.6, 2.4), (3.6, 7, 2), (1, 10.6, 1.8), (-2, 9, 1.5),
                                      (-1, 6.6, 1.2), (1, 7.4, 0.9)], VINES[1])
    creep = Drawing(18, 9).stroke([(-8, 0.4, 1.6), (-4.6, 2, 2.6), (0, 5.6, 2.8), (4.4, 6.6, 2.4), (7, 3, 2),
                                   (7.4, 0, 1.6)], VINES[2])
    for k, (drawing, x, z, turn, begin) in enumerate(((loop, -4.5, 13.5, 35, 1.5), (curl_up, 5, 20, 70, 4),
                                                      (creep, 3, 12, 10, 4), (loop, 4, 23, 110, 5),
                                                      (creep, -5, 20, 100, 6))):
        bone = one_bone(model, root, bones, f"vine_{k}", at=(x, 0, z),
                        scale=scale((t(begin), [0.5, 0.1, 0.5], None), (t(begin + 3.5), [1, 1.06, 1], O),
                                    (t(24.5), [1, 0.96, 1], None),
                                    (t(27.5 + 0.3 * k), [0.6, 0, 0.6], I)))
        card(model, bone, drawing, (x, 0, z), f"vine_{k}", turns=(turn,))
    # young shoots in the light
    shoots = Drawing(20, 7)
    for x, tip, high, color in ((-7, -9.4, 4.6, (36, 214, 40)), (-4.4, -5, 6.6, (96, 240, 40)),
                                (-1.4, -2.6, 5, (60, 228, 40)),
                                (1.6, 1, 6, (150, 250, 60)), (4.4, 5.6, 5, (70, 232, 40)), (7, 9.4, 4, (36, 214, 40))):
        shoots.shape([(x - 1.6, 0), (tip, high), (x + 1.6, 0)], color)
    bone = one_bone(model, root, bones, "shoots", at=foot, scale=scale((t(2.5), [0.4, 0.1, 0.4], None),
                                                                       (t(6), [1, 1.05, 1], O),
                                                                       (t(25), [1, 1, 1], None),
                                                                      (t(28.5), [0.6, 0, 0.6], I)))
    card(model, bone, shoots, foot, "shoots", turns=(20, 80, 140))
    # the fan of the whip, seen from the side: its right is -z
    lash = (225, 245, 44, 255)
    fan = Drawing(36, 20).shape([(-17, 1), (-12, 5), (-11, 9), (-8, 5.4), (-4, 12), (-2.4, 7), (1.6, 17.6), (3, 10),
                                 (5, 19.6), (8, 13), (9.4, 17.6), (13, 11.6),
                                 (17, 3), (17, 0.4), (4, 1.4)], lash)
    torn = Drawing(36, 24)
    for x, up, tip, high, wide in ((16, 1, 11, 13, 3.2), (13.6, 1, 8, 17, 3.2), (11, 1.4, 3, 23, 2.8),
                                   (8, 1.4, 2, 15, 2.6), (4, 1.4, -2, 12, 2.2), (-1, 1.4, -6, 9, 1.8),
                                   (-7, 1, -12, 6, 1.6)):
        torn.stroke([(x, up, wide), ((x + tip) / 2 + 1, (up + high) / 2, wide * 0.7), (tip, high - 0.6, 0.8)], lash)
    for name, drawing, begin, end, s0, s1 in (("fan", fan, 11.8, 12.9, 0.85, 1), ("fan_torn", torn, 12.9, 15, 0.96,
                                                                                  1.04)):
        bone = one_bone(model, root, bones, name, scale=between((t(begin), [1, s0, 1], None),
                                                                (t(end) - 0.002, [1, s1, 1], O)))
        card(model, bone, drawing, (0, 0, 2), name, turns=(80, 100))
    # the ground opens under the one hit
    gold, dim, black = (218, 200, 75, 255), (104, 89, 37, 255), (6, 5, 3, 255)
    for name, color, share, begin, end in (("crack", gold, 1, 13.4, 17.4), ("crack_dim", dim, 1, 17.4, 20),
                                           ("crack_dark", black, 1, 20, 25),
                                           ("crack_pale", black, 0.5, 25, 27), ("crack_last", black, 0.22, 27, 29)):
        s0 = 0.5 if name == "crack" else 1
        bone = one_bone(model, root, bones, name, scale=between((t(begin), [s0, 1, s0], None),
                                                                (t(begin + 1.6), [1, 1, 1], O),
                                                                (t(end) - 0.002, [1, 1, 1], None)))
        lying(model, bone, cracks(46, color, 9, 7, width=3.4).faded(share), 0.35, name)
    column_of_smoke(model, root, bones, "dust", t(13.2), DUST, solid=True, opens=6.2, chunks=10)
    return model, played(1.3, bones)


# --- Empoisonnement ---------------------------------------------------------------------------------------------------

VENOM = {"dark": (1, 146, 41), "deep": (5, 165, 35), "bright": (110, 246, 22), "light": (178, 255, 60, 255)}
HEAD = 29


def venom(low, high):
    """Dark green above, bright green below."""
    def change(color, x, up):
        if color[3] < 255 or color == VENOM["light"]:
            return color
        share = min(1, max(0, (up - low) / (high - low)))
        steps = round(share * 5) / 5
        return tuple(round(a + (b - a) * steps) for a, b in zip(VENOM["bright"], VENOM["deep"])) + (255,)

    return change


def poison_drip():
    """The FX 21004: a green drop falls on the head of the target (its body is 1.8 high), pours on it in a ribbon and
    opens in a round crown, dark at its edge, bright at its foot; the ribbon turns around him and breaks, the crown
    tears, and all of it drips down to the ground, where small spots are left."""
    model, root, bones = start_of("poison_drip")

    def t(f):
        return round(f * FRAME, 4)

    green, streak = VENOM["deep"] + (255,), VENOM["light"]
    drop = Drawing(8, 16).stroke([(0.6, 15, 0.8), (0.2, 11, 2), (0, 6, 4.4), (0, 3, 5)],
                                 green).oval(-2.4, 6.6, 0.9, 1.8, green)
    drop = drop.stroke([(-1, 2, 0.8), (-1.3, 4.6, 1)], streak).colored(venom(0, 14))
    stream = Drawing(8, 28).stroke([(0.8, 27, 0.8), (0.2, 21, 1.8), (0.6, 13, 3), (0, 6, 4.2), (-0.4, 2.4, 4.4)],
                                   green).oval(2.6, 14, 0.7, 1.4, green)
    stream = stream.stroke([(-1.2, 2, 0.8), (-1.3, 5, 1)], streak).stroke([(1.4, 11, 0.8), (1.6, 14, 0.8)],
                                                                          streak).colored(venom(0, 24))
    poured = Drawing(14, 28).stroke([(-0.6, 27, 0.8), (-1, 21, 2.2), (1.4, 14, 2.6), (-0.8, 8, 2.6), (1.4, 3, 3.6),
                                     (1.4, 0, 3)], green).colored(venom(0, 26))
    for name, drawing, begin, end, y0, y1 in (("drop", drop, 0, 1.6, 45, 38), ("stream", stream, 1.6, 4, 36, 28),
                                              ("poured", poured, 4, 6, 29, 28)):
        bone = one_bone(model, root, bones, name, scale=between((t(begin), 1, None),
                                                                (t(end) - 0.002, [1, 0.9, 1] if name == "poured"
                                                                 else [1, 1.04, 1], None)),
                        position=moved((t(begin), (0, y0, 0), None), (t(end), (0, y1, 0), None)))
        card(model, bone, drawing, (0, 0, 0), name, turns=(20, 110))
    # the ribbon, in the air over him, then around him: two turns of it rolled
    wave = Drawing(26, 26).stroke([(2, 25, 0.8), (-2.6, 20, 2.6), (3, 14.6, 1.6), (5.6, 10.6, 2.6), (2, 7.4, 1.6),
                                   (-4, 7, 1.6), (-7, 3.4, 2.4), (-5, 0, 2)], green)
    bits = Drawing(30, 26).stroke([(-1, 25, 0.8), (-4.6, 21, 2.2), (-2, 18, 0.8)],
                                  green).stroke([(5, 15.6, 0.8), (7.8, 11.6, 2.4), (3, 8.6, 0.8)], green)
    bits.stroke([(-4, 9, 0.8), (-8, 8, 1.6), (-10, 3, 2.2), (-9, 0, 1)], green).oval(1, 16.8, 1.2, 0.8,
                                                                                     green).oval(0, 11, 1, 1.2, green)
    for name, drawing, begin, end, y0, y1, s1 in (("wave", wave, 6, 8.4, 28, 27, 1.1), ("wave_broken", bits, 8.4, 12,
                                                                                        27, 21, 1.12)):
        bone = one_bone(model, root, bones, name, scale=between((t(begin), 1, None), (t(end) - 0.002, [s1, 0.95, s1],
                                                                                      None)),
                        position=moved((t(begin), (0, y0, 0), None), (t(end), (0, y1, 0), None)),
                        rotation=[(0, NOTHING, None), (t(12), [0, 50, 0], None)])
        card(model, bone, drawing.colored(venom(0, 26)), (0, 0, 0), name, turns=(20, 110))
    # the crown: its outside, its darker inside, the bottom of the cup
    wide, panels = 64, 8
    outside, inside, ragged = (Drawing(wide, 14, wrap=True) for _ in range(3))
    for k in range(panels):
        x = 8 * k - 28
        tall = (13, 10, 12, 9)[k % 4]
        for drawing, color in ((outside, green), (inside, VENOM["dark"] + (255,))):
            drawing.shape([(x - 4.6, -1), (x - 4.6, tall - 4), (x - 2.6, tall - 1), (x, tall), (x + 2.6, tall - 1),
                           (x + 4.6, tall - 4), (x + 4.6, -1)], color)
        outside.stroke([(x - 2.4, tall - 2.6, 0.8), (x, tall - 1.6, 1.1), (x + 2, tall - 2.4, 0.8)], streak)
        if k % 4 != 3:
            ragged.stroke([(x - 2, -1, 4), (x, 4, 3.4), (x + (2 if k % 2 else -2), tall - 3, 1.4)],
                          green).oval(x + 3, tall - 2, 0.9, 1.2, green)
        ragged.stroke([(x - 4, 0, 3), (x + 4, 0, 3)], green)
    for name, drawing, begin, end, keys in (
            ("crown", outside.colored(venom(0, 10)), 4, 10.4, ((4, [0.4, 0.3, 0.4]), (6, [0.82, 0.95, 0.82]),
                                                               (8, [1, 0.86, 1]), (10.4, [1.06, 0.72, 1.06]))),
            ("inside", inside, 4, 10.4, ((4, [0.38, 0.28, 0.38]), (6, [0.78, 0.93, 0.78]), (8, [0.95, 0.84, 0.95]),
                                         (10.4, [1.01, 0.7, 1.01]))),
            ("ragged", ragged.colored(venom(0, 10)), 10.4, 14, ((10.4, [1, 0.8, 1]), (12, [1.1, 0.7, 1.1]),
                                                                (14, [1.2, 0.3, 1.2])))):
        bone = one_bone(model, root, bones, name, at=(0, HEAD - 2, 0), position=moved((0, (0, 0, 0), None),
                                                                                      (t(10), (0, 0, 0), None),
                                                                                      (t(14), (0, -5, 0), I)),
                        scale=between(*[(t(f), s, None) for f, s in keys[:-1]], (t(end) - 0.002, keys[-1][1], None)))
        rolled(model, bone, drawing, panels, name, y=HEAD - 2, lean=34)
        # the same between its panels, which open as they lean
        between_them = model.bone(f"{name}_between", (0, HEAD - 2, 0), parent=bone, rotation=(0, 180 / panels, 0))
        rolled(model, between_them, drawing, panels, f"{name}_between", y=HEAD - 2, lean=34)
    cup = Drawing(20, 20, centered=True).oval(0, 0, 9.6, 9.6, (28, 190, 34, 255)).oval(1, -1, 5.4, 5,
                                                                                       (90, 226, 34, 255))
    bone = one_bone(model, root, bones, "cup", at=(0, HEAD, 0), scale=between((t(4), [0.4, 1, 0.4], None),
                                                                              (t(6), [0.85, 1, 0.85], O),
                                                                              (t(10.4), [1, 1, 1], None),
                                                                             (t(12.5), [0.4, 1, 0.4], I)))
    lying(model, bone, cup, HEAD + 0.6, "cup", tiles=1)
    # what is left of the ribbon runs down around him, aslant
    trail, drops = Drawing(64, 22, wrap=True), Drawing(64, 22, wrap=True)
    for x, long, wide_there in ((-27, 5, 1.8), (-15, 4, 1.4), (-1, 8, 3.4), (14, 4, 2), (25, 4, 1.6)):
        up = 11 - 0.28 * x
        trail.stroke([(x - long, up + 0.28 * long, 0.8), (x, up, wide_there), (x + long, up - 0.28 * long, 0.8)],
                     (84, 226, 30, 255))
        drops.stroke([(x - long * 0.5, up + 0.15 * long, 0.8), (x, up, wide_there * 0.7),
                      (x + long * 0.5, up - 0.15 * long, 0.8)], (104, 240, 24, 255))
    for name, drawing, begin, end, y0, y1 in (("trail", trail, 12, 16, 16, 8), ("trail_drops", drops, 16, 21, 8, -4)):
        bone = one_bone(model, root, bones, name, scale=between((t(begin), 1, None),
                                                                (t(end) - 0.002, [1.08, 0.94, 1.08], None)),
                        position=moved((t(begin), (0, y0, 0), None), (t(end), (0, y1, 0), None)))
        rolled(model, bone, drawing, 8, name, lean=4)
    # what drips down, along him and around him
    for k in range(18):
        dx, _, dz = toward(360 * k / 18 + 12 * noise(k, 1, 0, 99), 0)
        near = 8 + 2.5 * (k % 2)
        at = (round(near * dx, 1), HEAD + 3 - 3 * (k % 3), round(near * dz, 1))
        out = 4 + 16 * noise(k, 2, 0, 99)
        start = 9 + 0.5 * (k % 5) + (2 if k % 3 == 0 else 0)
        thrown_bit(model, root, bones, f"drip_{k}", at, (out * dx, 22 + 22 * noise(k, 3, 0, 99), out * dz), t(start),
                   t(min(start + 14.5, 29)),
                   ((1, 3, 1), (2, 3, 2), (1, 2, 1))[k % 3], (VENOM["deep"] if k % 4 == 0 else (92, 228, 30)) + (255,),
                   gravity=250, floor=1, tumble=(0, 0, 0))
    spots = Drawing(36, 36, centered=True)
    for k in range(9):
        a = 2 * math.pi * (k + 0.5 * noise(k, 4, 0, 99)) / 9
        r = 9 + 6.5 * noise(k, 5, 0, 99)
        spots.oval(r * math.cos(a), r * math.sin(a), 1.4 + 1.6 * noise(k, 6, 0, 99), 1 + 0.9 * noise(k, 7, 0, 99),
                   (104, 240, 24, 255))
    for name, share, begin, end in (("spots", 1, 19, 25), ("spots_pale", 0.5, 25, 27.5),
                                    ("spots_last", 0.25, 27.5, 30)):
        s0 = 0.75 if share == 1 else 1
        bone = one_bone(model, root, bones, name, scale=between((t(begin), [s0, 1, s0], None),
                                                                (t(begin + 2), [1, 1, 1], O),
                                                                (t(end) - 0.002, [1, 1, 1], None)))
        lying(model, bone, spots.faded(share), 0.5, name)
    return model, played(1.2, bones)


# --- the attack of the small sunflower --------------------------------------------------------------------------------

def sunflower_ring():
    """The small sunflower gathers the light: a thin gold ring closes on it (its body is 1.3 high), thicker and thicker,
    then yellow flames burst at its foot, wrap it, break and go up, a last thin ring leaving it."""
    model, root, bones = start_of("sunflower_ring")

    def t(f):
        return round((f - 2) * FRAME, 4)

    gold, flame = (200, 190, 24, 150), (209, 209, 68, 255)
    middle = (0, 11, 0)
    for k, (begin, r0, r1, wide) in enumerate(((2, 26, 21.4, 0.9), (3, 20.8, 16.4, 1.3), (4, 15.8, 11.4, 1.8),
                                               (5, 10.8, 7, 2.6))):
        size = 2 * math.ceil(r0 + 1)
        ring = Drawing(size, size, centered=True).oval(0, 0, r0, r0, gold).oval(0, 0, r0 - wide, r0 - wide, None)
        bone = one_bone(model, root, bones, f"ring_{k}", at=middle, scale=between((t(begin), 1, None),
                                                                                  (t(begin + 1) - 0.002, r1 / r0,
                                                                                   None)))
        card(model, bone, ring, middle, f"ring_{k}", turns=(45, 135))
        lying(model, bone, ring, 11, f"hoop_{k}", tiles=2 if size % 4 == 0 else 1)
    last = Drawing(28, 28, centered=True).oval(0, 0, 13.4, 13.4, gold).oval(0, 0, 12.3, 12.3, None)
    bone = one_bone(model, root, bones, "ring_last", at=middle, scale=between((t(7), 0.6, None), (t(8.7), 1.05, O)))
    card(model, bone, last, middle, "ring_last", turns=(45, 135))
    # the flames, unrolled around it
    wide = 64
    feet, wrap, torn, crumbs = (Drawing(wide, high, wrap=True) for high in (10, 20, 20, 20))
    for k in range(8):
        x = 8 * k - 28
        tall = (9, 6, 8, 5)[k % 4]
        lean = 3 if k % 2 else 5
        feet.shape([(x - 2, 0), (x + lean - 1, tall), (x + lean, tall - 2.4), (x + lean + 2, tall - 1.4),
                    (x + 2.4, 0)], flame)
    for k in range(4):
        x = 16 * k - 24
        # a sheaf of blades going up on one side
        wrap.shape([(x - 8, 0), (x - 3, 3), (x + 1, 10), (x + 2, 19.6), (x + 5, 12), (x + 8, 18.4), (x + 8.6, 8),
                    (x + 4, 1.4), (x, 0)], flame)
        wrap.shape([(x - 7, 4), (x - 5, 9.4), (x - 2, 12), (x - 4, 6.6)], flame)
        wrap.oval(x + 4.6, 6.6, 1.4, 2.2, None)
        torn.stroke([(x - 4, 13, 0.9), (x - 1, 17, 3.4), (x + 4, 17.6, 4), (x + 7, 12, 4.4), (x + 7.4, 6, 2.8),
                     (x + 5, 2, 0.8)], flame)
        torn.shape([(x - 7, 3), (x - 5.4, 8.4), (x - 2.6, 6), (x - 3.4, 2)], flame).oval(x + 4, 15.6, 1.2, 1.2, None)
        torn.shape([(x - 8, 12), (x - 6.4, 15), (x - 5, 11.6)], flame)
        crumbs.stroke([(x - 6, 13, 0.8), (x - 3, 16.6, 1.6), (x + 1, 17.4, 0.8)],
                      flame).stroke([(x + 4, 13, 0.8), (x + 6, 10, 1.7), (x + 6, 6.4, 0.8)], flame)
        crumbs.shape([(x - 7, 5), (x - 5.4, 7), (x - 5, 4.4)], flame)
    for name, drawing, begin, end, s0, s1, y0, y1, lean, spin in (
            ("feet", feet, 5.8, 7.2, [0.5, 0.7, 0.5], [0.9, 1.1, 0.9], 0, 1, 30, 0),
            ("wrap", wrap, 6.8, 8.6, [0.86, 0.6, 0.86], [1.02, 1, 1.02], 0, 2, 6, 30),
            ("torn", torn, 8.6, 11, [1, 1, 1], [1.14, 1.02, 1.14], 2, 7, 4, 70), ("crumbs", crumbs, 11, 14,
                                                                                  [1.14, 1, 1.14], [1.26, 0.8, 1.26],
                                                                                  7, 11, 0, 100)):
        bone = one_bone(model, root, bones, name, scale=between((t(begin), s0, None), (t(end) - 0.002, s1, O)),
                        position=moved((t(begin), (0, y0, 0), None), (t(end), (0, y1, 0), None)),
                        rotation=turned((t(begin), (0, spin - 30, 0), None), (t(end), (0, spin, 0), None)))
        rolled(model, bone, drawing, 8, name, lean=lean)
    return model, played(0.6, bones)


# --- Morsure ----------------------------------------------------------------------------------------------------------

BITE = {"black": (6, 5, 8, 255), "lid": (90, 80, 46, 255), "eye": (236, 228, 172, 255), "tooth": (236, 226, 180, 255),
        "tooth_low": (190, 182, 122, 255),
        "mouth": (123, 0, 0, 255), "tongue": (192, 54, 16, 255), "white": (255, 255, 255, 255),
        "spark": (248, 255, 66, 110)}


def gobball_bite():
    """The FX 3710: the shadow of the head of a gobball comes out of the dark over the one hit, facing -z, two heavy
    pale eyes, opens its jaw full of teeth and shuts it, pale yellow sparks flying ahead; it fades and what is left of
    it is torn in black shreds."""
    model, root, bones = start_of("gobball_bite")

    def t(f):
        return round(f * FRAME, 4)

    black = fam.solid(BITE["black"])
    boxes = {"skull": ((-7, 0, -6), (7, 8, 7)), "wool": ((-6, 7, -4), (6, 12, 6)),
             "wool_low": ((-10, 2, 0), (10, 10, 9)), "brow": ((-8, 4, -5), (8, 9, 2))}
    ghosts = model.bone("ghost", (0, 0, 2), parent=root)
    # seen through: while it comes and while it goes
    bones["ghost"] = {"scale": scale((t(0.3), 0.6, None), (t(1.7), 0.72, O), (t(1.7) + 0.002, 0, None),
                                     (t(8.7) - 0.002, 0, None), (t(8.7), 0.95, None), (t(10.6), 0.98, None),
                                     (t(10.6) + 0.002, 0, None)),
                      "position": moved((0, (0, 0, 0), None), (t(8), (0, -2, -2), None), (t(11), (0, -2, -2), None))}
    glowing([model.cube(ghosts, low, high, fam.solid((10, 9, 13, 105)), name=f"ghost_{name}")
             for name, (low, high) in boxes.items() if name != "brow"])
    head = model.bone("head", (0, 0, 2), parent=root)
    bones["head"] = {"scale": between((t(1.7), 0.72, None), (t(3), 0.76, None), (t(4), 1.08, O), (t(6), 1.04, S),
                                      (t(7), 0.96, I), (t(8.7), 0.95, None)),
                     "position": moved((0, (0, 0, 0), None), (t(3), (0, 0, 0), None), (t(5.6), (0, 3, 3), S),
                                       (t(7), (0, -2, -2), I), (t(9), (0, -2, -2), None)),
                     "rotation": [(0, NOTHING, None), (t(3), NOTHING, None), (t(5.6), [-12, 0, 0], S),
                                  (t(7), [8, 0, 0], I)]}
    for name, (low, high) in boxes.items():
        model.cube(head, low, high, black, name=name)
    for side in (-1, 1):
        # an ear: pointed, up
        model.cube(head, (side * 7.5 - 1.5, 9, -2), (side * 7.5 + 1.5, 13, 2), black, name=f"ear_{side}",
                   rotation=(0, 0, -12 * side), origin=(side * 7.5, 9, 0))
        model.cube(head, (side * 8 - 0.5, 13, -1), (side * 8 + 0.5, 16, 1), black, name=f"ear_tip_{side}",
                   rotation=(0, 0, -12 * side), origin=(side * 7.5, 9, 0))

        def eye(ctx, side=side):
            x, y = (ctx.local[0] - ctx.cube.frm[0]) * side, ctx.local[1] - ctx.cube.frm[1]
            # from the inside of the face outwards
            x = x + 5 if side < 0 else x
            if y > 3:
                return CLEAR if y > 6 and (x < 1 or x > 4) else BITE["lid"]
            return BITE["black"] if 1 <= x < 3 and y >= 1 else CLEAR if y < 1 and (x < 1 or x > 4) else BITE["eye"]

        x = side * 3.6
        glowing([model.cube(head, (x - 2.5, 1, -6.1), (x + 2.5, 8, -6.1), eye, name=f"eye_{side}")])
    teeth = one_bone(model, head, bones, "teeth", at=(0, 0, 0), scale=between((t(3.2), [1, 0.3, 1], None),
                                                                              (t(4), [1, 1, 1], O),
                                                                              (t(8.7), [1, 1, 1], None)))
    jaw = model.bone("jaw", (0, -1, 6), parent=head)
    shut, wide_open = [0, 0, 0], [42, 0, 0]
    bones["jaw"] = {"rotation": [(0, shut, None), (t(3), shut, None), (t(4), [32, 0, 0], O), (t(5.8), wide_open, S),
                                 (t(7), [8, 0, 0], I), (t(7.8), shut, None), (t(9), shut, None)]}

    def mouth(ctx):
        if ctx.normal[1] > 0.7:
            x, z = ctx.local[0], ctx.local[2]
            return BITE["tongue"] if abs(x) < 3 and z > -3 else BITE["mouth"]
        return BITE["mouth"] if ctx.local[1] > -2 and ctx.normal[2] < -0.5 else BITE["black"]

    model.cube(jaw, (-6, -5, -6), (6, -1, 6), mouth, name="jaw")
    model.cube(jaw, (-3, -8, -4), (3, -5, 2), black, name="chin")
    low_teeth = one_bone(model, jaw, bones, "low_teeth", at=(0, -1, 0), scale=between((t(3.2), [1, 0.3, 1], None),
                                                                                      (t(4), [1, 1, 1], O),
                                                                                      (t(7), [1, 0.4, 1], I),
                                                                                      (t(8.7), [1, 0.4, 1], None)))

    def enamel(ctx):
        return BITE["tooth_low"] if abs(ctx.normal[0]) > 0.7 else BITE["tooth"]

    places = [(x, -4.6) for x in (-4.6, -1.6, 1.6, 4.6)] + [(s * 4.8, z) for s in (-1, 1) for z in (-1.4, 1.8)]
    for k, (x, z) in enumerate(places):
        glowing([model.cube(low_teeth, (x - 1, -1, z - 1), (x + 1, 2, z + 1), enamel, name=f"low_tooth_{k}"),
                 model.cube(teeth, (x - 1, -2, z - 1), (x + 1, 0, z + 1), enamel, name=f"tooth_{k}")])
    # the sparks of the bite: ahead and down
    burst = Drawing(14, 22).shape([(-1.4, 0), (-3, 6), (-1.8, 7), (-5, 14), (-2.2, 12), (-2, 21), (0.6, 13), (3.4, 17),
                                   (2.4, 9), (5, 11), (1.6, 2)], BITE["white"]).rim(BITE["spark"])
    bolt = Drawing(8, 14).shape([(-0.4, 1), (-2, 7), (-0.4, 6.4), (0.2, 13), (2.2, 6), (0.7, 6.6)],
                                BITE["white"]).rim(BITE["spark"])
    thread = Drawing(3, 8).stroke([(0, 1.6, 0.8), (0, 6.4, 0.8)], (248, 255, 66, 215)).rim(BITE["spark"][:3] + (46,))
    mouth_at = (0, -3, -5)
    for k, (azimuth, elevation, size) in enumerate(((0, -16, 1.2), (-26, -2, 0.95), (24, -36, 0.9))):
        way = model.bone(f"burst_way_{k}", mouth_at, parent=root, rotation=(elevation - 90, azimuth, 0))
        begin = 6.8 if k == 0 else 7.7
        bone = one_bone(model, way, bones, f"burst_{k}", at=mouth_at,
                        scale=between((t(begin), [size, size * 0.7, size], None), (t(8.9), [size, size * 1.1, size],
                                                                                   O)))
        card(model, bone, burst, mouth_at, f"burst_{k}", turns=(0, 90))
    for k, (azimuth, elevation) in enumerate(((8, -50), (-12, -30), (14, -14), (-26, -8), (-4, 4), (28, -34))):
        way = model.bone(f"spark_way_{k}", mouth_at, parent=root, rotation=(elevation - 90, azimuth, 0))
        far = 12 + 3 * (k % 3)
        for name, drawing, begin, end, out0, out1 in (("bolt", bolt, 8.9, 10.8, 0, 3),
                                                      ("thread", thread, 10.8, 13.5 + 0.4 * (k % 3), 4, 6)):
            bone = one_bone(model, way, bones, f"{name}_{k}", at=mouth_at,
                            scale=between((t(begin), 0.9, None), (t(end) - 0.002, [0.6, 0.7, 0.6] if name == "thread"
                                                                  else [0.8, 1, 0.8], None)),
                            position=moved((t(begin), (0, far + out0, 0), None), (t(end), (0, far + out1, 0), O)))
            card(model, bone, drawing, mouth_at, bone.name, turns=(0, 90) if name == "bolt" else (0,))
    # the shreds, seen from the side: the right of the drawing is -z
    ink = BITE["black"]
    dart = Drawing(14, 8, centered=True).shape([(-6, 1.6), (-1, 2), (6.4, 3.4), (2, 1), (6, -3.6), (-1, -0.8)], ink)
    claw = Drawing(28, 28, centered=True).stroke([(-5, 13, 0.8), (-9, 9, 1.6), (-9, 4, 3.4), (-5, 1, 4.4), (2, -5, 3),
                                                  (7, -11, 1.8), (8, -13, 0.8)], ink)
    claw.stroke([(-8, 5, 2), (-1, 4.6, 2), (6, 1, 1.6), (10, -1, 0.9)], ink).stroke([(-4, 2, 2), (4, -3, 1.6),
                                                                                     (10, -8, 0.8)], ink)
    claw.stroke([(-8, 6, 1), (-3, 10, 1.3), (2, 13, 0.8)], ink)
    strip = Drawing(26, 24, centered=True).stroke([(-8, 5, 0.9), (-4, 2, 4), (3, -4, 5), (7, -9, 3), (7.6, -11, 0.8)],
                                                  ink).stroke([(0, 1, 1), (6, -1, 2), (9, -4, 0.8)], ink)
    strip.stroke([(1, 11, 0.8), (3, 10, 2), (2.4, 6.6, 0.8)], ink)
    scrap = Drawing(18, 20, centered=True).stroke([(-5, 1, 0.8), (-1, -1.6, 2.6), (2, -5, 4), (4, -8.6, 1)],
                                                  ink).stroke([(3, -3, 1), (5, 0, 1.4), (4.6, 3, 0.8)], ink)
    scrap.stroke([(-2, 9, 0.8), (0, 8.4, 1.8), (0.4, 6, 0.8)], ink)
    for name, drawing, begin, end, turn, s0, s1, at in (
            ("dart", dart, 0, 2.4, 70, 1, 0.6, (0, -4, -7)), ("claw", claw, 8.9, 11.9, 78, 0.82, 1, (0, 4, 1)),
            ("strip", strip, 11.9, 15, 78, 1, 0.9, (0, 3, 0)), ("scrap", scrap, 15, 21, 78, 1, 0.25, (0, 1, -1)),
            # smaller ones, seen from the other side
            ("claw_side", strip, 8.9, 11.9, 10, 0.8, 0.95, (3, 5, 3)), ("strip_side", scrap, 11.9, 15.5, 10, 1, 0.8,
                                                                        (3, 4, 2))):
        bone = one_bone(model, root, bones, name, at=at, scale=between((t(begin), s0, None),
                                                                       (t(end) - 0.002, s1, None)),
                        position=moved((t(begin), (0, 0, 0), None), (t(end), (0, -2 if name != "dart" else 0, 0),
                                                                     None)))
        card(model, bone, drawing, at, name, turns=(turn,))
    return model, played(0.9, bones)


# --- previews ---------------------------------------------------------------------------------------------------------

SPRITES = Path("E:/Desktop/dofus-tools/monstres/incarnam")
SHEETS = Path(__file__).resolve().parents[2] / "build/incarnam/fx"
BACK, TILE = (62, 70, 86), (67, 76, 93)


def quads_of(model, pose=None):
    """The faces of a model in this pose that show something: their corners, their texels, how lit they are, whether
    they glow."""
    texture = np.asarray(model.texture.convert("RGBA"), dtype=np.float32)
    mats = kit.bone_matrices(model, pose)
    quads = []
    for cube in model.cubes():
        m, o = mats[cube.bone.name]
        if abs(np.linalg.det(m)) < 1e-9 and np.abs(m).sum() < 1e-6:
            continue
        rot, origin = kit.euler_matrix(*cube.rotation), np.array(cube.origin)
        frm, to = np.array(cube.frm) - cube.inflate, np.array(cube.to) + cube.inflate
        for face in kit.FACES:
            u, v, w, h = cube.uvs[face]
            if w == 0 or h == 0:
                continue
            area = texture[min(v, v + h):max(v, v + h), min(u, u + w):max(u, u + w)]
            if not area[..., 3].any():
                continue
            area = area[::-1 if h < 0 else 1, ::-1 if w < 0 else 1]
            points = [m @ (rot @ (np.array(p) - origin) + origin) + o for p in kit.face_corners(frm, to, face)]
            normal = m @ rot @ np.array(kit.NORMALS[face], dtype=float)
            long = np.linalg.norm(normal)
            normal = normal / long if long > 1e-9 else np.array([0, 1, 0])
            lit = min(1.0, 0.4 + 0.6 * (max(0, normal @ kit.LIGHT0) + max(0, normal @ kit.LIGHT1)))
            glows = bool(cube.params.get("glow"))
            quads.append((points, area, 1.0 if glows else lit, glows))
    return quads


def view(quads, azimuth, elevation, pixels, focus, span, floor=0):
    """The faces as the game draws them: first the solid ones, then the ones that glow, see-through, from the farthest
    to the nearest (by their middles), none hiding another. focus: the point in the middle of the picture; span: its
    half width and half height, in pixels of the model. floor: how high the ground is, in squares of 1 block."""
    az, el = math.radians(azimuth), math.radians(elevation)
    cam = np.array([math.sin(az) * math.cos(el), math.sin(el), math.cos(az) * math.cos(el)])
    right = np.array([math.cos(az), 0, -math.sin(az)])
    up = np.cross(cam, right)
    focus = np.array(focus, dtype=float)
    x0, y1 = focus @ right - span[0], focus @ up + span[1]
    width, height = int(2 * span[0] * pixels), int(2 * span[1] * pixels)
    ys, xs = np.mgrid[0:height, 0:width]
    color = np.empty((height, width, 3), dtype=np.float32)
    color[:] = BACK
    depth = np.full((height, width), -1e9)
    if floor is not None:
        across, upward = x0 + (xs + 0.5) / pixels, y1 - (ys + 0.5) / pixels
        away = (floor - upward * up[1]) / cam[1]
        gx, gz = (across * right[k] + upward * up[k] + away * cam[k] for k in (0, 2))
        there = np.maximum(abs(gx), abs(gz)) < 4.5 * BLOCK
        color[there & ((np.floor(gx / BLOCK + 0.5) + np.floor(gz / BLOCK + 0.5)) % 2 == 0)] = TILE
        depth[there] = away[there]

    def texels(points, area):
        a, b, c = (np.array([(p @ right - x0) * pixels, (y1 - p @ up) * pixels, p @ cam]) for p in points)
        e1, e2 = b - a, c - a
        det = e1[0] * e2[1] - e1[1] * e2[0]
        if abs(det) < 1e-6:
            return None
        px, py = [a[0], b[0], c[0], b[0] + e2[0]], [a[1], b[1], c[1], b[1] + e2[1]]
        bx0, bx1 = max(0, int(min(px))), min(width, int(max(px)) + 1)
        by0, by1 = max(0, int(min(py))), min(height, int(max(py)) + 1)
        if bx0 >= bx1 or by0 >= by1:
            return None
        part = (slice(by0, by1), slice(bx0, bx1))
        dx, dy = xs[part] + 0.5 - a[0], ys[part] + 0.5 - a[1]
        s, t = (dx * e2[1] - dy * e2[0]) / det, (e1[0] * dy - e1[1] * dx) / det
        inside = (s >= 0) & (s < 1) & (t >= 0) & (t < 1)
        texel = area[np.clip((t * area.shape[0]).astype(int), 0, area.shape[0] - 1),
                     np.clip((s * area.shape[1]).astype(int), 0, area.shape[1] - 1)]
        return part, texel, inside, a[2] + s * e1[2] + t * e2[2]

    for points, area, lit, glows in quads:
        drawn = None if glows else texels(points, area)
        if drawn:
            part, texel, inside, z = drawn
            seen = inside & (texel[..., 3] > 25) & (z > depth[part])
            color[part][seen] = texel[seen, :3] * lit
            depth[part][seen] = z[seen]
    for points, area, _, _ in sorted((q for q in quads if q[3]), key=lambda q: float((q[0][1] + q[0][2]) @ cam)):
        drawn = texels(points, area)
        if drawn:
            part, texel, inside, z = drawn
            seen = inside & (texel[..., 3] > 25) & (z > depth[part] - 1e-6)
            alpha = texel[seen, 3:4] / 255
            color[part][seen] = color[part][seen] * (1 - alpha) + texel[seen, :3] * alpha
    return Image.fromarray(np.clip(color, 0, 255).astype(np.uint8), "RGB")


def stand_in(wide, high):
    """The creature it is around: a plain box."""
    model = kit.Model("body")
    model.cube(model.bone("body", (0, 0, 0)), (-wide / 2, 0, -wide / 2), (wide / 2, high, wide / 2),
               lambda ctx: rgb("#6c6a72") if (ctx.i // 4 + ctx.j // 4) % 2 else rgb("#75737c"))
    kit.pack_box_uv_and_paint(model, 128)
    return model


def dofus_row(folder, frames, crop, wide, high):
    """These frames of Dofus, all at the same size on the same background; crop: the part of them shown, all that is
    drawn in them without."""
    files = sorted((SPRITES / folder).glob("*.png"))
    images = [Image.open(files[f]).convert("RGBA") for f in frames]
    if crop is None:
        boxes = [b for b in (image.getbbox() for image in images) if b]
        crop = (min(b[0] for b in boxes), min(b[1] for b in boxes), max(b[2] for b in boxes), max(b[3] for b in boxes))
    share = min((wide - 8) / (crop[2] - crop[0]), (high - 8) / (crop[3] - crop[1]))
    cells = []
    for image in images:
        part = image.crop(crop).resize((max(1, int((crop[2] - crop[0]) * share)),
                                        max(1, int((crop[3] - crop[1]) * share))),
                                       Image.LANCZOS)
        cell = Image.new("RGB", (wide, high), BACK)
        cell.paste(part, ((wide - part.width) // 2, (high - part.height) // 2), part)
        cells.append(cell)
    return cells


def preview(name, animation, source, first, frames, crop, azimuth, elevation, focus, span, body=None, floor=0):
    """Its sheet: a row of frames of Dofus, under it the effect at the same moments, then seen from another side."""

    def run(model, anims, out):
        out.mkdir(parents=True, exist_ok=True)
        poses = kit.animation_json({animation: eased(anims[animation])})["animations"][animation]
        around = quads_of(stand_in(*body)) if body else []
        wide = 330
        pixels = wide / 2 / span[0]
        times = [f[1] if isinstance(f, tuple) else round((f - first) * FRAME, 3) for f in frames]
        shown = [f[0] if isinstance(f, tuple) else f for f in frames]
        rows = [None]
        for turn in (0, 75):
            rows.append([view(around + quads_of(model, kit.pose_from_animation(poses, t)), azimuth + turn, elevation,
                              pixels, focus, span, floor) for t in times])
        high = rows[1][0].height
        rows[0] = dofus_row(source, shown, crop, wide, high)
        sheet = Image.new("RGB", (wide * len(frames), high * 3))
        pen = ImageDraw.Draw(sheet)
        for r, row in enumerate(rows):
            for k, cell in enumerate(row):
                sheet.paste(cell, (k * wide, r * high))
                pen.text((k * wide + 5, r * high + 3), f"{name}  frame {shown[k]}" if r == 0 else f"{times[k]:.2f} s",
                         fill=(255, 230, 120))
        sheet.save(out / f"{name}.png")

    return run


# name: (what makes it, the name of its animation, texture width, width and height of its bounds in blocks and their
# middle up, then for its sheet: the frames of Dofus, the one it begins at, the ones shown, the part of them shown,
# the azimuth and the elevation it is seen from, the point in the middle, half the width and the height seen in pixels,
# the width and the height of who it is around)
EFFECTS = {
    "light_burn": (light_burn, PLAY, 128, (5, 3, 0), "high_heat/fx_sorts/brulure_legere_129/poses/FX_0", 0,
                   ((0, 0), (2, 0.09), (4, 0.18), (1, 0.27), (2, 0.34),
                   (3, 0.41)), None, 140, 18, (0, 0, -10), (24, 18), None, -12),
    "high_heat_ball": (high_heat_ball, IDLE, 128, (3, 1.5, 0), "tigrimas/sprites/poses/AnimAttaque0_1", 7,
                       (7, 9, 11, 13, 15, 16), None, 150, 18, (0, 0, 4), (16, 11), None, -10),
    "high_heat_burst": (high_heat_burst, PLAY, 128, (4, 3, 1), "tigrimas/fx_sorts/lancer_de_feu_vif_3313/poses/FX_0", 0,
                        (0, 3, 6, 9, 12, 15), None, 150, 24, (0, 12, 0), (26, 22)),
    "celestial_recovery": (celestial_recovery, PLAY, 256, (4, 5, 1.8), "tigrimas/sprites/poses/AnimAttaque2_1", 11,
                           (11, 13, 18, 22, 28, 31), None, 150, 14, (0, 27, 0), (38, 38), (13, 25)),
    "celestial_breath": (celestial_breath, PLAY, 256, (7, 3, 1), "acrocat/sprites/poses/AnimAttaque0_1", 17,
                         (17, 20, 24, 28, 33, 40), None, 120, 18, (0, 14, -18), (34, 27), (11, 30)),
    "spirit_glyph": (spirit_glyph, PLAY, 512, (6.5, 4, 1.5), "acrocat/fx_sorts/particules_spirituelles_150/poses/FX_0",
                     0,
                     (2, 5, 7, 12, 18, 22), None, 150, 32, (0, 12, 0), (52, 42)),
    "purr_column": (purr_column, PLAY, 256, (4, 3, 1.2), "purrsnikit/fx_sorts/ron_ron_3148/poses/FX_0", 0,
                    (1, 3, 6, 9, 12, 15),
                    (190, 0, 840, 844), 150, 22, (0, 19, 0), (28, 26)),
    "belly_smash": (belly_smash, PLAY, 256, (6.5, 2, 0.5), "purrsnikit/sprites/poses/AnimAttaque1_1", 22,
                    (23, 25, 28, 31, 34, 38),
                    None, 150, 30, (0, 6, 0), (52, 36), (22, 27)),
    "fire_swirl": (fire_swirl, PLAY, 256, (2.5, 3, 1), "high_heat/sprites/poses/AnimMort_1", 10,
                   (10, 13, 17, 22, 27, 31),
                   None, 150, 24, (0, 13, 0), (20, 19)),
    "fire_swirl_lime": (fire_swirl_lime, PLAY, 256, (2.5, 3, 1), "purrsnikit/sprites/poses/AnimMort_1", 10,
                        (12, 14, 18, 22, 27, 30), None, 150, 24, (0, 13, 0), (20, 19)),
    "cap_smash": (cap_smash, PLAY, 256, (4, 4, 0), "aminita/sprites/poses/AnimAttaque0_1", 15, (15, 16, 18, 19, 21, 23),
                  None, 130, 18, (0, 0, 0), (28, 24), None, -20),
    "spore_burst": (spore_burst, PLAY, 256, (4, 4, 1.3), "aminita/sprites/poses/AnimMort_1", 17,
                    (18, 20, 22, 24, 26, 29),
                    None, 150, 24, (0, 20, 0), (30, 30)),
    "water_spout": (water_spout, PLAY, 256, (4, 4, 1.5), "lil_gloot/sprites/poses/FX_0", 0, (1, 4, 8, 12, 18, 24), None,
                    150, 20, (0, 22, 0), (34, 31)),
    "water_splash": (water_splash, PLAY, 512, (6.5, 2.5, 0.7), "lil_gloot/sprites/poses/FX_0", 0, (2, 4, 8, 11, 14, 18),
                     None, 150, 28, (0, 8, 0), (54, 38)),
    "splotch": (splotch, PLAY, 256, (3.5, 3, 1), "splatch_fountain/sprites/poses/AnimAttaque0_1", 26,
                (26, 28, 30, 32, 34, 37),
                (460, 180, 985, 825), 150, 22, (0, 15, 0), (30, 27)),
    "tongue_impact": (tongue_impact, PLAY, 128, (3, 3, 0), "lil_gloot/sprites/poses/AnimAttaque0_1", 10,
                      (10, 11, 12, 13, 14, 15), None, 150, 18, (0, 0, 0), (26, 24), None, -20),
    "barbed_root": (barbed_root, PLAY, 256, (4, 3, 1.2), "small_sunflower/fx_sorts/racine_barbelee_21002/poses/FX_0", 0,
                    (4, 11, 13, 16, 22, 26), None, 60, 22, (0, 17, 6), (36, 28)),
    "poison_drip": (poison_drip, PLAY, 256, (3, 4, 1.8), "fragile_rose/fx_sorts/empoisonnement_21004/poses/FX_0", 0,
                    (0, 3, 6, 9, 13, 18), None, 150, 18, (0, 28, 0), (30, 33), (10, 28)),
    "sunflower_ring": (sunflower_ring, PLAY, 256, (4, 4, 0.8), "small_sunflower/sprites/poses/AnimAttaque0_1", 2,
                       (3, 5, 7, 9, 11, 12), None, 150, 18, (0, 11, 0), (29, 26), (11, 21)),
    "fury_impact": (fury_impact, PLAY, 256, (4, 3, 1.2), "ethereal_gobbalator/fx_sorts/fureur_3385/poses/FX_0", 0,
                    (0, 1, 3, 6, 10, 14), None, 150, 22, (0, 20, 0), (30, 27)),
    "gobball_bite": (gobball_bite, PLAY, 128, (4, 3, 0), "ethereal_gobbalator/fx_sorts/morsure_3710/poses/FX_1", 0,
                     (2, 5, 7, 8, 11, 14), None, 145, 10, (0, 0, -4), (24, 21), None, -20),
}


def main():
    names = [a for a in sys.argv[1:] if a in EFFECTS]
    sys.argv = [a for a in sys.argv if a not in EFFECTS]
    args = fam.arguments()
    args.preview = args.preview or str(SHEETS)
    for name in names or EFFECTS:
        build, animation, width, (wide, high, middle), *sheet = EFFECTS[name]
        model, animated = build()
        spell_fx.finish(args, model, {animation: animated}, name, width, (wide, high, (0, middle, 0)),
                        (wide, high, middle),
                        preview(name, animation, *sheet))


if __name__ == "__main__":
    main()
