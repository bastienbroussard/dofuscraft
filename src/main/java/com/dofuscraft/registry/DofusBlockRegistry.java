package com.dofuscraft.registry;

import com.dofuscraft.DofusCraft;
import com.dofuscraft.block.GobballStatueBlock;
import net.fabricmc.fabric.api.creativetab.v1.CreativeModeTabEvents;
import net.minecraft.core.Registry;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.core.registries.Registries;
import net.minecraft.resources.Identifier;
import net.minecraft.resources.ResourceKey;
import net.minecraft.world.item.BlockItem;
import net.minecraft.world.item.CreativeModeTabs;
import net.minecraft.world.item.DyeColor;
import net.minecraft.world.item.Item;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.SlabBlock;
import net.minecraft.world.level.block.StairBlock;
import net.minecraft.world.level.block.state.BlockBehaviour;
import net.minecraft.world.level.material.MapColor;

import java.util.function.Function;

public class DofusBlockRegistry {
    // building blocks, used by the dungeon structures
    public static final Block BLUE_SLATE_TILES = register("blue_slate_tiles",
            Block::new, BlockBehaviour.Properties.ofFullCopy(Blocks.DEEPSLATE_TILES).mapColor(MapColor.CLAY));
    public static final Block BLUE_SLATE_TILE_STAIRS = register("blue_slate_tile_stairs",
            settings -> new StairBlock(BLUE_SLATE_TILES.defaultBlockState(), settings), BlockBehaviour.Properties.ofFullCopy(BLUE_SLATE_TILES));
    public static final Block BLUE_SLATE_TILE_SLAB = register("blue_slate_tile_slab",
            SlabBlock::new, BlockBehaviour.Properties.ofFullCopy(BLUE_SLATE_TILES));
    // white concrete powder texture tinted cream, see DofusBlockRendererRegistry
    public static final Block PLASTER = register("plaster",
            Block::new, BlockBehaviour.Properties.ofFullCopy(Blocks.CONCRETE.pick(DyeColor.WHITE)).mapColor(MapColor.TERRACOTTA_WHITE));

    // decorations
    public static final Block GOBBALL_STATUE = register("gobball_statue",
            GobballStatueBlock::new, BlockBehaviour.Properties.ofFullCopy(Blocks.STONE).noOcclusion());

    public static void registerAll() {
        // the blocks are registered when this class loads, this adds them to the creative inventory
        CreativeModeTabEvents.modifyOutputEvent(CreativeModeTabs.BUILDING_BLOCKS).register(entries -> {
            entries.accept(BLUE_SLATE_TILES);
            entries.accept(BLUE_SLATE_TILE_STAIRS);
            entries.accept(BLUE_SLATE_TILE_SLAB);
            entries.accept(PLASTER);
        });
        CreativeModeTabEvents.modifyOutputEvent(CreativeModeTabs.FUNCTIONAL_BLOCKS).register(entries -> {
            entries.accept(GOBBALL_STATUE);
        });
    }

    // the settings given to a block (and to its item) know its id, which it needs from its constructor on
    private static Block register(String name, Function<BlockBehaviour.Properties, Block> factory, BlockBehaviour.Properties settings) {
        var id = Identifier.fromNamespaceAndPath(DofusCraft.MOD_ID, name);
        Block block = Registry.register(BuiltInRegistries.BLOCK, id, factory.apply(settings.setId(ResourceKey.create(Registries.BLOCK, id))));
        Registry.register(BuiltInRegistries.ITEM, id, new BlockItem(block,
                new Item.Properties().setId(ResourceKey.create(Registries.ITEM, id)).useBlockDescriptionPrefix()));
        return block;
    }
}
