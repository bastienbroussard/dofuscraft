"""
Small kit to build GeckoLib entity models from code: bones and cubes in Blockbench coordinates, per-face UVs packed in
one texture painted texel by texel from the 3D position of each texel, export to a GeckoLib .geo.json and to a
Blockbench .bbmodel, and an offline preview renderer (orthographic, Minecraft entity lighting, optional animation pose).

Conventions, the ones of Blockbench:
- coordinates are Blockbench's ("bb space"); the .geo.json export mirrors x and negates x/y rotations like Blockbench
- a face texture is seen from outside the cube: north u goes from +x to -x, east from +z to -z, south from -x to +x,
  west from -z to +z, up from -x to +x with v from north to south, down with v from south to north
- animation rotations add to the rest rotation as (-x, -y, +z) degrees, Euler order ZYX

Needs numpy and Pillow.
"""
import base64
import io
import json
import math
import uuid as uuidlib
from dataclasses import dataclass, field

import numpy as np
from PIL import Image

TEXELS_PER_UNIT = 2
FACES = ("north", "east", "south", "west", "up", "down")
NORMALS = {"north": (0, 0, -1), "south": (0, 0, 1), "east": (1, 0, 0), "west": (-1, 0, 0), "up": (0, 1, 0), "down": (0, -1, 0)}


@dataclass
class Bone:
    name: str
    pivot: tuple
    parent: "Bone" = None
    rotation: tuple = (0, 0, 0)
    cubes: list = field(default_factory=list)
    uuid: str = field(default_factory=lambda: str(uuidlib.uuid4()))


@dataclass
class Cube:
    bone: Bone
    frm: tuple
    to: tuple
    material: object  # function(ctx) -> rgba tuple, or dict face -> function
    rotation: tuple = (0, 0, 0)
    origin: tuple = None
    inflate: float = 0
    name: str = "cube"
    params: dict = field(default_factory=dict)
    uvs: dict = field(default_factory=dict)  # face -> (u, v, w, h) in texels
    box_uv: tuple = None  # (u, v) of the box UV area, None for per-face UVs
    uuid: str = field(default_factory=lambda: str(uuidlib.uuid4()))

    def material_for(self, face):
        return self.material[face] if isinstance(self.material, dict) else self.material


class Model:
    def __init__(self, name, offset=(0, 0, 0)):
        """offset moves every bone and cube given afterwards (e.g. to put the model further back)."""
        self.name = name
        self.offset = np.array(offset, dtype=float)
        self.bones = []
        self.texture = None
        self.texture_size = (0, 0)

    def bone(self, name, pivot, parent=None, rotation=(0, 0, 0)):
        bone = Bone(name, tuple(np.array(pivot, dtype=float) + self.offset), parent, tuple(rotation))
        self.bones.append(bone)
        return bone

    def cube(self, bone, frm, to, material, rotation=(0, 0, 0), origin=None, inflate=0, name="cube", **params):
        frm, to = tuple(np.array(frm, dtype=float) + self.offset), tuple(np.array(to, dtype=float) + self.offset)
        if origin is not None:
            origin = tuple(np.array(origin, dtype=float) + self.offset)
        frm, to = tuple(min(a, b) for a, b in zip(frm, to)), tuple(max(a, b) for a, b in zip(frm, to))
        if origin is None:
            origin = tuple((a + b) / 2 for a, b in zip(frm, to))
        cube = Cube(bone, frm, to, material, tuple(rotation), tuple(origin), inflate, name, params)
        bone.cubes.append(cube)
        return cube

    def cubes(self):
        return [c for b in self.bones for c in b.cubes]


# --- faces ------------------------------------------------------------------------------------------------------------

def face_corners(frm, to, face):
    """Corners (u0,v0), (u1,v0), (u0,v1) of a face in 3D."""
    (fx, fy, fz), (tx, ty, tz) = frm, to
    return {
        "north": ((tx, ty, fz), (fx, ty, fz), (tx, fy, fz)),
        "south": ((fx, ty, tz), (tx, ty, tz), (fx, fy, tz)),
        "east": ((tx, ty, tz), (tx, ty, fz), (tx, fy, tz)),
        "west": ((fx, ty, fz), (fx, ty, tz), (fx, fy, fz)),
        "up": ((fx, ty, fz), (tx, ty, fz), (fx, ty, tz)),
        "down": ((fx, fy, tz), (tx, fy, tz), (fx, fy, fz)),
    }[face]


def face_size_units(cube, face):
    a, b, c = (np.array(p) for p in face_corners(cube.frm, cube.to, face))
    return float(np.linalg.norm(b - a)), float(np.linalg.norm(c - a))


def euler_matrix(rx, ry, rz):
    """Three.js Euler ZYX in degrees: rotates around x first, then y, then z."""
    x, y, z = (math.radians(a) for a in (rx, ry, rz))
    cx, sx, cy, sy, cz, sz = math.cos(x), math.sin(x), math.cos(y), math.sin(y), math.cos(z), math.sin(z)
    mx = np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]])
    my = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]])
    mz = np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]])
    return mz @ my @ mx


def separate_touching_faces(model, amount=0.01):
    """Two faces in the same plane (cubes touching or flush) flicker in game. For every such pair of cubes (not
    rotated, model at rest), the smaller one gets a tiny negative inflate. Flat planes are left as they are.
    Returns the (shrunk, other) pairs."""
    boxes = []
    for cube in model.cubes():
        if any(cube.rotation):
            continue
        size = np.array(cube.to) - np.array(cube.frm)
        if (size < 1e-6).any():
            continue
        boxes.append(cube)
    shrunk = []
    for k, a in enumerate(boxes):
        for b in boxes[k + 1:]:
            if _faces_touch(a, b):
                small, big = (a, b) if np.prod(np.subtract(a.to, a.frm)) <= np.prod(np.subtract(b.to, b.frm)) else (b, a)
                if small.inflate >= 0:
                    small.inflate = -amount
                shrunk.append((small, big))
    return shrunk


def _faces_touch(a, b):
    for axis in range(3):
        others = [i for i in range(3) if i != axis]
        for pa in (a.frm[axis], a.to[axis]):
            for pb in (b.frm[axis], b.to[axis]):
                if abs(pa - pb) < 1e-6:
                    overlap = all(min(a.to[i], b.to[i]) - max(a.frm[i], b.frm[i]) > 1e-6 for i in others)
                    if overlap:
                        return True
    return False


# --- texture ----------------------------------------------------------------------------------------------------------

@dataclass
class TexelContext:
    cube: Cube
    face: str
    local: np.ndarray  # position on the face, cube coordinates before the cube rotation
    model: np.ndarray  # same position after the cube rotation (bones at rest, without their rotation)
    normal: np.ndarray  # face normal after the cube rotation
    i: int  # texel column on the face
    j: int  # texel row on the face
    w: int
    h: int


def pack_and_paint(model, width=256):
    """Gives every face a texel rectangle (shelf packing) and paints it. Returns the texture."""
    rects = []
    for cube in model.cubes():
        for face in FACES:
            wu, hu = face_size_units(cube, face)
            w, h = max(1, math.ceil(wu * TEXELS_PER_UNIT - 1e-6)), max(1, math.ceil(hu * TEXELS_PER_UNIT - 1e-6))
            rects.append((cube, face, w, h))
    rects.sort(key=lambda r: (-r[3], -r[2]))
    x = y = shelf = 0
    for cube, face, w, h in rects:
        if x + w > width:
            x, y, shelf = 0, y + shelf, 0
        cube.uvs[face] = (x, y, w, h)
        x += w
        shelf = max(shelf, h)
    height = 1
    while height < y + shelf:
        height *= 2
    height = max(height, 16)
    image = np.zeros((height, width, 4), dtype=np.uint8)
    for cube in model.cubes():
        for face in FACES:
            _paint_face(image, cube, face)
    model.texture = Image.fromarray(image, "RGBA")
    model.texture_size = (width, height)
    return model.texture


def _paint_face(image, cube, face):
    """Paints the rectangle of a face, which reads the texture backwards along a negative size."""
    u, v, w, h = cube.uvs[face]
    aw, ah = abs(w), abs(h)
    if aw == 0 or ah == 0:
        return
    # a flat plane has its two faces at the same place, which flicker against each other in game: only the first one
    # is painted, the other stays transparent (GeckoLib draws both sides of a face anyway)
    flat = [abs(t - f) < 1e-6 for f, t in zip(cube.frm, cube.to)]
    if (flat[2] and face == "south") or (flat[0] and face == "west") or (flat[1] and face == "down"):
        return
    rot = euler_matrix(*cube.rotation)
    origin = np.array(cube.origin)
    a, b, c = (np.array(p) for p in face_corners(cube.frm, cube.to, face))
    normal = rot @ np.array(NORMALS[face], dtype=float)
    paint = cube.material_for(face)
    for j in range(ah):
        for i in range(aw):
            local = a + (b - a) * ((i + 0.5) / aw) + (c - a) * ((j + 0.5) / ah)
            ctx = TexelContext(cube, face, local, rot @ (local - origin) + origin, normal, i, j, aw, ah)
            column = u + i if w > 0 else u - 1 - i
            row = v + j if h > 0 else v - 1 - j
            image[row, column] = paint(ctx)


def box_uv_layout(u, v, size):
    """Faces of Blockbench's box UV, as (u, v, width, height); a negative size reads the texture backwards."""
    w, h, d = size
    return {
        "east": (u, v + d, d, h),
        "west": (u + d + w, v + d, d, h),
        "up": (u + d + w, v + d, -w, -d),
        "down": (u + d + 2 * w, v, -w, d),
        "south": (u + 2 * d + w, v + d, w, h),
        "north": (u + d, v + d, w, h),
    }


def pack_box_uv_and_paint(model, width=128):
    """Box UV like vanilla models, one texel per unit: every cube gets its (2d + 2w) x (d + h) area. The cubes must
    have whole sizes (0 for a flat plane)."""
    areas = []
    for cube in model.cubes():
        size = [t - f for f, t in zip(cube.frm, cube.to)]
        if any(abs(s - round(s)) > 1e-6 for s in size):
            raise ValueError(f"box UV needs whole sizes, {cube.name} is {size}")
        w, h, d = (int(round(s)) for s in size)
        areas.append((cube, (w, h, d), 2 * d + 2 * w, d + h))
    areas.sort(key=lambda a: (-a[3], -a[2]))
    x = y = shelf = 0
    for cube, size, aw, ah in areas:
        if x + aw > width:
            x, y, shelf = 0, y + shelf, 0
        cube.box_uv = (x, y)
        cube.uvs = box_uv_layout(x, y, size)
        x += aw
        shelf = max(shelf, ah)
    height = 16
    while height < y + shelf:
        height *= 2
    image = np.zeros((height, width, 4), dtype=np.uint8)
    for cube in model.cubes():
        for face in FACES:
            _paint_face(image, cube, face)
    model.texture = Image.fromarray(image, "RGBA")
    model.texture_size = (width, height)
    return model.texture


# --- export -----------------------------------------------------------------------------------------------------------

def _round(value):
    value = round(float(value), 4)
    return int(value) if value == int(value) else value


def geo_json(model, identifier="geometry.unknown", bounds=(2, 2.5, (0, 0.75, 0))):
    """GeckoLib geometry, written the way Blockbench exports it (x mirrored)."""
    bones = []
    for bone in model.bones:
        out = {"name": bone.name}
        if bone.parent:
            out["parent"] = bone.parent.name
        out["pivot"] = [_round(-bone.pivot[0]), _round(bone.pivot[1]), _round(bone.pivot[2])]
        if any(bone.rotation):
            out["rotation"] = [_round(-bone.rotation[0]), _round(-bone.rotation[1]), _round(bone.rotation[2])]
        cubes = []
        for cube in bone.cubes:
            size = [t - f for f, t in zip(cube.frm, cube.to)]
            entry = {"origin": [_round(-(cube.frm[0] + size[0])), _round(cube.frm[1]), _round(cube.frm[2])],
                     "size": [_round(s) for s in size]}
            if cube.inflate:
                entry["inflate"] = _round(cube.inflate)
            if any(cube.rotation):
                entry["pivot"] = [_round(-cube.origin[0]), _round(cube.origin[1]), _round(cube.origin[2])]
                entry["rotation"] = [_round(-cube.rotation[0]), _round(-cube.rotation[1]), _round(cube.rotation[2])]
            if cube.box_uv:
                entry["uv"] = list(cube.box_uv)
            else:
                uv = {}
                for face in FACES:
                    u, v, w, h = cube.uvs[face]
                    if face in ("up", "down"):
                        uv[face] = {"uv": [u + w, v + h], "uv_size": [-w, -h]}
                    else:
                        uv[face] = {"uv": [u, v], "uv_size": [w, h]}
                entry["uv"] = uv
            cubes.append(entry)
        if cubes:
            out["cubes"] = cubes
        bones.append(out)
    width, height = model.texture_size
    return {
        "format_version": "1.12.0",
        "minecraft:geometry": [{
            "description": {
                "identifier": identifier, "texture_width": width, "texture_height": height,
                "visible_bounds_width": bounds[0], "visible_bounds_height": bounds[1], "visible_bounds_offset": list(bounds[2]),
            },
            "bones": bones,
        }],
    }


def bbmodel(model, texture_path, animations=None, gecko_settings=None, visible_box=(2, 2.5, 0.75)):
    """Blockbench project (GeckoLib animated entity) with the texture embedded and the given animations, whose
    animators are matched to the bones by name."""
    width, height = model.texture_size
    elements = []
    for cube in model.cubes():
        faces = {}
        for face in FACES:
            u, v, w, h = cube.uvs[face]
            faces[face] = {"uv": [u, v, u + w, v + h], "texture": 0}
        element = {
            "name": cube.name, "box_uv": cube.box_uv is not None, "rescale": False, "locked": False,
            "render_order": "default", "allow_mirror_modeling": True, "from": [_round(a) for a in cube.frm],
            "to": [_round(a) for a in cube.to], "autouv": 0, "color": 0, "origin": [_round(a) for a in cube.origin],
            "faces": faces, "type": "cube", "uuid": cube.uuid,
        }
        if cube.box_uv:
            element["uv_offset"] = list(cube.box_uv)
            faces.update({face: {"uv": [u, v, u + w, v + h], "texture": 0} for face, (u, v, w, h) in cube.uvs.items()})
        if any(cube.rotation):
            element["rotation"] = [_round(a) for a in cube.rotation]
        if cube.inflate:
            element["inflate"] = _round(cube.inflate)
        elements.append(element)

    def group(bone):
        node = {"name": bone.name, "origin": [_round(a) for a in bone.pivot], "color": 0, "uuid": bone.uuid, "export": True,
                "mirror_uv": False, "isOpen": False, "locked": False, "visibility": True, "autouv": 0}
        if any(bone.rotation):
            node["rotation"] = [_round(a) for a in bone.rotation]
        node["children"] = [c.uuid for c in bone.cubes] + [group(b) for b in model.bones if b.parent is bone]
        return node

    buffer = io.BytesIO()
    model.texture.save(buffer, "PNG")
    name = texture_path.replace("\\", "/").split("/")[-1]
    texture = {
        "path": texture_path, "name": name, "folder": "", "namespace": "", "id": "0", "width": width, "height": height,
        "uv_width": width, "uv_height": height, "particle": False, "layers_enabled": False, "sync_to_project": "",
        "render_mode": "default", "render_sides": "auto", "frame_time": 1, "frame_order_type": "loop", "frame_order": "",
        "frame_interpolate": False, "visible": True, "internal": True, "saved": True, "uuid": str(uuidlib.uuid4()),
        "relative_path": name, "source": "data:image/png;base64," + base64.b64encode(buffer.getvalue()).decode(),
    }
    uuids = {b.name: b.uuid for b in model.bones}
    out_animations = []
    for animation in animations or []:
        animation = json.loads(json.dumps(animation))
        animators = {}
        for key, animator in animation.get("animators", {}).items():
            if animator.get("type") == "bone":
                if animator["name"] in uuids:
                    animators[uuids[animator["name"]]] = animator
            else:
                animators[key] = animator
        animation["animators"] = animators
        out_animations.append(animation)
    project = {
        "meta": {"format_version": "4.9", "model_format": "animated_entity_model",
                 "box_uv": all(c.box_uv is not None for c in model.cubes())},
        "name": model.name, "model_identifier": "", "visible_box": list(visible_box), "variable_placeholders": "",
        "variable_placeholder_buttons": [], "timeline_setups": [], "unhandled_root_fields": {},
        "resolution": {"width": width, "height": height}, "elements": elements,
        "outliner": [group(b) for b in model.bones if b.parent is None], "textures": [texture],
        "animations": out_animations,
    }
    if gecko_settings:
        project["geckoSettings"] = gecko_settings
    return project


# --- animations -------------------------------------------------------------------------------------------------------
# An animation here: {"length": s, "loop": "loop" | "hold" | "once", "sounds": [(time, effect)],
#                     "bones": {bone: {"rotation" | "position" | "scale": [(time, [x, y, z], easing or None)]}}}

LOOP_JSON = {"loop": True, "hold": "hold_on_last_frame"}


def _time_key(t):
    t = round(t, 4)
    return f"{t:.1f}" if t == int(t) else repr(t)


def animation_json(animations):
    """Animation file for GeckoLib, like Blockbench exports it."""
    out = {}
    for name, animation in animations.items():
        bones = {}
        for bone, channels in animation["bones"].items():
            bones[bone] = {}
            for channel, keys in channels.items():
                if len(keys) == 1 and keys[0][0] == 0 and not keys[0][2]:
                    bones[bone][channel] = {"vector": [_round(c) for c in keys[0][1]]}
                    continue
                frames = {}
                for t, vector, easing in keys:
                    frame = {"vector": [_round(c) for c in vector]}
                    if easing:
                        frame["easing"] = easing
                    frames[_time_key(t)] = frame
                bones[bone][channel] = frames
        entry = {}
        if animation["loop"] in LOOP_JSON:
            entry["loop"] = LOOP_JSON[animation["loop"]]
        entry["animation_length"] = _round(animation["length"])
        entry["bones"] = bones
        if animation.get("sounds"):
            entry["sound_effects"] = {_time_key(t): {"effect": effect} for t, effect in animation["sounds"]}
        out[name] = entry
    return {"format_version": "1.8.0", "animations": out, "geckolib_format_version": 2}


def blockbench_json(data):
    """JSON with tabs and the number arrays on one line, the way Blockbench writes its files."""
    import re
    text = json.dumps(data, indent="\t", ensure_ascii=False)
    return re.sub(r"\[\s*([-0-9.e,\s]+?)\s*\]", lambda m: "[" + ", ".join(p.strip() for p in m.group(1).split(",")) + "]", text)


def _bb_keyframe(channel, t, data_point, easing=None):
    frame = {"channel": channel, "data_points": [data_point], "uuid": str(uuidlib.uuid4()), "time": t, "color": -1,
             "interpolation": "linear", "bezier_linked": True, "bezier_left_time": [-0.1, -0.1, -0.1],
             "bezier_left_value": [0, 0, 0], "bezier_right_time": [0.1, 0.1, 0.1], "bezier_right_value": [0, 0, 0]}
    if easing:
        frame["easing"] = easing
    return frame


def bbmodel_animations(animations, exported_path):
    """Animations for a .bbmodel; their animators are named after the bones (bbmodel() matches them)."""
    result = []
    for name, animation in animations.items():
        animators = {}
        for bone, channels in animation["bones"].items():
            frames = [_bb_keyframe(channel, t, {"x": _round(v[0]), "y": _round(v[1]), "z": _round(v[2])}, easing)
                      for channel, keys in channels.items() for t, v, easing in keys]
            animators[str(uuidlib.uuid4())] = {"name": bone, "type": "bone", "keyframes": frames}
        if animation.get("sounds"):
            animators["effects"] = {"name": "Effects", "type": "effect", "keyframes": [
                _bb_keyframe("sound", t, {"effect": effect, "file": ""}) for t, effect in animation["sounds"]]}
        result.append({
            "uuid": str(uuidlib.uuid4()), "name": name, "loop": animation["loop"], "override": False,
            "length": animation["length"], "snapping": 24, "selected": False, "saved": True, "path": exported_path,
            "anim_time_update": "", "blend_weight": "", "start_delay": "", "loop_delay": "", "animators": animators,
        })
    return result


# --- animation sampling (linear, ignores easing: for previews) ------------------------------------------------------

def sample_channel(channel, t):
    if channel is None:
        return None
    if isinstance(channel, dict) and "vector" in channel:
        return np.array(channel["vector"], dtype=float)
    if isinstance(channel, list):
        return np.array(channel, dtype=float)
    keys = sorted((float(k), np.array(v["vector"] if isinstance(v, dict) else v, dtype=float)) for k, v in channel.items())
    if t <= keys[0][0]:
        return keys[0][1]
    for (t0, v0), (t1, v1) in zip(keys, keys[1:]):
        if t0 <= t <= t1:
            return v0 + (v1 - v0) * ((t - t0) / (t1 - t0) if t1 > t0 else 0)
    return keys[-1][1]


def pose_from_animation(animation, t):
    pose = {}
    for bone, channels in animation.get("bones", {}).items():
        pose[bone] = {key: sample_channel(channels.get(key), t) for key in ("rotation", "position", "scale")}
    return pose


# --- preview renderer -------------------------------------------------------------------------------------------------

def bone_matrices(model, pose=None):
    """Affine transform (3x3, offset) of every bone, in bb space, with an optional pose {bone: {rotation, position, scale}}."""
    pose = pose or {}
    result = {}

    def resolve(bone):
        if bone.name in result:
            return result[bone.name]
        p = pose.get(bone.name, {})
        r = np.array(bone.rotation, dtype=float)
        if p.get("rotation") is not None:
            r = r + p["rotation"] * np.array([-1, -1, 1])
        m = euler_matrix(*r)
        if p.get("scale") is not None:
            m = m @ np.diag(p["scale"])
        pivot = np.array(bone.pivot, dtype=float)
        offset = pivot - m @ pivot
        if p.get("position") is not None:
            offset = offset + p["position"] * np.array([-1, 1, 1])
        if bone.parent:
            pm, po = resolve(bone.parent)
            m, offset = pm @ m, pm @ offset + po
        result[bone.name] = (m, offset)
        return result[bone.name]

    for bone in model.bones:
        resolve(bone)
    return result


LIGHT0 = np.array([0.2, 1.0, -0.7]) / np.linalg.norm([0.2, 1.0, -0.7])
LIGHT1 = np.array([-0.2, 1.0, 0.7]) / np.linalg.norm([-0.2, 1.0, 0.7])


def render(model, azimuth=150, elevation=25, scale=8, pose=None, size=None, background=(46, 52, 64, 255), ground=True,
           texture=None, cull=False):
    """Orthographic view: azimuth 180 looks at the front (north), 0 at the back, 90 from +x (east)."""
    texture = np.asarray((texture or model.texture).convert("RGBA"), dtype=np.float32)
    mats = bone_matrices(model, pose)
    az, el = math.radians(azimuth), math.radians(elevation)
    cam = np.array([math.sin(az) * math.cos(el), math.sin(el), math.cos(az) * math.cos(el)])
    right = np.cross(-cam, [0, 1, 0])
    right /= np.linalg.norm(right)
    up = np.cross(right, -cam)

    quads = []
    for cube in model.cubes():
        m, o = mats[cube.bone.name]
        rot = euler_matrix(*cube.rotation)
        origin = np.array(cube.origin)
        frm = np.array(cube.frm) - cube.inflate
        to = np.array(cube.to) + cube.inflate
        for face in FACES:
            if cube.uvs[face][2] == 0 or cube.uvs[face][3] == 0:
                continue
            pts = [m @ (rot @ (np.array(p) - origin) + origin) + o for p in face_corners(frm, to, face)]
            normal = m @ rot @ np.array(NORMALS[face], dtype=float)
            nlen = np.linalg.norm(normal)
            if nlen < 1e-9:
                continue
            normal /= nlen
            facing = float(normal @ cam)
            # GeckoLib draws both sides of every face (cutout, no culling)
            if cull and facing <= 1e-6:
                continue
            light = min(1.0, 0.4 + 0.6 * (max(0, normal @ LIGHT0) + max(0, normal @ LIGHT1)))
            quads.append((pts, cube.uvs[face], light, facing))
    # faces turned to the camera first: they win over a back face at the same depth (flat planes)
    quads.sort(key=lambda q: -q[3])

    all_pts = np.array([p for q in quads for p in q[0]])
    if ground:
        lo, hi = all_pts.min(0), all_pts.max(0)
        all_pts = np.vstack([all_pts, [[lo[0], 0, lo[2]], [hi[0], 0, hi[2]], [lo[0], 0, hi[2]], [hi[0], 0, lo[2]]]])
    sx, sy = all_pts @ right, all_pts @ up
    margin = 2
    x0, y1 = sx.min() - margin, sy.max() + margin
    width = int((sx.max() - sx.min() + 2 * margin) * scale)
    height = int((sy.max() - sy.min() + 2 * margin) * scale)
    color = np.zeros((height, width, 4), dtype=np.float32)
    color[:] = background
    depth = np.full((height, width), -1e9, dtype=np.float32)

    def to_screen(p):
        return np.array([(p @ right - x0) * scale, (y1 - p @ up) * scale, p @ cam])

    if ground:
        # soft shadow under the model
        lo, hi = all_pts.min(0), all_pts.max(0)
        center = np.array([(lo[0] + hi[0]) / 2, 0, (lo[2] + hi[2]) / 2])
        ys, xs = np.mgrid[0:height, 0:width]
        c = to_screen(center)
        rx, ry = (hi[0] - lo[0]) * 0.42 * scale, (hi[2] - lo[2]) * 0.42 * scale * math.sin(el) + 1
        d = ((xs - c[0]) / rx) ** 2 + ((ys - c[1]) / max(ry, 1)) ** 2
        shade = np.clip(1 - d, 0, 1) * 0.35
        color[..., :3] *= (1 - shade[..., None])

    tex_h, tex_w = texture.shape[:2]
    for pts, (u, v, w, h), light, _ in quads:
        a, b, c = (to_screen(p) for p in pts)
        e1, e2 = b - a, c - a
        det = e1[0] * e2[1] - e1[1] * e2[0]
        if abs(det) < 1e-6:
            continue
        xs_ = [a[0], b[0], c[0], b[0] + e2[0]]
        ys_ = [a[1], b[1], c[1], b[1] + e2[1]]
        bx0, bx1 = max(0, int(min(xs_))), min(width - 1, int(max(xs_)) + 1)
        by0, by1 = max(0, int(min(ys_))), min(height - 1, int(max(ys_)) + 1)
        if bx0 > bx1 or by0 > by1:
            continue
        ys, xs = np.mgrid[by0:by1 + 1, bx0:bx1 + 1]
        px, py = xs + 0.5 - a[0], ys + 0.5 - a[1]
        s = (px * e2[1] - py * e2[0]) / det
        t = (e1[0] * py - e1[1] * px) / det
        inside = (s >= 0) & (s < 1) & (t >= 0) & (t < 1)
        z = a[2] + s * e1[2] + t * e2[2]
        # a negative size reads the texture backwards, from the texel before u (or v)
        tu = np.clip(np.floor(u + s * w - (1e-4 if w < 0 else 0)).astype(int), 0, tex_w - 1)
        tv = np.clip(np.floor(v + t * h - (1e-4 if h < 0 else 0)).astype(int), 0, tex_h - 1)
        texel = texture[tv, tu]
        visible = inside & (texel[..., 3] > 127) & (z > depth[by0:by1 + 1, bx0:bx1 + 1])
        region = color[by0:by1 + 1, bx0:bx1 + 1]
        region[visible, :3] = texel[visible, :3] * light
        region[visible, 3] = 255
        depth[by0:by1 + 1, bx0:bx1 + 1][visible] = z[visible]
    return Image.fromarray(np.clip(color, 0, 255).astype(np.uint8), "RGBA")


def sheet(images, columns=None, background=(46, 52, 64, 255), labels=None):
    from PIL import ImageDraw, ImageFont
    try:
        font = ImageFont.truetype("arial.ttf", 16)
    except OSError:
        font = None
    columns = columns or len(images)
    rows = (len(images) + columns - 1) // columns
    cw, ch = max(i.width for i in images), max(i.height for i in images)
    out = Image.new("RGBA", (cw * columns, ch * rows), background)
    draw = ImageDraw.Draw(out)
    for k, im in enumerate(images):
        x, y = (k % columns) * cw, (k // columns) * ch
        out.paste(im, (x + (cw - im.width) // 2, y + (ch - im.height) // 2))
        if labels:
            draw.text((x + 6, y + 4), labels[k], fill=(255, 255, 255, 255), font=font)
    return out
