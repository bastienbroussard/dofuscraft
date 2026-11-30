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
public class PiwiSandalsModel extends HumanoidModel<HumanoidRenderState> {
	public PiwiSandalsModel(ModelPart root) {
		super(root);
		// only the parts of the piece of equipment are drawn
		this.root().getAllParts().forEach(part -> part.visible = false);
		this.root().visible = true;
		this.leftLeg.visible = true;
		this.rightLeg.visible = true;
	}

	public static LayerDefinition getTexturedModelData() {
		MeshDefinition modelData = HumanoidModel.createMesh(CubeDeformation.NONE, 0F);
		PartDefinition modelPartData = modelData.getRoot();

		modelPartData.addOrReplaceChild(PartNames.LEFT_LEG, CubeListBuilder.create()
						.texOffs(0, 0).addBox(-2.1F, 10.0F, -4.0F, 4.0F, 2.0F, 6.0F)
						.texOffs(21, 6).addBox(-2.1F, 9.0F, -3.0F, 4.0F, 1.0F, 1.0F)
						.texOffs(21, 6).addBox(-2.1F, 9.0F, 0.0F, 4.0F, 1.0F, 1.0F),
				PartPose.offset(-1.9F, 12.0F, 0.0F));

		modelPartData.addOrReplaceChild(PartNames.RIGHT_LEG, CubeListBuilder.create()
						.texOffs(0, 0).addBox(-2F, 10.0F, -4.0F, 4.0F, 2.0F, 6.0F)
						.texOffs(21, 6).addBox(-2F, 9.0F, -3.0F, 4.0F, 1.0F, 1.0F)
						.texOffs(21, 6).addBox(-2F, 9.0F, 0.0F, 4.0F, 1.0F, 1.0F),
				PartPose.offset(-1.9F, 12.0F, 0.0F));

		return LayerDefinition.create(modelData, 32, 8);
	}
}