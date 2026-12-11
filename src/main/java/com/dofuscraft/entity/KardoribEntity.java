package com.dofuscraft.entity;

import com.dofuscraft.entity.ai.EntityState;
import com.dofuscraft.entity.ai.brain.behavior.BiteBehavior;
import com.dofuscraft.entity.ai.brain.behavior.WaitBehavior;
import com.dofuscraft.registry.DofusEntityRegistry;
import com.dofuscraft.registry.DofusSoundEventRegistry;
import com.dofuscraft.spell.Spell;
import com.mojang.datafixers.util.Pair;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.ai.attributes.AttributeSupplier;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.Level;
import org.jetbrains.annotations.Nullable;

import java.util.List;

/**
 * The Kardorib (monster 4052 of Dofus 3), level 10: a rib cage on two legs that Kardorim calls out of the ground. Its bones
 * come together, then it skewers its target (Embrochement), pushing it 2 cells back. It falls with its lord.
 */
public class KardoribEntity extends ChaferEntity {
    // the same whatever the grade of Kardorim
    private static final List<MobGrade> GRADES = List.of(
            new MobGrade(10, 0, 60, 5, 40, 0, 0, 40, 0, 0, 0, 0, 0, 0, 4, 15));
    private static final int MOVEMENT_POINTS = 4;

    // animation.model.spawn (tools/models/kardorib.py), its bones out of the ground, locking together, then it roars
    private static final int ENTER_TICKS = 22;
    private static final int ROAR_TICK = 10;
    // animation.model.attack charges up, then thrusts its horns at 0.85 s
    private static final int SKEWER_TICKS = 28;
    private static final int SKEWER_TICK = 19;
    private static final double HORNS_DISTANCE = 0.9;
    private static final double HORNS_HEIGHT = 0.8;
    private static final double SKEWER_PUSH_CELLS = 2;

    public KardoribEntity(EntityType<? extends KardoribEntity> entityType, Level world) {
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
    protected EntityState spawnState() {
        return EntityState.ENTERING;
    }

    @Override
    protected void initBrain() {
        BiteBehavior skewer = melee(ATTACK_TRIGGER, SKEWER_TICKS, SKEWER_TICK, Spell.KARDORIB_SKEWERING, 0, ONCE_A_TURN_TICKS,
                Cue.of(DofusSoundEventRegistry.KARDORIB_SKEWER, DofusSoundEventRegistry.KARDORIB_SKEWER_VOICE, 0), (entity, target, hit) -> {
                    KardoribEntity kardorib = (KardoribEntity) entity;
                    kardorib.playSoundAt(target.position(), DofusSoundEventRegistry.INCARNAM_SKEWERING, 1f, 1f);
                    if (target instanceof Player player) {
                        kardorib.pushBack(player, player.position().subtract(kardorib.position()), SKEWER_PUSH_CELLS);
                    }
                });
        skewer.onStart(entity -> ((KardoribEntity) entity).playEffectAhead(DofusEntityRegistry.SKEWERING, HORNS_DISTANCE, HORNS_HEIGHT, SKEWER_TICK));
        this.brain.setBehaviors(
                lookForTarget(),
                Pair.of(EntityState.ENTERING, new WaitBehavior(ENTER_TICKS)
                        .onStart(entity -> ((KardoribEntity) entity).enter())
                        .onStop(FieldPlantEntity::backToTarget)),
                chase((entity, target) -> canStrike(entity, target, Spell.KARDORIB_SKEWERING) ? EntityState.ATTACKING : null),
                Pair.of(EntityState.ATTACKING, skewer)
        );
    }

    private void enter() {
        this.groundDebris(this.position(), 30, 0.35);
        this.playSoundAt(this.position(), DofusSoundEventRegistry.CHAFER_DEATH, 0.8f, 1.2f);
        this.later(ROAR_TICK, () -> {
            playSound(this, DofusSoundEventRegistry.KARDORIB_ROAR, 1f, 1f);
            playSound(this, DofusSoundEventRegistry.KARDORIB_ROAR_VOICE, 1f, 1f);
        });
    }

    // --- sounds -----------------------------------------------------------------------------------------------------

    @Override
    protected SoundEvent getStepSound(boolean running) {
        return running ? DofusSoundEventRegistry.KARDORIB_RUN : DofusSoundEventRegistry.KARDORIB_STEP;
    }

    @Override
    protected int getStepSoundGap(boolean running) {
        return 6;
    }

    @Override
    @Nullable
    protected SoundEvent getAmbientSound() {
        return null;
    }

    @Override
    protected SoundEvent getHurtSound(DamageSource source) {
        return DofusSoundEventRegistry.KARDORIB_HURT;
    }

    @Override
    protected SoundEvent getHurtVoice() {
        return DofusSoundEventRegistry.KARDORIB_HURT_VOICE;
    }

    @Override
    protected SoundEvent getDeathSound() {
        return DofusSoundEventRegistry.KARDORIB_DEATH;
    }

    @Override
    protected SoundEvent getDeathVoice() {
        return DofusSoundEventRegistry.KARDORIB_DEATH_VOICE;
    }
}
