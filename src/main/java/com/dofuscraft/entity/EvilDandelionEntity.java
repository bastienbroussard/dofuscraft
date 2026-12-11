package com.dofuscraft.entity;

import com.dofuscraft.entity.ai.EntityState;
import com.dofuscraft.entity.ai.brain.behavior.BiteBehavior;
import com.dofuscraft.entity.ai.brain.behavior.CastAtTargetBehavior;
import com.dofuscraft.entity.ai.brain.behavior.ChaseBehavior;
import com.dofuscraft.entity.spell.PlantSpellFxEntity;
import com.dofuscraft.fight.PointsRemoval;
import com.dofuscraft.registry.DofusEntityRegistry;
import com.dofuscraft.registry.DofusSoundEventRegistry;
import com.dofuscraft.spell.ActionPoints;
import com.dofuscraft.spell.Spell;
import com.dofuscraft.spell.SpellDamage;
import com.mojang.datafixers.util.Pair;
import net.minecraft.core.particles.BlockParticleOption;
import net.minecraft.core.particles.DustParticleOptions;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.sounds.SoundSource;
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
 * The Pissenlit Diabolique of Dofus 3 (monster 79): once a turn, from afar, it bows down and springs up in a flash of
 * light, and wild grass sprouts around its target (Herbe Sauvage, its FX 109: Fire damage, 2 movement points taken off
 * for a turn, 3 on a critical hit; the grass grows a moment first, the time to step out of it), then runs at it and
 * headbutts it with its puffball (Zizou: Earth damage). Resists Earth and Air, weak to Neutral and Fire.
 */
public class EvilDandelionEntity extends FieldPlantEntity {
    private static final List<MobGrade> GRADES = List.of(
            new MobGrade(16, 2112, 90, 6, 64, 64, 64, 64, 0, -9, 16, -9, 0, 11, 0, 0),
            new MobGrade(17, 2278, 99, 6, 68, 68, 68, 68, 0, -8, 17, -8, 0, 12, 0, 0),
            new MobGrade(18, 2448, 110, 6, 72, 72, 72, 72, 0, -7, 18, -7, 0, 13, 0, 0),
            new MobGrade(19, 2622, 120, 6, 76, 76, 76, 76, 0, -6, 19, -6, 0, 14, 0, 0),
            new MobGrade(20, 2800, 130, 6, 80, 80, 80, 80, 0, -5, 20, -5, 0, 15, 0, 0));
    public static final int MOVEMENT_POINTS = 3;

    private static final double CHASE_SPEED = 1;
    // Zizou on a target that close (between their boxes): animation.model.attack (tools/models/field_plants.py) lunges
    // at 0.35 s, on the server 2 ticks later, on what is still within its reach in front of it then
    private static final double STRIKE_START_DISTANCE = 0.5;
    private static final int STRIKE_TICKS = 16;
    private static final int STRIKE_TICK = 9;
    private static final double STRIKE_REACH = 1.2;
    private static final double STRIKE_KNOCKBACK = 0.6;
    // Herbe Sauvage, from 0 to 5 cells, once a turn: animation.model.cast springs up in its flash at 0.35 s, on the
    // server 2 ticks later; the grass sprouts where its target stands then, bursting out on the players within this
    // radius (the grass of the model of PlantSpellFxEntity) at its SHOT
    private static final double SAVAGE_GRASS_MIN_DISTANCE = 1.5;
    private static final double SAVAGE_GRASS_MAX_DISTANCE = 10;
    private static final int SAVAGE_GRASS_TICKS = 17;
    private static final int SAVAGE_GRASS_RELEASE_TICK = 9;
    private static final double SAVAGE_GRASS_RADIUS = 1.3;
    // the light of its flash, white to pale gold in Dofus
    private static final int FLASH_COLOR = 0xFFF3B0;

    public EvilDandelionEntity(EntityType<? extends EvilDandelionEntity> entityType, Level world) {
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
        BiteBehavior zizou = strike(STRIKE_TICKS, STRIKE_TICK, Spell.EVIL_DANDELION_ZIZOU, STRIKE_REACH, STRIKE_KNOCKBACK,
                DofusSoundEventRegistry.EVIL_DANDELION_ATTACK, DofusSoundEventRegistry.EVIL_DANDELION_ATTACK_VOICE, null);
        CastAtTargetBehavior savageGrass = castAt(SAVAGE_GRASS_TICKS, SAVAGE_GRASS_RELEASE_TICK, Spell.EVIL_DANDELION_SAVAGE_GRASS,
                CAST_TRIGGER, ONCE_A_TURN_TICKS, DofusSoundEventRegistry.EVIL_DANDELION_CAST,
                (EvilDandelionEntity dandelion, LivingEntity target) -> dandelion.savageGrass(target.position()));
        this.brain.setBehaviors(
                lookForTarget(),
                Pair.of(EntityState.APPROACHING, new ChaseBehavior()
                        .speed(CHASE_SPEED)
                        .reach(STRIKE_START_DISTANCE)
                        .until((entity, target) -> choose(entity, target) != null)
                        .onStop(entity -> act(entity, EvilDandelionEntity::choose))),
                Pair.of(EntityState.ATTACKING, zizou),
                Pair.of(EntityState.CASTING, savageGrass)
        );
    }

    /** Its grass when it can, at a target a little away; its headbutt once close to it. */
    @Nullable
    private static EntityState choose(DofusMobEntity entity, LivingEntity target) {
        if (isCastReady(entity, Spell.EVIL_DANDELION_SAVAGE_GRASS)
                && canCastAt(entity, target, SAVAGE_GRASS_MIN_DISTANCE, SAVAGE_GRASS_MAX_DISTANCE)) {
            return EntityState.CASTING;
        }
        if (ChaseBehavior.gap(entity, target) <= STRIKE_START_DISTANCE
                && ActionPoints.canAfford(entity, Spell.EVIL_DANDELION_ZIZOU.actionPoints())) {
            return EntityState.ATTACKING;
        }
        return null;
    }

    /**
     * Herbe Sauvage: a flash of light around it, and the grass sprouts where its target stands, bursting out
     * PlantSpellFxEntity#SAVAGE_GRASS_SHOT_TICKS later on the players still in it.
     */
    private void savageGrass(Vec3 at) {
        ServerLevel world = this.serverLevel();
        if (world == null) {
            return;
        }
        playSound(this, DofusSoundEventRegistry.EVIL_DANDELION_CAST_VOICE, 0.8f, 1f);
        // its flash: a glow on its puffball, a ring of light spreading from it
        double y = this.getY() + this.getBbHeight() * 0.65;
        world.sendParticles(new DustParticleOptions(FLASH_COLOR, 1.6f), this.getX(), y, this.getZ(), 12, 0.35, 0.35, 0.35, 0);
        for (int k = 0; k < 16; k++) {
            double angle = Math.PI * 2 * k / 16;
            world.sendParticles(ParticleTypes.END_ROD, this.getX(), y, this.getZ(), 0, Math.cos(angle), 0, Math.sin(angle), 0.12);
        }
        PlantSpellFxEntity.play(world, DofusEntityRegistry.SAVAGE_GRASS, at, this.random.nextFloat() * 360);
        world.playSound(null, at.x, at.y, at.z, DofusSoundEventRegistry.EVIL_DANDELION_SAVAGE_GRASS, SoundSource.HOSTILE, 1f, 1f);
        this.setDelayedEvent(PlantSpellFxEntity.SAVAGE_GRASS_SHOT_TICKS, () -> {
            if (!this.isAlive()) {
                return;
            }
            world.sendParticles(new BlockParticleOption(ParticleTypes.BLOCK, Blocks.SHORT_GRASS.defaultBlockState()), at.x, at.y + 0.3,
                    at.z, 16, SAVAGE_GRASS_RADIUS / 2, 0.15, SAVAGE_GRASS_RADIUS / 2, 0.1);
            for (Player player : this.playersAround(at, SAVAGE_GRASS_RADIUS)) {
                this.savageGrassHit(world, player);
            }
        });
    }

    /** Fire damage, 2 movement points taken off (3 on a critical hit) for a turn: the player gets into its fight. */
    private void savageGrassHit(ServerLevel world, Player player) {
        Spell spell = Spell.EVIL_DANDELION_SAVAGE_GRASS;
        SpellDamage.Hit hit = SpellDamage.cast(this, player, spell, this.damageSources().mobAttack(this));
        Spell.Removal removal = spell.removal();
        if (removal != null) {
            int amount = removal.amount() + (hit.critical() ? 1 : 0);
            PointsRemoval.takeOff(player, new Spell.Removal(removal.points(), amount, removal.ticks()), this);
        }
        world.sendParticles(ParticleTypes.FLAME, player.getX(), player.getY() + 0.6, player.getZ(), 10, 0.3, 0.3, 0.3, 0.02);
        this.engage(player);
    }

    // --- sounds ---------------------------------------------------------------------------------------------------

    @Override
    protected SoundEvent getStepSound(boolean running) {
        return DofusSoundEventRegistry.SNAPPER_STEP;
    }

    @Override
    protected SoundEvent getHurtVoice() {
        return DofusSoundEventRegistry.EVIL_DANDELION_HURT_VOICE;
    }

    @Override
    protected SoundEvent getDeathVoice() {
        return DofusSoundEventRegistry.EVIL_DANDELION_DEATH_VOICE;
    }
}
