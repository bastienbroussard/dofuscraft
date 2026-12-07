package com.dofuscraft.entity;

import com.dofuscraft.entity.ai.EntityState;
import com.dofuscraft.entity.ai.brain.behavior.BiteBehavior;
import com.dofuscraft.entity.ai.brain.behavior.BurrowBehavior;
import com.dofuscraft.entity.ai.brain.behavior.ChaseBehavior;
import com.dofuscraft.registry.DofusEffectRegistry;
import com.dofuscraft.registry.DofusSoundEventRegistry;
import com.dofuscraft.spell.ActionPoints;
import com.dofuscraft.spell.Spell;
import com.geckolib.animation.AnimationController;
import com.geckolib.animation.RawAnimation;
import com.mojang.datafixers.util.Pair;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.attributes.AttributeSupplier;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.Vec3;
import org.jetbrains.annotations.Nullable;

import java.util.List;

/**
 * The white snapper of Dofus 3, the Pichon Blanc (monster 922), a little beluga: it runs at its target and blows a
 * Bouffée d'Air at it, Air damage taking its movement points parry off. Its Nage Terrestre takes it under the ground
 * to a target farther away (see BurrowBehavior), out of reach meanwhile; it comes out next to it, taking Agility off
 * the players around it and giving a movement point to its allies. Resists Air, weak to Earth and Fire.
 */
public class WhiteSnapperEntity extends SnapperEntity {
    private static final List<MobGrade> GRADES = List.of(
            new MobGrade(16, 2112, 90, 6, 64, 64, 64, 64, 48, 10, -9, -9, 10, 50, -1, 0),
            new MobGrade(17, 2278, 99, 6, 68, 68, 68, 68, 51, 12, -7, -7, 12, 54, -1, 0),
            new MobGrade(18, 2448, 110, 6, 72, 72, 72, 72, 54, 14, -5, -5, 14, 58, -1, 0),
            new MobGrade(19, 2622, 120, 6, 76, 76, 76, 76, 57, 16, -3, -3, 16, 62, -1, 0),
            new MobGrade(20, 2800, 130, 6, 80, 80, 80, 80, 60, 18, -1, -1, 18, 66, -1, 0));
    public static final int MOVEMENT_POINTS = 4;

    private static final RawAnimation EMERGE_ANIM = RawAnimation.begin().thenPlay("animation.model.emerge");
    private static final String EMERGE_TRIGGER = "emerge";

    private static final double CHASE_SPEED = 1;
    // blows at a target that close (between their boxes): animation.model.attack (a puff, tools/models/pichons.py)
    // blows at 0.4 s, on the server 2 ticks later, what is still within its reach in front of it then
    private static final double PUFF_START_DISTANCE = 0.5;
    private static final int PUFF_TICKS = 18;
    private static final int PUFF_TICK = 10;
    private static final double PUFF_REACH = 1.4;
    private static final float PUFF_HALF_ANGLE = 60;
    private static final double PUFF_KNOCKBACK = 0.5;
    // the movement points parry taken off by its puff, for 2 turns
    private static final int PARRY_LOSS_TICKS = 2 * Spell.TURN_TICKS;

    // dives into the ground for a target that far, when its spell is ready
    private static final double MIN_BURROW_DISTANCE = 4;
    private static final double MAX_BURROW_DISTANCE = 14;
    // animation.model.dive takes it under the ground in 1 s, on the server 2 ticks later; it swims there for 4 seconds
    // at most, comes out next to its target, and its spell takes effect as it leaps out (0.35 s of animation.model.emerge)
    private static final int DIVE_TICKS = 22;
    private static final int MAX_UNDER_TICKS = 80;
    private static final int EMERGE_TICKS = 18;
    private static final int EMERGE_EFFECT_TICK = 9;
    private static final double UNDER_SPEED = 1.2;
    private static final double EMERGE_DISTANCE = 0.6;
    private static final int SAND_COLOR = 0xE8DCC0;

    public WhiteSnapperEntity(EntityType<? extends WhiteSnapperEntity> entityType, Level world) {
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
    protected void initBrain() {
        BiteBehavior puff = new BiteBehavior(PUFF_TICKS, PUFF_TICK)
                .reach(PUFF_REACH, PUFF_HALF_ANGLE)
                .spell(Spell.WHITE_SNAPPER_PUFF, PUFF_KNOCKBACK)
                .onBite((entity, blown) -> ((WhiteSnapperEntity) entity).puffed(blown));
        puff.onStart(entity -> {
            ((WhiteSnapperEntity) entity).triggerAnim(ATTACK_CONTROLLER, ATTACK_TRIGGER);
            playSound(entity, DofusSoundEventRegistry.WHITE_SNAPPER_ATTACK, 1f, 1f);
        }).onStop(SnapperEntity::backToTarget);

        BurrowBehavior earthlySwim = new BurrowBehavior(DIVE_TICKS, MAX_UNDER_TICKS, EMERGE_TICKS, EMERGE_EFFECT_TICK,
                Spell.WHITE_SNAPPER_EARTHLY_SWIM)
                .under(UNDER_SPEED, EMERGE_DISTANCE)
                .onEmerge(entity -> ((WhiteSnapperEntity) entity).triggerAnim(ATTACK_CONTROLLER, EMERGE_TRIGGER))
                .onEffect(entity -> ((WhiteSnapperEntity) entity).earthlySwim());
        earthlySwim.onStart(entity -> {
            WhiteSnapperEntity snapper = (WhiteSnapperEntity) entity;
            snapper.nextCastTime = snapper.level().getGameTime() + CAST_COOLDOWN_TICKS;
            snapper.triggerAnim(ATTACK_CONTROLLER, CAST_TRIGGER);
            playSound(entity, DofusSoundEventRegistry.WHITE_SNAPPER_CAST, 1f, 1f);
        }).onStop(SnapperEntity::backToTarget);

        this.brain.setBehaviors(
                lookForTarget(),
                Pair.of(EntityState.APPROACHING, new ChaseBehavior()
                        .speed(CHASE_SPEED)
                        .reach(PUFF_START_DISTANCE)
                        .until((entity, target) -> choose(entity, target, earthlySwim) != null)
                        .onStop(entity -> act(entity, (mob, target) -> choose(mob, target, earthlySwim)))),
                Pair.of(EntityState.ATTACKING, puff),
                Pair.of(EntityState.BURROWING, earthlySwim)
        );
    }

    /** Under the ground to a target far enough when its spell is ready; its puff once close to it. */
    @Nullable
    private static EntityState choose(DofusMobEntity entity, LivingEntity target, BurrowBehavior earthlySwim) {
        double distance = entity.distanceTo(target);
        if (distance >= MIN_BURROW_DISTANCE && distance <= MAX_BURROW_DISTANCE
                && isCastReady(entity, Spell.WHITE_SNAPPER_EARTHLY_SWIM) && earthlySwim.canStart(entity)) {
            return EntityState.BURROWING;
        }
        if (ChaseBehavior.gap(entity, target) <= PUFF_START_DISTANCE
                && ActionPoints.canAfford(entity, Spell.WHITE_SNAPPER_PUFF.actionPoints())) {
            return EntityState.ATTACKING;
        }
        return null;
    }

    /** Its puff blown: a gust in front of it, and the movement points parry of its target taken off if it hit it. */
    private void puffed(boolean blown) {
        if (!(this.level() instanceof ServerLevel world)) {
            return;
        }
        Vec3 front = this.mouth().add(Vec3.directionFromRotation(0, this.getYRot()).scale(0.6));
        world.sendParticles(ParticleTypes.CLOUD, front.x, front.y, front.z, 10, 0.2, 0.15, 0.2, 0.08);
        world.sendParticles(ParticleTypes.SMALL_GUST, front.x, front.y, front.z, 1, 0, 0, 0, 0);
        LivingEntity target = this.getValidAttackTarget();
        if (blown && target != null) {
            boolean critical = this.rollCritical(Spell.WHITE_SNAPPER_PUFF);
            target.addEffect(new MobEffectInstance(DofusEffectRegistry.MP_PARRY_LOSS, PARRY_LOSS_TICKS, critical ? 2 : 1), this);
        }
    }

    /** Nage Terrestre, as it leaps out of the ground: Agility off the players around it, a movement point to its allies. */
    private void earthlySwim() {
        if (this.level() instanceof ServerLevel world) {
            boolean critical = this.rollCritical(Spell.WHITE_SNAPPER_EARTHLY_SWIM);
            this.weakenAround(DofusEffectRegistry.AGILITY_LOSS, critical);
            this.strengthenAround(DofusEffectRegistry.MOVEMENT_POINTS_BOOST, critical ? 1 : 0);
            this.showZone(world, SAND_COLOR, ParticleTypes.CLOUD);
        }
    }

    @Override
    public void tick() {
        super.tick();
        // never left under the ground out of its dive, e.g. loaded hidden
        if (!this.level().isClientSide() && this.entityData.get(STATE) != EntityState.BURROWING && BurrowBehavior.isHidden(this)) {
            BurrowBehavior.hide(this, false);
        }
    }

    @Override
    protected void addTriggers(AnimationController<SnapperEntity> attackController) {
        attackController.triggerableAnim(EMERGE_TRIGGER, EMERGE_ANIM);
    }
}
