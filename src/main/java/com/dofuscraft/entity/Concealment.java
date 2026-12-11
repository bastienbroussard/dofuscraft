package com.dofuscraft.entity;

import net.minecraft.core.BlockPos;
import net.minecraft.core.particles.BlockParticleOption;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.level.block.RenderShape;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.phys.Vec3;

/**
 * A mob out of sight for a while (Cache-cache of the prespic, Camouflage of the chafer sneak): invisible until its time is
 * up or until it is revealed, the ground it kicks up as it moves giving it away. For its class to tick on the server.
 */
final class Concealment {
    private final DofusMobEntity mob;
    // how long it stays out of sight, 0 when it isn't
    private int ticks;

    Concealment(DofusMobEntity mob) {
        this.mob = mob;
    }

    void hide(int ticks) {
        this.ticks = ticks;
        this.mob.setInvisible(true);
    }

    boolean isHidden() {
        return this.ticks > 0;
    }

    /** How long it stays out of sight, 0 when it isn't. */
    int ticksLeft() {
        return this.ticks;
    }

    void reveal() {
        if (this.ticks <= 0) {
            return;
        }
        this.ticks = 0;
        this.mob.setInvisible(false);
        if (this.mob.level() instanceof ServerLevel world) {
            world.sendParticles(ParticleTypes.POOF, this.mob.getX(), this.mob.getY() + this.mob.getBbHeight() / 2, this.mob.getZ(), 10,
                    0.3, 0.3, 0.3, 0.02);
        }
    }

    void tick(ServerLevel world) {
        if (this.ticks <= 0) {
            // saved hidden: the time left isn't
            if (this.mob.isInvisible()) {
                this.mob.setInvisible(false);
            }
            return;
        }
        if (this.ticks == 1 || !this.mob.isAlive()) {
            this.reveal();
            return;
        }
        this.ticks--;
        // an effect gained or lost meanwhile shows it again (LivingEntity#updateInvisibilityStatus)
        this.mob.setInvisible(true);
        Vec3 moved = this.mob.position().subtract(this.mob.xo, this.mob.yo, this.mob.zo);
        if (this.mob.tickCount % 3 == 0 && this.mob.onGround() && moved.horizontalDistance() > 0.03) {
            BlockState ground = world.getBlockState(BlockPos.containing(this.mob.getX(), this.mob.getY() - 0.2, this.mob.getZ()));
            if (ground.getRenderShape() != RenderShape.INVISIBLE) {
                world.sendParticles(new BlockParticleOption(ParticleTypes.BLOCK, ground), this.mob.getX(), this.mob.getY() + 0.1,
                        this.mob.getZ(), 4, 0.15, 0.02, 0.15, 0.05);
            }
        }
    }
}
