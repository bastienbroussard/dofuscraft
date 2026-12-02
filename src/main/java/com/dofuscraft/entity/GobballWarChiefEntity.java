package com.dofuscraft.entity;

import com.dofuscraft.Characteristic;
import com.dofuscraft.entity.ai.EntityState;
import com.dofuscraft.entity.ai.brain.behavior.BiteBehavior;
import com.dofuscraft.entity.ai.brain.behavior.ChargeBehavior;
import com.dofuscraft.entity.ai.brain.behavior.ChaseBehavior;
import com.dofuscraft.entity.ai.brain.behavior.FindTargetBehavior;
import com.dofuscraft.entity.ai.brain.behavior.PrepareChargeBehavior;
import com.dofuscraft.entity.ai.brain.behavior.WaitBehavior;
import com.dofuscraft.fight.Fight;
import com.dofuscraft.particle.ShockwaveParticleEffect;
import com.dofuscraft.particle.SnowstormParticleEffect;
import com.dofuscraft.registry.DofusSoundEventRegistry;
import com.dofuscraft.spell.ActionPoints;
import com.dofuscraft.spell.Spell;
import com.dofuscraft.spell.SpellDamage;
import com.geckolib.animatable.GeoEntity;
import com.geckolib.animatable.instance.AnimatableInstanceCache;
import com.geckolib.animatable.manager.AnimatableManager;
import com.geckolib.animation.AnimationController;
import com.geckolib.animation.RawAnimation;
import com.geckolib.animation.object.PlayState;
import com.geckolib.util.GeckoLibUtil;
import com.mojang.datafixers.util.Pair;
import net.minecraft.core.BlockPos;
import net.minecraft.core.particles.BlockParticleOption;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.EntitySelector;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.attributes.AttributeSupplier;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.phys.Vec3;

import java.util.List;

/**
 * The gobball war chief of Dofus: it runs at its target like a gobball and bites it, and has two spells of its own.
 * <ul>
 * <li>Its charge, from 7.5 to 16 blocks away, in place of the leap of Dofus: it lowers its head for a moment, then
 * rushes in a straight line, sliding sideways after its target slower than a sprinting player (see
 * ChargeBehavior#sideSpeed). Sprinting out of its way dodges it, walking doesn't.</li>
 * <li>Its rally (Ralliement de Guerre): a cyan arrow falls on it and it strikes the ground with its horns. The other
 * mobs of its fight turn on its target and run at it, and the players next to it are slowed for a turn. It opens the
 * fight with it when it has allies.</li>
 * </ul>
 */
public class GobballWarChiefEntity extends DofusMobEntity implements GeoEntity {
    private static final RawAnimation IDLE_ANIM = RawAnimation.begin().thenLoop("animation.model.idle");
    private static final RawAnimation WALK_ANIM = RawAnimation.begin().thenLoop("animation.model.walk");
    private static final RawAnimation RUN_ANIM = RawAnimation.begin().thenLoop("animation.model.run");
    private static final RawAnimation CHARGE_WINDUP_ANIM = RawAnimation.begin().thenPlayAndHold("animation.model.charge_windup");
    private static final RawAnimation RAM_ANIM = RawAnimation.begin().thenLoop("animation.model.ram");
    private static final RawAnimation BUMP_ANIM = RawAnimation.begin().thenPlay("animation.model.bump");
    private static final RawAnimation RALLY_ANIM = RawAnimation.begin().thenPlay("animation.model.rally");
    // only moves the head and the body: the legs keep walking or running on the movement controller
    private static final RawAnimation BITE_ANIM = RawAnimation.begin().thenPlay("animation.model.bite");
    private static final String BITE_CONTROLLER = "bite";
    private static final String BITE_TRIGGER = "bite";
    private static final int ANIMATION_TRANSITION_TICKS = 3;

    // its 4 movement points of Dofus: it runs at 4.8 blocks per second (see MovementPoints), a bit faster than a
    // walking player (4.3), slower than a sprinting one (5.6). It strolls at 40 % of that
    private static final int MOVEMENT_POINTS = 4;
    private static final double WANDER_SPEED = 0.4;
    private static final int MIN_WANDER_DELAY = 60;
    private static final int MAX_WANDER_DELAY = 160;
    private static final double CHASE_SPEED = 1;

    // its charge: from this far from its target (from the middle of the one to the middle of the other), closer it
    // would always hit, farther a walking player would get away too
    private static final double MIN_CHARGE_DISTANCE = 7.5;
    private static final double MAX_CHARGE_DISTANCE = 16;
    // animation.model.charge_windup lasts 0.75s: the time to see it coming
    private static final int WINDUP_TICKS = 15;
    // 7 blocks per second straight on, sliding sideways at 4 blocks per second at most: a player sprinting across its
    // line (5.6) gets out of its way from 8 blocks, one walking (4.3) doesn't
    private static final double CHARGE_SPEED = 0.35;
    private static final double CHARGE_SIDE_SPEED = 0.2;
    private static final int CHARGE_MAX_TICKS = 60;
    // runs on 3 blocks after missing its target
    private static final int CHARGE_OVERSHOOT_TICKS = 8;
    private static final double CHARGE_KNOCKBACK = 0.9;
    private static final double CHARGE_KNOCKBACK_UP = 0.4;
    // 2 turns of Dofus between two charges
    private static final int CHARGE_COOLDOWN_TICKS = 240;
    // dazed after running into something, animation.model.bump lasts 1s
    private static final int STUN_TICKS = 20;
    // a sound of Minecraft: the goat ramming into something
    private static final float BUMP_IMPACT_PITCH = 0.9f;

    // its rally, every 3 turns of Dofus: animation.model.rally strikes the ground at 0.55s, on the server 2 ticks later
    private static final int RALLY_TICKS = 30;
    private static final int RALLY_IMPACT_TICK = 13;
    private static final int RALLY_COOLDOWN_TICKS = 360;
    // the players this close to it are slowed for a turn of Dofus: -15 % like the Fuite of Dofus, twice on a critical
    // hit
    private static final double RALLY_RADIUS = 3;
    private static final int RALLY_SLOW_TICKS = 120;
    private static final ShockwaveParticleEffect RALLY_SHOCKWAVE = new ShockwaveParticleEffect((float) RALLY_RADIUS, 0.8f, 10, 0.6f, 1, 0);

    // like the gobball: starts biting at most this many blocks from its target and keeps going while it opens its
    // mouth; animation.model.bite snaps it shut at 0.4s like the one of Dofus (frame 10), on the server 2 ticks later
    private static final double BITE_START_DISTANCE = 0.6;
    private static final double BITE_ADVANCE_SPEED = 0.83;
    private static final int BITE_TICK = 10;
    private static final int BITE_TICKS = 24;
    private static final double ATTACK_VOICE_CHANCE = 0.4;
    private static final double BITE_REACH = 1.1;
    private static final float BITE_HALF_ANGLE = 60;
    private static final double BITE_KNOCKBACK = 0.5;

    // entity statuses telling the clients to play the visuals, above the vanilla ones (0 to 63)
    private static final byte RALLY_STATUS = 100;
    private static final byte RALLY_STRIKE_STATUS = 101;
    private static final byte BUMP_STATUS = 102;
    private static final byte HIT_STATUS = 103;
    private static final String RALLY_ARROW_EFFECT = "gobball_war_chief_rally_arrow";
    private static final String RALLY_STRIKE_EFFECT = "gobball_war_chief_rally_strike";
    private static final String RALLY_SPARKS_EFFECT = "gobball_war_chief_rally_sparks";
    // the ones of the royal gobball
    private static final String BUMP_DUST_EFFECT = "royal_gobball_bump_dust";
    private static final String DIZZY_EFFECT = "royal_gobball_dizzy";
    private static final ShockwaveParticleEffect BUMP_SHOCKWAVE = new ShockwaveParticleEffect(2f, 0.5f, 10, 0.5f, 1, 0);
    private static final ShockwaveParticleEffect HIT_SHOCKWAVE = new ShockwaveParticleEffect(2f, 0.4f, 10, 0.4f, 1, 0);
    // points of the model, in blocks forward and up from the feet (see tools/models/gobball_war_chief.py): the front of
    // its head, above its head
    private static final double FACE_DISTANCE = 0.75;
    private static final double FACE_HEIGHT = 0.75;
    private static final double HEAD_DISTANCE = 0.45;
    private static final double TOP_HEIGHT = 1.55;

    /**
     * The gobball war chief of Dofus 3 (monster 148): level 22 to 30, 6 action points for its bite of Neutral (3), its
     * charge (4) and its rally (2). Weak to Water, it resists Neutral and Air.
     */
    private static final List<MobGrade> GRADES = List.of(
            new MobGrade(22, 3168, 170, 6, 88, 88, 88, 88, 66, 11, 0, 0, -9, 11, 13, 20),
            new MobGrade(24, 3552, 190, 6, 96, 96, 96, 96, 72, 12, 0, 0, -8, 12, 12, 20),
            new MobGrade(26, 3952, 220, 6, 104, 104, 104, 104, 78, 13, 0, 0, -7, 13, 12, 20),
            new MobGrade(28, 4368, 250, 6, 112, 112, 112, 112, 84, 14, 0, 0, -6, 14, 12, 20),
            new MobGrade(30, 4800, 280, 6, 120, 120, 120, 120, 90, 15, 0, 0, -5, 15, 12, 20));

    private final AnimatableInstanceCache geoCache = GeckoLibUtil.createInstanceCache(this);
    // game times from which it can charge and rally again
    private long nextChargeTime;
    private long nextRallyTime;

    public GobballWarChiefEntity(EntityType<GobballWarChiefEntity> entityType, Level world) {
        super(entityType, world);
    }

    public static AttributeSupplier.Builder createGobballWarChiefAttributes() {
        return createDofusMobAttributes()
                .add(Attributes.MAX_HEALTH, GRADES.getFirst().health())
                .add(Characteristic.MOVEMENT_POINTS.getAttribute(), MOVEMENT_POINTS);
    }

    @Override
    protected List<MobGrade> getGrades() {
        return GRADES;
    }

    @Override
    protected void initBrain() {
        BiteBehavior bite = new BiteBehavior(BITE_TICKS, BITE_TICK)
                .advance(BITE_ADVANCE_SPEED)
                .reach(BITE_REACH, BITE_HALF_ANGLE)
                .spell(Spell.GOBBALL_WAR_CHIEF_BITE, BITE_KNOCKBACK)
                .onBite((entity, bitten) -> {
                    if (bitten) {
                        playSound(entity, DofusSoundEventRegistry.GOBBALL_BITE_HIT, 0.9f, 0.9f);
                    }
                });
        bite.onStart(entity -> {
                    ((GobballWarChiefEntity) entity).triggerAnim(BITE_CONTROLLER, BITE_TRIGGER);
                    playSound(entity, DofusSoundEventRegistry.GOBBALL_WAR_CHIEF_BITE, 1f, 1f);
                    if (entity.getRandom().nextDouble() < ATTACK_VOICE_CHANCE) {
                        playSound(entity, DofusSoundEventRegistry.GOBBALL_WAR_CHIEF_ATTACK, 0.9f, 1f);
                    }
                })
                .onStop(entity -> setState(entity, this.nextAction(bite)));

        this.brain.setBehaviors(
                // peaceful: it fights the players who hit it or a mob around it, until they lose it (see Fights)
                Pair.of(EntityState.IDLING, new FindTargetBehavior()
                        .wander(WANDER_SPEED, MIN_WANDER_DELAY, MAX_WANDER_DELAY)
                        .onStop(entity -> setState(entity, this.nextAction(bite)))),
                Pair.of(EntityState.APPROACHING, new ChaseBehavior()
                        .speed(CHASE_SPEED)
                        .reach(BITE_START_DISTANCE)
                        // its spells as soon as it can on the way
                        .until((entity, target) -> this.canRally() || this.canCharge(target))
                        .onStop(entity -> setState(entity, this.nextAction(bite)))),
                Pair.of(EntityState.ATTACKING, bite),
                Pair.of(EntityState.PREPARING_CHARGE, new PrepareChargeBehavior(WINDUP_TICKS)
                        .onStart(entity -> {
                            ActionPoints.spend(entity, Spell.GOBBALL_WAR_CHIEF_CHARGE.actionPoints());
                            this.nextChargeTime = entity.level().getGameTime() + CHARGE_COOLDOWN_TICKS;
                            playSound(entity, DofusSoundEventRegistry.GOBBALL_WAR_CHIEF_ATTACK, 1.2f, 1f);
                        })
                        .onStop(entity -> setState(entity, entity.getValidAttackTarget() != null ? EntityState.CHARGING : EntityState.IDLING))),
                Pair.of(EntityState.CHARGING, new ChargeBehavior()
                        .speed(CHARGE_SPEED)
                        .sideSpeed(CHARGE_SIDE_SPEED)
                        .maxDuration(CHARGE_MAX_TICKS)
                        .overshoot(CHARGE_OVERSHOOT_TICKS)
                        .spell(Spell.GOBBALL_WAR_CHIEF_CHARGE)
                        .knockback(CHARGE_KNOCKBACK, CHARGE_KNOCKBACK_UP)
                        .onHit((entity, victim) -> {
                            playSound(entity, DofusSoundEventRegistry.GOBBALL_WAR_CHIEF_CHARGE_HIT, 1.2f, 1f);
                            entity.level().broadcastEntityEvent(entity, HIT_STATUS);
                        })
                        .onBump(entity -> {
                            // the impact, and the gobball crying out in pain
                            playSound(entity, SoundEvents.GOAT_RAM_IMPACT, 1.5f, BUMP_IMPACT_PITCH);
                            playSound(entity, DofusSoundEventRegistry.GOBBALL_WAR_CHIEF_HURT, 1f, 1f);
                            entity.level().broadcastEntityEvent(entity, BUMP_STATUS);
                            setState(entity, EntityState.STUNNED);
                        })
                        .onStop(entity -> setState(entity, this.nextAction(bite)))),
                Pair.of(EntityState.STUNNED, new WaitBehavior(STUN_TICKS)
                        .onStop(entity -> setState(entity, this.nextAction(bite)))),
                Pair.of(EntityState.RALLYING, new WaitBehavior(RALLY_TICKS)
                        .onStart(entity -> {
                            entity.getNavigation().stop();
                            LivingEntity target = entity.getValidAttackTarget();
                            if (target != null) {
                                entity.setFacing(DofusMobEntity.yawTowards(entity.position(), target.position()));
                            }
                            ActionPoints.spend(entity, Spell.GOBBALL_WAR_CHIEF_RALLY.actionPoints());
                            this.nextRallyTime = entity.level().getGameTime() + RALLY_COOLDOWN_TICKS;
                            playSound(entity, DofusSoundEventRegistry.GOBBALL_WAR_CHIEF_RALLY_ARROW, 1.2f, 1f);
                            playSound(entity, DofusSoundEventRegistry.GOBBALL_WAR_CHIEF_STRIKE, 1f, 1f);
                            entity.level().broadcastEntityEvent(entity, RALLY_STATUS);
                            entity.setDelayedEvent(RALLY_IMPACT_TICK, this::rally);
                        })
                        .onStop(entity -> setState(entity, this.nextAction(bite))))
        );
    }

    /**
     * Its rally when it can, its charge when its target is in range, a bite when close enough with the action points
     * for it, otherwise it runs at its target (and waits there for its action points). Back to looking for a target
     * once it has none.
     */
    private EntityState nextAction(BiteBehavior bite) {
        LivingEntity target = this.getValidAttackTarget();
        if (target == null) {
            return EntityState.IDLING;
        }
        if (this.canRally()) {
            return EntityState.RALLYING;
        }
        if (this.canCharge(target)) {
            return EntityState.PREPARING_CHARGE;
        }
        if (ChaseBehavior.gap(this, target) <= BITE_START_DISTANCE && bite.canStart(this)) {
            return EntityState.ATTACKING;
        }
        return EntityState.APPROACHING;
    }

    /** Its rally is ready, it has the action points for it, and other mobs fight with it. */
    private boolean canRally() {
        Fight fight = this.getFight();
        return this.level().getGameTime() >= this.nextRallyTime
                && ActionPoints.canAfford(this, Spell.GOBBALL_WAR_CHIEF_RALLY.actionPoints())
                && fight != null && fight.mobs().stream().anyMatch(mob -> mob != this && mob.isAlive());
    }

    /** Its charge is ready, it has the action points for it, and its target is in range, in sight. */
    private boolean canCharge(LivingEntity target) {
        double distance = Math.hypot(target.getX() - this.getX(), target.getZ() - this.getZ());
        return this.level().getGameTime() >= this.nextChargeTime
                && ActionPoints.canAfford(this, Spell.GOBBALL_WAR_CHIEF_CHARGE.actionPoints())
                && distance >= MIN_CHARGE_DISTANCE && distance <= MAX_CHARGE_DISTANCE
                && Math.abs(target.getY() - this.getY()) < 2 && this.hasLineOfSight(target);
    }

    /**
     * Strikes the ground: the other mobs of its fight turn on its target and run at it, and the players next to it are
     * slowed.
     */
    private void rally() {
        if (!this.isAlive() || !(this.level() instanceof ServerLevel world)) {
            return;
        }
        world.broadcastEntityEvent(this, RALLY_STRIKE_STATUS);
        playSound(this, DofusSoundEventRegistry.GOBBALL_WAR_CHIEF_RALLY_STRIKE, 1.5f, 1f);
        BlockState ground = world.getBlockState(BlockPos.containing(this.getX(), this.getY() - 0.2, this.getZ()));
        if (!ground.isAir()) {
            world.sendParticles(new BlockParticleOption(ParticleTypes.BLOCK, ground), this.getX(), this.getY() + 0.1, this.getZ(),
                    30, RALLY_RADIUS / 3, 0.1, RALLY_RADIUS / 3, 0.15);
        }

        Fight fight = this.getFight();
        if (this.getValidAttackTarget() instanceof Player target && fight != null) {
            for (DofusMobEntity ally : fight.mobs()) {
                if (ally != this && ally.isAlive()) {
                    ally.rallyTo(target);
                    // angry, above its head
                    world.sendParticles(ParticleTypes.ANGRY_VILLAGER, ally.getX(), ally.getY() + ally.getBbHeight() + 0.3, ally.getZ(),
                            2, 0.2, 0.1, 0.2, 0);
                }
            }
        }

        var players = world.getEntitiesOfClass(Player.class, this.getBoundingBox().inflate(RALLY_RADIUS), player -> player.isAlive()
                && EntitySelector.NO_CREATIVE_OR_SPECTATOR.test(player) && player.distanceTo(this) <= RALLY_RADIUS);
        for (Player player : players) {
            boolean critical = this.random.nextInt(100) < SpellDamage.criticalChance(this, Spell.GOBBALL_WAR_CHIEF_RALLY.ranks().getFirst());
            player.addEffect(new MobEffectInstance(MobEffects.SLOWNESS, RALLY_SLOW_TICKS, critical ? 1 : 0), this);
        }
    }

    private static void setState(DofusMobEntity entity, EntityState state) {
        entity.getEntityData().set(STATE, state);
    }

    /** Played by the server so that everyone nearby hears it, even without seeing the animation. */
    private static void playSound(DofusMobEntity entity, SoundEvent sound, float volume, float pitch) {
        entity.level().playSound(null, entity.getX(), entity.getY(), entity.getZ(), sound, SoundSource.HOSTILE, volume,
                pitch * (0.95f + entity.getRandom().nextFloat() * 0.1f));
    }

    @Override
    public void tick() {
        super.tick();

        EntityState state = this.entityData.get(STATE);
        if (state == EntityState.ATTACKING || state == EntityState.PREPARING_CHARGE || state == EntityState.CHARGING
                || state == EntityState.STUNNED || state == EntityState.RALLYING) {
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
            case RALLY_STATUS -> SnowstormParticleEffect.spawnAt(this.level(), RALLY_ARROW_EFFECT, this.position().add(0, TOP_HEIGHT, 0));
            case RALLY_STRIKE_STATUS -> {
                this.level().addParticle(RALLY_SHOCKWAVE, this.getX(), this.getY() + 0.3, this.getZ(), 0, 0, 0);
                SnowstormParticleEffect.spawnAt(this.level(), RALLY_STRIKE_EFFECT, this.position().add(0, 0.05, 0));
                SnowstormParticleEffect.spawnAt(this.level(), RALLY_SPARKS_EFFECT, this.position());
            }
            case BUMP_STATUS -> {
                Vec3 impact = this.position().add(forward.scale(FACE_DISTANCE)).add(0, FACE_HEIGHT, 0);
                this.level().addParticle(BUMP_SHOCKWAVE, impact.x, impact.y, impact.z, 0, 0, 0);
                SnowstormParticleEffect.spawnAt(this.level(), BUMP_DUST_EFFECT, impact);
                // it doesn't move while dazed, the stars can stay where they start
                Vec3 head = this.position().add(forward.scale(HEAD_DISTANCE)).add(0, TOP_HEIGHT, 0);
                SnowstormParticleEffect.spawnAt(this.level(), DIZZY_EFFECT, head);
            }
            case HIT_STATUS -> {
                Vec3 front = this.position().add(forward.scale(FACE_DISTANCE)).add(0, FACE_HEIGHT, 0);
                this.level().addParticle(HIT_SHOCKWAVE, front.x, front.y, front.z, 0, 0, 0);
            }
            default -> super.handleEntityEvent(status);
        }
    }

    @Override
    protected SoundEvent getAmbientSound() {
        return DofusSoundEventRegistry.GOBBALL_WAR_CHIEF_AMBIENT;
    }

    @Override
    protected SoundEvent getHurtSound(DamageSource source) {
        return DofusSoundEventRegistry.GOBBALL_WAR_CHIEF_HURT;
    }

    @Override
    protected SoundEvent getDeathSound() {
        return DofusSoundEventRegistry.GOBBALL_WAR_CHIEF_DEATH;
    }

    @Override
    public void die(DamageSource source) {
        super.die(source);
        // falls on its side: the thud under its cry
        if (!this.level().isClientSide()) {
            playSound(this, DofusSoundEventRegistry.GOBBALL_WAR_CHIEF_FALL, 1f, 1f);
        }
    }

    @Override
    public void registerControllers(AnimatableManager.ControllerRegistrar controllers) {
        var movementController = new AnimationController<>("movement", ANIMATION_TRANSITION_TICKS, animationState -> {
            EntityState state = this.entityData.get(STATE);
            return switch (state) {
                case PREPARING_CHARGE -> animationState.setAndContinue(CHARGE_WINDUP_ANIM);
                case CHARGING -> animationState.setAndContinue(RAM_ANIM);
                case STUNNED -> animationState.setAndContinue(BUMP_ANIM);
                case RALLYING -> animationState.setAndContinue(RALLY_ANIM);
                default -> animationState.setAndContinue(!animationState.isMoving() ? IDLE_ANIM
                        : state == EntityState.IDLING ? WALK_ANIM : RUN_ANIM);
            };
        }).setSoundKeyframeHandler(event -> {
            // hooves of animation.model.walk, animation.model.run and animation.model.ram, played by the client in time
            // with the animation. The other sounds are played by the AI on the server, see initBrain
            String sound = event.keyframeData().getSound();
            if ("run".equals(sound)) {
                this.playHoofSound(DofusSoundEventRegistry.GOBBALL_WAR_CHIEF_RUN, 0.7f);
            } else if ("walk".equals(sound)) {
                this.playHoofSound(DofusSoundEventRegistry.GOBBALL_WAR_CHIEF_WALK, 0.5f);
            }
        });
        // after the movement one, so that its head and body win over the ones of the walk and the run
        var biteController = new AnimationController<GobballWarChiefEntity>(BITE_CONTROLLER, 1, animationState -> PlayState.STOP)
                .triggerableAnim(BITE_TRIGGER, BITE_ANIM);
        controllers.add(movementController, biteController);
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
