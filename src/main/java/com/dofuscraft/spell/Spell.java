package com.dofuscraft.spell;

import com.dofuscraft.Characteristic;
import net.minecraft.core.component.DataComponents;
import net.minecraft.util.Mth;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.component.CustomData;
import org.jetbrains.annotations.Nullable;

import java.util.List;

/**
 * A spell of Dofus, with the values of its ranks from the data of Dofus 3: the rank of a spell item is its level
 * ("spell_level" in its custom data, 1 if it has none). Some also take points off their target for a while.
 */
public record Spell(Element element, List<Rank> ranks, @Nullable Removal removal) {
    private static final String LEVEL = "spell_level";
    /** A turn of Dofus, in ticks: the time the action points take to come back. */
    public static final int TURN_TICKS = ActionPoints.FILL_TICKS;

    /**
     * A rank: the level of character it needs, its cost, its damage (minimum and maximum, rolled), and on a critical
     * hit, which happens this many percent of the time (plus the Critical characteristic of the caster).
     */
    public record Rank(int level, int characterLevel, int actionPoints, int minDamage, int maxDamage, int minCriticalDamage,
                       int maxCriticalDamage, int criticalChance) {
    }

    /**
     * Action or movement points taken off the target, for this many ticks, as many on a critical hit: up to that many,
     * the target keeping some by its parry (see PointsRemoval).
     */
    public record Removal(Characteristic points, int amount, int ticks) {
    }

    public Spell(Element element, List<Rank> ranks) {
        this(element, ranks, null);
    }

    /** Flèche de Recul, Dofus 3 spell 32426: Air damage, pushes the target back. */
    public static final Spell RETREAT_ARROW = new Spell(Element.AIR, List.of(
            new Rank(1, 1, 3, 15, 17, 18, 20, 10),
            new Rank(2, 66, 3, 20, 22, 23, 26, 10),
            new Rank(3, 132, 3, 25, 28, 30, 34, 10)));
    /** Flèche Cinglante, Dofus 3 spell 32427: Air damage, takes 2 movement points off the target for a turn. */
    public static final Spell LASHING_ARROW = new Spell(Element.AIR, List.of(
            new Rank(1, 25, 2, 9, 11, 12, 14, 5),
            new Rank(2, 92, 2, 12, 14, 15, 18, 5),
            new Rank(3, 159, 2, 15, 18, 19, 23, 5)),
            new Removal(Characteristic.MOVEMENT_POINTS, 2, TURN_TICKS));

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

    // the white gobbly of Dofus 3 (Boufton Blanc, monster 134)
    /**
     * Bavouille, spell 249: slobber spat at a player, taking 2 of its action points off for a turn (3 on a critical
     * hit). No damage.
     */
    public static final Spell WHITE_GOBBLY_SLOBBER = mob(Element.NEUTRAL, 3, 0, 0, 0, 0, 10);
    /** Mâchouillage, spell 259. */
    public static final Spell WHITE_GOBBLY_BITE = mob(Element.AIR, 3, 19, 26, 28, 39, 10);

    // the black gobbly of Dofus 3 (Boufton Noir, monster 149)
    /** Crachouille, spell 250: the same slobber, taking 2 movement points off for a turn (3 on a critical hit). */
    public static final Spell BLACK_GOBBLY_SLOBBER = mob(Element.NEUTRAL, 3, 0, 0, 0, 0, 10);
    /** Mordillement, spell 29773. */
    public static final Spell BLACK_GOBBLY_BITE = mob(Element.WATER, 3, 19, 26, 28, 39, 10);

    // the black gobball of Dofus 3 (Bouftou Noir, monster 4822)
    /** Morsure Obscure, spell 29776. */
    public static final Spell BLACK_GOBBALL_BITE = mob(Element.NEUTRAL, 3, 16, 25, 26, 40, 10);
    /**
     * The rock it digs out and throws like the royal gobball, in place of its Grognement and its Haleine du Bouftou:
     * the damage of the Haleine (spell 8568: 4 PA, 14 to 19 Air, 22 to 30 on a critical hit), of Earth.
     */
    public static final Spell BLACK_GOBBALL_ROCK = mob(Element.EARTH, 4, 14, 19, 22, 30, 10);

    // the gobball war chief of Dofus 3 (Chef de Guerre Bouftou, monster 148)
    /** Morsure de Guerre, spell 8704. */
    public static final Spell GOBBALL_WAR_CHIEF_BITE = mob(Element.NEUTRAL, 3, 21, 30, 31, 45, 10);
    /** Its charge, in place of its leap, Fureur du Bouftou (spell 253: 4 PA, never critical), with its damage. */
    public static final Spell GOBBALL_WAR_CHIEF_CHARGE = mob(Element.EARTH, 4, 16, 25, 26, 40, 0);
    /**
     * Ralliement de Guerre, spell 29774: its allies charge, and the players next to it are slowed for a turn (-15 %
     * Fuite, -25 % on a critical hit). No damage.
     */
    public static final Spell GOBBALL_WAR_CHIEF_RALLY = mob(Element.NEUTRAL, 2, 0, 0, 0, 0, 10);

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
