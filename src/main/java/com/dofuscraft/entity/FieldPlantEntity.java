package com.dofuscraft.entity;

import com.dofuscraft.Characteristic;
import com.dofuscraft.entity.ai.Behavior;
import com.dofuscraft.entity.ai.EntityState;
import com.dofuscraft.entity.ai.brain.behavior.BiteBehavior;
import com.dofuscraft.entity.ai.brain.behavior.CastAtTargetBehavior;
import com.dofuscraft.entity.ai.brain.behavior.FindTargetBehavior;
import com.dofuscraft.entity.spell.PlantSpellFxEntity;
import com.dofuscraft.fight.Fights;
import com.dofuscraft.fight.PointsRemoval;
import com.dofuscraft.registry.DofusEntityRegistry;
import com.dofuscraft.registry.DofusSoundEventRegistry;
import com.dofuscraft.spell.ActionPoints;
import com.dofuscraft.spell.PushDamage;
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
import net.minecraft.core.particles.BlockParticleOption;
import net.minecraft.core.particles.DustParticleOptions;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.network.protocol.game.ClientboundSetEntityMotionPacket;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.sounds.SoundSource;
import net.minecraft.util.Mth;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.entity.EntitySelector;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.attributes.AttributeSupplier;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;
import org.jetbrains.annotations.Nullable;

import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.function.BiConsumer;
import java.util.function.BiFunction;

/**
 * The plants of the fields of Dofus 3 (Plantes des champs, monsters 48, 78, 79, 4820, 4821 and their boss 799): the
 * mobs of the Champs d'Astrub and of the Grange du Tournesol Affamé, level 16 to 20. Peaceful, they fight the players
 * who attack them (or a mob of their zone), and those of their room in the dungeon. Each one has two spells, its attack (animation.model.attack) and another one
 * (animation.model.cast), made by tools/models/field_plants.py; each class makes its own brain with the behaviors here.
 */
public abstract class FieldPlantEntity extends DofusMobEntity implements GeoEntity {
    private static final RawAnimation IDLE_ANIM = RawAnimation.begin().thenLoop("animation.model.idle");
    private static final RawAnimation WALK_ANIM = RawAnimation.begin().thenLoop("animation.model.walk");
    private static final RawAnimation RUN_ANIM = RawAnimation.begin().thenLoop("animation.model.run");
    // its two spells, over the movement
    protected static final RawAnimation ATTACK_ANIM = RawAnimation.begin().thenPlay("animation.model.attack");
    protected static final RawAnimation CAST_ANIM = RawAnimation.begin().thenPlay("animation.model.cast");
    // the entrance of the boss as it appears (ENTERING, see DofusMobEntity#spawnState)
    private static final RawAnimation SPAWN_ANIM = RawAnimation.begin().thenPlay("animation.model.spawn");
    protected static final String ATTACK_CONTROLLER = "attack";
    protected static final String ATTACK_TRIGGER = "attack";
    protected static final String CAST_TRIGGER = "cast";
    private static final int ANIMATION_TRANSITION_TICKS = 3;

    /** A cell of Dofus, in blocks, for the ranges and the zones of their spells. */
    protected static final double CELL = 2;
    // the upward speed of a push or a pull (see knock) at the size of a player, and how far it carries for a horizontal
    // speed of 1 (airborne then sliding: the same for a tiny player, his gravity shrunk as much)
    private static final double KNOCK_LIFT = 0.3;
    private static final double KNOCK_CARRY = 4.8;
    protected static final double WANDER_SPEED = 0.4;
    protected static final int MIN_WANDER_DELAY = 60;
    protected static final int MAX_WANDER_DELAY = 160;
    // the spells cast again only a few turns later in Dofus (relance), and the ones cast once per turn
    protected static final int ONCE_A_TURN_TICKS = Spell.TURN_TICKS;
    // the grass of the dandelions, the one of Incarnam too (see savageGrass): on the players this close; the light of their
    // flash, white to pale gold in Dofus
    private static final double SAVAGE_GRASS_RADIUS = 1.3;
    private static final int FLASH_COLOR = 0xFFF3B0;
    // where its mouth is, in blocks in front of its feet and above the ground (see mouth)
    protected double mouthDistance = 0.4;
    protected double mouthHeight = 0.7;

    private final AnimatableInstanceCache geoCache = GeckoLibUtil.createInstanceCache(this);
    // when it can cast its spells again, in game time: the ones cast once a turn or every few turns
    private final Map<Spell, Long> readyTimes = new HashMap<>();
    // client side: when it was last heard stepping
    private int lastStepTick = -100;

    protected FieldPlantEntity(EntityType<? extends FieldPlantEntity> entityType, Level world) {
        super(entityType, world);
    }

    /** Its grades and movement points. */
    public static AttributeSupplier.Builder createPlantAttributes(List<MobGrade> grades, int movementPoints) {
        return createDofusMobAttributes()
                .add(Attributes.MAX_HEALTH, grades.getFirst().health())
                .add(Characteristic.MOVEMENT_POINTS.getAttribute(), movementPoints);
    }

    // --- its brain ------------------------------------------------------------------------------------------------

    /**
     * Strolls around until it is in a fight (peaceful), then goes at the player it fights (APPROACHING, which each one
     * does its way, until {@link #act} finds something to do to it).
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

    /** Back to its target once done with a spell, or to looking for one. */
    protected static void backToTarget(DofusMobEntity entity) {
        setState(entity, entity.getValidAttackTarget() != null ? EntityState.APPROACHING : EntityState.IDLING);
    }

    /**
     * A spell at its target from where it stands: this animation (ATTACK_TRIGGER or CAST_TRIGGER) with this sound, then
     * {@code release} at {@code releaseTick}, turned to its target. If {@code cooldown} is more than 0, it can cast it
     * again that many ticks later only (see {@link #isCastReady}).
     */
    protected static <T extends FieldPlantEntity> CastAtTargetBehavior castAt(int ticks, int releaseTick, Spell spell, String trigger,
                                                                               int cooldown, @Nullable SoundEvent sound,
                                                                               BiConsumer<T, LivingEntity> release) {
        @SuppressWarnings("unchecked")
        CastAtTargetBehavior cast = new CastAtTargetBehavior(ticks, releaseTick, spell,
                (entity, target) -> release.accept((T) entity, target));
        cast.onStart(entity -> {
            FieldPlantEntity plant = (FieldPlantEntity) entity;
            if (cooldown > 0) {
                plant.cooldown(spell, cooldown);
            }
            plant.triggerAnim(ATTACK_CONTROLLER, trigger);
            if (sound != null) {
                playSound(entity, sound, 1f, 1f);
            }
        }).onStop(FieldPlantEntity::backToTarget);
        return cast;
    }

    /**
     * Its attack in melee, dodged by stepping away (see BiteBehavior): the attack animation with this sound and its
     * voice, the blow at {@code strikeTick} on what is still within {@code reach} in front of it, then {@code onHit} on
     * the target it struck.
     */
    protected static BiteBehavior strike(int ticks, int strikeTick, Spell spell, double reach, double knockback,
                                         @Nullable SoundEvent sound, @Nullable SoundEvent voice,
                                         @Nullable BiteBehavior.HitCallback onHit) {
        return strike(ATTACK_TRIGGER, ticks, strikeTick, spell, reach, knockback, sound, voice, onHit);
    }

    /** The same with another animation than its attack: the one of this trigger (see addTriggers). */
    protected static BiteBehavior strike(String trigger, int ticks, int strikeTick, Spell spell, double reach, double knockback,
                                         @Nullable SoundEvent sound, @Nullable SoundEvent voice,
                                         @Nullable BiteBehavior.HitCallback onHit) {
        BiteBehavior strike = new BiteBehavior(ticks, strikeTick)
                .reach(reach, 60)
                .spell(spell, knockback)
                .onBite((entity, struck) -> {
                    if (struck) {
                        playSound(entity, DofusSoundEventRegistry.FIELD_PLANT_HURT, 0.7f, 1.1f);
                    }
                })
                .onHit((entity, target, hit) -> {
                    if (target instanceof Player player) {
                        ((FieldPlantEntity) entity).engage(player);
                    }
                    if (onHit != null) {
                        onHit.accept(entity, target, hit);
                    }
                });
        strike.onStart(entity -> {
            ((FieldPlantEntity) entity).triggerAnim(ATTACK_CONTROLLER, trigger);
            if (sound != null) {
                playSound(entity, sound, 1f, 1f);
            }
            if (voice != null) {
                playSound(entity, voice, 0.8f, 1f);
            }
        }).onStop(FieldPlantEntity::backToTarget);
        return strike;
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
    public Vec3 mouth() {
        return this.position().add(Vec3.directionFromRotation(0, this.getYRot()).scale(this.mouthDistance)).add(0, this.mouthHeight, 0);
    }

    /** In front of its feet, this far, on its ground. */
    protected Vec3 ahead(double distance) {
        return this.position().add(Vec3.directionFromRotation(0, this.getYRot()).scale(distance));
    }

    /** Whether this spell, cast every few turns or once a turn, is ready again, and it has the action points for it. */
    protected static boolean isCastReady(DofusMobEntity entity, Spell spell) {
        return entity instanceof FieldPlantEntity plant && plant.level().getGameTime() >= plant.readyTimes.getOrDefault(spell, 0L)
                && ActionPoints.canAfford(entity, spell.actionPoints());
    }

    /** It can cast this spell again that many ticks later only. */
    protected void cooldown(Spell spell, int ticks) {
        this.readyTimes.put(spell, this.level().getGameTime() + ticks);
    }

    /** In how many ticks it can cast this spell again, 0 when it can, whatever action points it has. */
    protected int cooldownLeft(Spell spell) {
        return (int) Math.max(0, this.readyTimes.getOrDefault(spell, 0L) - this.level().getGameTime());
    }

    /** Whether it can cast at its target from where it stands: in range, seen. */
    protected static boolean canCastAt(DofusMobEntity entity, LivingEntity target, double minDistance, double maxDistance) {
        double distance = entity.distanceTo(target);
        return distance >= minDistance && distance <= maxDistance && entity.hasLineOfSight(target);
    }

    /** The players fighting within this radius of a point, in survival or adventure. */
    protected List<Player> playersAround(Vec3 center, double radius) {
        return this.level().getEntitiesOfClass(Player.class, new AABB(center, center).inflate(radius, 2, radius),
                player -> player.isAlive() && EntitySelector.NO_CREATIVE_OR_SPECTATOR.test(player)
                        && horizontalDistance(player.position(), center) <= radius + player.getBbWidth() / 2
                        && Math.abs(player.getY() - center.y) < 2);
    }

    protected static double horizontalDistance(Vec3 a, Vec3 b) {
        return Math.hypot(a.x - b.x, a.z - b.z);
    }

    /**
     * Pushes (or pulls, toward it) a player this many blocks along a horizontal direction: thrown up a little, at the
     * size of the player, then sliding.
     */
    protected void knock(Player player, Vec3 direction, double blocks) {
        Vec3 flat = new Vec3(direction.x, 0, direction.z);
        if (flat.lengthSqr() < 1.0E-8 || blocks <= 0) {
            return;
        }
        Vec3 speed = flat.normalize().scale(blocks / KNOCK_CARRY);
        player.setDeltaMovement(speed.x, KNOCK_LIFT * player.getScale(), speed.z);
        player.needsSync = true;
        // sent at once to his own client, which moves him: a hit does it too, but a pull may come without damage, and
        // only a tick later, the server having slowed him down by half meanwhile
        if (player instanceof ServerPlayer thrown) {
            thrown.connection.send(new ClientboundSetEntityMotionPacket(thrown));
            thrown.syncVelocity = false;
        }
    }

    /**
     * Pushes a player back that many cells that way, as far as he doesn't resist it: hurt by what he bumps into before
     * the end (see PushDamage).
     */
    protected void pushBack(Player player, Vec3 direction, double cells) {
        double pushed = cells * (1 - Mth.clamp(player.getAttributeValue(Attributes.KNOCKBACK_RESISTANCE), 0, 1));
        if (pushed > 0) {
            this.knock(player, direction, pushed * CELL);
            PushDamage.thrown(player, this, pushed);
        }
    }

    /** Its allies within this radius of it, itself included: the mobs of Dofus. */
    protected List<DofusMobEntity> alliesAround(double radius) {
        return this.level().getEntitiesOfClass(DofusMobEntity.class, this.getBoundingBox().inflate(radius),
                mob -> mob.isAlive() && mob.distanceTo(this) <= radius);
    }

    /** Its poisoned petal just hit this player: what else it does to them (see PlantProjectileEntity). */
    void poisoned(Player player) {
    }

    /**
     * Herbe Sauvage, this spell, of the dandelions: a flash of light around it, with its voice, and the grass sprouts
     * there, bursting out PlantSpellFxEntity#SAVAGE_GRASS_SHOT_TICKS later on the players still in it.
     */
    protected void savageGrass(Spell spell, Vec3 at, SoundEvent voice) {
        ServerLevel world = this.serverLevel();
        if (world == null) {
            return;
        }
        playSound(this, voice, 0.8f, 1f);
        // its flash: a glow on its puffball, a ring of light spreading from it
        double y = this.getY() + this.getBbHeight() * 0.65;
        world.sendParticles(new DustParticleOptions(FLASH_COLOR, 1.6f), this.getX(), y, this.getZ(), 12, 0.35, 0.35, 0.35, 0);
        for (int k = 0; k < 16; k++) {
            double angle = Math.PI * 2 * k / 16;
            world.sendParticles(ParticleTypes.END_ROD, this.getX(), y, this.getZ(), 0, Math.cos(angle), 0, Math.sin(angle), 0.12);
        }
        PlantSpellFxEntity.play(world, DofusEntityRegistry.SAVAGE_GRASS, at, this.random.nextFloat() * 360);
        world.playSound(null, at.x, at.y, at.z, DofusSoundEventRegistry.EVIL_DANDELION_SAVAGE_GRASS, SoundSource.HOSTILE, 1f, 1f);
        this.setDelayedEvent(PlantSpellFxEntity.SAVAGE_GRASS_SHOT_TICKS, () -> {
            if (!this.isAlive()) {
                return;
            }
            world.sendParticles(new BlockParticleOption(ParticleTypes.BLOCK, Blocks.SHORT_GRASS.defaultBlockState()), at.x, at.y + 0.3,
                    at.z, 16, SAVAGE_GRASS_RADIUS / 2, 0.15, SAVAGE_GRASS_RADIUS / 2, 0.1);
            for (Player player : this.playersAround(at, SAVAGE_GRASS_RADIUS)) {
                this.savageGrassHit(world, spell, player);
            }
        });
    }

    /** Fire damage, its movement points taken off for a turn, one more on a critical hit: the player gets into its fight. */
    private void savageGrassHit(ServerLevel world, Spell spell, Player player) {
        SpellDamage.Hit hit = SpellDamage.cast(this, player, spell, this.damageSources().mobAttack(this));
        Spell.Removal removal = spell.removal();
        if (removal != null) {
            int amount = removal.amount() + (hit.critical() ? 1 : 0);
            PointsRemoval.takeOff(player, new Spell.Removal(removal.points(), amount, removal.ticks()), this);
        }
        world.sendParticles(ParticleTypes.FLAME, player.getX(), player.getY() + 0.6, player.getZ(), 10, 0.3, 0.3, 0.3, 0.02);
        this.engage(player);
    }

    /**
     * Hits a player with a spell, with its characteristics: the damage of the spell in its element, and the points it
     * takes off; the player gets into its fight. Returns the hit.
     */
    protected SpellDamage.Hit hit(Player player, Spell spell) {
        SpellDamage.Hit hit = SpellDamage.cast(this, player, spell, this.damageSources().mobAttack(this));
        Spell.Removal removal = spell.removal();
        if (removal != null) {
            PointsRemoval.takeOff(player, removal, this);
        }
        this.engage(player);
        return hit;
    }

    /** The player gets into its fight. */
    protected void engage(Player player) {
        if (player instanceof ServerPlayer serverPlayer && this.isAlive()) {
            Fights.engage(this, serverPlayer);
        }
    }

    /** A roll of a spell of the mob: whether it is a critical hit, with its Critical. */
    protected boolean rollCritical(Spell spell) {
        return this.random.nextInt(100) < SpellDamage.criticalChance(this, spell.ranks().getFirst());
    }

    /** A value of a spell rolled for it, with its characteristics in this element, before the resistances. */
    protected int rollValue(Spell spell, boolean critical) {
        Spell.Rank rank = spell.ranks().getFirst();
        int base = critical
                ? this.random.nextIntBetweenInclusive(rank.minCriticalDamage(), rank.maxCriticalDamage())
                : this.random.nextIntBetweenInclusive(rank.minDamage(), rank.maxDamage());
        return SpellDamage.damage(this, spell.element(), base, critical);
    }

    @Override
    public void tick() {
        super.tick();

        EntityState state = this.entityData.get(STATE);
        if (state == EntityState.ATTACKING || state == EntityState.CASTING || state == EntityState.STOMPING
                || state == EntityState.PREPARING_CHARGE || state == EntityState.SPINNING || state == EntityState.SPITTING
                || state == EntityState.SUMMONING) {
            // the whole body faces where it casts, the client would otherwise turn it slowly behind the head
            this.setYBodyRot(this.getYRot());
            this.setYHeadRot(this.getYRot());
        }
    }

    // --- sounds ---------------------------------------------------------------------------------------------------

    /** A step of its walk or its run, played by the client in time with the animation; null for none. */
    @Nullable
    protected abstract SoundEvent getStepSound(boolean running);

    /** At least this many ticks between two of its steps heard: once per stride for the longer sounds. */
    protected int getStepSoundGap(boolean running) {
        return 2;
    }

    @Override
    @Nullable
    protected SoundEvent getAmbientSound() {
        return null;
    }

    @Override
    protected SoundEvent getHurtSound(DamageSource source) {
        return DofusSoundEventRegistry.FIELD_PLANT_HURT;
    }

    @Override
    protected SoundEvent getDeathSound() {
        return DofusSoundEventRegistry.FIELD_PLANT_DEATH;
    }

    /** What it cries out as it is hurt, over the blow (getHurtSound); null for nothing. */
    @Nullable
    protected SoundEvent getHurtVoice() {
        return null;
    }

    /** What it cries out as it dies, over its death (getDeathSound); null for nothing. */
    @Nullable
    protected SoundEvent getDeathVoice() {
        return null;
    }

    @Override
    protected void playHurtSound(DamageSource source) {
        super.playHurtSound(source);
        SoundEvent voice = this.getHurtVoice();
        if (voice != null) {
            this.makeSound(voice);
        }
    }

    @Override
    public void die(DamageSource source) {
        SoundEvent voice = this.getDeathVoice();
        if (voice != null && !this.isRemoved() && !this.dead) {
            this.makeSound(voice);
        }
        super.die(source);
    }

    // --- animations -----------------------------------------------------------------------------------------------

    @Override
    public void registerControllers(AnimatableManager.ControllerRegistrar controllers) {
        var movementController = new AnimationController<>("movement", ANIMATION_TRANSITION_TICKS, animationState -> {
            EntityState state = this.entityData.get(STATE);
            // its entrance from its first frame at once, out of sight: not from where it stands at rest
            animationState.controller().setTransitionTicks(state == EntityState.ENTERING ? 0 : ANIMATION_TRANSITION_TICKS);
            RawAnimation animation = this.stateAnimation(state);
            if (animation != null) {
                return animationState.setAndContinue(animation);
            }
            if (!animationState.isMoving()) {
                return animationState.setAndContinue(IDLE_ANIM);
            }
            return animationState.setAndContinue(state == EntityState.IDLING ? WALK_ANIM : this.runAnimation());
        }).setSoundKeyframeHandler(event -> {
            // the steps of animation.model.walk and animation.model.run; the other sounds are played by the server
            String sound = event.keyframeData().getSound();
            boolean running = "run".equals(sound);
            SoundEvent step = this.getStepSound(running);
            if ((running || "walk".equals(sound)) && step != null
                    && this.tickCount - this.lastStepTick >= this.getStepSoundGap(running)) {
                this.lastStepTick = this.tickCount;
                this.level().playLocalSound(this.getX(), this.getY(), this.getZ(), step, SoundSource.HOSTILE,
                        running ? 0.45f : 0.3f, 0.9f + this.random.nextFloat() * 0.2f, false);
            }
        });
        // after the movement one, so that its bones win over the ones of the walk and the run
        var attackController = new AnimationController<FieldPlantEntity>(ATTACK_CONTROLLER, 1, animationState -> PlayState.STOP)
                .triggerableAnim(ATTACK_TRIGGER, ATTACK_ANIM)
                .triggerableAnim(CAST_TRIGGER, CAST_ANIM);
        this.addTriggers(attackController);
        controllers.add(movementController, attackController);
    }

    /** What its whole body does as long as it is in this state, moving or not: its entrance. Null for its moves. */
    @Nullable
    protected RawAnimation stateAnimation(EntityState state) {
        return state == EntityState.ENTERING ? SPAWN_ANIM : null;
    }

    /** How it runs, fighting: another one while it charges for some. */
    protected RawAnimation runAnimation() {
        return RUN_ANIM;
    }

    /** More animations its attack controller can play, triggered by the server. */
    protected void addTriggers(AnimationController<FieldPlantEntity> attackController) {
    }

    @Override
    public AnimatableInstanceCache getAnimatableInstanceCache() {
        return this.geoCache;
    }

    /** The level it is in, on the server: null on a client. */
    @Nullable
    protected ServerLevel serverLevel() {
        return this.level() instanceof ServerLevel world ? world : null;
    }
}
