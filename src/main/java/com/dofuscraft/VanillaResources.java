package com.dofuscraft;

import net.fabricmc.fabric.api.creativetab.v1.CreativeModeTabEvents;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;

import java.util.Set;

/**
 * The resources of Minecraft that Dofus does not have give way to those of Dofus, like its mobs and its woods:
 * <ul>
 * <li>The ores: coal, diamond, emerald, lapis, redstone, nether quartz and ancient debris no longer generate (their
 * placed features place nothing, tools/worldgen/vanilla_ores.py). Iron, copper and gold stay, being the Fer, Cuivre
 * and Or of Dofus. What these ores give, and what is made of it, stays in the creative inventory, but no longer comes
 * from anywhere in survival (coal is replaced by charcoal).</li>
 * <li>The fish: fishing no longer catches cod, salmon, tropical fish nor pufferfish
 * (data/minecraft/loot_table/gameplay/fishing/fish.json catches nothing, until the fish of Dofus), their mobs are
 * already gone (VanillaMobs).</li>
 * <li>Their blocks and items are out of the creative inventory (here).</li>
 * </ul>
 * The chunks generated before keep their ores.
 */
public final class VanillaResources {
    /** Out of the creative inventory: the ores and the fish of Minecraft that Dofus does not have. */
    public static final Set<Item> REMOVED = Set.of(
            Items.COAL_ORE, Items.DEEPSLATE_COAL_ORE,
            Items.DIAMOND_ORE, Items.DEEPSLATE_DIAMOND_ORE,
            Items.EMERALD_ORE, Items.DEEPSLATE_EMERALD_ORE,
            Items.LAPIS_ORE, Items.DEEPSLATE_LAPIS_ORE,
            Items.REDSTONE_ORE, Items.DEEPSLATE_REDSTONE_ORE,
            Items.NETHER_QUARTZ_ORE, Items.ANCIENT_DEBRIS,
            Items.COD, Items.COOKED_COD, Items.COD_BUCKET,
            Items.SALMON, Items.COOKED_SALMON, Items.SALMON_BUCKET,
            Items.TROPICAL_FISH, Items.TROPICAL_FISH_BUCKET,
            Items.PUFFERFISH, Items.PUFFERFISH_BUCKET);

    private VanillaResources() {
    }

    public static void register() {
        CreativeModeTabEvents.MODIFY_OUTPUT_ALL.register((tab, output) -> {
            output.getDisplayStacks().removeIf(VanillaResources::isRemoved);
            output.getSearchTabStacks().removeIf(VanillaResources::isRemoved);
        });
    }

    private static boolean isRemoved(ItemStack stack) {
        return REMOVED.contains(stack.getItem());
    }
}
