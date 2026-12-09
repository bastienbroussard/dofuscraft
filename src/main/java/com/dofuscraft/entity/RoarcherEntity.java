package com.dofuscraft.entity;

import com.dofuscraft.entity.ai.EntityState;
import com.dofuscraft.entity.ai.brain.behavior.BiteBehavior;
import com.dofuscraft.entity.ai.brain.behavior.CastAtTargetBehavior;
import com.dofuscraft.entity.ai.brain.behavior.ChaseBehavior;
import com.dofuscraft.entity.ai.brain.behavior.SkirmishBehavior;
import com.dofuscraft.registry.DofusSoundEventRegistry;
import com.dofuscraft.spell.ActionPoints;
import com.dofuscraft.spell.Spell;
import com.mojang.datafixers.util.Pair;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.attributes.AttributeSupplier;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.Vec3;
import org.jetbrains.annotations.Nullable;

import java.util.List;

/**
 * The Cafarcher of Dofus 3 (monster 3940), a Vilinsekt: a cockroach archer, its bow a paperclip, its arrows toothpicks.
 * It keeps its distance and shoots its toothpicks twice a turn (Tir de Cure-dent, from 3 to 6 cells: a toothpick
 * flying to where its target stood, bursting into flames, see ToothpickEntity), and stabs with one the players who come
 * at it (Coup de Cure-dent, in melee). Fire.
 */
public class RoarcherEntity extends VilinsektEntity {
    private static final List<MobGrade> GRADES = List.of(
            new MobGrade(32, 5248, 280, 6, 128, 128, 128, 128, 96, 11, -9, 0, 0, -13, -2, 0),
            new MobGrade(34, 5712, 310, 6, 136, 136, 136, 136, 102, 12, -8, 0, 0, -11, -3, 0),
            new MobGrade(36, 6192, 340, 6, 144, 144, 144, 144, 108, 13, -7, 0, 0, -9, -3, 0),
            new MobGrade(38, 6688, 370, 6, 152, 152, 152, 152, 114, 14, -6, 0, 0, -7, -3, 0),
            new MobGrade(40, 7200, 400, 6, 160, 160, 160, 160, 120, 15, -5, 0, 0, -5, -3, 0));
    public static final int MOVEMENT_POINTS = 3;
    private static final int DODGE = 5;

    // the distances it keeps from its target, its toothpicks flying from 3 to 6 cells
    private static final double MIN_DISTANCE = cells(3);
    private static final double MAX_DISTANCE = cells(5);
    private static final double SKIRMISH_SPEED = 1;
    // Tir de Cure-dent, twice a turn: animation.model.cast (tools/models/roarcher.py) looses the toothpick it holds at
    // 0.6 s, on the server 2 ticks later, then pulls a new one out of its quiver until 1.5 s
    private static final double SHOT_MIN_DISTANCE = cells(2.5);
    private static final double SHOT_MAX_DISTANCE = cells(6);
    private static final int SHOT_TICKS = 30;
    private static final int SHOT_RELEASE_TICK = 14;
    private static final int SHOT_COOLDOWN = Spell.TURN_TICKS / 2;
    // where its toothpick leaves its bow (the string of animation.model.cast at its release, tools/models/roarcher.py),
    // in blocks at its size: in front of it, on its left, at the height of its arms
    private static final double BOW_DISTANCE = 0.9 * SCALE;
    private static final double BOW_LEFT = 0.44 * SCALE;
    private static final double BOW_HEIGHT = 0.72 * SCALE;
    // Coup de Cure-dent, in melee: animation.model.attack stabs at 0.4 s
    private static final int WHACK_TICKS = 20;
    private static final int WHACK_TICK = 10;
    private static final double WHACK_START_DISTANCE = cells(0.5);
    private static final double WHACK_REACH = cells(0.8);
    private static final double WHACK_KNOCKBACK = 0.2;

    public RoarcherEntity(EntityType<? extends RoarcherEntity> entityType, Level world) {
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
        BiteBehavior whack = strike(WHACK_TICKS, WHACK_TICK, Spell.ROARCHER_TOOTHPICK_WHACK, WHACK_REACH, WHACK_KNOCKBACK,
                DofusSoundEventRegistry.ROARCHER_TOOTHPICK_WHACK, null, null);
        CastAtTargetBehavior shot = castAt(SHOT_TICKS, SHOT_RELEASE_TICK, Spell.ROARCHER_TOOTHPICK_SHOT, CAST_TRIGGER,
                SHOT_COOLDOWN, DofusSoundEventRegistry.ROARCHER_TOOTHPICK_SHOT,
                (RoarcherEntity roarcher, LivingEntity target) -> roarcher.shoot(target));
        this.brain.setBehaviors(
                lookForTarget(),
                Pair.of(EntityState.APPROACHING, new SkirmishBehavior()
                        .distance(MIN_DISTANCE, MAX_DISTANCE)
                        .speed(SKIRMISH_SPEED)
                        .until((entity, target) -> choose(entity, target) != null)
                        .onStop(entity -> act(entity, RoarcherEntity::choose))),
                Pair.of(EntityState.ATTACKING, whack),
                Pair.of(EntityState.CASTING, shot)
        );
    }

    /** Its stab at a player at its feet; else a toothpick at its target in range. */
    @Nullable
    private static EntityState choose(DofusMobEntity entity, LivingEntity target) {
        if (ChaseBehavior.gap(entity, target) <= WHACK_START_DISTANCE
                && ActionPoints.canAfford(entity, Spell.ROARCHER_TOOTHPICK_WHACK.actionPoints())) {
            return EntityState.ATTACKING;
        }
        if (isCastReady(entity, Spell.ROARCHER_TOOTHPICK_SHOT) && canCastAt(entity, target, SHOT_MIN_DISTANCE, SHOT_MAX_DISTANCE)) {
            return EntityState.CASTING;
        }
        return null;
    }

    /** Tir de Cure-dent: the toothpick leaves its bow for its target. */
    private void shoot(LivingEntity target) {
        Vec3 bow = this.position()
                .add(Vec3.directionFromRotation(0, this.getYRot()).scale(BOW_DISTANCE))
                .add(Vec3.directionFromRotation(0, this.getYRot() - 90).scale(BOW_LEFT))
                .add(0, BOW_HEIGHT, 0);
        ToothpickEntity.shoot(this, bow, target, cells(1));
    }

    /** Its toothpick hit a player: Fire damage. */
    void toothpickHit(Player player) {
        this.hit(player, Spell.ROARCHER_TOOTHPICK_SHOT);
    }

    @Override
    protected SoundEvent getDyingSound() {
        return DofusSoundEventRegistry.ROARCHER_DEATH;
    }
}
