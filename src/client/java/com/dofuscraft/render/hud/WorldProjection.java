package com.dofuscraft.render.hud;

import net.minecraft.client.renderer.state.level.CameraRenderState;
import net.minecraft.world.phys.Vec3;
import org.jetbrains.annotations.Nullable;
import org.joml.Matrix4f;
import org.joml.Vector4f;

/**
 * Where the points of the world are on the screen, to draw things over them on the HUD: the name and health of the
 * mobs, their damage. Drawn on the HUD, they stay sharp and the effects on the image of the world (the shockwaves)
 * don't distort them. The projection is the one the world was just drawn with, view bobbing and screen shake
 * included, so that they stay on what they follow (see GameRendererMixin).
 */
public final class WorldProjection {
    private static final Matrix4f VIEW_PROJECTION = new Matrix4f();
    private static Vec3 camera = Vec3.ZERO;
    // 1 / tan of half the vertical field of view
    private static float screenScale = 1;
    private static float partialTick;
    private static boolean captured;

    /** A point on the screen in pixels of the GUI, and how many of them a block measures at its distance. */
    public record Projected(float x, float y, float pixelsPerBlock, float distance) {
    }

    private WorldProjection() {
    }

    /** Called when the world is about to be drawn, with its projection. */
    public static void capture(Matrix4f projection, CameraRenderState cameraState, float worldPartialTicks) {
        VIEW_PROJECTION.set(projection).mul(cameraState.viewRotationMatrix);
        camera = cameraState.pos;
        screenScale = cameraState.projectionMatrix.m11();
        partialTick = worldPartialTicks;
        captured = true;
    }

    /** The partial tick the world was drawn at, to place things where the entities were drawn. */
    public static float partialTick() {
        return partialTick;
    }

    /** Null when behind the camera. */
    public static @Nullable Projected project(Vec3 point, int guiWidth, int guiHeight) {
        if (!captured) {
            return null;
        }
        Vector4f clip = new Vector4f((float) (point.x - camera.x), (float) (point.y - camera.y), (float) (point.z - camera.z), 1)
                .mul(VIEW_PROJECTION);
        if (clip.w < 0.05f) {
            return null;
        }
        return new Projected((clip.x / clip.w * 0.5f + 0.5f) * guiWidth, (0.5f - clip.y / clip.w * 0.5f) * guiHeight,
                screenScale * guiHeight / (2 * clip.w), (float) point.distanceTo(camera));
    }
}
