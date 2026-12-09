"""
Textures of the woods of Dofus (com.dofuscraft.wood.DofusWood): the 17 trees of the Bûcheron of Dofus, Frêne (level 1)
to Tremble and Aquajou (200), their colors taken from the icon of their wood and the look of their tree in Dofus 3
(dofus-tools/ressources/bois: planche_arbres.png, icones/). The bamboos are in tools/textures/bamboos.py.

- The ash: every texture is the oak's, a little less saturated and lighter (the bark barely).
- The others, drawn here, 16x16: planks, log (bark), log_top, stripped log and top, each bark in the style of its tree
  (deep furrows, twisting strands, scales, smooth with lenticels, white with dark marks, flutes, segments, coral pores,
  moss). Recolored from a texture of Minecraft whose layout the models need (door, trapdoor, signs, shelf, boats, the
  sign editing screens, the item icons): only its shape and shading are kept, each pixel taking the tone of the wood at
  the rank of its brightness. Its grey pixels (chains, iron) stay grey.
- The leaves: grey and colored in game by DofusWoodRendering (with the mipmap strategy of the oak leaves), or drawn in
  their colors when the tree has several (maple, cherry, hazel, oliviolet, kaliptus, mahaquany) and left white in game.
- The saplings of the new woods (those of the ash and chestnut are drawn by tools/textures/gobball_set.py).

Writes into src/client/resources/assets/dofuscraft/textures, without replacing a texture that exists (unless --force):
block/<wood>_planks, _log, _log_top, stripped_<wood>_log, stripped_<wood>_log_top, <wood>_leaves (+ .mcmeta),
<wood>_sapling, <wood>_door_top, _door_bottom, _trapdoor, _sign, _hanging_sign, _shelf; item/<wood>_door, _sign,
_hanging_sign, _boat, _chest_boat; entity/boat/<wood>, entity/chest_boat/<wood>; gui/signs/<wood>,
gui/hanging_signs/<wood>.

Run with: python tools/textures/woods.py --minecraft <textures> [--only ash,walnut] [--force] [--preview <file>].
Needs Pillow and the textures of Minecraft 26.3 (assets/minecraft/textures, extracted from the client jar).
Change the palettes or the drawings and run it again with --force.
"""
import argparse
import colorsys
import importlib.util
import json
import math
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
    # Noyer: warm reddish brown wood, dark bark in long furrows; slender tree, bright green leaves
    "walnut": {
        "minecraft": "dark_oak",
        "planks": ramp("#4a2a12", "#64391a", "#7e4b25", "#985f31", "#b0763f", "#c58e55"),
        "stripped": ramp("#6d4426", "#85552f", "#9c683b", "#b27c49", "#c4925c"),
        "bark": ramp("#24140a", "#321c0e", "#432714", "#55331b", "#683f22", "#7a4f2e"),
        "bark_style": ("furrowed", {"period": 4}),
        "leaves": {"length": 4},
        "sapling": ("broad", {"accent": "#6b4a2a"}),
        "seed": 11,
    },
    # Chêne: golden wood, olive-brown trunk, olive leaves and acorns
    "oak": {
        "minecraft": "jungle",
        "planks": ramp("#6e4c18", "#8a6222", "#a67a30", "#be9040", "#d2a652", "#e0bd72"),
        "stripped": ramp("#a37a35", "#b98d44", "#cca055", "#dbb268", "#e6c47e"),
        "bark": ramp("#2c2410", "#3c3216", "#4f421e", "#625427", "#766731", "#8a7a3e"),
        "bark_style": ("furrowed", {"period": 8}),
        "leaves": {"length": 3},
        "sapling": ("broad", {"accent": "#8a6a2a", "flip": True}),
        "seed": 13,
    },
    # Bombu: pale olive wood, dark olive bark in thin strands; thin trunk hung with vines
    "bombu": {
        "minecraft": "mangrove",
        "planks": ramp("#5a4824", "#6f5a2c", "#857036", "#9c8642", "#b29c52", "#c4b068"),
        "stripped": ramp("#8a7640", "#a08a4c", "#b49e5a", "#c6b16a", "#d4c27e"),
        "bark": ramp("#1b1d0a", "#262a0f", "#333915", "#41491b", "#505922", "#626b2c"),
        "bark_style": ("furrowed", {"period": 4}),
        "leaves": {"length": 3},
        "sapling": ("vine", {}),
        "seed": 17,
    },
    # Érable: orange-red wood and bark, leaves orange, red and yellow
    "maple": {
        "minecraft": "crimson",
        "boat": "oak",
        "planks": ramp("#5e220c", "#7a3010", "#963f16", "#b0521e", "#c46a2c", "#d38646"),
        "stripped": ramp("#a2481a", "#b85a24", "#c96e32", "#d78444", "#e09a5c"),
        "bark": ramp("#2a0e06", "#3c150a", "#50200f", "#622b16", "#74391f", "#86482a"),
        "bark_style": ("furrowed", {"period": 3, "twist": 8}),
        "leaves": {"length": 3, "colors": [
            ramp("#7a2e08", "#a8450e", "#cc6418", "#e2862a", "#f0a848"),
            ramp("#5a0c06", "#7e140c", "#a42416", "#c23a22", "#d8583a"),
            ramp("#7a5a10", "#a07c18", "#c49e24", "#dcbc3c", "#ecd462")]},
        "sapling": ("palmate", {}),
        "seed": 19,
    },
    # Oliviolet: olive wood, purple-grey twisting trunk, lavender and blue leaves, orange fruits
    "oliviolet": {
        "minecraft": "acacia",
        "planks": ramp("#45452a", "#585834", "#6c6c3e", "#82824c", "#97975c", "#abab70"),
        "stripped": ramp("#74744a", "#8a8a58", "#9f9f68", "#b2b27a", "#c3c38e"),
        "bark": ramp("#241b28", "#33273a", "#44344c", "#56445e", "#69566f", "#7d6a82"),
        "bark_style": ("furrowed", {"period": 5, "twist": 3}),
        "leaves": {"length": 3, "colors": [
            ramp("#3a2c5c", "#52417c", "#6a5a9c", "#8676b8", "#a496d0"),
            ramp("#3a2c5c", "#52417c", "#6a5a9c", "#8676b8", "#a496d0"),
            ramp("#2c4a5a", "#3c6274", "#4e7a8e", "#6894a6", "#86aec0")],
            "accents": [("#e08a2a", 3), ("#f0aa48", 2)]},
        "sapling": ("olive", {}),
        "seed": 23,
    },
    # Pin: grey-tan wood, almost black scaly bark, dark blue-green needles
    "pine": {
        "minecraft": "spruce",
        "planks": ramp("#4e4130", "#605040", "#73624d", "#85735a", "#988768", "#ab9a7c"),
        "stripped": ramp("#7a6a52", "#8e7d62", "#a19072", "#b2a284", "#c2b396"),
        "bark": ramp("#121009", "#1b170f", "#252015", "#302a1c", "#3c3524", "#4a422e"),
        "bark_style": ("scaly", {}),
        "leaves": {"length": 2, "strokes": 40, "density": 0.6},
        "sapling": ("conifer", {}),
        "seed": 29,
    },
    # If: pale sage wood, fluted olive-grey bark, fern-like leaves
    "yew": {
        "minecraft": "warped",
        "boat": "spruce",
        "planks": ramp("#7d8060", "#94976f", "#aaad82", "#bfc196", "#d2d3ab", "#e2e2c4"),
        "stripped": ramp("#a8ab84", "#babd96", "#cbcda8", "#d9dbba", "#e6e7cc"),
        "bark": ramp("#262819", "#353822", "#46492d", "#575b38", "#6a6e46", "#7e8256"),
        "bark_style": ("fluted", {}),
        "leaves": {"length": 4, "strokes": 28},
        "sapling": ("fern", {}),
        "seed": 31,
    },
    # Merisier: red wood, dark red bark with lenticels, pink blossoms
    "cherry": {
        "minecraft": "cherry",
        "planks": ramp("#4e0c0a", "#6a1410", "#881e16", "#a42a1e", "#bc3c2a", "#cc5640"),
        "stripped": ramp("#a02a1e", "#b43a28", "#c44c34", "#d26244", "#dc7a58"),
        "bark": ramp("#1e0606", "#2e0a08", "#40100c", "#521812", "#64221a", "#763024"),
        "bark_style": ("lenticels", {}),
        "leaves": {"length": 2, "strokes": 30, "colors": [
            ramp("#b0607a", "#c97a92", "#df98ac", "#eeb8c6", "#f8d6de"),
            ramp("#b0607a", "#c97a92", "#df98ac", "#eeb8c6", "#f8d6de"),
            ramp("#a89498", "#c0aeb2", "#d8c8cc", "#ece0e2", "#f8f0f2")]},
        "sapling": ("blossom", {}),
        "seed": 37,
    },
    # Noisetier: yellow wood, smooth brown bark with lenticels, orange and yellow leaves, hazelnuts
    "hazel": {
        "minecraft": "birch",
        "metal": 0.05,
        "planks": ramp("#6a5520", "#84692a", "#9e7f34", "#b6943e", "#c8a84c", "#d8bc66"),
        "stripped": ramp("#a88c3c", "#bca04a", "#ccb25c", "#dac270", "#e4d088"),
        "bark": ramp("#2e220c", "#3d2e12", "#4e3c18", "#5f4b20", "#705a2a", "#826b38"),
        "bark_style": ("lenticels", {}),
        "leaves": {"length": 3, "colors": [
            ramp("#7a3a0a", "#a2520e", "#c66c18", "#de8a2a", "#eca64a"),
            ramp("#8a6a14", "#b08c1e", "#cca82e", "#e0c044", "#eed468")]},
        "sapling": ("shrub", {"accent": "#c88a3a"}),
        "seed": 41,
    },
    # Ébène: almost black wood tinged with red, dark trunk, a few pale green leaves
    "ebony": {
        "minecraft": "dark_oak",
        "planks": ramp("#1c0b0b", "#281010", "#361616", "#461d1c", "#572624", "#68302d"),
        "stripped": ramp("#3e1a18", "#4e221f", "#5e2b27", "#6e3530", "#7e403a"),
        "bark": ramp("#0e0806", "#160d09", "#1f130d", "#291a12", "#342218", "#402b1f"),
        "bark_style": ("furrowed", {"period": 4}),
        "leaves": {"length": 3, "strokes": 12, "density": 0.25},
        "sapling": ("twig", {}),
        "seed": 43,
    },
    # Kaliptus: brown wood, beige trunk in segments like a bamboo, big leaves and pink flowers
    "kaliptus": {
        "minecraft": "bamboo",
        "boat": "jungle",
        "planks": ramp("#4a3008", "#5e400e", "#725214", "#88661e", "#9e7c2e", "#b29444"),
        "stripped": ramp("#8a6c28", "#a08036", "#b49446", "#c4a65a", "#d2b670"),
        "bark": ramp("#5e5236", "#766844", "#8e7f54", "#a69766", "#bcad7a", "#cec190"),
        "bark_style": ("segmented", {}),
        "leaves": {"length": 5, "strokes": 16, "colors": [
            ramp("#2a5a16", "#3a7a1e", "#4e9a2a", "#68b23c", "#86c856")],
            "accents": [("#e87aa0", 3), ("#f4a8c4", 2)]},
        "sapling": ("bigleaf", {}),
        "seed": 47,
    },
    # Charme: pink wood, a little magic; fluted grey-brown bark, small lime leaves
    "hornbeam": {
        "minecraft": "cherry",
        "planks": ramp("#5a1240", "#742052", "#8e3068", "#a8467e", "#be6094", "#d07eaa"),
        "stripped": ramp("#a24076", "#b65488", "#c86a9a", "#d682ac", "#e29cbe"),
        "bark": ramp("#2a2220", "#3a2f2b", "#4b3e38", "#5d4e46", "#6f5f55", "#827166"),
        "bark_style": ("fluted", {}),
        "leaves": {"length": 2, "strokes": 30},
        "sapling": ("broad", {"flip": True}),
        "seed": 53,
    },
    # Orme: orange-brown wood, deep dark furrows with moss; the biggest tree
    "elm": {
        "minecraft": "oak",
        "planks": ramp("#6a3c0c", "#844c12", "#9c5e18", "#b27222", "#c68834", "#d8a24c"),
        "stripped": ramp("#a8661e", "#bc7a2a", "#cc8e3a", "#daa24e", "#e4b664"),
        "bark": ramp("#24140a", "#321c0c", "#422610", "#533116", "#643e1e", "#764c28"),
        "bark_style": ("furrowed", {"period": 4, "twist": 5, "moss": ramp("#3e4610", "#525e16", "#68741e", "#7e8a2a")}),
        "leaves": {"length": 3},
        "sapling": ("broad", {}),
        "seed": 59,
    },
    # Tremble: pale cream wood, white bark with dark marks, purple leaves
    "aspen": {
        "minecraft": "birch",
        "metal": 0.05,
        "planks": ramp("#857a72", "#9a8f86", "#ada39a", "#c0b7ae", "#d2cac1", "#e2dbd3"),
        "stripped": ramp("#b8aea4", "#c8beb4", "#d6cdc4", "#e2dad2", "#ece6e0"),
        "bark": ramp("#a8a29c", "#bcb6b0", "#cec9c3", "#dedad5", "#ebe8e4"),
        "bark_style": ("birch", {"marks": ramp("#26221f", "#3a3431", "#4e4743")}),
        "leaves": {"length": 2, "strokes": 30},
        "sapling": ("aspen", {}),
        "seed": 61,
    },
    # Aquajou: a coral of the sea, peach and pink, hollow, its branches without leaves but for polyps
    "mahaquany": {
        "minecraft": "mangrove",
        "planks": ramp("#a8604e", "#c07866", "#d4907c", "#e4a690", "#efbca6", "#f8d2be"),
        "stripped": ramp("#e0a28a", "#eab49c", "#f2c6b0", "#f8d6c4", "#fde6d8"),
        "bark": ramp("#9c5a4a", "#b46e5c", "#c9846e", "#dc9a82", "#ebb098", "#f4c6b0"),
        "bark_style": ("coral", {}),
        "top": "hollow",
        "heart": ramp("#4a1018", "#6e2430", "#8b3e49"),
        "leaves": {"length": 2, "strokes": 26, "density": 0.4, "colors": [
            ramp("#b45a5a", "#d0767a", "#e6969a", "#f2b6b2", "#fad2cc")]},
        "sapling": ("coral", {}),
        "seed": 67,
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


def furrowed(palette, seed, period=4, twist=0, moss=None):
    """Furrows every period pixels, the lit edge of a ridge after each; moss in patches over it if given. The furrows go
    straight up the trunk, each bending aside by a pixel along a few rows here and there (twist 0), or are shifted one
    pixel every twist rows, twisting round the trunk (2: fast, 8: almost straight)."""
    rng = random.Random(seed)
    image = Image.new("RGB", (16, 16))
    top = len(palette) - 2
    # the rows along which each straight furrow bends aside, wrapping round so that the texture tiles
    bends = []
    for _ in range(16 // period + 1):
        start, length = rng.randrange(16), rng.choice([0, 0, 3, 4, 5])
        bends.append({(start + i) % 16 for i in range(length)})
    for y in range(16):
        for x in range(16):
            if twist:
                a = (x + y // twist) % period
            else:
                a = (x + (y in bends[x // period])) % period
            if a == 0:
                index = 0 if rng.random() < 0.75 else 1
            elif a == 1:
                index = top + (rng.random() < 0.25)  # lit edge of a ridge
            else:
                index = top - 1 - (a == period - 1) + rng.choice([-1, 0, 0, 0, 1])
            image.putpixel((x, y), tone(palette, index))
    if moss:
        patches(image, moss, rng, count=4, radius=2.2)
    return image


def patches(image, palette, rng, count, radius):
    """Round patches of a color (moss, lichen) laid over a texture, wrapping round its edges."""
    for _ in range(count):
        cx, cy = rng.uniform(0, 16), rng.uniform(0, 16)
        r = radius * rng.uniform(0.7, 1.2)
        for y in range(16):
            for x in range(16):
                dx = min(abs(x - cx), 16 - abs(x - cx))
                dy = min(abs(y - cy), 16 - abs(y - cy))
                d = (dx * dx + dy * dy) ** 0.5
                if d < r and rng.random() < 1.15 - d / r:
                    index = len(palette) - 1 - int(d / r * len(palette)) + rng.choice([-1, 0, 0])
                    image.putpixel((x, y), tone(palette, index))


def scaly(palette, seed):
    """Plates of bark in strips along the trunk, each strip cut across at its own places (so that the cracks do not
    line up): a dark crack round each plate, its top edge lit, a few flakes."""
    rng = random.Random(seed)
    image = Image.new("RGB", (16, 16))
    strips = [0]  # where each strip begins, across the trunk
    while strips[-1] + 5 < 14:
        strips.append(strips[-1] + rng.randint(3, 5))
    for i, x0 in enumerate(strips):
        x1 = strips[i + 1] if i + 1 < len(strips) else 16
        cuts = [rng.randrange(5)]  # where each plate of the strip begins, along the trunk
        while cuts[-1] + 6 < 14 + cuts[0]:
            cuts.append(cuts[-1] + rng.randint(3, 6))
        for j, y0 in enumerate(cuts):
            y1 = cuts[j + 1] if j + 1 < len(cuts) else 16 + cuts[0]
            base = len(palette) // 2 + rng.choice([-1, 0, 0, 1])
            for yy in range(y0, y1):
                for xx in range(x0, x1):
                    if xx == x0 and rng.random() < 0.85 or yy == y1 - 1 and rng.random() < 0.7:
                        index = 0 if rng.random() < 0.75 else 1
                    elif yy == y0:
                        index = base + 1 + (rng.random() < 0.3)
                    else:
                        index = base + rng.choice([-1, 0, 0, 0, 1])
                    image.putpixel((xx % 16, yy % 16), tone(palette, index))
    return image


def fluted(palette, seed):
    """Smooth bark in shallow vertical flutes waving a little, a few dark knots."""
    rng = random.Random(seed)
    image = Image.new("RGB", (16, 16))
    middle = len(palette) // 2
    phase = rng.uniform(0, 6.3)
    for y in range(16):
        shift = 0.7 * math.sin(2 * math.pi * y / 16 + phase)
        for x in range(16):
            ridge = math.cos(2 * math.pi * (x + shift) / 5.33)
            index = middle + round(1.4 * ridge) + (rng.random() < 0.1) * rng.choice([-1, 1])
            image.putpixel((x, y), tone(palette, index))
    for _ in range(2):
        x, y = rng.randrange(16), rng.randrange(16)
        for dx, dy, index in ((0, 0, 0), (1, 0, 1), (0, 1, 1), (-1, 0, 1), (0, -1, len(palette) - 1)):
            image.putpixel(((x + dx) % 16, (y + dy) % 16), tone(palette, index))
    return image


def lenticels(palette, seed):
    """Smooth bark in faint horizontal bands, crossed by short dark dashes (lenticels), lit just above."""
    rng = random.Random(seed)
    image = Image.new("RGB", (16, 16))
    middle = len(palette) // 2
    bands = [rng.choice([-1, 0, 0, 0]) for _ in range(16)]
    for y in range(16):
        for x in range(16):
            index = middle + bands[y] + (rng.random() < 0.15) * rng.choice([-1, 1])
            image.putpixel((x, y), tone(palette, index))
    for _ in range(9):
        x, y, length = rng.randrange(16), rng.randrange(16), rng.randint(2, 4)
        for dx in range(length):
            image.putpixel(((x + dx) % 16, y), tone(palette, 0 if 0 < dx < length - 1 or length == 2 else 1))
            image.putpixel(((x + dx) % 16, (y - 1) % 16), tone(palette, middle + 2))
    return image


def birch(palette, seed, marks):
    """White bark, a little grey in places, with dark marks across: long thin ones and short thick ones."""
    rng = random.Random(seed)
    image = Image.new("RGB", (16, 16))
    top = len(palette) - 1
    for y in range(16):
        for x in range(16):
            index = top - 1 + rng.choice([-1, 0, 0, 1, 1]) - (rng.random() < 0.06) * 2
            image.putpixel((x, y), tone(palette, index))
    for _ in range(7):
        x, y = rng.randrange(16), rng.randrange(16)
        length, thick = rng.choice([(2, 2), (3, 1), (4, 1), (5, 1), (3, 2)])
        for dx in range(length):
            for dy in range(thick):
                end = dx in (0, length - 1)
                image.putpixel(((x + dx) % 16, (y + dy) % 16), tone(marks, 1 + end if thick == 2 else end))
    return image


def segmented(palette, seed):
    """A trunk in segments like a bamboo's: fine fibres along it, a node every 8 rows (a dark ring, a lit one)."""
    rng = random.Random(seed)
    image = Image.new("RGB", (16, 16))
    middle = len(palette) // 2
    fibres = [middle + rng.choice([-1, 0, 0, 1]) for _ in range(16)]
    for y in range(16):
        for x in range(16):
            row = y % 8
            if row == 0:
                index = 0 + (rng.random() < 0.3)
            elif row == 1:
                index = len(palette) - 1
            elif row == 2:
                index = fibres[x] + 1
            else:
                index = fibres[x] + (rng.random() < 0.08) * rng.choice([-1, 1]) - (row == 7)
            image.putpixel((x, y), tone(palette, index))
    return image


def coral(palette, seed):
    """The skin of a coral: soft bands around it, small pores (a dark hole, lit under it)."""
    rng = random.Random(seed)
    image = Image.new("RGB", (16, 16))
    middle = len(palette) // 2
    for y in range(16):
        band = 1 if (y // 2) % 3 == 0 else 0
        for x in range(16):
            index = middle + band + (rng.random() < 0.12) * rng.choice([-1, 1])
            image.putpixel((x, y), tone(palette, index))
    for _ in range(10):
        x, y = rng.randrange(16), rng.randrange(16)
        image.putpixel((x, y), tone(palette, 0))
        image.putpixel((x, (y + 1) % 16), tone(palette, len(palette) - 1))
        image.putpixel(((x + 1) % 16, y), tone(palette, 1))
    return image


BARKS = {"furrowed": furrowed, "scaly": scaly, "fluted": fluted, "lenticels": lenticels, "birch": birch,
         "segmented": segmented, "coral": coral}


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


def hollow_top(border, rings, heart, seed):
    """The cut of a hollow trunk (a coral's): its skin round the edge, a few rings, a dark hole in the middle."""
    image = log_top(border, rings, seed)
    for y in range(16):
        for x in range(16):
            distance = ((x - 7.5) ** 2 + (y - 7.5) ** 2) ** 0.5
            if distance < 3.2:
                image.putpixel((x, y), tone(heart, 0 if distance < 2.2 else 1 + (y < 7.5)))
    return image


def leaves(seed, leaf_length, colors=None, strokes=22, density=0.55, accents=()):
    """Leaves over the shade inside the foliage, through which one sees in places: grey (colored in game), or each
    leaf in one of the ramps of colors given; a few accents (fruits, flowers) of their own color."""
    rng = random.Random(seed)
    image = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    ramps = colors or [LEAF_GREYS]
    covered = [[False] * 16 for _ in range(16)]
    for y in range(16):
        for x in range(16):
            if rng.random() < density:
                image.putpixel((x, y), tone(ramps[0], rng.choice([0, 1])) + (255,))
    for _ in range(strokes):
        palette = rng.choice(ramps)
        x0, y0 = rng.randrange(16), rng.randrange(16)
        direction = rng.choice([(1, 0), (0, 1), (1, 1), (1, -1)])
        for step in range(leaf_length):
            x, y = (x0 + direction[0] * step) % 16, (y0 + direction[1] * step) % 16
            index = 3 if step == 0 else 2 + (rng.random() < 0.3)
            if step == leaf_length - 1:
                index = 2
            image.putpixel((x, y), tone(palette, index) + (255,))
            covered[y][x] = True
        # the vein side, in the shade
        x, y = (x0 + direction[1]) % 16, (y0 + direction[0]) % 16
        if not covered[y][x]:
            image.putpixel((x, y), tone(palette, 1) + (255,))
    # a few highlights
    for _ in range(8):
        x, y = rng.randrange(16), rng.randrange(16)
        if image.getpixel((x, y))[3]:
            image.putpixel((x, y), tone(rng.choice(ramps), 4) + (255,))
    for color, count in accents:
        for _ in range(count):
            x, y = rng.randrange(16), rng.randrange(16)
            image.putpixel((x, y), rgb(color) + (255,))
    return image


def recolor(source, palette, metal=0.18):
    """The shape and shading of a texture of Minecraft in the tones of a palette: each wood pixel takes the tone at the
    rank of its brightness among the others; grey pixels (chains, iron: saturation under metal) and transparent ones
    stay as they are. The pale woods of Minecraft (birch) need a lower one."""
    image = source.convert("RGBA")
    pixels = image.load()
    wood = []
    for y in range(image.height):
        for x in range(image.width):
            r, g, b, a = pixels[x, y]
            if a == 0:
                continue
            _, saturation, value = colorsys.rgb_to_hsv(r / 255, g / 255, b / 255)
            if saturation < metal and value > 0.1:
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


# the saplings of the new woods, 16x16: a b c the stem (shade to light), o m l h the leaves (shade to light), x an
# accent (a nut, a fruit, a flower, the hole of a coral)
SAPLINGS = {
    "broad": [
        "......hll.......",
        ".....hllmo......",
        ".....lmmmo......",
        "......mmo.hl....",
        ".hl....b.hllm...",
        "hllm...b.lmmo...",
        "lmmmo..bb.mo....",
        ".mmo....b.......",
        "..o..hl.b.hl....",
        "....hllmb.hllm..",
        "....lmmob.lmmmo.",
        ".....mo.bb.mmx..",
        "........ba..o...",
        "........ba......",
        "........ba......",
        ".......bbaa.....",
    ],
    "conifer": [
        ".......h........",
        "......hlo.......",
        "......lmo.......",
        ".....hlmmo......",
        "....hlmmmmo.....",
        "......lmo.......",
        ".....hlmmo......",
        "....hlmmmmo.....",
        "...hlmmmmmmo....",
        "......lbo.......",
        ".....hlbmmo.....",
        "....hlmbmmmo....",
        "...hlmmbmmmmo...",
        ".......ba.......",
        ".......ba.......",
        "......bbaa......",
    ],
    "fern": [
        "......h..h......",
        ".h...hl..lh...h.",
        ".lh..lm..ml..hl.",
        "..lh.lm..ml.hl..",
        "..mlhlm..mlhlm..",
        "...mllmhhmllm...",
        "....mmlmmlmm....",
        ".h...omllmo...h.",
        ".lhh..omo...hhl.",
        "..mllhhmohhllm..",
        "...ommllllmmo...",
        ".....oommoo.....",
        ".......ba.......",
        ".......ba.......",
        "......bbaa......",
        "................",
    ],
    "palmate": [
        "....h.h.........",
        "...hlhlh...h.h..",
        "....lml...hlhlh.",
        "..hlmmmlh..lml..",
        "....mom...hlmml.",
        ".....b......mom.",
        ".....b.....bo...",
        "......b...b.....",
        "..h.h..b.b......",
        ".hlhlh.bb.......",
        "..lml...b.......",
        ".hlmmlh.b.......",
        "...mom..ba......",
        "....o...ba......",
        "........ba......",
        ".......bbaa.....",
    ],
    "blossom": [
        "................",
        ".....hlh........",
        "....hlxlh..hlh..",
        ".....lml..hlxlh.",
        "......b....lml..",
        "..hlh..b...b....",
        ".hlxlh.b..b.....",
        "..lml...bb......",
        "....b...b.......",
        ".....b..b..hlh..",
        "......b.b.hlxlh.",
        ".......bb..lml..",
        "........b.b.....",
        "........bb......",
        "........ba......",
        ".......bbaa.....",
    ],
    "shrub": [
        "..hl......hl....",
        ".hllm....hllm...",
        ".lmmo.hl.lmmo...",
        "..mo.hllm.mo....",
        "..b..lmmo..b....",
        "..b...mo...b.hl.",
        "...b...b..b.hllm",
        "...b...b..b.lmmo",
        "hl..b..b.b...mo.",
        "llm.b..bxb..b...",
        "mmo..b.bxb.b....",
        ".o...b.bb.b.....",
        "......bbbb......",
        ".......bb.......",
        ".......ba.......",
        "......bbaa......",
    ],
    "twig": [
        "..........hl....",
        ".........hlm....",
        "..hl.....b.o....",
        ".hlm....b.......",
        "..o.b..b........",
        ".....b.b........",
        "......bb...hl...",
        ".......b..bml...",
        "......b..b..o...",
        ".....b..b.......",
        ".....b.b........",
        "......bb........",
        ".......b........",
        "......ba........",
        ".......ba.......",
        "......bbaa......",
    ],
    "coral": [
        "...cx......xc...",
        "...cb......bc...",
        "....b..cx..b....",
        "....cb.cb.bc....",
        ".....b..b.b.....",
        "..xc.cb.bb......",
        "..bc..bbb...cx..",
        "...bb..bb..cb...",
        "....bb.b..bb....",
        ".....bbb.bb.....",
        "......bbbb......",
        ".......bb.......",
        ".......bb.......",
        ".......ba.......",
        ".......ba.......",
        "......bbaa......",
    ],
    "olive": [
        "......h.........",
        ".....hl...h.....",
        "....hlm..hl.....",
        "...hlm.b.lm.hl..",
        "......b..m.hlm..",
        ".hl...b.b..lm...",
        "hlmm..bb..b.....",
        "..mox..b.b......",
        ".....hlbb.......",
        "....hlmb..hl....",
        "...hlm.b.hlmx...",
        "......bb.lm.....",
        ".......bb.......",
        ".......ba.......",
        ".......ba.......",
        "......bbaa......",
    ],
    "bigleaf": [
        "......xhx.......",
        ".....hllll......",
        "....hllmmmo.....",
        "...hllmmmmo.....",
        "...lmmmmmo..hl..",
        "....mmmmo.hllll.",
        "......bo.hllmmmo",
        "......b..lmmmmo.",
        "......c..mmmmo..",
        "......b...ooo...",
        "......b.........",
        "......c.........",
        "......b.........",
        "......ba........",
        "......ba........",
        ".....bbaa.......",
    ],
    "vine": [
        ".......hl.......",
        "......hlmo......",
        "....hl.mo.hl....",
        "...hlmo.b.lmo...",
        "....mo.b...m.o..",
        ".....b.b.....o..",
        ".hl...bb.....hl.",
        ".lmo...b....hlm.",
        "..o.o..b.....o..",
        "....o.b.........",
        ".....hb.hl......",
        "....hlbhlmo.....",
        ".....mb..mo.....",
        "......ba........",
        ".......ba.......",
        "......bbaa......",
    ],
    "aspen": [
        "......hl........",
        ".....hllm.hl....",
        ".....lmmohllm...",
        "......mo.lmmo...",
        ".hl....c..mo....",
        "hllm...b.c......",
        "lmmo..ac.b......",
        ".mo...cb.c......",
        "...c..bc.b.hl...",
        "....c.cbc.hllm..",
        ".....ccb..lmmo..",
        ".......ca..mo...",
        ".......cb.......",
        ".......ac.......",
        ".......cb.......",
        "......cbac......",
    ],
}


def leaf_tints():
    """The colors of the leaves in game, by wood, from tools/blocks/woods.py (0xFFFFFF: leaves drawn in color)."""
    path = Path(__file__).resolve().parents[1] / "blocks/woods.py"
    spec = importlib.util.spec_from_file_location("block_woods", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return {name: wood["leaves"] for name, wood in module.WOODS.items()}


def tinted(color, tint, boost=1.2):
    """A grey of the leaves as it looks in game, colored by the tint (a little brighter for a sapling)."""
    return tuple(min(255, round(c * ((tint >> shift) & 255) / 255 * boost)) for c, shift in zip(color, (16, 8, 0)))


def sapling(wood, tint):
    template, options = wood["sapling"]
    grid = SAPLINGS[template]
    if options.get("flip"):
        grid = [row[::-1] for row in grid]
    look = wood["leaves"]
    leaf = look["colors"][0] if "colors" in look else [tinted(grey, tint) for grey in LEAF_GREYS]
    bark = wood["bark"]
    colors = {"a": bark[1], "b": bark[3], "c": bark[-1], "o": leaf[0], "m": leaf[1], "l": leaf[3], "h": leaf[4]}
    if wood.get("bark_style", ("",))[0] == "birch":
        colors["a"] = wood["bark_style"][1]["marks"][1]
    if "accent" in options:
        colors["x"] = rgb(options["accent"])
    elif look.get("accents"):
        colors["x"] = rgb(look["accents"][0][0])
    elif "heart" in wood:
        colors["x"] = wood["heart"][1]
    else:
        colors["x"] = leaf[2]
    image = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    assert len(grid) == 16 and all(len(row) == 16 for row in grid), template
    for y, row in enumerate(grid):
        for x, char in enumerate(row):
            if char != ".":
                image.putpixel((x, y), tuple(colors[char]) + (255,))
    return image


def textures(name, wood, minecraft_textures, tint):
    seed = wood["seed"]
    vanilla = wood["minecraft"]
    look = wood.get("leaves", {})
    if name in ("ash", "chestnut"):
        made = {f"block/{name}_leaves": leaves(seed, 3 if name == "ash" else 5)}
    else:
        made = {f"block/{name}_leaves": leaves(seed, look["length"], look.get("colors"), look.get("strokes", 22),
                                               look.get("density", 0.55), look.get("accents", ())),
                f"block/{name}_sapling": sapling(wood, tint)}
    drawn = {
        # the new texture: the texture of Minecraft it is like, and which part of the tree
        f"block/{name}_planks": (f"block/{vanilla}_planks", "wood"),
        f"block/{name}_log": (f"block/{vanilla}_log", "bark"),
        f"block/{name}_log_top": (f"block/{vanilla}_log_top", "wood"),
        f"block/stripped_{name}_log": (f"block/stripped_{vanilla}_log", "wood"),
        f"block/stripped_{name}_log_top": (f"block/stripped_{vanilla}_log_top", "wood"),
    }
    if "like" not in wood:
        style, options = wood.get("bark_style", ("furrowed", {}))
        top = (hollow_top(wood["bark"], wood["planks"], wood["heart"], seed) if wood.get("top") == "hollow"
               else log_top(wood["bark"], wood["planks"], seed))
        made.update({
            f"block/{name}_planks": planks(wood["planks"], seed, 2),
            f"block/{name}_log": BARKS[style](wood["bark"], seed, **options),
            f"block/{name}_log_top": top,
            f"block/stripped_{name}_log": stripped(wood["stripped"], seed),
            f"block/stripped_{name}_log_top": log_top(wood["stripped"], wood["planks"], seed + 1),
        })
    boat = wood.get("boat", vanilla)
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
        f"item/{name}_boat": (f"item/{boat}_boat", "planks"),
        f"item/{name}_chest_boat": (f"item/{boat}_chest_boat", "planks"),
        f"entity/boat/{name}": (f"entity/boat/{boat}", "planks"),
        f"entity/chest_boat/{name}": (f"entity/chest_boat/{boat}", "planks"),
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
            made[path] = recolor(Image.open(minecraft_textures / f"{source}.png"), wood[palette],
                                 wood.get("metal", 0.18))
    return made


def preview_sheet(rows, path):
    """One row per wood: its textures 4 times bigger (an 8x8 tiling of the leaves and log, as seen in game)."""
    scale, gap = 3, 6
    cells = []
    for name, images in rows:
        row = []
        for key, image in images.items():
            image = image.convert("RGBA")
            if key.startswith("block/") and image.size == (16, 16) and not key.endswith("_sapling"):
                tile = Image.new("RGBA", (32, 32))
                for dx in (0, 16):
                    for dy in (0, 16):
                        tile.alpha_composite(image, (dx, dy))
                image = tile
            row.append(image.resize((image.width * scale, image.height * scale), Image.NEAREST))
        cells.append(row)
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
    parser.add_argument("--force", action="store_true", help="replace the textures that exist")
    parser.add_argument("--only", help="only these woods, separated by commas")
    parser.add_argument("--preview", help="also write all the textures side by side, a row per wood, in this file")
    parser.add_argument("--minecraft", required=True, type=Path,
                        help="the textures of Minecraft 26.3: assets/minecraft/textures of the client jar")
    args = parser.parse_args()
    mcmeta = json.loads((args.minecraft / "block/oak_leaves.png.mcmeta").read_text())
    tints = leaf_tints()
    only = args.only.split(",") if args.only else list(WOODS)

    rows = []
    for name in only:
        made = textures(name, WOODS[name], args.minecraft, tints[name])
        rows.append((name, made))
        for path, image in made.items():
            target = TEXTURES / f"{path}.png"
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
        preview_sheet(rows, args.preview)


if __name__ == "__main__":
    main()
