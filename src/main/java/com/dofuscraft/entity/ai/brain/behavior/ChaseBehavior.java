package com.dofuscraft.entity.ai.brain.behavior;

import com.dofuscraft.entity.DofusMobEntity;
import com.dofuscraft.entity.ai.Behavior;
import net.minecraft.world.entity.LivingEntity;

/**
 * Runs after the attack target, finding its way to it, until it is close enough to attack it ({@link #reach}) or
 * until there is no target anymore (lost, dead, too far, see {@link DofusMobEntity#getValidAttackTarget}): then it
 * stops, and the mob can tell which one happened from its target.
 */
public class ChaseBehavior extends Behavior {
    // the path to a moving target is worked out again this often
    private static final int REPATH_INTERVAL = 5;

    private double speed = 1;
    private double reach = 0.5;
    private double loseDistance = 24;
    private int repathCooldown;

    /** Multiplies the movement speed of the mob. */
    public ChaseBehavior speed(double speed) {
        this.speed = speed;
        return this;
    }

    /** Close enough to attack: at most this many blocks between its box and the one of its target, horizontally. */
    public ChaseBehavior reach(double reach) {
        this.reach = reach;
        return this;
    }

    /** Gives up a target farther than this many blocks. */
    public ChaseBehavior loseDistance(double loseDistance) {
        this.loseDistance = loseDistance;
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

        LivingEntity target = entity.getValidAttackTarget(this.loseDistance);
        if (target == null || gap(entity, target) <= this.reach) {
            this.stop(entity);
            return;
        }
        entity.getLookControl().setLookAt(target);
        if (--this.repathCooldown <= 0 || entity.getNavigation().isDone()) {
            this.repathCooldown = REPATH_INTERVAL;
            entity.getNavigation().moveTo(target, this.speed);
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
