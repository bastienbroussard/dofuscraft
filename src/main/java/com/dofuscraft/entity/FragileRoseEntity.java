package com.dofuscraft.entity;

import com.dofuscraft.entity.ai.EntityState;
import com.dofuscraft.fight.PointsRemoval;
import com.dofuscraft.registry.DofusEntityRegistry;
import com.dofuscraft.registry.DofusSoundEventRegistry;
import com.dofuscraft.spell.Spell;
import com.mojang.datafixers.util.Pair;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.attributes.AttributeSupplier;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.Level;
import org.jetbrains.annotations.Nullable;

import java.util.List;

/**
 * The Rose Vaporeuse of Incarnam (monster 980 of Dofus 3), level 2 to 6. Empoisonnement: a poisoned petal up to 3 cells
 * away, every 3 turns, the same as the one of the demonic rose (see PlantProjectileEntity); Effleurement: a slap of its
 * leaf in contact, an action point and a movement point off.
 */
public class FragileRoseEntity extends IncarnamMobEntity {
    private static final List<MobGrade> GRADES = List.of(
            new MobGrade(2, 60, 18, 4, 0, 10, 0, 0, 0, -4, -10, -3, -10, -4, 0, 0),
            new MobGrade(3, 70, 21, 4, 0, 10, 0, 0, 0, -4, -9, -3, -9, -4, 0, 0),
            new MobGrade(4, 90, 24, 4, 0, 10, 0, 0, 0, -3, -8, -2, -8, -3, 0, 0),
            new MobGrade(5, 110, 28, 4, 0, 10, 0, 0, 0, -2, -7, -1, -7, -2, 0, 0),
            new MobGrade(6, 130, 32, 4, 0, 30, 0, 0, 0, -2, -6, -1, -6, -2, 0, 0));
    private static final int MOVEMENT_POINTS = 3;

    // animation.model.attack (tools/models/incarnam_plants.py) strikes with its flower at 0.4 s
    private static final int TOUCH_TICKS = 18;
    private static final int TOUCH_TICK = 10;
    private static final double TOUCH_KNOCKBACK = 0.2;
    // animation.model.cast blows its petal at 0.55 s, a green drop of poison falling on who it hits
    private static final double PETAL_MIN_DISTANCE = 2;
    private static final double PETAL_MAX_DISTANCE = 6.5;
    private static final int PETAL_TICKS = 24;
    private static final int PETAL_RELEASE_TICK = 13;
    private static final int PETAL_COOLDOWN = 3 * Spell.TURN_TICKS;

    public FragileRoseEntity(EntityType<? extends FragileRoseEntity> entityType, Level world) {
        super(entityType, world);
        this.mouthDistance = 0.5;
        this.mouthHeight = 0.55;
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
                chase(FragileRoseEntity::choose),
                Pair.of(EntityState.ATTACKING, melee(ATTACK_TRIGGER, TOUCH_TICKS, TOUCH_TICK, Spell.FRAGILE_ROSE_LIGHT_TOUCH, TOUCH_KNOCKBACK, 0,
                        Cue.of(DofusSoundEventRegistry.FRAGILE_ROSE_TOUCH, DofusSoundEventRegistry.FRAGILE_ROSE_ATTACK_VOICE, 0),
                        (entity, target, hit) -> PointsRemoval.takeOff(target, Spell.FRAGILE_ROSE_LIGHT_TOUCH_MP, entity))),
                Pair.of(EntityState.CASTING, castAt(PETAL_TICKS, PETAL_RELEASE_TICK, Spell.DEMONIC_ROSE_POISONED_PETAL, CAST_TRIGGER, PETAL_COOLDOWN,
                        DofusSoundEventRegistry.FRAGILE_ROSE_PETAL, (FragileRoseEntity rose, LivingEntity target) -> {
                            PlantProjectileEntity.throwAt(rose, DofusEntityRegistry.POISONED_PETAL, target);
                            playSound(rose, DofusSoundEventRegistry.FRAGILE_ROSE_ATTACK_VOICE, 1f, 1f);
                        }))
        );
    }

    @Nullable
    private static EntityState choose(DofusMobEntity entity, LivingEntity target) {
        if (isCastReady(entity, Spell.DEMONIC_ROSE_POISONED_PETAL) && canCastAt(entity, target, PETAL_MIN_DISTANCE, PETAL_MAX_DISTANCE)) {
            return EntityState.CASTING;
        }
        return canStrike(entity, target, Spell.FRAGILE_ROSE_LIGHT_TOUCH) ? EntityState.ATTACKING : null;
    }

    @Override
    void poisoned(Player player) {
        this.playEffect(DofusEntityRegistry.POISON_DRIP, player.position());
        this.playSoundAt(player.position(), DofusSoundEventRegistry.INCARNAM_POISON_DRIP, 1f, 1f);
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
        return DofusSoundEventRegistry.FRAGILE_ROSE_HURT_VOICE;
    }

    @Override
    protected SoundEvent getDeathSound() {
        return DofusSoundEventRegistry.FRAGILE_ROSE_DEATH;
    }

    @Override
    protected SoundEvent getDeathVoice() {
        return DofusSoundEventRegistry.FRAGILE_ROSE_DEATH_VOICE;
    }
}
