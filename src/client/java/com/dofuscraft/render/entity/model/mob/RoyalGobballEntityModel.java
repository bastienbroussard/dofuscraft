package com.dofuscraft.render.entity.model.mob;

import com.dofuscraft.DofusCraft;
import com.dofuscraft.entity.RoyalGobballEntity;
import com.geckolib.model.GeoModel;
import com.geckolib.renderer.base.GeoRenderState;
import net.minecraft.resources.Identifier;

public class RoyalGobballEntityModel extends GeoModel<RoyalGobballEntity> {
    @Override
    public Identifier getModelResource(GeoRenderState renderState) {
        return Identifier.fromNamespaceAndPath(DofusCraft.MOD_ID, "royal_gobball");
    }

    @Override
    public Identifier getTextureResource(GeoRenderState renderState) {
        return Identifier.fromNamespaceAndPath(DofusCraft.MOD_ID, "textures/entity/mob/royal_gobball.png");
    }

    @Override
    public Identifier getAnimationResource(RoyalGobballEntity animatable) {
        return Identifier.fromNamespaceAndPath(DofusCraft.MOD_ID, "royal_gobball");
    }
}
