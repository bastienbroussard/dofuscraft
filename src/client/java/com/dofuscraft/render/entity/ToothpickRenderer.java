package com.dofuscraft.render.entity;

import com.dofuscraft.DofusCraft;
import com.dofuscraft.entity.ToothpickEntity;
import com.dofuscraft.entity.VilinsektEntity;
import com.geckolib.constant.dataticket.DataTicket;
import com.geckolib.model.GeoModel;
import com.geckolib.renderer.GeoEntityRenderer;
import com.geckolib.renderer.base.GeoRenderState;
import com.geckolib.renderer.base.RenderPassInfo;
import com.geckolib.renderer.layer.builtin.AutoGlowingGeoLayer;
import com.mojang.math.Axis;
import net.fabricmc.api.EnvType;
import net.fabricmc.api.Environment;
import net.minecraft.client.renderer.entity.EntityRendererProvider;
import net.minecraft.client.renderer.entity.state.EntityRenderState;
import net.minecraft.resources.Identifier;
import org.jetbrains.annotations.Nullable;

/**
 * The toothpick of the roarcher in flight (see ToothpickEntity): its model (geckolib/models/spell/toothpick.geo.json,
 * made by tools/models/vilinsekt_spell_fx.py) at the size of the tiny insects, its point ahead: GeckoLib turns it by its
 * yaw, this by its pitch, around its middle.
 */
@Environment(EnvType.CLIENT)
public class ToothpickRenderer extends GeoEntityRenderer<ToothpickEntity, EntityRenderState> {
    private static final DataTicket<Float> PITCH = DataTicket.create("dofuscraft_toothpick_pitch", Float.class);
    // how big it is drawn: the toothpick is made at the size of the roarcher of Dofus, the insects an eighth of it
    private static final float SIZE = VilinsektEntity.SCALE;

    public ToothpickRenderer(EntityRendererProvider.Context context) {
        super(context, new Model());
        // its burning tip glows (textures/entity/spell/toothpick_glowmask.png)
        this.withRenderLayer(AutoGlowingGeoLayer::new);
    }

    @Override
    public void addRenderData(ToothpickEntity toothpick, @Nullable Void relatedObject, EntityRenderState renderState, float partialTick) {
        super.addRenderData(toothpick, relatedObject, renderState, partialTick);
        renderState.addGeckolibData(PITCH, toothpick.getXRot(partialTick));
    }

    @Override
    public void scaleModelForRender(RenderPassInfo<EntityRenderState> renderPassInfo, float widthScale, float heightScale) {
        super.scaleModelForRender(renderPassInfo, widthScale * SIZE, heightScale * SIZE);
    }

    @Override
    public void adjustRenderPose(RenderPassInfo<EntityRenderState> renderPassInfo) {
        super.adjustRenderPose(renderPassInfo);
        // its point (-z of its model) up as much as it climbs: a negative pitch of Minecraft is up
        float pitch = renderPassInfo.renderState().getOrDefaultGeckolibData(PITCH, 0f);
        renderPassInfo.poseStack().rotateDegrees(Axis.XP, -pitch);
    }

    private static final class Model extends GeoModel<ToothpickEntity> {
        private static final Identifier RESOURCE = Identifier.fromNamespaceAndPath(DofusCraft.MOD_ID, "spell/toothpick");
        private static final Identifier TEXTURE = Identifier.fromNamespaceAndPath(DofusCraft.MOD_ID, "textures/entity/spell/toothpick.png");

        @Override
        public Identifier getModelResource(GeoRenderState renderState) {
            return RESOURCE;
        }

        @Override
        public Identifier getTextureResource(GeoRenderState renderState) {
            return TEXTURE;
        }

        @Override
        public Identifier getAnimationResource(ToothpickEntity animatable) {
            return RESOURCE;
        }
    }
}
