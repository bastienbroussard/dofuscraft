package com.dofuscraft.render.entity;

import com.dofuscraft.entity.RoyalGobballRockEntity;
import net.fabricmc.api.EnvType;
import net.fabricmc.api.Environment;
import net.minecraft.block.BlockState;
import net.minecraft.block.Blocks;
import net.minecraft.client.render.OverlayTexture;
import net.minecraft.client.render.command.OrderedRenderCommandQueue;
import net.minecraft.client.render.entity.EntityRenderer;
import net.minecraft.client.render.entity.EntityRendererFactory;
import net.minecraft.client.render.entity.state.EntityRenderState;
import net.minecraft.client.render.state.CameraRenderState;
import net.minecraft.client.util.math.MatrixStack;
import net.minecraft.util.math.RotationAxis;

/**
 * The clod of earth thrown by the royal gobball: the block it was dug from with a stone stuck to it, tumbling.
 */
@Environment(EnvType.CLIENT)
public class RoyalGobballRockEntityRenderer extends EntityRenderer<RoyalGobballRockEntity, RoyalGobballRockEntityRenderer.State> {
    private static final float EARTH_SCALE = 0.85f;
    private static final float STONE_SCALE = 0.5f;
    private static final float TUMBLE_DEGREES_PER_TICK = 18;

    public static class State extends EntityRenderState {
        BlockState block = Blocks.DIRT.getDefaultState();
        float yaw;
    }

    public RoyalGobballRockEntityRenderer(EntityRendererFactory.Context context) {
        super(context);
        this.shadowRadius = 0.35f;
    }

    @Override
    public State createRenderState() {
        return new State();
    }

    @Override
    public void updateRenderState(RoyalGobballRockEntity rock, State state, float tickDelta) {
        super.updateRenderState(rock, state, tickDelta);
        state.block = rock.getBlockState();
        state.yaw = rock.getYaw();
    }

    @Override
    public void render(State state, MatrixStack matrices, OrderedRenderCommandQueue queue, CameraRenderState camera) {
        float tumble = state.age * TUMBLE_DEGREES_PER_TICK;
        matrices.push();
        matrices.translate(0, state.height / 2, 0);
        matrices.multiply(RotationAxis.POSITIVE_Y.rotationDegrees(state.yaw));
        matrices.multiply(RotationAxis.POSITIVE_X.rotationDegrees(tumble));
        matrices.multiply(RotationAxis.POSITIVE_Z.rotationDegrees(tumble * 0.4f));

        matrices.push();
        matrices.scale(EARTH_SCALE, EARTH_SCALE, EARTH_SCALE);
        matrices.translate(-0.5, -0.5, -0.5);
        queue.submitBlock(matrices, state.block, state.light, OverlayTexture.DEFAULT_UV, state.outlineColor);
        matrices.pop();

        // a stone sticking out of the earth, so that it doesn't look like a plain block
        matrices.push();
        matrices.translate(0.22, 0.2, -0.18);
        matrices.multiply(RotationAxis.POSITIVE_Y.rotationDegrees(35));
        matrices.scale(STONE_SCALE, STONE_SCALE, STONE_SCALE);
        matrices.translate(-0.5, -0.5, -0.5);
        queue.submitBlock(matrices, Blocks.COBBLESTONE.getDefaultState(), state.light, OverlayTexture.DEFAULT_UV, state.outlineColor);
        matrices.pop();

        matrices.pop();
        super.render(state, matrices, queue, camera);
    }
}
