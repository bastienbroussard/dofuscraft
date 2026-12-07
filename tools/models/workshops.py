"""
The block models of the workshops of the jobs (WorkshopBlock), facing north (the side of the player using them; the
blockstate turns them):
- the sewing machine of the tailor: a black and gold treadle sewing machine on an ash table with cast iron legs, its
  flywheel and treadle below, a pile of gobball cloth and a spool of thread beside it;
- the workbench of the shoemaker: a chestnut bench with a shoe on its iron last, a hammer, a sheet of leather and a box
  of tacks, rolls of leather on the shelf below;
- the workbench of the jeweller: an ash bench with the notch of its bench pin (a gold ring on it) above a leather tray,
  a vise, a ring mandrel, gems on velvet, a candle (its flame gives light) and drawers.

Each model has its own texture, one texel per pixel of the block, its faces packed in it and painted by the kit
(model_kit.py); the wooden parts copy the planks and logs of the mod where they are. Hidden faces (against another
cube) are left out. Writes, for each workshop:
- models/block/<name>.json and textures/block/<name>.png;
- blockstates/<name>.json (the four facings) and items/<name>.json (the block model);
- with --preview <png>, a sheet of the three seen from the front and the back.

Run from anywhere: python tools/models/workshops.py [--preview out.png]. Needs numpy and Pillow.
"""
import argparse
import json
import math

import numpy as np
from PIL import Image

import model_kit as kit
from gobball_family import ASSETS, cell, mix, noise, rgb

kit.TEXELS_PER_UNIT = 1
BLOCK_TEXTURES = ASSETS / "textures/block"


# --- materials ------------------------------------------------------------------------------------------------------

def texture(name):
    return np.asarray(Image.open(BLOCK_TEXTURES / f"{name}.png").convert("RGBA"))


def wood(name, darken=1.0):
    """A block texture of the mod (planks, logs) laid on the faces by their position, like the faces of a block."""
    image = texture(name)

    def paint(ctx):
        x, y, z = ctx.model
        if ctx.face in ("up", "down"):
            u, v = x, z
        elif ctx.face in ("north", "south"):
            u, v = x, 16 - y
        else:
            u, v = z, 16 - y
        color = image[int(math.floor(v)) % 16, int(math.floor(u)) % 16]
        return tuple(int(c * darken) for c in color[:3]) + (255,)

    return paint


def shaded(light, mid, dark, seed=0, speckle=0.0):
    """Smooth, lit from above: light on top and along the top edge of the sides, dark below and along their
    bottom, speckled with the dark color."""

    def paint(ctx):
        if ctx.face == "up" or (ctx.h > 2 and ctx.j == 0):
            return light
        if ctx.face == "down" or (ctx.h > 2 and ctx.j == ctx.h - 1):
            return dark
        return dark if noise(*cell(ctx), seed) < speckle else mid

    return paint


IRON = (rgb("#c9ced4"), rgb("#9aa1a9"), rgb("#646b74"))
ENAMEL = (rgb("#4a4a55"), rgb("#26262d"), rgb("#141418"))
GOLD = (rgb("#f2d37a"), rgb("#d0a640"), rgb("#8f6a1f"))
LEATHER = (rgb("#a56a3c"), rgb("#8a5530"), rgb("#5e3920"))
DARK_LEATHER = (rgb("#5a3a26"), rgb("#43291a"), rgb("#2c1b11"))
TAN = (rgb("#ddb07a"), rgb("#c48e56"), rgb("#93653b"))
CLOTH = (rgb("#efe3bf"), rgb("#ddcb98"), rgb("#b39e6d"))
VELVET = (rgb("#3f4f9e"), rgb("#2c3878"), rgb("#1c2452"))
WAX = (rgb("#f6efd9"), rgb("#e8dcba"), rgb("#c7b78f"))

iron = shaded(*IRON, seed=1, speckle=0.15)
gold = shaded(*GOLD, seed=2, speckle=0.1)
leather = shaded(*LEATHER, seed=3, speckle=0.25)
dark_leather = shaded(*DARK_LEATHER, seed=4, speckle=0.2)
tan = shaded(*TAN, seed=8, speckle=0.15)
velvet = shaded(*VELVET, seed=5, speckle=0.3)
wax = shaded(*WAX, seed=6)


def enamel(ctx):
    """The black cast iron of the sewing machine, a gold filet along its sides."""
    light, mid, dark = ENAMEL
    if ctx.face == "up":
        return light
    if ctx.face == "down":
        return dark
    if ctx.h > 2 and ctx.j == 0:
        return light
    if ctx.h >= 3 and ctx.w >= 3 and ctx.j == 1 and 0 < ctx.i < ctx.w - 1:
        return GOLD[1] if ctx.i % 3 != 2 else GOLD[2]
    return mid


def cloth(ctx):
    """Gobball cloth: a cream weave."""
    x, y, z = cell(ctx)
    light, mid, dark = CLOTH
    if ctx.face == "down":
        return dark
    if ctx.face != "up" and ctx.j == ctx.h - 1:
        return dark
    return light if (ctx.i + ctx.j) % 2 == 0 else mid


def thread(color):
    """A spool: rows of thread around it, wooden ends."""
    light = mix(color, (255, 255, 255, 255), 0.35)
    end = wood("ash_planks", 0.9)

    def paint(ctx):
        if ctx.face in ("up", "down"):
            return end(ctx)
        if ctx.j == 0 or ctx.j == ctx.h - 1:
            return end(ctx)
        return light if ctx.j % 2 else color

    return paint


def flywheel(ctx):
    """The flywheel: a rim and four spokes on its round faces, a dark iron edge."""
    if ctx.face in ("east", "west"):
        i, j, w, h = ctx.i, ctx.j, ctx.w, ctx.h
        corner = (i in (0, w - 1)) and (j in (0, h - 1))
        if corner:
            return ENAMEL[2]
        if i in (0, w - 1) or j in (0, h - 1) or i in (w // 2 - 1, w // 2) or j in (h // 2 - 1, h // 2):
            return IRON[1] if (i + j) % 3 else IRON[0]
        return ENAMEL[1]
    return IRON[2]


def treadle(ctx):
    """The treadle: a grid of cast iron."""
    if ctx.face == "up":
        return ENAMEL[0] if ctx.i % 2 == 0 or ctx.j in (0, ctx.h - 1) else ENAMEL[2]
    return ENAMEL[1]


def drawers(base):
    """Drawers on the north face: dark gaps between them, a brass knob in the middle of each."""

    def paint(ctx):
        if ctx.face != "north":
            return base(ctx)
        row = ctx.j % 3
        if ctx.i in (0, ctx.w - 1) or row == 0:
            return mix(base(ctx), (0, 0, 0, 255), 0.45)
        if row == 1 and ctx.i == ctx.w // 2:
            return GOLD[0]
        return base(ctx)

    return paint


def tacks(base):
    """A box of tacks: iron heads on its top."""

    def paint(ctx):
        if ctx.face == "up" and 0 < ctx.i < ctx.w - 1 and 0 < ctx.j < ctx.h - 1:
            return IRON[0] if noise(ctx.i, ctx.j, 0, 7) > 0.55 else rgb("#3a2a1e")
        return base(ctx)

    return paint


def gem(color):
    """A cut gem: a white glint at its top corner, darker below."""
    light = mix(color, (255, 255, 255, 255), 0.4)
    dark = mix(color, (0, 0, 0, 255), 0.35)

    def paint(ctx):
        if ctx.face == "up":
            return (250, 250, 250, 255) if ctx.i == 0 and ctx.j == 0 else light
        if ctx.face == "down":
            return dark
        return color

    return paint


def flame(ctx):
    return rgb("#fff3b0") if ctx.face == "up" or ctx.j == 0 else rgb("#ffb53a")


def shoe_upper(ctx):
    """The back of the shoe, open on top."""
    return DARK_LEATHER[2] if ctx.face == "up" else leather(ctx)


def shoe_toe(ctx):
    """The front of the shoe, laced along its top."""
    if ctx.face == "up" and ctx.j == ctx.h // 2 and ctx.i % 2 == 0:
        return rgb("#efe0bf")
    return leather(ctx)


# --- models ---------------------------------------------------------------------------------------------------------

class Workshop:
    def __init__(self, name, particle):
        self.name = name
        self.particle = particle
        self.model = kit.Model(name)
        self.root = self.model.bone("root", (8, 0, 8))
        self.lights = {}

    def box(self, frm, to, material, name, light=0):
        cube = self.model.cube(self.root, frm, to, material, name=name)
        if light:
            self.lights[id(cube)] = light
        return cube


def sewing_machine():
    w = Workshop("sewing_machine", "dofuscraft:block/ash_planks")
    ash = wood("ash_planks")
    # the table: an ash top on cast iron legs, joined at the sides, the treadle and the flywheel below
    w.box((0, 9, 1), (16, 11, 15), ash, "top")
    for name, x, z in (("leg_front_left", 1, 2), ("leg_front_right", 13, 2), ("leg_back_left", 1, 12), ("leg_back_right", 13, 12)):
        w.box((x, 0, z), (x + 2, 9, z + 2), enamel, name)
    w.box((1.5, 2, 4), (2.5, 3, 12), enamel, "side_left")
    w.box((13.5, 2, 4), (14.5, 3, 12), enamel, "side_right")
    w.box((4, 1, 5), (12, 1.5, 11), treadle, "treadle")
    w.box((11, 2.5, 5), (12, 8.5, 11), flywheel, "flywheel")
    # the machine: its bed, the pillar at the right, the arm, the head over the needle, the handwheel
    w.box((5, 11, 5), (15, 12, 11), enamel, "bed")
    w.box((12, 12, 6), (15, 16, 10), enamel, "pillar")
    w.box((7, 14, 6.5), (12, 16, 9.5), enamel, "arm")
    w.box((5, 12.5, 6.5), (7, 16, 9.5), enamel, "head")
    w.box((5.75, 12, 7.75), (6.25, 12.5, 8.25), iron, "needle")
    w.box((15, 12.5, 6.5), (16, 15.5, 9.5), gold, "handwheel")
    # the gobball cloth folded at the left, a spool of red thread
    w.box((1, 11, 3), (4.5, 12, 10), cloth, "cloth")
    w.box((1.5, 12, 3.5), (4, 12.75, 9.5), cloth, "cloth_fold")
    w.box((1.75, 11, 11.25), (3.25, 13, 12.75), thread(rgb("#b8343a")), "spool")
    return w


def shoemaker_workbench():
    w = Workshop("shoemaker_workbench", "dofuscraft:block/chestnut_planks")
    chestnut = wood("chestnut_planks")
    log = wood("chestnut_log")
    # the bench: a chestnut top on logs, a shelf below with rolls of leather
    w.box((0, 10, 2), (16, 12, 14), chestnut, "top")
    for name, x, z in (("leg_front_left", 1, 3), ("leg_front_right", 13, 3), ("leg_back_left", 1, 11), ("leg_back_right", 13, 11)):
        w.box((x, 0, z), (x + 2, 10, z + 2), log, name)
    w.box((1, 3, 5), (15, 4, 11), chestnut, "shelf")
    w.box((4, 4, 5.5), (11, 6, 7.5), leather, "leather_roll")
    w.box((5, 4, 8), (10, 5.5, 10), dark_leather, "dark_leather_roll")
    # the iron last on its post, a shoe on it: sole, upper and toe pointing west
    w.box((9.5, 12, 7), (10.5, 13, 8), iron, "post")
    w.box((6.5, 13, 6.25), (12.5, 13.75, 8.75), dark_leather, "sole")
    w.box((9, 13.75, 6.5), (12.25, 16, 8.5), shoe_upper, "upper")
    w.box((6.75, 13.75, 6.75), (9, 15, 8.25), shoe_toe, "toe")
    # a hammer and a sheet of leather in front, a box of tacks at the back
    w.box((2, 12, 3.25), (5.5, 12.75, 4), wood("stripped_chestnut_log"), "hammer_handle")
    w.box((5.5, 12, 2.5), (6.5, 13, 4.75), iron, "hammer_head")
    w.box((1.5, 12, 8), (6, 12.25, 13), tan, "leather_sheet")
    w.box((12.5, 12, 10.5), (15, 13, 13), tacks(wood("chestnut_planks", 0.85)), "tacks")
    return w


def jeweller_workbench():
    w = Workshop("jeweller_workbench", "dofuscraft:block/ash_planks")
    ash = wood("ash_planks")
    # the bench: an ash top with a notch in front for the bench pin, a leather tray below it, drawers at the right
    w.box((0, 10, 6), (16, 12, 15), ash, "top")
    w.box((0, 10, 1), (5, 12, 6), ash, "top_left")
    w.box((11, 10, 1), (16, 12, 6), ash, "top_right")
    for name, x, z in (("leg_front_left", 1, 2), ("leg_front_right", 13, 2), ("leg_back_left", 1, 12), ("leg_back_right", 13, 12)):
        w.box((x, 0, z), (x + 2, 10, z + 2), wood("stripped_ash_log"), name)
    w.box((7, 11, 1.5), (9, 11.75, 6), wood("ash_planks", 0.8), "bench_pin")
    w.box((7.5, 11.75, 2.5), (8.5, 12.25, 3.5), gold, "ring")
    w.box((4, 7, 1), (12, 7.5, 7), leather, "tray")
    w.box((10, 5, 4.5), (13, 10, 11.5), drawers(wood("ash_planks", 0.9)), "drawers")
    # on the bench: a vise at the left, gems on velvet, a ring mandrel, a candle
    w.box((1, 12, 9), (4, 13, 13), iron, "vise_base")
    w.box((1.5, 13, 10), (2.5, 15, 12), iron, "vise_jaw_left")
    w.box((3, 13, 10), (4, 15, 12), iron, "vise_jaw_right")
    w.box((0.25, 13.5, 10.75), (1.5, 14, 11.25), iron, "vise_handle")
    w.box((6, 12, 9), (10, 12.5, 13), velvet, "velvet")
    w.box((6.5, 12.5, 9.5), (7.5, 13.25, 10.5), gem(rgb("#c81e3c")), "ruby")
    w.box((8.25, 12.5, 10), (9.25, 13.25, 11), gem(rgb("#2aa85e")), "emerald")
    w.box((7, 12.5, 11.5), (8, 13.25, 12.5), gem(rgb("#2f5fd6")), "sapphire")
    w.box((8.75, 12.5, 11.75), (9.5, 13, 12.5), gold, "nugget")
    w.box((11.75, 12, 9.75), (13.75, 12.75, 11.75), wood("stripped_ash_log", 0.85), "mandrel_base")
    w.box((12.25, 12.75, 10.25), (13.25, 14.5, 11.25), iron, "mandrel")
    w.box((12.5, 14.5, 10.5), (13, 16, 11), iron, "mandrel_tip")
    w.box((14, 12, 13), (15, 14, 14), wax, "candle")
    w.box((14.25, 14, 13.25), (14.75, 14.75, 13.75), flame, "flame", light=12)
    return w


# --- export ---------------------------------------------------------------------------------------------------------

OPPOSITE = {"north": "south", "south": "north", "east": "west", "west": "east", "up": "down", "down": "up"}
AXIS = {"north": 2, "south": 2, "east": 0, "west": 0, "up": 1, "down": 1}


def plane(cube, face):
    axis = AXIS[face]
    return axis, (cube.to if face in ("south", "east", "up") else cube.frm)[axis]


def hidden(cube, face, cubes):
    """Whether another cube lies against the whole face."""
    axis, at = plane(cube, face)
    others = [a for a in range(3) if a != axis]
    for other in cubes:
        if other is cube:
            continue
        other_axis, other_at = plane(other, OPPOSITE[face])
        if other_axis == axis and abs(other_at - at) < 1e-6 and all(
                other.frm[a] <= cube.frm[a] + 1e-6 and other.to[a] >= cube.to[a] - 1e-6 for a in others):
            return True
    return False


def pack(model):
    """Packs the visible faces in the smallest square texture holding them, paints them, returns its size."""
    cubes = model.cubes()
    rects = []
    for cube in cubes:
        for face in kit.FACES:
            if hidden(cube, face, cubes):
                cube.uvs[face] = (0, 0, 0, 0)
                continue
            wu, hu = kit.face_size_units(cube, face)
            rects.append((cube, face, max(1, math.ceil(wu - 1e-6)), max(1, math.ceil(hu - 1e-6))))
    rects.sort(key=lambda r: (-r[3], -r[2]))
    for size in (16, 32, 64, 128, 256):
        x = y = shelf = 0
        places = []
        for cube, face, w, h in rects:
            if x + w > size:
                x, y, shelf = 0, y + shelf, 0
            places.append((cube, face, (x, y, w, h)))
            x += w
            shelf = max(shelf, h)
        if y + shelf <= size:
            break
    image = np.zeros((size, size, 4), dtype=np.uint8)
    for cube, face, uv in places:
        cube.uvs[face] = uv
        kit._paint_face(image, cube, face)
    model.texture = Image.fromarray(image, "RGBA")
    model.texture_size = (size, size)
    return size


def number(value):
    value = round(value, 4)
    return int(value) if value == int(value) else value


def block_model(workshop, size):
    elements = []
    for cube in workshop.model.cubes():
        faces = {}
        for face in kit.FACES:
            u, v, w, h = cube.uvs[face]
            if w == 0:
                continue
            entry = {"uv": [number(c * 16 / size) for c in (u, v, u + w, v + h)], "texture": "#all"}
            axis, at = plane(cube, face)
            if at in (0, 16) and (at == 16) == (face in ("south", "east", "up")):
                entry["cullface"] = face
            faces[face] = entry
        element = {"name": cube.name, "from": [number(c) for c in cube.frm], "to": [number(c) for c in cube.to]}
        if id(cube) in workshop.lights:
            element["light_emission"] = workshop.lights[id(cube)]
        element["faces"] = faces
        elements.append(element)
    return {
        "parent": "minecraft:block/block",
        "textures": {"all": f"dofuscraft:block/{workshop.name}", "particle": workshop.particle},
        "elements": elements,
    }


def write_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2) + "\n", "utf-8", newline="\n")


def export(workshop):
    size = pack(workshop.model)
    workshop.model.texture.save(BLOCK_TEXTURES / f"{workshop.name}.png")
    write_json(ASSETS / f"models/block/{workshop.name}.json", block_model(workshop, size))
    model = f"dofuscraft:block/{workshop.name}"
    write_json(ASSETS / f"blockstates/{workshop.name}.json", {"variants": {
        f"facing={facing}": {"model": model} | ({"y": y} if y else {})
        for facing, y in (("north", 0), ("east", 90), ("south", 180), ("west", 270))}})
    write_json(ASSETS / f"items/{workshop.name}.json", {"model": {"type": "minecraft:model", "model": model}})
    print(f"{workshop.name}: {len(workshop.model.cubes())} cubes, texture {size}x{size}")


def preview(workshops, out):
    images, labels = [], []
    for workshop in workshops:
        for azimuth, label in ((150, "front"), (330, "back")):
            images.append(kit.render(workshop.model, azimuth=azimuth, elevation=25, scale=14, ground=False, cull=True))
            labels.append(f"{workshop.name} {label}")
    kit.sheet(images, columns=2, labels=labels).save(out)
    print("preview:", out)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--preview")
    args = parser.parse_args()
    workshops = [sewing_machine(), shoemaker_workbench(), jeweller_workbench()]
    for workshop in workshops:
        export(workshop)
    if args.preview:
        preview(workshops, args.preview)


if __name__ == "__main__":
    main()
