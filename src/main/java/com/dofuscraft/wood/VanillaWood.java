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

import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;

/**
 * No wood of Minecraft, that of Dofus takes its place (DofusWoodRegistry), each wood of Minecraft becoming the wood of
 * Dofus most like it: oak → ash, birch → chestnut, spruce → pine, dark oak → oak (Chêne), jungle → bombu, acacia →
 * oliviolet, cherry and crimson → cherry (Merisier), mangrove → mahaquany, pale oak → ebony, poplar → maple, warped →
 * yew. Bamboo stays (it is the Bambou of Dofus), the dark and holy bamboos of Dofus (DofusBamboo) besides.
 * <ul>
 * <li>Its trees no longer generate: the tree features of Minecraft are those of Dofus (data/minecraft/worldgen/feature,
 * made by tools/blocks/woods.py).</li>
 * <li>Its blocks placed while a chunk generates (the houses of the villages, the mineshafts…) become those of Dofus,
 * with the same state (WorldGenRegionMixin), as in the templates placed (StructureTemplateMixin). The chunks generated
 * before keep theirs.</li>
 * <li>Its items dropped by a loot table (a block broken, a chest opened) become those of Dofus.</li>
 * <li>In the creative inventory, the woods of Dofus take the place of the oak, one after the other in the order of
 * their level; the other woods of Minecraft go. Each item of the bamboo is followed by those of the bamboos of
 * Dofus.</li>
 * </ul>
 */
public final class VanillaWood {
    /** The woods of Minecraft, and the wood of Dofus each becomes. */
    private static final Map<String, DofusWood> BECOMES = new HashMap<>();

    private static final Map<Block, Block> BLOCKS = new HashMap<>();
    private static final Map<Item, Item> ITEMS = new HashMap<>();
    /**
     * The items shown in the creative inventory in place of others: each item of the oak, the same item of every wood
     * of Dofus in their order; each item of the bamboo, itself then the same item of the bamboos of Dofus.
     */
    private static final Map<Item, List<Item>> SHOWN_ITEMS = new HashMap<>();

    private VanillaWood() {
    }

    public static void register() {
        BECOMES.put("oak", DofusWoodRegistry.ASH);
        BECOMES.put("birch", DofusWoodRegistry.CHESTNUT);
        BECOMES.put("spruce", DofusWoodRegistry.PINE);
        BECOMES.put("dark_oak", DofusWoodRegistry.OAK);
        BECOMES.put("jungle", DofusWoodRegistry.BOMBU);
        BECOMES.put("acacia", DofusWoodRegistry.OLIVIOLET);
        BECOMES.put("cherry", DofusWoodRegistry.CHERRY);
        BECOMES.put("crimson", DofusWoodRegistry.CHERRY);
        BECOMES.put("mangrove", DofusWoodRegistry.MAHAQUANY);
        BECOMES.put("pale_oak", DofusWoodRegistry.EBONY);
        BECOMES.put("poplar", DofusWoodRegistry.MAPLE);
        BECOMES.put("warped", DofusWoodRegistry.YEW);

        // each block and item of a wood of Dofus, as named for each wood of Minecraft
        BECOMES.forEach((wood, dofusWood) -> {
            for (Block block : dofusWood.blocks) {
                String path = BuiltInRegistries.BLOCK.getKey(block).getPath();
                BuiltInRegistries.BLOCK.getOptional(vanillaId(path, dofusWood, wood))
                        .ifPresent(vanilla -> BLOCKS.put(vanilla, block));
            }
            for (Item item : dofusWood.items) {
                String path = BuiltInRegistries.ITEM.getKey(item).getPath();
                BuiltInRegistries.ITEM.getOptional(vanillaId(path, dofusWood, wood))
                        .ifPresent(vanilla -> ITEMS.put(vanilla, item));
            }
        });
        for (DofusWood dofusWood : DofusWoodRegistry.WOODS) {
            for (Item item : dofusWood.items) {
                String path = BuiltInRegistries.ITEM.getKey(item).getPath();
                BuiltInRegistries.ITEM.getOptional(vanillaId(path, dofusWood, "oak"))
                        .ifPresent(oak -> SHOWN_ITEMS.computeIfAbsent(oak, key -> new ArrayList<>()).add(item));
            }
        }
        for (DofusBamboo bamboo : DofusWoodRegistry.BAMBOOS) {
            for (Item item : bamboo.items) {
                String path = BuiltInRegistries.ITEM.getKey(item).getPath().replace(bamboo.name, "bamboo");
                BuiltInRegistries.ITEM.getOptional(Identifier.withDefaultNamespace(path)).ifPresent(vanilla ->
                        SHOWN_ITEMS.computeIfAbsent(vanilla, key -> new ArrayList<>(List.of(vanilla))).add(item));
            }
        }
        // those named otherwise
        for (String leaves : List.of("red_poplar_leaves", "orange_poplar_leaves", "yellow_poplar_leaves")) {
            substitute(leaves, DofusWoodRegistry.MAPLE.leaves);
        }
        // the azalea tree (over the lush caves) is a hornbeam
        for (String leaves : List.of("azalea_leaves", "flowering_azalea_leaves")) {
            substitute(leaves, DofusWoodRegistry.HORNBEAM.leaves);
        }
        substitute("mangrove_propagule", DofusWoodRegistry.MAHAQUANY.sapling);
        substitute("potted_mangrove_propagule", DofusWoodRegistry.MAHAQUANY.pottedSapling);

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

    /**
     * Each run of items of the oak in a creative tab becomes the same run for every wood of Dofus, one wood after the
     * other (in the building blocks, all the ash then all the chestnut…; in the natural blocks, which list the logs of
     * all the woods together, the log of each wood), each run of the bamboo the same for the bamboo then each bamboo of
     * Dofus; the items of the other woods of Minecraft go.
     */
    private static void replace(List<ItemStack> stacks) {
        List<ItemStack> shown = new ArrayList<>();
        int i = 0;
        while (i < stacks.size()) {
            if (!SHOWN_ITEMS.containsKey(stacks.get(i).getItem())) {
                shown.add(stacks.get(i++));
                continue;
            }
            int end = i;
            while (end < stacks.size() && SHOWN_ITEMS.containsKey(stacks.get(end).getItem())) {
                end++;
            }
            List<ItemStack> run = stacks.subList(i, end);
            int woods = run.stream().mapToInt(stack -> SHOWN_ITEMS.get(stack.getItem()).size()).max().orElse(0);
            for (int wood = 0; wood < woods; wood++) {
                for (ItemStack stack : run) {
                    List<Item> items = SHOWN_ITEMS.get(stack.getItem());
                    if (wood < items.size()) {
                        shown.add(new ItemStack(items.get(wood), stack.getCount()));
                    }
                }
            }
            i = end;
        }
        shown.removeIf(stack -> ITEMS.containsKey(stack.getItem()));
        stacks.clear();
        stacks.addAll(shown);
    }

    private static <T extends Comparable<T>> BlockState copyValue(BlockState from, BlockState to, Property<T> property) {
        return to.hasProperty(property) ? to.setValue(property, from.getValue(property)) : to;
    }
}
