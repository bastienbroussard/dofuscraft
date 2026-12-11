package com.dofuscraft.spell;

import com.dofuscraft.registry.DofusEffectRegistry;
import net.minecraft.core.particles.DustParticleOptions;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.entity.LivingEntity;

/**
 * The poisons and burns of the mobs, effects on their target (see DofusEffectRegistry), shown like the other states of
 * Dofus:
 * <ul>
 * <li>Poison Sauvage (the wild sunflower): for 3 turns (4 on a critical hit), each action point its target spends does
 * 1 Fire damage, with the characteristics the sunflower had when it cast it, through the resistances of the target: 2
 * health points for the ones of the fields, rounded;</li>
 * <li>Pétale Empoisonné (the demonic rose): Earth damage at the start of the next 3 turns of its target in Dofus, here
 * all of it dealt little by little over {@link #POISONED_PETAL_TICKS};</li>
 * <li>Brûlure (Souffle Brûlant of the pyrasite): Fire damage at the start of the next 2 turns of its target in Dofus,
 * here burning it over those 2 turns;</li>
 * <li>Acide (Rejet Acide of the arachnausea): the same Fire damage, without the flames;</li>
 * <li>the burning sand of the brown snapper (Sable Brûlant): its Fire damage again at the end of the turn of its target
 * in Dofus, here burning it over {@link #BURNING_SAND_TICKS}.</li>
 * </ul>
 * But for Poison Sauvage, they hurt all the time they last, see DamageOverTime.
 */
public final class Poisons {
    public static final int WILD_POISON_TURNS = 3;
    public static final int WILD_POISON_CRITICAL_TURNS = 4;
    private static final int WILD_POISON_COLOR = 0x9CB82E;
    /** Pétale Empoisonné: its 3 hits of Dofus, dealt over 6 seconds (3 turns in Dofus, much longer). */
    public static final int POISONED_PETAL_HITS = 3;
    public static final int POISONED_PETAL_TICKS = 120;
    public static final int PETAL_COLOR = 0xB8262A;
    /** Brûlure: its 2 hits of Dofus, dealt over the 2 turns they come at. */
    public static final int BURN_HITS = 2;
    public static final int BURN_TICKS = BURN_HITS * Spell.TURN_TICKS;
    /** Acide: its 2 hits of Dofus, dealt over the 2 turns they come at. */
    public static final int ACID_HITS = 2;
    public static final int ACID_TICKS = ACID_HITS * Spell.TURN_TICKS;
    public static final int ACID_COLOR = 0xB4C83C;
    /** Sable Brûlant: its second hit, dealt over 3 seconds (till the end of the turn in Dofus). */
    public static final int BURNING_SAND_TICKS = 60;
    /** Flèche de Feu of the chafer scout: its second hit, dealt over half a turn after the first. */
    public static final int FIRE_ARROW_TICKS = Spell.TURN_TICKS / 2;

    private Poisons() {
    }

    /**
     * Poison Sauvage cast by this entity: the damage of 100 action points kept in its amplifier (with the
     * characteristics of the caster), rounded only once through the resistances of its target, see perActionPoint.
     */
    public static MobEffectInstance wildPoison(LivingEntity caster, boolean critical) {
        int hundred = Math.max(1, SpellDamage.damage(caster, Element.FIRE, 100, critical));
        return new MobEffectInstance(DofusEffectRegistry.WILD_POISON,
                (critical ? WILD_POISON_CRITICAL_TURNS : WILD_POISON_TURNS) * Spell.TURN_TICKS, hundred - 1);
    }

    /**
     * Some action points were just spent by the entity (on the server): poisoned, it takes their damage at once, a hit
     * of its own with its damage number, not a damage over time.
     */
    public static void onActionPointsSpent(LivingEntity entity, int points) {
        MobEffectInstance poison = entity.getEffect(DofusEffectRegistry.WILD_POISON);
        if (poison == null || points <= 0 || !(entity.level() instanceof ServerLevel world)) {
            return;
        }
        int damage = points * perActionPoint(entity, poison) - Element.FIRE.getFixedResistance().getValue(entity);
        if (damage <= 0) {
            return;
        }
        // damage done by the poison, not by its caster (it may be gone): never a critical hit
        SpellDamage.hurt(entity, world.damageSources().magic(), false, damage);
        world.sendParticles(new DustParticleOptions(WILD_POISON_COLOR, 1.2f), entity.getX(), entity.getY() + entity.getBbHeight() * 0.6,
                entity.getZ(), 10, entity.getBbWidth() / 2, entity.getBbHeight() / 3, entity.getBbWidth() / 2, 0);
    }

    /**
     * The health points Poison Sauvage takes off its target for each action point spent, through its resistance in
     * percent: the fixed one is taken off once for each spell cast, whatever its points.
     */
    public static int perActionPoint(LivingEntity target, MobEffectInstance wildPoison) {
        int fixedResistance = Element.FIRE.getFixedResistance().getValue(target);
        return Math.round(SpellDamage.resisted(target, Element.FIRE, (wildPoison.getAmplifier() + 1) / 100f + fixedResistance, false));
    }

    /** Pétale Empoisonné doing this much damage each of its 3 hits of Dofus, before the resistances of its target. */
    public static MobEffectInstance poisonedPetal(int damage) {
        return DamageOverTime.state(DofusEffectRegistry.POISONED_PETAL, POISONED_PETAL_TICKS, POISONED_PETAL_HITS * damage);
    }

    /** Brûlure doing this much damage each of its 2 hits of Dofus, before the resistances of its target. */
    public static MobEffectInstance burn(int damage) {
        return DamageOverTime.state(DofusEffectRegistry.BURN, BURN_TICKS, BURN_HITS * damage);
    }

    /** Acide doing this much damage each of its 2 hits of Dofus, before the resistances of its target. */
    public static MobEffectInstance acid(int damage) {
        return DamageOverTime.state(DofusEffectRegistry.ACID, ACID_TICKS, ACID_HITS * damage);
    }

    /** The burn of Sable Brûlant, doing this much damage in all, before the resistances of its target. */
    public static MobEffectInstance burningSand(int damage) {
        return DamageOverTime.state(DofusEffectRegistry.BURN, BURNING_SAND_TICKS, damage);
    }

    /** The burn of Flèche de Feu, doing this much damage in all, before the resistances of its target. */
    public static MobEffectInstance fireArrow(int damage) {
        return DamageOverTime.state(DofusEffectRegistry.BURN, FIRE_ARROW_TICKS, damage);
    }
}
