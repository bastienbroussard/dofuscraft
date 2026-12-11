package com.dofuscraft.entity;

import com.dofuscraft.Characteristic;
import com.dofuscraft.entity.ai.brain.behavior.CastAtTargetBehavior;
import com.dofuscraft.entity.spell.UndergroundSpellFxEntity;
import com.dofuscraft.entity.spell.ZoneMarkEntity;
import com.dofuscraft.fight.Fights;
import com.dofuscraft.registry.DofusSoundEventRegistry;
import com.dofuscraft.spell.Spell;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.entity.EntitySpawnReason;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.attributes.AttributeSupplier;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.ClipContext;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.HitResult;
import net.minecraft.world.phys.Vec3;
import org.jetbrains.annotations.Nullable;

import java.util.List;
import java.util.function.BiConsumer;

/**
 * The mobs of the Souterrains d'Astrub (the sick tofu, the sick arachnee, the arachnausea, the arachmutated, level 11 to
 * 15) and of the Égouts d'Astrub (the rats of StrubianRatEntity, the sewer arachnee, level 22 to 30) of Dofus 3, and what
 * they summon. Peaceful like every mob, they fight the players who attack them or one of their zone. They use the brain
 * of the plants of the fields (FieldPlantEntity); their animations are made by tools/models/&lt;id&gt;.py (arachnees.py for
 * the spiders), each with the moment its spell goes off (RELEASES), and the effects of their spells by
 * undergrounds_spell_fx.py and sewers_spell_fx.py (see UndergroundSpellFxEntity). The mobs of Incarnam too
 * (IncarnamMobEntity). The spells striking a zone show it on the ground first (see ZoneMarkEntity).
 */
public abstract class UndergroundMobEntity extends FieldPlantEntity {
    // how far down the ground is looked for under a spot
    private static final double GROUND_DEPTH = 4;

    // summoned by this mob: it dies with it
    @Nullable
    private LivingEntity summoner;
    // where it throws itself, and in how many ticks it gets there
    @Nullable
    private Vec3 leapSpot;
    private int leapTicks;

    protected UndergroundMobEntity(EntityType<? extends UndergroundMobEntity> entityType, Level world) {
        super(entityType, world);
    }

    /** Their grades, movement points and dodge (Fuite). */
    protected static AttributeSupplier.Builder createUndergroundAttributes(List<MobGrade> grades, int movementPoints, int dodge) {
        return createPlantAttributes(grades, movementPoints).add(Characteristic.DODGE.getAttribute(), dodge);
    }

    /**
     * A spell with the animation of this trigger, see {@link #castAt}: its voice with its sound, {@code start} as it
     * starts (what shows where it will strike), {@code release} as it goes off. Both only with a target.
     */
    protected static <T extends UndergroundMobEntity> CastAtTargetBehavior cast(String trigger, int ticks, int releaseTick, Spell spell,
                                                                                int cooldown, SoundEvent sound, @Nullable SoundEvent voice,
                                                                                BiConsumer<T, LivingEntity> start,
                                                                                BiConsumer<T, LivingEntity> release) {
        CastAtTargetBehavior cast = castAt(ticks, releaseTick, spell, trigger, cooldown, sound, release);
        cast.onStart(entity -> {
            if (voice != null) {
                playSound(entity, voice, 0.8f, 1f);
            }
            LivingEntity target = entity.getValidAttackTarget();
            if (target != null) {
                @SuppressWarnings("unchecked")
                T mob = (T) entity;
                start.accept(mob, target);
            }
        });
        return cast;
    }

    /** Does this in that many ticks, if it is still alive then. */
    protected void later(int ticks, Runnable action) {
        this.setDelayedEvent(ticks, () -> {
            if (this.isAlive()) {
                action.run();
            }
        });
    }

    // --- its spells -------------------------------------------------------------------------------------------------

    /** Plays the effect of one of its spells there, turned the way it faces. */
    protected void playEffect(EntityType<UndergroundSpellFxEntity> effect, Vec3 at) {
        this.playEffect(effect, at, this.getYRot());
    }

    protected void playEffect(EntityType<UndergroundSpellFxEntity> effect, Vec3 at, float yaw) {
        this.playEffect(effect, at, yaw, 1);
    }

    /** The same, that many times its size: the zone of the spell next to the one it was made for. */
    protected void playEffect(EntityType<UndergroundSpellFxEntity> effect, Vec3 at, float yaw, double size) {
        ServerLevel world = this.serverLevel();
        if (world != null) {
            UndergroundSpellFxEntity.play(world, effect, at, yaw, (float) size);
        }
    }

    /** Plays the effect of one of its spells on this creature, at the middle of its body, the way the blow comes. */
    protected void playEffectOn(EntityType<UndergroundSpellFxEntity> effect, LivingEntity creature) {
        this.playEffect(effect, creature.position().add(0, creature.getBbHeight() * 0.5, 0), yawTowards(this.position(), creature.position()));
    }

    /** A sound of one of its spells, where it strikes. */
    protected void playSoundAt(Vec3 at, SoundEvent sound, float volume, float pitch) {
        this.level().playSound(null, at.x, at.y, at.z, sound, SoundSource.HOSTILE, volume, pitch * (0.95f + this.random.nextFloat() * 0.1f));
    }

    /** Shows on the ground the zone one of its spells strikes in that many ticks. */
    protected void markZone(Vec3 center, double radius, int ticks) {
        ServerLevel world = this.serverLevel();
        if (world != null) {
            ZoneMarkEntity.mark(world, center, radius, ticks, this);
        }
    }

    /** The ground under a spot, a few blocks down at most: the spot itself over a hole. */
    protected Vec3 onGround(Vec3 spot) {
        Vec3 from = spot.add(0, 0.5, 0);
        HitResult ground = this.level().clip(new ClipContext(from, spot.add(0, -GROUND_DEPTH, 0), ClipContext.Block.COLLIDER, ClipContext.Fluid.NONE, this));
        return ground.getType() != HitResult.Type.MISS ? ground.getLocation() : spot;
    }

    /** Where this creature stands now, on its ground, or on the way to it if it is farther than this. */
    protected Vec3 spotOf(LivingEntity target, double reach) {
        Vec3 toward = target.position().subtract(this.position()).multiply(1, 0, 1);
        double distance = toward.length();
        Vec3 spot = distance > reach ? new Vec3(this.getX(), target.getY(), this.getZ()).add(toward.scale(reach / distance)) : target.position();
        return this.onGround(spot);
    }

    /** The players in the line in front of it, this far from its middle and this far each side. */
    protected List<Player> playersAhead(double reach, double halfWidth) {
        Vec3 facing = Vec3.directionFromRotation(0, this.getYRot());
        return this.playersAround(this.position(), reach).stream().filter(player -> {
            Vec3 toward = player.position().subtract(this.position()).multiply(1, 0, 1);
            double half = player.getBbWidth() / 2;
            return toward.dot(facing) > -half && Math.abs(toward.x * facing.z - toward.z * facing.x) <= halfWidth + half;
        }).toList();
    }

    /** Throws itself to this spot, there in that many ticks unless something stops it: its animation does the leap. */
    protected void leap(Vec3 spot, int ticks) {
        this.leapSpot = spot;
        this.leapTicks = ticks;
    }

    /** Lobs one of its projectiles from there, to land there that many ticks later (see landed). */
    protected void lob(EntityType<UndergroundProjectileEntity> type, Vec3 from, Vec3 to, int ticks) {
        UndergroundProjectileEntity projectile = type.create(this.level(), EntitySpawnReason.TRIGGERED);
        if (projectile != null) {
            projectile.lob(this, from, to, ticks);
        }
    }

    /** Throws one of its projectiles straight from there at this spot, that many blocks per tick; null if it can't. */
    @Nullable
    protected <T extends UndergroundProjectileEntity> T shoot(EntityType<T> type, Vec3 from, Vec3 to, double speed) {
        T projectile = type.create(this.level(), EntitySpawnReason.TRIGGERED);
        if (projectile != null) {
            projectile.shoot(this, from, to, speed);
        }
        return projectile;
    }

    /**
     * What it threw landed there, on this player if it hit one (null on a block): called by the projectile, on the
     * server.
     */
    protected void landed(UndergroundProjectileEntity projectile, Vec3 at, @Nullable Player struck) {
    }

    // --- its summons ------------------------------------------------------------------------------------------------

    /** Summons a mob there (at its feet where it doesn't fit), of its grade, in its fight: it dies with it. */
    @Nullable
    protected <T extends UndergroundMobEntity> T summon(EntityType<T> type, Vec3 at) {
        ServerLevel world = this.serverLevel();
        T summoned = world != null ? type.create(world, EntitySpawnReason.MOB_SUMMONED) : null;
        if (summoned == null) {
            return null;
        }
        summoned.snapTo(at.x, at.y, at.z, this.getYRot(), 0);
        if (!world.noCollision(summoned)) {
            summoned.snapTo(this.getX(), this.getY(), this.getZ(), this.getYRot(), 0);
        }
        summoned.setGrade(Math.max(1, this.getGrade()));
        ((UndergroundMobEntity) summoned).summoner = this;
        world.addFreshEntity(summoned);
        Fights.join(summoned, this);
        return summoned;
    }

    /** The mob that summoned it, null if none did. */
    @Nullable
    protected LivingEntity summoner() {
        return this.summoner;
    }

    protected boolean isSummoned() {
        return this.summoner != null;
    }

    @Override
    public void tick() {
        super.tick();
        if (!(this.level() instanceof ServerLevel world)) {
            return;
        }
        if (this.summoner != null && this.isAlive() && (!this.summoner.isAlive() || this.summoner.isRemoved())) {
            this.kill(world);
        }
        if (this.leapSpot != null) {
            Vec3 speed = Vec3.ZERO;
            if (this.leapTicks > 0 && this.isAlive()) {
                speed = this.leapSpot.subtract(this.position()).scale(1.0 / this.leapTicks--);
            } else {
                this.leapSpot = null;
            }
            this.setDeltaMovement(speed.x, this.getDeltaMovement().y, speed.z);
        }
    }

    // --- sounds ---------------------------------------------------------------------------------------------------

    @Override
    protected SoundEvent getHurtSound(DamageSource source) {
        return DofusSoundEventRegistry.FOREST_MOB_HURT;
    }

    @Override
    protected int getStepSoundGap(boolean running) {
        return 3;
    }
}
