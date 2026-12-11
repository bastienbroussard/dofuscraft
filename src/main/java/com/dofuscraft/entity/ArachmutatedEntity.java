package com.dofuscraft.entity;

import com.dofuscraft.entity.ai.EntityState;
import com.dofuscraft.entity.ai.brain.behavior.SkirmishBehavior;
import com.dofuscraft.entity.spell.UndergroundSpellFxEntity;
import com.dofuscraft.entity.spell.VilinsektSpellFxEntity;
import com.dofuscraft.entity.spell.ZoneMarkEntity;
import com.dofuscraft.registry.DofusEffectRegistry;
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
 * The Arakmuté of Dofus 3, hardly able to walk, which stays away: it rises in a whirl of dust and throws it at its
 * target, straight (Jet de Poussière, every 2 turns: -2 range for a turn, -3 on a critical hit, and the dust in the eyes,
 * see DustFog), and it stares (Regard Effrayant, twice a turn: Neutral damage) at who looks at it at that moment, not in
 * Dofus: looking away dodges it. Killed, it bursts in a pool of slime hurting around, the zone marked meanwhile.
 */
public class ArachmutatedEntity extends UndergroundMobEntity {
    private static final List<MobGrade> GRADES = List.of(
            new MobGrade(11, 1200, 49, 5, 44, 44, 44, 44, 13, 0, 0, -14, 6, 11, 0, 0),
            new MobGrade(12, 1342, 56, 5, 48, 48, 48, 48, 16, 0, 0, -13, 7, 12, 0, 0),
            new MobGrade(13, 1488, 64, 5, 52, 52, 52, 52, 19, 0, 0, -12, 8, 13, 0, 0),
            new MobGrade(14, 1638, 72, 5, 56, 56, 56, 56, 22, 0, 0, -11, 9, 14, 0, 0),
            new MobGrade(15, 1792, 81, 5, 60, 60, 60, 60, 25, 0, 0, -10, 10, 15, 0, 0));
    public static final int MOVEMENT_POINTS = 2;

    // the distances it keeps from its target
    private static final double MIN_DISTANCE = 4;
    private static final double MAX_DISTANCE = 6.5;
    private static final double SKIRMISH_SPEED = 1;
    // Jet de Poussière, from 2 to 8 cells: animation.model.dust (tools/models/arachmutated.py)
    private static final String DUST_TRIGGER = "dust";
    private static final RawAnimation DUST_ANIM = RawAnimation.begin().thenPlay("animation.model.dust");
    private static final double DUST_MIN_DISTANCE = 2;
    private static final double DUST_MAX_DISTANCE = Cells.range(8);
    private static final int DUST_TICKS = 26;
    private static final int DUST_RELEASE_TICK = 13;
    private static final int DUST_AIM_LOCK_TICKS = 2;
    private static final int DUST_COOLDOWN = 2 * Spell.TURN_TICKS;
    private static final double DUST_SPEED = 0.8;
    private static final int DUST_RANGE = 2;
    private static final int DUST_CRITICAL_RANGE = 3;
    // Regard Effrayant, from 2 to 6 cells: animation.model.look rises, then slams down staring; who has it less than this
    // far from the middle of his screen looks at it
    private static final String LOOK_TRIGGER = "look";
    private static final RawAnimation LOOK_ANIM = RawAnimation.begin().thenPlay("animation.model.look");
    private static final double LOOK_MIN_DISTANCE = 2;
    private static final double LOOK_MAX_DISTANCE = Cells.range(6);
    private static final int LOOK_TICKS = 32;
    private static final int LOOK_RELEASE_TICK = 16;
    private static final int LOOK_COOLDOWN = Spell.TURN_TICKS / 2;
    private static final double LOOKING_COS = Math.cos(Math.toRadians(40));
    // its death: animation.model.burst swells, then bursts, its pool 2.5 blocks around (slime_burst in
    // undergrounds_spell_fx.py)
    private static final String BURST_TRIGGER = "burst";
    private static final RawAnimation BURST_ANIM = RawAnimation.begin().thenPlayAndHold("animation.model.burst");
    private static final int BURST_TICK = 13;
    private static final double BURST_RADIUS = 2.5;

    public ArachmutatedEntity(EntityType<? extends ArachmutatedEntity> entityType, Level world) {
        super(entityType, world);
        this.mouthDistance = 0.6;
        this.mouthHeight = 0.7;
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
                        .speed(SKIRMISH_SPEED)
                        .until((entity, target) -> choose(entity, target) != null)
                        .onStop(entity -> act(entity, ArachmutatedEntity::choose))),
                Pair.of(EntityState.ATTACKING, cast(LOOK_TRIGGER, LOOK_TICKS, LOOK_RELEASE_TICK, Spell.ARACHMUTATED_GAZE, LOOK_COOLDOWN,
                        DofusSoundEventRegistry.ARACHMUTATED_CAST, null,
                        (ArachmutatedEntity arachmutated, LivingEntity target) -> { },
                        ArachmutatedEntity::stareAt)),
                Pair.of(EntityState.CASTING, cast(DUST_TRIGGER, DUST_TICKS, DUST_RELEASE_TICK, Spell.ARACHMUTATED_DUST, DUST_COOLDOWN,
                        DofusSoundEventRegistry.ARACHMUTATED_CAST, null,
                        (ArachmutatedEntity arachmutated, LivingEntity target) ->
                                arachmutated.playEffect(DofusEntityRegistry.DUST_WHIRL, arachmutated.position()),
                        ArachmutatedEntity::throwDust)
                        .lockAim(DUST_AIM_LOCK_TICKS))
        );
    }

    /** Its dust first, then it stares. */
    @Nullable
    private static EntityState choose(DofusMobEntity entity, LivingEntity target) {
        if (isCastReady(entity, Spell.ARACHMUTATED_DUST) && canCastAt(entity, target, DUST_MIN_DISTANCE, DUST_MAX_DISTANCE)) {
            return EntityState.CASTING;
        }
        if (isCastReady(entity, Spell.ARACHMUTATED_GAZE) && canCastAt(entity, target, LOOK_MIN_DISTANCE, LOOK_MAX_DISTANCE)) {
            return EntityState.ATTACKING;
        }
        return null;
    }

    // --- Jet de Poussière -------------------------------------------------------------------------------------------

    private void throwDust(LivingEntity target) {
        this.shoot(DofusEntityRegistry.DUST_GUST, this.mouth(), target.position().add(0, target.getBbHeight() * 0.6, 0), DUST_SPEED);
    }

    /** Its dust on a player: in his eyes, he sees only a few cells away, and loses as much range. */
    @Override
    protected void landed(UndergroundProjectileEntity projectile, Vec3 at, @Nullable Player struck) {
        ServerLevel world = this.serverLevel();
        if (world == null) {
            return;
        }
        VilinsektSpellFxEntity.play(world, DofusEntityRegistry.DUST_CLOUD, struck != null ? struck.position() : at.subtract(0, 0.5, 0),
                projectile.getYRot(), 0.8f);
        this.playSoundAt(at, DofusSoundEventRegistry.DUSTMIGHT_CLOUD, 0.8f, 0.8f);
        if (struck != null) {
            int range = this.rollCritical(Spell.ARACHMUTATED_DUST) ? DUST_CRITICAL_RANGE : DUST_RANGE;
            struck.addEffect(new MobEffectInstance(DofusEffectRegistry.RANGE_LOSS, Spell.TURN_TICKS, range - 1), this);
            this.engage(struck);
        }
    }

    // --- Regard Effrayant -------------------------------------------------------------------------------------------

    private void stareAt(LivingEntity target) {
        ServerLevel world = this.serverLevel();
        if (world == null) {
            return;
        }
        this.playEffect(DofusEntityRegistry.DREAD_FLASH, this.position());
        if (target instanceof Player player && this.distanceTo(player) <= LOOK_MAX_DISTANCE + 1 && this.isLookedAtBy(player)) {
            this.hit(player, Spell.ARACHMUTATED_GAZE);
            UndergroundSpellFxEntity.playOn(world, DofusEntityRegistry.DREAD_GAZE, player, player.getEyeHeight() - 0.15,
                    yawTowards(player.position(), this.position()));
            this.playSoundAt(player.position(), SoundEvents.PHANTOM_BITE, 0.6f, 0.6f);
        }
    }

    private boolean isLookedAtBy(Player player) {
        Vec3 toward = this.getBoundingBox().getCenter().subtract(player.getEyePosition());
        return toward.normalize().dot(player.getViewVector(1)) >= LOOKING_COS && this.hasLineOfSight(player);
    }

    // --- its death --------------------------------------------------------------------------------------------------

    @Override
    public void die(DamageSource source) {
        boolean dying = !this.isRemoved() && !this.dead;
        super.die(source);
        if (dying && this.dead && this.level() instanceof ServerLevel world) {
            this.triggerAnim(ATTACK_CONTROLLER, BURST_TRIGGER);
            playSound(this, DofusSoundEventRegistry.ARACHMUTATED_BURST, 1f, 1f);
            // it doesn't go away with it: it is dead already
            ZoneMarkEntity.mark(world, this.onGround(this.position()), BURST_RADIUS, BURST_TICK, null);
        }
    }

    @Override
    protected void tickDeath() {
        super.tickDeath();
        if (this.deathTime == BURST_TICK) {
            this.burst();
        }
    }

    /** It bursts: its slime on the players around. */
    private void burst() {
        ServerLevel world = this.serverLevel();
        if (world == null) {
            return;
        }
        Vec3 at = this.onGround(this.position());
        this.playEffect(DofusEntityRegistry.SLIME_BURST, at);
        world.sendParticles(ParticleTypes.ITEM_SLIME, at.x, at.y + 0.5, at.z, 40, 0.6, 0.4, 0.6, 0.15);
        this.playSoundAt(at, SoundEvents.SLIME_BLOCK_BREAK, 1.2f, 0.7f);
        for (Player player : this.playersAround(at, BURST_RADIUS)) {
            this.hit(player, Spell.ARACHMUTATED_BURST);
        }
    }

    @Override
    protected void addTriggers(AnimationController<FieldPlantEntity> attackController) {
        attackController.triggerableAnim(DUST_TRIGGER, DUST_ANIM).triggerableAnim(LOOK_TRIGGER, LOOK_ANIM)
                .triggerableAnim(BURST_TRIGGER, BURST_ANIM);
    }

    // --- sounds ---------------------------------------------------------------------------------------------------

    @Override
    protected SoundEvent getStepSound(boolean running) {
        return DofusSoundEventRegistry.ARACHMUTATED_STEP;
    }

    @Override
    protected SoundEvent getDeathSound() {
        return DofusSoundEventRegistry.ARACHMUTATED_DEATH;
    }
}
