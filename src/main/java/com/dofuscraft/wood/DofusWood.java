package com.dofuscraft.wood;

import com.dofuscraft.DofusCraft;
import net.fabricmc.fabric.api.object.builder.v1.block.type.BlockSetTypeBuilder;
import net.fabricmc.fabric.api.object.builder.v1.block.type.WoodTypeBuilder;
import net.minecraft.core.Direction;
import net.minecraft.core.Registry;
import net.minecraft.core.component.DataComponents;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.core.registries.Registries;
import net.minecraft.resources.Identifier;
import net.minecraft.resources.ResourceKey;
import net.minecraft.util.random.Weighted;
import net.minecraft.util.random.WeightedList;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.MobCategory;
import net.minecraft.world.entity.vehicle.boat.Boat;
import net.minecraft.world.entity.vehicle.boat.ChestBoat;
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
import net.minecraft.world.level.block.SaplingBlock;
import net.minecraft.world.level.block.ShelfBlock;
import net.minecraft.world.level.block.SlabBlock;
import net.minecraft.world.level.block.StairBlock;
import net.minecraft.world.level.block.StandingSignBlock;
import net.minecraft.world.level.block.TintedParticleLeavesBlock;
import net.minecraft.world.level.block.TrapDoorBlock;
import net.minecraft.world.level.block.WallHangingSignBlock;
import net.minecraft.world.level.block.WallSignBlock;
import net.minecraft.world.level.block.grower.TreeGrower;
import net.minecraft.world.level.block.state.BlockBehaviour;
import net.minecraft.world.level.block.state.properties.BlockSetType;
import net.minecraft.world.level.block.state.properties.WoodType;
import net.minecraft.world.level.levelgen.feature.Feature;
import net.minecraft.world.level.material.MapColor;
import net.minecraft.world.level.block.state.properties.BlockStateProperties;
import net.minecraft.core.Direction.Axis;
import net.minecraft.world.level.storage.loot.providers.number.ints.ContextIntProvider;
import net.minecraft.world.level.storage.loot.providers.number.ints.ContextIntProviders;

import java.util.ArrayList;
import java.util.List;
import java.util.function.BiFunction;
import java.util.function.Function;

/**
 * A wood of Dofus, a whole family of blocks like the oak's: log, wood, stripped log and wood, planks, stairs, slab,
 * fence, fence gate, door, trapdoor, pressure plate, button, sign, hanging sign, shelf, leaves, sapling (and potted),
 * boat and chest boat. Each block has the behaviour of its oak counterpart (BlockBehaviour.Properties.ofFullCopy), the
 * colors of the wood on the map, its own id, loot table and name. The items burn and compost like the oak's.
 * <p>
 * Its models, loot tables, recipes, tags and trees are made from the oak's by tools/blocks/woods.py, its textures by
 * tools/textures/woods.py. Its trees are the worldgen features dofuscraft:&lt;tree&gt;, grown from its sapling.
 */
public final class DofusWood {
    public final String name;
    /** The color of its leaves in game (RGB), their texture being grey; white for leaves drawn in their colors. */
    public final int leafColor;
    public final WoodType woodType;
    public final BlockSetType setType;
    public final TreeGrower treeGrower;
    /** The blocks, in the order of the creative inventory (oak's), and the items of the family (blocks and boats). */
    public final List<Block> blocks = new ArrayList<>();
    public final List<Item> items = new ArrayList<>();

    public final Block log;
    public final Block wood;
    public final Block strippedLog;
    public final Block strippedWood;
    public final Block planks;
    public final Block stairs;
    public final Block slab;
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
    public final Block leaves;
    public final Block sapling;
    public final Block pottedSapling;
    public final Item boatItem;
    public final Item chestBoatItem;
    public final EntityType<Boat> boat;
    public final EntityType<ChestBoat> chestBoat;

    /**
     * @param planksColor the color on the map of the planks and of the inside of the logs
     * @param barkColor   the color on the map of the bark
     * @param leafColor   the color of the leaves in game (RGB)
     * @param trees       the trees grown from one sapling (worldgen features dofuscraft:&lt;name&gt;) and their weights;
     *                    none for a wood that only grows from 4 saplings
     * @param megaTree    the tree grown from 4 saplings, or null
     */
    public DofusWood(String name, MapColor planksColor, MapColor barkColor, int leafColor, List<Weighted<String>> trees,
                     String megaTree) {
        this.name = name;
        this.leafColor = leafColor;
        this.setType = BlockSetTypeBuilder.copyOf(BlockSetType.OAK).register(id(name));
        this.woodType = WoodTypeBuilder.copyOf(WoodType.OAK).register(id(name), this.setType);
        this.treeGrower = new TreeGrower(DofusCraft.MOD_ID + ":" + name,
                WeightedList.of(trees.stream().map(tree -> new Weighted<>(featureKey(tree.value()), tree.weight())).toList()),
                megaTree == null ? WeightedList.of() : WeightedList.of(featureKey(megaTree)),
                WeightedList.of(),
                trees.isEmpty() ? null : featureKey(trees.getFirst().value()));

        this.log = block(name + "_log", RotatedPillarBlock::new, copy(Blocks.OAK_LOG).mapColor(
                state -> state.getValue(BlockStateProperties.AXIS) == Axis.Y ? planksColor : barkColor), ContextIntProviders.COOKING_TIME_WOOD_BLOCKS);
        this.wood = block(name + "_wood", RotatedPillarBlock::new, copy(Blocks.OAK_WOOD).mapColor(barkColor), ContextIntProviders.COOKING_TIME_WOOD_BLOCKS);
        this.strippedLog = block("stripped_" + name + "_log", RotatedPillarBlock::new, copy(Blocks.STRIPPED_OAK_LOG).mapColor(planksColor), ContextIntProviders.COOKING_TIME_WOOD_BLOCKS);
        this.strippedWood = block("stripped_" + name + "_wood", RotatedPillarBlock::new, copy(Blocks.STRIPPED_OAK_WOOD).mapColor(planksColor), ContextIntProviders.COOKING_TIME_WOOD_BLOCKS);
        this.planks = block(name + "_planks", Block::new, copy(Blocks.OAK_PLANKS).mapColor(planksColor), ContextIntProviders.COOKING_TIME_WOOD_BLOCKS);
        this.stairs = block(name + "_stairs", p -> new StairBlock(this.planks.defaultBlockState(), p), copy(Blocks.OAK_STAIRS).mapColor(planksColor), ContextIntProviders.COOKING_TIME_WOOD_BLOCKS);
        this.slab = block(name + "_slab", SlabBlock::new, copy(Blocks.OAK_SLAB).mapColor(planksColor), ContextIntProviders.COOKING_TIME_WOOD_SLABS);
        this.fence = block(name + "_fence", FenceBlock::new, copy(Blocks.OAK_FENCE).mapColor(planksColor), ContextIntProviders.COOKING_TIME_WOOD_BLOCKS);
        this.fenceGate = block(name + "_fence_gate", p -> new FenceGateBlock(this.woodType, p), copy(Blocks.OAK_FENCE_GATE).mapColor(planksColor), ContextIntProviders.COOKING_TIME_WOOD_BLOCKS);
        this.door = block(name + "_door", p -> new DoorBlock(this.setType, p), copy(Blocks.OAK_DOOR).mapColor(planksColor),
                (block, p) -> new DoubleHighBlockItem(block, p.cookingFuel(ContextIntProviders.COOKING_TIME_WOOD_ITEMS_LARGE)));
        this.trapdoor = block(name + "_trapdoor", p -> new TrapDoorBlock(this.setType, p), copy(Blocks.OAK_TRAPDOOR).mapColor(planksColor), ContextIntProviders.COOKING_TIME_WOOD_BLOCKS);
        this.pressurePlate = block(name + "_pressure_plate", p -> new PressurePlateBlock(this.setType, p), copy(Blocks.OAK_PRESSURE_PLATE).mapColor(planksColor), ContextIntProviders.COOKING_TIME_WOOD_BLOCKS);
        this.button = block(name + "_button", p -> new ButtonBlock(this.setType, 30, p), copy(Blocks.OAK_BUTTON), ContextIntProviders.COOKING_TIME_WOOD_ITEMS_EXTRA_SMALL);

        // a sign on a wall is the same sign, with its name and loot (as Blocks.wallVariant)
        this.sign = register(name + "_sign", p -> new StandingSignBlock(this.woodType, p), copy(Blocks.OAK_SIGN).mapColor(planksColor));
        this.wallSign = register(name + "_wall_sign", p -> new WallSignBlock(this.woodType, p), wallVariant(Blocks.OAK_WALL_SIGN, this.sign).mapColor(planksColor));
        item(name + "_sign", p -> new StandingAndWallBlockItem(this.sign, this.wallSign, Direction.DOWN, p),
                blockItem().cookingFuel(ContextIntProviders.COOKING_TIME_WOOD_ITEMS_LARGE).stacksTo(16).signText());
        this.hangingSign = register(name + "_hanging_sign", p -> new CeilingHangingSignBlock(this.woodType, p), copy(Blocks.OAK_HANGING_SIGN).mapColor(barkColor));
        this.wallHangingSign = register(name + "_wall_hanging_sign", p -> new WallHangingSignBlock(this.woodType, p), wallVariant(Blocks.OAK_WALL_HANGING_SIGN, this.hangingSign).mapColor(barkColor));
        item(name + "_hanging_sign", p -> new HangingSignItem(this.hangingSign, this.wallHangingSign, p),
                blockItem().cookingFuel(ContextIntProviders.COOKING_TIME_HANGING_SIGNS).stacksTo(16).signText());
        this.shelf = block(name + "_shelf", ShelfBlock::new, copy(Blocks.OAK_SHELF).mapColor(planksColor),
                (block, p) -> new BlockItem(block, p.component(DataComponents.CONTAINER, ItemContainerContents.EMPTY)
                        .cookingFuel(ContextIntProviders.COOKING_TIME_WOOD_BLOCKS)));

        this.leaves = block(name + "_leaves", p -> new TintedParticleLeavesBlock(0.01F, p), copy(Blocks.OAK_LEAVES),
                (block, p) -> new BlockItem(block, p.compostable(ContextIntProviders.COMPOSTABLE_LOW)));
        this.sapling = block(name + "_sapling", p -> new SaplingBlock(this.treeGrower, p), copy(Blocks.OAK_SAPLING),
                (block, p) -> new BlockItem(block, p.compostable(ContextIntProviders.COMPOSTABLE_LOW)
                        .cookingFuel(ContextIntProviders.COOKING_TIME_DRY_PLANTS)));
        this.pottedSapling = register("potted_" + name + "_sapling", p -> new FlowerPotBlock(this.sapling, p), copy(Blocks.POTTED_OAK_SAPLING));

        // a boat drops its item when broken: found when it is, after the item is made
        this.boat = entity(name + "_boat", EntityType.Builder.of(
                (EntityType<Boat> type, net.minecraft.world.level.Level level) -> new Boat(type, level, this::boatItem), MobCategory.MISC));
        this.chestBoat = entity(name + "_chest_boat", EntityType.Builder.of(
                (EntityType<ChestBoat> type, net.minecraft.world.level.Level level) -> new ChestBoat(type, level, this::chestBoatItem), MobCategory.MISC));
        this.boatItem = item(name + "_boat", p -> new BoatItem(this.boat, p),
                new Item.Properties().cookingFuel(ContextIntProviders.COOKING_TIME_BOATS).stacksTo(1));
        this.chestBoatItem = item(name + "_chest_boat", p -> new BoatItem(this.chestBoat, p),
                new Item.Properties().cookingFuel(ContextIntProviders.COOKING_TIME_BOATS).stacksTo(1));
    }

    // a boat drops its item when broken, made after its entity type: these find it then
    private Item boatItem() {
        return this.boatItem;
    }

    private Item chestBoatItem() {
        return this.chestBoatItem;
    }

    public static Identifier id(String name) {
        return Identifier.fromNamespaceAndPath(DofusCraft.MOD_ID, name);
    }

    private static ResourceKey<Feature> featureKey(String name) {
        return ResourceKey.create(Registries.FEATURE, id(name));
    }

    private static BlockBehaviour.Properties copy(Block oakBlock) {
        return BlockBehaviour.Properties.ofFullCopy(oakBlock);
    }

    /** The properties of the wall variant of a sign: those of the oak's, with the name and loot of the sign. */
    private static BlockBehaviour.Properties wallVariant(Block oakWallBlock, Block standingBlock) {
        return BlockBehaviour.Properties.ofFullCopy(oakWallBlock)
                .overrideLootTable(standingBlock.getLootTable())
                .overrideDescription(standingBlock.getDescriptionId());
    }

    private static Item.Properties blockItem() {
        return new Item.Properties().useBlockDescriptionPrefix();
    }

    /** A block and its item, which burns in a furnace for the time given. */
    private Block block(String name, Function<BlockBehaviour.Properties, Block> factory, BlockBehaviour.Properties properties,
                        ResourceKey<ContextIntProvider> cookingTime) {
        return this.block(name, factory, properties, (block, p) -> new BlockItem(block, p.cookingFuel(cookingTime)));
    }

    private Block block(String name, Function<BlockBehaviour.Properties, Block> factory, BlockBehaviour.Properties properties,
                        BiFunction<Block, Item.Properties, Item> itemFactory) {
        Block block = this.register(name, factory, properties);
        this.item(name, p -> itemFactory.apply(block, p), blockItem());
        return block;
    }

    // the settings given to a block or an item know its id, which it needs from its constructor on
    private Block register(String name, Function<BlockBehaviour.Properties, Block> factory, BlockBehaviour.Properties properties) {
        ResourceKey<Block> key = ResourceKey.create(Registries.BLOCK, id(name));
        Block block = Registry.register(BuiltInRegistries.BLOCK, key, factory.apply(properties.setId(key)));
        this.blocks.add(block);
        return block;
    }

    private Item item(String name, Function<Item.Properties, Item> factory, Item.Properties properties) {
        ResourceKey<Item> key = ResourceKey.create(Registries.ITEM, id(name));
        Item item = Registry.register(BuiltInRegistries.ITEM, key, factory.apply(properties.setId(key)));
        this.items.add(item);
        return item;
    }

    // like the boats of Minecraft (EntityTypes.OAK_BOAT)
    private static <T extends net.minecraft.world.entity.Entity> EntityType<T> entity(String name, EntityType.Builder<T> builder) {
        ResourceKey<EntityType<?>> key = ResourceKey.create(Registries.ENTITY_TYPE, id(name));
        return Registry.register(BuiltInRegistries.ENTITY_TYPE, key, builder.noLootTable().sized(1.375F, 0.5625F)
                .eyeHeight(0.5625F).clientTrackingRange(10).build(key));
    }
}
