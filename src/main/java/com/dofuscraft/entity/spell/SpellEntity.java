package com.dofuscraft.entity.spell;

import net.minecraft.entity.Entity;
import net.minecraft.entity.EntityType;
import net.minecraft.entity.damage.DamageSource;
import net.minecraft.entity.data.DataTracker;
import net.minecraft.server.world.ServerWorld;
import net.minecraft.storage.ReadView;
import net.minecraft.storage.WriteView;
import net.minecraft.world.World;

public class SpellEntity extends Entity {
    /**
     * Ticks after which the server removes the spell. Animations only exist on the client,
     * so each spell gives the length of its animation here.
     */
    private final int lifetimeTicks;

    public SpellEntity(EntityType<?> type, World world, int lifetimeTicks) {
        super(type, world);
        this.lifetimeTicks = lifetimeTicks;
    }

    @Override
    public void tick() {
        super.tick();

        // particles already spawned by the spell keep living on the client after this
        if (!this.getEntityWorld().isClient() && this.age >= this.lifetimeTicks) {
            this.discard();
        }
    }

    @Override
    protected void initDataTracker(DataTracker.Builder builder) {
    }

    @Override
    public boolean damage(ServerWorld world, DamageSource source, float amount) {
        return false;
    }

    @Override
    protected void readCustomData(ReadView view) {
    }

    @Override
    protected void writeCustomData(WriteView view) {
    }
}
