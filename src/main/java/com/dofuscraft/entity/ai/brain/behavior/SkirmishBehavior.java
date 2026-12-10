package com.dofuscraft.entity.ai.brain.behavior;

import com.dofuscraft.entity.DofusMobEntity;
import com.dofuscraft.entity.ai.Behavior;
import com.dofuscraft.fight.MovementPoints;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.LivingEntity;
import com.dofuscraft.entity.ai.navigation.FinePathNavigation;
import com.dofuscraft.spell.RogueSpells;
import net.minecraft.world.entity.ai.util.DefaultRandomPos;
import net.minecraft.world.phys.Vec3;
import org.jetbrains.annotations.Nullable;

import java.util.function.BiPredicate;

/**
 * Keeps its distance from the attack target, to attack it from afar: comes closer when farther than the
 * {@link #distance band}, backs away when closer, stands facing it in between. Stops when there is no target anymore
 * (dead, out of its fight) or when {@link #until} says it can attack: the mob tells which one happened from its
 * target, like with ChaseBehavior. It doesn't stand in a wall of fire of a Rogue: it gets out of it first.
 */
public class SkirmishBehavior extends Behavior {
    // the path is worked out again this often while it moves
    private static final int REPATH_INTERVAL = 10;
    // how far it backs away at once, in blocks
    private static final int BACK_AWAY_DISTANCE = 6;
    private static final int BACK_AWAY_HEIGHT = 3;
    // it gets back into the band by this much, so as not to stop and go at its edges
    private static final double MARGIN = 0.75;
    // degrees per tick it turns to face its target while standing
    private static final float TURN_SPEED = 15;

    private enum Move { HOLD, CLOSE_IN, BACK_AWAY, LEAVE_FIRE }

    private double minDistance = 4;
    private double maxDistance = 7;
    private double speed = 1;
    @Nullable
    private BiPredicate<DofusMobEntity, LivingEntity> until;

    private Move move = Move.HOLD;
    private int repathCooldown;

    /** The distances to its target it keeps between, from the middle of the one to the middle of the other. */
    public SkirmishBehavior distance(double min, double max) {
        this.minDistance = min;
        this.maxDistance = max;
        return this;
    }

    /** At this share of its running speed: 1, the default, runs (see MovementPoints#gait). */
    public SkirmishBehavior speed(double speed) {
        this.speed = speed;
        return this;
    }

    /**
     * Stops as soon as this is true of the mob and its target, e.g. once it can attack it. It should then start doing
     * something else: it would stop again every tick.
     */
    public SkirmishBehavior until(BiPredicate<DofusMobEntity, LivingEntity> condition) {
        this.until = condition;
        return this;
    }

    @Override
    public void start(DofusMobEntity entity) {
        super.start(entity);
        this.move = Move.HOLD;
        this.repathCooldown = 0;
    }

    @Override
    public void tick(DofusMobEntity entity) {
        super.tick(entity);

        LivingEntity target = entity.getValidAttackTarget();
        if (target == null || (this.until != null && this.until.test(entity, target))) {
            this.move = Move.HOLD;
            entity.getNavigation().stop();
            this.stop(entity);
            return;
        }
        entity.getLookControl().setLookAt(target);

        double distance = Math.hypot(target.getX() - entity.getX(), target.getZ() - entity.getZ());
        Move wanted;
        // the margin at its size, like its distances, given at its size by its class
        double margin = MARGIN * entity.getScale();
        if (distance > this.maxDistance - (this.move == Move.CLOSE_IN ? margin : 0)) {
            wanted = Move.CLOSE_IN;
        } else if (distance < this.minDistance + (this.move == Move.BACK_AWAY ? margin : 0)) {
            wanted = Move.BACK_AWAY;
        } else {
            wanted = Move.HOLD;
        }
        Vec3 wayOut = wanted == Move.HOLD ? RogueSpells.wayOutOfFire(entity) : null;
        if (wayOut != null) {
            wanted = Move.LEAVE_FIRE;
        }
        if (wanted != this.move) {
            this.move = wanted;
            this.repathCooldown = 0;
        }

        switch (this.move) {
            case HOLD -> {
                entity.getNavigation().stop();
                float yaw = DofusMobEntity.yawTowards(entity.position(), target.position());
                entity.setFacing(Mth.approachDegrees(entity.getYRot(), yaw, TURN_SPEED));
            }
            case LEAVE_FIRE -> {
                if (--this.repathCooldown <= 0 || entity.getNavigation().isDone()) {
                    this.repathCooldown = REPATH_INTERVAL;
                    entity.getNavigation().moveTo(wayOut.x, wayOut.y, wayOut.z, 0, MovementPoints.gait(this.speed));
                }
            }
            case CLOSE_IN -> {
                if (--this.repathCooldown <= 0 || entity.getNavigation().isDone()) {
                    this.repathCooldown = REPATH_INTERVAL;
                    entity.getNavigation().moveTo(target, MovementPoints.gait(this.speed));
                }
            }
            case BACK_AWAY -> {
                if (--this.repathCooldown <= 0 || entity.getNavigation().isDone()) {
                    this.repathCooldown = REPATH_INTERVAL;
                    Vec3 away = entity.getNavigation() instanceof FinePathNavigation
                            ? FinePathNavigation.spotAway(entity, BACK_AWAY_DISTANCE * entity.getScale(), target.position())
                            : DefaultRandomPos.getPosAway(entity, BACK_AWAY_DISTANCE, BACK_AWAY_HEIGHT, target.position());
                    if (away != null) {
                        entity.getNavigation().moveTo(away.x, away.y, away.z, MovementPoints.gait(this.speed));
                    }
                }
            }
        }
    }
}
