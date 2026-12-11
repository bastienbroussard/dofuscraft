package com.dofuscraft.entity;

import com.dofuscraft.entity.ai.EntityState;
import com.dofuscraft.entity.ai.brain.behavior.ChaseBehavior;
import com.dofuscraft.registry.DofusEntityRegistry;
import com.dofuscraft.registry.DofusSoundEventRegistry;
import com.dofuscraft.spell.Spell;
import com.mojang.datafixers.util.Pair;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.attributes.AttributeSupplier;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.Level;

import java.util.List;

/**
 * The Tofu Chimérique of Incarnam (monster 970 of Dofus 3), level 1 to 5: a ball of feathers of two colors, very quick.
 * Béco du Tofu, once a turn: it leaps at its target up to 2 cells away, beak first; it keeps out of reach until the next
 * one, like the sick tofu.
 */
public class ChimericTofuEntity extends IncarnamMobEntity {
    private static final List<MobGrade> GRADES = List.of(
            new MobGrade(1, 50, 15, 4, 0, 0, 0, 20, 0, 0, -10, -5, 0, 5, 0, 0),
            new MobGrade(2, 60, 18, 4, 0, 0, 0, 22, 0, 0, -9, -4, 0, 6, 0, 0),
            new MobGrade(3, 70, 21, 4, 0, 0, 0, 24, 0, 0, -8, -3, 0, 7, 0, 0),
            new MobGrade(4, 90, 24, 4, 0, 0, 0, 26, 0, 0, -7, -2, 0, 8, 0, 0),
            new MobGrade(5, 110, 28, 4, 0, 0, 0, 28, 0, 0, -6, -1, 0, 9, 0, 0));
    private static final int MOVEMENT_POINTS = 6;

    // a part of its 6 points: at its full speed nobody would ever catch it
    private static final double MIN_DISTANCE = 3.5;
    private static final double MAX_DISTANCE = 7;
    // animation.model.attack (tools/models/chimeric_tofu.py) dashes, its beak in at 0.4 s, where its target stands as it
    // leaps, then flutters back down
    private static final int KISS_TICKS = 26;
    private static final int KISS_RELEASE_TICK = 10;
    private static final int KISS_VOICE_TICK = 5;
    private static final int KISS_LEAP_TICKS = 4;
    private static final double KISS_MAX_LEAP = 2.5;
    private static final double KISS_START_GAP = 2.8;
    private static final double BEAK_DISTANCE = 1;
    private static final double KISS_REACH = 1.6;
    private static final double KISS_HALF_WIDTH = 0.35;

    public ChimericTofuEntity(EntityType<? extends ChimericTofuEntity> entityType, Level world) {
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
                chase(ChimericTofuEntity::choose),
                retreat(MIN_DISTANCE, MAX_DISTANCE, ChimericTofuEntity::choose),
                Pair.of(EntityState.ATTACKING, cast(ATTACK_TRIGGER, KISS_TICKS, KISS_RELEASE_TICK, Spell.CHIMERIC_TOFU_KISS, ONCE_A_TURN_TICKS,
                        Cue.of(DofusSoundEventRegistry.SICK_TOFU_PECK, DofusSoundEventRegistry.SICK_TOFU_ATTACK_VOICE, KISS_VOICE_TICK),
                        (ChimericTofuEntity tofu, LivingEntity target) -> tofu.later(KISS_RELEASE_TICK - KISS_LEAP_TICKS, () -> tofu.leapAt(target)),
                        (ChimericTofuEntity tofu, LivingEntity target) -> tofu.kiss())
                        .lockAim(KISS_LEAP_TICKS))
        );
    }

    /** Its beak when it can, going at its target for that; else out of reach. */
    private static EntityState choose(DofusMobEntity entity, LivingEntity target) {
        if (!isCastReady(entity, Spell.CHIMERIC_TOFU_KISS)) {
            return EntityState.FLEEING;
        }
        return ChaseBehavior.gap(entity, target) <= KISS_START_GAP && entity.hasLineOfSight(target) ? EntityState.ATTACKING : null;
    }

    private void leapAt(LivingEntity target) {
        double distance = Mth.clamp(horizontalDistance(this.position(), target.position()) - BEAK_DISTANCE, 0, KISS_MAX_LEAP);
        if (distance > 0) {
            this.leap(this.ahead(distance), KISS_LEAP_TICKS);
        }
    }

    private void kiss() {
        for (Player player : this.playersAhead(KISS_REACH, KISS_HALF_WIDTH)) {
            this.hit(player, Spell.CHIMERIC_TOFU_KISS);
            this.playEffectOn(DofusEntityRegistry.BEAK_SNAP, player);
        }
    }

    // --- sounds: the ones of the sick tofu, as in Dofus -------------------------------------------------------------

    @Override
    protected SoundEvent getStepSound(boolean running) {
        return DofusSoundEventRegistry.SICK_TOFU_STEP;
    }

    @Override
    protected SoundEvent getAmbientSound() {
        return DofusSoundEventRegistry.CHIMERIC_TOFU_AMBIENT;
    }

    @Override
    public int getAmbientSoundInterval() {
        return 200;
    }

    @Override
    protected SoundEvent getHurtVoice() {
        return DofusSoundEventRegistry.SICK_TOFU_HURT_VOICE;
    }

    @Override
    protected SoundEvent getDeathVoice() {
        return DofusSoundEventRegistry.SICK_TOFU_DEATH_VOICE;
    }

    @Override
    protected SoundEvent getDeathSound() {
        return DofusSoundEventRegistry.SICK_TOFU_DEATH;
    }
}
