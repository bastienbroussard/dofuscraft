package com.dofuscraft.spell;

import com.dofuscraft.AimedSpellItem;
import com.dofuscraft.AimedSpellItem.Aim;
import com.dofuscraft.DofusCraft;
import com.dofuscraft.Miniature;
import com.dofuscraft.entity.BombEntity;
import com.dofuscraft.entity.spell.XelorSpellFxEntity;
import com.dofuscraft.fight.PointsRemoval;
import com.dofuscraft.particle.ParticleScale;
import com.dofuscraft.registry.DofusEffectRegistry;
import com.dofuscraft.registry.DofusEntityRegistry;
import com.dofuscraft.registry.DofusItemRegistry;
import com.dofuscraft.registry.DofusSoundEventRegistry;
import net.fabricmc.fabric.api.attachment.v1.AttachmentRegistry;
import net.fabricmc.fabric.api.attachment.v1.AttachmentSyncPredicate;
import net.fabricmc.fabric.api.attachment.v1.AttachmentType;
import net.fabricmc.fabric.api.event.lifecycle.v1.ServerTickEvents;
import net.minecraft.ChatFormatting;
import net.minecraft.core.BlockPos;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.network.chat.Component;
import net.minecraft.network.codec.ByteBufCodecs;
import net.minecraft.resources.Identifier;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.sounds.SoundSource;
import net.minecraft.tags.FluidTags;
import net.minecraft.util.Mth;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.ClipContext;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.HitResult;
import net.minecraft.world.phys.Vec3;
import org.jetbrains.annotations.Nullable;

import java.util.ArrayList;
import java.util.Collections;
import java.util.Comparator;
import java.util.HashMap;
import java.util.HashSet;
import java.util.Iterator;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.WeakHashMap;

/**
 * The spells of the Water Xélor, like in Dofus 3, cast with the hand of a clock:
 * <ul>
 * <li>Gelure: its target goes back the way it came, to where it was a few seconds earlier;</li>
 * <li>Ralentissement: takes an action point off its target, and gives it to the Xélor if it is Téléfrag;</li>
 * <li>Pétrification: hits hard and takes two off; uses up the Téléfrag of its target to cost less the next times;</li>
 * <li>Téléportation: the Xélor goes to the other side of what he looks at, as far from it.</li>
 * </ul>
 * What links them is the <b>Téléfrag</b>: a creature taken by a spell to where another one stands (within a step of it)
 * swaps its place with it. All but the Xélor get the state, for 2 turns; he gets 2 action points, once per spell and per
 * turn, and Téléportation can be cast again, as when a Téléfrag is used up.
 * <p>
 * A creature sent back goes back along its way (PastPositions), step by step: the first one standing on it swaps with it.
 * So the Xélor can cross a creature coming at him with Téléportation, to stand on its way, and cast Gelure on it.
 * <p>
 * The spells strike SHOT_TICKS after they are cast (XelorSpellFxEntity), their effect following the target meanwhile; he
 * walks slower until then. Every distance is the one of a Xélor of normal size, times his size (Miniature#scale).
 */
public final class XelorSpells {
    // 1 to 4 cells, then 5 and 6; 5 and 6 for Pétrification; 1 to 3, then 4 and 5 for Téléportation, the target halfway
    private static final double[] RANGE = {6, 7.5, 9};
    private static final double[] PETRIFICATION_RANGE = {7.5, 9};
    private static final double[] TELEPORTATION_RANGE = {4.5, 6, 7.5};
    // the ground at most this far under where the player looks
    private static final double DROP = 6;

    // Gelure: where the target was that long ago, or before then if it was no farther than this
    private static final int REWIND_TICKS = 60;
    private static final double MIN_REWIND = 1.5;
    // it went through a creature it is beside if it was nearer to it than this share of how far it is now
    private static final double THROUGH = 0.6;

    // Téléportation: the way beyond the target looked at step by step, over what is no higher than this, at least this
    // far from it
    private static final double STEP = 0.5;
    private static final double CLIMB = 1.3;
    private static final double MIN_JUMP = 0.5;
    // 2 turns in Dofus: shorter, its cost already keeps it from being cast again and again
    private static final int TELEPORTATION_COOLDOWN_TICKS = Spell.TURN_TICKS;

    // Téléfrag: standing this close to the spot, past their boxes, and no higher or lower than this
    private static final double TELEFRAG_REACH = 0.5;
    private static final double TELEFRAG_HEIGHT = 1.5;
    private static final int TELEFRAG_TICKS = 2 * Spell.TURN_TICKS;
    private static final int TELEFRAG_POINTS = 2;

    // Pétrification costs 1 less for 3 turns, twice at most
    private static final int DISCOUNT_TICKS = 3 * Spell.TURN_TICKS;
    private static final int MAX_DISCOUNT = 2;

    // the effects drawn for a creature this wide, bigger for a wider one, at most this many times
    private static final float FX_WIDTH = 0.9f;
    private static final float MAX_FX_SIZE = 2.5f;
    // the hourglass over the ground with no creature under it; the cog in front of the Xélor
    private static final double EMPTY_HEIGHT = 0.6;
    private static final double GEAR_HEIGHT = 1.0;
    private static final double GEAR_AWAY = 1.1;

    private static final List<Spell> SPELLS = List.of(Spell.FROSTBITE, Spell.SLOW_DOWN, Spell.PETRIFICATION, Spell.TELEPORTATION);

    /** Whether a creature is Téléfrag, for the clients to show it (the effects of the others are unknown to them). */
    private static final AttachmentType<Boolean> TELEFRAG_MARK = AttachmentRegistry.create(
            Identifier.fromNamespaceAndPath(DofusCraft.MOD_ID, "telefrag"),
            builder -> builder.syncWith(ByteBufCodecs.BOOL, AttachmentSyncPredicate.all()));
    private static final Set<LivingEntity> MARKED = Collections.newSetFromMap(new WeakHashMap<>());

    // what a Téléfrag gives, once the spell making it is paid and cools down: at the end of the tick
    private static final Map<ServerPlayer, Integer> POINTS_GIVEN = new HashMap<>();
    private static final Set<ServerPlayer> RECHARGED = new HashSet<>();
    // when a Xélor last got points for a Téléfrag of each spell
    private static final Map<Player, Map<Spell, Long>> LAST_POINTS = new WeakHashMap<>();

    private XelorSpells() {
    }

    public static void register() {
        PastPositions.register();
        ServerTickEvents.END_SERVER_TICK.register(server -> {
            POINTS_GIVEN.forEach(ActionPoints::give);
            POINTS_GIVEN.clear();
            for (ServerPlayer player : RECHARGED) {
                player.getCooldowns().removeCooldown(player.getCooldowns()
                        .getCooldownGroup(new ItemStack(DofusItemRegistry.SPELLITEM_TELEPORTATION)));
            }
            RECHARGED.clear();
            Iterator<LivingEntity> marked = MARKED.iterator();
            while (marked.hasNext()) {
                LivingEntity creature = marked.next();
                if (!creature.hasEffect(DofusEffectRegistry.TELEFRAG) || creature.isRemoved()) {
                    creature.removeAttached(TELEFRAG_MARK);
                    marked.remove();
                }
            }
        });
    }

    /** Whether the item is one of his spells: the creatures around who carries one are watched (PastPositions). */
    static boolean isXelorSpell(ItemStack stack) {
        return stack.getItem() instanceof AimedSpellItem item && SPELLS.contains(item.spell());
    }

    /** Whether the creature is Téléfrag, on both sides. */
    public static boolean isTelefrag(LivingEntity creature) {
        return Boolean.TRUE.equals(creature.getAttached(TELEFRAG_MARK));
    }

    // --- Gelure

    @Nullable
    public static Aim frostbiteAim(Level level, Player player, Spell.Rank rank, float partialTick) {
        return aim(level, player, RANGE, rank, partialTick);
    }

    /**
     * Blocks of light close around the target as a dial turns under the Xélor; it is hit and sent back where it was as
     * they shatter.
     */
    public static void frostbite(Level level, Player player, Spell.Rank rank, Aim aim) {
        pointHand(level, player);
        if (!(level instanceof ServerLevel server)) {
            return;
        }
        float scale = Miniature.scale(player);
        XelorSpellFxEntity.play(server, DofusEntityRegistry.CLOCK_DIAL, player.position(), player.getYRot(), scale);
        XelorSpellFxEntity.strike(server, DofusEntityRegistry.FROSTBITE_BOX, aim.creature(), aim.spot(), 0, false, player.getYRot(),
                fxSize(aim.creature(), scale), (world, creature, at) -> {
                    LivingEntity target = struck(world, player, creature, at);
                    if (target != null) {
                        rewind(world, player, target);
                        hit(player, target, Spell.FROSTBITE, rank);
                    }
                });
        sound(server, player.position(), DofusSoundEventRegistry.FROSTBITE_CAST);
        sound(server, aim.spot(), DofusSoundEventRegistry.FROSTBITE_IMPACT);
    }

    public static List<Component> frostbiteDetails(Spell.Rank rank) {
        return List.of(detail("frostbite.back", REWIND_TICKS / 20), detail("frostbite.telefrag"), telefragDetail());
    }

    /**
     * Sends the target back along its way to where it was REWIND_TICKS ago, or before then if it has hardly moved since.
     * The first creature it meets on it swaps its place with it; the Xélor himself first, and wherever he stands on the
     * way it came by, as far as it is known: he placed himself there. Not the ones it is beside now, unless it went away
     * from them and back, or through them.
     */
    private static void rewind(ServerLevel level, Player caster, LivingEntity target) {
        if (isUnmovable(target)) {
            return;
        }
        Vec3 from = target.position();
        long wanted = level.getGameTime() - REWIND_TICKS;
        double least = MIN_REWIND * Miniature.scale(target);
        Vec3 back = null;
        LivingEntity met = null;
        boolean there = false;
        List<LivingEntity> beside = new ArrayList<>(near(level, caster, target, from));
        for (PastPositions.Past past : PastPositions.of(target)) {
            Vec3 at = past.at();
            if (!fits(level, target, at)) {
                continue;
            }
            List<LivingEntity> near = near(level, caster, target, at);
            // the ones it went through to where it is: they are on its way, not only beside it
            beside.removeIf(creature -> !near.contains(creature)
                    || creature.distanceToSqr(at) < THROUGH * THROUGH * creature.distanceToSqr(from));
            for (LivingEntity creature : near) {
                if (beside.contains(creature) || !fits(level, target, creature.position()) || !fits(level, creature, from)) {
                    continue;
                }
                if (creature == caster) {
                    swap(level, caster, Spell.FROSTBITE, target, caster);
                    if (caster instanceof ServerPlayer player) {
                        // it is behind the Xélor now
                        face(player, target);
                    }
                    return;
                }
                if (met == null && !there) {
                    met = creature;
                }
            }
            if (!there && at.distanceToSqr(from) >= least * least) {
                back = at;
                there = past.since() <= wanted;
            }
        }
        if (met != null) {
            swap(level, caster, Spell.FROSTBITE, target, met);
        } else if (back != null) {
            take(level, caster, target, back);
        }
    }

    // --- Ralentissement

    @Nullable
    public static Aim slowDownAim(Level level, Player player, Spell.Rank rank, float partialTick) {
        return aim(level, player, RANGE, rank, partialTick);
    }

    /** An hourglass turns over above the target, which is hit and loses its point as it is upright again. */
    public static void slowDown(Level level, Player player, Spell.Rank rank, Aim aim) {
        pointHand(level, player);
        if (!(level instanceof ServerLevel server)) {
            return;
        }
        float scale = Miniature.scale(player);
        LivingEntity aimed = aim.creature();
        gear(server, player);
        XelorSpellFxEntity.strike(server, DofusEntityRegistry.SLOW_HOURGLASS, aimed, aim.spot(),
                aimed != null ? aimed.getBbHeight() : EMPTY_HEIGHT * scale, true, player.getYRot(), fxSize(aimed, scale),
                (world, creature, at) -> {
                    LivingEntity target = struck(world, player, creature, at);
                    XelorSpellFxEntity.play(world, DofusEntityRegistry.CLOCK_DIAL, target != null ? target.position() : at,
                            player.getYRot(), fxSize(target, scale) * 0.7f);
                    if (target == null) {
                        return;
                    }
                    boolean telefrag = target.hasEffect(DofusEffectRegistry.TELEFRAG);
                    hit(player, target, Spell.SLOW_DOWN, rank);
                    int lost = takePoints(player, target, Spell.SLOW_DOWN);
                    if (telefrag && lost > 0) {
                        // stolen
                        give(player, lost);
                    }
                });
        sound(server, player.position(), DofusSoundEventRegistry.SLOW_DOWN_CAST);
        sound(server, aim.spot(), DofusSoundEventRegistry.SLOW_DOWN_IMPACT);
    }

    public static List<Component> slowDownDetails(Spell.Rank rank) {
        return List.of(detail("slow_down.telefrag"));
    }

    // --- Pétrification

    @Nullable
    public static Aim petrificationAim(Level level, Player player, Spell.Rank rank, float partialTick) {
        return aim(level, player, PETRIFICATION_RANGE, rank, partialTick);
    }

    /** 1 less for each Téléfrag it used up lately. */
    public static int petrificationCost(Player player, Spell.Rank rank) {
        return Math.max(1, rank.actionPoints() - discount(player));
    }

    private static int discount(Player player) {
        MobEffectInstance discount = player.getEffect(DofusEffectRegistry.PETRIFICATION_DISCOUNT);
        return discount != null ? Math.min(discount.getAmplifier() + 1, MAX_DISCOUNT) : 0;
    }

    /** Crystals grow out of the ground around the target, hit as they burst. */
    public static void petrification(Level level, Player player, Spell.Rank rank, Aim aim) {
        pointHand(level, player);
        if (!(level instanceof ServerLevel server)) {
            return;
        }
        float scale = Miniature.scale(player);
        float size = fxSize(aim.creature(), scale);
        gear(server, player);
        XelorSpellFxEntity.strike(server, DofusEntityRegistry.PETRIFICATION_CRYSTALS, aim.creature(), aim.spot(), 0, false,
                player.getYRot(), size, (world, creature, at) -> {
                    LivingEntity target = struck(world, player, creature, at);
                    ParticleScale.send(world, scale, ParticleTypes.SNOWFLAKE, at.x, at.y + 0.9 * size, at.z, 16, 0.3 * size, 0.5 * size,
                            0.3 * size, 0.08);
                    if (target == null) {
                        return;
                    }
                    if (target.removeEffect(DofusEffectRegistry.TELEFRAG)) {
                        player.addEffect(new MobEffectInstance(DofusEffectRegistry.PETRIFICATION_DISCOUNT, DISCOUNT_TICKS,
                                Math.min(discount(player) + 1, MAX_DISCOUNT) - 1));
                        recharge(player);
                    }
                    hit(player, target, Spell.PETRIFICATION, rank);
                    takePoints(player, target, Spell.PETRIFICATION);
                });
        sound(server, player.position(), DofusSoundEventRegistry.PETRIFICATION_CAST);
        sound(server, aim.spot(), DofusSoundEventRegistry.PETRIFICATION_IMPACT);
    }

    public static List<Component> petrificationDetails(Spell.Rank rank) {
        return List.of(detail("petrification.telefrag", DISCOUNT_TICKS / 20, MAX_DISCOUNT));
    }

    // --- Téléportation

    // where the Xélor lands, who he swaps his place with there if any, and the creature he crosses if any
    private record Jump(Vec3 landing, @Nullable LivingEntity swapped, @Nullable LivingEntity crossed) {
    }

    /** Where the Xélor lands, or on the creature he swaps his place with there. */
    @Nullable
    public static Aim teleportationAim(Level level, Player player, Spell.Rank rank, float partialTick) {
        Jump jump = jump(level, player, rank, partialTick);
        return jump != null ? new Aim(jump.landing(), jump.swapped()) : null;
    }

    public static void teleportation(Level level, Player player, Spell.Rank rank, Aim aim) {
        IopSpells.gesture(level, player, SpellGesture.RAISE_CLOCK_HAND);
        Jump jump = jump(level, player, rank, 1f);
        if (jump == null || !(level instanceof ServerLevel server)) {
            // moved by the server
            return;
        }
        Vec3 from = player.position();
        sound(server, from, DofusSoundEventRegistry.TELEPORTATION);
        if (jump.swapped() != null) {
            swap(server, player, Spell.TELEPORTATION, player, jump.swapped());
        } else {
            take(server, player, player, jump.landing());
        }
        XelorSpellFxEntity.play(server, DofusEntityRegistry.TIME_JUMP, from, player.getYRot(), Miniature.scale(player));
        LivingEntity behind = jump.crossed() != null ? jump.crossed() : jump.swapped();
        if (behind != null && player instanceof ServerPlayer serverPlayer) {
            face(serverPlayer, behind);
        }
    }

    public static int teleportationCooldown(Spell.Rank rank) {
        return TELEPORTATION_COOLDOWN_TICKS;
    }

    public static List<Component> teleportationDetails(Spell.Rank rank) {
        return List.of(detail("teleportation.beyond", format(TELEPORTATION_RANGE[rank.level() - 1])), detail("teleportation.telefrag"),
                telefragDetail(),
                Component.translatable("dofuscraft.spell.cooldown", TELEPORTATION_COOLDOWN_TICKS / 20).withStyle(ChatFormatting.GRAY));
    }

    @Nullable
    private static Jump jump(Level level, Player player, Spell.Rank rank, float partialTick) {
        Aim aim = aim(level, player, TELEPORTATION_RANGE, rank, partialTick);
        if (aim == null) {
            return null;
        }
        LivingEntity crossed = aim.creature();
        Vec3 from = player.getPosition(partialTick);
        Vec3 landing = beyond(level, player, from, crossed != null ? crossed.getPosition(partialTick) : aim.spot());
        if (landing == null) {
            return null;
        }
        LivingEntity swapped = near(level, player, player, landing).stream()
                // the one he crosses: only if a wall behind it lets him no room
                .filter(creature -> creature != crossed || creature.position().subtract(landing).horizontalDistance()
                        < (creature.getBbWidth() + player.getBbWidth()) / 2)
                .filter(creature -> fits(level, player, creature.position()) && fits(level, creature, from))
                .min(Comparator.comparingDouble(creature -> creature.distanceToSqr(landing))).orElse(null);
        return new Jump(swapped != null ? swapped.position() : landing, swapped, crossed);
    }

    /**
     * The spot as far beyond the pivot as the player is before it, on the ground there; or the farthest one with room for
     * him before a wall in between: he goes over the holes and the low steps, not through the walls. Null if none.
     */
    @Nullable
    private static Vec3 beyond(Level level, Player player, Vec3 from, Vec3 pivot) {
        float scale = Miniature.scale(player);
        Vec3 way = new Vec3(pivot.x - from.x, 0, pivot.z - from.z);
        double distance = way.length();
        if (distance < MIN_JUMP * scale) {
            return null;
        }
        Vec3 direction = way.scale(1 / distance);
        Vec3 at = pivot;
        Vec3 landing = null;
        double gone = 0;
        while (gone < distance) {
            gone = Math.min(gone + STEP * scale, distance);
            Vec3 next = new Vec3(pivot.x + direction.x * gone, at.y, pivot.z + direction.z * gone);
            Vec3 chest = new Vec3(0, CLIMB * scale, 0);
            if (clip(level, player, at.add(chest), next.add(chest), ClipContext.Fluid.NONE).getType() != HitResult.Type.MISS) {
                break;
            }
            BlockHitResult ground = clip(level, player, next.add(chest), next.subtract(0, DROP * scale, 0), ClipContext.Fluid.ANY);
            if (ground.getType() == HitResult.Type.MISS) {
                // over a hole
                at = next;
                continue;
            }
            if (ground.isInside()) {
                break;
            }
            at = ground.getLocation();
            if (gone >= MIN_JUMP * scale && fits(level, player, at) && !level.getFluidState(ground.getBlockPos()).is(FluidTags.LAVA)
                    && !level.getBlockState(BlockPos.containing(at.x, at.y - 0.5 * scale, at.z)).is(Blocks.BARRIER)) {
                landing = at;
            }
        }
        return landing;
    }

    private static BlockHitResult clip(Level level, Player player, Vec3 from, Vec3 to, ClipContext.Fluid fluid) {
        return level.clip(new ClipContext(from, to, ClipContext.Block.COLLIDER, fluid, player));
    }

    // turned to the creature he crossed, at its back now
    private static void face(ServerPlayer player, LivingEntity creature) {
        Vec3 way = creature.position().add(0, creature.getBbHeight() * 0.6, 0).subtract(player.getEyePosition());
        double across = way.horizontalDistance();
        if (across < 1e-3) {
            return;
        }
        float yaw = (float) (Mth.atan2(way.z, way.x) * Mth.RAD_TO_DEG) - 90;
        float pitch = (float) -(Mth.atan2(way.y, across) * Mth.RAD_TO_DEG);
        player.teleportTo(player.level(), player.getX(), player.getY(), player.getZ(), Set.of(), yaw, pitch, false);
    }

    // --- Téléfrag

    /** The two swap their places: a Téléfrag of the spell of the Xélor, who can be one of them. */
    private static void swap(ServerLevel level, Player caster, Spell spell, LivingEntity first, LivingEntity second) {
        Vec3 to = second.position();
        Vec3 from = first.position();
        take(level, caster, first, to);
        take(level, caster, second, from);
        for (LivingEntity creature : List.of(first, second)) {
            if (creature != caster) {
                creature.addEffect(new MobEffectInstance(DofusEffectRegistry.TELEFRAG, TELEFRAG_TICKS), caster);
                creature.setAttached(TELEFRAG_MARK, true);
                MARKED.add(creature);
            }
            XelorSpellFxEntity.playOn(level, DofusEntityRegistry.TELEFRAG_GEAR, creature, 0, fxSize(creature, Miniature.scale(caster)));
        }
        sound(level, to, DofusSoundEventRegistry.TELEFRAG);
        recharge(caster);
        long time = level.getGameTime();
        Map<Spell, Long> last = LAST_POINTS.computeIfAbsent(caster, unused -> new HashMap<>());
        if (time - last.getOrDefault(spell, time - Spell.TURN_TICKS) >= Spell.TURN_TICKS) {
            last.put(spell, time);
            give(caster, TELEFRAG_POINTS);
        }
    }

    private static void give(Player caster, int points) {
        if (caster instanceof ServerPlayer player) {
            POINTS_GIVEN.merge(player, points, Integer::sum);
        }
    }

    private static void recharge(Player caster) {
        if (caster instanceof ServerPlayer player) {
            RECHARGED.add(player);
        }
    }

    /** Takes the creature there at once, blocks of light left where it comes. */
    private static void take(ServerLevel level, Player caster, LivingEntity creature, Vec3 to) {
        Vec3 from = creature.position();
        creature.stopRiding();
        creature.teleportTo(to.x, to.y, to.z);
        creature.resetFallDistance();
        if (!(creature instanceof Player)) {
            creature.setDeltaMovement(Vec3.ZERO);
        }
        if (creature instanceof Mob mob) {
            mob.getNavigation().stop();
        }
        PastPositions.taken(creature, from);
        XelorSpellFxEntity.play(level, DofusEntityRegistry.TIME_JUMP, to, creature.getYRot(), fxSize(creature, Miniature.scale(caster)));
    }

    /**
     * The creatures within a step of the spot, for the one taken there to swap its place with: the Xélor, or what his
     * spells can hit; the closest first.
     */
    private static List<LivingEntity> near(Level level, Player caster, LivingEntity taken, Vec3 at) {
        float scale = Miniature.scale(caster);
        double height = TELEFRAG_HEIGHT * scale;
        AABB area = new AABB(at, at).inflate(taken.getBbWidth() / 2 + TELEFRAG_REACH * scale, height, taken.getBbWidth() / 2 + TELEFRAG_REACH * scale);
        return level.getEntitiesOfClass(LivingEntity.class, area, entity -> entity != taken && entity.isAlive()
                        && (entity == caster || IopSpells.canHit(caster, entity)) && !isUnmovable(entity)
                        && Math.abs(entity.getY() - at.y) < height
                        && entity.position().subtract(at).horizontalDistance()
                        <= (entity.getBbWidth() + taken.getBbWidth()) / 2 + TELEFRAG_REACH * scale).stream()
                .sorted(Comparator.comparingDouble(entity -> entity.distanceToSqr(at))).toList();
    }

    // what no spell of his can take anywhere: the bombs, the creatures rooted there
    private static boolean isUnmovable(LivingEntity creature) {
        return creature instanceof BombEntity || creature.getAttributeValue(Attributes.KNOCKBACK_RESISTANCE) >= 1
                || creature.getAttributeBaseValue(Attributes.MOVEMENT_SPEED) <= 0;
    }

    // whether there is room for the creature there
    private static boolean fits(Level level, LivingEntity creature, Vec3 at) {
        return level.noBlockCollision(creature, creature.getBoundingBox().move(at.subtract(creature.position())).deflate(1e-3));
    }

    // --- shared

    @Nullable
    private static Aim aim(Level level, Player player, double[] ranges, Spell.Rank rank, float partialTick) {
        float scale = Miniature.scale(player);
        return IopSpells.aim(level, player, ranges[Math.min(rank.level(), ranges.length) - 1] * scale, DROP * scale, partialTick);
    }

    // he points the hand of his clock at his target, slowed down until the spell strikes: the client moves its player
    private static void pointHand(Level level, Player player) {
        player.addEffect(DofusEffectRegistry.casting(XelorSpellFxEntity.SHOT_TICKS));
        IopSpells.gesture(level, player, SpellGesture.POINT_CLOCK_HAND);
    }

    // the cog turning in front of him, low enough for him to see over it
    private static void gear(ServerLevel level, Player player) {
        float scale = Miniature.scale(player);
        Vec3 ahead = Vec3.directionFromRotation(0, player.getYRot()).scale(GEAR_AWAY * scale);
        XelorSpellFxEntity.play(level, DofusEntityRegistry.XELOR_GEAR, player.position().add(ahead).add(0, GEAR_HEIGHT * scale, 0),
                player.getYRot(), scale);
    }

    // the creature aimed at, or the one standing there as the spell strikes; none if the Xélor is gone meanwhile
    @Nullable
    private static LivingEntity struck(ServerLevel level, Player caster, @Nullable LivingEntity creature, Vec3 at) {
        if (!caster.isAlive() || caster.isRemoved() || caster.level() != level) {
            return null;
        }
        return creature != null ? creature : IopSpells.creatureAt(level, caster, at);
    }

    private static void hit(Player caster, LivingEntity target, Spell spell, Spell.Rank rank) {
        target.setInvulnerableTime(0);
        SpellDamage.cast(caster, target, spell.element(), rank, caster.damageSources().playerAttack(caster), caster.getRandom());
    }

    private static int takePoints(Player caster, LivingEntity target, Spell spell) {
        Spell.Removal removal = spell.removal();
        return removal != null && target.isAlive() ? PointsRemoval.takeOff(target, removal, caster) : 0;
    }

    // as big as the caster, bigger for a creature wider than those of his size
    private static float fxSize(@Nullable LivingEntity creature, float scale) {
        return creature != null ? Mth.clamp(creature.getBbWidth() / (FX_WIDTH * scale), 1f, MAX_FX_SIZE) * scale : scale;
    }

    private static void sound(ServerLevel level, Vec3 at, SoundEvent sound) {
        level.playSound(null, at.x, at.y, at.z, sound, SoundSource.PLAYERS, 1f, 1f);
    }

    private static Component detail(String key, Object... arguments) {
        return Component.translatable("dofuscraft.spell." + key, arguments).withStyle(ChatFormatting.GRAY);
    }

    private static Component telefragDetail() {
        return Component.translatable("dofuscraft.spell.telefrag", TELEFRAG_POINTS).withStyle(ChatFormatting.GOLD);
    }

    // 6 for 6.0
    private static String format(double blocks) {
        return blocks == Math.rint(blocks) ? String.valueOf((long) blocks) : String.valueOf(blocks);
    }
}
