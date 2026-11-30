package com.dofuscraft.entity;

import com.dofuscraft.entity.ai.EntityState;
import com.dofuscraft.entity.ai.brain.behavior.BiteBehavior;
import com.dofuscraft.entity.ai.brain.behavior.ChaseBehavior;
import com.dofuscraft.entity.ai.brain.behavior.FindTargetBehavior;
import com.dofuscraft.registry.DofusSoundEventRegistry;
import com.geckolib.animatable.GeoEntity;
import com.geckolib.animatable.instance.AnimatableInstanceCache;
import com.geckolib.animatable.manager.AnimatableManager;
import com.geckolib.animation.AnimationController;
import com.geckolib.animation.RawAnimation;
import com.geckolib.animation.object.PlayState;
import com.geckolib.util.GeckoLibUtil;
import com.mojang.datafixers.util.Pair;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.ai.attributes.AttributeSupplier;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.level.Level;

/**
 * Not very dangerous: it runs at the closest player and bites it once close enough. It opens its mouth for a moment
 * before biting, still running: a player sprinting away is out of reach when it snaps shut, one standing or walking
 * is bitten.
 */
public class GobballEntity extends DofusMobEntity implements GeoEntity {
    private static final RawAnimation IDLE_ANIM = RawAnimation.begin().thenLoop("animation.model.idle");
    private static final RawAnimation WALK_ANIM = RawAnimation.begin().thenLoop("animation.model.walk");
    private static final RawAnimation RUN_ANIM = RawAnimation.begin().thenLoop("animation.model.run");
    // only moves the head and the body: the legs keep walking or running on the other controller
    private static final RawAnimation BITE_ANIM = RawAnimation.begin().thenPlay("animation.model.bite");
    private static final String BITE_CONTROLLER = "bite";
    private static final String BITE_TRIGGER = "bite";
    private static final int ANIMATION_TRANSITION_TICKS = 3;

    // runs at the closest player within this distance (not in creative or spectator mode), until it is this far
    private static final int TARGET_RADIUS = 12;
    private static final int LOSE_TARGET_DISTANCE = 20;
    // a mob moves 2.2 x speed² blocks per tick on the ground (speed: attribute x modifier), a player 0.216 walking
    // and 0.281 sprinting. It strolls slowly (1.9 blocks per second), and runs a bit faster than a walking player
    // (4.8 against 4.3) but slower than a sprinting one (5.6)
    private static final double MOVEMENT_SPEED = 0.3;
    private static final double WANDER_SPEED = 0.7;
    private static final int MIN_WANDER_DELAY = 60;
    private static final int MAX_WANDER_DELAY = 160;
    private static final double CHASE_SPEED = 1.1;

    // starts biting at most this many blocks from its target (between their boxes), and goes on at 4 blocks per
    // second while it opens its mouth: a walking player (4.3) stays within reach, a sprinting one (5.6) gets away
    private static final double BITE_START_DISTANCE = 0.6;
    private static final double BITE_ADVANCE_SPEED = 1;
    // animation.model.bite snaps the mouth shut at 0.35s like the one of Dofus, on the server 2 ticks later, the time
    // for the clients to start the animation. It then stands still until the end of the bite: the time to hit it back
    private static final int BITE_TICK = 9;
    private static final int BITE_TICKS = 22;
    // its sound snaps at 0.34s: played as the bite starts. Sometimes with a cry
    private static final double ATTACK_VOICE_CHANCE = 0.4;
    private static final double BITE_REACH = 1;
    private static final float BITE_HALF_ANGLE = 60;
    private static final float BITE_DAMAGE = 2;
    private static final double BITE_KNOCKBACK = 0.4;

    private static final int MAX_HEALTH = 16;

    private final AnimatableInstanceCache geoCache = GeckoLibUtil.createInstanceCache(this);

    public GobballEntity(EntityType<GobballEntity> entityType, Level world) {
        super(entityType, world);
    }

    public static AttributeSupplier.Builder createGobballAttributes() {
        return createMobAttributes()
                .add(Attributes.MAX_HEALTH, MAX_HEALTH)
                .add(Attributes.MOVEMENT_SPEED, MOVEMENT_SPEED);
    }

    @Override
    protected void initBrain() {
        this.brain.setBehaviors(
                Pair.of(EntityState.IDLING, new FindTargetBehavior(TARGET_RADIUS)
                        .wander(WANDER_SPEED, MIN_WANDER_DELAY, MAX_WANDER_DELAY)
                        .onStop(entity -> setState(entity, EntityState.APPROACHING))),
                Pair.of(EntityState.APPROACHING, new ChaseBehavior()
                        .speed(CHASE_SPEED)
                        .reach(BITE_START_DISTANCE)
                        .loseDistance(LOSE_TARGET_DISTANCE)
                        .onStop(entity -> setState(entity, entity.getValidAttackTarget(LOSE_TARGET_DISTANCE) != null
                                ? EntityState.ATTACKING : EntityState.IDLING))),
                Pair.of(EntityState.ATTACKING, new BiteBehavior(BITE_TICKS, BITE_TICK)
                        .advance(BITE_ADVANCE_SPEED)
                        .reach(BITE_REACH, BITE_HALF_ANGLE)
                        .damage(BITE_DAMAGE, BITE_KNOCKBACK)
                        .onBite((entity, bitten) -> {
                            if (bitten) {
                                playSound(entity, DofusSoundEventRegistry.GOBBALL_BITE_HIT, 0.8f);
                            }
                        })
                        .onStart(entity -> {
                            ((GobballEntity) entity).triggerAnim(BITE_CONTROLLER, BITE_TRIGGER);
                            playSound(entity, DofusSoundEventRegistry.GOBBALL_BITE, 1f);
                            if (entity.getRandom().nextDouble() < ATTACK_VOICE_CHANCE) {
                                playSound(entity, DofusSoundEventRegistry.GOBBALL_ATTACK, 0.8f);
                            }
                        })
                        .onStop(entity -> setState(entity, entity.getValidAttackTarget(LOSE_TARGET_DISTANCE) != null
                                ? EntityState.APPROACHING : EntityState.IDLING)))
        );
    }

    private static void setState(DofusMobEntity entity, EntityState state) {
        entity.getEntityData().set(STATE, state);
    }

    /** Played by the server so that everyone nearby hears it, even without seeing the animation. */
    private static void playSound(DofusMobEntity entity, SoundEvent sound, float volume) {
        entity.level().playSound(null, entity.getX(), entity.getY(), entity.getZ(), sound, SoundSource.HOSTILE, volume,
                0.9f + entity.getRandom().nextFloat() * 0.2f);
    }

    @Override
    public void tick() {
        super.tick();

        if (this.entityData.get(STATE) == EntityState.ATTACKING) {
            // the whole body faces where it bites, the client would otherwise turn it slowly behind the head
            this.setYBodyRot(this.getYRot());
            this.setYHeadRot(this.getYRot());
        }
    }

    @Override
    protected SoundEvent getAmbientSound() {
        return DofusSoundEventRegistry.GOBBALL_AMBIENT;
    }

    @Override
    protected SoundEvent getHurtSound(DamageSource source) {
        return DofusSoundEventRegistry.GOBBALL_HURT;
    }

    @Override
    protected SoundEvent getDeathSound() {
        return DofusSoundEventRegistry.GOBBALL_DEATH;
    }

    @Override
    public void die(DamageSource source) {
        super.die(source);
        // falls on its side: the thud under its cry
        if (!this.level().isClientSide()) {
            playSound(this, DofusSoundEventRegistry.GOBBALL_FALL, 1f);
        }
    }

    @Override
    public void registerControllers(AnimatableManager.ControllerRegistrar controllers) {
        var movementController = new AnimationController<>("movement", ANIMATION_TRANSITION_TICKS, animationState -> {
            if (!animationState.isMoving()) {
                return animationState.setAndContinue(IDLE_ANIM);
            }
            return animationState.setAndContinue(this.entityData.get(STATE) == EntityState.IDLING ? WALK_ANIM : RUN_ANIM);
        }).setSoundKeyframeHandler(event -> {
            // hooves of animation.model.walk and animation.model.run, played by the client in time with the animation.
            // The other sounds are played by the AI on the server, see initBrain
            String sound = event.keyframeData().getSound();
            if ("run".equals(sound)) {
                this.playHoofSound(DofusSoundEventRegistry.GOBBALL_RUN, 0.6f);
            } else if ("walk".equals(sound)) {
                this.playHoofSound(DofusSoundEventRegistry.GOBBALL_WALK, 0.4f);
            }
        });
        // after the movement one, so that its head and body win over the ones of the walk and the run
        var biteController = new AnimationController<GobballEntity>(BITE_CONTROLLER, 1, animationState -> PlayState.STOP)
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
