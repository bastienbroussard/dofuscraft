package com.dofuscraft.render.entity.model.mob;

import com.dofuscraft.DofusCraft;
import com.geckolib.animatable.GeoAnimatable;
import com.geckolib.constant.dataticket.DataTicket;
import com.geckolib.model.GeoModel;
import com.geckolib.renderer.base.GeoRenderState;
import net.minecraft.resources.Identifier;
import org.jetbrains.annotations.Nullable;

/**
 * The model of a mob made by one of the scripts of tools/models: its geometry, animations and texture all named after
 * it (geckolib/models/<name>.geo.json, geckolib/animations/<name>.animation.json, textures/entity/mob/<name>.png). Some
 * have a simple version besides, see MobModels.
 */
public class DofusMobModel<T extends GeoAnimatable> extends GeoModel<T> {
    private static final DataTicket<Boolean> SIMPLE = DataTicket.create("dofuscraft_simple_model", Boolean.class);

    private final String name;
    private final Identifier model;
    private final Identifier texture;
    @Nullable
    private final Identifier simpleModel;
    @Nullable
    private final Identifier simpleTexture;

    public DofusMobModel(String name) {
        this(name, null);
    }

    DofusMobModel(String name, @Nullable String simpleName) {
        this.name = name;
        this.model = modelOf(name);
        this.texture = textureOf(name);
        this.simpleModel = simpleName != null ? modelOf(simpleName) : null;
        this.simpleTexture = simpleName != null ? textureOf(simpleName) : null;
    }

    private static Identifier modelOf(String name) {
        return Identifier.fromNamespaceAndPath(DofusCraft.MOD_ID, name);
    }

    private static Identifier textureOf(String name) {
        return Identifier.fromNamespaceAndPath(DofusCraft.MOD_ID, "textures/entity/mob/" + name + ".png");
    }

    private boolean isSimple(T animatable) {
        return this.simpleModel != null && MobModels.isSimple(this.name, animatable);
    }

    @Override
    public void addAdditionalStateData(T animatable, @Nullable Object relatedObject, GeoRenderState renderState) {
        renderState.addGeckolibData(SIMPLE, this.isSimple(animatable));
    }

    @Override
    public Identifier getModelResource(GeoRenderState renderState) {
        return renderState.getOrDefaultGeckolibData(SIMPLE, false) ? this.simpleModel : this.model;
    }

    @Override
    public Identifier getTextureResource(GeoRenderState renderState) {
        return renderState.getOrDefaultGeckolibData(SIMPLE, false) ? this.simpleTexture : this.texture;
    }

    @Override
    public Identifier getAnimationResource(T animatable) {
        return this.isSimple(animatable) ? this.simpleModel : this.model;
    }
}
