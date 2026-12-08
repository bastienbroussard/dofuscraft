"""
Draws the block textures of the mod that are not made by hand:
- blue_slate_tiles: Dofus-like blue slate roof tiles
- gobball_statue_face: the face of the gobball statue
- bramble_seal: a tangle of thorny brambles, the doors of the Grange du Tournesol Affamé
- wool_seal: a thick fleece of curls of wool, the doors of the Cour du Bouftou Royal
- bramble_sprout, brambles, withered_brambles: the brambles of the Tournesol Affamé coming out of the ground, grown,
  then withering (cross models, see BrambleBlock)

Run with: python tools/textures/block_textures.py (needs Pillow). Change the palettes and run it again.
"""
import math
import random
from pathlib import Path

from PIL import Image

OUTPUT = Path(__file__).resolve().parents[2] / "src/client/resources/assets/dofuscraft/textures/block"


def shade(color, factor):
    return tuple(max(0, min(255, round(c * factor))) for c in color)


def hex_color(value):
    return tuple(int(value[i:i + 2], 16) for i in (1, 3, 5))


def slate_tiles(base, seed=11):
    """Rows of overlapping tiles, 4 pixels high and wide, every other row shifted by 2 so it tiles seamlessly."""
    rng = random.Random(seed)
    image = Image.new("RGB", (16, 16))
    for row in range(4):
        for tile in range(4):
            tone = rng.choice([0.9, 0.96, 1.0, 1.04, 1.1])
            left = tile * 4 + (2 if row % 2 else 0)
            for dx in range(4):
                for dy in range(4):
                    x, y = (left + dx) % 16, row * 4 + dy
                    factor = tone * rng.uniform(0.97, 1.03)
                    if dx == 0:
                        factor *= 0.72  # gap with the previous tile
                    if dy == 3:
                        factor *= 0.68 if dx in (0, 3) else 0.8  # shadow of the next row, rounded corners
                    if dy == 0 and dx in (1, 2):
                        factor *= 1.15  # light catching the top edge
                    image.putpixel((x, y), shade(base, factor))
    return image


def gobball_face(base, dark, seed):
    """16x16: the 8x8 face in the top-left corner, the 4x3 snout next to it, plain material elsewhere."""
    rng = random.Random(seed)
    image = Image.new("RGB", (16, 16))
    for x in range(16):
        for y in range(16):
            image.putpixel((x, y), shade(base, rng.uniform(0.92, 1.05)))
    # face: darker brow and chin, eye sockets, nose bridge
    for x in range(8):
        image.putpixel((x, 0), shade(base, 0.86))
        image.putpixel((x, 7), shade(base, 0.78))
        image.putpixel((x, 6), shade(base, 0.9))
    for ex in (1, 5):
        for dx in range(2):
            image.putpixel((ex + dx, 2), shade(dark, 1.25))
            image.putpixel((ex + dx, 3), dark)
        image.putpixel((ex - 1 if ex == 1 else ex + 2, 3), shade(base, 0.85))
    image.putpixel((3, 4), shade(base, 0.85))
    image.putpixel((4, 4), shade(base, 0.85))
    # snout with two nostrils
    for x in range(8, 12):
        image.putpixel((x, 2), shade(base, 0.82))
    image.putpixel((9, 1), dark)
    image.putpixel((10, 1), dark)
    return image


def bramble(seed=5):
    """
    A tangle of bramble canes over a dark undergrowth, tiling seamlessly: canes 2 pixels thick crossing at slopes 1, -1
    and 0 (with a wave of a period dividing 16), lit on their top edge, pale thorns on their sides, a few blackberries.
    """
    rng = random.Random(seed)
    under, earth = hex_color("#222A13"), hex_color("#33281A")
    cane, light, dark = hex_color("#5B6A2A"), hex_color("#7F8E3B"), hex_color("#39431D")
    thorn, berry = hex_color("#CDBF8E"), hex_color("#3B1830")
    image = Image.new("RGB", (16, 16))
    for x in range(16):
        for y in range(16):
            image.putpixel((x, y), shade(under if rng.random() < 0.7 else earth, rng.uniform(0.85, 1.1)))
    # slope, offset, wave amplitude, waves per tile, phase
    canes = [(1, 2, 1.2, 1, 0.0), (-1, 11, 1.0, 2, 1.3), (0, 6, 1.6, 1, 2.1), (1, 13, 0.8, 2, 0.7)]
    for slope, offset, amplitude, waves, phase in canes:
        for x in range(16):
            y = round(slope * x + offset + amplitude * math.sin(2 * math.pi * waves * x / 16 + phase)) % 16
            image.putpixel((x, y), shade(light, rng.uniform(0.95, 1.05)))
            image.putpixel((x, (y + 1) % 16), shade(cane, rng.uniform(0.9, 1.05)))
            image.putpixel((x, (y + 2) % 16), dark)
            if (x + offset) % 4 == 0:
                image.putpixel((x, (y - 1) % 16), thorn)
            elif (x + offset) % 4 == 2:
                image.putpixel((x, (y + 3) % 16), shade(thorn, 0.85))
    for x, y in ((4, 9), (12, 3), (9, 14)):
        image.putpixel((x, y), berry)
        image.putpixel(((x + 1) % 16, y), shade(berry, 1.2))
        image.putpixel((x, (y + 1) % 16), shade(berry, 0.8))
        image.putpixel(((x + 1) % 16, (y + 1) % 16), shade(berry, 1.5))
    return image


def fleece(seed=9):
    """
    A thick fleece, tiling seamlessly: curls of wool in staggered rows of 4 by 4 pixels, jittered, each lit from the
    top left, rounded into the shadows between them, a darker hook in each for its curl.
    """
    rng = random.Random(seed)
    wool, light, gap = hex_color("#E6DDC6"), hex_color("#F6F0E1"), hex_color("#B9AE92")
    curls = [(4 * i + 2 * (j % 2) + 1.5 + rng.uniform(-1, 1), 4 * j + 1.5 + rng.uniform(-0.8, 0.8), rng.uniform(0, 2 * math.pi))
             for i in range(4) for j in range(4)]
    image = Image.new("RGB", (16, 16))
    for x in range(16):
        for y in range(16):
            near = []
            for cx, cy, turn in curls:
                # the nearest copy of the curl, the texture repeating every 16 pixels
                dx = (x - cx + 8) % 16 - 8
                dy = (y - cy + 8) % 16 - 8
                near.append((math.hypot(dx, dy), dx, dy, turn))
            near.sort()
            d, dx, dy, turn = near[0]
            edge = near[1][0] - d  # small between two curls
            lit = -(dx + dy) / (max(d, 0.5) * math.sqrt(2))  # 1 toward the top left
            color = light if d < 0.9 and lit > -0.3 else wool
            factor = 1 + 0.08 * lit * min(1, d / 1.5) - 0.09 * max(0, d - 1.6)
            if edge < 0.55 and lit < 0.3:
                color, factor = gap, 1 + 0.15 * edge
            elif 0.9 <= d < 1.7 and math.cos(math.atan2(dy, dx) - turn) > 0.6:
                factor *= 0.88  # the hook of the curl
            image.putpixel((x, y), shade(color, factor * rng.uniform(0.97, 1.03)))
    return image


def canes(seed, shapes, palette, crumbs=False):
    """
    Bramble canes rising from the bottom of a cross texture, transparent around them. Each one is a curve from its foot
    (x on the bottom row) through a bend to its tip (x, y), as in {@code shapes}: 2 pixels thick at its foot, lit on its
    left edge, pale thorns on its sides every few pixels, a leaf here and there. {@code crumbs} adds earth at their feet.
    """
    rng = random.Random(seed)
    cane, light, dark, thorn, leaf = palette
    image = Image.new("RGBA", (16, 16), (0, 0, 0, 0))

    def put(x, y, color):
        if 0 <= x < 16 and 0 <= y < 16:
            image.putpixel((x, y), (*color, 255))

    for foot, bend, tip in shapes:
        points = []
        for k in range(64):
            t = k / 63
            x = (1 - t) ** 2 * foot + 2 * (1 - t) * t * bend[0] + t * t * tip[0]
            y = (1 - t) ** 2 * 15.4 + 2 * (1 - t) * t * bend[1] + t * t * tip[1]
            pixel = (round(x), round(y))
            if not points or points[-1] != pixel:
                points.append(pixel)
        for index, (x, y) in enumerate(points):
            put(x, y, shade(cane, rng.uniform(0.9, 1.08)))
            if index < len(points) // 4:
                put(x + 1, y, shade(dark, rng.uniform(0.9, 1.05)))
                put(x - 1, y, shade(light, rng.uniform(0.95, 1.05)))
            if 1 < index < len(points) - 1 and index % 3 == 1 and thorn is not None:
                side = 1 if (index // 3) % 2 else -1
                put(x + side * (2 if index < len(points) // 4 else 1), y - 1, shade(thorn, rng.uniform(0.85, 1.05)))
            if leaf is not None and index > 3 and index % 7 == 4:
                lx = x + (2 if (index // 7) % 2 else -2)
                put(lx, y, shade(leaf, rng.uniform(0.9, 1.1)))
                put(lx + (1 if lx > x else -1), y - 1, shade(leaf, rng.uniform(0.8, 1.0)))
    if crumbs:
        earth = hex_color("#4A3520")
        for x in range(1, 15):
            if rng.random() < 0.55:
                put(x, 15, shade(earth, rng.uniform(0.8, 1.15)))
    return image

if __name__ == "__main__":
    OUTPUT.mkdir(parents=True, exist_ok=True)
    slate_tiles(hex_color("#5E8DA6")).save(OUTPUT / "blue_slate_tiles.png")
    gobball_face(hex_color("#E6DCC3"), hex_color("#3A322C"), 3).save(OUTPUT / "gobball_statue_face.png")
    bramble().save(OUTPUT / "bramble_seal.png")
    fleece().save(OUTPUT / "wool_seal.png")
    green = (hex_color("#5B6A2A"), hex_color("#7F8E3B"), hex_color("#39431D"), hex_color("#D8C99A"), hex_color("#3F6A22"))
    canes(8, [(3, (2, 13), (4, 10)), (7, (8, 12), (6, 9)), (10, (11, 13), (12, 11)), (13, (14, 13), (12, 12))], green,
          crumbs=True).save(OUTPUT / "bramble_sprout.png")
    canes(9, [(2, (1, 6), (6, 2)), (5, (7, 3), (11, 5)), (8, (6, 2), (3, 7)), (11, (13, 2), (9, 0)), (14, (15, 6), (12, 9)),
              (7, (10, 9), (14, 12))], green).save(OUTPUT / "brambles.png")
    dry = (hex_color("#6E5A3A"), hex_color("#8A7650"), hex_color("#4A3B26"), hex_color("#B9A57A"), None)
    canes(10, [(2, (1, 10), (5, 9)), (6, (8, 8), (10, 10)), (9, (7, 7), (4, 11)), (13, (15, 9), (11, 8))], dry,
          crumbs=True).save(OUTPUT / "withered_brambles.png")
    print("wrote", ", ".join(p.name for p in sorted(OUTPUT.glob("*.png"))))
