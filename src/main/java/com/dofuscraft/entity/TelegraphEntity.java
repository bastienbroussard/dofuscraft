package com.dofuscraft.entity;

import com.dofuscraft.registry.DofusEntityRegistry;
import net.minecraft.network.syncher.EntityDataAccessor;
import net.minecraft.network.syncher.EntityDataSerializers;
import net.minecraft.network.syncher.SynchedEntityData;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.TraceableEntity;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.storage.ValueInput;
import net.minecraft.world.level.storage.ValueOutput;
import org.jetbrains.annotations.Nullable;
import org.joml.Vector3f;
import org.joml.Vector3fc;

public class TelegraphEntity extends Entity implements TraceableEntity {
    public static final EntityDataAccessor<Vector3fc> OWNER_ROTATION_VECTOR;
    public static final EntityDataAccessor<Integer> LIFESPAN;

    private final int lifespan;

    private LivingEntity owner;
    private int life = 0;

    public TelegraphEntity(EntityType<?> entityType, Level world) {
        super(entityType, world);
        this.lifespan = 100;
    }

    public TelegraphEntity(Level world, LivingEntity owner) {
        super(DofusEntityRegistry.TELEGRAPH, world);
        this.owner = owner;
        this.lifespan = -1; // infinite lifespan

        this.entityData.set(OWNER_ROTATION_VECTOR, this.owner.getLookAngle().toVector3f());
        this.entityData.set(LIFESPAN, this.lifespan);
    }

    public TelegraphEntity(Level world, LivingEntity owner, float lifespan) {
        super(DofusEntityRegistry.TELEGRAPH, world);
        this.owner = owner;
        this.lifespan = (int) (lifespan / 0.05);
        this.setPos(this.owner.position());

        this.entityData.set(OWNER_ROTATION_VECTOR, this.owner.getLookAngle().toVector3f());
        this.entityData.set(LIFESPAN, this.lifespan);
    }

    @Override
    protected void defineSynchedData(SynchedEntityData.Builder builder) {
        builder.define(OWNER_ROTATION_VECTOR, new Vector3f());
        builder.define(LIFESPAN, 0);
    }

    @Override
    public void tick() {
        super.tick();

        if (this.lifespan != -1) {
            if (!this.level().isClientSide()) {
                // destroy telegraph after lifespan has been achieved
                if (this.life >= this.lifespan) {
                    this.discard();
                }
            }

            this.life++;
        }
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

    @Nullable
    @Override
    public LivingEntity getOwner() {
        return this.owner;
    }

    public int getLife() {
        return this.life;
    }

    static {
        OWNER_ROTATION_VECTOR = SynchedEntityData.defineId(TelegraphEntity.class, EntityDataSerializers.VECTOR3);
        LIFESPAN = SynchedEntityData.defineId(TelegraphEntity.class, EntityDataSerializers.INT);
    }
}
