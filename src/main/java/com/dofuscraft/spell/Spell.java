package com.dofuscraft.spell;

import net.minecraft.core.component.DataComponents;
import net.minecraft.util.Mth;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.component.CustomData;

import java.util.List;

/**
 * A spell of Dofus, with the values of its ranks from the data of Dofus 3: the rank of a spell item is its level
 * ("spell_level" in its custom data, 1 if it has none).
 */
public record Spell(Element element, List<Rank> ranks) {
    private static final String LEVEL = "spell_level";

    /**
     * A rank: the level of character it needs, its cost, its damage (minimum and maximum, rolled), and on a critical
     * hit, which happens this many percent of the time (plus the Critical characteristic of the caster).
     */
    public record Rank(int level, int characterLevel, int actionPoints, int minDamage, int maxDamage, int minCriticalDamage,
                       int maxCriticalDamage, int criticalChance) {
    }

    /** Flèche de Recul, Dofus 3 spell 32426: Air damage, pushes the target back. */
    public static final Spell RETREAT_ARROW = new Spell(Element.AIR, List.of(
            new Rank(1, 1, 3, 15, 17, 18, 20, 10),
            new Rank(2, 66, 3, 20, 22, 23, 26, 10),
            new Rank(3, 132, 3, 25, 28, 30, 34, 10)));

    public Rank rank(ItemStack stack) {
        CustomData data = stack.get(DataComponents.CUSTOM_DATA);
        int level = data != null ? data.copyTag().getIntOr(LEVEL, 1) : 1;
        return this.ranks.get(Mth.clamp(level, 1, this.ranks.size()) - 1);
    }
}
