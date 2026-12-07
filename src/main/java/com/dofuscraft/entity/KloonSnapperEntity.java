package com.dofuscraft.entity;

import com.dofuscraft.entity.ai.EntityState;
import com.dofuscraft.entity.ai.brain.behavior.CastAtTargetBehavior;
import com.dofuscraft.entity.ai.brain.behavior.SkirmishBehavior;
import com.dofuscraft.registry.DofusEntityRegistry;
import com.dofuscraft.registry.DofusSoundEventRegistry;
import com.dofuscraft.spell.ActionPoints;
import com.dofuscraft.spell.Spell;
import com.mojang.datafixers.util.Pair;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.network.syncher.EntityDataAccessor;
import net.minecraft.network.syncher.EntityDataSerializers;
import net.minecraft.network.syncher.SynchedEntityData;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.damagesource.DamageTypes;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.attributes.AttributeSupplier;
import net.minecraft.world.level.Level;
import org.jetbrains.annotations.Nullable;

import java.util.List;

/**
 * The kloon snapper of Dofus 3, the Pichon Kloune (monster 924), a goldfish dressed as a clown: it keeps close and
 * throws a Blag at its target, a ball of cream hitting it of Earth, then of Air and of Fire a while later (see
 * SnapperProjectileEntity). Its Klounerie sends back damage to what hits it for a turn: 16, or 24 on a critical hit.
 * It waits a turn before its first one. Resists every element a bit, and dodges the movement points taken off.
 */
public class KloonSnapperEntity extends SnapperEntity {
    private static final EntityDataAccessor<Boolean> ANTIKS = SynchedEntityData.defineId(KloonSnapperEntity.class,
            EntityDataSerializers.BOOLEAN);

    private static final List<MobGrade> GRADES = List.of(
            new MobGrade(16, 2112, 90, 6, 64, 64, 64, 64, 48, 16, 16, 16, 16, 16, -1, 2),
            new MobGrade(17, 2278, 99, 6, 68, 68, 68, 68, 51, 17, 17, 17, 17, 17, -1, 2),
            new MobGrade(18, 2448, 110, 6, 72, 72, 72, 72, 54, 18, 18, 18, 18, 18, -1, 2),
            new MobGrade(19, 2622, 120, 6, 76, 76, 76, 76, 57, 19, 19, 19, 19, 19, -1, 2),
            new MobGrade(20, 2800, 130, 6, 80, 80, 80, 80, 60, 20, 20, 20, 20, 20, -1, 2));
    public static final int MOVEMENT_POINTS = 4;

    private static final double MIN_DISTANCE = 3;
    private static final double MAX_DISTANCE = 5;
    private static final double SKIRMISH_SPEED = 1;
    private static final double MIN_THROW_DISTANCE = 2.5;
    private static final double MAX_THROW_DISTANCE = 8;
    // animation.model.attack (a spit, tools/models/pichons.py) throws it at 0.35 s, on the server 2 ticks later
    private static final int ATTACK_TICKS = 18;
    private static final int ATTACK_RELEASE_TICK = 9;
    // animation.model.cast (its clown act) lands on its tail at 0.7 s, on the server 2 ticks later
    private static final int ANTIKS_TICKS = 32;
    private static final int ANTIKS_RELEASE_TICK = 16;
    // its Klounerie lasts a turn
    public static final int ANTIKS_DURATION = Spell.TURN_TICKS;
    private static final int CLOWN_COLOR = 0xF2C230;

    // when its Klounerie ends, in game time, and the damage it sends back meanwhile
    private long antiksEnd;
    private int antiksDamage;

    public KloonSnapperEntity(EntityType<? extends KloonSnapperEntity> entityType, Level world) {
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
    protected void defineSynchedData(SynchedEntityData.Builder builder) {
        super.defineSynchedData(builder);
        builder.define(ANTIKS, false);
    }

    @Override
    protected void initBrain() {
        CastAtTargetBehavior joke = attackAt(ATTACK_TICKS, ATTACK_RELEASE_TICK, Spell.KLOON_SNAPPER_JOKE,
                DofusSoundEventRegistry.KLOON_SNAPPER_ATTACK,
                (snapper, target) -> SnapperProjectileEntity.throwAt(snapper, DofusEntityRegistry.JOKE, target));
        CastAtTargetBehavior antiks = castAround(ANTIKS_TICKS, ANTIKS_RELEASE_TICK, Spell.KLOON_SNAPPER_ANTIKS,
                DofusSoundEventRegistry.KLOON_SNAPPER_CAST, (snapper, critical) -> ((KloonSnapperEntity) snapper).startAntiks(critical));
        this.brain.setBehaviors(
                lookForTarget(),
                Pair.of(EntityState.APPROACHING, new SkirmishBehavior()
                        .distance(MIN_DISTANCE, MAX_DISTANCE)
                        .speed(SKIRMISH_SPEED)
                        .until((entity, target) -> choose(entity, target) != null)
                        .onStop(entity -> act(entity, KloonSnapperEntity::choose))),
                Pair.of(EntityState.ATTACKING, joke),
                Pair.of(EntityState.CASTING, antiks)
        );
    }

    /** Its Klounerie when it can, a turn after it first saw its target; else its Blag, at a target in range. */
    @Nullable
    private static EntityState choose(DofusMobEntity entity, LivingEntity target) {
        KloonSnapperEntity kloon = (KloonSnapperEntity) entity;
        if (kloon.nextCastTime == 0) {
            kloon.nextCastTime = kloon.level().getGameTime() + Spell.TURN_TICKS;
        }
        if (isCastReady(entity, Spell.KLOON_SNAPPER_ANTIKS)) {
            return EntityState.CASTING;
        }
        if (ActionPoints.canAfford(entity, Spell.KLOON_SNAPPER_JOKE.actionPoints())
                && canThrowAt(entity, target, MIN_THROW_DISTANCE, MAX_THROW_DISTANCE)) {
            return EntityState.ATTACKING;
        }
        return null;
    }

    /** Klounerie: for a turn, what hits it gets damage back. */
    private void startAntiks(boolean critical) {
        Spell.Rank rank = Spell.KLOON_SNAPPER_ANTIKS.ranks().getFirst();
        this.antiksDamage = critical ? rank.minCriticalDamage() : rank.minDamage();
        this.antiksEnd = this.level().getGameTime() + ANTIKS_DURATION;
        this.entityData.set(ANTIKS, true);
        if (this.level() instanceof ServerLevel world) {
            world.sendParticles(ParticleTypes.NOTE, this.getX(), this.getY() + this.getBbHeight() + 0.4, this.getZ(), 6, 0.4, 0.2, 0.4, 1);
            this.showZone(world, CLOWN_COLOR, null);
        }
    }

    /** Whether its Klounerie is on, sending damage back. */
    public boolean hasAntiks() {
        return this.entityData.get(ANTIKS);
    }

    @Override
    public boolean hurtServer(ServerLevel world, DamageSource source, float amount) {
        boolean hurt = super.hurtServer(world, source, amount);
        if (hurt && this.hasAntiks() && source.getEntity() instanceof LivingEntity attacker && attacker != this && attacker.isAlive()
                && !source.is(DamageTypes.THORNS)) {
            // all of it, even if something hurt the attacker just before (then it would only take what is above that)
            attacker.damageCooldownTime = 0;
            attacker.hurtServer(world, this.damageSources().thorns(this), this.antiksDamage);
            world.sendParticles(ParticleTypes.NOTE, attacker.getX(), attacker.getY() + attacker.getBbHeight() + 0.3, attacker.getZ(), 3,
                    0.3, 0.1, 0.3, 1);
            world.playSound(null, this.getX(), this.getY(), this.getZ(), SoundEvents.NOTE_BLOCK_BELL.value(), SoundSource.HOSTILE, 0.8f,
                    0.8f + this.random.nextFloat() * 0.6f);
        }
        return hurt;
    }

    @Override
    public void tick() {
        super.tick();
        if (!this.hasAntiks()) {
            return;
        }
        if (this.level().isClientSide()) {
            if (this.random.nextInt(6) == 0) {
                this.level().addParticle(ParticleTypes.NOTE, this.getX() + (this.random.nextDouble() - 0.5) * 0.6,
                        this.getY() + this.getBbHeight() + 0.3, this.getZ() + (this.random.nextDouble() - 0.5) * 0.6,
                        this.random.nextInt(25) / 24.0, 0, 0);
            }
        } else if (this.level().getGameTime() >= this.antiksEnd) {
            this.entityData.set(ANTIKS, false);
        }
    }

    @Override
    protected int getStepSoundGap(boolean running) {
        // sounds of 0.9 and 0.7 s, a stride each
        return running ? 13 : 18;
    }

    @Override
    protected SoundEvent getStepSound(boolean running) {
        return running ? DofusSoundEventRegistry.KLOON_SNAPPER_RUN : DofusSoundEventRegistry.KLOON_SNAPPER_WALK;
    }

    @Override
    @Nullable
    protected SoundEvent getAmbientSound() {
        return DofusSoundEventRegistry.KLOON_SNAPPER_AMBIENT;
    }
}
