package com.dofuscraft.entity.spell;

import net.minecraft.network.syncher.SynchedEntityData;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.storage.ValueInput;
import net.minecraft.world.level.storage.ValueOutput;

public class SpellEntity extends Entity {
    /**
     * Ticks after which the server removes the spell. Animations only exist on the client,
     * so each spell gives the length of its animation here.
     */
    private final int lifetimeTicks;

    public SpellEntity(EntityType<?> type, Level world, int lifetimeTicks) {
        super(type, world);
        this.lifetimeTicks = lifetimeTicks;
    }

    /** How many ticks it lives. */
    public int getLifetimeTicks() {
        return this.lifetimeTicks;
    }

    @Override
    public void tick() {
        super.tick();

        // particles already spawned by the spell keep living on the client after this
        if (!this.level().isClientSide() && this.tickCount >= this.lifetimeTicks) {
            this.discard();
        }
    }

    @Override
    protected void defineSynchedData(SynchedEntityData.Builder builder) {
    }

    @Override
    public boolean hurtServer(ServerLevel world, DamageSource source, float amount) {
        return false;
    }

    @Override
    protected void readAdditionalSaveData(ValueInput view) {
    }

    @Override
    protected void addAdditionalSaveData(ValueOutput view) {
    }
}
