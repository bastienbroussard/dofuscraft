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
public class PiwiCapeModel extends HumanoidModel<HumanoidRenderState> {
    public PiwiCapeModel(ModelPart root) {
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
                        .texOffs(12, 16).addBox(-5.0F, 0.0F, 1.0F, 10.0F, 16.0F, 0.0F, new CubeDeformation(0.0F))
                        .texOffs(0, 0).addBox(-5.0F, 3.0F, 0.0F, 10.0F, 3.0F, 1.0F, new CubeDeformation(0.0F))
                        .texOffs(0, 6).addBox(-4.0F, 2.0F, 0.0F, 8.0F, 1.0F, 1.0F, new CubeDeformation(0.0F))
                        .texOffs(0, 10).addBox(-3.0F, 1.0F, 0.0F, 6.0F, 1.0F, 1.0F, new CubeDeformation(0.0F))
                        .texOffs(0, 12).addBox(-2.0F, 0.0F, 0.0F, 4.0F, 1.0F, 1.0F, new CubeDeformation(0.0F))
                        .texOffs(0, 8).addBox(-4.0F, 6.0F, 0.0F, 8.0F, 1.0F, 1.0F, new CubeDeformation(0.0F))
                        .texOffs(0, 4).addBox(-5.0F, 7.0F, 0.0F, 10.0F, 1.0F, 1.0F, new CubeDeformation(0.0F))
                        .texOffs(0, 14).addBox(2.0F, 8.0F, 0.0F, 3.0F, 1.0F, 1.0F, new CubeDeformation(0.0F))
                        .texOffs(10, 12).addBox(-5.0F, 8.0F, 0.0F, 3.0F, 1.0F, 1.0F, new CubeDeformation(0.0F))
                        .texOffs(14, 10).addBox(-5.0F, 9.0F, 0.0F, 2.0F, 1.0F, 1.0F, new CubeDeformation(0.0F))
                        .texOffs(8, 14).addBox(3.0F, 9.0F, 0.0F, 2.0F, 1.0F, 1.0F, new CubeDeformation(0.0F))
                        .texOffs(0, 16).addBox(4.0F, 10.0F, 0.0F, 1.0F, 1.0F, 1.0F, new CubeDeformation(0.0F))
                        .texOffs(14, 14).addBox(-5.0F, 10.0F, 0.0F, 1.0F, 1.0F, 1.0F, new CubeDeformation(0.0F)),
                PartPose.offset(0.0F, 8.0F, 0.0F));
        return LayerDefinition.create(modelData, 32, 32);
    }
}
