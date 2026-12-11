package com.dofuscraft.entity;

import com.dofuscraft.entity.spell.UndergroundSpellFxEntity;
import com.dofuscraft.registry.DofusEntityRegistry;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.Vec3;

/** The gloots of Incarnam, drops of living water sliding on the ground: what their three kinds share. */
public abstract class GlootEntity extends IncarnamMobEntity {
    protected GlootEntity(EntityType<? extends GlootEntity> entityType, Level world) {
        super(entityType, world);
    }

    /** Water splashing there, this wide. */
    protected void splash(Vec3 at, double radius, int drops) {
        ServerLevel world = this.serverLevel();
        if (world != null) {
            world.sendParticles(ParticleTypes.SPLASH, at.x, at.y + 0.2, at.z, drops, radius / 2, 0.15, radius / 2, 0.1);
            world.sendParticles(ParticleTypes.FALLING_WATER, at.x, at.y + 0.5, at.z, drops / 2, radius / 2, 0.3, radius / 2, 0);
        }
    }

    @Override
    protected EntityType<UndergroundSpellFxEntity> deathEffect() {
        return DofusEntityRegistry.WATER_SPOUT;
    }

    // one long glide
    @Override
    protected int getStepSoundGap(boolean running) {
        return 14;
    }

    @Override
    public int getAmbientSoundInterval() {
        return 200;
    }
}
