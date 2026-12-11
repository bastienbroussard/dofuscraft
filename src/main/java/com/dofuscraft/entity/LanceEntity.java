package com.dofuscraft.entity;

import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.HitResult;
import net.minecraft.world.phys.Vec3;

/**
 * The lance of the Milirat Strubien (Lancer de Lance), fast and straight: it stays planted for a while in the block that
 * stops it, on the clients as on the server, each seeing it stop by itself.
 */
public class LanceEntity extends UndergroundProjectileEntity {
    // nearly 9 blocks at its speed (see StrubianMiliratEntity)
    private static final int MAX_AGE = 7;
    private static final int PLANTED_TICKS = 60;
    // how deep its point goes in, its middle being its position and its half length this much
    private static final double HALF_LENGTH = 1;
    private static final double DEPTH = 0.35;

    private boolean planted;
    private int plantedTicks;

    public LanceEntity(EntityType<? extends LanceEntity> type, Level level) {
        super(type, level, false, MAX_AGE);
    }

    @Override
    public void tick() {
        if (!this.planted) {
            super.tick();
            return;
        }
        if (++this.plantedTicks >= PLANTED_TICKS && this.level() instanceof ServerLevel world) {
            world.sendParticles(ParticleTypes.POOF, this.getX(), this.getY(), this.getZ(), 6, 0.3, 0.3, 0.3, 0.02);
            this.discard();
        }
    }

    @Override
    protected void onHitBlock(BlockHitResult hitResult) {
        super.onHitBlock(hitResult);
        Vec3 flight = this.getDeltaMovement();
        this.planted = true;
        if (flight.lengthSqr() > 1.0E-8) {
            this.setPos(hitResult.getLocation().subtract(flight.normalize().scale(HALF_LENGTH - DEPTH)));
        }
        this.setDeltaMovement(Vec3.ZERO);
    }

    @Override
    protected void impact(ServerLevel world, HitResult hit) {
        this.tellThrower(hit);
        if (this.planted) {
            world.playSound(null, this.getX(), this.getY(), this.getZ(), SoundEvents.TRIDENT_HIT_GROUND, SoundSource.HOSTILE, 0.7f, 1.1f);
        } else {
            this.discard();
        }
    }
}
