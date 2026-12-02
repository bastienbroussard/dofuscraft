package com.dofuscraft.entity;

import com.dofuscraft.Characteristic;
import com.dofuscraft.entity.ai.EntityState;
import com.dofuscraft.entity.ai.brain.behavior.BiteBehavior;
import com.dofuscraft.entity.ai.brain.behavior.ChaseBehavior;
import com.dofuscraft.entity.ai.brain.behavior.FindTargetBehavior;
import com.dofuscraft.entity.ai.brain.behavior.RockThrowBehavior;
import com.dofuscraft.entity.ai.brain.behavior.SkirmishBehavior;
import com.dofuscraft.registry.DofusSoundEventRegistry;
import com.dofuscraft.spell.ActionPoints;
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
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.attributes.AttributeSupplier;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.level.Level;
import org.jetbrains.annotations.Nullable;

import java.util.List;

/**
 * The black gobball of Dofus: it attacks from afar. Slower than a walking player, it keeps its distance from its target,
 * backing away from a player coming at it, and as soon as it has the action points, digs the ground with its big horns
 * and throws the rock it dug out at it, like the royal gobball (a smaller one). It bites only a player who caught it,
 * then gets away from it before attacking again.
 */
public class BlackGobballEntity extends DofusMobEntity implements GeoEntity {
    private static final RawAnimation IDLE_ANIM = RawAnimation.begin().thenLoop("animation.model.idle");
    private static final RawAnimation WALK_ANIM = RawAnimation.begin().thenLoop("animation.model.walk");
    private static final RawAnimation RUN_ANIM = RawAnimation.begin().thenLoop("animation.model.run");
    private static final RawAnimation ROCK_THROW_ANIM = RawAnimation.begin().thenPlay("animation.model.rock_throw");
    // only moves the head and the body: the legs keep walking or running on the movement controller
    private static final RawAnimation BITE_ANIM = RawAnimation.begin().thenPlay("animation.model.bite");
    private static final String BITE_CONTROLLER = "bite";
    private static final String BITE_TRIGGER = "bite";
    private static final int ANIMATION_TRANSITION_TICKS = 3;

    // its 3 movement points of Dofus: it runs at 3.6 blocks per second (see MovementPoints), slower than a walking
    // player (4.3). It strolls at 40 % of that
    private static final int MOVEMENT_POINTS = 3;
    private static final double WANDER_SPEED = 0.4;
    private static final int MIN_WANDER_DELAY = 60;
    private static final int MAX_WANDER_DELAY = 160;
    // the distances it keeps from its target, running, within the range of its rock
    private static final double MIN_DISTANCE = 6;
    private static final double MAX_DISTANCE = 9;
    private static final double SKIRMISH_SPEED = 1;

    // throws its rock at a target this far from it (between their boxes for the minimum)
    private static final double MIN_ROCK_GAP = 3;
    private static final double MAX_ROCK_DISTANCE = 14;
    // animation.model.rock_throw: the horns dig from 0.45s to 0.6s, the head flings the rock up at 0.65s; on the server
    // 2 ticks later, the time for the clients to start the animation
    private static final int ROCK_THROW_TICKS = 34;
    private static final int ROCK_DIG_FROM_TICK = 10;
    private static final int ROCK_DIG_TO_TICK = 14;
    private static final int ROCK_RELEASE_TICK = 15;
    private static final int ROCK_SOUND_TICK = 6;
    // where the rock leaves from, in blocks in front of its feet and above the ground (the flicked head), and its size
    // next to the one of the royal gobball
    private static final double ROCK_RELEASE_DISTANCE = 0.9;
    private static final double ROCK_RELEASE_HEIGHT = 1;
    private static final float ROCK_SCALE = 0.6f;
    // the sound of the royal gobball, higher for a smaller beast
    private static final float ROCK_THROW_PITCH = 1.3f;

    // bites only a target this close (between their boxes), standing: animation.model.bite snaps its mouth shut at
    // 0.35s, on the server 2 ticks later, and it backs away right after, its head ending the bite. It first gets away
    // from the player it bit, even one staying on it: no bite and no rock for 3 seconds from the start of the bite
    private static final double BITE_START_DISTANCE = 0.6;
    private static final int BITE_TICK = 9;
    private static final int BITE_TICKS = 16;
    private static final int ESCAPE_TICKS = 60;
    private static final double ATTACK_VOICE_CHANCE = 0.4;
    private static final double BITE_REACH = 1;
    private static final float BITE_HALF_ANGLE = 60;
    private static final double BITE_KNOCKBACK = 0.4;

    /**
     * The black gobball of Dofus 3 (monster 4822): level 22 to 30, 6 action points for its rock (4, in place of its
     * Grognement and Haleine du Bouftou) and its bite of Neutral (3). Weak to Earth and Air, it resists Fire and Water.
     */
    private static final List<MobGrade> GRADES = List.of(
            new MobGrade(22, 3168, 180, 6, 88, 88, 88, 88, 66, 1, -9, 16, 11, -14, -1, 0),
            new MobGrade(24, 3552, 210, 6, 96, 96, 96, 96, 72, 2, -8, 17, 12, -13, -2, 0),
            new MobGrade(26, 3952, 240, 6, 104, 104, 104, 104, 78, 3, -7, 18, 13, -12, -2, 0),
            new MobGrade(28, 4368, 270, 6, 112, 112, 112, 112, 84, 4, -6, 19, 14, -11, -2, 0),
            new MobGrade(30, 4800, 300, 6, 120, 120, 120, 120, 90, 5, -5, 20, 15, -10, -2, 0));

    private final AnimatableInstanceCache geoCache = GeckoLibUtil.createInstanceCache(this);
    // when it attacks again after a bite
    private long nextAttackTime;

    public BlackGobballEntity(EntityType<BlackGobballEntity> entityType, Level world) {
        super(entityType, world);
    }

    public static AttributeSupplier.Builder createBlackGobballAttributes() {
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
                .reach(BITE_REACH, BITE_HALF_ANGLE)
                .spell(Spell.BLACK_GOBBALL_BITE, BITE_KNOCKBACK)
                .onBite((entity, bitten) -> {
                    if (bitten) {
                        playSound(entity, DofusSoundEventRegistry.GOBBALL_BITE_HIT, 0.8f, 1f);
                    }
                });
        bite.onStart(entity -> {
                    this.nextAttackTime = entity.level().getGameTime() + ESCAPE_TICKS;
                    ((BlackGobballEntity) entity).triggerAnim(BITE_CONTROLLER, BITE_TRIGGER);
                    playSound(entity, DofusSoundEventRegistry.GOBBALL_BITE, 1f, 1f);
                    if (entity.getRandom().nextDouble() < ATTACK_VOICE_CHANCE) {
                        playSound(entity, DofusSoundEventRegistry.GOBBALL_ATTACK, 0.8f, 1f);
                    }
                })
                .onStop(entity -> setState(entity, entity.getValidAttackTarget() != null ? EntityState.APPROACHING : EntityState.IDLING));

        this.brain.setBehaviors(
                // peaceful: it fights the players who hit it or a mob around it, until they lose it (see Fights)
                Pair.of(EntityState.IDLING, new FindTargetBehavior()
                        .wander(WANDER_SPEED, MIN_WANDER_DELAY, MAX_WANDER_DELAY)
                        .onStop(entity -> setState(entity, EntityState.APPROACHING))),
                Pair.of(EntityState.APPROACHING, new SkirmishBehavior()
                        .distance(MIN_DISTANCE, MAX_DISTANCE)
                        .speed(SKIRMISH_SPEED)
                        .until((entity, target) -> this.attack(target, bite) != null)
                        .onStop(entity -> {
                            LivingEntity target = entity.getValidAttackTarget();
                            EntityState attack = target != null ? this.attack(target, bite) : EntityState.IDLING;
                            setState(entity, attack != null ? attack : EntityState.APPROACHING);
                        })),
                Pair.of(EntityState.THROWING_ROCK, new RockThrowBehavior(ROCK_THROW_TICKS, ROCK_RELEASE_TICK)
                        .digging(ROCK_DIG_FROM_TICK, ROCK_DIG_TO_TICK)
                        .releasePoint(ROCK_RELEASE_DISTANCE, ROCK_RELEASE_HEIGHT)
                        .spell(Spell.BLACK_GOBBALL_ROCK)
                        .rockScale(ROCK_SCALE)
                        .onStart(entity -> {
                            ActionPoints.spend(entity, Spell.BLACK_GOBBALL_ROCK.actionPoints());
                            entity.setDelayedEvent(ROCK_SOUND_TICK, () -> playSound(entity, DofusSoundEventRegistry.GOBBALL_ROCK_THROW, 1.2f, ROCK_THROW_PITCH));
                        })
                        .onStop(entity -> setState(entity, entity.getValidAttackTarget() != null ? EntityState.APPROACHING : EntityState.IDLING))),
                Pair.of(EntityState.ATTACKING, bite)
        );
    }

    /**
     * Bites a target that caught it, throws its rock at one in range, if it has the action points, unless it bit a
     * moment ago: null to keep its distance meanwhile.
     */
    @Nullable
    private EntityState attack(LivingEntity target, BiteBehavior bite) {
        if (this.level().getGameTime() < this.nextAttackTime) {
            return null;
        }
        if (ChaseBehavior.gap(this, target) <= BITE_START_DISTANCE) {
            return bite.canStart(this) ? EntityState.ATTACKING : null;
        }
        return canThrowRock(this, target) ? EntityState.THROWING_ROCK : null;
    }

    /** It has the action points for its rock, and its target is in range, not too close. */
    private static boolean canThrowRock(DofusMobEntity entity, LivingEntity target) {
        return ActionPoints.canAfford(entity, Spell.BLACK_GOBBALL_ROCK.actionPoints())
                && ChaseBehavior.gap(entity, target) >= MIN_ROCK_GAP && entity.distanceTo(target) <= MAX_ROCK_DISTANCE;
    }

    private static void setState(DofusMobEntity entity, EntityState state) {
        entity.getEntityData().set(STATE, state);
    }

    /** Played by the server so that everyone nearby hears it, even without seeing the animation. */
    private static void playSound(DofusMobEntity entity, SoundEvent sound, float volume, float pitch) {
        entity.level().playSound(null, entity.getX(), entity.getY(), entity.getZ(), sound, SoundSource.HOSTILE, volume,
                pitch * (0.9f + entity.getRandom().nextFloat() * 0.2f));
    }

    @Override
    public void tick() {
        super.tick();

        EntityState state = this.entityData.get(STATE);
        if (state == EntityState.ATTACKING || state == EntityState.THROWING_ROCK) {
            // the whole body faces where it attacks, the client would otherwise turn it slowly behind the head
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
            playSound(this, DofusSoundEventRegistry.GOBBALL_FALL, 1f, 1f);
        }
    }

    @Override
    public void registerControllers(AnimatableManager.ControllerRegistrar controllers) {
        var movementController = new AnimationController<>("movement", ANIMATION_TRANSITION_TICKS, animationState -> {
            EntityState state = this.entityData.get(STATE);
            if (state == EntityState.THROWING_ROCK) {
                return animationState.setAndContinue(ROCK_THROW_ANIM);
            }
            if (!animationState.isMoving()) {
                return animationState.setAndContinue(IDLE_ANIM);
            }
            return animationState.setAndContinue(state == EntityState.IDLING ? WALK_ANIM : RUN_ANIM);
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
        var biteController = new AnimationController<BlackGobballEntity>(BITE_CONTROLLER, 1, animationState -> PlayState.STOP)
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
