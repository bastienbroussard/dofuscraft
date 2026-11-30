package com.dofuscraft.render.entity;

import com.dofuscraft.DofusCraft;
import com.dofuscraft.entity.spell.RetreatArrowEntity;
import net.fabricmc.api.EnvType;
import net.fabricmc.api.Environment;
import net.minecraft.client.render.LightmapTextureManager;
import net.minecraft.client.render.OverlayTexture;
import net.minecraft.client.render.RenderLayer;
import net.minecraft.client.render.VertexConsumer;
import net.minecraft.client.render.VertexConsumerProvider;
import net.minecraft.client.render.entity.EntityRenderer;
import net.minecraft.client.render.entity.EntityRendererFactory;
import net.minecraft.client.util.math.MatrixStack;
import net.minecraft.util.Identifier;
import net.minecraft.util.math.MathHelper;
import net.minecraft.util.math.Vec3d;
import org.joml.Matrix4f;
import org.joml.Vector3f;

/**
 * The Flèche de Recul in flight, after the projectile of Dofus 3 (bone 8201): a streak of green glow around a white
 * line, stretched behind it by its speed, turned around its line to face the camera, and a glow on its head that shows
 * from behind. See textures/entity/spell/retreat_arrow.png (made by tools/textures/effect_textures.py).
 */
@Environment(EnvType.CLIENT)
public class RetreatArrowEntityRenderer extends EntityRenderer<RetreatArrowEntity> {
    public static final Identifier TEXTURE = Identifier.of(DofusCraft.MOD_ID, "textures/entity/spell/retreat_arrow.png");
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

    public RetreatArrowEntityRenderer(EntityRendererFactory.Context context) {
        super(context);
    }

    @Override
    public void render(RetreatArrowEntity arrow, float yaw, float tickDelta, MatrixStack matrices,
                       VertexConsumerProvider vertexConsumers, int light) {
        if (arrow.age < HIDDEN_TICKS && this.dispatcher.camera.getFocusedEntity().squaredDistanceTo(arrow) < HIDDEN_DISTANCE_SQUARED) {
            return;
        }
        Vec3d velocity = arrow.getVelocity();
        double speed = velocity.length();
        if (speed < 1e-4) {
            return;
        }
        Vector3f direction = velocity.multiply(1 / speed).toVector3f();
        // never longer than the way it already flew
        float length = MathHelper.clamp((float) speed * LENGTH_PER_SPEED, MIN_LENGTH, MAX_LENGTH);
        length = Math.min(length, (arrow.age + tickDelta) * (float) speed);

        // the streak turns around its line to show its flat side to the camera
        Vector3f toCamera = this.dispatcher.camera.getPos().subtract(arrow.getLerpedPos(tickDelta)).toVector3f();
        Vector3f side = new Vector3f(direction).cross(toCamera);
        if (side.lengthSquared() < 1e-8f) {
            // looked at along its line: only the head glow shows
            side.set(Math.abs(direction.y) < 0.99f ? new Vector3f(0, 1, 0).cross(direction) : new Vector3f(1, 0, 0).cross(direction));
        }
        side.normalize(STREAK_WIDTH / 2);
        Vector3f normal = litNormal();

        VertexConsumer buffer = vertexConsumers.getBuffer(RenderLayer.getEntityTranslucentEmissive(TEXTURE));
        MatrixStack.Entry entry = matrices.peek();
        Matrix4f position = entry.getPositionMatrix();
        MatrixStack.Entry normals = entry;
        Vector3f tail = new Vector3f(direction).mul(-length);
        Vector3f head = new Vector3f(direction).mul(HEAD_OVERHANG);
        this.vertex(buffer, position, normals, new Vector3f(tail).add(side), 0, 0, normal);
        this.vertex(buffer, position, normals, new Vector3f(tail).sub(side), 0, BOTTOM_V, normal);
        this.vertex(buffer, position, normals, new Vector3f(head).sub(side), STREAK_U, BOTTOM_V, normal);
        this.vertex(buffer, position, normals, new Vector3f(head).add(side), STREAK_U, 0, normal);

        // the glow of the head, facing the camera, pulsing a little (its normal stays the one of the world, unturned)
        matrices.push();
        matrices.multiply(this.dispatcher.getRotation());
        float half = HEAD_SIZE / 2 * (1 + 0.12f * MathHelper.sin((arrow.age + tickDelta) * 1.7f));
        position = matrices.peek().getPositionMatrix();
        this.vertex(buffer, position, normals, new Vector3f(-half, -half, 0), STREAK_U, BOTTOM_V, normal);
        this.vertex(buffer, position, normals, new Vector3f(half, -half, 0), HEAD_U1, BOTTOM_V, normal);
        this.vertex(buffer, position, normals, new Vector3f(half, half, 0), HEAD_U1, 0, normal);
        this.vertex(buffer, position, normals, new Vector3f(-half, half, 0), STREAK_U, 0, normal);
        matrices.pop();

        super.render(arrow, yaw, tickDelta, matrices, vertexConsumers, light);
    }

    /**
     * A normal, in the world, that keeps the emissive layers at full brightness whatever the angle: they are still
     * shaded by the two lights of the entities (DiffuseLighting), down to 40% facing away from them. This one faces the
     * light that the overworld and the nether share.
     */
    public static Vector3f litNormal() {
        return new Vector3f(0.2f, 1, -0.7f).normalize();
    }

    private void vertex(VertexConsumer buffer, Matrix4f position, MatrixStack.Entry normals, Vector3f at, float u, float v, Vector3f normal) {
        buffer.vertex(position, at.x, at.y, at.z).color(255, 255, 255, 255).texture(u, v).overlay(OverlayTexture.DEFAULT_UV)
                .light(LightmapTextureManager.MAX_LIGHT_COORDINATE).normal(normals, normal.x, normal.y, normal.z);
    }

    @Override
    public Identifier getTexture(RetreatArrowEntity arrow) {
        return TEXTURE;
    }
}
