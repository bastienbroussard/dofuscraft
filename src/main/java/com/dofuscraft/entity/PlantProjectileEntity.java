package com.dofuscraft.entity;

import com.dofuscraft.registry.DofusEntityRegistry;
import com.dofuscraft.registry.DofusItemRegistry;
import com.dofuscraft.spell.Cells;
import com.dofuscraft.spell.Poisons;
import com.dofuscraft.spell.Spell;
import com.dofuscraft.spell.SpellDamage;
import net.minecraft.core.BlockPos;
import net.minecraft.core.component.DataComponents;
import net.minecraft.core.particles.DustParticleOptions;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.server.level.ServerLevel;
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
import net.minecraft.world.item.alchemy.PotionContents;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.LevelEvent;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.EntityHitResult;
import net.minecraft.world.phys.HitResult;
import net.minecraft.world.phys.Vec3;
import org.jetbrains.annotations.Nullable;

import java.util.List;
import java.util.Optional;

/**
 * What the plants of the fields throw at the players, in a low arc to where their target stood: a player on the move
 * dodges it (as the snappers' ones, see SnapperProjectileEntity).
 * <ul>
 * <li>the pollen of the wild sunflower (Poison Sauvage): poisons its target, see Poisons;</li>
 * <li>the petal of the demonic rose (Pétale Empoisonné): Earth damage little by little for a while, see Poisons;</li>
 * <li>the weed killer of the country guardian (Désherbant), a splash potion: Fire damage around where it breaks, the
 * life it takes healing her (half of it, as the life steals of Dofus).</li>
 * </ul>
 * Flown by the clients from the packet spawning it (see ProjectileArc#launch), never saved.
 */
public class PlantProjectileEntity extends ThrowableItemProjectile {
    public static final float GRAVITY = 0.04f;
    // its flight: this many ticks, plus this many per block to its target
    private static final int FLIGHT_TICKS = 5;
    private static final double FLIGHT_TICKS_PER_BLOCK = 0.6;
    // in case it never lands
    private static final int MAX_AGE = 100;
    // the zone of the weed killer, a cross of a cell around where it breaks in Dofus: a disc here
    public static final double WEED_KILLER_RADIUS = Cells.zone(1);
    private static final int WEED_KILLER_COLOR = 0xB8C23A;
    private static final int POLLEN_COLOR = 0x9CB82E;
    private static final int PETAL_COLOR = 0xB8262A;

    public PlantProjectileEntity(EntityType<? extends PlantProjectileEntity> type, Level world) {
        super(type, world);
    }

    public PlantProjectileEntity(EntityType<? extends PlantProjectileEntity> type, Level world, LivingEntity thrower, Vec3 position) {
        super(type, position.x, position.y, position.z, world, ItemStack.EMPTY);
        this.setOwner(thrower);
        this.setItem(this.createItem());
    }

    @Override
    protected Item getDefaultItem() {
        EntityType<?> type = this.getType();
        if (type == DofusEntityRegistry.POISONED_PETAL) {
            return DofusItemRegistry.DEMONIC_ROSE_PETAL;
        }
        if (type == DofusEntityRegistry.WEED_KILLER) {
            return Items.SPLASH_POTION;
        }
        return Items.GLOWSTONE_DUST;
    }

    private ItemStack createItem() {
        ItemStack stack = new ItemStack(this.getDefaultItem());
        if (this.getType() == DofusEntityRegistry.WEED_KILLER) {
            stack.set(DataComponents.POTION_CONTENTS, new PotionContents(Optional.empty(), Optional.of(WEED_KILLER_COLOR), List.of(),
                    Optional.empty()));
        }
        return stack;
    }

    @Override
    protected double getDefaultGravity() {
        return GRAVITY;
    }

    /**
     * Thrown by a plant from its mouth at the feet of its target where it stands now: it flies 5 ticks plus 0.6 per block,
     * 0.6 second to a target 6 blocks away.
     */
    public static void throwAt(FieldPlantEntity thrower, EntityType<PlantProjectileEntity> type, LivingEntity target) {
        Vec3 from = thrower.mouth();
        Vec3 to = target.position().add(0, 0.1, 0);
        double distance = Math.hypot(to.x - from.x, to.z - from.z);
        var projectile = new PlantProjectileEntity(type, thrower.level(), thrower, from);
        int ticks = (int) Math.round(FLIGHT_TICKS + distance * FLIGHT_TICKS_PER_BLOCK);
        ProjectileArc.launch(projectile, ProjectileArc.launchVelocity(from, to, ticks, GRAVITY));
        thrower.level().playSound(null, thrower.getX(), thrower.getY(), thrower.getZ(),
                type == DofusEntityRegistry.WEED_KILLER ? SoundEvents.SPLASH_POTION_THROW : SoundEvents.SNOWBALL_THROW,
                SoundSource.HOSTILE, 0.6f, 0.8f);
    }

    @Override
    public void tick() {
        super.tick();
        if (this.level().isClientSide()) {
            double y = this.getY() + this.getBbHeight() / 2;
            EntityType<?> type = this.getType();
            if (type == DofusEntityRegistry.WILD_POLLEN) {
                this.level().addParticle(new DustParticleOptions(POLLEN_COLOR, 1f), this.getX(), y, this.getZ(), 0, 0, 0);
            } else if (type == DofusEntityRegistry.POISONED_PETAL) {
                if (this.random.nextInt(2) == 0) {
                    this.level().addParticle(new DustParticleOptions(PETAL_COLOR, 0.8f), this.getX(), y, this.getZ(), 0, 0, 0);
                }
            } else if (this.random.nextInt(2) == 0) {
                this.level().addParticle(new DustParticleOptions(WEED_KILLER_COLOR, 0.8f), this.getX(), y, this.getZ(), 0, 0, 0);
            }
        } else if (this.tickCount > MAX_AGE) {
            this.discard();
        } else if (!this.isRemoved()) {
            // the hit test of the projectiles misses a player it starts a tick inside of (its margin grows as it flies,
            // a petal coming down at the feet of its target ends up in it): hit it then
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
        if (hitResult.getEntity() instanceof Player player && this.level() instanceof ServerLevel world
                && this.getType() != DofusEntityRegistry.WEED_KILLER) {
            FieldPlantEntity thrower = this.getOwner() instanceof FieldPlantEntity plant ? plant : null;
            EntityType<?> type = this.getType();
            if (type == DofusEntityRegistry.WILD_POLLEN) {
                pollen(world, thrower, player);
            } else {
                petal(world, thrower, player);
            }
        }
    }

    @Override
    protected void onHit(HitResult hitResult) {
        super.onHit(hitResult);
        if (!(this.level() instanceof ServerLevel world)) {
            return;
        }
        Vec3 at = hitResult.getLocation();
        EntityType<?> type = this.getType();
        if (type == DofusEntityRegistry.WEED_KILLER) {
            this.weedKiller(world, at);
        } else if (type == DofusEntityRegistry.WILD_POLLEN) {
            world.sendParticles(new DustParticleOptions(POLLEN_COLOR, 1.2f), at.x, at.y + 0.2, at.z, 14, 0.3, 0.2, 0.3, 0);
            world.playSound(null, at.x, at.y, at.z, SoundEvents.AZALEA_LEAVES_BREAK, SoundSource.HOSTILE, 0.6f, 1.3f);
        } else if (type == DofusEntityRegistry.POISONED_PETAL) {
            world.sendParticles(new DustParticleOptions(PETAL_COLOR, 1.2f), at.x, at.y + 0.2, at.z, 10, 0.25, 0.15, 0.25, 0);
            world.playSound(null, at.x, at.y, at.z, SoundEvents.CHERRY_LEAVES_BREAK, SoundSource.HOSTILE, 0.6f, 1.1f);
        }
        this.discard();
    }

    /** Poison Sauvage: no damage, the player poisoned (each action point it spends burns it), longer on a critical hit. */
    private static void pollen(ServerLevel world, @Nullable FieldPlantEntity thrower, Player player) {
        if (thrower == null) {
            return;
        }
        boolean critical = thrower.rollCritical(Spell.WILD_SUNFLOWER_WILD_POISON);
        player.addEffect(Poisons.wildPoison(thrower, critical), thrower);
        thrower.engage(player);
    }

    /** Pétale Empoisonné: no damage now, Earth damage for a while after, the value rolled now with its characteristics. */
    private static void petal(ServerLevel world, @Nullable FieldPlantEntity thrower, Player player) {
        if (thrower == null) {
            return;
        }
        boolean critical = thrower.rollCritical(Spell.DEMONIC_ROSE_POISONED_PETAL);
        player.addEffect(Poisons.poisonedPetal(thrower.rollValue(Spell.DEMONIC_ROSE_POISONED_PETAL, critical)), thrower);
        thrower.engage(player);
        thrower.poisoned(player);
    }

    /** Désherbant: Fire damage to the players around where it breaks, the thrower healed by half of it. */
    private void weedKiller(ServerLevel world, Vec3 at) {
        FieldPlantEntity thrower = this.getOwner() instanceof FieldPlantEntity plant ? plant : null;
        world.levelEvent(LevelEvent.PARTICLES_SPELL_POTION_SPLASH, BlockPos.containing(at), WEED_KILLER_COLOR);
        int stolen = 0;
        var source = thrower != null ? world.damageSources().mobAttack(thrower) : world.damageSources().generic();
        for (Player player : world.getEntitiesOfClass(Player.class, new AABB(at, at).inflate(WEED_KILLER_RADIUS, 1.5, WEED_KILLER_RADIUS),
                player -> player.isAlive() && EntitySelector.NO_CREATIVE_OR_SPECTATOR.test(player)
                        && Math.hypot(player.getX() - at.x, player.getZ() - at.z) <= WEED_KILLER_RADIUS + player.getBbWidth() / 2)) {
            stolen += SpellDamage.cast(thrower, player, Spell.COUNTRY_GUARDIAN_WEED_KILLER, source).damage();
            world.sendParticles(ParticleTypes.SMALL_FLAME, player.getX(), player.getY() + 0.8, player.getZ(), 8, 0.25, 0.4, 0.25, 0.01);
            if (thrower != null) {
                thrower.engage(player);
            }
        }
        if (thrower != null && thrower.isAlive() && stolen > 0) {
            thrower.heal(stolen / 2f);
            world.sendParticles(ParticleTypes.HEART, thrower.getX(), thrower.getY() + thrower.getBbHeight() + 0.3, thrower.getZ(), 2,
                    0.3, 0.1, 0.3, 0);
        }
    }
}
