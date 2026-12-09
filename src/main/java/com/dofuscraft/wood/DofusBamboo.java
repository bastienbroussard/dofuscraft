package com.dofuscraft.wood;

import net.fabricmc.fabric.api.object.builder.v1.block.type.BlockSetTypeBuilder;
import net.fabricmc.fabric.api.object.builder.v1.block.type.WoodTypeBuilder;
import net.minecraft.core.Direction;
import net.minecraft.core.Registry;
import net.minecraft.core.component.DataComponents;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.core.registries.Registries;
import net.minecraft.resources.ResourceKey;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.MobCategory;
import net.minecraft.world.entity.vehicle.boat.ChestRaft;
import net.minecraft.world.entity.vehicle.boat.Raft;
import net.minecraft.world.item.BlockItem;
import net.minecraft.world.item.BoatItem;
import net.minecraft.world.item.DoubleHighBlockItem;
import net.minecraft.world.item.HangingSignItem;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.StandingAndWallBlockItem;
import net.minecraft.world.item.component.ItemContainerContents;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.ButtonBlock;
import net.minecraft.world.level.block.CeilingHangingSignBlock;
import net.minecraft.world.level.block.DoorBlock;
import net.minecraft.world.level.block.FenceBlock;
import net.minecraft.world.level.block.FenceGateBlock;
import net.minecraft.world.level.block.FlowerPotBlock;
import net.minecraft.world.level.block.PressurePlateBlock;
import net.minecraft.world.level.block.RotatedPillarBlock;
import net.minecraft.world.level.block.ShelfBlock;
import net.minecraft.world.level.block.SlabBlock;
import net.minecraft.world.level.block.StairBlock;
import net.minecraft.world.level.block.StandingSignBlock;
import net.minecraft.world.level.block.TrapDoorBlock;
import net.minecraft.world.level.block.WallHangingSignBlock;
import net.minecraft.world.level.block.WallSignBlock;
import net.minecraft.world.level.block.state.BlockBehaviour;
import net.minecraft.world.level.block.state.properties.BlockSetType;
import net.minecraft.world.level.block.state.properties.WoodType;
import net.minecraft.world.level.material.MapColor;
import net.minecraft.world.level.storage.loot.providers.number.ints.ContextIntProvider;
import net.minecraft.world.level.storage.loot.providers.number.ints.ContextIntProviders;

import java.util.ArrayList;
import java.util.List;
import java.util.function.BiFunction;
import java.util.function.Function;

/**
 * A bamboo of Dofus (the dark and the holy bamboo; the Bambou itself is Minecraft's), a whole family like the bamboo's:
 * the stalk (its item plants a shoot), the shoot, the potted stalk, block, stripped block, planks, mosaic, their stairs
 * and slabs, fence, fence gate, door, trapdoor, pressure plate, button, sign, hanging sign, shelf, raft and chest raft.
 * Each block has the behaviour of its bamboo counterpart, the colors of the bamboo on the map, its own id, loot table
 * and name; the stalk and shoot grow as Minecraft's (DofusBambooStalkBlock, DofusBambooShootBlock).
 * <p>
 * Its models, loot tables, recipes, tags and patches in the world are made from the bamboo's by
 * tools/blocks/bamboos.py, its textures by tools/textures/bamboos.py.
 */
public final class DofusBamboo {
    public final String name;
    public final WoodType woodType;
    public final BlockSetType setType;
    /** The blocks, in the order of the creative inventory (bamboo's), and the items of the family. */
    public final List<Block> blocks = new ArrayList<>();
    public final List<Item> items = new ArrayList<>();

    public final Block stalk;
    public final Block shoot;
    public final Block pottedStalk;
    public final Block block;
    public final Block strippedBlock;
    public final Block planks;
    public final Block mosaic;
    public final Block stairs;
    public final Block mosaicStairs;
    public final Block slab;
    public final Block mosaicSlab;
    public final Block fence;
    public final Block fenceGate;
    public final Block door;
    public final Block trapdoor;
    public final Block pressurePlate;
    public final Block button;
    public final Block sign;
    public final Block wallSign;
    public final Block hangingSign;
    public final Block wallHangingSign;
    public final Block shelf;
    public final Item raftItem;
    public final Item chestRaftItem;
    public final EntityType<Raft> raft;
    public final EntityType<ChestRaft> chestRaft;

    /**
     * @param name   dark_bamboo, holy_bamboo
     * @param color  the color on the map of its planks and blocks
     * @param stalkColor the color on the map of the growing stalk
     */
    public DofusBamboo(String name, MapColor color, MapColor stalkColor) {
        this.name = name;
        this.setType = BlockSetTypeBuilder.copyOf(BlockSetType.BAMBOO).register(DofusWood.id(name));
        this.woodType = WoodTypeBuilder.copyOf(WoodType.BAMBOO).register(DofusWood.id(name), this.setType);

        // the stalk is the block of the item that plants a shoot (as Items.BAMBOO); the shoot has no item
        Block[] shootHolder = new Block[1];
        this.stalk = block(name, p -> new DofusBambooStalkBlock(() -> shootHolder[0], p), copy(Blocks.BAMBOO).mapColor(stalkColor),
                ContextIntProviders.COOKING_TIME_BAMBOO);
        this.shoot = register(name + "_sapling", p -> new DofusBambooShootBlock(() -> this.stalk, p), copy(Blocks.BAMBOO_SAPLING));
        shootHolder[0] = this.shoot;
        this.pottedStalk = register("potted_" + name, p -> new FlowerPotBlock(this.stalk, p), copy(Blocks.POTTED_BAMBOO));

        this.block = block(name + "_block", RotatedPillarBlock::new, copy(Blocks.BAMBOO_BLOCK).mapColor(color), ContextIntProviders.COOKING_TIME_WOOD_BLOCKS);
        this.strippedBlock = block("stripped_" + name + "_block", RotatedPillarBlock::new, copy(Blocks.STRIPPED_BAMBOO_BLOCK).mapColor(color), ContextIntProviders.COOKING_TIME_WOOD_BLOCKS);
        this.planks = block(name + "_planks", Block::new, copy(Blocks.BAMBOO_PLANKS).mapColor(color), ContextIntProviders.COOKING_TIME_WOOD_BLOCKS);
        this.mosaic = block(name + "_mosaic", Block::new, copy(Blocks.BAMBOO_MOSAIC).mapColor(color), ContextIntProviders.COOKING_TIME_WOOD_BLOCKS);
        this.stairs = block(name + "_stairs", p -> new StairBlock(this.planks.defaultBlockState(), p), copy(Blocks.BAMBOO_STAIRS).mapColor(color), ContextIntProviders.COOKING_TIME_WOOD_BLOCKS);
        this.mosaicStairs = block(name + "_mosaic_stairs", p -> new StairBlock(this.mosaic.defaultBlockState(), p), copy(Blocks.BAMBOO_MOSAIC_STAIRS).mapColor(color), ContextIntProviders.COOKING_TIME_WOOD_BLOCKS);
        this.slab = block(name + "_slab", SlabBlock::new, copy(Blocks.BAMBOO_SLAB).mapColor(color), ContextIntProviders.COOKING_TIME_WOOD_SLABS);
        this.mosaicSlab = block(name + "_mosaic_slab", SlabBlock::new, copy(Blocks.BAMBOO_MOSAIC_SLAB).mapColor(color), ContextIntProviders.COOKING_TIME_WOOD_SLABS);
        this.fence = block(name + "_fence", FenceBlock::new, copy(Blocks.BAMBOO_FENCE).mapColor(color), ContextIntProviders.COOKING_TIME_WOOD_BLOCKS);
        this.fenceGate = block(name + "_fence_gate", p -> new FenceGateBlock(this.woodType, p), copy(Blocks.BAMBOO_FENCE_GATE).mapColor(color), ContextIntProviders.COOKING_TIME_WOOD_BLOCKS);
        this.door = block(name + "_door", p -> new DoorBlock(this.setType, p), copy(Blocks.BAMBOO_DOOR).mapColor(color),
                (b, p) -> new DoubleHighBlockItem(b, p.cookingFuel(ContextIntProviders.COOKING_TIME_WOOD_ITEMS_LARGE)));
        this.trapdoor = block(name + "_trapdoor", p -> new TrapDoorBlock(this.setType, p), copy(Blocks.BAMBOO_TRAPDOOR).mapColor(color), ContextIntProviders.COOKING_TIME_WOOD_BLOCKS);
        this.pressurePlate = block(name + "_pressure_plate", p -> new PressurePlateBlock(this.setType, p), copy(Blocks.BAMBOO_PRESSURE_PLATE).mapColor(color), ContextIntProviders.COOKING_TIME_WOOD_BLOCKS);
        this.button = block(name + "_button", p -> new ButtonBlock(this.setType, 30, p), copy(Blocks.BAMBOO_BUTTON), ContextIntProviders.COOKING_TIME_WOOD_ITEMS_EXTRA_SMALL);

        this.sign = register(name + "_sign", p -> new StandingSignBlock(this.woodType, p), copy(Blocks.BAMBOO_SIGN).mapColor(color));
        this.wallSign = register(name + "_wall_sign", p -> new WallSignBlock(this.woodType, p), wallVariant(Blocks.BAMBOO_WALL_SIGN, this.sign).mapColor(color));
        item(name + "_sign", p -> new StandingAndWallBlockItem(this.sign, this.wallSign, Direction.DOWN, p),
                blockItem().cookingFuel(ContextIntProviders.COOKING_TIME_WOOD_ITEMS_LARGE).stacksTo(16).signText());
        this.hangingSign = register(name + "_hanging_sign", p -> new CeilingHangingSignBlock(this.woodType, p), copy(Blocks.BAMBOO_HANGING_SIGN).mapColor(color));
        this.wallHangingSign = register(name + "_wall_hanging_sign", p -> new WallHangingSignBlock(this.woodType, p), wallVariant(Blocks.BAMBOO_WALL_HANGING_SIGN, this.hangingSign).mapColor(color));
        item(name + "_hanging_sign", p -> new HangingSignItem(this.hangingSign, this.wallHangingSign, p),
                blockItem().cookingFuel(ContextIntProviders.COOKING_TIME_HANGING_SIGNS).stacksTo(16).signText());
        this.shelf = block(name + "_shelf", ShelfBlock::new, copy(Blocks.BAMBOO_SHELF).mapColor(color),
                (b, p) -> new BlockItem(b, p.component(DataComponents.CONTAINER, ItemContainerContents.EMPTY)
                        .cookingFuel(ContextIntProviders.COOKING_TIME_WOOD_BLOCKS)));

        // a raft drops its item when broken: found when it is, after the item is made
        this.raft = entity(name + "_raft", EntityType.Builder.of(
                (EntityType<Raft> type, net.minecraft.world.level.Level level) -> new Raft(type, level, this::raftItem), MobCategory.MISC));
        this.chestRaft = entity(name + "_chest_raft", EntityType.Builder.of(
                (EntityType<ChestRaft> type, net.minecraft.world.level.Level level) -> new ChestRaft(type, level, this::chestRaftItem), MobCategory.MISC));
        this.raftItem = item(name + "_raft", p -> new BoatItem(this.raft, p),
                new Item.Properties().cookingFuel(ContextIntProviders.COOKING_TIME_BOATS).stacksTo(1));
        this.chestRaftItem = item(name + "_chest_raft", p -> new BoatItem(this.chestRaft, p),
                new Item.Properties().cookingFuel(ContextIntProviders.COOKING_TIME_BOATS).stacksTo(1));
    }

    private Item raftItem() {
        return this.raftItem;
    }

    private Item chestRaftItem() {
        return this.chestRaftItem;
    }

    private static BlockBehaviour.Properties copy(Block bambooBlock) {
        return BlockBehaviour.Properties.ofFullCopy(bambooBlock);
    }

    private static BlockBehaviour.Properties wallVariant(Block bambooWallBlock, Block standingBlock) {
        return BlockBehaviour.Properties.ofFullCopy(bambooWallBlock)
                .overrideLootTable(standingBlock.getLootTable())
                .overrideDescription(standingBlock.getDescriptionId());
    }

    private static Item.Properties blockItem() {
        return new Item.Properties().useBlockDescriptionPrefix();
    }

    private Block block(String name, Function<BlockBehaviour.Properties, Block> factory, BlockBehaviour.Properties properties,
                        ResourceKey<ContextIntProvider> cookingTime) {
        return this.block(name, factory, properties, (b, p) -> new BlockItem(b, p.cookingFuel(cookingTime)));
    }

    private Block block(String name, Function<BlockBehaviour.Properties, Block> factory, BlockBehaviour.Properties properties,
                        BiFunction<Block, Item.Properties, Item> itemFactory) {
        Block block = this.register(name, factory, properties);
        this.item(name, p -> itemFactory.apply(block, p), blockItem());
        return block;
    }

    private Block register(String name, Function<BlockBehaviour.Properties, Block> factory, BlockBehaviour.Properties properties) {
        ResourceKey<Block> key = ResourceKey.create(Registries.BLOCK, DofusWood.id(name));
        Block block = Registry.register(BuiltInRegistries.BLOCK, key, factory.apply(properties.setId(key)));
        this.blocks.add(block);
        return block;
    }

    private Item item(String name, Function<Item.Properties, Item> factory, Item.Properties properties) {
        ResourceKey<Item> key = ResourceKey.create(Registries.ITEM, DofusWood.id(name));
        Item item = Registry.register(BuiltInRegistries.ITEM, key, factory.apply(properties.setId(key)));
        this.items.add(item);
        return item;
    }

    // like the rafts of Minecraft (EntityTypes.BAMBOO_RAFT)
    private static <T extends net.minecraft.world.entity.Entity> EntityType<T> entity(String name, EntityType.Builder<T> builder) {
        ResourceKey<EntityType<?>> key = ResourceKey.create(Registries.ENTITY_TYPE, DofusWood.id(name));
        return Registry.register(BuiltInRegistries.ENTITY_TYPE, key, builder.noLootTable().sized(1.375F, 0.5625F)
                .eyeHeight(0.5625F).clientTrackingRange(10).build(key));
    }
}
