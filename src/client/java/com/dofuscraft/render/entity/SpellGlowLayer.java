package com.dofuscraft.render.entity;

import com.dofuscraft.DofusCraft;
import com.geckolib.animatable.GeoAnimatable;
import com.geckolib.renderer.base.GeoRenderState;
import com.geckolib.renderer.base.GeoRenderer;
import com.geckolib.renderer.base.RenderPassInfo;
import com.geckolib.renderer.layer.builtin.AutoGlowingGeoLayer;
import com.mojang.renderpearl.api.pipeline.ColorTargetState;
import com.mojang.renderpearl.api.pipeline.RenderPipeline;
import net.fabricmc.api.EnvType;
import net.fabricmc.api.Environment;
import net.minecraft.client.renderer.RenderPipelines;
import net.minecraft.client.renderer.SubmitNodeCollector;
import net.minecraft.client.renderer.rendertype.RenderSetup;
import net.minecraft.client.renderer.rendertype.RenderType;
import net.minecraft.resources.Identifier;
import net.minecraft.util.ARGB;
import net.minecraft.util.Mth;
import net.minecraft.util.Util;
import org.joml.Matrix4f;

import java.util.function.Function;

/**
 * The glowmask of the effect of a spell, drawn in full light, for the models which are nothing but light: the one of
 * GeckoLib is made to go over a model already drawn, so two effects one behind the other are drawn in no order. Here:
 * <ul>
 * <li>its opaque parts are drawn with the solid things, hiding what is behind them;</li>
 * <li>its see-through parts after that, over what is behind them, the effects from the farthest to the nearest.</li>
 * </ul>
 */
@Environment(EnvType.CLIENT)
public class SpellGlowLayer<T extends GeoAnimatable, O, R extends GeoRenderState> extends AutoGlowingGeoLayer<T, O, R> {
    // from that much of a color it hides what is behind
    private static final float OPAQUE = 0.9f;
    private static final RenderPipeline OPAQUE_PIPELINE = RenderPipelines.register(RenderPipeline
            .builder(RenderPipelines.ENTITY_EMISSIVE_SNIPPET)
            .withLocation(Identifier.fromNamespaceAndPath(DofusCraft.MOD_ID, "pipeline/spell_glow"))
            .withShaderDefine("NO_OVERLAY")
            .withShaderDefine("NO_CARDINAL_LIGHTING")
            .withShaderDefine("ALPHA_CUTOUT", OPAQUE)
            .withColorTargetState(ColorTargetState.DEFAULT)
            .withCull(false)
            .build());
    private static final Function<Identifier, RenderType> OPAQUE_PARTS = Util.memoize(texture -> RenderType.create("dofuscraft_spell_glow",
            RenderSetup.builder(OPAQUE_PIPELINE).withTexture("Sampler0", texture).createRenderSetup()));
    private static final Function<Identifier, RenderType> ALL_PARTS = Util.memoize(texture -> RenderType.create(
            "dofuscraft_spell_glow_translucent", RenderSetup.builder(RENDER_PIPELINE).setOitPipelines(RenderPipelines.OIT_EYES)
                    .withTexture("Sampler0", texture).sortOnUpload().createRenderSetup()));

    // the see-through parts are drawn by order, the one of GeckoLib (1) first: that many orders per block nearer than that
    private static final float FAR = 128;
    private static final int ORDERS_PER_BLOCK = 4;

    public SpellGlowLayer(GeoRenderer<T, O, R> renderer) {
        super(renderer);
    }

    @Override
    public void submitRenderTask(RenderPassInfo<R> renderPassInfo, SubmitNodeCollector renderTasks) {
        if (!renderPassInfo.willRender()) {
            return;
        }
        Identifier texture = this.getTextureResource(renderPassInfo.renderState());
        // fading out, nothing of it is opaque
        if (ARGB.alpha(renderPassInfo.renderColor()) == 255) {
            this.renderer.submitRenderTasks(renderPassInfo, renderTasks, OPAQUE_PARTS.apply(texture));
        }
        this.renderer.submitRenderTasks(renderPassInfo, renderTasks.order(order(renderPassInfo.poseStack().last().pose())),
                ALL_PARTS.apply(texture));
    }

    // the nearer to the camera, where the pose starts from, the later
    private static int order(Matrix4f pose) {
        float distance = Mth.sqrt(Mth.lengthSquared(pose.m30(), pose.m31(), pose.m32()));
        return 1 + Math.round((FAR - Math.min(distance, FAR)) * ORDERS_PER_BLOCK);
    }
}
