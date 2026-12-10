package com.dofuscraft.particle.snowstorm;

import com.dofuscraft.molang.MolangContext;
import net.fabricmc.api.EnvType;
import net.fabricmc.api.Environment;
import net.minecraft.client.Camera;
import net.minecraft.client.multiplayer.ClientLevel;
import net.minecraft.client.particle.Particle;
import net.minecraft.client.particle.ParticleRenderType;
import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.util.ARGB;
import net.minecraft.util.LightCoordsUtil;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;
import org.joml.Matrix3f;
import org.joml.Quaternionf;
import org.joml.Vector3d;
import org.joml.Vector3f;

import java.util.List;

/**
 * One particle of a {@link SnowstormEffect}. Its velocity is in blocks per second like in Bedrock, and its
 * expressions are evaluated with its own variables on top of the emitter's. The blocks of the effect are scale blocks
 * of the world, the scale of its emitter (see SnowstormEmitter): its size, its speed, its motion are all times it.
 */
@Environment(EnvType.CLIENT)
public class SnowstormParticle extends Particle {
    static final String PARTICLE_AGE = "variable.particle_age";
    static final String PARTICLE_LIFETIME = "variable.particle_lifetime";
    static final String[] PARTICLE_RANDOMS = {
            "variable.particle_random_1", "variable.particle_random_2", "variable.particle_random_3", "variable.particle_random_4"
    };
    private static final double SECONDS_PER_TICK = SnowstormEmitter.SECONDS_PER_TICK;
    private static final Vector3f[] QUAD = {
            new Vector3f(-1, -1, 0), new Vector3f(-1, 1, 0), new Vector3f(1, 1, 0), new Vector3f(1, -1, 0)
    };

    private final SnowstormEmitter emitter;
    private final SnowstormEffect effect;
    // the blocks of the world in a block of the effect
    private final float scale;
    private final MolangContext context;
    private final double lifetimeSeconds;
    private double ageSeconds = 0;
    private final Vector3d velocity = new Vector3d();
    // last known direction, for the direction_* facing modes
    private final Vector3d direction = new Vector3d(1, 0, 0);
    private double rotation;
    private double prevRotation;
    private double rotationRate;
    private double killPlaneSide;

    // reused while rendering
    private final Vector3d vector = new Vector3d();
    private final Quaternionf orientation = new Quaternionf();
    private final Quaternionf cameraRotation = new Quaternionf();
    private final Vector3f[] corners = {new Vector3f(), new Vector3f(), new Vector3f(), new Vector3f()};
    private final float[] uvs = new float[4];
    private final float[] rgba = new float[4];
    private float red = 1;
    private float green = 1;
    private float blue = 1;
    private float alpha = 1;

    SnowstormParticle(ClientLevel world, SnowstormEmitter emitter) {
        super(world, emitter.getX(), emitter.getY(), emitter.getZ());
        this.emitter = emitter;
        this.effect = emitter.effect;
        this.scale = emitter.getScale();
        this.context = new MolangContext(emitter.context);
        this.hasPhysics = false;
        this.gravity = 0;
        this.lifetime = Integer.MAX_VALUE;

        for (String random : PARTICLE_RANDOMS) {
            this.context.set(random, this.random.nextDouble());
        }
        this.context.set(PARTICLE_AGE, 0);
        this.lifetimeSeconds = this.effect.maxLifetime.evaluate(this.context);
        this.context.set(PARTICLE_LIFETIME, this.lifetimeSeconds);
        this.applyCurves();

        Vector3d position = new Vector3d();
        Vector3d shapeDirection = new Vector3d();
        emitter.sampleShape(this.context, position, shapeDirection);
        this.setPos(emitter.getX() + position.x, emitter.getY() + position.y, emitter.getZ() + position.z);
        this.xo = this.x;
        this.yo = this.y;
        this.zo = this.z;

        // a number is the speed along the shape direction, a vector scales each axis of it
        if (this.effect.initialSpeed.length == 3) {
            this.velocity.set(
                    shapeDirection.x * this.effect.initialSpeed[0].evaluate(this.context),
                    shapeDirection.y * this.effect.initialSpeed[1].evaluate(this.context),
                    shapeDirection.z * this.effect.initialSpeed[2].evaluate(this.context));
        } else {
            this.velocity.set(shapeDirection).mul(this.effect.initialSpeed[0].evaluate(this.context));
        }
        this.velocity.mul(this.scale);
        if (shapeDirection.lengthSquared() > 0) {
            this.direction.set(shapeDirection);
        }

        this.rotation = this.prevRotation = this.effect.initialRotation.evaluate(this.context);
        this.rotationRate = this.effect.initialRotationRate.evaluate(this.context);
        if (this.effect.killPlane != null) {
            this.killPlaneSide = this.killPlaneValue();
        }
    }

    private void applyCurves() {
        for (SnowstormCurve curve : this.effect.curves) {
            curve.apply(this.context);
        }
    }

    @Override
    public void tick() {
        this.xo = this.x;
        this.yo = this.y;
        this.zo = this.z;
        this.prevRotation = this.rotation;

        this.context.set(PARTICLE_AGE, this.ageSeconds);
        if (this.ageSeconds >= this.lifetimeSeconds) {
            this.remove();
            return;
        }
        this.applyCurves();
        this.effect.particleUpdate.evaluate(this.context);
        if (this.effect.particleExpiration != null && this.effect.particleExpiration.test(this.context)) {
            this.remove();
            return;
        }

        this.updateMotion();
        if (!this.isAlive() || this.isKilledByEnvironment()) {
            this.remove();
            return;
        }

        this.ageSeconds += SECONDS_PER_TICK;
    }

    private void updateMotion() {
        SnowstormEffect e = this.effect;
        if (e.parametricPosition != null) {
            // the position is given relative to the emitter
            SnowstormEmitter.evaluate(e.parametricPosition, this.context, this.vector).mul(this.scale);
            this.setPos(this.emitter.getX() + this.vector.x, this.emitter.getY() + this.vector.y, this.emitter.getZ() + this.vector.z);
            this.velocity.set(this.x - this.xo, this.y - this.yo, this.z - this.zo).div(SECONDS_PER_TICK);
        } else {
            // dv/dt = acceleration - drag * v
            Vector3d acceleration = SnowstormEmitter.evaluate(e.linearAcceleration, this.context, this.vector).mul(this.scale);
            double drag = e.linearDrag.evaluate(this.context);
            this.velocity.add(
                    (acceleration.x - drag * this.velocity.x) * SECONDS_PER_TICK,
                    (acceleration.y - drag * this.velocity.y) * SECONDS_PER_TICK,
                    (acceleration.z - drag * this.velocity.z) * SECONDS_PER_TICK);
            this.moveBy(this.velocity.x * SECONDS_PER_TICK, this.velocity.y * SECONDS_PER_TICK, this.velocity.z * SECONDS_PER_TICK);
        }

        if (e.parametricDirection != null) {
            SnowstormEmitter.evaluate(e.parametricDirection, this.context, this.vector);
            if (this.vector.lengthSquared() > 1e-12) {
                this.direction.set(this.vector).normalize();
            }
        } else if (this.velocity.length() > e.minSpeedThreshold * this.scale) {
            this.direction.set(this.velocity).normalize();
        }

        if (e.parametricRotation != null) {
            this.rotation = e.parametricRotation.evaluate(this.context);
        } else {
            double acceleration = e.rotationAcceleration.evaluate(this.context);
            double drag = e.rotationDrag.evaluate(this.context);
            this.rotationRate += (acceleration - drag * this.rotationRate) * SECONDS_PER_TICK;
            this.rotation += this.rotationRate * SECONDS_PER_TICK;
        }
    }

    private void moveBy(double dx, double dy, double dz) {
        SnowstormEffect e = this.effect;
        if (!e.collision || !e.collisionEnabled.test(this.context)) {
            this.setPos(this.x + dx, this.y + dy, this.z + dz);
            return;
        }

        double radius = Math.max(e.collisionRadius, 0.01) * this.scale;
        AABB box = new AABB(this.x - radius, this.y - radius, this.z - radius, this.x + radius, this.y + radius, this.z + radius);
        Vec3 moved = Entity.collideBoundingBox((Entity) null, new Vec3(dx, dy, dz), box, this.level, List.of());
        this.setPos(this.x + moved.x, this.y + moved.y, this.z + moved.z);

        boolean hitX = moved.x != dx;
        boolean hitY = moved.y != dy;
        boolean hitZ = moved.z != dz;
        if (!hitX && !hitY && !hitZ) {
            return;
        }
        if (e.expireOnContact) {
            this.remove();
            return;
        }
        if (hitX) {
            this.velocity.x = -this.velocity.x * e.restitution;
        }
        if (hitY) {
            this.velocity.y = -this.velocity.y * e.restitution;
        }
        if (hitZ) {
            this.velocity.z = -this.velocity.z * e.restitution;
        }
        // collision_drag slows the particle down, in blocks/s per second of contact
        double speed = this.velocity.length();
        if (e.collisionDrag > 0 && speed > 0) {
            this.velocity.mul(Math.max(0, speed - e.collisionDrag * this.scale * SECONDS_PER_TICK) / speed);
        }
    }

    private boolean isKilledByEnvironment() {
        SnowstormEffect e = this.effect;
        if (e.killPlane != null) {
            double side = this.killPlaneValue();
            if (side * this.killPlaneSide < 0) {
                return true;
            }
            this.killPlaneSide = side;
        }
        if (!e.expireInBlocks.isEmpty() || !e.expireNotInBlocks.isEmpty()) {
            String block = BuiltInRegistries.BLOCK.getKey(this.level.getBlockState(BlockPos.containing(this.x, this.y, this.z)).getBlock()).toString();
            return e.expireInBlocks.contains(block) || (!e.expireNotInBlocks.isEmpty() && !e.expireNotInBlocks.contains(block));
        }
        return false;
    }

    /** Which side of the kill plane (relative to the emitter, in blocks of the effect) the particle is on. */
    private double killPlaneValue() {
        double[] plane = this.effect.killPlane;
        return (plane[0] * (this.x - this.emitter.getX()) + plane[1] * (this.y - this.emitter.getY())
                + plane[2] * (this.z - this.emitter.getZ())) / this.scale + plane[3];
    }

    @Override
    public void remove() {
        if (!this.removed) {
            this.emitter.onParticleRemoved();
        }
        super.remove();
    }

    // --- rendering ---

    /** Writes its quad for the frame, see SnowstormParticleRenderer. */
    void render(SnowstormParticleRenderer.Vertices vertexConsumer, Camera camera, float tickDelta) {
        // the age matching the interpolated position, between the previous tick and this one
        double renderAge = Math.max(0, this.ageSeconds - SECONDS_PER_TICK + tickDelta * SECONDS_PER_TICK);
        this.context.set(PARTICLE_AGE, renderAge);
        this.applyCurves();
        this.effect.particleRender.evaluate(this.context);

        float sizeX = (float) this.effect.size[0].evaluate(this.context) * this.scale;
        float sizeY = (float) this.effect.size[1].evaluate(this.context) * this.scale;
        this.updateColor();
        this.updateUvs(renderAge);
        this.effect.texture.resolve(this.uvs[0], this.uvs[1], this.uvs[2], this.uvs[3], this.uvs);

        double px = Mth.lerp(tickDelta, this.xo, this.x);
        double py = Mth.lerp(tickDelta, this.yo, this.y);
        double pz = Mth.lerp(tickDelta, this.zo, this.z);
        Vec3 cameraPos = camera.position();
        this.updateOrientation(camera, px, py, pz);
        float roll = (float) Math.toRadians(Mth.lerp(tickDelta, this.prevRotation, this.rotation));
        if (roll != 0) {
            this.orientation.rotateZ(roll);
        }

        for (int i = 0; i < 4; i++) {
            this.corners[i].set(QUAD[i].x * sizeX, QUAD[i].y * sizeY, 0)
                    .rotate(this.orientation)
                    .add((float) (px - cameraPos.x), (float) (py - cameraPos.y), (float) (pz - cameraPos.z));
        }

        int light = this.getLightCoords(tickDelta);
        float minU = this.uvs[0], minV = this.uvs[1], maxU = this.uvs[2], maxV = this.uvs[3];
        // same corner to UV mapping as vanilla billboards
        this.vertex(vertexConsumer, this.corners[0], maxU, maxV, light);
        this.vertex(vertexConsumer, this.corners[1], maxU, minV, light);
        this.vertex(vertexConsumer, this.corners[2], minU, minV, light);
        this.vertex(vertexConsumer, this.corners[3], minU, maxV, light);
        if (!this.effect.facing.facesCamera()) {
            this.vertex(vertexConsumer, this.corners[3], minU, maxV, light);
            this.vertex(vertexConsumer, this.corners[2], minU, minV, light);
            this.vertex(vertexConsumer, this.corners[1], maxU, minV, light);
            this.vertex(vertexConsumer, this.corners[0], maxU, maxV, light);
        }
    }

    private void vertex(SnowstormParticleRenderer.Vertices consumer, Vector3f corner, float u, float v, int light) {
        consumer.vertex(corner.x, corner.y, corner.z, u, v, ARGB.colorFromFloat(this.alpha, this.red, this.green, this.blue), light);
    }

    private void updateColor() {
        SnowstormEffect e = this.effect;
        if (e.gradient != null) {
            e.gradient.sample(e.gradient.interpolant().evaluate(this.context), this.rgba);
        } else if (e.color != null) {
            for (int i = 0; i < 4; i++) {
                this.rgba[i] = (float) e.color[i].evaluate(this.context);
            }
        } else {
            return;
        }
        this.red = Mth.clamp(this.rgba[0], 0, 1);
        this.green = Mth.clamp(this.rgba[1], 0, 1);
        this.blue = Mth.clamp(this.rgba[2], 0, 1);
        this.alpha = Mth.clamp(this.rgba[3], 0, 1);
    }

    /** Writes the texture area of the current frame to {@link #uvs}, in 0..1 texture coordinates. */
    private void updateUvs(double age) {
        SnowstormEffect e = this.effect;
        double u, v, width, height;
        SnowstormEffect.Flipbook flipbook = e.flipbook;
        if (flipbook != null) {
            int maxFrame = Math.max(1, (int) flipbook.maxFrame().evaluate(this.context));
            double framesPerSecond = flipbook.stretchToLifetime()
                    ? maxFrame / Math.max(this.lifetimeSeconds, 1e-6)
                    : flipbook.framesPerSecond().evaluate(this.context);
            int frame = (int) Math.floor(age * framesPerSecond);
            frame = flipbook.loop() ? Math.floorMod(frame, maxFrame) : Mth.clamp(frame, 0, maxFrame - 1);
            u = flipbook.baseUv()[0].evaluate(this.context) + flipbook.stepUv()[0].evaluate(this.context) * frame;
            v = flipbook.baseUv()[1].evaluate(this.context) + flipbook.stepUv()[1].evaluate(this.context) * frame;
            width = flipbook.sizeUv()[0].evaluate(this.context);
            height = flipbook.sizeUv()[1].evaluate(this.context);
        } else {
            u = e.uv[0].evaluate(this.context);
            v = e.uv[1].evaluate(this.context);
            width = e.uvSize[0].evaluate(this.context);
            height = e.uvSize[1].evaluate(this.context);
        }
        this.uvs[0] = (float) (u / e.textureWidth);
        this.uvs[1] = (float) (v / e.textureHeight);
        this.uvs[2] = (float) ((u + width) / e.textureWidth);
        this.uvs[3] = (float) ((v + height) / e.textureHeight);
    }

    private void updateOrientation(Camera camera, double px, double py, double pz) {
        if (this.effect.facingDirection != null) {
            SnowstormEmitter.evaluate(this.effect.facingDirection, this.context, this.vector);
            if (this.vector.lengthSquared() > 1e-12) {
                this.direction.set(this.vector).normalize();
            }
        }
        float fx = (float) this.direction.x;
        float fy = (float) this.direction.y;
        float fz = (float) this.direction.z;

        // the rotation of the camera as it was before 1.20.5, which the corners of the quad are ordered for: since then
        // it is turned half a turn around its y axis (and vanilla billboards list their corners the other way round)
        Quaternionf cameraRotation = this.cameraRotation.set(camera.rotation()).rotateY((float) Math.PI);
        switch (this.effect.facing) {
            case ROTATE_XYZ -> this.orientation.set(cameraRotation);
            case ROTATE_Y -> this.orientation.set(0, cameraRotation.y, 0, cameraRotation.w).normalize();
            case LOOKAT_XYZ, LOOKAT_Y -> {
                // the rotation a camera would have if it looked from its position straight at the particle
                Vec3 cameraPos = camera.position();
                double dx = px - cameraPos.x, dy = py - cameraPos.y, dz = pz - cameraPos.z;
                float yaw = (float) Math.atan2(-dx, dz);
                float pitch = this.effect.facing == SnowstormEffect.FacingMode.LOOKAT_Y ? 0 : (float) Math.atan2(-dy, Math.sqrt(dx * dx + dz * dz));
                this.orientation.rotationYXZ(-yaw, pitch, 0);
            }
            case DIRECTION_X -> this.orientation.rotationTo(1, 0, 0, fx, fy, fz);
            case DIRECTION_Y -> this.orientation.rotationTo(0, 1, 0, fx, fy, fz);
            case DIRECTION_Z -> this.orientation.rotationTo(0, 0, 1, fx, fy, fz);
            case LOOKAT_DIRECTION -> {
                // the x axis follows the direction, the quad turns around it to face the camera
                Vec3 cameraPos = camera.position();
                Vector3f xAxis = new Vector3f(fx, fy, fz);
                Vector3f zAxis = new Vector3f((float) (px - cameraPos.x), (float) (py - cameraPos.y), (float) (pz - cameraPos.z));
                zAxis.sub(new Vector3f(xAxis).mul(zAxis.dot(xAxis)));
                if (zAxis.lengthSquared() < 1e-8f) {
                    this.orientation.set(cameraRotation);
                    return;
                }
                zAxis.normalize();
                Vector3f yAxis = new Vector3f(zAxis).cross(xAxis);
                this.orientation.setFromNormalized(new Matrix3f(xAxis, yAxis, zAxis));
            }
            case EMITTER_TRANSFORM_XY -> this.orientation.identity();
            case EMITTER_TRANSFORM_XZ -> this.orientation.rotationX((float) Math.toRadians(90));
            case EMITTER_TRANSFORM_YZ -> this.orientation.rotationY((float) Math.toRadians(90));
        }
    }

    @Override
    protected int getLightCoords(float tint) {
        // without the lighting component, Bedrock particles ignore the world light
        return this.effect.lighting ? super.getLightCoords(tint) : LightCoordsUtil.FULL_BRIGHT;
    }

    @Override
    public ParticleRenderType getGroup() {
        return SnowstormParticleRenderer.SHEET;
    }

    // additive blending is not available for particles in Java, it falls back to normal blending
    boolean isOpaque() {
        return this.effect.material == SnowstormEffect.Material.ALPHA_TEST;
    }
}
