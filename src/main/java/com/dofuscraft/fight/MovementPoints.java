package com.dofuscraft.fight;

import com.dofuscraft.DofusCraft;
import com.dofuscraft.registry.DofusAttributeRegistry;
import com.dofuscraft.registry.DofusEffectRegistry;
import com.dofuscraft.spell.ActionPoints;
import net.fabricmc.fabric.api.attachment.v1.AttachmentRegistry;
import net.fabricmc.fabric.api.attachment.v1.AttachmentSyncPredicate;
import net.fabricmc.fabric.api.attachment.v1.AttachmentType;
import net.fabricmc.fabric.api.event.lifecycle.v1.ServerTickEvents;
import net.minecraft.network.RegistryFriendlyByteBuf;
import net.minecraft.network.codec.ByteBufCodecs;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.resources.Identifier;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.attributes.AttributeInstance;
import net.minecraft.world.entity.player.Player;

import java.util.function.Consumer;

/**
 * The movement points (PM) of Dofus. For the players, their endurance in a fight: sprinting spends a point a second, and
 * with no point left they can't sprint, nor start again before a whole point came back. They come back as soon as the
 * player stops sprinting, on a bar cut in as many sectors as the player has points and filling at the speed of the
 * one of the action points, whatever their number: the more points, the longer the sprint. Out of a fight (see Fights)
 * and in creative mode, sprinting costs nothing.
 * <p>
 * For the Dofus mobs, they are their speed: the same for all, {@link #MOB_BLOCKS_PER_SECOND} per point when running (see
 * {@link #mobSpeed}), so that a mob losing points slows down, and stops at none. Moves made by spells (a charge) don't
 * depend on them, like in Dofus.
 * <p>
 * Kept like the action points, as how full the bar was at a game time and whether it was being spent: both sides work
 * out how full it is now from it, and the server only sends it to the player when it starts or stops spending them. Not
 * saved: the bar is full on joining and after respawning.
 */
public final class MovementPoints {
    /** The whole bar comes back in this many ticks, like the action points. */
    public static final int FILL_TICKS = ActionPoints.FILL_TICKS;
    /** A point spent every this many ticks of sprint. */
    public static final int SPRINT_TICKS_PER_POINT = 20;
    /** How fast a mob runs per movement point, in blocks per second: a gobball with 4 runs at 4.8. */
    public static final double MOB_BLOCKS_PER_SECOND = 1.2;
    // on the ground, a mob moves 2.2 x speed² blocks per tick, speed being its movement speed times the speed modifier
    // of its navigation
    private static final double GROUND_FACTOR = 2.2;

    private record State(float fill, long gameTime, boolean spending) {
        private static final StreamCodec<RegistryFriendlyByteBuf, State> STREAM_CODEC = StreamCodec.composite(
                ByteBufCodecs.FLOAT, State::fill,
                ByteBufCodecs.VAR_LONG, State::gameTime,
                ByteBufCodecs.BOOL, State::spending,
                State::new);
    }

    private static final State FULL = new State(1, 0, false);
    private static final AttachmentType<State> STATE = AttachmentRegistry.create(
            Identifier.fromNamespaceAndPath(DofusCraft.MOD_ID, "movement_points"),
            builder -> builder.initializer(() -> FULL).syncWith(State.STREAM_CODEC, AttachmentSyncPredicate.targetOnly()));

    /** Called on the client when the player tries to sprint without a whole point, to show it. */
    public static Consumer<Player> refused = player -> { };

    private MovementPoints() {
    }

    public static void register() {
        ServerTickEvents.END_SERVER_TICK.register(server -> server.getPlayerList().getPlayers().forEach(MovementPoints::update));
    }

    /** How many points the entity has when its bar is full. */
    public static int max(LivingEntity entity) {
        AttributeInstance instance = entity.getAttribute(DofusAttributeRegistry.MOVEMENT_POINTS);
        return instance != null ? Math.max(0, (int) instance.getValue()) : 0;
    }

    /** How full its bar is, from 0 to 1, partialTick for the client drawing it. */
    public static float fill(LivingEntity entity, float partialTick) {
        State state = entity.getAttachedOrElse(STATE, FULL);
        // from another world with a later time: as if it had just changed
        float elapsed = Math.max(0, entity.level().getGameTime() - state.gameTime() + partialTick);
        int max = max(entity);
        if (state.spending() && max > 0) {
            return Math.max(0, state.fill() - elapsed / (SPRINT_TICKS_PER_POINT * max));
        }
        return Math.min(1, state.fill() + elapsed / FILL_TICKS);
    }

    /**
     * Its points taken off for a while by a spell (see DofusEffectRegistry.MOVEMENT_POINTS_LOSS): the last sectors of
     * its bar are locked, it has that many points less while the effect lasts.
     */
    public static int locked(LivingEntity entity) {
        return Math.min(max(entity), DofusEffectRegistry.pointsTakenOff(entity, DofusEffectRegistry.MOVEMENT_POINTS_LOSS));
    }

    /** The whole points it has: its sectors filled, less the ones locked. */
    public static int available(LivingEntity entity) {
        return Math.max(0, Mth.floor(fill(entity, 0) * max(entity) + 1e-4f) - locked(entity));
    }

    /** Whether some of its bar is left to spend, above the points locked. */
    private static boolean hasPointsLeft(LivingEntity entity) {
        return fill(entity, 0) * max(entity) > locked(entity);
    }

    /** Whether sprinting spends its points: in a fight, not in creative mode. */
    public static boolean isSpentBySprint(Player player) {
        return Fights.isInFight(player) && !ActionPoints.isFree(player);
    }

    /** Whether it can start a sprint: always out of a fight, with a whole point in one. */
    public static boolean canStartSprint(Player player) {
        return !isSpentBySprint(player) || available(player) >= 1;
    }

    /** Whether it has to stop sprinting: no point left in a fight, the ones locked aside. */
    public static boolean isExhausted(Player player) {
        return isSpentBySprint(player) && !hasPointsLeft(player);
    }

    /**
     * Starts or stops spending the points of a player as it sprints or not, on the server. Out of points, it stops
     * sprinting (its client stops it too, see LocalPlayerMixin). The points locked are never spent.
     */
    private static void update(ServerPlayer player) {
        State state = player.getAttachedOrElse(STATE, FULL);
        float fill = fill(player, 0);
        boolean left = hasPointsLeft(player);
        boolean spending = player.isSprinting() && isSpentBySprint(player) && max(player) > 0 && left;
        if (spending != state.spending()) {
            player.setAttached(STATE, new State(fill, player.level().getGameTime(), spending));
        }
        if (player.isSprinting() && isSpentBySprint(player) && !left) {
            player.setSprinting(false);
        }
    }

    /**
     * The movement speed of a mob with these movement points, at which it runs with a speed modifier of 1:
     * {@link #MOB_BLOCKS_PER_SECOND} per point. Its other gaits are shares of it, see {@link #gait}.
     */
    public static double mobSpeed(double movementPoints) {
        return Math.sqrt(Math.max(0, movementPoints) * MOB_BLOCKS_PER_SECOND / 20 / GROUND_FACTOR);
    }

    /**
     * The speed modifier to give the navigation of a Dofus mob for it to move at this share of its running speed: 1
     * runs, 0.4 strolls at 40 % of it. Its gaits all slow down together when it loses movement points. On the ground a
     * mob moves as fast as the square of its speed modifier, hence the root.
     */
    public static double gait(double shareOfRun) {
        return Math.sqrt(Math.max(0, shareOfRun));
    }
}
