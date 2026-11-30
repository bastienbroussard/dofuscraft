package com.dofuscraft.render.entity;

import com.dofuscraft.DofusCraft;
import com.dofuscraft.entity.spell.RetreatArrowEntity;
import net.fabricmc.api.EnvType;
import net.fabricmc.api.Environment;
import net.minecraft.client.render.LightmapTextureManager;
import net.minecraft.client.render.OverlayTexture;
import net.minecraft.client.render.RenderLayer;
import net.minecraft.client.render.RenderLayers;
import net.minecraft.client.render.VertexConsumer;
import net.minecraft.client.render.command.OrderedRenderCommandQueue;
import net.minecraft.client.render.entity.EntityRenderer;
import net.minecraft.client.render.entity.EntityRendererFactory;
import net.minecraft.client.render.entity.state.EntityRenderState;
import net.minecraft.client.render.state.CameraRenderState;
import net.minecraft.client.util.math.MatrixStack;
import net.minecraft.entity.Entity;
import net.minecraft.util.Identifier;
import net.minecraft.util.math.MathHelper;
import net.minecraft.util.math.Vec3d;
import org.joml.Vector3f;

/**
 * The Flèche de Recul in flight, after the projectile of Dofus 3 (bone 8201): a streak of green glow around a white
 * line, stretched behind it by its speed, turned around its line to face the camera, and a glow on its head that shows
 * from behind. See textures/entity/spell/retreat_arrow.png (made by tools/textures/effect_textures.py).
 */
@Environment(EnvType.CLIENT)
public class RetreatArrowEntityRenderer extends EntityRenderer<RetreatArrowEntity, RetreatArrowEntityRenderer.State> {
    public static final Identifier TEXTURE = Identifier.of(DofusCraft.MOD_ID, "textures/entity/spell/retreat_arrow.png");
    private static final RenderLayer LAYER = RenderLayers.entityTranslucentEmissive(TEXTURE);
    // in the 39x8 texture: the streak is the first 32x7 pixels, from its tail to its head, its head glow the next 7x7
    // (also drawn on the head of the arrow of the fully drawn bow, see BowSpellItemRendering)
    private static final float STREAK_U = 32 / 39f;
    public static final float HEAD_U0 = STREAK_U;
    public static final float HEAD_U1 = 1;
    public static final float HEAD_V = 7 / 8f;
    private static final float BOTTOM_V = HEAD_V;

    // in blocks
    private static final float STREAK_WIDTH = 0.45f;
    private static final float MIN_LENGTH = 1.2f;
    private static final float MAX_LENGTH = 2.6f;
    // length of the streak per block per tick of speed
    private static final float LENGTH_PER_SPEED = 0.9f;
    // how far the rounded head goes beyond the position of the arrow
    private static final float HEAD_OVERHANG = 0.15f;
    private static final float HEAD_SIZE = 0.4f;

    // like the vanilla thrown items: not drawn in the face of the one who just shot it
    private static final int HIDDEN_TICKS = 2;
    private static final double HIDDEN_DISTANCE_SQUARED = 3.5 * 3.5;

    public static class State extends EntityRenderState {
        boolean hidden;
        // along its flight, and its length behind its head, in blocks
        final Vector3f direction = new Vector3f();
        float length;
        // from the arrow to the camera
        final Vector3f toCamera = new Vector3f();
    }

    public RetreatArrowEntityRenderer(EntityRendererFactory.Context context) {
        super(context);
    }

    @Override
    public State createRenderState() {
        return new State();
    }

    @Override
    public void updateRenderState(RetreatArrowEntity arrow, State state, float tickDelta) {
        super.updateRenderState(arrow, state, tickDelta);
        Entity viewer = this.dispatcher.camera != null ? this.dispatcher.camera.getFocusedEntity() : null;
        Vec3d velocity = arrow.getVelocity();
        double speed = velocity.length();
        state.hidden = speed < 1e-4
                || arrow.age < HIDDEN_TICKS && viewer != null && viewer.squaredDistanceTo(arrow) < HIDDEN_DISTANCE_SQUARED;
        if (state.hidden) {
            return;
        }
        state.direction.set((float) (velocity.x / speed), (float) (velocity.y / speed), (float) (velocity.z / speed));
        // never longer than the way it already flew
        float length = MathHelper.clamp((float) speed * LENGTH_PER_SPEED, MIN_LENGTH, MAX_LENGTH);
        state.length = Math.min(length, (arrow.age + tickDelta) * (float) speed);
        Vec3d camera = this.dispatcher.camera != null ? this.dispatcher.camera.getCameraPos() : arrow.getLerpedPos(tickDelta);
        state.toCamera.set(camera.subtract(arrow.getLerpedPos(tickDelta)).toVector3f());
    }

    @Override
    public void render(State state, MatrixStack matrices, OrderedRenderCommandQueue queue, CameraRenderState camera) {
        if (!state.hidden) {
            Vector3f direction = new Vector3f(state.direction);
            // the streak turns around its line to show its flat side to the camera
            Vector3f side = new Vector3f(direction).cross(state.toCamera);
            if (side.lengthSquared() < 1e-8f) {
                // looked at along its line: only the head glow shows
                side.set(Math.abs(direction.y) < 0.99f ? new Vector3f(0, 1, 0).cross(direction) : new Vector3f(1, 0, 0).cross(direction));
            }
            side.normalize(STREAK_WIDTH / 2);
            Vector3f normal = litNormal();
            Vector3f tail = new Vector3f(direction).mul(-state.length);
            Vector3f head = new Vector3f(direction).mul(HEAD_OVERHANG);
            queue.submitCustom(matrices, LAYER, (entry, buffer) -> {
                vertex(buffer, entry, new Vector3f(tail).add(side), 0, 0, normal);
                vertex(buffer, entry, new Vector3f(tail).sub(side), 0, BOTTOM_V, normal);
                vertex(buffer, entry, new Vector3f(head).sub(side), STREAK_U, BOTTOM_V, normal);
                vertex(buffer, entry, new Vector3f(head).add(side), STREAK_U, 0, normal);
            });

            // the glow of the head, facing the camera, pulsing a little (its normal stays the one of the world, unturned)
            matrices.push();
            matrices.multiply(camera.orientation);
            float half = HEAD_SIZE / 2 * (1 + 0.12f * MathHelper.sin(state.age * 1.7f));
            queue.submitCustom(matrices, LAYER, (entry, buffer) -> {
                vertex(buffer, entry, new Vector3f(-half, -half, 0), STREAK_U, BOTTOM_V, normal);
                vertex(buffer, entry, new Vector3f(half, -half, 0), HEAD_U1, BOTTOM_V, normal);
                vertex(buffer, entry, new Vector3f(half, half, 0), HEAD_U1, 0, normal);
                vertex(buffer, entry, new Vector3f(-half, half, 0), STREAK_U, 0, normal);
            });
            matrices.pop();
        }
        super.render(state, matrices, queue, camera);
    }

    /**
     * A normal, in the world, that keeps the emissive layers at full brightness whatever the angle: they are still
     * shaded by the two lights of the entities (DiffuseLighting), down to 40% facing away from them. This one faces the
     * light that the overworld and the nether share.
     */
    public static Vector3f litNormal() {
        return new Vector3f(0.2f, 1, -0.7f).normalize();
    }

    // the normal is given as it is, in the world: the matrices of the glow are turned to face the camera
    private static void vertex(VertexConsumer buffer, MatrixStack.Entry entry, Vector3f at, float u, float v, Vector3f normal) {
        buffer.vertex(entry, at.x, at.y, at.z).color(255, 255, 255, 255).texture(u, v).overlay(OverlayTexture.DEFAULT_UV)
                .light(LightmapTextureManager.MAX_LIGHT_COORDINATE).normal(normal.x, normal.y, normal.z);
    }
}
