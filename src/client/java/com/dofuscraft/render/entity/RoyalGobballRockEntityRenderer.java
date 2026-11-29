package com.dofuscraft.render.entity;

import com.dofuscraft.entity.RoyalGobballRockEntity;
import net.fabricmc.api.EnvType;
import net.fabricmc.api.Environment;
import net.minecraft.block.Blocks;
import net.minecraft.client.render.OverlayTexture;
import net.minecraft.client.render.VertexConsumerProvider;
import net.minecraft.client.render.block.BlockRenderManager;
import net.minecraft.client.render.entity.EntityRenderer;
import net.minecraft.client.render.entity.EntityRendererFactory;
import net.minecraft.client.texture.SpriteAtlasTexture;
import net.minecraft.client.util.math.MatrixStack;
import net.minecraft.util.Identifier;
import net.minecraft.util.math.RotationAxis;

/**
 * The clod of earth thrown by the royal gobball: the block it was dug from with a stone stuck to it, tumbling.
 */
@Environment(EnvType.CLIENT)
public class RoyalGobballRockEntityRenderer extends EntityRenderer<RoyalGobballRockEntity> {
    private static final float EARTH_SCALE = 0.85f;
    private static final float STONE_SCALE = 0.5f;
    private static final float TUMBLE_DEGREES_PER_TICK = 18;

    private final BlockRenderManager blocks;

    public RoyalGobballRockEntityRenderer(EntityRendererFactory.Context context) {
        super(context);
        this.blocks = context.getBlockRenderManager();
        this.shadowRadius = 0.35f;
    }

    @Override
    public void render(RoyalGobballRockEntity rock, float yaw, float tickDelta, MatrixStack matrices,
                       VertexConsumerProvider vertexConsumers, int light) {
        float tumble = (rock.age + tickDelta) * TUMBLE_DEGREES_PER_TICK;
        matrices.push();
        matrices.translate(0, rock.getHeight() / 2, 0);
        matrices.multiply(RotationAxis.POSITIVE_Y.rotationDegrees(rock.getYaw()));
        matrices.multiply(RotationAxis.POSITIVE_X.rotationDegrees(tumble));
        matrices.multiply(RotationAxis.POSITIVE_Z.rotationDegrees(tumble * 0.4f));

        matrices.push();
        matrices.scale(EARTH_SCALE, EARTH_SCALE, EARTH_SCALE);
        matrices.translate(-0.5, -0.5, -0.5);
        this.blocks.renderBlockAsEntity(rock.getBlockState(), matrices, vertexConsumers, light, OverlayTexture.DEFAULT_UV);
        matrices.pop();

        // a stone sticking out of the earth, so that it doesn't look like a plain block
        matrices.push();
        matrices.translate(0.22, 0.2, -0.18);
        matrices.multiply(RotationAxis.POSITIVE_Y.rotationDegrees(35));
        matrices.scale(STONE_SCALE, STONE_SCALE, STONE_SCALE);
        matrices.translate(-0.5, -0.5, -0.5);
        this.blocks.renderBlockAsEntity(Blocks.COBBLESTONE.getDefaultState(), matrices, vertexConsumers, light, OverlayTexture.DEFAULT_UV);
        matrices.pop();

        matrices.pop();
        super.render(rock, yaw, tickDelta, matrices, vertexConsumers, light);
    }

    @Override
    public Identifier getTexture(RoyalGobballRockEntity rock) {
        return SpriteAtlasTexture.BLOCK_ATLAS_TEXTURE;
    }
}
