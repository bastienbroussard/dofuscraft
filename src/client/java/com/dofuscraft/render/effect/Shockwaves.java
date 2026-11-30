package com.dofuscraft.render.effect;

import com.mojang.blaze3d.platform.GlStateManager;
import com.mojang.blaze3d.systems.RenderSystem;
import net.fabricmc.api.EnvType;
import net.fabricmc.api.Environment;
import net.fabricmc.fabric.api.client.rendering.v1.WorldRenderContext;
import net.minecraft.client.MinecraftClient;
import net.minecraft.client.gl.Framebuffer;
import net.minecraft.client.gl.GlUniform;
import net.minecraft.client.gl.ShaderProgram;
import net.minecraft.client.gl.SimpleFramebuffer;
import net.minecraft.client.render.BufferBuilder;
import net.minecraft.client.render.BufferRenderer;
import net.minecraft.client.render.Tessellator;
import net.minecraft.client.render.VertexFormat;
import net.minecraft.client.render.VertexFormats;
import net.minecraft.util.math.MathHelper;
import net.minecraft.util.math.Vec3d;
import org.jetbrains.annotations.Nullable;
import org.joml.Matrix4f;
import org.joml.Vector4f;
import org.lwjgl.opengl.GL11;
import org.lwjgl.opengl.GL30;

import java.util.ArrayList;
import java.util.List;

/**
 * Expanding rings that distort the air. Each ring is drawn after the world with the {@code dofuscraft:shockwave}
 * shader, which reads a copy of the rendered image with an offset around the ring.
 */
@Environment(EnvType.CLIENT)
public final class Shockwaves {
    // offset of the image at strength 1, in screen heights
    private static final float BASE_DISTORTION = 0.035f;
    // ring thickness in blocks: a base plus a part of its radius, so it widens as it grows
    private static final float BASE_THICKNESS = 0.8f;
    private static final float THICKNESS_PER_RADIUS = 0.3f;

    private record Wave(Vec3d position, float radius, float strength, int duration, int[] age) {
    }

    private static final List<Wave> WAVES = new ArrayList<>();
    @Nullable
    private static ShaderProgram program;
    @Nullable
    private static SimpleFramebuffer copy;

    private Shockwaves() {
    }

    public static void setProgram(ShaderProgram shaderProgram) {
        program = shaderProgram;
    }

    public static void add(Vec3d position, float radius, float strength, int duration) {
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

    public static void render(WorldRenderContext context) {
        if (WAVES.isEmpty() || program == null) {
            return;
        }

        // the vanilla "Distortion Effects" accessibility option also turns this down
        float accessibilityScale = MinecraftClient.getInstance().options.getDistortionEffectScale().getValue().floatValue();
        if (accessibilityScale <= 0f) {
            return;
        }

        Framebuffer main = MinecraftClient.getInstance().getFramebuffer();
        int width = main.textureWidth;
        int height = main.textureHeight;
        if (copy == null) {
            copy = new SimpleFramebuffer(width, height, false, MinecraftClient.IS_SYSTEM_MAC);
            copy.setTexFilter(GL11.GL_LINEAR);
        } else if (copy.textureWidth != width || copy.textureHeight != height) {
            copy.resize(width, height, MinecraftClient.IS_SYSTEM_MAC);
            copy.setTexFilter(GL11.GL_LINEAR);
        }

        // the rotation of the view (the matrix stack of the world no longer has it)
        Matrix4f view = context.positionMatrix();
        Matrix4f projection = context.projectionMatrix();
        Vec3d camera = context.camera().getPos();

        for (Wave wave : WAVES) {
            float progress = MathHelper.clamp((wave.age[0] + context.tickCounter().getTickDelta(true)) / wave.duration, 0f, 1f);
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
                    .mul(view)
                    .mul(projection);
            if (clip.w < 0.1f) {
                // behind the camera
                continue;
            }

            // size of one block at that distance, in screen heights
            float blockSize = 0.5f * projection.m11() / clip.w;
            draw(main, width, height,
                    clip.x / clip.w * 0.5f + 0.5f, clip.y / clip.w * 0.5f + 0.5f,
                    radius * blockSize, (BASE_THICKNESS + THICKNESS_PER_RADIUS * radius) * blockSize, strength);
        }
    }

    private static void draw(Framebuffer main, int width, int height, float centerU, float centerV, float radius, float thickness, float strength) {
        // the shader can't read the image it writes to: copy it first
        GlStateManager._glBindFramebuffer(GL30.GL_READ_FRAMEBUFFER, main.fbo);
        GlStateManager._glBindFramebuffer(GL30.GL_DRAW_FRAMEBUFFER, copy.fbo);
        GlStateManager._glBlitFrameBuffer(0, 0, width, height, 0, 0, width, height, GL11.GL_COLOR_BUFFER_BIT, GL11.GL_NEAREST);
        main.beginWrite(true);

        setUniform("Center", centerU, centerV);
        setUniform("Radius", radius);
        setUniform("Thickness", Math.max(thickness, 1e-4f));
        setUniform("Strength", strength);
        setUniform("AspectRatio", (float) width / height);

        RenderSystem.setShader(() -> program);
        RenderSystem.setShaderTexture(0, copy.getColorAttachment());
        RenderSystem.disableDepthTest();
        RenderSystem.depthMask(false);
        RenderSystem.disableCull();

        BufferBuilder buffer = Tessellator.getInstance().begin(VertexFormat.DrawMode.QUADS, VertexFormats.POSITION_TEXTURE);
        buffer.vertex(-1, -1, 0).texture(0, 0);
        buffer.vertex(1, -1, 0).texture(1, 0);
        buffer.vertex(1, 1, 0).texture(1, 1);
        buffer.vertex(-1, 1, 0).texture(0, 1);
        BufferRenderer.drawWithGlobalProgram(buffer.end());

        RenderSystem.enableCull();
        RenderSystem.depthMask(true);
        RenderSystem.enableDepthTest();
    }

    private static void setUniform(String name, float... values) {
        GlUniform uniform = program.getUniform(name);
        if (uniform == null) {
            return;
        }
        if (values.length == 2) {
            uniform.set(values[0], values[1]);
        } else {
            uniform.set(values[0]);
        }
    }
}
