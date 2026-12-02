package com.dofuscraft;

import com.dofuscraft.fight.Fights;
import net.fabricmc.fabric.api.event.lifecycle.v1.ServerTickEvents;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.level.gamerules.GameRules;

/**
 * The players get their health back little by little, whatever their hunger (FoodDataMixin takes its regeneration
 * away): all of it in a minute, out of a fight (see Fights) and once they haven't been hurt for a few seconds. Not with
 * the natural regeneration game rule off. The Dofus mobs heal the same way out of a fight (see DofusMobEntity).
 */
public final class HealthRegeneration {
    // the whole bar comes back in a minute, a bit at a time
    private static final int FULL_TICKS = 1200;
    public static final int INTERVAL_TICKS = 5;
    // not right after a hurt out of a fight (by a vanilla mob, a fall...): only once it hasn't been hurt for 5 seconds
    private static final int DELAY_TICKS = 100;

    private HealthRegeneration() {
    }

    public static void register() {
        ServerTickEvents.END_LEVEL_TICK.register(level -> {
            if (level.getGameTime() % INTERVAL_TICKS != 0 || !level.getGameRules().get(GameRules.NATURAL_HEALTH_REGENERATION)) {
                return;
            }
            for (ServerPlayer player : level.players()) {
                if (player.isAlive() && !Fights.isInFight(player) && player.getLastDamageSource(DELAY_TICKS) == null) {
                    heal(player);
                }
            }
        });
    }

    /** What comes back every {@link #INTERVAL_TICKS}: all its health in a minute. */
    public static void heal(LivingEntity entity) {
        if (entity.getHealth() > 0 && entity.getHealth() < entity.getMaxHealth()) {
            entity.heal(entity.getMaxHealth() * INTERVAL_TICKS / FULL_TICKS);
        }
    }
}
