package com.dofuscraft.spell;

import com.dofuscraft.AimedSpellItem.Aim;
import com.dofuscraft.Miniature;
import com.dofuscraft.PlayerLevel;
import com.dofuscraft.entity.BombEntity;
import com.dofuscraft.entity.ThrownBombEntity;
import com.dofuscraft.entity.ProjectileArc;
import com.dofuscraft.entity.spell.RogueSpellFxEntity;
import com.dofuscraft.fight.Fights;
import com.dofuscraft.particle.ParticleScale;
import com.dofuscraft.registry.DofusEntityRegistry;
import com.dofuscraft.registry.DofusSoundEventRegistry;
import net.fabricmc.fabric.api.event.lifecycle.v1.ServerTickEvents;
import net.minecraft.ChatFormatting;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundSource;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntitySpawnReason;
import net.minecraft.world.entity.HumanoidArm;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.MoverType;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;
import org.jetbrains.annotations.Nullable;

import java.util.ArrayDeque;
import java.util.ArrayList;
import java.util.Deque;
import java.util.HashMap;
import java.util.HashSet;
import java.util.Iterator;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Objects;
import java.util.Set;
import java.util.WeakHashMap;

/**
 * The spells of the Fire Rogue of the first levels, cast where he looks like the ones of the Iop (AimedSpellItem), each
 * with what he holds: his cells of Dofus become blocks, a bit more of them for the ranges.
 * <ul>
 * <li>Explobombe: he throws the bomb in his hand (ThrownBombEntity), where it lands one of his bombs (BombEntity): 3
 * at most, each making the spell cost an action point more. Thrown at a creature, it explodes at once; at one of his
 * bombs, that one gets a Combo more and explodes. A bomb explodes 2 blocks around it, lighting his other bombs that
 * close, which explode in turn: all the bombs of a chain add their Combo to each explosion (detonate). Two of his bombs
 * in a line make a wall of fire between them (BombWalls), burning the enemies walking or standing in it, and harder the
 * ones pushed into it by his spells, which stop there. His bombs are gone as he gets into a fight, and as he gets
 * out of it.</li>
 * <li>Détonateur: he pushes the handle of his detonator, and the bomb aimed at gets a Combo more and explodes. Its
 * action point is given back.</li>
 * <li>Pulsar: he fires his blunderbuss, and fire bursts where he aimed, burning the enemies around and pushing
 * everything there 2 blocks away, his bombs too.</li>
 * <li>Botte: he fires his blunderbuss, and a gust pushes everything in a cross around where he aimed: his bombs 3, 2 or
 * 1 blocks further from the middle the closer they are, shielded for 2 turns, the rest a block.</li>
 * </ul>
 * The explosions, the walls and Pulsar only hurt the enemies (the Dofus mobs and the monsters), never the players.
 * <p>
 * Every distance here is the one of a Rogue of normal size, times his size (Miniature#scale): a tiny Rogue throws tiny
 * bombs, on a grid of cells as small as he is (BombWalls), their explosions, chains and walls, his ranges, zones and
 * pushes an eighth as big, so that his fight looks like any other. Their particles are as small too (ParticleScale#send).
 */
public final class RogueSpells {
    // the ground at most this far under where he looks
    private static final double DROP = 6;
    // Explobombe: 1 to 6 cells; Détonateur and Botte: 6, 7 then 8; Pulsar: 4, 5 then 6
    private static final double EXPLOBOMB_RANGE = 9;
    private static final double[] DETONATOR_RANGE = {9, 10.5, 12};
    private static final double[] PULSAR_RANGE = {6, 7.5, 9};
    private static final double[] KICK_RANGE = {9, 10.5, 12};
    /** He has this many bombs at most. */
    public static final int MAX_BOMBS = 3;
    /** A bomb explodes this far around it (2 cells), lighting his bombs this close. */
    public static final double EXPLOSION_RADIUS = 2;
    private static final double CHAIN_RADIUS = 2.05;
    // the bombs of a chain explode one after the other, this long apart
    private static final int CHAIN_DELAY_TICKS = 3;
    // the bomb in flight: longer the further
    private static final int THROW_MIN_TICKS = 6;
    private static final int THROW_MAX_TICKS = 18;
    private static final double THROW_TICKS_PER_BLOCK = 1.2;

    // Pulsar: around where it bursts (the cells next to it), pushed this far
    public static final double PULSAR_RADIUS = 1.5;
    private static final int PULSAR_PUSH = 2;
    // Botte: its cross 3 cells long on each side, a shield of 175 % of the level of the Rogue for 2 turns
    private static final int KICK_REACH = 3;
    private static final double KICK_LANE = 0.6;
    private static final float KICK_SHIELD_PER_LEVEL = 1.75f;
    private static final int KICK_SHIELD_TICKS = 2 * Spell.TURN_TICKS;

    // the walls: burning what steps into another of their blocks at most this often, and what stays in them each turn
    private static final int WALL_STEP_TICKS = 10;
    // pushed: this many blocks a tick
    private static final double PUSH_SPEED = 0.5;

    // the walls of each world, by their cells: worked out every tick
    private static final Map<ServerLevel, Map<BombWalls.Cell, Fire>> FIRES = new WeakHashMap<>();
    // the walls of each Rogue last tick, to sound the new ones
    private static final Map<Player, Set<List<BombWalls.Cell>>> WALLS_BEFORE = new WeakHashMap<>();
    // the creatures burnt by the walls, the ones pushed by his spells
    private static final Map<LivingEntity, Burning> BURNING = new WeakHashMap<>();
    private static final Map<LivingEntity, Push> PUSHES = new WeakHashMap<>();

    private RogueSpells() {
    }

    public static void register() {
        ServerTickEvents.END_SERVER_TICK.register(server -> {
            for (ServerLevel level : server.getAllLevels()) {
                updateWalls(level);
            }
            movePushed();
        });
        // a fight isn't prepared with bombs, and none is left after it, but the last ones of a chain still exploding
        Fights.ENTERED.register(player -> BombEntity.of(player).forEach(BombEntity::vanish));
        Fights.LEFT.register(player -> BombEntity.of(player).stream().filter(bomb -> !bomb.isLit()).forEach(BombEntity::vanish));
    }

    // --- Explobombe

    /**
     * The creature looked at up to 9 blocks away, or the ground looked at: the middle of the block there, where the bomb
     * will stand (of an eighth of a block for a tiny Rogue, see BombWalls#onCell), or the creature standing on it.
     */
    @Nullable
    public static Aim explobombAim(Level level, Player player, Spell.Rank rank, float partialTick) {
        float scale = Miniature.scale(player);
        Aim aim = IopSpells.aim(level, player, EXPLOBOMB_RANGE * scale, DROP * scale, partialTick);
        if (aim == null || aim.creature() != null) {
            return aim;
        }
        Vec3 spot = BombWalls.onCell(level, player, aim.spot(), scale);
        LivingEntity creature = IopSpells.creatureAt(level, player, spot);
        return creature != null ? new Aim(creature.position(), creature) : new Aim(spot, null);
    }

    /** An action point more for each of his bombs, the ones in flight too. */
    public static int explobombCost(Player player, Spell.Rank rank) {
        return rank.actionPoints() + bombs(player);
    }

    /** Not on the ground once he has all his bombs: at a creature or at one of his bombs only. */
    @Nullable
    public static Component explobombRefusal(Player player, Spell.Rank rank, Aim aim) {
        return aim.creature() == null && bombs(player) >= MAX_BOMBS
                ? Component.translatable("dofuscraft.spell.explobomb.max", MAX_BOMBS).withStyle(ChatFormatting.RED) : null;
    }

    // his bombs, the ones in flight too
    private static int bombs(Player player) {
        int flying = player.level().getEntitiesOfClass(ThrownBombEntity.class, player.getBoundingBox().inflate(32),
                bomb -> bomb.getOwner() == player).size();
        return BombEntity.of(player).size() + flying;
    }

    /**
     * He throws the bomb in his hand, in an arc, where he aimed: on the creature there, if any. A tiny Rogue throws a
     * tiny bomb, flying as long as his bomb would at his normal size to a spot as many times further.
     */
    public static void explobomb(Level level, Player player, Spell.Rank rank, Aim aim) {
        IopSpells.gesture(level, player, SpellGesture.THROW_BOMB);
        if (!(level instanceof ServerLevel server)) {
            return;
        }
        float scale = Miniature.scale(player);
        Vec3 from = hand(player);
        Vec3 to = aim.creature() != null ? aim.creature().position().add(0, aim.creature().getBbHeight() * 0.4, 0) : aim.spot();
        int ticks = Mth.clamp((int) Math.round(from.distanceTo(to) / scale * THROW_TICKS_PER_BLOCK) + 3, THROW_MIN_TICKS,
                THROW_MAX_TICKS);
        BombEntity own = aim.creature() instanceof BombEntity target && target.isOwnedBy(player) ? target : null;
        ThrownBombEntity bomb = new ThrownBombEntity(server, player, from, rank.level(), aim.creature() != null && own == null, own,
                scale);
        ProjectileArc.launch(bomb, ThrownBombEntity.launchVelocity(from, to, ticks, scale));
        server.playSound(null, player.getX(), player.getY(), player.getZ(), DofusSoundEventRegistry.EXPLOBOMB_CAST, SoundSource.PLAYERS,
                1f, 1f);
    }

    /**
     * A bomb thrown by the Rogue lands there, on that entity if any: on one of his bombs, that one gets a Combo more and
     * explodes; on a creature, or thrown at one, it explodes at once; on the ground, it is one of his bombs, unless he
     * has all of them already (then it explodes at once). The bomb is that many times its normal size, the one of the
     * Rogue as he threw it.
     */
    public static void bombLanded(ServerLevel level, Player owner, int rank, Vec3 at, @Nullable Entity hit, boolean atCreature,
                                  float scale) {
        if (hit instanceof BombEntity bomb && bomb.isOwnedBy(owner)) {
            bomb.addCombo(1);
            detonate(bomb);
            return;
        }
        if (hit instanceof LivingEntity || atCreature || BombEntity.of(owner).size() >= MAX_BOMBS) {
            burst(level, owner, rank, at, scale);
            return;
        }
        BombEntity bomb = DofusEntityRegistry.ROGUE_BOMB.create(level, EntitySpawnReason.TRIGGERED);
        if (bomb == null) {
            return;
        }
        // in the middle of its cell, for the walls
        bomb.setPos(BombWalls.middle(at.x, scale), at.y, BombWalls.middle(at.z, scale));
        // its skull toward the Rogue
        float yaw = (float) (Mth.atan2(owner.getZ() - bomb.getZ(), owner.getX() - bomb.getX()) * Mth.RAD_TO_DEG) - 90;
        bomb.setYRot(yaw);
        bomb.setYHeadRot(yaw);
        bomb.setYBodyRot(yaw);
        bomb.setUp(owner, rank, scale);
        level.addFreshEntity(bomb);
        ParticleScale.send(level, scale, ParticleTypes.POOF, bomb.getX(), bomb.getY() + 0.1 * scale, bomb.getZ(), 5, 0.2 * scale,
                0.05 * scale, 0.2 * scale, 0.01);
    }

    /** The bomb explodes, lighting the bombs of its chain (see chain). */
    public static void detonate(BombEntity bomb) {
        Player owner = bomb.getOwner();
        if (owner == null || bomb.isLit()) {
            return;
        }
        light(chain(owner, bomb.position(), bomb, Miniature.scale(bomb)));
    }

    /**
     * A bomb thrown at a creature explodes there at once, at Combo I, lighting his bombs close to it: that many times
     * its normal size.
     */
    private static void burst(ServerLevel level, Player owner, int rank, Vec3 at, float scale) {
        Map<BombEntity, Integer> chain = chain(owner, at, null, scale);
        int bonus = light(chain);
        blast(level, owner, rank, at, bonus, scale);
    }

    // lights the bombs of a chain, each after the ones lighting it: all with the bonus of all of them; returns it
    private static int light(Map<BombEntity, Integer> chain) {
        int bonus = 0;
        for (BombEntity bomb : chain.keySet()) {
            bonus += bomb.comboBonus();
        }
        for (Map.Entry<BombEntity, Integer> lit : chain.entrySet()) {
            lit.getKey().light(lit.getValue() * CHAIN_DELAY_TICKS, bonus);
        }
        return bonus;
    }

    /**
     * The bombs of the Rogue lit by an explosion there (by that bomb, if any) that many times its normal size, with how
     * many explosions away: the ones of his not lit yet within 2 blocks of it, then of them (each as far as it is big),
     * and the ones in a wall with any of them.
     */
    private static Map<BombEntity, Integer> chain(Player owner, Vec3 from, @Nullable BombEntity first, float scale) {
        List<BombEntity> bombs = new ArrayList<>(BombEntity.of(owner));
        bombs.removeIf(BombEntity::isLit);
        List<BombWalls.Wall> walls = BombWalls.of(owner.level(), bombs);
        Map<BombEntity, Integer> chain = new LinkedHashMap<>();
        Deque<BombEntity> next = new ArrayDeque<>();
        if (first != null) {
            chain.put(first, 0);
            next.add(first);
        } else {
            for (BombEntity bomb : bombs) {
                if (close(from, bomb.position(), CHAIN_RADIUS * scale)) {
                    chain.put(bomb, 1);
                    next.add(bomb);
                }
            }
        }
        while (!next.isEmpty()) {
            BombEntity bomb = next.poll();
            double radius = CHAIN_RADIUS * Miniature.scale(bomb);
            for (BombEntity other : bombs) {
                if (!chain.containsKey(other) && (close(bomb.position(), other.position(), radius) || walled(walls, bomb, other))) {
                    chain.put(other, chain.get(bomb) + 1);
                    next.add(other);
                }
            }
        }
        return chain;
    }

    private static boolean close(Vec3 a, Vec3 b, double radius) {
        return a.subtract(b).horizontalDistanceSqr() <= radius * radius && Math.abs(a.y - b.y) <= radius;
    }

    private static boolean walled(List<BombWalls.Wall> walls, BombEntity a, BombEntity b) {
        for (BombWalls.Wall wall : walls) {
            if (wall.has(a) && wall.has(b)) {
                return true;
            }
        }
        return false;
    }

    /**
     * A bomb of the Rogue explodes there, thrown with that rank of Explobombe, that many times its normal size: the
     * enemies within 2 blocks (times its size) take its damage, more by the bonus of its chain, in percent; never a
     * critical hit. Fire bursts up, a ring of flames spreads.
     */
    public static void blast(ServerLevel level, Player owner, int rank, Vec3 at, int bonus, float scale) {
        Spell.Rank values = Spell.EXPLOBOMB.ranks().get(Mth.clamp(rank, 1, Spell.EXPLOBOMB.ranks().size()) - 1);
        float multiplier = 1 + bonus / 100f;
        for (LivingEntity enemy : enemiesAround(level, owner, at, EXPLOSION_RADIUS * scale)) {
            enemy.setInvulnerableTime(0);
            SpellDamage.cast(owner, enemy, Spell.EXPLOBOMB.element(), values, false, multiplier,
                    owner.damageSources().playerAttack(owner));
        }
        RogueSpellFxEntity.play(level, DofusEntityRegistry.EXPLOBOMB_EXPLOSION, at, scale);
        ParticleScale.send(level, scale, ParticleTypes.FLAME, at.x, at.y + 0.4 * scale, at.z, 24, 0.6 * scale, 0.3 * scale, 0.6 * scale,
                0.08);
        ParticleScale.send(level, scale, ParticleTypes.LAVA, at.x, at.y + 0.3 * scale, at.z, 5, 0.4 * scale, 0.1 * scale, 0.4 * scale, 0);
        ParticleScale.send(level, scale, ParticleTypes.LARGE_SMOKE, at.x, at.y + 0.8 * scale, at.z, 6, 0.5 * scale, 0.4 * scale,
                0.5 * scale, 0.02);
        level.playSound(null, at.x, at.y, at.z, DofusSoundEventRegistry.EXPLOBOMB_EXPLOSION, SoundSource.PLAYERS, 1.2f, 1f);
    }

    public static List<Component> explobombDetails(Spell.Rank rank) {
        Spell.Rank wall = Spell.FIRE_WALL.ranks().get(rank.level() - 1);
        Spell.Rank crossed = Spell.FIRE_WALL_CROSSED.ranks().get(rank.level() - 1);
        return List.of(
                Component.translatable("dofuscraft.spell.explobomb.explosion", (int) EXPLOSION_RADIUS).withStyle(ChatFormatting.GRAY),
                Component.translatable("dofuscraft.spell.explobomb.combo", Spell.TURN_TICKS / 20).withStyle(ChatFormatting.GRAY),
                Component.translatable("dofuscraft.spell.explobomb.wall", BombWalls.MIN_GAP, BombWalls.MAX_GAP, wall.minDamage(),
                        wall.maxDamage(), crossed.minDamage(), crossed.maxDamage()).withStyle(ChatFormatting.GRAY),
                Component.translatable("dofuscraft.spell.explobomb.bombs", MAX_BOMBS).withStyle(ChatFormatting.GRAY));
    }

    // --- Détonateur

    /** One of his bombs, looked at up to 9 blocks away (10.5 at rank 2, 12 at rank 3). */
    @Nullable
    public static Aim detonatorAim(Level level, Player player, Spell.Rank rank, float partialTick) {
        float scale = Miniature.scale(player);
        Aim aim = IopSpells.aim(level, player, DETONATOR_RANGE[rank.level() - 1] * scale, DROP * scale, partialTick);
        return aim != null && aim.creature() instanceof BombEntity bomb && bomb.isOwnedBy(player) ? aim : null;
    }

    /** He pushes the handle of his detonator: the bomb gets a Combo more and explodes. */
    public static void detonator(Level level, Player player, Spell.Rank rank, Aim aim) {
        IopSpells.gesture(level, player, SpellGesture.PRESS_DETONATOR);
        if (!(level instanceof ServerLevel server) || !(aim.creature() instanceof BombEntity bomb)) {
            return;
        }
        server.playSound(null, player.getX(), player.getY(), player.getZ(), DofusSoundEventRegistry.DETONATOR_CAST, SoundSource.PLAYERS,
                1f, 1f);
        bomb.addCombo(1);
        detonate(bomb);
    }

    /** Twice a turn, like in Dofus. */
    public static int detonatorCooldown(Spell.Rank rank) {
        return Spell.TURN_TICKS / 2;
    }

    public static List<Component> detonatorDetails(Spell.Rank rank) {
        return List.of(Component.translatable("dofuscraft.spell.detonator.explodes").withStyle(ChatFormatting.GRAY),
                Component.translatable("dofuscraft.spell.refund", 1).withStyle(ChatFormatting.BLUE));
    }

    // --- Pulsar

    /** The creature looked at up to 6 blocks away (7.5 at rank 2, 9 at rank 3), or the ground looked at. */
    @Nullable
    public static Aim pulsarAim(Level level, Player player, Spell.Rank rank, float partialTick) {
        float scale = Miniature.scale(player);
        return IopSpells.aim(level, player, PULSAR_RANGE[rank.level() - 1] * scale, DROP * scale, partialTick);
    }

    /**
     * He fires his blunderbuss: fire bursts where he aimed, the enemies within 1.5 blocks take its damage, then
     * everything there but him and the players is pushed 2 blocks away from its middle, his bombs along x or z.
     */
    public static void pulsar(Level level, Player player, Spell.Rank rank, Aim aim) {
        IopSpells.gesture(level, player, SpellGesture.SHOOT);
        if (!(level instanceof ServerLevel server)) {
            return;
        }
        float scale = Miniature.scale(player);
        double radius = PULSAR_RADIUS * scale;
        Vec3 center = aim.creature() != null ? aim.creature().position() : aim.spot();
        muzzle(server, player);
        server.playSound(null, player.getX(), player.getY(), player.getZ(), DofusSoundEventRegistry.PULSAR_CAST, SoundSource.PLAYERS, 1f, 1f);
        boolean critical = SpellDamage.rollCritical(player, rank, player.getRandom());
        for (LivingEntity enemy : enemiesAround(server, player, center, radius)) {
            enemy.setInvulnerableTime(0);
            SpellDamage.cast(player, enemy, Spell.PULSAR.element(), rank, critical, 1, player.damageSources().playerAttack(player));
        }
        for (LivingEntity creature : pushable(server, player, center, radius)) {
            Vec3 away = creature.position().subtract(center).multiply(1, 0, 1);
            if (away.lengthSqr() < 0.01 * scale * scale) {
                // in its middle: away from the Rogue
                away = center.subtract(player.position()).multiply(1, 0, 1);
            }
            push(creature, creature instanceof BombEntity ? alongAxis(away) : away.normalize(), PULSAR_PUSH * scale, player);
        }
        RogueSpellFxEntity.play(server, DofusEntityRegistry.PULSAR_BURST, center, scale);
        ParticleScale.send(server, scale, ParticleTypes.FLAME, center.x, center.y + 0.5 * scale, center.z, 16, 0.5 * scale, 0.3 * scale,
                0.5 * scale, 0.05);
        ParticleScale.send(server, scale, ParticleTypes.CAMPFIRE_COSY_SMOKE, center.x, center.y + 0.3 * scale, center.z, 3, 0.6 * scale,
                0.1 * scale, 0.6 * scale, 0.01);
        server.playSound(null, center.x, center.y, center.z, DofusSoundEventRegistry.PULSAR_IMPACT, SoundSource.PLAYERS, 1f, 1f);
    }

    public static List<Component> pulsarDetails(Spell.Rank rank) {
        return List.of(Component.translatable("dofuscraft.spell.pulsar.zone", PULSAR_RADIUS, PULSAR_PUSH).withStyle(ChatFormatting.GRAY));
    }

    // --- Botte

    /** The creature looked at up to 9 blocks away (10.5 at rank 2, 12 at rank 3), or the ground looked at. */
    @Nullable
    public static Aim kickAim(Level level, Player player, Spell.Rank rank, float partialTick) {
        float scale = Miniature.scale(player);
        return IopSpells.aim(level, player, KICK_RANGE[rank.level() - 1] * scale, DROP * scale, partialTick);
    }

    /**
     * He fires his blunderbuss: a gust pushes everything in a cross 3 blocks long on each side of the block he aimed
     * at, away from it along x or z: his bombs 3 blocks if next to it, 2 one block further, 1 at its ends, the rest 1
     * block. His bombs in it get a shield for 2 turns. For a tiny Rogue, his cells (see BombWalls) for the blocks.
     */
    public static void kick(Level level, Player player, Spell.Rank rank, Aim aim) {
        IopSpells.gesture(level, player, SpellGesture.SHOOT);
        if (!(level instanceof ServerLevel server)) {
            return;
        }
        float scale = Miniature.scale(player);
        double reach = (KICK_REACH + 0.5) * scale;
        Vec3 spot = aim.creature() != null ? aim.creature().position() : aim.spot();
        Vec3 center = new Vec3(BombWalls.middle(spot.x, scale), spot.y, BombWalls.middle(spot.z, scale));
        muzzle(server, player);
        server.playSound(null, player.getX(), player.getY(), player.getZ(), DofusSoundEventRegistry.KICK_CAST, SoundSource.PLAYERS, 1f, 1f);
        float shield = KICK_SHIELD_PER_LEVEL * PlayerLevel.getLevel(player);
        for (LivingEntity creature : pushable(server, player, center, reach)) {
            double dx = creature.getX() - center.x;
            double dz = creature.getZ() - center.z;
            double along = Math.max(Math.abs(dx), Math.abs(dz));
            double across = Math.min(Math.abs(dx), Math.abs(dz));
            if (across > KICK_LANE * scale || along > reach) {
                continue;
            }
            boolean ownBomb = creature instanceof BombEntity bomb && bomb.isOwnedBy(player);
            if (ownBomb) {
                ((BombEntity) creature).shield(shield, KICK_SHIELD_TICKS);
            }
            if (along < 0.5 * scale) {
                continue;
            }
            Vec3 direction = Math.abs(dx) >= Math.abs(dz) ? new Vec3(Math.signum(dx), 0, 0) : new Vec3(0, 0, Math.signum(dz));
            // how many of his cells away
            int distance = Mth.clamp((int) Math.round(along / scale), 1, KICK_REACH);
            push(creature, direction, (ownBomb ? KICK_REACH + 1 - distance : 1) * scale, player);
        }
        RogueSpellFxEntity.play(server, DofusEntityRegistry.KICK_GUST, center, scale);
        ParticleScale.send(server, scale, ParticleTypes.CLOUD, center.x, center.y + 0.3 * scale, center.z, 8, 0.6 * scale, 0.1 * scale,
                0.6 * scale, 0.05);
        ParticleScale.send(server, scale, ParticleTypes.SMALL_FLAME, center.x, center.y + 0.5 * scale, center.z, 8, 0.3 * scale,
                0.3 * scale, 0.3 * scale, 0.04);
        server.playSound(null, center.x, center.y, center.z, DofusSoundEventRegistry.KICK_IMPACT, SoundSource.PLAYERS, 1f, 1f);
    }

    /** Once a turn, like in Dofus. */
    public static int kickCooldown(Spell.Rank rank) {
        return Spell.TURN_TICKS;
    }

    public static List<Component> kickDetails(Spell.Rank rank) {
        return List.of(Component.translatable("dofuscraft.spell.kick.push", KICK_REACH).withStyle(ChatFormatting.GRAY),
                Component.translatable("dofuscraft.spell.kick.shield", (int) (KICK_SHIELD_PER_LEVEL * 100), KICK_SHIELD_TICKS / 20)
                        .withStyle(ChatFormatting.GRAY));
    }

    // --- the walls

    /**
     * What burns in a cell of a wall: the Rogue, the rank of his bombs, the bonus of their Combo, in percent, and their
     * size.
     */
    private record Fire(Player owner, int rank, int bonus, float scale) {
    }

    // the walls of the bombs of each Rogue of the world, their cells; the new ones sound; the enemies in them burn
    private static void updateWalls(ServerLevel level) {
        Map<Player, List<BombEntity>> byOwner = new HashMap<>();
        for (BombEntity bomb : BombEntity.in(level)) {
            Player owner = bomb.getOwner();
            if (owner != null && !bomb.isLit()) {
                byOwner.computeIfAbsent(owner, key -> new ArrayList<>()).add(bomb);
            }
        }
        Map<BombWalls.Cell, Fire> fires = new HashMap<>();
        for (Map.Entry<Player, List<BombEntity>> entry : byOwner.entrySet()) {
            Player owner = entry.getKey();
            Set<List<BombWalls.Cell>> now = new HashSet<>();
            Set<List<BombWalls.Cell>> before = WALLS_BEFORE.getOrDefault(owner, Set.of());
            for (BombWalls.Wall wall : BombWalls.of(level, entry.getValue())) {
                now.add(wall.cells());
                // half the Combo of its strongest bomb
                int bonus = Math.max(wall.first().comboBonus(), wall.second().comboBonus()) / 2;
                Fire fire = new Fire(owner, Math.max(wall.first().rank(), wall.second().rank()), bonus, wall.size());
                for (BombWalls.Cell cell : wall.cells()) {
                    fires.put(cell, fire);
                }
                if (!before.contains(wall.cells())) {
                    BombWalls.Cell middle = wall.cells().get(wall.cells().size() / 2);
                    level.playSound(null, middle.middleX(), middle.minY(), middle.middleZ(), DofusSoundEventRegistry.FIRE_WALL,
                            SoundSource.PLAYERS, 0.8f, 1f);
                }
            }
            WALLS_BEFORE.put(owner, now);
        }
        WALLS_BEFORE.keySet().removeIf(owner -> owner.level() == level && !byOwner.containsKey(owner));
        if (fires.isEmpty()) {
            FIRES.remove(level);
            return;
        }
        FIRES.put(level, fires);
        AABB area = null;
        for (BombWalls.Cell cell : fires.keySet()) {
            AABB box = cell.box();
            area = area == null ? box : area.minmax(box);
        }
        long time = level.getGameTime();
        for (LivingEntity creature : level.getEntitiesOfClass(LivingEntity.class, area.inflate(1), LivingEntity::isAlive)) {
            Burning burning = BURNING.get(creature);
            Fire fire = fireUnder(level, creature);
            if (fire == null || !IopSpells.isEnemy(fire.owner(), creature)) {
                if (burning != null) {
                    burning.cell = null;
                }
                continue;
            }
            if (burning == null) {
                burning = new Burning();
                BURNING.put(creature, burning);
            }
            if (PUSHES.containsKey(creature)) {
                // pushed: burnt harder as the push stops in it, see movePushed
                continue;
            }
            BombWalls.Cell cell = cellUnder(level, creature);
            if (!Objects.equals(cell, burning.cell)) {
                // stepped into another cell of fire
                if (time - burning.lastBurnt >= WALL_STEP_TICKS) {
                    burn(level, creature, fire, Spell.FIRE_WALL_CROSSED);
                    burning.lastBurnt = time;
                }
                burning.cell = cell;
                burning.since = time;
            } else if (time - burning.since >= Spell.TURN_TICKS) {
                // a whole turn in it
                burn(level, creature, fire, Spell.FIRE_WALL_CROSSED);
                burning.lastBurnt = time;
                burning.since = time;
            }
        }
    }

    /** The cell of a wall the creature stands in, if any. */
    @Nullable
    private static Fire fireUnder(ServerLevel level, LivingEntity creature) {
        BombWalls.Cell cell = cellUnder(level, creature);
        return cell != null ? FIRES.getOrDefault(level, Map.of()).get(cell) : null;
    }

    // the cell of a wall under the creature, any of the ones its box stands on, on the grid of each size of the walls
    // there; null if none
    @Nullable
    private static BombWalls.Cell cellUnder(ServerLevel level, LivingEntity creature) {
        Map<BombWalls.Cell, Fire> fires = FIRES.getOrDefault(level, Map.of());
        AABB box = creature.getBoundingBox();
        Set<Float> sizes = new HashSet<>();
        fires.keySet().forEach(cell -> sizes.add(cell.size()));
        for (float size : sizes) {
            int y = Mth.floor((creature.getY() + 0.1 * size) / size);
            for (int x = Mth.floor(box.minX / size); x <= Mth.floor((box.maxX - 1e-4 * size) / size); x++) {
                for (int z = Mth.floor(box.minZ / size); z <= Mth.floor((box.maxZ - 1e-4 * size) / size); z++) {
                    BombWalls.Cell cell = new BombWalls.Cell(x, y, z, size);
                    if (fires.containsKey(cell)) {
                        return cell;
                    }
                }
            }
        }
        return null;
    }

    // the fire of a wall burns the creature: that spell, at the rank of its bombs, more by half their Combo
    private static void burn(ServerLevel level, LivingEntity creature, Fire fire, Spell spell) {
        Spell.Rank rank = spell.ranks().get(Mth.clamp(fire.rank(), 1, spell.ranks().size()) - 1);
        creature.setInvulnerableTime(0);
        SpellDamage.cast(fire.owner(), creature, spell.element(), rank, false, 1 + fire.bonus() / 100f,
                fire.owner().damageSources().playerAttack(fire.owner()));
        ParticleScale.send(level, fire.scale(), ParticleTypes.FLAME, creature.getX(), creature.getY() + 0.3 * fire.scale(), creature.getZ(),
                10, creature.getBbWidth() * 0.4, 0.2 * fire.scale(), creature.getBbWidth() * 0.4, 0.03);
    }

    // in the fire of the walls: the cell it was last in, since when, when it was last burnt
    private static final class Burning {
        @Nullable
        private BombWalls.Cell cell;
        private long since;
        private long lastBurnt = Long.MIN_VALUE / 2;
        private long lastPushedIn = Long.MIN_VALUE / 2;
    }

    // --- pushes

    // pushed by the Rogue along that direction, that many blocks still, this many blocks a tick
    private static final class Push {
        private final Vec3 direction;
        private final Player caster;
        private final double speed;
        private double left;

        private Push(Vec3 direction, Player caster, double left, double speed) {
            this.direction = direction;
            this.caster = caster;
            this.left = left;
            this.speed = speed;
        }
    }

    /**
     * Pushes the creature that many blocks that way, sliding, stopped by the blocks and by the walls of fire: as fast as
     * the Rogue is big, for a push as many times shorter to take as long.
     */
    private static void push(LivingEntity creature, Vec3 direction, double blocks, Player caster) {
        if (direction.lengthSqr() < 1e-4 || blocks <= 0) {
            return;
        }
        PUSHES.put(creature, new Push(direction.normalize(), caster, blocks, PUSH_SPEED * Miniature.scale(caster)));
    }

    private static void movePushed() {
        Iterator<Map.Entry<LivingEntity, Push>> pushes = PUSHES.entrySet().iterator();
        while (pushes.hasNext()) {
            Map.Entry<LivingEntity, Push> entry = pushes.next();
            LivingEntity creature = entry.getKey();
            Push push = entry.getValue();
            if (!creature.isAlive() || creature.isRemoved() || !(creature.level() instanceof ServerLevel level)) {
                pushes.remove();
                continue;
            }
            double step = Math.min(push.speed, push.left);
            Vec3 before = creature.position();
            creature.move(MoverType.SELF, push.direction.scale(step));
            creature.setDeltaMovement(0, Math.min(creature.getDeltaMovement().y, 0), 0);
            push.left -= step;
            boolean blocked = creature.position().subtract(before).horizontalDistance() < step * 0.5;
            boolean burnt = false;
            if (!(creature instanceof BombEntity) && IopSpells.isEnemy(push.caster, creature)) {
                Fire fire = fireUnder(level, creature);
                if (fire != null && fire.owner() == push.caster) {
                    // into a wall of fire: stopped there, burnt hard, once a turn
                    burnt = true;
                    Burning burning = BURNING.computeIfAbsent(creature, key -> new Burning());
                    long time = level.getGameTime();
                    if (time - burning.lastPushedIn >= Spell.TURN_TICKS) {
                        burn(level, creature, fire, Spell.FIRE_WALL);
                        burning.lastPushedIn = time;
                        burning.lastBurnt = time;
                    }
                    burning.cell = cellUnder(level, creature);
                    burning.since = time;
                }
            }
            if (blocked || burnt || push.left <= 1e-4) {
                pushes.remove();
                if (creature instanceof BombEntity) {
                    // back in the middle of its cell, for the walls
                    float scale = Miniature.scale(creature);
                    creature.setPos(BombWalls.middle(creature.getX(), scale), creature.getY(), BombWalls.middle(creature.getZ(), scale));
                }
            }
        }
    }

    // along the axis it goes the most along: the bombs stay on the lines of cells
    private static Vec3 alongAxis(Vec3 direction) {
        return Math.abs(direction.x) >= Math.abs(direction.z) ? new Vec3(Math.signum(direction.x), 0, 0)
                : new Vec3(0, 0, Math.signum(direction.z));
    }

    // --- shared

    // the enemies this close to the spot (their box), around and a bit above it
    private static List<LivingEntity> enemiesAround(ServerLevel level, Player caster, Vec3 at, double radius) {
        AABB area = new AABB(at, at).inflate(radius, radius, radius);
        return level.getEntitiesOfClass(LivingEntity.class, area, entity -> IopSpells.isEnemy(caster, entity)
                && entity.getBoundingBox().distanceToSqr(at) <= radius * radius);
    }

    // what a spell of the Rogue pushes there: any creature but him and the players, as high around it as he is big
    private static List<LivingEntity> pushable(ServerLevel level, Player caster, Vec3 at, double radius) {
        AABB area = new AABB(at, at).inflate(radius, 1.5 * Miniature.scale(caster), radius);
        return level.getEntitiesOfClass(LivingEntity.class, area, entity -> entity != caster && entity.isAlive()
                && !(entity instanceof Player) && !entity.isSpectator() && entity.position().subtract(at).horizontalDistance() <= radius);
    }

    /** About where the hand of the player is, holding what he casts with, as close to him as he is small. */
    private static Vec3 hand(Player player) {
        float scale = Miniature.scale(player);
        float side = player.getMainArm() == HumanoidArm.RIGHT ? 1 : -1;
        Vec3 right = Vec3.directionFromRotation(0, player.getYRot() + 90 * side);
        return player.getEyePosition().add(player.getLookAngle().scale(0.5 * scale)).add(right.scale(0.35 * scale))
                .subtract(0, 0.35 * scale, 0);
    }

    // the blunderbuss fired: a flash and smoke out of its mouth
    private static void muzzle(ServerLevel level, Player player) {
        float scale = Miniature.scale(player);
        Vec3 mouth = hand(player).add(player.getLookAngle().scale(0.5 * scale));
        ParticleScale.send(level, scale, ParticleTypes.FLAME, mouth.x, mouth.y, mouth.z, 4, 0.05 * scale, 0.05 * scale, 0.05 * scale, 0.03);
        ParticleScale.send(level, scale, ParticleTypes.SMOKE, mouth.x, mouth.y, mouth.z, 5, 0.08 * scale, 0.08 * scale, 0.08 * scale, 0.02);
    }
}
