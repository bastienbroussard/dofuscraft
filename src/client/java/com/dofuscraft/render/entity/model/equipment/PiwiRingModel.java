package com.dofuscraft.render.entity.model.equipment;

import net.fabricmc.api.EnvType;
import net.fabricmc.api.Environment;
import net.minecraft.client.model.*;
import net.minecraft.client.model.geom.ModelPart;
import net.minecraft.client.model.geom.PartNames;
import net.minecraft.client.model.geom.PartPose;
import net.minecraft.client.model.geom.builders.CubeDeformation;
import net.minecraft.client.model.geom.builders.CubeListBuilder;
import net.minecraft.client.model.geom.builders.LayerDefinition;
import net.minecraft.client.model.geom.builders.MeshDefinition;
import net.minecraft.client.model.geom.builders.PartDefinition;
import net.minecraft.client.renderer.entity.state.HumanoidRenderState;

@Environment(EnvType.CLIENT)
public class PiwiRingModel extends HumanoidModel<HumanoidRenderState> {
    public PiwiRingModel(ModelPart root) {
        super(root);
        // only the parts of the piece of equipment are drawn
        this.root().getAllParts().forEach(part -> part.visible = false);
        this.root().visible = true;
    }

    public static LayerDefinition getTexturedModelData() {
        MeshDefinition modelData = HumanoidModel.createMesh(CubeDeformation.NONE, 0F);
        PartDefinition modelPartData = modelData.getRoot();

        modelPartData.addOrReplaceChild(PartNames.LEFT_ARM, CubeListBuilder.create()
                        .texOffs(0, 0).addBox(-2F, 5.5F, -2.0F, 4.0F, 1.0F, 4.0F),
                PartPose.offset(5.0F, 2.0F, 0.0F));

        modelPartData.addOrReplaceChild(PartNames.RIGHT_ARM, CubeListBuilder.create()
                        .texOffs(0, 0).addBox(-2F, 5.5F, -2.0F, 4.0F, 1.0F, 4.0F),
                PartPose.offset(5.0F, 2.0F, 0.0F));

        return LayerDefinition.create(modelData, 16, 8);
    }

    public static LayerDefinition getSlimTexturedModelData() {
        MeshDefinition modelData = HumanoidModel.createMesh(CubeDeformation.NONE, 0F);
        PartDefinition modelPartData = modelData.getRoot();

        modelPartData.addOrReplaceChild(PartNames.LEFT_ARM, CubeListBuilder.create()
                        .texOffs(0, 0).addBox(-2F, 5.5F, -2.0F, 3.0F, 1.0F, 4.0F),
                PartPose.offset(5.0F, 2.0F, 0.0F));

        modelPartData.addOrReplaceChild(PartNames.RIGHT_ARM, CubeListBuilder.create()
                        .texOffs(0, 0).addBox(-2F, 5.5F, -2.0F, 4.0F, 1.0F, 4.0F),
                PartPose.offset(5.0F, 2.0F, 0.0F));

        return LayerDefinition.create(modelData, 16, 8);
    }
}
