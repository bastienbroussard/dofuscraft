package com.dofuscraft.registry;

import com.dofuscraft.DofusCraft;
import com.dofuscraft.block.BrambleBlock;
import com.dofuscraft.block.CacheDecor;
import com.dofuscraft.block.CacheDecorBlock;
import com.dofuscraft.block.GobballStatueBlock;
import com.dofuscraft.workshop.WorkshopBlock;
import net.fabricmc.fabric.api.biome.v1.BiomeModifications;
import net.fabricmc.fabric.api.biome.v1.BiomeSelectors;
import net.fabricmc.fabric.api.creativetab.v1.CreativeModeTabEvents;
import net.fabricmc.fabric.api.creativetab.v1.FabricCreativeModeTab;
import net.fabricmc.fabric.api.registry.LandPathTypeRegistry;
import net.minecraft.core.Registry;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.core.registries.Registries;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.Identifier;
import net.minecraft.resources.ResourceKey;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.tags.TagKey;
import net.minecraft.world.item.BlockItem;
import net.minecraft.world.item.CreativeModeTab;
import net.minecraft.world.item.CreativeModeTabs;
import net.minecraft.world.item.DyeColor;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.biome.Biome;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.BushBlock;
import net.minecraft.world.level.block.SlabBlock;
import net.minecraft.world.level.block.SoundType;
import net.minecraft.world.level.block.StairBlock;
import net.minecraft.world.level.block.state.BlockBehaviour;
import net.minecraft.world.level.levelgen.GenerationStep;
import net.minecraft.world.level.levelgen.placement.PlacedFeature;
import net.minecraft.world.level.material.MapColor;
import net.minecraft.world.level.material.PushReaction;
import net.minecraft.world.level.pathfinder.PathType;

import java.util.EnumMap;
import java.util.List;
import java.util.Map;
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

    // the doors of the dungeons: they fill the doorways of a room while its fight goes on (see com.dofuscraft.dungeon),
    // nothing breaks them nor moves them
    public static final Block SAND_SEAL = register("sand_seal",
            Block::new, BlockBehaviour.Properties.ofFullCopy(Blocks.RED_SANDSTONE).strength(-1.0F, 3600000.0F)
                    .noLootTable().sound(SoundType.SAND).pushReaction(PushReaction.IMMOVEABLE)
                    .isValidSpawn((state, level, pos, type) -> false));
    // those of the Grange du Tournesol Affamé, a tangle of brambles (texture: tools/textures/block_textures.py)
    public static final Block BRAMBLE_SEAL = register("bramble_seal",
            Block::new, BlockBehaviour.Properties.ofFullCopy(Blocks.MOSS_BLOCK).mapColor(MapColor.PLANT).strength(-1.0F, 3600000.0F)
                    .noLootTable().sound(SoundType.SWEET_BERRY_BUSH).pushReaction(PushReaction.IMMOVEABLE)
                    .isValidSpawn((state, level, pos, type) -> false));
    // those of the Cour du Bouftou Royal, a thick fleece (texture: tools/textures/block_textures.py)
    public static final Block WOOL_SEAL = register("wool_seal",
            Block::new, BlockBehaviour.Properties.ofFullCopy(Blocks.WOOL.pick(DyeColor.WHITE)).strength(-1.0F, 3600000.0F)
                    .noLootTable().sound(SoundType.WOOL).pushReaction(PushReaction.IMMOVEABLE)
                    .isValidSpawn((state, level, pos, type) -> false));

    // those of the Cache de Kankreblath, a thick cobweb (texture: tools/models/cache_decor.py)
    public static final Block WEB_SEAL = register("web_seal",
            Block::new, BlockBehaviour.Properties.ofFullCopy(Blocks.WOOL.pick(DyeColor.WHITE)).strength(-1.0F, 3600000.0F)
                    .noLootTable().noOcclusion().sound(SoundType.COBWEB).pushReaction(PushReaction.IMMOVEABLE)
                    .isValidSpawn((state, level, pos, type) -> false).isViewBlocking((state, level, pos, box) -> false)
                    .isSuffocating((state, level, pos) -> false));

    // the attic of Kerubim, where the Cache de Kankreblath is (tools/structures/cache_de_kankreblath.py): its floor and
    // its walls of boards, giant toys (letter blocks, dice) the tiny ones see as walls, and the small objects lying
    // around (CacheDecor). Textures and models: tools/models/cache_decor.py
    public static final Block ATTIC_FLOORBOARDS = register("attic_floorboards",
            Block::new, BlockBehaviour.Properties.ofFullCopy(Blocks.OAK_PLANKS).mapColor(MapColor.TERRACOTTA_ORANGE));
    public static final Block ATTIC_WALL_BOARDS = register("attic_wall_boards",
            Block::new, BlockBehaviour.Properties.ofFullCopy(Blocks.OAK_PLANKS).mapColor(MapColor.TERRACOTTA_BROWN));
    public static final Block TOY_BLOCK_A = toy("toy_block_a", MapColor.SAND);
    public static final Block TOY_BLOCK_B = toy("toy_block_b", MapColor.COLOR_BLUE);
    public static final Block TOY_BLOCK_P = toy("toy_block_p", MapColor.TERRACOTTA_RED);
    public static final Block TOY_BLOCK_K = toy("toy_block_k", MapColor.COLOR_GREEN);
    public static final Block BIG_DIE = register("big_die",
            Block::new, BlockBehaviour.Properties.ofFullCopy(Blocks.BONE_BLOCK).mapColor(MapColor.QUARTZ));
    public static final Block BIG_RED_DIE = register("big_red_die",
            Block::new, BlockBehaviour.Properties.ofFullCopy(Blocks.BONE_BLOCK).mapColor(MapColor.COLOR_RED));
    public static final Map<CacheDecor, CacheDecorBlock> CACHE_DECOR = cacheDecor();
    public static final ResourceKey<CreativeModeTab> ATTIC_TAB = ResourceKey.create(Registries.CREATIVE_MODE_TAB,
            Identifier.fromNamespaceAndPath(DofusCraft.MOD_ID, "kerubim_attic"));

    // the brambles sown by the spells of the Tournesol Affamé: they come and go by themselves, nothing breaks them
    public static final BrambleBlock BRAMBLES = (BrambleBlock) register("brambles",
            BrambleBlock::new, BlockBehaviour.Properties.of().mapColor(MapColor.PLANT).noCollision().noOcclusion()
                    .strength(-1.0F, 3600000.0F).noLootTable().sound(SoundType.SWEET_BERRY_BUSH).pushReaction(PushReaction.POPPED)
                    .isValidSpawn((state, level, pos, type) -> false));

    // the workshops of the craft jobs of Dofus, where they make their materials (see WorkshopRecipe): the sewing machine
    // of the tailor, the workbenches of the shoemaker and of the jeweller
    public static final WorkshopBlock SEWING_MACHINE = workshop("sewing_machine", SoundEvents.VILLAGER_WORK_SHEPHERD);
    public static final WorkshopBlock SHOEMAKER_WORKBENCH = workshop("shoemaker_workbench", SoundEvents.VILLAGER_WORK_LEATHERWORKER);
    public static final WorkshopBlock JEWELLER_WORKBENCH = workshop("jeweller_workbench", SoundEvents.VILLAGER_WORK_TOOLSMITH);

    // harvest resources of Dofus
    // the Ortie (Dofus item 421, level 1, Alchimiste): it grows in patches in the grass of the biomes of the tag
    // dofuscraft:has_nettles (placed feature dofuscraft:nettle_patch), and bone meal spreads it like a bush
    public static final Block NETTLE = register("nettle",
            BushBlock::new, BlockBehaviour.Properties.ofFullCopy(Blocks.POPPY).mapColor(MapColor.PLANT));
    private static final TagKey<Biome> HAS_NETTLES = TagKey.create(Registries.BIOME,
            Identifier.fromNamespaceAndPath(DofusCraft.MOD_ID, "has_nettles"));
    private static final ResourceKey<PlacedFeature> NETTLE_PATCH = ResourceKey.create(Registries.PLACED_FEATURE,
            Identifier.fromNamespaceAndPath(DofusCraft.MOD_ID, "nettle_patch"));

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
            entries.accept(SEWING_MACHINE);
            entries.accept(SHOEMAKER_WORKBENCH);
            entries.accept(JEWELLER_WORKBENCH);
        });
        Registry.register(BuiltInRegistries.CREATIVE_MODE_TAB, ATTIC_TAB, FabricCreativeModeTab.builder()
                .title(Component.translatable("itemGroup.dofuscraft.kerubim_attic"))
                .icon(() -> new ItemStack(TOY_BLOCK_K))
                .displayItems((parameters, output) -> {
                    List.of(ATTIC_FLOORBOARDS, ATTIC_WALL_BOARDS, TOY_BLOCK_A, TOY_BLOCK_B, TOY_BLOCK_P, TOY_BLOCK_K,
                            BIG_DIE, BIG_RED_DIE, WEB_SEAL).forEach(output::accept);
                    CACHE_DECOR.values().forEach(output::accept);
                })
                .build());
        CreativeModeTabEvents.modifyOutputEvent(CreativeModeTabs.NATURAL_BLOCKS).register(entries ->
                entries.insertAfter(Items.BUSH, NETTLE));

        // the mobs find their way around the brambles, as around a berry bush
        LandPathTypeRegistry.register(BRAMBLES, PathType.DAMAGING, PathType.DAMAGING_IN_NEIGHBOR);

        BiomeModifications.addFeature(BiomeSelectors.tag(HAS_NETTLES), GenerationStep.Decoration.VEGETAL_DECORATION, NETTLE_PATCH);
    }

    // a workshop: wood like the crafting table, its model not filling the block
    private static WorkshopBlock workshop(String name, SoundEvent craftSound) {
        return (WorkshopBlock) register(name, settings -> new WorkshopBlock(settings, craftSound),
                BlockBehaviour.Properties.ofFullCopy(Blocks.CRAFTING_TABLE).noOcclusion());
    }

    // a giant toy block with a letter, of wood
    private static Block toy(String name, MapColor color) {
        return register(name, Block::new, BlockBehaviour.Properties.ofFullCopy(Blocks.OAK_PLANKS).mapColor(color));
    }

    // the small objects of the attic: none can be stood in, they break at once and give themselves back
    private static Map<CacheDecor, CacheDecorBlock> cacheDecor() {
        Map<CacheDecor, CacheDecorBlock> blocks = new EnumMap<>(CacheDecor.class);
        for (CacheDecor decor : CacheDecor.values()) {
            BlockBehaviour.Properties settings = BlockBehaviour.Properties.of().mapColor(MapColor.WOOD)
                    .strength(decor == CacheDecor.MOUSE_HOLE ? 2.0F : 0.2F).sound(decor.sound).noOcclusion()
                    .lightLevel(state -> decor.light).pushReaction(PushReaction.POPPED)
                    .isValidSpawn((state, level, pos, type) -> false).isRedstoneConductor((state, level, pos) -> false)
                    .isSuffocating((state, level, pos) -> false).isViewBlocking((state, level, pos, box) -> false);
            if (!decor.collides) {
                settings = settings.noCollision();
            }
            blocks.put(decor, (CacheDecorBlock) register(decor.id, s -> new CacheDecorBlock(s, decor), settings));
        }
        return blocks;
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
