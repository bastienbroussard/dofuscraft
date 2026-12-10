package com.dofuscraft.entity.ai.brain.behavior;

import com.dofuscraft.entity.DofusMobEntity;
import com.dofuscraft.entity.ai.Behavior;
import com.dofuscraft.fight.Fight;
import com.dofuscraft.fight.MovementPoints;
import com.dofuscraft.spell.RogueSpells;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.ClipContext;
import net.minecraft.world.phys.HitResult;
import net.minecraft.world.phys.Vec3;
import org.jetbrains.annotations.Nullable;

import java.util.List;
import java.util.function.BiPredicate;

/**
 * Runs away from all the players of its fight, not only from its target (the Kankreblath): as soon as one comes within
 * {@link #distance its least distance}, it picks the best spot around it to run to, far from every player, in sight of
 * its target, not in a corner, without running past a player unless it has no other way out. Left alone, it stands
 * facing its target and moves now and then; it comes back when its target is too far or out of its sight. It doesn't
 * stand in a wall of fire of a Rogue: it gets out of it first. Stops when there is no target anymore or when
 * {@link #until} says it can attack, like SkirmishBehavior.
 */
public class KeepAwayBehavior extends Behavior {
    // degrees per tick it turns to face its target while standing
    private static final float TURN_SPEED = 15;
    // it thinks again of where to run this often at most, while threatened; and moves after standing this long if not
    private static final int RETHINK_TICKS = 8;
    private static final int MIN_STAND_TICKS = 50;
    private static final int MAX_STAND_TICKS = 110;
    // the spots it looks at: this many directions, at these shares of its greatest distance
    private static final int DIRECTIONS = 20;
    private static final double[] REACHES = {0.35, 0.7, 1.05};
    // a straight line to a spot is looked at this high, in blocks at its size: walls stop it, not the small objects it
    // goes round
    private static final double LOOK_HEIGHT = 7;
    // how close to a spot a wall is for it to feel cornered there, in shares of its least distance, and the share of its
    // distances each wall around counts for
    private static final double CORNER_REACH = 0.6;
    private static final int CORNER_DIRECTIONS = 8;
    private static final double CORNER_COST = 0.06;

    private double minDistance = 4;
    private double maxDistance = 7;
    private double speed = 1;
    @Nullable
    private BiPredicate<DofusMobEntity, LivingEntity> until;

    private int rethinkCooldown;
    private int standTicks;

    /** It runs when a player is closer than {@code min}, and stays within {@code max} of its target when it can. */
    public KeepAwayBehavior distance(double min, double max) {
        this.minDistance = min;
        this.maxDistance = max;
        return this;
    }

    /** At this share of its running speed: 1, the default, runs (see MovementPoints#gait). */
    public KeepAwayBehavior speed(double speed) {
        this.speed = speed;
        return this;
    }

    /** Stops as soon as this is true of the mob and its target, e.g. once it can attack it. */
    public KeepAwayBehavior until(BiPredicate<DofusMobEntity, LivingEntity> condition) {
        this.until = condition;
        return this;
    }

    @Override
    protected void start(DofusMobEntity entity) {
        super.start(entity);
        this.rethinkCooldown = 0;
        this.standTicks = this.standFor(entity);
    }

    @Override
    protected void tick(DofusMobEntity entity) {
        super.tick(entity);

        LivingEntity target = entity.getValidAttackTarget();
        if (target == null || (this.until != null && this.until.test(entity, target))) {
            entity.getNavigation().stop();
            this.stop(entity);
            return;
        }
        entity.getLookControl().setLookAt(target);

        List<? extends LivingEntity> threats = threats(entity, target);
        boolean running = !entity.getNavigation().isDone();
        boolean threatened = closest(entity.position(), threats) < this.minDistance;
        boolean lost = horizontalDistance(entity.position(), target.position()) > this.maxDistance || !entity.hasLineOfSight(target);
        if (!running && !threatened) {
            this.standTicks--;
        }
        Vec3 wayOut = running ? null : RogueSpells.wayOutOfFire(entity);
        if (wayOut != null) {
            entity.getNavigation().moveTo(wayOut.x, wayOut.y, wayOut.z, 0, MovementPoints.gait(this.speed));
        } else if (--this.rethinkCooldown <= 0 && (threatened || (!running && (lost || this.standTicks <= 0)))) {
            this.rethinkCooldown = RETHINK_TICKS;
            this.standTicks = this.standFor(entity);
            Vec3 spot = this.spot(entity, target, threats);
            if (spot != null) {
                entity.getNavigation().moveTo(spot.x, spot.y, spot.z, MovementPoints.gait(this.speed));
            }
        }
        if (entity.getNavigation().isDone()) {
            float yaw = DofusMobEntity.yawTowards(entity.position(), target.position());
            entity.setFacing(Mth.approachDegrees(entity.getYRot(), yaw, TURN_SPEED));
        }
    }

    private int standFor(DofusMobEntity entity) {
        return entity.getRandom().nextIntBetweenInclusive(MIN_STAND_TICKS, MAX_STAND_TICKS);
    }

    private static List<? extends LivingEntity> threats(DofusMobEntity entity, LivingEntity target) {
        Fight fight = entity.getFight();
        List<? extends Player> players = fight != null ? fight.participants() : List.of();
        return players.isEmpty() ? List.of(target) : players;
    }

    /** The best spot to run to among the ones around it, null when the best is to stay where it is. */
    @Nullable
    private Vec3 spot(DofusMobEntity entity, LivingEntity target, List<? extends LivingEntity> threats) {
        Vec3 from = entity.position();
        double turn = entity.getRandom().nextDouble() * Math.PI * 2;
        Vec3 best = null;
        // it runs as soon as another spot is better at all when a player is close, not for a trifle otherwise
        double bestScore = this.score(entity, from, from, target, threats)
                + (closest(from, threats) < this.minDistance ? 0 : -this.minDistance);
        for (double reach : REACHES) {
            for (int k = 0; k < DIRECTIONS; k++) {
                double angle = turn + Math.PI * 2 * k / DIRECTIONS;
                double distance = this.maxDistance * reach;
                Vec3 spot = from.add(Math.cos(angle) * distance, 0, Math.sin(angle) * distance);
                if (!isClear(entity, from, spot)) {
                    continue;
                }
                double score = this.score(entity, from, spot, target, threats);
                if (score > bestScore) {
                    bestScore = score;
                    best = spot;
                }
            }
        }
        return best;
    }

    // how good a spot is, in blocks: how far from the players it is, as far as that matters
    private double score(DofusMobEntity entity, Vec3 from, Vec3 spot, LivingEntity target, List<? extends LivingEntity> threats) {
        double wanted = (this.minDistance + this.maxDistance) / 2;
        double score = Math.min(closest(spot, threats), wanted) * 2;
        // not running past a player to get there
        double passing = this.minDistance / 2;
        for (LivingEntity threat : threats) {
            double gap = distanceToLine(threat.position(), from, spot);
            double now = horizontalDistance(from, threat.position());
            if (gap < passing && gap < now - 1.0E-3) {
                score -= (passing - gap) * 2;
            }
        }
        score -= Math.max(0, horizontalDistance(spot, target.position()) - this.maxDistance);
        if (!isClear(entity, spot, target.position())) {
            score -= this.minDistance / 2;
        }
        score -= horizontalDistance(from, spot) * 0.15;
        if (RogueSpells.burns(entity, entity.getBoundingBox().move(spot.subtract(entity.position())))) {
            score -= this.maxDistance * 2;
        }
        for (int k = 0; k < CORNER_DIRECTIONS; k++) {
            double angle = Math.PI * 2 * k / CORNER_DIRECTIONS;
            double reach = this.minDistance * CORNER_REACH;
            if (!isClear(entity, spot, spot.add(Math.cos(angle) * reach, 0, Math.sin(angle) * reach))) {
                score -= this.minDistance * CORNER_COST;
            }
        }
        return score;
    }

    // nothing as high as a wall at its size between two spots on its ground
    private static boolean isClear(DofusMobEntity entity, Vec3 from, Vec3 to) {
        double height = Math.max(entity.getBbHeight() * 0.8, LOOK_HEIGHT * Math.min(1, entity.getScale()));
        Vec3 up = new Vec3(0, entity.getScale() < 1 ? height : entity.getEyeHeight(), 0);
        return entity.level().clip(new ClipContext(from.add(up), to.add(up), ClipContext.Block.COLLIDER, ClipContext.Fluid.NONE, entity))
                .getType() == HitResult.Type.MISS;
    }

    private static double closest(Vec3 spot, List<? extends LivingEntity> threats) {
        double closest = Double.MAX_VALUE;
        for (LivingEntity threat : threats) {
            closest = Math.min(closest, horizontalDistance(spot, threat.position()));
        }
        return closest;
    }

    // how far from the line between two spots a point is, seen from above
    private static double distanceToLine(Vec3 point, Vec3 from, Vec3 to) {
        double x = to.x - from.x;
        double z = to.z - from.z;
        double length = x * x + z * z;
        double t = length < 1.0E-8 ? 0 : Mth.clamp(((point.x - from.x) * x + (point.z - from.z) * z) / length, 0, 1);
        return Math.hypot(point.x - from.x - x * t, point.z - from.z - z * t);
    }

    private static double horizontalDistance(Vec3 a, Vec3 b) {
        return Math.hypot(a.x - b.x, a.z - b.z);
    }
}
