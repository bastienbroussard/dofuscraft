"""
The icons of the characteristics, in the characteristics panel and in the tooltips of the equipment (PixelIcon), drawn by
hand in pixel art, 16 x 16: the shapes and the colors of the ones of Dofus 3, with few shades, the light from the top
left and an outline of a pixel. points_loss_icons.py makes the icons of the effects from them: run it after this one.

Writes textures/gui/characteristic/<name>.png and textures/gui/reset.png (the button of the panel which gives the
capital back, white like the "+" beside it, within the 14 x 14 in its middle: the size of the button). damage, erosion
and resistance (the one to spells in Dofus 3) aren't characteristics: they are only there for the icons of the effects.

Run with: python tools/textures/characteristic_icons.py [--preview <file>]. Needs Pillow.
"""
import argparse
from pathlib import Path

from PIL import Image

REPO = Path(__file__).resolve().parents[2]
GUI = REPO / "src/client/resources/assets/dofuscraft/textures/gui"
SIZE = 16

# o the outline, w the shine, h x d the light, the color and the shade
RED = {"o": "3a0612", "w": "ffc0c4", "h": "ff6a78", "x": "e8223e", "d": "a3102e"}
BROWN = {"o": "2e1c08", "h": "f0cc84", "x": "c4923e", "d": "8a6022", "e": "634212"}
FLAME = {"o": "461404", "y": "ffe08c", "h": "ffa850", "x": "ff6e08", "d": "c24a00"}
WATER = {"o": "0e2c4c", "w": "e6fbff", "h": "aee4ff", "x": "72c4fc", "d": "3f8fd2"}
CLOUD = {"o": "1c3a12", "w": "e4fac0", "h": "b4e284", "x": "86c25c", "d": "568c3a"}
MOON = {"o": "20144c", "w": "e0d4ff", "h": "ab94ff", "x": "8260fa", "d": "5636b4"}
STAR = {"o": "0c3048", "h": "a4e8ff", "x": "4cc2ee", "d": "2484ba"}
GEM = {"o": "0c3418", "h": "b0eca0", "x": "56b858", "d": "20824a"}
BOLT = {"o": "4a3604", "h": "fff4a0", "x": "ffd828", "d": "d09a08"}
MASK = {"o": "341404", "h": "e8925c", "x": "cc6226", "d": "8e3c12", "k": "241018"}
ARROW = {"o": "381002", "h": "ffb468", "x": "ff7410", "d": "c44a00"}
EYE = {"o": "062c2c", "w": "d8fff4", "h": "58d8bc", "x": "1aa088", "d": "0e6c62", "k": "0a1c1c"}
WING = {"o": "28083c", "h": "e084ff", "x": "a832d0", "d": "701a94"}
IRON = {"o": "1c2028", "h": "c8d0dc", "x": "949eae", "d": "626c7c"}
YIN_YANG = {"o": "4a4e6c", "w": "ffffff", "s": "cdd2e0", "k": "0c0c12"}

SHIELD = [
    ".......oo.......",
    ".oooooobboooooo.",
    ".obbbbbbbbbbbbo.",
    ".obkkkkkkkkkkso.",
    ".obkkkkkkkkkkso.",
    ".obkkkkkkkkkkso.",
    ".obkkkkkkkkkkso.",
    ".obkkkkkkkkkkso.",
    ".obkkkkkkkkkkso.",
    ".obbkkkkkkkksso.",
    "..obkkkkkkkkso..",
    "..obbkkkkkksso..",
    "...obbkkkksso...",
    "....obbkksso....",
    ".....oossoo.....",
    ".......oo.......",
]
SMALL_STAR = [
    "...hh...",
    "...hx...",
    "hhhhxxxx",
    ".hxxxxd.",
    "..xxxx..",
    ".xxxxxd.",
    ".xd..dd.",
]
SMALL_GEM = [
    "...hh...",
    "..hhhx..",
    ".hhhxxx.",
    "hhhxxxxd",
    "hxxxxxdd",
    ".xxxxdd.",
    "..xxdd..",
    "...dd...",
]
SMALL_WAND = [
    "...hh...",
    "...hx...",
    "hhhhxxxx",
    ".hxxxxd.",
    "..xxxx..",
    ".xxxxxd.",
    ".d.xd.d.",
    "...xd...",
    "...xd...",
]
SMALL_YIN_YANG = [
    "..wwwk..",
    ".wwwwkk.",
    "wwwkwwkk",
    "wwwwwkkk",
    "wwwkkkkk",
    "wwkkwkkk",
    ".wwkkkk.",
    "..wkkk..",
]
SMALL_SPROUT = [
    "...hx...",
    "hh.hx.hh",
    "hxxhxxxh",
    ".xxddxx.",
    "...dd...",
    "hhhddxxx",
    ".dddddd.",
    "..deed..",
    "...ee...",
]
SMALL_FLAME = [
    "...h....",
    "...hx...",
    "x..hhx.x",
    "hx.hhxxh",
    "hhhyyhhh",
    "xhhyyyhx",
    "xxhyyhxx",
    ".dxxxxd.",
]
SMALL_DROP = [
    "...hx...",
    "...hx...",
    "..hhxx..",
    "..hxxx..",
    ".hwxxxx.",
    ".hwxxxd.",
    ".hxxxxd.",
    "..xxdd..",
]
SMALL_CLOUD = [
    "..hhx...",
    ".hwhxx..",
    ".hhxxx..",
    "hhxxxxhx",
    "hwxxxxxx",
    "xxxxxxxd",
    ".dddddd.",
]
SMALL_CRITICAL = [
    "hhxd",
    "hxxd",
    "hxxd",
    "hxxd",
    "dddd",
    "....",
    "hhxd",
    "dddd",
]
SMALL_PUSH = [
    "....h...",
    "....hh..",
    "hhhhhhh.",
    "hxxxxxxx",
    "dddddxd.",
    "....xd..",
    "....d...",
]
ACTION_POINTS = [
    "................",
    ".......oo.......",
    "......ohho......",
    "......ohxo......",
    ".....ohhxxo.....",
    "oooooohhxxoooooo",
    "ohhhhhhhxxxxxxxo",
    ".ohhhhhxxxxxxdo.",
    "..ohhhxxxxxxdo..",
    "...ohxxxxxxdo...",
    "...ohxxxxxxdo...",
    "..ohxxxxxxxxdo..",
    "..ohxxxxxxxxdo..",
    "..oxxxdooxxxdo..",
    "..oxdoo..ooxdo..",
    "..ooo......ooo..",
]
MOVEMENT_POINTS = [
    ".......oo.......",
    "......ohho......",
    ".....ohhxxo.....",
    "....ohhhxxxo....",
    "...ohhhxxxxxo...",
    "..ohhhxxxxxxxo..",
    ".ohhhxxxxxxxxxo.",
    "ohhhxxxxxxxxxxdo",
    "ohxxxxxxxxxxxddo",
    ".oxxxxxxxxxxddo.",
    "..oxxxxxxxxddo..",
    "...oxxxxxxddo...",
    "....oxxxxddo....",
    ".....oxxddo.....",
    "......oddo......",
    ".......oo.......",
]
DOWN_ARROW = [
    "..ooooo..",
    "..ohhxo..",
    "..ohxdo..",
    "..ohxdo..",
    "ooohxdooo",
    "ohhhxxxdo",
    ".ohxxxdo.",
    "..oxxdo..",
    "...odo...",
    "....o....",
]



def resistance(light, shade, grid, colors, left, top, inside="14161c"):
    """A shield, its frame of these colors, around a small icon."""
    return [(SHIELD, {"o": "0c0c14", "b": light, "s": shade, "k": inside}, 0, 0), (grid, colors, left, top)]


# name: the layers of the icon, one over the other: (grid, colors, left, top)
ICONS = {
    # the heart
    "vitality": [([
        "................",
        "..oooo....oooo..",
        ".ohhhxo..ohhxxo.",
        "ohwwhxxooxxxxxdo",
        "ohwhxxxxxxxxxxdo",
        "ohhxxxxxxxxxxxdo",
        "ohxxxxxxxxxxxxdo",
        "oxxxxxxxxxxxxddo",
        ".oxxxxxxxxxxxdo.",
        "..oxxxxxxxxxdo..",
        "...oxxxxxxxdo...",
        "....oxxxxxdo....",
        ".....oxxxdo.....",
        "......oxdo......",
        ".......oo.......",
        "................",
    ], RED, 0, 0)],
    # the earth: a sprout on its clod
    "strength": [([
        ".......oo.......",
        "......ohxo......",
        ".....ohhxxo.....",
        ".ooo.ohhxxo.ooo.",
        "ohhxoohhxdoohhxo",
        "ohhxxoohdooxxhho",
        "ohxxxdoddodxxxho",
        ".oxxxddddddxxxo.",
        "..oooooddooooo..",
        "......oddo......",
        ".ooooooddoooooo.",
        ".oxxxxxxxxxxxxo.",
        "..oeddddddddeo..",
        "...oeeddddeeo...",
        ".....ooeeoo.....",
        ".......oo.......",
    ], BROWN, 0, 0)],
    # the fire
    "intelligence": [([
        ".......oo.......",
        ".......oho......",
        "......ohxo......",
        "..oo..ohhxo.oo..",
        "..oho.ohhxo.oho.",
        ".ohxoohhhhxoohxo",
        ".ohxxhhhhhxxxhxo",
        "ohhxxhhyyhhxxhho",
        "ohhhxhhyyhhxhhho",
        "oxhhhhyyyyhhhhxo",
        "oxhhhyyyyyyhhhxo",
        "oxxhhyyyyyyhhxxo",
        ".oxxhhyyyyhhxxo.",
        ".odxxxhhhhxxxdo.",
        "..ooddxxxxddoo..",
        "....oooooooo....",
    ], FLAME, 0, 0)],
    # the water
    "chance": [([
        ".......oo.......",
        ".......oo.......",
        "......ohxo......",
        "......ohxo......",
        ".....ohhxxo.....",
        ".....ohxxxo.....",
        "....ohhxxxxo....",
        "...ohhxxxxxxo...",
        "...ohwxxxxxxo...",
        "..ohwwxxxxxxdo..",
        "..ohwhxxxxxxdo..",
        "..ohhxxxxxxxdo..",
        "..oxhxxxxxxddo..",
        "...oxxxxxxddo...",
        "....ooddddoo....",
        "......oooo......",
    ], WATER, 0, 0)],
    # the air
    "agility": [([
        "................",
        "................",
        ".....ooooo......",
        "....ohhhhxo.....",
        "...ohwwhxxxo....",
        "...ohwhxxxxxo...",
        "...ohhxxxxxxo...",
        "...ohxxxxxxxooo.",
        ".ooohxxxxxxohhxo",
        "ohhhxxxxxxxhhxxo",
        "ohwhxxxxxxxxxxxo",
        "ohhxxxxxxxxxxxdo",
        "oxxxxxxxxxxxxddo",
        ".oddddddddddddo.",
        "..oooooooooooo..",
        "................",
    ], CLOUD, 0, 0)],
    # the moon and its stars
    "wisdom": [([
        "........ooo.....",
        ".......ohhhoo...",
        "........oohhxo..",
        "..oo......ohhxo.",
        ".ohho..oo..ohxo.",
        ".ohho.ohho.ohxxo",
        "..oo...oo..ohxxo",
        "....oo.....ohxxo",
        ".o.ohho...ohhxxo",
        "oho.oo....ohhxdo",
        "ohhoo...oohhxxdo",
        "ohhhhooohhhxxxdo",
        ".ohhhhhhhhxxxdo.",
        "..oxhhhxxxxxdo..",
        "...ooxxxxddoo...",
        ".....oooooo.....",
    ], MOON, 0, 0)],
    "action_points": [(ACTION_POINTS, STAR, 0, 0)],
    "movement_points": [(MOVEMENT_POINTS, GEM, 0, 0)],
    "ap_reduction": [(ACTION_POINTS, STAR, -1, -1), (DOWN_ARROW, ARROW, 7, 6)],
    "mp_reduction": [(MOVEMENT_POINTS, GEM, -1, -1), (DOWN_ARROW, ARROW, 7, 6)],
    "ap_parry": [(SHIELD, {"o": "081a28", "b": "3a8cb0", "s": "225a78", "k": "14161c"}, 0, 0), (SMALL_STAR, STAR, 4, 4)],
    "mp_parry": [(SHIELD, {"o": "08200e", "b": "3c9444", "s": "245e2c", "k": "14161c"}, 0, 0), (SMALL_GEM, GEM, 4, 3)],
    "critical": [([
        "................",
        ".....oooooo.....",
        ".....ohhhxo.....",
        ".....ohxxdo.....",
        ".....ohxxdo.....",
        ".....ohxxdo.....",
        ".....ohxxdo.....",
        ".....ohxxdo.....",
        ".....oxxxdo.....",
        ".....oddddo.....",
        ".....oooooo.....",
        ".....ohhhxo.....",
        ".....ohxxdo.....",
        ".....oddddo.....",
        ".....oooooo.....",
        "................",
    ], RED, 0, 0)],
    "power": [([
        "................",
        ".....ooooooo....",
        ".....ohhhxxo....",
        "....ohhhxxo.....",
        "....ohhhxxo.....",
        "...ohhhxxo......",
        "...ohhxxooooo...",
        "..ohhhxxxxxdo...",
        "..ohhhhxxxdo....",
        "..oooohxxxo.....",
        ".....ohxxdo.....",
        ".....ohxdo......",
        "....ohxdo.......",
        "....ohdo........",
        "....odo.........",
        "....oo..........",
    ], BOLT, 0, 0)],
    # the mask of the summons
    "summon": [([
        "................",
        ".oo...oooo...oo.",
        "ohhooohhhhooohho",
        "ohxxohhhhhhoxxho",
        "ohxxxhhhhhhxxxxo",
        "oxxxxxxxxxxxxxxo",
        "oxxxxxxxxxxxxxxo",
        ".oxxxkkxxkkxxxo.",
        ".oxxxkkxxkkxxxo.",
        ".odxxkkxxkkxxdo.",
        "..oxxxxxxxxxxo..",
        "..odxhxxxxhxdo..",
        "...oxxxddxxxo...",
        "...odddoodddo...",
        "....ooo..ooo....",
        "................",
    ], MASK, 0, 0)],
    "heals": [([
        "................",
        ".....oooooo.....",
        ".....ohhhxo.....",
        ".....ohxxxo.....",
        ".....ohxxxo.....",
        ".ooooohxxxooooo.",
        ".ohhhhhxxxhhhxo.",
        ".ohxxxxxxxxxxdo.",
        ".ohxxxxxxxxxxdo.",
        ".oxdddxxxxddddo.",
        ".ooooohxxdooooo.",
        ".....ohxxdo.....",
        ".....ohxxdo.....",
        ".....oxdddo.....",
        ".....oooooo.....",
        "................",
    ], RED, 0, 0)],
    "neutral": [([
        "................",
        ".....oooooo.....",
        "...oowwwwwkoo...",
        "..owwwwwwwwkko..",
        "..owwwwkkwwkko..",
        ".owwwwwkkwwkkko.",
        ".owwwwwwwwwkkko.",
        ".owwwwwwwwkkkko.",
        ".oswwwkkkkkkkko.",
        ".oswwkkkkkkkkko.",
        ".oswwkkwwkkkkko.",
        "..oswkkwwkkkko..",
        "..osskkkkkkkko..",
        "...ooskkkkkoo...",
        ".....oooooo.....",
        "................",
    ], YIN_YANG, 0, 0)],
    # the critical hit over a burst
    "critical_damage": [([
        ".......oo.......",
        ".oo...oyyo...oo.",
        ".oyoo.oyyo.ooyo.",
        "..oyyooyyooyyo..",
        "..oyyyyyyyyyyo..",
        "...oyyyyyyyyo...",
        ".oooyyyyyyyyooo.",
        "oyyyyyyyyyyyyyyo",
        "oyyyyyyyyyyyyyzo",
        ".oooyyyyyyyyooo.",
        "...oyyyyyyyzo...",
        "..oyyyyyyyyzzo..",
        "..oyyooyyoozzo..",
        ".oyoo.oyzo.oozo.",
        ".oo...ozzo...oo.",
        ".......oo.......",
    ], {"o": "3c2c04", "y": "ffd21e", "z": "c8960c"}, 0, 0), ([
        "hxxd",
        "hxxd",
        "hxxd",
        "hxxd",
        "hxxd",
        "dddd",
        "....",
        "hxxd",
        "dddd",
    ], RED, 6, 3)],
    "push_damage": [([
        "................",
        "................",
        "........oo......",
        "........oho.....",
        "........ohho....",
        ".oooooooohhho...",
        ".ohhhhhhhhhhho..",
        ".ohxxxxxxxxxxxo.",
        ".oxxxxxxxxxxxdo.",
        ".odddddddxxxdo..",
        ".ooooooooxxdo...",
        "........oxdo....",
        "........odo.....",
        "........oo......",
        "................",
        "................",
    ], ARROW, 0, 0)],
    # a shield around the icon of their element, for the percentage and the fixed one
    "neutral_resistance": resistance("f0f2fa", "a4aabc", SMALL_YIN_YANG, YIN_YANG, 4, 3, inside="3a3e50"),
    "earth_resistance": resistance("dcac54", "966c24", SMALL_SPROUT, BROWN, 4, 3),
    "fire_resistance": resistance("ff8a20", "c04800", SMALL_FLAME, FLAME, 4, 3),
    "water_resistance": resistance("8cd4ff", "4a98d8", SMALL_DROP, WATER, 4, 3),
    "air_resistance": resistance("9cd468", "5c9440", SMALL_CLOUD, CLOUD, 4, 4),
    "critical_resistance": resistance("c03848", "781c2a", SMALL_CRITICAL, RED, 6, 3),
    "push_resistance": resistance("d8700f", "8c4004", SMALL_PUSH, ARROW, 4, 4),
    # the eye
    "range": [([
        "................",
        "................",
        ".....oooooo.....",
        "...oohhhhhhoo...",
        "..ohhhxxxxxxxo..",
        ".ohhxxkkkkxxxxo.",
        "ohhxxkkwkkkxxxxo",
        "ohxxxkwwkkkxxxxo",
        "ohxxxkkkkkkxxxdo",
        "oxxxxkkkkkkxxxdo",
        ".oxxxxkkkkxxxdo.",
        "..oxxxxxxxxxdo..",
        "...ooddddddoo...",
        ".....oooooo.....",
        "................",
        "................",
    ], EYE, 0, 0)],
    # the wing
    "initiative": [([
        ".....ooo........",
        ".....ohhoo......",
        ".....ohhhxo.....",
        "......ohhxxo....",
        "......ohhxxxo...",
        ".ooo..ohhxxxo...",
        "ohhhoo.ohhxxxo..",
        "ohhxxxoohhxxxo..",
        ".oohxxxohhxxxxo.",
        "...ohxxxohxxxxo.",
        ".ooooohxohxxxxo.",
        "ohhhxxoxoxxxddo.",
        ".oohxxxxxxxdhdo.",
        "...ooxxxxxdhddo.",
        ".....oodddddoo..",
        ".......ooooo....",
    ], WING, 0, 0)],
    # an arrow going out of a door
    "dodge": [([
        "..ooooo..",
        ".ohhxxxo.",
        "ohhxxxxxo",
        "ohxxxxxdo",
        "ohxxxxxdo",
        "ohxxxxxdo",
        "ohxxxxxdo",
        "ohxxxxxdo",
        "ohxxxxxdo",
        "ohxxxxxdo",
        "ohxxxxxdo",
        "ohxxxxxdo",
        "odddddddo",
        "ooooooooo",
    ], CLOUD, 6, 1), ([
        ".....oo....",
        ".....oho...",
        "oooooohho..",
        "ohhhhhhhho.",
        "oxxxxxxxxxo",
        "oddddxxxdo.",
        "ooooooxdo..",
        ".....odo...",
        ".....oo....",
    ], ARROW, 0, 4)],
    # the weight
    "pods": [([
        "......oooo......",
        ".....ohhxdo.....",
        "....ohxoodxo....",
        "....ohoooodo....",
        "....ohxoodxo....",
        "...ooohxxdooo...",
        "..ohhhhxxxxxxo..",
        "..ohhxxxxxxxdo..",
        "..ohhxxxxxxxdo..",
        ".ohhxxxxxxxxxdo.",
        ".ohhxxxxxxxxxdo.",
        ".ohxxxxxxxxxxdo.",
        "ohhxxxxxxxxxxxdo",
        "oxxxxxxxxxxxxddo",
        "oddddddddddddddo",
        ".oooooooooooooo.",
    ], IRON, 0, 0)],
    # a burst
    "damage": [([
        "........oo......",
        ".......oho......",
        ".oo....ohxo.....",
        ".ohoo.ohhxo.....",
        "..ohhoohxxoooo..",
        "..ohhhhhxxxxxo..",
        "...ohhhxxxxxo...",
        ".ooohhxxxxxxoooo",
        "ohhhhxxxxxxxxxdo",
        ".ooohxxxxxxxooo.",
        "...ohxxxxxxxo...",
        "..ohxxxxxxxddo..",
        "..oooxxddoodddo.",
        "....oxdo..oooo..",
        "...oxdo.........",
        "...ooo..........",
    ], {"o": "3c2802", "h": "ffe058", "x": "ffbc08", "d": "cc8a04"}, 0, 0)],
    # the heart, its upper half without life
    "erosion": [([
        "................",
        "..oooo....oooo..",
        ".ogggao..oggaao.",
        "oggggaaooaaaaabo",
        "oggaaaaaaaaaaabo",
        "ogaaaaaaaaaaaabo",
        "oaaaaaaaaaaaabbo",
        "okkkkkkkkkkkkkko",
        ".ohhhxxxxxxxxdo.",
        "..ohhxxxxxxxdo..",
        "...ohxxxxxxdo...",
        "....oxxxxxdo....",
        ".....oxxxdo.....",
        "......oxdo......",
        ".......oo.......",
        "................",
    ], RED | {"o": "241418", "g": "a08c94", "a": "74626a", "b": "584a50", "k": "4c0c1c"}, 0, 0)],
    # the star of a wand
    "resistance": resistance("ffd83a", "c09418", SMALL_WAND, BOLT, 4, 3),
}
RESET = [
    "................",
    "................",
    ".......w........",
    ".......ww.......",
    "....wwwwww......",
    "...wwwwwww......",
    "...ww..ww..ww...",
    "...ww..w...ww...",
    "...ww......ww...",
    "...ww......ww...",
    "...ww......ww...",
    "...www....www...",
    "....wwwwwwww....",
    ".....wwwwww.....",
    "................",
    "................",
]


def color(text):
    return tuple(bytes.fromhex(text)) + (255,)


def draw(layers):
    image = Image.new("RGBA", (SIZE, SIZE))
    for grid, colors, left, top in layers:
        assert len({len(row) for row in grid}) == 1, [len(row) for row in grid]
        for y, row in enumerate(grid):
            for x, cell in enumerate(row):
                if cell != "." and 0 <= left + x < SIZE and 0 <= top + y < SIZE:
                    image.putpixel((left + x, top + y), color(colors[cell]))
    return image


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--preview")
    args = parser.parse_args()
    files = {GUI / "characteristic" / f"{name}.png": draw(layers) for name, layers in ICONS.items()}
    files[GUI / "reset.png"] = draw([(RESET, {"w": "ffffff"}, 0, 0)])
    for path, image in files.items():
        image.save(path)
        print("wrote", path.relative_to(REPO))
    if args.preview:
        # on the background of the panel, and the one of its blocks
        columns = 7
        rows = -(-len(files) // columns)
        cell = SIZE + 4
        board = Image.new("RGBA", (columns * cell, rows * cell), color("1b1d32"))
        for i, image in enumerate(files.values()):
            x, y = i % columns * cell, i // columns * cell
            if i % columns < 4:
                board.paste(color("3d405c"), (x, y, x + cell, y + cell))
            board.alpha_composite(image, (x + 2, y + 2))
        board.resize((board.width * 10, board.height * 10), Image.NEAREST).save(args.preview)


if __name__ == "__main__":
    main()
