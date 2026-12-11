package com.dofuscraft.render.effect;

import com.dofuscraft.entity.spell.ZoneMarkEntity;
import net.fabricmc.api.EnvType;
import net.fabricmc.api.Environment;
import net.fabricmc.fabric.api.client.rendering.v1.level.LevelRenderContext;
import net.fabricmc.fabric.api.client.rendering.v1.level.LevelRenderEvents;
import net.minecraft.client.Minecraft;
import net.minecraft.client.multiplayer.ClientLevel;
import net.minecraft.client.renderer.rendertype.RenderTypes;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.phys.Vec3;

import java.util.ArrayList;
import java.util.List;

/**
 * The zones the spells of the mobs are about to strike (see ZoneMarkEntity): a red circle on the ground, filling up from
 * its middle until they strike.
 */
@Environment(EnvType.CLIENT)
public final class ZoneMarkRenderer {
    private static final Vec3 UP = new Vec3(0, 1, 0);
    private static final int RED = 0xE04030;
    private static final int SIDES = 40;
    private static final double LIFT = 0.03;
    private static final double EDGE = 0.08;
    private static final float EDGE_ALPHA = 0.85f;
    // the whole zone, and the part filled up
    private static final float ZONE_ALPHA = 0.14f;
    private static final float FILL_ALPHA = 0.26f;

    private ZoneMarkRenderer() {
    }

    public static void register() {
        LevelRenderEvents.COLLECT_SUBMITS.register(ZoneMarkRenderer::draw);
    }

    private record Zone(Vec3 center, double radius, float progress) {
    }

    private static void draw(LevelRenderContext context) {
        ClientLevel level = Minecraft.getInstance().level;
        if (level == null) {
            return;
        }
        float partialTick = context.levelState().worldPartialTicks;
        List<Zone> zones = new ArrayList<>();
        for (Entity entity : level.entitiesForRendering()) {
            if (entity instanceof ZoneMarkEntity mark) {
                zones.add(new Zone(mark.position().add(0, LIFT, 0), mark.radius(), mark.progress(partialTick)));
            }
        }
        if (zones.isEmpty()) {
            return;
        }
        Vec3 camera = context.levelState().cameraRenderState.pos;
        context.submitNodeCollector().submitCustomGeometry(context.poseStack(), RenderTypes.debugQuads(), (pose, buffer) -> {
            BeamGeometry geometry = new BeamGeometry(pose, buffer, camera);
            for (Zone zone : zones) {
                geometry.disk(zone.center(), UP, 0, zone.radius(), RED, ZONE_ALPHA, RED, ZONE_ALPHA, SIDES);
                geometry.disk(zone.center().add(0, 0.003, 0), UP, 0, zone.radius() * zone.progress(), RED, FILL_ALPHA, RED, FILL_ALPHA, SIDES);
                geometry.disk(zone.center().add(0, 0.006, 0), UP, zone.radius() - EDGE, zone.radius(), RED, EDGE_ALPHA, RED, EDGE_ALPHA, SIDES);
            }
        });
    }
}
