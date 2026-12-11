package com.dofuscraft.entity;

import com.dofuscraft.entity.ai.EntityState;
import com.dofuscraft.entity.ai.brain.behavior.CastAtTargetBehavior;
import com.dofuscraft.entity.ai.brain.behavior.SkirmishBehavior;
import com.dofuscraft.registry.DofusEffectRegistry;
import com.dofuscraft.registry.DofusSoundEventRegistry;
import com.dofuscraft.spell.ActionPoints;
import com.dofuscraft.spell.Cells;
import com.dofuscraft.spell.Spell;
import com.mojang.datafixers.util.Pair;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.attributes.AttributeSupplier;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.Vec3;
import org.jetbrains.annotations.Nullable;

import java.util.List;

/**
 * The blue snapper of Dofus 3, the Pichon Bleu (monster 921): it keeps its distance and sends a Vaguelette at its
 * target, water running along the ground to it and bursting up there (see WaveletEntity): Water damage and a movement
 * point taken off. Its Résistivité, around it, takes Chance off the players and gives resistances to its allies.
 * Resists Water, weak to Fire and Air.
 */
public class BlueSnapperEntity extends SnapperEntity {
    private static final List<MobGrade> GRADES = List.of(
            new MobGrade(16, 2112, 90, 6, 64, 64, 64, 64, 48, 10, 10, -9, 50, -9, -1, 0),
            new MobGrade(17, 2278, 99, 6, 68, 68, 68, 68, 51, 12, 12, -7, 54, -7, -1, 0),
            new MobGrade(18, 2448, 110, 6, 72, 72, 72, 72, 54, 14, 14, -5, 58, -5, -1, 0),
            new MobGrade(19, 2622, 120, 6, 76, 76, 76, 76, 57, 16, 16, -3, 62, -3, -1, 0),
            new MobGrade(20, 2800, 130, 6, 80, 80, 80, 80, 60, 18, 18, -1, 66, -1, -1, 0));
    public static final int MOVEMENT_POINTS = 3;

    private static final double MIN_DISTANCE = 3.5;
    private static final double MAX_DISTANCE = 6;
    private static final double SKIRMISH_SPEED = 1;
    // sends its wave from that far at a target it sees
    private static final double MIN_WAVE_DISTANCE = 2.5;
    private static final double MAX_WAVE_DISTANCE = Cells.range(8);
    // animation.model.attack (a thrust, tools/models/pichons.py) sends it at 0.4 s, on the server 2 ticks later
    private static final int ATTACK_TICKS = 20;
    private static final int ATTACK_RELEASE_TICK = 10;
    // the wave starts this far in front of its feet
    private static final double WAVE_START = 0.6;
    private static final int RESISTANCE_COLOR = 0x2F88D8;

    public BlueSnapperEntity(EntityType<? extends BlueSnapperEntity> entityType, Level world) {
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
        CastAtTargetBehavior wavelet = attackAt(ATTACK_TICKS, ATTACK_RELEASE_TICK, Spell.BLUE_SNAPPER_WAVELET,
                DofusSoundEventRegistry.BLUE_SNAPPER_ATTACK, BlueSnapperEntity::sendWavelet);
        CastAtTargetBehavior resistivity = castAround(CAST_TICKS, CAST_RELEASE_TICK, Spell.BLUE_SNAPPER_RESISTIVITY,
                DofusSoundEventRegistry.BLUE_SNAPPER_CAST, (snapper, critical) -> {
                    if (snapper.level() instanceof ServerLevel world) {
                        snapper.weakenAround(DofusEffectRegistry.CHANCE_LOSS, critical);
                        snapper.strengthenAround(DofusEffectRegistry.RESISTANCE_BOOST, critical ? 2 : 1);
                        snapper.showZone(world, RESISTANCE_COLOR, ParticleTypes.SPLASH);
                    }
                });
        this.brain.setBehaviors(
                lookForTarget(),
                Pair.of(EntityState.APPROACHING, new SkirmishBehavior()
                        .distance(MIN_DISTANCE, MAX_DISTANCE)
                        .speed(SKIRMISH_SPEED)
                        .until((entity, target) -> choose(entity, target) != null)
                        .onStop(entity -> act(entity, BlueSnapperEntity::choose))),
                Pair.of(EntityState.ATTACKING, wavelet),
                Pair.of(EntityState.CASTING, resistivity)
        );
    }

    /** Its Résistivité when it can, for a player in its zone or an ally there; else its wave, at a target in range. */
    @Nullable
    private static EntityState choose(DofusMobEntity entity, LivingEntity target) {
        if (isCastReady(entity, Spell.BLUE_SNAPPER_RESISTIVITY)
                && (entity.distanceTo(target) <= ZONE_RADIUS || ((SnapperEntity) entity).alliesAround(ZONE_RADIUS).size() > 1)) {
            return EntityState.CASTING;
        }
        if (ActionPoints.canAfford(entity, Spell.BLUE_SNAPPER_WAVELET.actionPoints())
                && canThrowAt(entity, target, MIN_WAVE_DISTANCE, MAX_WAVE_DISTANCE)) {
            return EntityState.ATTACKING;
        }
        return null;
    }

    /** The water runs from in front of it to where its target stands now. */
    private static void sendWavelet(SnapperEntity snapper, LivingEntity target) {
        Vec3 from = snapper.position().add(Vec3.directionFromRotation(0, snapper.getYRot()).scale(WAVE_START));
        snapper.level().addFreshEntity(new WaveletEntity(snapper.level(), snapper, from, target.position()));
        snapper.level().playSound(null, from.x, from.y, from.z, SoundEvents.PLAYER_SPLASH, snapper.getSoundSource(), 0.6f, 1.2f);
    }

    @Override
    protected int getStepSoundGap(boolean running) {
        // a sound of 0.4 s per stride
        return running ? 8 : 0;
    }

    @Override
    protected SoundEvent getStepSound(boolean running) {
        return running ? DofusSoundEventRegistry.BLUE_SNAPPER_RUN : super.getStepSound(false);
    }
}
