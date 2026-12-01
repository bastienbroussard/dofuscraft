"""
The textures of the six colors of piwi (the six piwi sets of Dofus), made from the blue ones: every color is a ramp of
eight shades in the same places (four light tints of the feathers, then the color from light to dark), the rest (the
beak, the eyes, the outlines) is the same for all. The ramps of red, yellow and green come from their textures made by
hand, purple and pink are new.

Writes, without replacing a texture that exists (unless --force):
- for purple and pink: the icons of the six pieces of the set and of the feather, and the pieces worn;
- for every color: the piwi mob (from the blue one) and the ring worn on slim arms (from the red one, the only one).

Run with: python tools/textures/piwi_colors.py [--force] [--preview <file>]. Needs Pillow.
"""
import argparse
from pathlib import Path

from PIL import Image

REPO = Path(__file__).resolve().parents[2]
TEXTURES = REPO / "src/client/resources/assets/dofuscraft/textures"
PIECES = ["hat", "cape", "amulet", "ring", "belt", "sandals"]


def rgb(value):
    return tuple(int(value[i:i + 2], 16) for i in (1, 3, 5))


# from the lightest tint to the darkest shade
RAMPS = {name: [rgb(c) for c in colors] for name, colors in {
    "blue": ["#d2e1ed", "#bed4e4", "#a4c1d7", "#83a8c6", "#4579b0", "#3f6fa2", "#396391", "#284667"],
    "red": ["#f6aaa4", "#f6aaa4", "#f18b83", "#e24139", "#ea0f0b", "#d60e0a", "#c30c09", "#880906"],
    "yellow": ["#fbf8c8", "#f9f5b1", "#f6f094", "#f1e971", "#e8dc5b", "#e3d53b", "#e0d129", "#b3a619"],
    "green": ["#ebf1b5", "#e1ea98", "#d4e075", "#c1d24f", "#9ebf15", "#97b814", "#88a512", "#5b6e0c"],
    "purple": ["#ecdff6", "#dcc6ef", "#cbaae8", "#b88ae0", "#9b5bd1", "#8e4fc2", "#8045b0", "#55297e"],
    "pink": ["#fde5f0", "#fbd3e6", "#f9bcd9", "#f6a3cb", "#f27fb9", "#e870ae", "#dc62a2", "#a63d75"],
}.items()}
NEW_COLORS = ["purple", "pink"]


def recolor(source, source_color, color, out, force, made):
    if out.exists() and not force:
        return
    mapping = {}
    for shade, target in zip(RAMPS[source_color], RAMPS[color]):
        mapping.setdefault(shade, target)
    image = Image.open(source).convert("RGBA")
    pixels = image.load()
    for y in range(image.height):
        for x in range(image.width):
            r, g, b, a = pixels[x, y]
            if a and (r, g, b) in mapping:
                pixels[x, y] = mapping[(r, g, b)] + (a,)
    out.parent.mkdir(parents=True, exist_ok=True)
    image.save(out)
    made.append(out)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--force", action="store_true")
    parser.add_argument("--preview")
    args = parser.parse_args()
    made = []
    for color in NEW_COLORS:
        for piece in PIECES:
            for folder in ("item/equipment", "entity/equipment"):
                recolor(TEXTURES / folder / f"blue_piwi_{piece}.png", "blue", color, TEXTURES / folder / f"{color}_piwi_{piece}.png",
                        args.force, made)
        recolor(TEXTURES / "item/drop/blue_piwi_feather.png", "blue", color, TEXTURES / f"item/drop/{color}_piwi_feather.png",
                args.force, made)
    for color in RAMPS:
        recolor(TEXTURES / "entity/mob/piwi/blue_piwi.png", "blue", color, TEXTURES / f"entity/mob/piwi/{color}_piwi.png",
                args.force, made)
        recolor(TEXTURES / "entity/equipment/red_piwi_ring_slim.png", "red", color,
                TEXTURES / f"entity/equipment/{color}_piwi_ring_slim.png", args.force, made)
    for path in made:
        print("wrote", path.relative_to(REPO))

    if args.preview:
        # every color in a row: its icons, then the piwi
        scale = 6
        names = [f"item/equipment/{{}}_piwi_{piece}.png" for piece in PIECES] + ["item/drop/{}_piwi_feather.png",
                                                                               "entity/mob/piwi/{}_piwi.png"]
        sheet = Image.new("RGBA", (len(names) * 36 * scale // 2, len(RAMPS) * 36 * scale // 2), (46, 52, 64, 255))
        for row, color in enumerate(RAMPS):
            for column, name in enumerate(names):
                image = Image.open(TEXTURES / name.format(color)).convert("RGBA")
                size = 16 * scale if image.width == 16 else 32 * scale // 2
                image = image.resize((size, size * image.height // image.width), Image.NEAREST)
                sheet.alpha_composite(image, (column * 18 * scale + 4, row * 18 * scale + 4))
        sheet.save(args.preview)


if __name__ == "__main__":
    main()
