package com.dofuscraft.render.entity;

import com.dofuscraft.DofusCraft;
import com.dofuscraft.DofusEquipmentType;
import com.mojang.datafixers.util.Pair;
import net.fabricmc.api.EnvType;
import net.fabricmc.api.Environment;
import net.fabricmc.fabric.api.client.rendering.v1.TransformCopyingModel;
import net.minecraft.client.render.OverlayTexture;
import net.minecraft.client.render.command.OrderedRenderCommandQueue;
import net.minecraft.client.render.entity.model.BipedEntityModel;
import net.minecraft.client.render.entity.state.BipedEntityRenderState;
import net.minecraft.client.render.entity.state.PlayerEntityRenderState;
import net.minecraft.client.util.math.MatrixStack;
import net.minecraft.util.Identifier;
import net.minecraft.util.math.RotationAxis;

import java.util.function.Supplier;

/**
 * Draws a piece of Dofus equipment on a player or an armor stand, posed like it: the parts of its model take the
 * transforms of the parts of the same name of the model of the entity.
 */
@Environment(EnvType.CLIENT)
public class DofusEquipmentRenderer {
    private final Identifier texture;
    private final BipedEntityModel<BipedEntityRenderState> model;
    // a ring is drawn on one arm: the same model a second time, drawn on the other one. The models are drawn after the
    // frame is made, so the arm shown can't be switched between the two rings
    private final BipedEntityModel<BipedEntityRenderState> otherArmModel;

    public DofusEquipmentRenderer(String textureName, Supplier<? extends BipedEntityModel<BipedEntityRenderState>> model) {
        this.texture = Identifier.of(DofusCraft.MOD_ID, "textures/entity/equipment/" + textureName + ".png");
        this.model = model.get();
        this.otherArmModel = model.get();
    }

    public <S extends BipedEntityRenderState> void render(DofusEquipmentType type, boolean leftArm, BipedEntityModel<S> contextModel,
                                                          S state, MatrixStack matrices, OrderedRenderCommandQueue queue, int light) {
        BipedEntityModel<BipedEntityRenderState> model = this.model;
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
            matrices.multiply(RotationAxis.POSITIVE_Y.rotationDegrees(180));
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
            if (state instanceof PlayerEntityRenderState player) {
                // swinging like the vanilla cape, whose angles the player renderer works out (see PlayerCapeModel)
                float up = player.field_53536;
                float back = player.field_53537;
                float side = player.field_53538;
                if (player.isInSneakingPose) {
                    up += 25.0f;
                }
                matrices.multiply(RotationAxis.POSITIVE_X.rotationDegrees(6.0f + back / 2.0f + up));
                matrices.multiply(RotationAxis.POSITIVE_Z.rotationDegrees(side / 2.0f));
                matrices.multiply(RotationAxis.POSITIVE_Y.rotationDegrees(180.0f - side / 2.0f));
            }
        }

        queue.submitModel(TransformCopyingModel.create(contextModel, model, false), Pair.of(state, state), matrices,
                model.getLayer(this.texture), light, OverlayTexture.DEFAULT_UV, state.outlineColor, null);
    }
}
