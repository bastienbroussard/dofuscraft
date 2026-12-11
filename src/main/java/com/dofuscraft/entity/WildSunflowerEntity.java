package com.dofuscraft.entity;

import com.dofuscraft.entity.ai.EntityState;
import com.dofuscraft.entity.ai.brain.behavior.CastAtTargetBehavior;
import com.dofuscraft.entity.ai.brain.behavior.SkirmishBehavior;
import com.dofuscraft.entity.spell.PlantSpellFxEntity;
import com.dofuscraft.registry.DofusEntityRegistry;
import com.dofuscraft.registry.DofusSoundEventRegistry;
import com.dofuscraft.spell.Cells;
import com.dofuscraft.spell.Spell;
import com.mojang.datafixers.util.Pair;
import net.minecraft.core.particles.BlockParticleOption;
import net.minecraft.core.particles.DustParticleOptions;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.sounds.SoundSource;
import net.minecraft.util.Mth;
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
 * The Tournesol Sauvage of Dofus 3 (monster 48): it keeps its distance, stamps its foot to make a root rise out of the
 * ground under its target and whip it (Racine Pivotante, its FX 21002: Earth damage, the ground cracking first: a
 * player stepping off the spot in time dodges it), and throws its pollen at it every few turns (Poison Sauvage: each action point it spends then burns
 * it, see Poisons). Resists Neutral and Water, weak to Fire and Air.
 */
public class WildSunflowerEntity extends FieldPlantEntity {
    private static final List<MobGrade> GRADES = List.of(
            new MobGrade(16, 2112, 90, 6, 64, 64, 64, 64, 48, 11, 6, -9, 11, -14, -1, 0),
            new MobGrade(17, 2278, 99, 6, 68, 68, 68, 68, 51, 12, 7, -8, 12, -13, -1, 0),
            new MobGrade(18, 2448, 110, 6, 72, 72, 72, 72, 54, 13, 8, -7, 13, -12, -1, 0),
            new MobGrade(19, 2622, 120, 6, 76, 76, 76, 76, 57, 14, 9, -6, 14, -11, -1, 0),
            new MobGrade(20, 2800, 130, 6, 80, 80, 80, 80, 60, 15, 10, -5, 15, -10, -1, 0));
    public static final int MOVEMENT_POINTS = 3;

    // the distances it keeps from its target
    private static final double MIN_DISTANCE = 3.5;
    private static final double MAX_DISTANCE = 5.5;
    private static final double SKIRMISH_SPEED = 1;
    // Racine Pivotante, from 1 to 5 cells, once a turn (once per target in Dofus): animation.model.attack
    // (tools/models/field_plants.py) stamps at 0.45 s, on the server 2 ticks later; the ground cracks under its target
    // then and the root rises, whipping the players on the spot at its SHOT (PlantSpellFxEntity)
    private static final double ROOT_MIN_DISTANCE = 2;
    private static final double ROOT_MAX_DISTANCE = Cells.range(5);
    private static final int ROOT_TICKS = 20;
    private static final int ROOT_RELEASE_TICK = 11;
    private static final double ROOT_RADIUS = 1.1;
    // Poison Sauvage, from 1 to 6 cells, every 3 turns: animation.model.cast spits it at 0.35 s
    private static final double POISON_MIN_DISTANCE = 2;
    private static final double POISON_MAX_DISTANCE = Cells.range(6);
    private static final int POISON_TICKS = 18;
    private static final int POISON_RELEASE_TICK = 9;
    private static final int POISON_COOLDOWN = 3 * Spell.TURN_TICKS;
    private static final int CRACK_COLOR = 0x6B4A2B;

    public WildSunflowerEntity(EntityType<? extends WildSunflowerEntity> entityType, Level world) {
        super(entityType, world);
    }

    public static AttributeSupplier.Builder createAttributes() {
        return createPlantAttributes(GRADES, MOVEMENT_POINTS);
    }

    @Override
    protected List<MobGrade> getGrades() {
        return GRADES;
    }

    @Override
    protected void initBrain() {
        CastAtTargetBehavior pivotingRoot = castAt(ROOT_TICKS, ROOT_RELEASE_TICK, Spell.WILD_SUNFLOWER_PIVOTING_ROOT, ATTACK_TRIGGER,
                ONCE_A_TURN_TICKS, DofusSoundEventRegistry.WILD_SUNFLOWER_ATTACK,
                (WildSunflowerEntity sunflower, LivingEntity target) -> sunflower.pivotingRoot(target.position()));
        CastAtTargetBehavior wildPoison = castAt(POISON_TICKS, POISON_RELEASE_TICK, Spell.WILD_SUNFLOWER_WILD_POISON, CAST_TRIGGER,
                POISON_COOLDOWN, DofusSoundEventRegistry.WILD_SUNFLOWER_CAST,
                (WildSunflowerEntity sunflower, LivingEntity target) -> {
                    PlantProjectileEntity.throwAt(sunflower, DofusEntityRegistry.WILD_POLLEN, target);
                    playSound(sunflower, DofusSoundEventRegistry.WILD_SUNFLOWER_CAST_VOICE, 0.8f, 1f);
                });
        this.brain.setBehaviors(
                lookForTarget(),
                Pair.of(EntityState.APPROACHING, new SkirmishBehavior()
                        .distance(MIN_DISTANCE, MAX_DISTANCE)
                        .speed(SKIRMISH_SPEED)
                        .until((entity, target) -> choose(entity, target) != null)
                        .onStop(entity -> act(entity, WildSunflowerEntity::choose))),
                Pair.of(EntityState.ATTACKING, pivotingRoot),
                Pair.of(EntityState.CASTING, wildPoison)
        );
    }

    /** Its pollen when it can, at a target in range; else its root. */
    @Nullable
    private static EntityState choose(DofusMobEntity entity, LivingEntity target) {
        if (isCastReady(entity, Spell.WILD_SUNFLOWER_WILD_POISON)
                && canCastAt(entity, target, POISON_MIN_DISTANCE, POISON_MAX_DISTANCE)) {
            return EntityState.CASTING;
        }
        if (isCastReady(entity, Spell.WILD_SUNFLOWER_PIVOTING_ROOT)
                && canCastAt(entity, target, ROOT_MIN_DISTANCE, ROOT_MAX_DISTANCE)) {
            return EntityState.ATTACKING;
        }
        return null;
    }

    /**
     * Racine Pivotante: the ground cracks where its target stands and a root rises out of it, turned toward the
     * sunflower; it whips PlantSpellFxEntity#PIVOTING_ROOT_SHOT_TICKS later, the earth bursting, on the players still
     * on the spot.
     */
    private void pivotingRoot(Vec3 at) {
        ServerLevel world = this.serverLevel();
        if (world == null) {
            return;
        }
        playSound(this, DofusSoundEventRegistry.WILD_SUNFLOWER_ATTACK_VOICE, 0.8f, 1f);
        float toward = (float) (Mth.atan2(this.getZ() - at.z, this.getX() - at.x) * Mth.RAD_TO_DEG) - 90f;
        PlantSpellFxEntity.play(world, DofusEntityRegistry.PIVOTING_ROOT, at, toward);
        world.playSound(null, at.x, at.y, at.z, DofusSoundEventRegistry.WILD_SUNFLOWER_PIVOTING_ROOT, SoundSource.HOSTILE, 1f, 1f);
        DustParticleOptions crack = new DustParticleOptions(CRACK_COLOR, 1.2f);
        for (int tick = 0; tick < PlantSpellFxEntity.PIVOTING_ROOT_SHOT_TICKS; tick += 3) {
            this.setDelayedEvent(tick + 1, () -> {
                for (int k = 0; k < 12; k++) {
                    double angle = Math.PI * 2 * k / 12;
                    world.sendParticles(crack, at.x + Math.cos(angle) * ROOT_RADIUS, at.y + 0.1, at.z + Math.sin(angle) * ROOT_RADIUS,
                            1, 0.03, 0, 0.03, 0);
                }
                world.sendParticles(new BlockParticleOption(ParticleTypes.BLOCK, Blocks.ROOTED_DIRT.defaultBlockState()),
                        at.x, at.y + 0.1, at.z, 4, 0.3, 0.02, 0.3, 0.02);
            });
        }
        this.setDelayedEvent(PlantSpellFxEntity.PIVOTING_ROOT_SHOT_TICKS, () -> {
            if (!this.isAlive()) {
                return;
            }
            // the earth bursting where it strikes, its lash in front of it
            Vec3 front = Vec3.directionFromRotation(0, toward);
            world.sendParticles(new BlockParticleOption(ParticleTypes.BLOCK, Blocks.ROOTED_DIRT.defaultBlockState()),
                    at.x, at.y + 0.3, at.z, 30, 0.45, 0.3, 0.45, 0.15);
            world.sendParticles(ParticleTypes.SWEEP_ATTACK, at.x + front.x * 0.6, at.y + 0.9, at.z + front.z * 0.6, 1, 0, 0, 0, 0);
            for (Player player : this.playersAround(at, ROOT_RADIUS)) {
                this.hit(player, Spell.WILD_SUNFLOWER_PIVOTING_ROOT);
                player.setDeltaMovement(player.getDeltaMovement().add(0, 0.35, 0));
                player.needsSync = true;
                player.syncVelocity = true;
            }
        });
    }

    // --- sounds ---------------------------------------------------------------------------------------------------

    @Override
    protected SoundEvent getStepSound(boolean running) {
        return DofusSoundEventRegistry.SNAPPER_STEP;
    }

    @Override
    protected SoundEvent getHurtVoice() {
        return DofusSoundEventRegistry.WILD_SUNFLOWER_HURT_VOICE;
    }

    @Override
    protected SoundEvent getDeathVoice() {
        return DofusSoundEventRegistry.WILD_SUNFLOWER_DEATH_VOICE;
    }
}
