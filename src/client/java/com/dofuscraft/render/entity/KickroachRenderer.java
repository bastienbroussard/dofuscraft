package com.dofuscraft.render.entity;

import com.dofuscraft.entity.KickroachEntity;
import com.dofuscraft.render.entity.model.mob.MobModels;
import com.geckolib.renderer.layer.builtin.AutoGlowingGeoLayer;
import net.minecraft.client.renderer.culling.Frustum;
import net.minecraft.client.renderer.entity.EntityRendererProvider;
import net.minecraft.client.renderer.entity.state.EntityRenderState;
import net.minecraft.world.phys.AABB;

/**
 * The Kankreblath, drawn as big as its hitbox (KickroachEntity#SIZE); the diamond of its ring glows in the dark
 * (textures/entity/mob/kickroach_glowmask.png).
 */
public class KickroachRenderer extends DofusMobRenderer<KickroachEntity, EntityRenderState> {
    // the clients know of its entrance this late, in ticks
    private static final int ENTRANCE_DELAY = 3;

    public KickroachRenderer(EntityRendererProvider.Context context) {
        super(context, MobModels.inTwoVersions("kickroach", false));
        this.withScale(KickroachEntity.SIZE);
        this.withRenderLayer(AutoGlowingGeoLayer::new);
    }

    // not standing there for an instant before it makes its entrance
    @Override
    public boolean shouldRender(KickroachEntity boss, Frustum frustum, double cameraX, double cameraY, double cameraZ, float partialTick) {
        return (boss.isEntering() || boss.tickCount > ENTRANCE_DELAY)
                && super.shouldRender(boss, frustum, cameraX, cameraY, cameraZ, partialTick);
    }

    // seen falling from above as it makes its entrance, while the spot it falls on is out of sight
    @Override
    protected AABB getBoundingBoxForCulling(KickroachEntity boss, float partialTick) {
        AABB box = super.getBoundingBoxForCulling(boss, partialTick);
        return boss.isEntering() ? box.expandTowards(0, KickroachEntity.ENTER_HEIGHT * KickroachEntity.SIZE * boss.getScale(), 0) : box;
    }
}
