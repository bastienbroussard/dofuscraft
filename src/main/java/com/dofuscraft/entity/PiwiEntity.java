package com.dofuscraft.entity;

import com.dofuscraft.Characteristic;
import com.dofuscraft.DofusCraft;
import com.dofuscraft.entity.ai.EntityState;
import com.dofuscraft.entity.ai.MemoryCell;
import com.dofuscraft.entity.ai.brain.behavior.BiteBehavior;
import com.dofuscraft.entity.ai.brain.behavior.FleeTargetBehavior;
import com.dofuscraft.entity.ai.brain.behavior.WaitBehavior;
import com.dofuscraft.entity.ai.brain.behavior.WalkToTargetBehavior;
import com.dofuscraft.registry.DofusEntityRegistry;
import com.dofuscraft.registry.DofusSoundEventRegistry;
import com.dofuscraft.spell.Spell;
import com.geckolib.animatable.GeoEntity;
import com.geckolib.animatable.instance.AnimatableInstanceCache;
import com.geckolib.animatable.manager.AnimatableManager;
import com.geckolib.animation.AnimationController;
import com.geckolib.animation.RawAnimation;
import com.geckolib.util.GeckoLibUtil;
import com.mojang.datafixers.util.Pair;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.attributes.AttributeSupplier;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.level.Level;
import org.jetbrains.annotations.Nullable;

import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.Set;

/**
 * A piwi of Dofus: like in Dofus, each color is a mob of its own (dofuscraft:red_piwi...), with its texture, its name
 * ("Piou Rouge") and the feather it drops (its loot table), to make the items of the set of its color.
 */
public class PiwiEntity extends DofusMobEntity implements GeoEntity {

    private static final RawAnimation IDLE_ANIM = RawAnimation.begin().thenLoop("animation.model.idle");
    private static final RawAnimation WALK_ANIM = RawAnimation.begin().thenLoop("animation.model.walk");
    private static final RawAnimation RUN_ANIM = RawAnimation.begin().thenLoop("animation.model.run");
    private static final RawAnimation PECK_ANIM = RawAnimation.begin().thenPlay("animation.model.peck");
    private static final RawAnimation ATTACK_ANIM = RawAnimation.begin().thenPlay("animation.model.attack");

    // its speed, like in Dofus 3: it runs at 3.6 blocks per second (see MovementPoints), slower than a walking player
    private static final int MOVEMENT_POINTS = 3;
    // by grade, before the grades made from them
    private static final int[] EXPERIENCE = {1342, 1488, 1638, 1792, 1950};
    private static final int[] HEALTH = {49, 56, 64, 72, 81};

    /** Picore of each color, like in Dofus 3: of an element of its own, of two for the pink and the green piwis. */
    private static final Map<String, List<Spell>> PECKS = Map.of(
            "red", List.of(Spell.RED_PIWI_PECK),
            "blue", List.of(Spell.BLUE_PIWI_PECK),
            "purple", List.of(Spell.PURPLE_PIWI_PECK),
            "pink", List.of(Spell.PINK_PIWI_PECK, Spell.PINK_PIWI_PECK_AIR),
            "yellow", List.of(Spell.YELLOW_PIWI_PECK),
            "green", List.of(Spell.GREEN_PIWI_PECK, Spell.GREEN_PIWI_PECK_FIRE));
    // the dive of its attack animation (0.75 s of 1.5 s), then it flees before the end of it
    private static final int PECK_TICK = 15;
    private static final int PECK_TICKS = 25;
    private static final double PECK_ADVANCE_SPEED = 0.8;
    private static final double PECK_REACH = 1;
    private static final float PECK_HALF_ANGLE = 60;
    private static final double PECK_KNOCKBACK = 0.25;

    /**
     * The piwis of Dofus 3 (monsters 489 to 493 and 236): level 11 to 15, the same in every color but for their
     * resistances, to the element of their color (25 % to 33 %), or to its two elements (13 % to 17 %).
     */
    private static final Map<String, List<MobGrade>> GRADES = Map.of(
            "red", grades(false, true, false, false),
            "blue", grades(false, false, true, false),
            "purple", grades(false, true, true, false),
            "pink", grades(true, false, false, true),
            "yellow", grades(false, false, false, true),
            "green", grades(true, false, false, false));

    private final AnimatableInstanceCache geoCache = GeckoLibUtil.createInstanceCache(this);

    private boolean isPecking = false;
    private final String color;

    public PiwiEntity(EntityType<PiwiEntity> entityType, Level world, String color) {
        super(entityType, world);
        this.color = color;
    }

    @Override
    protected void initBrain() {
        // its color from its type: this.color is not set yet, the brain being made by the constructor of DofusMobEntity
        String color = DofusEntityRegistry.PIWIS.entrySet().stream()
                .filter(piwi -> piwi.getValue() == this.getType())
                .map(Map.Entry::getKey)
                .findFirst().orElseThrow();
        // Picore: it keeps running to its target while it crouches, and pecks it at the dive of its attack animation
        BiteBehavior peck = new BiteBehavior(PECK_TICKS, PECK_TICK)
                .advance(PECK_ADVANCE_SPEED)
                .reach(PECK_REACH, PECK_HALF_ANGLE)
                .spells(PECKS.get(color), PECK_KNOCKBACK)
                .onBite((entity, pecked) -> entity.level().playSound(null, entity.blockPosition(),
                        DofusSoundEventRegistry.PIWI_ATTACK, SoundSource.HOSTILE));
        peck.onStop(entity -> entity.getEntityData().set(STATE, EntityState.FLEEING));
        this.brain.setBehaviors(
                Pair.of(EntityState.APPROACHING, new WalkToTargetBehavior()
                        .closeEnoughDistance(2)
                        // back to doing nothing once its fight is over; waiting for its action points if it lacks them
                        .onStop(entity -> entity.getEntityData().set(STATE, entity.getValidAttackTarget() == null
                                ? EntityState.IDLING : peck.canStart(entity) ? EntityState.ATTACKING : EntityState.WAITING))),
                Pair.of(EntityState.ATTACKING, peck),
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
                        .onStop(entity -> entity.getEntityData().set(STATE, entity.getValidAttackTarget() != null
                                ? EntityState.APPROACHING : EntityState.IDLING)))
        );
    }

    /** One of DofusItemRegistry.PIWI_COLORS. */
    public String getColor() {
        return this.color;
    }

    @Override
    public String getTextureVariant() {
        return this.color;
    }

    public static AttributeSupplier.Builder createPiwiAttributes() {
        return createDofusMobAttributes().add(Attributes.MAX_HEALTH, HEALTH[0])
                .add(Characteristic.MOVEMENT_POINTS.getAttribute(), MOVEMENT_POINTS);
    }

    private static List<MobGrade> grades(boolean earth, boolean fire, boolean water, boolean air) {
        boolean single = (earth ? 1 : 0) + (fire ? 1 : 0) + (water ? 1 : 0) + (air ? 1 : 0) == 1;
        List<MobGrade> grades = new ArrayList<>();
        for (int grade = 0; grade < EXPERIENCE.length; grade++) {
            int characteristic = 44 + 4 * grade;
            int resistance = single ? 25 + 2 * grade : 13 + grade;
            grades.add(new MobGrade(11 + grade, EXPERIENCE[grade], HEALTH[grade], 3,
                    characteristic, characteristic, characteristic, characteristic, 33 + 3 * grade,
                    0, earth ? resistance : 0, fire ? resistance : 0, water ? resistance : 0, air ? resistance : 0,
                    grade < 3 ? 0 : -1, 0));
        }
        return List.copyOf(grades);
    }

    @Override
    protected List<MobGrade> getGrades() {
        return GRADES.get(this.color);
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
