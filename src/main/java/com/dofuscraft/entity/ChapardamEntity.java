package com.dofuscraft.entity;

import com.dofuscraft.entity.spell.UndergroundSpellFxEntity;
import com.dofuscraft.registry.DofusEntityRegistry;
import com.dofuscraft.registry.DofusSoundEventRegistry;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.level.Level;

/** The Chapardams of Incarnam, the thieving cats made of mist: what their three kinds share, their sounds. */
public abstract class ChapardamEntity extends IncarnamMobEntity {
    protected ChapardamEntity(EntityType<? extends ChapardamEntity> entityType, Level world) {
        super(entityType, world);
    }

    @Override
    protected EntityType<UndergroundSpellFxEntity> deathEffect() {
        return DofusEntityRegistry.FIRE_SWIRL;
    }

    // --- sounds -----------------------------------------------------------------------------------------------------

    // the breath of the fire which carries it
    @Override
    protected int getStepSoundGap(boolean running) {
        return 20;
    }

    @Override
    public int getAmbientSoundInterval() {
        return 200;
    }

    @Override
    protected SoundEvent getHurtVoice() {
        return DofusSoundEventRegistry.CHAPARDAM_HURT_VOICE;
    }

    @Override
    protected SoundEvent getDeathVoice() {
        return DofusSoundEventRegistry.CHAPARDAM_DEATH_VOICE;
    }
}
