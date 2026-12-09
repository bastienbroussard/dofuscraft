package com.dofuscraft.render.entity;

import com.dofuscraft.DofusCraft;
import com.dofuscraft.entity.BombEntity;
import com.dofuscraft.entity.ThrownBombEntity;
import com.geckolib.animatable.GeoAnimatable;
import com.geckolib.constant.dataticket.DataTicket;
import com.geckolib.model.GeoModel;
import com.geckolib.renderer.GeoEntityRenderer;
import com.geckolib.renderer.base.GeoRenderState;
import com.geckolib.renderer.base.RenderPassInfo;
import com.geckolib.renderer.layer.builtin.AutoGlowingGeoLayer;
import com.mojang.math.Axis;
import net.fabricmc.api.EnvType;
import net.fabricmc.api.Environment;
import net.minecraft.client.renderer.culling.Frustum;
import net.minecraft.client.renderer.entity.EntityRendererProvider;
import net.minecraft.client.renderer.entity.state.EntityRenderState;
import net.minecraft.resources.Identifier;
import net.minecraft.world.entity.Entity;
import org.jetbrains.annotations.Nullable;

/**
 * The bombs of the Rogue (made by tools/models/rogue.py): BombEntity drawn bigger with its Combo, its spark glowing;
 * without the name tag of Minecraft, its name, Combo and health drawn on the HUD instead (MobLabels). Thrown
 * (ThrownBombEntity), the same bomb tumbling as it flies. Both as small as their Rogue: the scale of the bomb on the
 * ground is applied by GeckoLib (a creature's), the one of the thrown bomb here.
 */
@Environment(EnvType.CLIENT)
public final class BombRenderer {
    private static final DataTicket<Float> GROWTH = DataTicket.create("dofuscraft_bomb_growth", Float.class);
    private static final DataTicket<Float> SCALE = DataTicket.create("dofuscraft_thrown_bomb_scale", Float.class);
    // a thrown bomb turns over this many degrees a tick
    private static final float TUMBLE_DEGREES_PER_TICK = 24;
    // about its middle
    private static final float MIDDLE = 0.32f;
    // thrown, smaller than on the ground (it is in the hand); not drawn while it is still this close to the eyes, in blocks,
    // so soon after it was thrown, in ticks (like the items thrown in vanilla)
    private static final float THROWN_SCALE = 0.6f;
    private static final double NEAR_EYES = 2.5;
    private static final int NEAR_EYES_TICKS = 8;

    private BombRenderer() {
    }

    /** A bomb on the ground. */
    public static <R extends EntityRenderState> GeoEntityRenderer<BombEntity, R> bomb(EntityRendererProvider.Context context) {
        GeoEntityRenderer<BombEntity, R> renderer = new GeoEntityRenderer<>(context, new Model<>()) {
            @Override
            public void addRenderData(BombEntity bomb, @Nullable Void relatedObject, R renderState, float partialTick) {
                super.addRenderData(bomb, relatedObject, renderState, partialTick);
                renderState.addGeckolibData(GROWTH, bomb.growth());
            }

            @Override
            public void scaleModelForRender(RenderPassInfo<R> renderPassInfo, float widthScale, float heightScale) {
                float growth = renderPassInfo.renderState().getOrDefaultGeckolibData(GROWTH, 1f);
                super.scaleModelForRender(renderPassInfo, widthScale * growth, heightScale * growth);
            }

            @Override
            public boolean shouldShowName(BombEntity bomb, double distanceToCameraSq) {
                return false;
            }
        };
        renderer.withRenderLayer(AutoGlowingGeoLayer::new);
        return renderer;
    }

    /** A bomb thrown, tumbling. */
    public static <R extends EntityRenderState> GeoEntityRenderer<ThrownBombEntity, R> thrown(EntityRendererProvider.Context context) {
        GeoEntityRenderer<ThrownBombEntity, R> renderer = new GeoEntityRenderer<>(context, new Model<>()) {
            @Override
            public boolean shouldRender(ThrownBombEntity bomb, Frustum frustum, double cameraX, double cameraY, double cameraZ,
                                        float partialTick) {
                double nearEyes = NEAR_EYES * bomb.getScale();
                if (bomb.tickCount < NEAR_EYES_TICKS && bomb.distanceToSqr(cameraX, cameraY, cameraZ) < nearEyes * nearEyes) {
                    return false;
                }
                return super.shouldRender(bomb, frustum, cameraX, cameraY, cameraZ, partialTick);
            }

            @Override
            public void addRenderData(ThrownBombEntity bomb, @Nullable Void relatedObject, R renderState, float partialTick) {
                super.addRenderData(bomb, relatedObject, renderState, partialTick);
                renderState.addGeckolibData(SCALE, bomb.getScale());
            }

            @Override
            public void scaleModelForRender(RenderPassInfo<R> renderPassInfo, float widthScale, float heightScale) {
                float scale = THROWN_SCALE * renderPassInfo.renderState().getOrDefaultGeckolibData(SCALE, 1f);
                super.scaleModelForRender(renderPassInfo, widthScale * scale, heightScale * scale);
            }

            @Override
            public void adjustRenderPose(RenderPassInfo<R> renderPassInfo) {
                super.adjustRenderPose(renderPassInfo);
                float tumble = renderPassInfo.renderState().ageInTicks * TUMBLE_DEGREES_PER_TICK;
                renderPassInfo.poseStack().translate(0, MIDDLE, 0);
                renderPassInfo.poseStack().rotateDegrees(Axis.XP, tumble);
                renderPassInfo.poseStack().translate(0, -MIDDLE, 0);
            }
        };
        renderer.withRenderLayer(AutoGlowingGeoLayer::new);
        return renderer;
    }

    private static final class Model<T extends Entity & GeoAnimatable> extends GeoModel<T> {
        private static final Identifier RESOURCE = Identifier.fromNamespaceAndPath(DofusCraft.MOD_ID, "spell/rogue_bomb");
        private static final Identifier TEXTURE = Identifier.fromNamespaceAndPath(DofusCraft.MOD_ID, "textures/entity/spell/rogue_bomb.png");

        @Override
        public Identifier getModelResource(GeoRenderState renderState) {
            return RESOURCE;
        }

        @Override
        public Identifier getTextureResource(GeoRenderState renderState) {
            return TEXTURE;
        }

        @Override
        public Identifier getAnimationResource(T animatable) {
            return RESOURCE;
        }
    }
}
