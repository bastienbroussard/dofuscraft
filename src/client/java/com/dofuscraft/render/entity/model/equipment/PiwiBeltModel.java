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
public class PiwiBeltModel extends HumanoidModel<HumanoidRenderState> {
	public PiwiBeltModel(ModelPart root) {
		super(root);
		// only the parts of the piece of equipment are drawn
		this.root().getAllParts().forEach(part -> part.visible = false);
		this.root().visible = true;
		this.body.visible = true;
	}

	public static LayerDefinition getTexturedModelData() {
		MeshDefinition modelData = HumanoidModel.createMesh(CubeDeformation.NONE, 0F);
		PartDefinition modelPartData = modelData.getRoot();
		PartDefinition Body = modelPartData.addOrReplaceChild(PartNames.BODY, CubeListBuilder.create()
						.texOffs(8, 0).addBox(-4.0F, 8.5F, -2.0F, 8.0F, 1.0F, 4.0F),
				PartPose.offset(0.0F, 0.0F, 0.0F));

		PartDefinition beltPivot = Body.addOrReplaceChild("belt_pivot", CubeListBuilder.create(), PartPose.offset(1.0F, 9F, -3.5F));

		beltPivot.addOrReplaceChild("knot_1", CubeListBuilder.create()
						.texOffs(0, 0).addBox(-1.0F, -3.0F, 1.1F, 1.0F, 3.0F, 1.0F),
				PartPose.offsetAndRotation(0.0F, 0.0F, 0.0F, 0.0F, 0.0F, 2.618F));

		beltPivot.addOrReplaceChild("knot_2", CubeListBuilder.create()
						.texOffs(0, 0).addBox(-1.0F, -3.0F, 1.0F, 1.0F, 3.0F, 1.0F),
				PartPose.offsetAndRotation(0.0F, 0.0F, 0.0F, 0.0F, 0.0F, -2.618F));

		return LayerDefinition.create(modelData, 32, 8);
	}
}