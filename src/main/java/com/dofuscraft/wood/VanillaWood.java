package com.dofuscraft.wood;

import com.dofuscraft.registry.DofusWoodRegistry;
import net.fabricmc.fabric.api.creativetab.v1.CreativeModeTabEvents;
import net.fabricmc.fabric.api.loot.v3.LootTableEvents;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.resources.Identifier;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.properties.Property;

import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.Set;

/**
 * No wood of Minecraft, that of Dofus takes its place (DofusWoodRegistry): oak, birch, jungle, acacia, cherry,
 * mangrove, poplar and warped become ash; spruce, dark oak, pale oak and crimson become chestnut. Bamboo stays (it is
 * the Bambou of Dofus).
 * <ul>
 * <li>Its trees no longer generate: the tree features of Minecraft are those of Dofus (data/minecraft/worldgen/feature,
 * made by tools/blocks/woods.py).</li>
 * <li>Its blocks placed while a chunk generates (the houses of the villages, the mineshafts…) become those of Dofus,
 * with the same state (WorldGenRegionMixin). The chunks generated before keep theirs.</li>
 * <li>Its items dropped by a loot table (a block broken, a chest opened) become those of Dofus.</li>
 * <li>In the creative inventory, the ash takes the place of the oak, the chestnut that of the spruce, the others go.</li>
 * </ul>
 */
public final class VanillaWood {
    /** The woods of Minecraft, and the wood of Dofus each becomes. */
    private static final Map<String, DofusWood> BECOMES = new HashMap<>();
    /** The woods of Minecraft whose place the woods of Dofus take in the creative inventory. */
    private static final Set<String> SHOWN = Set.of("oak", "spruce");

    private static final Map<Block, Block> BLOCKS = new HashMap<>();
    private static final Map<Item, Item> ITEMS = new HashMap<>();
    private static final Map<Item, Item> SHOWN_ITEMS = new HashMap<>();

    private VanillaWood() {
    }

    public static void register() {
        for (String wood : List.of("oak", "birch", "jungle", "acacia", "cherry", "mangrove", "poplar", "warped")) {
            BECOMES.put(wood, DofusWoodRegistry.ASH);
        }
        for (String wood : List.of("spruce", "dark_oak", "pale_oak", "crimson")) {
            BECOMES.put(wood, DofusWoodRegistry.CHESTNUT);
        }

        // each block and item of a wood of Dofus, as named for each wood of Minecraft
        BECOMES.forEach((wood, dofusWood) -> {
            for (Block block : dofusWood.blocks) {
                String path = BuiltInRegistries.BLOCK.getKey(block).getPath();
                BuiltInRegistries.BLOCK.getOptional(vanillaId(path, dofusWood, wood))
                        .ifPresent(vanilla -> BLOCKS.put(vanilla, block));
            }
            for (Item item : dofusWood.items) {
                String path = BuiltInRegistries.ITEM.getKey(item).getPath();
                BuiltInRegistries.ITEM.getOptional(vanillaId(path, dofusWood, wood)).ifPresent(vanilla -> {
                    ITEMS.put(vanilla, item);
                    if (SHOWN.contains(wood)) {
                        SHOWN_ITEMS.put(vanilla, item);
                    }
                });
            }
        });
        // those named otherwise
        DofusWood ash = DofusWoodRegistry.ASH;
        for (String leaves : List.of("red_poplar_leaves", "orange_poplar_leaves", "yellow_poplar_leaves",
                "azalea_leaves", "flowering_azalea_leaves")) {
            substitute(leaves, ash.leaves);
        }
        substitute("mangrove_propagule", ash.sapling);
        substitute("potted_mangrove_propagule", ash.pottedSapling);

        CreativeModeTabEvents.MODIFY_OUTPUT_ALL.register((tab, output) -> {
            replace(output.getDisplayStacks());
            replace(output.getSearchTabStacks());
        });
        LootTableEvents.MODIFY_DROPS.register((table, context, drops) -> drops.replaceAll(stack -> {
            Item dofus = ITEMS.get(stack.getItem());
            return dofus == null ? stack : stack.transmuteCopy(dofus, stack.getCount());
        }));
    }

    /** The block of Dofus that a block of Minecraft becomes, with the same state; any other block as it is. */
    public static BlockState substitute(BlockState state) {
        Block dofus = BLOCKS.get(state.getBlock());
        if (dofus == null) {
            return state;
        }
        BlockState substitute = dofus.defaultBlockState();
        for (Property<?> property : state.getProperties()) {
            substitute = copyValue(state, substitute, property);
        }
        return substitute;
    }

    /** The item of Dofus that an item of Minecraft becomes, or null if it is not of a wood of Minecraft. */
    public static Item substitute(Item item) {
        return ITEMS.get(item);
    }

    // the id of the block or item of Minecraft named path in a wood of Dofus: ash_log is oak_log, crimson_stem…
    private static Identifier vanillaId(String path, DofusWood dofusWood, String wood) {
        String vanilla = ("_" + path).replace("_" + dofusWood.name + "_", "_" + wood + "_").substring(1);
        if (wood.equals("crimson") || wood.equals("warped")) {
            vanilla = vanilla.replaceAll("_log$", "_stem").replaceAll("_wood$", "_hyphae");
        }
        return Identifier.withDefaultNamespace(vanilla);
    }

    private static void substitute(String vanillaName, Block dofus) {
        Identifier id = Identifier.withDefaultNamespace(vanillaName);
        BLOCKS.put(BuiltInRegistries.BLOCK.getValue(id), dofus);
        BuiltInRegistries.ITEM.getOptional(id).ifPresent(item -> ITEMS.put(item, dofus.asItem()));
    }

    private static void replace(List<ItemStack> stacks) {
        stacks.replaceAll(stack -> {
            Item dofus = SHOWN_ITEMS.get(stack.getItem());
            return dofus == null ? stack : new ItemStack(dofus, stack.getCount());
        });
        stacks.removeIf(stack -> ITEMS.containsKey(stack.getItem()));
    }

    private static <T extends Comparable<T>> BlockState copyValue(BlockState from, BlockState to, Property<T> property) {
        return to.hasProperty(property) ? to.setValue(property, from.getValue(property)) : to;
    }
}
