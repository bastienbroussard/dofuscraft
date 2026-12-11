package com.dofuscraft.spell;

import com.dofuscraft.DofusCraft;
import com.dofuscraft.registry.DofusEffectRegistry;
import net.fabricmc.fabric.api.attachment.v1.AttachmentRegistry;
import net.fabricmc.fabric.api.attachment.v1.AttachmentSyncPredicate;
import net.fabricmc.fabric.api.attachment.v1.AttachmentType;
import net.minecraft.core.Holder;
import net.minecraft.network.RegistryFriendlyByteBuf;
import net.minecraft.network.codec.ByteBufCodecs;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.resources.Identifier;
import net.minecraft.util.Mth;
import net.minecraft.world.effect.MobEffect;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.entity.LivingEntity;

import java.util.ArrayList;
import java.util.List;

/**
 * The states of Dofus on each creature (DofusEffectRegistry), for the clients to show them above the mobs, emptying with
 * the time left (see MobLabels): Minecraft only tells a player its own effects. Sent as they change only: the clients
 * count the time down themselves.
 */
public final class CreatureStates {
    // never changed in place but replaced by a new list, so that the change is sent to the players around
    private static final AttachmentType<List<State>> STATES = AttachmentRegistry.create(
            Identifier.fromNamespaceAndPath(DofusCraft.MOD_ID, "states"),
            builder -> builder.syncWith(State.STREAM_CODEC.apply(ByteBufCodecs.list()), AttachmentSyncPredicate.all()));
    // its end moved by more than this many ticks: not only a creature ticked a bit late
    private static final int MOVED = 5;

    private CreatureStates() {
    }

    /** Called by the common initializer: the attachment must exist before any entity is loaded. */
    public static void register() {
    }

    /** The states on the creature, in the order it got them, on both sides. */
    public static List<State> of(LivingEntity creature) {
        return creature.getAttachedOrElse(STATES, List.of());
    }

    /**
     * The effects of the creature changed, on the server (see LivingEntityMixin): a new state after the others, one given
     * again at its place.
     */
    public static void update(LivingEntity creature) {
        List<State> before = of(creature);
        List<State> states = new ArrayList<>();
        for (State state : before) {
            MobEffectInstance effect = creature.getEffect(state.effect);
            if (effect != null) {
                states.add(state.updated(effect, creature.level().getGameTime()));
            }
        }
        // the ones got in the same tick in the order of the tiles of the player (see StatesHud)
        for (Holder<MobEffect> holder : DofusEffectRegistry.states()) {
            MobEffectInstance effect = creature.getEffect(holder);
            if (effect != null && before.stream().noneMatch(state -> effect.is(state.effect))) {
                states.add(State.given(effect, creature.level().getGameTime()));
            }
        }
        if (states.isEmpty()) {
            creature.removeAttached(STATES);
        } else if (!states.equals(before)) {
            creature.setAttached(STATES, List.copyOf(states));
        }
    }

    /** A state: its strength, the game time it ends at, and how many ticks it lasts in all since it was given, 0 if for ever. */
    public record State(Holder<MobEffect> effect, int amplifier, long end, int duration) {
        private static final StreamCodec<RegistryFriendlyByteBuf, State> STREAM_CODEC = StreamCodec.composite(
                MobEffect.STREAM_CODEC, State::effect,
                ByteBufCodecs.VAR_INT, State::amplifier,
                ByteBufCodecs.VAR_LONG, State::end,
                ByteBufCodecs.VAR_INT, State::duration,
                State::new);

        private static State given(MobEffectInstance effect, long time) {
            return effect.isInfiniteDuration() ? new State(effect.getEffect(), effect.getAmplifier(), 0, 0)
                    : new State(effect.getEffect(), effect.getAmplifier(), time + effect.getDuration(), effect.getDuration());
        }

        /** The same, unless it was given again (stronger, weaker or for longer) or cut short since. */
        private State updated(MobEffectInstance effect, long time) {
            State now = given(effect, time);
            if (now.amplifier != this.amplifier || (now.duration == 0) != (this.duration == 0) || now.end > this.end + MOVED) {
                return now;
            }
            return now.end < this.end - MOVED ? new State(this.effect, this.amplifier, now.end, this.duration) : this;
        }

        /** How much of its time it has left, from 1 when given to 0 as it ends. */
        public float left(long time, float partialTick) {
            return this.duration == 0 ? 1 : Mth.clamp((this.end - time - partialTick) / this.duration, 0, 1);
        }
    }
}
