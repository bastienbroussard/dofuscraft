package com.dofuscraft.entity.ai.brain.behavior;

import com.dofuscraft.entity.DofusMobEntity;
import com.dofuscraft.entity.ai.Behavior;
import com.dofuscraft.entity.ai.MemoryCell;
import com.dofuscraft.fight.MovementPoints;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.level.pathfinder.Path;
import net.minecraft.world.phys.Vec3;

/**
 * Walks sideways relative to the attack target, never towards it: a few blocks across the line between the two,
 * to come at it from another angle (e.g. to get out of the line of the statue it just ran into). Stops once there,
 * when it can't get there, or after {@link #maxDuration} ticks.
 */
public class StrafeBehavior extends Behavior {
    private static final int ATTEMPTS = 6;
    // at most this much away from the target, besides going sideways
    private static final double MAX_AWAY_ANGLE = Math.toRadians(30);

    private double minDistance = 4;
    private double maxDistance = 7;
    private double speed = 1;
    private int maxDuration = 70;

    private int ticks;
    private boolean finished;

    @Override
    public void start(DofusMobEntity entity) {
        super.start(entity);

        this.ticks = 0;
        this.finished = !(entity.getDofusBrain().getMemory(MemoryCell.ATTACK_TARGET) instanceof LivingEntity target)
                || !this.walkSideways(entity, target);
    }

    private boolean walkSideways(DofusMobEntity entity, LivingEntity target) {
        Vec3 toTarget = new Vec3(target.getX() - entity.getX(), 0, target.getZ() - entity.getZ());
        if (toTarget.lengthSqr() < 1e-4) {
            return false;
        }
        toTarget = toTarget.normalize();
        Vec3 across = new Vec3(-toTarget.z, 0, toTarget.x);
        int side = entity.getRandom().nextBoolean() ? 1 : -1;
        for (int attempt = 0; attempt < ATTEMPTS; attempt++, side = -side) {
            double away = entity.getRandom().nextDouble() * MAX_AWAY_ANGLE;
            Vec3 direction = across.scale(side * Math.cos(away)).subtract(toTarget.scale(Math.sin(away)));
            double distance = this.minDistance + entity.getRandom().nextDouble() * (this.maxDistance - this.minDistance);
            Vec3 destination = entity.position().add(direction.scale(distance));
            Path path = entity.getNavigation().createPath(destination.x, destination.y, destination.z, 1);
            if (path != null && path.canReach()) {
                return entity.getNavigation().moveTo(path, MovementPoints.gait(this.speed));
            }
        }
        return false;
    }

    @Override
    public void tick(DofusMobEntity entity) {
        super.tick(entity);

        if (this.finished || entity.getNavigation().isDone() || ++this.ticks >= this.maxDuration) {
            entity.getNavigation().stop();
            this.finished = true;
            this.stop(entity);
        }
    }

    /** Blocks it walks, picked at random between the two. */
    public StrafeBehavior distance(double min, double max) {
        this.minDistance = min;
        this.maxDistance = max;
        return this;
    }

    /** At this share of its running speed: 1, the default, runs (see MovementPoints#gait). */
    public StrafeBehavior speed(double speed) {
        this.speed = speed;
        return this;
    }

    public StrafeBehavior maxDuration(int ticks) {
        this.maxDuration = ticks;
        return this;
    }
}
