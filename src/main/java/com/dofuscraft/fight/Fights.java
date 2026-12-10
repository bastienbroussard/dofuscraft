package com.dofuscraft.fight;

import com.dofuscraft.DofusCraft;
import com.dofuscraft.entity.DofusMobEntity;
import net.fabricmc.fabric.api.attachment.v1.AttachmentRegistry;
import net.fabricmc.fabric.api.attachment.v1.AttachmentSyncPredicate;
import net.fabricmc.fabric.api.attachment.v1.AttachmentType;
import net.fabricmc.fabric.api.entity.event.v1.ServerLivingEntityEvents;
import net.fabricmc.fabric.api.event.Event;
import net.fabricmc.fabric.api.event.EventFactory;
import net.fabricmc.fabric.api.event.lifecycle.v1.ServerLifecycleEvents;
import net.fabricmc.fabric.api.event.lifecycle.v1.ServerTickEvents;
import net.minecraft.network.codec.ByteBufCodecs;
import net.minecraft.resources.Identifier;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.entity.player.Player;

import java.util.ArrayList;
import java.util.HashSet;
import java.util.Iterator;
import java.util.List;
import java.util.Set;
import java.util.UUID;

/**
 * The fights against the Dofus mobs, in place of the fights of Dofus on a map of their own. A player gets into a fight
 * by hitting a Dofus mob (from afar too), by being spotted by an aggressive one (each mob sees as far as its AI says),
 * or by coming into the zone of a fight going on: the same {@link #ZONE_RADIUS} around every mob of a fight, moving with
 * it. A mob that starts a fight brings into it all the Dofus mobs of its zone not fighting yet, so that a group defends
 * itself even when one of them only is attacked; mobs coming by later stay out of it. Anyone can join a fight going on.
 * <p>
 * A player leaves the fight once out of the zone of all its mobs, with no blow exchanged with them for
 * {@link #BLOW_TICKS}: a mob chases a player of its fight wherever it goes, until the player loses it. Dying gets it out
 * of the fight too. A fight with no players left ends, and its mobs go back to exploring with their wounds (they heal
 * like the players out of a fight). When a mob dies, its experience goes to the players of its fight, shared by the
 * formulas of Dofus (see PlayerLevel).
 * <p>
 * A player in a fight is in fight mode ({@link #isInFight}, also known by its client): no health coming back; as he gets
 * into it and out of it, {@link #ENTERED} and {@link #LEFT}. Only players in survival or adventure fight. Fights are not
 * saved: a mob unloaded leaves its fight.
 */
public final class Fights {
    /** The zone of a fight: this many blocks around each of its mobs, the same for all. */
    public static final double ZONE_RADIUS = 16;
    /** A player stays in a fight this long after a blow exchanged with one of its mobs, wherever it is. */
    public static final int BLOW_TICKS = 200;
    // the players in fight mode are worked out this often
    private static final int UPDATE_INTERVAL = 5;

    /** Whether a player is in a fight, known by its client too. */
    public static final AttachmentType<Boolean> IN_FIGHT = AttachmentRegistry.create(
            Identifier.fromNamespaceAndPath(DofusCraft.MOD_ID, "in_fight"),
            builder -> builder.initializer(() -> false).syncWith(ByteBufCodecs.BOOL.cast(), AttachmentSyncPredicate.targetOnly()));

    /** A player who wasn't fighting gets into a fight, on the server: as the first blow lands, or as he is spotted. */
    public static final Event<Change> ENTERED = changes();
    /** A player isn't in any fight anymore, on the server: its mobs dead, or lost. Not told when he dies. */
    public static final Event<Change> LEFT = changes();

    private static final List<Fight> FIGHTS = new ArrayList<>();

    private Fights() {
    }

    /** A player gets into a fight, or out of it. */
    @FunctionalInterface
    public interface Change {
        void onChange(ServerPlayer player);
    }

    private static Event<Change> changes() {
        return EventFactory.createArrayBacked(Change.class, listeners -> player -> {
            for (Change listener : listeners) {
                listener.onChange(player);
            }
        });
    }

    public static void register() {
        ServerTickEvents.END_SERVER_TICK.register(Fights::update);
        // a mob hitting a player: by its bite, its charge, its rocks, its shockwaves...
        ServerLivingEntityEvents.AFTER_DAMAGE.register((entity, source, baseDamage, damage, blocked) -> {
            if (entity instanceof ServerPlayer player && source.getEntity() instanceof DofusMobEntity mob) {
                engage(mob, player);
            }
        });
        ServerLivingEntityEvents.AFTER_DEATH.register((entity, source) -> {
            if (entity instanceof ServerPlayer player) {
                FIGHTS.forEach(fight -> fight.forget(player));
                player.setAttached(IN_FIGHT, false);
            }
        });
        ServerLifecycleEvents.SERVER_STOPPED.register(server -> FIGHTS.clear());
    }

    /** Players fight when alive, in survival or adventure. */
    public static boolean canFight(Player player) {
        return player.isAlive() && !player.isCreative() && !player.isSpectator();
    }

    /** Whether the player is in a fight: on the server, and on its own client. */
    public static boolean isInFight(Player player) {
        return player.getAttachedOrElse(IN_FIGHT, false);
    }

    /**
     * The player and the mob exchanged a blow, or the mob spotted the player: the player is in the fight of the mob for
     * {@link #BLOW_TICKS} at least. A mob not fighting yet starts a fight with all the Dofus mobs of its zone not
     * fighting yet, which turn on the players of the fight (see DofusMobEntity#onFightJoined); the mob itself picks its
     * target. Nothing for a player who can't fight.
     */
    public static void engage(DofusMobEntity mob, ServerPlayer player) {
        if (!canFight(player) || !mob.isAlive() || mob.isRemoved() || !(mob.level() instanceof ServerLevel level)
                || player.level() != level) {
            return;
        }
        Fight fight = mob.getFight();
        if (fight != null) {
            fight.engage(player);
            setInFight(player, true);
            return;
        }
        fight = new Fight(level);
        FIGHTS.add(fight);
        fight.add(mob);
        double radius = zoneRadius(mob);
        List<DofusMobEntity> joining = level.getEntitiesOfClass(DofusMobEntity.class, mob.getBoundingBox().inflate(radius),
                other -> other != mob && other.isAlive() && other.getFight() == null && other.distanceToSqr(mob) <= radius * radius);
        joining.forEach(fight::add);
        fight.engage(player);
        setInFight(player, true);
        joining.forEach(DofusMobEntity::onFightJoined);
    }

    private static void setInFight(ServerPlayer player, boolean inFight) {
        if (inFight != isInFight(player)) {
            player.setAttached(IN_FIGHT, inFight);
            (inFight ? ENTERED : LEFT).invoker().onChange(player);
        }
    }

    /**
     * The radius of the zone of a mob, at its size: the tiny insects of the Cache de Kankreblath (see Miniature) fight
     * in rooms an eighth as big, the other rooms of the attic around them staying out of their fight.
     */
    public static double zoneRadius(DofusMobEntity mob) {
        return ZONE_RADIUS * mob.getScale();
    }

    /**
     * Whether the player is in the zone of the mob: within its radius, and about its size (at most twice as big or
     * small), so that a player walking over the floor of the attic doesn't join the fight of the tiny ones under it,
     * nor a tiny one the fights of the mobs of the attic. A blow still gets him into any fight.
     */
    public static boolean isInZone(DofusMobEntity mob, Player player) {
        double radius = zoneRadius(mob);
        double sizes = player.getScale() / mob.getScale();
        return sizes <= 2 && sizes >= 0.5 && mob.distanceToSqr(player) <= radius * radius;
    }

    /** A mob summoned by another one joins its fight, turning on its closest player: nothing if it isn't fighting. */
    public static void join(DofusMobEntity summoned, DofusMobEntity summoner) {
        Fight fight = summoner.getFight();
        if (fight == null || summoned.getFight() != null) {
            return;
        }
        fight.add(summoned);
        summoned.onFightJoined();
    }

    /** The mob leaves its fight, e.g. as it dies. */
    public static void leave(DofusMobEntity mob) {
        Fight fight = mob.getFight();
        if (fight != null) {
            fight.remove(mob);
        }
    }

    /** Ends the fights with no player left, and tells the players whether they are in a fight. */
    private static void update(MinecraftServer server) {
        if (server.getTickCount() % UPDATE_INTERVAL != 0) {
            return;
        }
        Set<UUID> fighting = new HashSet<>();
        for (Iterator<Fight> iterator = FIGHTS.iterator(); iterator.hasNext(); ) {
            Fight fight = iterator.next();
            fight.removeGone();
            List<ServerPlayer> participants = fight.mobs().isEmpty() ? List.of() : fight.participants();
            if (participants.isEmpty()) {
                iterator.remove();
                fight.end();
            } else {
                participants.forEach(player -> fighting.add(player.getUUID()));
            }
        }
        for (ServerPlayer player : server.getPlayerList().getPlayers()) {
            setInFight(player, fighting.contains(player.getUUID()));
        }
    }
}
