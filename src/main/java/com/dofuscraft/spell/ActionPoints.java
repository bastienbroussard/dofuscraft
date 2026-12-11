package com.dofuscraft.spell;

import com.dofuscraft.DofusCraft;
import com.dofuscraft.registry.DofusAttributeRegistry;
import com.dofuscraft.registry.DofusEffectRegistry;
import net.fabricmc.fabric.api.attachment.v1.AttachmentRegistry;
import net.fabricmc.fabric.api.attachment.v1.AttachmentSyncPredicate;
import net.fabricmc.fabric.api.attachment.v1.AttachmentType;
import net.minecraft.ChatFormatting;
import net.minecraft.network.RegistryFriendlyByteBuf;
import net.minecraft.network.chat.Component;
import net.minecraft.network.codec.ByteBufCodecs;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.resources.Identifier;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.attributes.AttributeInstance;
import net.minecraft.world.entity.player.Player;

import java.util.function.Consumer;

/**
 * The action points (PA) of the players and the Dofus mobs, spent to cast spells. They come back over time on a bar cut in as many
 * sectors as the player has points: each sector filled is a point to spend. The bar always fills at the same speed, so
 * that the more points, the faster each comes back. Spells are free in creative mode.
 * <p>
 * Kept as how full the bar was at a game time: both sides work out how full it is now from it, and the server only
 * sends it to the player when points are spent. Not saved: the bar is full on joining and after respawning.
 */
public final class ActionPoints {
    // the whole bar fills in 6 seconds, whatever the number of points
    public static final int FILL_TICKS = 120;

    private record State(float fill, long gameTime) {
        private static final StreamCodec<RegistryFriendlyByteBuf, State> STREAM_CODEC = StreamCodec.composite(
                ByteBufCodecs.FLOAT, State::fill,
                ByteBufCodecs.VAR_LONG, State::gameTime,
                State::new);
    }

    private static final State FULL = new State(1, 0);
    private static final AttachmentType<State> STATE = AttachmentRegistry.create(
            Identifier.fromNamespaceAndPath(DofusCraft.MOD_ID, "action_points"),
            builder -> builder.initializer(() -> FULL).syncWith(State.STREAM_CODEC, AttachmentSyncPredicate.targetOnly()));

    /** Called on the client when a spell is refused for want of points, to show it. */
    public static Consumer<Player> refused = player -> { };

    private ActionPoints() {
    }

    /** Registers the state of the players, by loading this class. */
    public static void register() {
    }

    /** How many points the entity has when its bar is full: none if it can't have any. */
    public static int max(LivingEntity entity) {
        AttributeInstance instance = entity.getAttribute(DofusAttributeRegistry.ACTION_POINTS);
        return instance != null ? Math.max(0, (int) instance.getValue()) : 0;
    }

    /** How full its bar is, from 0 to 1, partialTick for the client drawing it. */
    public static float fill(LivingEntity entity, float partialTick) {
        State state = entity.getAttachedOrElse(STATE, FULL);
        // from another world with a later time: as if it had just been spent
        float elapsed = Math.max(0, entity.level().getGameTime() - state.gameTime() + partialTick);
        return Math.min(1, state.fill() + elapsed / FILL_TICKS);
    }

    /**
     * Its points taken off for a while by a spell (see DofusEffectRegistry.ACTION_POINTS_LOSS): the last sectors of
     * its bar are locked, it has that many points less while the effect lasts.
     */
    public static int locked(LivingEntity entity) {
        return Math.min(max(entity), DofusEffectRegistry.pointsTakenOff(entity, DofusEffectRegistry.ACTION_POINTS_LOSS));
    }

    /** The points it can spend: its sectors filled, less the ones locked. */
    public static int available(LivingEntity entity) {
        return Math.max(0, Mth.floor(fill(entity, 0) * max(entity) + 1e-4f) - locked(entity));
    }

    /** A player in creative mode. */
    public static boolean isFree(LivingEntity entity) {
        return entity instanceof Player player && player.getAbilities().instabuild;
    }

    public static boolean canAfford(LivingEntity entity, int cost) {
        return isFree(entity) || available(entity) >= cost;
    }

    /**
     * Spends points if it has enough, on the server (the client only checks): the sectors being filled keep filling
     * from where they were.
     */
    public static boolean spend(LivingEntity entity, int cost) {
        if (isFree(entity) || cost == 0) {
            return true;
        }
        int max = max(entity);
        if (max == 0 || available(entity) < cost) {
            return false;
        }
        if (!entity.level().isClientSide()) {
            entity.setAttached(STATE, new State(fill(entity, 0) - (float) cost / max, entity.level().getGameTime()));
            // Poison Sauvage of the wild sunflower burns for each point spent
            Poisons.onActionPointsSpent(entity, cost);
        }
        return true;
    }

    /** Gives points back, up to its whole bar, on the server: the ones a Xélor gets for a Téléfrag, or steals. */
    public static void give(LivingEntity entity, int points) {
        int max = max(entity);
        if (max > 0 && points > 0) {
            entity.setAttached(STATE, new State(Math.min(1, fill(entity, 0) + (float) points / max), entity.level().getGameTime()));
        }
    }

    /** The line of the tooltip of a spell giving what it costs. */
    public static Component costTooltip(int cost) {
        return Component.translatable("dofuscraft.spell.action_points", cost).withStyle(ChatFormatting.BLUE);
    }
}
