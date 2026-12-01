package com.dofuscraft.render.entity.model.mob;

import com.dofuscraft.DofusCraft;
import com.dofuscraft.entity.PiwiEntity;
import com.dofuscraft.render.entity.DofusMobRenderer;
import com.geckolib.model.GeoModel;
import com.geckolib.renderer.base.GeoRenderState;
import net.minecraft.resources.Identifier;

public class PiwiEntityModel extends GeoModel<PiwiEntity> {
    @Override
    public Identifier getModelResource(GeoRenderState renderState) {
        return Identifier.fromNamespaceAndPath(DofusCraft.MOD_ID, "piwi");
    }

    @Override
    public Identifier getTextureResource(GeoRenderState renderState) {
        // the one of its color
        String color = renderState.getOrDefaultGeckolibData(DofusMobRenderer.TEXTURE_VARIANT, "blue");
        return Identifier.fromNamespaceAndPath(DofusCraft.MOD_ID, "textures/entity/mob/piwi/" + color + "_piwi.png");
    }

    @Override
    public Identifier getAnimationResource(PiwiEntity animatable) {
        return Identifier.fromNamespaceAndPath(DofusCraft.MOD_ID, "piwi");
    }
}
