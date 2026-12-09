package com.dofuscraft.wood;

import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.tags.BlockTags;
import net.minecraft.util.RandomSource;
import net.minecraft.world.item.context.BlockPlaceContext;
import net.minecraft.world.level.BlockGetter;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.LevelReader;
import net.minecraft.world.level.ScheduledTickAccess;
import net.minecraft.world.level.block.BambooStalkBlock;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.properties.BambooLeaves;
import org.jspecify.annotations.Nullable;

import java.util.function.Supplier;

/**
 * The stalk of a bamboo of Dofus: the bamboo of Minecraft (BambooStalkBlock), which grows from its own shoot and onto
 * its own stalks rather than Minecraft's (whose blocks the bamboo of Minecraft names).
 */
public class DofusBambooStalkBlock extends BambooStalkBlock {
    private final Supplier<Block> shoot;

    public DofusBambooStalkBlock(Supplier<Block> shoot, Properties properties) {
        super(properties);
        this.shoot = shoot;
    }

    @Override
    public @Nullable BlockState getStateForPlacement(BlockPlaceContext context) {
        if (!context.getLevel().getFluidState(context.getClickedPos()).isEmpty()) {
            return null;
        }
        BlockState below = context.getLevel().getBlockState(context.getClickedPos().below());
        if (!below.is(BlockTags.SUPPORTS_BAMBOO)) {
            return null;
        }
        if (below.is(this.shoot.get())) {
            return this.defaultBlockState().setValue(AGE, 0);
        }
        if (below.is(this)) {
            return this.defaultBlockState().setValue(AGE, below.getValue(AGE) > 0 ? 1 : 0);
        }
        BlockState above = context.getLevel().getBlockState(context.getClickedPos().above());
        return above.is(this) ? this.defaultBlockState().setValue(AGE, above.getValue(AGE)) : this.shoot.get().defaultBlockState();
    }

    @Override
    protected BlockState updateShape(BlockState state, LevelReader level, ScheduledTickAccess ticks, BlockPos pos,
                                     Direction directionToNeighbour, BlockPos neighbourPos, BlockState neighbourState,
                                     RandomSource random) {
        if (directionToNeighbour == Direction.UP && neighbourState.is(this) && neighbourState.getValue(AGE) > state.getValue(AGE)) {
            if (!state.canSurvive(level, pos)) {
                ticks.scheduleTick(pos, this, 1);
            }
            return state.cycle(AGE);
        }
        return super.updateShape(state, level, ticks, pos, directionToNeighbour, neighbourPos, neighbourState, random);
    }

    @Override
    protected void growBamboo(BlockState state, Level level, BlockPos pos, RandomSource random, int height) {
        BlockState below = level.getBlockState(pos.below());
        BlockPos twoBelowPos = pos.below(2);
        BlockState twoBelow = level.getBlockState(twoBelowPos);
        BambooLeaves leaves = BambooLeaves.NONE;
        if (height >= 1) {
            if (!below.is(this) || below.getValue(LEAVES) == BambooLeaves.NONE) {
                leaves = BambooLeaves.SMALL;
            } else {
                leaves = BambooLeaves.LARGE;
                if (twoBelow.is(this)) {
                    level.setBlockAndUpdate(pos.below(), below.setValue(LEAVES, BambooLeaves.SMALL));
                    level.setBlockAndUpdate(twoBelowPos, twoBelow.setValue(LEAVES, BambooLeaves.NONE));
                }
            }
        }
        int age = state.getValue(AGE) != 1 && !twoBelow.is(this) ? 0 : 1;
        int stage = (height < 11 || !(random.nextFloat() < 0.25F)) && height != 15 ? 0 : 1;
        level.setBlockAndUpdate(pos.above(), this.defaultBlockState().setValue(AGE, age).setValue(LEAVES, leaves).setValue(STAGE, stage));
    }

    @Override
    protected int getHeightAboveUpToMax(BlockGetter level, BlockPos pos) {
        int height = 0;
        while (height < MAX_HEIGHT && level.getBlockState(pos.above(height + 1)).is(this)) {
            height++;
        }
        return height;
    }

    @Override
    protected int getHeightBelowUpToMax(BlockGetter level, BlockPos pos) {
        int height = 0;
        while (height < MAX_HEIGHT && level.getBlockState(pos.below(height + 1)).is(this)) {
            height++;
        }
        return height;
    }
}
