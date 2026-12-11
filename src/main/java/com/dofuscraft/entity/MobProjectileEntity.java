package com.dofuscraft.entity;

import com.geckolib.animatable.GeoEntity;
import com.geckolib.animatable.instance.AnimatableInstanceCache;
import com.geckolib.animatable.manager.AnimatableManager;
import com.geckolib.animation.AnimationController;
import com.geckolib.animation.RawAnimation;
import com.geckolib.util.GeckoLibUtil;
import net.minecraft.network.syncher.SynchedEntityData;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntitySelector;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.entity.projectile.Projectile;
import net.minecraft.world.entity.projectile.ProjectileUtil;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.HitResult;
import net.minecraft.world.phys.Vec3;

/**
 * What the mobs of the forest, of the undergrounds and of the sewers throw, drawn with a model of GeckoLib: thrown at
 * where their target stands as they let go, never after it, so that a player stepping aside is missed; it flies through
 * the other mobs. Flown by the clients from the packet spawning it (see ProjectileArc#launch), never saved.
 */
public abstract class MobProjectileEntity extends Projectile implements GeoEntity {
    // the part of its speed it keeps every tick, like the thrown things of Minecraft (see ProjectileArc)
    private static final double DRAG = 0.99;
    private static final RawAnimation IDLE = RawAnimation.begin().thenLoop("animation.model.idle");

    private final AnimatableInstanceCache geoCache = GeckoLibUtil.createInstanceCache(this);

    protected MobProjectileEntity(EntityType<? extends MobProjectileEntity> type, Level level) {
        super(type, level);
    }

    /** Throws it from there at this speed. */
    protected static void launch(MobProjectileEntity projectile, LivingEntity thrower, Vec3 from, Vec3 velocity) {
        projectile.setPos(from);
        projectile.setOwner(thrower);
        projectile.face(velocity);
        ProjectileArc.launch(projectile, velocity);
    }

    /** After that many ticks in the air, it is gone. */
    protected abstract int maxAge();

    /** The trail it leaves, every tick it flies, on the clients. */
    protected void trail() {
    }

    /** It hit a block or a player there, on the server: gone after that, unless it says otherwise. */
    protected abstract void impact(ServerLevel world, HitResult hit);

    @Override
    protected void defineSynchedData(SynchedEntityData.Builder builder) {
    }

    @Override
    public void tick() {
        // like ThrowableProjectile#tick: its speed loses the gravity and the drag, then it goes as far, stopped by what
        // it hits on its way
        this.applyGravity();
        this.setDeltaMovement(this.getDeltaMovement().scale(DRAG));
        HitResult hit = ProjectileUtil.getHitResultOnMoveVector(this, this::canHitEntity);
        this.setPos(hit.getType() != HitResult.Type.MISS ? hit.getLocation() : this.position().add(this.getDeltaMovement()));
        this.applyEffectsFromBlocks();
        super.tick();
        if (hit.getType() != HitResult.Type.MISS && this.isAlive()) {
            this.hitTargetOrDeflectSelf(hit);
        }
        // its point ahead, as it flies (GeckoLib turns the model by its yaw, its renderer by its pitch)
        this.face(this.getDeltaMovement());
        if (this.level().isClientSide()) {
            this.trail();
        } else if (this.tickCount > this.maxAge()) {
            this.discard();
        }
    }

    private void face(Vec3 velocity) {
        if (velocity.lengthSqr() < 1.0E-10) {
            return;
        }
        this.setYRot(DofusMobEntity.yawOf(velocity));
        this.setXRot((float) -Math.toDegrees(Math.atan2(velocity.y, velocity.horizontalDistance())));
    }

    @Override
    public boolean shouldRenderAtSqrDistance(double distance) {
        return distance < 64 * 64;
    }

    @Override
    protected boolean canHitEntity(Entity entity) {
        return super.canHitEntity(entity) && entity instanceof Player player && EntitySelector.NO_CREATIVE_OR_SPECTATOR.test(player);
    }

    @Override
    protected void onHit(HitResult hitResult) {
        super.onHit(hitResult);
        if (this.level() instanceof ServerLevel world && !this.isRemoved()) {
            this.impact(world, hitResult);
        }
    }

    @Override
    public void registerControllers(AnimatableManager.ControllerRegistrar controllers) {
        controllers.add(new AnimationController<>("idle", state -> state.setAndContinue(IDLE)));
    }

    @Override
    public AnimatableInstanceCache getAnimatableInstanceCache() {
        return this.geoCache;
    }
}
