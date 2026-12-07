package com.dofuscraft.entity.ai.brain.behavior;

import com.dofuscraft.entity.DofusMobEntity;
import com.dofuscraft.entity.GroundShockwaveEntity;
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
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.phys.Vec3;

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
    private Spell spell = Spell.ROYAL_GOBBALL_STOMP;
    private double knockback = 1;
    private double knockbackUp = 0.5;
    private float waveStartRadius = 1.5f;
    private float waveSpeed = 0.45f;
    private float waveMaxRadius = 20;
    private Spell waveSpell = Spell.ROYAL_GOBBALL_SHOCKWAVE;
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
            float wanted = DofusMobEntity.yawTowards(entity.position(), target.position());
            entity.setFacing(Mth.approachDegrees(entity.getYRot(), wanted, this.turnSpeed));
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
        var victims = entity.level().getEntitiesOfClass(LivingEntity.class, entity.getBoundingBox().inflate(this.radius, 2, this.radius),
                other -> other != entity && other.isAlive() && EntitySelector.NO_CREATIVE_OR_SPECTATOR.test(other));
        for (LivingEntity victim : victims) {
            Vec3 away = new Vec3(victim.getX() - entity.getX(), 0, victim.getZ() - entity.getZ());
            if (away.length() - victim.getBbWidth() / 2 > this.radius) {
                continue;
            }
            hit.add(victim.getUUID());
            SpellDamage.cast(entity, victim, this.spell, entity.damageSources().mobAttack(entity));
            away = away.lengthSqr() > 1e-4 ? away.normalize() : Vec3.directionFromRotation(0, entity.getYRot());
            double strength = 1 - Mth.clamp(victim.getAttributeValue(Attributes.KNOCKBACK_RESISTANCE), 0, 1);
            if (strength > 0) {
                victim.setDeltaMovement(away.x * this.knockback * strength, this.knockbackUp * strength, away.z * this.knockback * strength);
                victim.needsSync = true;
            }
        }

        if (entity.level() instanceof ServerLevel world) {
            BlockState ground = world.getBlockState(BlockPos.containing(entity.getX(), entity.getY() - 0.5, entity.getZ()));
            if (!ground.isAir()) {
                world.sendParticles(new BlockParticleOption(ParticleTypes.BLOCK, ground), entity.getX(), entity.getY() + 0.2,
                        entity.getZ(), 60, this.radius * 0.4, 0.1, this.radius * 0.4, 0.3);
            }
            world.addFreshEntity(new GroundShockwaveEntity(world, entity, entity.position(), this.waveStartRadius, this.waveSpeed,
                    this.waveMaxRadius, this.waveSpell, this.waveKnockback, this.waveKnockbackUp, hit));
        }
        if (this.onImpactCallback != null) {
            this.onImpactCallback.accept(entity);
        }
    }

    /** What is hit around it when it lands, in blocks from its middle, and with what spell. */
    public StompBehavior area(double radius, Spell spell, double knockback, double knockbackUp) {
        this.radius = radius;
        this.spell = spell;
        this.knockback = knockback;
        this.knockbackUp = knockbackUp;
        return this;
    }

    /** The wave along the ground: blocks per tick, up to maxRadius blocks. */
    public StompBehavior wave(float speed, float maxRadius, Spell spell, double knockback, double knockbackUp) {
        this.waveSpeed = speed;
        this.waveMaxRadius = maxRadius;
        this.waveSpell = spell;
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
