package com.dofuscraft.render.entity;

import com.dofuscraft.entity.spell.ConcentrationFistsEntity;
import com.geckolib.constant.dataticket.DataTicket;
import com.geckolib.renderer.base.BoneSnapshots;
import com.geckolib.renderer.base.GeoRenderState;
import com.geckolib.renderer.base.RenderPassInfo;
import net.fabricmc.api.EnvType;
import net.fabricmc.api.Environment;
import net.minecraft.client.renderer.entity.EntityRendererProvider;
import net.minecraft.client.renderer.entity.state.EntityRenderState;
import org.jetbrains.annotations.Nullable;

/**
 * The fists of rock of Concentration (ConcentrationFistsEntity), with their animation (tools/models/concentration_fists.py):
 * moved apart by half the width of the creature they close on, so that they close on its sides, and drawn bigger for
 * a big creature.
 */
@Environment(EnvType.CLIENT)
public class ConcentrationFistsRenderer extends SpellFxRenderer<ConcentrationFistsEntity> {
    private static final DataTicket<Float> WIDTH = DataTicket.create("dofuscraft_fists_width", Float.class);
    // the bones moved apart, with their side: the fist at -x of the model (in Blockbench) and its pebbles, then the
    // other one; a position of a bone moves it the other way along x
    private static final String[] LEFT = {"fist_left", "pebbles_left"};
    private static final String[] RIGHT = {"fist_right", "pebbles_right"};
    // how far from their middle the model goes, at most, in blocks: their back while they draw back, and their pebbles
    private static final float REACH = 1.8f;

    public ConcentrationFistsRenderer(EntityRendererProvider.Context context) {
        super(context, "concentration_fists", REACH, false);
    }

    @Override
    public void addRenderData(ConcentrationFistsEntity fists, @Nullable Void relatedObject, EntityRenderState renderState,
                              float partialTick) {
        super.addRenderData(fists, relatedObject, renderState, partialTick);
        renderState.addGeckolibData(WIDTH, fists.getCreatureWidth());
    }

    @Override
    public void adjustModelBonesForRender(RenderPassInfo<EntityRenderState> renderPassInfo, BoneSnapshots snapshots) {
        GeoRenderState renderState = renderPassInfo.renderState();
        // in pixels of the model, drawn size times bigger
        float apart = renderState.getOrDefaultGeckolibData(WIDTH, 0f) / 2 * 16 / size(renderState);
        if (apart <= 0) {
            return;
        }
        for (String bone : LEFT) {
            snapshots.ifPresent(bone, snapshot -> snapshot.setTranslateX(snapshot.getTranslateX() + apart));
        }
        for (String bone : RIGHT) {
            snapshots.ifPresent(bone, snapshot -> snapshot.setTranslateX(snapshot.getTranslateX() - apart));
        }
    }

    @Override
    protected double reach(ConcentrationFistsEntity fists) {
        return super.reach(fists) + fists.getCreatureWidth() / 2;
    }
}
