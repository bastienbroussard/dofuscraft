package com.dofuscraft.render.entity.feature;

import com.dofuscraft.DofusCraft;
import com.dofuscraft.DofusEquipment;
import com.dofuscraft.DofusEquipmentItem;
import com.dofuscraft.DofusEquipmentRendererRegistry;
import com.mojang.blaze3d.vertex.PoseStack;
import net.fabricmc.api.EnvType;
import net.fabricmc.api.Environment;
import net.fabricmc.fabric.api.client.rendering.v1.RenderStateDataKey;
import net.minecraft.client.model.HumanoidModel;
import net.minecraft.client.renderer.SubmitNodeCollector;
import net.minecraft.client.renderer.entity.RenderLayerParent;
import net.minecraft.client.renderer.entity.layers.RenderLayer;
import net.minecraft.client.renderer.entity.state.HumanoidRenderState;
import net.minecraft.world.item.ItemStack;

import java.util.List;

/**
 * Draws the Dofus equipment of a player or an armor stand (see DofusEquipment), which LivingEntityRendererMixin puts in
 * its render state.
 */
@Environment(EnvType.CLIENT)
public class DofusEquipmentFeatureRenderer<S extends HumanoidRenderState, M extends HumanoidModel<S>>
        extends RenderLayer<S, M> {
    public static final RenderStateDataKey<List<ItemStack>> EQUIPMENT = RenderStateDataKey.create(() -> DofusCraft.MOD_ID + ":equipment");

    private final boolean isSlim;

    public DofusEquipmentFeatureRenderer(RenderLayerParent<S, M> context, boolean isSlim) {
        super(context);
        this.isSlim = isSlim;
    }

    @Override
    public void submit(PoseStack matrices, SubmitNodeCollector queue, int light, S state, float limbAngle, float limbDistance) {
        List<ItemStack> equipment = state.getData(EQUIPMENT);
        if (equipment == null) {
            return;
        }
        for (int slot = 0; slot < equipment.size(); slot++) {
            var item = equipment.get(slot).getItem();
            if (item instanceof DofusEquipmentItem dofusEquipmentItem) {
                var renderer = DofusEquipmentRendererRegistry.getRenderer(item, this.isSlim);
                if (renderer != null) {
                    matrices.pushPose();
                    // the first ring on the left arm, the second one on the right arm
                    renderer.render(dofusEquipmentItem.getType(), slot != DofusEquipment.SECOND_RING, this.getParentModel(),
                            state, matrices, queue, light);
                    matrices.popPose();
                }
            }
        }
    }
}
