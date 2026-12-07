"""
Textures of the woods of Dofus (com.dofuscraft.wood.DofusWood), the ash (Frêne, the common wood of Dofus as the oak
is Minecraft's: the oak's textures, a little paler) and the chestnut (Châtaignier: warm brown wood, dark bark with deep
twisting furrows).

- The ash: every texture is the oak's, a little less saturated and lighter (the bark barely).
- The chestnut, drawn here, 16x16: planks, log (bark), log_top, stripped log and top. Recolored from a texture of the
  spruce whose layout the models need (door, trapdoor, signs, shelf, boats, the sign editing screens, the item icons):
  only its shape and shading are kept, each pixel taking the tone of the wood at the rank of its brightness. Its grey
  pixels (chains, iron) stay grey.
- Drawn for both: the leaves (grey, colored in game by DofusWoodRendering, with the mipmap strategy of the oak leaves).
- Not here: the saplings (tools/textures/gobball_set.py).

Writes into src/client/resources/assets/dofuscraft/textures, without replacing a texture that exists (unless --force):
block/<wood>_planks, _log, _log_top, stripped_<wood>_log, stripped_<wood>_log_top, <wood>_leaves (+ .mcmeta),
<wood>_door_top, _door_bottom, _trapdoor, _sign, _hanging_sign, _shelf; item/<wood>_door, _sign, _hanging_sign, _boat,
_chest_boat; entity/boat/<wood>, entity/chest_boat/<wood>; gui/signs/<wood>, gui/hanging_signs/<wood>.

Run with: python tools/textures/woods.py [--force] [--preview <file>]. Needs Pillow and the textures of Minecraft
26.3 (--minecraft <assets/minecraft/textures>, extracted from the client jar).
Change the palettes or the drawings and run it again with --force.
"""
import argparse
import colorsys
import json
import random
from pathlib import Path

from PIL import Image

TEXTURES = Path(__file__).resolve().parents[2] / "src/client/resources/assets/dofuscraft/textures"


def rgb(value):
    return tuple(int(value[i:i + 2], 16) for i in (1, 3, 5))


def ramp(*colors):
    return [rgb(c) for c in colors]


# each ramp goes from the shade to the light
WOODS = {
    "ash": {
        "minecraft": "oak",
        # the textures of the oak as they are, but (saturation, brightness) multiplied by these
        "like": {"wood": (0.85, 1.07), "bark": (0.92, 1.03)},
        "seed": 3,
    },
    "chestnut": {
        "minecraft": "spruce",
        "planks": ramp("#3e2615", "#4a2e1a", "#613d23", "#7a4f2e", "#93633c", "#a8774a"),
        "stripped": ramp("#6b4428", "#855533", "#9e6740", "#b57b4f", "#c99160"),
        "bark": ramp("#211912", "#2e241d", "#3d3027", "#4d3e32", "#5e4d3f", "#73604d"),
        "seed": 7,
    },
}
# the leaves, grey as those of Minecraft (brightness 100 to 190)
LEAF_GREYS = ramp("#545454", "#6c6c6c", "#858585", "#a0a0a0", "#b9b9b9")


def tone(palette, index):
    return palette[max(0, min(len(palette) - 1, index))]


def planks(palette, seed, contrast):
    """4 boards of 4 rows, ends of boards at different places, a dark gap under each, grain along them."""
    rng = random.Random(seed)
    image = Image.new("RGB", (16, 16))
    middle = len(palette) // 2
    for board in range(4):
        base = middle + rng.choice([-1, 0, 0, 1])
        seam = rng.randrange(16)
        # streaks of grain: (row, start, length, shift)
        streaks = [(rng.randrange(3), rng.randrange(16), rng.randint(3, 7), rng.choice([-contrast, contrast]))
                   for _ in range(3)]
        for dy in range(4):
            for x in range(16):
                index = base
                if dy == 0:
                    index += 1 if rng.random() < 0.5 else 0  # lit edge
                if dy == 3:
                    index = 0 if rng.random() < 0.7 else 1  # the gap with the next board
                else:
                    for row, start, length, shift in streaks:
                        if row == dy and (x - start) % 16 < length:
                            index += shift
                    if rng.random() < 0.12:
                        index += rng.choice([-1, 1])
                if x == seam and dy < 3:
                    index = 1  # the end of a board
                image.putpixel((x, board * 4 + dy), tone(palette, index))
    return image


def bark_chestnut(palette, seed):
    """Deep furrows twisting slowly round the trunk, thick ridges between them."""
    rng = random.Random(seed)
    image = Image.new("RGB", (16, 16))
    for y in range(16):
        for x in range(16):
            a = (x + y // 4) % 4
            if a == 0:
                index = 0 if rng.random() < 0.75 else 1
            elif a == 1:
                index = 4 + (rng.random() < 0.25)  # lit edge of a ridge
            else:
                index = 3 - (a == 3) + rng.choice([-1, 0, 0, 0, 1])
            image.putpixel((x, y), tone(palette, index))
    return image


def stripped(palette, seed):
    """Wood without its bark: grain along the trunk."""
    rng = random.Random(seed)
    image = Image.new("RGB", (16, 16))
    middle = len(palette) // 2
    columns = [middle + rng.choice([-1, 0, 0, 1]) for _ in range(16)]
    for x in range(16):
        for y in range(16):
            index = columns[x]
            if rng.random() < 0.15:
                index += rng.choice([-1, 1])
            image.putpixel((x, y), tone(palette, index))
    # a few long streaks
    for _ in range(4):
        x, start, length = rng.randrange(16), rng.randrange(16), rng.randint(4, 9)
        for dy in range(length):
            image.putpixel((x, (start + dy) % 16), tone(palette, columns[x] - 1))
    return image


def log_top(border, rings, seed):
    """The cut of a log: its bark (or outer wood) round the edge, rings inside, the heart at the center."""
    rng = random.Random(seed)
    image = Image.new("RGB", (16, 16))
    middle = len(rings) // 2
    for y in range(16):
        for x in range(16):
            dx, dy = abs(x - 7.5), abs(y - 7.5)
            if max(dx, dy) > 6.5:
                index = len(border) // 2 + rng.choice([-1, 0, 0, 1])
                image.putpixel((x, y), tone(border, index))
                continue
            distance = 0.55 * max(dx, dy) + 0.45 * (dx * dx + dy * dy) ** 0.5
            ring = int(distance + rng.uniform(-0.2, 0.2))
            index = middle + (1 if ring % 2 else 0)
            if ring in (2, 5):
                index = middle - 1  # the marked rings
            if distance < 1:
                index = middle - 2  # the heart
            if max(dx, dy) > 5.5:
                index -= 1  # the sapwood, just under the bark
            image.putpixel((x, y), tone(rings, index))
    return image


def leaves(seed, leaf_length):
    """Leaves in grey over the shade inside the foliage, through which one sees in places."""
    rng = random.Random(seed)
    image = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    covered = [[False] * 16 for _ in range(16)]
    for y in range(16):
        for x in range(16):
            if rng.random() < 0.55:
                image.putpixel((x, y), tone(LEAF_GREYS, rng.choice([0, 1])) + (255,))
    for _ in range(22):
        x0, y0 = rng.randrange(16), rng.randrange(16)
        direction = rng.choice([(1, 0), (0, 1), (1, 1), (1, -1)])
        for step in range(leaf_length):
            x, y = (x0 + direction[0] * step) % 16, (y0 + direction[1] * step) % 16
            index = 3 if step == 0 else 2 + (rng.random() < 0.3)
            if step == leaf_length - 1:
                index = 2
            image.putpixel((x, y), tone(LEAF_GREYS, index) + (255,))
            covered[y][x] = True
        # the vein side, in the shade
        x, y = (x0 + direction[1]) % 16, (y0 + direction[0]) % 16
        if not covered[y][x]:
            image.putpixel((x, y), tone(LEAF_GREYS, 1) + (255,))
    # a few highlights
    for _ in range(8):
        x, y = rng.randrange(16), rng.randrange(16)
        if image.getpixel((x, y))[3]:
            image.putpixel((x, y), tone(LEAF_GREYS, 4) + (255,))
    return image


def recolor(source, palette):
    """The shape and shading of a texture of Minecraft in the tones of a palette: each wood pixel takes the tone at the
    rank of its brightness among the others; grey pixels (chains, iron) and transparent ones stay as they are."""
    image = source.convert("RGBA")
    pixels = image.load()
    wood = []
    for y in range(image.height):
        for x in range(image.width):
            r, g, b, a = pixels[x, y]
            if a == 0:
                continue
            _, saturation, value = colorsys.rgb_to_hsv(r / 255, g / 255, b / 255)
            if saturation < 0.18 and value > 0.1:
                continue  # metal
            wood.append((0.299 * r + 0.587 * g + 0.114 * b, x, y))
    wood.sort()
    for rank, (_, x, y) in enumerate(wood):
        index = min(len(palette) - 1, rank * len(palette) // len(wood))
        pixels[x, y] = palette[index] + (pixels[x, y][3],)
    return image


def retouch(source, saturation, brightness):
    """A texture of Minecraft with its saturation and brightness multiplied, transparency kept."""
    image = source.convert("RGBA")
    pixels = image.load()
    for y in range(image.height):
        for x in range(image.width):
            r, g, b, a = pixels[x, y]
            h, s, v = colorsys.rgb_to_hsv(r / 255, g / 255, b / 255)
            r, g, b = colorsys.hsv_to_rgb(h, min(1.0, s * saturation), min(1.0, v * brightness))
            pixels[x, y] = (round(r * 255), round(g * 255), round(b * 255), a)
    return image


def textures(name, wood, minecraft_textures):
    seed = wood["seed"]
    vanilla = wood["minecraft"]
    made = {f"block/{name}_leaves": leaves(seed, 3 if name == "ash" else 5)}
    drawn = {
        # the new texture: the texture of Minecraft it is like, and which part of the tree
        f"block/{name}_planks": (f"block/{vanilla}_planks", "wood"),
        f"block/{name}_log": (f"block/{vanilla}_log", "bark"),
        f"block/{name}_log_top": (f"block/{vanilla}_log_top", "wood"),
        f"block/stripped_{name}_log": (f"block/stripped_{vanilla}_log", "wood"),
        f"block/stripped_{name}_log_top": (f"block/stripped_{vanilla}_log_top", "wood"),
    }
    if "like" not in wood:
        made.update({
            f"block/{name}_planks": planks(wood["planks"], seed, 2),
            f"block/{name}_log": bark_chestnut(wood["bark"], seed),
            f"block/{name}_log_top": log_top(wood["bark"], wood["planks"], seed),
            f"block/stripped_{name}_log": stripped(wood["stripped"], seed),
            f"block/stripped_{name}_log_top": log_top(wood["stripped"], wood["planks"], seed + 1),
        })
    recolored = {
        # the new texture: the texture of Minecraft, the palette
        f"block/{name}_door_top": (f"block/{vanilla}_door_top", "planks"),
        f"block/{name}_door_bottom": (f"block/{vanilla}_door_bottom", "planks"),
        f"block/{name}_trapdoor": (f"block/{vanilla}_trapdoor", "planks"),
        f"block/{name}_sign": (f"block/{vanilla}_sign", "planks"),
        f"block/{name}_hanging_sign": (f"block/{vanilla}_hanging_sign", "stripped"),
        f"block/{name}_shelf": (f"block/{vanilla}_shelf", "planks"),
        f"item/{name}_door": (f"item/{vanilla}_door", "planks"),
        f"item/{name}_sign": (f"item/{vanilla}_sign", "planks"),
        f"item/{name}_hanging_sign": (f"item/{vanilla}_hanging_sign", "stripped"),
        f"item/{name}_boat": (f"item/{vanilla}_boat", "planks"),
        f"item/{name}_chest_boat": (f"item/{vanilla}_chest_boat", "planks"),
        f"entity/boat/{name}": (f"entity/boat/{vanilla}", "planks"),
        f"entity/chest_boat/{name}": (f"entity/chest_boat/{vanilla}", "planks"),
        f"gui/signs/{name}": (f"gui/signs/{vanilla}", "planks"),
        f"gui/hanging_signs/{name}": (f"gui/hanging_signs/{vanilla}", "stripped"),
    }
    if "like" in wood:
        # all of them the textures of Minecraft, retouched
        for path, (source, part) in drawn.items():
            made[path] = retouch(Image.open(minecraft_textures / f"{source}.png"), *wood["like"][part])
        for path, (source, _) in recolored.items():
            made[path] = retouch(Image.open(minecraft_textures / f"{source}.png"), *wood["like"]["wood"])
    else:
        for path, (source, palette) in recolored.items():
            made[path] = recolor(Image.open(minecraft_textures / f"{source}.png"), wood[palette])
    return made


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--force", action="store_true", help="replace the textures that exist")
    parser.add_argument("--preview", help="also write all the textures side by side, 4 times bigger, in this file")
    parser.add_argument("--minecraft", required=True, type=Path,
                        help="the textures of Minecraft 26.3: assets/minecraft/textures of the client jar")
    args = parser.parse_args()
    mcmeta = json.loads((args.minecraft / "block/oak_leaves.png.mcmeta").read_text())

    previews = []
    for name, wood in WOODS.items():
        for path, image in textures(name, wood, args.minecraft).items():
            target = TEXTURES / f"{path}.png"
            previews.append(image)
            if target.exists() and not args.force:
                print("kept", target.relative_to(TEXTURES))
                continue
            target.parent.mkdir(parents=True, exist_ok=True)
            image.save(target)
            print("wrote", target.relative_to(TEXTURES))
        leaves_meta = TEXTURES / f"block/{name}_leaves.png.mcmeta"
        if args.force or not leaves_meta.exists():
            leaves_meta.write_text(json.dumps(mcmeta, indent=2) + "\n")

    if args.preview:
        scale, gap = 4, 8
        width = sum(image.width * scale + gap for image in previews[:len(previews) // 2])
        height = 2 * (max(image.height for image in previews) * scale + gap)
        sheet = Image.new("RGBA", (width, height), (40, 44, 52, 255))
        half = len(previews) // 2
        for row in range(2):
            x = 0
            for image in previews[row * half:(row + 1) * half]:
                big = image.convert("RGBA").resize((image.width * scale, image.height * scale), Image.NEAREST)
                sheet.alpha_composite(big, (x, row * height // 2))
                x += big.width + gap
        sheet.save(args.preview)


if __name__ == "__main__":
    main()
