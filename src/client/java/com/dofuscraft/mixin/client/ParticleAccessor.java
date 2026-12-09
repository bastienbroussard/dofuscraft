package com.dofuscraft.mixin.client;

import net.minecraft.client.particle.Particle;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.gen.Accessor;

/** The speed and the gravity of a particle, to shrink them with it (see ParticleEngineMixin). */
@Mixin(Particle.class)
public interface ParticleAccessor {
    @Accessor("xd")
    double dofuscraft$getXd();

    @Accessor("yd")
    double dofuscraft$getYd();

    @Accessor("zd")
    double dofuscraft$getZd();

    @Accessor("gravity")
    float dofuscraft$getGravity();

    @Accessor("gravity")
    void dofuscraft$setGravity(float gravity);

    @Accessor("x")
    double dofuscraft$getX();

    @Accessor("y")
    double dofuscraft$getY();

    @Accessor("z")
    double dofuscraft$getZ();
}
