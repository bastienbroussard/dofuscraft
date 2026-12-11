package com.dofuscraft.entity;

import com.dofuscraft.entity.ai.EntityState;
import com.dofuscraft.entity.ai.brain.behavior.CastAtTargetBehavior;
import com.dofuscraft.entity.ai.brain.behavior.SkirmishBehavior;
import com.dofuscraft.registry.DofusEntityRegistry;
import com.dofuscraft.registry.DofusSoundEventRegistry;
import com.dofuscraft.spell.ActionPoints;
import com.dofuscraft.spell.Cells;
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
 * The kloon snapper of Dofus 3, the Pichon Kloune (monster 924), a goldfish dressed as a clown: it keeps close and
 * throws a Blag at its target, a ball of cream hitting it of Earth, then of Air and of Fire a while later (see
 * SnapperProjectileEntity). Its Klounerie of Dofus, sending damage back to what hits it, is left out (the user's
 * choice). Resists every element a bit, and dodges the movement points taken off.
 */
public class KloonSnapperEntity extends SnapperEntity {
    private static final List<MobGrade> GRADES = List.of(
            new MobGrade(16, 2112, 90, 6, 64, 64, 64, 64, 48, 16, 16, 16, 16, 16, -1, 2),
            new MobGrade(17, 2278, 99, 6, 68, 68, 68, 68, 51, 17, 17, 17, 17, 17, -1, 2),
            new MobGrade(18, 2448, 110, 6, 72, 72, 72, 72, 54, 18, 18, 18, 18, 18, -1, 2),
            new MobGrade(19, 2622, 120, 6, 76, 76, 76, 76, 57, 19, 19, 19, 19, 19, -1, 2),
            new MobGrade(20, 2800, 130, 6, 80, 80, 80, 80, 60, 20, 20, 20, 20, 20, -1, 2));
    public static final int MOVEMENT_POINTS = 4;

    private static final double MIN_DISTANCE = 2.3;
    private static final double MAX_DISTANCE = 3.9;
    private static final double SKIRMISH_SPEED = 1;
    private static final double MIN_THROW_DISTANCE = 2;
    private static final double MAX_THROW_DISTANCE = Cells.range(3);
    // animation.model.attack (a spit, tools/models/pichons.py) throws it at 0.35 s, on the server 2 ticks later
    private static final int ATTACK_TICKS = 18;
    private static final int ATTACK_RELEASE_TICK = 9;

    public KloonSnapperEntity(EntityType<? extends KloonSnapperEntity> entityType, Level world) {
        super(entityType, world);
    }

    public static AttributeSupplier.Builder createAttributes() {
        return createSnapperAttributes(GRADES, MOVEMENT_POINTS);
    }

    @Override
    protected List<MobGrade> getGrades() {
        return GRADES;
    }

    @Override
    protected void initBrain() {
        CastAtTargetBehavior joke = attackAt(ATTACK_TICKS, ATTACK_RELEASE_TICK, Spell.KLOON_SNAPPER_JOKE,
                DofusSoundEventRegistry.KLOON_SNAPPER_ATTACK,
                (snapper, target) -> SnapperProjectileEntity.throwAt(snapper, DofusEntityRegistry.JOKE, target));
        this.brain.setBehaviors(
                lookForTarget(),
                Pair.of(EntityState.APPROACHING, new SkirmishBehavior()
                        .distance(MIN_DISTANCE, MAX_DISTANCE)
                        .speed(SKIRMISH_SPEED)
                        .until((entity, target) -> choose(entity, target) != null)
                        .onStop(entity -> act(entity, KloonSnapperEntity::choose))),
                Pair.of(EntityState.ATTACKING, joke)
        );
    }

    /** Its Blag, at a target in range. */
    @Nullable
    private static EntityState choose(DofusMobEntity entity, LivingEntity target) {
        if (ActionPoints.canAfford(entity, Spell.KLOON_SNAPPER_JOKE.actionPoints())
                && canThrowAt(entity, target, MIN_THROW_DISTANCE, MAX_THROW_DISTANCE)) {
            return EntityState.ATTACKING;
        }
        return null;
    }

    @Override
    protected int getStepSoundGap(boolean running) {
        // sounds of 0.9 and 0.7 s, a stride each
        return running ? 13 : 18;
    }

    @Override
    protected SoundEvent getStepSound(boolean running) {
        return running ? DofusSoundEventRegistry.KLOON_SNAPPER_RUN : DofusSoundEventRegistry.KLOON_SNAPPER_WALK;
    }

    @Override
    @Nullable
    protected SoundEvent getAmbientSound() {
        return DofusSoundEventRegistry.KLOON_SNAPPER_AMBIENT;
    }
}
