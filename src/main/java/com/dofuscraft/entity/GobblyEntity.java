package com.dofuscraft.entity;

import com.dofuscraft.Characteristic;
import com.dofuscraft.entity.ai.EntityState;
import com.dofuscraft.entity.ai.brain.behavior.BiteBehavior;
import com.dofuscraft.entity.ai.brain.behavior.ChaseBehavior;
import com.dofuscraft.entity.ai.brain.behavior.FindTargetBehavior;
import com.dofuscraft.entity.ai.brain.behavior.SkirmishBehavior;
import com.dofuscraft.entity.ai.brain.behavior.SpitBehavior;
import com.dofuscraft.registry.DofusEntityRegistry;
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
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.attributes.AttributeSupplier;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.level.Level;
import org.jetbrains.annotations.Nullable;

import java.util.List;

/**
 * The gobblies of Dofus, white and black: small and quick, faster than a walking player, they don't chase their target
 * but keep their distance, 6 to 9 blocks away, and spit slobber at it from up to 12 blocks as soon as they have the
 * action points for it. The white one takes action points off (Bavouille), the black one movement points
 * (Crachouille), see SlobberEntity: a player on the move dodges it. They back away from a player coming at them, and
 * only bite one that caught them. The two are the same mob, told apart by their type.
 */
public class GobblyEntity extends DofusMobEntity implements GeoEntity {
    private static final RawAnimation IDLE_ANIM = RawAnimation.begin().thenLoop("animation.model.idle");
    private static final RawAnimation WALK_ANIM = RawAnimation.begin().thenLoop("animation.model.walk");
    private static final RawAnimation RUN_ANIM = RawAnimation.begin().thenLoop("animation.model.run");
    // only move the head and the body: the legs keep walking or running on the movement controller
    private static final RawAnimation BITE_ANIM = RawAnimation.begin().thenPlay("animation.model.bite");
    private static final RawAnimation SPIT_ANIM = RawAnimation.begin().thenPlay("animation.model.spit");
    private static final String ATTACK_CONTROLLER = "attack";
    private static final String BITE_TRIGGER = "bite";
    private static final String SPIT_TRIGGER = "spit";
    private static final int ANIMATION_TRANSITION_TICKS = 3;

    // 4 movement points, one more than in Dofus: it runs at 4.8 blocks per second (see MovementPoints), faster than a
    // walking player (4.3), not than a sprinting one (5.6). It strolls at 40 % of that
    private static final int MOVEMENT_POINTS = 4;
    private static final double WANDER_SPEED = 0.4;
    private static final int MIN_WANDER_DELAY = 60;
    private static final int MAX_WANDER_DELAY = 160;
    // the distances it keeps from its target, running
    private static final double MIN_DISTANCE = 6;
    private static final double MAX_DISTANCE = 9;
    private static final double SKIRMISH_SPEED = 1;

    // spits from that far at a target it sees, farther than its spell of Dofus (1 to 3 cells, a cell being about 2
    // blocks): its slobber flies 5 ticks plus half a tick per block, 0.4 second to a target 6 blocks away
    private static final double MIN_SPIT_DISTANCE = 2.5;
    private static final double MAX_SPIT_DISTANCE = 12;
    private static final int SPIT_FLIGHT_TICKS = 5;
    private static final double SPIT_FLIGHT_TICKS_PER_BLOCK = 0.5;
    // animation.model.spit: rears its head, then spits at 0.35s like the one of Dofus (frame 8), on the server 2 ticks
    // later, the time for the clients to start the animation. Its sound starts with it
    private static final int SPIT_TICKS = 20;
    private static final int SPIT_RELEASE_TICK = 9;
    // the mouth, in blocks in front of its feet and above the ground
    private static final double MOUTH_DISTANCE = 0.55;
    private static final double MOUTH_HEIGHT = 0.5;

    // bites what caught it, standing: animation.model.bite snaps the mouth shut at 0.35s like the one of Dofus, then it
    // stands still until the end of the bite
    private static final double BITE_START_DISTANCE = 0.5;
    private static final int BITE_TICK = 9;
    private static final int BITE_TICKS = 20;
    private static final double BITE_REACH = 0.8;
    private static final float BITE_HALF_ANGLE = 60;
    private static final double BITE_KNOCKBACK = 0.3;
    // smaller than a gobball: its bite sounds higher
    private static final float BITE_PITCH = 1.25f;

    /**
     * The white gobbly of Dofus 3 (monster 134): level 22 to 30, 5 action points for its spit (3) and its bite of Air
     * (3). Weak to Fire and Water, it resists Earth and Air.
     */
    private static final List<MobGrade> WHITE_GRADES = List.of(
            new MobGrade(22, 3168, 150, 5, 88, 88, 88, 88, 10, 1, 16, -9, -14, 11, 0, 0),
            new MobGrade(24, 3552, 170, 5, 96, 96, 96, 96, 12, 2, 17, -8, -13, 12, 0, 0),
            new MobGrade(26, 3952, 200, 5, 104, 104, 104, 104, 14, 3, 18, -7, -12, 13, 0, 0),
            new MobGrade(28, 4368, 220, 5, 112, 112, 112, 112, 16, 4, 19, -6, -11, 14, 0, 0),
            new MobGrade(30, 4800, 250, 5, 120, 120, 120, 120, 18, 5, 20, -5, -10, 15, 0, 0));
    /**
     * The black gobbly of Dofus 3 (monster 149): the same, its bite of Water. Weak to Earth and Air, it resists Fire
     * and Water.
     */
    private static final List<MobGrade> BLACK_GRADES = List.of(
            new MobGrade(22, 3168, 150, 5, 88, 88, 88, 88, 66, 1, -14, 11, 16, -9, -1, 5),
            new MobGrade(24, 3552, 170, 5, 96, 96, 96, 96, 72, 2, -13, 12, 17, -8, -2, 5),
            new MobGrade(26, 3952, 200, 5, 104, 104, 104, 104, 78, 3, -12, 13, 18, -7, -2, 5),
            new MobGrade(28, 4368, 220, 5, 112, 112, 112, 112, 84, 4, -11, 14, 19, -6, -2, 5),
            new MobGrade(30, 4800, 250, 5, 120, 120, 120, 120, 90, 5, -10, 15, 20, -5, -2, 5));

    private final AnimatableInstanceCache geoCache = GeckoLibUtil.createInstanceCache(this);

    public GobblyEntity(EntityType<GobblyEntity> entityType, Level world) {
        super(entityType, world);
    }

    public static AttributeSupplier.Builder createGobblyAttributes() {
        return createDofusMobAttributes()
                .add(Attributes.MAX_HEALTH, WHITE_GRADES.getFirst().health())
                .add(Characteristic.MOVEMENT_POINTS.getAttribute(), MOVEMENT_POINTS);
    }

    /** The black gobbly, spitting green slobber taking movement points off, or the white one. */
    public boolean isBlack() {
        return this.getType() == DofusEntityRegistry.BLACK_GOBBLY;
    }

    @Override
    protected List<MobGrade> getGrades() {
        return this.isBlack() ? BLACK_GRADES : WHITE_GRADES;
    }

    @Override
    protected void initBrain() {
        // called by the constructor: its type is known, not its fields
        boolean black = this.isBlack();
        SpitBehavior spit = new SpitBehavior(SPIT_TICKS, SPIT_RELEASE_TICK,
                black ? Spell.BLACK_GOBBLY_SLOBBER : Spell.WHITE_GOBBLY_SLOBBER, black)
                .releasePoint(MOUTH_DISTANCE, MOUTH_HEIGHT)
                .flight(SPIT_FLIGHT_TICKS, SPIT_FLIGHT_TICKS_PER_BLOCK);
        spit.onStart(entity -> {
                    ((GobblyEntity) entity).triggerAnim(ATTACK_CONTROLLER, SPIT_TRIGGER);
                    playSound(entity, DofusSoundEventRegistry.GOBBLY_SPIT, 1f, 1f);
                })
                .onStop(entity -> setState(entity, entity.getValidAttackTarget() != null ? EntityState.APPROACHING : EntityState.IDLING));
        BiteBehavior bite = new BiteBehavior(BITE_TICKS, BITE_TICK)
                .reach(BITE_REACH, BITE_HALF_ANGLE)
                .spell(black ? Spell.BLACK_GOBBLY_BITE : Spell.WHITE_GOBBLY_BITE, BITE_KNOCKBACK)
                .onBite((entity, bitten) -> {
                    if (bitten) {
                        playSound(entity, DofusSoundEventRegistry.GOBBALL_BITE_HIT, 0.7f, BITE_PITCH);
                    }
                });
        bite.onStart(entity -> {
                    ((GobblyEntity) entity).triggerAnim(ATTACK_CONTROLLER, BITE_TRIGGER);
                    playSound(entity, DofusSoundEventRegistry.GOBBALL_BITE, 0.8f, BITE_PITCH);
                })
                .onStop(entity -> setState(entity, entity.getValidAttackTarget() != null ? EntityState.APPROACHING : EntityState.IDLING));

        this.brain.setBehaviors(
                // peaceful: it harasses the players who hit it or a mob around it, until they lose it (see Fights)
                Pair.of(EntityState.IDLING, new FindTargetBehavior()
                        .wander(WANDER_SPEED, MIN_WANDER_DELAY, MAX_WANDER_DELAY)
                        .onStop(entity -> setState(entity, EntityState.APPROACHING))),
                Pair.of(EntityState.APPROACHING, new SkirmishBehavior()
                        .distance(MIN_DISTANCE, MAX_DISTANCE)
                        .speed(SKIRMISH_SPEED)
                        .until((entity, target) -> attack(entity, target, spit, bite) != null)
                        .onStop(entity -> {
                            LivingEntity target = entity.getValidAttackTarget();
                            EntityState attack = target != null ? attack(entity, target, spit, bite) : EntityState.IDLING;
                            setState(entity, attack != null ? attack : EntityState.APPROACHING);
                        })),
                Pair.of(EntityState.SPITTING, spit),
                Pair.of(EntityState.ATTACKING, bite)
        );
    }

    /**
     * Bites a target that caught it, spits at one in range that it sees, if it has the action points: null to keep its
     * distance meanwhile.
     */
    @Nullable
    private static EntityState attack(DofusMobEntity entity, LivingEntity target, SpitBehavior spit, BiteBehavior bite) {
        if (ChaseBehavior.gap(entity, target) <= BITE_START_DISTANCE) {
            return bite.canStart(entity) ? EntityState.ATTACKING : null;
        }
        double distance = entity.distanceTo(target);
        if (distance >= MIN_SPIT_DISTANCE && distance <= MAX_SPIT_DISTANCE && spit.canStart(entity) && entity.hasLineOfSight(target)) {
            return EntityState.SPITTING;
        }
        return null;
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
        if (state == EntityState.ATTACKING || state == EntityState.SPITTING) {
            // the whole body faces where it attacks, the client would otherwise turn it slowly behind the head
            this.setYBodyRot(this.getYRot());
            this.setYHeadRot(this.getYRot());
        }
    }

    @Override
    protected SoundEvent getAmbientSound() {
        return this.isBlack() ? DofusSoundEventRegistry.BLACK_GOBBLY_AMBIENT : DofusSoundEventRegistry.WHITE_GOBBLY_AMBIENT;
    }

    @Override
    protected SoundEvent getHurtSound(DamageSource source) {
        return DofusSoundEventRegistry.GOBBLY_HURT;
    }

    @Override
    protected SoundEvent getDeathSound() {
        return DofusSoundEventRegistry.GOBBLY_DEATH;
    }

    @Override
    public void die(DamageSource source) {
        super.die(source);
        // falls on its side: the thud under its cry
        if (!this.level().isClientSide()) {
            playSound(this, DofusSoundEventRegistry.GOBBALL_FALL, 0.8f, 1.2f);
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
                this.playHoofSound(DofusSoundEventRegistry.GOBBLY_RUN, 0.5f);
            } else if ("walk".equals(sound)) {
                this.playHoofSound(DofusSoundEventRegistry.GOBBLY_WALK, 0.35f);
            }
        });
        // after the movement one, so that its head and body win over the ones of the walk and the run
        var attackController = new AnimationController<GobblyEntity>(ATTACK_CONTROLLER, 1, animationState -> PlayState.STOP)
                .triggerableAnim(BITE_TRIGGER, BITE_ANIM)
                .triggerableAnim(SPIT_TRIGGER, SPIT_ANIM);
        controllers.add(movementController, attackController);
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
