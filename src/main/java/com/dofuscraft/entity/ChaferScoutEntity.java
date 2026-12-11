package com.dofuscraft.entity;

import com.dofuscraft.entity.ai.EntityState;
import com.dofuscraft.entity.spell.UndergroundSpellFxEntity;
import com.dofuscraft.registry.DofusEffectRegistry;
import com.dofuscraft.registry.DofusEntityRegistry;
import com.dofuscraft.registry.DofusSoundEventRegistry;
import com.dofuscraft.spell.Cells;
import com.dofuscraft.spell.Poisons;
import com.dofuscraft.spell.Spell;
import com.dofuscraft.spell.SpellDamage;
import com.mojang.datafixers.util.Pair;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundEvent;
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
 * The Chafer Éclaireur of Incarnam (monster 4048 of Dofus 3), level 6 to 10, an archer keeping its distance. Flèche de
 * Feu, up to 6 cells: an arrow burning its target for half a turn; Flèches Critiques, every 5 turns: 40 % more critical
 * hits for 2 turns.
 */
public class ChaferScoutEntity extends ChaferEntity {
    private static final List<MobGrade> GRADES = List.of(
            new MobGrade(6, 130, 32, 6, 10, 30, 0, 10, 10, 0, 10, 0, 0, 0, 3, 2),
            new MobGrade(7, 160, 36, 6, 15, 40, 0, 15, 10, 0, 11, 0, 0, 0, 3, 2),
            new MobGrade(8, 190, 40, 6, 20, 50, 0, 20, 10, 0, 12, 0, 0, 0, 3, 2),
            new MobGrade(9, 230, 44, 6, 25, 60, 0, 25, 10, 0, 13, 0, 0, 0, 3, 2),
            new MobGrade(10, 280, 49, 6, 30, 70, 0, 30, 10, 0, 14, 0, 0, 0, 3, 2));
    private static final int MOVEMENT_POINTS = 3;

    private static final double MIN_DISTANCE = 4;
    private static final double MAX_DISTANCE = 6.5;
    // animation.model.attack (tools/models/incarnam_chafers.py) slowly draws its bow, shoots at 0.9 s, takes a new arrow
    private static final double ARROW_MAX_DISTANCE = Cells.range(6);
    private static final int ARROW_TICKS = 42;
    private static final int ARROW_RELEASE_TICK = 20;
    private static final int SHOT_SOUND_TICK = 2;
    private static final int SHOT_VOICE_TICK = 15;
    private static final int ARROW_AIM_LOCK_TICKS = 3;
    private static final double ARROW_SPEED = 1.1;
    private static final double BOW_DISTANCE = 0.9;
    private static final double BOW_HEIGHT = 1.15;
    // animation.model.cast draws its bow the same way, at 0.9 s
    private static final int FOCUS_TICKS = 42;
    private static final int FOCUS_RELEASE_TICK = 20;
    private static final int FOCUS_COOLDOWN = 5 * Spell.TURN_TICKS;
    private static final int FOCUS_BOOST_TICKS = 2 * Spell.TURN_TICKS;
    // 10 % a level
    private static final int FOCUS_LEVELS = 4;

    public ChaferScoutEntity(EntityType<? extends ChaferScoutEntity> entityType, Level world) {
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
                skirmish(MIN_DISTANCE, MAX_DISTANCE, ChaferScoutEntity::choose),
                Pair.of(EntityState.ATTACKING, cast(ATTACK_TRIGGER, ARROW_TICKS, ARROW_RELEASE_TICK, Spell.CHAFER_SCOUT_FIRE_ARROW, 0,
                        new Cue(DofusSoundEventRegistry.CHAFER_SCOUT_SHOT, SHOT_SOUND_TICK, DofusSoundEventRegistry.CHAFER_ATTACK_VOICE, SHOT_VOICE_TICK), null,
                        (ChaferScoutEntity chafer, LivingEntity target) -> chafer.shootArrow(target))
                        .lockAim(ARROW_AIM_LOCK_TICKS)),
                Pair.of(EntityState.CASTING, cast(CAST_TRIGGER, FOCUS_TICKS, FOCUS_RELEASE_TICK, Spell.CHAFER_SCOUT_CRITICAL_ARROWS, FOCUS_COOLDOWN,
                        new Cue(DofusSoundEventRegistry.CHAFER_SCOUT_FOCUS, SHOT_SOUND_TICK, DofusSoundEventRegistry.CHAFER_ATTACK_VOICE, SHOT_VOICE_TICK), null,
                        (ChaferScoutEntity chafer, LivingEntity target) -> chafer.focus()))
        );
    }

    @Nullable
    private static EntityState choose(DofusMobEntity entity, LivingEntity target) {
        if (isCastReady(entity, Spell.CHAFER_SCOUT_CRITICAL_ARROWS)) {
            return EntityState.CASTING;
        }
        return isCastReady(entity, Spell.CHAFER_SCOUT_FIRE_ARROW) && canCastAt(entity, target, 0, ARROW_MAX_DISTANCE) ? EntityState.ATTACKING : null;
    }

    // --- Flèche de Feu ----------------------------------------------------------------------------------------------

    private void shootArrow(LivingEntity target) {
        Vec3 from = this.ahead(BOW_DISTANCE).add(0, BOW_HEIGHT, 0);
        this.shoot(DofusEntityRegistry.CHAFER_ARROW, from, target.position().add(0, target.getBbHeight() * 0.6, 0), ARROW_SPEED);
    }

    @Override
    protected void landed(UndergroundProjectileEntity projectile, Vec3 at, @Nullable Player struck) {
        ServerLevel world = this.serverLevel();
        if (world == null) {
            return;
        }
        world.sendParticles(ParticleTypes.FLAME, at.x, at.y, at.z, 8, 0.1, 0.1, 0.1, 0.03);
        if (struck != null) {
            this.playEffectOn(DofusEntityRegistry.FIRE_ARROW_BURST, struck);
            this.playSoundAt(at, DofusSoundEventRegistry.INCARNAM_FIRE_ARROW_IMPACT, 1f, 1f);
            SpellDamage.Hit hit = this.hit(struck, Spell.CHAFER_SCOUT_FIRE_ARROW);
            struck.addEffect(Poisons.fireArrow(this.rollValue(Spell.CHAFER_SCOUT_FIRE_ARROW_BURN, hit.critical())), this);
        }
    }

    // --- Flèches Critiques ------------------------------------------------------------------------------------------

    private void focus() {
        ServerLevel world = this.serverLevel();
        if (world != null) {
            this.addEffect(new MobEffectInstance(DofusEffectRegistry.CRITICAL_BOOST, FOCUS_BOOST_TICKS, FOCUS_LEVELS - 1), this);
            UndergroundSpellFxEntity.playOn(world, DofusEntityRegistry.CRITICAL_ARROWS, this, 0, this.getYRot());
            this.playSoundAt(this.position(), DofusSoundEventRegistry.INCARNAM_CRITICAL_ARROWS, 1f, 1f);
        }
    }

    @Override
    protected SoundEvent getDeathSound() {
        return DofusSoundEventRegistry.CHAFER_SCOUT_DEATH;
    }
}
