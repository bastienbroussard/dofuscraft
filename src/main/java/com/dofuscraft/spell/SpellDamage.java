package com.dofuscraft.spell;

import com.dofuscraft.Characteristic;
import com.dofuscraft.entity.DofusMobEntity;
import com.dofuscraft.network.DamageNumberPayload;
import com.dofuscraft.registry.DofusEffectRegistry;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.util.Mth;
import net.minecraft.util.RandomSource;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.player.Player;
import org.jetbrains.annotations.Nullable;

import java.util.List;

/**
 * The damage of the spells, like in Dofus: the value rolled for the spell, increased by the characteristic of its
 * element and the power of the caster in percent, plus its fixed damage of the element (and its critical damage on a
 * critical hit); then the target takes its resistances to the element off it, its fixed resistance first (and its
 * critical resistance on a critical hit), then its resistance in percent (all take more off when negative), and more if
 * it takes more damage (Dommages subis). Never below 0, rounded down once, at the end.
 */
public final class SpellDamage {
    // whether a spell is hurting something right now, on the server
    private static boolean hurting;

    private SpellDamage() {
    }

    /**
     * Whether the damage being dealt is the one of a spell: no knockback then (see SpellKnockbackMixin), only the spells
     * which push in Dofus do, by themselves.
     */
    public static boolean isHurting() {
        return hurting;
    }

    /** A hit: whether it is critical, and its damage. */
    public record Hit(boolean critical, int damage) {
    }

    /**
     * Hits a target with a spell cast by an entity (none when it is gone, e.g. the thrower of a rock unloaded: no
     * characteristics then), with the first rank of the spell: the one of the mobs.
     */
    public static Hit cast(@Nullable LivingEntity caster, LivingEntity target, Spell spell, DamageSource source) {
        return cast(caster, target, spell.element(), spell.ranks().getFirst(), source, target.getRandom());
    }

    public static Hit cast(@Nullable LivingEntity caster, LivingEntity target, Element element, Spell.Rank rank, DamageSource source,
                           RandomSource random) {
        boolean critical = random.nextInt(100) < criticalChance(caster, rank);
        return hurt(target, source, critical, line(caster, target, element, rank, critical, random));
    }

    /**
     * Hits a target with a spell of several lines of damage, each of its element (like Picore of the pink piwi, of Earth
     * and of Air), with their first rank: one critical roll for all, by the first line, and their damage added up into
     * a single hit (a second hit in the same tick would be lost to the invulnerability of the target after the first).
     */
    public static Hit cast(@Nullable LivingEntity caster, LivingEntity target, List<Spell> lines, DamageSource source) {
        return cast(caster, target, lines, rollCritical(caster, lines.getFirst(), target.getRandom()), 1, source);
    }

    /**
     * The same for a spell cast in a zone: critical or not for all its targets (rolled once, see rollCritical), its
     * damage this share of it (like in Dofus, less away from the middle of its zone).
     */
    public static Hit cast(@Nullable LivingEntity caster, LivingEntity target, List<Spell> lines, boolean critical, float share,
                           DamageSource source) {
        RandomSource random = target.getRandom();
        int damage = 0;
        for (Spell spell : lines) {
            damage += line(caster, target, spell.element(), spell.ranks().getFirst(), critical, random);
        }
        return hurt(target, source, critical, Mth.floor(damage * share));
    }

    /**
     * Hits a target with a rank of a spell cast in a zone: critical or not for all its targets (see rollCritical), its
     * damage multiplied by this (more than 1 for the Combo of the bombs of the Rogue).
     */
    public static Hit cast(@Nullable LivingEntity caster, LivingEntity target, Element element, Spell.Rank rank, boolean critical,
                           float multiplier, DamageSource source) {
        return hurt(target, source, critical, Mth.floor(line(caster, target, element, rank, critical, target.getRandom()) * multiplier));
    }

    /** Whether a cast of a rank of a spell is a critical hit, with the Critical characteristic of the caster. */
    public static boolean rollCritical(@Nullable LivingEntity caster, Spell.Rank rank, RandomSource random) {
        return random.nextInt(100) < criticalChance(caster, rank);
    }

    /** Whether a cast of a spell (by its first rank) is a critical hit, with the Critical characteristic of the caster. */
    public static boolean rollCritical(@Nullable LivingEntity caster, Spell spell, RandomSource random) {
        return random.nextInt(100) < criticalChance(caster, spell.ranks().getFirst());
    }

    /** The damage of a line of a spell to its target, rolled, after its resistances. */
    private static int line(@Nullable LivingEntity caster, LivingEntity target, Element element, Spell.Rank rank, boolean critical,
                            RandomSource random) {
        return Mth.floor(resisted(target, element, rawDamage(caster, element, rollBase(rank, critical, random), critical), critical));
    }

    /**
     * What damage of an element, its caster's characteristics already counted in, does to the target: its fixed
     * resistance taken off first, then its resistance in percent, times Dommages subis. Not rounded, never below 0: the
     * damage over time deals it bit by bit (see DamageOverTime).
     */
    public static float resisted(LivingEntity target, Element element, float damage, boolean critical) {
        int fixedResistance = element.getFixedResistance().getValue(target)
                + (critical ? Characteristic.CRITICAL_RESISTANCE.getValue(target) : 0);
        float resistance = Math.min(100, element.getResistance().getValue(target));
        float afterFixed = Math.max(0, damage - fixedResistance);
        return afterFixed * (1 - resistance / 100) * damageTaken(target);
    }

    /**
     * A value of a spell (its first rank) rolled for an entity casting it, with its characteristics, before the
     * resistances: what a state dealing it later keeps (see DamageOverTime).
     */
    public static int roll(@Nullable LivingEntity caster, Spell spell, boolean critical, RandomSource random) {
        return damage(caster, spell.element(), rollBase(spell.ranks().getFirst(), critical, random), critical);
    }

    private static int rollBase(Spell.Rank rank, boolean critical, RandomSource random) {
        return critical
                ? random.nextIntBetweenInclusive(rank.minCriticalDamage(), rank.maxCriticalDamage())
                : random.nextIntBetweenInclusive(rank.minDamage(), rank.maxDamage());
    }

    /** Takes this much health off the target, its resistances already counted in. */
    static Hit hurt(LivingEntity target, DamageSource source, boolean critical, int damage) {
        if (critical) {
            DamageNumberPayload.markCriticalHit(target);
        }
        if (target.level() instanceof ServerLevel level) {
            // one can answer another: the quills of a prespic hit
            boolean outer = hurting;
            boolean pushed = target.syncVelocity;
            hurting = true;
            try {
                if (target.hurtServer(level, source, damage) && damage > 0 && target instanceof DofusMobEntity mob) {
                    mob.flinch();
                }
            } finally {
                hurting = outer;
            }
            // Minecraft sends a player hurt his speed as the server knows it, none when he runs: he would stop dead
            if (target instanceof Player) {
                target.syncVelocity = pushed;
            }
        }
        return new Hit(critical, damage);
    }

    /** Dommages subis (Bond of the Iop): the damage multiplied by its percent more, all of it. */
    private static float damageTaken(LivingEntity target) {
        MobEffectInstance effect = target.getEffect(DofusEffectRegistry.DAMAGE_TAKEN);
        return effect != null ? 1 + DofusEffectRegistry.percentOf(effect) / 100f : 1;
    }

    /** In percent: the one of the spell plus the Critical characteristic of the caster. */
    public static int criticalChance(@Nullable LivingEntity caster, Spell.Rank rank) {
        return Mth.clamp(rank.criticalChance() + (caster != null ? Characteristic.CRITICAL.getValue(caster) : 0), 0, 100);
    }

    /** What a value of the spell does when cast by this entity, before the resistances: what its tooltip shows. */
    public static int damage(@Nullable LivingEntity caster, Element element, int base, boolean critical) {
        return Math.max(0, Mth.floor(rawDamage(caster, element, base, critical)));
    }

    private static float rawDamage(@Nullable LivingEntity caster, Element element, int base, boolean critical) {
        if (caster == null) {
            return base;
        }
        // negative characteristics can bring the bonus down to nothing, not below
        float multiplier = Math.max(0, 1 + (element.getStat().getValue(caster) + Characteristic.POWER.getValue(caster)) / 100f);
        int fixed = element.getDamage().getValue(caster) + (critical ? Characteristic.CRITICAL_DAMAGE.getValue(caster) : 0);
        return base * multiplier + fixed;
    }
}
