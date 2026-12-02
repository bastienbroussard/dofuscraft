package com.dofuscraft.entity;

import net.minecraft.world.entity.projectile.Projectile;
import net.minecraft.world.phys.Vec3;

/** Throws a projectile of Minecraft in an arc, so that it lands where wanted. */
public final class ProjectileArc {
    // thrown entities keep this part of their speed every tick in the air
    private static final double DRAG = 0.99;

    private ProjectileArc() {
    }

    /**
     * Speed to give a thrown entity with this gravity so that it lands on {@code to} after {@code ticks} ticks. Each
     * tick its speed loses the gravity, is multiplied by the drag d, then it moves by it (see ThrowableProjectile#tick):
     * after t ticks it went v * C - g * d / (1 - d) * (t - C), with C = d * (1 - d^t) / (1 - d).
     */
    public static Vec3 launchVelocity(Vec3 from, Vec3 to, int ticks, double gravity) {
        double carry = DRAG * (1 - Math.pow(DRAG, ticks)) / (1 - DRAG);
        double fall = gravity * DRAG / (1 - DRAG) * (ticks - carry);
        Vec3 distance = to.subtract(from);
        return new Vec3(distance.x / carry, (distance.y + fall) / carry, distance.z / carry);
    }

    /**
     * Throws a projectile at this speed, into its world. The clients fly it from the packet that spawns it, like the
     * server does: its type sends them nothing more while it flies (noUpdateInterval, see DofusEntityRegistry). The
     * clients are never on the very tick of the server, a position sent in flight would make it jump.
     */
    public static void launch(Projectile projectile, Vec3 velocity) {
        projectile.setDeltaMovement(velocity);
        // what it looks like goes with that packet: left to send, it would go on the next tick, with its position
        projectile.getEntityData().packDirty();
        projectile.level().addFreshEntity(projectile);
    }
}
