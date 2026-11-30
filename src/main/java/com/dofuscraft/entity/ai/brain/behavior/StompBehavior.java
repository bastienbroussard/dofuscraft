package com.dofuscraft.entity.ai.brain.behavior;

import com.dofuscraft.entity.DofusMobEntity;
import com.dofuscraft.entity.GroundShockwaveEntity;
import com.dofuscraft.entity.ai.Behavior;
import com.dofuscraft.entity.ai.MemoryCell;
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

import java.util.HashSet;
import java.util.Set;
import java.util.UUID;
import java.util.function.Consumer;

/**
 * Rears up and slams the ground: at {@code impactTick}, what is within {@link #area radius} around it is hurt and
 * thrown away, and a {@link GroundShockwaveEntity} runs along the ground from it, to jump over. Faces the attack
 * target until the impact, stops after {@code duration} ticks.
 */
public class StompBehavior extends Behavior {
    private final int duration;
    private final int impactTick;
    private float turnSpeed = 10;
    private double radius = 4.5;
    private float damage = 7;
    private double knockback = 1;
    private double knockbackUp = 0.5;
    private float waveStartRadius = 1.5f;
    private float waveSpeed = 0.45f;
    private float waveMaxRadius = 20;
    private float waveDamage = 4;
    private double waveKnockback = 0.4;
    private double waveKnockbackUp = 0.4;
    private Consumer<DofusMobEntity> onImpactCallback;

    private int ticks;

    public StompBehavior(int duration, int impactTick) {
        this.duration = duration;
        this.impactTick = impactTick;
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

        if (this.ticks < this.impactTick
                && entity.getDofusBrain().getMemory(MemoryCell.ATTACK_TARGET) instanceof LivingEntity target && target.isAlive()) {
            float wanted = DofusMobEntity.yawTowards(entity.getEntityPos(), target.getEntityPos());
            entity.setFacing(MathHelper.stepUnwrappedAngleTowards(entity.getYaw(), wanted, this.turnSpeed));
        }
        if (this.ticks == this.impactTick) {
            this.impact(entity);
        }
        if (this.ticks >= this.duration) {
            this.stop(entity);
        }
    }

    private void impact(DofusMobEntity entity) {
        Set<UUID> hit = new HashSet<>();
        var victims = entity.getEntityWorld().getEntitiesByClass(LivingEntity.class, entity.getBoundingBox().expand(this.radius, 2, this.radius),
                other -> other != entity && other.isAlive() && EntityPredicates.EXCEPT_CREATIVE_OR_SPECTATOR.test(other));
        for (LivingEntity victim : victims) {
            Vec3d away = new Vec3d(victim.getX() - entity.getX(), 0, victim.getZ() - entity.getZ());
            if (away.length() - victim.getWidth() / 2 > this.radius) {
                continue;
            }
            hit.add(victim.getUuid());
            victim.damage((ServerWorld) entity.getEntityWorld(), entity.getDamageSources().mobAttack(entity), this.damage);
            away = away.lengthSquared() > 1e-4 ? away.normalize() : Vec3d.fromPolar(0, entity.getYaw());
            double strength = 1 - MathHelper.clamp(victim.getAttributeValue(EntityAttributes.KNOCKBACK_RESISTANCE), 0, 1);
            victim.setVelocity(away.x * this.knockback * strength, this.knockbackUp * strength, away.z * this.knockback * strength);
            victim.velocityDirty = true;
        }

        if (entity.getEntityWorld() instanceof ServerWorld world) {
            BlockState ground = world.getBlockState(BlockPos.ofFloored(entity.getX(), entity.getY() - 0.5, entity.getZ()));
            if (!ground.isAir()) {
                world.spawnParticles(new BlockStateParticleEffect(ParticleTypes.BLOCK, ground), entity.getX(), entity.getY() + 0.2,
                        entity.getZ(), 60, this.radius * 0.4, 0.1, this.radius * 0.4, 0.3);
            }
            world.spawnEntity(new GroundShockwaveEntity(world, entity, entity.getEntityPos(), this.waveStartRadius, this.waveSpeed,
                    this.waveMaxRadius, this.waveDamage, this.waveKnockback, this.waveKnockbackUp, hit));
        }
        if (this.onImpactCallback != null) {
            this.onImpactCallback.accept(entity);
        }
    }

    /** What is hit around it when it lands, in blocks from its middle. */
    public StompBehavior area(double radius, float damage, double knockback, double knockbackUp) {
        this.radius = radius;
        this.damage = damage;
        this.knockback = knockback;
        this.knockbackUp = knockbackUp;
        return this;
    }

    /** The wave along the ground: blocks per tick, up to maxRadius blocks. */
    public StompBehavior wave(float speed, float maxRadius, float damage, double knockback, double knockbackUp) {
        this.waveSpeed = speed;
        this.waveMaxRadius = maxRadius;
        this.waveDamage = damage;
        this.waveKnockback = knockback;
        this.waveKnockbackUp = knockbackUp;
        return this;
    }

    /** Called at the impact, after the damage and once the wave left. */
    public StompBehavior onImpact(Consumer<DofusMobEntity> callback) {
        this.onImpactCallback = callback;
        return this;
    }
}
