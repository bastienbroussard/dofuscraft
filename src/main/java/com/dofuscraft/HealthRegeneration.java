package com.dofuscraft;

import net.fabricmc.fabric.api.event.lifecycle.v1.ServerTickEvents;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.level.gamerules.GameRules;

/**
 * The players get their health back little by little, whatever their hunger (FoodDataMixin takes its regeneration
 * away): all of it in a minute, once they haven't been hurt for a few seconds. Not with the natural regeneration game
 * rule off.
 */
public final class HealthRegeneration {
    // the whole bar comes back in a minute, a bit at a time
    private static final int FULL_TICKS = 1200;
    private static final int INTERVAL_TICKS = 5;
    // not while fighting: only once it hasn't been hurt for 5 seconds
    private static final int DELAY_TICKS = 100;

    private HealthRegeneration() {
    }

    public static void register() {
        ServerTickEvents.END_LEVEL_TICK.register(level -> {
            if (level.getGameTime() % INTERVAL_TICKS != 0 || !level.getGameRules().get(GameRules.NATURAL_HEALTH_REGENERATION)) {
                return;
            }
            for (ServerPlayer player : level.players()) {
                if (player.isAlive() && player.isHurt() && player.getLastDamageSource(DELAY_TICKS) == null) {
                    player.heal(player.getMaxHealth() * INTERVAL_TICKS / FULL_TICKS);
                }
            }
        });
    }
}
