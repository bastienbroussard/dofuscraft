"""
The exclamation mark next to the damage of a critical hit, the symbol of the critical hits of Dofus: red, slanted,
thick at the top and thin at the bottom, with a light and a dark side and the dark outline of the damage numbers.

Writes src/client/resources/assets/dofuscraft/textures/gui/critical_hit.png (12 x 24), and a preview 10 times bigger
with --preview <file>. Run with: python tools/textures/critical_hit.py. Needs Pillow.
"""
import argparse
import math
from pathlib import Path

from PIL import Image

REPO = Path(__file__).resolve().parents[2]
OUT = REPO / "src/client/resources/assets/dofuscraft/textures/gui/critical_hit.png"
WIDTH, HEIGHT = 12, 24
SAMPLES = 8

# DamageNumbers.OUTLINE, and reds close to DamageNumbers.COLOR
OUTLINE = (58, 10, 4, 255)
LIGHT = (255, 128, 98, 255)
RED = (240, 48, 40, 255)
DARK = (168, 20, 26, 255)

# the bar: its middle line from the top to the bottom, slanted, and its half width there
TOP, BOTTOM = (7.2, 2.4), (5.2, 16.0)
TOP_HALF, BOTTOM_HALF = 2.9, 1.1
# the dot
DOT, DOT_RADIUS = (4.5, 20.4), 2.0


def inside(x, y):
    t = (y - TOP[1]) / (BOTTOM[1] - TOP[1])
    if 0 <= t <= 1:
        middle = TOP[0] + (BOTTOM[0] - TOP[0]) * t
        if abs(x - middle) <= TOP_HALF + (BOTTOM_HALF - TOP_HALF) * t:
            return True
    # rounded top
    if math.hypot(x - TOP[0], (y - TOP[1]) * 1.6) <= TOP_HALF and y < TOP[1]:
        return True
    return math.hypot(x - DOT[0], y - DOT[1]) <= DOT_RADIUS


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--preview")
    args = parser.parse_args()

    # covered texels: more than half of their samples in the shape
    shape = [[sum(inside(x + (i + 0.5) / SAMPLES, y + (j + 0.5) / SAMPLES)
                  for i in range(SAMPLES) for j in range(SAMPLES)) > SAMPLES * SAMPLES / 2
              for x in range(WIDTH)] for y in range(HEIGHT)]

    def filled(x, y):
        return 0 <= x < WIDTH and 0 <= y < HEIGHT and shape[y][x]

    image = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
    for y in range(HEIGHT):
        for x in range(WIDTH):
            if filled(x, y):
                # lit from the top left
                if not filled(x - 1, y) or not filled(x, y - 1):
                    color = LIGHT
                elif not filled(x + 1, y) or not filled(x, y + 1):
                    color = DARK
                else:
                    color = RED
                image.putpixel((x, y), color)
            elif any(filled(x + dx, y + dy) for dx in (-1, 0, 1) for dy in (-1, 0, 1)):
                image.putpixel((x, y), OUTLINE)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    image.save(OUT)
    print("wrote", OUT)
    if args.preview:
        preview = Image.new("RGBA", (WIDTH * 10, HEIGHT * 10), (46, 52, 64, 255))
        big = image.resize((WIDTH * 10, HEIGHT * 10), Image.NEAREST)
        preview.alpha_composite(big)
        preview.save(args.preview)


if __name__ == "__main__":
    main()
