package com.dofuscraft.entity.ai.brain.behavior;

import com.dofuscraft.entity.DofusMobEntity;
import com.dofuscraft.entity.ai.Behavior;
import com.dofuscraft.entity.ai.navigation.FinePathNavigation;
import com.dofuscraft.fight.MovementPoints;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.navigation.PathNavigation;
import org.jetbrains.annotations.Nullable;

import java.util.function.BiPredicate;

/**
 * Runs after the attack target, finding its way to it, until it is close enough to attack it ({@link #reach}), until
 * there is no target anymore (dead, out of its fight, see {@link DofusMobEntity#getValidAttackTarget}), or until it can
 * do something else on the way ({@link #until}, e.g. attack from afar): then it stops, and the mob can tell which one
 * happened from its target.
 */
public class ChaseBehavior extends Behavior {
    // the path to a moving target is worked out again this often
    private static final int REPATH_INTERVAL = 5;
    // a path ends up to a block away from its target: this close (between their boxes), it goes straight at it, without
    // walking into it
    private static final double STRAIGHT_GAP = 1.5;
    private static final double STAND_GAP = 0.3;

    private double speed = 1;
    private double reach = 0.5;
    @Nullable
    private BiPredicate<DofusMobEntity, LivingEntity> until;
    private int repathCooldown;

    /** At this share of its running speed: 1, the default, runs (see MovementPoints#gait). */
    public ChaseBehavior speed(double speed) {
        this.speed = speed;
        return this;
    }

    /** Close enough to attack: at most this many blocks between its box and the one of its target, horizontally. */
    public ChaseBehavior reach(double reach) {
        this.reach = reach;
        return this;
    }

    /**
     * Also stops as soon as this is true of the mob and its target, e.g. once it can attack it from where it is. It
     * should then start doing something else: the chase would stop again every tick.
     */
    public ChaseBehavior until(BiPredicate<DofusMobEntity, LivingEntity> condition) {
        this.until = condition;
        return this;
    }

    @Override
    public void start(DofusMobEntity entity) {
        super.start(entity);
        this.repathCooldown = 0;
    }

    @Override
    public void tick(DofusMobEntity entity) {
        super.tick(entity);

        LivingEntity target = entity.getValidAttackTarget();
        if (target == null || gap(entity, target) <= this.reach || (this.until != null && this.until.test(entity, target))) {
            this.stop(entity);
            return;
        }
        entity.getLookControl().setLookAt(target);
        PathNavigation navigation = entity.getNavigation();
        if (navigation.isDone() && !(navigation instanceof FinePathNavigation) && gap(entity, target) <= STRAIGHT_GAP
                && Math.abs(target.getY() - entity.getY()) < 1) {
            if (gap(entity, target) > STAND_GAP) {
                entity.getMoveControl().setWantedPosition(target.getX(), target.getY(), target.getZ(), MovementPoints.gait(this.speed));
            }
            return;
        }
        if (--this.repathCooldown <= 0 || navigation.isDone()) {
            this.repathCooldown = REPATH_INTERVAL;
            navigation.moveTo(target, MovementPoints.gait(this.speed));
        }
    }

    @Override
    public void stop(DofusMobEntity entity) {
        super.stop(entity);
        entity.getNavigation().stop();
    }

    /** Horizontal distance between the boxes of two entities, in blocks (negative when they overlap). */
    public static double gap(LivingEntity a, LivingEntity b) {
        double dx = a.getX() - b.getX();
        double dz = a.getZ() - b.getZ();
        return Math.sqrt(dx * dx + dz * dz) - (a.getBbWidth() + b.getBbWidth()) / 2;
    }
}
