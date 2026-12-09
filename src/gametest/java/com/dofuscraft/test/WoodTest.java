package com.dofuscraft.test;

import com.dofuscraft.DofusCraft;
import com.dofuscraft.DofusEquipment;
import com.dofuscraft.DofusEquipmentItem;
import com.dofuscraft.registry.DofusBlockRegistry;
import com.dofuscraft.registry.DofusItemRegistry;
import com.dofuscraft.registry.DofusWoodRegistry;
import com.dofuscraft.wood.DofusWood;
import com.dofuscraft.wood.VanillaWood;
import net.fabricmc.fabric.api.client.gametest.v1.FabricClientGameTest;
import net.fabricmc.fabric.api.client.gametest.v1.context.ClientGameTestContext;
import net.fabricmc.fabric.api.client.gametest.v1.context.TestServerContext;
import net.fabricmc.fabric.api.client.gametest.v1.context.TestSingleplayerContext;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.core.registries.Registries;
import net.minecraft.resources.Identifier;
import net.minecraft.resources.ResourceKey;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.entity.EntitySpawnReason;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.EntityTypes;
import net.minecraft.world.entity.decoration.ArmorStand;
import net.minecraft.world.entity.item.ItemEntity;
import net.minecraft.world.item.CreativeModeTab;
import net.minecraft.world.item.CreativeModeTabs;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.item.context.UseOnContext;
import net.minecraft.world.item.crafting.CraftingInput;
import net.minecraft.world.item.crafting.RecipeType;
import net.minecraft.world.level.ChunkPos;
import net.minecraft.world.level.GameType;
import net.minecraft.world.level.biome.Biomes;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.SaplingBlock;
import net.minecraft.world.level.block.entity.HangingSignBlockEntity;
import net.minecraft.world.level.block.entity.ShelfBlockEntity;
import net.minecraft.world.level.block.entity.SignBlockEntity;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.chunk.LevelChunk;
import net.minecraft.world.level.chunk.LevelChunkSection;
import net.minecraft.world.level.levelgen.placement.PlacedFeature;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.Vec3;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

import java.util.ArrayList;
import java.util.List;
import java.util.function.Predicate;

/**
 * The woods of Dofus in place of those of Minecraft (DofusWoodRegistry, VanillaWood), the nettle and the gobball set:
 * <ul>
 * <li>a world generated around the player (default world, fixed seed) has no wood of Minecraft, and trees of
 * Dofus;</li>
 * <li>a house of a village placed from its template is of the woods of Dofus;</li>
 * <li>a sapling of ash grows an ash, of chestnut a chestnut; 4 saplings of chestnut grow no tree of 2x2;</li>
 * <li>a log makes 4 planks, planks a crafting table and sticks; an axe strips a log;</li>
 * <li>an oak log found in the world drops an ash log;</li>
 * <li>the signs, hanging signs and shelves have their block entity; the boats ride;</li>
 * <li>the nettle grows in the plains and not in the desert, drops itself;</li>
 * <li>the gobball set has its 6 items of level 20;</li>
 * <li>in the creative inventory, the woods of Dofus are there and no wood of Minecraft is.</li>
 * </ul>
 * Takes screenshots to look at (screenshots/…_wood.png, …_wood_trees.png and …_gobball_set.png in the run folder):
 * the woods, and the gobball set worn by armor stands.
 */
public class WoodTest implements FabricClientGameTest {
    private static final Logger LOGGER = LoggerFactory.getLogger("dofuscraft-test");
    private static final ResourceKey<PlacedFeature> NETTLE_PATCH = ResourceKey.create(Registries.PLACED_FEATURE,
            Identifier.fromNamespaceAndPath(DofusCraft.MOD_ID, "nettle_patch"));
    // chunks scanned around the player
    private static final int RADIUS = 6;

    @Override
    public void runTest(ClientGameTestContext context) {
        List<String> failures = new ArrayList<>();
        try (TestSingleplayerContext singleplayer = context.worldBuilder().setUseConsistentSettings(false)
                .adjustSettings(state -> state.setSeed("dofuscraft")).create()) {
            singleplayer.getConnection().waitForChunksRender();
            TestServerContext server = singleplayer.getServer();
            server.runCommand("kill @e[type=!player]");
            server.runCommand("time set noon");

            BlockPos origin = server.computeOnServer(minecraft -> {
                ServerLevel level = minecraft.overworld();
                ServerPlayer player = player(minecraft);
                // out of the fights
                player.setGameMode(GameType.CREATIVE);
                this.scanGenerated(level, player.chunkPosition(), failures);
                return player.blockPosition();
            });

            // a house of a village, from its template
            BlockPos house = origin.offset(-24, 0, -8);
            server.runCommand("place template minecraft:village/plains/houses/plains_small_house_1 "
                    + house.getX() + " " + house.getY() + " " + house.getZ());
            server.runOnServer(minecraft -> {
                ServerLevel level = minecraft.overworld();
                ServerPlayer player = player(minecraft);
                int[] vanilla = {0};
                int[] dofus = {0};
                for (BlockPos pos : BlockPos.betweenClosed(house, house.offset(16, 16, 16))) {
                    BlockState state = level.getBlockState(pos);
                    vanilla[0] += isVanillaWood(state) ? 1 : 0;
                    dofus[0] += isDofusWood(state) ? 1 : 0;
                }
                LOGGER.info("[test] the house of a village: {} blocks of wood of Dofus, {} of Minecraft", dofus[0], vanilla[0]);
                if (vanilla[0] > 0 || dofus[0] == 0) {
                    failures.add("a house of a village placed from its template has " + vanilla[0]
                            + " blocks of wood of Minecraft and " + dofus[0] + " of Dofus");
                }

                // a flat ground of grass in front of the player (east), for the trees and the blocks
                BlockPos ground = origin.offset(3, 0, -14);
                for (BlockPos pos : BlockPos.betweenClosed(ground.offset(0, -1, 0), ground.offset(26, 24, 28))) {
                    level.setBlock(pos, pos.getY() < ground.getY() ? Blocks.GRASS_BLOCK.defaultBlockState()
                            : Blocks.AIR.defaultBlockState(), Block.UPDATE_CLIENTS);
                }
                this.growTrees(level, origin, failures);
                this.showBlocks(level, origin);
                this.checkRecipes(minecraft, level, failures);
                this.checkStripping(level, player, origin.offset(5, 0, 12), failures);
                this.checkBlockEntities(level, origin.offset(6, 0, 12), failures);
                this.checkDrops(level, player, origin.offset(9, 0, 12), Blocks.OAK_LOG, DofusWoodRegistry.ASH.log.asItem(), failures);
                this.checkNettle(level, player, origin.offset(11, 0, 12), failures);
                this.checkGobballSet(failures);

                // the boats
                for (int i = 0; i < DofusWoodRegistry.WOODS.size(); i++) {
                    DofusWood wood = DofusWoodRegistry.WOODS.get(i);
                    int z = i % 2 == 0 ? -3 - i : 3 + i;
                    for (EntityType<?> type : List.of(wood.boat, wood.chestBoat)) {
                        if (type.spawn(level, origin.offset(4, 0, z), EntitySpawnReason.COMMAND) == null) {
                            failures.add("no " + BuiltInRegistries.ENTITY_TYPE.getKey(type) + " spawned");
                        }
                        z += i % 2 == 0 ? -1 : 1;
                    }
                }
            });

            // the creative inventory
            context.runOnClient(client -> {
                CreativeModeTabs.tryRebuildTabContents(client.level.enabledFeatures(), true, client.level.registryAccess());
                List<String> vanilla = new ArrayList<>();
                for (CreativeModeTab tab : BuiltInRegistries.CREATIVE_MODE_TAB) {
                    for (ItemStack stack : tab.getDisplayItems()) {
                        if (VanillaWood.substitute(stack.getItem()) != null) {
                            vanilla.add(BuiltInRegistries.ITEM.getKey(stack.getItem()).getPath());
                        }
                    }
                }
                if (!vanilla.isEmpty()) {
                    failures.add("the creative inventory has wood of Minecraft: " + vanilla.stream().distinct().limit(10).toList());
                }
                checkInTab(CreativeModeTabs.BUILDING_BLOCKS, DofusWoodRegistry.ASH.planks.asItem(), failures);
                checkInTab(CreativeModeTabs.BUILDING_BLOCKS, DofusWoodRegistry.CHESTNUT.log.asItem(), failures);
                checkInTab(CreativeModeTabs.NATURAL_BLOCKS, DofusWoodRegistry.CHESTNUT.sapling.asItem(), failures);
                checkInTab(CreativeModeTabs.NATURAL_BLOCKS, DofusBlockRegistry.NETTLE.asItem(), failures);
                checkInTab(CreativeModeTabs.FUNCTIONAL_BLOCKS, DofusWoodRegistry.ASH.hangingSign.asItem(), failures);
                checkInTab(CreativeModeTabs.TOOLS_AND_UTILITIES, DofusWoodRegistry.CHESTNUT.chestBoatItem, failures);
                checkInTab(CreativeModeTabs.COMBAT, DofusItemRegistry.GOBBALL_HAT, failures);
                checkInTab(CreativeModeTabs.INGREDIENTS, DofusItemRegistry.GOBBALL_CLOTH, failures);
            });

            // to look at: the player faces the blocks and the trees, east, from the edge of the flat ground (the land
            // around may be higher)
            server.runCommand("tp @p " + (origin.getX() + 3.5) + " " + (origin.getY() + 2) + " " + (origin.getZ() + 0.5) + " -90 15");
            context.waitTicks(40);
            singleplayer.getConnection().waitForChunksRender();
            context.takeScreenshot("wood");
            // looking up, the trees with their leaves
            server.runCommand("tp @p " + (origin.getX() + 7.5) + " " + (origin.getY() + 1) + " " + (origin.getZ() + 0.5) + " -90 -25");
            context.waitTicks(20);
            singleplayer.getConnection().waitForChunksRender();
            context.takeScreenshot("wood_trees");

            // the gobball set worn by two armor stands, one facing the player, the other one showing its back
            server.runOnServer(minecraft -> {
                ServerLevel level = minecraft.overworld();
                for (int z : new int[]{-13, -10}) {
                    ArmorStand stand = EntityTypes.ARMOR_STAND.create(level, EntitySpawnReason.COMMAND);
                    stand.setShowArms(true);
                    stand.setNoBasePlate(true);
                    stand.snapTo(origin.getX() + 7.5, origin.getY(), origin.getZ() + z + 0.5, z == -13 ? 90 : -90, 0);
                    level.addFreshEntity(stand);
                    for (DofusEquipmentItem item : DofusItemRegistry.GOBBALL_SET.getItems()) {
                        DofusEquipment.set(stand, item.getType().getId(), new ItemStack(item));
                    }
                    DofusEquipment.set(stand, DofusEquipment.SECOND_RING, new ItemStack(DofusItemRegistry.GOBBALL_RING));
                }
            });
            server.runCommand("tp @p " + (origin.getX() + 4.5) + " " + origin.getY() + " " + (origin.getZ() - 11) + " -90 12");
            context.waitTicks(20);
            singleplayer.getConnection().waitForChunksRender();
            context.takeScreenshot("gobball_set");
        }
        if (!failures.isEmpty()) {
            throw new AssertionError(String.join("\n", failures));
        }
    }

    /** No wood of Minecraft in the chunks generated around the player, trees of Dofus. */
    private void scanGenerated(ServerLevel level, ChunkPos center, List<String> failures) {
        List<String> vanilla = new ArrayList<>();
        int[] logs = {0};
        Predicate<BlockState> isLog = state -> DofusWoodRegistry.WOODS.stream().anyMatch(wood -> state.is(wood.log));
        for (int x = center.x() - RADIUS; x <= center.x() + RADIUS; x++) {
            for (int z = center.z() - RADIUS; z <= center.z() + RADIUS; z++) {
                LevelChunk chunk = level.getChunk(x, z);
                LevelChunkSection[] sections = chunk.getSections();
                for (int i = 0; i < sections.length; i++) {
                    LevelChunkSection section = sections[i];
                    boolean maybeVanilla = section.getStates().maybeHas(WoodTest::isVanillaWood);
                    boolean maybeLog = section.getStates().maybeHas(isLog);
                    if (section.hasOnlyAir() || !maybeVanilla && !maybeLog) {
                        continue;
                    }
                    for (int dx = 0; dx < 16; dx++) {
                        for (int dy = 0; dy < 16; dy++) {
                            for (int dz = 0; dz < 16; dz++) {
                                BlockState state = section.getBlockState(dx, dy, dz);
                                if (isVanillaWood(state) && vanilla.size() < 10) {
                                    BlockPos pos = new BlockPos(x * 16 + dx, level.getSectionYFromSectionIndex(i) * 16 + dy, z * 16 + dz);
                                    vanilla.add(BuiltInRegistries.BLOCK.getKey(state.getBlock()).getPath() + " at " + pos.toShortString());
                                }
                                logs[0] += isLog.test(state) ? 1 : 0;
                            }
                        }
                    }
                }
            }
        }
        int side = 2 * RADIUS + 1;
        LOGGER.info("[test] {}x{} chunks generated around the player: {} logs of Dofus, wood of Minecraft: {}",
                side, side, logs[0], vanilla);
        if (!vanilla.isEmpty()) {
            failures.add("the world generated has wood of Minecraft: " + vanilla);
        }
        if (logs[0] == 0) {
            failures.add("the world generated has no tree of Dofus around the player");
        }
    }

    /** An ash from a sapling, a chestnut from one of 4: no tree of 2x2. */
    private void growTrees(ServerLevel level, BlockPos origin, List<String> failures) {
        BlockPos ash = origin.offset(18, 0, -6);
        level.setBlock(ash, DofusWoodRegistry.ASH.sapling.defaultBlockState(), Block.UPDATE_ALL);
        this.grow(level, ash);
        if (!level.getBlockState(ash).is(DofusWoodRegistry.ASH.log)) {
            failures.add("a sapling of ash grew " + level.getBlockState(ash));
        }
        BlockPos chestnut = origin.offset(18, 0, 5);
        for (BlockPos pos : List.of(chestnut, chestnut.east(), chestnut.south(), chestnut.south().east())) {
            level.setBlock(pos, DofusWoodRegistry.CHESTNUT.sapling.defaultBlockState(), Block.UPDATE_ALL);
        }
        this.grow(level, chestnut);
        if (!level.getBlockState(chestnut).is(DofusWoodRegistry.CHESTNUT.log)) {
            failures.add("a sapling of chestnut grew " + level.getBlockState(chestnut));
        }
        if (level.getBlockState(chestnut.south().east()).is(DofusWoodRegistry.CHESTNUT.log)) {
            failures.add("4 saplings of chestnut grew a tree of 2x2");
        }
        // one more of each, in the back
        BlockPos chestnutAlone = origin.offset(24, 0, -1);
        level.setBlock(chestnutAlone, DofusWoodRegistry.CHESTNUT.sapling.defaultBlockState(), Block.UPDATE_ALL);
        this.grow(level, chestnutAlone);
        BlockPos ashBack = origin.offset(25, 0, -10);
        level.setBlock(ashBack, DofusWoodRegistry.ASH.sapling.defaultBlockState(), Block.UPDATE_ALL);
        this.grow(level, ashBack);
    }

    private void grow(ServerLevel level, BlockPos pos) {
        for (int i = 0; i < 10 && level.getBlockState(pos).getBlock() instanceof SaplingBlock sapling; i++) {
            sapling.advanceTree(level, pos, level.getBlockState(pos), level.getRandom());
        }
    }

    /** The blocks of each wood in a row, to look at. */
    private void showBlocks(ServerLevel level, BlockPos origin) {
        int x = 8;
        for (DofusWood wood : DofusWoodRegistry.WOODS) {
            int z = -9;
            for (Block block : List.of(wood.log, wood.wood, wood.strippedLog, wood.strippedWood, wood.planks, wood.stairs,
                    wood.slab, wood.fence, wood.fenceGate, wood.door, wood.trapdoor, wood.pressurePlate, wood.shelf,
                    wood.leaves, wood.pottedSapling, wood.sign, wood.hangingSign)) {
                BlockPos pos = origin.offset(x, 0, z++);
                if (block == wood.hangingSign) {
                    level.setBlock(pos.above(), wood.planks.defaultBlockState(), Block.UPDATE_ALL);
                }
                level.setBlock(pos, block.defaultBlockState(), Block.UPDATE_ALL);
                if (block == wood.door) {
                    level.setBlock(pos.above(), block.defaultBlockState().setValue(
                            net.minecraft.world.level.block.DoorBlock.HALF,
                            net.minecraft.world.level.block.state.properties.DoubleBlockHalf.UPPER), Block.UPDATE_ALL);
                }
            }
            x += 2;
        }
        for (int z = -4; z <= 4; z += 2) {
            level.setBlock(origin.offset(6, 0, z), DofusBlockRegistry.NETTLE.defaultBlockState(), Block.UPDATE_ALL);
        }
    }

    private void checkRecipes(MinecraftServer minecraft, ServerLevel level, List<String> failures) {
        for (DofusWood wood : DofusWoodRegistry.WOODS) {
            Item planks = wood.planks.asItem();
            this.checkRecipe(minecraft, level, CraftingInput.of(1, 1, List.of(new ItemStack(wood.log))), planks, 4, failures);
            this.checkRecipe(minecraft, level, CraftingInput.of(2, 2, List.of(new ItemStack(planks), new ItemStack(planks),
                    new ItemStack(planks), new ItemStack(planks))), Items.CRAFTING_TABLE, 1, failures);
            this.checkRecipe(minecraft, level, CraftingInput.of(1, 2, List.of(new ItemStack(planks), new ItemStack(planks))),
                    Items.STICK, 4, failures);
            this.checkRecipe(minecraft, level, CraftingInput.of(3, 2, List.of(new ItemStack(planks), ItemStack.EMPTY,
                    new ItemStack(planks), new ItemStack(planks), new ItemStack(planks), new ItemStack(planks))),
                    wood.boatItem, 1, failures);
        }
    }

    private void checkRecipe(MinecraftServer minecraft, ServerLevel level, CraftingInput input, Item expected, int count,
                             List<String> failures) {
        ItemStack made = minecraft.getRecipeManager().getRecipeFor(RecipeType.CRAFTING, input, level)
                .map(recipe -> recipe.value().assemble(input)).orElse(ItemStack.EMPTY);
        if (!made.is(expected) || made.getCount() != count) {
            failures.add(input.items() + " makes " + made + " instead of " + count + " " + expected);
        }
    }

    private void checkStripping(ServerLevel level, ServerPlayer player, BlockPos pos, List<String> failures) {
        for (DofusWood wood : DofusWoodRegistry.WOODS) {
            level.setBlock(pos, wood.log.defaultBlockState(), Block.UPDATE_ALL);
            player.setItemInHand(InteractionHand.MAIN_HAND, new ItemStack(Items.IRON_AXE));
            Items.IRON_AXE.useOn(new UseOnContext(player, InteractionHand.MAIN_HAND,
                    new BlockHitResult(Vec3.atCenterOf(pos), Direction.UP, pos, false)));
            if (!level.getBlockState(pos).is(wood.strippedLog)) {
                failures.add("an axe makes a " + wood.name + " log " + level.getBlockState(pos));
            }
            level.setBlock(pos, Blocks.AIR.defaultBlockState(), Block.UPDATE_ALL);
        }
    }

    private void checkBlockEntities(ServerLevel level, BlockPos pos, List<String> failures) {
        for (DofusWood wood : DofusWoodRegistry.WOODS) {
            level.setBlock(pos, wood.sign.defaultBlockState(), Block.UPDATE_ALL);
            if (!(level.getBlockEntity(pos) instanceof SignBlockEntity)) {
                failures.add("a " + wood.name + " sign has no sign block entity");
            }
            level.setBlock(pos, wood.hangingSign.defaultBlockState(), Block.UPDATE_ALL);
            if (!(level.getBlockEntity(pos) instanceof HangingSignBlockEntity)) {
                failures.add("a " + wood.name + " hanging sign has no hanging sign block entity");
            }
            level.setBlock(pos, wood.shelf.defaultBlockState(), Block.UPDATE_ALL);
            if (!(level.getBlockEntity(pos) instanceof ShelfBlockEntity)) {
                failures.add("a " + wood.name + " shelf has no shelf block entity");
            }
            level.setBlock(pos, Blocks.AIR.defaultBlockState(), Block.UPDATE_ALL);
        }
    }

    /**
     * A block broken drops the item expected only. Only the items it drops count: items may already lie around, like
     * seeds of grass broken when the ground was flattened (1 in 8), they are removed first.
     */
    private void checkDrops(ServerLevel level, ServerPlayer player, BlockPos pos, Block block, Item expected,
                            List<String> failures) {
        AABB around = new AABB(pos).inflate(2);
        List<ItemEntity> lying = level.getEntitiesOfClass(ItemEntity.class, around);
        if (!lying.isEmpty()) {
            LOGGER.info("[test] items lying around {} before breaking it, removed: {}", pos.toShortString(),
                    lying.stream().map(item -> item.getItem().getItem()).toList());
            lying.forEach(ItemEntity::discard);
        }
        level.setBlock(pos, block.defaultBlockState(), Block.UPDATE_ALL);
        level.destroyBlock(pos, true, player);
        List<Item> dropped = new ArrayList<>();
        for (ItemEntity item : level.getEntitiesOfClass(ItemEntity.class, around)) {
            dropped.add(item.getItem().getItem());
            item.discard();
        }
        if (!dropped.equals(List.of(expected))) {
            failures.add("a " + BuiltInRegistries.BLOCK.getKey(block) + " broken drops " + dropped + " instead of " + expected);
        }
    }

    private void checkNettle(ServerLevel level, ServerPlayer player, BlockPos pos, List<String> failures) {
        var biomes = level.registryAccess().lookupOrThrow(Registries.BIOME);
        PlacedFeature patch = level.registryAccess().lookupOrThrow(Registries.PLACED_FEATURE).getOrThrow(NETTLE_PATCH).value();
        if (!biomes.getOrThrow(Biomes.PLAINS).value().getGenerationSettings().hasFeature(patch)) {
            failures.add("the nettle does not grow in the plains");
        }
        if (biomes.getOrThrow(Biomes.DESERT).value().getGenerationSettings().hasFeature(patch)) {
            failures.add("the nettle grows in the desert");
        }
        if (!DofusBlockRegistry.NETTLE.defaultBlockState().canSurvive(level, pos)) {
            failures.add("the nettle does not grow on grass");
        }
        this.checkDrops(level, player, pos, DofusBlockRegistry.NETTLE, DofusBlockRegistry.NETTLE.asItem(), failures);
    }

    private void checkGobballSet(List<String> failures) {
        List<DofusEquipmentItem> items = DofusItemRegistry.GOBBALL_SET.getItems();
        if (items.size() != 6 || items.stream().anyMatch(item -> item.getLevel() != 20)) {
            failures.add("the gobball set has " + items.size() + " items, not 6 of level 20");
        }
    }

    private static void checkInTab(ResourceKey<CreativeModeTab> tab, Item item, List<String> failures) {
        if (BuiltInRegistries.CREATIVE_MODE_TAB.getValueOrThrow(tab).getDisplayItems().stream().noneMatch(stack -> stack.is(item))) {
            failures.add(BuiltInRegistries.ITEM.getKey(item) + " is not in the creative tab " + tab.identifier());
        }
    }

    private static boolean isVanillaWood(BlockState state) {
        return VanillaWood.substitute(state) != state;
    }

    private static boolean isDofusWood(BlockState state) {
        return DofusWoodRegistry.WOODS.stream().anyMatch(wood -> wood.blocks.contains(state.getBlock()));
    }

    private static ServerPlayer player(MinecraftServer minecraft) {
        return minecraft.getPlayerList().getPlayers().getFirst();
    }
}
