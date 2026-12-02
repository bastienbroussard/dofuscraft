"""
Draws the textures of the effects of the mod that are not made by hand:
- entity/effect/ground_shockwave: a band of dust, opaque at the bottom and fading to nothing at the top, with streaks,
  wrapped around the ground shockwave (GroundShockwaveEntityRenderer)
- entity/spell/retreat_arrow: the Flèche de Recul in flight, after the projectile of Dofus 3 (bone 8201): a green glow
  around a white line, brightest near its head (SpellArrowEntityRenderer). The streak is the first 32x7 pixels, the
  glow of its head the 7x7 pixels next to it.
- entity/spell/lashing_arrow: the Flèche Cinglante in flight (bone 8195), the same in lime.
- particle/retreat_arrow: the pieces of the impact of the Flèche de Recul (Dofus 3 bone 8183) for its Snowstorm
  effects (snowstorm/spell/cra/retreat_arrow_*.json), a 64x32 sheet:
    (0, 0) spark, (8, 0) green orb, (16, 0) leaf, (24, 2) streak of wind (8x4), all 8x8 cells
    (32, 0) glowing ring, (48, 0) wind crescent, (0, 16) flash, all 16x16
- particle/lashing_arrow: the pieces of the impact of the Flèche Cinglante (Dofus 3 bone 8167) for its Snowstorm
  effects (snowstorm/spell/cra/lashing_arrow_*.json), a 64x32 sheet:
    (0, 0) spark, (8, 0) green orb, (16, 0) curl of smoke, (24, 0) yellow streak, (0, 8) wisp of smoke,
    (8, 8) puff of smoke, all 8x8 cells; (24, 8) vertical ray, 8x24;
    (32, 0) net seen from above, a ring around a four-pointed star, 32x32;
    (0, 16) flash, (16, 16) cloud of smoke, both 16x16
- entity/effect/slobber_orange and slobber_green: the slobber spat by the white and the black gobbly (Bavouille and
  Crachouille), a glistening blob with a droplet (SlobberEntityRenderer, drawn cut out: opaque pixels only)
- entity/effect/puddle_orange and puddle_green: the puddle the slobber leaves when it misses, flat on the ground
  (SlobberPuddleEntityRenderer, drawn half transparent)
- particle/war_rally: the pieces of the rally of the gobball war chief for its Snowstorm effects
  (snowstorm/mob/gobball_war_chief_rally_*.json), a 64x32 sheet:
    (0, 0) cyan arrow pointing down, 16x32; (16, 0) ring seen from above, 32x32;
    (48, 0) spark, 16x16

Pixel art: every color comes from a short palette, in bands, no smooth gradient.

Run with: python tools/textures/effect_textures.py (needs Pillow). Change the colors and run it again.
"""
import math
import random
from pathlib import Path

from PIL import Image

TEXTURES = Path(__file__).resolve().parents[2] / "src/client/resources/assets/dofuscraft/textures"

EARTH = (150, 122, 84)
DUST = (214, 196, 158)
CREST = (246, 238, 214)

# Flèche de Recul, from the outside of the glow to its white core
GLOW = [
    (92, 196, 52, 110),
    (140, 228, 80, 190),
    (196, 248, 140, 240),
    (236, 255, 214, 255),
    (255, 255, 255, 255),
]
ORB = [(24, 150, 40, 255), (52, 206, 64, 255), (120, 240, 104, 255), (214, 255, 190, 255)]
LEAF = (138, 176, 58, 255)
LEAF_VEIN = (92, 126, 34, 255)
CREAM = [(232, 216, 178, 200), (255, 244, 220, 255), (255, 255, 250, 255)]
RING = [(150, 226, 70, 120), (196, 244, 96, 230), (240, 255, 170, 255)]
WIND = [(214, 236, 224, 150), (246, 252, 248, 230), (255, 255, 255, 255)]
FLASH = [(150, 240, 190, 90), (196, 255, 220, 170), (236, 255, 236, 235), (255, 255, 255, 255)]

# Flèche Cinglante: a lime glow (#A0F040 to #C0F040 in Dofus), green orbs, a grey smoke, yellow streaks and a pale green
# net on the ground (#C0E0A0 and #B0D030)
LIME = [
    (150, 204, 16, 110),
    (184, 236, 48, 190),
    (222, 252, 130, 240),
    (246, 255, 212, 255),
    (255, 255, 255, 255),
]
LIME_ORB = [(48, 150, 16, 150), (96, 204, 24, 255), (184, 240, 48, 255), (240, 255, 160, 255)]
SMOKE = [(122, 124, 130, 150), (168, 170, 176, 210), (208, 210, 214, 240), (240, 241, 243, 255)]
STREAK = [(214, 196, 20, 255), (250, 236, 70, 255)]
NET = [(140, 196, 60, 60), (176, 208, 48, 255), (192, 224, 160, 255)]

# slobber of the gobblies, from its outline to its highlight: orange for the white one (action points), green for the
# black one (movement points), like SlobberEntity#ORANGE_COLOR and GREEN_COLOR
SLOBBER_ORANGE = [(150, 70, 14), (204, 108, 30), (232, 134, 42), (246, 176, 86), (255, 236, 196)]
SLOBBER_GREEN = [(60, 104, 26), (104, 164, 46), (134, 196, 64), (178, 226, 110), (236, 255, 206)]

# rally of the gobball war chief, from the outside of the glow to its white core
RALLY = [
    (36, 150, 214, 100),
    (70, 196, 240, 180),
    (140, 228, 255, 235),
    (214, 248, 255, 255),
    (255, 255, 255, 255),
]


def mix(a, b, t):
    return tuple(round(x + (y - x) * t) for x, y in zip(a, b))


def band(palette, value):
    """The color of a value from 0 (outside) to 1 (center), or None outside."""
    if value <= 0:
        return None
    return palette[min(len(palette) - 1, int(value * len(palette)))]


def ground_shockwave(width=32, height=16, seed=5):
    rng = random.Random(seed)
    image = Image.new("RGBA", (width, height))
    streaks = [rng.uniform(0.7, 1.0) for _ in range(width)]
    for x in range(width):
        # taller streaks here and there, like dust thrown up
        top = rng.choice([0.15, 0.25, 0.25, 0.35, 0.45])
        for y in range(height):
            t = y / (height - 1)  # 0 at the top, 1 on the ground
            if t < top:
                alpha = 0.0
            else:
                alpha = ((t - top) / (1 - top)) ** 1.2 * streaks[x]
            color = mix(CREST, DUST, min(1, t * 1.6)) if t < 0.75 else mix(DUST, EARTH, (t - 0.75) / 0.25)
            image.putpixel((x, y), color + (round(230 * alpha),))
    return image


def put(image, x, y, color):
    if color is not None and 0 <= x < image.width and 0 <= y < image.height:
        image.putpixel((x, y), color)


def disc(image, left, top, size, palette, radius=None, power=1.0):
    """A round glow in a size x size cell: the palette from its edge to its center."""
    radius = radius or size / 2
    center = size / 2
    for y in range(size):
        for x in range(size):
            d = math.hypot(x + 0.5 - center, y + 0.5 - center) / radius
            put(image, left + x, top + y, band(palette, max(0, 1 - d) ** power))


def spell_arrow_projectile(glow, length=32, height=7):
    image = Image.new("RGBA", (length + height, 8))
    center = height // 2
    for x in range(length):
        t = (x + 0.5) / length  # 0 at the tail, 1 at the head
        # thin at the tail, widest a little behind the head, rounded at the head
        half = 0.6 + 3.0 * min(1, t / 0.75) ** 1.5
        if t > 0.88:
            half *= math.sqrt(max(0, 1 - ((t - 0.88) / 0.12) ** 2))
        for y in range(height):
            d = abs(y - center) / max(half, 1e-6)
            if d > 1:
                continue
            value = 1 - d
            # the white line through the middle, and a bright diamond near the head
            if y == center and t > 0.12:
                value = 1
            elif abs(y - center) == 1 and 0.72 < t < 0.9:
                value = 0.85
            # fading out toward the tail
            if t < 0.3:
                value *= t / 0.3
            put(image, x, y, band(glow, value))
    disc(image, length, 0, height, glow, radius=3.6)
    return image


def spark(image, left, top, palette):
    """A small four-pointed star in an 8x8 cell."""
    for y in range(8):
        for x in range(8):
            dx, dy = abs(x + 0.5 - 4), abs(y + 0.5 - 4)
            star = 1 - min(math.hypot(dx, dy) / 3.2, (dx * dy) ** 0.5 / 1.1 + max(dx, dy) / 4)
            put(image, left + x, top + y, band(palette, star))


def retreat_arrow_particles(seed=8183):
    rng = random.Random(seed)
    image = Image.new("RGBA", (64, 32))
    spark(image, 0, 0, GLOW[1:])
    # green orb, lit from the top left
    for y in range(8):
        for x in range(8):
            d = math.hypot(x + 0.5 - 4, y + 0.5 - 4) / 3.6
            if d > 1:
                continue
            light = 1 - math.hypot(x + 0.5 - 3, y + 0.5 - 3) / 3.6
            put(image, 8 + x, y, ORB[min(3, int((0.25 + 0.75 * light) * 4))] if d < 0.8 else ORB[0])
    # leaf: pointed at both ends, along the diagonal, with its vein
    for y in range(8):
        for x in range(8):
            along = (x - y) / math.sqrt(2)  # across the leaf
            length = (x + y - 7) / math.sqrt(2)  # along the leaf
            width = 2.3 * (1 - (length / 4.4) ** 2)
            if width > 0 and abs(along) < width:
                put(image, 16 + x, y, LEAF_VEIN if abs(along) < 0.4 and abs(length) < 3.5 else LEAF)
    # streak of wind: a long grain, pale cream
    for y in range(4):
        for x in range(8):
            d = math.hypot((x + 0.5 - 4) / 4, (y + 0.5 - 2) / 2)
            put(image, 24 + x, 2 + y, band(CREAM, 1 - d))
    # glowing ring, brightest on its inner edge
    for y in range(16):
        for x in range(16):
            r = math.hypot(x + 0.5 - 8, y + 0.5 - 8)
            if 5.2 <= r < 6.3:
                put(image, 32 + x, y, RING[2])
            elif 6.3 <= r < 7.3:
                put(image, 32 + x, y, RING[1])
            elif 4.4 <= r < 5.2 or 7.3 <= r < 8:
                put(image, 32 + x, y, RING[0])
    # wind crescent: a moon crescent opening downwards, ragged on the outside, white on its thick middle
    rag = [rng.uniform(-0.45, 0.45) for _ in range(16)]
    for y in range(16):
        for x in range(16):
            outer = math.hypot(x + 0.5 - 8, y + 0.5 - 8) - (7.2 + rag[x])
            inner = math.hypot(x + 0.5 - 8, y + 0.5 - 11.2) - 7.0
            if outer < 0 < inner:
                put(image, 48 + x, y, band(WIND, min(-outer, inner) / 1.6))
    # flash: a white heart in a glow, with thin rays
    for y in range(16):
        for x in range(16):
            dx, dy = x + 0.5 - 8, y + 0.5 - 8
            d = math.hypot(dx, dy) / 8
            value = max(0, 1 - d * 1.45) ** 1.1
            # long rays along the axes, shorter ones on the diagonals
            straight = min(abs(dx), abs(dy)) < 0.6 and d < 1
            diagonal = abs(abs(dx) - abs(dy)) < 0.8 and d < 0.7
            if straight or diagonal:
                value = max(value, 1 - d)
            put(image, x, 16 + y, band(FLASH, value))
    return image


def angle_between(a, b):
    """How far apart two angles are, in degrees, from 0 to 180."""
    return abs((a - b + 180) % 360 - 180)


def smoke_arc(image, left, top, cx, cy, inner, outer, gap_from, gap_to):
    """A curl of smoke in an 8x8 cell: a thick arc around (cx, cy), open between two angles (degrees, y down),
    thinner toward its ends."""
    middle = (inner + outer) / 2
    gap = (gap_to - gap_from) % 360
    for y in range(8):
        for x in range(8):
            dx, dy = x + 0.5 - cx, y + 0.5 - cy
            angle = (math.degrees(math.atan2(dy, dx)) - gap_from) % 360
            if angle < gap:
                continue
            # 0 at the ends of the arc, 1 in its middle
            along = min(angle - gap, 360 - angle) / ((360 - gap) / 2)
            thickness = (outer - inner) / 2 * min(1, 0.35 + along * 1.6)
            value = 1 - abs(math.hypot(dx, dy) - middle) / thickness
            put(image, left + x, top + y, band(SMOKE, value))


def lashing_arrow_particles(seed=8167):
    rng = random.Random(seed)
    image = Image.new("RGBA", (64, 32))
    spark(image, 0, 0, LIME[1:])
    # green orb: a pale yellow heart in a green glow
    for y in range(8):
        for x in range(8):
            d = math.hypot(x + 0.5 - 4, y + 0.5 - 4) / 3.8
            if d < 1:
                put(image, 8 + x, y, LIME_ORB[3 if d < 0.3 else 2 if d < 0.55 else 1 if d < 0.8 else 0])
    # curls of smoke: a hook open to the bottom right, and a wisp of two half hooks
    smoke_arc(image, 16, 0, 4, 4, 1.4, 3.6, -30, 70)
    smoke_arc(image, 0, 8, 3.2, 3.2, 1.0, 2.8, 20, 160)
    smoke_arc(image, 0, 8, 4.8, 5.2, 1.0, 2.6, 200, 340)
    # yellow streak: a short bent stroke, brighter in its middle
    for i in range(24):
        a = math.radians(-70 + 140 * i / 23)
        x, y = 1.5 + 3.4 * math.cos(a), 4 + 3.4 * math.sin(a)
        put(image, 24 + int(x), int(y), STREAK[1] if 0.25 < i / 23 < 0.75 else STREAK[0])
    # puff of smoke: a round puff bitten on one side, lit from the top
    for y in range(8):
        for x in range(8):
            body = 1 - math.hypot(x + 0.5 - 3.8, y + 0.5 - 4.2) / 3.4
            bite = 1 - math.hypot(x + 0.5 - 6.4, y + 0.5 - 6.2) / 2.2
            if body > 0 and bite <= 0:
                put(image, 8 + x, 8 + y, SMOKE[0] if body < 0.2 else SMOKE[3 if y < 3 else 2 if y < 5 else 1])
    # vertical ray: a white core in a lime glow, thin at its top, widest low, rounded at its base
    for y in range(24):
        t = (y + 0.5) / 24  # 0 at the top, 1 at the base
        half = 0.7 + 2.6 * math.sin(math.pi * t ** 0.7)
        for x in range(8):
            dx = abs(x + 0.5 - 4)
            value = 1 - dx / half
            if dx < 0.6 and 0.06 < t < 0.94:
                value = 1
            value *= min(1, t / 0.3) ** 0.5
            put(image, 24 + x, 8 + y, band(LIME, value))
    # net seen from above: a faint disc in a ring, and two four-pointed stars with curved sides (astroids), the second
    # turned by 45 degrees, a hole in their middle
    for y in range(32):
        for x in range(32):
            r = math.hypot(x + 0.5 - 16, y + 0.5 - 16)
            if 14.2 <= r < 15.4:
                put(image, 32 + x, y, NET[2])
            elif 2.5 <= r < 14.2:
                put(image, 32 + x, y, NET[0])
    for radius, turn in ((14.8, 0), (10.6, math.pi / 4)):
        for i in range(720):
            t = 2 * math.pi * i / 720
            x, y = radius * math.cos(t) ** 3, radius * math.sin(t) ** 3
            x, y = x * math.cos(turn) - y * math.sin(turn), x * math.sin(turn) + y * math.cos(turn)
            if math.hypot(x, y) >= 2.5:
                put(image, 32 + int(16 + x), int(16 + y), NET[1])
    # flash: a white jagged burst in a lime glow
    spikes = [(rng.uniform(-180, 180), rng.uniform(5.0, 7.6)) for _ in range(7)]
    for y in range(16):
        for x in range(16):
            dx, dy = x + 0.5 - 8, y + 0.5 - 8
            r = math.hypot(dx, dy)
            angle = math.degrees(math.atan2(dy, dx))
            burst = 2.2 + sum(max(0.0, length - 2.2) * max(0.0, 1 - angle_between(angle, at) / 16)
                              for at, length in spikes)
            value = 1 if r < burst else min(0.79, max(0, 1 - r / 8 * 1.15) ** 1.2 * 1.3)
            put(image, x, 16 + y, band(LIME, value))
    # cloud of smoke: round lobes, lit from the top, a darker curl turning in it
    lobes = [(8, 9.5, 4.4), (4.8, 8, 3.2), (11.4, 8, 3.4), (6.8, 4.8, 2.8), (10.6, 4.6, 2.6)]
    for y in range(16):
        for x in range(16):
            inside = max(1 - math.hypot(x + 0.5 - lx, y + 0.5 - ly) / lr for lx, ly, lr in lobes)
            if inside <= 0:
                continue
            light = min(0.99, max(0.0, 0.45 + (8 - y) / 12 + rng.uniform(-0.08, 0.08)))
            put(image, 16 + x, 16 + y, SMOKE[0] if inside < 0.16 else SMOKE[1 + int(light * 3)])
    for i in range(160):
        a = 4 * math.pi * i / 160
        r = 0.8 + 0.42 * a
        if r < 4.6:
            put(image, 16 + int(8 + r * math.cos(a)), 16 + int(8.5 + r * math.sin(a)), SMOKE[1])
    return image


def blob(image, left, top, size, palette, lobes, light=(0.35, 0.35)):
    """A glistening blob in a size x size cell, union of round lobes (x, y, radius in pixels), lit from the light
    point (in 0..1 of the cell): its palette from the outline to the highlight, all opaque."""
    for y in range(size):
        for x in range(size):
            px, py = x + 0.5, y + 0.5
            inside = max(1 - math.hypot(px - lx, py - ly) / r for lx, ly, r in lobes)
            if inside <= 0:
                continue
            if inside < 0.22:
                color = palette[0]
            else:
                lit = 1 - math.hypot(px - light[0] * size, py - light[1] * size) / (size * 0.62)
                color = palette[1 + min(len(palette) - 2, max(0, int(lit * (len(palette) - 1))))]
            put(image, left + x, top + y, color + (255,))


def slobber(palette):
    image = Image.new("RGBA", (16, 16))
    # a round drop with a smaller one stuck to it, and a droplet flying apart
    blob(image, 0, 0, 16, palette, [(8.5, 9, 5), (11.5, 5, 2.6), (4, 4, 1.6)])
    # the glint on the drop
    for x, y in ((6, 6), (7, 6), (6, 7)):
        put(image, x, y, palette[-1] + (255,))
    return image


def puddle(palette, seed, size=32):
    """A splash flat on the ground: a ragged pool with droplets around it, its rim darker and glossy streaks in it."""
    rng = random.Random(seed)
    image = Image.new("RGBA", (size, size))
    center = size / 2
    waves = [(3, rng.uniform(0, 6.3), 1.3), (5, rng.uniform(0, 6.3), 0.8), (7, rng.uniform(0, 6.3), 0.5)]
    droplets = []
    for i in range(7):
        angle = (i + rng.uniform(0.1, 0.9)) / 7 * 2 * math.pi
        distance = rng.uniform(12.5, 14.4)
        droplets.append((center + math.cos(angle) * distance, center + math.sin(angle) * distance, rng.uniform(0.8, 1.7)))
    rim, body, inner, gloss = palette[1] + (235,), palette[2] + (205,), palette[3] + (190,), palette[4] + (225,)
    for y in range(size):
        for x in range(size):
            dx, dy = x + 0.5 - center, y + 0.5 - center
            angle = math.atan2(dy, dx)
            radius = 10.5 + sum(amplitude * math.sin(k * angle + phase) for k, phase, amplitude in waves)
            d = math.hypot(dx, dy) / radius
            if d < 1:
                if d > 0.86:
                    color = rim
                elif 0.5 < d < 0.64 and -2.8 < angle < -1.9:
                    # a glossy streak on the top left
                    color = gloss
                elif d < 0.42:
                    color = inner
                else:
                    color = body
                put(image, x, y, color)
                continue
            for cx, cy, r in droplets:
                if math.hypot(x + 0.5 - cx, y + 0.5 - cy) < r:
                    put(image, x, y, rim)
    # a glint in the middle
    put(image, 13, 14, gloss)
    put(image, 14, 14, gloss)
    return image


def war_rally_particles():
    image = Image.new("RGBA", (64, 32))
    # cyan arrow pointing down: shaft, head at the bottom, feathers at the top, in a glow
    core = set()
    feathers = set()
    for y in range(3, 23):
        core.update({(7, y), (8, y)})
    for y in range(21, 31):
        half = 0.5 + (30 - y) * 0.45
        for x in range(16):
            if abs(x + 0.5 - 8) <= half:
                core.add((x, y))
    for y in range(1, 9):
        spread = 1 + (8 - y) * 0.55
        for x in range(16):
            if abs(abs(x + 0.5 - 8) - spread) < 0.75:
                feathers.add((x, y))
    shape = core | feathers
    for y in range(32):
        for x in range(16):
            if (x, y) in core:
                put(image, x, y, RALLY[4])
            elif (x, y) in feathers:
                put(image, x, y, RALLY[3])
            else:
                d = min(math.hypot(x - sx, y - sy) for sx, sy in shape)
                put(image, x, y, band(RALLY[:3], 1 - (d - 0.5) / 2.6))
    # ring seen from above, brightest on its outer edge, faint inside
    for y in range(32):
        for x in range(32):
            r = math.hypot(x + 0.5 - 16, y + 0.5 - 16)
            if 13 <= r < 14.4:
                color = RALLY[4]
            elif 11.8 <= r < 13 or 14.4 <= r < 15.2:
                color = RALLY[3]
            elif 10.4 <= r < 11.8 or 15.2 <= r < 16:
                color = RALLY[2]
            elif r < 10.4:
                color = band(RALLY[:2], (r - 6) / 6)
            else:
                color = None
            put(image, 16 + x, y, color)
    # spark: a round heart with four thin rays
    for y in range(16):
        for x in range(16):
            dx, dy = abs(x + 0.5 - 8), abs(y + 0.5 - 8)
            heart = 1 - math.hypot(dx, dy) / 3.4
            rays = max(0, 1 - max(dx, dy) / 7.6) * max(0, 1 - min(dx, dy) / 1.1)
            put(image, 48 + x, y, band(RALLY[1:], max(heart, rays)))
    return image


if __name__ == "__main__":
    outputs = {
        "entity/effect/ground_shockwave.png": ground_shockwave(),
        "entity/spell/retreat_arrow.png": spell_arrow_projectile(GLOW),
        "particle/retreat_arrow.png": retreat_arrow_particles(),
        "entity/spell/lashing_arrow.png": spell_arrow_projectile(LIME),
        "particle/lashing_arrow.png": lashing_arrow_particles(),
        "entity/effect/slobber_orange.png": slobber(SLOBBER_ORANGE),
        "entity/effect/slobber_green.png": slobber(SLOBBER_GREEN),
        "entity/effect/puddle_orange.png": puddle(SLOBBER_ORANGE, seed=3680),
        "entity/effect/puddle_green.png": puddle(SLOBBER_GREEN, seed=3684),
        "particle/war_rally.png": war_rally_particles(),
    }
    for path, image in outputs.items():
        (TEXTURES / path).parent.mkdir(parents=True, exist_ok=True)
        image.save(TEXTURES / path)
        print("wrote", path)
