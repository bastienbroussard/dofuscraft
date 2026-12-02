package com.dofuscraft.fight;

import com.dofuscraft.entity.DofusMobEntity;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.player.Player;
import org.jetbrains.annotations.Nullable;

import java.util.ArrayList;
import java.util.Collections;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.UUID;

/**
 * A fight between Dofus mobs and players, in the open world: no walls, but a zone that moves with its mobs, the
 * {@link Fights#ZONE_RADIUS} blocks around each of them. A player takes part in it while in that zone, or for
 * {@link Fights#BLOW_TICKS} after exchanging a blow with one of its mobs (an arrow from afar counts), or after one of
 * them spotted it. Its mobs are the ones in the zone when it started: no other joins it later. See {@link Fights}.
 */
public final class Fight {
    private final ServerLevel level;
    private final List<DofusMobEntity> mobs = new ArrayList<>();
    // the game time of the last blow exchanged with each player, or of when a mob spotted it
    private final Map<UUID, Long> blows = new HashMap<>();

    Fight(ServerLevel level) {
        this.level = level;
    }

    public ServerLevel level() {
        return this.level;
    }

    /** Its mobs still in it. */
    public List<DofusMobEntity> mobs() {
        return Collections.unmodifiableList(this.mobs);
    }

    void add(DofusMobEntity mob) {
        this.mobs.add(mob);
        mob.setFight(this);
    }

    void remove(DofusMobEntity mob) {
        this.mobs.remove(mob);
        if (mob.getFight() == this) {
            mob.setFight(null);
        }
    }

    /** Takes out the mobs dead, gone (unloaded, killed) or in another world. */
    void removeGone() {
        for (DofusMobEntity mob : List.copyOf(this.mobs)) {
            if (!mob.isAlive() || mob.isRemoved() || mob.level() != this.level) {
                this.remove(mob);
            }
        }
    }

    /** A blow exchanged with the player, or a mob of the fight spotted it: it takes part for the next 10 seconds. */
    void engage(Player player) {
        this.blows.put(player.getUUID(), this.level.getGameTime());
    }

    /** Forgets its blows, e.g. once it died: back in the fight only by coming into the zone, or by a new blow. */
    void forget(Player player) {
        this.blows.remove(player.getUUID());
    }

    /**
     * Whether the player takes part in it: in the zone of one of its mobs, or a blow exchanged in the last 10 seconds.
     * Only a player who can fight (see {@link Fights#canFight}), in the world of the fight.
     */
    public boolean hasParticipant(Player player) {
        if (player.level() != this.level || !Fights.canFight(player)) {
            return false;
        }
        Long blow = this.blows.get(player.getUUID());
        if (blow != null && this.level.getGameTime() - blow < Fights.BLOW_TICKS) {
            return true;
        }
        for (DofusMobEntity mob : this.mobs) {
            if (mob.distanceToSqr(player) <= Fights.ZONE_RADIUS * Fights.ZONE_RADIUS) {
                return true;
            }
        }
        return false;
    }

    /** The players taking part in it. */
    public List<ServerPlayer> participants() {
        List<ServerPlayer> participants = new ArrayList<>();
        for (ServerPlayer player : this.level.players()) {
            if (this.hasParticipant(player)) {
                participants.add(player);
            }
        }
        return participants;
    }

    /** The player of the fight closest to this entity, null without any. */
    @Nullable
    public ServerPlayer closestParticipant(Entity entity) {
        ServerPlayer closest = null;
        for (ServerPlayer player : this.participants()) {
            if (closest == null || player.distanceToSqr(entity) < closest.distanceToSqr(entity)) {
                closest = player;
            }
        }
        return closest;
    }

    /** No one takes part anymore: its mobs go back to exploring, with the wounds they got. */
    void end() {
        for (DofusMobEntity mob : List.copyOf(this.mobs)) {
            this.remove(mob);
            mob.onFightLeft();
        }
        this.blows.clear();
    }
}
