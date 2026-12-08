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
import net.minecraft.client.renderer.entity.EntityRendererProvider;
import net.minecraft.client.renderer.entity.state.EntityRenderState;
import net.minecraft.resources.Identifier;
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
