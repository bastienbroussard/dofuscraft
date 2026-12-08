"""
What the models of the effects of the spells share (a GeckoLib model played once by a SpellFxEntity, see
concentration_fists.py, pressure.py): their export to the mod and to Blockbench.

A cube with the param glow=True glows: it is drawn in full light, see-through as its texels say, by the glowmask
of GeckoLib (AutoGlowingGeoLayer, <name>_glowmask.png) and left out of the texture of the model. The Blockbench project
holds the whole texture, glowing parts included: exported from Blockbench, the texture is to be split again by the
script.
"""
import json
from pathlib import Path

import numpy as np
from PIL import Image

import gobball_family as fam
import model_kit as kit


def split_glow(model):
    """The texture of the model without its glowing cubes, and its glowmask holding only them (None if none glows)."""
    full = np.asarray(model.texture.convert("RGBA")).copy()
    glow = np.zeros_like(full)
    glows = False
    for cube in model.cubes():
        if not cube.params.get("glow"):
            continue
        glows = True
        size = [int(round(t - f)) for f, t in zip(cube.frm, cube.to)]
        w, h, d = size
        u, v = cube.box_uv
        area = (slice(v, v + d + h), slice(u, u + 2 * d + 2 * w))
        glow[area] = full[area]
        full[area] = 0
    return Image.fromarray(full, "RGBA"), (Image.fromarray(glow, "RGBA") if glows else None)


def export(model, anims, name, models_folder, bounds, visible_box):
    """The geometry, the texture (and glowmask) and the animations in the mod, and a Blockbench project in the models
    folder, exporting its animations to the mod."""
    anim_file = kit.animation_json(anims)
    # LF line endings, like these files in the repository
    with open(fam.ASSETS / f"geckolib/models/spell/{name}.geo.json", "w", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(kit.geo_json(model, bounds=bounds), indent="\t") + "\n")
    texture, glowmask = split_glow(model)
    texture.save(fam.ASSETS / f"textures/entity/spell/{name}.png")
    if glowmask is not None:
        glowmask.save(fam.ASSETS / f"textures/entity/spell/{name}_glowmask.png")
    animation_path = fam.ASSETS / f"geckolib/animations/spell/{name}.animation.json"
    with open(animation_path, "w", encoding="utf-8", newline="\n") as f:
        f.write(kit.blockbench_json(anim_file))
    models = Path(models_folder)
    model.texture.save(models / f"{name}.png")
    project = kit.bbmodel(model, str(models / f"{name}.png").replace("/", "\\"),
                          kit.bbmodel_animations(anims, str(animation_path).replace("/", "\\")), visible_box=visible_box)
    project["name"] = name
    with open(models / f"{name}.bbmodel", "w", encoding="utf-8", newline="\n") as f:
        json.dump(project, f, ensure_ascii=False, separators=(",", ":"))
    print("wrote the geometry, the texture, the animations and", models / f"{name}.bbmodel")


def finish(args, model, anims, name, texture_width, bounds, visible_box, preview=None):
    """Shrinks the faces that would flicker, paints the texture, then previews (preview(model, anims, folder)) and
    exports as asked."""
    shrunk = kit.separate_touching_faces(model)
    model.texture = kit.pack_box_uv_and_paint(model, texture_width)
    print(f"{name}: {len(model.cubes())} cubes, texture {model.texture_size}, {len(shrunk)} faces shrunk")
    if args.preview and preview:
        preview(model, anims, Path(args.preview))
    if not args.no_export:
        if (Path(args.models) / f"{name}.bbmodel").exists() and not args.force:
            print(f"  {name}.bbmodel already exists, maybe edited in Blockbench: nothing written (--force to overwrite)")
            return
        export(model, anims, name, args.models, bounds, visible_box)


def strip(model, anims, name, times, azimuth=160, elevation=20, scale=8, background=(46, 52, 64, 255)):
    """The animation at these times, side by side, for a preview."""
    poses = kit.animation_json(anims)["animations"][name]
    shots = [kit.render(model, azimuth, elevation, scale, kit.pose_from_animation(poses, t), ground=False,
                        background=background) for t in times]
    return kit.sheet(shots, len(shots))
