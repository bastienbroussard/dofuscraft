package com.dofuscraft.render.entity;

import com.dofuscraft.DofusCraft;
import com.dofuscraft.DofusEquipmentType;
import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.datafixers.util.Pair;
import com.mojang.math.Axis;
import net.fabricmc.api.EnvType;
import net.fabricmc.api.Environment;
import net.fabricmc.fabric.api.client.rendering.v1.TransformCopyingModel;
import net.minecraft.client.model.HumanoidModel;
import net.minecraft.client.renderer.SubmitNodeCollector;
import net.minecraft.client.renderer.entity.state.AvatarRenderState;
import net.minecraft.client.renderer.entity.state.HumanoidRenderState;
import net.minecraft.client.renderer.texture.OverlayTexture;
import net.minecraft.resources.Identifier;

import java.util.function.Supplier;

/**
 * Draws a piece of Dofus equipment on a player or an armor stand, posed like it: the parts of its model take the
 * transforms of the parts of the same name of the model of the entity.
 */
@Environment(EnvType.CLIENT)
public class DofusEquipmentRenderer {
    private final Identifier texture;
    private final HumanoidModel<HumanoidRenderState> model;
    // a ring is drawn on one arm: the same model a second time, drawn on the other one. The models are drawn after the
    // frame is made, so the arm shown can't be switched between the two rings
    private final HumanoidModel<HumanoidRenderState> otherArmModel;

    public DofusEquipmentRenderer(String textureName, Supplier<? extends HumanoidModel<HumanoidRenderState>> model) {
        this.texture = Identifier.fromNamespaceAndPath(DofusCraft.MOD_ID, "textures/entity/equipment/" + textureName + ".png");
        this.model = model.get();
        this.otherArmModel = model.get();
    }

    public <S extends HumanoidRenderState> void render(DofusEquipmentType type, boolean leftArm, HumanoidModel<S> contextModel,
                                                          S state, PoseStack matrices, SubmitNodeCollector queue, int light) {
        HumanoidModel<HumanoidRenderState> model = this.model;
        if (type == DofusEquipmentType.RING) {
            // the first model on the left arm, the other one on the right arm, for good
            this.model.leftArm.visible = true;
            this.model.rightArm.visible = false;
            this.otherArmModel.leftArm.visible = false;
            this.otherArmModel.rightArm.visible = true;
            if (!leftArm) {
                model = this.otherArmModel;
            }
        }

        if (type == DofusEquipmentType.AMULET) {
            matrices.translate(-0.015f, 0f, -0.1f);
            matrices.scale(0.5f, 0.5f, 0.5f);
            matrices.rotate(Axis.YP.rotationDegrees(180));
        }
        else if (type == DofusEquipmentType.HAT || type == DofusEquipmentType.BELT || type == DofusEquipmentType.RING) {
            matrices.scale(1.2f, 1.2f, 1.2f);
        }
        else if (type == DofusEquipmentType.BOOTS) {
            matrices.translate(0f, -0.15f, 0.02f);
            matrices.scale(1.1f, 1.1f, 1.1f);
        }
        else if (type == DofusEquipmentType.CLOAK) {
            matrices.translate(0.0f, 0.0f, 0.17f);
            matrices.scale(1.1f, 1.1f, 1.1f);
            if (state instanceof AvatarRenderState player) {
                // swinging like the vanilla cape, whose angles the player renderer works out (see PlayerCapeModel)
                float up = player.capeFlap;
                float back = player.capeLean;
                float side = player.capeLean2;
                if (player.isCrouching) {
                    up += 25.0f;
                }
                matrices.rotate(Axis.XP.rotationDegrees(6.0f + back / 2.0f + up));
                matrices.rotate(Axis.ZP.rotationDegrees(side / 2.0f));
                matrices.rotate(Axis.YP.rotationDegrees(180.0f - side / 2.0f));
            }
        }

        queue.submitModel(TransformCopyingModel.create(contextModel, model, false), Pair.of(state, state), matrices,
                model.renderType(this.texture), light, OverlayTexture.NO_OVERLAY, -1, null, state.outlineColor);
    }
}
