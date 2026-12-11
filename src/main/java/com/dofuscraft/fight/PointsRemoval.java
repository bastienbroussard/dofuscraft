package com.dofuscraft.fight;

import com.dofuscraft.Characteristic;
import com.dofuscraft.mixin.MobEffectInstanceAccessor;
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
 * The formula Ankama gave for both kinds of points (its devblog, 19/08/2008), the wisdom since turned into the
 * reduction and the parry; the same in Dofus 3. The points lost show above the target, see DamageNumberPayload.
 */
public final class PointsRemoval {
    private static final double MIN_CHANCE = 0.1;
    private static final double MAX_CHANCE = 0.9;
    private static final int WISDOM_PER_POINT = 10;

    private PointsRemoval() {
    }

    /**
     * Rolls the points a spell takes off its target and takes them off for the time of the spell, on top of the ones it
     * already lost: down to none left, the formula making the last ones hard to get. Each removal goes on its own, like
     * in Dofus: these come back once the time of the spell is over, the ones lost before in their own time. Nothing
     * changes when it kept them all. Returns how many it lost.
     */
    public static int takeOff(LivingEntity target, Spell.Removal removal, @Nullable Entity caster) {
        Holder<MobEffect> effect = DofusEffectRegistry.lossOf(removal.points());
        int lostBefore = DofusEffectRegistry.pointsTakenOff(target, effect);
        int total = full(target, removal.points());
        int left = total - Math.min(total, lostBefore);
        int lost = roll(reduction(caster instanceof LivingEntity living ? living : null, removal.points()),
                parry(target, removal.points()), left, total, removal.amount(), target.getRandom());
        if (lost > 0) {
            target.forceAddEffect(stack(effect, target.getEffect(effect), removal.ticks(), lost), caster);
            DamageNumberPayload.pointsLost(target, removal.points(), lost);
        }
        return lost;
    }

    /**
     * The effect of this many more points lost for this long, with the removals going on: as many points as they all take
     * off now, then falling back to the fewer ones of the removals left as each one is over.
     */
    private static MobEffectInstance stack(Holder<MobEffect> effect, @Nullable MobEffectInstance before, int ticks, int lost) {
        if (before == null) {
            return new MobEffectInstance(effect, ticks, lost - 1);
        }
        int points = before.getAmplifier() + 1;
        if (!before.endsWithin(ticks)) {
            // over before the ones there now
            return new MobEffectInstance(effect, ticks, points + lost - 1, false, true, true, before);
        }
        MobEffectInstance next = ((MobEffectInstanceAccessor) before).dofuscraft$getHiddenEffect();
        MobEffectInstance after = before.getDuration() < ticks ? stack(effect, next, ticks, lost) : next;
        return new MobEffectInstance(effect, before.getDuration(), points + lost - 1, false, true, true, after);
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
