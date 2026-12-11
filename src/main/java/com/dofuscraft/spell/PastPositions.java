package com.dofuscraft.spell;

import com.dofuscraft.Miniature;
import net.fabricmc.fabric.api.event.lifecycle.v1.ServerTickEvents;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.phys.Vec3;

import java.util.ArrayDeque;
import java.util.ArrayList;
import java.util.Deque;
import java.util.List;
import java.util.Map;
import java.util.WeakHashMap;

/**
 * Where the creatures around the Xélors were these last seconds, for Gelure to send them back there (see XelorSpells): in
 * Dofus a creature has a previous cell, here the way it came by, kept a step at a time. Only around the players carrying
 * spells of the Xélor. On the server.
 */
public final class PastPositions {
    // looked at every few ticks, around each Xélor, this far; kept that long
    private static final int EVERY_TICKS = 4;
    private static final double AROUND = 32;
    private static final int KEPT_TICKS = 200;
    // nearer than this to the last place it was seen at, in its size: it didn't move
    private static final double STILL = 0.1;

    /** A place a creature got to at a game time, and stayed at until the next one. */
    public record Past(Vec3 at, long since) {
    }

    private static final Map<LivingEntity, Deque<Past>> PAST = new WeakHashMap<>();

    private PastPositions() {
    }

    public static void register() {
        ServerTickEvents.END_SERVER_TICK.register(server -> {
            if (server.getTickCount() % EVERY_TICKS != 0) {
                return;
            }
            PAST.keySet().removeIf(creature -> !creature.isAlive() || creature.isRemoved());
            for (ServerPlayer player : server.getPlayerList().getPlayers()) {
                if (player.isSpectator() || !player.getInventory().contains(XelorSpells::isXelorSpell)) {
                    continue;
                }
                for (LivingEntity creature : player.level().getEntitiesOfClass(LivingEntity.class,
                        player.getBoundingBox().inflate(AROUND), entity -> entity.isAlive() && !entity.isSpectator())) {
                    see(creature);
                }
            }
        });
    }

    private static void see(LivingEntity creature) {
        long time = creature.level().getGameTime();
        Deque<Past> past = PAST.computeIfAbsent(creature, unused -> new ArrayDeque<>());
        Vec3 at = creature.position();
        double still = STILL * Miniature.scale(creature);
        if (past.isEmpty() || past.getLast().at().distanceToSqr(at) > still * still) {
            past.addLast(new Past(at, time));
        }
        // the place it was at that long ago is the last one it got to before then
        while (past.size() > 1 && secondOf(past).since() < time - KEPT_TICKS) {
            past.removeFirst();
        }
    }

    private static Past secondOf(Deque<Past> past) {
        Past first = past.removeFirst();
        Past second = past.peekFirst();
        past.addFirst(first);
        return second;
    }

    /** Where the creature was, the last place first: not the one it is at now. */
    public static List<Past> of(LivingEntity creature) {
        Deque<Past> past = PAST.get(creature);
        return past != null ? new ArrayList<>(past).reversed() : List.of();
    }

    /** A spell took the creature from there to where it is now: its way starts again from there. */
    public static void taken(LivingEntity creature, Vec3 from) {
        long time = creature.level().getGameTime();
        Deque<Past> past = new ArrayDeque<>();
        past.addLast(new Past(from, time - 1));
        past.addLast(new Past(creature.position(), time));
        PAST.put(creature, past);
    }
}
