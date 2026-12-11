package com.dofuscraft.entity;

import com.dofuscraft.entity.ai.EntityState;
import com.dofuscraft.entity.ai.brain.behavior.ChaseBehavior;
import com.dofuscraft.fight.PointsRemoval;
import com.dofuscraft.registry.DofusEntityRegistry;
import com.dofuscraft.registry.DofusSoundEventRegistry;
import com.dofuscraft.spell.Spell;
import com.dofuscraft.spell.SpellDamage;
import com.geckolib.animation.AnimationController;
import com.geckolib.animation.RawAnimation;
import com.mojang.datafixers.util.Pair;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.attributes.AttributeSupplier;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.Level;
import org.jetbrains.annotations.Nullable;

import java.util.HashSet;
import java.util.List;
import java.util.Set;

/**
 * The Scélérat Strubien of Dofus 3, in melee: three quick bites in a row (Mordillage, twice a turn: Water damage, shared
 * between them, -1 movement point for a turn), or from a bit away it shrinks, then throws itself mouth first at its target
 * (Coup de dents, twice a turn: Fire damage, -1 action point for a turn), a step aside dodging it.
 */
public class StrubianSickratEntity extends StrubianRatEntity {
    private static final List<MobGrade> GRADES = List.of(
            new MobGrade(22, 3530, 180, 6, 96, 96, 96, 96, 75, -15, -5, -15, 10, 20, -2, 0),
            new MobGrade(24, 3750, 190, 6, 102, 102, 102, 102, 80, -15, -5, -15, 10, 20, -2, 0),
            new MobGrade(26, 3970, 200, 6, 108, 108, 108, 108, 85, -15, -5, -15, 10, 20, -2, 0),
            new MobGrade(28, 4190, 210, 6, 114, 114, 114, 114, 90, -15, -5, -15, 10, 20, -2, 0),
            new MobGrade(30, 4410, 220, 6, 120, 120, 120, 120, 95, -15, -5, -15, 10, 20, -2, 0));
    public static final int MOVEMENT_POINTS = 4;

    private static final double CHASE_SPEED = 1;
    // Mordillage, in contact: animation.model.nibble (tools/models/strubian_sickrat.py) bites three times
    private static final String NIBBLE_TRIGGER = "nibble";
    private static final RawAnimation NIBBLE_ANIM = RawAnimation.begin().thenPlay("animation.model.nibble");
    private static final double NIBBLE_START_GAP = 0.8;
    private static final int NIBBLE_TICKS = 22;
    private static final int NIBBLE_RELEASE_TICK = 10;
    private static final int NIBBLE_BITES = 3;
    private static final int NIBBLE_INTERVAL = 3;
    private static final double NIBBLE_REACH = 1.8;
    private static final double NIBBLE_HALF_WIDTH = 0.5;
    private static final int NIBBLE_COOLDOWN = Spell.TURN_TICKS / 2;
    // Coup de dents, over 2 cells: animation.model.chomp, its mouth 1.8 blocks ahead of it as it bites; it stops aiming as
    // it throws itself
    private static final String CHOMP_TRIGGER = "chomp";
    private static final RawAnimation CHOMP_ANIM = RawAnimation.begin().thenPlay("animation.model.chomp");
    private static final double CHOMP_START_GAP = 3;
    private static final int CHOMP_TICKS = 26;
    private static final int CHOMP_RELEASE_TICK = 13;
    private static final int CHOMP_LEAP_TICKS = 6;
    private static final double CHOMP_MAX_LEAP = 2.5;
    private static final double CHOMP_MOUTH_DISTANCE = 1.5;
    private static final double CHOMP_REACH = 2.1;
    private static final double CHOMP_HALF_WIDTH = 0.6;
    private static final int CHOMP_COOLDOWN = Spell.TURN_TICKS / 2;

    public StrubianSickratEntity(EntityType<? extends StrubianSickratEntity> entityType, Level world) {
        super(entityType, world);
    }

    public static AttributeSupplier.Builder createAttributes() {
        return createUndergroundAttributes(GRADES, MOVEMENT_POINTS, 0);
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
                        .speed(CHASE_SPEED)
                        .reach(0)
                        .until((entity, target) -> choose(entity, target) != null)
                        .onStop(entity -> act(entity, StrubianSickratEntity::choose))),
                Pair.of(EntityState.ATTACKING, cast(NIBBLE_TRIGGER, NIBBLE_TICKS, NIBBLE_RELEASE_TICK, Spell.SICKRAT_NIBBLE, NIBBLE_COOLDOWN,
                        DofusSoundEventRegistry.STRUBIAN_SICKRAT_BITE, null,
                        (StrubianSickratEntity sickrat, LivingEntity target) -> { },
                        (StrubianSickratEntity sickrat, LivingEntity target) -> sickrat.nibble())),
                Pair.of(EntityState.CASTING, cast(CHOMP_TRIGGER, CHOMP_TICKS, CHOMP_RELEASE_TICK, Spell.SICKRAT_CHOMP, CHOMP_COOLDOWN,
                        DofusSoundEventRegistry.STRUBIAN_SICKRAT_BITE, null,
                        (StrubianSickratEntity sickrat, LivingEntity target) ->
                                sickrat.later(CHOMP_RELEASE_TICK - CHOMP_LEAP_TICKS, () -> sickrat.leapAt(target)),
                        (StrubianSickratEntity sickrat, LivingEntity target) -> sickrat.chomp())
                        .lockAim(CHOMP_LEAP_TICKS))
        );
    }

    /** Its three bites on a target at its feet; else it throws itself at him. */
    @Nullable
    private static EntityState choose(DofusMobEntity entity, LivingEntity target) {
        double gap = ChaseBehavior.gap(entity, target);
        if (isCastReady(entity, Spell.SICKRAT_NIBBLE) && gap <= NIBBLE_START_GAP) {
            return EntityState.ATTACKING;
        }
        if (isCastReady(entity, Spell.SICKRAT_CHOMP) && gap <= CHOMP_START_GAP && entity.hasLineOfSight(target)
                && Math.abs(target.getY() - entity.getY()) < 1.5) {
            return EntityState.CASTING;
        }
        return null;
    }

    // --- Mordillage -------------------------------------------------------------------------------------------------

    // critical or not for the three of them
    private void nibble() {
        boolean critical = this.rollCritical(Spell.SICKRAT_NIBBLE);
        Set<Player> bitten = new HashSet<>();
        this.bite(critical, bitten);
        for (int i = 1; i < NIBBLE_BITES; i++) {
            this.later(i * NIBBLE_INTERVAL, () -> this.bite(critical, bitten));
        }
    }

    private void bite(boolean critical, Set<Player> bitten) {
        playSound(this, DofusSoundEventRegistry.STRUBIAN_SICKRAT_BITE, 0.6f, 1.3f);
        for (Player player : this.playersAhead(NIBBLE_REACH, NIBBLE_HALF_WIDTH)) {
            if (bitten.contains(player)) {
                // each bite hurts, the one before just did
                player.setInvulnerableTime(0);
            }
            SpellDamage.cast(this, player, List.of(Spell.SICKRAT_NIBBLE), critical, 1f / NIBBLE_BITES, this.damageSources().mobAttack(this));
            this.engage(player);
            this.playEffectOn(DofusEntityRegistry.NIBBLE_SNAP, player);
            // the point only once
            Spell.Removal removal = Spell.SICKRAT_NIBBLE.removal();
            if (bitten.add(player) && removal != null) {
                PointsRemoval.takeOff(player, removal, this);
            }
        }
    }

    // --- Coup de dents ----------------------------------------------------------------------------------------------

    // straight ahead, up to where its mouth gets to its target as he stands now
    private void leapAt(LivingEntity target) {
        double distance = Mth.clamp(horizontalDistance(this.position(), target.position()) - CHOMP_MOUTH_DISTANCE, 0, CHOMP_MAX_LEAP);
        if (distance > 0) {
            this.leap(this.ahead(distance), CHOMP_LEAP_TICKS);
        }
    }

    private void chomp() {
        for (Player player : this.playersAhead(CHOMP_REACH, CHOMP_HALF_WIDTH)) {
            this.hit(player, Spell.SICKRAT_CHOMP);
            this.playEffectOn(DofusEntityRegistry.CHOMP_SNAP, player);
        }
    }

    @Override
    protected void addTriggers(AnimationController<FieldPlantEntity> attackController) {
        attackController.triggerableAnim(NIBBLE_TRIGGER, NIBBLE_ANIM).triggerableAnim(CHOMP_TRIGGER, CHOMP_ANIM);
    }

    // --- sounds ---------------------------------------------------------------------------------------------------

    @Override
    protected SoundEvent getStepSound(boolean running) {
        return DofusSoundEventRegistry.STRUBIAN_SICKRAT_STEP;
    }

    @Override
    protected SoundEvent getDeathSound() {
        return DofusSoundEventRegistry.STRUBIAN_SICKRAT_DEATH;
    }
}
