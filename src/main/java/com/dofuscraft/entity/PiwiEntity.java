package com.dofuscraft.entity;

import com.dofuscraft.DofusCraft;
import com.dofuscraft.entity.ai.EntityState;
import com.dofuscraft.entity.ai.MemoryCell;
import com.dofuscraft.entity.ai.brain.behavior.AttackWithTelegraphBehavior;
import com.dofuscraft.entity.ai.brain.behavior.FleeTargetBehavior;
import com.dofuscraft.entity.ai.brain.behavior.WaitBehavior;
import com.dofuscraft.entity.ai.brain.behavior.WalkToTargetBehavior;
import com.dofuscraft.registry.DofusSoundEventRegistry;
import com.mojang.datafixers.util.Pair;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.level.Level;
import org.jetbrains.annotations.Nullable;
import software.bernie.geckolib.animatable.GeoEntity;
import software.bernie.geckolib.animatable.instance.AnimatableInstanceCache;
import software.bernie.geckolib.animatable.manager.AnimatableManager;
import software.bernie.geckolib.animation.AnimationController;
import software.bernie.geckolib.animation.RawAnimation;
import software.bernie.geckolib.util.GeckoLibUtil;

import java.util.Set;

public class PiwiEntity extends DofusMobEntity implements GeoEntity {
    private static final RawAnimation IDLE_ANIM = RawAnimation.begin().thenLoop("animation.model.idle");
    private static final RawAnimation WALK_ANIM = RawAnimation.begin().thenLoop("animation.model.walk");
    private static final RawAnimation RUN_ANIM = RawAnimation.begin().thenLoop("animation.model.run");
    private static final RawAnimation PECK_ANIM = RawAnimation.begin().thenPlay("animation.model.peck");
    private static final RawAnimation ATTACK_ANIM = RawAnimation.begin().thenPlay("animation.model.attack");

    private final AnimatableInstanceCache geoCache = GeckoLibUtil.createInstanceCache(this);

    private boolean isPecking = false;

    public PiwiEntity(EntityType<PiwiEntity> entityType, Level world) {
        super(entityType, world);
    }

    @Override
    protected void initBrain() {
        this.brain.setBehaviors(
                Pair.of(EntityState.APPROACHING, new WalkToTargetBehavior()
                        .closeEnoughDistance(2)
                        .onStop(entity -> entity.getEntityData().set(STATE, EntityState.ATTACKING))),
                Pair.of(EntityState.ATTACKING, new AttackWithTelegraphBehavior()
                        .onStart(entity -> {
                            entity.setDelayedEvent(15, () -> {
                                entity.level().playSound(null, entity.blockPosition(), DofusSoundEventRegistry.PIWI_ATTACK, SoundSource.HOSTILE);
                            });
                            entity.setDelayedEvent(25, () -> {
                                entity.getEntityData().set(STATE, EntityState.FLEEING);
                            });
                        })),
                Pair.of(EntityState.FLEEING, new FleeTargetBehavior()
                        .onStop(entity -> entity.getEntityData().set(STATE, EntityState.WAITING))),
                Pair.of(EntityState.WAITING, new WaitBehavior(15)
                        .onStart(entity -> {
                            var attackTarget = (LivingEntity) entity.getDofusBrain().getMemory(MemoryCell.ATTACK_TARGET);
                            if (attackTarget == null) {
                                return;
                            }

                            var angleToTarget = (float) Math.toDegrees(Math.atan2(attackTarget.getZ() - entity.getZ(), attackTarget.getX() - entity.getX())) - 90;
                            entity.teleportTo((ServerLevel) entity.level(), entity.getX(), entity.getY(), entity.getZ(), Set.of(), angleToTarget, entity.getXRot(), false);
                        })
                        .onStop(entity -> entity.getEntityData().set(STATE, EntityState.APPROACHING)))
        );
    }

    @Override
    public void tick() {
        super.tick();

        this.setCustomName(Component.nullToEmpty(this.getEntityData().get(STATE).toString().toLowerCase()));
        this.setCustomNameVisible(true);
    }

    /* @Override
    public BrainActivityGroup<PiwiEntity> getCoreTasks() {
        return BrainActivityGroup.coreTasks(
                new LookAtTarget<>(),
                new MoveToWalkTarget<>()
                        .stopIf(entity -> {
                            var state = entity.getDataTracker().get(STATE);
                            return state != EntityState.APPROACHING && state != EntityState.FLEEING;
                        }));
    }

    @Override
    public BrainActivityGroup<PiwiEntity> getIdleTasks() {
        return BrainActivityGroup.idleTasks(
                new FirstApplicableBehaviour<>(
                        new TargetOrRetaliate<>(),
                        new SetRandomLookTarget<>()),
                new OneRandomBehaviour<>(
                        new SetRandomWalkTarget<>().speedModifier((owner, target) -> 0.3f),
                        new Idle<>().runFor(entity -> entity.getRandom().nextInt(30) + 30)));
    }*/

    @Override
    public void registerControllers(AnimatableManager.ControllerRegistrar controllers) {
        var animationController = new AnimationController<>("animations", animationState -> {
            var state = this.entityData.get(STATE);
            if (state == EntityState.ATTACKING) {
                animationState.setControllerSpeed(1f);
                return animationState.setAndContinue(ATTACK_ANIM);
            }
            else if (animationState.isMoving()) {
                this.isPecking = false;

                if (state == EntityState.APPROACHING || state == EntityState.FLEEING) {
                    animationState.setControllerSpeed(2f);
                    return animationState.setAndContinue(RUN_ANIM);
                }
                else {
                    animationState.setControllerSpeed(1.5f);
                    return animationState.setAndContinue(WALK_ANIM);
                }
            }
            else {
                // chance to display peck animation
                if (this.random.nextInt(600) == 0) {
                    this.isPecking = true;
                }

                if (this.isPecking && animationState.controller().hasAnimationFinished()) {
                    this.isPecking = false;
                }

                animationState.setControllerSpeed(1.0f);
                return animationState.setAndContinue(this.isPecking ? PECK_ANIM : IDLE_ANIM);
            }
        });
        controllers.add(animationController);
    }

    @Override
    public AnimatableInstanceCache getAnimatableInstanceCache() {
        return this.geoCache;
    }

    @Nullable
    @Override
    protected SoundEvent getHurtSound(DamageSource source) {
        return DofusSoundEventRegistry.PIWI_HURT;
    }

    @Nullable
    @Override
    protected SoundEvent getDeathSound() {
        return DofusSoundEventRegistry.PIWI_DEATH;
    }
}
