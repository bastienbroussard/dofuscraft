package com.dofuscraft.render.entity;

import com.dofuscraft.DofusCraft;
import com.dofuscraft.entity.SlobberPuddleEntity;
import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.blaze3d.vertex.VertexConsumer;
import com.mojang.math.Axis;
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

/**
 * The puddle of slobber left by a gobbly: a splash of its color flat on the ground, spreading then drying up, see
 * textures/entity/effect/puddle_orange.png and puddle_green.png (made by tools/textures/effect_textures.py).
 */
@Environment(EnvType.CLIENT)
public class SlobberPuddleEntityRenderer extends EntityRenderer<SlobberPuddleEntity, SlobberPuddleEntityRenderer.State> {
    private static final RenderType ORANGE = RenderTypes.entityTranslucent(texture("orange"));
    private static final RenderType GREEN = RenderTypes.entityTranslucent(texture("green"));
    // just above the ground, so as not to flicker with it
    private static final float HEIGHT = 0.02f;

    public static class State extends EntityRenderState {
        boolean green;
        float radius;
        float opacity;
        // each puddle turned its own way
        float yaw;
    }

    public SlobberPuddleEntityRenderer(EntityRendererProvider.Context context) {
        super(context);
    }

    private static Identifier texture(String color) {
        return Identifier.fromNamespaceAndPath(DofusCraft.MOD_ID, "textures/entity/effect/puddle_" + color + ".png");
    }

    @Override
    public State createRenderState() {
        return new State();
    }

    @Override
    public void extractRenderState(SlobberPuddleEntity puddle, State state, float tickDelta) {
        super.extractRenderState(puddle, state, tickDelta);
        state.green = puddle.isGreen();
        state.radius = puddle.getRadius(tickDelta);
        state.opacity = puddle.getOpacity(tickDelta);
        state.yaw = (puddle.getId() * 137) % 360;
    }

    @Override
    public void submit(State state, PoseStack matrices, SubmitNodeCollector queue, CameraRenderState camera) {
        int alpha = (int) (255 * state.opacity);
        if (alpha > 0) {
            matrices.pushPose();
            matrices.rotateDegrees(Axis.YP, state.yaw);
            float r = state.radius;
            int light = state.lightCoords;
            queue.submitCustomGeometry(matrices, state.green ? GREEN : ORANGE, (pose, buffer) -> {
                // facing up: counterclockwise seen from above
                vertex(buffer, pose, light, -r, r, 0, 1, alpha);
                vertex(buffer, pose, light, r, r, 1, 1, alpha);
                vertex(buffer, pose, light, r, -r, 1, 0, alpha);
                vertex(buffer, pose, light, -r, -r, 0, 0, alpha);
            });
            matrices.popPose();
        }
        super.submit(state, matrices, queue, camera);
    }

    private static void vertex(VertexConsumer buffer, PoseStack.Pose pose, int light, float x, float z, float u, float v, int alpha) {
        buffer.addVertex(pose, x, HEIGHT, z).setColor(255, 255, 255, alpha).setUv(u, v).setOverlay(OverlayTexture.NO_OVERLAY)
                .setLight(light).setNormal(pose, 0, 1, 0);
    }
}
