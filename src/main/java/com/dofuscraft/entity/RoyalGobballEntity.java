package com.dofuscraft.entity;

import com.dofuscraft.Characteristic;
import com.dofuscraft.entity.ai.EntityState;
import com.dofuscraft.entity.ai.MemoryCell;
import com.dofuscraft.entity.ai.brain.behavior.ChargeBehavior;
import com.dofuscraft.entity.ai.brain.behavior.FindTargetBehavior;
import com.dofuscraft.entity.ai.brain.behavior.PrepareChargeBehavior;
import com.dofuscraft.entity.ai.brain.behavior.RockThrowBehavior;
import com.dofuscraft.entity.ai.brain.behavior.StompBehavior;
import com.dofuscraft.entity.ai.brain.behavior.StrafeBehavior;
import com.dofuscraft.entity.ai.brain.behavior.WaitBehavior;
import com.dofuscraft.particle.ShockwaveParticleEffect;
import com.dofuscraft.particle.SnowstormParticleEffect;
import com.dofuscraft.registry.DofusSoundEventRegistry;
import com.dofuscraft.spell.ActionPoints;
import com.dofuscraft.spell.Spell;
import com.geckolib.animatable.GeoEntity;
import com.geckolib.animatable.instance.AnimatableInstanceCache;
import com.geckolib.animatable.manager.AnimatableManager;
import com.geckolib.animation.AnimationController;
import com.geckolib.animation.RawAnimation;
import com.geckolib.util.GeckoLibUtil;
import com.mojang.datafixers.util.Pair;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.BossEvent;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.attributes.AttributeSupplier;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.Vec3;

import java.util.List;

public class RoyalGobballEntity extends DofusMobEntity implements GeoEntity {
    private static final RawAnimation IDLE_ANIM = RawAnimation.begin().thenLoop("animation.model.idle");
    private static final RawAnimation WALK_ANIM = RawAnimation.begin().thenLoop("animation.model.walk");
    private static final RawAnimation ROAR_ANIM = RawAnimation.begin().thenPlay("animation.model.roar");
    private static final RawAnimation CHARGE_WINDUP_ANIM = RawAnimation.begin().thenPlayAndHold("animation.model.charge_windup");
    private static final RawAnimation RAM_ANIM = RawAnimation.begin().thenLoop("animation.model.ram");
    private static final RawAnimation BUMP_ANIM = RawAnimation.begin().thenPlay("animation.model.bump");
    private static final RawAnimation ROCK_THROW_ANIM = RawAnimation.begin().thenPlay("animation.model.rock_throw");
    private static final RawAnimation STOMP_ANIM = RawAnimation.begin().thenPlay("animation.model.stomp");
    // blends one animation into the next, e.g. from the lowered head of the windup to the ram
    private static final int ANIMATION_TRANSITION_TICKS = 2;

    /**
     * The royal gobball of Dofus 3 (monster 147): level 30, 7 action points for its attacks (see Spell: they are made
     * up), and resisting all the elements, Neutral the most.
     */
    private static final List<MobGrade> GRADES = List.of(
            new MobGrade(30, 8600, 610, 7, 120, 120, 120, 120, 120, 35, 20, 20, 25, 5, 7, 15),
            new MobGrade(30, 10000, 690, 7, 120, 120, 120, 120, 120, 35, 20, 20, 25, 5, 7, 15),
            new MobGrade(30, 12000, 760, 7, 120, 120, 120, 120, 120, 35, 20, 20, 25, 5, 7, 15),
            new MobGrade(30, 15000, 830, 7, 120, 120, 120, 120, 120, 35, 20, 20, 25, 5, 7, 15),
            new MobGrade(30, 17280, 900, 7, 120, 120, 120, 120, 120, 35, 20, 20, 25, 5, 7, 15));

    // animation.model.charge_windup lasts 1.25s: the head lowers, then the time to take cover
    private static final int WINDUP_TICKS = 25;
    // twice as fast as a sprinting player, and turning fast enough to catch one running sideways
    private static final double CHARGE_SPEED = 0.5;
    private static final float CHARGE_TURN_RATE = 6;
    private static final int CHARGE_MAX_TICKS = 80;
    private static final double CHARGE_KNOCKBACK = 1.1;
    private static final double CHARGE_KNOCKBACK_UP = 0.45;
    // dazed after running into something, animation.model.bump lasts 1.2s
    private static final int STUN_TICKS = 24;
    // after a charge it steps a little sideways relative to its target, never towards it, then prepares the next one
    // right away: it only stands still to lower its head and when dazed. Hiding behind the same statue is not enough.
    // about 1 block per second, animation.model.walk being made for it: a sixth of its running speed, 6 blocks per
    // second with its 5 movement points (see MovementPoints#gait). Its charges don't depend on them
    private static final int MOVEMENT_POINTS = 5;
    private static final double STRAFE_SPEED = 1.0 / 6;
    private static final double MIN_STRAFE_DISTANCE = 1.5;
    private static final double MAX_STRAFE_DISTANCE = 3;
    private static final int MAX_STRAFE_TICKS = 60;
    // a sound of Minecraft: the goat ramming into something, lower for a big beast
    private static final float BUMP_IMPACT_PITCH = 0.75f;

    // sometimes, instead of charging, it digs the ground with its horns and throws what comes out, more often when
    // its target hides from it, never when it is close (CLOSE_DISTANCE)
    private static final double ROCK_THROW_CHANCE = 0.35;
    private static final double ROCK_THROW_CHANCE_HIDDEN = 0.6;
    // animation.model.rock_throw: the horns dig from 0.7s to 0.9s, the head flings the rock up at 0.92s, the sound
    // starts at 0.5s; on the server 2 ticks later, the time for the clients to start the animation
    private static final int ROCK_THROW_TICKS = 44;
    private static final int ROCK_DIG_FROM_TICK = 16;
    private static final int ROCK_DIG_TO_TICK = 20;
    private static final int ROCK_RELEASE_TICK = 21;
    private static final int ROCK_SOUND_TICK = 12;
    // where the rock leaves from, in blocks in front of its feet and above the ground (the flicked head)
    private static final double ROCK_RELEASE_DISTANCE = 1.5;
    private static final double ROCK_RELEASE_HEIGHT = 1.3;

    // the stomp keeps players from staying close to it: it rears up and slams the ground, hurting what is around it,
    // and a shockwave runs along the ground across the arena, to jump over. Mostly used close, sometimes from afar,
    // and sometimes right away when hit by a player next to it while it steps aside
    private static final double STOMP_CHANCE_CLOSE = 0.65;
    private static final double STOMP_CHANCE_FAR = 0.15;
    private static final double STOMP_WHEN_HIT_CHANCE = 0.5;
    private static final double CLOSE_DISTANCE = 5;
    // animation.model.stomp: slams the ground at 1.25s, the sound starts at 0.83s; on the server 2 ticks later
    private static final int STOMP_TICKS = 42;
    private static final int STOMP_IMPACT_TICK = 27;
    private static final int STOMP_SOUND_TICK = 19;
    private static final double STOMP_RADIUS = 4.5;
    private static final double STOMP_KNOCKBACK = 1;
    private static final double STOMP_KNOCKBACK_UP = 0.5;
    // blocks per tick: about 2s to cross the arena
    private static final float WAVE_SPEED = 0.45f;
    private static final float WAVE_MAX_RADIUS = 20;
    private static final double WAVE_KNOCKBACK = 0.4;
    private static final double WAVE_KNOCKBACK_UP = 0.4;
    private static final ShockwaveParticleEffect STOMP_SHOCKWAVE = new ShockwaveParticleEffect((float) STOMP_RADIUS, 1f, 10, 1f, 2, 3);

    // its entrance as it appears (see spawnState): animation.model.roar lasts 3s, its "roar" sound keyframe is at 0.5417s
    private static final int ROAR_TICKS = 60;
    private static final int ROAR_SOUND_TICK = 11;

    // entity statuses telling the clients to play the visuals, above the vanilla ones (0 to 63)
    private static final byte ROAR_STATUS = 100;
    private static final byte BUMP_STATUS = 101;
    private static final byte HIT_STATUS = 102;
    private static final byte STOMP_STATUS = 103;
    // 3 rings of air reaching 7 blocks over the ~2s of the roar sound, and a strong shake nearby
    private static final ShockwaveParticleEffect ROAR_SHOCKWAVE = new ShockwaveParticleEffect(7f, 1f, 22, 0.8f, 4, 3);
    private static final String ROAR_DUST_EFFECT = "royal_gobball_roar_dust";
    // points of the model, in blocks forward and up from the feet, printed by tools/models/royal_gobball.py:
    // to update if the model or its animations change.
    // the mouth while the rings start (0.54s to 1s of animation.model.roar, reared up)
    private static final double MOUTH_DISTANCE = 1.25;
    private static final double MOUTH_HEIGHT = 2.35;
    // the front of the head, and above the crown while dazed (animation.model.bump)
    private static final double FACE_DISTANCE = 1.4;
    private static final double FACE_HEIGHT = 1.2;
    private static final double HEAD_DISTANCE = 1.1;
    private static final double DIZZY_HEIGHT = 2.6;
    // running into a wall: a short ring and a shake, dust, and stars above its head while it is dazed
    private static final ShockwaveParticleEffect BUMP_SHOCKWAVE = new ShockwaveParticleEffect(3f, 0.6f, 12, 0.7f, 1, 0);
    private static final String BUMP_DUST_EFFECT = "royal_gobball_bump_dust";
    private static final String DIZZY_EFFECT = "royal_gobball_dizzy";
    // hitting a player
    private static final ShockwaveParticleEffect HIT_SHOCKWAVE = new ShockwaveParticleEffect(2.5f, 0.5f, 10, 0.6f, 1, 0);

    private final AnimatableInstanceCache geoCache = GeckoLibUtil.createInstanceCache(this);

    public RoyalGobballEntity(EntityType<RoyalGobballEntity> entityType, Level world) {
        super(entityType, world);
    }

    public static AttributeSupplier.Builder createRoyalGobballAttributes() {
        return createDofusMobAttributes()
                .add(Attributes.MAX_HEALTH, GRADES.getFirst().health())
                .add(Characteristic.MOVEMENT_POINTS.getAttribute(), MOVEMENT_POINTS);
    }

    @Override
    protected List<MobGrade> getGrades() {
        return GRADES;
    }

    @Override
    public BossEvent.BossBarColor getBossBarColor() {
        return BossEvent.BossBarColor.WHITE;
    }

    @Override
    protected void initBrain() {
        this.brain.setBehaviors(
                // peaceful: it fights the players who hit it or a mob around it, until they lose it (see Fights)
                Pair.of(EntityState.IDLING, new FindTargetBehavior()
                        .onStop(entity -> setState(entity, nextAttack(entity)))),
                Pair.of(EntityState.PREPARING_CHARGE, new PrepareChargeBehavior(WINDUP_TICKS)
                        .onStart(entity -> ActionPoints.spend(entity, Spell.ROYAL_GOBBALL_CHARGE.actionPoints()))
                        .onStop(entity -> setState(entity, entity.getValidAttackTarget() != null
                                ? EntityState.CHARGING : EntityState.IDLING))),
                Pair.of(EntityState.CHARGING, new ChargeBehavior()
                        .speed(CHARGE_SPEED)
                        .turnRate(CHARGE_TURN_RATE)
                        .maxDuration(CHARGE_MAX_TICKS)
                        .spell(Spell.ROYAL_GOBBALL_CHARGE)
                        .knockback(CHARGE_KNOCKBACK, CHARGE_KNOCKBACK_UP)
                        .onHit((entity, victim) -> {
                            playSound(entity, DofusSoundEventRegistry.ROYAL_GOBBALL_CHARGE_HIT, 1.5f);
                            entity.level().broadcastEntityEvent(entity, HIT_STATUS);
                        })
                        .onBump(entity -> {
                            // the impact, and the gobball crying out in pain
                            playSound(entity, SoundEvents.GOAT_RAM_IMPACT, 2f, BUMP_IMPACT_PITCH);
                            playSound(entity, DofusSoundEventRegistry.ROYAL_GOBBALL_HURT, 1.5f);
                            entity.level().broadcastEntityEvent(entity, BUMP_STATUS);
                            setState(entity, EntityState.STUNNED);
                        })
                        .onStart(entity -> playSound(entity, DofusSoundEventRegistry.ROYAL_GOBBALL_CHARGE, 2f))
                        .onStop(entity -> setState(entity, EntityState.STRAFING))),
                Pair.of(EntityState.STUNNED, new WaitBehavior(STUN_TICKS)
                        .onStop(entity -> setState(entity, EntityState.STRAFING))),
                Pair.of(EntityState.STRAFING, new StrafeBehavior()
                        .speed(STRAFE_SPEED)
                        .distance(MIN_STRAFE_DISTANCE, MAX_STRAFE_DISTANCE)
                        .maxDuration(MAX_STRAFE_TICKS)
                        .onStop(entity -> setState(entity, nextAttack(entity)))),
                Pair.of(EntityState.THROWING_ROCK, new RockThrowBehavior(ROCK_THROW_TICKS, ROCK_RELEASE_TICK)
                        .digging(ROCK_DIG_FROM_TICK, ROCK_DIG_TO_TICK)
                        .releasePoint(ROCK_RELEASE_DISTANCE, ROCK_RELEASE_HEIGHT)
                        .onStart(entity -> {
                            ActionPoints.spend(entity, Spell.ROYAL_GOBBALL_CLOD.actionPoints());
                            entity.setDelayedEvent(ROCK_SOUND_TICK, () -> playSound(entity, DofusSoundEventRegistry.GOBBALL_ROCK_THROW, 2f));
                        })
                        .onStop(entity -> setState(entity, EntityState.STRAFING))),
                Pair.of(EntityState.STOMPING, new StompBehavior(STOMP_TICKS, STOMP_IMPACT_TICK)
                        .area(STOMP_RADIUS, Spell.ROYAL_GOBBALL_STOMP, STOMP_KNOCKBACK, STOMP_KNOCKBACK_UP)
                        .wave(WAVE_SPEED, WAVE_MAX_RADIUS, Spell.ROYAL_GOBBALL_SHOCKWAVE, WAVE_KNOCKBACK, WAVE_KNOCKBACK_UP)
                        .onImpact(entity -> entity.level().broadcastEntityEvent(entity, STOMP_STATUS))
                        .onStart(entity -> {
                            ActionPoints.spend(entity, Spell.ROYAL_GOBBALL_STOMP.actionPoints());
                            entity.setDelayedEvent(STOMP_SOUND_TICK, () -> playSound(entity, DofusSoundEventRegistry.ROYAL_GOBBALL_STOMP, 2.5f));
                        })
                        .onStop(entity -> setState(entity, EntityState.STRAFING))),
                Pair.of(EntityState.ROARING, new WaitBehavior(ROAR_TICKS)
                        .onStart(entity -> entity.setDelayedEvent(ROAR_SOUND_TICK, () -> {
                            playSound(entity, DofusSoundEventRegistry.ROYAL_GOBBALL_ROAR, 2f);
                            entity.level().broadcastEntityEvent(entity, ROAR_STATUS);
                        }))
                        .onStop(entity -> setState(entity, EntityState.IDLING)))
        );
    }

    /** It roars as it appears, before going at the players. */
    @Override
    protected EntityState spawnState() {
        return EntityState.ROARING;
    }

    private static void setState(DofusMobEntity entity, EntityState state) {
        entity.getEntityData().set(STATE, state);
    }

    /**
     * Close to its target: stomp or charge. Farther: rock throw, sometimes a stomp, otherwise a charge (see the
     * chances above). Without the action points for it, it steps aside again while they come back. Back to looking
     * for a target once it has none.
     */
    private static EntityState nextAttack(DofusMobEntity entity) {
        LivingEntity target = entity.getValidAttackTarget();
        if (target == null) {
            return EntityState.IDLING;
        }
        EntityState attack = chooseAttack(entity, target);
        return ActionPoints.canAfford(entity, spellOf(attack).actionPoints()) ? attack : EntityState.STRAFING;
    }

    private static EntityState chooseAttack(DofusMobEntity entity, LivingEntity target) {
        double roll = entity.getRandom().nextDouble();
        if (entity.distanceTo(target) < CLOSE_DISTANCE) {
            return roll < STOMP_CHANCE_CLOSE ? EntityState.STOMPING : EntityState.PREPARING_CHARGE;
        }
        double rockChance = entity.hasLineOfSight(target) ? ROCK_THROW_CHANCE : ROCK_THROW_CHANCE_HIDDEN;
        if (roll < rockChance) {
            return EntityState.THROWING_ROCK;
        }
        return roll < rockChance + STOMP_CHANCE_FAR ? EntityState.STOMPING : EntityState.PREPARING_CHARGE;
    }

    private static Spell spellOf(EntityState attack) {
        return switch (attack) {
            case THROWING_ROCK -> Spell.ROYAL_GOBBALL_CLOD;
            case STOMPING -> Spell.ROYAL_GOBBALL_STOMP;
            default -> Spell.ROYAL_GOBBALL_CHARGE;
        };
    }

    @Override
    public boolean hurtServer(ServerLevel world, DamageSource source, float amount) {
        boolean damaged = super.hurtServer(world, source, amount);
        // hit by a player next to it while it steps aside: answers with a stomp right away, sometimes
        if (damaged && this.entityData.get(STATE) == EntityState.STRAFING
                && source.getEntity() instanceof Player player && this.distanceTo(player) < CLOSE_DISTANCE
                && this.random.nextDouble() < STOMP_WHEN_HIT_CHANCE
                && ActionPoints.canAfford(this, Spell.ROYAL_GOBBALL_STOMP.actionPoints())) {
            this.brain.setMemory(MemoryCell.ATTACK_TARGET, player);
            setState(this, EntityState.STOMPING);
        }
        return damaged;
    }

    /** Played by the server so that everyone nearby hears it, even without seeing the animation. */
    private static void playSound(DofusMobEntity entity, SoundEvent sound, float volume) {
        playSound(entity, sound, volume, 1f);
    }

    private static void playSound(DofusMobEntity entity, SoundEvent sound, float volume, float pitch) {
        entity.level().playSound(null, entity.getX(), entity.getY(), entity.getZ(), sound, SoundSource.HOSTILE, volume, pitch);
    }

    @Override
    public void tick() {
        super.tick();

        var state = this.entityData.get(STATE);
        if (state == EntityState.PREPARING_CHARGE || state == EntityState.CHARGING || state == EntityState.STUNNED
                || state == EntityState.THROWING_ROCK || state == EntityState.STOMPING) {
            // the whole body faces where it aims, the client would otherwise turn it slowly behind the head
            this.setYBodyRot(this.getYRot());
            this.setYHeadRot(this.getYRot());
        }
    }

    @Override
    public void handleEntityEvent(byte status) {
        // client side: visuals only
        Vec3 forward = Vec3.directionFromRotation(0, this.getYRot());
        switch (status) {
            case ROAR_STATUS -> {
                Vec3 mouth = this.position().add(forward.scale(MOUTH_DISTANCE)).add(0, MOUTH_HEIGHT, 0);
                this.level().addParticle(ROAR_SHOCKWAVE, mouth.x, mouth.y, mouth.z, 0, 0, 0);
                // dust blown away on the ground around it, see snowstorm/mob/royal_gobball_roar_dust.json
                SnowstormParticleEffect.spawn(this, ROAR_DUST_EFFECT);
            }
            case BUMP_STATUS -> {
                Vec3 impact = this.position().add(forward.scale(FACE_DISTANCE)).add(0, FACE_HEIGHT, 0);
                this.level().addParticle(BUMP_SHOCKWAVE, impact.x, impact.y, impact.z, 0, 0, 0);
                SnowstormParticleEffect.spawnAt(this.level(), BUMP_DUST_EFFECT, impact);
                // it doesn't move while dazed, the stars can stay where they start
                Vec3 head = this.position().add(forward.scale(HEAD_DISTANCE)).add(0, DIZZY_HEIGHT, 0);
                SnowstormParticleEffect.spawnAt(this.level(), DIZZY_EFFECT, head);
            }
            case HIT_STATUS -> {
                Vec3 front = this.position().add(forward.scale(FACE_DISTANCE)).add(0, FACE_HEIGHT, 0);
                this.level().addParticle(HIT_SHOCKWAVE, front.x, front.y, front.z, 0, 0, 0);
            }
            case STOMP_STATUS -> {
                // rings of air over the area it hits, a strong shake, and dust blown away on the ground
                this.level().addParticle(STOMP_SHOCKWAVE, this.getX(), this.getY() + 0.5, this.getZ(), 0, 0, 0);
                SnowstormParticleEffect.spawn(this, ROAR_DUST_EFFECT);
            }
            default -> super.handleEntityEvent(status);
        }
    }

    @Override
    public void registerControllers(AnimatableManager.ControllerRegistrar controllers) {
        var animationController = new AnimationController<>("animations", ANIMATION_TRANSITION_TICKS, animationState -> {
            return switch (this.entityData.get(STATE)) {
                case PREPARING_CHARGE -> animationState.setAndContinue(CHARGE_WINDUP_ANIM);
                case CHARGING -> animationState.setAndContinue(RAM_ANIM);
                case STUNNED -> animationState.setAndContinue(BUMP_ANIM);
                case ROARING -> animationState.setAndContinue(ROAR_ANIM);
                case THROWING_ROCK -> animationState.setAndContinue(ROCK_THROW_ANIM);
                case STOMPING -> animationState.setAndContinue(STOMP_ANIM);
                default -> animationState.setAndContinue(animationState.isMoving() ? WALK_ANIM : IDLE_ANIM);
            };
        }).setSoundKeyframeHandler(event -> {
            // hooves of animation.model.ram and animation.model.walk, played by the client in time with the animation.
            // The other sounds are played by the AI on the server, see initBrain
            String sound = event.keyframeData().getSound();
            if ("run".equals(sound)) {
                this.playHoofSound(DofusSoundEventRegistry.ROYAL_GOBBALL_RUN, 1f);
            } else if ("walk".equals(sound)) {
                this.playHoofSound(DofusSoundEventRegistry.ROYAL_GOBBALL_WALK, 0.7f);
            }
        });
        controllers.add(animationController);
    }

    private void playHoofSound(SoundEvent sound, float volume) {
        this.level().playLocalSound(this.getX(), this.getY(), this.getZ(), sound, SoundSource.HOSTILE, volume,
                0.9f + this.random.nextFloat() * 0.2f, false);
    }

    @Override
    public AnimatableInstanceCache getAnimatableInstanceCache() {
        return this.geoCache;
    }
}
