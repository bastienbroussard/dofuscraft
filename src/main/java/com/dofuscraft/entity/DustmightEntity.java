package com.dofuscraft.entity;

import com.dofuscraft.entity.ai.EntityState;
import com.dofuscraft.entity.ai.brain.behavior.CastAtTargetBehavior;
import com.dofuscraft.entity.ai.brain.behavior.ChaseBehavior;
import com.dofuscraft.entity.ai.brain.behavior.WaitBehavior;
import com.dofuscraft.entity.spell.VilinsektSpellFxEntity;
import com.dofuscraft.registry.DofusEffectRegistry;
import com.dofuscraft.registry.DofusEntityRegistry;
import com.dofuscraft.registry.DofusSoundEventRegistry;
import com.dofuscraft.spell.Cells;
import com.dofuscraft.spell.Spell;
import com.mojang.datafixers.util.Pair;
import net.minecraft.core.particles.DustParticleOptions;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.attributes.AttributeSupplier;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.Level;
import org.jetbrains.annotations.Nullable;

import java.util.List;

/**
 * The Poupoussière of Dofus 3 (monster 3939): a dust bunny summoned by the sacarid (see SacaridEntity), popping out of
 * the ground (animation.model.spawn). It comes at the players and puffs its dust all around it (Nuage de Poupoussière,
 * once a turn: Neutral damage on the 8 cells around it, -1 range for a turn). Not in Dofus, the dust gets in their
 * eyes too: while they lose that range, they see only a few cells around them, through a fog of dust (DustFog, on
 * the clients, follows DofusEffectRegistry#RANGE_LOSS). It falls apart with its summoner, gives no experience and drops
 * nothing.
 */
public class DustmightEntity extends VilinsektEntity {
    // a summon: a single grade, whatever its summoner, no experience
    private static final List<MobGrade> GRADES = List.of(
            new MobGrade(5, 0, 110, 4, 160, 160, 160, 160, 120, 10, 0, -20, 10, 0, -3, 0));
    public static final int MOVEMENT_POINTS = 3;
    private static final int DODGE = 0;

    private static final double CHASE_SPEED = 1;
    // pops out of the ground (animation.model.spawn, 0.6 s) before going at the players
    private static final int ENTER_TICKS = 12;
    // Nuage de Poupoussière, once a turn: animation.model.attack (tools/models/dustmight.py) swells up and bursts at
    // 0.6 s, on the server 2 ticks later, on the square a cell around it
    private static final double CLOUD_START_DISTANCE = tiny(1.2);
    private static final double CLOUD_HALF_SIDE = tiny(Cells.range(1));
    private static final int CLOUD_TICKS = 26;
    private static final int CLOUD_RELEASE_TICK = 14;
    // its cloud, made 1.5 blocks wide around its middle by tools/models/vilinsekt_spell_fx.py
    private static final double CLOUD_MODEL_HALF_SIDE = 1.5;
    private static final int CLOUD_COLOR = 0x9AA88A;

    @Nullable
    private LivingEntity summoner;

    public DustmightEntity(EntityType<? extends DustmightEntity> entityType, Level world) {
        super(entityType, world);
    }

    public static AttributeSupplier.Builder createAttributes() {
        return createVilinsektAttributes(GRADES, MOVEMENT_POINTS, DODGE);
    }

    @Override
    protected List<MobGrade> getGrades() {
        return GRADES;
    }

    /** Summoned by this mob: it falls apart with it. Not saved. */
    void setSummoner(LivingEntity summoner) {
        this.summoner = summoner;
    }

    @Override
    protected EntityState spawnState() {
        return EntityState.ENTERING;
    }

    @Override
    protected void initBrain() {
        CastAtTargetBehavior cloud = castAt(CLOUD_TICKS, CLOUD_RELEASE_TICK, Spell.DUSTMIGHT_CLOUD, ATTACK_TRIGGER,
                ONCE_A_TURN_TICKS, DofusSoundEventRegistry.DUSTMIGHT_CLOUD,
                (DustmightEntity dustmight, LivingEntity target) -> dustmight.cloud());
        this.brain.setBehaviors(
                lookForTarget(),
                Pair.of(EntityState.ENTERING, new WaitBehavior(ENTER_TICKS)
                        .onStop(FieldPlantEntity::backToTarget)),
                Pair.of(EntityState.APPROACHING, new ChaseBehavior()
                        .speed(CHASE_SPEED)
                        .reach(CLOUD_START_DISTANCE)
                        .until((entity, target) -> choose(entity, target) != null)
                        .onStop(entity -> act(entity, DustmightEntity::choose))),
                Pair.of(EntityState.ATTACKING, cloud)
        );
    }

    /** Its cloud on a player at its feet. */
    @Nullable
    private static EntityState choose(DofusMobEntity entity, LivingEntity target) {
        if (isCastReady(entity, Spell.DUSTMIGHT_CLOUD) && ChaseBehavior.gap(entity, target) <= CLOUD_START_DISTANCE) {
            return EntityState.ATTACKING;
        }
        return null;
    }

    @Override
    public void tick() {
        super.tick();
        if (!this.level().isClientSide() && this.summoner != null && (!this.summoner.isAlive() || this.summoner.isRemoved())) {
            this.kill((ServerLevel) this.level());
        }
    }

    /**
     * Nuage de Poupoussière: its dust on the 8 cells around it, the players in it losing a range for a turn, and their
     * sight with it.
     */
    private void cloud() {
        ServerLevel world = this.serverLevel();
        if (world == null) {
            return;
        }
        VilinsektSpellFxEntity.play(world, DofusEntityRegistry.DUST_CLOUD, this.position(), this.getYRot(),
                (float) (CLOUD_HALF_SIDE / CLOUD_MODEL_HALF_SIDE));
        world.sendParticles(new DustParticleOptions(CLOUD_COLOR, 1.2f), this.getX(), this.getY() + tiny(0.6), this.getZ(), 30,
                CLOUD_HALF_SIDE / 2, tiny(0.4), CLOUD_HALF_SIDE / 2, 0);
        for (Player player : this.playersAround(this.position(), CLOUD_HALF_SIDE * Math.sqrt(2))) {
            if (Math.abs(player.getX() - this.getX()) > CLOUD_HALF_SIDE + player.getBbWidth() / 2
                    || Math.abs(player.getZ() - this.getZ()) > CLOUD_HALF_SIDE + player.getBbWidth() / 2) {
                continue;
            }
            this.hit(player, Spell.DUSTMIGHT_CLOUD);
            player.addEffect(new MobEffectInstance(DofusEffectRegistry.RANGE_LOSS, Spell.TURN_TICKS, 0), this);
        }
    }

    // --- sounds ---------------------------------------------------------------------------------------------------

    @Override
    @Nullable
    protected SoundEvent getStepSound(boolean running) {
        return running ? DofusSoundEventRegistry.DUSTMIGHT_RUN : DofusSoundEventRegistry.VILINSEKT_STEP;
    }

    @Override
    protected int getStepSoundGap(boolean running) {
        return running ? 10 : 4;
    }

    @Override
    protected SoundEvent getDyingSound() {
        return DofusSoundEventRegistry.DUSTMIGHT_DEATH;
    }
}
