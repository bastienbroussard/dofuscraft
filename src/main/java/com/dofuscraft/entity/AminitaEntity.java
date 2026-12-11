package com.dofuscraft.entity;

import com.dofuscraft.entity.ai.EntityState;
import com.dofuscraft.entity.spell.UndergroundSpellFxEntity;
import com.dofuscraft.registry.DofusEffectRegistry;
import com.dofuscraft.registry.DofusEntityRegistry;
import com.dofuscraft.registry.DofusSoundEventRegistry;
import com.dofuscraft.spell.Spell;
import com.mojang.datafixers.util.Pair;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.attributes.AttributeSupplier;
import net.minecraft.world.level.Level;
import org.jetbrains.annotations.Nullable;

import java.util.List;

/**
 * The Aminite of Incarnam (monster 4107 of Dofus 3), level 5 to 9, a walking mushroom. Coup de Piléus: it rams with its
 * cap, an action point off, its own damage up for 5 turns (by 5, not adding up here; 2 more each time in Dofus); Spore
 * Tensia, every 7 turns: a dome of spores, each hit on it doing 7 less for a turn.
 */
public class AminitaEntity extends IncarnamMobEntity {
    private static final List<MobGrade> GRADES = List.of(
            new MobGrade(5, 110, 28, 7, 20, 150, 0, 10, 0, 20, 0, -10, 10, -10, 0, 0),
            new MobGrade(6, 130, 32, 7, 25, 160, 0, 15, 0, 21, 0, -9, 11, -9, 0, 0),
            new MobGrade(7, 160, 36, 7, 30, 170, 0, 20, 0, 22, 0, -8, 12, -8, 0, 0),
            new MobGrade(8, 190, 40, 7, 35, 180, 0, 25, 0, 23, 0, -7, 13, -7, 0, 0),
            new MobGrade(9, 230, 44, 7, 40, 190, 0, 30, 0, 24, 0, -6, 14, -6, 0, 0));
    private static final int MOVEMENT_POINTS = 3;

    // animation.model.attack (tools/models/aminita.py) leaps, the top of its cap in at 0.65 s: 2 damage more each time
    private static final int SMASH_TICKS = 30;
    private static final int SMASH_TICK = 15;
    private static final Cue SMASH_CUE = new Cue(DofusSoundEventRegistry.AMINITA_SMASH, 2, DofusSoundEventRegistry.AMINITA_ATTACK_VOICE, 6);
    private static final double SMASH_KNOCKBACK = 0.5;
    private static final int SMASH_BOOST = 2;
    private static final int SMASH_MAX_BOOST = 10;
    private static final int SMASH_BOOST_TICKS = 5 * Spell.TURN_TICKS;
    // animation.model.cast stretches up from 0.5 s
    private static final double SPORE_MAX_DISTANCE = 6;
    private static final int SPORE_TICKS = 36;
    private static final int SPORE_RELEASE_TICK = 12;
    private static final Cue SPORE_CUE = new Cue(DofusSoundEventRegistry.AMINITA_SPORE, 2, DofusSoundEventRegistry.AMINITA_ATTACK_VOICE, 2);
    private static final int SPORE_COOLDOWN = 7 * Spell.TURN_TICKS;
    private static final int SPORE_RESISTANCE = 7;

    public AminitaEntity(EntityType<? extends AminitaEntity> entityType, Level world) {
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
                chase(AminitaEntity::choose),
                Pair.of(EntityState.ATTACKING, melee(ATTACK_TRIGGER, SMASH_TICKS, SMASH_TICK, Spell.AMINITA_CAP_SMASH, SMASH_KNOCKBACK, 0,
                        SMASH_CUE, (entity, target, hit) -> ((AminitaEntity) entity).smashed(target))),
                Pair.of(EntityState.CASTING, cast(CAST_TRIGGER, SPORE_TICKS, SPORE_RELEASE_TICK, Spell.AMINITA_TENSIA_SPORE, SPORE_COOLDOWN,
                        SPORE_CUE, null,
                        (AminitaEntity aminita, LivingEntity target) -> aminita.flare()))
        );
    }

    @Nullable
    private static EntityState choose(DofusMobEntity entity, LivingEntity target) {
        if (isCastReady(entity, Spell.AMINITA_TENSIA_SPORE) && entity.distanceTo(target) <= SPORE_MAX_DISTANCE) {
            return EntityState.CASTING;
        }
        return canStrike(entity, target, Spell.AMINITA_CAP_SMASH) ? EntityState.ATTACKING : null;
    }

    private void smashed(LivingEntity target) {
        this.playEffectOn(DofusEntityRegistry.CAP_SMASH, target);
        MobEffectInstance boost = this.getEffect(DofusEffectRegistry.DAMAGE_BOOST);
        int damage = Math.min(SMASH_MAX_BOOST, (boost != null ? boost.getAmplifier() + 1 : 0) + SMASH_BOOST);
        this.addEffect(new MobEffectInstance(DofusEffectRegistry.DAMAGE_BOOST, SMASH_BOOST_TICKS, damage - 1), this);
    }

    private void flare() {
        this.addEffect(new MobEffectInstance(DofusEffectRegistry.FIXED_RESISTANCE_BOOST, Spell.TURN_TICKS, SPORE_RESISTANCE - 1), this);
    }

    @Override
    protected EntityType<UndergroundSpellFxEntity> deathEffect() {
        return DofusEntityRegistry.SPORE_BURST;
    }

    // --- sounds ---------------------------------------------------------------------------------------------------

    @Override
    protected SoundEvent getStepSound(boolean running) {
        return DofusSoundEventRegistry.AMINITA_STEP;
    }

    @Override
    protected SoundEvent getHurtSound(DamageSource source) {
        return DofusSoundEventRegistry.AMINITA_HURT;
    }

    @Override
    protected SoundEvent getDeathSound() {
        return DofusSoundEventRegistry.AMINITA_DEATH;
    }

    @Override
    protected int getStepSoundGap(boolean running) {
        return 6;
    }

    @Override
    protected SoundEvent getHurtVoice() {
        return DofusSoundEventRegistry.AMINITA_HURT_VOICE;
    }

    @Override
    protected SoundEvent getDeathVoice() {
        return DofusSoundEventRegistry.AMINITA_DEATH_VOICE;
    }
}
