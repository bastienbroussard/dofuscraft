package com.dofuscraft.render.entity;

import com.dofuscraft.entity.DofusMobEntity;
import com.geckolib.animatable.GeoAnimatable;
import com.geckolib.model.GeoModel;
import com.geckolib.renderer.GeoEntityRenderer;
import net.minecraft.client.renderer.entity.EntityRendererProvider;
import net.minecraft.client.renderer.entity.state.EntityRenderState;

/**
 * A Dofus mob drawn with GeckoLib, without the name tag of Minecraft: its name and health are drawn on the HUD
 * instead, see {@link MobLabels}.
 */
public class DofusMobRenderer<T extends DofusMobEntity & GeoAnimatable, R extends EntityRenderState> extends GeoEntityRenderer<T, R> {
    public DofusMobRenderer(EntityRendererProvider.Context context, GeoModel<T> model) {
        super(context, model);
    }

    @Override
    public boolean shouldShowName(T mob, double distanceToCameraSq) {
        return false;
    }
}
