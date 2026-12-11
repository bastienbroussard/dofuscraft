package com.dofuscraft.entity;

import net.minecraft.core.particles.BlockParticleOption;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.network.syncher.EntityDataAccessor;
import net.minecraft.network.syncher.EntityDataSerializers;
import net.minecraft.network.syncher.SynchedEntityData;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntitySelector;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.phys.HitResult;
import org.jetbrains.annotations.Nullable;

/**
 * The end of the thread of the Araknosé (Toile Fragile): it flies straight, the thread drawn behind it up to the fangs
 * of the arachnausea (WebThreadRenderer, on the clients). Caught on a player it stays on him while the arachnausea pulls
 * him in three tugs (ArachnauseaEntity#tug), then breaks; hurting the arachnausea breaks it at once.
 */
public class WebBallEntity extends UndergroundProjectileEntity {
    // the player caught, its id + 1, 0 for none: for the clients
    private static final EntityDataAccessor<Integer> CAUGHT = SynchedEntityData.defineId(WebBallEntity.class, EntityDataSerializers.INT);
    // 11 blocks at its speed (see ArachnauseaEntity)
    private static final int MAX_AGE = 9;
    // when it pulls, after it caught someone, and when it breaks by itself
    private static final int FIRST_TUG_TICK = 3;
    private static final int TUG_INTERVAL = 7;
    private static final int TUGS = 3;
    private static final int END_TICK = FIRST_TUG_TICK + TUGS * TUG_INTERVAL;

    private int caughtTicks;

    public WebBallEntity(EntityType<? extends WebBallEntity> type, Level level) {
        super(type, level, false, MAX_AGE);
    }

    @Override
    protected void defineSynchedData(SynchedEntityData.Builder builder) {
        super.defineSynchedData(builder);
        builder.define(CAUGHT, 0);
    }

    /** The player it is stuck on, null while it flies. */
    @Nullable
    public Player caught() {
        int id = this.entityData.get(CAUGHT);
        return id > 0 && this.level().getEntity(id - 1) instanceof Player player ? player : null;
    }

    @Override
    public void tick() {
        if (this.entityData.get(CAUGHT) == 0) {
            super.tick();
            return;
        }
        Player player = this.caught();
        if (player != null) {
            this.setPos(player.getX(), player.getY() + player.getBbHeight() * 0.5, player.getZ());
        }
        if (this.level().isClientSide()) {
            return;
        }
        Entity owner = this.getOwner();
        if (player == null || !player.isAlive() || !EntitySelector.NO_CREATIVE_OR_SPECTATOR.test(player)
                || !(owner instanceof ArachnauseaEntity arachnausea) || !arachnausea.isAlive() || ++this.caughtTicks >= END_TICK) {
            this.snap();
            return;
        }
        if (this.caughtTicks >= FIRST_TUG_TICK && (this.caughtTicks - FIRST_TUG_TICK) % TUG_INTERVAL == 0) {
            arachnausea.tug(player);
        }
    }

    @Override
    protected void impact(ServerLevel world, HitResult hit) {
        this.tellThrower(hit);
        if (this.entityData.get(CAUGHT) == 0) {
            this.snap();
        }
    }

    /** Stuck on this player from now on. */
    void catchPlayer(Player player) {
        this.entityData.set(CAUGHT, player.getId() + 1);
    }

    /** The thread breaks. */
    void snap() {
        if (this.isRemoved() || !(this.level() instanceof ServerLevel world)) {
            return;
        }
        world.sendParticles(new BlockParticleOption(ParticleTypes.BLOCK, Blocks.COBWEB.defaultBlockState()), this.getX(), this.getY(), this.getZ(), 12,
                0.2, 0.2, 0.2, 0.05);
        world.playSound(null, this.getX(), this.getY(), this.getZ(), SoundEvents.COBWEB_BREAK, SoundSource.HOSTILE, 0.8f, 1.2f);
        this.discard();
    }
}
