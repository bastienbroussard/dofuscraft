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

    // the spells of the mobs, a single rank each

    /** Morsure du Bouftou, Dofus 3 spell 202 (the gobball of Astrub). */
    public static final Spell GOBBALL_BITE = mob(Element.FIRE, 3, 21, 30, 31, 45, 10);

    // the royal gobball of the mod: its attacks are made up, as strong as the bite of the one of Dofus 3 (Morsure du
    // Bouftou Royal, spell 2927: 4 PA, 31 to 46 Fire, 46 to 69 on a critical hit)
    /** Its charge, horns first, seen coming for a second: as strong as its bite. */
    public static final Spell ROYAL_GOBBALL_CHARGE = mob(Element.EARTH, 4, 34, 50, 51, 75, 10);
    /** The clod of earth it digs out and throws, from afar: weaker. */
    public static final Spell ROYAL_GOBBALL_CLOD = mob(Element.EARTH, 3, 21, 32, 31, 48, 10);
    /** Its stomp, all around it: a bit weaker than its bite, for more points. */
    public static final Spell ROYAL_GOBBALL_STOMP = mob(Element.EARTH, 5, 26, 38, 39, 57, 10);
    /** The wave running along the ground from its stomp, to jump over: half of it, its points are those of the stomp. */
    public static final Spell ROYAL_GOBBALL_SHOCKWAVE = mob(Element.NEUTRAL, 0, 13, 19, 20, 28, 10);

    private static Spell mob(Element element, int actionPoints, int minDamage, int maxDamage, int minCriticalDamage,
                             int maxCriticalDamage, int criticalChance) {
        return new Spell(element, List.of(new Rank(1, 1, actionPoints, minDamage, maxDamage, minCriticalDamage, maxCriticalDamage,
                criticalChance)));
    }

    /** What its first rank costs: the one of the mobs. */
    public int actionPoints() {
        return this.ranks.getFirst().actionPoints();
    }

    public Rank rank(ItemStack stack) {
        CustomData data = stack.get(DataComponents.CUSTOM_DATA);
        int level = data != null ? data.copyTag().getIntOr(LEVEL, 1) : 1;
        return this.ranks.get(Mth.clamp(level, 1, this.ranks.size()) - 1);
    }
}
