package com.dofuscraft.entity;

import com.dofuscraft.entity.ai.EntityState;
import com.dofuscraft.entity.ai.brain.behavior.CastAtTargetBehavior;
import com.dofuscraft.entity.ai.brain.behavior.ChaseBehavior;
import com.dofuscraft.registry.DofusSoundEventRegistry;
import com.dofuscraft.spell.ActionPoints;
import com.dofuscraft.spell.Cells;
import com.dofuscraft.spell.PushDamage;
import com.dofuscraft.spell.Spell;
import com.mojang.datafixers.util.Pair;
import net.minecraft.core.particles.BlockParticleOption;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundEvent;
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
 * The Mirgrillon of Dofus 3 (monster 3942), a Vilinsekt: an armored beetle, a pencil for a spear and a sewing button
 * for a shield. It comes at its target and thrusts its pencil through the 2 cells in front of it (Mini Empalement,
 * twice a turn, Earth), and bashes it with its button (Coup de Boutonclier, every other turn: Fire damage, pushed back
 * a cell, -2 action points for a turn). Both strike straight ahead, where it aimed as it wound up: it stops turning to
 * its target from then on (see CastAtTargetBehavior#lockAim), a player stepping aside is missed.
 */
public class CrooketEntity extends VilinsektEntity {
    private static final List<MobGrade> GRADES = List.of(
            new MobGrade(32, 5248, 340, 6, 128, 128, 128, 128, 96, 0, 6, 2, 0, -14, -2, 0),
            new MobGrade(34, 5712, 370, 6, 136, 136, 136, 136, 102, 0, 7, 4, 0, -13, -3, 0),
            new MobGrade(36, 6192, 410, 6, 144, 144, 144, 144, 108, 0, 8, 6, 0, -12, -3, 0),
            new MobGrade(38, 6688, 440, 6, 152, 152, 152, 152, 114, 0, 9, 8, 0, -11, -3, 0),
            new MobGrade(40, 7200, 480, 6, 160, 160, 160, 160, 120, 0, 10, 10, 0, -10, -3, 0));
    public static final int MOVEMENT_POINTS = 3;
    private static final int DODGE = 20;

    private static final double CHASE_SPEED = 1;
    private static final double START_DISTANCE = tiny(1.2);
    // Mini Empalement, twice a turn: animation.model.attack (tools/models/crooket.py) draws the pencil back at 0.25 s
    // and thrusts it at 0.45 s, on the server 2 ticks later, through a line of 2 cells in front of it, about as
    // wide as one. It aims until its pencil is drawn back: a tiny player moving aside gets out of the line in the 0.3 s
    // left, one standing there is struck
    private static final int IMPALEMENT_TICKS = 20;
    private static final int IMPALEMENT_RELEASE_TICK = 11;
    private static final int IMPALEMENT_AIM_LOCK_TICKS = 6;
    private static final int IMPALEMENT_COOLDOWN = Spell.TURN_TICKS / 2;
    private static final double IMPALEMENT_LENGTH = tiny(Cells.range(2));
    private static final double IMPALEMENT_HALF_WIDTH = tiny(0.6);
    // Coup de Boutonclier, every other turn: animation.model.cast winds up at 0.23 s and bashes at 0.45 s, pushing back
    // a cell what is still in front of its button; it aims until it wound up
    private static final int BUTTONSHIELD_TICKS = 18;
    private static final int BUTTONSHIELD_RELEASE_TICK = 11;
    private static final int BUTTONSHIELD_AIM_LOCK_TICKS = 6;
    private static final int BUTTONSHIELD_COOLDOWN = Spell.TURN_TICKS;
    private static final double BUTTONSHIELD_REACH = tiny(1.8);
    private static final double BUTTONSHIELD_HALF_WIDTH = tiny(0.9);
    private static final double PUSH = tiny(1);

    public CrooketEntity(EntityType<? extends CrooketEntity> entityType, Level world) {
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
        CastAtTargetBehavior impalement = castAt(IMPALEMENT_TICKS, IMPALEMENT_RELEASE_TICK, Spell.CROOKET_MINI_IMPALEMENT,
                ATTACK_TRIGGER, IMPALEMENT_COOLDOWN, DofusSoundEventRegistry.CROOKET_IMPALEMENT,
                (CrooketEntity crooket, LivingEntity target) -> crooket.miniImpalement())
                .lockAim(IMPALEMENT_AIM_LOCK_TICKS);
        CastAtTargetBehavior buttonshield = castAt(BUTTONSHIELD_TICKS, BUTTONSHIELD_RELEASE_TICK, Spell.CROOKET_BUTTONSHIELD_BLOW,
                CAST_TRIGGER, BUTTONSHIELD_COOLDOWN, DofusSoundEventRegistry.CROOKET_BUTTONSHIELD,
                (CrooketEntity crooket, LivingEntity target) -> crooket.buttonshieldBlow(target))
                .lockAim(BUTTONSHIELD_AIM_LOCK_TICKS);
        this.brain.setBehaviors(
                lookForTarget(),
                Pair.of(EntityState.APPROACHING, new ChaseBehavior()
                        .speed(CHASE_SPEED)
                        .reach(START_DISTANCE)
                        .until((entity, target) -> choose(entity, target) != null)
                        .onStop(entity -> act(entity, CrooketEntity::choose))),
                Pair.of(EntityState.ATTACKING, impalement),
                Pair.of(EntityState.CASTING, buttonshield)
        );
    }

    /** At its feet: its pencil first, the heavier blow, then its button, which pushes the target away. */
    @Nullable
    private static EntityState choose(DofusMobEntity entity, LivingEntity target) {
        if (ChaseBehavior.gap(entity, target) > START_DISTANCE) {
            return null;
        }
        if (isCastReady(entity, Spell.CROOKET_MINI_IMPALEMENT)) {
            return EntityState.ATTACKING;
        }
        if (isCastReady(entity, Spell.CROOKET_BUTTONSHIELD_BLOW)
                && ActionPoints.canAfford(entity, Spell.CROOKET_BUTTONSHIELD_BLOW.actionPoints())) {
            return EntityState.CASTING;
        }
        return null;
    }

    /** Mini Empalement: its pencil thrust through the line of 2 cells in front of it. */
    private void miniImpalement() {
        ServerLevel world = this.serverLevel();
        if (world == null) {
            return;
        }
        Vec3 facing = Vec3.directionFromRotation(0, this.getYRot());
        for (Player player : this.playersAround(this.position(), IMPALEMENT_LENGTH + this.getBbWidth())) {
            if (this.isInFront(player, IMPALEMENT_LENGTH, IMPALEMENT_HALF_WIDTH)) {
                this.hit(player, Spell.CROOKET_MINI_IMPALEMENT);
            }
        }
        Vec3 tip = this.position().add(facing.scale(IMPALEMENT_LENGTH)).add(0, this.getBbHeight() * 0.4, 0);
        world.sendParticles(ParticleTypes.CRIT, tip.x, tip.y, tip.z, 6, tiny(0.4), tiny(0.2), tiny(0.4), 0.1);
        world.sendParticles(new BlockParticleOption(ParticleTypes.BLOCK, Blocks.DIRT.defaultBlockState()),
                tip.x, this.getY(), tip.z, 5, tiny(0.6), 0, tiny(0.6), 0.02);
    }

    /**
     * Whether a player is in the band this long in front of it (from its front to the near side of the player), this
     * wide on each side of where it faces (to the near side of the player too).
     */
    private boolean isInFront(Player player, double length, double halfWidth) {
        Vec3 facing = Vec3.directionFromRotation(0, this.getYRot());
        Vec3 side = new Vec3(-facing.z, 0, facing.x);
        Vec3 toward = new Vec3(player.getX() - this.getX(), 0, player.getZ() - this.getZ());
        double along = toward.dot(facing);
        return along > 0 && along <= length + this.getBbWidth() / 2 + player.getBbWidth() / 2
                && Math.abs(toward.dot(side)) <= halfWidth + player.getBbWidth() / 2
                && Math.abs(player.getY() - this.getY()) < this.getBbHeight();
    }

    /** Coup de Boutonclier: its button bashed on its target if still in front of it, pushed back a cell. */
    private void buttonshieldBlow(LivingEntity target) {
        if (!(target instanceof Player player) || !this.isInFront(player, BUTTONSHIELD_REACH, BUTTONSHIELD_HALF_WIDTH)) {
            return;
        }
        this.hit(player, Spell.CROOKET_BUTTONSHIELD_BLOW);
        this.knock(player, player.position().subtract(this.position()), PUSH);
        PushDamage.thrown(player, this, 1);
        ServerLevel world = this.serverLevel();
        if (world != null) {
            world.sendParticles(ParticleTypes.SMALL_FLAME, player.getX(), player.getY() + player.getBbHeight() * 0.5,
                    player.getZ(), 6, player.getBbWidth() / 2, player.getBbHeight() / 4, player.getBbWidth() / 2, 0.02);
        }
    }

    @Override
    protected SoundEvent getDyingSound() {
        return DofusSoundEventRegistry.CROOKET_DEATH;
    }
}
