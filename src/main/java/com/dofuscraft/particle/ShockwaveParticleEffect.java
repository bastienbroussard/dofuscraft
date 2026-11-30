package com.dofuscraft.particle;

import com.mojang.serialization.Codec;
import com.mojang.serialization.MapCodec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import net.fabricmc.fabric.api.particle.v1.FabricParticleTypes;
import net.minecraft.core.particles.ParticleOptions;
import net.minecraft.core.particles.ParticleType;
import net.minecraft.network.RegistryFriendlyByteBuf;
import net.minecraft.network.codec.ByteBufCodecs;
import net.minecraft.network.codec.StreamCodec;

/**
 * Purely visual shockwave: rings that distort the air as they expand, and a screen shake for players close to it.
 * Test it in game with
 * {@code /particle dofuscraft:shockwave{radius:6,strength:1,duration:20,shake:0.5,waves:2,interval:6} ~ ~ ~}.
 *
 * @param radius   radius reached by a ring, in blocks
 * @param strength how much a ring distorts the image (1 is a clear but subtle distortion)
 * @param duration ticks for a ring to reach its radius
 * @param shake    screen shake for a player right next to it (0 to 1), fading out up to 32 blocks
 * @param waves    number of rings
 * @param interval ticks between two rings
 */
public record ShockwaveParticleEffect(float radius, float strength, int duration, float shake, int waves, int interval)
        implements ParticleOptions {

    public static final MapCodec<ShockwaveParticleEffect> CODEC = RecordCodecBuilder.mapCodec(instance -> instance.group(
            Codec.FLOAT.fieldOf("radius").forGetter(ShockwaveParticleEffect::radius),
            Codec.FLOAT.fieldOf("strength").forGetter(ShockwaveParticleEffect::strength),
            Codec.INT.fieldOf("duration").forGetter(ShockwaveParticleEffect::duration),
            Codec.FLOAT.fieldOf("shake").forGetter(ShockwaveParticleEffect::shake),
            Codec.INT.fieldOf("waves").forGetter(ShockwaveParticleEffect::waves),
            Codec.INT.fieldOf("interval").forGetter(ShockwaveParticleEffect::interval)
    ).apply(instance, ShockwaveParticleEffect::new));

    public static final StreamCodec<RegistryFriendlyByteBuf, ShockwaveParticleEffect> PACKET_CODEC = StreamCodec.composite(
            ByteBufCodecs.FLOAT, ShockwaveParticleEffect::radius,
            ByteBufCodecs.FLOAT, ShockwaveParticleEffect::strength,
            ByteBufCodecs.VAR_INT, ShockwaveParticleEffect::duration,
            ByteBufCodecs.FLOAT, ShockwaveParticleEffect::shake,
            ByteBufCodecs.VAR_INT, ShockwaveParticleEffect::waves,
            ByteBufCodecs.VAR_INT, ShockwaveParticleEffect::interval,
            ShockwaveParticleEffect::new);

    // always spawned: the shake must be felt even with particles turned down
    public static final ParticleType<ShockwaveParticleEffect> TYPE = FabricParticleTypes.complex(true, CODEC, PACKET_CODEC);

    @Override
    public ParticleType<?> getType() {
        return TYPE;
    }
}
