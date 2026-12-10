package com.dofuscraft.render.entity;

import com.dofuscraft.DofusCraft;
import com.dofuscraft.entity.ForestProjectileEntity;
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
 * The quill of the prespic and the acorn of the squirrol in flight (see ForestProjectileEntity), each with the model of
 * its name (geckolib/models/spell/&lt;name&gt;.geo.json, made by tools/models/forest_spell_fx.py), its point ahead:
 * GeckoLib turns it by its yaw, this by its pitch, around its middle.
 */
@Environment(EnvType.CLIENT)
public class ForestProjectileRenderer extends GeoEntityRenderer<ForestProjectileEntity, EntityRenderState> {
    private static final DataTicket<Float> PITCH = DataTicket.create("dofuscraft_forest_projectile_pitch", Float.class);

    /** @param glows whether it has a glowmask (textures/entity/spell/&lt;name&gt;_glowmask.png) */
    public ForestProjectileRenderer(EntityRendererProvider.Context context, String name, boolean glows) {
        super(context, new Model(name));
        if (glows) {
            this.withRenderLayer(AutoGlowingGeoLayer::new);
        }
    }

    @Override
    public void addRenderData(ForestProjectileEntity projectile, @Nullable Void relatedObject, EntityRenderState renderState, float partialTick) {
        super.addRenderData(projectile, relatedObject, renderState, partialTick);
        renderState.addGeckolibData(PITCH, projectile.getXRot(partialTick));
    }

    @Override
    public void adjustRenderPose(RenderPassInfo<EntityRenderState> renderPassInfo) {
        super.adjustRenderPose(renderPassInfo);
        // its point (-z of its model) up as much as it climbs: a negative pitch of Minecraft is up
        float pitch = renderPassInfo.renderState().getOrDefaultGeckolibData(PITCH, 0f);
        renderPassInfo.poseStack().rotateDegrees(Axis.XP, -pitch);
    }

    private static final class Model extends GeoModel<ForestProjectileEntity> {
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
        public Identifier getAnimationResource(ForestProjectileEntity animatable) {
            return this.resource;
        }
    }
}
