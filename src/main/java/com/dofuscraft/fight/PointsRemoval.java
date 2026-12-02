package com.dofuscraft.fight;

import com.dofuscraft.Characteristic;
import com.dofuscraft.network.DamageNumberPayload;
import com.dofuscraft.registry.DofusEffectRegistry;
import com.dofuscraft.spell.ActionPoints;
import com.dofuscraft.spell.Spell;
import net.minecraft.core.Holder;
import net.minecraft.util.Mth;
import net.minecraft.util.RandomSource;
import net.minecraft.world.effect.MobEffect;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.LivingEntity;
import org.jetbrains.annotations.Nullable;

/**
 * The action and movement points a spell takes off its target, like in Dofus: not always all of them. Each point is
 * rolled in turn, taken off with a chance of half the reduction of the caster over the parry of the target, times the
 * share of its points the target still has: the more it lost, the harder it is to take more off. Never below 10 %,
 * never above 90 %. The reduction and the parry of an entity are a point per 10 wisdom, plus its characteristic
 * (AP_REDUCTION, MP_PARRY...: from its equipment for a player, from its grade for a mob), 1 at least.
 * <p>
 * The formula found by the players of Dofus 2 (Ankama never gave it), the same in Dofus 3. The points lost show above
 * the target, see DamageNumberPayload.
 */
public final class PointsRemoval {
    private static final double MIN_CHANCE = 0.1;
    private static final double MAX_CHANCE = 0.9;
    private static final int WISDOM_PER_POINT = 10;

    private PointsRemoval() {
    }

    /**
     * Rolls the points a spell takes off its target and takes them off for the time of the spell, on top of the ones it
     * already lost to the same effect, up to max in all: all of them for the whole time again, like the removals of
     * Dofus adding up in a turn. Nothing changes when it kept them all. Returns how many it lost.
     */
    public static int takeOff(LivingEntity target, Spell.Removal removal, int amount, int max, @Nullable Entity caster) {
        Holder<MobEffect> effect = DofusEffectRegistry.lossOf(removal.points());
        int lostBefore = DofusEffectRegistry.pointsTakenOff(target, effect);
        int total = full(target, removal.points());
        int left = total - Math.min(total, lostBefore);
        int lost = roll(reduction(caster instanceof LivingEntity living ? living : null, removal.points()),
                parry(target, removal.points()), left, total, Math.min(amount, max - lostBefore), target.getRandom());
        if (lost > 0) {
            target.addEffect(new MobEffectInstance(effect, removal.ticks(), lostBefore + lost - 1), caster);
            DamageNumberPayload.pointsLost(target, removal.points(), lost);
        }
        return lost;
    }

    /**
     * How many of these points are taken off: each rolled with {@link #chance}, the target having a point less after
     * each one it lost. left: the points it still has, of total.
     */
    public static int roll(int reduction, int parry, int left, int total, int amount, RandomSource random) {
        int lost = 0;
        for (int i = 0; i < amount && left > 0; i++) {
            if (random.nextDouble() < chance(reduction, parry, left, total)) {
                lost++;
                left--;
            }
        }
        return lost;
    }

    /** The chance of taking a point off a target with this parry, which still has left of its total points. */
    public static double chance(int reduction, int parry, int left, int total) {
        if (total <= 0) {
            return 0;
        }
        double chance = 0.5 * Math.max(1, reduction) / Math.max(1, parry) * left / total;
        return Mth.clamp(chance, MIN_CHANCE, MAX_CHANCE);
    }

    /** The reduction of these points by an entity (none when it is gone, like the shooter of an arrow unloaded): 1 then. */
    public static int reduction(@Nullable LivingEntity caster, Characteristic points) {
        if (caster == null) {
            return 1;
        }
        return Math.max(1, value(caster, points == Characteristic.ACTION_POINTS ? Characteristic.AP_REDUCTION : Characteristic.MP_REDUCTION));
    }

    /** The parry of these points by an entity. */
    public static int parry(LivingEntity target, Characteristic points) {
        return Math.max(1, value(target, points == Characteristic.ACTION_POINTS ? Characteristic.AP_PARRY : Characteristic.MP_PARRY));
    }

    /**
     * What an entity has of a reduction or a parry (AP_REDUCTION, MP_PARRY...), as its characteristics show it: a point
     * per 10 wisdom plus the characteristic. The rolls count it as 1 at least.
     */
    public static int value(LivingEntity entity, Characteristic stat) {
        return fromWisdom(entity) + stat.getValue(entity);
    }

    /** The reduction and the parry of each kind of points an entity gets from its wisdom. */
    public static int fromWisdom(LivingEntity entity) {
        return Characteristic.WISDOM.getValue(entity) / WISDOM_PER_POINT;
    }

    /** How many of these points it has when it lost none. */
    private static int full(LivingEntity entity, Characteristic points) {
        return points == Characteristic.ACTION_POINTS ? ActionPoints.max(entity) : MovementPoints.max(entity);
    }
}
