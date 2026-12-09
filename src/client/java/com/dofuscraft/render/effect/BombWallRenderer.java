package com.dofuscraft.render.effect;

import com.dofuscraft.AimedSpellItem;
import com.dofuscraft.Miniature;
import com.dofuscraft.entity.BombEntity;
import com.dofuscraft.spell.BombWalls;
import com.dofuscraft.spell.RogueSpells;
import com.dofuscraft.spell.Spell;
import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.blaze3d.vertex.VertexConsumer;
import net.fabricmc.api.EnvType;
import net.fabricmc.api.Environment;
import net.fabricmc.fabric.api.client.event.lifecycle.v1.ClientTickEvents;
import net.fabricmc.fabric.api.client.rendering.v1.level.LevelRenderContext;
import net.fabricmc.fabric.api.client.rendering.v1.level.LevelRenderEvents;
import net.minecraft.client.Minecraft;
import net.minecraft.client.multiplayer.ClientLevel;
import net.minecraft.client.player.LocalPlayer;
import net.minecraft.client.renderer.rendertype.RenderTypes;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.util.Mth;
import net.minecraft.util.RandomSource;
import net.minecraft.util.Util;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.Vec3;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;

/**
 * The walls of fire of the Rogues (BombWalls), worked out by each client from where their bombs are: a lane of fire
 * on the ground between two bombs, its edges brighter, flickering, flames rising from it (the glyph of Mur de Feu,
 * FX 4756 of Dofus 3, its flames and its yellow light). While the player aims Explobombe at the ground, the walls the
 * bomb would make with his are drawn fainter, before he throws it. Each lane is as wide as the cells of its wall: a
 * block for the bombs of normal size, an eighth of one for the bombs of a tiny Rogue (see BombWalls).
 */
@Environment(EnvType.CLIENT)
public final class BombWallRenderer {
    // the lane this wide, its edges this wide, just above the ground: in a cell a block wide, times the size of the cell
    private static final float HALF_WIDTH = 0.42f;
    private static final float EDGE = 0.07f;
    private static final float LIFT = 0.03f;
    private static final int FIRE = 0xFFC83C;
    private static final int FIRE_EDGE = 0xFF7A14;
    private static final float FILL = 0.28f;
    private static final float LINE = 0.75f;
    // the walls the bomb would make: fainter
    private static final float PREVIEW = 0.45f;
    // flames out of each block of fire, a tick: this likely
    private static final float FLAME_CHANCE = 0.3f;
    private static final float SMALL_FLAME_CHANCE = 0.08f;

    private BombWallRenderer() {
    }

    public static void register() {
        LevelRenderEvents.COLLECT_SUBMITS.register(BombWallRenderer::draw);
        ClientTickEvents.END_CLIENT_TICK.register(BombWallRenderer::flames);
    }

    /** The walls of the bombs of each Rogue in the world of this client. */
    private static List<BombWalls.Wall> walls(Level level) {
        Map<Integer, List<BombEntity>> byOwner = new HashMap<>();
        for (BombEntity bomb : BombEntity.in(level)) {
            byOwner.computeIfAbsent(bomb.ownerId(), key -> new ArrayList<>()).add(bomb);
        }
        List<BombWalls.Wall> walls = new ArrayList<>();
        byOwner.values().forEach(bombs -> walls.addAll(BombWalls.of(level, bombs)));
        return walls;
    }

    private static void flames(Minecraft client) {
        ClientLevel level = client.level;
        if (level == null || client.isPaused()) {
            return;
        }
        RandomSource random = level.getRandom();
        for (BombWalls.Wall wall : walls(level)) {
            for (BombWalls.Cell cell : wall.cells()) {
                // all over the cell, as small as it is (their size and speed are shrunk near a tiny player, see
                // ParticleEngineMixin)
                double size = cell.size();
                double x = cell.x() * size;
                double z = cell.z() * size;
                double y = floor(level, cell) + 0.05 * size;
                if (random.nextFloat() < FLAME_CHANCE) {
                    level.addParticle(ParticleTypes.FLAME, x + 0.1 * size + random.nextDouble() * 0.8 * size, y,
                            z + 0.1 * size + random.nextDouble() * 0.8 * size, 0, 0.02 + random.nextDouble() * 0.02, 0);
                }
                if (random.nextFloat() < SMALL_FLAME_CHANCE) {
                    level.addParticle(ParticleTypes.SMALL_FLAME, x + random.nextDouble() * size, y, z + random.nextDouble() * size,
                            0, 0.03, 0);
                }
            }
        }
    }

    private static void draw(LevelRenderContext context) {
        Minecraft client = Minecraft.getInstance();
        ClientLevel level = client.level;
        LocalPlayer player = client.player;
        if (level == null || player == null) {
            return;
        }
        List<Lane> lit = new ArrayList<>();
        walls(level).forEach(wall -> lit.addAll(lanes(wall.cells())));
        List<Lane> preview = preview(level, player, context.levelState().worldPartialTicks);
        if (lit.isEmpty() && preview.isEmpty()) {
            return;
        }
        Vec3 camera = context.levelState().cameraRenderState.pos;
        PoseStack poseStack = context.poseStack();
        poseStack.pushPose();
        poseStack.translate(-camera.x, -camera.y, -camera.z);
        float time = (Util.getMillis() % 100000) / 1000f;
        context.submitNodeCollector().submitCustomGeometry(poseStack, RenderTypes.debugQuads(), (pose, buffer) -> {
            for (Lane lane : lit) {
                BombWalls.Cell cell = lane.cell();
                float flicker = 0.85f + 0.15f * Mth.sin(time * 9 + cell.x() * 1.7f + cell.z() * 2.3f);
                lane(pose, buffer, level, lane, flicker);
            }
            for (Lane lane : preview) {
                lane(pose, buffer, level, lane, PREVIEW);
            }
        });
        poseStack.popPose();
    }

    /**
     * The cells of the walls the bomb aimed with Explobombe would make with the ones of the player, if any: a bomb of
     * his size.
     */
    private static List<Lane> preview(Level level, LocalPlayer player, float partialTick) {
        ItemStack stack = player.getMainHandItem();
        if (!(stack.getItem() instanceof AimedSpellItem spell) || spell.spell() != Spell.EXPLOBOMB) {
            return List.of();
        }
        AimedSpellItem.Aim aim = spell.aim(level, player, stack, partialTick);
        List<BombEntity> bombs = BombEntity.of(player);
        if (aim == null || aim.creature() != null || bombs.size() >= RogueSpells.MAX_BOMBS) {
            return List.of();
        }
        List<Lane> lanes = new ArrayList<>();
        BombWalls.with(level, aim.spot(), Miniature.scale(player), bombs).forEach(wall -> lanes.addAll(lanes(wall)));
        return lanes;
    }

    /** A cell of a wall, the wall going along x or along z. */
    private record Lane(BombWalls.Cell cell, boolean alongX) {
    }

    private static List<Lane> lanes(List<BombWalls.Cell> cells) {
        // the cells of a wall have the same z along x
        boolean alongX = cells.size() < 2 || cells.get(0).z() == cells.get(1).z();
        return cells.stream().map(cell -> new Lane(cell, alongX)).toList();
    }

    // the lane of fire over a cell of a wall, as bright as that, the whole cell long, its edges along the wall: as wide
    // as the cell is
    private static void lane(PoseStack.Pose pose, VertexConsumer buffer, Level level, Lane lane, float brightness) {
        BombWalls.Cell cell = lane.cell();
        float size = cell.size();
        float y = (float) floor(level, cell) + LIFT * size;
        float x = (float) cell.middleX();
        float z = (float) cell.middleZ();
        float half = 0.5f * size;
        float h = HALF_WIDTH * size;
        float edge = EDGE * size;
        if (lane.alongX()) {
            quad(pose, buffer, x - half, z - h, x + half, z + h, y, FIRE, FILL * brightness);
            quad(pose, buffer, x - half, z - h, x + half, z - h + edge, y + 0.002f, FIRE_EDGE, LINE * brightness);
            quad(pose, buffer, x - half, z + h - edge, x + half, z + h, y + 0.002f, FIRE_EDGE, LINE * brightness);
        } else {
            quad(pose, buffer, x - h, z - half, x + h, z + half, y, FIRE, FILL * brightness);
            quad(pose, buffer, x - h, z - half, x - h + edge, z + half, y + 0.002f, FIRE_EDGE, LINE * brightness);
            quad(pose, buffer, x + h - edge, z - half, x + h, z + half, y + 0.002f, FIRE_EDGE, LINE * brightness);
        }
    }

    private static void quad(PoseStack.Pose pose, VertexConsumer buffer, float x0, float z0, float x1, float z1, float y, int color,
                             float alpha) {
        float red = (color >> 16 & 0xFF) / 255f;
        float green = (color >> 8 & 0xFF) / 255f;
        float blue = (color & 0xFF) / 255f;
        buffer.addVertex(pose, x0, y, z0).setColor(red, green, blue, alpha);
        buffer.addVertex(pose, x0, y, z1).setColor(red, green, blue, alpha);
        buffer.addVertex(pose, x1, y, z1).setColor(red, green, blue, alpha);
        buffer.addVertex(pose, x1, y, z0).setColor(red, green, blue, alpha);
    }

    // where the ground is in this cell: its bottom, or the top of the slab in it
    private static double floor(Level level, BombWalls.Cell cell) {
        double top = BombWalls.collisionTop(level, cell.box());
        return Double.isNaN(top) ? cell.minY() : top;
    }
}
