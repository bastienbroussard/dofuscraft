package com.dofuscraft.render.entity.model.mob;

import com.dofuscraft.DofusCraft;
import com.dofuscraft.entity.PiwiEntity;
import net.minecraft.resources.Identifier;
import software.bernie.geckolib.model.GeoModel;
import software.bernie.geckolib.renderer.base.GeoRenderState;

public class PiwiEntityModel extends GeoModel<PiwiEntity> {
    @Override
    public Identifier getModelResource(GeoRenderState renderState) {
        return Identifier.fromNamespaceAndPath(DofusCraft.MOD_ID, "piwi");
    }

    @Override
    public Identifier getTextureResource(GeoRenderState renderState) {
        return Identifier.fromNamespaceAndPath(DofusCraft.MOD_ID, "textures/entity/mob/piwi/blue_piwi.png");
    }

    @Override
    public Identifier getAnimationResource(PiwiEntity animatable) {
        return Identifier.fromNamespaceAndPath(DofusCraft.MOD_ID, "piwi");
    }
}
