package com.dofuscraft.entity;

import com.dofuscraft.registry.DofusEntityRegistry;
import com.dofuscraft.spell.RogueSpells;
import com.geckolib.animatable.GeoEntity;
import com.geckolib.animatable.instance.AnimatableInstanceCache;
import com.geckolib.animatable.manager.AnimatableManager;
import com.geckolib.animation.AnimationController;
import com.geckolib.animation.RawAnimation;
import com.geckolib.util.GeckoLibUtil;
import net.minecraft.core.Direction;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.network.syncher.EntityDataAccessor;
import net.minecraft.network.syncher.EntityDataSerializers;
import net.minecraft.network.syncher.SynchedEntityData;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntityDimensions;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.Pose;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.entity.projectile.ThrowableProjectile;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.EntityHitResult;
import net.minecraft.world.phys.HitResult;
import net.minecraft.world.phys.Vec3;
import org.jetbrains.annotations.Nullable;

/**
 * A bomb thrown by the Rogue (Explobombe), flying in an arc where he aimed: landed on the ground, it becomes one of his
 * bombs (BombEntity); landed on a creature, or thrown at one, it explodes at once; landed on one of his bombs, that one
 * gets a Combo more and explodes (see RogueSpells#bombLanded). Its fuse burns as it flies. As small as the Rogue who
 * threw it (Miniature#scale), its box, its model and its fall with it.
 */
public class ThrownBombEntity extends ThrowableProjectile implements GeoEntity {
    // how many times its normal size it is, sent to the clients with it: they fly it on their own (see ProjectileArc)
    private static final EntityDataAccessor<Float> SCALE = SynchedEntityData.defineId(ThrownBombEntity.class, EntityDataSerializers.FLOAT);
    // heavier than a snowball (0.03), like the rocks of the gobballs; times its size
    public static final float GRAVITY = 0.05f;
    // in case it never lands
    private static final int MAX_AGE = 100;

    private static final RawAnimation IDLE = RawAnimation.begin().thenLoop("animation.model.idle");

    private final AnimatableInstanceCache geoCache = GeckoLibUtil.createInstanceCache(this);
    private int rank = 1;
    // thrown at a creature: explodes wherever it lands; at one of the bombs of the Rogue: sets it off wherever it lands
    private boolean atCreature;
    @Nullable
    private BombEntity atBomb;

    public ThrownBombEntity(EntityType<? extends ThrownBombEntity> type, Level level) {
        super(type, level);
    }

    /** Thrown by the Rogue, that many times its normal size: his own. */
    public ThrownBombEntity(Level level, Player thrower, Vec3 position, int rank, boolean atCreature, @Nullable BombEntity atBomb,
                            float scale) {
        super(DofusEntityRegistry.THROWN_BOMB, position.x, position.y, position.z, level);
        this.setOwner(thrower);
        this.rank = rank;
        this.atCreature = atCreature;
        this.atBomb = atBomb;
        this.entityData.set(SCALE, scale);
    }

    @Override
    protected void defineSynchedData(SynchedEntityData.Builder builder) {
        builder.define(SCALE, 1f);
    }

    /** How many times its normal size it is: the size of the Rogue who threw it. */
    public float getScale() {
        return this.entityData.get(SCALE);
    }

    @Override
    public void onSyncedDataUpdated(EntityDataAccessor<?> accessor) {
        super.onSyncedDataUpdated(accessor);
        if (SCALE.equals(accessor)) {
            this.refreshDimensions();
        }
    }

    @Override
    public EntityDimensions getDimensions(Pose pose) {
        return super.getDimensions(pose).scale(this.getScale());
    }

    @Override
    protected double getDefaultGravity() {
        return GRAVITY * this.getScale();
    }

    /**
     * Speed to give a bomb that many times its normal size so that it lands on {@code to} after {@code ticks} ticks,
     * falling as many times slower.
     */
    public static Vec3 launchVelocity(Vec3 from, Vec3 to, int ticks, float scale) {
        return ProjectileArc.launchVelocity(from, to, ticks, GRAVITY * scale);
    }

    @Override
    public void tick() {
        super.tick();
        if (this.level().isClientSide()) {
            // its fuse, above it
            double fuse = this.getY() + 0.4 * this.getScale();
            this.level().addParticle(ParticleTypes.SMALL_FLAME, this.getX(), fuse, this.getZ(), 0, 0, 0);
            this.level().addParticle(ParticleTypes.SMOKE, this.getX(), fuse, this.getZ(), 0, 0.01, 0);
        } else if (this.tickCount > MAX_AGE) {
            this.discard();
        }
    }

    @Override
    protected boolean canHitEntity(Entity entity) {
        // not the thrower's own other bombs flying
        return super.canHitEntity(entity) && !(entity instanceof ThrownBombEntity);
    }

    @Override
    protected void onHit(HitResult hitResult) {
        super.onHit(hitResult);
        if (!(this.level() instanceof ServerLevel level) || this.isRemoved()) {
            return;
        }
        Vec3 at = hitResult.getLocation();
        Entity hit = hitResult instanceof EntityHitResult entityHit ? entityHit.getEntity() : null;
        if (this.atBomb != null && this.atBomb.isAlive() && !this.atBomb.isRemoved()) {
            hit = this.atBomb;
        }
        if (hitResult instanceof BlockHitResult blockHit && blockHit.getDirection() != Direction.UP) {
            // against a wall or under a ceiling: dropped just off it, as close as it is small
            Direction face = blockHit.getDirection();
            double off = 0.3 * this.getScale();
            at = at.add(face.getStepX() * off, face.getStepY() * off, face.getStepZ() * off);
        }
        if (this.getOwner() instanceof Player owner) {
            RogueSpells.bombLanded(level, owner, this.rank, at, hit, this.atCreature, this.getScale());
        }
        this.discard();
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
