package com.dofuscraft.registry;

import com.dofuscraft.Characteristic;
import com.dofuscraft.DofusCraft;
import com.dofuscraft.spell.DamageOverTime;
import com.dofuscraft.spell.Element;
import com.dofuscraft.spell.Poisons;
import net.minecraft.core.Holder;
import net.minecraft.core.Registry;
import net.minecraft.core.particles.DustParticleOptions;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.resources.Identifier;
import net.minecraft.world.effect.MobEffect;
import net.minecraft.world.effect.MobEffectCategory;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.attributes.AttributeModifier;
import net.minecraft.world.entity.ai.attributes.Attributes;
import org.jetbrains.annotations.Nullable;

import java.util.ArrayList;
import java.util.Collections;
import java.util.List;

/**
 * The states of Dofus shown as effects of Minecraft, with their icon (textures/mob_effect, made by
 * tools/textures/points_loss_icons.py). They are all drawn on the screen the same way, not as the icons of Minecraft:
 * a tile each, with what they take off or give, emptying with the time left (see StatesHud), red for the HARMFUL ones and
 * green for the BENEFICIAL ones. A new state registered here is drawn that way too. CASTING, not a state of Dofus, is
 * never shown. A state dealing damage over time is a DamageOverTime.Effect, hurting all the time it lasts.
 */
public final class DofusEffectRegistry {
    // all of them; first, before the effects added to it
    private static final List<Holder<MobEffect>> STATES = new ArrayList<>();

    /**
     * Action points taken off by a spell, like for a turn of Dofus: one per level of the effect (amplifier 1 for 2
     * points). They stay locked at the end of the bar while it lasts, see ActionPoints#locked.
     */
    public static final Holder<MobEffect> ACTION_POINTS_LOSS = register("action_points_loss", new PointsLossEffect(0x3FA2F2));
    /** Movement points taken off by a spell, the same way, see MovementPoints#locked. */
    public static final Holder<MobEffect> MOVEMENT_POINTS_LOSS = register("movement_points_loss", new PointsLossEffect(0x5EC23C));

    // characteristics taken off or given for a while by the spells of the snappers: each level of the effect takes off
    // or gives this much (its amplifier + 1 times), see CharacteristicEffect. Their spells give 2 levels, 3 on a
    // critical hit: -50 or -75 Intelligence for Sel Marin
    /** Sel Marin of the brown snapper. */
    public static final Holder<MobEffect> INTELLIGENCE_LOSS = characteristic("intelligence_loss", MobEffectCategory.HARMFUL,
            0xE0501C, -25, Characteristic.INTELLIGENCE);
    /** Résistivité of the blue snapper. */
    public static final Holder<MobEffect> CHANCE_LOSS = characteristic("chance_loss", MobEffectCategory.HARMFUL, 0x2F88D8, -25,
            Characteristic.CHANCE);
    /** Nage Terrestre of the white snapper. */
    public static final Holder<MobEffect> AGILITY_LOSS = characteristic("agility_loss", MobEffectCategory.HARMFUL, 0x5EC23C, -25,
            Characteristic.AGILITY);
    /** Onde Enrageante of the green snapper. */
    public static final Holder<MobEffect> STRENGTH_LOSS = characteristic("strength_loss", MobEffectCategory.HARMFUL, 0x8A5A2B, -25,
            Characteristic.STRENGTH);
    /** Bouffée d'Air of the white snapper: -10 movement points parry, -15 on a critical hit. */
    public static final Holder<MobEffect> MP_PARRY_LOSS = characteristic("mp_parry_loss", MobEffectCategory.HARMFUL, 0x9BD8F0, -5,
            Characteristic.MP_PARRY);
    /** Résistivité, to the allies of the blue snapper: +10 % to every resistance, +15 % on a critical hit. */
    public static final Holder<MobEffect> RESISTANCE_BOOST = characteristic("resistance_boost", MobEffectCategory.BENEFICIAL,
            0xC0C8D0, 5, Characteristic.NEUTRAL_RESISTANCE, Characteristic.EARTH_RESISTANCE, Characteristic.FIRE_RESISTANCE,
            Characteristic.WATER_RESISTANCE, Characteristic.AIR_RESISTANCE);
    /** Onde Enrageante, to the allies of the green snapper: +50 Power, +75 on a critical hit. */
    public static final Holder<MobEffect> POWER_BOOST = characteristic("power_boost", MobEffectCategory.BENEFICIAL, 0xE8B030, 25,
            Characteristic.POWER);
    /** Nage Terrestre, to the allies of the white snapper: a movement point per level, given once. */
    public static final Holder<MobEffect> MOVEMENT_POINTS_BOOST = characteristic("movement_points_boost",
            MobEffectCategory.BENEFICIAL, 0x5EC23C, 1, Characteristic.MOVEMENT_POINTS);
    /**
     * Savonné: covered in the soapy foam of Mob l'Éponge (its Essorage), slipping, 30 % slower, until it ends or the
     * player rinces it off in the water.
     */
    public static final Holder<MobEffect> SOAPED = register("soaped", new SoapedEffect()
            .addAttributeModifier(Attributes.MOVEMENT_SPEED, Identifier.fromNamespaceAndPath(DofusCraft.MOD_ID, "effect.soaped.speed"),
                    -0.3, AttributeModifier.Operation.ADD_MULTIPLIED_TOTAL));
    /**
     * Érosion, of Pression of the Iop: this many percent (its amplifier + 1) of the life lost while it lasts can't be
     * healed until it ends, taken off its maximum life (see Erosion).
     */
    public static final Holder<MobEffect> EROSION = register("erosion", new PercentEffect(0x9C6B3C, false));
    /** Dommages subis, of Bond of the Iop: the spells do this many percent more damage to it (see SpellDamage). */
    public static final Holder<MobEffect> DAMAGE_TAKEN = register("damage_taken", new PercentEffect(0xE0703A, true));

    // the plants of the fields
    /** Fuyez ! Pauvres fous ! of the scarecro: -40 Power, -60 on a critical hit (2 or 3 levels). */
    public static final Holder<MobEffect> POWER_LOSS = characteristic("power_loss", MobEffectCategory.HARMFUL, 0xC89A2A, -20,
            Characteristic.POWER);
    /** Goinfrage of the famished sunflower, Coup de Piléus of the aminita...: a point of damage more per level, in every element. */
    public static final Holder<MobEffect> DAMAGE_BOOST = characteristic("damage_boost", MobEffectCategory.BENEFICIAL, 0xE05A2A, 1,
            Characteristic.NEUTRAL_DAMAGE, Characteristic.EARTH_DAMAGE, Characteristic.FIRE_DAMAGE, Characteristic.WATER_DAMAGE,
            Characteristic.AIR_DAMAGE);
    /**
     * Poison Sauvage of the wild sunflower: Fire damage for each action point spent while it lasts (see
     * Poisons#onActionPointsSpent), its amplifier + 1 being the damage of 100 points.
     */
    public static final Holder<MobEffect> WILD_POISON = register("wild_poison", new WildPoisonEffect());
    /**
     * Pétale Empoisonné of the demonic rose: Earth damage all the time it lasts, its amplifier + 1 per turn (see
     * Poisons#poisonedPetal and DamageOverTime).
     */
    public static final Holder<MobEffect> POISONED_PETAL = register("poisoned_petal", DamageOverTime.Effect.poisoning(0xCC2E28,
            Element.EARTH, new DustParticleOptions(Poisons.PETAL_COLOR, 1.2f)));

    // the Vilinsekts of the Cache de Kankreblath
    /** Nuage of the dustmight: -1 range per level, and the dust in the eyes: a fog close around (see DustFog). */
    public static final Holder<MobEffect> RANGE_LOSS = characteristic("range_loss", MobEffectCategory.HARMFUL, 0x7FB0C8, -1,
            Characteristic.RANGE);
    /** Badigeonnage de Cérumen of the gluwax: -10 dodge (Fuite) for 2 levels. */
    public static final Holder<MobEffect> DODGE_LOSS = characteristic("dodge_loss", MobEffectCategory.HARMFUL, 0xD89A3A, -5,
            Characteristic.DODGE);
    /**
     * Brûlure, of Souffle Brûlant of the pyrasite and of the burning sand of the brown snapper: Fire damage all the time
     * it lasts, its amplifier + 1 per turn, its target on fire meanwhile (see Poisons#burn and DamageOverTime).
     */
    public static final Holder<MobEffect> BURN = register("burn", DamageOverTime.Effect.burning(0xE8642A, Element.FIRE));

    // the animals of the forest of Astrub
    /** Rafale Venteuse of the squirrol: -10 heals, -15 on a critical hit (2 or 3 levels). */
    public static final Holder<MobEffect> HEALS_LOSS = characteristic("heals_loss", MobEffectCategory.HARMFUL, 0xE0566E, -5,
            Characteristic.HEALS);
    /** Flair of the miliboowolf, to the mobs around it: an action point per level, with one movement point. */
    public static final Holder<MobEffect> ACTION_POINTS_BOOST = characteristic("action_points_boost", MobEffectCategory.BENEFICIAL,
            0x3FA2F2, 1, Characteristic.ACTION_POINTS);

    // the undergrounds and the sewers of Astrub
    /**
     * Acide, of Rejet Acide of the arachnausea: Fire damage all the time it lasts, its amplifier + 1 per turn (see
     * Poisons#acid and DamageOverTime).
     */
    public static final Holder<MobEffect> ACID = register("acid", DamageOverTime.Effect.poisoning(0xA6B83A, Element.FIRE,
            new DustParticleOptions(Poisons.ACID_COLOR, 1.2f)));
    /** Lancer de Lance of the milirat: a range stolen per level, without the dust in the eyes of RANGE_LOSS. */
    public static final Holder<MobEffect> RANGE_THEFT = characteristic("range_theft", MobEffectCategory.HARMFUL, 0x7FB0C8, -1,
            Characteristic.RANGE);
    /** Roblochon ancestral of the raeman: -30 to the four characteristics, -35 on a critical hit (6 or 7 levels). */
    public static final Holder<MobEffect> WEAKENED = characteristic("weakened", MobEffectCategory.HARMFUL, 0xE0B070, -5,
            Characteristic.STRENGTH, Characteristic.INTELLIGENCE, Characteristic.CHANCE, Characteristic.AGILITY);

    // the mobs of Incarnam
    /** Flèches Critiques of the chafer scout: +10 % critical hits per level. */
    public static final Holder<MobEffect> CRITICAL_BOOST = characteristic("critical_boost", MobEffectCategory.BENEFICIAL, 0xF0C040, 10,
            Characteristic.CRITICAL);
    /** Spore Tensia of the aminita: each hit does a point of damage less per level, in every element. */
    public static final Holder<MobEffect> FIXED_RESISTANCE_BOOST = characteristic("fixed_resistance_boost", MobEffectCategory.BENEFICIAL,
            0xB8C4D0, 1, Characteristic.NEUTRAL_FIXED_RESISTANCE, Characteristic.EARTH_FIXED_RESISTANCE,
            Characteristic.FIRE_FIXED_RESISTANCE, Characteristic.WATER_FIXED_RESISTANCE, Characteristic.AIR_FIXED_RESISTANCE);

    // the Xélor (see XelorSpells)
    /** Téléfrag: it swapped its place with another creature by a spell of a Xélor, his other spells do more to it. */
    public static final Holder<MobEffect> TELEFRAG = register("telefrag", new TelefragEffect());
    /** Pétrification costs a point less per level, 2 at most, for having used up the Téléfrag of its target. */
    public static final Holder<MobEffect> PETRIFICATION_DISCOUNT = register("petrification_discount", new DiscountEffect());

    /**
     * Casting a spell until it strikes (Pression, Concentration of the Iop, the spells of the Xélor): the player walks CASTING_SPEED times as fast
     * meanwhile, like drawing a bow (see LocalPlayerMixin), not a state: never shown. See casting.
     */
    public static final Holder<MobEffect> CASTING = Registry.registerForHolder(BuiltInRegistries.MOB_EFFECT,
            Identifier.fromNamespaceAndPath(DofusCraft.MOD_ID, "casting"), new CastingEffect());
    /** How fast the player walks while casting a spell, at most: much slower. */
    public static final float CASTING_SPEED = 0.25f;

    private DofusEffectRegistry() {
    }

    /** Registers the effects, by loading this class. */
    public static void registerAll() {
    }

    /** The states of Dofus. */
    public static List<Holder<MobEffect>> states() {
        return Collections.unmodifiableList(STATES);
    }

    /** Whether the effect is a state of Dofus (registered here). */
    public static boolean isState(MobEffectInstance effect) {
        return STATES.stream().anyMatch(effect::is);
    }

    /**
     * What the effect takes off or gives, as written on it: -50 for -50 Intelligence, +10% for +10 % to the
     * resistances. Null if it says no number (Savonné), or one which depends on its target (the points taken off:
     * see ActionPoints#locked; the damage over time: see DamageOverTime#perSecond; Poison Sauvage: see
     * Poisons#perActionPoint).
     */
    @Nullable
    public static String amount(MobEffectInstance effect) {
        if (effect.getEffect().value() instanceof PercentEffect percent) {
            return (percent.signed ? "+" : "") + percentOf(effect) + "%";
        }
        if (effect.getEffect().value() instanceof DiscountEffect) {
            return "-" + (effect.getAmplifier() + 1);
        }
        if (!(effect.getEffect().value() instanceof CharacteristicEffect characteristic)) {
            return null;
        }
        double amount = characteristic.perLevel * (effect.getAmplifier() + 1);
        String number = amount == Math.rint(amount) ? String.valueOf((long) amount) : String.valueOf(amount);
        return (amount > 0 ? "+" : "") + number + (characteristic.percent ? "%" : "");
    }

    /** The percent of an effect in percent (Érosion, Dommages subis): its amplifier + 1. */
    public static int percentOf(MobEffectInstance effect) {
        return effect.getAmplifier() + 1;
    }

    /**
     * Casting a spell for this many ticks, given to its caster as it is cast, on both sides: the client moves its
     * player. Shown nowhere, no particles.
     */
    public static MobEffectInstance casting(int ticks) {
        return new MobEffectInstance(CASTING, ticks, 0, false, false, false);
    }

    /** Whether the entity is casting a spell now (its effect may still be there at 0 ticks left on a client). */
    public static boolean isCasting(LivingEntity entity) {
        MobEffectInstance casting = entity.getEffect(CASTING);
        return casting != null && casting.getDuration() > 0;
    }

    /** The instance of an effect in percent for this many percent. */
    public static MobEffectInstance percent(Holder<MobEffect> effect, int ticks, int percent) {
        return new MobEffectInstance(effect, ticks, percent - 1);
    }

    /** How many points an effect taking points off takes off the entity now: 0 without it. */
    public static int pointsTakenOff(LivingEntity entity, Holder<MobEffect> effect) {
        MobEffectInstance instance = entity.getEffect(effect);
        return instance != null ? instance.getAmplifier() + 1 : 0;
    }

    /** The effect taking off these points: action or movement points. */
    public static Holder<MobEffect> lossOf(Characteristic points) {
        return switch (points) {
            case ACTION_POINTS -> ACTION_POINTS_LOSS;
            case MOVEMENT_POINTS -> MOVEMENT_POINTS_LOSS;
            default -> throw new IllegalArgumentException("no effect takes off " + points.getName());
        };
    }

    private static Holder<MobEffect> characteristic(String name, MobEffectCategory category, int color, double perLevel,
                                                    Characteristic... characteristics) {
        MobEffect effect = new CharacteristicEffect(category, color, perLevel, characteristics[0].isPercent());
        for (Characteristic characteristic : characteristics) {
            effect.addAttributeModifier(characteristic.getAttribute(),
                    Identifier.fromNamespaceAndPath(DofusCraft.MOD_ID, "effect." + name + "." + characteristic.getName()), perLevel,
                    AttributeModifier.Operation.ADD_VALUE);
        }
        return register(name, effect);
    }

    private static Holder<MobEffect> register(String name, MobEffect effect) {
        Holder<MobEffect> holder = Registry.registerForHolder(BuiltInRegistries.MOB_EFFECT,
                Identifier.fromNamespaceAndPath(DofusCraft.MOD_ID, name), effect);
        STATES.add(holder);
        return holder;
    }

    /** Characteristics given or taken off while it lasts, by the modifiers of their attributes. */
    private static final class CharacteristicEffect extends MobEffect {
        // given (taken off if negative) by each level, in percent for the resistances in percent
        private final double perLevel;
        private final boolean percent;

        private CharacteristicEffect(MobEffectCategory category, int color, double perLevel, boolean percent) {
            super(category, color);
            this.perLevel = perLevel;
            this.percent = percent;
        }
    }

    /** Casting a spell: does nothing by itself, the client slows its player down with it. */
    private static final class CastingEffect extends MobEffect {
        private CastingEffect() {
            super(MobEffectCategory.NEUTRAL, 0x8A6A3F);
        }
    }

    /** The soapy foam: gone as soon as its entity is in the water, with a splash. */
    private static final class SoapedEffect extends MobEffect {
        private SoapedEffect() {
            super(MobEffectCategory.HARMFUL, 0xDDF2FF, ParticleTypes.BUBBLE_POP);
        }

        @Override
        public boolean shouldApplyEffectTickThisTick(int duration, int amplifier) {
            return true;
        }

        @Override
        public boolean applyEffectTick(ServerLevel level, LivingEntity entity, int amplifier) {
            if (!entity.isInWater()) {
                return true;
            }
            level.sendParticles(ParticleTypes.BUBBLE_POP, entity.getX(), entity.getY() + entity.getBbHeight() / 2, entity.getZ(), 20,
                    entity.getBbWidth() / 2, entity.getBbHeight() / 3, entity.getBbWidth() / 2, 0.05);
            level.playSound(null, entity.getX(), entity.getY(), entity.getZ(), SoundEvents.BUBBLE_COLUMN_BUBBLE_POP, SoundSource.PLAYERS,
                    1f, 1.2f);
            // rinced off: the effect ends
            return false;
        }
    }

    /** A percent doing nothing by itself, taken into account where it applies; written with a + if it is added. */
    private static final class PercentEffect extends MobEffect {
        private final boolean signed;

        private PercentEffect(int color, boolean signed) {
            super(MobEffectCategory.HARMFUL, color);
            this.signed = signed;
        }
    }

    /** Poison Sauvage: does nothing by itself, the action points spent take it into account (see Poisons). */
    private static final class WildPoisonEffect extends MobEffect {
        private WildPoisonEffect() {
            super(MobEffectCategory.HARMFUL, 0x9CB82E);
        }
    }

    /** Téléfrag: golden sparks around it, the spells of the Xélor take it into account. */
    private static final class TelefragEffect extends MobEffect {
        private TelefragEffect() {
            super(MobEffectCategory.HARMFUL, 0xE8B040, ParticleTypes.WAX_ON);
        }
    }

    /** A spell costing less: the cost of the spell takes it into account. */
    private static final class DiscountEffect extends MobEffect {
        private DiscountEffect() {
            super(MobEffectCategory.BENEFICIAL, 0x57C8F0);
        }
    }

    /** An effect doing nothing by itself: the points take it into account. */
    private static final class PointsLossEffect extends MobEffect {
        private PointsLossEffect(int color) {
            super(MobEffectCategory.HARMFUL, color);
        }
    }
}
