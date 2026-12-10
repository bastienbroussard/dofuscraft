package com.dofuscraft.entity;

import com.dofuscraft.entity.ai.EntityState;
import com.dofuscraft.entity.ai.brain.behavior.BiteBehavior;
import com.dofuscraft.entity.ai.brain.behavior.CastAtTargetBehavior;
import com.dofuscraft.entity.ai.brain.behavior.ChaseBehavior;
import com.dofuscraft.fight.PointsRemoval;
import com.dofuscraft.registry.DofusEntityRegistry;
import com.dofuscraft.registry.DofusSoundEventRegistry;
import com.dofuscraft.spell.ActionPoints;
import com.dofuscraft.spell.Spell;
import com.mojang.datafixers.util.Pair;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.attributes.AttributeSupplier;
import net.minecraft.world.level.Level;
import org.jetbrains.annotations.Nullable;

import java.util.List;

/**
 * The Rose Démoniaque of Dofus 3 (monster 78): it runs at its target and slashes it with its thorny arms (Rose
 * Épineuse: Water damage, an action point and a movement point taken off for a turn), and every few turns flicks a
 * poisoned petal at it from a little farther (Pétale Empoisonné: Earth damage for a while after, see Poisons). Resists
 * Fire, weak to Earth.
 */
public class DemonicRoseEntity extends FieldPlantEntity {
    private static final List<MobGrade> GRADES = List.of(
            new MobGrade(16, 2112, 90, 5, 64, 64, 64, 64, 48, 0, -19, 31, -9, 6, -1, 0),
            new MobGrade(17, 2278, 99, 5, 68, 68, 68, 68, 51, 0, -18, 32, -8, 7, -1, 0),
            new MobGrade(18, 2448, 110, 5, 72, 72, 72, 72, 54, 0, -17, 33, -7, 8, -1, 0),
            new MobGrade(19, 2622, 120, 5, 76, 76, 76, 76, 57, 0, -16, 34, -6, 9, -1, 0),
            new MobGrade(20, 2800, 130, 5, 80, 80, 80, 80, 60, 0, -15, 35, -5, 10, -1, 0));
    public static final int MOVEMENT_POINTS = 3;

    private static final double CHASE_SPEED = 1;
    // Rose Épineuse on a target that close (between their boxes): animation.model.attack (tools/models/field_plants.py)
    // swipes at 0.35 s, on the server 2 ticks later, on what is still within its reach in front of it then
    private static final double STRIKE_START_DISTANCE = 0.5;
    private static final int STRIKE_TICKS = 16;
    private static final int STRIKE_TICK = 9;
    private static final double STRIKE_REACH = 1.2;
    private static final double STRIKE_KNOCKBACK = 0.3;
    // Pétale Empoisonné, from 1 to 3 cells, every 3 turns: animation.model.cast flicks it at 0.4 s
    private static final double PETAL_MIN_DISTANCE = 1.5;
    private static final double PETAL_MAX_DISTANCE = 7;
    private static final int PETAL_TICKS = 18;
    private static final int PETAL_RELEASE_TICK = 10;
    private static final int PETAL_COOLDOWN = 3 * Spell.TURN_TICKS;

    public DemonicRoseEntity(EntityType<? extends DemonicRoseEntity> entityType, Level world) {
        super(entityType, world);
    }

    public static AttributeSupplier.Builder createAttributes() {
        return createPlantAttributes(GRADES, MOVEMENT_POINTS);
    }

    @Override
    protected List<MobGrade> getGrades() {
        return GRADES;
    }

    @Override
    protected void initBrain() {
        BiteBehavior spinyRose = strike(STRIKE_TICKS, STRIKE_TICK, Spell.DEMONIC_ROSE_SPINY_ROSE, STRIKE_REACH, STRIKE_KNOCKBACK,
                DofusSoundEventRegistry.DEMONIC_ROSE_ATTACK, DofusSoundEventRegistry.DEMONIC_ROSE_ATTACK_VOICE,
                (entity, target, hit) -> {
                    Spell.Removal actionPoints = Spell.DEMONIC_ROSE_SPINY_ROSE.removal();
                    if (actionPoints != null) {
                        PointsRemoval.takeOff(target, actionPoints, actionPoints.amount(), actionPoints.amount(), entity);
                    }
                    Spell.Removal movementPoints = Spell.DEMONIC_ROSE_SPINY_ROSE_MP;
                    PointsRemoval.takeOff(target, movementPoints, movementPoints.amount(), movementPoints.amount(), entity);
                });
        CastAtTargetBehavior poisonedPetal = castAt(PETAL_TICKS, PETAL_RELEASE_TICK, Spell.DEMONIC_ROSE_POISONED_PETAL, CAST_TRIGGER,
                PETAL_COOLDOWN, DofusSoundEventRegistry.DEMONIC_ROSE_CAST,
                (DemonicRoseEntity rose, LivingEntity target) -> {
                    PlantProjectileEntity.throwAt(rose, DofusEntityRegistry.POISONED_PETAL, target);
                    playSound(rose, DofusSoundEventRegistry.DEMONIC_ROSE_CAST_VOICE, 0.8f, 1f);
                });
        this.brain.setBehaviors(
                lookForTarget(),
                Pair.of(EntityState.APPROACHING, new ChaseBehavior()
                        .speed(CHASE_SPEED)
                        .reach(STRIKE_START_DISTANCE)
                        .until((entity, target) -> choose(entity, target) != null)
                        .onStop(entity -> act(entity, DemonicRoseEntity::choose))),
                Pair.of(EntityState.ATTACKING, spinyRose),
                Pair.of(EntityState.CASTING, poisonedPetal)
        );
    }

    /** Its petal when it can, at a target a little away; its thorns once close to it. */
    @Nullable
    private static EntityState choose(DofusMobEntity entity, LivingEntity target) {
        if (isCastReady(entity, Spell.DEMONIC_ROSE_POISONED_PETAL)
                && canCastAt(entity, target, PETAL_MIN_DISTANCE, PETAL_MAX_DISTANCE)) {
            return EntityState.CASTING;
        }
        if (ChaseBehavior.gap(entity, target) <= STRIKE_START_DISTANCE
                && ActionPoints.canAfford(entity, Spell.DEMONIC_ROSE_SPINY_ROSE.actionPoints())) {
            return EntityState.ATTACKING;
        }
        return null;
    }

    // --- sounds ---------------------------------------------------------------------------------------------------

    @Override
    protected SoundEvent getStepSound(boolean running) {
        return DofusSoundEventRegistry.SNAPPER_STEP;
    }

    @Override
    protected SoundEvent getHurtVoice() {
        return DofusSoundEventRegistry.DEMONIC_ROSE_HURT_VOICE;
    }

    @Override
    protected SoundEvent getDeathVoice() {
        return DofusSoundEventRegistry.DEMONIC_ROSE_DEATH_VOICE;
    }
}
