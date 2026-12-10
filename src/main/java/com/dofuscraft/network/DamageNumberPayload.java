package com.dofuscraft.network;

import com.dofuscraft.Characteristic;
import com.dofuscraft.DofusCraft;
import com.dofuscraft.spell.DamageOverTime;
import io.netty.buffer.ByteBuf;
import net.fabricmc.fabric.api.networking.v1.PlayerLookup;
import net.fabricmc.fabric.api.networking.v1.ServerPlayNetworking;
import net.minecraft.network.RegistryFriendlyByteBuf;
import net.minecraft.network.codec.ByteBufCodecs;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.network.protocol.common.custom.CustomPacketPayload;
import net.minecraft.resources.Identifier;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.util.Mth;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.entity.LivingEntity;

import java.util.Map;
import java.util.WeakHashMap;

/**
 * What a Dofus mob or a player lost, for the players around to see above it (a player doesn't see its own): its health,
 * bigger the more of its maximum health it was ({@code ratio}) and apart when it was a critical hit, or its action or
 * movement points taken off by a spell (see PointsRemoval).
 */
public record DamageNumberPayload(int entityId, Kind kind, int points, float ratio, boolean critical) implements CustomPacketPayload {
    public static final Type<DamageNumberPayload> TYPE = new Type<>(Identifier.fromNamespaceAndPath(DofusCraft.MOD_ID, "damage_number"));
    public static final StreamCodec<RegistryFriendlyByteBuf, DamageNumberPayload> CODEC = StreamCodec.composite(
            ByteBufCodecs.VAR_INT, DamageNumberPayload::entityId,
            Kind.STREAM_CODEC, DamageNumberPayload::kind,
            ByteBufCodecs.VAR_INT, DamageNumberPayload::points,
            ByteBufCodecs.FLOAT, DamageNumberPayload::ratio,
            ByteBufCodecs.BOOL, DamageNumberPayload::critical,
            DamageNumberPayload::new);

    /** What it lost. */
    public enum Kind {
        HEALTH,
        ACTION_POINTS,
        MOVEMENT_POINTS;

        private static final StreamCodec<ByteBuf, Kind> STREAM_CODEC = ByteBufCodecs.idMapper(id -> values()[id], Kind::ordinal);
    }

    // on the server, the game time of a critical hit about to be dealt to an entity, see markCriticalHit
    private static final Map<LivingEntity, Long> CRITICAL_HITS = new WeakHashMap<>();

    /** The damage the entity takes next, during this tick, is a critical hit: shown as such. On the server. */
    public static void markCriticalHit(LivingEntity target) {
        CRITICAL_HITS.put(target, target.level().getGameTime());
    }

    /**
     * Shows the health an entity just lost, if it did, on the server: what it really lost from healthBefore, after its
     * armor and without what was beyond its health, counted like the health shown (rounded up). Not what a state dealing
     * damage over time takes off bit by bit (see DamageOverTime): only its health bar goes down.
     */
    public static void healthLost(LivingEntity victim, float healthBefore) {
        Long criticalTime = CRITICAL_HITS.remove(victim);
        float healthAfter = Math.max(victim.getHealth(), 0);
        // the source of what it just lost: vanilla keeps it whenever the hurt took some health
        DamageSource source = victim.getLastDamageSource();
        if (healthAfter < healthBefore && (source == null || !DamageOverTime.isDamageOverTime(source))) {
            int points = Math.max(1, Mth.ceil(healthBefore) - Mth.ceil(healthAfter));
            boolean critical = criticalTime != null && criticalTime == victim.level().getGameTime();
            send(victim, Kind.HEALTH, points, (healthBefore - healthAfter) / victim.getMaxHealth(), critical);
        }
    }

    /** Shows the action or movement points an entity lost to a spell, on the server. */
    public static void pointsLost(LivingEntity victim, Characteristic points, int lost) {
        send(victim, points == Characteristic.ACTION_POINTS ? Kind.ACTION_POINTS : Kind.MOVEMENT_POINTS, lost, 0, false);
    }

    private static void send(LivingEntity victim, Kind kind, int points, float ratio, boolean critical) {
        DamageNumberPayload payload = new DamageNumberPayload(victim.getId(), kind, points, ratio, critical);
        // the players seeing it, never itself
        for (ServerPlayer player : PlayerLookup.tracking(victim)) {
            if (player != victim) {
                ServerPlayNetworking.send(player, payload);
            }
        }
    }

    @Override
    public Type<DamageNumberPayload> type() {
        return TYPE;
    }
}
