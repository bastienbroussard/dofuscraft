package com.dofuscraft.entity;

import com.dofuscraft.block.BrambleBlock;
import com.dofuscraft.entity.ai.EntityState;
import com.dofuscraft.entity.ai.brain.behavior.BiteBehavior;
import com.dofuscraft.entity.ai.brain.behavior.CastAtTargetBehavior;
import com.dofuscraft.entity.ai.brain.behavior.ChaseBehavior;
import com.dofuscraft.entity.ai.brain.behavior.WaitBehavior;
import com.dofuscraft.registry.DofusBlockRegistry;
import com.dofuscraft.registry.DofusEffectRegistry;
import com.dofuscraft.registry.DofusSoundEventRegistry;
import com.dofuscraft.spell.ActionPoints;
import com.dofuscraft.spell.Cells;
import com.dofuscraft.spell.Spell;
import com.geckolib.animation.AnimationController;
import com.geckolib.animation.RawAnimation;
import com.mojang.datafixers.util.Pair;
import net.minecraft.core.particles.BlockParticleOption;
import net.minecraft.core.particles.DustParticleOptions;
import net.minecraft.core.particles.ParticleOptions;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.attributes.AttributeSupplier;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.phys.Vec3;
import org.jetbrains.annotations.Nullable;

import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/**
 * The Tournesol Affamé of Dofus 3 (monster 799), the boss of the Grange du Tournesol Affamé: a big sunflower with a huge
 * mouth. It bites (Goinfrage: Water damage stealing life, its damage up by 10 for 2 turns, 15 on a critical hit), and
 * its brambles, not in Dofus, burst out of the ground (see BrambleBlock): sprouting first, the warning, then bursting a
 * moment later, they stay a few seconds, their thorns pricking the players walking into them. Roncier all around its
 * target, Haie d'Épines in a line through it, Étoile de Ronces in 8 lines all around it after a charge, and Tournoiement
 * at the players at its feet: it spins, brambles and petals all around it, throwing them back. No special mechanic
 * beyond its brambles. It comes out of the ground as it appears (animation.model.spawn). Its health shows at the top of the
 * screens. Resists Neutral, Earth and Fire, weak to Water and Air; hard to take points off.
 */
public class FamishedSunflowerEntity extends FieldPlantEntity {
    private static final List<MobGrade> GRADES = List.of(
            new MobGrade(20, 3300, 550, 6, 80, 80, 80, 80, 60, 25, 25, 25, -10, -15, 1, 3),
            new MobGrade(20, 4200, 610, 6, 80, 80, 80, 80, 60, 25, 25, 25, -10, -15, 1, 3),
            new MobGrade(20, 5000, 680, 6, 80, 80, 80, 80, 60, 25, 25, 25, -10, -15, 1, 3),
            new MobGrade(20, 5900, 740, 6, 80, 80, 80, 80, 60, 25, 25, 25, -10, -15, 1, 3),
            new MobGrade(20, 6720, 810, 6, 80, 80, 80, 80, 60, 25, 25, 25, -10, -15, 1, 3));
    public static final int MOVEMENT_POINTS = 2;

    // its animations of tools/models/field_plants.py beyond attack and cast, triggered by the server
    private static final RawAnimation SUMMON_ANIM = RawAnimation.begin().thenPlay("animation.model.summon");
    private static final RawAnimation LASH_ANIM = RawAnimation.begin().thenPlay("animation.model.lash");
    private static final RawAnimation CHARGE_ANIM = RawAnimation.begin().thenPlay("animation.model.charge");
    private static final RawAnimation SPIN_ANIM = RawAnimation.begin().thenPlay("animation.model.spin");
    private static final String SUMMON_TRIGGER = "summon";
    private static final String LASH_TRIGGER = "lash";
    private static final String CHARGE_TRIGGER = "charge";
    private static final String SPIN_TRIGGER = "spin";

    private static final double CHASE_SPEED = 1;
    // Goinfrage on a target that close (between their boxes): animation.model.attack snaps its mouth shut at 0.4 s, on
    // the server 2 ticks later, on what is still within its reach in front of it then
    private static final double BITE_START_DISTANCE = 0.8;
    private static final int BITE_TICKS = 20;
    private static final int BITE_TICK = 10;
    private static final double BITE_REACH = 1.6;
    // its damage up for 2 turns after each bite
    private static final int DAMAGE_BOOST_TICKS = 2 * Spell.TURN_TICKS;
    private static final int DAMAGE_BOOST = 10;
    private static final int CRITICAL_DAMAGE_BOOST = 15;

    // its brambles stay grown that long, the ones of its star a little less (there are many)
    private static final int BRAMBLE_TICKS = 80;
    private static final int STAR_BRAMBLE_TICKS = 60;
    // Roncier, from 2 to 7 cells, every 2 turns: animation.model.summon slams its fists at 0.6 s; brambles sprout then
    // in a disc around its target, bursting a second later
    private static final double PATCH_MIN_DISTANCE = 2;
    private static final double PATCH_MAX_DISTANCE = Cells.range(7);
    private static final int PATCH_TICKS = 28;
    private static final int PATCH_RELEASE_TICK = 14;
    private static final int PATCH_COOLDOWN = 2 * Spell.TURN_TICKS;
    private static final double PATCH_RADIUS = 2.3;
    private static final int PATCH_SPROUT_TICKS = 20;
    // Haie d'Épines, from 1 to 6 cells, once a turn: animation.model.lash whips its fist down toward its target at 0.45
    // s; brambles sprout from its feet through its target and beyond, a block every 2 ticks, each bursting a while later
    private static final double HEDGE_MIN_DISTANCE = 2;
    private static final double HEDGE_MAX_DISTANCE = Cells.range(6);
    private static final int HEDGE_TICKS = 22;
    private static final int HEDGE_RELEASE_TICK = 11;
    private static final int HEDGE_COOLDOWN = Spell.TURN_TICKS;
    private static final double HEDGE_LENGTH = 9;
    private static final int HEDGE_CREEP_TICKS = 2;
    private static final int HEDGE_SPROUT_TICKS = 14;
    // Étoile de Ronces, at a target within 6 cells, every 4 turns, not in its first turn: animation.model.charge, it
    // gathers its strength while the sprouts creep out along 8 lines, a block every 2 ticks, then slams its fists at
    // 1.6 s: they all burst, from it outward, a block a tick
    private static final double STAR_MAX_DISTANCE = Cells.range(6);
    private static final int STAR_TICKS = 46;
    private static final int STAR_BURST_TICK = 34;
    private static final int STAR_COOLDOWN = 4 * Spell.TURN_TICKS;
    private static final double STAR_LENGTH = 8;
    private static final int STAR_CREEP_TICKS = 2;
    // Tournoiement, at the players at its feet, every 2 turns: animation.model.spin crouches, then spins from 0.3 s;
    // brambles sprout all around it then, bursting in the middle of its spin
    private static final double WHIRL_DISTANCE = 2.5;
    private static final int WHIRL_TICKS = 30;
    private static final int WHIRL_RELEASE_TICK = 8;
    private static final int WHIRL_COOLDOWN = 2 * Spell.TURN_TICKS;
    private static final double WHIRL_INNER_RADIUS = 1.4;
    private static final double WHIRL_OUTER_RADIUS = 3.5;
    private static final int WHIRL_SPROUT_TICKS = 8;
    private static final double WHIRL_KNOCKBACK = 0.9;
    private static final double WHIRL_KNOCKBACK_UP = 0.35;
    // its entrance (animation.model.spawn, 2.8 s): out of the ground, its petals unfolding at 0.9 s, a cry at 1.2 s,
    // two snaps of its mouth at 2 s and 2.3 s
    private static final int ENTER_TICKS = 58;
    private static final int EARTH_COLOR = 0x6B4A2B;

    public FamishedSunflowerEntity(EntityType<? extends FamishedSunflowerEntity> entityType, Level world) {
        super(entityType, world);
        this.mouthDistance = 0.8;
        this.mouthHeight = 1.5;
    }

    public static AttributeSupplier.Builder createAttributes() {
        return createPlantAttributes(GRADES, MOVEMENT_POINTS);
    }

    @Override
    protected List<MobGrade> getGrades() {
        return GRADES;
    }

    @Override
    public boolean isBoss() {
        return true;
    }

    @Override
    protected EntityState spawnState() {
        return EntityState.ENTERING;
    }

    @Override
    protected void initBrain() {
        BiteBehavior piggery = strike(BITE_TICKS, BITE_TICK, Spell.FAMISHED_SUNFLOWER_PIGGERY, BITE_REACH,
                DofusSoundEventRegistry.FAMISHED_SUNFLOWER_PIGGERY, DofusSoundEventRegistry.FAMISHED_SUNFLOWER_PIGGERY_VOICE,
                (entity, target, hit) -> ((FamishedSunflowerEntity) entity).gorge(hit.damage(), hit.critical()));
        CastAtTargetBehavior patch = castAt(PATCH_TICKS, PATCH_RELEASE_TICK, Spell.FAMISHED_SUNFLOWER_BRAMBLE_PATCH, SUMMON_TRIGGER,
                PATCH_COOLDOWN, null, (FamishedSunflowerEntity sunflower, LivingEntity target) -> sunflower.bramblePatch(target.position()));
        patch.onStart(entity -> entity.setDelayedEvent(7, () ->
                playSound(entity, DofusSoundEventRegistry.FAMISHED_SUNFLOWER_PIGGERY_VOICE, 1f, 0.8f)));
        CastAtTargetBehavior hedge = castAt(HEDGE_TICKS, HEDGE_RELEASE_TICK, Spell.FAMISHED_SUNFLOWER_THORN_HEDGE, LASH_TRIGGER,
                HEDGE_COOLDOWN, SoundEvents.PLAYER_ATTACK_SWEEP, (FamishedSunflowerEntity sunflower, LivingEntity target) -> sunflower.thornHedge(target));
        CastAtTargetBehavior star = castAt(STAR_TICKS, STAR_BURST_TICK, Spell.FAMISHED_SUNFLOWER_BRAMBLE_STAR, CHARGE_TRIGGER,
                STAR_COOLDOWN, null, (FamishedSunflowerEntity sunflower, LivingEntity target) -> sunflower.starBurst());
        star.onStart(entity -> ((FamishedSunflowerEntity) entity).brambleStar());
        CastAtTargetBehavior whirl = castAt(WHIRL_TICKS, WHIRL_RELEASE_TICK, Spell.FAMISHED_SUNFLOWER_WHIRL, SPIN_TRIGGER,
                WHIRL_COOLDOWN, SoundEvents.BREEZE_WHIRL, (FamishedSunflowerEntity sunflower, LivingEntity target) -> sunflower.whirl());
        this.brain.setBehaviors(
                lookForTarget(),
                Pair.of(EntityState.ENTERING, new WaitBehavior(ENTER_TICKS)
                        .onStart(entity -> ((FamishedSunflowerEntity) entity).enter())
                        .onStop(entity -> {
                            // its star not in its first turn
                            ((FamishedSunflowerEntity) entity).cooldown(Spell.FAMISHED_SUNFLOWER_BRAMBLE_STAR, Spell.TURN_TICKS);
                            backToTarget(entity);
                        })),
                Pair.of(EntityState.APPROACHING, new ChaseBehavior()
                        .speed(CHASE_SPEED)
                        .reach(BITE_START_DISTANCE)
                        .until((entity, target) -> choose(entity, target) != null)
                        .onStop(entity -> act(entity, FamishedSunflowerEntity::choose))),
                Pair.of(EntityState.ATTACKING, piggery),
                Pair.of(EntityState.CASTING, patch),
                Pair.of(EntityState.STOMPING, hedge),
                Pair.of(EntityState.PREPARING_CHARGE, star),
                Pair.of(EntityState.SPINNING, whirl)
        );
    }

    /**
     * Its spin first when players are at its feet; then its star when ready; its bite once close to its target; else
     * its brambles at it from afar, the disc, then the line.
     */
    @Nullable
    private static EntityState choose(DofusMobEntity entity, LivingEntity target) {
        FamishedSunflowerEntity sunflower = (FamishedSunflowerEntity) entity;
        if (isCastReady(entity, Spell.FAMISHED_SUNFLOWER_WHIRL)
                && !sunflower.playersAround(entity.position(), WHIRL_DISTANCE + entity.getBbWidth() / 2).isEmpty()) {
            return EntityState.SPINNING;
        }
        if (isCastReady(entity, Spell.FAMISHED_SUNFLOWER_BRAMBLE_STAR) && entity.distanceTo(target) <= STAR_MAX_DISTANCE) {
            return EntityState.PREPARING_CHARGE;
        }
        if (ChaseBehavior.gap(entity, target) <= BITE_START_DISTANCE
                && ActionPoints.canAfford(entity, Spell.FAMISHED_SUNFLOWER_PIGGERY.actionPoints())) {
            return EntityState.ATTACKING;
        }
        if (isCastReady(entity, Spell.FAMISHED_SUNFLOWER_BRAMBLE_PATCH)
                && canCastAt(entity, target, PATCH_MIN_DISTANCE, PATCH_MAX_DISTANCE)) {
            return EntityState.CASTING;
        }
        if (isCastReady(entity, Spell.FAMISHED_SUNFLOWER_THORN_HEDGE)
                && canCastAt(entity, target, HEDGE_MIN_DISTANCE, HEDGE_MAX_DISTANCE)) {
            return EntityState.STOMPING;
        }
        return null;
    }

    /** Goinfrage: healed by half of the life it took (a life steal of Dofus), its damage up for 2 turns. */
    private void gorge(int damage, boolean critical) {
        ServerLevel world = this.serverLevel();
        if (world == null) {
            return;
        }
        if (damage > 0) {
            this.heal(damage / 2f);
            world.sendParticles(ParticleTypes.HEART, this.getX(), this.getY() + this.getBbHeight() + 0.3, this.getZ(), 3, 0.4, 0.1, 0.4, 0);
        }
        this.addEffect(new MobEffectInstance(DofusEffectRegistry.DAMAGE_BOOST, DAMAGE_BOOST_TICKS,
                (critical ? CRITICAL_DAMAGE_BOOST : DAMAGE_BOOST) - 1), this);
    }

    // --- its brambles ---------------------------------------------------------------------------------------------

    private BrambleBlock.Sowing sowing(Spell spell, int grownTicks) {
        return new BrambleBlock.Sowing(this, spell, Spell.FAMISHED_SUNFLOWER_THORNS, grownTicks);
    }

    /** Roncier: brambles sprout in a disc all around where its target stands, and burst a second later. */
    private void bramblePatch(Vec3 at) {
        ServerLevel world = this.serverLevel();
        if (world == null) {
            return;
        }
        BrambleBlock.Sowing sowing = this.sowing(Spell.FAMISHED_SUNFLOWER_BRAMBLE_PATCH, BRAMBLE_TICKS);
        int reach = (int) Math.ceil(PATCH_RADIUS);
        for (int dx = -reach; dx <= reach; dx++) {
            for (int dz = -reach; dz <= reach; dz++) {
                double x = Math.floor(at.x) + dx + 0.5;
                double z = Math.floor(at.z) + dz + 0.5;
                if (Math.hypot(x - at.x, z - at.z) <= PATCH_RADIUS) {
                    DofusBlockRegistry.BRAMBLES.sow(world, x, at.y, z, sowing, PATCH_SPROUT_TICKS);
                }
            }
        }
        world.playSound(null, at.x, at.y, at.z, SoundEvents.ROOTED_DIRT_BREAK, SoundSource.HOSTILE, 1f, 0.6f);
        world.sendParticles(new DustParticleOptions(EARTH_COLOR, 1.2f), at.x, at.y + 0.1, at.z, 30, PATCH_RADIUS / 2, 0.02,
                PATCH_RADIUS / 2, 0);
    }

    /** Haie d'Épines: brambles sprout from its feet toward its target, through it and beyond. */
    private void thornHedge(LivingEntity target) {
        ServerLevel world = this.serverLevel();
        if (world == null) {
            return;
        }
        Vec3 direction = new Vec3(target.getX() - this.getX(), 0, target.getZ() - this.getZ());
        if (direction.lengthSqr() < 1.0E-4) {
            direction = Vec3.directionFromRotation(0, this.getYRot());
        }
        world.playSound(null, this.getX(), this.getY(), this.getZ(), SoundEvents.ROOTED_DIRT_BREAK, SoundSource.HOSTILE, 1f, 0.7f);
        this.creep(world, this.sowing(Spell.FAMISHED_SUNFLOWER_THORN_HEDGE, BRAMBLE_TICKS), direction.normalize(), HEDGE_LENGTH,
                HEDGE_CREEP_TICKS, -1);
    }

    /**
     * Étoile de Ronces, as it starts gathering its strength: sprouts creep out along 8 lines all around it, timed to
     * all burst once it slams its fists ({@link #starBurst}), from it outward.
     */
    private void brambleStar() {
        ServerLevel world = this.serverLevel();
        if (world == null) {
            return;
        }
        playSound(this, DofusSoundEventRegistry.FAMISHED_SUNFLOWER_PIGGERY_VOICE, 1.5f, 0.6f);
        BrambleBlock.Sowing sowing = this.sowing(Spell.FAMISHED_SUNFLOWER_BRAMBLE_STAR, STAR_BRAMBLE_TICKS);
        for (int line = 0; line < 8; line++) {
            this.creep(world, sowing, Vec3.directionFromRotation(0, line * 45), STAR_LENGTH, STAR_CREEP_TICKS, STAR_BURST_TICK);
        }
        // its strength gathering: earth and petals rising around it until the slam
        for (int tick = 4; tick < STAR_BURST_TICK; tick += 4) {
            int at = tick;
            this.setDelayedEvent(tick, () -> {
                double radius = 2.5 - 1.5 * at / STAR_BURST_TICK;
                for (int k = 0; k < 10; k++) {
                    double angle = Math.PI * 2 * k / 10 + at * 0.3;
                    world.sendParticles(petal(), this.getX() + Math.cos(angle) * radius, this.getY() + 0.2 + at * 0.04,
                            this.getZ() + Math.sin(angle) * radius, 1, 0.05, 0.05, 0.05, 0);
                }
                world.sendParticles(new BlockParticleOption(ParticleTypes.BLOCK, Blocks.ROOTED_DIRT.defaultBlockState()),
                        this.getX(), this.getY() + 0.1, this.getZ(), 4, 1.2, 0.02, 1.2, 0.05);
                if (at % 12 == 0) {
                    world.playSound(null, this.getX(), this.getY(), this.getZ(), SoundEvents.ROOTED_DIRT_BREAK, SoundSource.HOSTILE,
                            0.8f, 0.5f + 0.02f * at);
                }
            });
        }
    }

    /** Étoile de Ronces: it slams its fists, its brambles burst all around it. */
    private void starBurst() {
        ServerLevel world = this.serverLevel();
        if (world == null) {
            return;
        }
        world.playSound(null, this.getX(), this.getY(), this.getZ(), SoundEvents.MANGROVE_ROOTS_BREAK, SoundSource.HOSTILE, 2f, 0.5f);
        world.sendParticles(new BlockParticleOption(ParticleTypes.BLOCK, Blocks.ROOTED_DIRT.defaultBlockState()),
                this.getX(), this.getY() + 0.2, this.getZ(), 40, 1, 0.1, 1, 0.2);
    }

    /**
     * Brambles along a line from its feet, this way, up to {@code length} blocks: a sprout every {@code creepTicks}
     * ticks a block away; each bursting a while later, or, if {@code burstTick} is not -1, all of them that many ticks
     * from now, from it outward, a block a tick.
     */
    private void creep(ServerLevel world, BrambleBlock.Sowing sowing, Vec3 direction, double length, int creepTicks, int burstTick) {
        Vec3 from = this.position();
        Map<Long, Double> columns = new LinkedHashMap<>();
        for (double distance = 1; distance <= length; distance += 0.5) {
            int x = (int) Math.floor(from.x + direction.x * distance);
            int z = (int) Math.floor(from.z + direction.z * distance);
            columns.putIfAbsent(((long) x << 32) ^ (z & 0xFFFFFFFFL), distance);
        }
        for (Map.Entry<Long, Double> column : columns.entrySet()) {
            double x = (column.getKey() >> 32) + 0.5;
            double z = (int) (long) column.getKey() + 0.5;
            double distance = column.getValue();
            int delay = Math.max(0, (int) Math.round(distance * creepTicks) - creepTicks);
            int sproutTicks = burstTick < 0 ? HEDGE_SPROUT_TICKS : Math.max(4, burstTick + (int) Math.round(distance) - delay);
            Runnable sprout = () -> {
                if (this.isAlive()) {
                    DofusBlockRegistry.BRAMBLES.sow(world, x, from.y, z, sowing, sproutTicks);
                }
            };
            if (delay == 0) {
                sprout.run();
            } else {
                this.setDelayedEvent(delay, sprout);
            }
        }
    }

    /**
     * Tournoiement: brambles sprout all around it, bursting in the middle of its spin, petals flying around it; the
     * players they hit are thrown back.
     */
    private void whirl() {
        ServerLevel world = this.serverLevel();
        if (world == null) {
            return;
        }
        Vec3 center = this.position();
        BrambleBlock.Sowing sowing = this.sowing(Spell.FAMISHED_SUNFLOWER_WHIRL, BRAMBLE_TICKS).onBurst(player -> {
            Vec3 away = new Vec3(player.getX() - center.x, 0, player.getZ() - center.z);
            away = away.lengthSqr() < 1.0E-4 ? Vec3.directionFromRotation(0, this.getYRot()) : away.normalize();
            player.setDeltaMovement(away.scale(WHIRL_KNOCKBACK).add(0, WHIRL_KNOCKBACK_UP, 0));
            player.needsSync = true;
            player.syncVelocity = true;
        });
        // the players at its feet, where nothing grows, are struck by its spin as its brambles burst
        this.setDelayedEvent(WHIRL_SPROUT_TICKS, () -> {
            if (this.isAlive()) {
                for (Player player : this.playersAround(center, WHIRL_INNER_RADIUS + 0.5)) {
                    sowing.strike(world, player);
                }
            }
        });
        int reach = (int) Math.ceil(WHIRL_OUTER_RADIUS);
        for (int dx = -reach; dx <= reach; dx++) {
            for (int dz = -reach; dz <= reach; dz++) {
                double x = Math.floor(center.x) + dx + 0.5;
                double z = Math.floor(center.z) + dz + 0.5;
                double distance = Math.hypot(x - center.x, z - center.z);
                if (distance > WHIRL_INNER_RADIUS && distance <= WHIRL_OUTER_RADIUS) {
                    DofusBlockRegistry.BRAMBLES.sow(world, x, center.y, z, sowing, WHIRL_SPROUT_TICKS);
                }
            }
        }
        // its petals flying off all around it as it spins, in a widening ring
        for (int tick = 0; tick < 16; tick += 2) {
            int at = tick;
            this.setDelayedEvent(tick + 1, () -> {
                double radius = 1 + at * 0.18;
                for (int k = 0; k < 12; k++) {
                    double angle = Math.PI * 2 * k / 12 + at * 0.5;
                    world.sendParticles(petal(), center.x + Math.cos(angle) * radius, center.y + 1.2 + world.getRandom().nextDouble() * 0.6,
                            center.z + Math.sin(angle) * radius, 1, 0.1, 0.1, 0.1, 0);
                }
                if (at % 6 == 0) {
                    world.playSound(null, center.x, center.y, center.z, SoundEvents.PLAYER_ATTACK_SWEEP, SoundSource.HOSTILE, 0.8f, 0.7f);
                }
            });
        }
    }

    // its petals: the yellow leaves of the poplars (the tinted leaves darken the color they get, their texture being grey)
    private static ParticleOptions petal() {
        return ParticleTypes.YELLOW_POPLAR_LEAVES;
    }

    // --- its entrance and its death -------------------------------------------------------------------------------

    /** It comes out of the ground (animation.model.spawn): earth thrown up, its petals unfolding, a cry, two snaps. */
    private void enter() {
        ServerLevel world = this.serverLevel();
        if (world == null) {
            return;
        }
        world.playSound(null, this.getX(), this.getY(), this.getZ(), SoundEvents.ROOTED_DIRT_BREAK, SoundSource.HOSTILE, 1.5f, 0.5f);
        for (int tick = 1; tick < 14; tick += 3) {
            this.setDelayedEvent(tick, () -> world.sendParticles(new BlockParticleOption(ParticleTypes.BLOCK, Blocks.ROOTED_DIRT.defaultBlockState()),
                    this.getX(), this.getY() + 0.2, this.getZ(), 12, 0.6, 0.1, 0.6, 0.15));
        }
        this.setDelayedEvent(20, () -> {
            world.sendParticles(petal(), this.getX(), this.getY() + 2, this.getZ(), 24, 0.8, 0.5, 0.8, 0);
            world.playSound(null, this.getX(), this.getY(), this.getZ(), SoundEvents.CHERRY_LEAVES_BREAK, SoundSource.HOSTILE, 1f, 0.8f);
        });
        this.setDelayedEvent(26, () -> playSound(this, DofusSoundEventRegistry.FAMISHED_SUNFLOWER_PIGGERY_VOICE, 2f, 0.7f));
        this.setDelayedEvent(42, () -> playSound(this, DofusSoundEventRegistry.FAMISHED_SUNFLOWER_PIGGERY, 0.8f, 1.1f));
        this.setDelayedEvent(48, () -> playSound(this, DofusSoundEventRegistry.FAMISHED_SUNFLOWER_PIGGERY, 0.8f, 1.2f));
    }

    @Override
    public void die(DamageSource source) {
        boolean dying = !this.isRemoved() && !this.dead;
        super.die(source);
        if (dying && this.serverLevel() != null) {
            // its brambles wither with it
            BrambleBlock.witherAll(this.serverLevel(), this);
        }
    }

    @Override
    protected void addTriggers(AnimationController<FieldPlantEntity> attackController) {
        attackController.triggerableAnim(SUMMON_TRIGGER, SUMMON_ANIM)
                .triggerableAnim(LASH_TRIGGER, LASH_ANIM)
                .triggerableAnim(CHARGE_TRIGGER, CHARGE_ANIM)
                .triggerableAnim(SPIN_TRIGGER, SPIN_ANIM);
    }

    // --- sounds ---------------------------------------------------------------------------------------------------

    @Override
    protected SoundEvent getStepSound(boolean running) {
        return running ? DofusSoundEventRegistry.FAMISHED_SUNFLOWER_RUN : DofusSoundEventRegistry.SNAPPER_STEP;
    }

    @Override
    protected SoundEvent getHurtVoice() {
        return DofusSoundEventRegistry.FAMISHED_SUNFLOWER_HURT_VOICE;
    }

    @Override
    protected SoundEvent getDeathSound() {
        return DofusSoundEventRegistry.FAMISHED_SUNFLOWER_DEATH;
    }

    @Override
    protected SoundEvent getDeathVoice() {
        return DofusSoundEventRegistry.FAMISHED_SUNFLOWER_DEATH_VOICE;
    }
}
