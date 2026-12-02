package com.dofuscraft.render.entity;

import com.dofuscraft.DofusCraft;
import com.dofuscraft.entity.SlobberEntity;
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
import net.minecraft.util.LightCoordsUtil;
import org.joml.Vector3f;

/**
 * The slobber spat by a gobbly: a blob of its color facing the camera, wobbling as it flies, see
 * textures/entity/effect/slobber_orange.png and slobber_green.png (made by tools/textures/effect_textures.py). Like
 * the Flèche de Recul, it is as bright in the shade as in the sun, whatever its wobble: no light from the world, and a
 * normal of its own (see RetreatArrowEntityRenderer#litNormal).
 */
@Environment(EnvType.CLIENT)
public class SlobberEntityRenderer extends EntityRenderer<SlobberEntity, SlobberEntityRenderer.State> {
    private static final RenderType ORANGE = RenderTypes.entityTranslucentEmissive(texture("orange"));
    private static final RenderType GREEN = RenderTypes.entityTranslucentEmissive(texture("green"));
    private static final float SIZE = 0.45f;
    private static final float WOBBLE_DEGREES_PER_TICK = 25;

    public static class State extends EntityRenderState {
        boolean green;
    }

    public SlobberEntityRenderer(EntityRendererProvider.Context context) {
        super(context);
        this.shadowRadius = 0.15f;
    }

    private static Identifier texture(String color) {
        return Identifier.fromNamespaceAndPath(DofusCraft.MOD_ID, "textures/entity/effect/slobber_" + color + ".png");
    }

    @Override
    public State createRenderState() {
        return new State();
    }

    @Override
    public void extractRenderState(SlobberEntity slobber, State state, float tickDelta) {
        super.extractRenderState(slobber, state, tickDelta);
        state.green = slobber.isGreen();
    }

    @Override
    public void submit(State state, PoseStack matrices, SubmitNodeCollector queue, CameraRenderState camera) {
        matrices.pushPose();
        matrices.translate(0, state.boundingBoxHeight / 2, 0);
        matrices.rotate(camera.orientation);
        matrices.rotateDegrees(Axis.ZP, state.ageInTicks * WOBBLE_DEGREES_PER_TICK);
        matrices.scale(SIZE, SIZE, SIZE);
        // turned with the blob, its normal would light it more or less at each turn of its wobble: it flickered
        Vector3f normal = RetreatArrowEntityRenderer.litNormal();
        queue.submitCustomGeometry(matrices, state.green ? GREEN : ORANGE, (pose, buffer) -> {
            vertex(buffer, pose, normal, -0.5f, -0.5f, 0, 1);
            vertex(buffer, pose, normal, 0.5f, -0.5f, 1, 1);
            vertex(buffer, pose, normal, 0.5f, 0.5f, 1, 0);
            vertex(buffer, pose, normal, -0.5f, 0.5f, 0, 0);
        });
        matrices.popPose();
        super.submit(state, matrices, queue, camera);
    }

    // the normal is given as it is, in the world: the matrices of the blob are turned to face the camera
    private static void vertex(VertexConsumer buffer, PoseStack.Pose pose, Vector3f normal, float x, float y, float u, float v) {
        buffer.addVertex(pose, x, y, 0).setColor(-1).setUv(u, v).setOverlay(OverlayTexture.NO_OVERLAY)
                .setLight(LightCoordsUtil.FULL_BRIGHT).setNormal(normal.x, normal.y, normal.z);
    }
}
