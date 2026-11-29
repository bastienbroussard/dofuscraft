package com.dofuscraft.entity.ai.brain.behavior;

import com.dofuscraft.entity.DofusMobEntity;
import com.dofuscraft.entity.RoyalGobballRockEntity;
import com.dofuscraft.entity.ai.Behavior;
import com.dofuscraft.entity.ai.MemoryCell;
import net.minecraft.block.BlockState;
import net.minecraft.block.Blocks;
import net.minecraft.entity.LivingEntity;
import net.minecraft.particle.BlockStateParticleEffect;
import net.minecraft.particle.ParticleTypes;
import net.minecraft.registry.tag.BlockTags;
import net.minecraft.server.world.ServerWorld;
import net.minecraft.util.math.BlockPos;
import net.minecraft.util.math.MathHelper;
import net.minecraft.util.math.Vec3d;

/**
 * Digs the ground in front of it and throws what it dug out at the attack target, in an arc: turns to face the
 * target until it throws, earth flies while it digs, and the clod leaves at {@code releaseTick}. It looks like the
 * block it was dug from but nothing is taken from the ground. Stops after {@code duration} ticks.
 */
public class RockThrowBehavior extends Behavior {
    private final int duration;
    private final int releaseTick;
    private int digFrom;
    private int digTo;
    // where the clod leaves from and where the earth flies while digging, in blocks in front of the feet
    private double forward = 1.4;
    private double height = 1.2;
    private float turnSpeed = 12;
    // flight time: base + ticks per block of distance, longer for a higher arc when it can't see its target
    private int flightBase = 8;
    private double flightPerBlock = 1;
    private double hiddenTargetFlight = 1.35;

    private int ticks;

    public RockThrowBehavior(int duration, int releaseTick) {
        this.duration = duration;
        this.releaseTick = releaseTick;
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
        this.ticks++;

        LivingEntity target = entity.getDofusBrain().getMemory(MemoryCell.ATTACK_TARGET) instanceof LivingEntity living
                && living.isAlive() ? living : null;
        if (target != null && this.ticks <= this.releaseTick) {
            float wanted = DofusMobEntity.yawTowards(entity.getPos(), target.getPos());
            entity.setFacing(MathHelper.stepUnwrappedAngleTowards(entity.getYaw(), wanted, this.turnSpeed));
        }
        if (this.ticks >= this.digFrom && this.ticks < this.digTo && this.ticks % 2 == 0) {
            this.throwUpEarth(entity);
        }
        if (this.ticks == this.releaseTick && target != null) {
            this.throwRock(entity, target);
        }
        if (this.ticks >= this.duration) {
            this.stop(entity);
        }
    }

    private Vec3d front(DofusMobEntity entity, double up) {
        return entity.getPos().add(Vec3d.fromPolar(0, entity.getYaw()).multiply(this.forward)).add(0, up, 0);
    }

    private BlockState groundInFront(DofusMobEntity entity) {
        BlockPos pos = BlockPos.ofFloored(this.front(entity, -0.5));
        return entity.getWorld().getBlockState(pos);
    }

    private void throwUpEarth(DofusMobEntity entity) {
        BlockState ground = this.groundInFront(entity);
        if (ground.isAir() || !(entity.getWorld() instanceof ServerWorld world)) {
            return;
        }
        Vec3d at = this.front(entity, 0.2);
        world.spawnParticles(new BlockStateParticleEffect(ParticleTypes.BLOCK, ground), at.x, at.y, at.z, 8, 0.4, 0.1, 0.4, 0.25);
    }

    /** What the clod looks like: the ground it was dug from, earth rather than grass, a rock on anything odd. */
    private BlockState dugOut(DofusMobEntity entity) {
        BlockState ground = this.groundInFront(entity);
        if (ground.isOf(Blocks.GRASS_BLOCK) || ground.isOf(Blocks.DIRT_PATH) || ground.isOf(Blocks.PODZOL) || ground.isOf(Blocks.MYCELIUM)) {
            return Blocks.DIRT.getDefaultState();
        }
        boolean solid = ground.isOpaqueFullCube(entity.getWorld(), BlockPos.ofFloored(this.front(entity, -0.5)));
        if (solid && (ground.isIn(BlockTags.DIRT) || ground.isIn(BlockTags.BASE_STONE_OVERWORLD) || ground.isIn(BlockTags.SAND)
                || ground.isOf(Blocks.PACKED_MUD) || ground.isOf(Blocks.GRAVEL) || ground.isOf(Blocks.COBBLESTONE))) {
            return ground;
        }
        return Blocks.COARSE_DIRT.getDefaultState();
    }

    private void throwRock(DofusMobEntity entity, LivingEntity target) {
        Vec3d from = this.front(entity, this.height);
        Vec3d to = target.getPos().add(0, target.getHeight() * 0.4, 0);
        double distance = Math.hypot(to.x - from.x, to.z - from.z);
        double flight = this.flightBase + distance * this.flightPerBlock;
        if (!entity.canSee(target)) {
            flight *= this.hiddenTargetFlight;
        }
        var rock = new RoyalGobballRockEntity(entity.getWorld(), entity, from, this.dugOut(entity));
        rock.setVelocity(RoyalGobballRockEntity.launchVelocity(from, to, (int) Math.round(flight)));
        entity.getWorld().spawnEntity(rock);
    }

    /** Ticks during which earth flies from the ground in front of it. */
    public RockThrowBehavior digging(int fromTick, int toTick) {
        this.digFrom = fromTick;
        this.digTo = toTick;
        return this;
    }

    /** Where the clod leaves from, in blocks in front of its feet and above the ground. */
    public RockThrowBehavior releasePoint(double forward, double height) {
        this.forward = forward;
        this.height = height;
        return this;
    }
}
