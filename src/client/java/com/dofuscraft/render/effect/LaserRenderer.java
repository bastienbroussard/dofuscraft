package com.dofuscraft.render.effect;

import com.dofuscraft.entity.KickroachEntity;
import net.fabricmc.api.EnvType;
import net.fabricmc.api.Environment;
import net.fabricmc.fabric.api.client.rendering.v1.level.LevelRenderContext;
import net.fabricmc.fabric.api.client.rendering.v1.level.LevelRenderEvents;
import net.minecraft.client.Minecraft;
import net.minecraft.client.multiplayer.ClientLevel;
import net.minecraft.client.renderer.rendertype.RenderTypes;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.phys.Vec3;

import java.util.ArrayList;
import java.util.List;
import java.util.Random;

/**
 * The laser of the Kankreblath (Blathération, see KickroachEntity), like its AnimAttaque1 of Dofus 3: as it charges, a
 * glow swelling in front of the diamond of its ring and a thin line where it will shoot; then a pale cyan beam as wide
 * as the diamond, white inside, white lightnings running along it, spikes of light bursting out of the diamond and where
 * it hits. Flickering every few ticks.
 */
@Environment(EnvType.CLIENT)
public final class LaserRenderer {
    private static final int CYAN = 0x7FE4FF;
    private static final int PALE = 0xC8F6FF;
    private static final int WHITE = 0xFFFFFF;
    private static final int SIDES = 12;
    private static final int BOLTS = 3;
    private static final int SPIKES = 9;
    // how far its front goes in the few ticks it takes to come out, in blocks
    private static final double REACH = 10;

    private LaserRenderer() {
    }

    public static void register() {
        LevelRenderEvents.COLLECT_SUBMITS.register(LaserRenderer::draw);
    }

    private static void draw(LevelRenderContext context) {
        ClientLevel level = Minecraft.getInstance().level;
        if (level == null) {
            return;
        }
        List<KickroachEntity.Laser> lasers = new ArrayList<>();
        for (Entity entity : level.entitiesForRendering()) {
            if (entity instanceof KickroachEntity boss) {
                KickroachEntity.Laser laser = boss.laser(context.levelState().worldPartialTicks);
                if (laser != null) {
                    lasers.add(laser);
                }
            }
        }
        if (lasers.isEmpty()) {
            return;
        }
        Vec3 camera = context.levelState().cameraRenderState.pos;
        context.submitNodeCollector().submitCustomGeometry(context.poseStack(), RenderTypes.debugQuads(), (pose, buffer) -> {
            BeamGeometry geometry = new BeamGeometry(pose, buffer, camera);
            for (KickroachEntity.Laser laser : lasers) {
                if (laser.beam() > 0) {
                    beam(geometry, laser, camera);
                } else {
                    charge(geometry, laser, camera);
                }
            }
        });
    }

    // the light gathering in front of the diamond, and where it will shoot
    private static void charge(BeamGeometry geometry, KickroachEntity.Laser laser, Vec3 camera) {
        float charge = laser.charge();
        float pulse = 0.85f + 0.15f * Mth.sin(laser.time() * (0.6f + charge));
        double radius = laser.radius();
        geometry.tube(laser.from(), laser.to(), radius * 0.06, radius * 0.06, CYAN, 0.15f + 0.45f * charge, 0.1f + 0.35f * charge, 6);
        Vec3 facing = camera.subtract(laser.from());
        if (facing.lengthSqr() < 1.0E-8) {
            return;
        }
        facing = facing.normalize();
        // in front of the diamond, not in it
        Vec3 center = laser.from().add(facing.scale(radius * 0.3));
        double size = radius * (0.35 + 1.5 * charge) * pulse;
        geometry.disk(center, facing, 0, size * 1.7, CYAN, 0.45f * charge, CYAN, 0, 20);
        geometry.disk(center, facing, 0, size * 0.8, WHITE, 0.35f + 0.6f * charge, PALE, 0, 20);
        spikes(geometry, center, facing, size * 1.6, (int) (laser.time() / 2), 0.7f * charge);
    }

    private static void beam(BeamGeometry geometry, KickroachEntity.Laser laser, Vec3 camera) {
        Vec3 whole = laser.to().subtract(laser.from());
        double length = whole.length();
        if (length < 1.0E-3) {
            return;
        }
        Vec3 direction = whole.scale(1 / length);
        // it shoots out to the wall in a moment, and thins away as it ends
        float amount = laser.beam();
        double reach = laser.charge() > 0 ? Math.min(length, amount * REACH) : length;
        Vec3 from = laser.from().subtract(direction.scale(laser.radius() * 0.4));
        Vec3 to = laser.from().add(direction.scale(reach));
        double radius = laser.radius() * amount * (1 + 0.07 * Mth.sin(laser.time() * 2.6f));
        geometry.tube(from, to, radius * 1.5, radius * 1.5, CYAN, 0.12f, 0.12f, SIDES);
        geometry.tube(from, to, radius * 1.2, radius * 1.2, CYAN, 0.22f, 0.22f, SIDES);
        geometry.tube(from, to, radius, radius, PALE, 0.55f, 0.5f, SIDES);
        geometry.tube(from, to, radius * 0.6, radius * 0.6, WHITE, 0.95f, 0.9f, SIDES);

        int seed = (int) (laser.time() / 2);
        Vec3[] across = BeamGeometry.across(direction);
        for (int k = 0; k < BOLTS; k++) {
            bolt(geometry, from, direction, reach, across, radius, new Random(seed * 31L + k), amount);
        }
        burst(geometry, laser.from(), camera, laser.radius() * 0.5, radius, seed, amount);
        if (reach >= length) {
            // splashing on the wall
            burst(geometry, to.subtract(direction.scale(0.01)), camera, 0.01, radius * 1.1, seed + 7, amount);
        }
    }

    // light bursting out of a point, facing the camera, this much in front of it
    private static void burst(BeamGeometry geometry, Vec3 point, Vec3 camera, double lift, double radius, int seed, float alpha) {
        Vec3 facing = camera.subtract(point);
        if (facing.lengthSqr() < 1.0E-8) {
            return;
        }
        facing = facing.normalize();
        Vec3 center = point.add(facing.scale(lift));
        geometry.disk(center, facing, 0, radius * 2.4, PALE, 0.75f * alpha, CYAN, 0, 20);
        spikes(geometry, center, facing, radius * 3, seed, alpha);
    }

    // a lightning running along the beam, around it, broken every radius or so
    private static void bolt(BeamGeometry geometry, Vec3 from, Vec3 direction, double length, Vec3[] across, double radius, Random random,
                             float alpha) {
        if (radius < 1.0E-4) {
            return;
        }
        int count = Mth.clamp(Mth.ceil(length / (radius * 2.4)), 1, 120);
        double angle = random.nextDouble() * Math.PI * 2;
        Vec3 previous = null;
        for (int k = 0; k <= count; k++) {
            angle += (random.nextDouble() - 0.5) * 2.4;
            double off = radius * (0.75 + random.nextDouble() * 0.75);
            Vec3 point = from.add(direction.scale(length * k / count)).add(BeamGeometry.around(across, angle).scale(off));
            if (previous != null) {
                geometry.ribbon(previous, point, radius * 0.16, radius * 0.16, WHITE, 0.9f * alpha, 0.9f * alpha);
            }
            previous = point;
        }
    }

    // spikes of light all around a point, different ones for each seed
    private static void spikes(BeamGeometry geometry, Vec3 center, Vec3 facing, double size, int seed, float alpha) {
        Random random = new Random(seed * 97L + 13);
        Vec3[] across = BeamGeometry.across(facing);
        for (int k = 0; k < SPIKES; k++) {
            double angle = Math.PI * 2 * (k + random.nextDouble() * 0.8) / SPIKES;
            double length = size * (0.5 + random.nextDouble() * 0.5);
            geometry.ribbon(center, center.add(BeamGeometry.around(across, angle).scale(length)), size * 0.16, 0, k % 3 == 0 ? WHITE : PALE,
                    0.9f * alpha, 0.2f * alpha);
        }
    }
}
