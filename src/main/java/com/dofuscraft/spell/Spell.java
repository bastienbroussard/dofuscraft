package com.dofuscraft.spell;

import com.dofuscraft.Characteristic;
import net.minecraft.core.component.DataComponents;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.component.CustomData;
import org.jetbrains.annotations.Nullable;

import java.util.List;

/**
 * A spell of Dofus, with the values of its ranks from the data of Dofus 3: the rank of a spell item is its level
 * ("spell_level" in its custom data, 1 if it has none). Some also take points off their target for a while. The spells
 * of the players have their range; the mobs know their own.
 */
public record Spell(Element element, List<Rank> ranks, @Nullable Removal removal, @Nullable Range range) {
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

    /**
     * How far it is cast, in cells (PO, see Cells): its longest range by rank. The Portée of its caster changes it if it is
     * modifiable, never below a cell.
     */
    public record Range(int min, List<Integer> max, boolean modifiable) {
        public int max(Rank rank, @Nullable LivingEntity caster) {
            int max = this.max.get(Mth.clamp(rank.level(), 1, this.max.size()) - 1);
            return this.modifiable && caster != null ? Math.max(Math.max(this.min, 1), max + Characteristic.RANGE.getValue(caster)) : max;
        }
    }

    public Spell(Element element, List<Rank> ranks) {
        this(element, ranks, null);
    }

    public Spell(Element element, List<Rank> ranks, @Nullable Removal removal) {
        this(element, ranks, removal, null);
    }

    /** With a range of Dofus the Portée of its caster changes: from that many cells, to that many at each rank. */
    private Spell range(int min, Integer... max) {
        return new Spell(this.element, this.ranks, this.removal, new Range(min, List.of(max), true));
    }

    /** With a range the Portée doesn't change. */
    private Spell fixedRange(int min, Integer... max) {
        return new Spell(this.element, this.ranks, this.removal, new Range(min, List.of(max), false));
    }

    /** How far a caster casts a rank of it, in blocks at his normal size (see Cells). */
    public double reach(Rank rank, @Nullable LivingEntity caster) {
        return this.range != null ? Cells.range(this.range.max(rank, caster)) : 0;
    }

    /** Flèche de Recul, Dofus 3 spell 32426: Air damage, pushes the target back. */
    public static final Spell RETREAT_ARROW = new Spell(Element.AIR, List.of(
            new Rank(1, 1, 3, 15, 17, 18, 20, 10),
            new Rank(2, 66, 3, 20, 22, 23, 26, 10),
            new Rank(3, 132, 3, 25, 28, 30, 34, 10))).range(1, 6, 7, 8);
    /** Flèche Cinglante, Dofus 3 spell 32427: Air damage, takes 2 movement points off the target for a turn. */
    public static final Spell LASHING_ARROW = new Spell(Element.AIR, List.of(
            new Rank(1, 25, 2, 9, 11, 12, 14, 5),
            new Rank(2, 92, 2, 12, 14, 15, 18, 5),
            new Rank(3, 159, 2, 15, 18, 19, 23, 5)),
            new Removal(Characteristic.MOVEMENT_POINTS, 2, TURN_TICKS)).range(1, 6, 7, 8);

    // the Earth Iop of the first levels, struck with his sword (see IopSpells)
    /** Pression, Dofus 3 spell 13106: Earth damage, and Érosion for 2 turns. */
    public static final Spell PRESSURE = new Spell(Element.EARTH, List.of(
            new Rank(1, 1, 3, 16, 18, 19, 21, 10),
            new Rank(2, 66, 3, 20, 23, 24, 28, 10),
            new Rank(3, 132, 3, 26, 30, 31, 36, 10))).fixedRange(1, 4);
    /** Concentration, Dofus 3 spell 13123: Earth damage at contact (more on the summons in Dofus: not here). */
    public static final Spell CONCENTRATION = new Spell(Element.EARTH, List.of(
            new Rank(1, 15, 2, 13, 15, 16, 19, 5),
            new Rank(2, 82, 2, 16, 19, 20, 24, 5),
            new Rank(3, 149, 2, 20, 24, 25, 30, 5))).fixedRange(1, 1);
    /** Bond, Dofus 3 spell 13107: the Iop leaps, the enemies where he lands take more damage. No damage. */
    public static final Spell JUMP = new Spell(Element.NEUTRAL, List.of(
            new Rank(1, 10, 4, 0, 0, 0, 0, 0),
            new Rank(2, 77, 4, 0, 0, 0, 0, 0),
            new Rank(3, 144, 4, 0, 0, 0, 0, 0))).fixedRange(1, 4, 4, 5);

    // the Fire Rogue of the first levels, with his bombs (see RogueSpells)
    /**
     * Explobombe, Dofus 3 spell 13444: throws a bomb (monster 3112) where the Rogue looks. Its damage is the one of the
     * explosion of the bomb (Explosion Roublarde, spells 13455 to 13457: Fire, 2 cells around it, never critical).
     */
    public static final Spell EXPLOBOMB = new Spell(Element.FIRE, List.of(
            new Rank(1, 1, 2, 9, 10, 9, 10, 0),
            new Rank(2, 66, 2, 13, 14, 13, 14, 0),
            new Rank(3, 132, 2, 17, 19, 17, 19, 0))).fixedRange(1, 6);
    /** Mur de Feu, Dofus 3 spell 13458: the fire between two bombs in a line, when an enemy is pushed into it. */
    public static final Spell FIRE_WALL = new Spell(Element.FIRE, List.of(
            new Rank(1, 1, 0, 21, 24, 21, 24, 0),
            new Rank(2, 66, 0, 24, 27, 24, 27, 0),
            new Rank(3, 132, 0, 30, 33, 30, 33, 0)));
    /** The same, weaker, when an enemy walks or stands in it: its damage outside the turn of the Rogue in Dofus. */
    public static final Spell FIRE_WALL_CROSSED = new Spell(Element.FIRE, List.of(
            new Rank(1, 1, 0, 11, 12, 11, 12, 0),
            new Rank(2, 66, 0, 12, 14, 12, 14, 0),
            new Rank(3, 132, 0, 15, 17, 15, 17, 0)));
    /** Détonateur, Dofus 3 spell 13432: a bomb of the Rogue gets 1 Combo and explodes; its action point given back. */
    public static final Spell DETONATOR = new Spell(Element.NEUTRAL, List.of(
            new Rank(1, 5, 1, 0, 0, 0, 0, 0),
            new Rank(2, 72, 1, 0, 0, 0, 0, 0),
            new Rank(3, 139, 1, 0, 0, 0, 0, 0))).range(1, 6, 7, 8);
    /** Pulsar, Dofus 3 spell 13442: Fire damage around the spot shot at, and pushes all there 2 cells away from it. */
    public static final Spell PULSAR = new Spell(Element.FIRE, List.of(
            new Rank(1, 10, 3, 17, 19, 20, 22, 15),
            new Rank(2, 77, 3, 22, 24, 26, 28, 15),
            new Rank(3, 144, 3, 27, 29, 32, 35, 15))).fixedRange(0, 4, 5, 6);
    /** Botte, Dofus 3 spell 13434: a shield on the bombs, and pushes in a cross, the bombs further. No damage. */
    public static final Spell KICK = new Spell(Element.NEUTRAL, List.of(
            new Rank(1, 20, 2, 0, 0, 0, 0, 0),
            new Rank(2, 87, 2, 0, 0, 0, 0, 0),
            new Rank(3, 154, 2, 0, 0, 0, 0, 0))).range(0, 6, 7, 8);

    // the Water Xélor of the first levels, with the hand of his clock (see XelorSpells)
    /** Gelure, Dofus 3 spell 13245: Water damage, and sends its target back where it was. */
    public static final Spell FROSTBITE = new Spell(Element.WATER, List.of(
            new Rank(1, 1, 2, 6, 8, 9, 11, 5),
            new Rank(2, 67, 2, 8, 10, 11, 13, 5),
            new Rank(3, 133, 2, 10, 12, 13, 15, 5))).range(1, 4, 5, 6);
    /** Ralentissement, Dofus 3 spell 13242: Water damage, takes an action point off for a turn, steals it from a Téléfrag. */
    public static final Spell SLOW_DOWN = new Spell(Element.WATER, List.of(
            new Rank(1, 35, 2, 9, 11, 12, 14, 5),
            new Rank(2, 102, 2, 12, 14, 15, 17, 5),
            new Rank(3, 169, 2, 15, 17, 18, 20, 5)),
            new Removal(Characteristic.ACTION_POINTS, 1, TURN_TICKS)).range(1, 4, 5, 6);
    /** Pétrification, Dofus 3 spell 13290: Water damage, takes 2 action points off for a turn, uses up the Téléfrag. */
    public static final Spell PETRIFICATION = new Spell(Element.WATER, List.of(
            new Rank(1, 70, 4, 21, 23, 25, 28, 15),
            new Rank(2, 137, 4, 27, 30, 32, 36, 15)),
            new Removal(Characteristic.ACTION_POINTS, 2, TURN_TICKS)).range(1, 5, 6);
    /** Téléportation, Dofus 3 spell 13249: the Xélor goes to the other side of its target. No damage. */
    public static final Spell TELEPORTATION = new Spell(Element.NEUTRAL, List.of(
            new Rank(1, 10, 2, 0, 0, 0, 0, 0),
            new Rank(2, 77, 2, 0, 0, 0, 0, 0),
            new Rank(3, 144, 2, 0, 0, 0, 0, 0))).fixedRange(1, 3, 4, 5);

    // the spells of the mobs, a single rank each

    // the piwis of Dofus 3 (Pious, monsters 489 to 493 and 236, level 11 to 15): Picore, spell 626, a peck at contact,
    // of an element of its own in each color, not always the one it resists. Their Crachat de Coque (spell 4195) is
    // left out.
    /** Picore of the red piwi. */
    public static final Spell RED_PIWI_PECK = mob(Element.FIRE, 2, 16, 20, 22, 30, 20);
    /** Picore of the blue piwi: of Earth, though it resists Water. */
    public static final Spell BLUE_PIWI_PECK = mob(Element.EARTH, 2, 16, 20, 22, 30, 20);
    /** Picore of the purple piwi: of Water only, though it resists Fire and Water. */
    public static final Spell PURPLE_PIWI_PECK = mob(Element.WATER, 2, 16, 20, 22, 30, 20);
    /** Picore of the pink piwi: of Earth and of Air (PINK_PIWI_PECK_AIR), half each, in one hit. */
    public static final Spell PINK_PIWI_PECK = mob(Element.EARTH, 2, 8, 10, 11, 15, 20);
    /** Its line of Air, costing nothing more (see SpellDamage#cast with several lines). */
    public static final Spell PINK_PIWI_PECK_AIR = mob(Element.AIR, 0, 8, 10, 11, 15, 20);
    /** Picore of the yellow piwi. */
    public static final Spell YELLOW_PIWI_PECK = mob(Element.AIR, 2, 16, 20, 22, 30, 20);
    /** Picore of the green piwi: of Water and of Fire (GREEN_PIWI_PECK_FIRE), half each, in one hit, though it resists Earth. */
    public static final Spell GREEN_PIWI_PECK = mob(Element.WATER, 2, 8, 10, 11, 15, 20);
    /** Its line of Fire, costing nothing more. */
    public static final Spell GREEN_PIWI_PECK_FIRE = mob(Element.FIRE, 0, 8, 10, 11, 15, 20);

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

    // the snappers of Dofus 3 (Pichons, monsters 920 to 924, level 16 to 20): an attack each, and a spell around them
    // weakening the players in an element and strengthening their allies (see DofusEffectRegistry), every 3 turns
    /** Sable Brûlant, spell 10211 (the brown snapper): burning sand, its damage again while its target burns (see Poisons). */
    public static final Spell BROWN_SNAPPER_BURNING_SAND = mob(Element.FIRE, 3, 13, 16, 19, 24, 10);
    /**
     * Sel Marin, spell 10212: -50 Intelligence (-75 on a critical hit) to the players around it for 2 turns, and its
     * allies healed by this much (once: not again a turn later as in Dofus).
     */
    public static final Spell BROWN_SNAPPER_SEA_SALT = mob(Element.FIRE, 3, 9, 12, 13, 18, 10);
    /**
     * Vaguelette, spell 4276 (the blue snapper): water running along the ground to its target, bursting out on it and
     * the cells on its sides, taking a movement point off for a turn (the target keeps it by its parry).
     */
    public static final Spell BLUE_SNAPPER_WAVELET = new Spell(Element.WATER, List.of(new Rank(1, 1, 3, 15, 18, 22, 27, 10)),
            new Removal(Characteristic.MOVEMENT_POINTS, 1, TURN_TICKS));
    /** Résistivité, spell 10210: -50 Chance (-75) to the players around it, +10 % resistances (+15 %) to its allies. */
    public static final Spell BLUE_SNAPPER_RESISTIVITY = mob(Element.WATER, 3, 0, 0, 0, 0, 10);
    /** Bouffée d'Air, spell 10208 (the white snapper): -10 movement points parry (-15) for 2 turns. */
    public static final Spell WHITE_SNAPPER_PUFF = mob(Element.AIR, 3, 17, 22, 25, 33, 10);
    /**
     * Nage Terrestre, spell 10209: -50 Agility (-75) to the players around it, its allies a movement point faster
     * (+5 Fuite and Tacle in Dofus), for 2 turns. It swims under the sand to its target and comes out next to it.
     */
    public static final Spell WHITE_SNAPPER_EARTHLY_SWIM = mob(Element.AIR, 3, 0, 0, 0, 0, 10);
    /** Reflux, spell 979 (the green snapper): its lure, pushing back. */
    public static final Spell GREEN_SNAPPER_REPULSION = mob(Element.EARTH, 3, 17, 22, 25, 33, 10);
    /** Onde Enrageante, spell 10213: -50 Strength (-75) to the players around it, +50 Power (+75) to its allies. */
    public static final Spell GREEN_SNAPPER_INFURIATING_WAVE = mob(Element.EARTH, 3, 0, 0, 0, 0, 10);
    /**
     * Blag, spell 10206 (the kloon snapper): a joke hitting three times, of Earth, then of Air at the start of the turn
     * of its target and of Fire at its end: a second and three seconds later.
     */
    public static final Spell KLOON_SNAPPER_JOKE = mob(Element.EARTH, 3, 7, 10, 10, 15, 10);

    // Mob l'Éponge (monster 928, level 20), the boss of the snappers: its three spells of Dofus, and Essorage, made up
    /**
     * Dégraissage, spell 990: its spade slammed on the ground in front of it, soapy water running along a line of 8
     * blocks, stealing life (it heals by half of the damage). Its -2 range for a turn is left out: no range here.
     */
    public static final Spell SPONGE_MOB_DEGREASING = mob(Element.WATER, 4, 15, 20, 22, 30, 10);
    /** Rinçage, spell 991: the effects of the players around it 2 turns shorter. Never a critical hit. */
    public static final Spell SPONGE_MOB_RINSE = mob(Element.WATER, 4, 0, 0, 0, 0, 0);
    /** Régénération Spontanée, spell 992: heals its allies around it, itself included. */
    public static final Spell SPONGE_MOB_REGENERATION = mob(Element.FIRE, 1, 51, 75, 101, 150, 10);
    /**
     * Essorage, not in Dofus: soaked with water, it wrings itself out, soapy foam flooding all around it. The players
     * in the water are spared; the others are hit and soaped (see DofusEffectRegistry#SOAPED). Costs nothing: it comes
     * every few turns.
     */
    public static final Spell SPONGE_MOB_WRING_OUT = mob(Element.WATER, 0, 30, 40, 45, 60, 10);

    // the plants of the fields of Dofus 3 (monsters 48, 78, 79, 4820 and 4821, level 16 to 20): two spells each
    /** Racine Pivotante, spell 10216 (the wild sunflower): a root bursting out of the ground under its target. */
    public static final Spell WILD_SUNFLOWER_PIVOTING_ROOT = mob(Element.EARTH, 3, 13, 18, 19, 27, 10);
    /**
     * Poison Sauvage, spell 5322: for 3 turns (4 on a critical hit), its target takes 1 Fire damage for each action
     * point it spends, with the characteristics of the sunflower (see DofusEffectRegistry#WILD_POISON).
     */
    public static final Spell WILD_SUNFLOWER_WILD_POISON = mob(Element.FIRE, 3, 1, 1, 1, 1, 10);
    /** Rose Épineuse, spell 10215 (the demonic rose): its thorny claws, -1 action point and -1 movement point for a turn. */
    public static final Spell DEMONIC_ROSE_SPINY_ROSE = new Spell(Element.WATER, List.of(new Rank(1, 1, 4, 11, 14, 16, 21, 10)),
            new Removal(Characteristic.ACTION_POINTS, 1, TURN_TICKS));
    /** The movement point Rose Épineuse takes off too. */
    public static final Removal DEMONIC_ROSE_SPINY_ROSE_MP = new Removal(Characteristic.MOVEMENT_POINTS, 1, TURN_TICKS);
    /**
     * Pétale Empoisonné, spell 10214: a poisoned petal, 10 Earth damage (15) at the start of the next 3 turns of its
     * target: here all three dealt little by little over 6 seconds (see DofusEffectRegistry#POISONED_PETAL).
     */
    public static final Spell DEMONIC_ROSE_POISONED_PETAL = mob(Element.EARTH, 4, 10, 10, 15, 15, 10);
    /** Herbe Sauvage, spell 4257 (the evil dandelion): its seeds, -2 movement points (-3) for a turn. */
    public static final Spell EVIL_DANDELION_SAVAGE_GRASS = new Spell(Element.FIRE, List.of(new Rank(1, 1, 3, 21, 30, 31, 45, 10)),
            new Removal(Characteristic.MOVEMENT_POINTS, 2, TURN_TICKS));
    /** Zizou, spell 8705: a headbutt. */
    public static final Spell EVIL_DANDELION_ZIZOU = mob(Element.EARTH, 4, 11, 20, 16, 30, 10);
    /** Protection des Champs, spell 8563 (the scarecro): pulls its target 3 cells towards it. */
    public static final Spell SCARECRO_FIELD_PROTECTION = mob(Element.AIR, 3, 13, 16, 19, 24, 10);
    /** Fuyez ! Pauvres fous !, spell 8564: all around it, -40 Power (-60) for a turn. */
    public static final Spell SCARECRO_FLEE = mob(Element.WATER, 3, 15, 20, 22, 30, 10);
    /** Désherbant, spell 8565 (the country guardian): weed killer splashing around its target, stealing life. */
    public static final Spell COUNTRY_GUARDIAN_WEED_KILLER = mob(Element.FIRE, 3, 11, 14, 16, 21, 10);
    /** Engrais, spell 8566: its allies around it healed, +50 Power (+75) for a turn. */
    public static final Spell COUNTRY_GUARDIAN_FERTILISER = mob(Element.FIRE, 3, 9, 12, 13, 18, 10);

    // the Tournesol Affamé (monster 799, level 20), their boss
    /** Goinfrage, spell 792: a bite stealing life, the sunflower doing 10 more damage for 2 turns (15). */
    public static final Spell FAMISHED_SUNFLOWER_PIGGERY = mob(Element.WATER, 4, 17, 30, 25, 45, 10);
    // its brambles, not in Dofus (see BrambleBlock): sprouting first, they burst out of the ground a moment later, then
    // stay a few seconds, their thorns pricking the players walking into them
    /** Roncier: brambles bursting out of the ground all around its target. */
    public static final Spell FAMISHED_SUNFLOWER_BRAMBLE_PATCH = mob(Element.EARTH, 3, 14, 19, 21, 28, 10);
    /** Haie d'Épines: a line of brambles bursting out of the ground from it to its target and beyond. */
    public static final Spell FAMISHED_SUNFLOWER_THORN_HEDGE = mob(Element.EARTH, 3, 16, 22, 24, 32, 10);
    /** Étoile de Ronces: charged a while, 8 lines of brambles bursting out all around it. */
    public static final Spell FAMISHED_SUNFLOWER_BRAMBLE_STAR = mob(Element.EARTH, 5, 24, 32, 34, 44, 10);
    /** Tournoiement: it spins, brambles and petals all around it, throwing back the players at its feet. */
    public static final Spell FAMISHED_SUNFLOWER_WHIRL = mob(Element.AIR, 3, 18, 24, 26, 34, 10);
    /** Épines: the thorns of its brambles, on a player walking into them. Costs nothing. */
    public static final Spell FAMISHED_SUNFLOWER_THORNS = mob(Element.EARTH, 0, 7, 10, 10, 14, 10);

    // the Vilinsekts of the Cache de Kankreblath (monsters 3939 to 3944, level 32 to 40), tiny (see Miniature): their
    // ranges and zones in cells at their size, see VilinsektEntity
    /** Tir de Cure-dent, spell 5271 (the roarcher): a toothpick shot with its paperclip bow, from 3 to 6 cells. */
    public static final Spell ROARCHER_TOOTHPICK_SHOT = mob(Element.FIRE, 3, 13, 18, 17, 25, 10);
    /** Coup de Cure-dent, spell 5272: a toothpick stabbed in melee. */
    public static final Spell ROARCHER_TOOTHPICK_WHACK = mob(Element.FIRE, 5, 23, 28, 34, 42, 15);
    /** Souffle Brûlant, spell 5273 (the pyrasite): the flame of its match blown on 2 cells in front of it. */
    public static final Spell PYRASITE_BURNING_BLOW = mob(Element.FIRE, 4, 27, 38, 40, 57, 10);
    /**
     * Its burn, at the start of the next 2 turns of the players it hit, here all along them (see
     * DofusEffectRegistry#BURN). Costs nothing.
     */
    public static final Spell PYRASITE_BURN = mob(Element.FIRE, 0, 11, 18, 16, 27, 10);
    /** Cri de l'Insecte Ardent, spell 5274: its allies around it +2 movement points (+3) and +50 Power (+75) for a turn. */
    public static final Spell PYRASITE_INSECT_CRY = mob(Element.FIRE, 2, 0, 0, 0, 0, 10);
    /** Mini Empalement, spell 5275 (the crooket): its pencil thrust through 2 cells in a line. */
    public static final Spell CROOKET_MINI_IMPALEMENT = mob(Element.EARTH, 4, 35, 40, 52, 60, 20);
    /** Coup de Boutonclier, spell 5276: its button shield, pushing back 1 cell, -2 action points for a turn. */
    public static final Spell CROOKET_BUTTONSHIELD_BLOW = new Spell(Element.FIRE, List.of(new Rank(1, 1, 2, 13, 24, 19, 36, 10)),
            new Removal(Characteristic.ACTION_POINTS, 2, TURN_TICKS));
    /** Frappe Circulaire, spell 5277 (the sacarid): its fists slammed on the ground, all around it on 2 cells. */
    public static final Spell SACARID_ROUNDHOUSE = mob(Element.EARTH, 4, 31, 44, 41, 61, 10);
    /** Invocation de Poupoussière, spell 5278: a dustmight, 1 to 3 cells away. */
    public static final Spell SACARID_SUMMON_DUSTMIGHT = mob(Element.NEUTRAL, 2, 0, 0, 0, 0, 0);
    /** Nuage de Poupoussière, spell 5279 (the dustmight): its dust all around it, -1 range for a turn. */
    public static final Spell DUSTMIGHT_CLOUD = mob(Element.NEUTRAL, 2, 12, 15, 19, 22, 10);
    /**
     * Attrape Coton-tige, spell 5281 (the gluwax): its cotton bud pulling its target 3 cells, -10 movement points parry
     * (-15). No damage, unlike Dofus (25 to 30 Earth, 37 to 45): its Coup de Coton-tige does it.
     */
    public static final Spell GLUWAX_COTTON_BUD_CATCH = mob(Element.EARTH, 3, 0, 0, 0, 0, 10);
    /**
     * Badigeonnage de Cérumen, spell 5280: a puddle of ear wax on 2 cells around a spot 2 cells away, for 2 turns: the
     * players in it at the start of each of their turns lose 2 movement points and 10 dodge for a turn (its glyph, spell
     * 5285, without its 28 to 32 Earth damage); the wax sticks, slowing them while they walk in it.
     */
    public static final Spell GLUWAX_SMEARWAX = mob(Element.EARTH, 3, 0, 0, 0, 0, 0);
    /**
     * Coup de Coton-tige, not in Dofus: its cotton bud brought down on a player at its feet, waxy end first, with the
     * damage its Attrape Coton-tige has in Dofus.
     */
    public static final Spell GLUWAX_COTTON_BUD_BLOW = mob(Element.EARTH, 3, 25, 30, 37, 45, 10);
    /** What its puddle takes off each turn: 2 movement points. */
    public static final Removal GLUWAX_SMEARWAX_MP = new Removal(Characteristic.MOVEMENT_POINTS, 2, TURN_TICKS);
    /**
     * Blathération (the Kankreblath, the boss): the laser out of the diamond of its ring, for 4 seconds, its damage twice
     * a second to the players in it.
     */
    public static final Spell KICKROACH_BLATHERATION = mob(Element.FIRE, 4, 8, 13, 12, 19, 10);
    /**
     * Effet Loupe, not in Dofus: its ring over its target gathers the light of the sun on him, which bursts into flames
     * after 5 seconds unless he is under something.
     */
    public static final Spell KICKROACH_BURNING_GLASS = mob(Element.FIRE, 3, 40, 50, 56, 70, 10);
    /** Its burn on the one it catches, each of the next 2 turns (see Poisons#burn). Costs nothing. */
    public static final Spell KICKROACH_SUNBURN = mob(Element.FIRE, 0, 11, 16, 16, 23, 10);

    // the animals of the forest of Astrub (monsters 103, 104, 159, 4823, level 22 to 30), see ForestMobEntity
    /** Moquerie, spell 203 (the prespic): a flaming quill flung by its tail, up to 8 cells, -1 action point for a turn. */
    public static final Spell PRESPIC_MOCKERY = new Spell(Element.FIRE, List.of(new Rank(1, 1, 4, 21, 26, 31, 39, 10)),
            new Removal(Characteristic.ACTION_POINTS, 1, TURN_TICKS));
    /** Cache-cache, spell 10228: out of sight for a while, every 3 turns. */
    public static final Spell PRESPIC_HIDE_AND_SEEK = mob(Element.NEUTRAL, 2, 0, 0, 0, 0, 0);
    /** Perce-vessie, spell 10229 (the boar): its tusks, pushing back 4 cells with push damage (see PushDamage). */
    public static final Spell BOAR_BLADDER_BURSTER = mob(Element.NEUTRAL, 4, 9, 12, 13, 18, 10);
    /** Charge Forcée, spell 10230: 4 movement points more for a turn, 6 on a critical hit, here spent charging. */
    public static final Spell BOAR_FORCED_CHARGE = mob(Element.NEUTRAL, 2, 0, 0, 0, 0, 10);
    /** Déboyautage, spell 10226 (the miliboowolf): its fist pounding the ground in front of it, 1 cell around. */
    public static final Spell MILIBOOWOLF_GUTTING = mob(Element.EARTH, 4, 21, 30, 31, 45, 10);
    /** Flair, spell 3378: its allies around it 1 action point and 1 movement point more for 2 turns, 3 on a critical hit. */
    public static final Spell MILIBOOWOLF_SCENT = mob(Element.NEUTRAL, 4, 0, 0, 0, 0, 5);
    /** Taie de Gland, spell 8569 (the squirrol): an acorn batted up to 4 cells away, -1 movement point for a turn. */
    public static final Spell SQUIRROL_ACORN = new Spell(Element.NEUTRAL, List.of(new Rank(1, 1, 3, 11, 16, 16, 24, 15)),
            new Removal(Characteristic.MOVEMENT_POINTS, 1, TURN_TICKS));
    /** Rafale Venteuse, spell 8570: a crescent of wind over 2 cells in a line, -10 heals for 2 turns (-15). */
    public static final Spell SQUIRROL_GUST = mob(Element.AIR, 3, 21, 28, 31, 42, 15);

    // the mobs of the undergrounds of Astrub (the Souterrains, level 11 to 15), see UndergroundMobEntity
    /** Béco Morveux, spell 8695 (the sick tofu): a leap beak first, up to 2 cells. */
    public static final Spell SICK_TOFU_PECK = mob(Element.AIR, 4, 13, 16, 19, 24, 10);
    /** Tentative d'Envol, spell 8696: 2 movement points more for a turn to the mobs around it, 3 on a critical hit. */
    public static final Spell SICK_TOFU_TAKEOFF = mob(Element.NEUTRAL, 1, 0, 0, 0, 0, 10);
    /** Frappe Morveuse, spell 8693 (the sick arachnee): it crashes flat on the ground, a cell around. */
    public static final Spell SICK_ARACHNEE_STOMP = mob(Element.EARTH, 3, 13, 18, 19, 27, 10);
    /** Glaire Obscure, spell 8694: a gob lobbed up to 3 cells, splashing around. */
    public static final Spell SICK_ARACHNEE_SPIT = mob(Element.WATER, 3, 11, 14, 16, 21, 10);
    /** Toile Fragile, spell 8557 (the arachnausea): a thread pulling its target up to 4 cells, no damage. */
    public static final Spell ARACHNAUSEA_WEB = mob(Element.NEUTRAL, 2, 0, 0, 0, 0, 0);
    /** Rejet Acide, spell 8558: the damage of each of the next 2 turns of its target (see Poisons#acid). */
    public static final Spell ARACHNAUSEA_ACID = mob(Element.FIRE, 2, 7, 12, 10, 18, 15);
    /** Jet de Poussière, spell 8559 (the arachmutated): -2 range for a turn, -3 on a critical hit, no damage. */
    public static final Spell ARACHMUTATED_DUST = mob(Element.NEUTRAL, 2, 0, 0, 0, 0, 15);
    /** Regard Effrayant, spell 8560: up to 6 cells, here only on who looks at it. */
    public static final Spell ARACHMUTATED_GAZE = mob(Element.NEUTRAL, 3, 11, 14, 16, 21, 15);
    /** Its death, not in Dofus: its slime around it. Costs nothing. */
    public static final Spell ARACHMUTATED_BURST = mob(Element.WATER, 0, 7, 10, 7, 10, 0);

    // the mobs of the sewers of Astrub (the Égouts, level 22 to 30), the same way
    /** Lancer de Lance, spell 10223 (the milirat): up to 6 cells, a range stolen for a turn. */
    public static final Spell MILIRAT_LANCE = mob(Element.WATER, 3, 12, 14, 14, 17, 15);
    /** Air Empoisonné, spell 10224: around it, pushing back a cell with push damage (see PushDamage). */
    public static final Spell MILIRAT_POISONED_AIR = mob(Element.AIR, 5, 20, 24, 24, 28, 15);
    /**
     * Roblochon ancestral, spell 503 (the raeman): on 2 cells around where it falls, -1 action point for a turn, -30 to
     * the four characteristics for 2 turns, -35 on a critical hit.
     */
    public static final Spell RAEMAN_ROBLOCHON = new Spell(Element.EARTH, List.of(new Rank(1, 1, 3, 14, 16, 17, 19, 15)),
            new Removal(Characteristic.ACTION_POINTS, 1, TURN_TICKS));
    /** Trou d'Emmental, spell 10222: what it heals the rats around it, every 3 turns, with 25 Power more for 2 turns. */
    public static final Spell RAEMAN_EMMENTAL = mob(Element.FIRE, 3, 17, 19, 17, 19, 0);
    /** Mordillage, spell 3964 (the sickrat): its damage shared between its three bites, -1 movement point for a turn. */
    public static final Spell SICKRAT_NIBBLE = new Spell(Element.WATER, List.of(new Rank(1, 1, 3, 16, 18, 19, 22, 15)),
            new Removal(Characteristic.MOVEMENT_POINTS, 1, TURN_TICKS));
    /** Coup de dents, spell 3965: it throws itself at its target over 2 cells, -1 action point for a turn. */
    public static final Spell SICKRAT_CHOMP = new Spell(Element.FIRE, List.of(new Rank(1, 1, 3, 16, 18, 19, 22, 15)),
            new Removal(Characteristic.ACTION_POINTS, 1, TURN_TICKS));
    /** Mandibules, spell 10217 (the sewer arachnee): two jaws shutting on its target, in contact. */
    public static final Spell SEWER_ARACHNEE_MANDIBLES = mob(Element.EARTH, 2, 15, 17, 18, 21, 15);
    /** Mère Porteuse, spell 10218: a ball of fire up to 3 cells, a tiny arachnee hatching there. */
    public static final Spell SEWER_ARACHNEE_BROOD = mob(Element.FIRE, 3, 11, 13, 13, 15, 15);
    /** Morstrubien, spell 19451 (the kolerat): its teeth, in contact. */
    public static final Spell KOLERAT_BITE = mob(Element.EARTH, 2, 15, 17, 18, 21, 15);
    /** Hypnose Brûlante, spell 19452: the ground burning under its target, up to 8 cells, every 2 turns. */
    public static final Spell KOLERAT_HYPNOSIS = mob(Element.FIRE, 2, 10, 12, 12, 14, 15);
    /** Mandibules Toxiques, spell 10220 (the tiny arachnee): in contact, healing it half its damage, -5 dodge for a turn. */
    public static final Spell TINY_ARACHNEE_WHIRL = mob(Element.FIRE, 3, 12, 14, 14, 17, 10);

    // the mobs of Incarnam (level 1 to 12), see IncarnamMobEntity
    /**
     * Brûlure légère, spells 5852 to 5855 (the living fires): a lick of flame, in contact, each of them in its element.
     */
    public static final Spell HIGH_HEAT_LIGHT_BURN = mob(Element.EARTH, 2, 6, 10, 6, 10, 0);
    public static final Spell BONFIRE_LIGHT_BURN = mob(Element.AIR, 2, 6, 10, 6, 10, 0);
    public static final Spell FIREBRAIN_LIGHT_BURN = mob(Element.FIRE, 2, 6, 10, 6, 10, 0);
    public static final Spell WILL_O_THE_WISP_LIGHT_BURN = mob(Element.WATER, 2, 6, 10, 6, 10, 0);
    /** Morsure (the little gobball). */
    public static final Spell LITTLE_GOBBALL_BITE = mob(Element.EARTH, 3, 2, 4, 4, 6, 5);
    /** Mâchouillage (the young white gobbly), with Bavouille, WHITE_GOBBLY_SLOBBER. */
    public static final Spell YOUNG_WHITE_GOBBLY_CHOMPION = mob(Element.AIR, 3, 19, 26, 28, 39, 10);
    /** Mordillement (the young black gobbly), with Crachouille, BLACK_GOBBLY_SLOBBER. */
    public static final Spell YOUNG_BLACK_GOBBLY_NIBBLING = mob(Element.WATER, 3, 19, 26, 28, 39, 10);
    /** Morsure du Bouftou (the ethereal gobbalator), the one of the gobball. */
    public static final Spell ETHEREAL_GOBBALATOR_BITE = mob(Element.FIRE, 3, 21, 30, 31, 45, 10);
    /** Fureur du Bouftou: here a charge straight at its target, every 2 turns. */
    public static final Spell ETHEREAL_GOBBALATOR_RAGE = mob(Element.EARTH, 4, 16, 25, 26, 40, 0);
    /** Béco du Tofu (the chimeric tofu): it leaps beak first. */
    public static final Spell CHIMERIC_TOFU_KISS = mob(Element.AIR, 4, 13, 18, 19, 27, 10);
    /** Herbe Sauvage (the frightened dandelion), the one of the evil dandelion: -2 movement points for a turn. */
    public static final Spell FRIGHTENED_DANDELION_SAVAGE_GRASS = new Spell(Element.FIRE, List.of(new Rank(1, 1, 3, 21, 30, 31, 45, 10)),
            new Removal(Characteristic.MOVEMENT_POINTS, 2, TURN_TICKS));
    /** Effleurement (the fragile rose): -1 action point, and FRAGILE_ROSE_LIGHT_TOUCH_MP, for a turn. */
    public static final Spell FRAGILE_ROSE_LIGHT_TOUCH = new Spell(Element.NEUTRAL, List.of(new Rank(1, 1, 4, 11, 14, 16, 21, 10)),
            new Removal(Characteristic.ACTION_POINTS, 1, TURN_TICKS));
    public static final Removal FRAGILE_ROSE_LIGHT_TOUCH_MP = new Removal(Characteristic.MOVEMENT_POINTS, 1, TURN_TICKS);
    /** Racine Barbelée (the small sunflower). */
    public static final Spell SMALL_SUNFLOWER_BARBED_ROOT = mob(Element.EARTH, 3, 15, 20, 22, 30, 10);
    /** Glougloutte (the petit gloot): its body over 2 cells, pushing back a cell with push damage (see PushDamage). */
    public static final Spell LIL_GLOOT_GLOOGLOOT = mob(Element.WATER, 3, 6, 10, 6, 10, 0);
    /** Plouf (the plikplok): all around it, once a turn. */
    public static final Spell PLIPLOP_SPLASH = mob(Element.WATER, 3, 6, 10, 6, 10, 0);
    /** Splotch (the grand splatch): up to 3 cells, -1 movement point for a turn. */
    public static final Spell SPLATCH_FOUNTAIN_SPLOTCH = new Spell(Element.WATER, List.of(new Rank(1, 1, 3, 6, 10, 6, 10, 0)),
            new Removal(Characteristic.MOVEMENT_POINTS, 1, TURN_TICKS));
    /** Souffle Céleste (the chakrobat): its claws. */
    public static final Spell ACROCAT_CELESTIAL_BREATH = mob(Element.EARTH, 2, 4, 5, 4, 5, 0);
    /** Particules Spirituelles, its glyph (spell 5869): this much each turn spent in it. */
    public static final Spell ACROCAT_SPIRITUAL_PARTICLES = mob(Element.WATER, 2, 16, 20, 16, 20, 0);
    /** Lancer de Feu Vif (the tigrimas): up to 3 cells, once a turn. */
    public static final Spell TIGRIMAS_HIGH_HEAT_LAUNCHER = mob(Element.NEUTRAL, 4, 17, 23, 17, 23, 0);
    /** Reconstitution Céleste: all its life back, every 15 turns. */
    public static final Spell TIGRIMAS_CELESTIAL_RECOVERY = mob(Element.NEUTRAL, 5, 0, 0, 0, 0, 0);
    /** Écrasement (the ronronchon): its belly on who stands in front of it, once a turn, -1 action point for a turn. */
    public static final Spell PURRSNIKIT_SMASH = new Spell(Element.NEUTRAL, List.of(new Rank(1, 1, 4, 16, 20, 16, 20, 0)),
            new Removal(Characteristic.ACTION_POINTS, 1, TURN_TICKS));
    /** Ron-Ron: up to 2 cells, under its target. */
    public static final Spell PURRSNIKIT_RON_RON = mob(Element.NEUTRAL, 3, 11, 20, 11, 20, 0);
    /** Invocation de Feu de Joie: a bonfire at its side, every 5 turns, not in the first one. */
    public static final Spell PURRSNIKIT_BONFIRE_SUMMONING = mob(Element.NEUTRAL, 2, 0, 0, 0, 0, 0);
    /** Coup de Piléus (the aminite): -1 action point for a turn, 2 damage more each time for 5 turns. */
    public static final Spell AMINITA_CAP_SMASH = new Spell(Element.NEUTRAL, List.of(new Rank(1, 1, 4, 11, 20, 11, 20, 0)),
            new Removal(Characteristic.ACTION_POINTS, 1, TURN_TICKS));
    /** Spore Tensia: 7 damage less from each hit for a turn, every 7 turns. */
    public static final Spell AMINITA_TENSIA_SPORE = mob(Element.NEUTRAL, 3, 0, 0, 0, 0, 0);

    // the chafers of the crypt of Kardorim, see ChaferEntity
    /** Petit coup du Chafer (the novice, the sneak, the sergeant): their blade, in contact. */
    public static final Spell CHAFER_SLICE = mob(Element.EARTH, 4, 21, 25, 21, 25, 0);
    /** Souffle Spectral (the novice, the sneak): from 2 to 3 cells, every other turn. */
    public static final Spell CHAFER_SPECTRAL_BREATH = mob(Element.NEUTRAL, 3, 16, 20, 16, 20, 0);
    /** Camouflage (the sneak): out of sight for a turn, every 3 turns. */
    public static final Spell CHAFER_SNEAK_CAMOUFLAGE = mob(Element.NEUTRAL, 2, 0, 0, 0, 0, 0);
    /** Flèche de Feu (the scout): up to 6 cells, its target burning for half a turn (CHAFER_SCOUT_FIRE_ARROW_BURN). */
    public static final Spell CHAFER_SCOUT_FIRE_ARROW = mob(Element.FIRE, 4, 8, 12, 11, 15, 10);
    public static final Spell CHAFER_SCOUT_FIRE_ARROW_BURN = mob(Element.FIRE, 0, 5, 5, 7, 7, 10);
    /** Flèches Critiques: 40 % more critical hits for 2 turns, every 5 turns. */
    public static final Spell CHAFER_SCOUT_CRITICAL_ARROWS = mob(Element.NEUTRAL, 2, 0, 0, 0, 0, 0);
    /** Empalement (the pikeman): all who stand in the 2 cells in front of it. */
    public static final Spell CHAFER_PIKEMAN_IMPALEMENT = mob(Element.AIR, 5, 21, 30, 21, 30, 0);
    /** Euphorie malsaine: 10 damage more for its group for a turn, every 3 turns. */
    public static final Spell CHAFER_PIKEMAN_UNHEALTHY_EUPHORIA = mob(Element.NEUTRAL, 3, 0, 0, 0, 0, 0);
    /** Frénésie (the sergeant): 50 Power more for its group for 2 turns, every 3 turns. */
    public static final Spell CHAFER_SERGEANT_FRENZY = mob(Element.NEUTRAL, 5, 0, 0, 0, 0, 0);
    /** Embrochement, spell 5904 (the kardorib): in contact, pushing back 2 cells with push damage. */
    public static final Spell KARDORIB_SKEWERING = mob(Element.NEUTRAL, 4, 21, 25, 21, 25, 0);
    /** Casse-crâne (Kardorim): his sword. */
    public static final Spell KARDORIM_HEAD_CRACKER = mob(Element.NEUTRAL, 3, 34, 38, 34, 38, 0);
    /** Craquement d'Os: a movement point more for him and his group, every 3 turns, not in the first one. */
    public static final Spell KARDORIM_BONE_CRACKING = mob(Element.NEUTRAL, 4, 0, 0, 0, 0, 0);
    /** Appel de Kardorib: every 6 turns. */
    public static final Spell KARDORIM_KARDORIB_CALL = mob(Element.NEUTRAL, 3, 0, 0, 0, 0, 0);
    /** Sillon d'Os, not in Dofus: each of the bones springing out of the ground, the ones of his mechanic too. */
    public static final Spell KARDORIM_BONE_FURROW = mob(Element.EARTH, 4, 18, 24, 18, 24, 0);

    // the weapons of Dofus 3, a single rank each: their critical hits add their critical bonus (criticalHitBonus) to
    // each line, their critical chance is the one of the weapon (criticalHitProbability)
    /**
     * Marteau du Bouftou, Dofus 3 item 2416: 4 to 8 Fire and 4 to 8 Earth (GOBBALL_HAMMER_EARTH) in a single hit, all
     * around where it strikes, +5 on a critical hit (30 %); once per turn (see HammerItem).
     */
    public static final Spell GOBBALL_HAMMER = mob(Element.FIRE, 4, 4, 8, 9, 13, 30);
    /** Its line of Earth, costing nothing more (see SpellDamage#cast with several lines). */
    public static final Spell GOBBALL_HAMMER_EARTH = mob(Element.EARTH, 0, 4, 8, 9, 13, 30);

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
