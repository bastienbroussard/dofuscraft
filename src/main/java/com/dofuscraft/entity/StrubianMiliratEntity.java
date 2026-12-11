package com.dofuscraft.entity;

import com.dofuscraft.entity.ai.EntityState;
import com.dofuscraft.entity.ai.brain.behavior.ChaseBehavior;
import com.dofuscraft.entity.ai.brain.behavior.SkirmishBehavior;
import com.dofuscraft.registry.DofusEffectRegistry;
import com.dofuscraft.registry.DofusEntityRegistry;
import com.dofuscraft.registry.DofusSoundEventRegistry;
import com.dofuscraft.spell.Cells;
import com.dofuscraft.spell.Spell;
import com.geckolib.animation.AnimationController;
import com.geckolib.animation.RawAnimation;
import com.mojang.datafixers.util.Pair;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.attributes.AttributeSupplier;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.Vec3;
import org.jetbrains.annotations.Nullable;

import java.util.List;

/**
 * The Milirat Strubien of Dofus 3, the soldier of the sewers: it throws its lance straight at where its target stands
 * (Lancer de Lance, twice a turn: Water damage, a range stolen for a turn), staying planted where it lands. Once a turn it
 * comes close, somersaults and plants its lance in the ground (Air Empoisonné: Air damage around it, pushing back a cell
 * with push damage), the zone marked meanwhile.
 */
public class StrubianMiliratEntity extends StrubianRatEntity {
    private static final List<MobGrade> GRADES = List.of(
            new MobGrade(22, 3530, 180, 6, 96, 96, 96, 96, 75, 10, -15, 10, 20, -5, -2, 0),
            new MobGrade(24, 3750, 190, 6, 102, 102, 102, 102, 80, 10, -15, 10, 20, -5, -2, 0),
            new MobGrade(26, 3970, 200, 6, 108, 108, 108, 108, 85, 10, -15, 10, 20, -5, -2, 0),
            new MobGrade(28, 4190, 210, 6, 114, 114, 114, 114, 90, 10, -15, 10, 20, -5, -2, 0),
            new MobGrade(30, 4410, 220, 6, 120, 120, 120, 120, 95, 10, -15, 10, 20, -5, -2, 0));
    public static final int MOVEMENT_POINTS = 3;

    private static final double RUN_SPEED = 1;
    // the distances it keeps while it throws its lance
    private static final double MIN_DISTANCE = 3;
    private static final double MAX_DISTANCE = 5.5;
    // Lancer de Lance, from 1 to 6 cells: animation.model.throw (tools/models/strubian_milirat.py), out of its hand
    private static final String THROW_TRIGGER = "throw";
    private static final RawAnimation THROW_ANIM = RawAnimation.begin().thenPlay("animation.model.throw");
    private static final double THROW_MIN_DISTANCE = 2;
    private static final double THROW_MAX_DISTANCE = Cells.range(6);
    private static final int THROW_TICKS = 29;
    private static final int THROW_RELEASE_TICK = 14;
    private static final int THROW_AIM_LOCK_TICKS = 2;
    private static final int THROW_COOLDOWN = Spell.TURN_TICKS / 2;
    private static final double LANCE_SPEED = 1.25;
    private static final double HAND_DISTANCE = 1;
    private static final double HAND_LEFT = 0.3;
    private static final double HAND_HEIGHT = 0.95;
    // Air Empoisonné, around it: animation.model.slam plants its lance, the air spreading a cell around (poisoned_air in
    // tools/models/sewers_spell_fx.py). It comes at its target for it once it can, from this far at most
    private static final String SLAM_TRIGGER = "slam";
    private static final RawAnimation SLAM_ANIM = RawAnimation.begin().thenPlay("animation.model.slam");
    private static final double SLAM_START_GAP = 1.2;
    private static final double SLAM_SEEK_DISTANCE = 5;
    // a target it can't catch up with: after this long it gives up, back to its lance for a while
    private static final int SLAM_SEEK_TICKS = 80;
    private static final int SLAM_GIVE_UP_COOLDOWN = Spell.TURN_TICKS / 2;
    private static final int SLAM_TICKS = 30;
    private static final int SLAM_RELEASE_TICK = 16;
    private static final double SLAM_RADIUS = Cells.range(1);
    private static final double SLAM_PUSH_CELLS = 1;
    // how far around its effect was made
    private static final double AIR_MODEL_RADIUS = 3;

    // since when it comes at its target for Air Empoisonné, -1 if it doesn't
    private int seekingSince = -1;

    public StrubianMiliratEntity(EntityType<? extends StrubianMiliratEntity> entityType, Level world) {
        super(entityType, world);
    }

    public static AttributeSupplier.Builder createAttributes() {
        return createUndergroundAttributes(GRADES, MOVEMENT_POINTS, 0);
    }

    @Override
    protected List<MobGrade> getGrades() {
        return GRADES;
    }

    @Override
    protected void initBrain() {
        this.brain.setBehaviors(
                lookForTarget(),
                Pair.of(EntityState.APPROACHING, new SkirmishBehavior()
                        .distance(MIN_DISTANCE, MAX_DISTANCE)
                        .speed(RUN_SPEED)
                        .until((entity, target) -> choose(entity, target) != null)
                        .onStop(entity -> act(entity, StrubianMiliratEntity::choose))),
                // at its target, to plant its lance next to it
                Pair.of(EntityState.RALLYING, new ChaseBehavior()
                        .speed(RUN_SPEED)
                        .reach(0)
                        .until((entity, target) -> choose(entity, target) != EntityState.RALLYING)
                        .onStop(entity -> act(entity, StrubianMiliratEntity::choose))),
                Pair.of(EntityState.ATTACKING, cast(THROW_TRIGGER, THROW_TICKS, THROW_RELEASE_TICK, Spell.MILIRAT_LANCE, THROW_COOLDOWN,
                        DofusSoundEventRegistry.STRUBIAN_MILIRAT_THROW, DofusSoundEventRegistry.STRUBIAN_RAT_ATTACK_VOICE,
                        (StrubianMiliratEntity milirat, LivingEntity target) -> { },
                        StrubianMiliratEntity::throwLance)
                        .lockAim(THROW_AIM_LOCK_TICKS)),
                Pair.of(EntityState.CASTING, cast(SLAM_TRIGGER, SLAM_TICKS, SLAM_RELEASE_TICK, Spell.MILIRAT_POISONED_AIR, ONCE_A_TURN_TICKS,
                        DofusSoundEventRegistry.STRUBIAN_MILIRAT_SLAM, DofusSoundEventRegistry.STRUBIAN_RAT_ATTACK_VOICE,
                        (StrubianMiliratEntity milirat, LivingEntity target) -> milirat.markZone(milirat.position(), SLAM_RADIUS, SLAM_RELEASE_TICK),
                        (StrubianMiliratEntity milirat, LivingEntity target) -> milirat.slam()))
        );
    }

    /**
     * Once Air Empoisonné is back, it keeps its action points for it and comes at its target (RALLYING), if it isn't too
     * far, for a while; else its lance.
     */
    @Nullable
    private static EntityState choose(DofusMobEntity entity, LivingEntity target) {
        if (((StrubianMiliratEntity) entity).seeks(target)) {
            return isCastReady(entity, Spell.MILIRAT_POISONED_AIR) && ChaseBehavior.gap(entity, target) <= SLAM_START_GAP
                    ? EntityState.CASTING : EntityState.RALLYING;
        }
        if (isCastReady(entity, Spell.MILIRAT_LANCE) && canCastAt(entity, target, THROW_MIN_DISTANCE, THROW_MAX_DISTANCE)) {
            return EntityState.ATTACKING;
        }
        return null;
    }

    private boolean seeks(LivingEntity target) {
        if (this.cooldownLeft(Spell.MILIRAT_POISONED_AIR) > 0 || this.distanceTo(target) > SLAM_SEEK_DISTANCE) {
            this.seekingSince = -1;
            return false;
        }
        if (this.seekingSince < 0) {
            this.seekingSince = this.tickCount;
        } else if (this.tickCount - this.seekingSince > SLAM_SEEK_TICKS) {
            this.seekingSince = -1;
            this.cooldown(Spell.MILIRAT_POISONED_AIR, SLAM_GIVE_UP_COOLDOWN);
            return false;
        }
        return true;
    }

    // --- Lancer de Lance --------------------------------------------------------------------------------------------

    private void throwLance(LivingEntity target) {
        Vec3 hand = this.ahead(HAND_DISTANCE).add(Vec3.directionFromRotation(0, this.getYRot() - 90).scale(HAND_LEFT)).add(0, HAND_HEIGHT, 0);
        this.shoot(DofusEntityRegistry.MILIRAT_LANCE, hand, target.position().add(0, target.getBbHeight() * 0.5, 0), LANCE_SPEED);
    }

    /** Its lance hit a player: Water damage, and a range stolen. */
    @Override
    protected void landed(UndergroundProjectileEntity projectile, Vec3 at, @Nullable Player struck) {
        if (struck != null) {
            this.hit(struck, Spell.MILIRAT_LANCE);
            struck.addEffect(new MobEffectInstance(DofusEffectRegistry.RANGE_THEFT, Spell.TURN_TICKS, 0), this);
            this.playEffect(DofusEntityRegistry.LANCE_IMPACT, at, projectile.getYRot());
            this.playSoundAt(at, SoundEvents.TRIDENT_HIT, 0.8f, 1.1f);
        }
    }

    // --- Air Empoisonné ---------------------------------------------------------------------------------------------

    private void slam() {
        Vec3 at = this.position();
        this.playEffect(DofusEntityRegistry.POISONED_AIR, at, this.getYRot(), SLAM_RADIUS / AIR_MODEL_RADIUS);
        this.playSoundAt(at, DofusSoundEventRegistry.STRUBIAN_MILIRAT_POISONED_AIR, 1f, 1f);
        for (Player player : this.playersAround(at, SLAM_RADIUS)) {
            this.hit(player, Spell.MILIRAT_POISONED_AIR);
            this.pushBack(player, player.position().subtract(at), SLAM_PUSH_CELLS);
        }
    }

    @Override
    protected void addTriggers(AnimationController<FieldPlantEntity> attackController) {
        attackController.triggerableAnim(THROW_TRIGGER, THROW_ANIM).triggerableAnim(SLAM_TRIGGER, SLAM_ANIM);
    }

    // --- sounds ---------------------------------------------------------------------------------------------------

    @Override
    protected SoundEvent getStepSound(boolean running) {
        return DofusSoundEventRegistry.STRUBIAN_MILIRAT_STEP;
    }

    @Override
    protected SoundEvent getHurtSound(DamageSource source) {
        return DofusSoundEventRegistry.STRUBIAN_MILIRAT_HURT;
    }

    @Override
    protected SoundEvent getDeathSound() {
        return DofusSoundEventRegistry.STRUBIAN_MILIRAT_DEATH;
    }
}
