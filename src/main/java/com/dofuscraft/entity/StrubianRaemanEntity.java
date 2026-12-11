package com.dofuscraft.entity;

import com.dofuscraft.entity.ai.EntityState;
import com.dofuscraft.entity.ai.brain.behavior.SkirmishBehavior;
import com.dofuscraft.entity.spell.UndergroundSpellFxEntity;
import com.dofuscraft.registry.DofusEffectRegistry;
import com.dofuscraft.registry.DofusEntityRegistry;
import com.dofuscraft.registry.DofusSoundEventRegistry;
import com.dofuscraft.spell.Cells;
import com.dofuscraft.spell.Spell;
import com.dofuscraft.spell.SpellDamage;
import com.geckolib.animation.AnimationController;
import com.geckolib.animation.RawAnimation;
import com.mojang.datafixers.util.Pair;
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
 * The Ramane Strubien of Dofus 3, the shaman of the rats, which stays behind them: it makes a giant roblochon fall where
 * its target stands (Roblochon ancestral, once a turn: Earth damage on 2 cells around, -30 to the four characteristics for
 * 2 turns, -35 on a critical hit, -1 action point for a turn), the zone marked as it raises its staff. Every 3 turns it
 * makes emmental rain on the rats around it (Trou d'Emmental: healed, 25 Power more for 2 turns), and a kolerat come out
 * of one, one at a time.
 */
public class StrubianRaemanEntity extends StrubianRatEntity {
    private static final List<MobGrade> GRADES = List.of(
            new MobGrade(22, 3530, 180, 6, 96, 96, 96, 96, 75, 20, 10, 20, -5, -15, -2, 0),
            new MobGrade(24, 3750, 190, 6, 102, 102, 102, 102, 80, 20, 10, 20, -5, -15, -2, 0),
            new MobGrade(26, 3970, 200, 6, 108, 108, 108, 108, 85, 20, 10, 20, -5, -15, -2, 0),
            new MobGrade(28, 4190, 210, 6, 114, 114, 114, 114, 90, 20, 10, 20, -5, -15, -2, 0),
            new MobGrade(30, 4410, 220, 6, 120, 120, 120, 120, 95, 20, 10, 20, -5, -15, -2, 0));
    public static final int MOVEMENT_POINTS = 3;

    // the distances it keeps from its target
    private static final double MIN_DISTANCE = 3.5;
    private static final double MAX_DISTANCE = 5.5;
    private static final double SKIRMISH_SPEED = 1;
    // where the knob of its staff is, its right
    private static final double STAFF_RIGHT = -0.5;
    private static final double STAFF_DISTANCE = 0.25;
    // Roblochon ancestral, from 1 to 5 cells: animation.model.roblochon (tools/models/strubian_raeman.py), the cheese
    // touching the ground a moment after (ancestral_roblochon in sewers_spell_fx.py), melting 2 cells around
    private static final String ROBLOCHON_TRIGGER = "roblochon";
    private static final RawAnimation ROBLOCHON_ANIM = RawAnimation.begin().thenPlay("animation.model.roblochon");
    private static final double ROBLOCHON_MAX_DISTANCE = Cells.range(5);
    private static final int ROBLOCHON_TICKS = 32;
    private static final int ROBLOCHON_RELEASE_TICK = 14;
    private static final int ROBLOCHON_FALL_TICKS = 10;
    private static final double ROBLOCHON_RADIUS = Cells.zone(2);
    // how far around its effect was made
    private static final double ROBLOCHON_MODEL_RADIUS = 3.5;
    private static final double ROBLOCHON_STAFF_HEIGHT = 1.56;
    private static final int WEAKENED_TICKS = 2 * Spell.TURN_TICKS;
    // its state takes 5 off each of the four characteristics per level
    private static final int WEAKENED_LEVELS = 6;
    private static final int WEAKENED_CRITICAL_LEVELS = 7;
    // Trou d'Emmental, every 3 turns, on 3 cells around it: animation.model.emmental
    private static final String EMMENTAL_TRIGGER = "emmental";
    private static final RawAnimation EMMENTAL_ANIM = RawAnimation.begin().thenPlay("animation.model.emmental");
    private static final int EMMENTAL_TICKS = 28;
    private static final int EMMENTAL_RELEASE_TICK = 12;
    private static final int EMMENTAL_COOLDOWN = 3 * Spell.TURN_TICKS;
    private static final double EMMENTAL_RADIUS = Cells.range(3);
    private static final double EMMENTAL_STAFF_HEIGHT = 2.35;
    private static final int POWER_TICKS = 2 * Spell.TURN_TICKS;
    // the emmental its kolerat comes out of, in front of it, bursting a moment after it landed (emmental_wheel)
    private static final double KOLERAT_DISTANCE = 2;
    private static final int KOLERAT_TICK = 16;

    // its kolerat, one at a time
    @Nullable
    private StrubianKoleratEntity kolerat;

    public StrubianRaemanEntity(EntityType<? extends StrubianRaemanEntity> entityType, Level world) {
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
                Pair.of(EntityState.APPROACHING, new SkirmishBehavior()
                        .distance(MIN_DISTANCE, MAX_DISTANCE)
                        .speed(SKIRMISH_SPEED)
                        .until((entity, target) -> choose(entity, target) != null)
                        .onStop(entity -> act(entity, StrubianRaemanEntity::choose))),
                Pair.of(EntityState.ATTACKING, cast(ROBLOCHON_TRIGGER, ROBLOCHON_TICKS, ROBLOCHON_RELEASE_TICK, Spell.RAEMAN_ROBLOCHON,
                        ONCE_A_TURN_TICKS, DofusSoundEventRegistry.STRUBIAN_RAEMAN_ROBLOCHON, DofusSoundEventRegistry.STRUBIAN_RAT_ATTACK_VOICE,
                        StrubianRaemanEntity::callRoblochon,
                        (StrubianRaemanEntity raeman, LivingEntity target) ->
                                raeman.playEffect(DofusEntityRegistry.RAEMAN_HALO, raeman.staff(ROBLOCHON_STAFF_HEIGHT)))),
                Pair.of(EntityState.CASTING, cast(EMMENTAL_TRIGGER, EMMENTAL_TICKS, EMMENTAL_RELEASE_TICK, Spell.RAEMAN_EMMENTAL, EMMENTAL_COOLDOWN,
                        DofusSoundEventRegistry.STRUBIAN_RAEMAN_EMMENTAL, DofusSoundEventRegistry.STRUBIAN_RAT_ATTACK_VOICE,
                        (StrubianRaemanEntity raeman, LivingEntity target) -> { },
                        (StrubianRaemanEntity raeman, LivingEntity target) -> raeman.rainEmmental()))
        );
    }

    /** Its emmental as soon as it can, then its roblochon on a target in range. */
    @Nullable
    private static EntityState choose(DofusMobEntity entity, LivingEntity target) {
        if (isCastReady(entity, Spell.RAEMAN_EMMENTAL)) {
            return EntityState.CASTING;
        }
        if (isCastReady(entity, Spell.RAEMAN_ROBLOCHON) && canCastAt(entity, target, 0, ROBLOCHON_MAX_DISTANCE)) {
            return EntityState.ATTACKING;
        }
        return null;
    }

    private Vec3 staff(double height) {
        return this.ahead(STAFF_DISTANCE).add(Vec3.directionFromRotation(0, this.getYRot() + 90).scale(STAFF_RIGHT)).add(0, height, 0);
    }

    // --- Roblochon ancestral ----------------------------------------------------------------------------------------

    // where its target stands as it starts: he has the time to walk out of the zone
    private void callRoblochon(LivingEntity target) {
        Vec3 spot = this.spotOf(target, ROBLOCHON_MAX_DISTANCE);
        this.markZone(spot, ROBLOCHON_RADIUS, ROBLOCHON_RELEASE_TICK + ROBLOCHON_FALL_TICKS);
        this.later(ROBLOCHON_RELEASE_TICK, () -> this.playEffect(DofusEntityRegistry.ANCESTRAL_ROBLOCHON, spot, this.getYRot(),
                ROBLOCHON_RADIUS / ROBLOCHON_MODEL_RADIUS));
        this.later(ROBLOCHON_RELEASE_TICK + ROBLOCHON_FALL_TICKS, () -> this.roblochonFalls(spot));
    }

    private void roblochonFalls(Vec3 spot) {
        this.playSoundAt(spot, DofusSoundEventRegistry.STRUBIAN_RAEMAN_ROBLOCHON_IMPACT, 1f, 1f);
        this.playSoundAt(spot, SoundEvents.HONEY_BLOCK_FALL, 1.2f, 0.7f);
        for (Player player : this.playersAround(spot, ROBLOCHON_RADIUS)) {
            SpellDamage.Hit hit = this.hit(player, Spell.RAEMAN_ROBLOCHON);
            player.addEffect(new MobEffectInstance(DofusEffectRegistry.WEAKENED, WEAKENED_TICKS,
                    (hit.critical() ? WEAKENED_CRITICAL_LEVELS : WEAKENED_LEVELS) - 1), this);
        }
    }

    // --- Trou d'Emmental --------------------------------------------------------------------------------------------

    /** Emmental on the rats of its fight around it, itself included: healed, stronger; and its kolerat, if it has none. */
    private void rainEmmental() {
        ServerLevel world = this.serverLevel();
        if (world == null) {
            return;
        }
        this.playEffect(DofusEntityRegistry.RAEMAN_HALO, this.staff(EMMENTAL_STAFF_HEIGHT));
        this.playSoundAt(this.position(), DofusSoundEventRegistry.STRUBIAN_RAEMAN_EMMENTAL_RAIN, 0.9f, 1f);
        for (DofusMobEntity ally : this.alliesAround(EMMENTAL_RADIUS)) {
            if (!(ally instanceof StrubianRatEntity) || ally != this && ally.getFight() != this.getFight()) {
                continue;
            }
            ally.heal(this.rollValue(Spell.RAEMAN_EMMENTAL, false));
            ally.addEffect(new MobEffectInstance(DofusEffectRegistry.POWER_BOOST, POWER_TICKS, 0), this);
            UndergroundSpellFxEntity.playOn(world, DofusEntityRegistry.EMMENTAL_RAIN, ally, 0, ally.getYRot());
        }
        if (this.kolerat == null || !this.kolerat.isAlive()) {
            Vec3 spot = this.onGround(this.ahead(KOLERAT_DISTANCE));
            this.playEffect(DofusEntityRegistry.EMMENTAL_WHEEL, spot);
            this.later(KOLERAT_TICK, () -> {
                this.kolerat = this.summon(DofusEntityRegistry.STRUBIAN_KOLERAT, spot);
                this.playSoundAt(spot, SoundEvents.ITEM_PICKUP, 0.8f, 0.6f);
            });
        }
    }

    @Override
    protected void addTriggers(AnimationController<FieldPlantEntity> attackController) {
        attackController.triggerableAnim(ROBLOCHON_TRIGGER, ROBLOCHON_ANIM).triggerableAnim(EMMENTAL_TRIGGER, EMMENTAL_ANIM);
    }

    // --- sounds ---------------------------------------------------------------------------------------------------

    @Override
    protected SoundEvent getStepSound(boolean running) {
        return DofusSoundEventRegistry.STRUBIAN_RAEMAN_STEP;
    }

    @Override
    protected SoundEvent getHurtSound(DamageSource source) {
        return DofusSoundEventRegistry.STRUBIAN_RAEMAN_HURT;
    }

    @Override
    protected SoundEvent getDeathSound() {
        return DofusSoundEventRegistry.STRUBIAN_RAEMAN_DEATH;
    }
}
