package com.dofuscraft.spell;

import com.dofuscraft.AimedSpellItem.Aim;
import com.dofuscraft.Miniature;
import com.dofuscraft.entity.DofusMobEntity;
import com.dofuscraft.entity.spell.ConcentrationFistsEntity;
import com.dofuscraft.entity.spell.PressureRocksEntity;
import com.dofuscraft.network.SpellGesturePayload;
import com.dofuscraft.particle.ParticleScale;
import com.dofuscraft.particle.ShockwaveParticleEffect;
import com.dofuscraft.registry.DofusEffectRegistry;
import com.dofuscraft.registry.DofusSoundEventRegistry;
import net.fabricmc.fabric.api.event.lifecycle.v1.ServerTickEvents;
import net.minecraft.ChatFormatting;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.particles.BlockParticleOption;
import net.minecraft.core.particles.DustParticleOptions;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.Pose;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.monster.Enemy;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.entity.projectile.ProjectileUtil;
import net.minecraft.world.level.ClipContext;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.EntityHitResult;
import net.minecraft.world.phys.HitResult;
import net.minecraft.world.phys.Vec3;
import org.jetbrains.annotations.Nullable;

import java.util.Iterator;
import java.util.List;
import java.util.Map;
import java.util.WeakHashMap;
import java.util.function.BiConsumer;

/**
 * The spells of the Earth Iop of the first levels, struck with his sword (AimedSpellItem) where he looks, on the
 * creature he looks at or on the ground: their cells of Dofus become blocks, a bit more of them since nothing stands in
 * the way of the spells here. Pression and Concentration strike a moment later, following the creature aimed at until
 * then; meanwhile the Iop casts them, slowed down (DofusEffectRegistry#CASTING): he can't run away while they strike.
 * <ul>
 * <li>Pression: the Iop takes his sword in both hands and plants it in the ground in front of him (his gesture, see
 * gesturedByClient), and the earth bursts under the creature or on the ground looked at, up to 6 blocks away
 * (PressureRocksEntity), and erodes it;</li>
 * <li>Concentration: the Iop points his sword forward, and two fists of rock rise on both sides of it, at contact, and
 * close on it as he raises his sword up and back (ConcentrationFistsEntity);</li>
 * <li>Bond: the Iop leaps where he looks, his sword pointed forward, raising it up and back as he lands, up to 8
 * blocks away (10 at rank 3),
 * without fall damage, and the enemies around where he lands take more damage for a turn.</li>
 * </ul>
 * Every distance here is the one of an Iop of normal size, times his size (Miniature#scale): a tiny Iop casts them an
 * eighth as far, their zones, pushes, leaps and effects an eighth as big, so that his fight looks like any other. Their
 * particles are as small as he is (ParticleScale#send), even those made later, by a tick of their rocks or fists or of
 * the server.
 */
public final class IopSpells {
    // how much bigger than their box the creatures are to aim at
    private static final float AIM_MARGIN = 0.3f;
    // aimed at with the ground under them, this close to their box
    private static final double ON_SPOT = 0.3;
    // the ground aimed at this far in front of a wall, under a ceiling
    static final double WALL_AWAY = 0.3;
    static final double CEILING_BELOW = 0.05;
    // the effects of the spells drawn bigger for a creature wider than they are, at most this many times
    private static final float MAX_FX_SIZE = 2.5f;

    // Pression: 1 to 4 cells in Dofus; the ground at most this far under where the player looks
    private static final double PRESSURE_RANGE = 6;
    private static final double PRESSURE_DROP = 6;
    // Érosion for 2 turns
    private static final int EROSION_PERCENT = 10;
    private static final int EROSION_TICKS = 2 * Spell.TURN_TICKS;
    // the earth throws its target up a bit
    private static final double PRESSURE_LIFT = 0.3;
    private static final ShockwaveParticleEffect PRESSURE_SHOCKWAVE = new ShockwaveParticleEffect(1.8f, 0.5f, 8, 0.3f, 1, 0);
    // its rocks around a creature this wide; drops of magma out of them every few ticks while its light rises
    private static final float ROCKS_WIDTH = 0.9f;
    private static final int MAGMA_TICKS = 9;
    private static final int MAGMA_EVERY = 3;
    // the brown rock of the fists of Concentration
    private static final BlockState FIST_ROCK = Blocks.PACKED_MUD.defaultBlockState();
    private static final ShockwaveParticleEffect FISTS_SHOCKWAVE = new ShockwaveParticleEffect(1.2f, 0.4f, 6, 0.2f, 1, 0);
    // the earth thrown up by Bond, its white trails and its dark crater (AnimAttaque811 of Dofus 3)
    private static final DustParticleOptions EARTH_DUST = new DustParticleOptions(0x8A6A3F, 1.6f);
    private static final DustParticleOptions JUMP_TRAIL = new DustParticleOptions(0xFFFFFF, 1.3f);
    private static final DustParticleOptions CRATER = new DustParticleOptions(0x2C0E0E, 2.0f);

    // Concentration: at contact, a bit further than a hit of the sword; the ground at most this far under it
    private static final double CONCENTRATION_REACH = 0.5;
    private static final double CONCENTRATION_DROP = 3;

    // Bond: 4 cells in Dofus, 5 at rank 3
    private static final double JUMP_RANGE = 8;
    private static final double FAR_JUMP_RANGE = 10;
    // not to the feet of the Iop; at most this far down under where he looks
    private static final double JUMP_MIN = 1.5;
    private static final double JUMP_DROP = 6;
    // the time of the leap, in ticks: longer the further, so it goes up higher
    private static final int JUMP_TICKS_BASE = 6;
    private static final int JUMP_MIN_TICKS = 8;
    private static final int JUMP_MAX_TICKS = 24;
    // how the players move in the air, see LivingEntity#travelInAir; their gravity is their own (see leap)
    private static final double VERTICAL_DRAG = 0.98;
    private static final double AIR_FRICTION = 0.91;
    // landed once on the ground after a few ticks (the client says it left it), given up after a few seconds
    private static final int LEAP_MIN_TICKS = 3;
    private static final int LEAP_MAX_TICKS = 60;
    // Dommages subis +10, +12 then +15 % for a turn, on the enemies around: the cells next to it in Dofus
    private static final int[] DAMAGE_TAKEN_PERCENT = {10, 12, 15};
    private static final int DAMAGE_TAKEN_TICKS = Spell.TURN_TICKS;
    private static final double MARK_RADIUS = 2;
    private static final ShockwaveParticleEffect LANDING_SHOCKWAVE = new ShockwaveParticleEffect(2.5f, 0.7f, 10, 0.5f, 1, 0);
    private static final DustParticleOptions MARK_DUST = new DustParticleOptions(0xE0703A, 1.2f);

    // the players leaping, by the percent of Dommages subis of their landing
    private static final Map<ServerPlayer, Leap> LEAPS = new WeakHashMap<>();

    /**
     * Called on the client as a player casts a spell with a gesture (SpellGesture), to play it: its own as it casts it,
     * the others told by the server (SpellGesturePayload).
     */
    public static BiConsumer<Player, SpellGesture> gesturedByClient = (player, gesture) -> { };

    private IopSpells() {
    }

    public static void register() {
        ServerTickEvents.END_SERVER_TICK.register(server -> {
            Iterator<Map.Entry<ServerPlayer, Leap>> leaps = LEAPS.entrySet().iterator();
            while (leaps.hasNext()) {
                Map.Entry<ServerPlayer, Leap> entry = leaps.next();
                ServerPlayer player = entry.getKey();
                Leap leap = entry.getValue();
                leap.ticks++;
                if (!player.isAlive() || player.isRemoved() || leap.ticks > LEAP_MAX_TICKS) {
                    leaps.remove();
                    continue;
                }
                // no fall damage all the way
                player.resetFallDistance();
                if (leap.ticks >= LEAP_MIN_TICKS && (player.onGround() || player.isInWater())) {
                    leaps.remove();
                    land(player.level(), player, leap.damageTaken);
                }
            }
        });
    }

    /** Bond cools down for 3 s at rank 1, then 2 s: its 4 action points already keep it from being cast again and again. */
    public static int jumpCooldown(Spell.Rank rank) {
        return rank.level() == 1 ? 60 : 40;
    }

    // Pression

    /** The creature looked at up to 6 blocks away, or the ground looked at. */
    @Nullable
    public static Aim pressureAim(Level level, Player player, Spell.Rank rank, float partialTick) {
        float scale = Miniature.scale(player);
        return aim(level, player, PRESSURE_RANGE * scale, PRESSURE_DROP * scale, partialTick);
    }

    /**
     * The Iop takes his sword in both hands and plants it in the ground in front of him, slowed down meanwhile, and the
     * earth bursts under the creature aimed at, following it, or on the ground, at his SHOT, as the sword goes in
     * (PressureRocksEntity, then pressureHit), as wide as the creature: its sound starts now, like in Dofus, its loudest
     * as the earth bursts.
     */
    public static void pressure(Level level, Player player, Spell.Rank rank, Aim aim) {
        // on both sides: the client moves its player
        player.addEffect(DofusEffectRegistry.casting(PressureRocksEntity.SHOT_TICKS));
        gesture(level, player, SpellGesture.PLANT_SWORD);
        if (!(level instanceof ServerLevel server)) {
            return;
        }
        LivingEntity creature = aim.creature();
        // bigger for a creature wider than the creatures of the size of the Iop, all of it times his size
        float scale = Miniature.scale(player);
        float size = (creature != null ? Mth.clamp(creature.getBbWidth() / (ROCKS_WIDTH * scale), 1f, MAX_FX_SIZE) : 1f) * scale;
        server.addFreshEntity(new PressureRocksEntity(server, player, creature, aim.spot(), size, rank));
        server.playSound(null, player.getX(), player.getY(), player.getZ(), DofusSoundEventRegistry.PRESSURE_CAST,
                SoundSource.PLAYERS, 1f, 1f);
    }

    /**
     * The earth of Pression bursts there (PressureRocksEntity, size times bigger, the size of the Iop included), under
     * its target, or else under the creature standing there now if any, eroding it and throwing it up a bit. Its rocks
     * and its light come out of the ground with the earth thrown up and a few drops of lava, the air shaken.
     */
    public static void pressureHit(ServerLevel level, Player caster, @Nullable LivingEntity target, Vec3 at, float size,
                                   Spell.Rank rank) {
        float scale = Miniature.scale(caster);
        if (target == null) {
            target = creatureAt(level, caster, at);
        }
        if (target != null && caster.isAlive() && !caster.isRemoved() && caster.level() == level) {
            // eroded first: its own damage too
            target.addEffect(DofusEffectRegistry.percent(DofusEffectRegistry.EROSION, EROSION_TICKS, EROSION_PERCENT), caster);
            hit(caster, target, Spell.PRESSURE, rank);
            double lift = PRESSURE_LIFT * scale * (1 - target.getAttributeValue(Attributes.KNOCKBACK_RESISTANCE));
            if (lift > 0) {
                target.push(0, lift, 0);
            }
        }
        double radius = 0.5 * size;
        ParticleScale.send(level, scale, new BlockParticleOption(ParticleTypes.BLOCK, ground(level, at)), at.x, at.y + 0.1 * scale, at.z,
                40, radius, 0.1 * scale, radius, 0.3);
        level.sendParticles(shockwave(PRESSURE_SHOCKWAVE, scale), at.x, at.y + 0.2 * scale, at.z, 1, 0, 0, 0, 0);
        ParticleScale.send(level, scale, ParticleTypes.LAVA, at.x, at.y + 0.2 * scale, at.z, 3, radius * 0.5, 0, radius * 0.5, 0);
        level.playSound(null, at.x, at.y, at.z, DofusSoundEventRegistry.PRESSURE_IMPACT, SoundSource.PLAYERS, 1f, 1f);
    }

    /**
     * Drops of lava thrown out of the rocks of Pression (PressureRocksEntity, size times bigger) cast by the Iop while
     * its light rises, every few ticks.
     */
    public static void pressureRocks(ServerLevel level, Player caster, Vec3 at, float size, int tick) {
        if (tick <= MAGMA_TICKS && tick % MAGMA_EVERY == 1) {
            float scale = Miniature.scale(caster);
            ParticleScale.send(level, scale, ParticleTypes.LAVA, at.x, at.y + 0.3 * scale, at.z, 2, 0.3 * size, 0.1 * scale,
                    0.3 * size, 0);
        }
    }

    public static List<Component> pressureDetails(Spell.Rank rank) {
        return List.of(Component.translatable("dofuscraft.spell.erosion", EROSION_PERCENT, EROSION_TICKS / 20)
                .withStyle(ChatFormatting.GRAY));
    }

    // Concentration

    /** The creature looked at, at contact, or the ground looked at. */
    @Nullable
    public static Aim concentrationAim(Level level, Player player, Spell.Rank rank, float partialTick) {
        // his reach is his size already (an attribute, see Miniature)
        float scale = Miniature.scale(player);
        return aim(level, player, player.entityInteractionRange() + CONCENTRATION_REACH * scale, CONCENTRATION_DROP * scale,
                partialTick);
    }

    /**
     * The Iop points his sword forward, and two fists of rock rise on both sides of the creature aimed at, or above the
     * ground, and close on it a moment later, following it (concentrationHit), the Iop slowed down meanwhile: its sounds
     * start now, like in Dofus, the hit in them as the fists close.
     */
    public static void concentration(Level level, Player player, Spell.Rank rank, Aim aim) {
        // on both sides: the client moves its player
        player.addEffect(DofusEffectRegistry.casting(ConcentrationFistsEntity.HIT_TICKS));
        gesture(level, player, SpellGesture.RAISE_SWORD);
        if (!(level instanceof ServerLevel server)) {
            return;
        }
        ConcentrationFistsEntity fists = new ConcentrationFistsEntity(server, player, aim.creature(), aim.spot(), rank);
        server.addFreshEntity(fists);
        // the pebbles they are made of
        float scale = Miniature.scale(player);
        ParticleScale.send(server, scale, new BlockParticleOption(ParticleTypes.BLOCK, FIST_ROCK), fists.getX(), fists.getY(), fists.getZ(),
                12, 0.8 * scale, 0.3 * scale, 0.8 * scale, 0.05);
        server.playSound(null, player.getX(), player.getY(), player.getZ(), DofusSoundEventRegistry.CONCENTRATION_CAST,
                SoundSource.PLAYERS, 1f, 1f);
        server.playSound(null, fists.getX(), fists.getY(), fists.getZ(), DofusSoundEventRegistry.CONCENTRATION_IMPACT,
                SoundSource.PLAYERS, 1f, 1f);
    }

    /**
     * The fists of Concentration close (ConcentrationFistsEntity), at the middle of them, above the spot: on their
     * target, or else on the creature standing there now if any. Sparks burst out of the blow, and pieces of the fists
     * (the many colors of the spikes of light of Dofus would look like confetti here).
     */
    public static void concentrationHit(ServerLevel level, Player caster, @Nullable LivingEntity target, Vec3 spot, Vec3 at,
                                        Spell.Rank rank) {
        if (target == null) {
            target = creatureAt(level, caster, spot);
        }
        if (target != null && caster.isAlive() && !caster.isRemoved() && caster.level() == level) {
            hit(caster, target, Spell.CONCENTRATION, rank);
        }
        float scale = Miniature.scale(caster);
        double spread = target != null ? target.getBbWidth() / 2 : 0.3 * scale;
        double tall = target != null ? target.getBbHeight() / 4 : 0.25 * scale;
        level.sendParticles(shockwave(FISTS_SHOCKWAVE, scale), at.x, at.y, at.z, 1, 0, 0, 0, 0);
        ParticleScale.send(level, scale, ParticleTypes.CRIT, at.x, at.y, at.z, 14, spread / 2, tall, spread / 2, 0.5);
        ParticleScale.send(level, scale, new BlockParticleOption(ParticleTypes.BLOCK, FIST_ROCK), at.x, at.y, at.z, 24,
                spread + 0.3 * scale, tall, spread + 0.3 * scale, 0.15);
    }

    // Bond

    /** Where the Iop lands. */
    @Nullable
    public static Aim jumpAim(Level level, Player player, Spell.Rank rank, float partialTick) {
        Vec3 landing = landing(level, player, (rank.level() >= 3 ? FAR_JUMP_RANGE : JUMP_RANGE) * Miniature.scale(player), partialTick);
        return landing != null ? new Aim(landing, null) : null;
    }

    public static void jump(Level level, Player player, Spell.Rank rank, Aim aim) {
        // the client moves its player, the server only watches for its landing
        player.setDeltaMovement(leap(player, aim.spot()));
        gesture(level, player, SpellGesture.LEAP);
        if (level instanceof ServerLevel server && player instanceof ServerPlayer serverPlayer) {
            LEAPS.put(serverPlayer, new Leap(DAMAGE_TAKEN_PERCENT[Mth.clamp(rank.level(), 1, DAMAGE_TAKEN_PERCENT.length) - 1]));
            serverPlayer.resetFallDistance();
            float scale = Miniature.scale(player);
            double x = player.getX();
            double y = player.getY();
            double z = player.getZ();
            ParticleScale.send(server, scale, new BlockParticleOption(ParticleTypes.BLOCK, ground(server, player.position())), x,
                    y + 0.1 * scale, z, 20, 0.4 * scale, 0.05 * scale, 0.4 * scale, 0.15);
            ParticleScale.send(server, scale, ParticleTypes.GUST, x, y + 0.2 * scale, z, 1, 0, 0, 0, 0);
            trail(server, x, y, z, scale);
            server.playSound(null, x, y, z, DofusSoundEventRegistry.JUMP, SoundSource.PLAYERS, 1f, 1f);
        }
    }

    public static List<Component> jumpDetails(Spell.Rank rank) {
        int percent = DAMAGE_TAKEN_PERCENT[Mth.clamp(rank.level(), 1, DAMAGE_TAKEN_PERCENT.length) - 1];
        return List.of(
                Component.translatable("dofuscraft.spell.jump", (int) (rank.level() >= 3 ? FAR_JUMP_RANGE : JUMP_RANGE))
                        .withStyle(ChatFormatting.GRAY),
                Component.translatable("dofuscraft.spell.damage_taken", percent, DAMAGE_TAKEN_TICKS / 20).withStyle(ChatFormatting.GRAY),
                Component.translatable("dofuscraft.spell.cooldown", jumpCooldown(rank) / 20).withStyle(ChatFormatting.GRAY));
    }

    /** Landed: the earth shakes, the enemies around take more damage for a turn. */
    private static void land(ServerLevel level, ServerPlayer player, int damageTaken) {
        float scale = Miniature.scale(player);
        double radius = MARK_RADIUS * scale;
        double x = player.getX();
        double y = player.getY();
        double z = player.getZ();
        level.sendParticles(shockwave(LANDING_SHOCKWAVE, scale), x, y + 0.2 * scale, z, 1, 0, 0, 0, 0);
        ParticleScale.send(level, scale, new BlockParticleOption(ParticleTypes.BLOCK, ground(level, player.position())), x,
                y + 0.1 * scale, z, 40, radius / 2, 0.05 * scale, radius / 2, 0.25);
        ParticleScale.send(level, scale, EARTH_DUST, x, y + 0.2 * scale, z, 20, radius / 2, 0.1 * scale, radius / 2, 0.02);
        // the dark crater under the Iop
        ParticleScale.send(level, scale, CRATER, x, y + 0.05 * scale, z, 30, radius * 0.6, 0, radius * 0.6, 0);
        trail(level, x, y, z, scale);
        level.playSound(null, x, y, z, DofusSoundEventRegistry.JUMP_LANDING, SoundSource.PLAYERS, 1f, 1f);
        level.playSound(null, x, y, z, SoundEvents.MACE_SMASH_GROUND, SoundSource.PLAYERS, 0.4f, 0.9f);

        AABB around = new AABB(x - radius, y - scale, z - radius, x + radius, y + 2 * scale, z + radius);
        for (LivingEntity enemy : level.getEntitiesOfClass(LivingEntity.class, around, entity -> isEnemy(player, entity))) {
            double dx = enemy.getX() - x;
            double dz = enemy.getZ() - z;
            if (Math.sqrt(dx * dx + dz * dz) > radius + enemy.getBbWidth() / 2) {
                continue;
            }
            enemy.addEffect(DofusEffectRegistry.percent(DofusEffectRegistry.DAMAGE_TAKEN, DAMAGE_TAKEN_TICKS, damageTaken), player);
            ParticleScale.send(level, scale, MARK_DUST, enemy.getX(), enemy.getY() + enemy.getBbHeight() / 2, enemy.getZ(), 15,
                    enemy.getBbWidth() / 3, enemy.getBbHeight() / 3, enemy.getBbWidth() / 3, 0.02);
        }
    }

    /** White trails going up from the feet of the Iop, as he leaps and lands, as small as he is. */
    private static void trail(ServerLevel level, double x, double y, double z, float scale) {
        for (int i = 0; i < 5; i++) {
            ParticleScale.send(level, scale, JUMP_TRAIL, x, y + 0.3 * scale + i * 0.4 * scale, z, 3, 0.35 * scale, 0.1 * scale,
                    0.35 * scale, 0);
        }
    }

    /**
     * Where the player lands, looking: on the ground he looks at (see groundLookedAt), with room to stand there. Null if
     * there is no such place, too close to him, or on a barrier: the invisible walls of the dungeons, over their walls
     * (his look stops at them too). The range is in blocks, his size included.
     */
    @Nullable
    private static Vec3 landing(Level level, Player player, double range, float partialTick) {
        float scale = Miniature.scale(player);
        Vec3 feet = groundLookedAt(level, player, range, JUMP_DROP * scale, player.getBbWidth() / 2 + 0.05 * scale,
                player.getBbHeight() + 0.05 * scale, partialTick);
        if (feet == null || feet.subtract(player.getPosition(partialTick)).horizontalDistance() < JUMP_MIN * scale
                || level.getBlockState(BlockPos.containing(feet.x, feet.y - 0.5 * scale, feet.z)).is(Blocks.BARRIER)) {
            return null;
        }
        AABB body = player.getDimensions(Pose.STANDING).makeBoundingBox(feet).deflate(1.0E-4);
        return level.noCollision(player, body) ? feet : null;
    }

    /**
     * The speed that takes the player to its landing on its own, falling: in a time longer the further it is; the first
     * tick slowed down by the ground if it leaps from it, then by the air, its height pulled down by gravity. A tiny
     * player leaps for as long as he would at his normal size to a landing as many times further: his gravity is as many
     * times weaker (see Miniature), so his speed is as many times slower, and his arc the same, smaller.
     */
    private static Vec3 leap(Player player, Vec3 landing) {
        Vec3 from = player.position();
        double dx = landing.x - from.x;
        double dz = landing.z - from.z;
        double distance = Math.sqrt(dx * dx + dz * dz);
        int ticks = Mth.clamp(Mth.ceil(JUMP_TICKS_BASE + distance / Miniature.scale(player)), JUMP_MIN_TICKS, JUMP_MAX_TICKS);

        double firstFriction = player.onGround() ? player.getBlockStateOn().getBlock().getFriction() * AIR_FRICTION : AIR_FRICTION;
        double covered = 1 + firstFriction * (1 - Math.pow(AIR_FRICTION, ticks - 1)) / (1 - AIR_FRICTION);
        double horizontal = distance / covered;

        // the height reached is linear in the speed upward: a per unit of it, plus b fallen by gravity, his own (0.08 at
        // his normal size, an eighth of it for a tiny player)
        double gravity = player.getGravity();
        double a = 0;
        double b = 0;
        double unit = 1;
        double fall = 0;
        for (int tick = 0; tick < ticks; tick++) {
            a += unit;
            b += fall;
            unit *= VERTICAL_DRAG;
            fall = (fall - gravity) * VERTICAL_DRAG;
        }
        double vertical = (landing.y - from.y - b) / a;
        return new Vec3(dx / distance * horizontal, vertical, dz / distance * horizontal);
    }

    // common

    /** Hits the target with a rank of the spell, like any spell: always its whole damage, however soon after another. */
    private static void hit(Player player, LivingEntity target, Spell spell, Spell.Rank rank) {
        target.setInvulnerableTime(0);
        SpellDamage.cast(player, target, spell.element(), rank, player.damageSources().playerAttack(player), player.getRandom());
    }

    /**
     * Where a spell is cast, the player looking: on the creature he looks at, up to this far, or else on the ground he
     * looks at, and the creature standing there if any. Null if he looks at nothing that close. Seen from where he is
     * between two ticks (1 for where he is now). The range and the drop are in blocks, his size included; the rest is
     * made as small as he is.
     */
    @Nullable
    static Aim aim(Level level, Player player, double range, double drop, float partialTick) {
        LivingEntity creature = lookedAt(level, player, range, partialTick);
        if (creature == null) {
            float scale = Miniature.scale(player);
            Vec3 spot = groundLookedAt(level, player, range, drop, WALL_AWAY * scale, CEILING_BELOW * scale, partialTick);
            if (spot == null) {
                return null;
            }
            creature = creatureAt(level, player, spot);
            if (creature == null) {
                return new Aim(spot, null);
            }
        }
        return new Aim(creature.position(), creature);
    }

    /**
     * The ground where the player looks: where his look hits it, at most that far; in front of a wall, this far from it;
     * under a ceiling, this much under it; or under the end of his look if it hits nothing; at most drop under it. Null
     * if there is none. All in blocks, his size included.
     */
    @Nullable
    static Vec3 groundLookedAt(Level level, Player player, double range, double drop, double away, double below,
                                       float partialTick) {
        Vec3 eye = player.getEyePosition(partialTick);
        Vec3 end = eye.add(player.getViewVector(partialTick).scale(range));
        BlockHitResult hit = level.clip(new ClipContext(eye, end, ClipContext.Block.COLLIDER, ClipContext.Fluid.NONE, player));
        Vec3 spot = end;
        if (hit.getType() == HitResult.Type.BLOCK) {
            spot = hit.getLocation();
            Direction face = hit.getDirection();
            if (face.getAxis().isHorizontal()) {
                spot = spot.add(face.getStepX() * away, 0, face.getStepZ() * away);
            } else if (face == Direction.DOWN) {
                spot = spot.subtract(0, below, 0);
            }
        }
        // looked for from a bit above it, as small a bit as the player
        double above = 0.25 * Miniature.scale(player);
        Vec3 from = spot.add(0, above, 0);
        BlockHitResult ground = level.clip(new ClipContext(from, from.subtract(0, drop + above, 0), ClipContext.Block.COLLIDER,
                ClipContext.Fluid.NONE, player));
        return ground.getType() == HitResult.Type.BLOCK && !ground.isInside() ? ground.getLocation() : null;
    }

    // the player casts his spell with that gesture: played on the client, shown by the server to the players around
    static void gesture(Level level, Player player, SpellGesture gesture) {
        if (!(level instanceof ServerLevel)) {
            gesturedByClient.accept(player, gesture);
        } else if (player instanceof ServerPlayer serverPlayer) {
            SpellGesturePayload.sendAround(serverPlayer, gesture);
        }
    }

    /**
     * The creature the spells of the player can hit standing on the spot, the closest to it; null if none. As close to
     * it as the player is small.
     */
    @Nullable
    static LivingEntity creatureAt(Level level, Player player, Vec3 spot) {
        float scale = Miniature.scale(player);
        double onSpot = ON_SPOT * scale;
        AABB cell = new AABB(spot.x - onSpot, spot.y - 0.5 * scale, spot.z - onSpot, spot.x + onSpot, spot.y + scale, spot.z + onSpot);
        LivingEntity closest = null;
        double best = Double.MAX_VALUE;
        for (LivingEntity creature : level.getEntitiesOfClass(LivingEntity.class, cell, entity -> canHit(player, entity))) {
            double distance = creature.position().subtract(spot).horizontalDistanceSqr();
            if (distance < best) {
                best = distance;
                closest = creature;
            }
        }
        return closest;
    }

    /**
     * The creature the player looks at, up to this far (in blocks, his size included), not behind a block; null if
     * none. The creatures are as much bigger to aim at as he is small.
     */
    @Nullable
    static LivingEntity lookedAt(Level level, Player player, double range, float partialTick) {
        float scale = Miniature.scale(player);
        Vec3 eye = player.getEyePosition(partialTick);
        Vec3 end = eye.add(player.getViewVector(partialTick).scale(range));
        BlockHitResult block = level.clip(new ClipContext(eye, end, ClipContext.Block.COLLIDER, ClipContext.Fluid.NONE, player));
        if (block.getType() != HitResult.Type.MISS) {
            end = block.getLocation();
        }
        EntityHitResult hit = ProjectileUtil.getEntityHitResult(level, player, eye, end,
                new AABB(eye, end).inflate((1 + AIM_MARGIN) * scale), entity -> canHit(player, entity), AIM_MARGIN * scale);
        return hit != null && hit.getEntity() instanceof LivingEntity target ? target : null;
    }

    static boolean canHit(Player player, Entity entity) {
        if (!(entity instanceof LivingEntity living) || entity == player || !living.isAlive() || entity.isSpectator() || !entity.isPickable()) {
            return false;
        }
        return !(entity instanceof Player other) || player.canHarmPlayer(other);
    }

    static boolean isEnemy(Player player, LivingEntity entity) {
        return entity != player && entity.isAlive() && (entity instanceof DofusMobEntity || entity instanceof Enemy);
    }

    /** The block under this place, for the earth thrown up: dirt in the air. */
    static BlockState ground(Level level, Vec3 at) {
        BlockState state = level.getBlockState(BlockPos.containing(at.x, at.y - 0.1, at.z));
        return state.isAir() ? Blocks.DIRT.defaultBlockState() : state;
    }

    /**
     * A shockwave as small as its caster: its rings drawn by the clients are not particles shrunk with their maker (see
     * ParticleScale), their radius is in blocks. It shakes the screen as much.
     */
    static ShockwaveParticleEffect shockwave(ShockwaveParticleEffect wave, float scale) {
        return new ShockwaveParticleEffect(wave.radius() * scale, wave.strength(), wave.duration(), wave.shake(), wave.waves(),
                wave.interval());
    }

    private static final class Leap {
        private final int damageTaken;
        private int ticks;

        private Leap(int damageTaken) {
            this.damageTaken = damageTaken;
        }
    }
}
