package com.dofuscraft.entity.ai.brain.behavior;

import com.dofuscraft.entity.DofusMobEntity;
import com.dofuscraft.entity.ai.Behavior;
import com.dofuscraft.entity.ai.MemoryCell;
import com.dofuscraft.fight.MovementPoints;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.util.DefaultRandomPos;
import net.minecraft.world.phys.Vec3;

public class FleeTargetBehavior extends Behavior {
    private static final int MAX_ATTEMPTS = 5;

    private int fleeDistance = 5;
    private double speed = 1;

    @Override
    public void start(DofusMobEntity entity) {
        super.start(entity);

        var attackTarget = (LivingEntity) entity.getDofusBrain().getMemory(MemoryCell.ATTACK_TARGET);
        if (attackTarget == null) {
            return;
        }

        // a cornered mob may have nowhere to go: give up after a few tries instead of freezing the server
        Vec3 walkTarget = null;
        for (int attempt = 0; attempt < MAX_ATTEMPTS && walkTarget == null; attempt++) {
            walkTarget = DefaultRandomPos.getPosAway(entity, this.fleeDistance, 10, attackTarget.position());
        }

        // without a target the navigation stays idle, so tick() ends the behavior right away
        if (walkTarget != null) {
            entity.getNavigation().moveTo(walkTarget.x, walkTarget.y, walkTarget.z, MovementPoints.gait(this.speed));
        }
    }

    @Override
    public void tick(DofusMobEntity entity) {
        super.tick(entity);

        if (entity.getNavigation().isDone()) {
            this.stop(entity);
        }
    }

    /** At this share of its running speed: 1, the default, runs (see MovementPoints#gait). */
    public FleeTargetBehavior speed(double speed) {
        this.speed = speed;
        return this;
    }

    public FleeTargetBehavior fleeDistance(int distance) {
        this.fleeDistance = distance;
        return this;
    }
}
