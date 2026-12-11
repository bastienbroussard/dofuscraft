"""
The spawn eggs of the mobs of Dofus, in the creative tab of the spawn eggs (see DofusSpawnEggs): an egg of the shape
of the vanilla ones of 26.x, in the colors of its mob (taken from its texture), with what tells it apart, like the
vanilla eggs show their mob: the wool, face and horns of a gobball (the crown of the royal one, the war paint of the
chief), the beak and tuft of a piwi, the eyes and fin of a snapper, the flower of a field plant, the shell, antennae
and weapon of a Vilinsekt (a toothpick, a match, a pencil, fists, a cotton bud; the dust bunny its eyes), the quills of
the Prespic, the crest of leaves, tusks and red snout of the Sanglier, the long ears, glowing eyes and fangs of the
Milimulou, the spiral tail and sly eyes of the Écurouille, the heavy lids of the Tofu Malade, the eyes and legs of the
Araknes (the many eyes of the Arakmuté), the ears and snout of the rats with the armor of the Milirat and the skull of
the Ramane. The mobs of Incarnam are drawn from their sprites in Dofus 3: the round eyes of the living fires, the cloud
fleece and little horns of the gobballs, the huge eyes of the Tofu Chimérique, the pale flowers with a face, the clear
skin and puddle of the gloots, the fires of the chapardams, the green cap of the Aminite, the skull of the chafers with
the hood or helmet and the weapon of each, the horns and fangs of the Kardorib, the helmet and great sword of Kardorim.

Writes, in src/client/resources/assets/dofuscraft:
- textures/item/spawn_egg/<mob>_spawn_egg.png (16 x 16);
- models/item/<mob>_spawn_egg.json and items/<mob>_spawn_egg.json.

Run from anywhere: python tools/textures/spawn_eggs.py [<mob>...] [--preview out.png], only the eggs of these mobs if
some are named. Needs Pillow.
"""
import argparse
import json
from pathlib import Path

from PIL import Image

ASSETS = Path(__file__).resolve().parents[2] / "src/client/resources/assets/dofuscraft"
TEXTURES = ASSETS / "textures/item/spawn_egg"

# the egg: its rows from the top, each this wide, centered on x = 8 (like the vanilla eggs: 10 wide, 13 high)
ROWS = {2: 4, 3: 6, 4: 6, 5: 8, 6: 8, 7: 10, 8: 10, 9: 10, 10: 10, 11: 10, 12: 10, 13: 8, 14: 6}
BLACK = (28, 24, 26)
WHITE = (246, 244, 236)
ORANGE = (248, 152, 8)


def rgb(value):
    value = value.lstrip("#")
    return tuple(int(value[i:i + 2], 16) for i in (0, 2, 4))


def scale(color, f):
    return tuple(max(0, min(255, round(c * f))) for c in color)


def mix(a, b, t):
    return tuple(round(x + (y - x) * t) for x, y in zip(a, b))


class Egg:
    def __init__(self):
        self.px = {}

    @staticmethod
    def inside(x, y):
        w = ROWS.get(y)
        return w is not None and 8 - w // 2 <= x <= 8 + w // 2 - 1

    def fill(self, base, light=None, dark=None):
        """The egg in its color, lit from the top left, darker toward the bottom right, outlined."""
        light = light or scale(base, 1.18)
        dark = dark or scale(base, 0.72)
        for y in ROWS:
            for x in range(16):
                if self.inside(x, y):
                    lit = -(x - 7.5) / 5 - (y - 8) / 6.5
                    self.px[x, y] = light if lit > 0.75 else dark if lit < -0.8 else base
        self.outline = scale(dark, 0.7)

    def where(self, predicate, color):
        for (x, y) in list(self.px):
            if self.inside(x, y) and predicate(x, y):
                self.px[x, y] = color

    def put(self, points, color, mirror=False):
        for x, y in points:
            self.px[x, y] = color
            if mirror:
                self.px[15 - x, y] = color

    def stamp(self, rows, colors, top=0):
        """Rows of 16 characters from this height, each one of these colors ("." what is under)."""
        for y, row in enumerate(rows, top):
            for x, char in enumerate(row):
                if char != ".":
                    self.px[x, y] = rgb(colors[char])

    def image(self):
        img = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
        for (x, y), color in self.px.items():
            img.putpixel((x, y), color + (255,))
        # the edge of the egg darker, where it meets the outside (what sticks out keeps its own colors)
        for (x, y) in self.px:
            if self.inside(x, y) and any(not self.inside(x + dx, y + dy) and (x + dx, y + dy) not in self.px
                                         for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                img.putpixel((x, y), self.outline + (255,))
        return img


# --- the gobball family: wool, a face, horns -------------------------------------------------------------------------

def gobball(wool, face, horn, *, horns="curl", crown=False, paint=False, eyes=BLACK, shade=None):
    e = Egg()
    w = rgb(wool)
    e.fill(w, dark=shade and rgb(shade))
    # curls of wool
    e.where(lambda x, y: (x + 2 * y) % 5 == 0 and y < 12, scale(w, 1.1))
    e.where(lambda x, y: (3 * x + y) % 7 == 0 and y < 12, mix(w, rgb(shade), 0.5) if shade else scale(w, 0.85))
    f = rgb(face)
    e.put([(x, y) for x in range(6, 10) for y in range(9, 13)], f)
    e.put([(6, 13), (7, 13), (8, 13), (9, 13)], scale(f, 0.85))
    e.put([(6, 10)], eyes, mirror=False)
    e.put([(9, 10)], eyes)
    e.put([(7, 12), (8, 12)], scale(f, 0.7))
    h = rgb(horn)
    # the horns from the side of the head, curled down (the egg is 8 wide on rows 5 and 6, 10 below)
    if horns == "curl":
        e.put([(3, 6), (2, 6), (1, 7), (1, 8), (2, 9)], h, mirror=True)
        e.put([(2, 8)], scale(h, 0.7), mirror=True)
    elif horns == "nub":
        e.put([(2, 7), (2, 8)], h, mirror=True)
    elif horns == "small":
        e.put([(3, 6), (2, 6), (2, 5), (1, 5)], h, mirror=True)
        e.put([(2, 7)], scale(h, 0.75), mirror=True)
    elif horns == "big":
        e.put([(3, 5), (2, 4), (1, 5), (0, 6), (0, 7), (0, 8), (1, 9), (2, 9)], h, mirror=True)
        e.put([(1, 8), (1, 6), (3, 6)], scale(h, 0.7), mirror=True)
    if paint:
        e.put([(x, 7) for x in range(4, 12)], rgb("#B8302A"))
    if crown:
        gold, dark = rgb("#F4C430"), rgb("#B88A18")
        e.put([(x, 2) for x in range(5, 11)], gold)
        e.put([(5, 1), (7, 1), (8, 1), (10, 1), (5, 0), (10, 0)], gold)
        e.put([(7, 2), (8, 2)], rgb("#C8302A"))
        e.put([(6, 1), (9, 1)], dark)
    return e


# --- the piwis: a little bird -----------------------------------------------------------------------------------------

def piwi(body):
    e = Egg()
    b = rgb(body)
    e.fill(b)
    e.where(lambda x, y: 6 <= x <= 9 and 10 <= y <= 13, mix(b, WHITE, 0.55))
    e.put([(6, 6)], BLACK)
    e.put([(9, 6)], BLACK)
    e.put([(7, 7), (8, 7)], ORANGE)
    e.put([(7, 8)], scale(ORANGE, 0.8))
    e.put([(7, 1), (8, 0), (9, 1)], scale(b, 0.8))
    e.put([(2, 9), (2, 10)], scale(b, 0.85), mirror=True)
    e.put([(6, 15), (9, 15)], ORANGE)
    return e


# --- the snappers: round fish on two legs -----------------------------------------------------------------------------

def snapper(body, belly, fin, *, spots=None, nose=None):
    e = Egg()
    b = rgb(body)
    e.fill(b)
    e.where(lambda x, y: y >= 10 and 5 <= x <= 10, rgb(belly))
    if spots:
        e.put([(4, 4), (10, 9), (5, 11), (11, 6)], rgb(spots))
    e.put([(5, 5), (6, 5), (5, 6)], WHITE)
    e.put([(6, 6)], BLACK)
    e.put([(9, 5), (10, 5), (10, 6)], WHITE)
    e.put([(9, 6)], BLACK)
    e.put([(6, 9), (7, 9), (8, 9), (9, 9)], scale(b, 0.55))
    if nose:
        e.put([(7, 8), (8, 8)], rgb(nose))
    f = rgb(fin)
    e.put([(7, 1), (8, 1), (8, 0)], f)
    e.put([(2, 8), (1, 9)], f, mirror=True)
    e.put([(6, 15), (9, 15)], scale(b, 0.6))
    return e


def sponge():
    e = Egg()
    y = rgb("#FCE454")
    e.fill(y)
    e.where(lambda x, yy: (x * 3 + yy * 5) % 7 == 0, rgb("#D8A824"))
    e.put([(5, 5), (6, 5), (5, 6), (6, 6)], WHITE)
    e.put([(6, 6)], rgb("#3C6CB4"))
    e.put([(9, 5), (10, 5), (9, 6), (10, 6)], WHITE)
    e.put([(9, 6)], rgb("#3C6CB4"))
    e.put([(5, 9), (6, 10), (7, 10), (8, 10), (9, 10), (10, 9)], rgb("#54240C"))
    e.put([(7, 11), (8, 11)], WHITE)
    e.put([(5, 14), (6, 14), (9, 14), (10, 14)], rgb("#84542C"))
    return e


# --- the field plants: a green stem, a flower on top ------------------------------------------------------------------

STEM = "#3C9C3C"


def flower_egg(stem=STEM):
    e = Egg()
    e.fill(rgb(stem))
    return e


def sunflower(*, famished=False):
    e = flower_egg()
    petal, petal_dark = rgb("#F4D23C"), rgb("#D8A020")
    ring = [(x, y) for x in range(2, 14) for y in range(0, 10)
            if 3.2 <= ((x - 7.5) ** 2 + ((y - 4.5) * 1.1) ** 2) ** 0.5 <= 5.2]
    for x, y in ring:
        e.px[x, y] = petal if (x + y) % 3 else petal_dark
    disk = [(x, y) for x in range(4, 12) for y in range(1, 9) if ((x - 7.5) ** 2 + ((y - 4.5) * 1.1) ** 2) ** 0.5 < 3.2]
    e.put(disk, rgb("#543C24"))
    e.put([(x, y) for x, y in disk if (x + y) % 2 == 0], rgb("#3C240C"))
    if famished:
        e.put([(6, 3), (9, 3)], rgb("#E83C24"))
        e.put([(5, 6), (6, 6), (7, 6), (8, 6), (9, 6), (10, 6)], BLACK)
        e.put([(5, 5), (7, 5), (9, 5)], WHITE)
        e.put([(6, 7), (8, 7), (10, 7)], WHITE)
    else:
        e.put([(6, 4), (9, 4)], BLACK)
    e.put([(2, 11), (3, 12), (12, 11), (13, 10)], rgb("#248454"))
    return e


def rose():
    e = flower_egg()
    red, dark, light = rgb("#CC3C24"), rgb("#84240C"), rgb("#E45424")
    bud = [(x, y) for x in range(3, 13) for y in range(0, 9) if ((x - 7.5) ** 2 / 20 + (y - 4.5) ** 2 / 18) <= 1]
    e.put(bud, red)
    e.put([(x, y) for x, y in bud if (x * 2 + y) % 5 == 0], dark)
    e.put([(x, y) for x, y in bud if (x + 3 * y) % 7 == 1], light)
    e.put([(6, 5), (9, 5)], BLACK)
    e.put([(2, 10), (1, 9), (13, 10), (14, 9)], rgb("#248454"))
    return e


def dandelion(*, stem=STEM, puff="#ECEAC4", seed="#B49C6C", face=True):
    e = flower_egg(stem)
    head = [(x, y) for x in range(2, 14) for y in range(0, 10) if ((x - 7.5) ** 2 + (y - 4.5) ** 2) <= 26]
    e.put(head, rgb(puff))
    e.put([(x, y) for x, y in head if (x * 5 + y * 3) % 8 == 0], rgb(seed))
    e.put([(x, y) for x, y in head if (x + y) % 6 == 0], WHITE)
    if face:
        e.put([(6, 5), (9, 5)], BLACK)
        e.put([(7, 7), (8, 7)], rgb("#84542C"))
    return e


def scarecro():
    e = Egg()
    straw = rgb("#E4E4B4")
    e.fill(straw)
    e.where(lambda x, y: x % 3 == 1, rgb("#C8B470"))
    brim, crown_c, band = rgb("#7C5A34"), rgb("#9C7444"), rgb("#FC9C24")
    e.put([(x, 4) for x in range(2, 14)], brim)
    e.put([(x, y) for x in range(5, 11) for y in range(0, 4)], crown_c)
    e.put([(x, 3) for x in range(5, 11)], band)
    e.put([(6, 7), (9, 7)], BLACK)
    e.put([(5, 10), (6, 11), (7, 10), (8, 11), (9, 10), (10, 11)], rgb("#54402C"))
    return e


def guardian():
    e = Egg()
    bark = rgb("#CCB484")
    e.fill(bark)
    e.where(lambda x, y: x % 3 == 0, rgb("#B48454"))
    e.where(lambda x, y: x % 3 == 0 and y % 4 == 1, rgb("#846C3C"))
    leaf, leaf_dark = rgb("#3C9C3C"), rgb("#248454")
    e.put([(5, 1), (6, 0), (7, 1), (8, 0), (9, 1), (10, 2), (4, 2), (6, 2), (8, 2)], leaf)
    e.put([(7, 0), (5, 2), (9, 2)], leaf_dark)
    e.put([(6, 7), (9, 7)], BLACK)
    e.put([(6, 6), (9, 6)], WHITE)
    e.put([(7, 10), (8, 10)], rgb("#846C3C"))
    return e


# --- the Vilinsekts of the Cache de Kankreblath: a shell, antennae, and what they fight with ----------------------------

def insect(shell, body, *, eyes=WHITE):
    e = Egg()
    e.fill(rgb(shell))
    s = rgb(shell)
    # the plates of its shell, and its dark body below
    e.where(lambda x, y: y in (5, 8), scale(s, 0.78))
    e.where(lambda x, y: y >= 11, rgb(body))
    # its antennae, curling out of the top
    e.put([(6, 1), (5, 0), (4, 0)], BLACK)
    e.put([(9, 1), (10, 0), (11, 0)], BLACK)
    e.put([(6, 10), (9, 10)], eyes)
    return e


def roarcher():
    e = insect("#8C2A1C", "#2C2420")
    wood = rgb("#E8D2A0")
    e.put([(12, 3), (11, 4), (10, 5), (9, 6), (8, 7), (7, 8)], wood)
    e.put([(13, 2)], rgb("#B89A64"))
    return e


def pyrasite():
    e = insect("#A8A090", "#4C4440")
    e.where(lambda x, y: y in (3, 6, 9), rgb("#847C70"))
    stick = rgb("#E8C890")
    e.put([(3, 12), (4, 11), (5, 10), (6, 9), (7, 8), (8, 7), (9, 6), (10, 5)], stick)
    e.put([(11, 4), (12, 3), (11, 3)], rgb("#C8302A"))
    return e


def crooket():
    e = insect("#3C4654", "#1C1C24")
    e.put([(9, 3), (10, 4)], rgb("#8CC8B8"))
    pencil = rgb("#F08C28")
    e.put([(13, 1), (13, 2), (13, 3), (13, 4), (13, 5), (13, 6), (13, 7), (13, 8)], pencil)
    e.put([(13, 0)], rgb("#3C3C3C"))
    e.put([(13, 6)], rgb("#3C78C8"))
    button = rgb("#8C5A34")
    e.put([(x, y) for x in range(1, 5) for y in range(8, 12)], button)
    e.put([(2, 9), (3, 10)], rgb("#E8C850"))
    return e


def sacarid():
    e = insect("#6C7C3C", "#2C241C")
    e.where(lambda x, y: (x + y) % 4 == 0 and y < 9, rgb("#8C9C4C"))
    fist = rgb("#3C3428")
    e.put([(0, 10), (1, 10), (0, 11), (1, 11), (2, 11), (1, 12)], fist)
    e.put([(15, 10), (14, 10), (15, 11), (14, 11), (13, 11), (14, 12)], fist)
    return e


def dustmight():
    e = Egg()
    dust = rgb("#9C9C94")
    e.fill(dust)
    e.where(lambda x, y: (x * 3 + y * 5) % 7 == 0, rgb("#BCBCB4"))
    e.where(lambda x, y: (x * 5 + y) % 9 == 0, rgb("#7C7C74"))
    e.put([(4, 1), (11, 1), (2, 4), (13, 4)], rgb("#8C8C84"))
    e.put([(5, 6), (6, 6), (5, 7), (6, 7), (9, 6), (10, 6), (9, 7), (10, 7)], rgb("#F0D040"))
    e.put([(6, 7), (9, 7)], BLACK)
    e.put([(6, 10), (7, 10), (8, 10), (9, 10)], rgb("#3C3434"))
    return e


def gluwax():
    e = insect("#7C5C3C", "#2C2018", eyes=rgb("#E89CA8"))
    e.where(lambda x, y: y in (3, 6, 9), rgb("#9C8064"))
    stick = rgb("#F0E8D4")
    e.put([(13, y) for y in range(2, 13)], stick)
    e.put([(12, 0), (13, 0), (14, 0), (12, 1), (13, 1), (14, 1)], WHITE)
    e.put([(12, 13), (13, 13), (14, 13), (12, 14), (13, 14), (14, 14)], rgb("#E8A040"))
    return e


def kickroach():
    e = insect("#6C2C1C", "#24140C", eyes=rgb("#F0D040"))
    e.where(lambda x, y: y in (3, 6, 9) and 4 <= x <= 11, rgb("#8C4428"))
    # the ring it spins like a hula hoop, around its middle
    gold, dark = rgb("#F4C430"), rgb("#B88A18")
    e.put([(x, 8) for x in range(1, 15)], gold)
    e.put([(1, 7), (14, 7), (0, 8), (15, 8), (1, 9), (14, 9)], dark)
    e.put([(7, 7), (8, 7)], rgb("#8CE0F0"))
    return e


# --- the mobs of the forest of Astrub: a face, and what stands above it ------------------------------------------------

def prespic():
    e = Egg()
    e.fill(rgb("#C8641C"))
    # quills in tufts (L their tip, O, B their root) falling on the snub face f F, its eyes W K and its black nose
    e.stamp([
        ".......O........",
        "....L..LO..O....",
        "....LO.LLO.LO...",
        "..L.LLBLLOBLO.O.",
        "..LLLLBLLOBLOOO.",
        "...LLOBLLOBOOO..",
        ".L.BLBBBLBBBOB.O",
        "..LLBLLBBLLBBOO.",
        "..LLLLLOLLLOLOO.",
        "...LLOLLLLOLOO..",
        "...BLBBLLBBLBB..",
        "...BWWKffKWWB...",
        "...FFWKffKWFF...",
        "....FffKKffF....",
    ], {"L": "#FC9C34", "O": "#E87C20", "B": "#984A10", "f": "#DCC48C", "F": "#A88A54", "W": "#FCF4E4", "K": "#24180F"})
    return e


def boar():
    e = Egg()
    e.fill(rgb("#7C5A30"))
    # the crest of leaves l g G, the brows K over the eyes Y, the tusks W w, the snout R r
    e.stamp([
        ".......g........",
        "......gG.g......",
        ".....gGGgl......",
        "...b.gGlGgg.b...",
        "...bblGGlGlbb...",
        "....b.gGGl.b....",
        "......lGgl......",
        "..W.KK.gl.KK.W..",
        "..WWYKK..KKYWW..",
        ".WWW.Y.bb.Y.WWW.",
        ".WWWw.RRRR.wWWW.",
        ".wWWw.KRRK.wWWw.",
        "..www.rrrr.www..",
    ], {"l": "#2A2818", "g": "#4C4428", "G": "#6C6038", "b": "#4C3218", "K": "#24180F", "Y": "#FCECC4", "W": "#F8F2E6",
        "w": "#CDBE9E", "R": "#D8542C", "r": "#94301A"})
    return e


def miliboowolf():
    e = Egg()
    e.fill(rgb("#8C4620"))
    # the long ears e E in the fur h m d, the pale mask f, the glowing eyes W in their dark rings K, the fangs
    e.stamp([
        "...e........e...",
        "...ee......ee...",
        "...eEe....eEe...",
        "...eEemddmeEe...",
        "..h.eEmmmmEe.h..",
        "..hmeEmffmEemh..",
        ".hdKWKffffKWKdh.",
        "...KWWKffKWWK...",
        "..hmKKfKKfKKmh..",
        "...mfffKKfffm...",
        "...hffffffffh...",
        "..cmKWKKKKWKmc..",
        "..cdKWKWWKWKdc..",
        "....dmKKKKmd....",
    ], {"e": "#E8D094", "E": "#A88450", "h": "#A85A2C", "m": "#8C4620", "d": "#5C2A10", "f": "#DCC48C", "K": "#24140C",
        "W": "#FFFFFF", "c": "#D8C08C"})
    return e


def squirrol():
    e = Egg()
    e.fill(rgb("#EC8828"))
    # the tail t T behind it, rolled in a spiral s S, the ears e i, the sly eyes W under their lids K
    e.stamp([
        "..tttttt........",
        ".tttttttTT....e.",
        "ttttSSStTTT..ee.",
        "tttSSSSStTTTeie.",
        "ttSesssSSTTeiie.",
        "ttSeeSsSSTTeie..",
        "tTSeieSSSTeeie..",
        ".TTeiieTTT.ee...",
        "..TTeieT........",
        "....KK....KK....",
        "....WKK..KKW....",
        ".....WK..KW.....",
        ".......KK.......",
    ], {"t": "#FCA038", "T": "#CC6C18", "s": "#863A0E", "S": "#B45418", "e": "#FCAC50", "i": "#7C340C", "K": "#2C160A",
        "W": "#FFFFFF"})
    return e


# --- the mobs of the undergrounds and sewers of Astrub ------------------------------------------------------------------

def sick_tofu():
    e = Egg()
    e.fill(rgb("#E0CCA0"))
    # the hairs L l on its head, the heavy lids T t over the eyes W K, the beak Y y, the wings C, the feet R
    e.stamp([
        "..L....L...L....",
        "...L...L..L.....",
        "...Ll..l.lL.....",
        "....ll.lll......",
        "................",
        "................",
        "...TTTT..TTTT...",
        "...TttT..TttT...",
        "..CttttttttttC..",
        ".CCWWKK..KKWWCC.",
        ".CCWWKKYYKKWWCC.",
        ".CC..YYYYYY..CC.",
        "......yyyy......",
        "................",
        ".....RR..RR.....",
        "....RRR..RRR....",
    ], {"L": "#F4DCA4", "l": "#B8945C", "T": "#D8A474", "t": "#A46C40", "W": "#FCFCFC", "K": "#1C1814", "Y": "#FCE8B4",
        "y": "#C8A468", "C": "#ECD4A4", "R": "#A84424"})
    return e


def arachnee(light, body, face, colors):
    """A spider: its tuft l m on its dark fur, its legs P p on the sides, and its face."""
    e = Egg()
    e.fill(rgb(body))
    legs = {"P": "#A48C88", "p": "#6C5854"}
    e.stamp([
        "......l.........",
        ".....llllll.....",
        "..l..lllllll....",
        "..llllllllll.l..",
        "...lllllllllll..",
        "..mllllllllllm..",
        "...mlmllllmlmm..",
    ], {"l": light, "m": "#%02X%02X%02X" % mix(rgb(light), rgb(body), 0.5)})
    e.stamp([
        ".PP..........PP.",
        "PPp..........pPP",
        "Pp............pP",
        "Pp............pP",
        "p..............p",
    ], legs, top=10)
    e.stamp(face, colors, top=6)
    return e


def sick_arachnee():
    # red sores s, the lids K over the eyes W R, the fangs F and what drips from them G
    return arachnee("#8CB4A0", "#4C7060", [
        "............s...",
        "...KKKK..KKKK...",
        "...KKKK..KKKK...",
        "...WRRW..WRRW...",
        "....WWW..WWW....",
        "................",
        "....FF....FF....",
        "....F.....GG....",
        "..........G.....",
    ], {"s": "#D06450", "K": "#5C2C24", "W": "#F4E8C0", "R": "#8C1414", "F": "#E4CC9C", "G": "#B4F070"})


def arachnausea():
    # the round eyes W K in their red rim R, the fangs F
    return arachnee("#84B018", "#3C6C0C", [
        "....RR....RR....",
        "...RWWR..RWWR...",
        "..RWWKWRRWKWWR..",
        "..RWWKWRRWKWWR..",
        "...RWWR..RWWR...",
        "....RR....RR....",
        "....FF....FF....",
        "....F......F....",
    ], {"R": "#B44420", "W": "#F8ECC4", "K": "#14100C", "F": "#E4CC9C"})


def arachmutated():
    e = Egg()
    e.fill(rgb("#5C5A14"))
    # eyes W K of every size in their dark rings V, the thin legs b y k
    e.stamp([
        "...WWV....VWW...",
        "...WKV....VKW...",
        "...VVV....VVV...",
        "................",
        "...VVV..........",
        "..VWWWV..VVV....",
        "..VWKWV.VWWWV...",
        "..VWWWVVWWWWWV..",
        "...VVV.VWWKKWV..",
        ".......VWWKKWV..",
        ".b.VVV..VWWWV.b.",
        "b.VWWV...VVV...b",
        "y.VWKV.........y",
        "k..VVV.........k",
        "k...b..b..b....k",
        "....k..k..k.....",
    ], {"W": "#F8F0C8", "K": "#100C10", "V": "#24182C", "b": "#2C5C84", "y": "#7C7418", "k": "#181818"})
    return e


def strubian_milirat():
    e = Egg()
    e.fill(rgb("#7C7850"))
    # the tall ears K E, the hair h H down to the snout R, the eyes W in their black rings K, the orange armor O o, the
    # lance S T B
    e.stamp([
        ".K............K.",
        ".KE..........EK.",
        ".KEE..hh....EEK.",
        "..KEEhhHh..EEK..",
        "..KEEhHHHhhEEK..",
        "...KEhHHHHhEK...",
        "...KKKhHHhKKK.S.",
        "...KWWKHHKWWK.S.",
        "...KWKKHHKKWKSTS",
        "...KKK.HH.KKK.T.",
        "...oOOOHHOOOo.B.",
        "...OOOORROOOO.B.",
        "...ooooRRoooo.B.",
        "...OOOOrrOOOO.B.",
        "....oooooooo..B.",
        "..............B.",
    ], {"K": "#1C1820", "E": "#988C70", "h": "#A09C70", "H": "#D0CCA8", "W": "#FCE4C0", "R": "#A85048", "r": "#7C3430",
        "O": "#E07C38", "o": "#A85020", "S": "#E4E4E0", "T": "#9C9C98", "B": "#8C4C28"})
    return e


def strubian_raeman():
    e = Egg()
    e.fill(rgb("#544438"))
    # the purple hair p P, the skull S s K on its forehead, the ears o O, the eyes Y, the muzzle M and its nose V
    e.stamp([
        "..p..p..p...p...",
        "..pP.pPpP.pPp...",
        "...PPSSSSSPP..p.",
        ".pPPSSSSSSSPPP..",
        "..PPSKKSKKSPPp..",
        "PP.PSKKSKKSPP.PP",
        "POOPPSSKSSPPPOOP",
        ".POOPSsSsSPPOOP.",
        "..PKKKKMMKKKKP..",
        "...KYYKMMKYYK...",
        "...KYKKMMKKYK...",
        "....KKMMMMKK....",
        "......MMMM......",
        "......mVVm......",
        ".......Vv.......",
    ], {"p": "#B04C94", "P": "#7C2C6C", "S": "#F4F0A8", "s": "#A8A060", "K": "#1C1418", "o": "#7C2C6C", "O": "#E09064",
        "Y": "#F4ECA0", "M": "#DCD8CC", "m": "#A8A098", "V": "#B04C94", "v": "#7C2C6C"})
    return e


def strubian_sickrat():
    e = Egg()
    e.fill(rgb("#988C68"))
    # the long ears A B, the pale top of its head w G with its pustules y, the green lids D over the eyes Y, the muzzle
    e.stamp([
        "A..............A",
        "AA............AA",
        "BAA...wwww...AAB",
        "BBAA.wwyywG.AABB",
        ".BBAAwwyywwAABB.",
        "..BBDDwwwwDDBB..",
        "...DDDDwwDDDD...",
        "...DDDDwGDDDD...",
        "...DYYDGGDYYD...",
        "...DYKYGGYKYD...",
        "....DDDGGDDD....",
        ".......GG.......",
        ".......gG.......",
        ".......AA.......",
        ".......wA.......",
    ], {"A": "#A8C4C0", "B": "#7C7054", "w": "#F0F8E0", "G": "#C0DC98", "g": "#94B468", "y": "#E4E460", "D": "#1C5044",
        "Y": "#D8E818", "K": "#14140C"})
    return e


def strubian_kolerat():
    e = Egg()
    e.fill(rgb("#A8845C"))
    # the bat ears K R, the pale band C down to the nose N, the lids K over the orange eyes Y O
    e.stamp([
        "K..............K",
        "KR............RK",
        "KRR...CCCC...RRK",
        "KRRR..CCCC..RRRK",
        "RKRRR.CCCC.RRRKR",
        "RRKKRR.CC.RRKKRR",
        "RR.KKKKCCKKKK.RR",
        "R..KKKKCCKKKK..R",
        "...YYKKCCKKYY...",
        "...YYKYCCYKYY...",
        "...OOKONNOKOO...",
        "....OO.NN.OO....",
        ".......nn.......",
        "......CCCC......",
    ], {"K": "#1C1618", "R": "#8C4440", "C": "#F8ECD0", "Y": "#FCC428", "O": "#E08C14", "N": "#B05C54", "n": "#7C3834"})
    return e


def sewer_arachnee():
    # the angry eyes Y y and their red pupils R, the fangs F
    return arachnee("#747C88", "#383C48", [
        "...Y........Y...",
        "...YYY....YYY...",
        "...YYYR..RYYY...",
        "...YYRY..YRYY...",
        "....yyy..yyy....",
        "................",
        "....FF....FF....",
        "....F......F....",
    ], {"Y": "#FCE818", "y": "#C8A010", "R": "#D41C1C", "F": "#E4CC9C"})


def tiny_arachnee():
    # nothing but two wide eyes W K
    return arachnee("#78A8A4", "#2C4844", [
        "...WW......WW...",
        "...WWWW..WWWW...",
        "...WKKWWWWKKW...",
        "...WKKKWWKKKW...",
        "...WWKKWWKKWW...",
        "....WWW..WWW....",
    ], {"W": "#FCFCFC", "K": "#141414"})


# --- the mobs of Incarnam: pale cousins of the mobs of Astrub, living fires, water and bones --------------------------

# the rims of the eyes of every living fire
TEAL = "#2C9C9C"


def living_fire(flame, light, dark, rows):
    """A fire whose pale heart c g w shows low in front, with its round eyes W K in their teal rims T."""
    e = Egg()
    e.fill(rgb(flame), rgb(light), rgb(dark))
    e.outline = rgb(dark)
    e.stamp([
        "......cccc......",
        ".....cggggc.....",
        "....cggwwggc....",
        "....cwwwwwwc....",
        "....cwwwwwwc....",
        "....cwwwwwwc....",
        ".....cwwwwc.....",
    ], {"c": light, "g": "#B8FCCC", "w": "#FFFFFF"}, top=6)
    e.stamp(rows, {"f": flame, "d": dark, "T": TEAL, "W": "#FFFFFF", "K": "#101414"})
    return e


def high_heat():
    # a pointed flame, a lick of it on one side
    return living_fire("#58F0B4", "#A4FCD4", "#2CC08C", [
        "........f.......",
        ".......ff.......",
        "................",
        "................",
        "...f............",
        "..ff............",
        "..fff...........",
        "................",
        ".....TT..TT.....",
        "....TWWTTWWT....",
        "....TWKTTKWT....",
        ".....TT..TT.....",
    ])


def bonfire():
    # its top rolls over to the side and lets go of a spark
    return living_fire("#CEF884", "#E4FCB4", "#94C848", [
        "....fff......f..",
        "...ffffd....f...",
        "...fff..........",
        "...fff..........",
        "...fff..........",
        "................",
        "................",
        "................",
        "....TTT..TTT....",
        "....TWWTTWWT....",
        "....TWKTTWKT....",
        "....TTT..TTT....",
    ])


def firebrain():
    # a flame in three points, and an angry look
    return living_fire("#28FCEC", "#A0FFF4", "#08B4C4", [
        ".......ff.......",
        "......ffff......",
        ".....f....f.....",
        "..f...d..d...f..",
        "..f..ddffdd..f..",
        "..ff.d.ff.d.ff..",
        "..ff........ff..",
        "....T......T....",
        "....TTT..TTT....",
        "....TWTTTTWT....",
        "....TWKTTKWT....",
        ".....TT..TT.....",
    ])


def will_o_the_wisp():
    # the palest, its thin top bends and lets go of a drop of fire
    return living_fire("#B4FCF8", "#E0FFFC", "#68CCD0", [
        "....ff...ff.....",
        "....f...ff......",
        ".......ff.......",
        "................",
        "................",
        "................",
        "................",
        ".....TT..TT.....",
        "....TWWTTWWT....",
        "....TWKTTKWT....",
        "....TWWTTWWT....",
        ".....TT..TT.....",
    ])


def cloud_gobball(wool, shade, horn, hoof, look, colors):
    """A gobball in a fleece of cloud: no bare face, only its eyes in the wool."""
    e = gobball(wool, shade, horn, horns="small", shade=shade)
    e.put([(6, 1), (7, 1), (4, 3), (4, 4), (2, 10), (2, 11)], rgb(wool), mirror=True)
    e.stamp(look, {"s": shade, "w": wool, "K": "#181C1C", "i": "#FFFFFF", **colors}, top=8)
    e.put([(5, 15), (6, 15)], rgb(hoof), mirror=True)
    return e


def little_gobball():
    # the heavy blue lids L l over its eyes E K
    return cloud_gobball("#F0FAFC", "#A8D8E4", "#D4CCBC", "#6C9C80", [
        "....LLLwwLLL....",
        "....LlLwwLlL....",
        "....EKKssKKE....",
        ".....EEssEE.....",
        "......ssss......",
        "......ssss......",
    ], {"L": "#64B4D8", "l": "#9CD8EC", "E": "#F0DCB4"})


# the wide eyes E of the young ones, nearly all pupil K, with a glint i
YOUNG_LOOK = [
    "....EEEwwEEE....",
    "....EiKssiKE....",
    "....EKKssKKE....",
    "....EEEssEEE....",
    "......ssss......",
    "......ssss......",
]


def young_white_gobbly():
    return cloud_gobball("#F4FCFC", "#98DCEC", "#7C9C8C", "#5C9474", YOUNG_LOOK, {"E": "#F0E4C8", "K": "#34443C"})


def young_black_gobbly():
    return cloud_gobball("#7C9C8C", "#34443C", "#C4D0D8", "#C4DCE0", YOUNG_LOOK, {"E": "#F4E8CC", "K": "#1C2824"})


def ethereal_gobbalator():
    e = gobball("#F0FAFC", "#B4DCE4", "#4C5E53", horns="nub", shade="#A4D4E0")
    # the huge carved horns D M, pale at their tips t, the scars k, the blue lids L, the petals p P of its beard and tail
    e.stamp([
        "...p.P.p........",
        "...PpPpP........",
        "....PpP.........",
        "................",
        ".........k......",
        ".DDD......k.DDD.",
        "DDMDD......DDMDD",
        "DMDDD......DDDMD",
        "DMDMDLLwwLLDMDMD",
        "DMMMDLKwwKLDMMMD",
        "DDDDDtwwwwtDDDDD",
        ".DDDttwwwwttDDD.",
        "..Dt..pPPp..tD..",
        "....pPPppPPp....",
        ".....pPPPPp.....",
        "......p..p......",
    ], {"D": "#4C5E53", "M": "#A4BCB0", "t": "#E4ECE8", "k": "#3C3C34", "w": "#E4F4F8", "L": "#58A8D0", "K": "#182028",
        "p": "#FFFFFF", "P": "#90CCE0"})
    return e


def chimeric_tofu():
    e = Egg()
    e.fill(rgb("#B4DCE8"), rgb("#D4EEF4"), rgb("#84BCCC"))
    # the feathers F f on its head, the huge eyes W K in their rings r, the beak Y y, the wings C c, the green feet G
    e.stamp([
        ".........F......",
        "....F...FF......",
        "....FF..FFf.....",
        ".....FfFFf......",
        "................",
        "....rrr..rrr....",
        "...rWWWrrWWWr...",
        "...WWWWrrWWWW...",
        "...WWKKrrKKWW...",
        ".CCWWKKrrKKWWCC.",
        ".CCrWWWYYWWWrCC.",
        "..c.rrYYYYrr.c..",
        "......yyyy......",
        "................",
        ".....GG..GG.....",
        "....GGG..GGG....",
    ], {"F": "#98CCDC", "f": "#6CA4B8", "r": "#7CB0C0", "W": "#FFFCF0", "K": "#344840", "Y": "#E4F4F8", "y": "#7CB0C0",
        "C": "#C4E4EC", "c": "#8CC0D0", "G": "#8CF0B0"})
    return e


# the stem and the roots the plants of Incarnam walk on
GREY_STEM, GREY_ROOT = "#7C9490", "#4C605C"


def frightened_dandelion():
    e = dandelion(stem=GREY_STEM, puff="#E4E8DC", seed="#DCE0D4", face=False)
    # the seeds all around its glassy ball, its eyes W K ringed with purple V, its sad mouth m
    e.put([(x, y) for x in range(16) for y in range(10) if 26 < (x - 7.5) ** 2 + (y - 4.5) ** 2 <= 38 and (x + y) % 2],
          rgb("#C4CCC8"))
    e.stamp([
        "....VVV..VVV....",
        "...VWWW..WWWV...",
        "...VWKK..KKWV...",
        "...VWKK..KKWV...",
        "....VVV..VVV....",
        "................",
        ".......mm.......",
        "......m..m......",
    ], {"V": "#8C7C94", "W": "#FFF8E8", "K": "#241C1C", "m": "#34403C"}, top=1)
    e.put([(5, 15), (10, 15)], rgb(GREY_ROOT))
    return e


def fragile_rose():
    e = flower_egg(GREY_STEM)
    # the heart of the flower Q q, the lids L over the angry eyes W K, the petals p P open under it
    e.stamp([
        "......qQQq......",
        "....qQQqqQQq....",
        "...pQqqQQqqQp...",
        "..ppqQQqqQQqpp..",
        "..pLLqqqqqqLLp..",
        "..pLLLLqqLLLLp..",
        "..pVWWLLLLWWVp..",
        "..pVWKKLLKKWVp..",
        ".ppPVVVppVVVPpp.",
        "ppPppppPPppppPpp",
        ".ppp.PppppP.ppp.",
        "......p..p......",
    ], {"Q": "#58CCC0", "q": "#C8FCF4", "L": "#68E0D4", "V": "#5C7470", "W": "#FFF8EC", "K": "#241C1C", "p": "#F4FFFF",
        "P": "#A8E0DC"})
    e.put([(5, 15), (10, 15)], rgb(GREY_ROOT))
    return e


def small_sunflower():
    e = flower_egg(GREY_STEM)
    # the long petals p P around its dark face d D, the eyes W K ringed with purple V, the wide mouth M m
    e.stamp([
        "...pp..pp.pp....",
        "...ppP.pp.Pp.pp.",
        ".pp.pPdDDdPpppp.",
        ".pppPdddddDPpp..",
        "...PdWWddWWdP...",
        "ppppdWKddKWdpppp",
        "pppPdVVddVVdPppp",
        "...PdMMMMMMdP...",
        "..ppPMKKKKMPpp..",
        ".ppppPMmmMPpppp.",
        ".pp.pppPPppp.pp.",
        "....pp.pp.pp....",
    ], {"p": "#F8FFFF", "P": "#A8E0E0", "d": "#3C4C44", "D": "#2C3430", "W": "#FFF4DC", "K": "#1C1414", "V": "#6C3C64",
        "M": "#84A898", "m": "#E8FCEC"})
    e.put([(5, 15), (10, 15)], rgb(GREY_ROOT))
    return e


def gloot(rows, colors):
    """Living water: a blue body under a clear skin s, lit by a pink glint i."""
    e = Egg()
    e.fill(rgb("#2CA8BC"), rgb("#54E0E0"), rgb("#2C74A0"))
    e.outline = rgb("#80BCD0")
    e.stamp(rows, {"s": "#80BCD0", "p": "#3888A8", "P": "#2C6884", "i": "#FCE4F0", "c": "#44D0D4", "C": "#2C98AC",
                   "K": "#0C1818", "W": "#FFFFFF", **colors})
    return e


def lil_gloot():
    # its huge eyes W K, which do not look the same way, and the puddle p P it drags
    return gloot([
        "................",
        "................",
        "................",
        "......ii........",
        "....rrr..rrr....",
        "...rWWWrrWWWr...",
        "..rWWKKWrWWWWr..",
        "..rWWKKWrKKWWr..",
        "..rWWWWWrKKWWr..",
        "...rWWWrrWWWr...",
        "....rrr..rrr....",
        "pp............pp",
        "pPP..........PPp",
        "pPPPp......pPPPp",
        ".ppPPPppppPPPpp.",
        "....pppppppp....",
    ], {"r": "#2C5464"})


def pliplop():
    # the eyes E K in their dark rims T, a red nose r, the open mouth R with two teeth, the drops c C around it
    return gloot([
        "................",
        "................",
        "................",
        "......ii........",
        "..c.............",
        ".cC.TTT..TTT..c.",
        "....EEETTEEE....",
        "....EEKTTKEE....",
        "....EEKrrKEE.cc.",
        "....TTT..TTTcccC",
        "....KKKKKKKK.CC.",
        ".cc.KWRRRRWK....",
        "cccC.KRRRRK.....",
        ".CC...KKKK...cc.",
        ".............CC.",
    ], {"T": "#1C7484", "E": "#FCF4DC", "r": "#B46458", "R": "#A42420"})


def splatch_fountain():
    # a tall dome under a thick skin s S, eyes shut k, sulking, drops c C in its puddle
    e = gloot([
        ".....ssssss.....",
        "....sSSSSSSs....",
        "...sSS....SSs...",
        "...sS.iii..Ss...",
        "..sSS.ii...SSs..",
        "..sS........Ss..",
        "..sSKK....KKSs..",
        "..sS..K..K..Ss..",
        ".sS.bb....bb.Ss.",
        ".sS....KK....Ss.",
        ".sS...K..K...Ss.",
        ".sS..K....K..Ss.",
        "sScc........c.Ss",
        "sccCC......cccCs",
        "ssCCSSSSSSSSCCss",
        "..ssssssssssss..",
    ], {"S": "#4C9CB8", "b": "#ACC8F0"})
    e.outline = rgb("#2C8CA4")
    return e


# the chapardams: their fur A a, their shut eyes k, their mouth K W R r, their pink nose n, the eyes T K of their fires
CAT = {"A": "#F4FAFA", "a": "#78B8CC", "k": "#34444C", "K": "#241416", "W": "#FFFFFF", "R": "#A01C1C", "r": "#C84038",
       "n": "#F09C90", "T": TEAL, "f": "#A8FCF8", "g": "#B8FCCC", "w": "#FFFFFF"}


def acrocat():
    e = Egg()
    e.fill(rgb("#C4E4EC"), rgb("#F0F8F8"), rgb("#88C4D4"))
    # the living fire f w it hangs from by both arms A, its ears, its shut eyes k, its mouth R wide open, its tail
    e.stamp([
        ".......f........",
        "......fff.f.....",
        ".....ffffff.....",
        "..A..fggggf..A..",
        "..AA.TKggKT.AA..",
        "..AaATTwwTTAaA..",
        "..AaaAffffAaaA..",
        "...AAAAffAAAA...",
        "....kk....kk....",
        "................",
        "....KKKKKKKK....",
        "....KWRRRRWK....",
        ".....KRRRRK.....",
        "......KrrK......",
        "............a...",
        ".........aaa....",
    ], CAT)
    return e


def tigrimas():
    e = Egg()
    e.fill(rgb("#E8F4F4"), rgb("#FFFFFF"), rgb("#B4DCE4"))
    # the ears A a, the tail, the laugh R from ear to ear, and the fire f w under its front paws
    e.stamp([
        ".a..A......A....",
        "a...AA....AA....",
        "a...AaA..AaA....",
        "a...............",
        ".a...kk..kk.....",
        "..a.............",
        "....KKKKKKKK....",
        "....KWRRRRWK.f..",
        "..f..KRRRRK..f..",
        ".ff...KKKK...ff.",
        ".ffA........Aff.",
        ".fAATTffffTTAAf.",
        ".ffTWKTggTKWTff.",
        "..fTWWTwwTWWTf..",
        "..fffTTwwTTfff..",
        "....ffffffff....",
    ], CAT)
    return e


def purrsnikit():
    e = Egg()
    e.fill(rgb("#E0F0F4"), rgb("#FFFFFF"), rgb("#A4D4E0"))
    # asleep, with its three living fires: the pale one f at the end of its tail, the green one G, the yellow one Y
    e.stamp([
        "..f.............",
        ".ff..A....A.....",
        "ffff.AA..AA..Y..",
        "TfTf.........YY.",
        "ffffa.......YYY.",
        ".aa.........TYTY",
        ".a..k.k..k.kYYYY",
        ".a...k....k..YY.",
        ".aa....nn.......",
        ".gaa..k..k......",
        "gGg....kk.......",
        "GGGg............",
        "TGTG............",
        "GGGG............",
        ".GG.............",
        ".....AA..AA.....",
    ], {**CAT, "G": "#44ECA8", "g": "#44ECA8", "Y": "#C8F470"})
    return e


def aminita():
    e = Egg()
    e.fill(rgb("#E4F0F0"), rgb("#FFFFFF"), rgb("#A8D4DC"))
    # the tall cap: its pale top w, its greens l G D, its teal spots s; its eyes W K ringed with green
    e.stamp([
        "......wwww......",
        ".....wwwwww.....",
        "....lwwwwwwl....",
        "...llwwwwlGll...",
        "..lslllllGssGl..",
        ".lGslGllGlssGlG.",
        ".GGllGllGllGGlG.",
        "DGDlGGlGGlGGDlGD",
        "DDDGDDlDDDGDDDDD",
        ".D.DD.DD.DD.DDD.",
        "....DWWDDWWD....",
        "....DWKDDKWD....",
        "..A..DD..DD..A..",
        "..a..........a..",
        "................",
        "....wGw..wGw....",
    ], {"w": "#F0FFF0", "l": "#A4FCB4", "G": "#5CEC88", "D": "#28C860", "s": "#3CA48C", "W": "#FFFFFF", "K": "#101814",
        "A": "#E4F0F0", "a": "#A8D4DC"})
    return e


# the bones of the chafers: H h d, the hollows K of their skull, the light B in its eyes
BONES = {"H": "#FEF4E4", "h": "#ECDCCC", "d": "#B89C8C", "K": "#1C1614", "B": "#58D4E4"}


def chafer(gear, colors, *, bones=None, top=7):
    """A grinning skull under its heavy brows, and the gear which tells the chafer."""
    bones = {**BONES, **(bones or {})}
    e = Egg()
    e.fill(rgb(bones["h"]), rgb(bones["H"]), rgb(bones["d"]))
    e.stamp([
        "...HHHH..HHHH...",
        "....KKKHHKKK....",
        "....KBKHHKBK....",
        "....KKdhhdKK....",
        "....hhhKKhhh....",
        "....KHKHHKHK....",
        "....dKHKKHKd....",
    ], bones, top=top)
    e.stamp(gear, {**bones, **colors})
    return e


# the crack c in the bare skull of the novice, and its huge notched sword: blade S s, back D, guard G
NOVICE = [
    "................",
    "...............S",
    ".......c......SS",
    "........c....DSS",
    ".......c.....DSs",
    "......cc.....DSS",
    ".............DSs",
    "............DSS.",
    "............DS..",
    "............DSs.",
    "............DS..",
    "............DSs.",
    "...........GGGG.",
    ".............g..",
    ".............g..",
]


def chafer_novice():
    return chafer(NOVICE, {"c": "#D8B484", "S": "#E8E8E8", "s": "#A8A8A8", "D": "#3C3430", "G": "#3C3430",
                           "g": "#7C9478"})


def chafer_sneak():
    # the same one, a ghost
    return chafer(NOVICE, {"c": "#5C9C94", "S": "#8CCCC4", "s": "#5C9C94", "D": "#285C58", "G": "#285C58",
                           "g": "#40807C"},
                  bones={"H": "#A4DCD4", "h": "#74B4AC", "d": "#447C74", "K": "#1C4440", "B": "#D0FCF4"})


def chafer_scout():
    # the dark hood O o and its lining L, the arrows F in their quiver q, its bow of bone b and the string t
    e = chafer([
        ".F..F...........",
        "FFF.FF..........",
        "FF.FFFooOo......",
        ".qFFqOOOOOo.b...",
        ".qqqoOOOOOOo.bb.",
        "...OOOLLLLOOOtb.",
        "..OOOLHHHHLOOtbb",
        "..OOLHHhhHHLO.tb",
        "..OOLKKHHKKLO.tb",
        "..OOLKYHHYKLO.tb",
        "..OOLhhKKhhLOtbb",
        "..OOLLKHHKLLOtb.",
        "..oOOLHKKHLOObb.",
        "..ooOOLLLLOOob..",
        "...oooOOOOooo...",
        "....oo....oo....",
    ], {"O": "#2C383C", "o": "#1C2426", "L": "#8C8474", "F": "#F4E4B0", "q": "#C87C34", "b": "#E4CFC0", "t": "#788084",
        "Y": "#D4E428"})
    e.outline = rgb("#1C2426")
    return e


def chafer_pikeman():
    # the olive helmet O o and its spikes Y, its golden rim G, the spear: blade S s, skull H K, shaft p; the shield P e
    return chafer([
        "......Y..Y....s.",
        ".....YYYYY...Ss.",
        ".....OOGYY...Ss.",
        ".....OOGGYY..Ss.",
        "....OOOGGooo.Ss.",
        "...OOOOGGoooHHH.",
        "..GGGGGGGGGGKHK.",
        "..gGHHHHHHHGgHH.",
        "...GKKKHHKKKG.p.",
        "PPPPPBKHHKBKG.p.",
        "PoOOPKdhhdKKG.p.",
        "PeeePhhKKhhh..p.",
        "PeoePHKHHKHK..p.",
        "PoeOPKHKKHK...p.",
        "PoOOP.........p.",
        "PPPPP.........p.",
    ], {"O": "#6C7418", "o": "#484C08", "Y": "#B0BC28", "G": "#E89C28", "g": "#B87418", "S": "#D8D8D8", "s": "#8C8C8C",
        "p": "#4C3824", "P": "#6C5838", "e": "#F0AC3C"}, top=8)


def chafer_sergeant():
    # the dark red helmet M m, its red crest R, its skull H K, its golden rim G, the cape C and the curved sword S s
    return chafer([
        ".....RRRRR......",
        ".....RQRQR......",
        "......GGGG.....S",
        ".....mMMMMm...SS",
        "....mMHHHHMm..Ss",
        "...mMMKHHKMM.SSs",
        "..GGGGHKKHGGGSs.",
        "..gGGGGGGGGGGSs.",
        "...GKKKHHKKKGSs.",
        "..CGKBKHHKBKGSs.",
        ".CCGKKdhhdKKGSS.",
        ".CQ.hhhKKhhh.Ss.",
        "CCQ.KHKHHKHKGGGG",
        "CQC.dKHKKHKdC.q.",
        "CCQC........Cqq.",
        "CQ.C........C...",
    ], {"M": "#6C3834", "m": "#4C2420", "R": "#E01C1C", "Q": "#8C0C0C", "G": "#E8A42C", "g": "#B87418", "C": "#6C1010",
        "S": "#E4E4E4", "s": "#8C8C8C", "q": "#6C1010"}, top=8)


def kardorib():
    e = Egg()
    e.fill(rgb("#E4CBBC"), rgb("#FEF4E4"), rgb("#B49080"))
    # the spines S s of its back, its curled horns N n, its hollow eyes K, its muzzle m and the fangs W
    e.stamp([
        "....S...S...S...",
        "....Ss..Ss..Ss..",
        "....ss..ss..ss..",
        ".NNN........NNN.",
        "NNnNN......NNnNN",
        "Nn.nNN....NNn.nN",
        "Nn...NN..NN...nN",
        "NN............NN",
        "nNN.HHH..HHH.NNn",
        ".nn.KKKHHKKK.nn.",
        "....KKHmmHKK....",
        "...WhHmmmmHhW...",
        "...WKmKmmKmKW...",
        "...WWKWKKWKWW...",
        "....WKWKKWKW....",
        "......W..W......",
    ], {"S": "#FEF4E4", "s": "#D0B4A4", "N": "#A47464", "n": "#744C40", "K": "#241816", "H": "#FEF4E4", "h": "#E4CBBC",
        "m": "#D09C88", "W": "#FFF8E4"})
    return e


def kardorim():
    e = Egg()
    e.fill(rgb("#B8AE9A"), rgb("#D8CEBA"), rgb("#807460"))
    # the horns Y y of his helmet, the dark bands k on it, his pale face F E in its shadow K, his gold teeth T, his
    # great sword S D edged with light L, his round shield A a B
    e.stamp([
        ".Y............Y.",
        ".YY..........YY.",
        ".YYy........yYY.",
        "..YYy..kk..yYY..",
        "...YYy.kk.yYY.L.",
        "....yy.kk.yy.LSL",
        "...kkkkkkkkkkLSL",
        "...KKKKkkKKKKSDS",
        "...KEEKkkKEEKSDS",
        "...KKEFkkFEKKSDS",
        ".aa.FFFFFFFF.SDS",
        "aAAaFKKKKKKF.SDS",
        "ABAAaTKTTKTF.SDS",
        "ABBAaFFFFFF.gggg",
        "aAAa..........k.",
        ".aa...........k.",
    ], {"Y": "#F0D878", "y": "#B89438", "k": "#54402C", "K": "#1C1814", "F": "#BCD8CC", "E": "#F0FFFC", "T": "#E8B040",
        "S": "#E4E4E0", "D": "#3C3230", "L": "#D8DC50", "g": "#8C7C64", "A": "#B4A890", "a": "#6C4C2C", "B": "#746854"})
    return e


# the mobs, in the order of the creative tab: by family
EGGS = {
    "red_piwi": lambda: piwi("#C80808"),
    "blue_piwi": lambda: piwi("#386898"),
    "purple_piwi": lambda: piwi("#8848B8"),
    "pink_piwi": lambda: piwi("#D868A8"),
    "yellow_piwi": lambda: piwi("#E8D828"),
    "green_piwi": lambda: piwi("#88A818"),
    "gobball": lambda: gobball("#F4EED8", "#E4CC9C", "#5A8CA4"),
    "white_gobbly": lambda: gobball("#FCFCFC", "#E4CCB4", "#C8C0A8", horns="nub"),
    "black_gobbly": lambda: gobball("#5C4A36", "#6C3C3C", "#3C3C24", horns="nub", eyes=rgb("#F0E0C0")),
    "black_gobball": lambda: gobball("#4C4C62", "#3C5454", "#5A8CA4", eyes=rgb("#F0E0C0")),
    "gobball_war_chief": lambda: gobball("#ECE6C8", "#E4CC9C", "#84846C", horns="big", paint=True),
    "royal_gobball": lambda: gobball("#FAF4DC", "#F4DCC0", "#5A8CA4", crown=True),
    "brown_snapper": lambda: snapper("#CC3C24", "#FCFCE4", "#84240C"),
    "blue_snapper": lambda: snapper("#2484CC", "#84CCFC", "#245484"),
    "white_snapper": lambda: snapper("#E4E4CC", "#FCFCE4", "#B49C84"),
    "green_snapper": lambda: snapper("#249C54", "#6CCC84", "#0C6C3C"),
    "kloon_snapper": lambda: snapper("#B43C24", "#FCE4B4", "#6C240C", spots="#FCFCE4", nose="#E83C24"),
    "sponge_mob": sponge,
    "wild_sunflower": sunflower,
    "demonic_rose": rose,
    "evil_dandelion": dandelion,
    "scarecro": scarecro,
    "country_guardian": guardian,
    "famished_sunflower": lambda: sunflower(famished=True),
    "roarcher": roarcher,
    "pyrasite": pyrasite,
    "crooket": crooket,
    "sacarid": sacarid,
    "dustmight": dustmight,
    "gluwax": gluwax,
    "kickroach": kickroach,
    "prespic": prespic,
    "boar": boar,
    "miliboowolf": miliboowolf,
    "squirrol": squirrol,
    "sick_tofu": sick_tofu,
    "sick_arachnee": sick_arachnee,
    "arachnausea": arachnausea,
    "arachmutated": arachmutated,
    "strubian_milirat": strubian_milirat,
    "strubian_raeman": strubian_raeman,
    "strubian_sickrat": strubian_sickrat,
    "strubian_kolerat": strubian_kolerat,
    "sewer_arachnee": sewer_arachnee,
    "tiny_arachnee": tiny_arachnee,
    "high_heat": high_heat,
    "bonfire": bonfire,
    "firebrain": firebrain,
    "will_o_the_wisp": will_o_the_wisp,
    "little_gobball": little_gobball,
    "young_white_gobbly": young_white_gobbly,
    "young_black_gobbly": young_black_gobbly,
    "ethereal_gobbalator": ethereal_gobbalator,
    "chimeric_tofu": chimeric_tofu,
    "frightened_dandelion": frightened_dandelion,
    "fragile_rose": fragile_rose,
    "small_sunflower": small_sunflower,
    "lil_gloot": lil_gloot,
    "pliplop": pliplop,
    "splatch_fountain": splatch_fountain,
    "acrocat": acrocat,
    "tigrimas": tigrimas,
    "purrsnikit": purrsnikit,
    "aminita": aminita,
    "chafer_novice": chafer_novice,
    "chafer_sneak": chafer_sneak,
    "chafer_scout": chafer_scout,
    "chafer_pikeman": chafer_pikeman,
    "chafer_sergeant": chafer_sergeant,
    "kardorib": kardorib,
    "kardorim": kardorim,
}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("mobs", nargs="*", metavar="mob", help="only the eggs of these mobs")
    parser.add_argument("--preview", type=Path, help="a sheet of the eggs, 8 times bigger")
    args = parser.parse_args()
    TEXTURES.mkdir(parents=True, exist_ok=True)
    images = {}
    for name in args.mobs or EGGS:
        egg = f"{name}_spawn_egg"
        img = EGGS[name]().image()
        img.save(TEXTURES / f"{egg}.png")
        images[name] = img
        (ASSETS / "models/item" / f"{egg}.json").write_text(json.dumps(
            {"parent": "minecraft:item/generated", "textures": {"layer0": f"dofuscraft:item/spawn_egg/{egg}"}}, indent=2) + "\n",
            encoding="utf-8", newline="\n")
        (ASSETS / "items" / f"{egg}.json").write_text(json.dumps(
            {"model": {"type": "minecraft:model", "model": f"dofuscraft:item/{egg}"}}, indent=2) + "\n",
            encoding="utf-8", newline="\n")
    print(f"wrote {len(images)} eggs in {TEXTURES}")
    if args.preview:
        cols = 6
        sheet = Image.new("RGBA", (cols * 136, ((len(images) + cols - 1) // cols) * 136), (96, 96, 96, 255))
        for i, img in enumerate(images.values()):
            sheet.alpha_composite(img.resize((128, 128), Image.NEAREST), ((i % cols) * 136 + 4, (i // cols) * 136 + 4))
        sheet.save(args.preview)


if __name__ == "__main__":
    main()
