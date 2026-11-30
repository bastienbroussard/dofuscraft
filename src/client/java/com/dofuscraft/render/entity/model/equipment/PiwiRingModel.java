package com.dofuscraft.render.entity.model.equipment;

import net.fabricmc.api.EnvType;
import net.fabricmc.api.Environment;
import net.minecraft.client.model.*;
import net.minecraft.client.render.entity.model.BipedEntityModel;
import net.minecraft.client.render.entity.model.EntityModelPartNames;
import net.minecraft.client.render.entity.state.BipedEntityRenderState;

@Environment(EnvType.CLIENT)
public class PiwiRingModel extends BipedEntityModel<BipedEntityRenderState> {
    public PiwiRingModel(ModelPart root) {
        super(root);
        this.setVisible(false);
    }

    public static TexturedModelData getTexturedModelData() {
        ModelData modelData = BipedEntityModel.getModelData(Dilation.NONE, 0F);
        ModelPartData modelPartData = modelData.getRoot();

        modelPartData.addChild(EntityModelPartNames.LEFT_ARM, ModelPartBuilder.create()
                        .uv(0, 0).cuboid(-2F, 5.5F, -2.0F, 4.0F, 1.0F, 4.0F),
                ModelTransform.origin(5.0F, 2.0F, 0.0F));

        modelPartData.addChild(EntityModelPartNames.RIGHT_ARM, ModelPartBuilder.create()
                        .uv(0, 0).cuboid(-2F, 5.5F, -2.0F, 4.0F, 1.0F, 4.0F),
                ModelTransform.origin(5.0F, 2.0F, 0.0F));

        return TexturedModelData.of(modelData, 16, 8);
    }

    public static TexturedModelData getSlimTexturedModelData() {
        ModelData modelData = BipedEntityModel.getModelData(Dilation.NONE, 0F);
        ModelPartData modelPartData = modelData.getRoot();

        modelPartData.addChild(EntityModelPartNames.LEFT_ARM, ModelPartBuilder.create()
                        .uv(0, 0).cuboid(-2F, 5.5F, -2.0F, 3.0F, 1.0F, 4.0F),
                ModelTransform.origin(5.0F, 2.0F, 0.0F));

        modelPartData.addChild(EntityModelPartNames.RIGHT_ARM, ModelPartBuilder.create()
                        .uv(0, 0).cuboid(-2F, 5.5F, -2.0F, 4.0F, 1.0F, 4.0F),
                ModelTransform.origin(5.0F, 2.0F, 0.0F));

        return TexturedModelData.of(modelData, 16, 8);
    }
}
