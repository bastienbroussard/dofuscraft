package com.dofuscraft.spell;

import com.dofuscraft.DofusCraft;
import net.minecraft.core.Holder;
import net.minecraft.core.particles.ParticleOptions;
import net.minecraft.core.registries.Registries;
import net.minecraft.resources.Identifier;
import net.minecraft.resources.ResourceKey;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.tags.TagKey;
import net.minecraft.util.Mth;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.damagesource.DamageType;
import net.minecraft.world.effect.MobEffect;
import net.minecraft.world.effect.MobEffectCategory;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.LivingEntity;
import org.jetbrains.annotations.Nullable;

/**
 * The states of Dofus dealing damage over time (Brûlure, Pétale Empoisonné...), in real time: where Dofus deals their
 * damage once a turn, they hurt their target all the time they last, a bit every {@link #PULSE_TICKS}, as much in all. A
 * new one is an {@link Effect} registered in DofusEffectRegistry and given by {@link #state}.
 * <p>
 * Their damage is rolled as the spell is cast, with the characteristics of its caster (who may be gone before it ends),
 * and kept in the amplifier of the state as damage per turn. Each pulse deals its share of it through the resistances of
 * the target at that moment, as the hit of a turn would, never a critical hit, in whole health points: the same each
 * second, as their tile says (see StatesHud). Their damage types
 * (data/dofuscraft/damage_type, all in #dofuscraft:damage_over_time) go through armor, knock nothing back and ignore the
 * half second of invulnerability after a hit, which would swallow pulses; no damage number pops out for them (see
 * DamageNumberPayload), only the health bar goes down. A burning one shows its target on fire like the fire of
 * Minecraft, flames on it and over the screen in first person, without that fire: no fire damage, nothing lit, the water
 * putting nothing out, gone as the state ends (see EntityFireMixin).
 */
public final class DamageOverTime {
    /** How often a state hurts its target, in ticks: every second, like the fire of Minecraft. */
    public static final int PULSE_TICKS = 20;
    /** The damage of a burning state: the player cries out like in the fire. */
    public static final ResourceKey<DamageType> BURN = damageType("burn");
    /** The damage of the other states. */
    public static final ResourceKey<DamageType> POISON = damageType("poison");
    /** Every damage type of the states. */
    public static final TagKey<DamageType> DAMAGE_TYPES = TagKey.create(Registries.DAMAGE_TYPE,
            Identifier.fromNamespaceAndPath(DofusCraft.MOD_ID, "damage_over_time"));

    private DamageOverTime() {
    }

    /**
     * The state dealing this much damage in all, before the resistances of its target, over this many ticks, made a
     * whole number of pulses. Up to 256 damage per turn (an amplifier of Minecraft is a byte), at least 1.
     */
    public static MobEffectInstance state(Holder<MobEffect> effect, int ticks, int damage) {
        int pulses = Math.max(1, Math.round(ticks / (float) PULSE_TICKS));
        int perTurn = Math.round(damage * (float) Spell.TURN_TICKS / (pulses * PULSE_TICKS));
        return new MobEffectInstance(effect, pulses * PULSE_TICKS, Mth.clamp(perTurn, 1, 256) - 1);
    }

    /** The health points such a state (its effect an {@link Effect}) takes off its target every second now. */
    public static int perSecond(LivingEntity target, MobEffectInstance state) {
        return pulseDamage(target, ((Effect) state.getEffect().value()).element, state.getAmplifier() + 1);
    }

    /** Whether some damage was dealt by such a state. */
    public static boolean isDamageOverTime(DamageSource source) {
        return source.is(DAMAGE_TYPES);
    }

    /** Whether the entity has a burning state on it: on fire then, for everyone to see, till it dies. */
    public static boolean isBurning(Entity entity) {
        if (!(entity instanceof LivingEntity living) || living.isDeadOrDying()) {
            return false;
        }
        for (MobEffectInstance instance : living.getActiveEffects()) {
            if (instance.getEffect().value() instanceof Effect effect && effect.burning) {
                return true;
            }
        }
        return false;
    }

    /** What a pulse of a state of this much damage per turn does to its target now, through its resistances, rounded. */
    private static int pulseDamage(LivingEntity target, Element element, int perTurn) {
        return Math.round(SpellDamage.resisted(target, element, perTurn, false) * PULSE_TICKS / Spell.TURN_TICKS);
    }

    private static ResourceKey<DamageType> damageType(String name) {
        return ResourceKey.create(Registries.DAMAGE_TYPE, Identifier.fromNamespaceAndPath(DofusCraft.MOD_ID, name));
    }

    /**
     * A state hurting its target in an element every {@link #PULSE_TICKS} while it lasts, its amplifier + 1 being its
     * damage per turn. Burning, it sets its target on fire for everyone to see; else its particles show each pulse.
     */
    public static final class Effect extends MobEffect {
        private final Element element;
        private final ResourceKey<DamageType> damageType;
        private final boolean burning;
        @Nullable
        private final ParticleOptions pulseParticle;

        private Effect(int color, Element element, ResourceKey<DamageType> damageType, boolean burning,
                       @Nullable ParticleOptions pulseParticle) {
            super(MobEffectCategory.HARMFUL, color);
            this.element = element;
            this.damageType = damageType;
            this.burning = burning;
            this.pulseParticle = pulseParticle;
        }

        /** A state burning its target with damage of this element: on fire while it lasts. */
        public static Effect burning(int color, Element element) {
            return new Effect(color, element, BURN, true, null);
        }

        /** A state hurting its target with damage of this element, these particles about it at each pulse. */
        public static Effect poisoning(int color, Element element, ParticleOptions pulseParticle) {
            return new Effect(color, element, POISON, false, pulseParticle);
        }

        @Override
        public boolean shouldApplyEffectTickThisTick(int duration, int amplifier) {
            // at the end of each of its pulses, its ticks counted down to 1: the last one as it ends
            return duration % PULSE_TICKS == 1;
        }

        @Override
        public boolean applyEffectTick(ServerLevel level, LivingEntity entity, int amplifier) {
            int damage = pulseDamage(entity, this.element, amplifier + 1);
            if (damage > 0) {
                entity.hurtServer(level, level.damageSources().source(this.damageType), damage);
            }
            if (this.pulseParticle != null) {
                level.sendParticles(this.pulseParticle, entity.getX(), entity.getY() + entity.getBbHeight() * 0.6, entity.getZ(), 4,
                        entity.getBbWidth() / 2, entity.getBbHeight() / 3, entity.getBbWidth() / 2, 0);
            }
            return true;
        }
    }
}
