package com.dofuscraft.render.entity.model.mob;

import com.dofuscraft.DofusCraft;
import com.dofuscraft.entity.RoyalGobballEntity;
import net.minecraft.resources.Identifier;
import software.bernie.geckolib.model.GeoModel;
import software.bernie.geckolib.renderer.base.GeoRenderState;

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
