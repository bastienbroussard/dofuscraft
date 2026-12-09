package com.dofuscraft.spell;

import com.dofuscraft.registry.DofusEffectRegistry;
import net.minecraft.core.particles.DustParticleOptions;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.entity.LivingEntity;

/**
 * The poisons of the plants of the fields, effects on their target (see DofusEffectRegistry), shown like the other
 * states of Dofus:
 * <ul>
 * <li>Poison Sauvage (the wild sunflower): for 3 turns (4 on a critical hit), each action point its target spends does
 * 1 Fire damage, with the characteristics the sunflower had when it cast it, through the resistances of the target;</li>
 * <li>Pétale Empoisonné (the demonic rose): Earth damage 3 times, {@link #POISONED_PETAL_INTERVAL} apart, the first time
 * that long after it hit (at the start of the next 3 turns of its target in Dofus, much longer);</li>
 * <li>Brûlure (Souffle Brûlant of the pyrasite): Fire damage at the start of the next 2 turns of its target.</li>
 * </ul>
 */
public final class Poisons {
    public static final int WILD_POISON_TURNS = 3;
    public static final int WILD_POISON_CRITICAL_TURNS = 4;
    public static final int POISONED_PETAL_HITS = 3;
    public static final int POISONED_PETAL_INTERVAL = 40;
    private static final int WILD_POISON_COLOR = 0x9CB82E;
    private static final int PETAL_COLOR = 0xB8262A;
    /** Brûlure (Souffle Brûlant of the pyrasite): Fire damage this many times, a turn apart, the first a turn after. */
    public static final int BURN_HITS = 2;
    public static final int BURN_INTERVAL = Spell.TURN_TICKS;
    private static final int BURN_COLOR = 0xF07A2A;

    private Poisons() {
    }

    /**
     * Poison Sauvage cast by this entity: the damage of 100 action points kept in its amplifier (with the
     * characteristics of the caster), so that a few points spent round down as in Dofus.
     */
    public static MobEffectInstance wildPoison(LivingEntity caster, boolean critical) {
        int hundred = Math.max(1, SpellDamage.damage(caster, Element.FIRE, 100, critical));
        return new MobEffectInstance(DofusEffectRegistry.WILD_POISON,
                (critical ? WILD_POISON_CRITICAL_TURNS : WILD_POISON_TURNS) * Spell.TURN_TICKS, hundred - 1);
    }

    /** Some action points were just spent by the entity (on the server): poisoned, it takes their damage. */
    public static void onActionPointsSpent(LivingEntity entity, int points) {
        MobEffectInstance poison = entity.getEffect(DofusEffectRegistry.WILD_POISON);
        if (poison == null || points <= 0 || !(entity.level() instanceof ServerLevel world)) {
            return;
        }
        hurt(world, entity, Element.FIRE, points * (poison.getAmplifier() + 1) / 100, WILD_POISON_COLOR);
    }

    /** Pétale Empoisonné doing this much damage each time, before the resistances of its target. */
    public static MobEffectInstance poisonedPetal(int damage) {
        return new MobEffectInstance(DofusEffectRegistry.POISONED_PETAL, POISONED_PETAL_HITS * POISONED_PETAL_INTERVAL,
                Math.max(0, damage - 1));
    }

    /**
     * Whether Pétale Empoisonné hits with this many ticks left: its time counted down from 3 intervals, it hits one
     * interval after it was given, then every interval, the last time as it ends.
     */
    public static boolean isPetalHit(int duration) {
        return duration % POISONED_PETAL_INTERVAL == 1;
    }

    public static void petalHit(ServerLevel world, LivingEntity entity, int damage) {
        hurt(world, entity, Element.EARTH, damage, PETAL_COLOR);
    }

    /** Brûlure doing this much damage each time, before the resistances of its target. */
    public static MobEffectInstance burn(int damage) {
        return new MobEffectInstance(DofusEffectRegistry.BURN, BURN_HITS * BURN_INTERVAL, Math.max(0, damage - 1));
    }

    /** Whether Brûlure hits with this many ticks left: like Pétale Empoisonné, a turn apart (see isPetalHit). */
    public static boolean isBurnHit(int duration) {
        return duration % BURN_INTERVAL == 1;
    }

    public static void burnHit(ServerLevel world, LivingEntity entity, int damage) {
        hurt(world, entity, Element.FIRE, damage, BURN_COLOR);
        world.sendParticles(ParticleTypes.SMALL_FLAME, entity.getX(), entity.getY() + entity.getBbHeight() * 0.5, entity.getZ(),
                6, entity.getBbWidth() / 2, entity.getBbHeight() / 3, entity.getBbWidth() / 2, 0.01 * entity.getScale());
    }

    // damage done by the poison, not by its caster (it may be gone): through the resistances, never a critical hit
    private static void hurt(ServerLevel world, LivingEntity entity, Element element, int damage, int color) {
        if (damage <= 0) {
            return;
        }
        SpellDamage.cast(null, entity, element, new Spell.Rank(1, 1, 0, damage, damage, damage, damage, 0),
                world.damageSources().magic(), entity.getRandom());
        world.sendParticles(new DustParticleOptions(color, 1.2f), entity.getX(), entity.getY() + entity.getBbHeight() * 0.6,
                entity.getZ(), 10, entity.getBbWidth() / 2, entity.getBbHeight() / 3, entity.getBbWidth() / 2, 0);
    }
}
