package com.dofuscraft.render.entity.model.spell;

import com.dofuscraft.DofusCraft;
import com.dofuscraft.entity.spell.HandEntity;
import net.minecraft.resources.Identifier;
import software.bernie.geckolib.model.GeoModel;
import software.bernie.geckolib.renderer.base.GeoRenderState;

public class HandEntityModel extends GeoModel<HandEntity> {
    @Override
    public Identifier getModelResource(GeoRenderState renderState) {
        return Identifier.fromNamespaceAndPath(DofusCraft.MOD_ID, "spell/hand");
    }

    @Override
    public Identifier getTextureResource(GeoRenderState renderState) {
        return Identifier.fromNamespaceAndPath(DofusCraft.MOD_ID, "textures/entity/spell/hand.png");
    }

    @Override
    public Identifier getAnimationResource(HandEntity animatable) {
        return Identifier.fromNamespaceAndPath(DofusCraft.MOD_ID, "spell/hand");
    }
}
