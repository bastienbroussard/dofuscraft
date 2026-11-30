package com.dofuscraft.render.entity;

import com.dofuscraft.entity.TelegraphEntity;
import com.mojang.blaze3d.vertex.PoseStack;
import net.fabricmc.api.EnvType;
import net.fabricmc.api.Environment;
import net.minecraft.client.renderer.SubmitNodeCollector;
import net.minecraft.client.renderer.entity.EntityRenderer;
import net.minecraft.client.renderer.entity.EntityRendererProvider;
import net.minecraft.client.renderer.entity.state.EntityRenderState;
import net.minecraft.client.renderer.state.level.CameraRenderState;

/** Draws nothing for now: the telegraph of the player is drawn by DofusCraftClient. */
@Environment(EnvType.CLIENT)
public class TelegraphEntityRenderer extends EntityRenderer<TelegraphEntity, EntityRenderState> {
    public TelegraphEntityRenderer(EntityRendererProvider.Context context) {
        super(context);
    }

    @Override
    public EntityRenderState createRenderState() {
        return new EntityRenderState();
    }

    @Override
    public void submit(EntityRenderState state, PoseStack matrices, SubmitNodeCollector queue, CameraRenderState camera) {
        // a cone in front of its owner, before 1.21.2:
//        var renderLayer = RenderLayer.of("triangle", VertexFormats.POSITION_COLOR, VertexFormat.DrawMode.TRIANGLE_FAN,
//                DEFAULT_BUFFER_SIZE, RenderLayer.of(RenderLayer.COLOR_PROGRAM));
//        var buffer = vertexConsumers.getBuffer(renderLayer);
//        Matrix4f positionMatrix = matrices.peek().getPositionMatrix();
//
//        var rotationVector = entity.getDataTracker().get(OWNER_ROTATION_VECTOR);
//        var angle = Math.atan2(rotationVector.z, rotationVector.x);
//        var delta = 0.5;
//        var range = 2.5;
//        var lifespan = (float) entity.getDataTracker().get(LIFESPAN);
//        var alpha = lifespan != -1 ? entity.getLife() / lifespan : 1f;
//
//        buffer.vertex(positionMatrix, 0, 0.01f, 0).color(1f, 0f, 0f, Math.clamp(alpha + 0.5f, 0f, 1f)).next();
//        for (double i = delta; i >= -delta; i -= 0.1) {
//            var target = new Vec3d(Math.cos(angle + i), 0.01f, Math.sin(angle + i)).multiply(range).toVector3f();
//            buffer.vertex(positionMatrix, target.x, target.y, target.z).color(1f, 0f, 0f, alpha).next();
//        }
        super.submit(state, matrices, queue, camera);
    }
}
