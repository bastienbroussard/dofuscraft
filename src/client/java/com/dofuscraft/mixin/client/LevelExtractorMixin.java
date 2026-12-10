package com.dofuscraft.mixin.client;

import com.dofuscraft.Miniature;
import com.dofuscraft.spell.BombWalls;
import net.minecraft.client.Camera;
import net.minecraft.client.Minecraft;
import net.minecraft.client.player.LocalPlayer;
import net.minecraft.client.renderer.extract.LevelExtractor;
import net.minecraft.client.renderer.state.level.BlockOutlineRenderState;
import net.minecraft.client.renderer.state.level.LevelRenderState;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.util.Mth;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.Vec3;
import net.minecraft.world.phys.shapes.BooleanOp;
import net.minecraft.world.phys.shapes.Shapes;
import net.minecraft.world.phys.shapes.VoxelShape;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

/**
 * A tiny player (Miniature) sees the block he looks at outlined as if the blocks were as small as he is: only the piece
 * of it he looks at, an eighth of a block wide, in the cells his bombs stand in (BombWalls.Cell). Minecraft draws it as
 * the outline of any block.
 */
@Mixin(LevelExtractor.class)
public abstract class LevelExtractorMixin {
    // a bit inside the face looked at, to find the cell behind it
    private static final double DOFUSCRAFT$INSIDE = 1.0E-4;

    @Inject(method = "extractBlockOutline", at = @At("TAIL"))
    private void dofuscraft$outlineTinyCell(Camera camera, LevelRenderState state, CallbackInfo callback) {
        Minecraft client = Minecraft.getInstance();
        LocalPlayer player = client.player;
        BlockOutlineRenderState outline = state.blockOutlineRenderState;
        if (outline == null || player == null || !Miniature.isShrunk(player) || !(client.hitResult instanceof BlockHitResult hit)) {
            return;
        }
        float size = Miniature.scale(player);
        Vec3 at = hit.getLocation();
        Direction face = hit.getDirection();
        BombWalls.Cell cell = new BombWalls.Cell(Mth.floor((at.x - face.getStepX() * DOFUSCRAFT$INSIDE) / size),
                Mth.floor((at.y - face.getStepY() * DOFUSCRAFT$INSIDE) / size),
                Mth.floor((at.z - face.getStepZ() * DOFUSCRAFT$INSIDE) / size), size);
        // around the corner of the block, like its shape
        BlockPos pos = outline.pos();
        AABB box = cell.box().move(-pos.getX(), -pos.getY(), -pos.getZ());
        VoxelShape piece = Shapes.join(outline.shape(), Shapes.create(box), BooleanOp.AND);
        if (!piece.isEmpty()) {
            state.blockOutlineRenderState = new BlockOutlineRenderState(pos, outline.isTranslucent(), outline.highContrast(), piece);
        }
    }
}
