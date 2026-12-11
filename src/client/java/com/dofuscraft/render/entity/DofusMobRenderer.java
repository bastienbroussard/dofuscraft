package com.dofuscraft.render.entity;

import com.dofuscraft.entity.DofusMobEntity;
import com.dofuscraft.entity.IncarnamMobEntity;
import com.geckolib.animatable.GeoAnimatable;
import com.geckolib.constant.dataticket.DataTicket;
import com.geckolib.model.GeoModel;
import com.geckolib.renderer.GeoEntityRenderer;
import com.geckolib.renderer.base.GeoRenderState;
import com.geckolib.renderer.base.RenderPassInfo;
import net.minecraft.client.renderer.entity.EntityRendererProvider;
import net.minecraft.client.renderer.entity.state.EntityRenderState;
import net.minecraft.client.renderer.rendertype.RenderType;
import net.minecraft.client.renderer.rendertype.RenderTypes;
import net.minecraft.resources.Identifier;
import net.minecraft.util.Mth;
import org.jetbrains.annotations.Nullable;

/**
 * A Dofus mob drawn with GeckoLib, without the name tag of Minecraft: its name and health are drawn on the HUD
 * instead, see {@link MobLabels}.
 */
public class DofusMobRenderer<T extends DofusMobEntity & GeoAnimatable, R extends EntityRenderState> extends GeoEntityRenderer<T, R> {
    /** The variant of the texture of the mob (see DofusMobEntity.getTextureVariant), for its model. */
    public static final DataTicket<String> TEXTURE_VARIANT = DataTicket.create("dofuscraft_texture_variant", String.class);

    /** How much of the mob is left as it vanishes in the effect of its death (see IncarnamMobEntity.vanishes). */
    private static final DataTicket<Float> LEFT = DataTicket.create("dofuscraft_left", Float.class);

    private boolean translucent;

    public DofusMobRenderer(EntityRendererProvider.Context context, GeoModel<T> model) {
        super(context, model);
    }

    /** For a mob seen through where its texture is translucent: the water of the gloots, the cloak of a shadow. */
    public DofusMobRenderer<T, R> translucent() {
        this.translucent = true;
        return this;
    }

    @Override
    @Nullable
    public RenderType getRenderType(R renderState, Identifier texture) {
        return this.translucent ? RenderTypes.entityTranslucent(texture) : super.getRenderType(renderState, texture);
    }

    @Override
    public void addRenderData(T mob, @Nullable Void relatedObject, R renderState, float partialTick) {
        super.addRenderData(mob, relatedObject, renderState, partialTick);
        String variant = mob.getTextureVariant();
        if (variant != null) {
            renderState.addGeckolibData(TEXTURE_VARIANT, variant);
        }
        if (mob.deathTime > 0 && mob instanceof IncarnamMobEntity dead && dead.vanishes()) {
            renderState.addGeckolibData(LEFT, Mth.clamp(1 - (mob.deathTime + partialTick) / IncarnamMobEntity.VANISH_TICKS, 0.01f, 1));
        }
    }

    @Override
    protected float getDeathMaxRotation(GeoRenderState renderState) {
        return renderState.hasGeckolibData(LEFT) ? 0 : super.getDeathMaxRotation(renderState);
    }

    @Override
    public void scaleModelForRender(RenderPassInfo<R> renderPassInfo, float widthScale, float heightScale) {
        float left = renderPassInfo.renderState().getOrDefaultGeckolibData(LEFT, 1f);
        super.scaleModelForRender(renderPassInfo, widthScale * left, heightScale * left);
    }

    @Override
    public boolean shouldShowName(T mob, double distanceToCameraSq) {
        return false;
    }
}
