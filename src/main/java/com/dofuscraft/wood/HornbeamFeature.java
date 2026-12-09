package com.dofuscraft.wood;

import com.dofuscraft.registry.DofusWoodRegistry;
import com.mojang.serialization.MapCodec;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.util.RandomSource;
import net.minecraft.world.level.WorldGenLevel;
import net.minecraft.world.level.block.LeavesBlock;
import net.minecraft.world.level.block.Rotation;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.chunk.ChunkGenerator;
import net.minecraft.world.level.levelgen.feature.Feature;
import net.minecraft.world.level.levelgen.feature.TreeFeature;

import java.util.ArrayDeque;
import java.util.HashMap;
import java.util.LinkedHashMap;
import java.util.Map;

/**
 * The hornbeam (Charme) as in Dofus: its trunk is a figure bent over, standing on its legs, its back arched, its arms
 * hanging down, its head bowed; antlers grow from its head and branches from its back, holding up small clumps of
 * leaves. The sapling stands between its legs; the figure faces one of the four directions at random.
 * <p>
 * Grown from the sapling of the hornbeam (feature dofuscraft:hornbeam) and over the lush caves, in place of the azalea
 * tree (minecraft:azalea_tree), by tools/blocks/woods.py.
 */
public record HornbeamFeature() implements Feature {
    public static final MapCodec<HornbeamFeature> CODEC = MapCodec.unit(HornbeamFeature::new);

    /*
     * The figure seen from its side, facing +x, from the top down to the ground (y = 0); the sapling is in column 0.
     * l: a leg, a: an arm (logs, on both sides: z = -1 and 1); b: the body, h: the head (wood, three wide: z = -1..1).
     */
    private static final String[] PROFILE = {
            "  bbbb    ",
            " bb  bb   ",
            "bb    bh  ",
            "b     a hh",
            "l     a hh",
            "l     a   ",
            "l         ",
            "l         ",
    };
    // antlers from the head and branches from the back, logs: x, y, z of each block, their ends in leaves
    private static final int[][][] BRANCHES = {
            {{9, 5, 0}, {9, 6, -1}, {9, 7, -1}, {10, 8, -2}, {10, 9, -2}, {11, 10, -2}},
            {{9, 6, 1}, {9, 7, 1}, {10, 8, 2}, {10, 9, 2}, {11, 10, 2}},
            {{9, 7, -1}, {8, 8, -2}, {8, 9, -3}},
            {{9, 7, 1}, {8, 8, 2}, {8, 9, 3}},
            {{3, 8, 0}, {3, 9, 0}, {2, 10, 0}, {2, 11, 1}, {1, 12, 1}},
            {{3, 9, 0}, {4, 10, 0}, {5, 11, -1}, {5, 12, -1}},
            {{4, 10, 0}, {5, 11, 1}, {6, 12, 1}},
            {{1, 7, 0}, {0, 8, -1}, {-1, 9, -1}},
    };
    // the leaves: clumps round the ends of the branches, never lower than the top of the back
    private static final int CROWN_BOTTOM = 8;
    private static final float LEAF_CHANCE = 0.7F;
    // the legs reach down to the ground by as many blocks at most
    private static final int MAX_FOOT = 3;

    @Override
    public MapCodec<HornbeamFeature> codec() {
        return CODEC;
    }

    @Override
    public boolean place(WorldGenLevel level, ChunkGenerator generator, RandomSource random, BlockPos origin) {
        Rotation rotation = Rotation.getRandom(random);
        boolean mirrored = random.nextBoolean();
        DofusWood hornbeam = DofusWoodRegistry.HORNBEAM;
        BlockState log = hornbeam.log.defaultBlockState();
        BlockState wood = hornbeam.wood.defaultBlockState();

        // the trunk, by its position relative to the sapling
        Map<BlockPos, BlockState> trunk = new LinkedHashMap<>();
        for (int row = 0; row < PROFILE.length; row++) {
            int y = PROFILE.length - 1 - row;
            for (int x = 0; x < PROFILE[row].length(); x++) {
                switch (PROFILE[row].charAt(x)) {
                    case 'l', 'a' -> {
                        trunk.put(new BlockPos(x, y, -1), log);
                        trunk.put(new BlockPos(x, y, 1), log);
                    }
                    case 'b', 'h' -> {
                        for (int z = -1; z <= 1; z++) {
                            trunk.put(new BlockPos(x, y, z), wood);
                        }
                    }
                    default -> {
                    }
                }
            }
        }
        for (int[][] branch : BRANCHES) {
            for (int[] block : branch) {
                trunk.put(new BlockPos(block[0], block[1], block[2]), log);
            }
        }
        // the legs go down to the ground when it is lower than the sapling
        for (int z : new int[]{-1, 1}) {
            int y = 0;
            while (TreeFeature.validTreePos(level, world(origin, new BlockPos(0, y - 1, z), rotation, mirrored))) {
                if (-y >= MAX_FOOT) {
                    return false;
                }
                y--;
                trunk.put(new BlockPos(0, y, z), log);
            }
        }
        for (BlockPos pos : trunk.keySet()) {
            if (!TreeFeature.validTreePos(level, world(origin, pos, rotation, mirrored))) {
                return false;
            }
        }

        // the leaves round the ends of the branches, with holes
        Map<BlockPos, Integer> leaves = new HashMap<>();
        for (int[][] branch : BRANCHES) {
            int[] end = branch[branch.length - 1];
            for (int dx = -3; dx <= 3; dx++) {
                for (int dy = -2; dy <= 2; dy++) {
                    for (int dz = -3; dz <= 3; dz++) {
                        BlockPos pos = new BlockPos(end[0] + dx, end[1] + dy, end[2] + dz);
                        float d = dx * dx / 5.76F + dy * dy / 2.56F + dz * dz / 5.76F;
                        if (d <= 1 && pos.getY() >= CROWN_BOTTOM && !trunk.containsKey(pos) && !leaves.containsKey(pos)
                                && random.nextFloat() < LEAF_CHANCE
                                && TreeFeature.validTreePos(level, world(origin, pos, rotation, mirrored))) {
                            leaves.put(pos, LeavesBlock.DECAY_DISTANCE);
                        }
                    }
                }
            }
        }
        // their distance to the wood through the leaves, as a tree's (TreeFeature.updateLeaves): too far, they go
        ArrayDeque<BlockPos> queue = new ArrayDeque<>(trunk.keySet());
        Map<BlockPos, Integer> distance = new HashMap<>();
        trunk.keySet().forEach(pos -> distance.put(pos, 0));
        while (!queue.isEmpty()) {
            BlockPos pos = queue.poll();
            int next = distance.get(pos) + 1;
            if (next >= LeavesBlock.DECAY_DISTANCE) {
                continue;
            }
            for (Direction direction : Direction.values()) {
                BlockPos neighbor = pos.relative(direction);
                if (leaves.containsKey(neighbor) && !distance.containsKey(neighbor)) {
                    distance.put(neighbor, next);
                    leaves.put(neighbor, next);
                    queue.add(neighbor);
                }
            }
        }

        trunk.forEach((pos, state) -> level.setBlock(world(origin, pos, rotation, mirrored), state, 19));
        BlockState leaf = hornbeam.leaves.defaultBlockState();
        leaves.forEach((pos, d) -> {
            if (d < LeavesBlock.DECAY_DISTANCE) {
                level.setBlock(world(origin, pos, rotation, mirrored), leaf.setValue(LeavesBlock.DISTANCE, d), 19);
            }
        });
        return true;
    }

    private static BlockPos world(BlockPos origin, BlockPos relative, Rotation rotation, boolean mirrored) {
        BlockPos turned = mirrored ? new BlockPos(relative.getX(), relative.getY(), -relative.getZ()) : relative;
        return origin.offset(turned.rotate(rotation));
    }
}
