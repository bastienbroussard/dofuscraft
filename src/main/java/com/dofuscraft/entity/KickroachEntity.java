package com.dofuscraft.entity;

import com.dofuscraft.DofusCraft;
import com.dofuscraft.entity.ai.Behavior;
import com.dofuscraft.entity.ai.EntityState;
import com.dofuscraft.entity.ai.brain.behavior.KeepAwayBehavior;
import com.dofuscraft.entity.ai.brain.behavior.WaitBehavior;
import com.dofuscraft.entity.spell.BurningGlassEntity;
import com.dofuscraft.particle.ShockwaveParticleEffect;
import com.dofuscraft.registry.DofusSoundEventRegistry;
import com.dofuscraft.spell.ActionPoints;
import com.dofuscraft.spell.BeamClip;
import com.dofuscraft.spell.Poisons;
import com.dofuscraft.spell.Spell;
import com.dofuscraft.spell.SpellDamage;
import com.geckolib.animation.AnimationController;
import com.geckolib.animation.RawAnimation;
import com.mojang.datafixers.util.Pair;
import net.minecraft.core.particles.BlockParticleOption;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.core.particles.TrailParticleOption;
import net.minecraft.core.registries.Registries;
import net.minecraft.network.syncher.EntityDataAccessor;
import net.minecraft.network.syncher.EntityDataSerializers;
import net.minecraft.network.syncher.SynchedEntityData;
import net.minecraft.resources.Identifier;
import net.minecraft.resources.ResourceKey;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.tags.DamageTypeTags;
import net.minecraft.util.Mth;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.damagesource.DamageType;
import net.minecraft.world.entity.EntitySelector;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.attributes.AttributeSupplier;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;
import org.jetbrains.annotations.Nullable;

import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.UUID;

/**
 * The Kankreblath of Dofus 3 (monster 3945), the boss of the Cache de Kankreblath: a big cockroach, a ring for a
 * hula hoop (tools/models/kickroach.py), more than twice as tall as a tiny player ({@link #SIZE}). It makes its entrance as
 * it appears (see enter), then keeps well away from all the players it fights (see KeepAwayBehavior), and casts:
 * <ul>
 * <li>Blathération, every 2 turns: it whirls its ring round its waist, catches it with the diamond in front of it, and
 * from then on only turns to its target, at a limited speed. The diamond gathers light, then shoots a laser up to the
 * first wall for 4 seconds, still turning to its target slowly: he outruns it by running around, or gets behind
 * something;</li>
 * <li>Effet Loupe, every 4 turns, not in Dofus: it throws its ring in the air over its target, a burning glass whose
 * spot of sunlight follows him and bursts into flames after 5 seconds, unless he is under something then (see
 * BurningGlassEntity). It stands laughing meanwhile, an easy target.</li>
 * </ul>
 */
public class KickroachEntity extends VilinsektEntity {
    private static final List<MobGrade> GRADES = List.of(
            new MobGrade(40, 17000, 820, 7, 160, 160, 160, 160, 160, 0, 34, 12, 26, 18, -4, 0),
            new MobGrade(40, 21000, 910, 7, 160, 160, 160, 160, 160, 0, 34, 12, 26, 18, -4, 0),
            new MobGrade(40, 25000, 1000, 7, 160, 160, 160, 160, 160, 0, 34, 12, 26, 18, -4, 0),
            new MobGrade(40, 30000, 1100, 7, 160, 160, 160, 160, 160, 0, 34, 12, 26, 18, -4, 0),
            new MobGrade(40, 34650, 1200, 7, 160, 160, 160, 160, 160, 0, 34, 12, 26, 18, -4, 0));
    public static final int MOVEMENT_POINTS = 4;
    private static final int DODGE = 30;
    /** How many times bigger than its model it is, its hitbox too (see DofusEntityRegistry). */
    public static final float SIZE = 2;

    // its entrance: animation.model.spawn, 4 s (tools/models/kickroach.py, sky_entrance): its ring hits the ground and
    // bounces, it drops into it, whirls it, catches it and shouts
    private static final int ENTER_TICKS = 80;
    private static final int ENTER_RING_TICK = 9;
    private static final int ENTER_BOUNCE_TICK = 15;
    private static final int ENTER_DROP_TICK = 25;
    private static final int ENTER_LANDING_TICK = 35;
    private static final int ENTER_WHIRL_TICK = 40;
    private static final int ENTER_SHOUT_TICK = 68;
    /** How high it falls from as it makes its entrance, in blocks at the size 1. */
    public static final double ENTER_HEIGHT = 25;
    // in blocks at the size 1
    private static final ShockwaveParticleEffect LANDING_SHOCKWAVE = new ShockwaveParticleEffect(4f, 0.8f, 10, 0.7f, 1, 0);
    private static final ShockwaveParticleEffect SHOUT_SHOCKWAVE = new ShockwaveParticleEffect(5f, 0.8f, 14, 0.5f, 3, 3);
    // how far from the players it keeps
    private static final double KEEP_AWAY_MIN = cells(4);
    private static final double KEEP_AWAY_MAX = cells(8);
    private static final double RUN_SPEED = 1;
    // it runs at least this long between two spells
    private static final int REST_TICKS = 40;

    // Blathération (tools/models/kickroach.py): laser, 1.1 s, then laser_charge over and over, laser_fire, laser_end
    private static final String LASER_TRIGGER = "laser";
    private static final String LASER_FIRE_TRIGGER = "laser_fire";
    private static final String LASER_END_TRIGGER = "laser_end";
    private static final int LASER_SPIN_TICKS = 22;
    private static final int LASER_CHARGE_TICKS = 32;
    private static final int LASER_FIRE_TICKS = 80;
    private static final int LASER_END_TICKS = 17;
    private static final int LASER_COOLDOWN = 2 * Spell.TURN_TICKS;
    private static final int LASER_FIRST_TICKS = 50;
    private static final double LASER_RANGE = cells(16);
    // degrees a tick it turns to its target: freely while its ring whirls, then slower and slower as it charges, at last
    // at the speed it keeps while it fires: less than what a player running around it 10 cells away covers
    private static final float LASER_SPIN_TURN = 14;
    private static final float LASER_CHARGE_TURN = 4;
    private static final float LASER_FIRE_TURN = 0.8f;
    private static final float LASER_PITCH_TURN = 0.5f;
    private static final float LASER_MAX_PITCH = 35;
    // where the laser leaves the diamond, in blocks from its feet at the size 1, how thick it is and how far it goes
    private static final double LASER_FORWARD = 1.01;
    private static final double LASER_HEIGHT = 1.03;
    private static final double LASER_RADIUS = 0.36;
    private static final double LASER_LENGTH = 24;
    // a player in it is hurt this often
    private static final int LASER_HIT_TICKS = 10;
    private static final int LASER_HUM_TICKS = 12;
    private static final int LASER_COLOR = 0xA8F0FF;
    /** The damage of its laser: hurting without pushing back. */
    public static final ResourceKey<DamageType> LASER_DAMAGE =
            ResourceKey.create(Registries.DAMAGE_TYPE, Identifier.fromNamespaceAndPath(DofusCraft.MOD_ID, "laser"));

    // Effet Loupe: glass, 0.9 s, throwing its ring at 0.5 s, then glass_hold over and over, glass_end once it is back
    private static final String GLASS_TRIGGER = "glass";
    private static final String GLASS_END_TRIGGER = "glass_end";
    private static final int GLASS_THROW_TICK = 11;
    private static final int GLASS_END_TICKS = 17;
    private static final int GLASS_LAUGH_TICKS = 55;
    private static final int GLASS_COOLDOWN = 4 * Spell.TURN_TICKS;
    private static final int GLASS_FIRST_TICKS = 180;
    private static final float GLASS_TURN = 8;
    // where its ring is over its head as it throws it, in blocks at the size 1: its diamond, under it
    private static final double RING_IN_THE_AIR = 1.6;

    /** What its laser is doing, for the clients to draw it. */
    public enum LaserPhase {
        NONE, CHARGING, FIRING
    }

    private static final EntityDataAccessor<Integer> LASER_PHASE = SynchedEntityData.defineId(KickroachEntity.class, EntityDataSerializers.INT);
    // where its laser points: the rotation of the entity is sent too coarsely for a beam that long
    private static final EntityDataAccessor<Float> LASER_YAW = SynchedEntityData.defineId(KickroachEntity.class, EntityDataSerializers.FLOAT);
    private static final EntityDataAccessor<Float> LASER_PITCH = SynchedEntityData.defineId(KickroachEntity.class, EntityDataSerializers.FLOAT);

    // on the server; in the air: only its ring is there yet (see enter)
    private boolean inTheAir;
    private boolean wasFighting;
    private long restUntil;
    // on the clients: the aim of its laser now and a tick before, how much of the beam there is (from 0 to 1, coming and
    // going in a few ticks), and for how long its laser has been doing what it does
    private LaserPhase shownPhase = LaserPhase.NONE;
    private int phaseTicks;
    private float aimYaw;
    private float aimYawO;
    private float aimPitch;
    private float aimPitchO;
    private float beam;
    private float beamO;

    public KickroachEntity(EntityType<? extends KickroachEntity> entityType, Level world) {
        super(entityType, world);
    }

    public static AttributeSupplier.Builder createAttributes() {
        return createVilinsektAttributes(GRADES, MOVEMENT_POINTS, DODGE);
    }

    @Override
    protected List<MobGrade> getGrades() {
        return GRADES;
    }

    @Override
    public boolean isBoss() {
        return true;
    }

    @Override
    protected EntityState spawnState() {
        return EntityState.ENTERING;
    }

    @Override
    protected void defineSynchedData(SynchedEntityData.Builder builder) {
        super.defineSynchedData(builder);
        builder.define(LASER_PHASE, LaserPhase.NONE.ordinal());
        builder.define(LASER_YAW, 0f);
        builder.define(LASER_PITCH, 0f);
    }

    @Override
    protected void initBrain() {
        this.brain.setBehaviors(
                lookForTarget(),
                Pair.of(EntityState.ENTERING, new WaitBehavior(ENTER_TICKS)
                        .onStart(entity -> ((KickroachEntity) entity).enter())
                        .onStop(entity -> {
                            ((KickroachEntity) entity).coolDownFirstSpells();
                            backToTarget(entity);
                        })),
                Pair.of(EntityState.APPROACHING, new KeepAwayBehavior()
                        .speed(RUN_SPEED)
                        .distance(KEEP_AWAY_MIN, KEEP_AWAY_MAX)
                        .until((entity, target) -> choose(entity, target) != null)
                        .onStop(entity -> act(entity, KickroachEntity::choose))),
                Pair.of(EntityState.ATTACKING, new Blatheration()),
                Pair.of(EntityState.CASTING, new BurningGlass())
        );
    }

    /** Its burning glass when it can, else its laser at a target it sees, once it has run for a while. */
    @Nullable
    private static EntityState choose(DofusMobEntity entity, LivingEntity target) {
        if (entity.level().getGameTime() < ((KickroachEntity) entity).restUntil) {
            return null;
        }
        if (isCastReady(entity, Spell.KICKROACH_BURNING_GLASS) && entity.distanceTo(target) <= LASER_RANGE) {
            return EntityState.CASTING;
        }
        if (isCastReady(entity, Spell.KICKROACH_BLATHERATION) && canCastAt(entity, target, 0, LASER_RANGE)) {
            return EntityState.ATTACKING;
        }
        return null;
    }

    // what it casts at: its target, or another player of its fight if he is gone; null without any
    @Nullable
    private LivingEntity aimedAt() {
        LivingEntity target = this.getValidAttackTarget();
        return target != null || this.getFight() == null ? target : this.getFight().closestParticipant(this);
    }

    private void endSpell() {
        this.restUntil = this.level().getGameTime() + REST_TICKS;
        backToTarget(this);
    }

    @Override
    public void tick() {
        super.tick();
        if (this.level().isClientSide()) {
            this.showLaser();
            return;
        }
        boolean fighting = this.getFight() != null;
        if (fighting && !this.wasFighting) {
            this.coolDownFirstSpells();
        }
        this.wasFighting = fighting;
        if (!this.isAlive()) {
            this.setLaserPhase(LaserPhase.NONE);
        }
    }

    // its first spells wait a little from the start of a fight, and from the end of its entrance
    private void coolDownFirstSpells() {
        this.cooldown(Spell.KICKROACH_BLATHERATION, LASER_FIRST_TICKS);
        this.cooldown(Spell.KICKROACH_BURNING_GLASS, GLASS_FIRST_TICKS);
    }

    /** How big it is, a block of its model being one for a size of 1. */
    private float size() {
        return this.getScale() * SIZE;
    }

    // --- its entrance ---------------------------------------------------------------------------------------------

    /**
     * Its entrance (animation.model.spawn): its ring falls alone from above, bounces and spins on its edge like a coin;
     * it drops right into it with a thud, whirls it round its waist, roaring with laughter, then shouts at the players.
     * Nothing hurts it until it has landed.
     */
    private void enter() {
        ServerLevel world = this.serverLevel();
        if (world == null) {
            return;
        }
        float size = this.size();
        this.inTheAir = true;
        this.faceClosestPlayer();
        this.setDelayedEvent(ENTER_RING_TICK, () -> this.clink(world, 1f));
        this.setDelayedEvent(ENTER_BOUNCE_TICK, () -> {
            this.clink(world, 0.6f);
            playSound(this, DofusSoundEventRegistry.KICKROACH_LASER_SPIN, 0.6f, 1.2f);
        });
        this.setDelayedEvent(ENTER_DROP_TICK, () -> playSound(this, DofusSoundEventRegistry.KICKROACH_RING_THROW, 1f, 0.7f));
        this.setDelayedEvent(ENTER_LANDING_TICK, () -> {
            this.inTheAir = false;
            world.playSound(null, this.getX(), this.getY(), this.getZ(), SoundEvents.MACE_SMASH_GROUND, SoundSource.HOSTILE, 0.8f, 0.9f);
            playSound(this, DofusSoundEventRegistry.KICKROACH_RING_CATCH, 1f, 0.8f);
            world.sendParticles(sized(LANDING_SHOCKWAVE, size), this.getX(), this.getY() + 0.2 * size, this.getZ(), 1, 0, 0, 0, 0);
            world.sendParticles(new BlockParticleOption(ParticleTypes.BLOCK, this.getBlockStateOn()), this.getX(), this.getY() + 0.1 * size,
                    this.getZ(), 60, size * 0.6, 0.05 * size, size * 0.6, 0.2);
            // a ring of dust running away on the ground
            for (int k = 0; k < 24; k++) {
                double angle = Math.PI * 2 * k / 24;
                world.sendParticles(ParticleTypes.POOF, this.getX() + Math.cos(angle) * size * 0.7, this.getY() + 0.05 * size,
                        this.getZ() + Math.sin(angle) * size * 0.7, 0, Math.cos(angle), 0.05, Math.sin(angle), 0.35);
            }
        });
        this.setDelayedEvent(ENTER_WHIRL_TICK, () -> {
            this.faceClosestPlayer();
            playSound(this, DofusSoundEventRegistry.KICKROACH_WHIRL, 1.5f, 1f);
        });
        this.setDelayedEvent(ENTER_SHOUT_TICK, () -> {
            playSound(this, DofusSoundEventRegistry.KICKROACH_ENTRANCE, 1f, 0.85f);
            world.sendParticles(sized(SHOUT_SHOCKWAVE, size), this.getX(), this.getY() + size, this.getZ(), 1, 0, 0, 0, 0);
            // its diamond catches the light, at its back
            Vec3 diamond = this.position().add(Vec3.directionFromRotation(0, this.getYRot()).scale(-0.9 * size)).add(0, 1.3 * size, 0);
            world.sendParticles(ParticleTypes.ELECTRIC_SPARK, diamond.x, diamond.y, diamond.z, 25, 0.2 * size, 0.2 * size, 0.2 * size, 1);
        });
    }

    // its ring hits the ground, alone
    private void clink(ServerLevel world, float volume) {
        playSound(this, DofusSoundEventRegistry.KICKROACH_RING_CATCH, volume, 1.3f);
        world.playSound(null, this.getX(), this.getY(), this.getZ(), SoundEvents.CHAIN_FALL, SoundSource.HOSTILE, volume, 1.4f);
        world.sendParticles(ParticleTypes.ELECTRIC_SPARK, this.getX(), this.getY() + 0.05 * this.size(), this.getZ(), 10,
                0.1 * this.size(), 0, 0.1 * this.size(), 0.6);
    }

    private void faceClosestPlayer() {
        Player player = this.getFight() != null ? this.getFight().closestParticipant(this) : this.level().getNearestPlayer(this, LASER_RANGE);
        if (player != null) {
            this.setFacing(yawTowards(this.position(), player.position()));
        }
    }

    private static ShockwaveParticleEffect sized(ShockwaveParticleEffect wave, float size) {
        return new ShockwaveParticleEffect(wave.radius() * size, wave.strength(), wave.duration(), wave.shake(), wave.waves(), wave.interval());
    }

    /** Whether it makes its entrance. */
    public boolean isEntering() {
        return this.entityData.get(STATE) == EntityState.ENTERING;
    }

    @Override
    public boolean isInvulnerableTo(ServerLevel level, DamageSource source) {
        return this.inTheAir && !source.is(DamageTypeTags.BYPASSES_INVULNERABILITY) || super.isInvulnerableTo(level, source);
    }

    // --- Blathération ---------------------------------------------------------------------------------------------

    private void setLaserPhase(LaserPhase phase) {
        this.entityData.set(LASER_PHASE, phase.ordinal());
    }

    /** What its laser is doing. */
    public LaserPhase getLaserPhase() {
        return LaserPhase.values()[this.entityData.get(LASER_PHASE)];
    }

    /** Where its laser leaves the diamond, from where its feet are, turned this way. */
    private Vec3 laserFrom(Vec3 feet, float yaw) {
        float size = this.size();
        return feet.add(Vec3.directionFromRotation(0, yaw).scale(LASER_FORWARD * size)).add(0, LASER_HEIGHT * size, 0);
    }

    /** Where its laser stops: on the first block in its way. */
    private Vec3 laserTo(Vec3 from, float yaw, float pitch) {
        return BeamClip.between(this.level(), from, from.add(Vec3.directionFromRotation(pitch, yaw).scale(LASER_LENGTH))).getLocation();
    }

    /** Turns it, and its laser, toward its target, at most this many degrees, its pitch this many. */
    private void aim(LivingEntity target, float turn, float pitchTurn) {
        float yaw = Mth.approachDegrees(this.getYRot(), yawTowards(this.position(), target.position()), turn);
        this.setFacing(yaw);
        Vec3 from = this.laserFrom(this.position(), yaw);
        Vec3 to = target.getBoundingBox().getCenter();
        float pitch = (float) -Math.toDegrees(Math.atan2(to.y - from.y, Math.max(0.05, horizontalDistance(from, to))));
        this.entityData.set(LASER_YAW, yaw);
        this.entityData.set(LASER_PITCH, Mth.approach(this.entityData.get(LASER_PITCH),
                Mth.clamp(pitch, -LASER_MAX_PITCH, LASER_MAX_PITCH), pitchTurn));
    }

    /**
     * Blathération: whirls its ring, turning freely; charges it, held in front of it, turning slower and slower; fires
     * the laser, turning slowly; then lets its ring go.
     */
    private static final class Blatheration extends Behavior {
        private static final int FIRE_TICK = LASER_SPIN_TICKS + LASER_CHARGE_TICKS;
        private static final int END_TICK = FIRE_TICK + LASER_FIRE_TICKS;

        // when each player was last hurt by it, in game time
        private final Map<UUID, Long> hits = new HashMap<>();
        private int ticks;

        @Override
        protected void start(DofusMobEntity entity) {
            super.start(entity);
            KickroachEntity boss = (KickroachEntity) entity;
            this.ticks = 0;
            this.hits.clear();
            boss.getNavigation().stop();
            ActionPoints.spend(boss, Spell.KICKROACH_BLATHERATION.actionPoints());
            boss.cooldown(Spell.KICKROACH_BLATHERATION, LASER_COOLDOWN);
            boss.entityData.set(LASER_PITCH, 0f);
            boss.triggerAnim(ATTACK_CONTROLLER, LASER_TRIGGER);
            playSound(boss, DofusSoundEventRegistry.KICKROACH_LASER_SPIN, 1f, 1f);
        }

        @Override
        protected void tick(DofusMobEntity entity) {
            super.tick(entity);
            KickroachEntity boss = (KickroachEntity) entity;
            this.ticks++;
            LivingEntity target = boss.isAlive() ? boss.aimedAt() : null;
            if (target == null && this.ticks < END_TICK) {
                // no one left: it lets its ring go now
                this.ticks = END_TICK;
            }
            if (this.ticks < LASER_SPIN_TICKS) {
                boss.aim(target, LASER_SPIN_TURN, LASER_MAX_PITCH);
            } else if (this.ticks < FIRE_TICK) {
                this.charge(boss, target, this.ticks - LASER_SPIN_TICKS);
            } else if (this.ticks < END_TICK) {
                this.fire(boss, target, this.ticks - FIRE_TICK);
            } else if (this.ticks == END_TICK) {
                boss.setLaserPhase(LaserPhase.NONE);
                boss.triggerAnim(ATTACK_CONTROLLER, LASER_END_TRIGGER);
            } else if (this.ticks >= END_TICK + LASER_END_TICKS) {
                this.stop(boss);
            }
        }

        private void charge(KickroachEntity boss, LivingEntity target, int tick) {
            if (tick == 0) {
                boss.setLaserPhase(LaserPhase.CHARGING);
                playSound(boss, DofusSoundEventRegistry.KICKROACH_LASER_CHARGE, 1f, 1f);
            }
            // as slow as it will be while it fires a little before it does: running, he isn't in it as it starts
            float charged = Math.min(1, 1.25f * tick / LASER_CHARGE_TICKS);
            boss.aim(target, Mth.lerp(charged, LASER_CHARGE_TURN, LASER_FIRE_TURN), LASER_CHARGE_TURN);
        }

        private void fire(KickroachEntity boss, LivingEntity target, int tick) {
            if (tick == 0) {
                boss.setLaserPhase(LaserPhase.FIRING);
                boss.triggerAnim(ATTACK_CONTROLLER, LASER_FIRE_TRIGGER);
                playSound(boss, DofusSoundEventRegistry.KICKROACH_LASER_FIRE, 1.2f, 1f);
            } else if (tick % LASER_HUM_TICKS == 0) {
                playSound(boss, DofusSoundEventRegistry.KICKROACH_LASER_HUM, 0.8f, 1f);
            }
            boss.aim(target, LASER_FIRE_TURN, LASER_PITCH_TURN);
            boss.burnInTheLaser(this.hits);
        }

        @Override
        protected void stop(DofusMobEntity entity) {
            super.stop(entity);
            ((KickroachEntity) entity).endSpell();
        }
    }

    /** The players its laser goes through, hurt now unless they were a moment ago. */
    private void burnInTheLaser(Map<UUID, Long> hits) {
        ServerLevel world = this.serverLevel();
        if (world == null) {
            return;
        }
        Vec3 from = this.laserFrom(this.position(), this.getYRot());
        Vec3 to = this.laserTo(from, this.getYRot(), this.entityData.get(LASER_PITCH));
        // a little thinner than it looks
        double radius = LASER_RADIUS * this.size() * 0.8;
        long now = world.getGameTime();
        for (Player player : world.getEntitiesOfClass(Player.class, new AABB(from, to).inflate(radius),
                player -> player.isAlive() && EntitySelector.NO_CREATIVE_OR_SPECTATOR.test(player))) {
            AABB box = player.getBoundingBox().inflate(radius);
            if ((!box.contains(from) && box.clip(from, to).isEmpty())
                    || now - hits.getOrDefault(player.getUUID(), now - LASER_HIT_TICKS) < LASER_HIT_TICKS) {
                continue;
            }
            hits.put(player.getUUID(), now);
            SpellDamage.cast(this, player, Spell.KICKROACH_BLATHERATION, world.damageSources().source(LASER_DAMAGE, this));
            this.engage(player);
            world.sendParticles(ParticleTypes.ELECTRIC_SPARK, player.getX(), player.getY(0.5), player.getZ(), 6,
                    player.getBbWidth() / 2, player.getBbHeight() / 4, player.getBbWidth() / 2, 0.3);
        }
    }

    /** On a client: its laser following its aim smoothly, the particles of its charge and of its beam. */
    private void showLaser() {
        LaserPhase phase = this.isAlive() ? this.getLaserPhase() : LaserPhase.NONE;
        this.beamO = this.beam;
        this.aimYawO = this.aimYaw;
        this.aimPitchO = this.aimPitch;
        if (phase != this.shownPhase) {
            if (this.shownPhase == LaserPhase.NONE) {
                this.aimYawO = this.entityData.get(LASER_YAW);
                this.aimPitchO = this.entityData.get(LASER_PITCH);
            }
            this.shownPhase = phase;
            this.phaseTicks = 0;
        } else {
            this.phaseTicks++;
        }
        this.beam = Mth.approach(this.beam, phase == LaserPhase.FIRING ? 1 : 0, 0.34f);
        if (phase == LaserPhase.NONE) {
            return;
        }
        this.aimYaw = this.aimYawO + Mth.wrapDegrees(this.entityData.get(LASER_YAW) - this.aimYawO);
        this.aimPitch = this.entityData.get(LASER_PITCH);
        // the whole body turns with the laser, as smoothly
        this.setFacing(this.aimYaw);
        this.yRotO = this.aimYawO;
        this.yBodyRotO = this.aimYawO;
        this.yHeadRotO = this.aimYawO;

        Vec3 from = this.laserFrom(this.position(), this.aimYaw);
        if (phase == LaserPhase.CHARGING) {
            this.gatherLight(from);
        } else {
            this.sparkle(from, this.laserTo(from, this.aimYaw, this.aimPitch));
        }
    }

    // specks of light flying to the diamond from all around it, more and more
    private void gatherLight(Vec3 diamond) {
        float size = this.size();
        float charged = Mth.clamp(this.phaseTicks / (float) LASER_CHARGE_TICKS, 0, 1);
        for (int k = 0; k < 2 + (int) (charged * 4); k++) {
            Vec3 around = new Vec3(this.random.nextGaussian(), this.random.nextGaussian(), this.random.nextGaussian());
            if (around.lengthSqr() < 1.0E-4) {
                continue;
            }
            Vec3 at = diamond.add(around.normalize().scale((1.2 + this.random.nextDouble() * 1.4) * size));
            this.level().addParticle(new TrailParticleOption(diamond, this.random.nextInt(3) == 0 ? 0xFFFFFF : LASER_COLOR,
                    6 + this.random.nextInt(5)), at.x, Math.max(at.y, this.getY() + 0.1 * size), at.z, 0, 0, 0);
        }
    }

    // sparks where the beam hits, a few along it
    private void sparkle(Vec3 from, Vec3 to) {
        Vec3 back = from.subtract(to).normalize();
        Vec3 hit = to.add(back.scale(0.02));
        for (int k = 0; k < 3; k++) {
            this.level().addParticle(ParticleTypes.ELECTRIC_SPARK, hit.x, hit.y, hit.z, (back.x + this.random.nextGaussian() * 0.7) * 2,
                    (back.y + this.random.nextGaussian() * 0.7) * 2, (back.z + this.random.nextGaussian() * 0.7) * 2);
        }
        if (this.random.nextBoolean()) {
            this.level().addParticle(ParticleTypes.SMOKE, hit.x, hit.y, hit.z, back.x * 0.05, 0.03, back.z * 0.05);
        }
        if (this.random.nextBoolean()) {
            Vec3 along = to.lerp(from, this.random.nextDouble());
            this.level().addParticle(ParticleTypes.ELECTRIC_SPARK, along.x, along.y, along.z, this.random.nextGaussian() * 0.8,
                    this.random.nextGaussian() * 0.8, this.random.nextGaussian() * 0.8);
        }
    }

    /** On a client: its laser as drawn now, null without any (see LaserRenderer). */
    @Nullable
    public Laser laser(float partialTick) {
        float amount = Mth.lerp(partialTick, this.beamO, this.beam);
        if (this.shownPhase == LaserPhase.NONE && amount <= 0) {
            return null;
        }
        float yaw = Mth.lerp(partialTick, this.aimYawO, this.aimYaw);
        float pitch = Mth.lerp(partialTick, this.aimPitchO, this.aimPitch);
        Vec3 from = this.laserFrom(this.getPosition(partialTick), yaw);
        float charge = switch (this.shownPhase) {
            case NONE -> 0;
            case CHARGING -> Mth.clamp((this.phaseTicks + partialTick) / LASER_CHARGE_TICKS, 0, 1);
            case FIRING -> 1;
        };
        return new Laser(from, this.laserTo(from, yaw, pitch), (float) LASER_RADIUS * this.size(), charge, amount,
                this.tickCount + partialTick);
    }

    /**
     * Its laser as drawn: from the diamond to where it stops, its radius, how far it is charged (0 once it ends), and
     * how much of the beam there is, both from 0 to 1; the time, in ticks, for what flickers.
     */
    public record Laser(Vec3 from, Vec3 to, float radius, float charge, float beam, float time) {
    }

    // --- Effet Loupe ----------------------------------------------------------------------------------------------

    /** Where its ring is as it throws it over its head, and where it catches it. */
    public Vec3 ringInTheAir() {
        return this.position().add(0, RING_IN_THE_AIR * this.size(), 0);
    }

    /** Effet Loupe: throws its ring over its target, laughs as it burns him, then gets it back around its waist. */
    private static final class BurningGlass extends Behavior {
        private int ticks;
        // when its ring is back, -1 before
        private int caughtTick;
        @Nullable
        private BurningGlassEntity glass;

        @Override
        protected void start(DofusMobEntity entity) {
            super.start(entity);
            KickroachEntity boss = (KickroachEntity) entity;
            this.ticks = 0;
            this.caughtTick = -1;
            this.glass = null;
            boss.getNavigation().stop();
            ActionPoints.spend(boss, Spell.KICKROACH_BURNING_GLASS.actionPoints());
            boss.cooldown(Spell.KICKROACH_BURNING_GLASS, GLASS_COOLDOWN);
            boss.triggerAnim(ATTACK_CONTROLLER, GLASS_TRIGGER);
        }

        @Override
        protected void tick(DofusMobEntity entity) {
            super.tick(entity);
            KickroachEntity boss = (KickroachEntity) entity;
            this.ticks++;
            LivingEntity target = boss.aimedAt();
            if (target != null) {
                boss.setFacing(Mth.approachDegrees(boss.getYRot(), yawTowards(boss.position(), target.position()), GLASS_TURN));
            }
            if (this.ticks == GLASS_THROW_TICK) {
                playSound(boss, DofusSoundEventRegistry.KICKROACH_RING_THROW, 1f, 1f);
                if (target != null && boss.serverLevel() != null) {
                    this.glass = BurningGlassEntity.throwOver(boss.serverLevel(), boss, target);
                }
            }
            if (this.caughtTick >= 0) {
                if (this.ticks - this.caughtTick >= GLASS_END_TICKS) {
                    this.stop(boss);
                }
                return;
            }
            int thrown = this.ticks - GLASS_THROW_TICK;
            if (thrown > 0 && thrown % GLASS_LAUGH_TICKS == 10) {
                playSound(boss, DofusSoundEventRegistry.KICKROACH_LAUGH, 1f, 1f);
            }
            if (thrown > 6 && (this.glass == null || this.glass.isRemoved())) {
                this.caughtTick = this.ticks;
                boss.triggerAnim(ATTACK_CONTROLLER, GLASS_END_TRIGGER);
                playSound(boss, DofusSoundEventRegistry.KICKROACH_RING_CATCH, 1f, 1f);
            }
        }

        @Override
        protected void stop(DofusMobEntity entity) {
            super.stop(entity);
            ((KickroachEntity) entity).endSpell();
        }
    }

    /** The sunlight its ring gathered bursts into flames on a player: hurt, and burning for the next 2 turns. */
    public void burnInTheSun(Player player) {
        SpellDamage.Hit hit = SpellDamage.cast(this, player, Spell.KICKROACH_BURNING_GLASS,
                this.damageSources().source(BurningGlassEntity.DAMAGE, this));
        player.addEffect(Poisons.burn(this.rollValue(Spell.KICKROACH_SUNBURN, hit.critical())), this);
        this.engage(player);
    }

    // --- sounds and animations ------------------------------------------------------------------------------------

    @Override
    public void die(DamageSource source) {
        super.die(source);
        this.setLaserPhase(LaserPhase.NONE);
    }

    @Override
    protected SoundEvent getDyingSound() {
        return DofusSoundEventRegistry.KICKROACH_DEATH;
    }

    @Override
    protected void addTriggers(AnimationController<FieldPlantEntity> attackController) {
        // each starts as the one before ends: going from the pose at rest to its start, even for a tick, would show the
        // diamond at its back between the charge of its laser and the shot
        attackController.setTransitionTicks(0)
                .triggerableAnim(LASER_TRIGGER, RawAnimation.begin().thenPlay("animation.model.laser").thenLoop("animation.model.laser_charge"))
                .triggerableAnim(LASER_FIRE_TRIGGER, RawAnimation.begin().thenLoop("animation.model.laser_fire"))
                .triggerableAnim(LASER_END_TRIGGER, RawAnimation.begin().thenPlay("animation.model.laser_end"))
                .triggerableAnim(GLASS_TRIGGER, RawAnimation.begin().thenPlay("animation.model.glass").thenLoop("animation.model.glass_hold"))
                .triggerableAnim(GLASS_END_TRIGGER, RawAnimation.begin().thenPlay("animation.model.glass_end"));
    }
}
