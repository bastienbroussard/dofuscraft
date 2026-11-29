package com.dofuscraft.render.entity;

import com.dofuscraft.DofusCraft;
import com.dofuscraft.entity.GroundShockwaveEntity;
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
import org.joml.Matrix3f;
import org.joml.Matrix4f;

/**
 * The ground shockwave: a low wall of dust racing outwards in a ring, see textures/entity/effect/ground_shockwave.png
 * (made by tools/textures/effect_textures.py).
 */
@Environment(EnvType.CLIENT)
public class GroundShockwaveEntityRenderer extends EntityRenderer<GroundShockwaveEntity> {
    private static final Identifier TEXTURE = new Identifier(DofusCraft.MOD_ID, "textures/entity/effect/ground_shockwave.png");
    private static final int SEGMENTS = 96;
    // a little higher than what it hits, so that the jump to make is clear
    private static final float HEIGHT = (float) GroundShockwaveEntity.HIT_HEIGHT + 0.25f;
    // the texture repeats every 2 blocks around the ring, and drifts along it
    private static final float BLOCKS_PER_TEXTURE = 2;
    private static final float DRIFT_PER_TICK = 0.08f;

    public GroundShockwaveEntityRenderer(EntityRendererFactory.Context context) {
        super(context);
    }

    @Override
    public void render(GroundShockwaveEntity wave, float yaw, float tickDelta, MatrixStack matrices,
                       VertexConsumerProvider vertexConsumers, int light) {
        float radius = wave.getRadius(tickDelta);
        int alpha = (int) (255 * wave.getOpacity(tickDelta));
        if (radius <= 0 || alpha <= 0) {
            return;
        }
        VertexConsumer buffer = vertexConsumers.getBuffer(RenderLayer.getEntityTranslucent(TEXTURE));
        MatrixStack.Entry entry = matrices.peek();
        Matrix4f position = entry.getPositionMatrix();
        Matrix3f normals = entry.getNormalMatrix();
        float textureStep = MathHelper.TAU * radius / SEGMENTS / BLOCKS_PER_TEXTURE;
        float drift = (wave.age + tickDelta) * DRIFT_PER_TICK;
        for (int i = 0; i < SEGMENTS; i++) {
            float a0 = MathHelper.TAU * i / SEGMENTS, a1 = MathHelper.TAU * (i + 1) / SEGMENTS;
            float x0 = MathHelper.cos(a0) * radius, z0 = MathHelper.sin(a0) * radius;
            float x1 = MathHelper.cos(a1) * radius, z1 = MathHelper.sin(a1) * radius;
            float nx = MathHelper.cos((a0 + a1) / 2), nz = MathHelper.sin((a0 + a1) / 2);
            float u0 = i * textureStep + drift, u1 = (i + 1) * textureStep + drift;
            this.vertex(buffer, position, normals, x0, 0, z0, u0, 1, nx, nz, alpha);
            this.vertex(buffer, position, normals, x1, 0, z1, u1, 1, nx, nz, alpha);
            this.vertex(buffer, position, normals, x1, HEIGHT, z1, u1, 0, nx, nz, alpha);
            this.vertex(buffer, position, normals, x0, HEIGHT, z0, u0, 0, nx, nz, alpha);
        }
        super.render(wave, yaw, tickDelta, matrices, vertexConsumers, light);
    }

    private void vertex(VertexConsumer buffer, Matrix4f position, Matrix3f normals, float x, float y, float z, float u, float v,
                        float nx, float nz, int alpha) {
        buffer.vertex(position, x, y, z).color(255, 255, 255, alpha).texture(u, v).overlay(OverlayTexture.DEFAULT_UV)
                .light(LightmapTextureManager.MAX_LIGHT_COORDINATE).normal(normals, nx, 0, nz).next();
    }

    @Override
    public Identifier getTexture(GroundShockwaveEntity wave) {
        return TEXTURE;
    }
}
