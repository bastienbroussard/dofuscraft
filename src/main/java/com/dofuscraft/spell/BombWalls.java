package com.dofuscraft.spell;

import com.dofuscraft.Miniature;
import com.dofuscraft.entity.BombEntity;
import net.minecraft.core.BlockPos;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.BlockGetter;
import net.minecraft.world.level.ClipContext;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.HitResult;
import net.minecraft.world.phys.Vec3;
import net.minecraft.world.phys.shapes.VoxelShape;
import org.jetbrains.annotations.Nullable;

import java.util.ArrayList;
import java.util.List;

/**
 * The walls of fire of the Rogue (Mur de Feu), worked out the same way on both sides from where his bombs are: two of
 * his bombs on the same line of cells, along x or along z, 2 to 7 cells apart, make a wall of fire on the ground
 * between them, if the ground goes up or down by a cell at most from one cell to the next all the way (the cells in
 * a line of Dofus, its elevation besides). It blocks nothing; it burns the enemies in it (RogueSpells).
 * <p>
 * The cells are as wide as the bombs are big (Miniature#scale): the blocks for the bombs of a Rogue of normal size, an
 * eighth of a block for the ones of a tiny Rogue, on a grid lined up with the blocks. A bomb stands in the middle of
 * its cell (see middle), so two bombs are on a line when they are within half a cell of it. Two bombs of different
 * sizes make no wall.
 */
public final class BombWalls {
    /** The bombs of a wall are this many cells apart, at least (a cell between them) and at most. */
    public static final int MIN_GAP = 2;
    public static final int MAX_GAP = 7;

    private BombWalls() {
    }

    /**
     * A cell of the grid of cells size blocks wide, counted in cells from the origin of the world along each axis: a
     * block for a size of 1.
     */
    public record Cell(int x, int y, int z, float size) {
        /** The cell this place is in, on the grid of cells that wide: a bit above it, for a place on the ground. */
        public static Cell at(Vec3 at, float size) {
            return new Cell(Mth.floor(at.x / size), Mth.floor((at.y + 0.1 * size) / size), Mth.floor(at.z / size), size);
        }

        /** Its room in the world. */
        public AABB box() {
            double size = this.size;
            return new AABB(this.x * size, this.y * size, this.z * size, (this.x + 1) * size, (this.y + 1) * size, (this.z + 1) * size);
        }

        /** Its bottom. */
        public double minY() {
            return this.y * (double) this.size;
        }

        /** Its middle along x. */
        public double middleX() {
            return (this.x + 0.5) * this.size;
        }

        /** Its middle along z. */
        public double middleZ() {
            return (this.z + 0.5) * this.size;
        }
    }

    /** The cells of fire of a wall, from one of its bombs to the other: in a line along x, or else along z. */
    public record Line(List<Cell> cells, boolean alongX) {
    }

    /** A wall between two bombs: the line of fire between them, where the creatures stand. */
    public record Wall(BombEntity first, BombEntity second, Line line) {
        public List<Cell> cells() {
            return this.line.cells();
        }

        public boolean has(BombEntity bomb) {
            return this.first == bomb || this.second == bomb;
        }

        /** How wide its cells are, as big as its bombs. */
        public float size() {
            return this.cells().getFirst().size();
        }
    }

    /**
     * The middle of the cell this coordinate is in, along x or z, on the grid of cells that wide: where a bomb stands,
     * the middle of its block for a bomb of normal size.
     */
    public static double middle(double coordinate, float size) {
        return (Mth.floor(coordinate / size) + 0.5) * size;
    }

    /**
     * Where a bomb that big aimed at this spot by the player stands: in the middle of the cell the spot is in, on the
     * ground there (from a cell above the spot to a cell below it), or as high as the spot if there is none.
     */
    public static Vec3 onCell(Level level, Player player, Vec3 spot, float size) {
        double x = middle(spot.x, size);
        double z = middle(spot.z, size);
        BlockHitResult ground = level.clip(new ClipContext(new Vec3(x, spot.y + size, z), new Vec3(x, spot.y - size, z),
                ClipContext.Block.COLLIDER, ClipContext.Fluid.NONE, player));
        boolean found = ground.getType() == HitResult.Type.BLOCK && !ground.isInside();
        return new Vec3(x, found ? ground.getLocation().y : spot.y, z);
    }

    /** The walls between these bombs, all of the same Rogue: from one to the next, none going through another. */
    public static List<Wall> of(Level level, List<BombEntity> bombs) {
        List<Wall> walls = new ArrayList<>();
        for (int i = 0; i < bombs.size(); i++) {
            for (int j = i + 1; j < bombs.size(); j++) {
                Line line = line(level, cell(bombs.get(i)), cell(bombs.get(j)));
                if (line != null && bombs.stream().noneMatch(bomb -> across(line.cells(), bomb.position()))) {
                    walls.add(new Wall(bombs.get(i), bombs.get(j), line));
                }
            }
        }
        return walls;
    }

    /**
     * The lines of the walls a bomb that many times its normal size put at that spot would make with these, all of the
     * same Rogue.
     */
    public static List<Line> with(Level level, Vec3 spot, float size, List<BombEntity> bombs) {
        Cell from = Cell.at(spot, size);
        List<Line> walls = new ArrayList<>();
        for (BombEntity bomb : bombs) {
            Line line = line(level, from, cell(bomb));
            if (line != null && bombs.stream().noneMatch(other -> across(line.cells(), other.position()))) {
                walls.add(line);
            }
        }
        return walls;
    }

    // a bomb there is on the wall going through these cells: in the column of one of them
    private static boolean across(List<Cell> cells, Vec3 bomb) {
        return cells.stream().anyMatch(cell -> Mth.floor(bomb.x / cell.size()) == cell.x() && Mth.floor(bomb.z / cell.size()) == cell.z());
    }

    /** The cell a bomb stands in, on the grid of its size. */
    public static Cell cell(BombEntity bomb) {
        return Cell.at(bomb.position(), Miniature.scale(bomb));
    }

    /**
     * The line of fire of a wall between bombs standing in these cells, from the first to the second; null if they make
     * none (not of the same size, not in a line, side by side, too far, or the ground in between too steep or missing).
     */
    @Nullable
    public static Line line(Level level, Cell from, Cell to) {
        if (from.size() != to.size()) {
            return null;
        }
        int dx = to.x() - from.x();
        int dz = to.z() - from.z();
        if (dx != 0 && dz != 0) {
            return null;
        }
        int gap = Math.abs(dx + dz);
        if (gap < MIN_GAP || gap > MAX_GAP) {
            return null;
        }
        int stepX = Integer.signum(dx);
        int stepZ = Integer.signum(dz);
        List<Cell> cells = new ArrayList<>();
        int y = from.y();
        for (int k = 1; k < gap; k++) {
            int x = from.x() + stepX * k;
            int z = from.z() + stepZ * k;
            Integer ground = null;
            for (int dy : new int[]{0, 1, -1}) {
                if (standable(level, new Cell(x, y + dy, z, from.size()))) {
                    ground = y + dy;
                    break;
                }
            }
            if (ground == null) {
                return null;
            }
            y = ground;
            cells.add(new Cell(x, y, z, from.size()));
        }
        return Math.abs(to.y() - y) <= 1 ? new Line(cells, dz == 0) : null;
    }

    // a creature could stand in this cell: room in it (half of it filled at most, a slab in a block), ground under it
    // (or what fills it)
    private static boolean standable(Level level, Cell cell) {
        AABB box = cell.box();
        double inside = collisionTop(level, box);
        if (!Double.isNaN(inside)) {
            return inside - box.minY <= 0.5 * cell.size();
        }
        return !Double.isNaN(collisionTop(level, box.move(0, -cell.size(), 0)));
    }

    /**
     * Where the ground is in this box, a block or a smaller cell: the highest top of the collision boxes of the blocks
     * in it that go into it (above it, for a fence); NaN if there is none. For a block, the top of its own shape.
     */
    public static double collisionTop(BlockGetter level, AABB box) {
        double top = Double.NaN;
        BlockPos.MutableBlockPos pos = new BlockPos.MutableBlockPos();
        for (int x = Mth.floor(box.minX); x <= Mth.floor(box.maxX - 1.0E-7); x++) {
            for (int y = Mth.floor(box.minY); y <= Mth.floor(box.maxY - 1.0E-7); y++) {
                for (int z = Mth.floor(box.minZ); z <= Mth.floor(box.maxZ - 1.0E-7); z++) {
                    pos.set(x, y, z);
                    VoxelShape shape = level.getBlockState(pos).getCollisionShape(level, pos);
                    if (shape.isEmpty()) {
                        continue;
                    }
                    for (AABB part : shape.toAabbs()) {
                        AABB placed = part.move(pos);
                        if (placed.intersects(box) && (Double.isNaN(top) || placed.maxY > top)) {
                            top = placed.maxY;
                        }
                    }
                }
            }
        }
        return top;
    }
}
