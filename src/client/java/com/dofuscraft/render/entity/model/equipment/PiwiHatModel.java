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
public class PiwiHatModel extends HumanoidModel<HumanoidRenderState> {
    public PiwiHatModel(ModelPart root) {
        super(root);
        // only the parts of the piece of equipment are drawn
        this.root().getAllParts().forEach(part -> part.visible = false);
        this.root().visible = true;
        this.head.visible = true;
    }

    public static LayerDefinition getTexturedModelData() {
        MeshDefinition modelData = HumanoidModel.createMesh(CubeDeformation.NONE, 0F);
        PartDefinition modelPartData = modelData.getRoot();
        PartDefinition head = modelPartData.addOrReplaceChild(PartNames.HEAD, CubeListBuilder.create()
                        .texOffs(0, 0).addBox(-4.0F, -8.0F, -4.0F, 8.0F, 8.0F, 8.0F)
                        .texOffs(1, 3).addBox(-1.0F, -6.0F, -5.0F, 2.0F, 1.0F, 1.0F)
                        .texOffs(24, 1).addBox(-1.0F, -12.0F, -1.0F, 2.0F, 4.0F, 2.0F),
                PartPose.ZERO);
        // the biped model expects the hat layer in the head
        head.addOrReplaceChild(PartNames.HAT, CubeListBuilder.create(), PartPose.ZERO);
        return LayerDefinition.create(modelData, 32, 16);
    }
}