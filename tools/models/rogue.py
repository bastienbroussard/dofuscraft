"""
The bomb of the Fire Rogue and the effects of his spells, after Dofus 3 (see dofus-tools/sorts/roublard):
- rogue_bomb: the Explobombe (monster 3112, bone 1562), a yellow ball with dark spots like a skull, orange on top,
  black underneath, a dark cap and a twig of a fuse sparkling at its tip; idle, its fuse swaying and its spark
  flickering. Drawn bigger with its Combo by its renderer (BombRenderer). Thrown, it is the same model (ThrownBomb).
- explobomb_explosion: its explosion, FX 8301 and 8302 together: a burst of fire rising white then yellow then orange
  out of the ground, a ring of yellow flames spreading as far as it hits (2 blocks) and dying out tuft after tuft
  around a dark scorched crater.
- pulsar_burst: Pulsar (FX 8324): a flash, then a dome of fire, yellow at its heart and orange at its edge, collapsing
  into beige puffs of smoke around it, as wide as its zone.
- kick_gust: Botte (FX 8290): four crescents of pale wind blown out along the cross of its pushes, each bulging the way
  it goes, over a jet along the ground, a white swirl turning at their middle, and a spark.
The explosion and the gust fade out at their end: drawn more and more see-through by their renderer (SpellFxRenderer).
The tongues of flame, the embers and the smoke of Dofus are left to particles (RogueSpells).

Writes src/client/resources/assets/dofuscraft/geckolib/models/spell/<name>.geo.json, textures/entity/spell/<name>.png
and <name>_glowmask.png, geckolib/animations/spell/<name>.animation.json, and <models folder>/<name>.bbmodel and .png
(not overwritten without --force); previews in --preview <folder>.

Run with: python tools/models/rogue.py [--models E:/Desktop/dofuscraft_models] [--preview <folder>] [--no-export]
[--force]. Needs numpy and Pillow.
"""
import math

import gobball_family as fam
import model_kit as kit
import spell_fx
from gobball_family import CLEAR, I, O, S, cell, mix, noise, rgb

# --- the bomb ---------------------------------------------------------------------------------------------------------

BOMB = {"yellow": rgb("#ffcc00"), "yellow_shade": rgb("#f0b400"), "orange": rgb("#ff9a00"), "orange_light": rgb("#ffb01e"),
        "spot": rgb("#3a3a3c"), "spot_edge": rgb("#2c2c2e"), "black": rgb("#1e1e20"), "black_light": rgb("#2e2e31"),
        "cap": rgb("#4a4a4e"), "cap_light": rgb("#66666b"), "hole": rgb("#161617"),
        "fuse": rgb("#9a6630"), "fuse_dark": rgb("#6e4519")}
# its middle, in pixels: a ball 10 wide, on the ground
CENTER = (0, 5, 0)
# the dark spots, as directions from its middle: a skull on its front (-z), two eyes over a nose, more around it
SPOTS = ((-0.45, 0.3, -0.85), (0.45, 0.3, -0.85), (0.0, -0.25, -1.0), (0.95, 0.15, -0.1), (-0.95, 0.15, 0.1),
         (0.35, 0.25, 0.95), (-0.5, -0.2, 0.85))


def bomb_body(ctx):
    x, y, z = (ctx.model[0] - CENTER[0], ctx.model[1] - CENTER[1], ctx.model[2] - CENTER[2])
    length = math.sqrt(x * x + y * y + z * z) or 1
    d = (x / length, y / length, z / length)
    n = noise(*cell(ctx), 3)
    if d[1] < -0.62:
        return BOMB["black_light"] if n > 0.7 else BOMB["black"]
    for spot in SPOTS:
        s = math.sqrt(sum(c * c for c in spot))
        closeness = sum(a * b / s for a, b in zip(d, spot))
        if closeness > 0.975:
            return BOMB["spot"]
        if closeness > 0.96:
            return BOMB["spot_edge"]
    # orange on top, toward its back left like the sprite of Dofus, yellow elsewhere
    if d[1] > 0.35 or d[1] > 0.05 and d[0] < -0.2:
        return BOMB["orange_light"] if n > 0.8 else BOMB["orange"]
    return BOMB["yellow_shade"] if d[1] < -0.35 else BOMB["yellow"]


def bomb_cap(ctx):
    if ctx.normal[1] > 0.5:
        x, z = ctx.model[0], ctx.model[2]
        return BOMB["hole"] if abs(x) < 1 and abs(z) < 1 else BOMB["cap_light"]
    return BOMB["cap"]


def bomb_fuse(ctx):
    return BOMB["fuse_dark"] if ctx.normal[0] > 0.5 or ctx.normal[2] > 0.5 else BOMB["fuse"]


def spark(ctx):
    """A star of light, white at its heart, yellow then orange at the tips of its four rays."""
    flat_z = abs(ctx.cube.to[2] - ctx.cube.frm[2]) < 1e-6
    across = ctx.local[0] - (ctx.cube.frm[0] + ctx.cube.to[0]) / 2 if flat_z else ctx.local[2] - (ctx.cube.frm[2] + ctx.cube.to[2]) / 2
    up = ctx.local[1] - (ctx.cube.frm[1] + ctx.cube.to[1]) / 2
    a, b = abs(across), abs(up)
    if a < 0.6 and b < 0.6:
        return (255, 252, 230, 255)
    if a < 0.6 or b < 0.6:
        r = max(a, b)
        return (255, 230, 90, 240) if r < 1.6 else (255, 150, 30, 200)
    return CLEAR


def rogue_bomb():
    model = kit.Model("rogue_bomb")
    root = model.bone("root", (0, 0, 0))
    body = model.bone("body", (0, 0, 0), parent=root)
    # a ball: a cube of 8 with a slab of 6 on each of its faces
    model.cube(body, (-4, 1, -4), (4, 9, 4), bomb_body, name="ball")
    model.cube(body, (-3, 9, -3), (3, 10, 3), bomb_body, name="ball_top")
    model.cube(body, (-3, 0, -3), (3, 1, 3), bomb_body, name="ball_bottom")
    model.cube(body, (4, 2, -3), (5, 8, 3), bomb_body, name="ball_east")
    model.cube(body, (-5, 2, -3), (-4, 8, 3), bomb_body, name="ball_west")
    model.cube(body, (-3, 2, -5), (3, 8, -4), bomb_body, name="ball_north")
    model.cube(body, (-3, 2, 4), (3, 8, 5), bomb_body, name="ball_south")
    model.cube(body, (-2, 10, -2), (2, 12, 2), bomb_cap, name="cap")
    fuse = model.bone("fuse", (0, 12, 0), parent=body)
    # a twig bent backward and to the left, like the one of Dofus
    model.cube(fuse, (0, 12, 0), (1, 16, 1), bomb_fuse, rotation=(0, 0, 12), origin=(0.5, 12, 0.5), name="fuse_low")
    tip = model.bone("fuse_tip", (-0.3, 15.8, 0.5), parent=fuse)
    model.cube(tip, (-0.8, 15.8, 0), (0.2, 19.8, 1), bomb_fuse, rotation=(0, 0, 25), origin=(-0.3, 15.8, 0.5), name="fuse_high")
    spark_bone = model.bone("spark", (-2, 19.5, 0.5), parent=tip)
    fam.crossed_planes(model, spark_bone, (-2, 17.5, 0.5), 4, 4, spark, spark, "spark")
    for cube in spark_bone.cubes:
        cube.params["glow"] = True
    return model


def bomb_idle():
    """Its fuse sways, its spark flickers, its body breathes a little."""
    length = 1.2
    return {"length": length, "loop": "loop", "bones": {
        "body": {"scale": [(0, [1, 1, 1], None), (length / 2, [1.03, 0.96, 1.03], S), (length, [1, 1, 1], S)]},
        "fuse": {"rotation": [(0, [0, 0, -5], None), (length / 2, [4, 0, 6], S), (length, [0, 0, -5], S)]},
        "spark": {"scale": [(0, [1, 1, 1], None), (0.15, [1.5, 1.5, 1.5], None), (0.3, [0.7, 0.7, 0.7], None),
                            (0.45, [1.3, 1.3, 1.3], None), (0.6, [0.9, 0.9, 0.9], None), (0.75, [1.5, 1.5, 1.5], None),
                            (0.9, [0.8, 0.8, 0.8], None), (1.05, [1.2, 1.2, 1.2], None), (length, [1, 1, 1], None)]},
    }}


# --- shared: flames ---------------------------------------------------------------------------------------------------

def plane_coords(ctx):
    """Where a texel is on a vertical plane: across it from its middle, and up from its bottom, in pixels."""
    flat_z = abs(ctx.cube.to[2] - ctx.cube.frm[2]) < 1e-6
    if flat_z:
        across = ctx.local[0] - (ctx.cube.frm[0] + ctx.cube.to[0]) / 2
    else:
        across = ctx.local[2] - (ctx.cube.frm[2] + ctx.cube.to[2]) / 2
    return across, ctx.local[1] - ctx.cube.frm[1]


def ground_coords(ctx):
    """Where a texel is on a flat plane on the ground, from its middle, in pixels."""
    return (ctx.local[0] - (ctx.cube.frm[0] + ctx.cube.to[0]) / 2, ctx.local[2] - (ctx.cube.frm[2] + ctx.cube.to[2]) / 2)


# from the heart of a fire to its edge: white, pale yellow, yellow, orange
FIRE = [(0.3, (255, 250, 225, 235)), (0.55, (255, 236, 130, 225)), (0.8, (255, 205, 40, 215)), (1.0, (255, 140, 20, 200))]


def fire_color(ratio, palette=FIRE):
    for limit, color in palette:
        if ratio <= limit:
            return color
    return CLEAR


def flame(width, height, seed, palette=FIRE):
    """A tongue of flame on a vertical plane: wide at its base, licking up into points."""

    def paint(ctx):
        across, up = plane_coords(ctx)
        t = up / height
        if t < 0 or t > 1:
            return CLEAR
        wobble = 0.25 * math.sin(t * 7 + seed) * t
        half = width / 2 * (1 - t ** 1.6) * (1 + 0.15 * math.sin(seed * 3 + t * 11))
        if half <= 0:
            return CLEAR
        ratio = abs(across / half - wobble)
        if ratio > 1:
            return CLEAR
        return fire_color(max(ratio, t * 0.9), palette)

    return paint


# --- the explosion ----------------------------------------------------------------------------------------------------

# the explosion hits 2 blocks around it (RogueSpells#EXPLOSION_RADIUS): its ring of flames that far at size 1
RING_RADIUS = 28
TUFTS = 14
EXPLOSION_LENGTH = 1.0
CRATER = {"dark": rgb("#2b2a22"), "crack": rgb("#17160f"), "ash": rgb("#4a473a")}


def burst(ctx):
    """The fire rising out of the bomb: a bulb of puffs, white at its heart, licking up."""
    across, up = plane_coords(ctx)
    puffs = ((0, 9, 9), (-6, 7, 6), (6, 8, 6), (-3, 16, 6), (4, 17, 5), (0, 22, 4.5), (-7, 13, 4), (7, 14, 4))
    best = 0
    for px, py, r in puffs:
        d = math.sqrt((across - px) ** 2 + (up - py) ** 2) / r
        best = max(best, 1 - d)
    if best <= 0:
        return CLEAR
    return fire_color(1 - min(best * 1.6, 1) * 0.95)


def glow_ring(ctx):
    """The yellow glow of the ground under the ring of flames, fading toward its middle."""
    x, z = ground_coords(ctx)
    r = math.sqrt(x * x + z * z) / RING_RADIUS
    if r > 1.05 or r < 0.55:
        return CLEAR
    edge = 1 - abs(r - 0.85) / 0.3
    if edge <= 0:
        return CLEAR
    flicker = noise(int(x), 0, int(z), 11)
    alpha = int(70 + 120 * edge * (0.7 + 0.3 * flicker))
    return (255, 214, 60, alpha) if r > 0.8 else (255, 170, 40, int(alpha * 0.8))


def crater(ctx):
    x, z = ground_coords(ctx)
    r = math.sqrt(x * x + z * z)
    jag = 1.2 * noise(int(math.atan2(z, x) * 4), 0, 0, 5)
    if r > 8 + jag:
        return CLEAR
    n = noise(int(x), 0, int(z), 7)
    # cracks out from its middle
    angle = math.degrees(math.atan2(z, x)) % 45
    if r > 2 and (angle < 4 or n > 0.9):
        return CRATER["crack"]
    return CRATER["ash"] if r > 6.5 and n > 0.5 else CRATER["dark"]


def explosion():
    model = kit.Model("explobomb_explosion")
    root = model.bone("root", (0, 0, 0))
    ring = model.bone("ring", (0, 0, 0), parent=root)
    model.cube(ring, (-RING_RADIUS - 2, 0.4, -RING_RADIUS - 2), (RING_RADIUS + 2, 0.4, RING_RADIUS + 2), glow_ring,
               name="ring_glow", glow=True)
    for k in range(TUFTS):
        a = 2 * math.pi * k / TUFTS
        x, z = RING_RADIUS * math.cos(a), RING_RADIUS * math.sin(a)
        tuft = model.bone(f"tuft_{k}", (x, 0, z), parent=ring)
        height = 7 + (k * 5) % 4
        paint = flame(6, height, k)
        fam.crossed_planes(model, tuft, (round(x), 0, round(z)), 6, height, paint, paint, f"tuft_{k}",
                           rotation=(0, 45, 0))
        for cube in tuft.cubes:
            cube.params["glow"] = True
    scorch = model.bone("crater", (0, 0, 0), parent=root)
    model.cube(scorch, (-10, 0.2, -10), (10, 0.2, 10), crater, name="crater")
    column = model.bone("burst", (0, 0, 0), parent=root)
    for angle in (0, 45, 90, 135):
        model.cube(column, (-12, 0, 0), (12, 26, 0), burst, rotation=(0, angle, 0), origin=(0, 0, 0), name=f"burst_{angle}",
                   glow=True)
    return model


def explosion_animation():
    """Like 8302: the fire bursts up white (f0-3), puffs up yellow and orange (f3-12), and breaks into embers rising
    (f12-21); like 8301: the ring spreads out (f0-8) and its flames die out one after the other (f12-30), its glow and
    the crater still there at the end, faded out by the renderer."""
    bones = {
        "burst": {"scale": [(0, [0.2, 0.2, 0.2], None), (0.1, [1, 0.9, 1], O), (0.3, [1.1, 1.25, 1.1], S),
                            (0.5, [0.45, 1.5, 0.45], I), (0.6, [0, 1.6, 0], None)],
                  "position": [(0, [0, 0, 0], None), (0.3, [0, 1, 0], None), (0.6, [0, 6, 0], I)]},
        "ring": {"scale": [(0, [0.25, 1, 0.25], None), (0.25, [1, 1, 1], O), (EXPLOSION_LENGTH, [1.1, 1, 1.1], None)]},
        "crater": {"scale": [(0, [0, 1, 0], None), (0.08, [1, 1, 1], O)]},
    }
    for k in range(TUFTS):
        out = 0.45 + 0.35 * ((k * 7) % TUFTS) / TUFTS
        bones[f"tuft_{k}"] = {"scale": [(0, [0, 0, 0], None), (0.1, [0.3, 0.3, 0.3], None), (0.22, [1, 1.2, 1], O),
                                        (out, [0.9, 1, 0.9], None), (out + 0.15, [0, 0, 0], I)]}
    return {"length": EXPLOSION_LENGTH, "loop": "hold", "bones": bones}


# --- Pulsar -----------------------------------------------------------------------------------------------------------

PULSAR_LENGTH = 0.8
# its zone: 1.5 blocks around its middle (RogueSpells#PULSAR_RADIUS)
DOME_RADIUS = 20
PUFFS = 10
SMOKE = {"light": rgb("#eadb9e"), "mid": rgb("#d4c080"), "dark": rgb("#b09a5c")}


def dome(ctx):
    across, up = plane_coords(ctx)
    jag = 1.5 * noise(int((across + 40) / 3), 0, 0, 21)
    r = math.sqrt((across / (DOME_RADIUS - jag)) ** 2 + (up / (DOME_RADIUS * 1.1 - jag)) ** 2)
    if r > 1:
        return CLEAR
    return fire_color(r ** 1.3)


def smoke_puff(ctx):
    across, up = plane_coords(ctx)
    puffs = ((0, 3, 3.5), (-3, 2.5, 2.5), (3, 2.5, 2.5), (-1.5, 5.5, 2.2), (1.8, 5, 2.2))
    best = max(1 - math.sqrt((across - px) ** 2 + (up - py) ** 2) / r for px, py, r in puffs)
    if best <= 0:
        return CLEAR
    if best < 0.25:
        return SMOKE["dark"]
    return SMOKE["light"] if up > 4 else SMOKE["mid"]


def flash(ctx):
    across, up = plane_coords(ctx)
    up -= 7
    r = math.sqrt(across * across + up * up)
    star = min(abs(across), abs(up))
    if r < 2.5 or star < 0.8 and r < 7:
        return (255, 255, 240, 250)
    if r < 4:
        return (255, 236, 150, 200)
    return CLEAR


def pulsar_burst():
    model = kit.Model("pulsar_burst")
    root = model.bone("root", (0, 0, 0))
    flash_bone = model.bone("flash", (0, 7, 0), parent=root)
    for angle in (0, 90):
        model.cube(flash_bone, (-7, 0, 0), (7, 14, 0), flash, rotation=(0, angle + 45, 0), origin=(0, 0, 0), name=f"flash_{angle}",
                   glow=True)
    dome_bone = model.bone("dome", (0, 0, 0), parent=root)
    for angle in (0, 45, 90, 135):
        model.cube(dome_bone, (-DOME_RADIUS, 0, 0), (DOME_RADIUS, 22, 0), dome, rotation=(0, angle, 0), origin=(0, 0, 0),
                   name=f"dome_{angle}", glow=True)
    for k in range(PUFFS):
        a = 2 * math.pi * (k + 0.5) / PUFFS
        x, z = round(DOME_RADIUS * 0.9 * math.cos(a)), round(DOME_RADIUS * 0.9 * math.sin(a))
        puff = model.bone(f"puff_{k}", (x, 0, z), parent=root)
        fam.crossed_planes(model, puff, (x, 0, z), 10, 8, smoke_puff, smoke_puff, f"puff_{k}", rotation=(0, 45, 0))
    return model


def pulsar_animation():
    """Like 8324: a flash (f0-2), the fire bursts into a dome (f2-8) and breaks up (f8-14), its beige smoke puffing
    out around it and thinning (f4-24)."""
    bones = {
        "flash": {"scale": [(0, [0.3, 0.3, 0.3], None), (0.04, [1.4, 1.4, 1.4], O), (0.14, [0, 0, 0], I)]},
        "dome": {"scale": [(0, [0, 0, 0], None), (0.05, [0.3, 0.3, 0.3], None), (0.15, [1, 1, 1], O),
                           (0.3, [1.05, 1.1, 1.05], S), (0.45, [0.6, 0.55, 0.6], I), (0.5, [0, 0, 0], I)]},
    }
    for k in range(PUFFS):
        out = 0.5 + 0.25 * ((k * 3) % PUFFS) / PUFFS
        bones[f"puff_{k}"] = {"scale": [(0, [0, 0, 0], None), (0.12, [0.4, 0.4, 0.4], None), (0.25, [1, 1, 1], O),
                                        (out, [1.1, 1.15, 1.1], None), (out + 0.12, [0, 0, 0], I)],
                              "position": [(0, [0, 0, 0], None), (out + 0.12, [0, 2, 0], None)]}
    return {"length": PULSAR_LENGTH, "loop": "hold", "bones": bones}


# --- Botte ------------------------------------------------------------------------------------------------------------

KICK_LENGTH = 0.75
# from pale yellow at its edge to nearly white, as it thins out toward its middle
WIND = {"edge": (255, 252, 196, 230), "mid": (250, 250, 222, 190), "dark": (238, 242, 214, 130)}
# the cross of its pushes, as they are in the model: +x, -x, +z, -z
CROSS = (("east", (1, 0)), ("west", (-1, 0)), ("south", (0, 1)), ("north", (0, -1)))
# the crescents start this far from the middle; as long along their way, as high and as wide, in pixels
GUST_START, GUST_LENGTH, GUST_HEIGHT, GUST_WIDTH = 2, 15, 18, 22
JET_LENGTH = 40


def gust(out, side, reach, half):
    """The color of a crescent bulging outward at this place: how far out it is, and how far to a side of its middle, on
    `reach` by twice `half` pixels. A disc with another one taken out of it behind, thick at its front, its two horns
    thinning backward."""
    out, side = out / reach, side / half
    if math.hypot((out - 0.36) / 0.62, side / 0.97) > 1:
        return CLEAR
    if math.hypot((out - 0.12) / 0.56, side / 0.9) < 1:
        return CLEAR
    front = math.hypot((out - 0.12) / 0.56, side / 0.9) - 1
    return WIND["edge"] if front > 0.34 else WIND["mid"] if front > 0.14 else WIND["dark"]


def gust_profile(dx, dz):
    """A crescent seen from the side, on the vertical plane going through the middle along (dx, dz)."""
    return lambda ctx: gust(ctx.local[0] * dx + ctx.local[2] * dz - GUST_START, ctx.local[1] - GUST_HEIGHT / 2, GUST_LENGTH,
                            GUST_HEIGHT / 2)


def gust_front(dx, dz):
    """A crescent seen from above, flat, its front the way it goes."""
    return lambda ctx: gust(ctx.local[0] * dx + ctx.local[2] * dz - GUST_START, ctx.local[0] * dz + ctx.local[2] * dx, GUST_LENGTH,
                            GUST_WIDTH / 2)


def jet(dx, dz):
    """Streaks of wind along the ground, out of the middle: thinner and fainter away from it."""

    def paint(ctx):
        out = (ctx.local[0] * dx + ctx.local[2] * dz) / JET_LENGTH
        across = ctx.local[0] * dz + ctx.local[2] * dx
        if not 0 < out < 1 or abs(across) > 3 * (1 - 0.7 * out):
            return CLEAR
        if noise(int(across + 8), 0, int(out * 5), 21) > 0.75:
            return CLEAR
        return (255, 255, 240, int(190 * (1 - 0.6 * out)))

    return paint


def swirl(ctx):
    x, z = ground_coords(ctx)
    r = math.sqrt(x * x + z * z)
    angle = math.degrees(math.atan2(z, x)) % 360
    if 6 < r < 7.6 and (angle % 120) < 85:
        return (255, 255, 255, 230)
    if 3.5 < r < 4.7 and ((angle + 60) % 180) < 110:
        return (240, 246, 230, 200)
    return CLEAR


def kick_gust():
    model = kit.Model("kick_gust")
    root = model.bone("root", (0, 0, 0))
    for name, (dx, dz) in CROSS:
        bone = model.bone(f"crescent_{name}", (GUST_START * dx, 0, GUST_START * dz), parent=root)
        near, far = GUST_START, GUST_START + GUST_LENGTH
        ends = sorted((near * (dx + dz), far * (dx + dz)))
        half = GUST_WIDTH / 2
        # in the plane of its way, seen from the side, and flat halfway up, seen from above and from its front
        if dx:
            profile = (ends[0], 0, 0), (ends[1], GUST_HEIGHT, 0)
            front = (ends[0], GUST_HEIGHT / 3, -half), (ends[1], GUST_HEIGHT / 3, half)
            ground = (min(0, JET_LENGTH * dx), 0.3, -3), (max(0, JET_LENGTH * dx), 0.3, 3)
        else:
            profile = (0, 0, ends[0]), (0, GUST_HEIGHT, ends[1])
            front = (-half, GUST_HEIGHT / 3, ends[0]), (half, GUST_HEIGHT / 3, ends[1])
            ground = (-3, 0.3, min(0, JET_LENGTH * dz)), (3, 0.3, max(0, JET_LENGTH * dz))
        model.cube(bone, *profile, gust_profile(dx, dz), name=f"crescent_{name}", glow=True)
        model.cube(bone, *front, gust_front(dx, dz), name=f"front_{name}", glow=True)
        stream = model.bone(f"jet_{name}", (0, 0, 0), parent=root)
        model.cube(stream, *ground, jet(dx, dz), name=f"jet_{name}", glow=True)
    for level, size in (("swirl_low", 1), ("swirl_high", 5)):
        bone = model.bone(level, (0, size, 0), parent=root)
        model.cube(bone, (-8, size, -8), (8, size, 8), swirl, name=level, glow=True)
    spark_bone = model.bone("spark", (0, 4, 0), parent=root)
    fam.crossed_planes(model, spark_bone, (0, 0, 0), 10, 10, kick_spark, kick_spark, "spark", rotation=(0, 45, 0))
    for cube in spark_bone.cubes:
        cube.params["glow"] = True
    return model


def kick_spark(ctx):
    across, up = plane_coords(ctx)
    up -= 5
    r = math.sqrt(across * across + up * up)
    star = min(abs(across), abs(up))
    if r < 1.5 or star < 0.7 and r < 5:
        return (255, 250, 210, 250)
    if star < 1.2 and r < 3.5:
        return (255, 200, 40, 220)
    return CLEAR


def kick_animation():
    """Like 8290: jets along the cross (f0-4), the crescents of wind rising low out of the middle and flying out along it
    (f0-10), slower and slower and spreading (f10-22), the swirl turning and spreading (f2-14), a spark at the kick
    (f0-4); all faded out by the renderer."""
    bones = {
        "spark": {"scale": [(0, [0.4, 0.4, 0.4], None), (0.05, [1.4, 1.4, 1.4], O), (0.2, [0, 0, 0], I)]},
        "swirl_low": {"scale": [(0, [0.3, 1, 0.3], None), (0.3, [1.4, 1, 1.4], O), (KICK_LENGTH, [1.7, 1, 1.7], None)],
                      "rotation": [(0, [0, 0, 0], None), (KICK_LENGTH, [0, -220, 0], O)]},
        "swirl_high": {"scale": [(0, [0.2, 1, 0.2], None), (0.3, [1.1, 1, 1.1], O), (KICK_LENGTH, [1.3, 1, 1.3], None)],
                       "rotation": [(0, [0, 0, 0], None), (KICK_LENGTH, [0, 180, 0], O)]},
    }
    for name, (dx, dz) in CROSS:
        # in an animation, x goes the other way than in the model
        def at(out):
            return [-out * dx, 0, out * dz]

        def along(far, high, wide):
            return [far, high, wide] if dx else [wide, high, far]

        bones[f"crescent_{name}"] = {
            "position": [(0, at(0), None), (0.4, at(30), O), (KICK_LENGTH, at(37), O)],
            "scale": [(0, along(0.8, 0.3, 0.4), None), (0.15, along(1.2, 1, 0.9), O), (KICK_LENGTH, along(1, 1.15, 1.2), O)]}
        bones[f"jet_{name}"] = {
            "scale": [(0, along(0.2, 1, 1), None), (0.12, along(1, 1, 1), O), (0.2, along(1.05, 1, 0.8), None),
                      (0.35, along(1.1, 1, 0), I)]}
    return {"length": KICK_LENGTH, "loop": "hold", "bones": bones}


# --- previews and export ----------------------------------------------------------------------------------------------

def preview(name, animation, times, scale):
    def run(model, anims, out):
        out.mkdir(parents=True, exist_ok=True)
        spell_fx.strip(model, anims, animation, times, scale=scale).save(out / f"{name}_play.png")
        texture = model.texture
        texture.resize((texture.width * 4, texture.height * 4), 0).save(out / f"{name}_texture.png")

    return run


def main():
    args = fam.arguments()
    spell_fx.finish(args, rogue_bomb(), {"animation.model.idle": bomb_idle()}, "rogue_bomb", 64,
                    (1, 1.5, (0, 0.6, 0)), (1, 1.5, 0.6), preview("rogue_bomb", "animation.model.idle", (0, 0.3, 0.6), 14))
    spell_fx.finish(args, explosion(), {"animation.model.play": explosion_animation()}, "explobomb_explosion", 256,
                    (4.5, 3, (0, 1, 0)), (4.5, 3, 1),
                    preview("explobomb_explosion", "animation.model.play", (0.05, 0.15, 0.3, 0.5, 0.7, 0.9), 4))
    spell_fx.finish(args, pulsar_burst(), {"animation.model.play": pulsar_animation()}, "pulsar_burst", 128,
                    (3, 2, (0, 0.7, 0)), (3, 2, 0.7),
                    preview("pulsar_burst", "animation.model.play", (0.03, 0.1, 0.2, 0.35, 0.5, 0.65), 5))
    spell_fx.finish(args, kick_gust(), {"animation.model.play": kick_animation()}, "kick_gust", 128,
                    (6, 1.5, (0, 0.5, 0)), (6, 1.5, 0.5),
                    preview("kick_gust", "animation.model.play", (0.03, 0.12, 0.25, 0.4, 0.55, 0.7), 5))


if __name__ == "__main__":
    main()
