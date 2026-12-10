package com.dofuscraft.entity;

import com.dofuscraft.entity.ai.EntityState;
import com.dofuscraft.entity.ai.brain.behavior.BiteBehavior;
import com.dofuscraft.entity.ai.brain.behavior.CastAtTargetBehavior;
import com.dofuscraft.entity.ai.brain.behavior.ChaseBehavior;
import com.dofuscraft.registry.DofusEffectRegistry;
import com.dofuscraft.registry.DofusSoundEventRegistry;
import com.dofuscraft.spell.ActionPoints;
import com.dofuscraft.spell.Spell;
import com.mojang.datafixers.util.Pair;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.attributes.AttributeSupplier;
import net.minecraft.world.level.Level;
import org.jetbrains.annotations.Nullable;

import java.util.List;

/**
 * The green snapper of Dofus 3, the Pichon Vert (monster 923), an anglerfish with a glowing lure: it runs at its
 * target and strikes it with its lure, Reflux, Earth damage throwing it back. Its Onde Enrageante, around it, takes
 * Strength off the players and gives Power to its allies. Resists Earth, weak to Fire and Air.
 */
public class GreenSnapperEntity extends SnapperEntity {
    private static final List<MobGrade> GRADES = List.of(
            new MobGrade(16, 2112, 90, 6, 64, 64, 64, 64, 48, 10, 50, -9, 10, -9, -1, 0),
            new MobGrade(17, 2278, 99, 6, 68, 68, 68, 68, 51, 12, 54, -7, 12, -7, -1, 0),
            new MobGrade(18, 2448, 110, 6, 72, 72, 72, 72, 54, 14, 58, -5, 14, -5, -1, 0),
            new MobGrade(19, 2622, 120, 6, 76, 76, 76, 76, 57, 16, 62, -3, 16, -3, -1, 0),
            new MobGrade(20, 2800, 130, 6, 80, 80, 80, 80, 60, 18, 66, -1, 18, -1, -1, 0));
    public static final int MOVEMENT_POINTS = 4;

    private static final double CHASE_SPEED = 1;
    // strikes a target that close (between their boxes): animation.model.attack (tools/models/pichons.py) brings its
    // lure down at 0.4 s, on the server 2 ticks later, on what is still within its reach in front of it then
    private static final double STRIKE_START_DISTANCE = 0.5;
    private static final int STRIKE_TICKS = 20;
    private static final int STRIKE_TICK = 10;
    private static final double STRIKE_REACH = 1.1;
    private static final float STRIKE_HALF_ANGLE = 60;
    // Reflux throws back far
    private static final double STRIKE_KNOCKBACK = 1;
    private static final int RAGE_COLOR = 0x6FBF3A;

    public GreenSnapperEntity(EntityType<? extends GreenSnapperEntity> entityType, Level world) {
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
        BiteBehavior repulsion = new BiteBehavior(STRIKE_TICKS, STRIKE_TICK)
                .reach(STRIKE_REACH, STRIKE_HALF_ANGLE)
                .spell(Spell.GREEN_SNAPPER_REPULSION, STRIKE_KNOCKBACK)
                .pushes(1)
                .onBite((entity, struck) -> {
                    if (struck) {
                        playSound(entity, DofusSoundEventRegistry.SNAPPER_HURT, 0.8f, 1.1f);
                    }
                });
        repulsion.onStart(entity -> {
            ((GreenSnapperEntity) entity).triggerAnim(ATTACK_CONTROLLER, ATTACK_TRIGGER);
            playSound(entity, DofusSoundEventRegistry.GREEN_SNAPPER_ATTACK, 1f, 1f);
            playSound(entity, DofusSoundEventRegistry.GREEN_SNAPPER_ATTACK_VOICE, 0.8f, 1f);
        }).onStop(SnapperEntity::backToTarget);

        CastAtTargetBehavior infuriatingWave = castAround(CAST_TICKS, CAST_RELEASE_TICK, Spell.GREEN_SNAPPER_INFURIATING_WAVE,
                DofusSoundEventRegistry.GREEN_SNAPPER_CAST, (snapper, critical) -> {
                    if (snapper.level() instanceof ServerLevel world) {
                        snapper.weakenAround(DofusEffectRegistry.STRENGTH_LOSS, critical);
                        snapper.strengthenAround(DofusEffectRegistry.POWER_BOOST, critical ? 2 : 1);
                        snapper.showZone(world, RAGE_COLOR, ParticleTypes.ANGRY_VILLAGER);
                        playSound(snapper, DofusSoundEventRegistry.GREEN_SNAPPER_CAST_VOICE, 0.8f, 1f);
                    }
                });

        this.brain.setBehaviors(
                lookForTarget(),
                Pair.of(EntityState.APPROACHING, new ChaseBehavior()
                        .speed(CHASE_SPEED)
                        .reach(STRIKE_START_DISTANCE)
                        .until((entity, target) -> choose(entity, target) != null)
                        .onStop(entity -> act(entity, GreenSnapperEntity::choose))),
                Pair.of(EntityState.ATTACKING, repulsion),
                Pair.of(EntityState.CASTING, infuriatingWave)
        );
    }

    /** Its Onde Enrageante when it can, for a player in its zone; its strike once close to its target. */
    @Nullable
    private static EntityState choose(DofusMobEntity entity, LivingEntity target) {
        if (isCastReady(entity, Spell.GREEN_SNAPPER_INFURIATING_WAVE) && entity.distanceTo(target) <= ZONE_RADIUS) {
            return EntityState.CASTING;
        }
        if (ChaseBehavior.gap(entity, target) <= STRIKE_START_DISTANCE
                && ActionPoints.canAfford(entity, Spell.GREEN_SNAPPER_REPULSION.actionPoints())) {
            return EntityState.ATTACKING;
        }
        return null;
    }

    @Override
    @Nullable
    protected SoundEvent getAmbientSound() {
        return DofusSoundEventRegistry.GREEN_SNAPPER_AMBIENT;
    }

    @Override
    protected SoundEvent getHurtSound(DamageSource source) {
        return DofusSoundEventRegistry.GREEN_SNAPPER_HURT;
    }

    @Override
    protected SoundEvent getDeathSound() {
        return DofusSoundEventRegistry.GREEN_SNAPPER_DEATH;
    }
}
