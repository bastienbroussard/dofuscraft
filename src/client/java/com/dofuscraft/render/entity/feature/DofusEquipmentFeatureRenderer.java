package com.dofuscraft.render.entity.feature;

import com.dofuscraft.DofusCraft;
import com.dofuscraft.DofusEquipment;
import com.dofuscraft.DofusEquipmentItem;
import com.dofuscraft.DofusEquipmentRendererRegistry;
import net.fabricmc.api.EnvType;
import net.fabricmc.api.Environment;
import net.fabricmc.fabric.api.client.rendering.v1.RenderStateDataKey;
import net.minecraft.client.render.command.OrderedRenderCommandQueue;
import net.minecraft.client.render.entity.feature.FeatureRenderer;
import net.minecraft.client.render.entity.feature.FeatureRendererContext;
import net.minecraft.client.render.entity.model.BipedEntityModel;
import net.minecraft.client.render.entity.state.BipedEntityRenderState;
import net.minecraft.client.util.math.MatrixStack;
import net.minecraft.item.ItemStack;

import java.util.List;

/**
 * Draws the Dofus equipment of a player or an armor stand (see DofusEquipment), which LivingEntityRendererMixin puts in
 * its render state.
 */
@Environment(EnvType.CLIENT)
public class DofusEquipmentFeatureRenderer<S extends BipedEntityRenderState, M extends BipedEntityModel<S>>
        extends FeatureRenderer<S, M> {
    public static final RenderStateDataKey<List<ItemStack>> EQUIPMENT = RenderStateDataKey.create(() -> DofusCraft.MOD_ID + ":equipment");

    private final boolean isSlim;

    public DofusEquipmentFeatureRenderer(FeatureRendererContext<S, M> context, boolean isSlim) {
        super(context);
        this.isSlim = isSlim;
    }

    @Override
    public void render(MatrixStack matrices, OrderedRenderCommandQueue queue, int light, S state, float limbAngle, float limbDistance) {
        List<ItemStack> equipment = state.getData(EQUIPMENT);
        if (equipment == null) {
            return;
        }
        for (int slot = 0; slot < equipment.size(); slot++) {
            var item = equipment.get(slot).getItem();
            if (item instanceof DofusEquipmentItem dofusEquipmentItem) {
                var renderer = DofusEquipmentRendererRegistry.getRenderer(item, this.isSlim);
                if (renderer != null) {
                    matrices.push();
                    // the first ring on the left arm, the second one on the right arm
                    renderer.render(dofusEquipmentItem.getType(), slot != DofusEquipment.SECOND_RING, this.getContextModel(),
                            state, matrices, queue, light);
                    matrices.pop();
                }
            }
        }
    }
}
