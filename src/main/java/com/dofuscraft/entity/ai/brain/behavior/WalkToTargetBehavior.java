package com.dofuscraft.entity.ai.brain.behavior;

import com.dofuscraft.entity.DofusMobEntity;
import com.dofuscraft.entity.ai.Behavior;
import com.dofuscraft.fight.MovementPoints;
import net.minecraft.world.entity.LivingEntity;

/**
 * Walks to the attack target until close enough, then stops. Stops too once it has no target anymore (dead, out of its
 * fight, see {@link DofusMobEntity#getValidAttackTarget}): the mob can tell which one happened from its target.
 */
public class WalkToTargetBehavior extends Behavior {
    private int closeEnoughDistance = 3;
    private double speed = 1;

    @Override
    public void tick(DofusMobEntity entity) {
        super.tick(entity);

        LivingEntity attackTarget = entity.getValidAttackTarget();
        if (attackTarget == null) {
            this.stop(entity);
            return;
        }

        if (attackTarget.blockPosition().distManhattan(entity.blockPosition()) <= this.closeEnoughDistance) {
            this.stop(entity);
        }
        else {
            entity.getNavigation().moveTo(attackTarget, MovementPoints.gait(this.speed));
        }
    }

    @Override
    public void stop(DofusMobEntity entity) {
        super.stop(entity);

        entity.getNavigation().stop();
    }

    /** At this share of its running speed: 1, the default, runs (see MovementPoints#gait). */
    public WalkToTargetBehavior speed(double speed) {
        this.speed = speed;
        return this;
    }

    public WalkToTargetBehavior closeEnoughDistance(int distance) {
        this.closeEnoughDistance = distance;
        return this;
    }
}
