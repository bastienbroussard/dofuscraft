package com.dofuscraft.particle;

import com.dofuscraft.DofusCraft;
import com.mojang.serialization.Codec;
import com.mojang.serialization.MapCodec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import net.fabricmc.fabric.api.particle.v1.FabricParticleTypes;
import net.minecraft.core.particles.ParticleOptions;
import net.minecraft.core.particles.ParticleType;
import net.minecraft.network.RegistryFriendlyByteBuf;
import net.minecraft.network.codec.ByteBufCodecs;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.resources.Identifier;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.Vec3;
import org.jetbrains.annotations.Nullable;
import software.bernie.geckolib.animatable.GeoAnimatable;
import software.bernie.geckolib.animation.AnimationController;
import software.bernie.geckolib.cache.animation.keyframeevent.ParticleKeyframeData;

import java.util.Locale;

/**
 * Plays a Snowstorm effect (from {@code assets/<namespace>/snowstorm/}) at a position, optionally attached to an entity.
 * Works like any particle: {@code world.addParticle}, {@code serverWorld.spawnParticles} or in game with
 * {@code /particle dofuscraft:snowstorm{effect:"dofuscraft:hand"} ~ ~ ~}.
 *
 * @param entityId the entity the emitter follows and stops with, or {@link #NO_ENTITY}
 */
public record SnowstormParticleEffect(Identifier effect, int entityId) implements ParticleOptions {
    public static final int NO_ENTITY = -1;

    public static final MapCodec<SnowstormParticleEffect> CODEC = RecordCodecBuilder.mapCodec(instance -> instance.group(
            Identifier.CODEC.fieldOf("effect").forGetter(SnowstormParticleEffect::effect),
            Codec.INT.optionalFieldOf("entity", NO_ENTITY).forGetter(SnowstormParticleEffect::entityId)
    ).apply(instance, SnowstormParticleEffect::new));

    public static final StreamCodec<RegistryFriendlyByteBuf, SnowstormParticleEffect> PACKET_CODEC = StreamCodec.composite(
            Identifier.STREAM_CODEC, SnowstormParticleEffect::effect,
            ByteBufCodecs.VAR_INT, SnowstormParticleEffect::entityId,
            SnowstormParticleEffect::new);

    // the emitter always spawns, the particles it emits follow the client particle settings
    public static final ParticleType<SnowstormParticleEffect> TYPE = FabricParticleTypes.complex(true, CODEC, PACKET_CODEC);

    /**
     * GeckoLib handler for the particle keyframes made in Blockbench: plays the effect named in the keyframe on the
     * animated entity. A name without namespace, like {@code hand}, means {@code dofuscraft:hand}.
     */
    public static <T extends GeoAnimatable> AnimationController.KeyframeEventHandler<T, ParticleKeyframeData> keyframeHandler() {
        return event -> {
            if (event.animatable() instanceof Entity entity) {
                spawn(entity, event.keyframeData().getEffect());
            }
        };
    }

    /** Plays an effect on an entity, client side (does nothing on the server). */
    public static void spawn(Entity entity, String effect) {
        Identifier id = effectId(effect);
        if (id != null) {
            entity.level().addParticle(new SnowstormParticleEffect(id, entity.getId()), entity.getX(), entity.getY(), entity.getZ(), 0, 0, 0);
        }
    }

    /** Plays an effect at a position, attached to nothing, client side (does nothing on the server). */
    public static void spawnAt(Level world, String effect, Vec3 position) {
        spawnAt(world, effect, position, Vec3.ZERO);
    }

    /**
     * Plays an effect at a position, attached to nothing, client side, with a direction the effect can read as
     * variable.direction_x, _y and _z.
     */
    public static void spawnAt(Level world, String effect, Vec3 position, Vec3 direction) {
        Identifier id = effectId(effect);
        if (id != null) {
            world.addParticle(new SnowstormParticleEffect(id, NO_ENTITY), position.x, position.y, position.z,
                    direction.x, direction.y, direction.z);
        }
    }

    /**
     * Plays an effect for the players around, from the server, attached to an entity or to nothing (null), with a
     * direction the effect can read as variable.direction_x, _y and _z (e.g. "direction" of its emitter shape).
     */
    public static void spawn(ServerLevel world, String effect, Vec3 position, @Nullable Entity attachedTo, Vec3 direction) {
        Identifier id = effectId(effect);
        if (id != null) {
            // with a count of 0 the speed is sent as it is: the client gets the direction as the speed of the particle
            world.sendParticles(new SnowstormParticleEffect(id, attachedTo != null ? attachedTo.getId() : NO_ENTITY),
                    position.x, position.y, position.z, 0, direction.x, direction.y, direction.z, 1);
        }
    }

    /**
     * Like {@link #spawn(ServerLevel, String, Vec3, Entity, Vec3)} attached to nothing, for the players around but
     * one: e.g. the one who plays it on its own client, where it knows better where to play it.
     */
    public static void spawnForOthers(ServerLevel world, String effect, Vec3 position, Vec3 direction, Entity except) {
        Identifier id = effectId(effect);
        if (id == null) {
            return;
        }
        SnowstormParticleEffect particle = new SnowstormParticleEffect(id, NO_ENTITY);
        for (ServerPlayer player : world.players()) {
            if (player != except) {
                world.sendParticles(player, particle, false, false, position.x, position.y, position.z, 0,
                        direction.x, direction.y, direction.z, 1);
            }
        }
    }

    /** A name without namespace, like {@code hand}, means {@code dofuscraft:hand}. */
    private static Identifier effectId(String effect) {
        String name = effect.toLowerCase(Locale.ROOT);
        Identifier id = Identifier.tryParse(name.contains(":") ? name : DofusCraft.MOD_ID + ":" + name);
        if (id == null) {
            DofusCraft.LOGGER.warn("Invalid Snowstorm effect name '{}'", effect);
        }
        return id;
    }

    @Override
    public ParticleType<?> getType() {
        return TYPE;
    }
}
