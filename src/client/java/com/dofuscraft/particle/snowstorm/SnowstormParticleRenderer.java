package com.dofuscraft.particle.snowstorm;

import com.dofuscraft.DofusCraft;
import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.blaze3d.vertex.VertexConsumer;
import it.unimi.dsi.fastutil.floats.FloatArrayList;
import it.unimi.dsi.fastutil.ints.IntArrayList;
import net.fabricmc.api.EnvType;
import net.fabricmc.api.Environment;
import net.minecraft.client.Camera;
import net.minecraft.client.particle.ParticleEngine;
import net.minecraft.client.particle.ParticleGroup;
import net.minecraft.client.particle.ParticleRenderType;
import net.minecraft.client.renderer.RenderPipelines;
import net.minecraft.client.renderer.SubmitNodeCollector;
import net.minecraft.client.renderer.culling.Frustum;
import net.minecraft.client.renderer.rendertype.RenderSetup;
import net.minecraft.client.renderer.rendertype.RenderType;
import net.minecraft.client.renderer.state.level.ParticleGroupRenderState;
import net.minecraft.client.renderer.texture.TextureAtlas;

/**
 * Draws the particles of the Snowstorm effects. Their quads are not the squares of the vanilla particles: two sizes,
 * any area of their texture, and both sides when they don't face the camera. They are drawn from the particle atlas,
 * see SnowstormTexture.
 */
@Environment(EnvType.CLIENT)
public class SnowstormParticleRenderer extends ParticleGroup<SnowstormParticle> {
    public static final ParticleRenderType SHEET = new ParticleRenderType(DofusCraft.MOD_ID + ":snowstorm", "DS");

    private static final RenderType OPAQUE = RenderType.create(DofusCraft.MOD_ID + "_snowstorm_opaque",
            RenderSetup.builder(RenderPipelines.OPAQUE_PARTICLE)
                    .withTexture("Sampler0", TextureAtlas.LOCATION_PARTICLES)
                    .useLightmap()
                    .createRenderSetup());
    private static final RenderType TRANSLUCENT = RenderType.create(DofusCraft.MOD_ID + "_snowstorm_translucent",
            RenderSetup.builder(RenderPipelines.TRANSLUCENT_PARTICLE)
                    .withTexture("Sampler0", TextureAtlas.LOCATION_PARTICLES)
                    .useLightmap()
                    .sortOnUpload()
                    .createRenderSetup());

    public SnowstormParticleRenderer(ParticleEngine particleManager) {
        super(particleManager);
    }

    @Override
    public ParticleGroupRenderState extractRenderState(Frustum frustum, Camera camera, float tickDelta) {
        Vertices opaque = new Vertices();
        Vertices translucent = new Vertices();
        for (SnowstormParticle particle : this.particles) {
            particle.render(particle.isOpaque() ? opaque : translucent, camera, tickDelta);
        }
        return (queue, cameraState) -> {
            opaque.submit(queue, OPAQUE);
            translucent.submit(queue, TRANSLUCENT);
        };
    }

    /** The vertices of the quads of a frame, relative to the camera, to draw once the frame is made. */
    static final class Vertices {
        private final FloatArrayList floats = new FloatArrayList();
        private final IntArrayList ints = new IntArrayList();

        void vertex(float x, float y, float z, float u, float v, int color, int light) {
            this.floats.add(x);
            this.floats.add(y);
            this.floats.add(z);
            this.floats.add(u);
            this.floats.add(v);
            this.ints.add(color);
            this.ints.add(light);
        }

        private void submit(SubmitNodeCollector queue, RenderType layer) {
            if (this.ints.isEmpty()) {
                return;
            }
            queue.submitCustomGeometry(new PoseStack(), layer, (entry, consumer) -> this.write(consumer));
        }

        private void write(VertexConsumer consumer) {
            for (int i = 0, f = 0; i < this.ints.size(); i += 2, f += 5) {
                consumer.addVertex(this.floats.getFloat(f), this.floats.getFloat(f + 1), this.floats.getFloat(f + 2))
                        .setUv(this.floats.getFloat(f + 3), this.floats.getFloat(f + 4))
                        .setColor(this.ints.getInt(i))
                        .setLight(this.ints.getInt(i + 1));
            }
        }
    }
}
