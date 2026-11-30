package com.dofuscraft.render.entity;

import com.dofuscraft.DofusCraft;
import com.dofuscraft.entity.GroundShockwaveEntity;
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
import net.minecraft.world.phys.AABB;

/**
 * The ground shockwave: a low wall of dust racing outwards in a ring, see textures/entity/effect/ground_shockwave.png
 * (made by tools/textures/effect_textures.py).
 */
@Environment(EnvType.CLIENT)
public class GroundShockwaveEntityRenderer extends EntityRenderer<GroundShockwaveEntity, GroundShockwaveEntityRenderer.State> {
    private static final Identifier TEXTURE = Identifier.fromNamespaceAndPath(DofusCraft.MOD_ID, "textures/entity/effect/ground_shockwave.png");
    private static final RenderType LAYER = RenderTypes.entityTranslucent(TEXTURE);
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

    public GroundShockwaveEntityRenderer(EntityRendererProvider.Context context) {
        super(context);
    }

    @Override
    public State createRenderState() {
        return new State();
    }

    @Override
    public void extractRenderState(GroundShockwaveEntity wave, State state, float tickDelta) {
        super.extractRenderState(wave, state, tickDelta);
        state.radius = wave.getRadius(tickDelta);
        state.opacity = wave.getOpacity(tickDelta);
    }

    @Override
    protected AABB getBoundingBoxForCulling(GroundShockwaveEntity wave, float tickDelta) {
        // the whole ring, much wider than the box of the entity
        return wave.getVisibilityBox();
    }

    @Override
    public void submit(State state, PoseStack matrices, SubmitNodeCollector queue, CameraRenderState camera) {
        float radius = state.radius;
        int alpha = (int) (255 * state.opacity);
        if (radius > 0 && alpha > 0) {
            float textureStep = Mth.TWO_PI * radius / SEGMENTS / BLOCKS_PER_TEXTURE;
            float drift = state.ageInTicks * DRIFT_PER_TICK;
            queue.submitCustomGeometry(matrices, LAYER, (entry, buffer) -> {
                for (int i = 0; i < SEGMENTS; i++) {
                    float a0 = Mth.TWO_PI * i / SEGMENTS, a1 = Mth.TWO_PI * (i + 1) / SEGMENTS;
                    float x0 = Mth.cos(a0) * radius, z0 = Mth.sin(a0) * radius;
                    float x1 = Mth.cos(a1) * radius, z1 = Mth.sin(a1) * radius;
                    float nx = Mth.cos((a0 + a1) / 2), nz = Mth.sin((a0 + a1) / 2);
                    float u0 = i * textureStep + drift, u1 = (i + 1) * textureStep + drift;
                    // in this order its front faces outwards, like its normal: its back, seen from inside the ring,
                    // is lit as if its normal were reversed
                    vertex(buffer, entry, x0, HEIGHT, z0, u0, 0, nx, nz, alpha);
                    vertex(buffer, entry, x1, HEIGHT, z1, u1, 0, nx, nz, alpha);
                    vertex(buffer, entry, x1, 0, z1, u1, 1, nx, nz, alpha);
                    vertex(buffer, entry, x0, 0, z0, u0, 1, nx, nz, alpha);
                }
            });
        }
        super.submit(state, matrices, queue, camera);
    }

    private static void vertex(VertexConsumer buffer, PoseStack.Pose entry, float x, float y, float z, float u, float v,
                               float nx, float nz, int alpha) {
        buffer.addVertex(entry, x, y, z).setColor(255, 255, 255, alpha).setUv(u, v).setOverlay(OverlayTexture.NO_OVERLAY)
                .setLight(LightCoordsUtil.FULL_BRIGHT).setNormal(entry, nx, 0, nz);
    }
}
