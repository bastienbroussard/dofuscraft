package com.dofuscraft.entity;

import com.dofuscraft.fight.Fights;
import com.dofuscraft.fight.PointsRemoval;
import com.dofuscraft.registry.DofusEntityRegistry;
import com.dofuscraft.spell.Spell;
import com.dofuscraft.spell.SpellDamage;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.particles.DustParticleOptions;
import net.minecraft.core.particles.GeyserParticleOptions;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.network.syncher.EntityDataAccessor;
import net.minecraft.network.syncher.EntityDataSerializers;
import net.minecraft.network.syncher.SynchedEntityData;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.util.Mth;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntitySelector;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.material.FluidState;
import net.minecraft.world.level.storage.ValueInput;
import net.minecraft.world.level.storage.ValueOutput;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;
import net.minecraft.world.phys.shapes.VoxelShape;
import org.jetbrains.annotations.Nullable;

/**
 * The Vaguelette of the blue snapper: water running in a straight line along the ground, from the snapper to where its
 * target stood, then bursting up there in a T, like the zone of the spell in Dofus: the cell of the target and the ones
 * on its sides, across the line. The players in it when it bursts take Water damage, lose a movement point for a turn
 * (that they can dodge, see PointsRemoval) and are thrown up. A player seeing the water coming steps out of the way.
 * It stays where it was cast, the clients drawing the water from its tick count like the server (never saved).
 */
public class WaveletEntity extends Entity {
    private static final EntityDataAccessor<Float> YAW = SynchedEntityData.defineId(WaveletEntity.class, EntityDataSerializers.FLOAT);
    private static final EntityDataAccessor<Float> LENGTH = SynchedEntityData.defineId(WaveletEntity.class, EntityDataSerializers.FLOAT);
    private static final EntityDataAccessor<Float> END_Y = SynchedEntityData.defineId(WaveletEntity.class, EntityDataSerializers.FLOAT);

    // blocks per tick along the ground: 0.9 second to a target 8 blocks away
    public static final float SPEED = 0.45f;
    // its zone where it bursts: a cell along the line (about 2 blocks), three across it
    public static final double HALF_DEPTH = 1;
    public static final double HALF_WIDTH = 2.5;
    // hits the players with their feet up to this high above the ground: jumping doesn't avoid it
    public static final double HIT_HEIGHT = 3;
    // how far up it throws them
    private static final double THROW_UP = 0.55;
    // the clients start drawing it a tick or two after the server spawned it: the server bursts when they see it
    private static final int CLIENT_LAG_TICKS = 2;
    // it fades for this long after bursting, the water falling back
    private static final int FADE_TICKS = 20;
    public static final int WATER_COLOR = 0x3F8FE8;

    @Nullable
    private LivingEntity owner;

    public WaveletEntity(EntityType<? extends WaveletEntity> type, Level world) {
        super(type, world);
        this.noPhysics = true;
    }

    /** Water running from {@code from} to {@code to} along the ground, cast by this snapper. */
    public WaveletEntity(Level world, LivingEntity owner, Vec3 from, Vec3 to) {
        this(DofusEntityRegistry.WAVELET, world);
        this.setPos(from);
        this.owner = owner;
        Vec3 line = new Vec3(to.x - from.x, 0, to.z - from.z);
        this.entityData.set(YAW, DofusMobEntity.yawOf(line));
        this.entityData.set(LENGTH, (float) line.length());
        this.entityData.set(END_Y, (float) to.y);
    }

    @Override
    protected void defineSynchedData(SynchedEntityData.Builder builder) {
        builder.define(YAW, 0f);
        builder.define(LENGTH, 4f);
        builder.define(END_Y, 0f);
    }

    /** The horizontal direction it runs in. */
    public Vec3 direction() {
        return Vec3.directionFromRotation(0, this.entityData.get(YAW));
    }

    /** How many ticks it runs before bursting. */
    public int runTicks() {
        return Math.max(1, Mth.ceil(this.entityData.get(LENGTH) / SPEED));
    }

    /** Where its front is after this many ticks, on the ground. */
    public Vec3 front(float ticks) {
        float length = this.entityData.get(LENGTH);
        float distance = Mth.clamp(SPEED * ticks, 0, length);
        double y = Mth.lerp(length > 0 ? distance / length : 1, this.getY(), this.entityData.get(END_Y));
        Vec3 at = this.position().add(this.direction().scale(distance));
        return new Vec3(at.x, groundAt(this.level(), at.x, at.z, y), at.z);
    }

    /**
     * The height of the ground (or of the water) at x, z near y: the top of the first block to stand on, looking down
     * from a block and a half above y. The water climbs a step, not a wall.
     */
    public static double groundAt(Level world, double x, double z, double y) {
        BlockPos.MutableBlockPos pos = new BlockPos.MutableBlockPos();
        for (int blockY = Mth.floor(y + 1.5); blockY >= Mth.floor(y - 3); blockY--) {
            pos.set(Mth.floor(x), blockY, Mth.floor(z));
            FluidState fluid = world.getFluidState(pos);
            if (!fluid.isEmpty()) {
                return blockY + fluid.getHeight(world, pos);
            }
            VoxelShape shape = world.getBlockState(pos).getCollisionShape(world, pos);
            if (!shape.isEmpty()) {
                return blockY + shape.max(Direction.Axis.Y);
            }
        }
        return y;
    }

    @Override
    public void tick() {
        super.tick();
        int run = this.runTicks();
        if (this.level().isClientSide()) {
            if (this.tickCount < run) {
                this.runParticles(this.tickCount);
            } else if (this.tickCount == run) {
                this.burstParticles();
            } else if (this.tickCount < run + FADE_TICKS) {
                this.fallingWaterParticles();
            }
            return;
        }

        if (this.tickCount == run + CLIENT_LAG_TICKS) {
            this.burst((ServerLevel) this.level());
        }
        if (this.tickCount >= run + CLIENT_LAG_TICKS + FADE_TICKS) {
            this.discard();
        }
    }

    /** The water bursting up where it ends: the players in its T are hit. */
    private void burst(ServerLevel world) {
        Vec3 end = this.front(this.runTicks());
        Vec3 along = this.direction(), across = new Vec3(-along.z, 0, along.x);
        world.playSound(null, end.x, end.y, end.z, SoundEvents.PLAYER_SPLASH_HIGH_SPEED, SoundSource.HOSTILE, 1f, 1.1f);
        world.playSound(null, end.x, end.y, end.z, SoundEvents.BUBBLE_COLUMN_UPWARDS_INSIDE, SoundSource.HOSTILE, 1f, 1f);
        double reach = HALF_WIDTH + HALF_DEPTH + 1;
        AABB area = new AABB(end, end).inflate(reach, HIT_HEIGHT + 1, reach);
        for (Player player : world.getEntitiesOfClass(Player.class, area, player -> player.isAlive()
                && EntitySelector.NO_CREATIVE_OR_SPECTATOR.test(player))) {
            Vec3 offset = player.position().subtract(end);
            // the box of the player touching the T
            double margin = player.getBbWidth() / 2;
            if (Math.abs(offset.dot(along)) <= HALF_DEPTH + margin && Math.abs(offset.dot(across)) <= HALF_WIDTH + margin
                    && offset.y > -1 && offset.y < HIT_HEIGHT) {
                this.hit(world, player);
            }
        }
    }

    private void hit(ServerLevel world, Player player) {
        Spell spell = Spell.BLUE_SNAPPER_WAVELET;
        DamageSource source = this.owner != null ? this.damageSources().mobAttack(this.owner) : this.damageSources().generic();
        // the damage knocks it back away from the snapper: the water throws it up instead, where it stands
        Vec3 motion = player.getDeltaMovement();
        SpellDamage.cast(this.owner, player, spell, source);
        Spell.Removal removal = spell.removal();
        if (removal != null) {
            PointsRemoval.takeOff(player, removal, removal.amount(), removal.amount(), this.owner);
        }
        double strength = 1 - Mth.clamp(player.getAttributeValue(Attributes.KNOCKBACK_RESISTANCE), 0, 1);
        player.setDeltaMovement(motion.x * 0.5, Math.max(motion.y, THROW_UP * strength), motion.z * 0.5);
        player.needsSync = true;
        if (this.owner instanceof DofusMobEntity mob && mob.isAlive() && player instanceof ServerPlayer serverPlayer) {
            Fights.engage(mob, serverPlayer);
        }
    }

    // --- what the clients see -------------------------------------------------------------------------------------

    /** Client side: the water running, its front splashing, a trail behind it. */
    private void runParticles(int ticks) {
        Level world = this.level();
        Vec3 front = this.front(ticks);
        Vec3 along = this.direction();
        DustParticleOptions water = new DustParticleOptions(WATER_COLOR, 1.2f);
        for (int k = 0; k < 4; k++) {
            world.addParticle(ParticleTypes.SPLASH, front.x + (this.random.nextDouble() - 0.5) * 0.6, front.y + 0.1,
                    front.z + (this.random.nextDouble() - 0.5) * 0.6, along.x * 0.1, 0, along.z * 0.1);
        }
        world.addParticle(water, front.x, front.y + 0.15, front.z, 0, 0, 0);
        world.addParticle(ParticleTypes.BUBBLE_POP, front.x, front.y + 0.2, front.z, along.x * 0.05, 0.02, along.z * 0.05);
        world.addParticle(ParticleTypes.FISHING, front.x, front.y + 0.05, front.z, along.x * 0.1, 0, along.z * 0.1);
        // the stream behind it
        for (int k = 0; k < 2; k++) {
            Vec3 back = this.front(ticks * this.random.nextFloat());
            world.addParticle(k == 0 ? ParticleTypes.SPLASH : water, back.x, back.y + 0.1, back.z, 0, 0, 0);
        }
    }

    /** Client side: the water bursting up in its T, the middle the highest. */
    private void burstParticles() {
        Level world = this.level();
        Vec3 end = this.front(this.runTicks());
        Vec3 along = this.direction(), across = new Vec3(-along.z, 0, along.x);
        world.addParticle(new GeyserParticleOptions(ParticleTypes.GEYSER_PLUME, 1), end.x, end.y, end.z, 0, 0, 0);
        DustParticleOptions water = new DustParticleOptions(WATER_COLOR, 1.6f);
        for (int k = 0; k < 80; k++) {
            double side = (this.random.nextDouble() * 2 - 1) * HALF_WIDTH;
            double depth = (this.random.nextDouble() * 2 - 1) * HALF_DEPTH;
            double x = end.x + across.x * side + along.x * depth, z = end.z + across.z * side + along.z * depth;
            double up = this.random.nextDouble() * (Math.abs(side) < 1 ? 2.5 : 1.5);
            world.addParticle(k % 3 == 0 ? water : ParticleTypes.SPLASH, x, end.y + up, z, 0, 0, 0);
            if (k % 4 == 0) {
                world.addParticle(ParticleTypes.CLOUD, x, end.y + 0.2, z, 0, 0.15 + this.random.nextDouble() * 0.2, 0);
            }
        }
        // smaller spouts on the cells on its sides
        for (int side = -1; side <= 1; side += 2) {
            Vec3 cell = end.add(across.scale(side * (HALF_WIDTH - 0.8)));
            for (int k = 0; k < 4; k++) {
                world.addParticle(ParticleTypes.CLOUD, cell.x, end.y + 0.3, cell.z, (this.random.nextDouble() - 0.5) * 0.05,
                        0.2 + this.random.nextDouble() * 0.15, (this.random.nextDouble() - 0.5) * 0.05);
            }
        }
    }

    /** Client side: the water falling back on its T. */
    private void fallingWaterParticles() {
        Vec3 end = this.front(this.runTicks());
        Vec3 along = this.direction(), across = new Vec3(-along.z, 0, along.x);
        for (int k = 0; k < 6; k++) {
            double side = (this.random.nextDouble() * 2 - 1) * HALF_WIDTH;
            double depth = (this.random.nextDouble() * 2 - 1) * HALF_DEPTH;
            this.level().addParticle(ParticleTypes.FALLING_WATER, end.x + across.x * side + along.x * depth,
                    end.y + 1 + this.random.nextDouble() * 2, end.z + across.z * side + along.z * depth, 0, 0, 0);
        }
    }

    @Override
    public boolean hurtServer(ServerLevel world, DamageSource source, float amount) {
        return false;
    }

    @Override
    protected void readAdditionalSaveData(ValueInput view) {
        // never saved, see DofusEntityRegistry
    }

    @Override
    protected void addAdditionalSaveData(ValueOutput view) {
    }
}
