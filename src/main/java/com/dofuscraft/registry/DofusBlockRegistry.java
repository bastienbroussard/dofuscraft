package com.dofuscraft.registry;

import com.dofuscraft.DofusCraft;
import com.dofuscraft.block.GobballStatueBlock;
import net.fabricmc.fabric.api.itemgroup.v1.ItemGroupEvents;
import net.minecraft.block.AbstractBlock;
import net.minecraft.block.Block;
import net.minecraft.block.Blocks;
import net.minecraft.block.MapColor;
import net.minecraft.block.SlabBlock;
import net.minecraft.block.StairsBlock;
import net.minecraft.item.BlockItem;
import net.minecraft.item.Item;
import net.minecraft.item.ItemGroups;
import net.minecraft.registry.Registries;
import net.minecraft.registry.Registry;
import net.minecraft.registry.RegistryKey;
import net.minecraft.registry.RegistryKeys;
import net.minecraft.util.Identifier;

import java.util.function.Function;

public class DofusBlockRegistry {
    // building blocks, used by the dungeon structures
    public static final Block BLUE_SLATE_TILES = register("blue_slate_tiles",
            Block::new, AbstractBlock.Settings.copy(Blocks.DEEPSLATE_TILES).mapColor(MapColor.LIGHT_BLUE_GRAY));
    public static final Block BLUE_SLATE_TILE_STAIRS = register("blue_slate_tile_stairs",
            settings -> new StairsBlock(BLUE_SLATE_TILES.getDefaultState(), settings), AbstractBlock.Settings.copy(BLUE_SLATE_TILES));
    public static final Block BLUE_SLATE_TILE_SLAB = register("blue_slate_tile_slab",
            SlabBlock::new, AbstractBlock.Settings.copy(BLUE_SLATE_TILES));
    // white concrete powder texture tinted cream, see DofusBlockRendererRegistry
    public static final Block PLASTER = register("plaster",
            Block::new, AbstractBlock.Settings.copy(Blocks.WHITE_CONCRETE).mapColor(MapColor.TERRACOTTA_WHITE));

    // decorations
    public static final Block GOBBALL_STATUE = register("gobball_statue",
            GobballStatueBlock::new, AbstractBlock.Settings.copy(Blocks.STONE).nonOpaque());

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
        });
    }

    // the settings given to a block (and to its item) know its id, which it needs from its constructor on
    private static Block register(String name, Function<AbstractBlock.Settings, Block> factory, AbstractBlock.Settings settings) {
        var id = Identifier.of(DofusCraft.MOD_ID, name);
        Block block = Registry.register(Registries.BLOCK, id, factory.apply(settings.registryKey(RegistryKey.of(RegistryKeys.BLOCK, id))));
        Registry.register(Registries.ITEM, id, new BlockItem(block,
                new Item.Settings().registryKey(RegistryKey.of(RegistryKeys.ITEM, id)).useBlockPrefixedTranslationKey()));
        return block;
    }
}
