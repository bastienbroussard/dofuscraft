package com.dofuscraft.test;

import com.dofuscraft.VanillaResources;
import net.fabricmc.fabric.api.client.gametest.v1.FabricClientGameTest;
import net.fabricmc.fabric.api.client.gametest.v1.context.ClientGameTestContext;
import net.fabricmc.fabric.api.client.gametest.v1.context.TestSingleplayerContext;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.item.CreativeModeTab;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.chunk.LevelChunk;
import net.minecraft.world.level.chunk.LevelChunkSection;
import net.minecraft.world.level.storage.loot.BuiltInLootTables;
import net.minecraft.world.level.storage.loot.LootParams;
import net.minecraft.world.level.storage.loot.LootTable;
import net.minecraft.world.level.storage.loot.parameters.LootContextParamSets;
import net.minecraft.world.level.storage.loot.parameters.LootContextParams;
import net.minecraft.world.phys.Vec3;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.Set;

/**
 * No ores of Minecraft that Dofus does not have in a new world (tools/worldgen/vanilla_ores.py), neither in the
 * overworld nor in the Nether, while iron, copper and gold are still there. Fishing catches no fish of Minecraft. None
 * of them is in the creative inventory (VanillaResources).
 */
public class VanillaResourcesTest implements FabricClientGameTest {
    private static final Logger LOGGER = LoggerFactory.getLogger("dofuscraft-test");
    private static final Set<Block> REMOVED_ORES = Set.of(Blocks.COAL_ORE, Blocks.DEEPSLATE_COAL_ORE, Blocks.DIAMOND_ORE,
            Blocks.DEEPSLATE_DIAMOND_ORE, Blocks.EMERALD_ORE, Blocks.DEEPSLATE_EMERALD_ORE, Blocks.LAPIS_ORE,
            Blocks.DEEPSLATE_LAPIS_ORE, Blocks.REDSTONE_ORE, Blocks.DEEPSLATE_REDSTONE_ORE, Blocks.NETHER_QUARTZ_ORE,
            Blocks.ANCIENT_DEBRIS);
    private static final Set<Block> KEPT_ORES = Set.of(Blocks.IRON_ORE, Blocks.DEEPSLATE_IRON_ORE, Blocks.COPPER_ORE,
            Blocks.DEEPSLATE_COPPER_ORE, Blocks.GOLD_ORE, Blocks.DEEPSLATE_GOLD_ORE, Blocks.NETHER_GOLD_ORE);
    private static final Set<Item> FISH = Set.of(Items.COD, Items.SALMON, Items.TROPICAL_FISH, Items.PUFFERFISH);

    @Override
    public void runTest(ClientGameTestContext context) {
        List<String> failures = new ArrayList<>();
        // a world generated as in game: the consistent settings of the tests make it flat
        try (TestSingleplayerContext singleplayer = context.worldBuilder().setUseConsistentSettings(false)
                .adjustSettings(state -> state.setSeed("dofuscraft")).create()) {
            singleplayer.getConnection().waitForChunksRender();
            singleplayer.getServer().runOnServer(minecraft -> {
                ServerPlayer player = minecraft.getPlayerList().getPlayers().getFirst();
                // the ores of the chunks around the player, and around the origin of the Nether
                scanOres(minecraft.overworld(), player.chunkPosition().x(), player.chunkPosition().z(), 3, failures);
                scanOres(minecraft.getLevel(Level.NETHER), 0, 0, 2, failures);

                // fishing, as a rod in open water would (without the hook, so no treasure): junk or nothing
                ServerLevel level = minecraft.overworld();
                LootParams params = new LootParams.Builder(level)
                        .withParameter(LootContextParams.ORIGIN, Vec3.atCenterOf(player.blockPosition()))
                        .withParameter(LootContextParams.TOOL, new ItemStack(Items.FISHING_ROD))
                        .create(LootContextParamSets.FISHING);
                LootTable fishing = minecraft.reloadableRegistries().getLootTable(BuiltInLootTables.FISHING);
                Map<Item, Integer> caught = new HashMap<>();
                for (int i = 0; i < 300; i++) {
                    for (ItemStack stack : fishing.getRandomItems(params)) {
                        caught.merge(stack.getItem(), stack.getCount(), Integer::sum);
                    }
                }
                LOGGER.info("[test] 300 casts of a fishing rod: {}", caught);
                if (caught.keySet().stream().anyMatch(FISH::contains)) {
                    failures.add("fishing still catches fish of Minecraft: " + caught);
                }

                // the creative inventory
                for (CreativeModeTab tab : BuiltInRegistries.CREATIVE_MODE_TAB) {
                    for (ItemStack stack : tab.getDisplayItems()) {
                        if (VanillaResources.REMOVED.contains(stack.getItem())) {
                            failures.add(BuiltInRegistries.ITEM.getKey(stack.getItem()) + " is still in the creative tab "
                                    + BuiltInRegistries.CREATIVE_MODE_TAB.getKey(tab));
                        }
                    }
                }
            });
        }
        if (!failures.isEmpty()) {
            throw new AssertionError(String.join("\n", failures));
        }
    }

    /** Counts the ores of the chunks within radius of a chunk, all the height of the level. */
    private static void scanOres(ServerLevel level, int centerX, int centerZ, int radius, List<String> failures) {
        Map<Block, Integer> removed = new HashMap<>();
        Map<Block, Integer> kept = new HashMap<>();
        for (int cx = centerX - radius; cx <= centerX + radius; cx++) {
            for (int cz = centerZ - radius; cz <= centerZ + radius; cz++) {
                LevelChunk chunk = level.getChunk(cx, cz);
                for (LevelChunkSection section : chunk.getSections()) {
                    if (section.hasOnlyAir() || !section.getStates().maybeHas(state ->
                            REMOVED_ORES.contains(state.getBlock()) || KEPT_ORES.contains(state.getBlock()))) {
                        continue;
                    }
                    for (int x = 0; x < 16; x++) {
                        for (int y = 0; y < 16; y++) {
                            for (int z = 0; z < 16; z++) {
                                Block block = section.getBlockState(x, y, z).getBlock();
                                if (REMOVED_ORES.contains(block)) {
                                    removed.merge(block, 1, Integer::sum);
                                } else if (KEPT_ORES.contains(block)) {
                                    kept.merge(block, 1, Integer::sum);
                                }
                            }
                        }
                    }
                }
            }
        }
        int side = 2 * radius + 1;
        LOGGER.info("[test] {}x{} chunks of {}: ores kept {}, ores removed {}", side, side, level.dimension().identifier(), kept, removed);
        if (!removed.isEmpty()) {
            failures.add(level.dimension().identifier() + " still generates " + removed);
        }
        if (kept.isEmpty()) {
            failures.add(level.dimension().identifier() + " generates no iron, copper nor gold");
        }
    }
}
