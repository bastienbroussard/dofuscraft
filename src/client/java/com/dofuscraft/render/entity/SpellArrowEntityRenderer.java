package com.dofuscraft.render.entity;

import com.dofuscraft.DofusCraft;
import com.dofuscraft.entity.spell.SpellArrowEntity;
import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.blaze3d.vertex.VertexConsumer;
import net.fabricmc.api.EnvType;
import net.fabricmc.api.Environment;
import net.minecraft.client.renderer.SubmitNodeCollector;
import net.minecraft.client.renderer.entity.EntityRenderer;
import net.minecraft.client.renderer.entity.EntityRendererProvider;
import net.minecraft.client.renderer.entity.state.EntityRenderState;
import net.minecraft.client.renderer.rendertype.RenderType;
import net.minecraft.client.renderer.rendertype.RenderTypes;
import net.minecraft.client.renderer.state.level.CameraRenderState;
import net.minecraft.client.renderer.texture.OverlayTexture;
import net.minecraft.resources.Identifier;
import net.minecraft.util.LightCoordsUtil;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.phys.Vec3;
import org.joml.Vector3f;

/**
 * A magic arrow of the Cra in flight, after the projectile of its spell in Dofus 3: a streak of glow around a white
 * line, stretched behind it by its speed, turned around its line to face the camera, and a glow on its head that shows
 * from behind. Its texture, made by tools/textures/effect_textures.py: textures/entity/spell/retreat_arrow.png, green
 * after bone 8201 (Flèche de Recul), lashing_arrow.png, lime after bone 8195 (Flèche Cinglante).
 */
@Environment(EnvType.CLIENT)
public class SpellArrowEntityRenderer<T extends SpellArrowEntity> extends EntityRenderer<T, SpellArrowEntityRenderer.State> {
    public static final Identifier RETREAT_ARROW = texture("retreat_arrow");
    public static final Identifier LASHING_ARROW = texture("lashing_arrow");
    // in the 39x8 texture: the streak is the first 32x7 pixels, from its tail to its head, its head glow the next 7x7
    // (also drawn on the head of the arrow of the fully drawn bow, see BowSpellItemRendering)
    private static final float STREAK_U = 32 / 39f;
    public static final float HEAD_U0 = STREAK_U;
    public static final float HEAD_U1 = 1;
    public static final float HEAD_V = 7 / 8f;
    private static final float BOTTOM_V = HEAD_V;

    // in blocks, times the size of the arrow (the one of its shooter, see SpellArrowEntity#getScale)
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
        // how many times its normal size it is
        float scale = 1;
        // along its flight, and its length behind its head, in blocks
        final Vector3f direction = new Vector3f();
        float length;
        // from the arrow to the camera
        final Vector3f toCamera = new Vector3f();
    }

    private final RenderType layer;

    public SpellArrowEntityRenderer(EntityRendererProvider.Context context, Identifier texture) {
        super(context);
        this.layer = RenderTypes.entityTranslucentEmissive(texture);
    }

    private static Identifier texture(String spell) {
        return Identifier.fromNamespaceAndPath(DofusCraft.MOD_ID, "textures/entity/spell/" + spell + ".png");
    }

    @Override
    public State createRenderState() {
        return new State();
    }

    @Override
    public void extractRenderState(T arrow, State state, float tickDelta) {
        super.extractRenderState(arrow, state, tickDelta);
        Entity viewer = this.entityRenderDispatcher.camera != null ? this.entityRenderDispatcher.camera.entity() : null;
        Vec3 velocity = arrow.getDeltaMovement();
        double speed = velocity.length();
        float scale = arrow.getScale();
        state.scale = scale;
        state.hidden = speed < 1e-4 || arrow.tickCount < HIDDEN_TICKS && viewer != null
                && viewer.distanceToSqr(arrow) < HIDDEN_DISTANCE_SQUARED * scale * scale;
        if (state.hidden) {
            return;
        }
        state.direction.set((float) (velocity.x / speed), (float) (velocity.y / speed), (float) (velocity.z / speed));
        // never longer than the way it already flew; its speed is its size already
        float length = Mth.clamp((float) speed * LENGTH_PER_SPEED, MIN_LENGTH * scale, MAX_LENGTH * scale);
        state.length = Math.min(length, (arrow.tickCount + tickDelta) * (float) speed);
        Vec3 camera = this.entityRenderDispatcher.camera != null ? this.entityRenderDispatcher.camera.position() : arrow.getPosition(tickDelta);
        state.toCamera.set(camera.subtract(arrow.getPosition(tickDelta)).toVector3f());
    }

    @Override
    public void submit(State state, PoseStack matrices, SubmitNodeCollector queue, CameraRenderState camera) {
        if (!state.hidden) {
            Vector3f direction = new Vector3f(state.direction);
            // the streak turns around its line to show its flat side to the camera
            Vector3f side = new Vector3f(direction).cross(state.toCamera);
            if (side.lengthSquared() < 1e-8f) {
                // looked at along its line: only the head glow shows
                side.set(Math.abs(direction.y) < 0.99f ? new Vector3f(0, 1, 0).cross(direction) : new Vector3f(1, 0, 0).cross(direction));
            }
            side.normalize(STREAK_WIDTH / 2 * state.scale);
            Vector3f normal = litNormal();
            Vector3f tail = new Vector3f(direction).mul(-state.length);
            Vector3f head = new Vector3f(direction).mul(HEAD_OVERHANG * state.scale);
            // in this order its front faces the camera: the back of a quad is lit as if its normal were reversed
            queue.submitCustomGeometry(matrices, this.layer, (entry, buffer) -> {
                vertex(buffer, entry, new Vector3f(head).add(side), STREAK_U, 0, normal);
                vertex(buffer, entry, new Vector3f(head).sub(side), STREAK_U, BOTTOM_V, normal);
                vertex(buffer, entry, new Vector3f(tail).sub(side), 0, BOTTOM_V, normal);
                vertex(buffer, entry, new Vector3f(tail).add(side), 0, 0, normal);
            });

            // the glow of the head, facing the camera, pulsing a little (its normal stays the one of the world, unturned)
            matrices.pushPose();
            matrices.rotate(camera.orientation);
            float half = HEAD_SIZE / 2 * state.scale * (1 + 0.12f * Mth.sin(state.ageInTicks * 1.7f));
            queue.submitCustomGeometry(matrices, this.layer, (entry, buffer) -> {
                vertex(buffer, entry, new Vector3f(-half, -half, 0), STREAK_U, BOTTOM_V, normal);
                vertex(buffer, entry, new Vector3f(half, -half, 0), HEAD_U1, BOTTOM_V, normal);
                vertex(buffer, entry, new Vector3f(half, half, 0), HEAD_U1, 0, normal);
                vertex(buffer, entry, new Vector3f(-half, half, 0), STREAK_U, 0, normal);
            });
            matrices.popPose();
        }
        super.submit(state, matrices, queue, camera);
    }

    /**
     * A normal, in the world, that keeps the emissive layers at full brightness whatever the angle: they are still
     * shaded by the two lights of the entities (Lighting), down to 40% facing away from them. This one faces the
     * light that the overworld and the nether share.
     */
    public static Vector3f litNormal() {
        return new Vector3f(0.2f, 1, -0.7f).normalize();
    }

    // the normal is given as it is, in the world: the matrices of the glow are turned to face the camera
    private static void vertex(VertexConsumer buffer, PoseStack.Pose entry, Vector3f at, float u, float v, Vector3f normal) {
        buffer.addVertex(entry, at.x, at.y, at.z).setColor(255, 255, 255, 255).setUv(u, v).setOverlay(OverlayTexture.NO_OVERLAY)
                .setLight(LightCoordsUtil.FULL_BRIGHT).setNormal(normal.x, normal.y, normal.z);
    }
}
