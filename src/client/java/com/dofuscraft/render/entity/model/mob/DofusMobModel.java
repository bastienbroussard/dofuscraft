package com.dofuscraft.render.entity.model.mob;

import com.dofuscraft.DofusCraft;
import com.geckolib.animatable.GeoAnimatable;
import com.geckolib.model.GeoModel;
import com.geckolib.renderer.base.GeoRenderState;
import net.minecraft.resources.Identifier;

/**
 * The model of a mob made by one of the scripts of tools/models: its geometry, animations and texture all named after
 * it (geckolib/models/<name>.geo.json, geckolib/animations/<name>.animation.json, textures/entity/mob/<name>.png).
 */
public class DofusMobModel<T extends GeoAnimatable> extends GeoModel<T> {
    private final Identifier model;
    private final Identifier texture;

    public DofusMobModel(String name) {
        this.model = Identifier.fromNamespaceAndPath(DofusCraft.MOD_ID, name);
        this.texture = Identifier.fromNamespaceAndPath(DofusCraft.MOD_ID, "textures/entity/mob/" + name + ".png");
    }

    @Override
    public Identifier getModelResource(GeoRenderState renderState) {
        return this.model;
    }

    @Override
    public Identifier getTextureResource(GeoRenderState renderState) {
        return this.texture;
    }

    @Override
    public Identifier getAnimationResource(T animatable) {
        return this.model;
    }
}
