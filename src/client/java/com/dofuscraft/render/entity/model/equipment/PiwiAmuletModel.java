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
public class PiwiAmuletModel extends HumanoidModel<HumanoidRenderState> {
    public PiwiAmuletModel(ModelPart root) {
        super(root);
        // only the parts of the piece of equipment are drawn
        this.root().getAllParts().forEach(part -> part.visible = false);
        this.root().visible = true;
        this.body.visible = true;
    }

    public static LayerDefinition getTexturedModelData() {
        MeshDefinition modelData = HumanoidModel.createMesh(CubeDeformation.NONE, 0F);
        PartDefinition modelPartData = modelData.getRoot();
        modelPartData.addOrReplaceChild(PartNames.BODY, CubeListBuilder.create()
                        .texOffs(0, 0).addBox(-7.0F, -1.0F, -6.0F, 13.0F, 13.0F, 8.0F)
                        .texOffs(40, 1).addBox(-2.0F, 5.0F, 2F, 3.0F, 3.0F, 1.0F)
                        .texOffs(35, 1).addBox(-1.0F, 7.0F, 3F, 1.0F, 1.0F, 1.0F),
                PartPose.ZERO);
        return LayerDefinition.create(modelData, 48, 24);
    }
}
