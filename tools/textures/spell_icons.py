"""
Pixel art icons of the spell items, after the official Dofus 3 icons (Content/Picto/Spells/spell_assets_2x.bundle),
in the style of textures/item/spell/hand.png: the frame and the disc of that icon, the symbol of the spell on it.

Run with: python tools/textures/spell_icons.py (needs Pillow). Change the grids or the colors and run it again.
"""
from pathlib import Path

from PIL import Image

OUTPUT = Path(__file__).resolve().parents[2] / "src/client/resources/assets/dofuscraft/textures/item/spell"

# frame and disc of hand.png: a border, b c frame, d rim in shadow, e g i disc from the lit side to the pale side,
# h lit rim
FRAME = [
    ".aaaaaaaaaaaaaa.",
    "abbbccddddccbbba",
    "abccddeeeedfccba",
    "abcdeeeeeeeedcba",
    "acdeeeeeeeeeedca",
    "acdeegggeeeeedca",
    "adggggggggeeeeda",
    "adgggggggggeeeda",
    "ahiigggggggeeeha",
    "ahiiiiggggggeeha",
    "achiiiiiggggghca",
    "achiiiiiiiiiihca",
    "abchiiiiiiiihcba",
    "abcchhiiiihhccba",
    "abbbcchhhhccbbba",
    ".aaaaaaaaaaaaaa.",
]

# Flèche de Recul: an arrow hitting a figure, which slides back (S figure, T its shaded side, A arrow, F its feathers,
# M lines of its slide). Centered on the disc like the needle of hand.png, the arrow one pixel longer to its left:
# shorter, its head reads as a cross.
RETREAT_ARROW = [
    "................",
    "................",
    "................",
    "................",
    "..........ST....",
    "..........ST....",
    "......MM........",
    ".....A...SSST...",
    "..F..AA..SSST...",
    "..AAAAAA.SSST...",
    "..F..AA..SSST...",
    ".....A...S..T...",
    "......MM........",
    "................",
    "................",
    "................",
]

# Flèche Cinglante: an arrow hitting a leg at its ankle, sparks flying (S leg, T its shaded side, B the boot, A arrow,
# F its feathers, Z sparks): the leg of the Dofus icon, the movement points it takes away.
LASHING_ARROW = [
    "................",
    "................",
    "................",
    "...F......ST....",
    "...AF.....ST....",
    "..FFA....ST.....",
    ".....A...ST.....",
    "......A..ST.....",
    ".......AAST.....",
    "...Z..AAAST.....",
    "..Z.Z..BBBT.....",
    "...Z.BBBBBB.....",
    "................",
    "................",
    "................",
    "................",
]

# the fire palette of hand.png turned to the green of the Air spells: same values, a frame of one saturated color
# barely darker on its border, a soft gradient on the disc from mint to cream, the symbol in the colors of the frame
GREEN = {
    "a": "#4e8510", "b": "#59990f", "c": "#62a811", "d": "#2a5404", "f": "#2b5704",
    "e": "#bbf5a6", "g": "#d2f7b2", "i": "#f1fac3", "h": "#c1eb83",
    "S": "#62a811", "T": "#59990f", "A": "#2a5404", "F": "#4e8510", "M": "#a0d36a", "B": "#2a5404", "Z": "#4e8510",
}


def rgb(value):
    return tuple(int(value[i:i + 2], 16) for i in (1, 3, 5)) + (255,)


def icon(symbol, palette):
    assert all(len(row) == 16 for row in FRAME + symbol) and len(FRAME) == len(symbol) == 16
    image = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    for y in range(16):
        for x in range(16):
            key = symbol[y][x] if symbol[y][x] != "." else FRAME[y][x]
            if key != ".":
                image.putpixel((x, y), rgb(palette[key]))
    return image


if __name__ == "__main__":
    OUTPUT.mkdir(parents=True, exist_ok=True)
    # retreat_arrow.png was retouched by hand after being drawn from RETREAT_ARROW: not written again
    for name, symbol in {"lashing_arrow": LASHING_ARROW}.items():
        icon(symbol, GREEN).save(OUTPUT / f"{name}.png")
        print("wrote", OUTPUT / f"{name}.png")
