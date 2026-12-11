package com.dofuscraft.entity;

import com.dofuscraft.entity.ai.EntityState;
import com.dofuscraft.entity.ai.brain.behavior.ChaseBehavior;
import com.dofuscraft.registry.DofusEntityRegistry;
import com.dofuscraft.registry.DofusSoundEventRegistry;
import com.dofuscraft.spell.Cells;
import com.dofuscraft.spell.Spell;
import com.geckolib.animation.AnimationController;
import com.geckolib.animation.RawAnimation;
import com.mojang.datafixers.util.Pair;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.attributes.AttributeSupplier;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.Vec3;
import org.jetbrains.annotations.Nullable;

import java.util.List;

/**
 * The Arakne des Égouts of Dofus 3: two giant jaws come out of the ground around its target and snap shut on him, as it
 * somersaults back (Mandibules, twice a turn: Earth damage); from a bit away it jumps up and lobs a ball of fire from under
 * it (Mère Porteuse, once a turn: Fire damage where it lands), with an egg in it a tiny arachnee hatches from, one at a
 * time.
 */
public class SewerArachneeEntity extends UndergroundMobEntity {
    private static final List<MobGrade> GRADES = List.of(
            new MobGrade(22, 3530, 180, 5, 96, 96, 96, 96, 75, -5, 20, -5, -15, 10, -2, 0),
            new MobGrade(24, 3750, 190, 5, 102, 102, 102, 102, 80, -5, 20, -5, -15, 10, -2, 0),
            new MobGrade(26, 3970, 200, 5, 108, 108, 108, 108, 85, -5, 20, -5, -15, 10, -2, 0),
            new MobGrade(28, 4190, 210, 5, 114, 114, 114, 114, 90, -5, 20, -5, -15, 10, -2, 0),
            new MobGrade(30, 4410, 220, 5, 120, 120, 120, 120, 95, -5, 20, -5, -15, 10, -2, 0));
    public static final int MOVEMENT_POINTS = 4;
    private static final int DODGE = 5;

    private static final double CHASE_SPEED = 1;
    // Mandibules, in contact: animation.model.bite (tools/models/arachnees.py) lunges, then somersaults back; the jaws
    // rise where its target stands then, and shut as it bites (giant_mandibles in tools/models/sewers_spell_fx.py)
    private static final String BITE_TRIGGER = "bite";
    private static final RawAnimation BITE_ANIM = RawAnimation.begin().thenPlay("animation.model.bite");
    private static final double BITE_START_GAP = 1;
    private static final int BITE_TICKS = 26;
    private static final int BITE_RELEASE_TICK = 11;
    private static final int JAWS_SHUT_TICKS = 6;
    private static final double BITE_REACH = 2.2;
    private static final double JAWS_RADIUS = 0.9;
    private static final int BITE_COOLDOWN = Spell.TURN_TICKS / 2;
    private static final double BACK_DISTANCE = 1.5;
    private static final int BACK_TICKS = 8;
    // Mère Porteuse, from 1 to 3 cells: animation.model.birth, out from under it, up in the air; the fire 1.2 blocks around
    private static final String BIRTH_TRIGGER = "birth";
    private static final RawAnimation BIRTH_ANIM = RawAnimation.begin().thenPlay("animation.model.birth");
    private static final double BIRTH_MIN_DISTANCE = 2.5;
    private static final double BIRTH_MAX_DISTANCE = Cells.range(3);
    private static final int BIRTH_TICKS = 32;
    private static final int BIRTH_RELEASE_TICK = 16;
    private static final double BIRTH_HEIGHT = 1.1;
    private static final int BIRTH_FLIGHT_TICKS = 10;
    private static final double BIRTH_FLIGHT_TICKS_PER_BLOCK = 1.5;
    private static final double BURST_RADIUS = 1.2;
    // the egg cracks open (spider_egg)
    private static final int HATCH_TICK = 24;

    // where its jaws shut
    private Vec3 jawsSpot = Vec3.ZERO;
    // what hatched from its egg, or the egg about to
    @Nullable
    private TinyArachneeEntity young;
    private boolean hatching;

    public SewerArachneeEntity(EntityType<? extends SewerArachneeEntity> entityType, Level world) {
        super(entityType, world);
    }

    public static AttributeSupplier.Builder createAttributes() {
        return createUndergroundAttributes(GRADES, MOVEMENT_POINTS, DODGE);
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
                        .onStop(entity -> act(entity, SewerArachneeEntity::choose))),
                Pair.of(EntityState.ATTACKING, cast(BITE_TRIGGER, BITE_TICKS, BITE_RELEASE_TICK, Spell.SEWER_ARACHNEE_MANDIBLES, BITE_COOLDOWN,
                        DofusSoundEventRegistry.SEWER_ARACHNEE_BITE, DofusSoundEventRegistry.SEWER_ARACHNEE_BITE_VOICE,
                        (SewerArachneeEntity arachnee, LivingEntity target) ->
                                arachnee.later(BITE_RELEASE_TICK - JAWS_SHUT_TICKS, () -> arachnee.openJaws(target)),
                        (SewerArachneeEntity arachnee, LivingEntity target) -> arachnee.shutJaws())
                        .lockAim(JAWS_SHUT_TICKS)),
                Pair.of(EntityState.CASTING, cast(BIRTH_TRIGGER, BIRTH_TICKS, BIRTH_RELEASE_TICK, Spell.SEWER_ARACHNEE_BROOD, ONCE_A_TURN_TICKS,
                        DofusSoundEventRegistry.SEWER_ARACHNEE_BIRTH, DofusSoundEventRegistry.SEWER_ARACHNEE_BIRTH_VOICE,
                        (SewerArachneeEntity arachnee, LivingEntity target) -> { },
                        SewerArachneeEntity::giveBirth))
        );
    }

    /** Its ball of fire when it can, in range; else its jaws, close to its target. */
    @Nullable
    private static EntityState choose(DofusMobEntity entity, LivingEntity target) {
        if (isCastReady(entity, Spell.SEWER_ARACHNEE_BROOD) && canCastAt(entity, target, BIRTH_MIN_DISTANCE, BIRTH_MAX_DISTANCE)) {
            return EntityState.CASTING;
        }
        if (isCastReady(entity, Spell.SEWER_ARACHNEE_MANDIBLES) && ChaseBehavior.gap(entity, target) <= BITE_START_GAP) {
            return EntityState.ATTACKING;
        }
        return null;
    }

    // --- Mandibules -------------------------------------------------------------------------------------------------

    private void openJaws(LivingEntity target) {
        this.jawsSpot = this.spotOf(target, BITE_REACH);
        this.playEffect(DofusEntityRegistry.GIANT_MANDIBLES, this.jawsSpot, yawTowards(this.position(), this.jawsSpot));
    }

    private void shutJaws() {
        this.playSoundAt(this.jawsSpot, SoundEvents.EVOKER_FANGS_ATTACK, 0.8f, 1.2f);
        for (Player player : this.playersAround(this.jawsSpot, JAWS_RADIUS)) {
            this.hit(player, Spell.SEWER_ARACHNEE_MANDIBLES);
        }
        this.leap(this.ahead(-BACK_DISTANCE), BACK_TICKS);
    }

    // --- Mère Porteuse ----------------------------------------------------------------------------------------------

    private void giveBirth(LivingEntity target) {
        Vec3 from = this.position().add(0, BIRTH_HEIGHT, 0);
        Vec3 to = this.spotOf(target, BIRTH_MAX_DISTANCE + 2);
        int ticks = (int) Math.round(BIRTH_FLIGHT_TICKS + from.distanceTo(to) * BIRTH_FLIGHT_TICKS_PER_BLOCK);
        this.lob(DofusEntityRegistry.BROOD_FIREBALL, from, to, ticks);
        this.markZone(to, BURST_RADIUS, ticks);
    }

    /** Its ball of fire bursts, leaving its egg there. */
    @Override
    protected void landed(UndergroundProjectileEntity projectile, Vec3 at, @Nullable Player struck) {
        ServerLevel world = this.serverLevel();
        if (world == null) {
            return;
        }
        Vec3 ground = this.onGround(at);
        this.playEffect(DofusEntityRegistry.BROOD_BURST, ground);
        world.sendParticles(ParticleTypes.FLAME, ground.x, ground.y + 0.3, ground.z, 12, 0.4, 0.15, 0.4, 0.04);
        this.playSoundAt(ground, SoundEvents.BLAZE_SHOOT, 0.7f, 1.2f);
        for (Player player : this.playersAround(ground, BURST_RADIUS)) {
            this.hit(player, Spell.SEWER_ARACHNEE_BROOD);
        }
        if (this.isAlive() && !this.hatching && (this.young == null || !this.young.isAlive())) {
            this.hatching = true;
            this.playEffect(DofusEntityRegistry.SPIDER_EGG, ground);
            this.later(HATCH_TICK, () -> {
                this.hatching = false;
                this.young = this.summon(DofusEntityRegistry.TINY_ARACHNEE, ground);
                this.playSoundAt(ground, SoundEvents.TURTLE_EGG_HATCH, 1f, 1f);
            });
        }
    }

    @Override
    protected void addTriggers(AnimationController<FieldPlantEntity> attackController) {
        attackController.triggerableAnim(BITE_TRIGGER, BITE_ANIM).triggerableAnim(BIRTH_TRIGGER, BIRTH_ANIM);
    }

    // --- sounds ---------------------------------------------------------------------------------------------------

    @Override
    protected SoundEvent getStepSound(boolean running) {
        return DofusSoundEventRegistry.SQUIRROL_STEP;
    }

    @Override
    protected SoundEvent getHurtVoice() {
        return DofusSoundEventRegistry.SEWER_ARACHNEE_HURT_VOICE;
    }

    @Override
    protected SoundEvent getDeathVoice() {
        return DofusSoundEventRegistry.SEWER_ARACHNEE_DEATH_VOICE;
    }

    @Override
    protected SoundEvent getDeathSound() {
        return DofusSoundEventRegistry.ARACHNEE_DEATH;
    }
}
