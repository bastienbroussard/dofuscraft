package com.dofuscraft.entity;

import com.dofuscraft.Characteristic;
import com.dofuscraft.entity.ai.EntityState;
import com.dofuscraft.entity.ai.brain.behavior.KeepAwayBehavior;
import com.dofuscraft.entity.ai.brain.behavior.TimedBehavior;
import com.dofuscraft.registry.DofusSoundEventRegistry;
import com.mojang.datafixers.util.Pair;
import net.minecraft.core.particles.BlockParticleOption;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.sounds.SoundSource;
import net.minecraft.tags.DamageTypeTags;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.ai.attributes.AttributeSupplier;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Blocks;
import org.jetbrains.annotations.Nullable;

/**
 * The skull of Kardorim, rolled away from his bones (see KardorimEntity): it hops away from the players, stopping now and
 * then to laugh at them. Each blow of a player on it counts for one, whatever its damage, a few of them to catch it (its
 * health); nothing else touches it. Not a monster of Dofus: no grade, worth nothing, gone with its lord.
 */
public class KardorimSkullEntity extends IncarnamMobEntity {
    private static final int MOVEMENT_POINTS = 4;
    // it runs away for a while, then stops a moment; a blow sets it off again
    private static final double MIN_DISTANCE = 5;
    private static final double MAX_DISTANCE = 11;
    private static final double FLEE_SPEED = 0.95;
    private static final int FLEE_TICKS = 36;
    private static final int LAUGH_TICKS = 16;
    // after a blow, nothing for that long
    private static final int HURT_PAUSE_TICKS = 10;

    // when it stops running, in its age
    private int fleeUntil;
    private int hurtPause;

    public KardorimSkullEntity(EntityType<? extends KardorimSkullEntity> entityType, Level world) {
        super(entityType, world);
    }

    public static AttributeSupplier.Builder createAttributes() {
        return createDofusMobAttributes()
                .add(Attributes.MAX_HEALTH, 3)
                .add(Characteristic.MOVEMENT_POINTS.getAttribute(), MOVEMENT_POINTS);
    }

    /** How many blows catch it. */
    void setBlows(int blows) {
        var health = this.getAttribute(Attributes.MAX_HEALTH);
        if (health != null) {
            health.setBaseValue(blows);
        }
        this.setHealth(blows);
    }

    @Override
    protected void initBrain() {
        this.brain.setBehaviors(
                lookForTarget(),
                Pair.of(EntityState.APPROACHING, new TimedBehavior(1).onStop(entity -> setState(entity, EntityState.FLEEING))),
                Pair.of(EntityState.FLEEING, new KeepAwayBehavior()
                        .distance(MIN_DISTANCE, MAX_DISTANCE)
                        .speed(FLEE_SPEED)
                        .until((entity, target) -> entity.tickCount >= ((KardorimSkullEntity) entity).fleeUntil)
                        .onStart(entity -> ((KardorimSkullEntity) entity).fleeUntil = entity.tickCount + FLEE_TICKS)
                        .onStop(entity -> setState(entity, entity.getValidAttackTarget() != null ? EntityState.WAITING : EntityState.IDLING))),
                Pair.of(EntityState.WAITING, new TimedBehavior(LAUGH_TICKS)
                        .onStart(entity -> {
                            ((KardorimSkullEntity) entity).triggerAnim(ATTACK_CONTROLLER, ATTACK_TRIGGER);
                            playSound(entity, DofusSoundEventRegistry.KARDORIM_CALL_VOICE, 1f, 1.4f);
                        })
                        .onStop(FieldPlantEntity::backToTarget))
        );
    }

    @Override
    public void tick() {
        super.tick();
        if (this.hurtPause > 0) {
            this.hurtPause--;
        }
        ServerLevel world = this.serverLevel();
        if (world != null && this.isAlive()) {
            // loaded again without its lord
            if (!this.isSummoned()) {
                this.discard();
            } else if (this.tickCount % 3 == 0) {
                // seen from afar in the dark
                world.sendParticles(ParticleTypes.SOUL_FIRE_FLAME, this.getX(), this.getY() + 0.5, this.getZ(), 1, 0.2, 0.2, 0.2, 0.01);
            }
        }
    }

    /** Any blow of a player: one less to go, and off it hops. The last one: caught. */
    @Override
    public boolean hurtServer(ServerLevel world, DamageSource source, float amount) {
        if (source.is(DamageTypeTags.BYPASSES_INVULNERABILITY)) {
            return super.hurtServer(world, source, amount);
        }
        if (this.hurtPause > 0 || !this.isAlive() || !(source.getEntity() instanceof Player)) {
            return false;
        }
        this.hurtPause = HURT_PAUSE_TICKS;
        world.broadcastDamageEvent(this, source);
        world.sendParticles(new BlockParticleOption(ParticleTypes.BLOCK, Blocks.BONE_BLOCK.defaultBlockState()), this.getX(), this.getY() + 0.5,
                this.getZ(), 14, 0.25, 0.25, 0.25, 0.1);
        world.playSound(null, this.getX(), this.getY(), this.getZ(), DofusSoundEventRegistry.KARDORIM_HURT_VOICE, SoundSource.HOSTILE, 1.2f,
                1.4f - 0.15f * this.getHealth());
        if (this.getHealth() <= 1) {
            this.vanish();
            if (this.summoner() instanceof KardorimEntity kardorim) {
                kardorim.skullCaught();
            }
            return true;
        }
        this.setHealth(this.getHealth() - 1);
        this.fleeUntil = this.tickCount + FLEE_TICKS;
        setState(this, EntityState.FLEEING);
        return true;
    }

    /** Back on the shoulders of its lord, souls flying off where it was. */
    void vanish() {
        ServerLevel world = this.serverLevel();
        if (world != null) {
            world.sendParticles(ParticleTypes.SOUL, this.getX(), this.getY() + 0.5, this.getZ(), 16, 0.3, 0.3, 0.3, 0.04);
            world.sendParticles(ParticleTypes.POOF, this.getX(), this.getY() + 0.5, this.getZ(), 10, 0.3, 0.3, 0.3, 0.02);
        }
        this.discard();
    }

    // bone: no state takes on it
    @Override
    public boolean canBeAffected(MobEffectInstance effect) {
        return false;
    }

    // --- sounds ---------------------------------------------------------------------------------------------------

    @Override
    protected SoundEvent getStepSound(boolean running) {
        return DofusSoundEventRegistry.CHAFER_STEP;
    }

    @Override
    @Nullable
    protected SoundEvent getHurtSound(DamageSource source) {
        return DofusSoundEventRegistry.CHAFER_HURT;
    }

    @Override
    protected SoundEvent getDeathSound() {
        return DofusSoundEventRegistry.CHAFER_DEATH;
    }
}
