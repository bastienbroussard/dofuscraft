package com.dofuscraft.workshop;

import com.dofuscraft.DofusCraft;
import com.mojang.serialization.Codec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import net.minecraft.core.Holder;
import net.minecraft.core.Registry;
import net.minecraft.core.RegistryAccess;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.resources.Identifier;
import net.minecraft.resources.ResourceKey;
import net.minecraft.util.ExtraCodecs;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.ItemStackTemplate;
import net.minecraft.world.item.crafting.Ingredient;
import net.minecraft.world.level.block.Block;

import java.util.Comparator;
import java.util.List;

/**
 * A recipe of a workshop (see WorkshopBlock): the ingredients it takes from the inventory of the player, in quantities,
 * and what it gives. Like in Dofus, a job makes its materials there, which the crafting table then assembles.
 * <p>
 * The recipes are a registry of the data packs, sent to the clients for the screen of the workshops: one file per recipe
 * in data/&lt;namespace&gt;/dofuscraft/workshop_recipe/, read when a world loads (not by /reload), like
 * <pre>
 * {
 *   "workshop": "dofuscraft:sewing_machine",
 *   "ingredients": [
 *     {"ingredient": "dofuscraft:gobball_war_chief_wool", "count": 2},
 *     {"ingredient": "#dofuscraft:chestnut_logs", "count": 2}
 *   ],
 *   "result": {"id": "dofuscraft:gobball_cloth", "count": 4}
 * }
 * </pre>
 */
public record WorkshopRecipe(Block workshop, List<Part> ingredients, ItemStackTemplate result) {
    public static final ResourceKey<Registry<WorkshopRecipe>> REGISTRY = ResourceKey.createRegistryKey(
            Identifier.fromNamespaceAndPath(DofusCraft.MOD_ID, "workshop_recipe"));
    /** As many ingredients as the screen shows. */
    public static final int MAX_INGREDIENTS = 8;

    public static final Codec<WorkshopRecipe> CODEC = RecordCodecBuilder.create(instance -> instance.group(
            BuiltInRegistries.BLOCK.byNameCodec().fieldOf("workshop").forGetter(WorkshopRecipe::workshop),
            Part.CODEC.listOf(1, MAX_INGREDIENTS).fieldOf("ingredients").forGetter(WorkshopRecipe::ingredients),
            ItemStackTemplate.CODEC.fieldOf("result").forGetter(WorkshopRecipe::result)
    ).apply(instance, WorkshopRecipe::new));

    /** An ingredient and how many of it a recipe takes. */
    public record Part(Ingredient ingredient, int count) {
        public static final Codec<Part> CODEC = RecordCodecBuilder.create(instance -> instance.group(
                Ingredient.CODEC.fieldOf("ingredient").forGetter(Part::ingredient),
                ExtraCodecs.POSITIVE_INT.optionalFieldOf("count", 1).forGetter(Part::count)
        ).apply(instance, Part::new));

        /** How many of the items match it. */
        public int countIn(List<ItemStack> items) {
            int count = 0;
            for (ItemStack stack : items) {
                if (!stack.isEmpty() && this.ingredient.test(stack)) {
                    count += stack.getCount();
                }
            }
            return count;
        }
    }

    /**
     * The recipes of a workshop, in the order of their ids: the same on the server and on the client, which select
     * them by their index.
     */
    public static List<WorkshopRecipe> of(RegistryAccess registries, Block workshop) {
        return registries.lookupOrThrow(REGISTRY).listElements()
                .sorted(Comparator.comparing(holder -> holder.key().identifier()))
                .map(Holder::value)
                .filter(recipe -> recipe.workshop() == workshop)
                .toList();
    }

    /** Whether the items hold all its ingredients. */
    public boolean canCraft(List<ItemStack> items) {
        return this.taken(items) != null;
    }

    /** Takes its ingredients out of the items (the inventory of a player), all of them or none. */
    public boolean takeFrom(List<ItemStack> items) {
        int[] taken = this.taken(items);
        if (taken == null) {
            return false;
        }
        for (int slot = 0; slot < taken.length; slot++) {
            if (taken[slot] > 0) {
                items.get(slot).shrink(taken[slot]);
            }
        }
        return true;
    }

    /** How many items each stack would give to the ingredients, null when some are missing. */
    private int[] taken(List<ItemStack> items) {
        // two ingredients may match the same items (an item and a tag holding it): each one only takes what the ones
        // before left
        int[] taken = new int[items.size()];
        for (Part part : this.ingredients) {
            int missing = part.count();
            for (int slot = 0; slot < items.size() && missing > 0; slot++) {
                ItemStack stack = items.get(slot);
                if (!stack.isEmpty() && part.ingredient().test(stack)) {
                    int take = Math.min(missing, stack.getCount() - taken[slot]);
                    taken[slot] += take;
                    missing -= take;
                }
            }
            if (missing > 0) {
                return null;
            }
        }
        return taken;
    }

    /** How many times the items can make it. */
    public int timesCraftable(List<ItemStack> items) {
        int times = Integer.MAX_VALUE;
        for (Part part : this.ingredients) {
            times = Math.min(times, part.countIn(items) / part.count());
        }
        return times;
    }
}
