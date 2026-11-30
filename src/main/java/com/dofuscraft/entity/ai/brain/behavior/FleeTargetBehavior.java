package com.dofuscraft.entity.ai.brain.behavior;

import com.dofuscraft.entity.DofusMobEntity;
import com.dofuscraft.entity.ai.Behavior;
import com.dofuscraft.entity.ai.MemoryCell;
import net.minecraft.entity.LivingEntity;
import net.minecraft.entity.ai.NoPenaltyTargeting;
import net.minecraft.util.math.Vec3d;

public class FleeTargetBehavior extends Behavior {
    private static final int MAX_ATTEMPTS = 5;

    private int fleeDistance = 5;

    @Override
    public void start(DofusMobEntity entity) {
        super.start(entity);

        var attackTarget = (LivingEntity) entity.getDofusBrain().getMemory(MemoryCell.ATTACK_TARGET);
        if (attackTarget == null) {
            return;
        }

        // a cornered mob may have nowhere to go: give up after a few tries instead of freezing the server
        Vec3d walkTarget = null;
        for (int attempt = 0; attempt < MAX_ATTEMPTS && walkTarget == null; attempt++) {
            walkTarget = NoPenaltyTargeting.findFrom(entity, this.fleeDistance, 10, attackTarget.getEntityPos());
        }

        // without a target the navigation stays idle, so tick() ends the behavior right away
        if (walkTarget != null) {
            entity.getNavigation().startMovingTo(walkTarget.x, walkTarget.y, walkTarget.z, 0.5f);
        }
    }

    @Override
    public void tick(DofusMobEntity entity) {
        super.tick(entity);

        if (entity.getNavigation().isIdle()) {
            this.stop(entity);
        }
    }

    public FleeTargetBehavior fleeDistance(int distance) {
        this.fleeDistance = distance;
        return this;
    }
}
