package com.dofuscraft.entity;

import com.dofuscraft.entity.ai.EntityState;
import com.dofuscraft.registry.DofusEffectRegistry;
import com.dofuscraft.registry.DofusEntityRegistry;
import com.dofuscraft.registry.DofusSoundEventRegistry;
import com.dofuscraft.spell.Cells;
import com.dofuscraft.spell.Spell;
import com.mojang.datafixers.util.Pair;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.attributes.AttributeSupplier;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.Level;
import org.jetbrains.annotations.Nullable;

import java.util.List;

/**
 * The Chafer Piquier of Incarnam (monster 4049 of Dofus 3), level 7 to 11. Empalement: its pike goes through all who stand
 * in the 2 cells in front of it; Euphorie malsaine, every 3 turns: 10 more damage to all its group for a turn.
 */
public class ChaferPikemanEntity extends ChaferEntity {
    private static final List<MobGrade> GRADES = List.of(
            new MobGrade(7, 160, 36, 7, 20, 0, 0, 0, 0, 0, 0, 0, 10, 0, 6, 0),
            new MobGrade(8, 190, 40, 7, 30, 0, 0, 0, 0, 0, 0, 0, 11, 0, 6, 0),
            new MobGrade(9, 230, 44, 7, 40, 0, 0, 0, 0, 0, 0, 0, 12, 0, 6, 0),
            new MobGrade(10, 280, 49, 7, 50, 0, 0, 0, 0, 0, 0, 0, 13, 0, 6, 0),
            new MobGrade(11, 340, 54, 7, 60, 0, 0, 0, 0, 0, 0, 0, 14, 0, 6, 0));
    private static final int MOVEMENT_POINTS = 3;

    // animation.model.attack (tools/models/incarnam_chafers.py) pulls its spear back, then thrusts at 0.7 s, not turning
    // anymore a while before
    private static final double THRUST_START_DISTANCE = 2.8;
    private static final int THRUST_TICKS = 35;
    private static final int THRUST_RELEASE_TICK = 16;
    private static final int THRUST_AIM_LOCK_TICKS = 7;
    private static final int THRUST_VOICE_TICK = 9;
    private static final double THRUST_REACH = Cells.range(2);
    private static final double THRUST_HALF_WIDTH = 0.3;
    // how far its effect was made to go
    private static final double THRUST_MODEL_REACH = 4.5;
    private static final double THRUST_HEIGHT = 0.8;
    // animation.model.cast bangs its spear on the ground at 0.45 s
    private static final int EUPHORIA_TICKS = 35;
    private static final int EUPHORIA_RELEASE_TICK = 11;
    private static final int EUPHORIA_VOICE_TICK = 2;
    private static final int EUPHORIA_COOLDOWN = 3 * Spell.TURN_TICKS;
    private static final int EUPHORIA_DAMAGE = 10;

    public ChaferPikemanEntity(EntityType<? extends ChaferPikemanEntity> entityType, Level world) {
        super(entityType, world);
    }

    public static AttributeSupplier.Builder createAttributes() {
        return createIncarnamAttributes(GRADES, MOVEMENT_POINTS);
    }

    @Override
    protected List<MobGrade> getGrades() {
        return GRADES;
    }

    @Override
    protected void initBrain() {
        this.brain.setBehaviors(
                lookForTarget(),
                chase(ChaferPikemanEntity::choose),
                Pair.of(EntityState.ATTACKING, cast(ATTACK_TRIGGER, THRUST_TICKS, THRUST_RELEASE_TICK, Spell.CHAFER_PIKEMAN_IMPALEMENT, 0,
                        Cue.of(DofusSoundEventRegistry.CHAFER_PIKEMAN_THRUST, DofusSoundEventRegistry.CHAFER_ATTACK_VOICE, THRUST_VOICE_TICK), null,
                        (ChaferPikemanEntity chafer, LivingEntity target) -> chafer.thrust())
                        .lockAim(THRUST_AIM_LOCK_TICKS)),
                Pair.of(EntityState.CASTING, cast(CAST_TRIGGER, EUPHORIA_TICKS, EUPHORIA_RELEASE_TICK, Spell.CHAFER_PIKEMAN_UNHEALTHY_EUPHORIA, EUPHORIA_COOLDOWN,
                        Cue.of(DofusSoundEventRegistry.CHAFER_PIKEMAN_EUPHORIA, DofusSoundEventRegistry.CHAFER_SHOUT_VOICE, EUPHORIA_VOICE_TICK), null,
                        (ChaferPikemanEntity chafer, LivingEntity target) -> {
                            chafer.playEffect(DofusEntityRegistry.EUPHORIA_WAVE, chafer.position());
                            chafer.strengthen(DofusEffectRegistry.DAMAGE_BOOST, Spell.TURN_TICKS, EUPHORIA_DAMAGE - 1, DofusEntityRegistry.EUPHORIA);
                        }))
        );
    }

    @Nullable
    private static EntityState choose(DofusMobEntity entity, LivingEntity target) {
        if (isCastReady(entity, Spell.CHAFER_PIKEMAN_UNHEALTHY_EUPHORIA)) {
            return EntityState.CASTING;
        }
        return isCastReady(entity, Spell.CHAFER_PIKEMAN_IMPALEMENT) && canCastAt(entity, target, 0, THRUST_START_DISTANCE) ? EntityState.ATTACKING : null;
    }

    private void thrust() {
        this.playEffect(DofusEntityRegistry.PIKE_THRUST, this.position().add(0, THRUST_HEIGHT, 0), this.getYRot(), THRUST_REACH / THRUST_MODEL_REACH);
        for (Player player : this.playersAhead(THRUST_REACH, THRUST_HALF_WIDTH)) {
            this.hit(player, Spell.CHAFER_PIKEMAN_IMPALEMENT);
        }
    }

    // --- sounds -----------------------------------------------------------------------------------------------------

    @Override
    protected SoundEvent getStepSound(boolean running) {
        return DofusSoundEventRegistry.CHAFER_PIKEMAN_STEP;
    }

    @Override
    protected SoundEvent getHurtSound(DamageSource source) {
        return DofusSoundEventRegistry.CHAFER_PIKEMAN_HURT;
    }

    @Override
    protected SoundEvent getDeathSound() {
        return DofusSoundEventRegistry.CHAFER_PIKEMAN_DEATH;
    }
}
