package com.dofuscraft.render.effect;

import net.minecraft.client.Minecraft;
import net.minecraft.client.player.LocalPlayer;
import net.minecraft.world.entity.LivingEntity;

/**
 * When the player of this client was last hit, as the server tells (its damage event, sent before the health it leaves
 * him): his health going down shakes him only then, not for the pulses of a state dealing damage over time, which come
 * with no hit (see DamageOverTimeHurtMixin and LocalPlayerHurtFlashMixin).
 */
public final class HurtFlash {
    // the health is sent at the end of the tick of the player on the server, the hit as it happens: a tick or two apart
    private static final long HIT_TICKS = 3;
    private static long lastHit = -HIT_TICKS - 1;

    private HurtFlash() {
    }

    /** A hit on this creature, told by the server. */
    public static void hit(LivingEntity entity) {
        if (entity == Minecraft.getInstance().player) {
            lastHit = entity.level().getGameTime();
        }
    }

    /** Whether the player was hit lately, his health going down for that. */
    public static boolean hitLately(LocalPlayer player) {
        return player.level().getGameTime() - lastHit <= HIT_TICKS;
    }
}
