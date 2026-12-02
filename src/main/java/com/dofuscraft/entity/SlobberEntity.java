package com.dofuscraft.entity;

import com.dofuscraft.Characteristic;
import com.dofuscraft.fight.Fights;
import com.dofuscraft.fight.PointsRemoval;
import com.dofuscraft.registry.DofusEntityRegistry;
import com.dofuscraft.registry.DofusSoundEventRegistry;
import com.dofuscraft.spell.Spell;
import com.dofuscraft.spell.SpellDamage;
import net.minecraft.core.Direction;
import net.minecraft.core.particles.DustParticleOptions;
import net.minecraft.network.syncher.EntityDataAccessor;
import net.minecraft.network.syncher.EntityDataSerializers;
import net.minecraft.network.syncher.SynchedEntityData;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntitySelector;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.entity.projectile.ThrowableProjectile;
import net.minecraft.world.level.ClipContext;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.EntityHitResult;
import net.minecraft.world.phys.HitResult;
import net.minecraft.world.phys.Vec3;
import org.jetbrains.annotations.Nullable;

/**
 * The slobber a gobbly spits: Bavouille, orange, of the white gobbly, and Crachouille, green, of the black one. It
 * flies fast, in a low arc, to where its target stood when spat at: a player on the move dodges it. The player it hits
 * loses action points (orange) or movement points (green) for a turn of Dofus, 6 seconds: 2, or 3 on a critical hit
 * (see DofusEffectRegistry). Missed, it leaves a puddle where it lands, doing the same to the players stepping in it for
 * a moment (see SlobberPuddleEntity).
 */
public class SlobberEntity extends ThrowableProjectile {
    // which gobbly spat it: its color and what it takes off
    private static final EntityDataAccessor<Boolean> IS_GREEN = SynchedEntityData.defineId(SlobberEntity.class, EntityDataSerializers.BOOLEAN);

    // a bit lighter than the clod of the royal gobball (0.05)
    public static final float GRAVITY = 0.04f;
    // the points taken off, on a normal and a critical hit, and for how long: a turn of Dofus (see ActionPoints)
    private static final int POINTS = 2;
    private static final int CRITICAL_POINTS = 3;
    public static final int EFFECT_TICKS = 120;
    // how far down from where it hits a wall it looks for the ground to leave its puddle on
    private static final double PUDDLE_DROP = 4;
    // in case it never lands
    private static final int MAX_AGE = 100;
    // the colors of its drops
    public static final int ORANGE_COLOR = 0xE8862A;
    public static final int GREEN_COLOR = 0x86C440;

    public SlobberEntity(EntityType<? extends SlobberEntity> type, Level world) {
        super(type, world);
    }

    public SlobberEntity(Level world, LivingEntity spitter, Vec3 position, boolean green) {
        super(DofusEntityRegistry.SLOBBER, position.x, position.y, position.z, world);
        this.setOwner(spitter);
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

    @Override
    protected double getDefaultGravity() {
        return GRAVITY;
    }

    /** Speed to give it so that it lands on {@code to} after {@code ticks} ticks. */
    public static Vec3 launchVelocity(Vec3 from, Vec3 to, int ticks) {
        return ProjectileArc.launchVelocity(from, to, ticks, GRAVITY);
    }

    @Override
    public void tick() {
        super.tick();
        if (this.level().isClientSide()) {
            // drops falling off it
            if (this.random.nextInt(3) == 0) {
                this.level().addParticle(new DustParticleOptions(this.isGreen() ? GREEN_COLOR : ORANGE_COLOR, 0.8f),
                        this.getX(), this.getY() + this.getBbHeight() / 2, this.getZ(), 0, 0, 0);
            }
        } else if (this.tickCount > MAX_AGE) {
            this.discard();
        }
    }

    @Override
    protected boolean canHitEntity(Entity entity) {
        // only the players: it flies through the other mobs
        return super.canHitEntity(entity) && entity instanceof Player player && EntitySelector.NO_CREATIVE_OR_SPECTATOR.test(player);
    }

    @Override
    protected void onHitEntity(EntityHitResult hitResult) {
        super.onHitEntity(hitResult);
        if (hitResult.getEntity() instanceof Player player && this.level() instanceof ServerLevel world) {
            slobber(this.getOwner() instanceof LivingEntity spitter ? spitter : null, player, this.isGreen());
            this.splash(world, hitResult.getLocation(), 12);
        }
    }

    @Override
    protected void onHitBlock(BlockHitResult hitResult) {
        super.onHitBlock(hitResult);
        if (this.level() instanceof ServerLevel world) {
            this.splash(world, hitResult.getLocation(), 20);
            // on the ground where it landed, under where it hit a wall
            Vec3 from = hitResult.getLocation().add(hitResult.getDirection().getUnitVec3().scale(0.05));
            BlockHitResult ground = world.clip(new ClipContext(from, from.add(0, -PUDDLE_DROP, 0), ClipContext.Block.COLLIDER,
                    ClipContext.Fluid.ANY, this));
            if (ground.getType() == HitResult.Type.BLOCK && ground.getDirection() == Direction.UP) {
                world.addFreshEntity(new SlobberPuddleEntity(world, this.getOwner() instanceof LivingEntity spitter ? spitter : null,
                        ground.getLocation(), this.isGreen()));
            }
        }
    }

    @Override
    protected void onHit(HitResult hitResult) {
        super.onHit(hitResult);
        if (!this.level().isClientSide()) {
            this.discard();
        }
    }

    private void splash(ServerLevel world, Vec3 at, int drops) {
        world.sendParticles(new DustParticleOptions(this.isGreen() ? GREEN_COLOR : ORANGE_COLOR, 1.4f), at.x, at.y + 0.1, at.z, drops,
                0.3, 0.15, 0.3, 0.1);
        world.playSound(null, at.x, at.y, at.z, DofusSoundEventRegistry.GOBBLY_SLOBBER, SoundSource.HOSTILE, 1f,
                0.9f + this.random.nextFloat() * 0.2f);
    }

    /**
     * Slobbers a player, from the spit or its puddle: it loses points for a while, more on a critical hit (the spell of
     * the gobbly, plus its Critical), but keeps some by its parry (see PointsRemoval), and is in the fight of the gobbly.
     */
    public static void slobber(@Nullable LivingEntity spitter, Player player, boolean green) {
        Spell spell = green ? Spell.BLACK_GOBBLY_SLOBBER : Spell.WHITE_GOBBLY_SLOBBER;
        boolean critical = player.getRandom().nextInt(100) < SpellDamage.criticalChance(spitter, spell.ranks().getFirst());
        int points = critical ? CRITICAL_POINTS : POINTS;
        // up to as many in all as one slobber takes off: a second one only puts back the ones the player kept
        PointsRemoval.takeOff(player, new Spell.Removal(green ? Characteristic.MOVEMENT_POINTS : Characteristic.ACTION_POINTS,
                points, EFFECT_TICKS), points, points, spitter);
        if (spitter instanceof DofusMobEntity mob && player instanceof ServerPlayer serverPlayer) {
            Fights.engage(mob, serverPlayer);
        }
    }
}
