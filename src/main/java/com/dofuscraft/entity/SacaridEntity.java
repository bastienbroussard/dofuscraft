package com.dofuscraft.entity;

import com.dofuscraft.entity.ai.EntityState;
import com.dofuscraft.entity.ai.brain.behavior.CastAtTargetBehavior;
import com.dofuscraft.entity.ai.brain.behavior.ChaseBehavior;
import com.dofuscraft.entity.spell.VilinsektSpellFxEntity;
import com.dofuscraft.fight.Fights;
import com.dofuscraft.registry.DofusEntityRegistry;
import com.dofuscraft.registry.DofusSoundEventRegistry;
import com.dofuscraft.spell.ActionPoints;
import com.dofuscraft.spell.Cells;
import com.dofuscraft.spell.Spell;
import com.geckolib.animation.AnimationController;
import com.geckolib.animation.RawAnimation;
import com.mojang.datafixers.util.Pair;
import net.minecraft.core.particles.BlockParticleOption;
import net.minecraft.core.particles.DustParticleOptions;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.world.entity.EntitySpawnReason;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.attributes.AttributeSupplier;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.phys.Vec3;
import org.jetbrains.annotations.Nullable;

import java.util.List;

/**
 * The Sakarien of Dofus 3 (monster 3943), a Vilinsekt: a big beetle with huge fists. It comes at its target and
 * slams its fists on the ground (Frappe Circulaire, once a turn: Earth damage all around it on 2 cells), and every 3
 * turns, not on its first one, summons a dustmight 1 to 3 cells away (Invocation de Poupoussière, one at a time, see
 * DustmightEntity), crouching with its fists clenched (animation.model.summon).
 */
public class SacaridEntity extends VilinsektEntity {
    private static final List<MobGrade> GRADES = List.of(
            new MobGrade(32, 5248, 360, 6, 128, 128, 128, 128, 96, 0, 2, 0, -16, -10, -2, 0),
            new MobGrade(34, 5712, 400, 6, 136, 136, 136, 136, 102, 0, 4, 0, -14, -8, -3, 0),
            new MobGrade(36, 6192, 440, 6, 144, 144, 144, 144, 108, 0, 6, 0, -12, -6, -3, 0),
            new MobGrade(38, 6688, 480, 6, 152, 152, 152, 152, 114, 0, 8, 0, -10, -4, -3, 0),
            new MobGrade(40, 7200, 520, 6, 160, 160, 160, 160, 120, 0, 10, 0, -8, -2, -3, 0));
    public static final int MOVEMENT_POINTS = 4;
    private static final int DODGE = 0;

    private static final RawAnimation SUMMON_ANIM = RawAnimation.begin().thenPlay("animation.model.summon");
    private static final String SUMMON_TRIGGER = "summon";
    private static final double CHASE_SPEED = 1;
    // Frappe Circulaire, once a turn: animation.model.attack (tools/models/sacarid.py) jumps and slams its fists at
    // 0.5 s, on the server 2 ticks later, on 2 cells all around it
    private static final double ROUNDHOUSE_RADIUS = tiny(Cells.range(2));
    private static final int ROUNDHOUSE_TICKS = 22;
    private static final int ROUNDHOUSE_RELEASE_TICK = 12;
    // its ring, made 2.5 blocks wide by tools/models/vilinsekt_spell_fx.py
    private static final double QUAKE_MODEL_RADIUS = 2.5;
    // Invocation de Poupoussière, every 3 turns from its second one: animation.model.summon thrusts its fist to the
    // ground at 0.7 s, the dustmight popping out 1 to 3 cells away
    private static final int SUMMON_TICKS = 28;
    private static final int SUMMON_RELEASE_TICK = 16;
    private static final int SUMMON_COOLDOWN = 3 * Spell.TURN_TICKS;
    private static final double SUMMON_DISTANCE = tiny(2.5);
    private static final double SUMMON_MAX_DISTANCE = tiny(Cells.range(3));
    private static final int SUMMON_COLOR = 0x8FCB4A;

    @Nullable
    private DustmightEntity summoned;
    // whether it was fighting on its last tick: its summon waits a turn from the start of a fight
    private boolean wasFighting;

    public SacaridEntity(EntityType<? extends SacaridEntity> entityType, Level world) {
        super(entityType, world);
    }

    public static AttributeSupplier.Builder createAttributes() {
        return createVilinsektAttributes(GRADES, MOVEMENT_POINTS, DODGE);
    }

    @Override
    protected List<MobGrade> getGrades() {
        return GRADES;
    }

    @Override
    protected void initBrain() {
        CastAtTargetBehavior roundhouse = castAt(ROUNDHOUSE_TICKS, ROUNDHOUSE_RELEASE_TICK, Spell.SACARID_ROUNDHOUSE, ATTACK_TRIGGER,
                ONCE_A_TURN_TICKS, DofusSoundEventRegistry.SACARID_ROUNDHOUSE,
                (SacaridEntity sacarid, LivingEntity target) -> sacarid.roundhouse());
        CastAtTargetBehavior summon = castAt(SUMMON_TICKS, SUMMON_RELEASE_TICK, Spell.SACARID_SUMMON_DUSTMIGHT, SUMMON_TRIGGER,
                SUMMON_COOLDOWN, DofusSoundEventRegistry.SACARID_SUMMON,
                (SacaridEntity sacarid, LivingEntity target) -> sacarid.summonDustmight(target));
        this.brain.setBehaviors(
                lookForTarget(),
                Pair.of(EntityState.APPROACHING, new ChaseBehavior()
                        .speed(CHASE_SPEED)
                        .reach(ROUNDHOUSE_RADIUS / 2)
                        .until((entity, target) -> choose(entity, target) != null)
                        .onStop(entity -> act(entity, SacaridEntity::choose))),
                Pair.of(EntityState.ATTACKING, roundhouse),
                Pair.of(EntityState.RALLYING, summon)
        );
    }

    /** Its dustmight when it can and has none; else its fists, its target close enough. */
    @Nullable
    private static EntityState choose(DofusMobEntity entity, LivingEntity target) {
        SacaridEntity sacarid = (SacaridEntity) entity;
        if ((sacarid.summoned == null || !sacarid.summoned.isAlive()) && isCastReady(entity, Spell.SACARID_SUMMON_DUSTMIGHT)) {
            return EntityState.RALLYING;
        }
        if (isCastReady(entity, Spell.SACARID_ROUNDHOUSE)
                && horizontalDistance(entity.position(), target.position()) <= ROUNDHOUSE_RADIUS + target.getBbWidth() / 2
                && ActionPoints.canAfford(entity, Spell.SACARID_ROUNDHOUSE.actionPoints())) {
            return EntityState.ATTACKING;
        }
        return null;
    }

    @Override
    public void tick() {
        super.tick();
        boolean fighting = this.getFight() != null;
        if (fighting && !this.wasFighting && !this.level().isClientSide()) {
            // not on its first turn, like in Dofus (délai initial)
            this.cooldown(Spell.SACARID_SUMMON_DUSTMIGHT, Spell.TURN_TICKS);
        }
        this.wasFighting = fighting;
    }

    /** Frappe Circulaire: its fists on the ground, the players around it struck, its ring spreading. */
    private void roundhouse() {
        ServerLevel world = this.serverLevel();
        if (world == null) {
            return;
        }
        VilinsektSpellFxEntity.play(world, DofusEntityRegistry.SACARID_QUAKE, this.position(), this.getYRot(),
                (float) (ROUNDHOUSE_RADIUS / QUAKE_MODEL_RADIUS));
        world.sendParticles(new BlockParticleOption(ParticleTypes.BLOCK, Blocks.DIRT.defaultBlockState()),
                this.getX(), this.getY() + 0.02, this.getZ(), 24, ROUNDHOUSE_RADIUS / 2, 0.01, ROUNDHOUSE_RADIUS / 2, 0.05);
        for (Player player : this.playersAround(this.position(), ROUNDHOUSE_RADIUS)) {
            this.hit(player, Spell.SACARID_ROUNDHOUSE);
        }
    }

    /** Invocation de Poupoussière: a dustmight pops out of the ground between it and its target. */
    private void summonDustmight(LivingEntity target) {
        ServerLevel world = this.serverLevel();
        if (world == null) {
            return;
        }
        Vec3 at = this.toward(target.position(), Math.min(SUMMON_DISTANCE, Math.max(tiny(2), this.distanceTo(target) / 2)));
        DustmightEntity dustmight = DofusEntityRegistry.DUSTMIGHT.create(world, EntitySpawnReason.MOB_SUMMONED);
        if (dustmight == null) {
            return;
        }
        dustmight.snapTo(at.x, at.y, at.z, this.getYRot(), 0);
        // where it fits, else at its feet
        if (!world.noCollision(dustmight) || at.distanceTo(this.position()) > SUMMON_MAX_DISTANCE) {
            dustmight.snapTo(this.getX(), this.getY(), this.getZ(), this.getYRot(), 0);
        }
        dustmight.setSummoner(this);
        world.addFreshEntity(dustmight);
        this.summoned = dustmight;
        Fights.join(dustmight, this);
        Vec3 spot = dustmight.position();
        VilinsektSpellFxEntity.play(world, DofusEntityRegistry.SUMMON_PUFF, spot, this.getYRot(), SCALE);
        world.sendParticles(new DustParticleOptions(SUMMON_COLOR, 1f), spot.x, spot.y + tiny(0.4), spot.z, 14,
                tiny(0.6), tiny(0.4), tiny(0.6), 0);
    }

    @Override
    protected void addTriggers(AnimationController<FieldPlantEntity> attackController) {
        attackController.triggerableAnim(SUMMON_TRIGGER, SUMMON_ANIM);
    }

    @Override
    protected SoundEvent getDyingSound() {
        return DofusSoundEventRegistry.SACARID_DEATH;
    }
}
