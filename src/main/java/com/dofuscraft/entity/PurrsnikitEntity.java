package com.dofuscraft.entity;

import com.dofuscraft.entity.ai.EntityState;
import com.dofuscraft.entity.ai.brain.behavior.CastAtTargetBehavior;
import com.dofuscraft.entity.ai.brain.behavior.ChaseBehavior;
import com.dofuscraft.entity.spell.UndergroundSpellFxEntity;
import com.dofuscraft.registry.DofusEntityRegistry;
import com.dofuscraft.registry.DofusSoundEventRegistry;
import com.dofuscraft.spell.Cells;
import com.dofuscraft.spell.Spell;
import com.geckolib.animation.AnimationController;
import com.geckolib.animation.RawAnimation;
import com.mojang.datafixers.util.Pair;
import net.minecraft.core.particles.DustParticleOptions;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.attributes.AttributeSupplier;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.Vec3;
import org.jetbrains.annotations.Nullable;

import java.util.List;

/**
 * The Ronronchon of Incarnam (monster 4105 of Dofus 3), level 6 to 10, a huge and grumpy cat. Écrasement: it falls on its
 * belly on who stands in front of it, an action point off; Ron-Ron: its purr, a wave straight ahead over 2 cells; it
 * also summons a bonfire, every 5 turns but the first, once the one before is out.
 */
public class PurrsnikitEntity extends ChapardamEntity {
    private static final List<MobGrade> GRADES = List.of(
            new MobGrade(6, 130, 32, 7, 20, 10, 0, 10, 20, 0, 0, -10, 2, -10, 0, 0),
            new MobGrade(7, 160, 36, 7, 30, 20, 0, 15, 30, 0, 0, -8, 4, -8, 0, 0),
            new MobGrade(8, 190, 40, 7, 40, 30, 0, 20, 40, 0, 0, -6, 6, -6, -1, 0),
            new MobGrade(9, 230, 44, 7, 60, 40, 0, 25, 60, 0, 0, -4, 8, -4, -1, 0),
            new MobGrade(10, 280, 49, 7, 80, 50, 0, 30, 80, 0, 0, -2, 10, -2, -2, 0));
    private static final int MOVEMENT_POINTS = 3;

    private static final String SUMMON_TRIGGER = "summon";
    private static final RawAnimation SUMMON_ANIM = RawAnimation.begin().thenPlay("animation.model.summon");

    // animation.model.attack (tools/models/incarnam_cats.py) falls flat on its belly at 0.9 s, its zone shown in front of it
    private static final int SMASH_TICKS = 37;
    private static final int SMASH_RELEASE_TICK = 20;
    private static final Cue SMASH_CUE = new Cue(DofusSoundEventRegistry.PURRSNIKIT_SMASH, 2, DofusSoundEventRegistry.PURRSNIKIT_SMASH_VOICE, 12);
    private static final double SMASH_DISTANCE = 1.1;
    private static final double SMASH_RADIUS = 1.8;
    private static final double SMASH_START_GAP = 0.8;
    // animation.model.cast purrs from 0.4 s: smoke bursts out of the ground where its target stood as it swelled
    private static final int PURR_TICKS = 20;
    private static final int PURR_RELEASE_TICK = 10;
    private static final int PURR_BURST_TICKS = 4;
    private static final double PURR_REACH = Cells.range(2);
    private static final double PURR_RADIUS = 1;
    // animation.model.summon throws a fire off its tail at 0.65 s
    private static final int SUMMON_TICKS = 36;
    private static final int SUMMON_RELEASE_TICK = 15;
    private static final int BONFIRE_COLOR = 0xCDF987;
    private static final double SUMMON_DISTANCE = 1.6;
    private static final int SUMMON_COOLDOWN = 5 * Spell.TURN_TICKS;

    @Nullable
    private IncarnamFireEntity bonfire;

    public PurrsnikitEntity(EntityType<? extends PurrsnikitEntity> entityType, Level world) {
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
    protected List<Spell> heldBack() {
        return List.of(Spell.PURRSNIKIT_BONFIRE_SUMMONING);
    }

    @Override
    protected void initBrain() {
        CastAtTargetBehavior smash = cast(ATTACK_TRIGGER, SMASH_TICKS, SMASH_RELEASE_TICK, Spell.PURRSNIKIT_SMASH, ONCE_A_TURN_TICKS,
                SMASH_CUE,
                (PurrsnikitEntity cat, LivingEntity target) -> cat.aim(target, SMASH_DISTANCE, SMASH_RADIUS, SMASH_RELEASE_TICK),
                (PurrsnikitEntity cat, LivingEntity target) -> cat.smash());
        CastAtTargetBehavior purr = cast(CAST_TRIGGER, PURR_TICKS, PURR_RELEASE_TICK, Spell.PURRSNIKIT_RON_RON, 0,
                Cue.of(DofusSoundEventRegistry.PURRSNIKIT_PURR),
                (PurrsnikitEntity cat, LivingEntity target) -> cat.aim(target, PURR_REACH, PURR_RADIUS, PURR_RELEASE_TICK + PURR_BURST_TICKS),
                (PurrsnikitEntity cat, LivingEntity target) -> cat.purr());
        CastAtTargetBehavior summoning = cast(SUMMON_TRIGGER, SUMMON_TICKS, SUMMON_RELEASE_TICK, Spell.PURRSNIKIT_BONFIRE_SUMMONING, SUMMON_COOLDOWN,
                Cue.of(DofusSoundEventRegistry.PURRSNIKIT_SUMMON), null,
                (PurrsnikitEntity cat, LivingEntity target) -> cat.summonBonfire());
        this.brain.setBehaviors(
                lookForTarget(),
                chase(PurrsnikitEntity::choose),
                Pair.of(EntityState.ATTACKING, smash.lockAim(SMASH_RELEASE_TICK)),
                Pair.of(EntityState.CASTING, purr.lockAim(PURR_RELEASE_TICK)),
                Pair.of(EntityState.SUMMONING, summoning)
        );
    }

    @Nullable
    private static EntityState choose(DofusMobEntity entity, LivingEntity target) {
        PurrsnikitEntity cat = (PurrsnikitEntity) entity;
        if (isCastReady(entity, Spell.PURRSNIKIT_BONFIRE_SUMMONING) && (cat.bonfire == null || !cat.bonfire.isAlive())) {
            return EntityState.SUMMONING;
        }
        // close enough, it waits for the action points of its smash, instead of always spending them on its purr first
        if (cat.cooldownLeft(Spell.PURRSNIKIT_SMASH) == 0 && ChaseBehavior.gap(entity, target) <= SMASH_START_GAP) {
            return isCastReady(entity, Spell.PURRSNIKIT_SMASH) ? EntityState.ATTACKING : null;
        }
        return isCastReady(entity, Spell.PURRSNIKIT_RON_RON) && canCastAt(entity, target, 0, PURR_REACH) ? EntityState.CASTING : null;
    }

    // --- its spells -------------------------------------------------------------------------------------------------

    private void smash() {
        Vec3 at = this.aimedSpot();
        ServerLevel world = this.serverLevel();
        if (world == null || at == null) {
            return;
        }
        this.playEffect(DofusEntityRegistry.BELLY_SMASH, at);
        for (Player player : this.playersAround(at, SMASH_RADIUS)) {
            this.hit(player, Spell.PURRSNIKIT_SMASH);
        }
    }

    private void purr() {
        Vec3 at = this.aimedSpot();
        if (at == null) {
            return;
        }
        this.playEffect(DofusEntityRegistry.PURR_COLUMN, at);
        this.playSoundAt(at, DofusSoundEventRegistry.INCARNAM_PURR_COLUMN, 1f, 1f);
        this.later(PURR_BURST_TICKS, () -> {
            for (Player player : this.playersAround(at, PURR_RADIUS)) {
                this.hit(player, Spell.PURRSNIKIT_RON_RON);
            }
        });
    }

    private void summonBonfire() {
        Vec3 at = this.onGround(this.ahead(SUMMON_DISTANCE));
        this.bonfire = this.summon(DofusEntityRegistry.BONFIRE, at);
        ServerLevel world = this.serverLevel();
        if (world != null) {
            world.sendParticles(new DustParticleOptions(BONFIRE_COLOR, 0.8f), at.x, at.y + 0.3, at.z, 20, 0.25, 0.3, 0.25, 0);
        }
    }

    @Override
    protected void addTriggers(AnimationController<FieldPlantEntity> attackController) {
        attackController.triggerableAnim(SUMMON_TRIGGER, SUMMON_ANIM);
    }

    @Override
    protected EntityType<UndergroundSpellFxEntity> deathEffect() {
        return DofusEntityRegistry.FIRE_SWIRL_LIME;
    }

    // --- sounds -----------------------------------------------------------------------------------------------------

    @Override
    protected SoundEvent getStepSound(boolean running) {
        return DofusSoundEventRegistry.PURRSNIKIT_STEP;
    }

    @Override
    protected int getStepSoundGap(boolean running) {
        return 5;
    }

    @Override
    protected SoundEvent getAmbientSound() {
        return DofusSoundEventRegistry.PURRSNIKIT_AMBIENT;
    }

    @Override
    protected SoundEvent getHurtSound(DamageSource source) {
        return DofusSoundEventRegistry.PURRSNIKIT_HURT;
    }

    @Override
    protected SoundEvent getHurtVoice() {
        return DofusSoundEventRegistry.PURRSNIKIT_HURT_VOICE;
    }

    @Override
    protected SoundEvent getDeathVoice() {
        return DofusSoundEventRegistry.PURRSNIKIT_DEATH_VOICE;
    }

    @Override
    protected SoundEvent getDeathSound() {
        return DofusSoundEventRegistry.PURRSNIKIT_DEATH;
    }
}
