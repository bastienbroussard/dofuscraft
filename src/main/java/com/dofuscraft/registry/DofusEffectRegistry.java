package com.dofuscraft.registry;

import com.dofuscraft.Characteristic;
import com.dofuscraft.DofusCraft;
import net.minecraft.core.Holder;
import net.minecraft.core.Registry;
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

/**
 * The states of Dofus shown as effects of Minecraft, with their icon (textures/mob_effect, made by
 * tools/textures/points_loss_icons.py).
 */
public final class DofusEffectRegistry {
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

    private DofusEffectRegistry() {
    }

    /** Registers the effects, by loading this class. */
    public static void registerAll() {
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
        MobEffect effect = new CharacteristicEffect(category, color);
        for (Characteristic characteristic : characteristics) {
            effect.addAttributeModifier(characteristic.getAttribute(),
                    Identifier.fromNamespaceAndPath(DofusCraft.MOD_ID, "effect." + name + "." + characteristic.getName()), perLevel,
                    AttributeModifier.Operation.ADD_VALUE);
        }
        return register(name, effect);
    }

    private static Holder<MobEffect> register(String name, MobEffect effect) {
        return Registry.registerForHolder(BuiltInRegistries.MOB_EFFECT, Identifier.fromNamespaceAndPath(DofusCraft.MOD_ID, name), effect);
    }

    /** Characteristics given or taken off while it lasts, by the modifiers of their attributes. */
    private static final class CharacteristicEffect extends MobEffect {
        private CharacteristicEffect(MobEffectCategory category, int color) {
            super(category, color);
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

    /** An effect doing nothing by itself: the points take it into account. */
    private static final class PointsLossEffect extends MobEffect {
        private PointsLossEffect(int color) {
            super(MobEffectCategory.HARMFUL, color);
        }
    }
}
