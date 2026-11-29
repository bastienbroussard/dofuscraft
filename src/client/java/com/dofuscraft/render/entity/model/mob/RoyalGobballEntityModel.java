package com.dofuscraft.render.entity.model.mob;

import com.dofuscraft.DofusCraft;
import com.dofuscraft.entity.RoyalGobballEntity;
import net.minecraft.util.Identifier;
import software.bernie.geckolib.model.GeoModel;

public class RoyalGobballEntityModel extends GeoModel<RoyalGobballEntity> {
    @Override
    public Identifier getModelResource(RoyalGobballEntity animatable) {
        return new Identifier(DofusCraft.MOD_ID, "geo/royal_gobball.geo.json");
    }

    @Override
    public Identifier getTextureResource(RoyalGobballEntity animatable) {
        return new Identifier(DofusCraft.MOD_ID, "textures/entity/mob/royal_gobball.png");
    }

    @Override
    public Identifier getAnimationResource(RoyalGobballEntity animatable) {
        return new Identifier(DofusCraft.MOD_ID, "animations/royal_gobball.animation.json");
    }
}
