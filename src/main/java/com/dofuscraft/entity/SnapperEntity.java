package com.dofuscraft.entity;

import com.dofuscraft.Characteristic;
import com.dofuscraft.entity.ai.Behavior;
import com.dofuscraft.entity.ai.EntityState;
import com.dofuscraft.entity.ai.brain.behavior.CastAtTargetBehavior;
import com.dofuscraft.entity.ai.brain.behavior.FindTargetBehavior;
import com.dofuscraft.fight.Fights;
import com.dofuscraft.particle.ShockwaveParticleEffect;
import com.dofuscraft.registry.DofusSoundEventRegistry;
import com.dofuscraft.spell.ActionPoints;
import com.dofuscraft.spell.Cells;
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
import net.minecraft.core.Holder;
import net.minecraft.core.particles.DustParticleOptions;
import net.minecraft.core.particles.ParticleOptions;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.sounds.SoundSource;
import net.minecraft.util.Mth;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.effect.MobEffect;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.entity.EntitySelector;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.MoverType;
import net.minecraft.world.entity.ai.attributes.AttributeSupplier;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.ai.control.MoveControl;
import net.minecraft.world.entity.ai.navigation.AmphibiousPathNavigation;
import net.minecraft.world.entity.ai.navigation.PathNavigation;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.pathfinder.PathType;
import net.minecraft.world.phys.Vec3;
import org.jetbrains.annotations.Nullable;

import java.util.List;
import java.util.function.BiConsumer;
import java.util.function.BiFunction;

/**
 * The snappers of Dofus 3 (Pichons, monsters 920 to 924): little round fish on two legs, peaceful (they fight the
 * players who attack them, or a mob of their zone, and those of their room in the dungeon), amphibious: they walk on land and swim, never drowning. Each one has
 * an attack and a spell around it, cast every 3 turns, weakening the players nearby in an element and strengthening its
 * allies (see DofusEffectRegistry); each class makes its own brain with the behaviors here.
 */
public abstract class SnapperEntity extends DofusMobEntity implements GeoEntity {
    private static final RawAnimation IDLE_ANIM = RawAnimation.begin().thenLoop("animation.model.idle");
    private static final RawAnimation WALK_ANIM = RawAnimation.begin().thenLoop("animation.model.walk");
    private static final RawAnimation RUN_ANIM = RawAnimation.begin().thenLoop("animation.model.run");
    private static final RawAnimation SWIM_ANIM = RawAnimation.begin().thenLoop("animation.model.swim");
    // the entrance of the boss as it appears (ENTERING, see DofusMobEntity#spawnState)
    private static final RawAnimation SPAWN_ANIM = RawAnimation.begin().thenPlay("animation.model.spawn");
    // its attack and its spell around it, over the movement
    protected static final RawAnimation ATTACK_ANIM = RawAnimation.begin().thenPlay("animation.model.attack");
    protected static final RawAnimation CAST_ANIM = RawAnimation.begin().thenPlay("animation.model.cast");
    protected static final String ATTACK_CONTROLLER = "attack";
    protected static final String ATTACK_TRIGGER = "attack";
    protected static final String CAST_TRIGGER = "cast";
    private static final int ANIMATION_TRANSITION_TICKS = 3;

    protected static final double WANDER_SPEED = 0.4;
    protected static final int MIN_WANDER_DELAY = 60;
    protected static final int MAX_WANDER_DELAY = 160;
    // the zone of its spell around it (2 cells in Dofus): the players there are weakened, its allies strengthened, it
    // included. It casts it again 3 turns later
    public static final double ZONE_RADIUS = Cells.range(2);
    protected static final int CAST_COOLDOWN_TICKS = 3 * Spell.TURN_TICKS;
    // its effects last 2 turns
    public static final int ZONE_EFFECT_TICKS = 2 * Spell.TURN_TICKS;
    // animation.model.cast (rearing up, tools/models/pichons.py) casts it at 0.5 s, on the server 2 ticks later
    protected static final int CAST_TICKS = 26;
    protected static final int CAST_RELEASE_TICK = 12;
    // where its mouth is, in blocks in front of its feet and above the ground
    protected static final double MOUTH_DISTANCE = 0.5;
    protected static final double MOUTH_HEIGHT = 0.45;

    private final AnimatableInstanceCache geoCache = GeckoLibUtil.createInstanceCache(this);
    // when it can cast its spell around it again, in game time
    protected long nextCastTime;
    // client side: when it was last heard stepping
    private int lastStepTick = -100;

    protected SnapperEntity(EntityType<? extends SnapperEntity> entityType, Level world) {
        super(entityType, world);
        this.moveControl = new AmphibiousMoveControl(this);
        this.setPathfindingMalus(PathType.WATER, 0);
        this.setPathfindingMalus(PathType.WATER_BORDER, 0);
    }

    /** Its grades and movement points. */
    public static AttributeSupplier.Builder createSnapperAttributes(List<MobGrade> grades, int movementPoints) {
        return createDofusMobAttributes()
                .add(Attributes.MAX_HEALTH, grades.getFirst().health())
                .add(Characteristic.MOVEMENT_POINTS.getAttribute(), movementPoints);
    }

    // --- amphibious -----------------------------------------------------------------------------------------------

    @Override
    protected PathNavigation createNavigation(Level world) {
        return new AmphibiousPathNavigation(this, world);
    }

    @Override
    public boolean canBreatheUnderwater() {
        return true;
    }

    @Override
    public boolean isPushedByFluid() {
        return false;
    }

    /** Swims where its move control drives it, neither sinking nor floating up (see AmphibiousMoveControl). */
    @Override
    protected void travelInWater(Vec3 input, double baseGravity, boolean isFalling, double oldY) {
        this.moveRelative(this.getSpeed(), input);
        this.move(MoverType.SELF, this.getDeltaMovement());
        this.setDeltaMovement(this.getDeltaMovement().scale(WATER_DRAG));
    }

    // it keeps this part of its speed every tick in the water
    private static final double WATER_DRAG = 0.9;

    /**
     * Swims in the water like a fish, straight to where its path goes, up and down too, as fast as it runs on the
     * ground; walks and jumps up the blocks on land like any mob. Out of the water a jump gets it over the edge of the
     * bank.
     */
    private static final class AmphibiousMoveControl extends MoveControl<SnapperEntity> {
        // on the ground, a mob moves 2.2 x speed² blocks per tick (see MovementPoints)
        private static final double GROUND_FACTOR = 2.2;

        private AmphibiousMoveControl(SnapperEntity mob) {
            super(mob);
        }

        @Override
        public void tick() {
            if (!this.mob.isInWater()) {
                super.tick();
                return;
            }
            // where it goes is told again every tick, by its path or by its chase, straight at its target once close
            if (this.operation != Operation.MOVE_TO) {
                this.mob.setSpeed(0);
                this.mob.setXxa(0);
                this.mob.setYya(0);
                this.mob.setZza(0);
                return;
            }
            this.operation = Operation.WAIT;
            double dx = this.wantedX - this.mob.getX(), dy = this.wantedY - this.mob.getY(), dz = this.wantedZ - this.mob.getZ();
            double horizontal = Math.sqrt(dx * dx + dz * dz);
            if (horizontal * horizontal + dy * dy < MIN_SPEED_SQR) {
                this.mob.setSpeed(0);
                this.mob.setZza(0);
                this.mob.setYya(0);
                return;
            }
            float yaw = (float) (Mth.atan2(dz, dx) * Mth.RAD_TO_DEG) - 90;
            this.mob.setYRot(this.rotlerp(this.mob.getYRot(), yaw, MAX_TURN));
            this.mob.yBodyRot = this.mob.getYRot();
            this.mob.yHeadRot = this.mob.getYRot();
            // as fast as on the ground: what it gains each tick, its speed with the drag of the water staying at that
            double speed = this.speedModifier * this.mob.getAttributeValue(Attributes.MOVEMENT_SPEED);
            float push = (float) (GROUND_FACTOR * speed * speed * (1 - WATER_DRAG) / WATER_DRAG);
            double pitch = Math.atan2(dy, horizontal);
            this.mob.setSpeed(push);
            this.mob.setZza((float) Math.cos(pitch));
            this.mob.setYya((float) Math.sin(pitch));
            if (this.mob.horizontalCollision) {
                // out onto the bank
                this.mob.getJumpControl().jump();
            }
        }
    }

    // --- its brain ------------------------------------------------------------------------------------------------

    /**
     * Strolls around until it is in a fight (peaceful), then goes at the player it fights (APPROACHING, which each one
     * does its way: it chases its target or keeps its distance, until {@link #act} finds something to do to it).
     */
    protected static Pair<EntityState, Behavior> lookForTarget() {
        return Pair.of(EntityState.IDLING, new FindTargetBehavior()
                .wander(WANDER_SPEED, MIN_WANDER_DELAY, MAX_WANDER_DELAY)
                .onStop(entity -> setState(entity, EntityState.APPROACHING)));
    }

    /**
     * Does what {@code choose} picks for its target (the state of the behavior doing it), or goes on approaching it
     * when it picks nothing (null); back to looking for a target without one.
     */
    protected static void act(DofusMobEntity entity, BiFunction<DofusMobEntity, LivingEntity, EntityState> choose) {
        LivingEntity target = entity.getValidAttackTarget();
        EntityState next = target != null ? choose.apply(entity, target) : EntityState.IDLING;
        setState(entity, next != null ? next : EntityState.APPROACHING);
    }

    /** Back to its target once done with an attack or a spell, or to looking for one. */
    protected static void backToTarget(DofusMobEntity entity) {
        setState(entity, entity.getValidAttackTarget() != null ? EntityState.APPROACHING : EntityState.IDLING);
    }

    /**
     * Its attack at its target (ATTACKING): its animation.model.attack, with this sound, then {@code release} at
     * {@code releaseTick}, turned to its target, e.g. throwing something at it.
     */
    protected static CastAtTargetBehavior attackAt(int ticks, int releaseTick, Spell spell, @Nullable SoundEvent sound,
                                                   BiConsumer<SnapperEntity, LivingEntity> release) {
        CastAtTargetBehavior attack = new CastAtTargetBehavior(ticks, releaseTick, spell,
                (entity, target) -> release.accept((SnapperEntity) entity, target));
        attack.onStart(entity -> {
            ((SnapperEntity) entity).triggerAnim(ATTACK_CONTROLLER, ATTACK_TRIGGER);
            if (sound != null) {
                playSound(entity, sound, 1f, 1f);
            }
        }).onStop(SnapperEntity::backToTarget);
        return attack;
    }

    /**
     * Its spell around it (CASTING): its animation.model.cast, with this sound, then {@code release} at
     * {@code releaseTick} with whether it is a critical hit. It can cast it again 3 turns later (see
     * {@link #isCastReady}).
     */
    protected static CastAtTargetBehavior castAround(int ticks, int releaseTick, Spell spell, @Nullable SoundEvent sound,
                                                     BiConsumer<SnapperEntity, Boolean> release) {
        CastAtTargetBehavior cast = new CastAtTargetBehavior(ticks, releaseTick, spell, (entity, target) -> {
            SnapperEntity snapper = (SnapperEntity) entity;
            release.accept(snapper, snapper.rollCritical(spell));
        });
        cast.onStart(entity -> {
            SnapperEntity snapper = (SnapperEntity) entity;
            snapper.nextCastTime = snapper.level().getGameTime() + CAST_COOLDOWN_TICKS;
            snapper.triggerAnim(ATTACK_CONTROLLER, CAST_TRIGGER);
            if (sound != null) {
                playSound(entity, sound, 1f, 1f);
            }
        }).onStop(SnapperEntity::backToTarget);
        return cast;
    }

    protected static void setState(DofusMobEntity entity, EntityState state) {
        entity.getEntityData().set(STATE, state);
    }

    /** Played by the server so that everyone nearby hears it, even without seeing the animation. */
    protected static void playSound(DofusMobEntity entity, SoundEvent sound, float volume, float pitch) {
        entity.level().playSound(null, entity.getX(), entity.getY(), entity.getZ(), sound, SoundSource.HOSTILE, volume,
                pitch * (0.9f + entity.getRandom().nextFloat() * 0.2f));
    }

    /** Where its mouth is: in front of its feet, at the height of its mouth. */
    protected Vec3 mouth() {
        return this.position().add(Vec3.directionFromRotation(0, this.getYRot()).scale(MOUTH_DISTANCE)).add(0, MOUTH_HEIGHT, 0);
    }

    /** Whether its spell around it is ready again (3 turns after the last one), and it has the action points for it. */
    protected static boolean isCastReady(DofusMobEntity entity, Spell spell) {
        return entity instanceof SnapperEntity snapper && snapper.level().getGameTime() >= snapper.nextCastTime
                && ActionPoints.canAfford(entity, spell.actionPoints());
    }

    /** Whether it can throw something at its target from where it stands: in range, seen. */
    protected static boolean canThrowAt(DofusMobEntity entity, LivingEntity target, double minDistance, double maxDistance) {
        double distance = entity.distanceTo(target);
        return distance >= minDistance && distance <= maxDistance && entity.hasLineOfSight(target);
    }

    /** Whether a spell is a critical hit, with the Critical of the mob. */
    protected boolean rollCritical(Spell spell) {
        return this.random.nextInt(100) < SpellDamage.criticalChance(this, spell.ranks().getFirst());
    }

    /** The players fighting within this radius of it, in survival or adventure. */
    protected List<Player> playersAround(double radius) {
        return this.level().getEntitiesOfClass(Player.class, this.getBoundingBox().inflate(radius), player -> player.isAlive()
                && EntitySelector.NO_CREATIVE_OR_SPECTATOR.test(player) && player.distanceTo(this) <= radius);
    }

    /** Its allies within this radius of it, itself included: the mobs of Dofus. */
    protected List<DofusMobEntity> alliesAround(double radius) {
        return this.level().getEntitiesOfClass(DofusMobEntity.class, this.getBoundingBox().inflate(radius),
                mob -> mob.isAlive() && mob.distanceTo(this) <= radius);
    }

    /**
     * Weakens the players in its zone with this effect for 2 turns, 2 levels of it, 3 on a critical hit: they get into
     * its fight.
     */
    protected void weakenAround(Holder<MobEffect> effect, boolean critical) {
        for (Player player : this.playersAround(ZONE_RADIUS)) {
            player.addEffect(new MobEffectInstance(effect, ZONE_EFFECT_TICKS, critical ? 2 : 1), this);
            if (player instanceof ServerPlayer serverPlayer) {
                Fights.engage(this, serverPlayer);
            }
        }
    }

    /** Strengthens its allies in its zone, itself included, with this effect for 2 turns, at this level. */
    protected void strengthenAround(Holder<MobEffect> effect, int amplifier) {
        for (DofusMobEntity ally : this.alliesAround(ZONE_RADIUS)) {
            ally.addEffect(new MobEffectInstance(effect, ZONE_EFFECT_TICKS, amplifier), this);
        }
    }

    /** What its spell around it looks like: a ring on the ground at the edge of its zone, of this color. */
    protected void showZone(ServerLevel world, int color, @Nullable ParticleOptions particle) {
        world.sendParticles(new ShockwaveParticleEffect((float) ZONE_RADIUS, 0.6f, 12, 0, 1, 0), this.getX(), this.getY() + 0.2,
                this.getZ(), 1, 0, 0, 0, 0);
        DustParticleOptions dust = new DustParticleOptions(color, 1.5f);
        for (int k = 0; k < 32; k++) {
            double angle = Math.PI * 2 * k / 32;
            world.sendParticles(dust, this.getX() + Math.cos(angle) * ZONE_RADIUS, this.getY() + 0.2,
                    this.getZ() + Math.sin(angle) * ZONE_RADIUS, 1, 0.05, 0.05, 0.05, 0);
        }
        if (particle != null) {
            world.sendParticles(particle, this.getX(), this.getY() + 0.6, this.getZ(), 30, ZONE_RADIUS / 3, 0.4, ZONE_RADIUS / 3, 0.05);
        }
    }

    @Override
    public void tick() {
        super.tick();

        EntityState state = this.entityData.get(STATE);
        if (state == EntityState.ATTACKING || state == EntityState.CASTING) {
            // the whole body faces where it attacks, the client would otherwise turn it slowly behind the head
            this.setYBodyRot(this.getYRot());
            this.setYHeadRot(this.getYRot());
        }
    }

    // --- sounds ---------------------------------------------------------------------------------------------------

    /** A step of its walk or its run, played by the client in time with the animation. */
    protected SoundEvent getStepSound(boolean running) {
        return DofusSoundEventRegistry.SNAPPER_STEP;
    }

    /**
     * At least this many ticks between two of its steps heard: the longer sounds of a whole stride (the run of the blue
     * one, the clown shoes of the kloon one) are played once per stride, not on each foot.
     */
    protected int getStepSoundGap(boolean running) {
        return 0;
    }

    @Override
    @Nullable
    protected SoundEvent getAmbientSound() {
        return null;
    }

    @Override
    protected SoundEvent getHurtSound(DamageSource source) {
        return DofusSoundEventRegistry.SNAPPER_HURT;
    }

    @Override
    protected SoundEvent getDeathSound() {
        return DofusSoundEventRegistry.SNAPPER_DEATH;
    }

    // --- animations -----------------------------------------------------------------------------------------------

    @Override
    public void registerControllers(AnimatableManager.ControllerRegistrar controllers) {
        var movementController = new AnimationController<>("movement", ANIMATION_TRANSITION_TICKS, animationState -> {
            if (this.entityData.get(STATE) == EntityState.ENTERING) {
                return animationState.setAndContinue(SPAWN_ANIM);
            }
            if (this.isInWater()) {
                return animationState.setAndContinue(SWIM_ANIM);
            }
            if (!animationState.isMoving()) {
                return animationState.setAndContinue(IDLE_ANIM);
            }
            return animationState.setAndContinue(this.entityData.get(STATE) == EntityState.IDLING ? WALK_ANIM : RUN_ANIM);
        }).setSoundKeyframeHandler(event -> {
            // the steps of animation.model.walk and animation.model.run; the other sounds are played by the server
            String sound = event.keyframeData().getSound();
            boolean running = "run".equals(sound);
            if ((running || "walk".equals(sound)) && this.tickCount - this.lastStepTick >= this.getStepSoundGap(running)) {
                this.lastStepTick = this.tickCount;
                this.level().playLocalSound(this.getX(), this.getY(), this.getZ(), this.getStepSound(running),
                        SoundSource.HOSTILE, running ? 0.45f : 0.3f, 0.9f + this.random.nextFloat() * 0.2f, false);
            }
        });
        // after the movement one, so that its bones win over the ones of the walk and the run
        var attackController = new AnimationController<SnapperEntity>(ATTACK_CONTROLLER, 1, animationState -> PlayState.STOP)
                .triggerableAnim(ATTACK_TRIGGER, ATTACK_ANIM)
                .triggerableAnim(CAST_TRIGGER, CAST_ANIM);
        this.addTriggers(attackController);
        controllers.add(movementController, attackController);
    }

    /** More animations its attack controller can play, triggered by the server. */
    protected void addTriggers(AnimationController<SnapperEntity> attackController) {
    }

    @Override
    public AnimatableInstanceCache getAnimatableInstanceCache() {
        return this.geoCache;
    }
}
