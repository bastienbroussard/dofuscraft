package com.dofuscraft.spell;

import com.dofuscraft.entity.BombEntity;
import net.minecraft.core.BlockPos;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.shapes.VoxelShape;
import net.minecraft.core.Direction;
import org.jetbrains.annotations.Nullable;

import java.util.ArrayList;
import java.util.List;

/**
 * The walls of fire of the Rogue (Mur de Feu), worked out the same way on both sides from where his bombs are: two of
 * his bombs on the same line of blocks, along x or along z, 2 to 7 blocks apart, make a wall of fire on the ground
 * between them, if the ground goes up or down by a block at most from one block to the next all the way (the cells in
 * a line of Dofus, its elevation besides). It blocks nothing; it burns the enemies in it (RogueSpells).
 */
public final class BombWalls {
    /** The bombs of a wall are this many blocks apart, at least and at most. */
    public static final int MIN_GAP = 2;
    public static final int MAX_GAP = 7;

    private BombWalls() {
    }

    /** A wall between two bombs: the blocks of fire between them, where the creatures stand. */
    public record Wall(BombEntity first, BombEntity second, List<BlockPos> cells) {
        public boolean has(BombEntity bomb) {
            return this.first == bomb || this.second == bomb;
        }
    }

    /** The walls between these bombs, all of the same Rogue: from one to the next, none going through another. */
    public static List<Wall> of(Level level, List<BombEntity> bombs) {
        List<Wall> walls = new ArrayList<>();
        for (int i = 0; i < bombs.size(); i++) {
            for (int j = i + 1; j < bombs.size(); j++) {
                List<BlockPos> cells = cells(level, cell(bombs.get(i)), cell(bombs.get(j)));
                if (cells != null && bombs.stream().noneMatch(bomb -> across(cells, cell(bomb)))) {
                    walls.add(new Wall(bombs.get(i), bombs.get(j), cells));
                }
            }
        }
        return walls;
    }

    /** The blocks of the walls a bomb put in that block would make with these, all of the same Rogue. */
    public static List<List<BlockPos>> with(Level level, BlockPos spot, List<BombEntity> bombs) {
        List<List<BlockPos>> walls = new ArrayList<>();
        for (BombEntity bomb : bombs) {
            List<BlockPos> cells = cells(level, spot, cell(bomb));
            if (cells != null && bombs.stream().noneMatch(other -> across(cells, cell(other)))) {
                walls.add(cells);
            }
        }
        return walls;
    }

    // a bomb in that block is on the wall going through these blocks
    private static boolean across(List<BlockPos> cells, BlockPos bomb) {
        return cells.stream().anyMatch(cell -> cell.getX() == bomb.getX() && cell.getZ() == bomb.getZ());
    }

    /** The block a bomb stands in. */
    public static BlockPos cell(BombEntity bomb) {
        return BlockPos.containing(bomb.getX(), bomb.getY() + 0.1, bomb.getZ());
    }

    /**
     * The blocks of fire of a wall between bombs standing in these blocks, from the first to the second; null if they
     * make none (not in a line, too close, too far, or the ground in between too steep or missing).
     */
    @Nullable
    public static List<BlockPos> cells(Level level, BlockPos from, BlockPos to) {
        int dx = to.getX() - from.getX();
        int dz = to.getZ() - from.getZ();
        if (dx != 0 && dz != 0) {
            return null;
        }
        int gap = Math.abs(dx + dz);
        if (gap < MIN_GAP || gap > MAX_GAP) {
            return null;
        }
        int stepX = Integer.signum(dx);
        int stepZ = Integer.signum(dz);
        List<BlockPos> cells = new ArrayList<>();
        int y = from.getY();
        for (int k = 1; k < gap; k++) {
            int x = from.getX() + stepX * k;
            int z = from.getZ() + stepZ * k;
            Integer ground = null;
            for (int dy : new int[]{0, 1, -1}) {
                if (standable(level, new BlockPos(x, y + dy, z))) {
                    ground = y + dy;
                    break;
                }
            }
            if (ground == null) {
                return null;
            }
            y = ground;
            cells.add(new BlockPos(x, y, z));
        }
        return Math.abs(to.getY() - y) <= 1 ? cells : null;
    }

    // a creature could stand in this block: room in it (a slab at most), ground under it (or that slab)
    private static boolean standable(Level level, BlockPos pos) {
        VoxelShape inside = level.getBlockState(pos).getCollisionShape(level, pos);
        if (!inside.isEmpty()) {
            return inside.max(Direction.Axis.Y) <= 0.5;
        }
        BlockPos below = pos.below();
        return !level.getBlockState(below).getCollisionShape(level, below).isEmpty();
    }
}
