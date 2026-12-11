package com.dofuscraft.entity;

import com.dofuscraft.entity.ai.EntityState;
import com.dofuscraft.entity.ai.brain.behavior.ChaseBehavior;
import com.dofuscraft.entity.ai.brain.behavior.SkirmishBehavior;
import com.dofuscraft.entity.spell.UndergroundSpellFxEntity;
import com.dofuscraft.registry.DofusEffectRegistry;
import com.dofuscraft.registry.DofusEntityRegistry;
import com.dofuscraft.registry.DofusSoundEventRegistry;
import com.dofuscraft.spell.Cells;
import com.dofuscraft.spell.Spell;
import com.geckolib.animation.AnimationController;
import com.geckolib.animation.RawAnimation;
import com.mojang.datafixers.util.Pair;
import net.minecraft.core.particles.ItemParticleOption;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.util.Mth;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.attributes.AttributeSupplier;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.Level;
import org.jetbrains.annotations.Nullable;

import java.util.List;

/**
 * The Tofu Malade of Dofus 3, the fastest mob of the undergrounds: it leans back then throws itself beak first (Béco
 * Morveux, once a turn: Air damage), a side step dodging it, then hops out of reach until it can do it again. It tries to
 * fly (Tentative d'Envol, once a turn): 2 movement points more for a turn to it and the mobs around it, 3 on a critical
 * hit.
 */
public class SickTofuEntity extends UndergroundMobEntity {
    private static final List<MobGrade> GRADES = List.of(
            new MobGrade(11, 1342, 44, 4, 44, 44, 44, 44, 33, 0, 0, 6, 0, -14, 0, 0),
            new MobGrade(12, 1488, 51, 4, 48, 48, 48, 48, 36, 0, 0, 7, 0, -13, 0, 0),
            new MobGrade(13, 1638, 58, 4, 52, 52, 52, 52, 39, 0, 0, 8, 0, -12, 0, 0),
            new MobGrade(14, 1792, 65, 4, 56, 56, 56, 56, 42, 0, 0, 9, 0, -11, -1, 0),
            new MobGrade(15, 1950, 73, 4, 60, 60, 60, 60, 45, 0, 0, 10, 0, -10, -1, 0));
    // 8 in Dofus: too fast to be hit here
    public static final int MOVEMENT_POINTS = 5;
    private static final int DODGE = 10;

    private static final double RUN_SPEED = 1;
    // the distances it keeps while it can't peck
    private static final double MIN_DISTANCE = 3;
    private static final double MAX_DISTANCE = 5;
    // Béco Morveux, from 1 to 2 cells: animation.model.peck (tools/models/sick_tofu.py), its beak 1.5 blocks ahead of it
    // as it strikes; it stops aiming as it leaps
    private static final String PECK_TRIGGER = "peck";
    private static final RawAnimation PECK_ANIM = RawAnimation.begin().thenPlay("animation.model.peck");
    private static final double PECK_START_GAP = 2.2;
    private static final int PECK_TICKS = 28;
    private static final int PECK_RELEASE_TICK = 12;
    private static final int PECK_LEAP_TICKS = 5;
    private static final double PECK_MAX_LEAP = 2;
    private static final double BEAK_DISTANCE = 1.4;
    private static final double PECK_REACH = 1.9;
    private static final double PECK_HALF_WIDTH = 0.4;
    // Tentative d'Envol, on a cell around it: animation.model.takeoff
    private static final String TAKEOFF_TRIGGER = "takeoff";
    private static final RawAnimation TAKEOFF_ANIM = RawAnimation.begin().thenPlay("animation.model.takeoff");
    private static final int TAKEOFF_TICKS = 32;
    private static final int TAKEOFF_RELEASE_TICK = 13;
    private static final double TAKEOFF_RADIUS = Cells.range(1);
    private static final double TAKEOFF_MIN_DISTANCE = 4;
    private static final double TAKEOFF_MAX_DISTANCE = 14;
    private static final int TAKEOFF_POINTS = 2;
    private static final int TAKEOFF_CRITICAL_POINTS = 3;

    public SickTofuEntity(EntityType<? extends SickTofuEntity> entityType, Level world) {
        super(entityType, world);
    }

    public static AttributeSupplier.Builder createAttributes() {
        return createUndergroundAttributes(GRADES, MOVEMENT_POINTS, DODGE);
    }

    @Override
    protected List<MobGrade> getGrades() {
        return GRADES;
    }

    @Override
    protected void initBrain() {
        this.brain.setBehaviors(
                lookForTarget(),
                Pair.of(EntityState.APPROACHING, new ChaseBehavior()
                        .speed(RUN_SPEED)
                        .reach(0)
                        .until((entity, target) -> choose(entity, target) != null)
                        .onStop(entity -> act(entity, SickTofuEntity::choose))),
                // out of reach until it can peck again
                Pair.of(EntityState.FLEEING, new SkirmishBehavior()
                        .distance(MIN_DISTANCE, MAX_DISTANCE)
                        .speed(RUN_SPEED)
                        .until((entity, target) -> choose(entity, target) != EntityState.FLEEING)
                        .onStop(entity -> act(entity, SickTofuEntity::choose))),
                Pair.of(EntityState.ATTACKING, cast(PECK_TRIGGER, PECK_TICKS, PECK_RELEASE_TICK, Spell.SICK_TOFU_PECK, ONCE_A_TURN_TICKS,
                        DofusSoundEventRegistry.SICK_TOFU_PECK, DofusSoundEventRegistry.SICK_TOFU_ATTACK_VOICE,
                        (SickTofuEntity tofu, LivingEntity target) -> tofu.later(PECK_RELEASE_TICK - PECK_LEAP_TICKS, () -> tofu.leapAt(target)),
                        (SickTofuEntity tofu, LivingEntity target) -> tofu.peck())
                        .lockAim(PECK_LEAP_TICKS)),
                Pair.of(EntityState.CASTING, cast(TAKEOFF_TRIGGER, TAKEOFF_TICKS, TAKEOFF_RELEASE_TICK, Spell.SICK_TOFU_TAKEOFF, ONCE_A_TURN_TICKS,
                        DofusSoundEventRegistry.SICK_TOFU_FLAP, DofusSoundEventRegistry.SICK_TOFU_ATTACK_VOICE,
                        (SickTofuEntity tofu, LivingEntity target) -> { },
                        (SickTofuEntity tofu, LivingEntity target) -> tofu.takeOff()))
        );
    }

    /** Its beak when it can, going at its target for that; else it tries to fly, from afar, or keeps away. */
    @Nullable
    private static EntityState choose(DofusMobEntity entity, LivingEntity target) {
        boolean canPeck = isCastReady(entity, Spell.SICK_TOFU_PECK);
        if (canPeck && ChaseBehavior.gap(entity, target) <= PECK_START_GAP && entity.hasLineOfSight(target)) {
            return EntityState.ATTACKING;
        }
        double distance = entity.distanceTo(target);
        if (isCastReady(entity, Spell.SICK_TOFU_TAKEOFF) && distance >= TAKEOFF_MIN_DISTANCE && distance <= TAKEOFF_MAX_DISTANCE) {
            return EntityState.CASTING;
        }
        return canPeck ? null : EntityState.FLEEING;
    }

    // --- Béco Morveux -----------------------------------------------------------------------------------------------

    // straight ahead, up to where its beak gets to its target as it stands now
    private void leapAt(LivingEntity target) {
        double distance = Mth.clamp(horizontalDistance(this.position(), target.position()) - BEAK_DISTANCE, 0, PECK_MAX_LEAP);
        if (distance > 0) {
            this.leap(this.ahead(distance), PECK_LEAP_TICKS);
        }
    }

    private void peck() {
        for (Player player : this.playersAhead(PECK_REACH, PECK_HALF_WIDTH)) {
            this.hit(player, Spell.SICK_TOFU_PECK);
            this.playEffectOn(DofusEntityRegistry.BEAK_SNAP, player);
        }
    }

    // --- Tentative d'Envol ------------------------------------------------------------------------------------------

    /** It and the mobs of its fight around it get quicker for a while. */
    private void takeOff() {
        ServerLevel world = this.serverLevel();
        if (world == null) {
            return;
        }
        int points = this.rollCritical(Spell.SICK_TOFU_TAKEOFF) ? TAKEOFF_CRITICAL_POINTS : TAKEOFF_POINTS;
        for (DofusMobEntity ally : this.alliesAround(TAKEOFF_RADIUS)) {
            if (ally != this && ally.getFight() != this.getFight()) {
                continue;
            }
            ally.addEffect(new MobEffectInstance(DofusEffectRegistry.MOVEMENT_POINTS_BOOST, Spell.TURN_TICKS, points - 1), this);
            UndergroundSpellFxEntity.playOn(world, DofusEntityRegistry.FEEBLE_FLIGHT, ally, 0, ally.getYRot());
        }
        world.sendParticles(new ItemParticleOption(ParticleTypes.ITEM, Items.FEATHER), this.getX(), this.getY() + 0.6, this.getZ(), 8, 0.3, 0.2, 0.3, 0.06);
    }

    @Override
    protected void addTriggers(AnimationController<FieldPlantEntity> attackController) {
        attackController.triggerableAnim(PECK_TRIGGER, PECK_ANIM).triggerableAnim(TAKEOFF_TRIGGER, TAKEOFF_ANIM);
    }

    // --- sounds ---------------------------------------------------------------------------------------------------

    @Override
    protected SoundEvent getStepSound(boolean running) {
        return DofusSoundEventRegistry.SICK_TOFU_STEP;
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
