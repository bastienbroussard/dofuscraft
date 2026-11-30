package com.dofuscraft.entity.ai.brain.behavior;

import com.dofuscraft.entity.DofusMobEntity;
import com.dofuscraft.entity.ai.Behavior;
import com.dofuscraft.entity.ai.MemoryCell;
import net.minecraft.block.BlockRenderType;
import net.minecraft.block.BlockState;
import net.minecraft.entity.LivingEntity;
import net.minecraft.entity.attribute.EntityAttributes;
import net.minecraft.particle.BlockStateParticleEffect;
import net.minecraft.particle.ParticleTypes;
import net.minecraft.predicate.entity.EntityPredicates;
import net.minecraft.server.world.ServerWorld;
import net.minecraft.util.math.BlockPos;
import net.minecraft.util.math.MathHelper;
import net.minecraft.util.math.Vec3d;
import org.jetbrains.annotations.Nullable;

import java.util.HashSet;
import java.util.Set;
import java.util.UUID;
import java.util.function.BiConsumer;
import java.util.function.Consumer;

/**
 * Charges at the attack target: runs fast, hurts and throws back what it runs into, and bumps into walls and obstacles.
 * <p>
 * By default the charge goes in a straight line. With a {@link #turnRate turn rate}, it keeps steering towards the
 * target while charging: at 0.5 block per tick, 4 degrees per tick or more already catches a player sprinting sideways
 * or zigzagging, so the only way out is to put an obstacle between the two.
 * <p>
 * The charge ends by itself after {@link #maxDuration} ticks or a moment after hitting its target ({@code onStop}),
 * or when it runs into a wall or an obstacle ({@link #onBump}, instead of {@code onStop}).
 */
public class ChargeBehavior extends Behavior {
    // a charge losing more than this part of its speed against a block hits it, under that it slides along it
    private static final double BUMP_PROGRESS = 0.5;
    // ticks the charge keeps going after hitting its target, no longer steering
    private static final int FOLLOW_THROUGH_TICKS = 8;
    // how far around its hitbox the charge hits
    private static final double HIT_MARGIN = 0.25;
    // what it does to itself when it bumps, in blocks per tick
    private static final double BUMP_RECOIL = 0.25;
    private static final double BUMP_RECOIL_UP = 0.15;

    private double speed = 0.45;
    private float turnRate = 0;
    private int maxDuration = 60;
    private float damage = 6;
    private double knockback = 1;
    private double knockbackUp = 0.4;
    private Consumer<DofusMobEntity> onBumpCallback;
    private BiConsumer<DofusMobEntity, LivingEntity> onHitCallback;

    // the charge in progress
    private final Set<UUID> hitEntities = new HashSet<>();
    private Vec3d direction = Vec3d.ZERO;
    private Vec3d pushedDirection = Vec3d.ZERO;
    private int ticks;
    private int followThroughTicks;
    private boolean steering;
    private boolean ended;

    @Override
    public void start(DofusMobEntity entity) {
        super.start(entity);

        this.hitEntities.clear();
        this.ticks = 0;
        this.followThroughTicks = 0;
        this.steering = this.turnRate > 0;
        this.ended = false;

        LivingEntity target = this.target(entity);
        float yaw = target != null ? DofusMobEntity.yawTowards(entity.getEntityPos(), target.getEntityPos()) : entity.getYaw();
        this.direction = Vec3d.fromPolar(0, yaw);
        entity.getNavigation().stop();
        entity.setFacing(yaw);
        this.push(entity);
    }

    @Override
    public void tick(DofusMobEntity entity) {
        super.tick(entity);
        if (this.ended) {
            // the state changes on the next brain tick
            return;
        }
        this.ticks++;

        // the mob moved at the start of this tick, with the speed given last tick
        if (this.ticks > 1 && entity.horizontalCollision) {
            double progress = (entity.getX() - entity.lastX) * this.pushedDirection.x + (entity.getZ() - entity.lastZ) * this.pushedDirection.z;
            if (progress < this.speed * BUMP_PROGRESS) {
                this.bump(entity);
                return;
            }
        }

        LivingEntity target = this.target(entity);
        this.hitEntitiesInTheWay(entity, target);
        if (this.steering && target != null) {
            this.steer(entity, target);
        }

        if (this.ticks >= this.maxDuration || (this.followThroughTicks > 0 && --this.followThroughTicks == 0)) {
            // slows down by itself, like after a sprint
            this.ended = true;
            this.stop(entity);
            return;
        }

        entity.setFacing(DofusMobEntity.yawOf(this.direction));
        this.push(entity);
        this.kickUpDust(entity);
    }

    @Nullable
    private LivingEntity target(DofusMobEntity entity) {
        return entity.getDofusBrain().getMemory(MemoryCell.ATTACK_TARGET) instanceof LivingEntity target && target.isAlive() ? target : null;
    }

    private void push(DofusMobEntity entity) {
        entity.setVelocity(this.direction.x * this.speed, entity.getVelocity().y, this.direction.z * this.speed);
        this.pushedDirection = this.direction;
    }

    /** Turns towards where the target is now, at most {@link #turnRate} degrees, until it got past it. */
    private void steer(DofusMobEntity entity, LivingEntity target) {
        Vec3d toTarget = new Vec3d(target.getX() - entity.getX(), 0, target.getZ() - entity.getZ());
        if (toTarget.lengthSquared() < 1e-4) {
            return;
        }
        if (toTarget.dotProduct(this.direction) < 0) {
            // behind it: missed, it doesn't turn around
            this.steering = false;
            return;
        }
        float yaw = MathHelper.stepUnwrappedAngleTowards(DofusMobEntity.yawOf(this.direction), DofusMobEntity.yawOf(toTarget), this.turnRate);
        this.direction = Vec3d.fromPolar(0, yaw);
    }

    private void hitEntitiesInTheWay(DofusMobEntity entity, @Nullable LivingEntity target) {
        var box = entity.getBoundingBox().expand(HIT_MARGIN, 0, HIT_MARGIN);
        var victims = entity.getEntityWorld().getEntitiesByClass(LivingEntity.class, box, other -> other != entity && other.isAlive()
                && EntityPredicates.EXCEPT_CREATIVE_OR_SPECTATOR.test(other) && !this.hitEntities.contains(other.getUuid()));
        for (LivingEntity victim : victims) {
            this.hitEntities.add(victim.getUuid());
            this.hit(entity, victim);
            if (victim == target) {
                this.steering = false;
                this.followThroughTicks = FOLLOW_THROUGH_TICKS;
            }
        }
    }

    private void hit(DofusMobEntity entity, LivingEntity victim) {
        victim.damage((ServerWorld) entity.getEntityWorld(), entity.getDamageSources().mobAttack(entity), this.damage);

        // thrown forward and away from the charge, replacing the small knockback of the damage
        Vec3d away = new Vec3d(victim.getX() - entity.getX(), 0, victim.getZ() - entity.getZ());
        Vec3d push = away.lengthSquared() > 1e-4 ? this.direction.add(away.normalize().multiply(0.5)).normalize() : this.direction;
        double strength = 1 - MathHelper.clamp(victim.getAttributeValue(EntityAttributes.KNOCKBACK_RESISTANCE), 0, 1);
        victim.setVelocity(push.x * this.knockback * strength, Math.max(victim.getVelocity().y, this.knockbackUp * strength), push.z * this.knockback * strength);
        // sends the new speed to the client, which moves players
        victim.velocityDirty = true;

        if (this.onHitCallback != null) {
            this.onHitCallback.accept(entity, victim);
        }
    }

    private void bump(DofusMobEntity entity) {
        this.ended = true;
        entity.setVelocity(-this.pushedDirection.x * BUMP_RECOIL, BUMP_RECOIL_UP, -this.pushedDirection.z * BUMP_RECOIL);

        // bits of what it ran into
        BlockPos obstacle = this.findObstacle(entity);
        if (obstacle != null && entity.getEntityWorld() instanceof ServerWorld world) {
            BlockState state = world.getBlockState(obstacle);
            Vec3d impact = Vec3d.ofCenter(obstacle).subtract(this.pushedDirection.multiply(0.5));
            world.spawnParticles(new BlockStateParticleEffect(ParticleTypes.BLOCK, state), impact.x, impact.y, impact.z, 40, 0.3, 0.4, 0.3, 0.15);
        }

        if (this.onBumpCallback != null) {
            this.onBumpCallback.accept(entity);
        }
    }

    /** The block it ran into: in front of it, at the height of its legs, body or head, or on its sides. */
    @Nullable
    private BlockPos findObstacle(DofusMobEntity entity) {
        var world = entity.getEntityWorld();
        Vec3d front = entity.getEntityPos().add(this.pushedDirection.multiply(entity.getWidth() / 2 + 0.3));
        Vec3d side = new Vec3d(-this.pushedDirection.z, 0, this.pushedDirection.x).multiply(entity.getWidth() * 0.4);
        for (double offset : new double[]{0, -1, 1}) {
            for (double height : new double[]{0.4, 1.2, 2.0}) {
                if (height >= entity.getHeight()) {
                    continue;
                }
                BlockPos pos = BlockPos.ofFloored(front.add(side.multiply(offset)).add(0, height, 0));
                if (!world.getBlockState(pos).getCollisionShape(world, pos).isEmpty()) {
                    return pos;
                }
            }
        }
        return null;
    }

    /** Clods of the ground thrown up behind it. */
    private void kickUpDust(DofusMobEntity entity) {
        if (!entity.isOnGround() || !(entity.getEntityWorld() instanceof ServerWorld world)) {
            return;
        }
        BlockPos below = BlockPos.ofFloored(entity.getX(), entity.getY() - 0.2, entity.getZ());
        BlockState ground = world.getBlockState(below);
        if (ground.getRenderType() == BlockRenderType.INVISIBLE) {
            return;
        }
        Vec3d behind = entity.getEntityPos().subtract(this.direction.multiply(entity.getWidth() * 0.4));
        double spread = entity.getWidth() * 0.3;
        world.spawnParticles(new BlockStateParticleEffect(ParticleTypes.BLOCK, ground), behind.x, behind.y + 0.1, behind.z, 3, spread, 0.05, spread, 0.15);
    }

    /** Blocks per tick (a sprinting player runs at 0.28). */
    public ChargeBehavior speed(double blocksPerTick) {
        this.speed = blocksPerTick;
        return this;
    }

    /** Degrees per tick it can turn towards its target while charging, 0 for a straight line. */
    public ChargeBehavior turnRate(float degreesPerTick) {
        this.turnRate = degreesPerTick;
        return this;
    }

    public ChargeBehavior maxDuration(int ticks) {
        this.maxDuration = ticks;
        return this;
    }

    public ChargeBehavior damage(float damage) {
        this.damage = damage;
        return this;
    }

    /** Speed given to what it hits, horizontally and upwards, in blocks per tick. */
    public ChargeBehavior knockback(double horizontal, double up) {
        this.knockback = horizontal;
        this.knockbackUp = up;
        return this;
    }

    /** Called when it hits a living entity, after the damage and the knockback. */
    public ChargeBehavior onHit(BiConsumer<DofusMobEntity, LivingEntity> callback) {
        this.onHitCallback = callback;
        return this;
    }

    /** Called instead of the stop callback when it runs into a wall or an obstacle. */
    public ChargeBehavior onBump(Consumer<DofusMobEntity> callback) {
        this.onBumpCallback = callback;
        return this;
    }
}
