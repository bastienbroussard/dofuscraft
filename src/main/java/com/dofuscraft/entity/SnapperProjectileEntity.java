package com.dofuscraft.entity;

import com.dofuscraft.fight.Fights;
import com.dofuscraft.registry.DofusEntityRegistry;
import com.dofuscraft.spell.Element;
import com.dofuscraft.spell.Spell;
import com.dofuscraft.spell.SpellDamage;
import net.minecraft.core.particles.BlockParticleOption;
import net.minecraft.core.particles.ParticleOptions;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntitySelector;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.entity.projectile.throwableitemprojectile.ThrowableItemProjectile;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.phys.EntityHitResult;
import net.minecraft.world.phys.HitResult;
import net.minecraft.world.phys.Vec3;
import org.jetbrains.annotations.Nullable;

/**
 * What the snappers throw at the players, in a low arc to where their target stood: a player on the move dodges it.
 * <ul>
 * <li>the burning sand of the brown snapper (Sable Brûlant): Fire damage, and again a while later (at the end of the
 * turn of its target in Dofus), the player burning meanwhile;</li>
 * <li>the joke of the kloon snapper (Blag), a ball of cream: Earth damage, then Air damage a second later (the start of
 * the turn of its target) and Fire damage three seconds later (its end).</li>
 * </ul>
 * Flown by the clients from the packet spawning it (see ProjectileArc#launch), never saved.
 */
public class SnapperProjectileEntity extends ThrowableItemProjectile {
    public static final float GRAVITY = 0.04f;
    // the burning sand burns again this long after
    public static final int BURN_DELAY_TICKS = 60;
    // the joke hits of Air then of Fire this long after
    public static final int JOKE_AIR_DELAY_TICKS = 20;
    public static final int JOKE_FIRE_DELAY_TICKS = 60;
    // its flight: this many ticks, plus this many per block to its target
    private static final int FLIGHT_TICKS = 5;
    private static final double FLIGHT_TICKS_PER_BLOCK = 0.6;
    // in case it never lands
    private static final int MAX_AGE = 100;

    public SnapperProjectileEntity(EntityType<? extends SnapperProjectileEntity> type, Level world) {
        super(type, world);
    }

    public SnapperProjectileEntity(EntityType<? extends SnapperProjectileEntity> type, Level world, LivingEntity thrower, Vec3 position) {
        super(type, position.x, position.y, position.z, world, ItemStack.EMPTY);
        this.setOwner(thrower);
        this.setItem(new ItemStack(this.getDefaultItem()));
    }

    /** The burning sand of the brown snapper, or the joke of the kloon snapper. */
    public boolean isBurningSand() {
        return this.getType() == DofusEntityRegistry.BURNING_SAND;
    }

    @Override
    protected Item getDefaultItem() {
        return this.isBurningSand() ? Items.SAND : Items.SNOWBALL;
    }

    @Override
    protected double getDefaultGravity() {
        return GRAVITY;
    }

    /** Speed to give it so that it lands on {@code to} after {@code ticks} ticks. */
    public static Vec3 launchVelocity(Vec3 from, Vec3 to, int ticks) {
        return ProjectileArc.launchVelocity(from, to, ticks, GRAVITY);
    }

    /**
     * Thrown by a snapper from its mouth at the feet of its target where it stands now: it flies 5 ticks plus 0.6 per
     * block, 0.6 second to a target 6 blocks away.
     */
    public static void throwAt(SnapperEntity thrower, EntityType<SnapperProjectileEntity> type, LivingEntity target) {
        Vec3 from = thrower.mouth();
        Vec3 to = target.position().add(0, 0.1, 0);
        double distance = Math.hypot(to.x - from.x, to.z - from.z);
        var projectile = new SnapperProjectileEntity(type, thrower.level(), thrower, from);
        ProjectileArc.launch(projectile, launchVelocity(from, to, (int) Math.round(FLIGHT_TICKS + distance * FLIGHT_TICKS_PER_BLOCK)));
        thrower.level().playSound(null, thrower.getX(), thrower.getY(), thrower.getZ(), SoundEvents.SNOWBALL_THROW, SoundSource.HOSTILE,
                0.6f, 0.8f);
    }

    @Override
    public void tick() {
        super.tick();
        if (this.level().isClientSide()) {
            double y = this.getY() + this.getBbHeight() / 2;
            if (this.isBurningSand()) {
                this.level().addParticle(ParticleTypes.FLAME, this.getX(), y, this.getZ(), 0, 0.01, 0);
                if (this.random.nextInt(3) == 0) {
                    this.level().addParticle(ParticleTypes.SMOKE, this.getX(), y, this.getZ(), 0, 0.02, 0);
                }
            } else if (this.random.nextInt(2) == 0) {
                this.level().addParticle(ParticleTypes.ITEM_SNOWBALL, this.getX(), y, this.getZ(), 0, 0, 0);
            }
        } else if (this.tickCount > MAX_AGE) {
            this.discard();
        } else if (!this.isRemoved()) {
            // the hit test of the projectiles misses a player it starts a tick inside of (its margin grows as it flies,
            // sand coming down at the feet of its target ends up in it): hit it then
            for (Player player : this.level().getEntitiesOfClass(Player.class, this.getBoundingBox(), this::canHitEntity)) {
                this.onHit(new EntityHitResult(player));
                return;
            }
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
            LivingEntity thrower = this.getOwner() instanceof LivingEntity living ? living : null;
            if (this.isBurningSand()) {
                burn(world, thrower, player);
            } else {
                joke(world, thrower, player);
            }
        }
    }

    @Override
    protected void onHit(HitResult hitResult) {
        super.onHit(hitResult);
        if (this.level() instanceof ServerLevel world) {
            Vec3 at = hitResult.getLocation();
            if (this.isBurningSand()) {
                world.sendParticles(new BlockParticleOption(ParticleTypes.BLOCK, Blocks.SAND.defaultBlockState()), at.x, at.y + 0.1, at.z,
                        16, 0.25, 0.1, 0.25, 0.1);
                world.sendParticles(ParticleTypes.FLAME, at.x, at.y + 0.1, at.z, 8, 0.2, 0.1, 0.2, 0.02);
                world.playSound(null, at.x, at.y, at.z, SoundEvents.FIRECHARGE_USE, SoundSource.HOSTILE, 0.6f, 1.4f);
            } else {
                world.sendParticles(ParticleTypes.ITEM_SNOWBALL, at.x, at.y + 0.1, at.z, 16, 0.25, 0.15, 0.25, 0.1);
                world.playSound(null, at.x, at.y, at.z, SoundEvents.SLIME_SQUISH, SoundSource.HOSTILE, 0.8f, 1.3f);
            }
            this.discard();
        }
    }

    /** The burning sand on a player: Fire damage, and again a while later, burning meanwhile. */
    private static void burn(ServerLevel world, @Nullable LivingEntity thrower, Player player) {
        hit(world, thrower, player, Element.FIRE, Spell.BROWN_SNAPPER_BURNING_SAND, ParticleTypes.FLAME);
        if (thrower instanceof DofusMobEntity mob) {
            for (int tick = 10; tick < BURN_DELAY_TICKS; tick += 10) {
                mob.setDelayedEvent(tick, () -> {
                    if (player.isAlive()) {
                        world.sendParticles(ParticleTypes.SMALL_FLAME, player.getX(), player.getY() + 0.8, player.getZ(), 4, 0.25, 0.4, 0.25, 0.01);
                    }
                });
            }
            mob.setDelayedEvent(BURN_DELAY_TICKS, () -> {
                if (player.isAlive()) {
                    hit(world, mob, player, Element.FIRE, Spell.BROWN_SNAPPER_BURNING_SAND, ParticleTypes.FLAME);
                    world.playSound(null, player.getX(), player.getY(), player.getZ(), SoundEvents.FIRECHARGE_USE, SoundSource.HOSTILE, 0.5f, 1.6f);
                }
            });
        }
    }

    /** The joke on a player: Earth damage now, Air damage a second later, Fire damage three seconds later. */
    private static void joke(ServerLevel world, @Nullable LivingEntity thrower, Player player) {
        hit(world, thrower, player, Element.EARTH, Spell.KLOON_SNAPPER_JOKE,
                new BlockParticleOption(ParticleTypes.BLOCK, Blocks.DIRT.defaultBlockState()));
        if (thrower instanceof DofusMobEntity mob) {
            mob.setDelayedEvent(JOKE_AIR_DELAY_TICKS, () -> {
                if (player.isAlive()) {
                    hit(world, mob, player, Element.AIR, Spell.KLOON_SNAPPER_JOKE, ParticleTypes.CLOUD);
                    world.playSound(null, player.getX(), player.getY(), player.getZ(), SoundEvents.BREEZE_WIND_CHARGE_BURST.value(),
                            SoundSource.HOSTILE, 0.5f, 1.5f);
                }
            });
            mob.setDelayedEvent(JOKE_FIRE_DELAY_TICKS, () -> {
                if (player.isAlive()) {
                    hit(world, mob, player, Element.FIRE, Spell.KLOON_SNAPPER_JOKE, ParticleTypes.FLAME);
                    world.playSound(null, player.getX(), player.getY(), player.getZ(), SoundEvents.FIRECHARGE_USE, SoundSource.HOSTILE, 0.5f, 1.5f);
                }
            });
        }
    }

    /** A hit of the spell, in an element, with the characteristics of the thrower: the player gets into its fight. */
    private static void hit(ServerLevel world, @Nullable LivingEntity thrower, Player player, Element element, Spell spell,
                            ParticleOptions particle) {
        var source = thrower != null ? world.damageSources().mobAttack(thrower) : world.damageSources().generic();
        SpellDamage.cast(thrower, player, element, spell.ranks().getFirst(), source, player.getRandom());
        world.sendParticles(particle, player.getX(), player.getY() + 1, player.getZ(), 12, 0.3, 0.4, 0.3, 0.05);
        if (thrower instanceof DofusMobEntity mob && player instanceof ServerPlayer serverPlayer && mob.isAlive()) {
            Fights.engage(mob, serverPlayer);
        }
    }
}
