package com.dofuscraft.entity;

import com.dofuscraft.entity.ai.EntityState;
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
import net.minecraft.world.phys.Vec3;
import org.jetbrains.annotations.Nullable;

import java.util.List;

/**
 * The Tournesol Nébuleux of Incarnam (monster 981 of Dofus 3), level 3 to 7: slow, it stays far from its target. Racine
 * Barbelée, up to 8 cells: a root whipping out of the ground under it, once a turn, like the one of the wild sunflower
 * (FieldPlantEntity#pivotingRoot); Poison Sauvage, up to 6 cells, every 3 turns: the same pollen (PlantProjectileEntity).
 */
public class SmallSunflowerEntity extends IncarnamMobEntity {
    private static final List<MobGrade> GRADES = List.of(
            new MobGrade(3, 70, 21, 5, 0, 0, 0, 0, 0, 10, 0, -10, 0, -15, 0, 0),
            new MobGrade(4, 90, 24, 5, 0, 0, 0, 0, 0, 11, 0, -9, 0, -14, 0, 0),
            new MobGrade(5, 110, 28, 5, 0, 0, 0, 0, 0, 12, 0, -8, 0, -13, 0, 0),
            new MobGrade(6, 130, 32, 5, 0, 0, 0, 0, 0, 13, 0, -7, 0, -12, 0, 0),
            new MobGrade(7, 160, 36, 5, 0, 0, 0, 0, 0, 14, 0, -6, 0, -11, 0, 0));
    private static final int MOVEMENT_POINTS = 2;

    private static final double MIN_DISTANCE = 3.5;
    private static final double MAX_DISTANCE = 6.5;
    // animation.model.attack (tools/models/incarnam_plants.py) spreads its petals at 0.4 s, a ring of light closing on it:
    // the root comes out under its target then, and whips a moment later (see FX barbed_root of incarnam_spell_fx.py)
    private static final double ROOT_MIN_DISTANCE = 2;
    private static final double ROOT_MAX_DISTANCE = Cells.range(8);
    private static final int ROOT_TICKS = 17;
    private static final int ROOT_RELEASE_TICK = 10;
    private static final int ROOT_WHIP_TICKS = 12;
    private static final double ROOT_RADIUS = 1.1;
    private static final double ROOT_LIFT = 0.35;
    // animation.model.cast spits at 0.45 s
    private static final double POISON_MIN_DISTANCE = 2;
    private static final double POISON_MAX_DISTANCE = Cells.range(6);
    private static final int POISON_TICKS = 20;
    private static final int POISON_RELEASE_TICK = 11;
    private static final int POISON_COOLDOWN = 3 * Spell.TURN_TICKS;

    public SmallSunflowerEntity(EntityType<? extends SmallSunflowerEntity> entityType, Level world) {
        super(entityType, world);
        this.mouthDistance = 0.5;
        this.mouthHeight = 0.58;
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
                skirmish(MIN_DISTANCE, MAX_DISTANCE, SmallSunflowerEntity::choose),
                Pair.of(EntityState.ATTACKING, cast(ATTACK_TRIGGER, ROOT_TICKS, ROOT_RELEASE_TICK, Spell.SMALL_SUNFLOWER_BARBED_ROOT, ONCE_A_TURN_TICKS,
                        Cue.of(DofusSoundEventRegistry.SMALL_SUNFLOWER_ROOT, DofusSoundEventRegistry.SMALL_SUNFLOWER_ROOT_VOICE, 0),
                        (SmallSunflowerEntity sunflower, LivingEntity target) -> sunflower.playEffect(DofusEntityRegistry.SUNFLOWER_RING, sunflower.position()),
                        (SmallSunflowerEntity sunflower, LivingEntity target) -> sunflower.growRoot(sunflower.onGround(target.position())))),
                Pair.of(EntityState.CASTING, cast(CAST_TRIGGER, POISON_TICKS, POISON_RELEASE_TICK, Spell.WILD_SUNFLOWER_WILD_POISON, POISON_COOLDOWN,
                        Cue.of(DofusSoundEventRegistry.SMALL_SUNFLOWER_POISON, DofusSoundEventRegistry.SMALL_SUNFLOWER_POISON_VOICE, 0), null,
                        (SmallSunflowerEntity sunflower, LivingEntity target) ->
                                PlantProjectileEntity.throwAt(sunflower, DofusEntityRegistry.WILD_POLLEN, target)))
        );
    }

    /** Its pollen when it can; else its root. */
    @Nullable
    private static EntityState choose(DofusMobEntity entity, LivingEntity target) {
        if (isCastReady(entity, Spell.WILD_SUNFLOWER_WILD_POISON) && canCastAt(entity, target, POISON_MIN_DISTANCE, POISON_MAX_DISTANCE)) {
            return EntityState.CASTING;
        }
        if (isCastReady(entity, Spell.SMALL_SUNFLOWER_BARBED_ROOT) && canCastAt(entity, target, ROOT_MIN_DISTANCE, ROOT_MAX_DISTANCE)) {
            return EntityState.ATTACKING;
        }
        return null;
    }

    /** Racine Barbelée: the place shown as the root comes out, then its lash on the players still there. */
    private void growRoot(Vec3 at) {
        this.markZone(at, ROOT_RADIUS, ROOT_WHIP_TICKS);
        this.playEffect(DofusEntityRegistry.BARBED_ROOT, at, yawTowards(at, this.position()));
        this.playSoundAt(at, DofusSoundEventRegistry.INCARNAM_BARBED_ROOT, 1f, 1f);
        this.later(ROOT_WHIP_TICKS, () -> {
            for (Player player : this.playersAround(at, ROOT_RADIUS)) {
                this.hit(player, Spell.SMALL_SUNFLOWER_BARBED_ROOT);
                player.setDeltaMovement(player.getDeltaMovement().add(0, ROOT_LIFT, 0));
                player.needsSync = true;
                player.syncVelocity = true;
            }
        });
    }

    // --- sounds -----------------------------------------------------------------------------------------------------

    @Override
    protected SoundEvent getStepSound(boolean running) {
        return running ? DofusSoundEventRegistry.SMALL_SUNFLOWER_RUN : DofusSoundEventRegistry.MISTY_PLANT_STEP;
    }

    @Override
    protected SoundEvent getHurtSound(DamageSource source) {
        return DofusSoundEventRegistry.SMALL_SUNFLOWER_HURT;
    }

    @Override
    protected SoundEvent getHurtVoice() {
        return DofusSoundEventRegistry.SMALL_SUNFLOWER_HURT_VOICE;
    }

    @Override
    protected SoundEvent getDeathSound() {
        return DofusSoundEventRegistry.SMALL_SUNFLOWER_DEATH;
    }

    @Override
    protected SoundEvent getDeathVoice() {
        return DofusSoundEventRegistry.SMALL_SUNFLOWER_DEATH_VOICE;
    }
}
