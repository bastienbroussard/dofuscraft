package com.dofuscraft.block;

import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.world.item.context.BlockPlaceContext;
import net.minecraft.world.level.BlockGetter;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.HorizontalDirectionalBlock;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.StateDefinition;
import net.minecraft.world.phys.shapes.CollisionContext;
import net.minecraft.world.phys.shapes.Shapes;
import net.minecraft.world.phys.shapes.VoxelShape;

import java.util.EnumMap;
import java.util.Map;

/**
 * A small object of the attic of Kerubim (see CacheDecor), a few pixels big: decor of the Cache de Kankreblath, where
 * the players are an eighth of their size, so that they walk around it, hide behind it or under it. Its model is drawn
 * facing north, turned by its facing; it collides as its boxes say, or not at all (stamps, puzzle pieces, cobwebs...).
 * <p>
 * Its facing is the side its back is to: the objects leaning against a wall (a card, the book of Kerubim, the ladder of
 * pencils, a poster) have it against the wall north of them as they face north. Placed by a player, its back goes
 * where he looks.
 */
public class CacheDecorBlock extends HorizontalDirectionalBlock {
    // how a block with no collision box can still be picked
    private static final VoxelShape FLAT = Block.box(3, 0, 3, 13, 2, 13);

    private final CacheDecor decor;
    private final Map<Direction, VoxelShape> shapes = new EnumMap<>(Direction.class);

    public CacheDecorBlock(Properties settings, CacheDecor decor) {
        super(settings);
        this.decor = decor;
        for (Direction facing : Direction.Plane.HORIZONTAL) {
            VoxelShape shape = Shapes.empty();
            for (double[] box : decor.boxes) {
                shape = Shapes.or(shape, turned(box, facing));
            }
            this.shapes.put(facing, shape.isEmpty() ? FLAT : shape.optimize());
        }
        this.registerDefaultState(this.getStateDefinition().any().setValue(FACING, Direction.NORTH));
    }

    public CacheDecor getDecor() {
        return this.decor;
    }

    /** A box facing north turned to the facing, as the blockstate turns the model (clockwise seen from above). */
    private static VoxelShape turned(double[] box, Direction facing) {
        double x0 = box[0], z0 = box[2], x1 = box[3], z1 = box[5];
        double[] corners = switch (facing) {
            case EAST -> new double[]{16 - z1, x0, 16 - z0, x1};
            case SOUTH -> new double[]{16 - x1, 16 - z1, 16 - x0, 16 - z0};
            case WEST -> new double[]{z0, 16 - x1, z1, 16 - x0};
            default -> new double[]{x0, z0, x1, z1};
        };
        return Block.box(clamp(corners[0]), clamp(box[1]), clamp(corners[1]),
                clamp(corners[2]), clamp(box[4]), clamp(corners[3]));
    }

    private static double clamp(double pixels) {
        return Math.max(0, Math.min(16, pixels));
    }

    @Override
    protected VoxelShape getShape(BlockState state, BlockGetter level, BlockPos pos, CollisionContext context) {
        return this.shapes.get(state.getValue(FACING));
    }

    @Override
    protected VoxelShape getCollisionShape(BlockState state, BlockGetter level, BlockPos pos, CollisionContext context) {
        return this.decor.collides ? this.shapes.get(state.getValue(FACING)) : Shapes.empty();
    }

    @Override
    public BlockState getStateForPlacement(BlockPlaceContext context) {
        return this.defaultBlockState().setValue(FACING, context.getHorizontalDirection());
    }

    @Override
    protected void createBlockStateDefinition(StateDefinition.Builder<Block, BlockState> builder) {
        builder.add(FACING);
    }
}
