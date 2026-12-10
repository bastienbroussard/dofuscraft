package com.dofuscraft.render.effect;

import com.dofuscraft.entity.spell.BurningGlassEntity;
import net.fabricmc.api.EnvType;
import net.fabricmc.api.Environment;
import net.fabricmc.fabric.api.client.rendering.v1.level.LevelRenderContext;
import net.fabricmc.fabric.api.client.rendering.v1.level.LevelRenderEvents;
import net.minecraft.client.Minecraft;
import net.minecraft.client.multiplayer.ClientLevel;
import net.minecraft.client.renderer.rendertype.RenderTypes;
import net.minecraft.util.ARGB;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.phys.Vec3;

import java.util.ArrayList;
import java.util.List;

/**
 * The sunlight gathered by the ring of the Kankreblath (Effet Loupe, see BurningGlassEntity): a wide beam coming down
 * from the sky through the roof onto the ring, then a cone from its diamond down to a spot of light following its
 * target, where the light stops: on the ground, or on top of what he is under. The spot grows until it fills the thin
 * circle around it, reddening, then bursts into flames.
 */
@Environment(EnvType.CLIENT)
public final class SunbeamRenderer {
    private static final Vec3 UP = new Vec3(0, 1, 0);
    private static final int SUN = 0xFFF3B0;
    private static final int WHITE = 0xFFFDF0;
    private static final int GOLD = 0xFFC94A;
    private static final int FIRE = 0xFF6A1E;
    private static final int SIDES = 24;
    // the beam from the sky: how high it comes from and its radius, the one of the ring
    private static final double SKY = 3;
    private static final double SKY_RADIUS = 0.2;
    // the diamond, under the middle of the ring
    private static final double DIAMOND_RADIUS = 0.08;
    // the spot over the ground, and the circle around it
    private static final double LIFT = 0.004;
    private static final double CIRCLE = 0.006;
    // how much of the beam is left for the one standing in it, who has to see where to run (his screen glares: SunGlare)
    private static final float FROM_INSIDE = 0.3f;
    // the flames shooting up as it bursts
    private static final float FLASH_TICKS = 8;

    private SunbeamRenderer() {
    }

    public static void register() {
        LevelRenderEvents.COLLECT_SUBMITS.register(SunbeamRenderer::draw);
    }

    private record Sunbeam(Vec3 glass, Vec3 stop, float light, float focus, float burst, double radius, float time) {
        /** Whether this point is in the light, or against it. */
        boolean surrounds(Vec3 point) {
            double wide = Math.max(this.radius, SKY_RADIUS) + 0.06;
            return point.y > this.stop.y && Math.hypot(point.x - this.glass.x, point.z - this.glass.z) < wide;
        }
    }

    private static void draw(LevelRenderContext context) {
        ClientLevel level = Minecraft.getInstance().level;
        if (level == null) {
            return;
        }
        float partialTick = context.levelState().worldPartialTicks;
        List<Sunbeam> beams = new ArrayList<>();
        for (Entity entity : level.entitiesForRendering()) {
            if (entity instanceof BurningGlassEntity glass && glass.light(partialTick) > 0) {
                Vec3 at = glass.getPosition(partialTick);
                LivingEntity target = glass.target();
                if (target != null && glass.focus(partialTick) > 0) {
                    // right over him, as he is drawn
                    Vec3 over = target.getPosition(partialTick);
                    at = new Vec3(over.x, at.y, over.z);
                }
                beams.add(new Sunbeam(at, BurningGlassEntity.lightStop(level, at), glass.light(partialTick), glass.focus(partialTick),
                        glass.burst(partialTick), glass.spotRadius(partialTick), glass.tickCount + partialTick));
            }
        }
        if (beams.isEmpty()) {
            return;
        }
        Vec3 camera = context.levelState().cameraRenderState.pos;
        context.submitNodeCollector().submitCustomGeometry(context.poseStack(), RenderTypes.debugQuads(), (pose, buffer) -> {
            BeamGeometry geometry = new BeamGeometry(pose, buffer, camera);
            beams.forEach(beam -> draw(geometry, beam, beam.surrounds(camera) ? FROM_INSIDE : 1));
        });
    }

    private static void draw(BeamGeometry geometry, Sunbeam beam, float beamShare) {
        float light = beam.light();
        float sunlight = light * beamShare;
        float focus = beam.focus();
        Vec3 glass = beam.glass();
        Vec3 sky = glass.add(0, SKY, 0);
        geometry.tube(sky, glass, SKY_RADIUS, SKY_RADIUS, SUN, 0.05f * sunlight, 0.16f * sunlight, SIDES);
        geometry.tube(sky, glass, SKY_RADIUS * 0.6, SKY_RADIUS * 0.6, SUN, 0.05f * sunlight, 0.16f * sunlight, SIDES);

        // beating faster and faster as it is about to burst
        double radius = beam.radius() * (1 + 0.12 * focus * Math.sin(beam.time() * (0.25 + 0.6 * focus)));
        Vec3 spot = beam.stop().add(0, LIFT, 0);
        int warm = ARGB.srgbLerp(Math.max(0, focus - 0.5f) * 2, SUN, GOLD);
        float cone = (0.12f + 0.16f * focus) * sunlight;
        geometry.tube(glass, spot, DIAMOND_RADIUS, radius, warm, cone, cone * 1.3f, SIDES);
        geometry.tube(glass, spot, DIAMOND_RADIUS * 0.5, radius * 0.5, WHITE, cone, cone * 1.2f, SIDES);

        int edge = ARGB.srgbLerp(focus * focus, GOLD, FIRE);
        geometry.disk(spot, UP, radius, radius * 1.8, edge, 0.35f * light, edge, 0, SIDES);
        geometry.disk(spot.add(0, 0.001, 0), UP, 0, radius, WHITE, 0.95f * light, edge, 0.75f * light, SIDES);
        // the circle it fills as it bursts
        double circle = BurningGlassEntity.SPOT_END;
        geometry.disk(spot.add(0, 0.002, 0), UP, circle, circle + CIRCLE, edge, 0.8f * light, edge, 0.8f * light, SIDES);

        if (beam.burst() >= 0 && beam.burst() < FLASH_TICKS) {
            float flash = 1 - beam.burst() / FLASH_TICKS;
            double wide = circle * (1 + 0.8 * (1 - flash));
            geometry.tube(spot, spot.add(0, 0.2 + 0.4 * (1 - flash), 0), wide, wide * 0.4, FIRE, 0.7f * flash, 0, SIDES);
            geometry.tube(spot, spot.add(0, 0.15 + 0.3 * (1 - flash), 0), wide * 0.6, wide * 0.2, GOLD, 0.8f * flash, 0, SIDES);
            geometry.disk(spot.add(0, 0.003, 0), UP, 0, wide * 1.6, WHITE, 0.9f * flash, FIRE, 0, SIDES);
        }
    }
}
