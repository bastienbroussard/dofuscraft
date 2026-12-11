package com.dofuscraft.entity;

import com.dofuscraft.Characteristic;
import com.dofuscraft.entity.spell.ForestSpellFxEntity;
import com.dofuscraft.registry.DofusSoundEventRegistry;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.ai.attributes.AttributeSupplier;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.Vec3;

import java.util.List;

/**
 * The animals of the forest of Astrub of Dofus 3 (Animaux de la forêt, monsters 103, 104, 159, 4823), level 22 to 30:
 * the prespic, the boar, the miliboowolf and the squirrol. Peaceful like every mob, they fight the players who attack
 * them or one of their zone. They use the brain of the plants of the fields (FieldPlantEntity), two spells each, their
 * animations made by tools/models/&lt;id&gt;.py and the effects of their spells by tools/models/forest_spell_fx.py (see
 * ForestSpellFxEntity).
 */
public abstract class ForestMobEntity extends FieldPlantEntity {
    protected ForestMobEntity(EntityType<? extends ForestMobEntity> entityType, Level world) {
        super(entityType, world);
    }

    /** Their grades, movement points and dodge (Fuite). */
    protected static AttributeSupplier.Builder createForestAttributes(List<MobGrade> grades, int movementPoints, int dodge) {
        return createPlantAttributes(grades, movementPoints).add(Characteristic.DODGE.getAttribute(), dodge);
    }

    /** Plays the effect of one of its spells there, turned the way it faces. */
    protected void playEffect(EntityType<ForestSpellFxEntity> effect, Vec3 at) {
        this.playEffect(effect, at, 1);
    }

    /** The same, that many times its size: the zone of the spell next to the one it was made for. */
    protected void playEffect(EntityType<ForestSpellFxEntity> effect, Vec3 at, double size) {
        ServerLevel world = this.serverLevel();
        if (world != null) {
            ForestSpellFxEntity.play(world, effect, at, this.getYRot(), (float) size);
        }
    }

    // --- sounds ---------------------------------------------------------------------------------------------------

    /** Its cry as it is hurt, of Dofus. */
    @Override
    protected abstract SoundEvent getHurtVoice();

    /** Its cry as it dies, of Dofus. */
    @Override
    protected abstract SoundEvent getDeathVoice();

    @Override
    protected SoundEvent getHurtSound(DamageSource source) {
        return DofusSoundEventRegistry.FOREST_MOB_HURT;
    }

    @Override
    protected int getStepSoundGap(boolean running) {
        return 3;
    }
}
