package com.dofuscraft.particle.snowstorm;

import com.dofuscraft.molang.MolangContext;
import com.dofuscraft.molang.MolangExpression;
import com.dofuscraft.particle.ParticleScale;
import com.dofuscraft.particle.SnowstormParticleEffect;
import net.fabricmc.api.EnvType;
import net.fabricmc.api.Environment;
import net.minecraft.client.Minecraft;
import net.minecraft.client.multiplayer.ClientLevel;
import net.minecraft.client.particle.NoRenderParticle;
import net.minecraft.client.particle.Particle;
import net.minecraft.client.particle.ParticleProvider;
import net.minecraft.server.level.ParticleStatus;
import net.minecraft.util.RandomSource;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.phys.AABB;
import org.jetbrains.annotations.Nullable;
import org.joml.Vector3d;

/**
 * Invisible particle running a {@link SnowstormEffect} emitter: it spawns {@link SnowstormParticle}s according to the
 * effect's rate, lifetime and shape components. When attached to an entity, it follows it and stops with it.
 * <p>
 * The whole effect is scale times its size in the file (see ParticleScale): where its particles start, their size, their
 * speed and their motion, as if it were played in a world that many times smaller. That size is the one it is made at
 * (see ParticleEngineMixin), else the one of the entity it is attached to.
 */
@Environment(EnvType.CLIENT)
public class SnowstormEmitter extends NoRenderParticle {
    static final double SECONDS_PER_TICK = 1.0 / 20.0;
    // emitters attached to nothing would loop forever otherwise
    private static final int MAX_UNATTACHED_TICKS = 20 * 30;
    // particles are not spawned for an emitter farther than that from the camera
    private static final double MAX_SPAWN_DISTANCE = 64.0;

    static final String EMITTER_AGE = "variable.emitter_age";
    static final String[] DIRECTION = {"variable.direction_x", "variable.direction_y", "variable.direction_z"};
    // blocks per second the emitter moved during the last tick, following its entity: e.g. to spread a trail along
    // the way a fast entity went since the last tick
    static final String[] EMITTER_VELOCITY = {"variable.emitter_velocity_x", "variable.emitter_velocity_y", "variable.emitter_velocity_z"};
    static final String EMITTER_LIFETIME = "variable.emitter_lifetime";
    static final String[] EMITTER_RANDOMS = {
            "variable.emitter_random_1", "variable.emitter_random_2", "variable.emitter_random_3", "variable.emitter_random_4"
    };

    final SnowstormEffect effect;
    final MolangContext context = new MolangContext();
    @Nullable
    private final Entity entity;
    // how many times its size in the file it is played
    private float scale;

    private double emitterAge = 0;
    private double loopStart = 0;
    private double activeTime;
    private double sleepTime;
    private boolean wasActive = false;
    private double spawnAccumulator = 0;
    private int liveParticles = 0;

    public SnowstormEmitter(ClientLevel world, double x, double y, double z, SnowstormEffect effect, @Nullable Entity entity) {
        this(world, x, y, z, effect, entity, 0, 0, 0);
    }

    /**
     * @param directionX a direction given with the effect (the speed of the particle in world.addParticle and
     *                   ServerLevel.sendParticles with a count of 0), normalized and readable by the effect as
     *                   variable.direction_x, _y and _z, e.g. for "direction" in its emitter shape
     */
    public SnowstormEmitter(ClientLevel world, double x, double y, double z, SnowstormEffect effect, @Nullable Entity entity,
                            double directionX, double directionY, double directionZ) {
        super(world, x, y, z);
        this.effect = effect;
        this.entity = entity;
        this.scale = ParticleScale.of(entity);
        this.lifetime = Integer.MAX_VALUE;

        for (String random : EMITTER_RANDOMS) {
            this.context.set(random, this.random.nextDouble());
        }
        double length = Math.sqrt(directionX * directionX + directionY * directionY + directionZ * directionZ);
        double scale = length > 1e-6 ? 1 / length : 0;
        this.context.set(DIRECTION[0], directionX * scale);
        this.context.set(DIRECTION[1], directionY * scale);
        this.context.set(DIRECTION[2], directionZ * scale);
        this.context.set(EMITTER_AGE, 0);
        this.effect.emitterCreation.evaluate(this.context);
        this.startLoop();
    }

    /** Plays the effect that many times its size in the file: called as it is made, before it emits anything. */
    public void setScale(float scale) {
        this.scale = scale;
    }

    float getScale() {
        return this.scale;
    }

    private void startLoop() {
        this.activeTime = this.effect.activeTime.evaluate(this.context);
        this.sleepTime = this.effect.sleepTime.evaluate(this.context);
        this.context.set(EMITTER_LIFETIME, this.activeTime);
    }

    @Override
    public void tick() {
        if (this.entity != null) {
            if (this.entity.isRemoved()) {
                this.remove();
                return;
            }
            double lastX = this.x, lastY = this.y, lastZ = this.z;
            this.setPos(this.entity.getX(), this.entity.getY(), this.entity.getZ());
            // in the blocks of the effect: a tiny arrow flies as many times slower, its trail is as many times shorter
            double perSecond = SECONDS_PER_TICK * this.scale;
            this.context.set(EMITTER_VELOCITY[0], (this.x - lastX) / perSecond);
            this.context.set(EMITTER_VELOCITY[1], (this.y - lastY) / perSecond);
            this.context.set(EMITTER_VELOCITY[2], (this.z - lastZ) / perSecond);
        } else if (this.effect.lifetimeType != SnowstormEffect.LifetimeType.ONCE && this.age > MAX_UNATTACHED_TICKS) {
            this.remove();
            return;
        }

        this.context.set(EMITTER_AGE, this.emitterAge);
        for (SnowstormCurve curve : this.effect.curves) {
            curve.apply(this.context);
        }
        this.effect.emitterUpdate.evaluate(this.context);

        boolean active;
        boolean newLoop = false;
        switch (this.effect.lifetimeType) {
            case ONCE -> {
                if (this.emitterAge >= this.activeTime) {
                    this.remove();
                    return;
                }
                active = true;
            }
            case LOOPING -> {
                if (this.emitterAge - this.loopStart >= this.activeTime + this.sleepTime) {
                    this.loopStart = this.emitterAge;
                    this.startLoop();
                    newLoop = true;
                }
                active = this.emitterAge - this.loopStart < this.activeTime;
            }
            default -> {
                if (this.effect.expiration.test(this.context)) {
                    this.remove();
                    return;
                }
                active = this.effect.activation.test(this.context);
            }
        }

        if (active) {
            // instant emitters fire once per activation
            this.emit(!this.wasActive || newLoop);
        }
        this.wasActive = active;

        this.emitterAge += SECONDS_PER_TICK;
        this.age++;
    }

    private void emit(boolean justActivated) {
        int count = switch (this.effect.rateType) {
            case INSTANT -> justActivated ? (int) this.effect.rateAmount.evaluate(this.context) : 0;
            case STEADY -> {
                this.spawnAccumulator += this.effect.rateAmount.evaluate(this.context) * SECONDS_PER_TICK;
                int steady = (int) this.spawnAccumulator;
                this.spawnAccumulator -= steady;
                yield Math.min(steady, (int) this.effect.maxParticles.evaluate(this.context) - this.liveParticles);
            }
            case MANUAL -> 0;
        };
        if (count <= 0) {
            return;
        }

        Minecraft client = Minecraft.getInstance();
        if (client.gameRenderer.mainCamera().position().distanceToSqr(this.x, this.y, this.z) > MAX_SPAWN_DISTANCE * MAX_SPAWN_DISTANCE) {
            return;
        }
        ParticleStatus mode = client.options.particles().get();
        if (mode == ParticleStatus.MINIMAL) {
            return;
        }

        for (int i = 0; i < count; i++) {
            // same odds as vanilla particles with the "decreased" setting
            if (mode == ParticleStatus.DECREASED && this.random.nextInt(3) == 0) {
                continue;
            }
            client.particleEngine.add(new SnowstormParticle(this.level, this));
            this.liveParticles++;
        }
    }

    void onParticleRemoved() {
        this.liveParticles--;
    }

    double getX() {
        return this.x;
    }

    double getY() {
        return this.y;
    }

    double getZ() {
        return this.z;
    }

    /**
     * Picks where a new particle starts, relative to the emitter, and its direction (normalized, or zero).
     * Evaluated with the particle's context so the shape can use its random variables. In blocks of the world: the shape
     * times the scale of the effect, but the box of an entity as it is.
     */
    void sampleShape(MolangContext context, Vector3d position, Vector3d direction) {
        SnowstormEffect e = this.effect;
        Vector3d offset = evaluate(e.shapeOffset, context, new Vector3d()).mul(this.scale);
        position.zero();

        switch (e.shapeType) {
            case SPHERE -> {
                double radius = e.shapeRadius.evaluate(context);
                randomUnit(position);
                position.mul(e.surfaceOnly ? radius : radius * Math.cbrt(this.random.nextDouble()));
            }
            case BOX -> this.sampleBox(evaluate(e.halfDimensions, context, new Vector3d()), position);
            case DISC -> {
                Vector3d normal = evaluate(e.planeNormal, context, new Vector3d());
                if (normal.lengthSquared() < 1e-9) {
                    normal.set(0, 1, 0);
                }
                normal.normalize();
                // two axes of the disc plane
                Vector3d u = Math.abs(normal.y) < 0.99 ? new Vector3d(0, 1, 0).cross(normal) : new Vector3d(1, 0, 0).cross(normal);
                u.normalize();
                Vector3d v = new Vector3d(normal).cross(u);
                double angle = this.random.nextDouble() * Math.PI * 2;
                double radius = e.shapeRadius.evaluate(context);
                double distance = e.surfaceOnly ? radius : radius * Math.sqrt(this.random.nextDouble());
                position.set(u.mul(Math.cos(angle) * distance)).add(v.mul(Math.sin(angle) * distance));
            }
            case ENTITY_AABB -> {
                if (this.entity != null) {
                    AABB box = this.entity.getBoundingBox();
                    this.sampleBox(new Vector3d(box.getXsize() / 2, box.getYsize() / 2, box.getZsize() / 2), position);
                    offset.add(0, box.getYsize() / 2, 0);
                }
            }
            default -> {
                // point and custom: the offset is the position
            }
        }

        switch (e.directionType) {
            case OUTWARDS -> direction.set(position);
            case INWARDS -> direction.set(position).negate();
            case CUSTOM -> evaluate(e.customDirection, context, direction);
        }
        if (direction.lengthSquared() > 1e-12) {
            direction.normalize();
        } else if (e.directionType != SnowstormEffect.DirectionType.CUSTOM) {
            // a point has no outside: any direction
            randomUnit(direction);
        }

        if (e.shapeType != SnowstormEffect.ShapeType.ENTITY_AABB) {
            position.mul(this.scale);
        }
        position.add(offset);
    }

    private void sampleBox(Vector3d half, Vector3d position) {
        position.set(
                (this.random.nextDouble() * 2 - 1) * half.x,
                (this.random.nextDouble() * 2 - 1) * half.y,
                (this.random.nextDouble() * 2 - 1) * half.z);
        if (this.effect.surfaceOnly) {
            double sign = this.random.nextBoolean() ? 1 : -1;
            switch (this.random.nextInt(3)) {
                case 0 -> position.x = sign * half.x;
                case 1 -> position.y = sign * half.y;
                default -> position.z = sign * half.z;
            }
        }
    }

    private void randomUnit(Vector3d out) {
        do {
            out.set(this.random.nextDouble() * 2 - 1, this.random.nextDouble() * 2 - 1, this.random.nextDouble() * 2 - 1);
        } while (out.lengthSquared() > 1 || out.lengthSquared() < 1e-6);
        out.normalize();
    }

    static Vector3d evaluate(MolangExpression[] vector, MolangContext context, Vector3d out) {
        return out.set(vector[0].evaluate(context), vector[1].evaluate(context), vector[2].evaluate(context));
    }

    @Environment(EnvType.CLIENT)
    public static class Factory implements ParticleProvider<SnowstormParticleEffect> {
        @Override
        public Particle createParticle(SnowstormParticleEffect parameters, ClientLevel world, double x, double y, double z,
                                       double velocityX, double velocityY, double velocityZ, RandomSource random) {
            SnowstormEffect effect = SnowstormEffects.INSTANCE.get(parameters.effect());
            if (effect == null) {
                return null;
            }
            Entity entity = parameters.entityId() != SnowstormParticleEffect.NO_ENTITY ? world.getEntity(parameters.entityId()) : null;
            return new SnowstormEmitter(world, x, y, z, effect, entity, velocityX, velocityY, velocityZ);
        }
    }
}
