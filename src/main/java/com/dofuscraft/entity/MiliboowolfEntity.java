package com.dofuscraft.entity;

import com.dofuscraft.entity.ai.EntityState;
import com.dofuscraft.entity.ai.brain.behavior.CastAtTargetBehavior;
import com.dofuscraft.entity.ai.brain.behavior.ChaseBehavior;
import com.dofuscraft.registry.DofusEffectRegistry;
import com.dofuscraft.registry.DofusEntityRegistry;
import com.dofuscraft.registry.DofusSoundEventRegistry;
import com.dofuscraft.spell.Cells;
import com.dofuscraft.spell.Spell;
import com.geckolib.animation.AnimationController;
import com.geckolib.animation.RawAnimation;
import com.mojang.datafixers.util.Pair;
import net.minecraft.core.BlockPos;
import net.minecraft.core.particles.BlockParticleOption;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.effect.MobEffectInstance;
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
 * The Milimulou of Dofus 3 (monster 159), the werewolf of the woods: it runs at its target, raises its fist and pounds
 * the ground in front of it, hitting 2 blocks around (Déboyautage: Earth damage), stepping back in time dodges it. Every
 * 4 turns it howls (Flair): every mob of its fight within 5 cells, itself included, gets an action point and a movement
 * point more for 2 turns, 3 on a critical hit, a little ghost over its head. Resists Neutral and Fire, weak to Air.
 */
public class MiliboowolfEntity extends ForestMobEntity {
    private static final List<MobGrade> GRADES = List.of(
            new MobGrade(22, 3168, 150, 7, 88, 88, 88, 88, 66, 26, 0, 16, -9, -19, -1, 0),
            new MobGrade(24, 3552, 170, 7, 96, 96, 96, 96, 72, 27, 0, 17, -8, -18, -2, 0),
            new MobGrade(26, 3952, 200, 7, 104, 104, 104, 104, 78, 28, 0, 18, -7, -17, -2, 0),
            new MobGrade(28, 4368, 220, 7, 112, 112, 112, 112, 84, 29, 0, 19, -6, -16, -2, 0),
            new MobGrade(30, 4800, 250, 7, 120, 120, 120, 120, 90, 30, 0, 20, -5, -15, -2, 0));
    public static final int MOVEMENT_POINTS = 4;

    private static final double CHASE_SPEED = 1;
    // Déboyautage: animation.model.attack (tools/models/miliboowolf.py) pounds the ground at its release, on the server 2
    // ticks later, where its fist lands. It aims until it starts coming down
    private static final double POUND_START_DISTANCE = 1;
    private static final int POUND_TICKS = 30;
    private static final int POUND_RELEASE_TICK = 13;
    private static final int POUND_AIM_LOCK_TICKS = 6;
    private static final double POUND_DISTANCE = 1;
    // its right fist
    private static final double POUND_SIDE = 0.4;
    private static final double POUND_RADIUS = 2;
    // Flair, every 4 turns: animation.model.howl roars at its release
    private static final String HOWL_TRIGGER = "howl";
    private static final RawAnimation HOWL_ANIM = RawAnimation.begin().thenPlay("animation.model.howl");
    private static final int HOWL_TICKS = 34;
    private static final int HOWL_RELEASE_TICK = 14;
    private static final int HOWL_COOLDOWN = 4 * Spell.TURN_TICKS;
    private static final double HOWL_RADIUS = Cells.range(5);
    private static final double HOWL_TARGET_DISTANCE = 12;
    private static final int SCENT_TICKS = 2 * Spell.TURN_TICKS;
    private static final int SCENT_CRITICAL_TICKS = 3 * Spell.TURN_TICKS;
    // the ghost over the head of its allies, above their name
    private static final double GHOST_HEIGHT = 1.1;
    // where its muzzle is as it roars
    private static final double MUZZLE_DISTANCE = 1.4;
    private static final double MUZZLE_HEIGHT = 0.6;

    public MiliboowolfEntity(EntityType<? extends MiliboowolfEntity> entityType, Level world) {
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
        CastAtTargetBehavior pound = castAt(POUND_TICKS, POUND_RELEASE_TICK, Spell.MILIBOOWOLF_GUTTING, ATTACK_TRIGGER, 0,
                DofusSoundEventRegistry.MILIBOOWOLF_POUND, (MiliboowolfEntity wolf, LivingEntity target) -> wolf.pound())
                .lockAim(POUND_AIM_LOCK_TICKS);
        CastAtTargetBehavior howl = castAt(HOWL_TICKS, HOWL_RELEASE_TICK, Spell.MILIBOOWOLF_SCENT, HOWL_TRIGGER, HOWL_COOLDOWN,
                DofusSoundEventRegistry.MILIBOOWOLF_HOWL, (MiliboowolfEntity wolf, LivingEntity target) -> wolf.howl());
        this.brain.setBehaviors(
                lookForTarget(),
                Pair.of(EntityState.APPROACHING, new ChaseBehavior()
                        .speed(CHASE_SPEED)
                        .reach(POUND_START_DISTANCE)
                        .until((entity, target) -> choose(entity, target) != null)
                        .onStop(entity -> act(entity, MiliboowolfEntity::choose))),
                Pair.of(EntityState.ATTACKING, pound),
                Pair.of(EntityState.CASTING, howl)
        );
    }

    /** It howls as soon as it can, its target not far; else its fist, close to it. */
    @Nullable
    private static EntityState choose(DofusMobEntity entity, LivingEntity target) {
        if (isCastReady(entity, Spell.MILIBOOWOLF_SCENT) && entity.distanceTo(target) <= HOWL_TARGET_DISTANCE) {
            return EntityState.CASTING;
        }
        if (ChaseBehavior.gap(entity, target) <= POUND_START_DISTANCE && isCastReady(entity, Spell.MILIBOOWOLF_GUTTING)) {
            return EntityState.ATTACKING;
        }
        return null;
    }

    /** Déboyautage: its fist on the ground in front of it, the earth bursting on the players around. */
    private void pound() {
        ServerLevel world = this.serverLevel();
        if (world == null) {
            return;
        }
        Vec3 at = this.ahead(POUND_DISTANCE).add(Vec3.directionFromRotation(0, this.getYRot() + 90).scale(POUND_SIDE));
        this.playEffect(DofusEntityRegistry.POUND_QUAKE, at);
        BlockState ground = world.getBlockState(BlockPos.containing(at.x, at.y - 0.2, at.z));
        if (ground.getRenderShape() != RenderShape.INVISIBLE) {
            world.sendParticles(new BlockParticleOption(ParticleTypes.BLOCK, ground), at.x, at.y + 0.2, at.z, 40, POUND_RADIUS * 0.4, 0.2,
                    POUND_RADIUS * 0.4, 0.15);
        }
        world.playSound(null, at.x, at.y, at.z, SoundEvents.MACE_SMASH_GROUND, SoundSource.HOSTILE, 0.7f, 0.9f);
        playSound(this, DofusSoundEventRegistry.MILIBOOWOLF_POUND_VOICE, 0.8f, 1f);
        for (Player player : this.playersAround(at, POUND_RADIUS)) {
            this.hit(player, Spell.MILIBOOWOLF_GUTTING);
        }
    }

    /** Flair: every mob of its fight around it, itself included, quicker for a while. */
    private void howl() {
        ServerLevel world = this.serverLevel();
        if (world == null) {
            return;
        }
        playSound(this, DofusSoundEventRegistry.MILIBOOWOLF_HOWL_VOICE, 1.2f, 1f);
        this.playEffect(DofusEntityRegistry.HOWL_BREATH, this.ahead(MUZZLE_DISTANCE).add(0, MUZZLE_HEIGHT, 0));
        int ticks = this.rollCritical(Spell.MILIBOOWOLF_SCENT) ? SCENT_CRITICAL_TICKS : SCENT_TICKS;
        for (DofusMobEntity ally : this.alliesAround(HOWL_RADIUS)) {
            if (ally != this && ally.getFight() != this.getFight()) {
                continue;
            }
            ally.addEffect(new MobEffectInstance(DofusEffectRegistry.ACTION_POINTS_BOOST, ticks, 0), this);
            ally.addEffect(new MobEffectInstance(DofusEffectRegistry.MOVEMENT_POINTS_BOOST, ticks, 0), this);
            this.playEffect(DofusEntityRegistry.SCENT_GHOST, ally.position().add(0, ally.getBbHeight() + GHOST_HEIGHT, 0));
            world.playSound(null, ally.getX(), ally.getY(), ally.getZ(), DofusSoundEventRegistry.MILIBOOWOLF_SCENT, SoundSource.HOSTILE, 0.6f, 1f);
        }
    }

    @Override
    protected void addTriggers(AnimationController<FieldPlantEntity> attackController) {
        attackController.triggerableAnim(HOWL_TRIGGER, HOWL_ANIM);
    }

    // --- sounds ---------------------------------------------------------------------------------------------------

    @Override
    protected SoundEvent getStepSound(boolean running) {
        return DofusSoundEventRegistry.MILIBOOWOLF_STEP;
    }

    @Override
    protected SoundEvent getHurtVoice() {
        return DofusSoundEventRegistry.MILIBOOWOLF_HURT_VOICE;
    }

    @Override
    protected SoundEvent getDeathVoice() {
        return DofusSoundEventRegistry.MILIBOOWOLF_DEATH_VOICE;
    }

    @Override
    protected SoundEvent getDeathSound() {
        return DofusSoundEventRegistry.FOREST_MOB_DEATH;
    }
}
