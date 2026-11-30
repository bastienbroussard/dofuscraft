package com.dofuscraft.spell;

import com.dofuscraft.Characteristic;
import net.minecraft.util.Mth;
import net.minecraft.util.RandomSource;
import net.minecraft.world.entity.LivingEntity;

/**
 * The damage of the spells, like in Dofus: the value rolled for the spell, increased by the characteristic of its
 * element and the power of the caster in percent, plus its fixed damage of the element (and its critical damage on a
 * critical hit). The resistances of the target, to come, will then take a fixed amount off and then a percentage.
 */
public final class SpellDamage {
    private SpellDamage() {
    }

    /** A hit: whether it is critical, and its damage. */
    public record Hit(boolean critical, int damage) {
    }

    /** Rolls a hit of a rank of a spell cast by an entity. */
    public static Hit roll(LivingEntity caster, Element element, Spell.Rank rank, RandomSource random) {
        boolean critical = random.nextInt(100) < criticalChance(caster, rank);
        int base = critical
                ? random.nextIntBetweenInclusive(rank.minCriticalDamage(), rank.maxCriticalDamage())
                : random.nextIntBetweenInclusive(rank.minDamage(), rank.maxDamage());
        return new Hit(critical, damage(caster, element, base, critical));
    }

    /** In percent: the one of the spell plus the Critical characteristic of the caster. */
    public static int criticalChance(LivingEntity caster, Spell.Rank rank) {
        return Mth.clamp(rank.criticalChance() + Characteristic.CRITICAL.getValue(caster), 0, 100);
    }

    /** What a value of the spell does when cast by this entity: also what its tooltip shows. */
    public static int damage(LivingEntity caster, Element element, int base, boolean critical) {
        // negative characteristics can bring the bonus down to nothing, not below
        float multiplier = Math.max(0, 1 + (element.getStat().getValue(caster) + Characteristic.POWER.getValue(caster)) / 100f);
        int fixed = element.getDamage().getValue(caster) + (critical ? Characteristic.CRITICAL_DAMAGE.getValue(caster) : 0);
        return Math.max(0, Mth.floor(base * multiplier + fixed));
    }
}
