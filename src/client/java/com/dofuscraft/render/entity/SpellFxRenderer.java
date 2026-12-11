package com.dofuscraft.render.entity;

import com.dofuscraft.DofusCraft;
import com.dofuscraft.entity.spell.SpellFxEntity;
import com.geckolib.constant.dataticket.DataTicket;
import com.geckolib.model.GeoModel;
import com.geckolib.renderer.GeoEntityRenderer;
import com.geckolib.renderer.base.GeoRenderState;
import com.geckolib.renderer.base.RenderPassInfo;
import com.geckolib.renderer.layer.builtin.AutoGlowingGeoLayer;
import net.fabricmc.api.EnvType;
import net.fabricmc.api.Environment;
import net.minecraft.client.Minecraft;
import net.minecraft.client.renderer.culling.Frustum;
import net.minecraft.client.renderer.entity.EntityRendererProvider;
import net.minecraft.client.renderer.entity.state.EntityRenderState;
import net.minecraft.client.renderer.rendertype.RenderType;
import net.minecraft.client.renderer.rendertype.RenderTypes;
import net.minecraft.resources.Identifier;
import net.minecraft.util.ARGB;
import net.minecraft.util.Mth;
import net.minecraft.world.phys.AABB;
import org.jetbrains.annotations.Nullable;

/**
 * The effect of a spell (SpellFxEntity) drawn with its model, its texture and its animation, all named after it
 * (geckolib/models/spell/<name>.geo.json...: made by a script of tools/models, see spell_fx.py), size times bigger;
 * the parts that glow drawn in full light from its glowmask (textures/entity/spell/<name>_glowmask.png).
 */
@Environment(EnvType.CLIENT)
public class SpellFxRenderer<T extends SpellFxEntity> extends GeoEntityRenderer<T, EntityRenderState> {
    private static final DataTicket<Float> SIZE = DataTicket.create("dofuscraft_spell_fx_size", Float.class);

    // how far from its position the model goes, at most, in blocks at its size
    private final float reach;
    // it fades out over the end of its life, that many ticks: 0 for not
    private int fadeTicks;
    // how much of it is seen before it fades
    private float opacity = 1;
    // not drawn over the eyes of the player it is around, this close to its middle, in blocks at its size: 0 for drawn
    private float around;

    /**
     * @param reach how far from its position the model goes, at most, in blocks: not hidden while that is in sight
     * @param glows whether it has a glowmask
     */
    public SpellFxRenderer(EntityRendererProvider.Context context, String name, float reach, boolean glows) {
        super(context, new Model<>(name));
        this.reach = reach;
        if (glows) {
            this.withRenderLayer(AutoGlowingGeoLayer::new);
        }
    }

    /** Fades the whole model out, to see-through, over its last ticks, that many, for an effect that doesn't end by itself. */
    public SpellFxRenderer<T> fadeOut(int ticks) {
        this.fadeTicks = ticks;
        return this;
    }

    /** See-through all along, this much of it seen, for one that fades out: what is behind it matters. */
    public SpellFxRenderer<T> seeThrough(float opacity) {
        this.opacity = opacity;
        return this;
    }

    /**
     * Not drawn for a player in first person standing in it, this close to its middle, in blocks at its size: it would
     * blind them.
     */
    public SpellFxRenderer<T> hiddenInside(float radius) {
        this.around = radius;
        return this;
    }

    @Override
    public boolean shouldRender(T fx, Frustum frustum, double cameraX, double cameraY, double cameraZ, float partialTick) {
        if (this.around > 0 && Minecraft.getInstance().options.getCameraType().isFirstPerson()) {
            double dx = cameraX - fx.getX();
            double dz = cameraZ - fx.getZ();
            double radius = this.around * fx.getSize();
            if (dx * dx + dz * dz < radius * radius && Math.abs(cameraY - fx.getY()) < this.reach(fx)) {
                return false;
            }
        }
        return super.shouldRender(fx, frustum, cameraX, cameraY, cameraZ, partialTick);
    }

    /** How much of it is seen, down to 0 as it fades out: gone a tick before the server removes it. */
    private float opacity(T fx, float partialTick) {
        return this.opacity * this.fading(fx, partialTick);
    }

    private float fading(T fx, float partialTick) {
        return this.fadeTicks > 0 ? Mth.clamp((fx.getLifetimeTicks() - 1 - fx.tickCount - partialTick) / this.fadeTicks, 0, 1) : 1;
    }

    // its glowing parts too (AutoGlowingGeoLayer)
    @Override
    public int getRenderColor(T fx, @Nullable Void relatedObject, float partialTick) {
        return ARGB.multiplyAlpha(super.getRenderColor(fx, relatedObject, partialTick), this.opacity(fx, partialTick));
    }

    // see-through for one that fades, the texture being cut out otherwise
    @Override
    @Nullable
    public RenderType getRenderType(EntityRenderState renderState, Identifier texture) {
        return this.fadeTicks > 0 ? RenderTypes.entityTranslucent(texture) : super.getRenderType(renderState, texture);
    }

    @Override
    public void addRenderData(T fx, @Nullable Void relatedObject, EntityRenderState renderState, float partialTick) {
        super.addRenderData(fx, relatedObject, renderState, partialTick);
        renderState.addGeckolibData(SIZE, fx.getSize());
    }

    /** How many times bigger it is drawn. */
    protected static float size(GeoRenderState renderState) {
        return renderState.getOrDefaultGeckolibData(SIZE, 1f);
    }

    @Override
    public void scaleModelForRender(RenderPassInfo<EntityRenderState> renderPassInfo, float widthScale, float heightScale) {
        float size = size(renderPassInfo.renderState());
        super.scaleModelForRender(renderPassInfo, widthScale * size, heightScale * size);
    }

    // not hidden while its position is out of sight
    @Override
    protected AABB getBoundingBoxForCulling(T fx, float partialTick) {
        double reach = this.reach(fx);
        return super.getBoundingBoxForCulling(fx, partialTick).inflate(reach);
    }

    /** How far from its position the model goes, at most, in blocks. */
    protected double reach(T fx) {
        return this.reach * fx.getSize();
    }

    private static final class Model<T extends SpellFxEntity> extends GeoModel<T> {
        private final Identifier resource;
        private final Identifier texture;

        private Model(String name) {
            this.resource = Identifier.fromNamespaceAndPath(DofusCraft.MOD_ID, "spell/" + name);
            this.texture = Identifier.fromNamespaceAndPath(DofusCraft.MOD_ID, "textures/entity/spell/" + name + ".png");
        }

        @Override
        public Identifier getModelResource(GeoRenderState renderState) {
            return this.resource;
        }

        @Override
        public Identifier getTextureResource(GeoRenderState renderState) {
            return this.texture;
        }

        @Override
        public Identifier getAnimationResource(T animatable) {
            return this.resource;
        }
    }
}
