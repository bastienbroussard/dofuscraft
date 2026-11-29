package com.dofuscraft.particle;

import com.dofuscraft.DofusCraft;
import com.mojang.brigadier.StringReader;
import com.mojang.brigadier.exceptions.CommandSyntaxException;
import com.mojang.serialization.Codec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import net.minecraft.entity.Entity;
import net.minecraft.network.PacketByteBuf;
import net.minecraft.particle.ParticleEffect;
import net.minecraft.particle.ParticleType;
import net.minecraft.registry.Registries;
import net.minecraft.util.Identifier;
import net.minecraft.util.math.Vec3d;
import net.minecraft.world.World;
import software.bernie.geckolib.core.animatable.GeoAnimatable;
import software.bernie.geckolib.core.animation.AnimationController;

import java.util.Locale;

/**
 * Plays a Snowstorm effect (from {@code assets/<namespace>/snowstorm/}) at a position, optionally attached to an entity.
 * Works like any particle: {@code world.addParticle}, {@code serverWorld.spawnParticles} or in game with
 * {@code /particle dofuscraft:snowstorm dofuscraft:hand ~ ~ ~}.
 *
 * @param entityId the entity the emitter follows and stops with, or {@link #NO_ENTITY}
 */
public record SnowstormParticleEffect(Identifier effect, int entityId) implements ParticleEffect {
    public static final int NO_ENTITY = -1;

    @SuppressWarnings("deprecation")
    public static final ParticleEffect.Factory<SnowstormParticleEffect> FACTORY = new ParticleEffect.Factory<>() {
        @Override
        public SnowstormParticleEffect read(ParticleType<SnowstormParticleEffect> type, StringReader reader) throws CommandSyntaxException {
            reader.expect(' ');
            return new SnowstormParticleEffect(Identifier.fromCommandInput(reader), NO_ENTITY);
        }

        @Override
        public SnowstormParticleEffect read(ParticleType<SnowstormParticleEffect> type, PacketByteBuf buf) {
            return new SnowstormParticleEffect(buf.readIdentifier(), buf.readVarInt());
        }
    };

    public static final Codec<SnowstormParticleEffect> CODEC = RecordCodecBuilder.create(instance -> instance.group(
            Identifier.CODEC.fieldOf("effect").forGetter(SnowstormParticleEffect::effect),
            Codec.INT.optionalFieldOf("entity", NO_ENTITY).forGetter(SnowstormParticleEffect::entityId)
    ).apply(instance, SnowstormParticleEffect::new));

    // the emitter always spawns, the particles it emits follow the client particle settings
    public static final ParticleType<SnowstormParticleEffect> TYPE = new ParticleType<>(true, FACTORY) {
        @Override
        public Codec<SnowstormParticleEffect> getCodec() {
            return CODEC;
        }
    };

    /**
     * GeckoLib handler for the particle keyframes made in Blockbench: plays the effect named in the keyframe on the
     * animated entity. A name without namespace, like {@code hand}, means {@code dofuscraft:hand}.
     */
    public static <T extends GeoAnimatable> AnimationController.ParticleKeyframeHandler<T> keyframeHandler() {
        return event -> {
            if (event.getAnimatable() instanceof Entity entity) {
                spawn(entity, event.getKeyframeData().getEffect());
            }
        };
    }

    /** Plays an effect on an entity, client side (does nothing on the server). */
    public static void spawn(Entity entity, String effect) {
        Identifier id = effectId(effect);
        if (id != null) {
            entity.getWorld().addParticle(new SnowstormParticleEffect(id, entity.getId()), entity.getX(), entity.getY(), entity.getZ(), 0, 0, 0);
        }
    }

    /** Plays an effect at a position, attached to nothing, client side (does nothing on the server). */
    public static void spawnAt(World world, String effect, Vec3d position) {
        Identifier id = effectId(effect);
        if (id != null) {
            world.addParticle(new SnowstormParticleEffect(id, NO_ENTITY), position.x, position.y, position.z, 0, 0, 0);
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

    @Override
    public void write(PacketByteBuf buf) {
        buf.writeIdentifier(this.effect);
        buf.writeVarInt(this.entityId);
    }

    @Override
    public String asString() {
        return Registries.PARTICLE_TYPE.getId(TYPE) + " " + this.effect;
    }
}
