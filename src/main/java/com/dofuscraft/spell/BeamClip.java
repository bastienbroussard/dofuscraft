package com.dofuscraft.spell;

import net.minecraft.core.BlockPos;
import net.minecraft.world.level.BlockGetter;
import net.minecraft.world.level.ClipContext;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.Vec3;
import net.minecraft.world.phys.shapes.CollisionContext;
import net.minecraft.world.phys.shapes.Shapes;
import net.minecraft.world.phys.shapes.VoxelShape;

/**
 * Where a beam stops (the laser and the sunlight of the Kankreblath): on the first block with a collision shape, not on
 * the invisible walls of the dungeons, which would stop it in mid-air. The same on the server, which strikes with it,
 * and on the clients, which draw it.
 */
public final class BeamClip extends ClipContext {
    private BeamClip(Vec3 from, Vec3 to) {
        super(from, to, Block.COLLIDER, Fluid.NONE, CollisionContext.empty());
    }

    /** What a beam going from a point to another hits, MISS with the second point when nothing stops it. */
    public static BlockHitResult between(Level level, Vec3 from, Vec3 to) {
        return level.clip(new BeamClip(from, to));
    }

    @Override
    public VoxelShape getBlockShape(BlockState state, BlockGetter level, BlockPos pos) {
        return state.is(Blocks.BARRIER) ? Shapes.empty() : super.getBlockShape(state, level, pos);
    }
}
