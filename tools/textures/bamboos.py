"""
The textures of the dark and holy bamboos of Dofus (Bambou Sombre, Bambou Sacré; tools/blocks/bamboos.py): those of
Minecraft's bamboo, each of their pixels in the tones of the bamboo of Dofus after the part of the bamboo it shows,
found by its hue (and the texture):
- the stalk (green: the stalk, the outside of the blocks, the poles of the rafts): dark red for the dark bamboo, cream
  for the holy one, as their trees in Dofus 3;
- the leaves (green, in the textures of the leaves and of the shoot): orange, light green;
- the wood (yellow: the planks, the inside of the blocks, all made of planks): after the colors of the icons of their
  wood in Dofus 3, olive brown and gold (amber, apart from the lemon yellow of Minecraft's bamboo);
- the rest (the chains, the chest of the chest raft, the sheath of the shoot) as it is.
A pixel takes the tone of the palette at its brightness among those of its part in all the textures of the bamboo, so a
color is the same from one texture to the other. The list of the trees of Dofus and their look:
dofus-tools/ressources/bois.

Run with: python tools/textures/bamboos.py --minecraft <assets/minecraft/textures of the client jar 26.3>
[--preview file.png]. Needs Pillow.
"""
import argparse
import colorsys
from pathlib import Path

from PIL import Image

TEXTURES = Path(__file__).resolve().parents[2] / "src/client/resources/assets/dofuscraft/textures"


def ramp(*colors):
    return [tuple(int(color[i:i + 2], 16) for i in (1, 3, 5)) for color in colors]


BAMBOOS = {
    "dark_bamboo": {
        "stalk": ramp("#2a0806", "#4a0f0b", "#6a1812", "#87241a", "#a33626", "#b84a34"),
        "leaves": ramp("#7a2208", "#a8380c", "#cc5414", "#e8762a", "#f4a04c", "#fac27a"),
        "wood": ramp("#2e2410", "#42341a", "#584622", "#6e582c", "#846c36", "#9a8044"),
    },
    "holy_bamboo": {
        "stalk": ramp("#8c8458", "#aaa274", "#c4bd90", "#d8d2a8", "#e8e3c0", "#f4f0d8"),
        "leaves": ramp("#4a7a18", "#66961f", "#84b02c", "#a2c840", "#c0dc62", "#dcee92"),
        "wood": ramp("#7a5208", "#9c6c0e", "#bc8818", "#d6a428", "#e8bc40", "#f4d464"),
    },
}
# the textures of the bamboo (paths under textures/, "bamboo" in their name becoming the bamboo's)
SOURCES = [
    "block/bamboo_block", "block/bamboo_block_top", "block/stripped_bamboo_block", "block/stripped_bamboo_block_top",
    "block/bamboo_door_bottom", "block/bamboo_door_top", "block/bamboo_fence", "block/bamboo_fence_gate",
    "block/bamboo_fence_gate_particle", "block/bamboo_fence_particle", "block/bamboo_hanging_sign",
    "block/bamboo_large_leaves", "block/bamboo_small_leaves", "block/bamboo_singleleaf", "block/bamboo_stage0",
    "block/bamboo_stalk", "block/bamboo_mosaic", "block/bamboo_planks", "block/bamboo_shelf", "block/bamboo_sign",
    "block/bamboo_trapdoor", "entity/boat/bamboo", "entity/chest_boat/bamboo", "gui/hanging_signs/bamboo",
    "gui/signs/bamboo", "item/bamboo", "item/bamboo_chest_raft", "item/bamboo_door", "item/bamboo_hanging_sign",
    "item/bamboo_raft", "item/bamboo_sign",
]
LEAFY = {"block/bamboo_large_leaves", "block/bamboo_small_leaves", "block/bamboo_singleleaf", "block/bamboo_stage0"}


def brightness(r, g, b):
    return 0.299 * r + 0.587 * g + 0.114 * b


def part(source, r, g, b):
    """The part of the bamboo a pixel shows: stalk, leaves, wood, or None (kept)."""
    hue, saturation, _ = colorsys.rgb_to_hsv(r / 255, g / 255, b / 255)
    hue *= 360
    if saturation < 0.15 or hue < 35 or hue > 180:
        return None  # chains, the chest, the sheath of the shoot
    if hue < 60:
        return "wood"
    return "leaves" if source in LEAFY else "stalk"


def ranges(images):
    """The brightness of each part, from its darkest to its lightest (2nd and 98th percentiles), in all the textures."""
    values = {"stalk": [], "leaves": [], "wood": []}
    for source, image in images.items():
        for r, g, b, a in image.getdata():
            if a and (kind := part(source, r, g, b)):
                values[kind].append(brightness(r, g, b))
    found = {}
    for kind, seen in values.items():
        seen.sort()
        found[kind] = (seen[len(seen) * 2 // 100], seen[len(seen) * 98 // 100])
    return found


def tone(palette, t):
    """The color at t (0 to 1) along a palette, between its tones."""
    t = min(1.0, max(0.0, t)) * (len(palette) - 1)
    low = int(t)
    high = min(low + 1, len(palette) - 1)
    f = t - low
    return tuple(round(palette[low][i] * (1 - f) + palette[high][i] * f) for i in range(3))


def recolor(source, image, bamboo, found):
    image = image.copy()
    pixels = image.load()
    for y in range(image.height):
        for x in range(image.width):
            r, g, b, a = pixels[x, y]
            kind = a and part(source, r, g, b)
            if kind:
                low, high = found[kind]
                pixels[x, y] = tone(bamboo[kind], (brightness(r, g, b) - low) / (high - low)) + (a,)
    return image


def preview(rows, path):
    scale, gap = 3, 6
    cells = [[image.resize((image.width * scale, image.height * scale), Image.NEAREST) for image in row]
             for row in rows]
    width = max(sum(i.width + gap for i in row) for row in cells)
    heights = [max(i.height for i in row) + gap for row in cells]
    sheet = Image.new("RGBA", (width, sum(heights)), (40, 44, 52, 255))
    y = 0
    for row, height in zip(cells, heights):
        x = 0
        for image in row:
            sheet.alpha_composite(image, (x, y))
            x += image.width + gap
        y += height
    sheet.save(path)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--minecraft", required=True, type=Path,
                        help="the textures of Minecraft 26.3: assets/minecraft/textures of the client jar")
    parser.add_argument("--preview", help="also write the textures of each bamboo side by side in this file")
    args = parser.parse_args()
    images = {source: Image.open(args.minecraft / f"{source}.png").convert("RGBA") for source in SOURCES}
    found = ranges(images)
    rows = [list(images.values())]
    for name, bamboo in BAMBOOS.items():
        row = []
        for source, image in images.items():
            made = recolor(source, image, bamboo, found)
            target = TEXTURES / f"{source.replace('bamboo', name, 1)}.png"
            target.parent.mkdir(parents=True, exist_ok=True)
            made.save(target)
            row.append(made)
        rows.append(row)
        print("wrote the", len(row), "textures of", name)
    if args.preview:
        preview(rows, args.preview)


if __name__ == "__main__":
    main()
