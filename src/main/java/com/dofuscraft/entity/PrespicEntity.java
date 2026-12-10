package com.dofuscraft.entity;

import com.dofuscraft.entity.ai.EntityState;
import com.dofuscraft.entity.ai.brain.behavior.CastAtTargetBehavior;
import com.dofuscraft.entity.ai.brain.behavior.KeepAwayBehavior;
import com.dofuscraft.entity.ai.brain.behavior.SkirmishBehavior;
import com.dofuscraft.fight.Fight;
import com.dofuscraft.registry.DofusEntityRegistry;
import com.dofuscraft.registry.DofusSoundEventRegistry;
import com.dofuscraft.spell.Spell;
import com.geckolib.animation.AnimationController;
import com.geckolib.animation.RawAnimation;
import com.mojang.datafixers.util.Pair;
import net.minecraft.core.BlockPos;
import net.minecraft.core.particles.BlockParticleOption;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.attributes.AttributeSupplier;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.RenderShape;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.phys.Vec3;
import org.jetbrains.annotations.Nullable;

import java.util.List;

/**
 * The Prespic of Dofus 3 (monster 103), a hedgehog that keeps its distance: its tail glows, then flings a flaming quill
 * straight at where its target stands (Moquerie: Fire damage, -1 action point for a turn); a step aside dodges it, and
 * the prespic stays bent over a moment after. Approached, it jumps up curled in a ball, its quills bursting out, and
 * vanishes for 4 seconds to run elsewhere (Cache-cache, every 3 turns): the dust under its feet betrays it, and it is
 * seen again as soon as it is hurt or throws a quill. Weak to everything, the Fire most.
 */
public class PrespicEntity extends ForestMobEntity {
    private static final List<MobGrade> GRADES = List.of(
            new MobGrade(22, 3168, 150, 6, 88, 88, 88, 88, 66, -9, -14, -19, -9, -14, -1, 0),
            new MobGrade(24, 3552, 170, 6, 96, 96, 96, 96, 72, -8, -13, -18, -8, -13, -2, 0),
            new MobGrade(26, 3952, 200, 6, 104, 104, 104, 104, 78, -7, -12, -17, -7, -12, -2, 0),
            new MobGrade(28, 4368, 220, 6, 112, 112, 112, 112, 84, -6, -11, -16, -6, -11, -2, 0),
            new MobGrade(30, 4800, 250, 6, 120, 120, 120, 120, 90, -5, -10, -15, -5, -10, -2, 0));
    public static final int MOVEMENT_POINTS = 3;

    // the distances it keeps from its target, its quills flying 14 blocks at most
    private static final double MIN_DISTANCE = 6;
    private static final double MAX_DISTANCE = 10;
    private static final double SKIRMISH_SPEED = 1;
    // Moquerie: animation.model.attack (tools/models/prespic.py) flings the quill of its tail at its release, on the
    // server 2 ticks later. It stops aiming a moment before
    private static final double QUILL_MIN_DISTANCE = 1.5;
    private static final double QUILL_MAX_DISTANCE = 13;
    private static final int QUILL_TICKS = 30;
    private static final int QUILL_RELEASE_TICK = 12;
    private static final int QUILL_AIM_LOCK_TICKS = 3;
    private static final int QUILL_COOLDOWN = 80;
    // where its quill leaves its tail
    private static final double TAIL_DISTANCE = 0.5;
    private static final double TAIL_HEIGHT = 0.8;
    // Cache-cache, every 3 turns but the first: animation.model.hide bursts at its release
    private static final String HIDE_TRIGGER = "hide";
    private static final RawAnimation HIDE_ANIM = RawAnimation.begin().thenPlay("animation.model.hide");
    private static final double HIDE_DISTANCE = 4;
    private static final int HIDE_TICKS = 17;
    private static final int HIDE_RELEASE_TICK = 12;
    private static final int HIDE_COOLDOWN = 3 * Spell.TURN_TICKS;
    private static final int HIDDEN_TICKS = 80;
    // how far above the ground it jumped as it bursts, for the effect made around its feet
    private static final double HIDE_HEIGHT = 0.5;
    private static final double HIDDEN_MIN_DISTANCE = 8;
    private static final double HIDDEN_MAX_DISTANCE = 11;

    // how long it stays out of sight, 0 when it isn't
    private int hiddenTicks;

    public PrespicEntity(EntityType<? extends PrespicEntity> entityType, Level world) {
        super(entityType, world);
    }

    public static AttributeSupplier.Builder createAttributes() {
        return createForestAttributes(GRADES, MOVEMENT_POINTS, 0);
    }

    @Override
    protected List<MobGrade> getGrades() {
        return GRADES;
    }

    @Override
    protected void initBrain() {
        CastAtTargetBehavior mockery = castAt(QUILL_TICKS, QUILL_RELEASE_TICK, Spell.PRESPIC_MOCKERY, ATTACK_TRIGGER, QUILL_COOLDOWN,
                DofusSoundEventRegistry.PRESPIC_MOCKERY, (PrespicEntity prespic, LivingEntity target) -> {
                    playSound(prespic, DofusSoundEventRegistry.PRESPIC_MOCKERY_VOICE, 0.8f, 1f);
                    ForestProjectileEntity.shootQuill(prespic, prespic.ahead(TAIL_DISTANCE).add(0, TAIL_HEIGHT, 0), target);
                }).lockAim(QUILL_AIM_LOCK_TICKS);
        CastAtTargetBehavior hideAndSeek = castAt(HIDE_TICKS, HIDE_RELEASE_TICK, Spell.PRESPIC_HIDE_AND_SEEK, HIDE_TRIGGER, HIDE_COOLDOWN,
                DofusSoundEventRegistry.PRESPIC_HIDE, (PrespicEntity prespic, LivingEntity target) -> prespic.hide());
        hideAndSeek.onStop(entity -> setState(entity, entity.getValidAttackTarget() == null ? EntityState.IDLING
                : entity.isInvisible() ? EntityState.FLEEING : EntityState.APPROACHING));
        this.brain.setBehaviors(
                lookForTarget(),
                Pair.of(EntityState.APPROACHING, new SkirmishBehavior()
                        .distance(MIN_DISTANCE, MAX_DISTANCE)
                        .speed(SKIRMISH_SPEED)
                        .until((entity, target) -> choose(entity, target) != null)
                        .onStop(entity -> act(entity, PrespicEntity::choose))),
                Pair.of(EntityState.ATTACKING, mockery),
                Pair.of(EntityState.CASTING, hideAndSeek),
                Pair.of(EntityState.FLEEING, new KeepAwayBehavior()
                        .distance(HIDDEN_MIN_DISTANCE, HIDDEN_MAX_DISTANCE)
                        .until((entity, target) -> !entity.isInvisible())
                        .onStop(FieldPlantEntity::backToTarget))
        );
    }

    /** Gone as soon as its target comes close, when it can; else its quill, in sight. */
    @Nullable
    private static EntityState choose(DofusMobEntity entity, LivingEntity target) {
        if (isCastReady(entity, Spell.PRESPIC_HIDE_AND_SEEK) && entity.distanceTo(target) <= HIDE_DISTANCE) {
            return EntityState.CASTING;
        }
        if (isCastReady(entity, Spell.PRESPIC_MOCKERY) && canCastAt(entity, target, QUILL_MIN_DISTANCE, QUILL_MAX_DISTANCE)) {
            return EntityState.ATTACKING;
        }
        return null;
    }

    // not on the first turn of a fight
    @Override
    public void setFight(@Nullable Fight fight) {
        if (fight != null && this.getFight() == null) {
            this.cooldown(Spell.PRESPIC_HIDE_AND_SEEK, Spell.TURN_TICKS);
        }
        super.setFight(fight);
    }

    /** Its quill hit a player: Fire damage, -1 action point for a turn, twice on a critical hit. */
    void quillHit(Player player) {
        this.hit(player, Spell.PRESPIC_MOCKERY);
    }

    // --- Cache-cache ------------------------------------------------------------------------------------------------

    private void hide() {
        this.hiddenTicks = HIDDEN_TICKS;
        this.setInvisible(true);
        this.playEffect(DofusEntityRegistry.HIDE_BURST, this.position().add(0, HIDE_HEIGHT, 0));
        playSound(this, DofusSoundEventRegistry.PRESPIC_HIDE_VOICE, 0.8f, 1f);
    }

    private void reveal() {
        if (this.hiddenTicks <= 0) {
            return;
        }
        this.hiddenTicks = 0;
        this.setInvisible(false);
        if (this.level() instanceof ServerLevel world) {
            world.sendParticles(ParticleTypes.POOF, this.getX(), this.getY() + this.getBbHeight() / 2, this.getZ(), 10, 0.3, 0.3, 0.3, 0.02);
        }
    }

    @Override
    public void tick() {
        super.tick();
        if (!(this.level() instanceof ServerLevel world)) {
            return;
        }
        if (this.hiddenTicks <= 0) {
            // saved hidden: the time left isn't
            if (this.isInvisible()) {
                this.setInvisible(false);
            }
            return;
        }
        if (--this.hiddenTicks == 0 || !this.isAlive()) {
            this.hiddenTicks = 1;
            this.reveal();
            return;
        }
        // an effect gained or lost meanwhile shows it again (LivingEntity#updateInvisibilityStatus)
        this.setInvisible(true);
        Vec3 moved = this.position().subtract(this.xo, this.yo, this.zo);
        if (this.tickCount % 3 == 0 && this.onGround() && moved.horizontalDistance() > 0.03) {
            BlockState ground = world.getBlockState(BlockPos.containing(this.getX(), this.getY() - 0.2, this.getZ()));
            if (ground.getRenderShape() != RenderShape.INVISIBLE) {
                world.sendParticles(new BlockParticleOption(ParticleTypes.BLOCK, ground), this.getX(), this.getY() + 0.1, this.getZ(), 4, 0.15, 0.02,
                        0.15, 0.05);
            }
        }
    }

    @Override
    public boolean hurtServer(ServerLevel world, DamageSource source, float amount) {
        boolean hurt = super.hurtServer(world, source, amount);
        if (hurt) {
            this.reveal();
        }
        return hurt;
    }

    @Override
    protected void addTriggers(AnimationController<FieldPlantEntity> attackController) {
        attackController.triggerableAnim(HIDE_TRIGGER, HIDE_ANIM);
    }

    // --- sounds ---------------------------------------------------------------------------------------------------

    @Override
    protected SoundEvent getStepSound(boolean running) {
        return DofusSoundEventRegistry.PRESPIC_STEP;
    }

    @Override
    protected SoundEvent getHurtVoice() {
        return DofusSoundEventRegistry.PRESPIC_HURT_VOICE;
    }

    @Override
    protected SoundEvent getDeathVoice() {
        return DofusSoundEventRegistry.PRESPIC_DEATH_VOICE;
    }

    @Override
    protected SoundEvent getDeathSound() {
        return DofusSoundEventRegistry.FOREST_MOB_DEATH;
    }
}
