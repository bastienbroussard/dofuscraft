package com.dofuscraft.entity.spell;

import com.dofuscraft.registry.DofusEntityRegistry;
import net.minecraft.network.syncher.EntityDataAccessor;
import net.minecraft.network.syncher.EntityDataSerializers;
import net.minecraft.network.syncher.SynchedEntityData;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.Vec3;
import org.jetbrains.annotations.Nullable;

/**
 * Where a spell of a mob is about to strike: a red disc on the ground, like the cells lit up in red in Dofus, filling up
 * until it strikes (drawn by ZoneMarkRenderer, on the clients), so that the players can step out of it in time. It goes
 * away with the mob casting it.
 */
public class ZoneMarkEntity extends SpellEntity {
    private static final EntityDataAccessor<Float> RADIUS = SynchedEntityData.defineId(ZoneMarkEntity.class, EntityDataSerializers.FLOAT);
    private static final EntityDataAccessor<Integer> TICKS = SynchedEntityData.defineId(ZoneMarkEntity.class, EntityDataSerializers.INT);

    @Nullable
    private LivingEntity caster;

    public ZoneMarkEntity(EntityType<?> type, Level level) {
        super(type, level, Integer.MAX_VALUE);
        this.noPhysics = true;
    }

    /** Marks this zone for that many ticks, as long as its caster is alive (null for a zone that outlives it). */
    public static void mark(ServerLevel level, Vec3 center, double radius, int ticks, @Nullable LivingEntity caster) {
        ZoneMarkEntity mark = new ZoneMarkEntity(DofusEntityRegistry.ZONE_MARK, level);
        mark.setPos(center);
        mark.entityData.set(RADIUS, (float) radius);
        mark.entityData.set(TICKS, Math.max(1, ticks));
        mark.caster = caster;
        level.addFreshEntity(mark);
    }

    @Override
    protected void defineSynchedData(SynchedEntityData.Builder builder) {
        super.defineSynchedData(builder);
        builder.define(RADIUS, 1f);
        builder.define(TICKS, 1);
    }

    public float radius() {
        return this.entityData.get(RADIUS);
    }

    /** How far it is filled up, from 0 as it appears to 1 as the spell strikes. */
    public float progress(float partialTick) {
        return Mth.clamp((this.tickCount + partialTick) / this.entityData.get(TICKS), 0, 1);
    }

    @Override
    public void tick() {
        super.tick();
        if (!this.level().isClientSide() && (this.tickCount >= this.entityData.get(TICKS) || this.caster != null && !this.caster.isAlive())) {
            this.discard();
        }
    }
}
