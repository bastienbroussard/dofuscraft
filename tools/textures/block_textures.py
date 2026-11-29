"""
Draws the block textures of the mod that are not made by hand:
- blue_slate_tiles: Dofus-like blue slate roof tiles
- gobball_statue_face / wooden_gobball_face: the face of the gobball statues (bone and carved wood)

Run with: python tools/textures/block_textures.py (needs Pillow). Change the palettes and run it again.
"""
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


if __name__ == "__main__":
    OUTPUT.mkdir(parents=True, exist_ok=True)
    slate_tiles(hex_color("#5E8DA6")).save(OUTPUT / "blue_slate_tiles.png")
    gobball_face(hex_color("#E6DCC3"), hex_color("#3A322C"), 3).save(OUTPUT / "gobball_statue_face.png")
    gobball_face(hex_color("#B8945F"), hex_color("#3F2C1A"), 5).save(OUTPUT / "wooden_gobball_face.png")
    print("wrote", ", ".join(p.name for p in sorted(OUTPUT.glob("*.png"))))
