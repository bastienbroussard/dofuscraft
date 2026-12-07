package com.dofuscraft.entity.ai.brain.behavior;

import com.dofuscraft.entity.DofusMobEntity;
import com.dofuscraft.entity.ai.Behavior;
import com.dofuscraft.entity.ai.MemoryCell;
import com.dofuscraft.spell.Spell;
import com.dofuscraft.spell.SpellDamage;
import net.minecraft.core.BlockPos;
import net.minecraft.core.particles.BlockParticleOption;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.EntitySelector;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.level.block.RenderShape;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;
import org.jetbrains.annotations.Nullable;

import java.util.HashSet;
import java.util.Set;
import java.util.UUID;
import java.util.function.BiConsumer;
import java.util.function.Consumer;

/**
 * Charges at the attack target: runs fast, hurts and throws back what it runs into, jumps on the blocks of one high in
 * its way and bumps into walls and higher obstacles.
 * <p>
 * By default the charge goes in a straight line. It can follow its target in two ways:
 * <ul>
 * <li>with a {@link #turnRate turn rate}, it steers towards the target: at 0.5 block per tick, 4 degrees per tick or
 * more already catches a player sprinting sideways or zigzagging, so the only way out is to put an obstacle between
 * the two;</li>
 * <li>with a {@link #sideSpeed side speed}, it keeps the line it started on and slides sideways towards the target,
 * at most that fast: slower than a sprinting player (0.28 block per tick), a player sprinting out of its line escapes
 * it from far enough, one walking doesn't.</li>
 * </ul>
 * The charge ends by itself ({@code onStop}): a moment after hitting its target, a moment after missing or losing it
 * ({@link #overshoot}), or after {@link #maxDuration} ticks anyway. It ends early when it runs into a wall or an
 * obstacle ({@link #onBump}, instead of {@code onStop}).
 */
public class ChargeBehavior extends Behavior {
    // a charge losing more than this part of its speed against a block hits it, under that it slides along it
    private static final double BUMP_PROGRESS = 0.5;
    // ticks the charge keeps going after hitting its target
    private static final int FOLLOW_THROUGH_TICKS = 8;
    // how far around its hitbox the charge hits
    private static final double HIT_MARGIN = 0.25;
    // what it does to itself when it bumps, in blocks per tick
    private static final double BUMP_RECOIL = 0.25;
    private static final double BUMP_RECOIL_UP = 0.15;
    // the highest block it jumps on while charging, and the room it needs above it for its jump (that goes 1.25 high)
    private static final double STEP_HEIGHT = 1.05;
    private static final double JUMP_ROOM = 0.3;
    // ticks a jump takes to get higher than a block: it jumps when a step is that many ticks ahead, so as to land on it
    private static final int JUMP_RISE_TICKS = 3;

    private double speed = 0.45;
    private float turnRate = 0;
    private double sideSpeed = 0;
    private int maxDuration = 60;
    private int overshoot = 10;
    private Spell spell = Spell.ROYAL_GOBBALL_CHARGE;
    private double knockback = 1;
    private double knockbackUp = 0.4;
    private Consumer<DofusMobEntity> onBumpCallback;
    private BiConsumer<DofusMobEntity, LivingEntity> onHitCallback;

    // the charge in progress
    private final Set<UUID> hitEntities = new HashSet<>();
    // where it heads: the line of the charge, along which it bumps into things
    private Vec3 direction = Vec3.ZERO;
    // with a side speed, how far it moves across its line this tick, in blocks (to the left of its line if positive)
    private double sideStep;
    private int ticks;
    // still going for its target: not past it, not hit, not lost
    private boolean homing;
    // the ticks it still runs before stopping, -1 while going for its target
    private int runOutTicks;
    private boolean ended;

    @Override
    public void start(DofusMobEntity entity) {
        super.start(entity);

        this.hitEntities.clear();
        this.sideStep = 0;
        this.ticks = 0;
        this.homing = true;
        this.runOutTicks = -1;
        this.ended = false;

        LivingEntity target = this.target(entity);
        float yaw = target != null ? DofusMobEntity.yawTowards(entity.position(), target.position()) : entity.getYRot();
        this.direction = Vec3.directionFromRotation(0, yaw);
        entity.getNavigation().stop();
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

        // the mob moved at the start of this tick, with the speed given last tick. In the air, jumping on a step, a
        // block in the way doesn't stop it: it gets on it as it goes up
        if (this.ticks > 1 && entity.horizontalCollision && entity.onGround()) {
            double progress = (entity.getX() - entity.xo) * this.direction.x + (entity.getZ() - entity.zo) * this.direction.z;
            if (progress < this.speed * BUMP_PROGRESS) {
                this.bump(entity);
                return;
            }
        }

        LivingEntity target = this.target(entity);
        this.hitEntitiesInTheWay(entity, target);
        if (this.homing) {
            if (target == null || this.isPast(entity, target)) {
                // missed or lost: it runs on a moment, it doesn't turn around
                this.runOut(this.overshoot);
            } else {
                this.steer(entity, target);
            }
        }

        if (this.ticks >= this.maxDuration || (this.runOutTicks >= 0 && this.runOutTicks-- == 0)) {
            // slows down by itself, like after a sprint
            this.ended = true;
            this.stop(entity);
            return;
        }

        this.push(entity);
        this.jumpOnSteps(entity);
        this.kickUpDust(entity);
    }

    @Nullable
    private LivingEntity target(DofusMobEntity entity) {
        return entity.getDofusBrain().getMemory(MemoryCell.ATTACK_TARGET) instanceof LivingEntity target && target.isAlive() ? target : null;
    }

    /** Stops going for its target: it keeps running straight on for these ticks, then stops. */
    private void runOut(int ticks) {
        this.homing = false;
        this.sideStep = 0;
        this.runOutTicks = this.runOutTicks < 0 ? ticks : Math.min(this.runOutTicks, ticks);
    }

    /** The target is behind it, past the line across it through its middle. */
    private boolean isPast(DofusMobEntity entity, LivingEntity target) {
        return (target.getX() - entity.getX()) * this.direction.x + (target.getZ() - entity.getZ()) * this.direction.z < 0;
    }

    private void push(DofusMobEntity entity) {
        Vec3 velocity = this.direction.scale(this.speed).add(-this.direction.z * this.sideStep, 0, this.direction.x * this.sideStep);
        entity.setDeltaMovement(velocity.x, entity.getDeltaMovement().y, velocity.z);
        entity.setFacing(DofusMobEntity.yawOf(velocity));
    }

    /**
     * Follows the target: turns towards where it is now, at most {@link #turnRate} degrees, or slides sideways
     * towards its line, at most {@link #sideSpeed} blocks.
     */
    private void steer(DofusMobEntity entity, LivingEntity target) {
        double dx = target.getX() - entity.getX();
        double dz = target.getZ() - entity.getZ();
        if (this.sideSpeed > 0) {
            // how far the target is from its line, to its left
            double offset = -dx * this.direction.z + dz * this.direction.x;
            this.sideStep = Mth.clamp(offset, -this.sideSpeed, this.sideSpeed);
        } else if (this.turnRate > 0 && dx * dx + dz * dz > 1e-4) {
            float yaw = Mth.approachDegrees(DofusMobEntity.yawOf(this.direction), DofusMobEntity.yawOf(new Vec3(dx, 0, dz)), this.turnRate);
            this.direction = Vec3.directionFromRotation(0, yaw);
        }
    }

    /**
     * Jumps when a block of one high is about to be in its way, so as to land on it: higher than what it walks up, low
     * enough to jump on, with room above it.
     */
    private void jumpOnSteps(DofusMobEntity entity) {
        if (!entity.onGround()) {
            return;
        }
        var world = entity.level();
        AABB path = entity.getBoundingBox().expandTowards(this.direction.scale(this.speed * JUMP_RISE_TICKS + 0.1));
        if (world.noCollision(entity, path.move(0, entity.maxUpStep(), 0))) {
            // nothing in its way, or a step it walks up
            return;
        }
        if (world.noCollision(entity, path.move(0, STEP_HEIGHT, 0).expandTowards(0, JUMP_ROOM, 0))) {
            entity.jumpFromGround();
        }
    }

    private void hitEntitiesInTheWay(DofusMobEntity entity, @Nullable LivingEntity target) {
        var box = entity.getBoundingBox().inflate(HIT_MARGIN, 0, HIT_MARGIN);
        var victims = entity.level().getEntitiesOfClass(LivingEntity.class, box, other -> other != entity && other.isAlive()
                && EntitySelector.NO_CREATIVE_OR_SPECTATOR.test(other) && !this.hitEntities.contains(other.getUUID()));
        for (LivingEntity victim : victims) {
            this.hitEntities.add(victim.getUUID());
            this.hit(entity, victim);
            if (victim == target) {
                this.runOut(FOLLOW_THROUGH_TICKS);
            }
        }
    }

    private void hit(DofusMobEntity entity, LivingEntity victim) {
        SpellDamage.cast(entity, victim, this.spell, entity.damageSources().mobAttack(entity));

        // thrown forward and away from the charge, replacing the small knockback of the damage
        Vec3 away = new Vec3(victim.getX() - entity.getX(), 0, victim.getZ() - entity.getZ());
        Vec3 push = away.lengthSqr() > 1e-4 ? this.direction.add(away.normalize().scale(0.5)).normalize() : this.direction;
        double strength = 1 - Mth.clamp(victim.getAttributeValue(Attributes.KNOCKBACK_RESISTANCE), 0, 1);
        if (strength > 0) {
            victim.setDeltaMovement(push.x * this.knockback * strength, Math.max(victim.getDeltaMovement().y, this.knockbackUp * strength), push.z * this.knockback * strength);
            // sends the new speed to the client, which moves players
            victim.needsSync = true;
        }

        if (this.onHitCallback != null) {
            this.onHitCallback.accept(entity, victim);
        }
    }

    private void bump(DofusMobEntity entity) {
        this.ended = true;
        entity.setDeltaMovement(-this.direction.x * BUMP_RECOIL, BUMP_RECOIL_UP, -this.direction.z * BUMP_RECOIL);

        // bits of what it ran into
        BlockPos obstacle = this.findObstacle(entity);
        if (obstacle != null && entity.level() instanceof ServerLevel world) {
            BlockState state = world.getBlockState(obstacle);
            Vec3 impact = Vec3.atCenterOf(obstacle).subtract(this.direction.scale(0.5));
            world.sendParticles(new BlockParticleOption(ParticleTypes.BLOCK, state), impact.x, impact.y, impact.z, 40, 0.3, 0.4, 0.3, 0.15);
        }

        if (this.onBumpCallback != null) {
            this.onBumpCallback.accept(entity);
        }
    }

    /** The block it ran into: in front of it, at the height of its legs, body or head, or on its sides. */
    @Nullable
    private BlockPos findObstacle(DofusMobEntity entity) {
        var world = entity.level();
        Vec3 front = entity.position().add(this.direction.scale(entity.getBbWidth() / 2 + 0.3));
        Vec3 side = new Vec3(-this.direction.z, 0, this.direction.x).scale(entity.getBbWidth() * 0.4);
        for (double offset : new double[]{0, -1, 1}) {
            for (double height : new double[]{0.4, 1.2, 2.0}) {
                if (height >= entity.getBbHeight()) {
                    continue;
                }
                BlockPos pos = BlockPos.containing(front.add(side.scale(offset)).add(0, height, 0));
                if (!world.getBlockState(pos).getCollisionShape(world, pos).isEmpty()) {
                    return pos;
                }
            }
        }
        return null;
    }

    /** Clods of the ground thrown up behind it. */
    private void kickUpDust(DofusMobEntity entity) {
        if (!entity.onGround() || !(entity.level() instanceof ServerLevel world)) {
            return;
        }
        BlockPos below = BlockPos.containing(entity.getX(), entity.getY() - 0.2, entity.getZ());
        BlockState ground = world.getBlockState(below);
        if (ground.getRenderShape() == RenderShape.INVISIBLE) {
            return;
        }
        Vec3 behind = entity.position().subtract(this.direction.scale(entity.getBbWidth() * 0.4));
        double spread = entity.getBbWidth() * 0.3;
        world.sendParticles(new BlockParticleOption(ParticleTypes.BLOCK, ground), behind.x, behind.y + 0.1, behind.z, 3, spread, 0.05, spread, 0.15);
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

    /**
     * Blocks per tick it can slide sideways towards its target while charging, keeping the line it started on, 0 for
     * a straight line. Replaces the turn rate.
     */
    public ChargeBehavior sideSpeed(double blocksPerTick) {
        this.sideSpeed = blocksPerTick;
        return this;
    }

    /** Ticks it charges at most. */
    public ChargeBehavior maxDuration(int ticks) {
        this.maxDuration = ticks;
        return this;
    }

    /** Ticks it runs on after missing its target, or losing it, before stopping. */
    public ChargeBehavior overshoot(int ticks) {
        this.overshoot = ticks;
        return this;
    }

    /** What hitting something does, with the characteristics of the mob. */
    public ChargeBehavior spell(Spell spell) {
        this.spell = spell;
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
