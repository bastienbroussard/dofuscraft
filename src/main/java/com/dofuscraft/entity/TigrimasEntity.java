package com.dofuscraft.entity;

import com.dofuscraft.entity.ai.EntityState;
import com.dofuscraft.entity.spell.UndergroundSpellFxEntity;
import com.dofuscraft.registry.DofusEntityRegistry;
import com.dofuscraft.registry.DofusSoundEventRegistry;
import com.dofuscraft.spell.Cells;
import com.dofuscraft.spell.Spell;
import com.mojang.datafixers.util.Pair;
import net.minecraft.core.particles.ParticleTypes;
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
 * The Tigrimas of Incarnam (monster 4106 of Dofus 3), level 5 to 9. Lancer de Feu Vif, once a turn: it throws a ball of
 * living fire up to 3 cells away, bursting where its target stood (shown on the ground); Reconstitution Céleste, once
 * it is badly hurt, every 15 turns: it curls up for a second, then is brand new. Brought down before that, it isn't.
 */
public class TigrimasEntity extends ChapardamEntity {
    private static final List<MobGrade> GRADES = List.of(
            new MobGrade(5, 110, 28, 6, 10, 0, 20, 10, 10, 2, 0, -10, 2, 0, 7, 8),
            new MobGrade(6, 130, 32, 6, 20, 0, 25, 20, 20, 4, 0, -8, 4, 0, 10, 12),
            new MobGrade(7, 160, 36, 6, 30, 0, 30, 30, 30, 6, 0, -6, 6, 0, 12, 16),
            new MobGrade(8, 190, 40, 6, 40, 0, 35, 40, 40, 8, 0, -4, 8, 0, 15, 20),
            new MobGrade(9, 230, 44, 6, 50, 0, 40, 50, 50, 10, 0, -2, 10, 0, 17, 24));
    private static final int MOVEMENT_POINTS = 4;

    private static final double MIN_DISTANCE = 2.3;
    private static final double MAX_DISTANCE = 3.9;
    // animation.model.attack (tools/models/incarnam_cats.py) throws at 0.65 s the living fire which carries it
    private static final double BALL_MAX_DISTANCE = Cells.range(3);
    private static final int BALL_TICKS = 36;
    private static final int BALL_RELEASE_TICK = 15;
    private static final int BALL_AIM_LOCK_TICKS = 11;
    private static final Cue BALL_CUE = new Cue(DofusSoundEventRegistry.TIGRIMAS_LAUNCH, 4, DofusSoundEventRegistry.CHAPARDAM_ATTACK_VOICE, 10);
    private static final int BALL_FLIGHT_TICKS = 12;
    private static final double BALL_DISTANCE = 0.8;
    private static final double BALL_HEIGHT = 1.1;
    private static final double BALL_RADIUS = 1.3;
    private static final int BALL_COOLDOWN = Spell.TURN_TICKS;
    // animation.model.cast stands up under its fire from 0.45 s to 1.35 s, rays all around it, then all its life back
    private static final double RECOVERY_HEALTH = 0.4;
    private static final int RECOVERY_TICKS = 36;
    private static final int RECOVERY_LIGHT_TICK = 11;
    private static final int RECOVERY_RELEASE_TICK = 27;
    private static final Cue RECOVERY_CUE = new Cue(DofusSoundEventRegistry.TIGRIMAS_RECOVERY, 2, DofusSoundEventRegistry.CHAPARDAM_ATTACK_VOICE, 6);
    private static final int RECOVERY_COOLDOWN = 15 * Spell.TURN_TICKS;

    public TigrimasEntity(EntityType<? extends TigrimasEntity> entityType, Level world) {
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
                skirmish(MIN_DISTANCE, MAX_DISTANCE, TigrimasEntity::choose),
                Pair.of(EntityState.ATTACKING, cast(ATTACK_TRIGGER, BALL_TICKS, BALL_RELEASE_TICK, Spell.TIGRIMAS_HIGH_HEAT_LAUNCHER, BALL_COOLDOWN,
                        BALL_CUE,
                        (TigrimasEntity cat, LivingEntity target) -> cat.aim(target, BALL_MAX_DISTANCE, BALL_RADIUS, BALL_RELEASE_TICK + BALL_FLIGHT_TICKS),
                        (TigrimasEntity cat, LivingEntity target) -> cat.throwBall())
                        .lockAim(BALL_AIM_LOCK_TICKS)),
                Pair.of(EntityState.HEALING, cast(CAST_TRIGGER, RECOVERY_TICKS, RECOVERY_RELEASE_TICK, Spell.TIGRIMAS_CELESTIAL_RECOVERY, RECOVERY_COOLDOWN,
                        RECOVERY_CUE,
                        (TigrimasEntity cat, LivingEntity target) -> cat.later(RECOVERY_LIGHT_TICK, cat::shine),
                        (TigrimasEntity cat, LivingEntity target) -> cat.recover()))
        );
    }

    @Nullable
    private static EntityState choose(DofusMobEntity entity, LivingEntity target) {
        if (entity.getHealth() <= entity.getMaxHealth() * RECOVERY_HEALTH && isCastReady(entity, Spell.TIGRIMAS_CELESTIAL_RECOVERY)) {
            return EntityState.HEALING;
        }
        return isCastReady(entity, Spell.TIGRIMAS_HIGH_HEAT_LAUNCHER) && canCastAt(entity, target, 0, BALL_MAX_DISTANCE) ? EntityState.ATTACKING : null;
    }

    // --- Lancer de Feu Vif ------------------------------------------------------------------------------------------

    private void throwBall() {
        this.throwAimed(DofusEntityRegistry.HIGH_HEAT_BALL, this.ahead(BALL_DISTANCE).add(0, BALL_HEIGHT, 0), BALL_FLIGHT_TICKS);
    }

    @Override
    protected void landed(UndergroundProjectileEntity projectile, Vec3 at, @Nullable Player struck) {
        this.playEffect(DofusEntityRegistry.HIGH_HEAT_BURST, this.onGround(at));
        this.playSoundAt(at, DofusSoundEventRegistry.INCARNAM_LIGHT_BURN, 1f, 0.9f);
        for (Player player : this.playersAround(at, BALL_RADIUS)) {
            this.hit(player, Spell.TIGRIMAS_HIGH_HEAT_LAUNCHER);
        }
    }

    // --- Reconstitution Céleste -------------------------------------------------------------------------------------

    private void shine() {
        ServerLevel world = this.serverLevel();
        if (world != null) {
            UndergroundSpellFxEntity.playOn(world, DofusEntityRegistry.CELESTIAL_RECOVERY, this, 0, this.getYRot());
        }
    }

    private void recover() {
        ServerLevel world = this.serverLevel();
        if (world != null) {
            this.heal(this.getMaxHealth());
            world.sendParticles(ParticleTypes.HEART, this.getX(), this.getY() + this.getBbHeight(), this.getZ(), 5, 0.4, 0.2, 0.4, 0);
        }
    }

    // --- sounds -----------------------------------------------------------------------------------------------------

    @Override
    protected SoundEvent getStepSound(boolean running) {
        return running ? DofusSoundEventRegistry.TIGRIMAS_RUN : DofusSoundEventRegistry.TIGRIMAS_WALK;
    }

    @Override
    protected SoundEvent getAmbientSound() {
        return DofusSoundEventRegistry.TIGRIMAS_AMBIENT;
    }

    @Override
    protected SoundEvent getHurtSound(DamageSource source) {
        return DofusSoundEventRegistry.TIGRIMAS_HURT;
    }

    @Override
    protected SoundEvent getDeathSound() {
        return DofusSoundEventRegistry.TIGRIMAS_DEATH;
    }
}
