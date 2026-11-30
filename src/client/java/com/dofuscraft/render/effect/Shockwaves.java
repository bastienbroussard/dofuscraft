package com.dofuscraft.render.effect;

import com.dofuscraft.DofusCraft;
import com.mojang.blaze3d.buffers.GpuBuffer;
import com.mojang.blaze3d.buffers.Std140Builder;
import com.mojang.blaze3d.pipeline.RenderPipeline;
import com.mojang.blaze3d.pipeline.RenderTarget;
import com.mojang.blaze3d.platform.DepthTestFunction;
import com.mojang.blaze3d.shaders.UniformType;
import com.mojang.blaze3d.systems.CommandEncoder;
import com.mojang.blaze3d.systems.GpuDevice;
import com.mojang.blaze3d.systems.RenderPass;
import com.mojang.blaze3d.systems.RenderSystem;
import com.mojang.blaze3d.textures.FilterMode;
import com.mojang.blaze3d.textures.GpuTexture;
import com.mojang.blaze3d.textures.GpuTextureView;
import com.mojang.blaze3d.textures.TextureFormat;
import com.mojang.blaze3d.vertex.DefaultVertexFormat;
import com.mojang.blaze3d.vertex.VertexFormat;
import net.fabricmc.api.EnvType;
import net.fabricmc.api.Environment;
import net.fabricmc.fabric.api.client.rendering.v1.world.WorldExtractionContext;
import net.fabricmc.fabric.api.client.rendering.v1.world.WorldRenderContext;
import net.minecraft.client.Minecraft;
import net.minecraft.resources.Identifier;
import net.minecraft.util.Mth;
import net.minecraft.world.phys.Vec3;
import org.jetbrains.annotations.Nullable;
import org.joml.Matrix4f;
import org.joml.Vector4f;
import org.lwjgl.system.MemoryStack;

import java.util.ArrayList;
import java.util.List;
import java.util.OptionalInt;

/**
 * Expanding rings that distort the air. Each ring is drawn after the world with the {@code dofuscraft:core/shockwave}
 * shader, which reads a copy of the rendered image with an offset around the ring.
 */
@Environment(EnvType.CLIENT)
public final class Shockwaves {
    // offset of the image at strength 1, in screen heights
    private static final float BASE_DISTORTION = 0.035f;
    // ring thickness in blocks: a base plus a part of its radius, so it widens as it grows
    private static final float BASE_THICKNESS = 0.8f;
    private static final float THICKNESS_PER_RADIUS = 0.3f;

    // a triangle covering the screen (vanilla core/screenquad), reading the copy of the image
    private static final RenderPipeline PIPELINE = RenderPipeline.builder()
            .withLocation(Identifier.fromNamespaceAndPath(DofusCraft.MOD_ID, "pipeline/shockwave"))
            .withVertexShader("core/screenquad")
            .withFragmentShader(Identifier.fromNamespaceAndPath(DofusCraft.MOD_ID, "core/shockwave"))
            .withSampler("InSampler")
            .withUniform("Shockwave", UniformType.UNIFORM_BUFFER)
            .withDepthWrite(false)
            .withDepthTestFunction(DepthTestFunction.NO_DEPTH_TEST)
            .withVertexFormat(DefaultVertexFormat.EMPTY, VertexFormat.Mode.TRIANGLES)
            .build();
    // the Shockwave block of the shader: Center (vec2), Radius, Thickness, Strength, AspectRatio
    private static final int UNIFORM_SIZE = 32;

    private record Wave(Vec3 position, float radius, float strength, int duration, int[] age) {
    }

    private static final List<Wave> WAVES = new ArrayList<>();
    // where the world was seen from in the frame being drawn, see extract
    private static final Matrix4f VIEW = new Matrix4f();
    private static final Matrix4f PROJECTION = new Matrix4f();
    private static Vec3 camera = Vec3.ZERO;
    private static float tickDelta;
    @Nullable
    private static GpuTexture copy;
    @Nullable
    private static GpuTextureView copyView;
    @Nullable
    private static GpuBuffer uniforms;

    private Shockwaves() {
    }

    public static void add(Vec3 position, float radius, float strength, int duration) {
        if (strength > 0 && duration > 0) {
            WAVES.add(new Wave(position, radius, strength, duration, new int[]{0}));
        }
    }

    public static void tick() {
        WAVES.removeIf(wave -> ++wave.age[0] >= wave.duration);
    }

    public static void clear() {
        WAVES.clear();
    }

    /** Called when the frame is prepared: how the world is projected on the screen. */
    public static void extract(WorldExtractionContext context) {
        VIEW.set(context.viewMatrix());
        PROJECTION.set(context.cullProjectionMatrix());
        camera = context.camera().position();
        tickDelta = context.tickCounter().getGameTimeDeltaPartialTick(true);
    }

    /** Called once the world is drawn: distorts the image around each ring. */
    public static void render(WorldRenderContext context) {
        if (WAVES.isEmpty()) {
            return;
        }

        // the vanilla "Distortion Effects" accessibility option also turns this down
        float accessibilityScale = Minecraft.getInstance().options.screenEffectScale().get().floatValue();
        if (accessibilityScale <= 0f) {
            return;
        }

        for (Wave wave : WAVES) {
            float progress = Mth.clamp((wave.age[0] + tickDelta) / wave.duration, 0f, 1f);
            // fast at first, then slowing down, and fading out while it grows
            float eased = 1f - (1f - progress) * (1f - progress) * (1f - progress);
            float fade = (1f - progress) * (1f - progress);
            float radius = wave.radius * eased;
            float strength = wave.strength * fade * BASE_DISTORTION * accessibilityScale;
            if (strength < 1e-4f) {
                continue;
            }

            Vector4f clip = new Vector4f(
                    (float) (wave.position.x - camera.x), (float) (wave.position.y - camera.y), (float) (wave.position.z - camera.z), 1f)
                    .mul(VIEW)
                    .mul(PROJECTION);
            if (clip.w < 0.1f) {
                // behind the camera
                continue;
            }

            // size of one block at that distance, in screen heights
            float blockSize = 0.5f * PROJECTION.m11() / clip.w;
            draw(clip.x / clip.w * 0.5f + 0.5f, clip.y / clip.w * 0.5f + 0.5f,
                    radius * blockSize, (BASE_THICKNESS + THICKNESS_PER_RADIUS * radius) * blockSize, strength);
        }
    }

    private static void draw(float centerU, float centerV, float radius, float thickness, float strength) {
        RenderTarget main = Minecraft.getInstance().getMainRenderTarget();
        GpuTexture image = main.getColorTexture();
        GpuTextureView target = main.getColorTextureView();
        if (image == null || target == null) {
            return;
        }
        int width = main.width;
        int height = main.height;
        GpuDevice device = RenderSystem.getDevice();
        if (copy == null || copy.getWidth(0) != width || copy.getHeight(0) != height) {
            if (copy != null) {
                copyView.close();
                copy.close();
            }
            copy = device.createTexture(() -> "dofuscraft shockwave copy", GpuTexture.USAGE_COPY_DST | GpuTexture.USAGE_TEXTURE_BINDING,
                    TextureFormat.RGBA8, width, height, 1, 1);
            copyView = device.createTextureView(copy);
        }
        if (uniforms == null) {
            uniforms = device.createBuffer(() -> "dofuscraft shockwave", GpuBuffer.USAGE_UNIFORM | GpuBuffer.USAGE_COPY_DST, UNIFORM_SIZE);
        }

        CommandEncoder encoder = device.createCommandEncoder();
        // the shader can't read the image it writes to: copy it first
        encoder.copyTextureToTexture(image, copy, 0, 0, 0, 0, 0, width, height);
        try (MemoryStack stack = MemoryStack.stackPush()) {
            encoder.writeToBuffer(uniforms.slice(), Std140Builder.onStack(stack, UNIFORM_SIZE)
                    .putVec2(centerU, centerV)
                    .putFloat(radius)
                    .putFloat(Math.max(thickness, 1e-4f))
                    .putFloat(strength)
                    .putFloat((float) width / height)
                    .get());
        }
        try (RenderPass pass = encoder.createRenderPass(() -> "dofuscraft shockwave", target, OptionalInt.empty())) {
            pass.setPipeline(PIPELINE);
            pass.setUniform("Shockwave", uniforms);
            pass.bindTexture("InSampler", copyView, RenderSystem.getSamplerCache().getClampToEdge(FilterMode.LINEAR));
            pass.draw(0, 3);
        }
    }
}
