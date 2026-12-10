package com.dofuscraft.particle;

import com.dofuscraft.DofusCraft;
import com.dofuscraft.network.ScaledParticlesPayload;
import net.fabricmc.fabric.api.networking.v1.ServerPlayNetworking;
import net.minecraft.core.particles.ParticleOptions;
import net.minecraft.network.protocol.Packet;
import net.minecraft.network.protocol.game.ClientboundLevelParticlesPacket;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.projectile.Projectile;
import org.jetbrains.annotations.Nullable;

import java.util.function.Supplier;

/**
 * How big the particles being made are, 1 being their normal size: the size of what makes them, never the one of who
 * looks at them. A player made tiny by the Baguette Rikiki (see Miniature), an insect of the Cache de Kankreblath, the
 * spells they cast, make particles an eighth as big, as fast and as heavy; a candle, a torch, a creature of normal size
 * make them as usual, even next to a tiny player.
 * <p>
 * The particles take the size set on the thread making them:
 * <ul>
 * <li>while an entity ticks, on the server and on the clients, the size of that entity (see #of), and on a client while
 * it plays one of its events (death, hurt...) or its critical hits: what the creatures do, their spells cast from their
 * ticks, what flies (the arrows of the Cra...);</li>
 * <li>on the server, while the packets of a player are handled and while he ticks, his size: his spells, his attacks,
 * his landings;</li>
 * <li>set by the code making them with #run or #send, e.g. a spell striking later, from a tick of the server, at the size
 * of its caster, or a decor of the Cache meant to make tiny particles;</li>
 * <li>the blocks (torches, candles, campfires...) and everything else make them at their normal size.</li>
 * </ul>
 * The particles the server sends at another size carry it to the clients (see ScaledParticlesPayload), which shrink
 * them as they make them (see ParticleEngineMixin): their size, their speed and their gravity, and for a Snowstorm effect
 * its whole emitter. Where they start is left to the code making them, already times the size.
 */
public final class ParticleScale {
    /**
     * An entity that is not living but has a size of its own, its particles as big: e.g. a magic arrow as small as the
     * one who shot it (see SpellArrowEntity).
     */
    public interface Sized {
        float getScale();
    }

    // the size set on each thread (the server, the client), 1 when none is
    private static final ThreadLocal<float[]> CURRENT = ThreadLocal.withInitial(() -> new float[]{1f});

    private ParticleScale() {
    }

    /** The size of the particles made now on this thread. */
    public static float current() {
        return CURRENT.get()[0];
    }

    /** Makes the particles the action makes that many times their normal size, on this thread. */
    public static void run(float scale, Runnable action) {
        float previous = begin(scale);
        try {
            action.run();
        } finally {
            end(previous);
        }
    }

    /** Like #run, for an action giving something back. */
    public static <T> T get(float scale, Supplier<T> action) {
        float previous = begin(scale);
        try {
            return action.get();
        } finally {
            end(previous);
        }
    }

    /**
     * Like #run without an action, for what runs often (the ticks of the entities): the particles made from now on are
     * that many times their normal size, until #end is given back what this gives, in a finally.
     */
    public static float begin(float scale) {
        float[] current = CURRENT.get();
        float previous = current[0];
        current[0] = scale;
        return previous;
    }

    /** Ends #begin: the particles made from now on are as big as before it, previous. */
    public static void end(float previous) {
        CURRENT.get()[0] = previous;
    }

    /**
     * Sends particles to the players around like ServerLevel#sendParticles, that many times their normal size: the size
     * of the one casting the spell making them, say. Their spread is the one given, already times the size.
     */
    public static int send(ServerLevel level, float scale, ParticleOptions particle, double x, double y, double z, int count,
                           double xDist, double yDist, double zDist, double speed) {
        return get(scale, () -> level.sendParticles(particle, x, y, z, count, xDist, yDist, zDist, speed));
    }

    /**
     * How big the particles an entity makes are: its size for a living one (a tiny player, an insect), the one of a
     * Sized entity, the one of who threw a projectile of the mod (they are made as big as their thrower: the bombs of a
     * tiny Rogue, the toothpicks of the insects...), else 1, the vanilla ones included: they keep their size.
     */
    public static float of(@Nullable Entity entity) {
        if (entity instanceof LivingEntity living) {
            return living.getScale();
        }
        if (entity instanceof Sized sized) {
            return sized.getScale();
        }
        if (entity instanceof Projectile projectile && DofusCraft.MOD_ID.equals(EntityType.getKey(entity.getType()).getNamespace())
                && projectile.getOwner() instanceof LivingEntity owner) {
            return owner.getScale();
        }
        return 1f;
    }

    /**
     * The packet of particles sent to a player by the server, carrying the size they are made at now if it is not their
     * normal one (see ServerLevelParticleScaleMixin).
     */
    public static Packet<?> carried(ServerPlayer player, Packet<?> packet) {
        float scale = current();
        if (scale == 1f || !(packet instanceof ClientboundLevelParticlesPacket particles)
                || !ServerPlayNetworking.canSend(player, ScaledParticlesPayload.TYPE)) {
            return packet;
        }
        return ServerPlayNetworking.createClientboundPacket(new ScaledParticlesPayload(scale, particles));
    }
}
