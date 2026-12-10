package com.dofuscraft.render.effect;

import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.blaze3d.vertex.VertexConsumer;
import net.fabricmc.api.EnvType;
import net.fabricmc.api.Environment;
import net.minecraft.util.Mth;
import net.minecraft.world.phys.Vec3;

/**
 * What the beams of light are drawn with (LaserRenderer, SunbeamRenderer): tubes, disks, rings and ribbons of a plain
 * color, for RenderTypes#debugQuads, in full light. Their points are relative to the camera, worked out in doubles: a
 * beam a few hundredths of a block wide would shake far from the middle of the world otherwise.
 */
@Environment(EnvType.CLIENT)
final class BeamGeometry {
    private final PoseStack.Pose pose;
    private final VertexConsumer buffer;
    private final Vec3 camera;

    BeamGeometry(PoseStack.Pose pose, VertexConsumer buffer, Vec3 camera) {
        this.pose = pose;
        this.buffer = buffer;
        this.camera = camera;
    }

    /** A direction across another one, and the one across both: the plane a tube is round in. */
    static Vec3[] across(Vec3 direction) {
        Vec3 side = direction.cross(Math.abs(direction.y) > 0.9 ? new Vec3(1, 0, 0) : new Vec3(0, 1, 0)).normalize();
        return new Vec3[]{side, side.cross(direction).normalize()};
    }

    /** A direction all around, in the plane of these two. */
    static Vec3 around(Vec3[] across, double angle) {
        return across[0].scale(Math.cos(angle)).add(across[1].scale(Math.sin(angle)));
    }

    /** A tube from a point to another, its radius and how opaque it is going from the ones of its start to its end's. */
    void tube(Vec3 from, Vec3 to, double fromRadius, double toRadius, int color, float fromAlpha, float toAlpha, int sides) {
        Vec3 along = to.subtract(from);
        if (along.lengthSqr() < 1.0E-10) {
            return;
        }
        Vec3[] across = across(along.normalize());
        Vec3 previous = around(across, 0);
        for (int k = 1; k <= sides; k++) {
            Vec3 next = around(across, Math.PI * 2 * k / sides);
            this.vertex(from.add(previous.scale(fromRadius)), color, fromAlpha);
            this.vertex(to.add(previous.scale(toRadius)), color, toAlpha);
            this.vertex(to.add(next.scale(toRadius)), color, toAlpha);
            this.vertex(from.add(next.scale(fromRadius)), color, fromAlpha);
            previous = next;
        }
    }

    /** A disk, or a ring with an inner radius, across a direction, as opaque as that inside and outside. */
    void disk(Vec3 center, Vec3 direction, double innerRadius, double outerRadius, int innerColor, float innerAlpha, int outerColor,
              float outerAlpha, int sides) {
        Vec3[] across = across(direction);
        Vec3 previous = around(across, 0);
        for (int k = 1; k <= sides; k++) {
            Vec3 next = around(across, Math.PI * 2 * k / sides);
            this.vertex(center.add(previous.scale(innerRadius)), innerColor, innerAlpha);
            this.vertex(center.add(previous.scale(outerRadius)), outerColor, outerAlpha);
            this.vertex(center.add(next.scale(outerRadius)), outerColor, outerAlpha);
            this.vertex(center.add(next.scale(innerRadius)), innerColor, innerAlpha);
            previous = next;
        }
    }

    /** A strip from a point to another, facing the camera. */
    void ribbon(Vec3 from, Vec3 to, double fromWidth, double toWidth, int color, float fromAlpha, float toAlpha) {
        Vec3 side = to.subtract(from).cross(this.camera.subtract(from));
        if (side.lengthSqr() < 1.0E-14) {
            return;
        }
        side = side.normalize().scale(0.5);
        this.vertex(from.add(side.scale(fromWidth)), color, fromAlpha);
        this.vertex(to.add(side.scale(toWidth)), color, toAlpha);
        this.vertex(to.subtract(side.scale(toWidth)), color, toAlpha);
        this.vertex(from.subtract(side.scale(fromWidth)), color, fromAlpha);
    }

    private void vertex(Vec3 point, int color, float alpha) {
        this.buffer.addVertex(this.pose, (float) (point.x - this.camera.x), (float) (point.y - this.camera.y), (float) (point.z - this.camera.z))
                .setColor((color >> 16 & 0xFF) / 255f, (color >> 8 & 0xFF) / 255f, (color & 0xFF) / 255f, Mth.clamp(alpha, 0, 1));
    }
}
