package com.dofuscraft.entity;

import com.dofuscraft.Characteristic;
import com.dofuscraft.entity.ai.EntityState;
import com.dofuscraft.entity.ai.brain.behavior.BiteBehavior;
import com.dofuscraft.entity.ai.brain.behavior.ChaseBehavior;
import com.dofuscraft.entity.ai.brain.behavior.FindTargetBehavior;
import com.dofuscraft.registry.DofusSoundEventRegistry;
import com.dofuscraft.spell.Spell;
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

import java.util.List;

/**
 * The gobball of Dofus: aggressive, it runs at the closest player and bites it once close enough, if it has the action points for
 * its spell (else it waits for them there). It opens its mouth for a moment before biting, still running: a player
 * sprinting away is out of reach when it snaps shut, one standing or walking is bitten.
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

    // aggressive: spots the closest player within this distance (not in creative or spectator mode), which gets them
    // into a fight. It then chases the players of its fight until they lose it (see Fights)
    private static final int TARGET_RADIUS = 12;
    // its speed, like in Dofus 3: it runs at 1.2 blocks per second per point (see MovementPoints), 4.8, a bit faster
    // than a walking player (4.3) but slower than a sprinting one (5.6). It strolls at 40 % of that (1.9 blocks per
    // second): the speeds of its behaviors are shares of its running speed (see MovementPoints#gait)
    private static final int MOVEMENT_POINTS = 4;
    private static final double WANDER_SPEED = 0.4;
    private static final int MIN_WANDER_DELAY = 60;
    private static final int MAX_WANDER_DELAY = 160;
    private static final double CHASE_SPEED = 1;

    // starts biting at most this many blocks from its target (between their boxes), and goes on at 4 blocks per
    // second while it opens its mouth: a walking player (4.3) stays within reach, a sprinting one (5.6) gets away
    private static final double BITE_START_DISTANCE = 0.6;
    private static final double BITE_ADVANCE_SPEED = 0.83;
    // animation.model.bite snaps the mouth shut at 0.35s like the one of Dofus, on the server 2 ticks later, the time
    // for the clients to start the animation. It then stands still until the end of the bite: the time to hit it back
    private static final int BITE_TICK = 9;
    private static final int BITE_TICKS = 22;
    // its sound snaps at 0.34s: played as the bite starts. Sometimes with a cry
    private static final double ATTACK_VOICE_CHANCE = 0.4;
    private static final double BITE_REACH = 1;
    private static final float BITE_HALF_ANGLE = 60;
    private static final double BITE_KNOCKBACK = 0.4;

    /**
     * The gobball of Astrub in Dofus 3 (monster 101): level 22 to 30, its bite of Fire (Spell.GOBBALL_BITE) costs 3 of
     * its action points. It has 6 instead of 5, so that it bites twice in a row and then every 3 seconds. Weak to Fire
     * and Water, it resists Earth and Air.
     */
    private static final List<MobGrade> GRADES = List.of(
            new MobGrade(22, 3168, 170, 6, 88, 88, 88, 88, 66, 1, 11, -14, -9, 16),
            new MobGrade(24, 3552, 190, 6, 96, 96, 96, 96, 72, 2, 12, -13, -8, 17),
            new MobGrade(26, 3952, 220, 6, 104, 104, 104, 104, 78, 3, 13, -12, -7, 18),
            new MobGrade(28, 4368, 250, 6, 112, 112, 112, 112, 84, 4, 14, -11, -6, 19),
            new MobGrade(30, 4800, 280, 6, 120, 120, 120, 120, 90, 5, 15, -10, -5, 20));

    private final AnimatableInstanceCache geoCache = GeckoLibUtil.createInstanceCache(this);

    public GobballEntity(EntityType<GobballEntity> entityType, Level world) {
        super(entityType, world);
    }

    public static AttributeSupplier.Builder createGobballAttributes() {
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
                .spell(Spell.GOBBALL_BITE, BITE_KNOCKBACK)
                .onBite((entity, bitten) -> {
                    if (bitten) {
                        playSound(entity, DofusSoundEventRegistry.GOBBALL_BITE_HIT, 0.8f);
                    }
                });
        bite.onStart(entity -> {
                    ((GobballEntity) entity).triggerAnim(BITE_CONTROLLER, BITE_TRIGGER);
                    playSound(entity, DofusSoundEventRegistry.GOBBALL_BITE, 1f);
                    if (entity.getRandom().nextDouble() < ATTACK_VOICE_CHANCE) {
                        playSound(entity, DofusSoundEventRegistry.GOBBALL_ATTACK, 0.8f);
                    }
                })
                .onStop(entity -> setState(entity, entity.getValidAttackTarget() != null
                        ? EntityState.APPROACHING : EntityState.IDLING));
        this.brain.setBehaviors(
                Pair.of(EntityState.IDLING, new FindTargetBehavior(TARGET_RADIUS)
                        .wander(WANDER_SPEED, MIN_WANDER_DELAY, MAX_WANDER_DELAY)
                        .onStop(entity -> setState(entity, EntityState.APPROACHING))),
                Pair.of(EntityState.APPROACHING, new ChaseBehavior()
                        .speed(CHASE_SPEED)
                        .reach(BITE_START_DISTANCE)
                        // close enough: it bites if it has the action points, else waits there for them
                        .onStop(entity -> setState(entity, entity.getValidAttackTarget() == null
                                ? EntityState.IDLING : bite.canStart(entity) ? EntityState.ATTACKING : EntityState.APPROACHING))),
                Pair.of(EntityState.ATTACKING, bite)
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
