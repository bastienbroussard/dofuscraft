"""
The icon of the reset of the characteristics panel: the one of Dofus 3's reset button (btnIcon_reset, in
uidarkstone_assets_all.bundle, exported with dofus-tools/d3_extract/export_sprites.py), white like the "+" beside it
instead of dark on a green button, without its shadow.

Writes textures/gui/reset.png, 28 x 28: drawn on 7 x 7 of the GUI, one texel per pixel at the GUI scale 4, the arrow
as big as the cross of a "+" (5 x 5).

Run with: python tools/textures/reset_icon.py <btnIcon_reset.png> [--preview <file>]. Needs Pillow.
"""
import argparse
from pathlib import Path

from PIL import Image

REPO = Path(__file__).resolve().parents[2]
OUTPUT = REPO / "src/client/resources/assets/dofuscraft/textures/gui/reset.png"
SIZE = 28
# the arrow, in texels: 5 pixels of the GUI
GLYPH = 20
# below this opacity it is the shadow under the arrow
SHADOW = 100


def icon(source):
    image = Image.open(source).convert("RGBA")
    alpha = image.getchannel("A").point(lambda a: 0 if a <= SHADOW else round((a - SHADOW) * 255 / (255 - SHADOW)))
    alpha = alpha.crop(alpha.getbbox())
    scale = GLYPH / max(alpha.size)
    alpha = alpha.resize((round(alpha.width * scale), round(alpha.height * scale)), Image.LANCZOS)
    glyph = Image.new("RGBA", alpha.size, (255, 255, 255, 0))
    glyph.putalpha(alpha)
    result = Image.new("RGBA", (SIZE, SIZE), (255, 255, 255, 0))
    result.paste(glyph, ((SIZE - glyph.width) // 2, (SIZE - glyph.height) // 2))
    return result


def preview(result, file):
    """The button as in the panel (its background, at the GUI scale 4), beside a "+", 4 times bigger."""
    block = (0x3D, 0x40, 0x5C, 255)
    board = Image.new("RGBA", (SIZE * 2 + 8, SIZE), (0x1B, 0x1D, 0x32, 255))
    plus = Image.new("RGBA", (SIZE, SIZE), block)
    for i in range(4, 24):
        for j in range(12, 16):
            plus.putpixel((i, j), (255, 255, 255, 255))
            plus.putpixel((j, i), (255, 255, 255, 255))
    board.paste(plus, (0, 0))
    button = Image.new("RGBA", (SIZE, SIZE), block)
    button.alpha_composite(result)
    board.paste(button, (SIZE + 8, 0))
    board.resize((board.width * 4, board.height * 4), Image.NEAREST).save(file)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("source")
    parser.add_argument("--preview")
    args = parser.parse_args()
    result = icon(args.source)
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    result.save(OUTPUT)
    print("wrote", OUTPUT.relative_to(REPO))
    if args.preview:
        preview(result, args.preview)


if __name__ == "__main__":
    main()
