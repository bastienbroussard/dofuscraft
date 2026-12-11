package com.dofuscraft.entity;

import com.dofuscraft.entity.ai.EntityState;
import com.dofuscraft.registry.DofusSoundEventRegistry;
import com.dofuscraft.spell.Cells;
import com.dofuscraft.spell.Spell;
import com.mojang.datafixers.util.Pair;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.attributes.AttributeSupplier;
import net.minecraft.world.level.Level;
import org.jetbrains.annotations.Nullable;

import java.util.List;

/**
 * The Pissenlit Miroitant of Incarnam (monster 979 of Dofus 3), level 2 to 6: a dandelion afraid of everything. It keeps
 * away from its target and casts Herbe Sauvage at it, once a turn, like the evil dandelion of the fields
 * (FieldPlantEntity#savageGrass): Fire damage where it stood, 2 movement points off.
 */
public class FrightenedDandelionEntity extends IncarnamMobEntity {
    private static final List<MobGrade> GRADES = List.of(
            new MobGrade(2, 60, 18, 6, 0, 0, 0, 0, 0, -25, 0, -25, -10, -4, 0, 0),
            new MobGrade(3, 70, 21, 6, 0, 0, 0, 0, 0, -20, 0, -20, -8, -3, 0, 0),
            new MobGrade(4, 90, 24, 6, 0, 0, 0, 0, 0, -15, 0, -15, -6, -2, 0, 0),
            new MobGrade(5, 110, 28, 6, 0, 0, 0, 0, 0, -10, 0, -10, -4, -1, 0, 0),
            new MobGrade(6, 130, 32, 6, 0, 0, 0, 0, 0, -5, 0, -5, -2, 0, 0, 0));
    private static final int MOVEMENT_POINTS = 3;

    private static final double MIN_DISTANCE = 3.5;
    private static final double MAX_DISTANCE = 5.5;
    // up to 5 cells: animation.model.attack (tools/models/incarnam_plants.py) pushes at 0.55 s
    private static final double GRASS_MAX_DISTANCE = Cells.range(5);
    private static final int GRASS_TICKS = 24;
    private static final int GRASS_RELEASE_TICK = 13;

    public FrightenedDandelionEntity(EntityType<? extends FrightenedDandelionEntity> entityType, Level world) {
        super(entityType, world);
    }

    public static AttributeSupplier.Builder createAttributes() {
        return createIncarnamAttributes(GRADES, MOVEMENT_POINTS);
    }

    @Override
    protected List<MobGrade> getGrades() {
        return GRADES;
    }

    @Override
    protected void initBrain() {
        this.brain.setBehaviors(
                lookForTarget(),
                skirmish(MIN_DISTANCE, MAX_DISTANCE, FrightenedDandelionEntity::choose),
                Pair.of(EntityState.ATTACKING, castAt(GRASS_TICKS, GRASS_RELEASE_TICK, Spell.FRIGHTENED_DANDELION_SAVAGE_GRASS, ATTACK_TRIGGER,
                        ONCE_A_TURN_TICKS, DofusSoundEventRegistry.FRIGHTENED_DANDELION_GRASS,
                        (FrightenedDandelionEntity dandelion, LivingEntity target) -> dandelion.savageGrass(
                                Spell.FRIGHTENED_DANDELION_SAVAGE_GRASS, target.position(), DofusSoundEventRegistry.FRIGHTENED_DANDELION_GRASS_VOICE)))
        );
    }

    @Nullable
    private static EntityState choose(DofusMobEntity entity, LivingEntity target) {
        return isCastReady(entity, Spell.FRIGHTENED_DANDELION_SAVAGE_GRASS) && canCastAt(entity, target, 0, GRASS_MAX_DISTANCE)
                ? EntityState.ATTACKING : null;
    }

    // --- sounds -----------------------------------------------------------------------------------------------------

    @Override
    protected SoundEvent getStepSound(boolean running) {
        return running ? DofusSoundEventRegistry.MISTY_PLANT_RUN : DofusSoundEventRegistry.MISTY_PLANT_STEP;
    }

    @Override
    protected SoundEvent getHurtSound(DamageSource source) {
        return DofusSoundEventRegistry.MISTY_PLANT_HURT;
    }

    @Override
    protected SoundEvent getHurtVoice() {
        return DofusSoundEventRegistry.FRIGHTENED_DANDELION_HURT_VOICE;
    }

    @Override
    protected SoundEvent getDeathSound() {
        return DofusSoundEventRegistry.FRIGHTENED_DANDELION_DEATH;
    }

    @Override
    protected SoundEvent getDeathVoice() {
        return DofusSoundEventRegistry.FRIGHTENED_DANDELION_DEATH_VOICE;
    }
}
