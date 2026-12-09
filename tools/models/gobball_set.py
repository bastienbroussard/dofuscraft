"""
The worn models of the Gobball set (Panoplie du Bouftou): the hat, the cape, the amulet, the ring (and its variant for
slim arms), the belt, the boots and the shield (and its variant for slim arms), which DofusEquipmentRenderer draws over the parts of the same names of the player
or the armor stand. Colors of their icons (tools/textures/gobball_set.py): cream wool, steel-blue horns and leather.

The cubes are written like in Java, as ModelPart.addBox takes them (in their part, y down, the front at -z), so that
they read like the piwi models and the transforms of DofusEquipmentRenderer; the kit gets them in Blockbench space (x
mirrored, y up, the feet at 0). Writes:
- the textures, textures/entity/equipment/gobball_<piece>.png (box UV, one texel per unit);
- their layer definitions, GobballSetModels.java;
- a Blockbench project per piece in E:/Desktop/dofuscraft_models (modded entity, like the piwi ones), without
  replacing one already there unless --force (which keeps a .bak of it);
- with --preview <png>, the pieces worn by a mannequin, moved like DofusEquipmentRenderer does.

Run from anywhere: python tools/models/gobball_set.py [--preview out.png] [--force]. Needs numpy and Pillow.
"""
import argparse
import json
import shutil
from pathlib import Path

import numpy as np
from PIL import Image

import gobball_family as gf
import model_kit as kit
from gobball_family import ASSETS, CLEAR, REPO, cell, mix, noise, rgb

JAVA = REPO / "src/client/java/com/dofuscraft/render/entity/model/equipment/GobballSetModels.java"
TEXTURES = ASSETS / "textures/entity/equipment"
BLOCKBENCH = Path("E:/Desktop/dofuscraft_models")

# the colors of the icons
CREAM = {k: rgb(v) for k, v in {"o": "#6e5636", "d": "#a88f62", "m": "#cdb98a", "l": "#e6d8b0", "h": "#fbf5e2"}.items()}
STEEL = {k: rgb(v) for k, v in {"o": "#233a4f", "d": "#395c78", "m": "#53809f", "l": "#7eaac4", "h": "#bbdbe6"}.items()}
GOLD = {k: rgb(v) for k, v in {"d": "#7d6a3e", "m": "#b39a62", "l": "#d6c48f"}.items()}
STITCH = rgb("#4b3b28")
CORD = (rgb("#5e4318"), rgb("#a5772c"))
AMBER = (rgb("#8a4a0c"), rgb("#e3961e"))
WOOL = {"wool_light": CREAM["l"], "wool": CREAM["m"], "wool_shadow": CREAM["d"], "wool_dark": CREAM["o"]}

# the parts of the humanoid model: their name in Java, and where they are (PartPose.offset)
PARTS = {
    "head": ("HEAD", (0, 0, 0)),
    "body": ("BODY", (0, 0, 0)),
    "right_arm": ("RIGHT_ARM", (-5, 2, 0)),
    "left_arm": ("LEFT_ARM", (5, 2, 0)),
    "right_leg": ("RIGHT_LEG", (-1.9, 12, 0)),
    "left_leg": ("LEFT_LEG", (1.9, 12, 0)),
}


def pivot(part):
    """Where a part turns, in Blockbench space."""
    x, y, z = PARTS[part][1]
    return -x, 24 - y, z


class Piece:
    def __init__(self, name, method, doc, width):
        self.name, self.method, self.doc, self.width = name, method, doc, width
        self.model = kit.Model(f"gobball_{name}")
        self.bones = {}

    def box(self, part, x, y, z, w, h, d, material, name):
        """A cube like ModelPart.addBox(x, y, z, w, h, d) in the part."""
        if part not in self.bones:
            self.bones[part] = self.model.bone(part, pivot(part))
        px, py, pz = pivot(part)
        return self.model.cube(self.bones[part], (px - x - w, py - y - h, pz + z), (px - x, py - y, pz + z + d),
                               material, name=name, mc=(x, y, z, w, h, d))


# --- materials ----------------------------------------------------------------------------------------------------

fleece = gf.wool(WOOL, patch_size=2, seed=11)


def horn(tip=False):
    """A steel-blue horn, ribbed across its length, lit from above."""

    def paint(ctx):
        size = [t - f for f, t in zip(ctx.cube.frm, ctx.cube.to)]
        along = cell(ctx)[int(np.argmax(size))]
        if ctx.face == "up":
            return STEEL["h"] if tip else STEEL["l"]
        if ctx.face == "down" or (ctx.h > 1 and ctx.j == ctx.h - 1):
            return STEEL["d"]
        if ctx.h > 1 and ctx.j == 0:
            return STEEL["l"]
        return mix(STEEL["m"], STEEL["d"], 0.45) if along % 2 else STEEL["m"]

    return paint


def bevel(colors):
    """Smooth, lit from above: light on top and along the top edge of the sides, dark below and along their bottom."""

    def paint(ctx):
        if ctx.face == "up" or (ctx.h > 1 and ctx.j == 0):
            return colors["l"]
        if ctx.face == "down" or (ctx.h > 1 and ctx.j == ctx.h - 1):
            return colors["d"]
        return colors["m"]

    return paint


# an eye of the hood, the sleepy one of the gobball (tools/models/gobball.py), from its outer side to the nose, top row
# first: L lid, B its edge, W white, P pupil
EYE = ["LLL",
       "BBB",
       "BPW"]
EYE_COLORS = {"L": CREAM["d"], "B": rgb("#4e3c18"), "W": rgb("#f4f0dc"), "P": rgb("#1d1a16")}


def hood(ctx):
    """The wool of the hat, with the eyes of a gobball on its front."""
    if ctx.face == "north":
        for outer, step in ((1, 1), (ctx.w - 2, -1)):
            column, row = (ctx.i - outer) * step, ctx.j - 1
            if 0 <= column < 3 and 0 <= row < 3:
                return EYE_COLORS[EYE[row][column]]
        if ctx.j == ctx.h - 1:
            return WOOL["wool_shadow"]
    return fleece(ctx)


# the length of each lock of wool hanging from the cape, column by column
LOCKS = (3, 4, 3, 2, 3, 4, 4, 3, 2, 3)


def locks(ctx):
    length = LOCKS[ctx.i % len(LOCKS)]
    if ctx.j >= length:
        return CLEAR
    if ctx.j == length - 1:
        return WOOL["wool_shadow"]
    return WOOL["wool_light"] if noise(ctx.i, ctx.j, 0, 4) > 0.55 else WOOL["wool"]


def rope(i, j):
    return CORD[(i + j) % 2]


def necklace(ctx):
    """The cord of the amulet painted on a box around the neck, like the piwi amulet: a loop on its top, and on its
    front the two strands going down to the pendant, and over the shoulders the top row of its sides. Everything else
    is cut out, its bottom too (at the waist)."""
    if ctx.face == "down":
        return CLEAR
    if ctx.face == "up":
        edge = ctx.i in (0, ctx.w - 1) or ctx.j in (0, ctx.h - 1)
        return rope(ctx.i, ctx.j) if edge else CLEAR
    if ctx.face == "south":  # the front, the amulet being turned around by the renderer
        middle = ctx.w // 2
        for t in np.linspace(0, 1, 40):
            if round(t * 5) == ctx.j and round(t * middle) in (ctx.i, ctx.w - 1 - ctx.i):
                return rope(ctx.i, ctx.j)
        return CLEAR
    if ctx.j == 0:
        return rope(ctx.i, ctx.j)
    return CLEAR


def leather(ctx):
    """The boots: steel-blue leather on a dark sole, a brown strap with a gold buckle in front."""
    x, y, z = cell(ctx)
    if ctx.face == "down" or y == 0:
        return STEEL["o"]
    if ctx.face == "up":
        return STEEL["l"]
    if y == 3:
        return GOLD["l"] if ctx.face == "north" and ctx.i == ctx.w // 2 else CORD[0]
    return STEEL["m"] if noise(x, y, z, 3) > 0.2 else STEEL["d"]


def belt(ctx):
    """The belt: a roll of wool over a leather strap."""
    x, y, z = cell(ctx)
    if ctx.face == "down":
        return STEEL["o"]
    if ctx.face == "up" or y >= 15:
        return fleece(ctx)
    return STEEL["l"] if (x + z) % 3 == 0 else STEEL["m"]


def buckle(ctx):
    if ctx.face == "north" and ctx.i == 1 and ctx.j == 1:
        return AMBER[1]
    if ctx.face == "north" and (ctx.i, ctx.j) == (2, 2):
        return AMBER[0]
    return bevel(GOLD)(ctx)


# --- the pieces ---------------------------------------------------------------------------------------------------

def hat():
    p = Piece("hat", "hat", "a hood of wool with the eyes of a gobball, between two curled horns", 64)
    p.box("head", -4.5, -9, -4.5, 9, 5, 9, hood, "hood")
    p.box("head", -3.5, -10, -3.5, 7, 1, 7, fleece, "hood_top")
    p.box("head", -4.5, -4, -1.5, 9, 3, 6, fleece, "hood_back")
    for side, x in (("left", 4.5), ("right", -6.5)):
        # around the ears, from the top going back, down, then forward with the tip turned up
        p.box("head", x, -8, 0, 2, 2, 3, horn(), f"horn_{side}_top")
        p.box("head", x, -8, 3, 2, 6, 2, horn(), f"horn_{side}_back")
        p.box("head", x, -4, 0, 2, 2, 3, horn(), f"horn_{side}_bottom")
        p.box("head", x + 0.5, -5, -1, 1, 2, 1, horn(tip=True), f"horn_{side}_tip")
    return p


def cape():
    # 1 deep around z = 0, so that it sits behind the back on a player (turned around by the renderer) as on an
    # armor stand (not turned)
    p = Piece("cape", "cape", "a fleece hanging from a roll of wool on the shoulders, held by two horns", 64)
    p.box("body", -6, -1, -1.5, 12, 3, 3, fleece, "collar")
    p.box("body", -5, 0, -0.5, 10, 13, 1, fleece, "fleece")
    p.box("body", -5, 13, 0, 10, 4, 0, locks, "locks")
    p.box("body", 6, -1, -1, 1, 2, 2, horn(tip=True), "clasp_left")
    p.box("body", -7, -1, -1, 1, 2, 2, horn(tip=True), "clasp_right")
    return p


def amulet():
    # drawn at half size and turned around by the renderer: its front is +z, one unit is half a pixel
    p = Piece("amulet", "amulet", "a cord around the neck and a hooked horn hanging from a gold ring", 64)
    p.box("body", -7, -1, -6, 13, 13, 8, necklace, "cord")
    p.box("body", -1, 5, 2, 1, 1, 1, bevel(GOLD), "ring")
    p.box("body", -2, 6, 2, 2, 3, 2, horn(), "horn")
    p.box("body", -2, 9, 2, 4, 1, 2, horn(), "horn_bend")
    p.box("body", 1, 7, 2.5, 1, 2, 1, horn(tip=True), "horn_tip")
    return p


def ring(slim=False):
    # a band around the hand, and on its front a gobball's head between two horns. The renderer draws the left arm of
    # one model and the right arm of another: the slim arms, 3 wide, are each offset towards the body
    name = "ring_slim" if slim else "ring"
    p = Piece(name, "ringSlim" if slim else "ring",
              "a steel band and the head of a gobball between two horns" + (", for slim arms" if slim else ""), 32)
    for part, shift in (("left_arm", -0.5), ("right_arm", 0.5)):
        side = part.split("_")[0]
        if slim:
            p.box(part, -2 + max(shift, 0) * 2, 5.5, -2, 3, 1, 4, bevel(STEEL), f"band_{side}")
        else:
            shift = 0
            p.box(part, -2, 5.5, -2, 4, 1, 4, bevel(STEEL), f"band_{side}")
        p.box(part, -1 + shift, 4.5, -3, 2, 2, 1, fleece, f"head_{side}")
        p.box(part, -2 + shift, 4, -3, 1, 2, 1, horn(tip=True), f"horn_{side}_1")
        p.box(part, 1 + shift, 4, -3, 1, 2, 1, horn(tip=True), f"horn_{side}_2")
    return p


def belt_piece():
    p = Piece("belt", "belt", "a roll of wool on a leather strap, closed by a gold buckle between two horns", 32)
    p.box("body", -4, 8, -2, 8, 2, 4, belt, "strap")
    p.box("body", -1.5, 7.5, -3, 3, 3, 1, buckle, "buckle")
    p.box("body", -2.5, 7, -3, 1, 2, 1, horn(tip=True), "horn_1")
    p.box("body", 1.5, 7, -3, 1, 2, 1, horn(tip=True), "horn_2")
    return p


def boots():
    p = Piece("boots", "boots", "steel-blue leather boots strapped in front, a cuff of wool on top", 64)
    for part in ("right_leg", "left_leg"):
        side = part.split("_")[0]
        p.box(part, -2.5, 5, -2.5, 5, 7, 5, leather, f"boot_{side}")
        p.box(part, -2.5, 10, -3.5, 5, 2, 1, leather, f"toe_{side}")
        p.box(part, -3, 4, -3, 6, 2, 6, fleece, f"cuff_{side}")
    return p


def shield(slim=False):
    # on the outer side of the left forearm (x 3 out of the arm, 2 for the slim one), a rounded cushion of wool, a bump in
    # its middle; at its top corners, a horn curling up and out to the front and to the back, like on its icon
    name = "shield_slim" if slim else "shield"
    p = Piece(name, "shieldSlim" if slim else "shield",
              "a round cushion of wool on the forearm, two horns curling out of its top" + (", for slim arms" if slim else ""), 32)
    x = 2 if slim else 3
    p.box("left_arm", x, 1, -3.5, 2, 8, 7, fleece, "wool")
    p.box("left_arm", x, 0, -2.5, 2, 1, 5, fleece, "wool_top")
    p.box("left_arm", x, 9, -2.5, 2, 1, 5, fleece, "wool_bottom")
    p.box("left_arm", x, 2, -4.5, 2, 6, 1, fleece, "wool_front")
    p.box("left_arm", x, 2, 3.5, 2, 6, 1, fleece, "wool_back")
    p.box("left_arm", x + 2, 3, -1.5, 1, 4, 3, fleece, "bump")
    for side, z, out in (("front", -4.5, -1), ("back", 3.5, 1)):
        p.box("left_arm", x + 0.5, -1, z, 1, 2, 1, horn(), f"horn_{side}")
        p.box("left_arm", x + 0.5, -2, z + out, 1, 1, 1, horn(tip=True), f"horn_{side}_tip")
    return p


PIECES = (hat, cape, amulet, ring, lambda: ring(slim=True), belt_piece, boots, shield, lambda: shield(slim=True))

# how DofusEquipmentRenderer moves each piece: translation (in blocks, Minecraft space), scale, and rotation (Blockbench
# space, degrees, the order of the kit: x first)
WORN = {
    "hat": ((0, 0, 0), 1.2, None),
    "cape": ((0, 0, 0.17), 1.1, (6, 180, 0)),  # on a player standing still
    "amulet": ((-0.015, 0, -0.1), 0.5, (0, 180, 0)),
    "ring": ((0, 0, 0), 1.2, None),
    "ring_slim": ((0, 0, 0), 1.2, None),
    "belt": ((0, 0, 0), 1.2, None),
    "boots": ((0, -0.15, 0.02), 1.1, None),
    "shield": ((0, 0, 0), 1, None),
    "shield_slim": ((0, 0, 0), 1, None),
}


# --- Java ---------------------------------------------------------------------------------------------------------

def number(value):
    value = round(float(value), 4)
    return f"{int(value)}F" if value == int(value) else f"{value}F"


def java(pieces):
    methods = []
    for p in pieces:
        width, height = p.model.texture_size
        lines = [f"    /** The {p.name.replace('_', ' ')}: {p.doc}. */",
                 f"    public static LayerDefinition {p.method}() {{",
                 "        MeshDefinition mesh = emptyMesh();",
                 "        PartDefinition root = mesh.getRoot();"]
        for part, bone in p.bones.items():
            java_name, offset = PARTS[part]
            pose = "PartPose.ZERO" if not any(offset) else f"PartPose.offset({', '.join(number(a) for a in offset)})"
            lines.append(f"        root.addOrReplaceChild(PartNames.{java_name}, CubeListBuilder.create()")
            for cube in bone.cubes:
                u, v = cube.box_uv
                args = ", ".join(number(a) for a in cube.params["mc"])
                lines.append(f"                        .texOffs({u}, {v}).addBox({args}) // {cube.name}")
            lines[-1] += ","
            if part == "head":
                # the humanoid model expects the hat layer in the head
                lines += [f"                {pose})",
                          "                .addOrReplaceChild(PartNames.HAT, CubeListBuilder.create(), PartPose.ZERO);"]
            else:
                lines.append(f"                {pose});")
        lines += [f"        return LayerDefinition.create(mesh, {width}, {height});", "    }"]
        methods.append("\n".join(lines))
    # the comma goes before the comment of the last cube of a part
    text = "\n\n".join(methods)
    text = "\n".join(_comma_before_comment(line) for line in text.split("\n"))
    return f"""package com.dofuscraft.render.entity.model.equipment;

import net.fabricmc.api.EnvType;
import net.fabricmc.api.Environment;
import net.minecraft.client.model.geom.PartNames;
import net.minecraft.client.model.geom.PartPose;
import net.minecraft.client.model.geom.builders.CubeListBuilder;
import net.minecraft.client.model.geom.builders.LayerDefinition;
import net.minecraft.client.model.geom.builders.MeshDefinition;
import net.minecraft.client.model.geom.builders.PartDefinition;

/**
 * The worn models of the Gobball set, for HumanoidModel: only the parts of a piece have cubes, so only they are
 * drawn, posed like the parts of the same names of the player or the armor stand (DofusEquipmentRenderer).
 * <p>
 * Generated, with their textures, by tools/models/gobball_set.py: change them there.
 */
@Environment(EnvType.CLIENT)
public final class GobballSetModels {{
    private GobballSetModels() {{
    }}

{text}

    /** The parts of the humanoid model, all empty. */
    private static MeshDefinition emptyMesh() {{
        MeshDefinition mesh = new MeshDefinition();
        PartDefinition root = mesh.getRoot();
        root.addOrReplaceChild(PartNames.HEAD, CubeListBuilder.create(), PartPose.ZERO)
                .addOrReplaceChild(PartNames.HAT, CubeListBuilder.create(), PartPose.ZERO);
        root.addOrReplaceChild(PartNames.BODY, CubeListBuilder.create(), PartPose.ZERO);
        root.addOrReplaceChild(PartNames.RIGHT_ARM, CubeListBuilder.create(), PartPose.offset(-5F, 2F, 0F));
        root.addOrReplaceChild(PartNames.LEFT_ARM, CubeListBuilder.create(), PartPose.offset(5F, 2F, 0F));
        root.addOrReplaceChild(PartNames.RIGHT_LEG, CubeListBuilder.create(), PartPose.offset(-1.9F, 12F, 0F));
        root.addOrReplaceChild(PartNames.LEFT_LEG, CubeListBuilder.create(), PartPose.offset(1.9F, 12F, 0F));
        return mesh;
    }}
}}
"""


def _comma_before_comment(line):
    if line.endswith(",") and " // " in line:
        code, comment = line[:-1].split(" // ", 1)
        return f"{code}, // {comment}"
    return line


# --- Blockbench ---------------------------------------------------------------------------------------------------

def blockbench(p, texture_path, force):
    path = BLOCKBENCH / f"gobball_{p.name}.bbmodel"
    if path.exists() and not force:
        print(f"kept {path} (--force to replace it)")
        return
    if path.exists():
        shutil.copy2(path, path.with_suffix(".bbmodel.bak"))
    project = kit.bbmodel(p.model, str(texture_path), visible_box=(1, 1, 0))
    project["meta"]["model_format"] = "modded_entity"
    project["model_identifier"] = f"gobball_{p.name}"
    project["modded_entity_version"] = "Fabric 1.17+"
    project["modded_entity_flip_y"] = True
    project["fabricOptions"] = {"header": "package com.example.mod;", "entity": "Entity", "render": "", "members": ""}
    path.write_text(json.dumps(project, indent=1), encoding="utf-8")
    print(f"wrote {path}")


# --- preview ------------------------------------------------------------------------------------------------------

def mannequin(model, slim=False):
    """The player's parts, in grey, and the bone the pieces are put in."""
    bone = model.bone("mannequin", (0, 0, 0))
    arm = 3 if slim else 4
    top = 23.5 if slim else 24
    for frm, to, name in (((-4, 24, -4), (4, 32, 4), "skin"), ((-4, 12, -2), (4, 24, 2), "cloth"),
                          ((4, top - 12, -2), (4 + arm, top, 2), "skin"), ((-4 - arm, top - 12, -2), (-4, top, 2), "skin"),
                          ((-0.1, 0, -2), (3.9, 12, 2), "cloth"), ((-3.9, 0, -2), (0.1, 12, 2), "cloth")):
        cube = model.cube(bone, frm, to, None, name=name)
        # one texel of the first row of the texture
        cube.uvs = {face: (0 if name == "skin" else 1, 0, 1, 1) for face in kit.FACES}
    return bone


def worn(model, bone, p, v_offset):
    """The cubes of a piece moved like DofusEquipmentRenderer does, reading its texture v_offset texels down."""
    (tx, ty, tz), scale, rotation = WORN[p.name]
    origin = np.array([0.0, 24.0, 0.0])  # the origin of the entity model, at the neck
    move = np.array([-tx, -ty, tz]) * 16
    turn = kit.euler_matrix(*rotation) if rotation else np.eye(3)
    for cube in p.model.cubes():
        frm = origin + scale * (np.array(cube.frm) - origin)
        to = origin + scale * (np.array(cube.to) - origin)
        center = (frm + to) / 2
        placed = origin + turn @ (center - origin) + move
        new = model.cube(bone, frm + placed - center, to + placed - center, None, rotation=rotation or (0, 0, 0),
                         origin=placed, name=cube.name)
        new.uvs = {face: (u, v + v_offset, w, h) for face, (u, v, w, h) in cube.uvs.items()}


def preview(pieces, out):
    width = max(p.model.texture_size[0] for p in pieces)
    images, labels = [], []
    sets = [[p] for p in pieces] + [[p for p in pieces if not p.name.endswith("_slim")]]
    for group in sets:
        slim = any(p.name.endswith("_slim") for p in group)
        model = kit.Model("preview")
        bone = mannequin(model, slim)
        # one texture: a row for the mannequin, then each piece's texture
        rows, v = [], 1
        for p in group:
            worn(model, bone, p, v)
            rows.append(np.asarray(p.model.texture))
            v += p.model.texture_size[1]
        texture = np.zeros((v, width, 4), dtype=np.uint8)
        texture[0, 0] = (196, 170, 150, 255)
        texture[0, 1] = (120, 128, 140, 255)
        y = 1
        for r in rows:
            texture[y:y + r.shape[0], :r.shape[1]] = r
            y += r.shape[0]
        image = Image.fromarray(texture, "RGBA")
        name = group[0].name if len(group) == 1 else "set"
        for azimuth in (150, 30):
            images.append(kit.render(model, azimuth=azimuth, elevation=15, scale=6, texture=image, ground=False))
            labels.append(f"{name} {'front' if azimuth > 90 else 'back'}")
    kit.sheet(images, columns=4, labels=labels).save(out)
    print(f"wrote {out}")


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--preview", help="a png of the pieces worn by a mannequin")
    parser.add_argument("--force", action="store_true", help="replace the Blockbench projects already there")
    parser.add_argument("--no-blockbench", action="store_true", help="write no Blockbench project")
    args = parser.parse_args()

    pieces = [make() for make in PIECES]
    TEXTURES.mkdir(parents=True, exist_ok=True)
    for p in pieces:
        kit.pack_box_uv_and_paint(p.model, p.width)
        texture_path = TEXTURES / f"gobball_{p.name}.png"
        p.model.texture.save(texture_path)
        print(f"wrote {texture_path} {p.model.texture_size}")
        if not args.no_blockbench:
            blockbench(p, texture_path, args.force)
    JAVA.write_text(java(pieces), encoding="utf-8", newline="\n")
    print(f"wrote {JAVA}")
    if args.preview:
        preview(pieces, args.preview)


if __name__ == "__main__":
    main()
