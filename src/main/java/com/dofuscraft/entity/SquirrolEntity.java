package com.dofuscraft.entity;

import com.dofuscraft.entity.ai.EntityState;
import com.dofuscraft.entity.ai.brain.behavior.CastAtTargetBehavior;
import com.dofuscraft.entity.ai.brain.behavior.SkirmishBehavior;
import com.dofuscraft.registry.DofusEffectRegistry;
import com.dofuscraft.registry.DofusEntityRegistry;
import com.dofuscraft.registry.DofusSoundEventRegistry;
import com.dofuscraft.spell.Cells;
import com.dofuscraft.spell.Spell;
import com.dofuscraft.spell.SpellDamage;
import com.geckolib.animation.AnimationController;
import com.geckolib.animation.RawAnimation;
import com.mojang.datafixers.util.Pair;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.attributes.AttributeSupplier;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.Vec3;
import org.jetbrains.annotations.Nullable;

import java.util.HashSet;
import java.util.List;
import java.util.Set;

/**
 * The Écurouille of Dofus 3 (monster 4823): it hops around its target a few blocks away, tosses an acorn and bats it
 * with its tail, lobbed to where its target stands (Taie de Gland: Neutral damage, -1 movement point for a turn).
 * Close up, it somersaults and its tail sends a crescent of wind 2 cells ahead (Rafale Venteuse, every 2 turns: Air
 * damage, -10 heals for 2 turns): stepping aside while it stands up tall dodges it. Resists Air, weak to Neutral.
 */
public class SquirrolEntity extends ForestMobEntity {
    private static final List<MobGrade> GRADES = List.of(
            new MobGrade(22, 3168, 140, 6, 88, 88, 88, 88, 0, -14, -9, 6, 11, 16, 0, 0),
            new MobGrade(24, 3552, 160, 6, 96, 96, 96, 96, 0, -13, -8, 7, 12, 17, 0, 0),
            new MobGrade(26, 3952, 180, 6, 104, 104, 104, 104, 0, -12, -7, 8, 13, 18, 0, 0),
            new MobGrade(28, 4368, 200, 6, 112, 112, 112, 112, 0, -11, -6, 9, 14, 19, 0, 0),
            new MobGrade(30, 4800, 230, 6, 120, 120, 120, 120, 0, -10, -5, 10, 15, 20, 0, 0));
    public static final int MOVEMENT_POINTS = 3;
    private static final int DODGE = 5;

    // the distances it keeps from its target
    private static final double MIN_DISTANCE = 2;
    private static final double MAX_DISTANCE = 4;
    private static final double SKIRMISH_SPEED = 1;
    // Taie de Gland, from 1 to 4 cells, twice a turn: animation.model.attack (tools/models/squirrol.py) bats the acorn at
    // 0.5 s, on the server 2 ticks later, where its model has it
    private static final double ACORN_MIN_DISTANCE = 1.5;
    private static final double ACORN_MAX_DISTANCE = Cells.range(4);
    private static final int ACORN_TICKS = 26;
    private static final int ACORN_RELEASE_TICK = 12;
    private static final int ACORN_COOLDOWN = Spell.TURN_TICKS / 2;
    private static final double ACORN_DISTANCE = 1.3;
    private static final double ACORN_HEIGHT = 0.5;
    // Rafale Venteuse, 2 cells ahead, every 2 turns: animation.model.gust whips its tail at 0.5 s, the crescent crossing
    // them over these ticks. It aims until it leaps
    private static final String GUST_TRIGGER = "gust";
    private static final RawAnimation GUST_ANIM = RawAnimation.begin().thenPlay("animation.model.gust");
    private static final double GUST_START_DISTANCE = 2.3;
    private static final int GUST_TICKS = 24;
    private static final int GUST_RELEASE_TICK = 12;
    private static final int GUST_AIM_LOCK_TICKS = 5;
    private static final int GUST_COOLDOWN = 2 * Spell.TURN_TICKS;
    private static final double GUST_LENGTH = Cells.range(2);
    private static final double GUST_HALF_WIDTH = 0.9;
    // how far its effect was made to go
    private static final double GUST_MODEL_LENGTH = 4;
    private static final int GUST_CROSSING_TICKS = 5;
    private static final int HEALS_LOSS_TICKS = 2 * Spell.TURN_TICKS;

    public SquirrolEntity(EntityType<? extends SquirrolEntity> entityType, Level world) {
        super(entityType, world);
    }

    public static AttributeSupplier.Builder createAttributes() {
        return createForestAttributes(GRADES, MOVEMENT_POINTS, DODGE);
    }

    @Override
    protected List<MobGrade> getGrades() {
        return GRADES;
    }

    @Override
    protected void initBrain() {
        CastAtTargetBehavior pillowcase = castAt(ACORN_TICKS, ACORN_RELEASE_TICK, Spell.SQUIRROL_ACORN, ATTACK_TRIGGER, ACORN_COOLDOWN,
                DofusSoundEventRegistry.SQUIRROL_ACORN, (SquirrolEntity squirrol, LivingEntity target) -> {
                    playSound(squirrol, DofusSoundEventRegistry.SQUIRROL_ACORN_VOICE, 0.8f, 1f);
                    ForestProjectileEntity.batAcorn(squirrol, squirrol.ahead(ACORN_DISTANCE).add(0, ACORN_HEIGHT, 0), target);
                });
        CastAtTargetBehavior windyGust = castAt(GUST_TICKS, GUST_RELEASE_TICK, Spell.SQUIRROL_GUST, GUST_TRIGGER, GUST_COOLDOWN,
                DofusSoundEventRegistry.SQUIRROL_GUST, (SquirrolEntity squirrol, LivingEntity target) -> squirrol.gust())
                .lockAim(GUST_AIM_LOCK_TICKS);
        this.brain.setBehaviors(
                lookForTarget(),
                Pair.of(EntityState.APPROACHING, new SkirmishBehavior()
                        .distance(MIN_DISTANCE, MAX_DISTANCE)
                        .speed(SKIRMISH_SPEED)
                        .until((entity, target) -> choose(entity, target) != null)
                        .onStop(entity -> act(entity, SquirrolEntity::choose))),
                Pair.of(EntityState.ATTACKING, pillowcase),
                Pair.of(EntityState.CASTING, windyGust)
        );
    }

    /** Its gust on a target close to it, when it can; else its acorn. */
    @Nullable
    private static EntityState choose(DofusMobEntity entity, LivingEntity target) {
        if (isCastReady(entity, Spell.SQUIRROL_GUST) && canCastAt(entity, target, 0, GUST_START_DISTANCE)) {
            return EntityState.CASTING;
        }
        if (isCastReady(entity, Spell.SQUIRROL_ACORN) && canCastAt(entity, target, ACORN_MIN_DISTANCE, ACORN_MAX_DISTANCE)) {
            return EntityState.ATTACKING;
        }
        return null;
    }

    /** Its acorn hit a player: Neutral damage, -1 movement point for a turn. */
    void acornHit(Player player) {
        this.hit(player, Spell.SQUIRROL_ACORN);
    }

    /** Rafale Venteuse: the crescent leaves it, hitting the players on its way as it gets to them. */
    private void gust() {
        playSound(this, DofusSoundEventRegistry.SQUIRROL_GUST_VOICE, 0.8f, 1f);
        Vec3 from = this.position();
        Vec3 facing = Vec3.directionFromRotation(0, this.getYRot());
        this.playEffect(DofusEntityRegistry.GUST_CRESCENT, from, GUST_LENGTH / GUST_MODEL_LENGTH);
        Set<Player> struck = new HashSet<>();
        for (int tick = 0; tick < GUST_CROSSING_TICKS; tick++) {
            double reach = GUST_LENGTH * (tick + 1) / GUST_CROSSING_TICKS;
            if (tick == 0) {
                this.gustAt(from, facing, reach, struck);
            } else {
                this.setDelayedEvent(tick, () -> this.gustAt(from, facing, reach, struck));
            }
        }
    }

    // the players in the line this far, once each
    private void gustAt(Vec3 from, Vec3 facing, double reach, Set<Player> struck) {
        for (Player player : this.playersAround(from, reach)) {
            Vec3 toward = player.position().subtract(from).multiply(1, 0, 1);
            double half = player.getBbWidth() / 2;
            double across = Math.abs(toward.x * facing.z - toward.z * facing.x);
            if (toward.dot(facing) < -half || across > GUST_HALF_WIDTH + half || !struck.add(player)) {
                continue;
            }
            SpellDamage.Hit hit = this.hit(player, Spell.SQUIRROL_GUST);
            player.addEffect(new MobEffectInstance(DofusEffectRegistry.HEALS_LOSS, HEALS_LOSS_TICKS, hit.critical() ? 2 : 1), this);
        }
    }

    @Override
    protected void addTriggers(AnimationController<FieldPlantEntity> attackController) {
        attackController.triggerableAnim(GUST_TRIGGER, GUST_ANIM);
    }

    // --- sounds ---------------------------------------------------------------------------------------------------

    @Override
    protected SoundEvent getStepSound(boolean running) {
        return DofusSoundEventRegistry.SQUIRROL_STEP;
    }

    @Override
    protected SoundEvent getHurtVoice() {
        return DofusSoundEventRegistry.SQUIRROL_HURT_VOICE;
    }

    @Override
    protected SoundEvent getDeathVoice() {
        return DofusSoundEventRegistry.SQUIRROL_DEATH_VOICE;
    }

    @Override
    protected SoundEvent getDeathSound() {
        return DofusSoundEventRegistry.SQUIRROL_DEATH;
    }
}
