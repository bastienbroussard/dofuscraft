package com.dofuscraft.render.entity;

import com.dofuscraft.entity.RoyalGobballRockEntity;
import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.math.Axis;
import net.fabricmc.api.EnvType;
import net.fabricmc.api.Environment;
import net.minecraft.client.renderer.SubmitNodeCollector;
import net.minecraft.client.renderer.block.BlockModelRenderState;
import net.minecraft.client.renderer.block.BlockModelResolver;
import net.minecraft.client.renderer.block.model.BlockDisplayContext;
import net.minecraft.client.renderer.entity.EntityRenderer;
import net.minecraft.client.renderer.entity.EntityRendererProvider;
import net.minecraft.client.renderer.entity.state.EntityRenderState;
import net.minecraft.client.renderer.state.level.CameraRenderState;
import net.minecraft.client.renderer.texture.OverlayTexture;
import net.minecraft.world.level.block.Blocks;

/**
 * The clod of earth thrown by the royal gobball or the black gobball: the block it was dug from with a stone stuck to
 * it, tumbling, at its size.
 */
@Environment(EnvType.CLIENT)
public class RoyalGobballRockEntityRenderer extends EntityRenderer<RoyalGobballRockEntity, RoyalGobballRockEntityRenderer.State> {
    private static final BlockDisplayContext BLOCK_DISPLAY_CONTEXT = BlockDisplayContext.create();
    private static final float EARTH_SCALE = 0.85f;
    private static final float STONE_SCALE = 0.5f;
    private static final float TUMBLE_DEGREES_PER_TICK = 18;

    public static class State extends EntityRenderState {
        final BlockModelRenderState earth = new BlockModelRenderState();
        final BlockModelRenderState stone = new BlockModelRenderState();
        float yaw;
        float scale;
    }

    private final BlockModelResolver blockModelResolver;

    public RoyalGobballRockEntityRenderer(EntityRendererProvider.Context context) {
        super(context);
        this.shadowRadius = 0.35f;
        this.blockModelResolver = context.getBlockModelResolver();
    }

    @Override
    public State createRenderState() {
        return new State();
    }

    @Override
    public void extractRenderState(RoyalGobballRockEntity rock, State state, float tickDelta) {
        super.extractRenderState(rock, state, tickDelta);
        this.blockModelResolver.update(state.earth, rock.getBlockState(), BLOCK_DISPLAY_CONTEXT);
        this.blockModelResolver.update(state.stone, Blocks.COBBLESTONE.defaultBlockState(), BLOCK_DISPLAY_CONTEXT);
        state.yaw = rock.getYRot();
        state.scale = rock.getScale();
    }

    @Override
    public void submit(State state, PoseStack matrices, SubmitNodeCollector queue, CameraRenderState camera) {
        float tumble = state.ageInTicks * TUMBLE_DEGREES_PER_TICK;
        matrices.pushPose();
        matrices.translate(0, state.boundingBoxHeight / 2, 0);
        matrices.rotateDegrees(Axis.YP, state.yaw);
        matrices.rotateDegrees(Axis.XP, tumble);
        matrices.rotateDegrees(Axis.ZP, tumble * 0.4f);
        matrices.scale(state.scale, state.scale, state.scale);

        matrices.pushPose();
        matrices.scale(EARTH_SCALE, EARTH_SCALE, EARTH_SCALE);
        matrices.translate(-0.5, -0.5, -0.5);
        state.earth.submit(matrices, queue, state.lightCoords, OverlayTexture.NO_OVERLAY, state.outlineColor);
        matrices.popPose();

        // a stone sticking out of the earth, so that it doesn't look like a plain block
        matrices.pushPose();
        matrices.translate(0.22, 0.2, -0.18);
        matrices.rotateDegrees(Axis.YP, 35);
        matrices.scale(STONE_SCALE, STONE_SCALE, STONE_SCALE);
        matrices.translate(-0.5, -0.5, -0.5);
        state.stone.submit(matrices, queue, state.lightCoords, OverlayTexture.NO_OVERLAY, state.outlineColor);
        matrices.popPose();

        matrices.popPose();
        super.submit(state, matrices, queue, camera);
    }
}
