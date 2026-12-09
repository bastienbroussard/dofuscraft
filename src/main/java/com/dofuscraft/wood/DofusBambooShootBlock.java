package com.dofuscraft.wood;

import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.util.RandomSource;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.LevelReader;
import net.minecraft.world.level.ScheduledTickAccess;
import net.minecraft.world.level.block.BambooSaplingBlock;
import net.minecraft.world.level.block.BambooStalkBlock;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.properties.BambooLeaves;

import java.util.function.Supplier;

/** The shoot of a bamboo of Dofus: the bamboo shoot of Minecraft, growing its own stalk. */
public class DofusBambooShootBlock extends BambooSaplingBlock {
    private final Supplier<Block> stalk;

    public DofusBambooShootBlock(Supplier<Block> stalk, Properties properties) {
        super(properties);
        this.stalk = stalk;
    }

    @Override
    protected BlockState updateShape(BlockState state, LevelReader level, ScheduledTickAccess ticks, BlockPos pos,
                                     Direction directionToNeighbour, BlockPos neighbourPos, BlockState neighbourState,
                                     RandomSource random) {
        if (state.canSurvive(level, pos) && directionToNeighbour == Direction.UP && neighbourState.is(this.stalk.get())) {
            return this.stalk.get().defaultBlockState();
        }
        return super.updateShape(state, level, ticks, pos, directionToNeighbour, neighbourPos, neighbourState, random);
    }

    @Override
    protected ItemStack getCloneItemStack(LevelReader level, BlockPos pos, BlockState state, boolean includeData) {
        return new ItemStack(this.stalk.get());
    }

    @Override
    protected void growBamboo(Level level, BlockPos pos) {
        level.setBlockAndUpdate(pos.above(), this.stalk.get().defaultBlockState().setValue(BambooStalkBlock.LEAVES, BambooLeaves.SMALL));
    }
}
