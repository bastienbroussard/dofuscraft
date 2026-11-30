package com.dofuscraft.particle;

import com.dofuscraft.DofusCraft;
import com.mojang.serialization.Codec;
import com.mojang.serialization.MapCodec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import net.fabricmc.fabric.api.particle.v1.FabricParticleTypes;
import net.minecraft.entity.Entity;
import net.minecraft.network.RegistryByteBuf;
import net.minecraft.network.codec.PacketCodec;
import net.minecraft.network.codec.PacketCodecs;
import net.minecraft.particle.ParticleEffect;
import net.minecraft.particle.ParticleType;
import net.minecraft.server.network.ServerPlayerEntity;
import net.minecraft.server.world.ServerWorld;
import net.minecraft.util.Identifier;
import net.minecraft.util.math.Vec3d;
import net.minecraft.world.World;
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
public record SnowstormParticleEffect(Identifier effect, int entityId) implements ParticleEffect {
    public static final int NO_ENTITY = -1;

    public static final MapCodec<SnowstormParticleEffect> CODEC = RecordCodecBuilder.mapCodec(instance -> instance.group(
            Identifier.CODEC.fieldOf("effect").forGetter(SnowstormParticleEffect::effect),
            Codec.INT.optionalFieldOf("entity", NO_ENTITY).forGetter(SnowstormParticleEffect::entityId)
    ).apply(instance, SnowstormParticleEffect::new));

    public static final PacketCodec<RegistryByteBuf, SnowstormParticleEffect> PACKET_CODEC = PacketCodec.tuple(
            Identifier.PACKET_CODEC, SnowstormParticleEffect::effect,
            PacketCodecs.VAR_INT, SnowstormParticleEffect::entityId,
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
            entity.getEntityWorld().addParticleClient(new SnowstormParticleEffect(id, entity.getId()), entity.getX(), entity.getY(), entity.getZ(), 0, 0, 0);
        }
    }

    /** Plays an effect at a position, attached to nothing, client side (does nothing on the server). */
    public static void spawnAt(World world, String effect, Vec3d position) {
        spawnAt(world, effect, position, Vec3d.ZERO);
    }

    /**
     * Plays an effect at a position, attached to nothing, client side, with a direction the effect can read as
     * variable.direction_x, _y and _z.
     */
    public static void spawnAt(World world, String effect, Vec3d position, Vec3d direction) {
        Identifier id = effectId(effect);
        if (id != null) {
            world.addParticleClient(new SnowstormParticleEffect(id, NO_ENTITY), position.x, position.y, position.z,
                    direction.x, direction.y, direction.z);
        }
    }

    /**
     * Plays an effect for the players around, from the server, attached to an entity or to nothing (null), with a
     * direction the effect can read as variable.direction_x, _y and _z (e.g. "direction" of its emitter shape).
     */
    public static void spawn(ServerWorld world, String effect, Vec3d position, @Nullable Entity attachedTo, Vec3d direction) {
        Identifier id = effectId(effect);
        if (id != null) {
            // with a count of 0 the speed is sent as it is: the client gets the direction as the speed of the particle
            world.spawnParticles(new SnowstormParticleEffect(id, attachedTo != null ? attachedTo.getId() : NO_ENTITY),
                    position.x, position.y, position.z, 0, direction.x, direction.y, direction.z, 1);
        }
    }

    /**
     * Like {@link #spawn(ServerWorld, String, Vec3d, Entity, Vec3d)} attached to nothing, for the players around but
     * one: e.g. the one who plays it on its own client, where it knows better where to play it.
     */
    public static void spawnForOthers(ServerWorld world, String effect, Vec3d position, Vec3d direction, Entity except) {
        Identifier id = effectId(effect);
        if (id == null) {
            return;
        }
        SnowstormParticleEffect particle = new SnowstormParticleEffect(id, NO_ENTITY);
        for (ServerPlayerEntity player : world.getPlayers()) {
            if (player != except) {
                world.spawnParticles(player, particle, false, false, position.x, position.y, position.z, 0,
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
