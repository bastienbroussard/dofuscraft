package com.dofuscraft.particle;

import com.mojang.brigadier.StringReader;
import com.mojang.brigadier.exceptions.CommandSyntaxException;
import com.mojang.serialization.Codec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import net.minecraft.network.PacketByteBuf;
import net.minecraft.particle.ParticleEffect;
import net.minecraft.particle.ParticleType;
import net.minecraft.registry.Registries;

import java.util.Locale;

/**
 * Purely visual shockwave: rings that distort the air as they expand, and a screen shake for players close to it.
 * Test it in game with {@code /particle dofuscraft:shockwave <radius> <strength> <duration> <shake> <waves> <interval> ~ ~ ~}.
 *
 * @param radius   radius reached by a ring, in blocks
 * @param strength how much a ring distorts the image (1 is a clear but subtle distortion)
 * @param duration ticks for a ring to reach its radius
 * @param shake    screen shake for a player right next to it (0 to 1), fading out up to 32 blocks
 * @param waves    number of rings
 * @param interval ticks between two rings
 */
public record ShockwaveParticleEffect(float radius, float strength, int duration, float shake, int waves, int interval)
        implements ParticleEffect {

    @SuppressWarnings("deprecation")
    public static final ParticleEffect.Factory<ShockwaveParticleEffect> FACTORY = new ParticleEffect.Factory<>() {
        @Override
        public ShockwaveParticleEffect read(ParticleType<ShockwaveParticleEffect> type, StringReader reader) throws CommandSyntaxException {
            reader.expect(' ');
            float radius = reader.readFloat();
            reader.expect(' ');
            float strength = reader.readFloat();
            reader.expect(' ');
            int duration = reader.readInt();
            reader.expect(' ');
            float shake = reader.readFloat();
            reader.expect(' ');
            int waves = reader.readInt();
            reader.expect(' ');
            int interval = reader.readInt();
            return new ShockwaveParticleEffect(radius, strength, duration, shake, waves, interval);
        }

        @Override
        public ShockwaveParticleEffect read(ParticleType<ShockwaveParticleEffect> type, PacketByteBuf buf) {
            return new ShockwaveParticleEffect(buf.readFloat(), buf.readFloat(), buf.readVarInt(), buf.readFloat(), buf.readVarInt(), buf.readVarInt());
        }
    };

    public static final Codec<ShockwaveParticleEffect> CODEC = RecordCodecBuilder.create(instance -> instance.group(
            Codec.FLOAT.fieldOf("radius").forGetter(ShockwaveParticleEffect::radius),
            Codec.FLOAT.fieldOf("strength").forGetter(ShockwaveParticleEffect::strength),
            Codec.INT.fieldOf("duration").forGetter(ShockwaveParticleEffect::duration),
            Codec.FLOAT.fieldOf("shake").forGetter(ShockwaveParticleEffect::shake),
            Codec.INT.fieldOf("waves").forGetter(ShockwaveParticleEffect::waves),
            Codec.INT.fieldOf("interval").forGetter(ShockwaveParticleEffect::interval)
    ).apply(instance, ShockwaveParticleEffect::new));

    // always spawned: the shake must be felt even with particles turned down
    public static final ParticleType<ShockwaveParticleEffect> TYPE = new ParticleType<>(true, FACTORY) {
        @Override
        public Codec<ShockwaveParticleEffect> getCodec() {
            return CODEC;
        }
    };

    @Override
    public ParticleType<?> getType() {
        return TYPE;
    }

    @Override
    public void write(PacketByteBuf buf) {
        buf.writeFloat(this.radius);
        buf.writeFloat(this.strength);
        buf.writeVarInt(this.duration);
        buf.writeFloat(this.shake);
        buf.writeVarInt(this.waves);
        buf.writeVarInt(this.interval);
    }

    @Override
    public String asString() {
        return String.format(Locale.ROOT, "%s %.2f %.2f %d %.2f %d %d", Registries.PARTICLE_TYPE.getId(TYPE),
                this.radius, this.strength, this.duration, this.shake, this.waves, this.interval);
    }
}
