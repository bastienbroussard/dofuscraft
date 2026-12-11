package com.dofuscraft.entity;

import com.dofuscraft.registry.DofusSoundEventRegistry;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.level.Level;

/**
 * The rats of the Égouts d'Astrub, the Strubiens: the milirat, the raeman, the sickrat and the kolerat it summons. Trou
 * d'Emmental of the raeman strengthens and heals only them. They all have the voice of a mouse.
 */
public abstract class StrubianRatEntity extends UndergroundMobEntity {
    protected StrubianRatEntity(EntityType<? extends StrubianRatEntity> entityType, Level world) {
        super(entityType, world);
    }

    @Override
    protected SoundEvent getHurtVoice() {
        return DofusSoundEventRegistry.STRUBIAN_RAT_HURT_VOICE;
    }

    @Override
    protected SoundEvent getDeathVoice() {
        return DofusSoundEventRegistry.STRUBIAN_RAT_DEATH_VOICE;
    }
}
