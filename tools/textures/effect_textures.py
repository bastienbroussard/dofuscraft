"""
Draws the textures of the effects of the mod that are not made by hand:
- entity/effect/ground_shockwave: a band of dust, opaque at the bottom and fading to nothing at the top, with streaks,
  wrapped around the ground shockwave (GroundShockwaveEntityRenderer)
- entity/spell/retreat_arrow: the Flèche de Recul in flight, after the projectile of Dofus 3 (bone 8201): a green glow
  around a white line, brightest near its head (RetreatArrowEntityRenderer). The streak is the first 32x7 pixels, the
  glow of its head the 7x7 pixels next to it.
- particle/retreat_arrow: the pieces of the impact of the Flèche de Recul (Dofus 3 bone 8183) for its Snowstorm
  effects (snowstorm/spell/cra/retreat_arrow_*.json), a 64x32 sheet:
    (0, 0) spark, (8, 0) green orb, (16, 0) leaf, (24, 2) streak of wind (8x4), all 8x8 cells
    (32, 0) glowing ring, (48, 0) wind crescent, (0, 16) flash, all 16x16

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


def retreat_arrow_projectile(length=32, height=7):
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
            put(image, x, y, band(GLOW, value))
    disc(image, length, 0, height, GLOW, radius=3.6)
    return image


def retreat_arrow_particles(seed=8183):
    rng = random.Random(seed)
    image = Image.new("RGBA", (64, 32))
    # spark: a small four-pointed star
    for y in range(8):
        for x in range(8):
            dx, dy = abs(x + 0.5 - 4), abs(y + 0.5 - 4)
            star = 1 - min(math.hypot(dx, dy) / 3.2, (dx * dy) ** 0.5 / 1.1 + max(dx, dy) / 4)
            put(image, x, y, band(GLOW[1:], star))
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


if __name__ == "__main__":
    outputs = {
        "entity/effect/ground_shockwave.png": ground_shockwave(),
        "entity/spell/retreat_arrow.png": retreat_arrow_projectile(),
        "particle/retreat_arrow.png": retreat_arrow_particles(),
    }
    for path, image in outputs.items():
        (TEXTURES / path).parent.mkdir(parents=True, exist_ok=True)
        image.save(TEXTURES / path)
        print("wrote", path)
