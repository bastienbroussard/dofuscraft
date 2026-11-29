"""Loads a GeckoLib .geo.json (box or per-face UV) into a model_kit Model, to preview existing models."""
import json

from model_kit import Model, box_uv_layout


def load_geo(path):
    geo = json.load(open(path, encoding="utf-8"))["minecraft:geometry"][0]
    model = Model(geo["description"].get("identifier", "model"))
    bones = {}
    for b in geo["bones"]:
        pivot = b.get("pivot", [0, 0, 0])
        rotation = b.get("rotation", [0, 0, 0])
        bone = model.bone(b["name"], (-pivot[0], pivot[1], pivot[2]), bones.get(b.get("parent")),
                          (-rotation[0], -rotation[1], rotation[2]))
        bones[b["name"]] = bone
        for c in b.get("cubes", []):
            o, s = c["origin"], c["size"]
            frm = (-(o[0] + s[0]), o[1], o[2])
            to = (frm[0] + s[0], o[1] + s[1], o[2] + s[2])
            pivot = c.get("pivot")
            rot = c.get("rotation", [0, 0, 0])
            cube = model.cube(bone, frm, to, None, rotation=(-rot[0], -rot[1], rot[2]),
                              origin=(-pivot[0], pivot[1], pivot[2]) if pivot else None, inflate=c.get("inflate", 0))
            if isinstance(c["uv"], list):
                cube.uvs = box_uv_layout(c["uv"][0], c["uv"][1], s)
            else:
                for face, f in c["uv"].items():
                    cube.uvs[face] = (f["uv"][0], f["uv"][1], f["uv_size"][0], f["uv_size"][1])
                for face in ("north", "east", "south", "west", "up", "down"):
                    cube.uvs.setdefault(face, (0, 0, 0, 0))
                # the export flips up and down (see model_kit.geo_json)
                for face in ("up", "down"):
                    u, v, w, h = cube.uvs[face]
                    cube.uvs[face] = (u + w, v + h, -w, -h)
    model.texture_size = (geo["description"]["texture_width"], geo["description"]["texture_height"])
    return model
