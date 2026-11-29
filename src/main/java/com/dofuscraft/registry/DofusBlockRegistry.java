package com.dofuscraft.registry;

import com.dofuscraft.DofusCraft;
import com.dofuscraft.block.GobballStatueBlock;
import net.fabricmc.fabric.api.item.v1.FabricItemSettings;
import net.fabricmc.fabric.api.itemgroup.v1.ItemGroupEvents;
import net.fabricmc.fabric.api.object.builder.v1.block.FabricBlockSettings;
import net.minecraft.block.Block;
import net.minecraft.block.Blocks;
import net.minecraft.block.MapColor;
import net.minecraft.block.SlabBlock;
import net.minecraft.block.StairsBlock;
import net.minecraft.item.BlockItem;
import net.minecraft.item.ItemGroups;
import net.minecraft.registry.Registries;
import net.minecraft.registry.Registry;
import net.minecraft.util.Identifier;

public class DofusBlockRegistry {
    // building blocks, used by the dungeon structures
    public static final Block BLUE_SLATE_TILES = register("blue_slate_tiles",
            new Block(FabricBlockSettings.copyOf(Blocks.DEEPSLATE_TILES).mapColor(MapColor.LIGHT_BLUE_GRAY)));
    public static final Block BLUE_SLATE_TILE_STAIRS = register("blue_slate_tile_stairs",
            new StairsBlock(BLUE_SLATE_TILES.getDefaultState(), FabricBlockSettings.copyOf(BLUE_SLATE_TILES)));
    public static final Block BLUE_SLATE_TILE_SLAB = register("blue_slate_tile_slab",
            new SlabBlock(FabricBlockSettings.copyOf(BLUE_SLATE_TILES)));
    // white concrete powder texture tinted cream, see DofusBlockRendererRegistry
    public static final Block PLASTER = register("plaster",
            new Block(FabricBlockSettings.copyOf(Blocks.WHITE_CONCRETE).mapColor(MapColor.TERRACOTTA_WHITE)));

    // decorations
    public static final Block GOBBALL_STATUE = register("gobball_statue",
            new GobballStatueBlock(FabricBlockSettings.copyOf(Blocks.STONE).nonOpaque()));
    public static final Block WOODEN_GOBBALL_STATUE = register("wooden_gobball_statue",
            new GobballStatueBlock(FabricBlockSettings.copyOf(Blocks.OAK_PLANKS).nonOpaque()));

    public static void registerAll() {
        // the blocks are registered when this class loads, this adds them to the creative inventory
        ItemGroupEvents.modifyEntriesEvent(ItemGroups.BUILDING_BLOCKS).register(entries -> {
            entries.add(BLUE_SLATE_TILES);
            entries.add(BLUE_SLATE_TILE_STAIRS);
            entries.add(BLUE_SLATE_TILE_SLAB);
            entries.add(PLASTER);
        });
        ItemGroupEvents.modifyEntriesEvent(ItemGroups.FUNCTIONAL).register(entries -> {
            entries.add(GOBBALL_STATUE);
            entries.add(WOODEN_GOBBALL_STATUE);
        });
    }

    private static Block register(String name, Block block) {
        var id = new Identifier(DofusCraft.MOD_ID, name);
        Registry.register(Registries.ITEM, id, new BlockItem(block, new FabricItemSettings()));
        return Registry.register(Registries.BLOCK, id, block);
    }
}
