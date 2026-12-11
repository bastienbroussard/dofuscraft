package com.dofuscraft.entity;

import com.dofuscraft.entity.ai.EntityState;
import com.dofuscraft.registry.DofusEffectRegistry;
import com.dofuscraft.registry.DofusEntityRegistry;
import com.dofuscraft.registry.DofusSoundEventRegistry;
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
 * The Sergent Chafer of Incarnam (monster 4050 of Dofus 3), level 7 to 11, a crest on its helmet. Petit coup du Chafer with
 * its broad sword; Frénésie, every 3 turns: its sword to the sky, 50 Power to all its group for 2 turns.
 */
public class ChaferSergeantEntity extends ChaferEntity {
    private static final List<MobGrade> GRADES = List.of(
            new MobGrade(7, 160, 36, 6, 60, 60, 0, 0, 20, 0, 0, 10, 0, 0, 7, 5),
            new MobGrade(8, 190, 40, 6, 70, 70, 0, 0, 25, 0, 0, 11, 0, 0, 7, 5),
            new MobGrade(9, 230, 44, 6, 80, 80, 0, 0, 30, 0, 0, 12, 0, 0, 7, 5),
            new MobGrade(10, 280, 49, 6, 90, 90, 0, 0, 35, 0, 0, 13, 0, 0, 7, 5),
            new MobGrade(11, 340, 54, 6, 100, 100, 0, 0, 40, 0, 0, 14, 0, 0, 6, 5));
    private static final int MOVEMENT_POINTS = 3;

    private static final double SLICE_KNOCKBACK = 0.45;
    // animation.model.cast (tools/models/incarnam_chafers.py) stabs ahead again and again from 0.4 s, ghosts of its sword
    // drawn around it
    private static final int FRENZY_TICKS = 22;
    private static final int FRENZY_RELEASE_TICK = 10;
    private static final int FRENZY_VOICE_TICK = 2;
    private static final int BLADES_TICK = 7;
    private static final double BLADES_HEIGHT = 0.95;
    private static final int FRENZY_COOLDOWN = 3 * Spell.TURN_TICKS;
    private static final int FRENZY_BOOST_TICKS = 2 * Spell.TURN_TICKS;
    // 25 Power a level
    private static final int FRENZY_LEVELS = 2;

    public ChaferSergeantEntity(EntityType<? extends ChaferSergeantEntity> entityType, Level world) {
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
                chase(ChaferSergeantEntity::choose),
                Pair.of(EntityState.ATTACKING, slice(SLICE_KNOCKBACK, DofusSoundEventRegistry.CHAFER_SERGEANT_SLICE, DofusEntityRegistry.SERGEANT_SLASH)),
                Pair.of(EntityState.CASTING, cast(CAST_TRIGGER, FRENZY_TICKS, FRENZY_RELEASE_TICK, Spell.CHAFER_SERGEANT_FRENZY, FRENZY_COOLDOWN,
                        Cue.of(DofusSoundEventRegistry.CHAFER_SERGEANT_FRENZY, DofusSoundEventRegistry.CHAFER_SHOUT_VOICE, FRENZY_VOICE_TICK),
                        (ChaferSergeantEntity chafer, LivingEntity target) ->
                                chafer.playEffectAhead(DofusEntityRegistry.FRENZY_BLADES, 0, BLADES_HEIGHT, BLADES_TICK),
                        (ChaferSergeantEntity chafer, LivingEntity target) ->
                                chafer.strengthen(DofusEffectRegistry.POWER_BOOST, FRENZY_BOOST_TICKS, FRENZY_LEVELS - 1, null)))
        );
    }

    @Nullable
    private static EntityState choose(DofusMobEntity entity, LivingEntity target) {
        if (isCastReady(entity, Spell.CHAFER_SERGEANT_FRENZY)) {
            return EntityState.CASTING;
        }
        return canStrike(entity, target, Spell.CHAFER_SLICE) ? EntityState.ATTACKING : null;
    }

    // --- sounds -----------------------------------------------------------------------------------------------------

    @Override
    protected SoundEvent getStepSound(boolean running) {
        return DofusSoundEventRegistry.CHAFER_PIKEMAN_STEP;
    }

    @Override
    protected SoundEvent getHurtSound(DamageSource source) {
        return DofusSoundEventRegistry.CHAFER_PIKEMAN_HURT;
    }

    @Override
    protected SoundEvent getDeathSound() {
        return DofusSoundEventRegistry.CHAFER_SERGEANT_DEATH;
    }
}
