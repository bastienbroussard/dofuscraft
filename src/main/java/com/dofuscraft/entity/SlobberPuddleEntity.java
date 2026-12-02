package com.dofuscraft.entity;

import com.dofuscraft.registry.DofusEntityRegistry;
import net.minecraft.core.particles.DustParticleOptions;
import net.minecraft.network.syncher.EntityDataAccessor;
import net.minecraft.network.syncher.EntityDataSerializers;
import net.minecraft.network.syncher.SynchedEntityData;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.util.Mth;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntitySelector;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.storage.ValueInput;
import net.minecraft.world.level.storage.ValueOutput;
import net.minecraft.world.phys.Vec3;
import org.jetbrains.annotations.Nullable;

import java.util.HashSet;
import java.util.Set;
import java.util.UUID;

/**
 * A puddle of slobber left on the ground by a spit that missed (see SlobberEntity): for a moment, the players stepping
 * in it lose points like the ones hit by the spit, once each. It spreads, bubbles, then dries up after about 2 seconds
 * like the one of Dofus. Never saved.
 */
public class SlobberPuddleEntity extends Entity {
    private static final EntityDataAccessor<Boolean> IS_GREEN = SynchedEntityData.defineId(SlobberPuddleEntity.class, EntityDataSerializers.BOOLEAN);

    // about the sound of the puddle of Dofus (2.2s)
    public static final int LIFETIME = 44;
    // its radius once spread, in blocks: the entity is 2 blocks wide
    public static final float RADIUS = 1;
    // it spreads at first and dries up at the end, over these ticks
    public static final int SPREAD_TICKS = 4;
    public static final int DRY_TICKS = 12;
    // the feet of a player stepping in it are at most this high above it
    private static final double STEP_HEIGHT = 0.5;

    @Nullable
    private LivingEntity spitter;
    private final Set<UUID> slobbered = new HashSet<>();

    public SlobberPuddleEntity(EntityType<? extends SlobberPuddleEntity> type, Level world) {
        super(type, world);
        this.noPhysics = true;
    }

    public SlobberPuddleEntity(Level world, @Nullable LivingEntity spitter, Vec3 position, boolean green) {
        this(DofusEntityRegistry.SLOBBER_PUDDLE, world);
        this.setPos(position);
        this.spitter = spitter;
        this.entityData.set(IS_GREEN, green);
    }

    @Override
    protected void defineSynchedData(SynchedEntityData.Builder builder) {
        builder.define(IS_GREEN, false);
    }

    /** The green slobber of the black gobbly, taking movement points off, or the orange one of the white gobbly. */
    public boolean isGreen() {
        return this.entityData.get(IS_GREEN);
    }

    /** Its radius now, spreading at first. */
    public float getRadius(float tickDelta) {
        return RADIUS * Mth.clamp((this.tickCount + tickDelta) / SPREAD_TICKS, 0.3f, 1);
    }

    /** 1, fading to 0 as it dries up. */
    public float getOpacity(float tickDelta) {
        return Mth.clamp((LIFETIME - this.tickCount - tickDelta) / DRY_TICKS, 0, 1);
    }

    @Override
    public void tick() {
        super.tick();
        if (this.level().isClientSide()) {
            this.bubble();
            return;
        }
        if (this.tickCount >= LIFETIME) {
            this.discard();
            return;
        }
        float radius = this.getRadius(0);
        var players = this.level().getEntitiesOfClass(Player.class, this.getBoundingBox().inflate(0.5, STEP_HEIGHT, 0.5),
                player -> player.isAlive() && EntitySelector.NO_CREATIVE_OR_SPECTATOR.test(player)
                        && !this.slobbered.contains(player.getUUID()));
        for (Player player : players) {
            double feet = player.getY() - this.getY();
            // its feet in it: the edge of its box over the puddle
            if (feet > -0.25 && feet < STEP_HEIGHT
                    && Math.hypot(player.getX() - this.getX(), player.getZ() - this.getZ()) < radius + player.getBbWidth() / 2) {
                this.slobbered.add(player.getUUID());
                SlobberEntity.slobber(this.spitter, player, this.isGreen());
            }
        }
    }

    /** Whether it slobbered the player, who kept its points or not: on the server. */
    public boolean hasSlobbered(Player player) {
        return this.slobbered.contains(player.getUUID());
    }

    /** Client side: bubbles bursting on it, fewer as it dries up. */
    private void bubble() {
        if (this.random.nextFloat() > 0.5f * this.getOpacity(0)) {
            return;
        }
        double angle = this.random.nextDouble() * Math.PI * 2;
        double distance = Math.sqrt(this.random.nextDouble()) * this.getRadius(0) * 0.8;
        this.level().addParticle(new DustParticleOptions(this.isGreen() ? SlobberEntity.GREEN_COLOR : SlobberEntity.ORANGE_COLOR, 0.7f),
                this.getX() + Math.cos(angle) * distance, this.getY() + 0.05, this.getZ() + Math.sin(angle) * distance, 0, 0.02, 0);
    }

    @Override
    public boolean hurtServer(ServerLevel world, DamageSource source, float amount) {
        return false;
    }

    @Override
    public boolean isPickable() {
        return false;
    }

    @Override
    protected void readAdditionalSaveData(ValueInput view) {
        // never saved, see DofusEntityRegistry
    }

    @Override
    protected void addAdditionalSaveData(ValueOutput view) {
    }
}
