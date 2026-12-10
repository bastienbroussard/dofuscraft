package com.dofuscraft.spell;

import com.dofuscraft.AimedSpellItem.Aim;
import com.dofuscraft.DofusCraft;
import com.dofuscraft.Miniature;
import com.dofuscraft.PlayerLevel;
import com.dofuscraft.entity.BombEntity;
import com.dofuscraft.entity.ThrownBombEntity;
import com.dofuscraft.entity.ProjectileArc;
import com.dofuscraft.entity.spell.RogueSpellFxEntity;
import com.dofuscraft.fight.Fights;
import com.dofuscraft.particle.ParticleScale;
import com.dofuscraft.registry.DofusEntityRegistry;
import com.dofuscraft.registry.DofusItemRegistry;
import com.dofuscraft.registry.DofusSoundEventRegistry;
import net.fabricmc.fabric.api.event.lifecycle.v1.ServerTickEvents;
import net.minecraft.ChatFormatting;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.core.registries.Registries;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.Identifier;
import net.minecraft.resources.ResourceKey;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundSource;
import net.minecraft.util.Mth;
import net.minecraft.world.damagesource.DamageType;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntitySpawnReason;
import net.minecraft.world.entity.HumanoidArm;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.MoverType;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.ClipContext;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;
import org.jetbrains.annotations.Nullable;

import java.util.ArrayDeque;
import java.util.ArrayList;
import java.util.Comparator;
import java.util.Deque;
import java.util.HashMap;
import java.util.HashSet;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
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
 * in a line make a wall of fire between them (BombWalls), burning the enemies that get into it, and harder the ones
 * pushed into it by his spells, which stop there: once, however long they stay in it, until they get out of it and back
 * in. It never pushes them back. Two bombs never stand in the same cell: thrown on one of his, a bomb makes it explode.
 * His bombs are gone as he gets into a fight, and as he gets out of it.</li>
 * <li>Détonateur: he pushes the handle of his detonator, and the bomb aimed at gets a Combo more and explodes. Its
 * action point is given back.</li>
 * <li>Pulsar: he fires his blunderbuss, and fire bursts where he aimed, burning the enemies around and pushing
 * everything there 2 blocks away, his bombs too.</li>
 * <li>Botte: he fires his blunderbuss, and a gust pushes everything in a cross around where he aimed: his bombs 3, 2 or
 * 1 blocks further from the middle the closer they are, shielded for 2 turns, the rest a block.</li>
 * </ul>
 * He fires his blunderbuss at once, then spins it around his finger before he can fire again, with Pulsar and Botte
 * alike (PISTOL_SPIN_TICKS).
 * <p>
 * A bomb pushed by any of his spells, the ones here and the next ones (all through push), slides from cell to cell
 * along x or z and stops before the end of its push (slideBomb, makesWall):
 * <ul>
 * <li>in front of a cell with another bomb in it;</li>
 * <li>in the first cell where it makes a wall of fire with another of his bombs, unless it already made one with it
 * along the same line as it was pushed: that wall only gets longer or shorter.</li>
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

    /**
     * Once he fired his blunderbuss, with Pulsar or Botte, he spins it around his finger for this long: he can't cast
     * either of them until he caught it.
     */
    public static final int PISTOL_SPIN_TICKS = 20;

    // Pulsar: around where it bursts (the cells next to it), pushed this far
    public static final double PULSAR_RADIUS = 1.5;
    private static final int PULSAR_PUSH = 2;
    // Botte: its cross 3 cells long on each side, a shield of 175 % of the level of the Rogue for 2 turns
    private static final int KICK_REACH = 3;
    private static final double KICK_LANE = 0.6;
    private static final float KICK_SHIELD_PER_LEVEL = 1.75f;
    private static final int KICK_SHIELD_TICKS = 2 * Spell.TURN_TICKS;

    // the walls burn what gets into them once, until it gets out of them for this long: on their edge, it isn't burnt
    // over and over
    private static final int WALL_OUT_TICKS = 10;
    /** The damage of the walls of fire: hurting without pushing back, what they burn goes on through them. */
    public static final ResourceKey<DamageType> WALL_DAMAGE =
            ResourceKey.create(Registries.DAMAGE_TYPE, Identifier.fromNamespaceAndPath(DofusCraft.MOD_ID, "fire_wall"));
    // a mob in a wall looks for its way out this far at most, in steps of half its size; the ones on their way this close
    // to a new wall look for a way round it, in blocks
    private static final int WAY_OUT_STEPS = 6;
    private static final double GO_ROUND_RANGE = 24;
    // pushed: this many blocks a tick, half a cell for the bombs to stop in each
    private static final double PUSH_SPEED = 0.5;

    // the walls of each world, by their cells: worked out every tick
    private static final Map<ServerLevel, Map<BombWalls.Cell, Fire>> FIRES = new WeakHashMap<>();
    // the walls of each Rogue last tick, to sound the new ones
    private static final Map<Player, Set<List<BombWalls.Cell>>> WALLS_BEFORE = new WeakHashMap<>();
    // when each creature burnt by the walls was last in one, in game time; the ones pushed by his spells
    private static final Map<LivingEntity, Long> IN_FIRE = new WeakHashMap<>();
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
     * A bomb thrown by the Rogue lands there, on that entity if any: on one of his bombs, or in its cell, that one gets
     * a Combo more and explodes; on a creature, or thrown at one, it explodes at once; on the ground, it is one of his
     * bombs, unless he has all of them already, or the bomb of another Rogue is in this cell (then it explodes at once).
     * The bomb is that many times its normal size, the one of the Rogue as he threw it.
     */
    public static void bombLanded(ServerLevel level, Player owner, int rank, Vec3 at, @Nullable Entity hit, boolean atCreature,
                                  float scale) {
        // in the middle of its cell, for the walls
        Vec3 spot = new Vec3(BombWalls.middle(at.x, scale), at.y, BombWalls.middle(at.z, scale));
        BombEntity there = hit instanceof BombEntity bomb ? bomb : hit == null && !atCreature ? bombIn(level, spot, scale) : null;
        if (there != null && there.isOwnedBy(owner)) {
            there.addCombo(1);
            detonate(there);
            return;
        }
        if (there != null || hit instanceof LivingEntity || atCreature || BombEntity.of(owner).size() >= MAX_BOMBS) {
            burst(level, owner, rank, at, scale);
            return;
        }
        BombEntity bomb = DofusEntityRegistry.ROGUE_BOMB.create(level, EntitySpawnReason.TRIGGERED);
        if (bomb == null) {
            return;
        }
        bomb.setPos(spot);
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

    // the bomb, of any Rogue, in the cell that wide with this middle, as high as it, if any
    @Nullable
    private static BombEntity bombIn(ServerLevel level, Vec3 middle, float size) {
        for (BombEntity bomb : BombEntity.in(level)) {
            if (inCell(bomb, middle, size) && Math.abs(bomb.getY() - middle.y) < size) {
                return bomb;
            }
        }
        return null;
    }

    // the cell of the bomb is over the one that wide with this middle, higher or lower: the same one, for the same sizes
    private static boolean inCell(BombEntity bomb, Vec3 middle, float size) {
        double apart = 0.99 * (size + Miniature.scale(bomb)) / 2;
        return Math.abs(bomb.getX() - middle.x) < apart && Math.abs(bomb.getZ() - middle.z) < apart;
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

    // --- his blunderbuss: Pulsar, Botte

    /** Whether he holds his blunderbuss to cast this spell. */
    public static boolean isPistol(ItemStack stack) {
        return stack.is(DofusItemRegistry.SPELLITEM_PULSAR) || stack.is(DofusItemRegistry.SPELLITEM_KICK);
    }

    // fired, he spins it: neither of its spells until he is done, in creative too; the longer cooldown of Botte goes on.
    // On both sides
    private static void spinPistol(Player player) {
        for (Item spell : List.of(DofusItemRegistry.SPELLITEM_PULSAR, DofusItemRegistry.SPELLITEM_KICK)) {
            ItemStack stack = new ItemStack(spell);
            // a running one longer than the spin is the one of Botte, a turn
            if (player.getCooldowns().getCooldownPercent(stack, 0) * Spell.TURN_TICKS < PISTOL_SPIN_TICKS) {
                player.getCooldowns().addCooldown(stack, PISTOL_SPIN_TICKS);
            }
        }
    }

    private static Component spinDetail() {
        return Component.translatable("dofuscraft.spell.pistol_spin", PISTOL_SPIN_TICKS / 20).withStyle(ChatFormatting.GRAY);
    }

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
        spinPistol(player);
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
            push(creature, away, PULSAR_PUSH * scale, player);
        }
        RogueSpellFxEntity.play(server, DofusEntityRegistry.PULSAR_BURST, center, scale);
        ParticleScale.send(server, scale, ParticleTypes.FLAME, center.x, center.y + 0.5 * scale, center.z, 16, 0.5 * scale, 0.3 * scale,
                0.5 * scale, 0.05);
        ParticleScale.send(server, scale, ParticleTypes.CAMPFIRE_COSY_SMOKE, center.x, center.y + 0.3 * scale, center.z, 3, 0.6 * scale,
                0.1 * scale, 0.6 * scale, 0.01);
        server.playSound(null, center.x, center.y, center.z, DofusSoundEventRegistry.PULSAR_IMPACT, SoundSource.PLAYERS, 1f, 1f);
    }

    public static List<Component> pulsarDetails(Spell.Rank rank) {
        return List.of(Component.translatable("dofuscraft.spell.pulsar.zone", PULSAR_RADIUS, PULSAR_PUSH).withStyle(ChatFormatting.GRAY),
                PushDamage.detail(PULSAR_PUSH),
                spinDetail());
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
        spinPistol(player);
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
                PushDamage.detail(1),
                Component.translatable("dofuscraft.spell.kick.shield", (int) (KICK_SHIELD_PER_LEVEL * 100), KICK_SHIELD_TICKS / 20)
                        .withStyle(ChatFormatting.GRAY),
                spinDetail());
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
        List<BombWalls.Wall> fresh = new ArrayList<>();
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
                    fresh.add(wall);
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
        fresh.forEach(wall -> goRound(level, wall.first().getOwner(), wall));
        AABB area = null;
        for (BombWalls.Cell cell : fires.keySet()) {
            AABB box = cell.box();
            area = area == null ? box : area.minmax(box);
        }
        long time = level.getGameTime();
        for (LivingEntity creature : level.getEntitiesOfClass(LivingEntity.class, area.inflate(1), LivingEntity::isAlive)) {
            Fire fire = fireUnder(level, creature);
            if (fire == null || !IopSpells.isEnemy(fire.owner(), creature)) {
                continue;
            }
            boolean entered = time - lastInFire(creature) > WALL_OUT_TICKS;
            if (entered && PUSHES.containsKey(creature)) {
                // pushed into it: burnt harder as its push stops there, see slide
                continue;
            }
            IN_FIRE.put(creature, time);
            if (entered) {
                burn(level, creature, fire, Spell.FIRE_WALL_CROSSED);
            }
        }
    }

    // when the creature was last in a wall of fire, in game time; long ago if it never was
    private static long lastInFire(LivingEntity creature) {
        return IN_FIRE.getOrDefault(creature, Long.MIN_VALUE / 2);
    }

    /**
     * Whether a wall of fire burns this mob where it stands, or where it would with its feet at the bottom of this box.
     * On the server.
     */
    public static boolean burns(Mob mob, AABB box) {
        if (FIRES.isEmpty() || !(mob.level() instanceof ServerLevel level)) {
            return false;
        }
        for (Map.Entry<BombWalls.Cell, Fire> fire : FIRES.getOrDefault(level, Map.of()).entrySet()) {
            BombWalls.Cell cell = fire.getKey();
            AABB room = cell.box();
            if (Mth.floor((box.minY + 0.1 * cell.size()) / cell.size()) == cell.y() && box.minX < room.maxX && box.maxX > room.minX
                    && box.minZ < room.maxZ && box.maxZ > room.minZ && IopSpells.isEnemy(fire.getValue().owner(), mob)) {
                return true;
            }
        }
        return false;
    }

    /**
     * Whether a wall of fire is in the way of this mob there, the bombs at its ends as well as its fire: what its paths
     * go round (see WalkNodeEvaluatorMixin, FinePathNavigation). On the server.
     */
    public static boolean isBarred(Mob mob, AABB box) {
        return burns(mob, box) || isNearWalls(mob) && BombEntity.in(mob.level()).stream()
                .anyMatch(bomb -> bomb.getOwner() != null && IopSpells.isEnemy(bomb.getOwner(), mob) && bomb.getBoundingBox().intersects(box));
    }

    /** Whether there is a wall of fire around the mob, close enough for the way round it to be longer than its usual paths. */
    public static boolean isNearWalls(Mob mob) {
        return !FIRES.isEmpty() && mob.level() instanceof ServerLevel level && FIRES.getOrDefault(level, Map.of()).keySet().stream()
                .anyMatch(cell -> cell.box().getCenter().closerThan(mob.position(), GO_ROUND_RANGE));
    }

    /** The closest spot out of the walls of fire the mob stands in; null if it isn't in one, or if there is none close. */
    @Nullable
    public static Vec3 wayOutOfFire(Mob mob) {
        AABB box = mob.getBoundingBox();
        if (!burns(mob, box)) {
            return null;
        }
        double step = 0.5 * mob.getScale();
        for (int k = 1; k <= WAY_OUT_STEPS; k++) {
            int first = mob.getRandom().nextInt(8);
            for (int turn = 0; turn < 8; turn++) {
                double angle = (first + turn) * Math.PI / 4;
                Vec3 away = new Vec3(Math.cos(angle) * k * step, 0, Math.sin(angle) * k * step);
                if (!burns(mob, box.move(away)) && mob.level().noCollision(mob, box.move(away))) {
                    return mob.position().add(away);
                }
            }
        }
        return null;
    }

    // the mobs on their way near a new wall look for another one, round it
    private static void goRound(ServerLevel level, Player owner, BombWalls.Wall wall) {
        AABB area = wall.first().getBoundingBox().minmax(wall.second().getBoundingBox()).inflate(GO_ROUND_RANGE);
        for (Mob mob : level.getEntitiesOfClass(Mob.class, area, mob -> IopSpells.isEnemy(owner, mob))) {
            if (mob.getNavigation().isInProgress()) {
                mob.getNavigation().recomputePath();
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

    // the fire of a wall burns the creature, without pushing it: that spell, at the rank of its bombs, more by half their
    // Combo
    private static void burn(ServerLevel level, LivingEntity creature, Fire fire, Spell spell) {
        Spell.Rank rank = spell.ranks().get(Mth.clamp(fire.rank(), 1, spell.ranks().size()) - 1);
        creature.setInvulnerableTime(0);
        SpellDamage.cast(fire.owner(), creature, spell.element(), rank, false, 1 + fire.bonus() / 100f,
                level.damageSources().source(WALL_DAMAGE, fire.owner()));
        ParticleScale.send(level, fire.scale(), ParticleTypes.FLAME, creature.getX(), creature.getY() + 0.3 * fire.scale(), creature.getZ(),
                10, creature.getBbWidth() * 0.4, 0.2 * fire.scale(), creature.getBbWidth() * 0.4, 0.03);
    }

    // --- pushes

    // pushed by the Rogue along that direction, that many blocks still, this many blocks a tick
    private static final class Push {
        private final Vec3 direction;
        private final Player caster;
        private final double speed;
        private double left;
        // a bomb: the middle of the last cell it got to, whether it just did, and the bombs it made a wall with along its
        // way as it was pushed
        private Vec3 cell = Vec3.ZERO;
        private boolean arrived;
        private Set<BombEntity> walled = Set.of();

        private Push(Vec3 direction, Player caster, double left, double speed) {
            this.direction = direction;
            this.caster = caster;
            this.left = left;
            this.speed = speed;
        }
    }

    private record Pushed(LivingEntity creature, Push push) {
        // how far along its way it is
        private double along() {
            return this.creature.position().dot(this.push.direction);
        }
    }

    /**
     * Pushes the creature that many blocks that way, sliding, stopped by the blocks and by the walls of fire it gets
     * into: as fast as the Rogue is big, for a push as many times shorter to take as long. The one way his spells push
     * anything: the bombs go along x or z, and stop before the others and where they make a wall with them (see
     * RogueSpells, slideBomb, makesWall).
     */
    private static void push(LivingEntity creature, Vec3 direction, double blocks, Player caster) {
        if (direction.lengthSqr() < 1e-4 || blocks <= 0) {
            return;
        }
        if (!(creature instanceof BombEntity bomb)) {
            PUSHES.put(creature, new Push(direction.normalize(), caster, blocks, PUSH_SPEED * Miniature.scale(caster)));
            return;
        }
        // half a cell a tick at most, not to go through one
        Push push = new Push(alongAxis(direction), caster, blocks, PUSH_SPEED * Math.min(Miniature.scale(caster), Miniature.scale(bomb)));
        // pushed again on its way: from the last cell it got to
        Push before = PUSHES.get(bomb);
        push.cell = before != null ? before.cell : middle(bomb);
        bomb.setPos(push.cell.x, bomb.getY(), push.cell.z);
        push.walled = new HashSet<>();
        for (BombWalls.Wall wall : wallsWith(bomb)) {
            if (wall.line().alongX() == (push.direction.x != 0)) {
                push.walled.add(other(wall, bomb));
            }
        }
        PUSHES.put(bomb, push);
    }

    private static void movePushed() {
        PUSHES.keySet().removeIf(creature -> !creature.isAlive() || creature.isRemoved());
        if (PUSHES.isEmpty()) {
            return;
        }
        List<Pushed> all = new ArrayList<>();
        PUSHES.forEach((creature, push) -> all.add(new Pushed(creature, push)));
        // the ones ahead first: the bombs pushed together follow one another
        all.sort(Comparator.comparingDouble(Pushed::along).reversed());
        for (Pushed pushed : all) {
            if (pushed.creature() instanceof BombEntity bomb) {
                slideBomb(bomb, pushed.push());
            } else {
                slide(pushed.creature(), pushed.push());
            }
        }
        // the walls once they all moved, each where it is by now
        List<BombEntity> walled = new ArrayList<>();
        for (Pushed pushed : all) {
            if (pushed.creature() instanceof BombEntity bomb && pushed.push().arrived && makesWall(bomb, pushed.push())) {
                walled.add(bomb);
            }
        }
        walled.forEach(PUSHES::remove);
    }

    /** Whether one of his spells is pushing the creature about that way. */
    static boolean isPushedAlong(LivingEntity creature, Vec3 direction) {
        Push push = PUSHES.get(creature);
        return push != null && push.direction.dot(direction) > 0.5;
    }

    // a creature pushed, a tick: until the end of its push, a block or another creature in its way, hurting it (a block
    // of the Rogue is a cell, see PushDamage), or a wall of fire it gets into
    private static void slide(LivingEntity creature, Push push) {
        double step = Math.min(push.speed, push.left);
        Vec3 before = creature.position();
        boolean blocked = !move(creature, push.direction.scale(step));
        Vec3 moved = creature.position().subtract(before);
        LivingEntity obstacle = PushDamage.creatureAhead(creature, push.caster, push.direction, moved);
        if (blocked || obstacle != null) {
            PUSHES.remove(creature);
            double left = push.left - Math.max(0, moved.dot(push.direction));
            PushDamage.collide(creature, obstacle, push.caster, push.direction, left / Miniature.scale(push.caster));
            return;
        }
        push.left -= step;
        boolean burnt = false;
        if (creature.level() instanceof ServerLevel level && IopSpells.isEnemy(push.caster, creature)) {
            Fire fire = fireUnder(level, creature);
            if (fire != null && fire.owner() == push.caster) {
                long time = level.getGameTime();
                // into a wall of fire: stopped there, burnt hard; in it already, it was burnt, and slides out of it
                burnt = time - lastInFire(creature) > 1;
                IN_FIRE.put(creature, time);
                if (burnt) {
                    burn(level, creature, fire, Spell.FIRE_WALL);
                }
            }
        }
        if (burnt || push.left <= 1e-4) {
            PUSHES.remove(creature);
        }
    }

    /**
     * A bomb pushed, a tick: from the middle of its cell to the one of the next. It stops in the last one it got to, at
     * the end of its push, in front of a block, and in front of another bomb, of any Rogue, unless that one is pushed
     * away the same way.
     */
    private static void slideBomb(BombEntity bomb, Push push) {
        float size = Miniature.scale(bomb);
        Vec3 next = push.cell.add(push.direction.scale(size));
        double step = Math.min(push.speed, push.left);
        push.arrived = false;
        if (isTaken(bomb, next, push.direction) || !move(bomb, push.direction.scale(step))) {
            stopBomb(bomb, push);
            return;
        }
        push.left -= step;
        if (bomb.position().subtract(push.cell).horizontalDistance() >= 0.99 * size) {
            push.cell = new Vec3(next.x, bomb.getY(), next.z);
            push.arrived = true;
        }
        if (push.left <= 1e-4) {
            stopBomb(bomb, push);
        }
    }

    // in the middle of the last cell it got to, on its ground
    private static void stopBomb(BombEntity bomb, Push push) {
        PUSHES.remove(bomb);
        bomb.setPos(push.cell.x, Math.max(bomb.getY(), push.cell.y), push.cell.z);
    }

    // another bomb is in the cell with this middle, where the bomb comes along that way: where it would stand there, or
    // over the ground it would fall on; not if it goes away the same way
    private static boolean isTaken(BombEntity bomb, Vec3 middle, Vec3 direction) {
        float size = Miniature.scale(bomb);
        for (BombEntity other : BombEntity.in(bomb.level())) {
            if (other == bomb || !inCell(other, middle, size) || other.getY() >= bomb.getY() + size) {
                continue;
            }
            Push push = PUSHES.get(other);
            if (push != null && push.direction.dot(direction) > 0.99) {
                continue;
            }
            Vec3 from = new Vec3(middle.x, bomb.getY() + 0.5 * size, middle.z);
            Vec3 ground = bomb.level().clip(new ClipContext(from, from.subtract(0, DROP * size, 0), ClipContext.Block.COLLIDER,
                    ClipContext.Fluid.NONE, bomb)).getLocation();
            if (other.getY() > ground.y - 0.5 * size) {
                return true;
            }
        }
        return false;
    }

    /**
     * Whether the bomb, pushed, makes a wall of fire in the cell it just got to with another bomb of its Rogue, and so
     * stops there: with any of those standing in a cell, the pushed ones in the middle of one too, but the ones it had a
     * wall with along the line of its push as it was pushed. Not while it falls.
     */
    private static boolean makesWall(BombEntity bomb, Push push) {
        if (bomb.level().noCollision(bomb, bomb.getBoundingBox().move(0, -0.1 * Miniature.scale(bomb), 0))) {
            return false;
        }
        for (BombWalls.Wall wall : wallsWith(bomb)) {
            BombEntity other = other(wall, bomb);
            Push its = PUSHES.get(other);
            boolean had = push.walled.contains(other) && wall.line().alongX() == (push.direction.x != 0);
            if ((its == null || its.arrived) && !had) {
                return true;
            }
        }
        return false;
    }

    // the walls between the bomb and the others of its Rogue, where they are now
    private static List<BombWalls.Wall> wallsWith(BombEntity bomb) {
        Player owner = bomb.getOwner();
        if (owner == null || bomb.isLit()) {
            return List.of();
        }
        List<BombEntity> bombs = BombEntity.of(owner);
        bombs.removeIf(BombEntity::isLit);
        return BombWalls.of(bomb.level(), bombs).stream().filter(wall -> wall.has(bomb)).toList();
    }

    private static BombEntity other(BombWalls.Wall wall, BombEntity bomb) {
        return wall.first() == bomb ? wall.second() : wall.first();
    }

    private static Vec3 middle(BombEntity bomb) {
        float size = Miniature.scale(bomb);
        return new Vec3(BombWalls.middle(bomb.getX(), size), bomb.getY(), BombWalls.middle(bomb.getZ(), size));
    }

    // slides the creature by that much; false if a block is in its way
    private static boolean move(LivingEntity creature, Vec3 step) {
        Vec3 before = creature.position();
        creature.move(MoverType.SELF, step);
        creature.setDeltaMovement(0, Math.min(creature.getDeltaMovement().y, 0), 0);
        return creature.position().subtract(before).horizontalDistance() >= step.length() * 0.5;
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
