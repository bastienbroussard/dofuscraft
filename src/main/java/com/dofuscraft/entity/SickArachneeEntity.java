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
import net.minecraft.core.BlockPos;
import net.minecraft.core.particles.BlockParticleOption;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.attributes.AttributeSupplier;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.RenderShape;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.phys.Vec3;
import org.jetbrains.annotations.Nullable;

import java.util.List;

/**
 * The Arakne Malade of Dofus 3: it leaps at where its target stands and crashes flat on the ground there (Frappe
 * Morveuse, twice a turn: Earth damage on a cell around it), the zone marked as it gets ready; from a bit away, it spits a
 * big gob, lobbed to where its target stands, splashing (Glaire Obscure, once a turn: Water damage).
 */
public class SickArachneeEntity extends UndergroundMobEntity {
    private static final List<MobGrade> GRADES = List.of(
            new MobGrade(11, 1342, 49, 5, 44, 44, 44, 44, 13, -9, 6, 1, -9, 6, 0, 0),
            new MobGrade(12, 1488, 56, 5, 48, 48, 48, 48, 16, -8, 7, 2, -8, 7, 0, 0),
            new MobGrade(13, 1638, 64, 5, 52, 52, 52, 52, 19, -7, 8, 3, -7, 8, 0, 0),
            new MobGrade(14, 1792, 72, 5, 56, 56, 56, 56, 22, -6, 9, 4, -6, 9, 0, 0),
            new MobGrade(15, 1950, 81, 5, 60, 60, 60, 60, 25, -5, 10, 5, -5, 10, 0, 0));
    public static final int MOVEMENT_POINTS = 5;
    private static final int DODGE = 10;

    private static final double CHASE_SPEED = 1;
    // Frappe Morveuse: animation.model.stomp (tools/models/arachnees.py) takes off, then crashes at its release, on the
    // server 2 ticks later. It leaps at most this far, the zone a cell around (snotty_stomp in undergrounds_spell_fx.py)
    private static final String STOMP_TRIGGER = "stomp";
    private static final RawAnimation STOMP_ANIM = RawAnimation.begin().thenPlay("animation.model.stomp");
    private static final double STOMP_START_GAP = 1.6;
    private static final int STOMP_TICKS = 28;
    private static final int STOMP_RELEASE_TICK = 14;
    private static final int STOMP_LEAP_TICKS = 7;
    private static final double STOMP_REACH = 2.6;
    private static final double STOMP_RADIUS = Cells.range(1);
    private static final int STOMP_COOLDOWN = Spell.TURN_TICKS / 2;
    // Glaire Obscure, from 1 to 3 cells: animation.model.spit, the gob lobbed out of its mouth, splashing on a cell around
    private static final String SPIT_TRIGGER = "spit";
    private static final RawAnimation SPIT_ANIM = RawAnimation.begin().thenPlay("animation.model.spit");
    private static final double SPIT_MIN_DISTANCE = 2.5;
    private static final double SPIT_MAX_DISTANCE = Cells.range(3);
    private static final int SPIT_TICKS = 26;
    private static final int SPIT_RELEASE_TICK = 14;
    private static final int SPIT_FLIGHT_TICKS = 10;
    private static final double SPIT_FLIGHT_TICKS_PER_BLOCK = 1.5;
    private static final double SPLASH_RADIUS = Cells.zone(1);

    // where it is about to crash
    private Vec3 stompSpot = Vec3.ZERO;

    public SickArachneeEntity(EntityType<? extends SickArachneeEntity> entityType, Level world) {
        super(entityType, world);
        this.mouthDistance = 0.65;
        this.mouthHeight = 0.35;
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
                        .onStop(entity -> act(entity, SickArachneeEntity::choose))),
                Pair.of(EntityState.ATTACKING, cast(STOMP_TRIGGER, STOMP_TICKS, STOMP_RELEASE_TICK, Spell.SICK_ARACHNEE_STOMP, STOMP_COOLDOWN,
                        DofusSoundEventRegistry.SICK_ARACHNEE_STOMP, DofusSoundEventRegistry.SICK_ARACHNEE_STOMP_VOICE,
                        (SickArachneeEntity arachnee, LivingEntity target) -> arachnee.getReady(target),
                        (SickArachneeEntity arachnee, LivingEntity target) -> arachnee.stomp())
                        .lockAim(STOMP_RELEASE_TICK)),
                Pair.of(EntityState.CASTING, cast(SPIT_TRIGGER, SPIT_TICKS, SPIT_RELEASE_TICK, Spell.SICK_ARACHNEE_SPIT, ONCE_A_TURN_TICKS,
                        DofusSoundEventRegistry.SICK_ARACHNEE_SPIT, DofusSoundEventRegistry.SICK_ARACHNEE_SPIT_VOICE,
                        (SickArachneeEntity arachnee, LivingEntity target) -> { },
                        SickArachneeEntity::spit))
        );
    }

    /** It crashes on a target close to it; else its gob, in range. */
    @Nullable
    private static EntityState choose(DofusMobEntity entity, LivingEntity target) {
        if (isCastReady(entity, Spell.SICK_ARACHNEE_STOMP) && ChaseBehavior.gap(entity, target) <= STOMP_START_GAP
                && Math.abs(target.getY() - entity.getY()) < 1.5 && entity.hasLineOfSight(target)) {
            return EntityState.ATTACKING;
        }
        if (isCastReady(entity, Spell.SICK_ARACHNEE_SPIT) && canCastAt(entity, target, SPIT_MIN_DISTANCE, SPIT_MAX_DISTANCE)) {
            return EntityState.CASTING;
        }
        return null;
    }

    // --- Frappe Morveuse --------------------------------------------------------------------------------------------

    private void getReady(LivingEntity target) {
        this.stompSpot = this.spotOf(target, STOMP_REACH);
        this.setFacing(yawTowards(this.position(), this.stompSpot));
        this.markZone(this.stompSpot, STOMP_RADIUS, STOMP_RELEASE_TICK);
        this.later(STOMP_RELEASE_TICK - STOMP_LEAP_TICKS, () -> this.leap(this.stompSpot, STOMP_LEAP_TICKS));
    }

    private void stomp() {
        ServerLevel world = this.serverLevel();
        if (world == null) {
            return;
        }
        Vec3 at = this.stompSpot;
        this.playEffect(DofusEntityRegistry.SNOTTY_STOMP, at);
        BlockState ground = world.getBlockState(BlockPos.containing(at.x, at.y - 0.2, at.z));
        if (ground.getRenderShape() != RenderShape.INVISIBLE) {
            world.sendParticles(new BlockParticleOption(ParticleTypes.BLOCK, ground), at.x, at.y + 0.2, at.z, 30, STOMP_RADIUS * 0.4, 0.1,
                    STOMP_RADIUS * 0.4, 0.12);
        }
        this.playSoundAt(at, SoundEvents.MACE_SMASH_GROUND, 0.5f, 1.2f);
        for (Player player : this.playersAround(at, STOMP_RADIUS)) {
            this.hit(player, Spell.SICK_ARACHNEE_STOMP);
        }
    }

    // --- Glaire Obscure ---------------------------------------------------------------------------------------------

    private void spit(LivingEntity target) {
        Vec3 to = this.spotOf(target, SPIT_MAX_DISTANCE + 2);
        Vec3 from = this.mouth();
        int ticks = (int) Math.round(SPIT_FLIGHT_TICKS + from.distanceTo(to) * SPIT_FLIGHT_TICKS_PER_BLOCK);
        this.lob(DofusEntityRegistry.SNOT_GLOB, from, to, ticks);
        this.markZone(to, SPLASH_RADIUS, ticks);
    }

    /** The gob splashes: on the ground under what it hit. */
    @Override
    protected void landed(UndergroundProjectileEntity projectile, Vec3 at, @Nullable Player struck) {
        Vec3 ground = this.onGround(at);
        this.playEffect(DofusEntityRegistry.SNOT_SPLASH, ground);
        this.playSoundAt(ground, SoundEvents.SLIME_BLOCK_BREAK, 1f, 0.8f);
        for (Player player : this.playersAround(ground, SPLASH_RADIUS)) {
            this.hit(player, Spell.SICK_ARACHNEE_SPIT);
        }
    }

    @Override
    protected void addTriggers(AnimationController<FieldPlantEntity> attackController) {
        attackController.triggerableAnim(STOMP_TRIGGER, STOMP_ANIM).triggerableAnim(SPIT_TRIGGER, SPIT_ANIM);
    }

    // --- sounds ---------------------------------------------------------------------------------------------------

    @Override
    protected SoundEvent getStepSound(boolean running) {
        return DofusSoundEventRegistry.SQUIRROL_STEP;
    }

    @Override
    protected SoundEvent getHurtVoice() {
        return DofusSoundEventRegistry.SICK_ARACHNEE_HURT_VOICE;
    }

    @Override
    protected SoundEvent getDeathVoice() {
        return DofusSoundEventRegistry.SICK_ARACHNEE_DEATH_VOICE;
    }

    @Override
    protected SoundEvent getDeathSound() {
        return DofusSoundEventRegistry.ARACHNEE_DEATH;
    }
}
