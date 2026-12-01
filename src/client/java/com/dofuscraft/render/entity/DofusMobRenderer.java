package com.dofuscraft.render.entity;

import com.dofuscraft.entity.DofusMobEntity;
import com.geckolib.animatable.GeoAnimatable;
import com.geckolib.constant.dataticket.DataTicket;
import com.geckolib.model.GeoModel;
import com.geckolib.renderer.GeoEntityRenderer;
import net.minecraft.client.renderer.entity.EntityRendererProvider;
import net.minecraft.client.renderer.entity.state.EntityRenderState;
import org.jetbrains.annotations.Nullable;

/**
 * A Dofus mob drawn with GeckoLib, without the name tag of Minecraft: its name and health are drawn on the HUD
 * instead, see {@link MobLabels}.
 */
public class DofusMobRenderer<T extends DofusMobEntity & GeoAnimatable, R extends EntityRenderState> extends GeoEntityRenderer<T, R> {
    /** The variant of the texture of the mob (see DofusMobEntity.getTextureVariant), for its model. */
    public static final DataTicket<String> TEXTURE_VARIANT = DataTicket.create("dofuscraft_texture_variant", String.class);

    public DofusMobRenderer(EntityRendererProvider.Context context, GeoModel<T> model) {
        super(context, model);
    }

    @Override
    public void addRenderData(T mob, @Nullable Void relatedObject, R renderState, float partialTick) {
        super.addRenderData(mob, relatedObject, renderState, partialTick);
        String variant = mob.getTextureVariant();
        if (variant != null) {
            renderState.addGeckolibData(TEXTURE_VARIANT, variant);
        }
    }

    @Override
    public boolean shouldShowName(T mob, double distanceToCameraSq) {
        return false;
    }
}
