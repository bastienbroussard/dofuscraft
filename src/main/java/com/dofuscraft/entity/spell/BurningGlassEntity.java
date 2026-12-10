package com.dofuscraft.entity.spell;

import com.dofuscraft.DofusCraft;
import com.dofuscraft.entity.KickroachEntity;
import com.dofuscraft.entity.VilinsektEntity;
import com.dofuscraft.particle.ParticleScale;
import com.dofuscraft.registry.DofusEntityRegistry;
import com.dofuscraft.spell.BeamClip;
import com.geckolib.animation.RawAnimation;
import net.minecraft.core.BlockPos;
import net.minecraft.core.particles.DustParticleOptions;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.core.registries.Registries;
import net.minecraft.network.syncher.EntityDataAccessor;
import net.minecraft.network.syncher.EntityDataSerializers;
import net.minecraft.network.syncher.SynchedEntityData;
import net.minecraft.resources.Identifier;
import net.minecraft.resources.ResourceKey;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.util.Mth;
import net.minecraft.world.damagesource.DamageType;
import net.minecraft.world.entity.EntitySelector;
import net.minecraft.world.entity.EntitySpawnReason;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.HitResult;
import net.minecraft.world.phys.Vec3;
import org.jetbrains.annotations.Nullable;

/**
 * The ring of the Kankreblath thrown in the air over its target, its diamond under it: a burning glass (Effet Loupe,
 * see KickroachEntity). The light of the sun comes down on it, and it gathers it into a spot following its target
 * exactly, as fast as he goes, which grows for 5 seconds, then bursts into flames: burning him, unless something over
 * his head stops the light, a shelter he went under, which takes the flames instead. Then the ring flies back.
 * <p>
 * Where it is, over its target, is worked out on each side from where he is there: it never lags behind him on his own
 * screen. Its light, down to the ground or the top of a shelter, is drawn by SunbeamRenderer, and dazzles its target
 * (SunGlare). Never saved.
 */
public class BurningGlassEntity extends SpellFxEntity implements ParticleScale.Sized {
    public static final ResourceKey<DamageType> DAMAGE =
            ResourceKey.create(Registries.DAMAGE_TYPE, Identifier.fromNamespaceAndPath(DofusCraft.MOD_ID, "burning_glass"));
    private static final RawAnimation TURN = RawAnimation.begin().thenLoop("animation.model.play");
    private static final float SCALE = VilinsektEntity.SCALE;

    // flies to its target, gathers the light, stays there a little as it has burst into flames, flies back, in ticks
    private static final int ARRIVE_TICKS = 16;
    private static final int FOCUS_TICKS = 100;
    private static final int AFTERGLOW_TICKS = 10;
    private static final int RETURN_TICKS = 14;
    private static final int BURST_TICK = ARRIVE_TICKS + FOCUS_TICKS;
    // from then on the spot is about to burst: it smokes, and reddens
    private static final int WARNING_TICKS = 30;
    // how high over the ground of its target it floats, in blocks, above what is there if that is higher: never closer
    // to the ceiling, nor lower over his feet than that
    private static final double HOVER = 1.6;
    private static final double UNDER_CEILING = 0.42;
    private static final double LOWEST = 0.75;
    private static final double RISE = 0.25;
    private static final double MAX_HOVER = 4;
    // how far down its light goes at most
    private static final double DEPTH = 6;
    /** The radius of the spot of light as it starts and as it bursts into flames, in blocks. */
    private static final float SPOT_START = 0.02f;
    public static final float SPOT_END = 0.11f;

    private static final EntityDataAccessor<Integer> CASTER = SynchedEntityData.defineId(BurningGlassEntity.class, EntityDataSerializers.INT);
    private static final EntityDataAccessor<Integer> TARGET = SynchedEntityData.defineId(BurningGlassEntity.class, EntityDataSerializers.INT);
    private static final EntityDataAccessor<Boolean> RETURNING = SynchedEntityData.defineId(BurningGlassEntity.class, EntityDataSerializers.BOOLEAN);

    @Nullable
    private Vec3 thrownFrom;
    @Nullable
    private Vec3 returnsFrom;
    private int returnTick;
    // how high it floats over its target now, going up and down little by little
    private double hover = Double.NaN;

    public BurningGlassEntity(EntityType<?> type, Level level) {
        // ended by itself, long before
        super(type, level, 2 * (BURST_TICK + AFTERGLOW_TICKS + RETURN_TICKS));
    }

    /** Thrown by the Kankreblath from over its head, to float over this player. */
    @Nullable
    public static BurningGlassEntity throwOver(ServerLevel level, KickroachEntity caster, LivingEntity target) {
        BurningGlassEntity glass = DofusEntityRegistry.BURNING_GLASS.create(level, EntitySpawnReason.TRIGGERED);
        if (glass == null) {
            return null;
        }
        glass.entityData.set(CASTER, caster.getId());
        glass.entityData.set(TARGET, target.getId());
        glass.setSize(SCALE * KickroachEntity.SIZE);
        glass.setPos(caster.ringInTheAir());
        level.addFreshEntity(glass);
        return glass;
    }

    @Override
    protected void defineSynchedData(SynchedEntityData.Builder builder) {
        super.defineSynchedData(builder);
        builder.define(CASTER, -1);
        builder.define(TARGET, -1);
        builder.define(RETURNING, false);
    }

    /** Its particles at the size of the one who threw it. */
    @Override
    public float getScale() {
        return SCALE;
    }

    @Nullable
    private KickroachEntity caster() {
        return this.level().getEntity(this.entityData.get(CASTER)) instanceof KickroachEntity caster && caster.isAlive() ? caster : null;
    }

    /** The one it follows, null once gone. */
    @Nullable
    public LivingEntity target() {
        return this.level().getEntity(this.entityData.get(TARGET)) instanceof LivingEntity target && this.stillThere(target) ? target : null;
    }

    /** Whether it gathers the light now, over its target. */
    public boolean isFocusing() {
        return !this.entityData.get(RETURNING) && this.tickCount >= ARRIVE_TICKS && this.tickCount < BURST_TICK;
    }

    /** How far it has gathered the light, from 0 to 1 when it bursts into flames. */
    public float focus(float partialTick) {
        return Mth.clamp((this.tickCount + partialTick - ARRIVE_TICKS) / FOCUS_TICKS, 0, 1);
    }

    /** How long ago the light burst into flames, in ticks; less than 0 before. */
    public float burst(float partialTick) {
        return this.tickCount + partialTick - BURST_TICK;
    }

    /** How bright its light is, from 0 to 1: coming as it gets over its target, gone as it leaves him. */
    public float light(float partialTick) {
        if (this.entityData.get(RETURNING)) {
            return 0;
        }
        return Mth.clamp((this.tickCount + partialTick - ARRIVE_TICKS + 4) / 12, 0, 1)
                * (1 - Mth.clamp(this.burst(partialTick) / AFTERGLOW_TICKS, 0, 1));
    }

    /** The radius of the spot of its light, in blocks. */
    public float spotRadius(float partialTick) {
        return Mth.lerp(this.focus(partialTick), SPOT_START, SPOT_END);
    }

    /** Where its light coming down from a point stops: the ground, or the top of what is over it. */
    public static Vec3 lightStop(Level level, Vec3 from) {
        return BeamClip.between(level, from, from.add(0, -DEPTH, 0)).getLocation();
    }

    /** Whether its light reaches this creature, nothing over its head. */
    public boolean reaches(LivingEntity creature) {
        Vec3 head = new Vec3(creature.getX(), creature.getY() + creature.getBbHeight(), creature.getZ());
        Vec3 from = new Vec3(head.x, Math.max(this.getY(), head.y + 0.05), head.z);
        return BeamClip.between(this.level(), from, head).getType() == HitResult.Type.MISS;
    }

    @Override
    public void tick() {
        super.tick();
        if (this.thrownFrom == null) {
            this.thrownFrom = this.position();
        }
        KickroachEntity caster = this.caster();
        LivingEntity target = this.target();
        if (this.level() instanceof ServerLevel world) {
            if (caster == null) {
                world.sendParticles(ParticleTypes.POOF, this.getX(), this.getY(), this.getZ(), 6, 0.05, 0.05, 0.05, 0.02);
                this.discard();
                return;
            }
            if (!this.entityData.get(RETURNING)) {
                if (target == null || this.tickCount >= BURST_TICK + AFTERGLOW_TICKS) {
                    this.entityData.set(RETURNING, true);
                } else if (this.tickCount == BURST_TICK) {
                    this.burstIntoFlames(world, caster, target);
                } else if (this.isFocusing()) {
                    this.sizzle(world, target);
                }
            }
        }
        this.move(caster, target);
        if (this.level().isClientSide() && this.isFocusing()) {
            this.glitter();
        }
    }

    /** Over its target, flying to him or back to the one who threw it. */
    private void move(@Nullable KickroachEntity caster, @Nullable LivingEntity target) {
        if (this.entityData.get(RETURNING)) {
            if (this.returnsFrom == null) {
                this.returnsFrom = this.position();
                this.returnTick = this.tickCount;
            }
            float back = Mth.clamp((this.tickCount - this.returnTick) / (float) RETURN_TICKS, 0, 1);
            if (caster != null) {
                this.setPos(this.returnsFrom.lerp(caster.ringInTheAir(), Mth.smoothstep(back)));
            }
            if (back >= 1 && !this.level().isClientSide()) {
                this.discard();
            }
            return;
        }
        if (target == null) {
            return;
        }
        double wanted = this.hoverOver(target);
        this.hover = Double.isNaN(this.hover) ? wanted : Mth.lerp(0.3, this.hover, wanted);
        Vec3 over = new Vec3(target.getX(), this.hover, target.getZ());
        float there = Mth.clamp(this.tickCount / (float) ARRIVE_TICKS, 0, 1);
        this.setPos(there < 1 && this.thrownFrom != null ? this.thrownFrom.lerp(over, Mth.smoothstep(there)) : over);
    }

    // how high it floats over its target: over the furniture he is under too, under the ceiling
    private double hoverOver(LivingEntity target) {
        double feet = target.getY();
        double y = feet + HOVER;
        while (y < feet + MAX_HOVER && this.isInside(new Vec3(target.getX(), y, target.getZ()))) {
            y += RISE;
        }
        if (y >= feet + MAX_HOVER) {
            // the ceiling is lower than that: under it
            y = feet + HOVER;
        }
        Vec3 from = new Vec3(target.getX(), y, target.getZ());
        double ceiling = BeamClip.between(this.level(), from, from.add(0, UNDER_CEILING, 0)).getLocation().y;
        return Math.max(feet + LOWEST, ceiling - UNDER_CEILING);
    }

    // whether something is there, the invisible walls of the dungeons aside, which the light goes through
    private boolean isInside(Vec3 point) {
        double half = 0.08;
        AABB around = AABB.ofSize(point, 2 * half, 2 * half, 2 * half);
        return BlockPos.betweenClosedStream(around).anyMatch(pos -> {
            BlockState state = this.level().getBlockState(pos);
            return !state.is(Blocks.BARRIER) && state.getCollisionShape(this.level(), pos).toAabbs().stream()
                    .anyMatch(box -> box.move(pos).intersects(around));
        });
    }

    /** The light hums higher and higher, then what it is on starts to burn. */
    private void sizzle(ServerLevel world, LivingEntity target) {
        int left = BURST_TICK - this.tickCount;
        float focus = this.focus(0);
        if (this.tickCount % 16 == ARRIVE_TICKS % 16) {
            world.playSound(null, target.getX(), target.getY(), target.getZ(), SoundEvents.BEACON_AMBIENT, SoundSource.HOSTILE,
                    0.35f + 0.45f * focus, 1.1f + 0.9f * focus);
        }
        if (left == WARNING_TICKS) {
            world.playSound(null, target.getX(), target.getY(), target.getZ(), SoundEvents.LAVA_EXTINGUISH, SoundSource.HOSTILE, 0.35f, 1.7f);
        }
        if (left <= WARNING_TICKS && left % 6 == 0) {
            world.playSound(null, target.getX(), target.getY(), target.getZ(), SoundEvents.CAMPFIRE_CRACKLE, SoundSource.HOSTILE,
                    1f, 1.4f + 0.6f * (1 - left / (float) WARNING_TICKS));
        }
    }

    // on the clients: motes of dust drifting in the light, and what it is on smoking, then burning
    private void glitter() {
        Level level = this.level();
        Vec3 at = this.position();
        Vec3 stop = lightStop(level, at);
        float focus = this.focus(0);
        float radius = this.spotRadius(0);
        if (this.random.nextInt(3) == 0) {
            double height = this.random.nextDouble();
            double around = this.random.nextDouble() * Math.PI * 2;
            double spread = Mth.lerp(height, radius, 0.1) * Math.sqrt(this.random.nextDouble());
            level.addParticle(new DustParticleOptions(0xFFF2B8, 0.6f), at.x + Math.cos(around) * spread,
                    Mth.lerp(height, stop.y, at.y), at.z + Math.sin(around) * spread, 0, -0.01, 0);
        }
        int left = BURST_TICK - this.tickCount;
        if (left <= 2 * WARNING_TICKS && this.random.nextFloat() < focus) {
            double around = this.random.nextDouble() * Math.PI * 2;
            double spread = radius * Math.sqrt(this.random.nextDouble());
            level.addParticle(left <= WARNING_TICKS && this.random.nextInt(3) == 0 ? ParticleTypes.SMALL_FLAME : ParticleTypes.SMOKE,
                    stop.x + Math.cos(around) * spread, stop.y + 0.005, stop.z + Math.sin(around) * spread, 0, 0.02, 0);
        }
    }

    /**
     * The spot bursts into flames where its light stops: on the ground, burning its target and the players standing in
     * it; or on top of what he is under, sparing him.
     */
    private void burstIntoFlames(ServerLevel world, KickroachEntity caster, LivingEntity target) {
        Vec3 stop = lightStop(world, this.position());
        for (Player player : world.getEntitiesOfClass(Player.class, new AABB(stop, stop).inflate(SPOT_END * 2, 2, SPOT_END * 2),
                player -> player.isAlive() && EntitySelector.NO_CREATIVE_OR_SPECTATOR.test(player))) {
            double distance = Math.hypot(player.getX() - stop.x, player.getZ() - stop.z);
            if ((player == target || distance <= SPOT_END + player.getBbWidth() / 2) && this.reaches(player)) {
                caster.burnInTheSun(player);
            }
        }
        double wide = SPOT_END / 2;
        world.sendParticles(ParticleTypes.FLAME, stop.x, stop.y + 0.02, stop.z, 60, wide, 0.02, wide, 0.09);
        world.sendParticles(ParticleTypes.FLAME, stop.x, stop.y + 0.12, stop.z, 30, wide / 2, 0.1, wide / 2, 0.03);
        world.sendParticles(ParticleTypes.LAVA, stop.x, stop.y + 0.02, stop.z, 3, wide, 0, wide, 0);
        // little smoke, right on the eyes of its target
        world.sendParticles(ParticleTypes.SMOKE, stop.x, stop.y + 0.02, stop.z, 8, wide, 0.02, wide, 0.02);
        world.playSound(null, stop.x, stop.y, stop.z, SoundEvents.FIRECHARGE_USE, SoundSource.HOSTILE, 1.2f, 0.8f);
        world.playSound(null, stop.x, stop.y, stop.z, SoundEvents.FIRE_AMBIENT, SoundSource.HOSTILE, 1.2f, 1.2f);
    }

    @Override
    protected RawAnimation animation() {
        return TURN;
    }
}
