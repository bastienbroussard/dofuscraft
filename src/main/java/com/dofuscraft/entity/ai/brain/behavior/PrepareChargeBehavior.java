package com.dofuscraft.entity.ai.brain.behavior;

import com.dofuscraft.entity.DofusMobEntity;
import com.dofuscraft.entity.ai.Behavior;
import com.dofuscraft.entity.ai.MemoryCell;
import net.minecraft.entity.LivingEntity;
import net.minecraft.util.math.MathHelper;

/**
 * Stands still for a while before a charge, turning to face the attack target: the time for the mob to show it is
 * about to charge, and for the players to take cover.
 */
public class PrepareChargeBehavior extends Behavior {
    private final int duration;
    private float turnSpeed = 15;
    private int ticks;

    public PrepareChargeBehavior(int duration) {
        this.duration = duration;
    }

    @Override
    public void start(DofusMobEntity entity) {
        super.start(entity);

        this.ticks = 0;
        entity.getNavigation().stop();
    }

    @Override
    public void tick(DofusMobEntity entity) {
        super.tick(entity);

        if (entity.getDofusBrain().getMemory(MemoryCell.ATTACK_TARGET) instanceof LivingEntity target && target.isAlive()) {
            float wanted = DofusMobEntity.yawTowards(entity.getEntityPos(), target.getEntityPos());
            entity.setFacing(MathHelper.stepUnwrappedAngleTowards(entity.getYaw(), wanted, this.turnSpeed));
        }

        if (++this.ticks == this.duration) {
            this.stop(entity);
        }
    }

    /** Degrees per tick it turns to face its target. */
    public PrepareChargeBehavior turnSpeed(float degreesPerTick) {
        this.turnSpeed = degreesPerTick;
        return this;
    }
}
