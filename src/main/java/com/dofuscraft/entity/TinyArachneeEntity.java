package com.dofuscraft.entity;

import com.dofuscraft.entity.ai.EntityState;
import com.dofuscraft.entity.ai.brain.behavior.ChaseBehavior;
import com.dofuscraft.registry.DofusEffectRegistry;
import com.dofuscraft.registry.DofusEntityRegistry;
import com.dofuscraft.registry.DofusSoundEventRegistry;
import com.dofuscraft.spell.Spell;
import com.geckolib.animation.AnimationController;
import com.geckolib.animation.RawAnimation;
import com.mojang.datafixers.util.Pair;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.attributes.AttributeSupplier;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.Level;
import org.jetbrains.annotations.Nullable;

import java.util.List;

/**
 * The Arakne Minuscule of Dofus 3, hatched from an egg of the sewer arachnee (see SewerArachneeEntity), slow: it jumps
 * spinning in a whirl of fire (Mandibules Toxiques, once a turn with its 3 action points: Fire damage around it, healing
 * it half of it, -5 dodge for a turn). It dies with its mother, gives no experience and drops nothing.
 */
public class TinyArachneeEntity extends UndergroundMobEntity {
    private static final List<MobGrade> GRADES = List.of(
            new MobGrade(22, 0, 45, 3, 96, 96, 96, 96, 75, 0, 0, 0, 0, 0, -2, 0),
            new MobGrade(24, 0, 48, 3, 102, 102, 102, 102, 80, 0, 0, 0, 0, 0, -2, 0),
            new MobGrade(26, 0, 49, 3, 108, 108, 108, 108, 85, 0, 0, 0, 0, 0, -2, 0),
            new MobGrade(28, 0, 52, 3, 114, 114, 114, 114, 90, 0, 0, 0, 0, 0, -2, 0),
            new MobGrade(30, 0, 54, 3, 120, 120, 120, 120, 95, 0, 0, 0, 0, 0, -2, 0));
    public static final int MOVEMENT_POINTS = 2;

    private static final double CHASE_SPEED = 1;
    // Mandibules Toxiques, in contact: animation.model.whirl (tools/models/arachnees.py) spins for a while, its fire 1.3
    // blocks around (fire_whirl in tools/models/sewers_spell_fx.py)
    private static final String WHIRL_TRIGGER = "whirl";
    private static final RawAnimation WHIRL_ANIM = RawAnimation.begin().thenPlay("animation.model.whirl");
    private static final double WHIRL_START_GAP = 0.6;
    private static final int WHIRL_TICKS = 28;
    private static final int WHIRL_FIRE_TICK = 7;
    private static final int WHIRL_RELEASE_TICK = 12;
    private static final double WHIRL_RADIUS = 1.3;

    public TinyArachneeEntity(EntityType<? extends TinyArachneeEntity> entityType, Level world) {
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
                Pair.of(EntityState.APPROACHING, new ChaseBehavior()
                        .speed(CHASE_SPEED)
                        .reach(0)
                        .until((entity, target) -> choose(entity, target) != null)
                        .onStop(entity -> act(entity, TinyArachneeEntity::choose))),
                Pair.of(EntityState.ATTACKING, cast(WHIRL_TRIGGER, WHIRL_TICKS, WHIRL_RELEASE_TICK, Spell.TINY_ARACHNEE_WHIRL, 0,
                        DofusSoundEventRegistry.TINY_ARACHNEE_WHIRL, DofusSoundEventRegistry.TINY_ARACHNEE_WHIRL_VOICE,
                        (TinyArachneeEntity arachnee, LivingEntity target) ->
                                arachnee.later(WHIRL_FIRE_TICK, () -> arachnee.playEffect(DofusEntityRegistry.FIRE_WHIRL, arachnee.position())),
                        (TinyArachneeEntity arachnee, LivingEntity target) -> arachnee.whirl()))
        );
    }

    @Nullable
    private static EntityState choose(DofusMobEntity entity, LivingEntity target) {
        return isCastReady(entity, Spell.TINY_ARACHNEE_WHIRL) && ChaseBehavior.gap(entity, target) <= WHIRL_START_GAP ? EntityState.ATTACKING : null;
    }

    private void whirl() {
        for (Player player : this.playersAround(this.position(), WHIRL_RADIUS)) {
            this.heal(this.hit(player, Spell.TINY_ARACHNEE_WHIRL).damage() / 2f);
            player.addEffect(new MobEffectInstance(DofusEffectRegistry.DODGE_LOSS, Spell.TURN_TICKS, 0), this);
        }
    }

    @Override
    protected void addTriggers(AnimationController<FieldPlantEntity> attackController) {
        attackController.triggerableAnim(WHIRL_TRIGGER, WHIRL_ANIM);
    }

    // --- sounds ---------------------------------------------------------------------------------------------------

    @Override
    protected SoundEvent getStepSound(boolean running) {
        return DofusSoundEventRegistry.SQUIRROL_STEP;
    }

    @Override
    protected SoundEvent getHurtVoice() {
        return DofusSoundEventRegistry.TINY_ARACHNEE_HURT_VOICE;
    }

    @Override
    protected SoundEvent getDeathVoice() {
        return DofusSoundEventRegistry.TINY_ARACHNEE_DEATH_VOICE;
    }

    @Override
    protected SoundEvent getDeathSound() {
        return DofusSoundEventRegistry.ARACHNEE_DEATH;
    }
}
