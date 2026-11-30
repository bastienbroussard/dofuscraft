package com.dofuscraft.particle.snowstorm;

import com.dofuscraft.DofusCraft;
import it.unimi.dsi.fastutil.floats.FloatArrayList;
import it.unimi.dsi.fastutil.ints.IntArrayList;
import net.fabricmc.api.EnvType;
import net.fabricmc.api.Environment;
import net.minecraft.client.gl.RenderPipelines;
import net.minecraft.client.particle.ParticleManager;
import net.minecraft.client.particle.ParticleRenderer;
import net.minecraft.client.particle.ParticleTextureSheet;
import net.minecraft.client.render.Camera;
import net.minecraft.client.render.Frustum;
import net.minecraft.client.render.RenderLayer;
import net.minecraft.client.render.RenderSetup;
import net.minecraft.client.render.Submittable;
import net.minecraft.client.render.VertexConsumer;
import net.minecraft.client.render.command.OrderedRenderCommandQueue;
import net.minecraft.client.render.state.CameraRenderState;
import net.minecraft.client.texture.SpriteAtlasTexture;
import net.minecraft.client.util.math.MatrixStack;

/**
 * Draws the particles of the Snowstorm effects. Their quads are not the squares of the vanilla particles: two sizes,
 * any area of their texture, and both sides when they don't face the camera. They are drawn from the particle atlas,
 * see SnowstormTexture.
 */
@Environment(EnvType.CLIENT)
public class SnowstormParticleRenderer extends ParticleRenderer<SnowstormParticle> {
    public static final ParticleTextureSheet SHEET = new ParticleTextureSheet(DofusCraft.MOD_ID + ":snowstorm");

    private static final RenderLayer OPAQUE = RenderLayer.of(DofusCraft.MOD_ID + "_snowstorm_opaque",
            RenderSetup.builder(RenderPipelines.OPAQUE_PARTICLE)
                    .texture("Sampler0", SpriteAtlasTexture.PARTICLE_ATLAS_TEXTURE)
                    .useLightmap()
                    .build());
    private static final RenderLayer TRANSLUCENT = RenderLayer.of(DofusCraft.MOD_ID + "_snowstorm_translucent",
            RenderSetup.builder(RenderPipelines.TRANSLUCENT_PARTICLE)
                    .texture("Sampler0", SpriteAtlasTexture.PARTICLE_ATLAS_TEXTURE)
                    .useLightmap()
                    .translucent()
                    .build());

    public SnowstormParticleRenderer(ParticleManager particleManager) {
        super(particleManager);
    }

    @Override
    public Submittable render(Frustum frustum, Camera camera, float tickDelta) {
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

        private void submit(OrderedRenderCommandQueue queue, RenderLayer layer) {
            if (this.ints.isEmpty()) {
                return;
            }
            queue.submitCustom(new MatrixStack(), layer, (entry, consumer) -> this.write(consumer));
        }

        private void write(VertexConsumer consumer) {
            for (int i = 0, f = 0; i < this.ints.size(); i += 2, f += 5) {
                consumer.vertex(this.floats.getFloat(f), this.floats.getFloat(f + 1), this.floats.getFloat(f + 2))
                        .texture(this.floats.getFloat(f + 3), this.floats.getFloat(f + 4))
                        .color(this.ints.getInt(i))
                        .light(this.ints.getInt(i + 1));
            }
        }
    }
}
