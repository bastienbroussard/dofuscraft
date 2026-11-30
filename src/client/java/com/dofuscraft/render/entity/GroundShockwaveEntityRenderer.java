package com.dofuscraft.render.entity;

import com.dofuscraft.DofusCraft;
import com.dofuscraft.entity.GroundShockwaveEntity;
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
import net.minecraft.util.Identifier;
import net.minecraft.util.math.Box;
import net.minecraft.util.math.MathHelper;

/**
 * The ground shockwave: a low wall of dust racing outwards in a ring, see textures/entity/effect/ground_shockwave.png
 * (made by tools/textures/effect_textures.py).
 */
@Environment(EnvType.CLIENT)
public class GroundShockwaveEntityRenderer extends EntityRenderer<GroundShockwaveEntity, GroundShockwaveEntityRenderer.State> {
    private static final Identifier TEXTURE = Identifier.of(DofusCraft.MOD_ID, "textures/entity/effect/ground_shockwave.png");
    private static final RenderLayer LAYER = RenderLayers.entityTranslucent(TEXTURE);
    private static final int SEGMENTS = 96;
    // a little higher than what it hits, so that the jump to make is clear
    private static final float HEIGHT = (float) GroundShockwaveEntity.HIT_HEIGHT + 0.25f;
    // the texture repeats every 2 blocks around the ring, and drifts along it
    private static final float BLOCKS_PER_TEXTURE = 2;
    private static final float DRIFT_PER_TICK = 0.08f;

    public static class State extends EntityRenderState {
        float radius;
        float opacity;
    }

    public GroundShockwaveEntityRenderer(EntityRendererFactory.Context context) {
        super(context);
    }

    @Override
    public State createRenderState() {
        return new State();
    }

    @Override
    public void updateRenderState(GroundShockwaveEntity wave, State state, float tickDelta) {
        super.updateRenderState(wave, state, tickDelta);
        state.radius = wave.getRadius(tickDelta);
        state.opacity = wave.getOpacity(tickDelta);
    }

    @Override
    protected Box getBoundingBox(GroundShockwaveEntity wave) {
        // the whole ring, much wider than the box of the entity
        return wave.getVisibilityBox();
    }

    @Override
    public void render(State state, MatrixStack matrices, OrderedRenderCommandQueue queue, CameraRenderState camera) {
        float radius = state.radius;
        int alpha = (int) (255 * state.opacity);
        if (radius > 0 && alpha > 0) {
            float textureStep = MathHelper.TAU * radius / SEGMENTS / BLOCKS_PER_TEXTURE;
            float drift = state.age * DRIFT_PER_TICK;
            queue.submitCustom(matrices, LAYER, (entry, buffer) -> {
                for (int i = 0; i < SEGMENTS; i++) {
                    float a0 = MathHelper.TAU * i / SEGMENTS, a1 = MathHelper.TAU * (i + 1) / SEGMENTS;
                    float x0 = MathHelper.cos(a0) * radius, z0 = MathHelper.sin(a0) * radius;
                    float x1 = MathHelper.cos(a1) * radius, z1 = MathHelper.sin(a1) * radius;
                    float nx = MathHelper.cos((a0 + a1) / 2), nz = MathHelper.sin((a0 + a1) / 2);
                    float u0 = i * textureStep + drift, u1 = (i + 1) * textureStep + drift;
                    vertex(buffer, entry, x0, 0, z0, u0, 1, nx, nz, alpha);
                    vertex(buffer, entry, x1, 0, z1, u1, 1, nx, nz, alpha);
                    vertex(buffer, entry, x1, HEIGHT, z1, u1, 0, nx, nz, alpha);
                    vertex(buffer, entry, x0, HEIGHT, z0, u0, 0, nx, nz, alpha);
                }
            });
        }
        super.render(state, matrices, queue, camera);
    }

    private static void vertex(VertexConsumer buffer, MatrixStack.Entry entry, float x, float y, float z, float u, float v,
                               float nx, float nz, int alpha) {
        buffer.vertex(entry, x, y, z).color(255, 255, 255, alpha).texture(u, v).overlay(OverlayTexture.DEFAULT_UV)
                .light(LightmapTextureManager.MAX_LIGHT_COORDINATE).normal(entry, nx, 0, nz);
    }
}
