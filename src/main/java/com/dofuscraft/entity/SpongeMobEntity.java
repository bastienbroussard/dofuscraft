package com.dofuscraft.entity;

import com.dofuscraft.entity.ai.Behavior;
import com.dofuscraft.entity.ai.EntityState;
import com.dofuscraft.entity.ai.brain.behavior.CastAtTargetBehavior;
import com.dofuscraft.entity.ai.brain.behavior.ChaseBehavior;
import com.dofuscraft.entity.ai.brain.behavior.WaitBehavior;
import com.dofuscraft.fight.Fights;
import com.dofuscraft.particle.ShockwaveParticleEffect;
import com.dofuscraft.registry.DofusEffectRegistry;
import com.dofuscraft.registry.DofusSoundEventRegistry;
import com.dofuscraft.spell.ActionPoints;
import com.dofuscraft.spell.Element;
import com.dofuscraft.spell.Spell;
import com.dofuscraft.spell.SpellDamage;
import com.geckolib.animation.AnimationController;
import com.geckolib.animation.RawAnimation;
import com.mojang.datafixers.util.Pair;
import net.minecraft.core.Holder;
import net.minecraft.core.particles.DustParticleOptions;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.BossEvent;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.effect.MobEffect;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.entity.EntitySelector;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.attributes.AttributeSupplier;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.Vec3;
import org.jetbrains.annotations.Nullable;

import java.util.ArrayList;
import java.util.List;

/**
 * Mob l'Éponge of Dofus 3 (monster 928), the boss of the snappers: a sponge with a bucket and a spade. It runs at its
 * target and slams its spade in front of it (Dégraissage: soapy water along a line, stealing life), shortens the
 * effects of the players around it (Rinçage) and heals itself and its allies (Régénération Spontanée).
 * <p>
 * Its own mechanic, Essorage (not in Dofus): every few turns of its fight it stops and soaks up water, swelling for a
 * few seconds, then wrings itself out, soapy foam flooding all around it. The players in the water are spared; the
 * others are hit hard and soaped, slower until they rinse it off in the water. Wrung out, it then stands there dry and
 * shrunk for a while, taking more damage: the time to hit it.
 * <p>
 * It springs out of the ground as it appears, shaking the water off itself (animation.model.spawn).
 */
public class SpongeMobEntity extends SnapperEntity {
    private static final List<MobGrade> GRADES = List.of(
            new MobGrade(20, 3300, 280, 6, 80, 80, 80, 80, 80, 14, 14, 14, 14, 14, -2, 0),
            new MobGrade(20, 4200, 320, 6, 80, 80, 80, 80, 80, 14, 14, 14, 14, 14, -2, 0),
            new MobGrade(20, 5000, 350, 6, 80, 80, 80, 80, 80, 14, 14, 14, 14, 14, -2, 0),
            new MobGrade(20, 5900, 380, 6, 80, 80, 80, 80, 80, 14, 14, 14, 14, 14, -2, 0),
            new MobGrade(20, 6720, 420, 6, 80, 80, 80, 80, 80, 14, 14, 14, 14, 14, -2, 0));
    public static final int MOVEMENT_POINTS = 3;

    private static final RawAnimation HEAL_ANIM = RawAnimation.begin().thenPlay("animation.model.heal");
    private static final RawAnimation SOAK_ANIM = RawAnimation.begin().thenPlay("animation.model.soak");
    private static final RawAnimation WRING_ANIM = RawAnimation.begin().thenPlay("animation.model.wring");
    private static final RawAnimation RECOVER_ANIM = RawAnimation.begin().thenPlay("animation.model.recover");
    private static final String HEAL_TRIGGER = "heal";
    private static final String SOAK_TRIGGER = "soak";
    private static final String WRING_TRIGGER = "wring";
    private static final String RECOVER_TRIGGER = "recover";

    private static final double CHASE_SPEED = 1;

    // Dégraissage, at a target that close (between their boxes): animation.model.attack (tools/models/sponge_mob.py)
    // slams the spade down at 0.5 s, on the server 2 ticks later; the water runs along a line that long in front of it
    private static final double DEGREASE_START_DISTANCE = 0.8;
    private static final int DEGREASE_TICKS = 24;
    private static final int DEGREASE_RELEASE_TICK = 12;
    private static final double DEGREASE_LENGTH = 8.5;
    private static final double DEGREASE_HALF_WIDTH = 0.7;
    // its spade hits the ground that far in front of it
    private static final double SPADE_REACH = 1.2;
    private static final int SOAP_COLOR = 0xF2F8FF;

    // Rinçage: animation.model.cast throws the water of its bucket at 0.8 s; every 4 turns, not in its first turn
    private static final int RINSE_TICKS = 32;
    private static final int RINSE_RELEASE_TICK = 18;
    private static final int RINSE_COOLDOWN_TICKS = 4 * Spell.TURN_TICKS;
    private static final int RINSE_SHORTENING_TICKS = 2 * Spell.TURN_TICKS;
    private static final int RINSE_COLOR = 0x7CD0F0;

    // Régénération Spontanée: animation.model.heal springs up at 0.7 s; every 5 turns (2 in Dofus: too strong, healing
    // its allies by a third of their health each time), for an ally (itself too) this hurt
    private static final int HEAL_TICKS = 26;
    private static final int HEAL_RELEASE_TICK = 16;
    private static final int HEAL_COOLDOWN_TICKS = 5 * Spell.TURN_TICKS;
    private static final float HURT_ALLY_HEALTH = 0.8f;

    // Essorage: the first one 2 turns into its fight, then 4 turns after the last one; it soaks up water for 3 seconds
    // (animation.model.soak), wrings itself out (animation.model.wring, the water bursting out at 0.2 s), then stays wrung
    // out for 5 seconds, taking more damage, and puffs up again (animation.model.recover, 0.6 s)
    private static final int FIRST_WRING_DELAY_TICKS = 2 * Spell.TURN_TICKS;
    private static final int WRING_COOLDOWN_TICKS = 4 * Spell.TURN_TICKS;
    private static final int SOAK_TICKS = 60;
    private static final int WRING_RELEASE_TICKS = 6;
    private static final int DRY_TICKS = 100;
    private static final int RECOVER_TICKS = 12;
    public static final double WRING_RADIUS = 16;
    // the soap stays on the players hit for 2 turns, if they don't rinse it off in the water first
    private static final int SOAPED_TICKS = 2 * Spell.TURN_TICKS;
    private static final float DRY_DAMAGE_FACTOR = 1.5f;

    // its entrance (animation.model.spawn, 2.4 s): it springs out of the ground at 0.35 s, shakes the water off itself
    // at 0.9 s, and shows off its bucket and its spade at 1.7 s
    private static final int ENTER_TICKS = 50;

    // a new fight when it has not chosen what to do for that long
    private static final int NEW_FIGHT_TICKS = 2 * Spell.TURN_TICKS;

    // in game time: when its Rinçage, its Régénération and its Essorage are ready again, and when it last chose what to
    // do (0 before its first fight)
    private long nextRinseTime;
    private long nextHealTime;
    private long nextWringTime;
    private long lastChoiceTime;
    // swollen or wrung out by its Essorage: its animation holds that pose until it puffs up again
    private boolean outOfShape;

    public SpongeMobEntity(EntityType<? extends SpongeMobEntity> entityType, Level world) {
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
    public BossEvent.BossBarColor getBossBarColor() {
        return BossEvent.BossBarColor.YELLOW;
    }

    @Override
    protected void initBrain() {
        CastAtTargetBehavior degrease = new CastAtTargetBehavior(DEGREASE_TICKS, DEGREASE_RELEASE_TICK, Spell.SPONGE_MOB_DEGREASING,
                (entity, target) -> ((SpongeMobEntity) entity).degrease());
        degrease.onStart(entity -> {
            ((SpongeMobEntity) entity).triggerAnim(ATTACK_CONTROLLER, ATTACK_TRIGGER);
            playSound(entity, DofusSoundEventRegistry.SPONGE_MOB_ATTACK, 1f, 1f);
            entity.setDelayedEvent(6, () -> playSound(entity, DofusSoundEventRegistry.SPONGE_MOB_ATTACK_VOICE, 0.9f, 1f));
        }).onStop(SnapperEntity::backToTarget);

        CastAtTargetBehavior rinse = new CastAtTargetBehavior(RINSE_TICKS, RINSE_RELEASE_TICK, Spell.SPONGE_MOB_RINSE,
                (entity, target) -> ((SpongeMobEntity) entity).rinse());
        rinse.onStart(entity -> {
            SpongeMobEntity sponge = (SpongeMobEntity) entity;
            sponge.nextRinseTime = sponge.level().getGameTime() + RINSE_COOLDOWN_TICKS;
            sponge.triggerAnim(ATTACK_CONTROLLER, CAST_TRIGGER);
            playSound(entity, DofusSoundEventRegistry.SPONGE_MOB_CAST, 1f, 1f);
        }).onStop(SnapperEntity::backToTarget);

        CastAtTargetBehavior regeneration = new CastAtTargetBehavior(HEAL_TICKS, HEAL_RELEASE_TICK, Spell.SPONGE_MOB_REGENERATION,
                (entity, target) -> ((SpongeMobEntity) entity).regenerate());
        regeneration.onStart(entity -> {
            SpongeMobEntity sponge = (SpongeMobEntity) entity;
            sponge.nextHealTime = sponge.level().getGameTime() + HEAL_COOLDOWN_TICKS;
            sponge.triggerAnim(ATTACK_CONTROLLER, HEAL_TRIGGER);
            playSound(entity, DofusSoundEventRegistry.SPONGE_MOB_HEAL, 1f, 1f);
            entity.setDelayedEvent(13, () -> playSound(entity, DofusSoundEventRegistry.SPONGE_MOB_ATTACK_VOICE, 0.9f, 1.1f));
        }).onStop(SnapperEntity::backToTarget);

        this.brain.setBehaviors(
                lookForTarget(),
                Pair.of(EntityState.ENTERING, new WaitBehavior(ENTER_TICKS)
                        .onStart(entity -> ((SpongeMobEntity) entity).enter())
                        .onStop(SnapperEntity::backToTarget)),
                Pair.of(EntityState.APPROACHING, new ChaseBehavior()
                        .speed(CHASE_SPEED)
                        .reach(DEGREASE_START_DISTANCE)
                        .until((entity, target) -> choose(entity, target) != null)
                        .onStop(entity -> act(entity, SpongeMobEntity::choose))),
                Pair.of(EntityState.ATTACKING, degrease),
                Pair.of(EntityState.CASTING, rinse),
                Pair.of(EntityState.HEALING, regeneration),
                Pair.of(EntityState.SOAKING, new SoakBehavior()),
                Pair.of(EntityState.DRIED, new DriedBehavior())
        );
    }

    @Override
    protected EntityState spawnState() {
        return EntityState.ENTERING;
    }

    /**
     * Its entrance (animation.model.spawn): it springs out of the ground in a splash, shakes the water off itself, and
     * cries out, showing off its bucket and its spade.
     */
    private void enter() {
        if (!(this.level() instanceof ServerLevel world)) {
            return;
        }
        world.playSound(null, this.getX(), this.getY(), this.getZ(), SoundEvents.BUBBLE_COLUMN_UPWARDS_INSIDE, SoundSource.HOSTILE, 1f, 1f);
        world.sendParticles(ParticleTypes.BUBBLE_POP, this.getX(), this.getY() + 0.2, this.getZ(), 20, 0.5, 0.1, 0.5, 0.05);
        this.setDelayedEvent(9, () -> {
            playSound(this, DofusSoundEventRegistry.SPONGE_MOB_HEAL, 1f, 1f);
            world.playSound(null, this.getX(), this.getY(), this.getZ(), SoundEvents.PLAYER_SPLASH, SoundSource.HOSTILE, 1f, 1.2f);
            world.sendParticles(ParticleTypes.SPLASH, this.getX(), this.getY() + 0.3, this.getZ(), 40, 0.6, 0.2, 0.6, 0.2);
        });
        this.setDelayedEvent(20, () -> {
            playSound(this, DofusSoundEventRegistry.SPONGE_MOB_CAST, 0.8f, 1.2f);
            world.sendParticles(ParticleTypes.SPLASH, this.getX(), this.getY() + 1.2, this.getZ(), 60, 1.2, 0.5, 1.2, 0.3);
            world.sendParticles(ParticleTypes.FALLING_WATER, this.getX(), this.getY() + 1.6, this.getZ(), 20, 0.8, 0.4, 0.8, 0);
        });
        this.setDelayedEvent(36, () -> playSound(this, DofusSoundEventRegistry.SPONGE_MOB_ATTACK_VOICE, 1.5f, 0.9f));
    }

    /**
     * Its Essorage when it comes; its Régénération for a hurt ally; its Rinçage for players around it with effects to
     * shorten; its Dégraissage once close to its target.
     */
    @Nullable
    private static EntityState choose(DofusMobEntity entity, LivingEntity target) {
        SpongeMobEntity sponge = (SpongeMobEntity) entity;
        long now = sponge.level().getGameTime();
        if (sponge.lastChoiceTime == 0 || now - sponge.lastChoiceTime > NEW_FIGHT_TICKS) {
            // a fight starts: its Essorage in 2 turns, its Rinçage not in its first turn
            sponge.nextWringTime = now + FIRST_WRING_DELAY_TICKS;
            sponge.nextRinseTime = now + Spell.TURN_TICKS;
        }
        sponge.lastChoiceTime = now;
        if (now >= sponge.nextWringTime) {
            return EntityState.SOAKING;
        }
        if (now >= sponge.nextHealTime && ActionPoints.canAfford(entity, Spell.SPONGE_MOB_REGENERATION.actionPoints())
                && sponge.hasHurtAllyAround()) {
            return EntityState.HEALING;
        }
        if (now >= sponge.nextRinseTime && ActionPoints.canAfford(entity, Spell.SPONGE_MOB_RINSE.actionPoints())
                && sponge.playersAround(ZONE_RADIUS).stream().anyMatch(SpongeMobEntity::hasEffectsToShorten)) {
            return EntityState.CASTING;
        }
        if (ChaseBehavior.gap(entity, target) <= DEGREASE_START_DISTANCE
                && ActionPoints.canAfford(entity, Spell.SPONGE_MOB_DEGREASING.actionPoints())) {
            return EntityState.ATTACKING;
        }
        return null;
    }

    private boolean hasHurtAllyAround() {
        return this.alliesAround(ZONE_RADIUS).stream().anyMatch(ally -> ally.getHealth() < ally.getMaxHealth() * HURT_ALLY_HEALTH);
    }

    private static boolean hasEffectsToShorten(Player player) {
        return player.getActiveEffects().stream().anyMatch(SpongeMobEntity::canShorten);
    }

    /** Its Rinçage shortens the effects with an end, but its own soap: only the water rinses it off. */
    private static boolean canShorten(MobEffectInstance effect) {
        return !effect.isInfiniteDuration() && !effect.is(DofusEffectRegistry.SOAPED);
    }

    // --- its spells -------------------------------------------------------------------------------------------------

    /** The direction it faces, on the ground. */
    private Vec3 facing() {
        return Vec3.directionFromRotation(0, this.getYRot());
    }

    /**
     * Dégraissage: its spade slammed on the ground in front of it, soapy water running along a line from there. The
     * players on it are hit, and it heals by half of the damage they took.
     */
    private void degrease() {
        if (!(this.level() instanceof ServerLevel world)) {
            return;
        }
        Vec3 along = this.facing(), across = new Vec3(-along.z, 0, along.x);
        Vec3 impact = this.position().add(along.scale(SPADE_REACH));
        world.playSound(null, impact.x, impact.y, impact.z, SoundEvents.PLAYER_SPLASH_HIGH_SPEED, SoundSource.HOSTILE, 0.8f, 1.2f);
        world.sendParticles(new ShockwaveParticleEffect(1.5f, 0.5f, 8, 0.1f, 1, 0), impact.x, impact.y + 0.1, impact.z, 1, 0, 0, 0, 0);
        DustParticleOptions soap = new DustParticleOptions(SOAP_COLOR, 1.2f);
        for (double d = SPADE_REACH; d <= DEGREASE_LENGTH; d += 0.5) {
            Vec3 at = this.position().add(along.scale(d));
            world.sendParticles(ParticleTypes.SPLASH, at.x, at.y + 0.1, at.z, 6, 0.2, 0.05, 0.2, 0.1);
            world.sendParticles(ParticleTypes.BUBBLE_POP, at.x, at.y + 0.2, at.z, 2, 0.2, 0.1, 0.2, 0.02);
            world.sendParticles(soap, at.x, at.y + 0.15, at.z, 2, 0.25, 0.05, 0.25, 0);
        }
        int stolen = 0;
        for (Player player : this.playersAround(DEGREASE_LENGTH + 1)) {
            Vec3 offset = player.position().subtract(this.position());
            double margin = player.getBbWidth() / 2;
            double distance = offset.dot(along);
            if (distance >= 0 && distance <= DEGREASE_LENGTH + margin && Math.abs(offset.dot(across)) <= DEGREASE_HALF_WIDTH + margin
                    && offset.y > -1 && offset.y < 2.5) {
                stolen += SpellDamage.cast(this, player, Spell.SPONGE_MOB_DEGREASING, this.damageSources().mobAttack(this)).damage();
                if (player instanceof ServerPlayer serverPlayer) {
                    Fights.engage(this, serverPlayer);
                }
            }
        }
        if (stolen > 0) {
            this.heal(stolen / 2f);
            world.sendParticles(ParticleTypes.HEART, this.getX(), this.getY() + this.getBbHeight() + 0.3, this.getZ(), 2, 0.3, 0.1, 0.3, 0);
        }
    }

    /** Rinçage: the effects of the players around it 2 turns shorter, the ones ending then gone. */
    private void rinse() {
        if (!(this.level() instanceof ServerLevel world)) {
            return;
        }
        for (Player player : this.playersAround(ZONE_RADIUS)) {
            for (MobEffectInstance effect : new ArrayList<>(player.getActiveEffects())) {
                if (!canShorten(effect)) {
                    continue;
                }
                Holder<MobEffect> type = effect.getEffect();
                int left = effect.getDuration() - RINSE_SHORTENING_TICKS;
                player.removeEffect(type);
                if (left > 0) {
                    player.addEffect(new MobEffectInstance(type, left, effect.getAmplifier(), effect.isAmbient(), effect.isVisible(),
                            effect.showIcon()), this);
                }
            }
            world.sendParticles(ParticleTypes.SPLASH, player.getX(), player.getY() + 1, player.getZ(), 30, 0.3, 0.5, 0.3, 0.2);
            if (player instanceof ServerPlayer serverPlayer) {
                Fights.engage(this, serverPlayer);
            }
        }
        this.showZone(world, RINSE_COLOR, ParticleTypes.SPLASH);
        world.playSound(null, this.getX(), this.getY(), this.getZ(), SoundEvents.PLAYER_SPLASH, SoundSource.HOSTILE, 1f, 1f);
    }

    /** Régénération Spontanée: its allies around it healed, itself included, by the values of the spell with its Intelligence. */
    private void regenerate() {
        if (!(this.level() instanceof ServerLevel world)) {
            return;
        }
        boolean critical = this.rollCritical(Spell.SPONGE_MOB_REGENERATION);
        Spell.Rank rank = Spell.SPONGE_MOB_REGENERATION.ranks().getFirst();
        for (DofusMobEntity ally : this.alliesAround(ZONE_RADIUS)) {
            if (ally.getHealth() >= ally.getMaxHealth()) {
                continue;
            }
            int base = critical
                    ? this.random.nextIntBetweenInclusive(rank.minCriticalDamage(), rank.maxCriticalDamage())
                    : this.random.nextIntBetweenInclusive(rank.minDamage(), rank.maxDamage());
            ally.heal(SpellDamage.damage(this, Element.FIRE, base, critical));
            world.sendParticles(ParticleTypes.HEART, ally.getX(), ally.getY() + ally.getBbHeight() + 0.3, ally.getZ(), 4, 0.3, 0.1, 0.3, 0);
            world.sendParticles(ParticleTypes.FALLING_WATER, ally.getX(), ally.getY() + ally.getBbHeight(), ally.getZ(), 12, 0.3, 0.2, 0.3, 0);
        }
    }

    // --- Essorage ---------------------------------------------------------------------------------------------------

    /** Soaks up water for a few seconds, swelling, the players warned; then wrings itself out (see {@link #wringOut}). */
    private static final class SoakBehavior extends Behavior {
        private int ticks;

        @Override
        protected void start(DofusMobEntity entity) {
            super.start(entity);
            this.ticks = 0;
            entity.getNavigation().stop();
            SpongeMobEntity sponge = (SpongeMobEntity) entity;
            sponge.triggerAnim(ATTACK_CONTROLLER, SOAK_TRIGGER);
            sponge.outOfShape = true;
            sponge.soakStarted();
        }

        @Override
        protected void tick(DofusMobEntity entity) {
            super.tick(entity);
            this.ticks++;
            SpongeMobEntity sponge = (SpongeMobEntity) entity;
            if (this.ticks < SOAK_TICKS) {
                sponge.soaking(this.ticks);
            } else if (this.ticks == SOAK_TICKS) {
                sponge.triggerAnim(ATTACK_CONTROLLER, WRING_TRIGGER);
                playSound(entity, DofusSoundEventRegistry.SPONGE_MOB_ATTACK_VOICE, 1f, 0.8f);
            } else if (this.ticks == SOAK_TICKS + WRING_RELEASE_TICKS) {
                sponge.wringOut();
                sponge.nextWringTime = sponge.level().getGameTime() + WRING_COOLDOWN_TICKS;
                setState(entity, EntityState.DRIED);
            }
        }
    }

    /** Wrung out: it stands there dry and shrunk, taking more damage, then puffs up again and goes back to its target. */
    private static final class DriedBehavior extends Behavior {
        private int ticks;

        @Override
        protected void start(DofusMobEntity entity) {
            super.start(entity);
            this.ticks = 0;
            entity.getNavigation().stop();
        }

        @Override
        protected void tick(DofusMobEntity entity) {
            super.tick(entity);
            this.ticks++;
            SpongeMobEntity sponge = (SpongeMobEntity) entity;
            if (this.ticks % 10 == 0 && sponge.level() instanceof ServerLevel world) {
                // dry crumbs falling off it
                world.sendParticles(new DustParticleOptions(0xC9A92A, 1f), sponge.getX(), sponge.getY() + 0.8, sponge.getZ(), 4,
                        0.3, 0.3, 0.3, 0);
            }
            if (this.ticks == DRY_TICKS) {
                sponge.triggerAnim(ATTACK_CONTROLLER, RECOVER_TRIGGER);
                sponge.outOfShape = false;
            }
            if (this.ticks >= DRY_TICKS + RECOVER_TICKS) {
                backToTarget(entity);
            }
        }
    }

    /** Its Essorage begins: a cry, the water starting to rise into it. */
    private void soakStarted() {
        if (!(this.level() instanceof ServerLevel world)) {
            return;
        }
        playSound(this, DofusSoundEventRegistry.SPONGE_MOB_ATTACK_VOICE, 1f, 1.2f);
        world.playSound(null, this.getX(), this.getY(), this.getZ(), SoundEvents.BUCKET_FILL, SoundSource.HOSTILE, 1.2f, 0.7f);
    }

    /**
     * Soaking: water drawn into it from all around, up to the edge of its Essorage, marked on the ground; gurgling,
     * louder as it ends.
     */
    private void soaking(int ticks) {
        if (!(this.level() instanceof ServerLevel world)) {
            return;
        }
        if (ticks % 4 == 0) {
            // drops flying to it from the edge
            for (int k = 0; k < 12; k++) {
                double angle = this.random.nextDouble() * Math.PI * 2;
                double distance = 2 + this.random.nextDouble() * (WRING_RADIUS - 2);
                Vec3 from = this.position().add(Math.cos(angle) * distance, 0.2, Math.sin(angle) * distance);
                Vec3 to = this.position().add(0, 1, 0).subtract(from).scale(0.08);
                world.sendParticles(ParticleTypes.SPLASH, from.x, from.y, from.z, 0, to.x, to.y + 0.3, to.z, 1);
            }
            world.sendParticles(ParticleTypes.FALLING_WATER, this.getX(), this.getY() + this.getBbHeight(), this.getZ(), 6,
                    0.4, 0.3, 0.4, 0);
        }
        if (ticks % 10 == 0) {
            // the edge of its Essorage
            DustParticleOptions foam = new DustParticleOptions(SOAP_COLOR, 2f);
            for (int k = 0; k < 64; k++) {
                double angle = Math.PI * 2 * k / 64;
                world.sendParticles(foam, this.getX() + Math.cos(angle) * WRING_RADIUS, this.getY() + 0.2,
                        this.getZ() + Math.sin(angle) * WRING_RADIUS, 1, 0.1, 0.05, 0.1, 0);
            }
        }
        if (ticks % 15 == 0) {
            world.playSound(null, this.getX(), this.getY(), this.getZ(), SoundEvents.BUBBLE_COLUMN_UPWARDS_INSIDE, SoundSource.HOSTILE,
                    0.6f + ticks / (float) SOAK_TICKS, 0.8f + 0.4f * ticks / SOAK_TICKS);
        }
    }

    /**
     * Essorage: soapy foam bursting out of it all around. The players within its reach but in the water are hit and
     * soaped; the ones in the water are spared.
     */
    private void wringOut() {
        if (!(this.level() instanceof ServerLevel world)) {
            return;
        }
        world.playSound(null, this.getX(), this.getY(), this.getZ(), SoundEvents.PLAYER_SPLASH_HIGH_SPEED, SoundSource.HOSTILE, 2f, 0.7f);
        world.playSound(null, this.getX(), this.getY(), this.getZ(), SoundEvents.GENERIC_SPLASH, SoundSource.HOSTILE, 2f, 0.6f);
        world.sendParticles(new ShockwaveParticleEffect((float) WRING_RADIUS, 1f, 16, 0.5f, 2, 5), this.getX(), this.getY() + 0.2,
                this.getZ(), 1, 0, 0, 0, 0);
        DustParticleOptions foam = new DustParticleOptions(SOAP_COLOR, 1.5f);
        for (int k = 0; k < 160; k++) {
            double angle = Math.PI * 2 * k / 160;
            Vec3 out = new Vec3(Math.cos(angle), 0, Math.sin(angle));
            Vec3 from = this.position().add(out.scale(0.6)).add(0, 0.8, 0);
            // spray flying out, some all the way
            world.sendParticles(ParticleTypes.SPLASH, from.x, from.y, from.z, 0, out.x, 0.4, out.z, 1.2);
            double distance = 1 + this.random.nextDouble() * (WRING_RADIUS - 1);
            world.sendParticles(foam, this.getX() + out.x * distance, this.getY() + 0.3, this.getZ() + out.z * distance, 2,
                    0.3, 0.1, 0.3, 0);
        }
        world.sendParticles(ParticleTypes.CLOUD, this.getX(), this.getY() + 1, this.getZ(), 30, 1, 0.6, 1, 0.15);

        for (Player player : this.level().getEntitiesOfClass(Player.class, this.getBoundingBox().inflate(WRING_RADIUS),
                player -> player.isAlive() && EntitySelector.NO_CREATIVE_OR_SPECTATOR.test(player)
                        && player.distanceTo(this) <= WRING_RADIUS)) {
            if (player.isInWater()) {
                continue;
            }
            SpellDamage.cast(this, player, Spell.SPONGE_MOB_WRING_OUT, this.damageSources().mobAttack(this));
            player.addEffect(new MobEffectInstance(DofusEffectRegistry.SOAPED, SOAPED_TICKS, 0), this);
            world.sendParticles(foam, player.getX(), player.getY() + 1, player.getZ(), 20, 0.3, 0.5, 0.3, 0);
            if (player instanceof ServerPlayer serverPlayer) {
                Fights.engage(this, serverPlayer);
            }
        }
    }

    @Override
    public void tick() {
        super.tick();
        EntityState state = this.entityData.get(STATE);
        if (this.outOfShape && state != EntityState.SOAKING && state != EntityState.DRIED && !this.level().isClientSide()) {
            // its Essorage cut short, e.g. its fight over: it puffs up again
            this.triggerAnim(ATTACK_CONTROLLER, RECOVER_TRIGGER);
            this.outOfShape = false;
        }
    }

    /** Whether it is wrung out now, dry: it takes more damage. */
    public boolean isDried() {
        return this.entityData.get(STATE) == EntityState.DRIED;
    }

    @Override
    public boolean hurtServer(ServerLevel world, DamageSource source, float amount) {
        return super.hurtServer(world, source, this.isDried() ? amount * DRY_DAMAGE_FACTOR : amount);
    }

    // --- sounds and animations --------------------------------------------------------------------------------------

    @Override
    protected SoundEvent getStepSound(boolean running) {
        return DofusSoundEventRegistry.SPONGE_MOB_STEP;
    }

    @Override
    protected int getStepSoundGap(boolean running) {
        // squishy steps of about a second: one per stride
        return running ? 7 : 10;
    }

    @Override
    protected SoundEvent getHurtSound(DamageSource source) {
        return DofusSoundEventRegistry.SPONGE_MOB_HURT;
    }

    @Override
    protected void playHurtSound(DamageSource source) {
        super.playHurtSound(source);
        this.makeSound(DofusSoundEventRegistry.SPONGE_MOB_HURT_VOICE);
    }

    @Override
    protected SoundEvent getDeathSound() {
        return DofusSoundEventRegistry.SPONGE_MOB_DEATH;
    }

    @Override
    protected void addTriggers(AnimationController<SnapperEntity> attackController) {
        attackController.triggerableAnim(HEAL_TRIGGER, HEAL_ANIM)
                .triggerableAnim(SOAK_TRIGGER, SOAK_ANIM)
                .triggerableAnim(WRING_TRIGGER, WRING_ANIM)
                .triggerableAnim(RECOVER_TRIGGER, RECOVER_ANIM);
    }
}
