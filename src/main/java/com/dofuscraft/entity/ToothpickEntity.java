package com.dofuscraft.entity;

import com.dofuscraft.entity.spell.VilinsektSpellFxEntity;
import com.dofuscraft.registry.DofusEntityRegistry;
import com.geckolib.animatable.GeoEntity;
import com.geckolib.animatable.instance.AnimatableInstanceCache;
import com.geckolib.animatable.manager.AnimatableManager;
import com.geckolib.animation.AnimationController;
import com.geckolib.animation.RawAnimation;
import com.geckolib.util.GeckoLibUtil;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.network.syncher.SynchedEntityData;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntitySelector;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.entity.projectile.Projectile;
import net.minecraft.world.entity.projectile.ProjectileUtil;
import net.minecraft.world.level.ClipContext;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.EntityHitResult;
import net.minecraft.world.phys.HitResult;
import net.minecraft.world.phys.Vec3;

/**
 * The toothpick shot by the roarcher with its paperclip bow (Tir de Cure-dent, its missile FX 3064, made by
 * tools/models/vilinsekt_spell_fx.py): it flies nearly straight to where its target stood as it left the bow, never
 * after it, and bursts into flames and smoke where it lands (FX 3065), Fire damage to the player it hits. At the size of
 * the tiny insects, what it hits too (see {@link #hitOnTheWay}): a tiny player stepping aside as it is shot is missed,
 * one standing there is hit. Flown by the clients from the packet spawning it (see ProjectileArc#launch), never saved.
 */
public class ToothpickEntity extends Projectile implements GeoEntity {
    // a light arc: its gravity at the size of the insects
    public static final float GRAVITY = 0.01f * VilinsektEntity.SCALE;
    // the part of its speed it keeps every tick, like the thrown things of Minecraft (see ProjectileArc)
    private static final double DRAG = 0.99;
    // its flight: this many ticks, plus this many per block at its size to its target (8 ticks at 6 blocks): seen leaving the bow, a
    // player still has the time to step out of its way
    private static final int FLIGHT_TICKS = 4;
    private static final double FLIGHT_TICKS_PER_BLOCK = 0.7;
    // in case it never lands
    private static final int MAX_AGE = 60;
    private static final RawAnimation IDLE = RawAnimation.begin().thenLoop("animation.model.idle");

    private final AnimatableInstanceCache geoCache = GeckoLibUtil.createInstanceCache(this);

    public ToothpickEntity(EntityType<? extends ToothpickEntity> type, Level level) {
        super(type, level);
    }

    private ToothpickEntity(Level level, LivingEntity shooter, Vec3 position) {
        this(DofusEntityRegistry.TOOTHPICK, level);
        this.setPos(position);
        this.setOwner(shooter);
    }

    /** Shot by the roarcher from its bow at where its target stands now, a block at their size being this long. */
    public static void shoot(LivingEntity shooter, Vec3 from, LivingEntity target, double block) {
        Vec3 to = target.position().add(0, target.getBbHeight() * 0.5, 0);
        ToothpickEntity toothpick = new ToothpickEntity(shooter.level(), shooter, from);
        int ticks = (int) Math.round(FLIGHT_TICKS + from.distanceTo(to) / block * FLIGHT_TICKS_PER_BLOCK);
        Vec3 velocity = ProjectileArc.launchVelocity(from, to, ticks, GRAVITY);
        toothpick.face(velocity);
        ProjectileArc.launch(toothpick, velocity);
    }

    @Override
    protected void defineSynchedData(SynchedEntityData.Builder builder) {
    }

    @Override
    protected double getDefaultGravity() {
        return GRAVITY;
    }

    @Override
    public void tick() {
        // like ThrowableProjectile#tick: its speed loses the gravity and the drag, then it goes as far, stopped by what
        // it hits on its way
        this.applyGravity();
        this.setDeltaMovement(this.getDeltaMovement().scale(DRAG));
        HitResult hit = this.hitOnTheWay();
        this.setPos(hit.getType() != HitResult.Type.MISS ? hit.getLocation() : this.position().add(this.getDeltaMovement()));
        this.applyEffectsFromBlocks();
        super.tick();
        if (hit.getType() != HitResult.Type.MISS && this.isAlive()) {
            this.hitTargetOrDeflectSelf(hit);
        }
        // its point ahead, as it flies (GeckoLib turns the model by its yaw, its renderer by its pitch)
        this.face(this.getDeltaMovement());
        if (!this.level().isClientSide() && this.tickCount > MAX_AGE) {
            this.discard();
        }
    }

    /**
     * What it hits on its way this tick: a block, or a player whose box it passes within the margin of the projectiles
     * of Minecraft shrunk to its size. That margin grows to 0.3 blocks as they fly (ProjectileUtil#computeMargin): more
     * than a cell at the size of the insects, wider than a tiny player could step aside while it flies.
     */
    private HitResult hitOnTheWay() {
        Vec3 from = this.position();
        Vec3 to = from.add(this.getDeltaMovement());
        HitResult hit = this.level().clipIncludingBorder(new ClipContext(from, to, ClipContext.Block.COLLIDER, ClipContext.Fluid.NONE, this));
        if (hit.getType() != HitResult.Type.MISS) {
            to = hit.getLocation();
        }
        EntityHitResult player = ProjectileUtil.getEntityHitResult(this.level(), this, from, to,
                this.getBoundingBox().expandTowards(this.getDeltaMovement()).inflate(1), this::canHitEntity,
                ProjectileUtil.computeMargin(this) * VilinsektEntity.SCALE);
        return player != null ? player : hit;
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
        // as far as the thrown things of Minecraft, but from its first tick: it is never in front of the eyes of a player
        double size = this.getBoundingBox().getSize() * 4 * 64;
        return distance < size * size;
    }

    @Override
    protected boolean canHitEntity(Entity entity) {
        // only the players: it flies through the other mobs
        return super.canHitEntity(entity) && entity instanceof Player player && EntitySelector.NO_CREATIVE_OR_SPECTATOR.test(player);
    }

    @Override
    protected void onHitEntity(EntityHitResult hitResult) {
        super.onHitEntity(hitResult);
        if (!this.level().isClientSide() && hitResult.getEntity() instanceof Player player
                && this.getOwner() instanceof RoarcherEntity roarcher) {
            roarcher.toothpickHit(player);
        }
    }

    @Override
    protected void onHit(HitResult hitResult) {
        super.onHit(hitResult);
        if (!(this.level() instanceof ServerLevel world) || this.isRemoved()) {
            return;
        }
        Vec3 at = hitResult.getLocation();
        VilinsektSpellFxEntity.play(world, DofusEntityRegistry.TOOTHPICK_BURST, at, this.getYRot(), VilinsektEntity.SCALE);
        world.sendParticles(ParticleTypes.SMALL_FLAME, at.x, at.y, at.z, 6, 0.05, 0.05, 0.05, 0.02);
        world.playSound(null, at.x, at.y, at.z, SoundEvents.FIRECHARGE_USE, SoundSource.HOSTILE, 0.4f, 1.6f);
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
