package com.dofuscraft.render.effect;

import com.dofuscraft.entity.ArachnauseaEntity;
import com.dofuscraft.entity.WebBallEntity;
import net.fabricmc.api.EnvType;
import net.fabricmc.api.Environment;
import net.fabricmc.fabric.api.client.rendering.v1.level.LevelRenderContext;
import net.fabricmc.fabric.api.client.rendering.v1.level.LevelRenderEvents;
import net.minecraft.client.Minecraft;
import net.minecraft.client.multiplayer.ClientLevel;
import net.minecraft.client.renderer.rendertype.RenderTypes;
import net.minecraft.core.BlockPos;
import net.minecraft.util.ARGB;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.phys.Vec3;

import java.util.ArrayList;
import java.util.List;

/**
 * The thread of the arachnausea (Toile Fragile), from its fangs to its web ball, or to the player it is stuck on: slack
 * as the ball flies, tight once it pulls. As bright as the place it is in, the caves being dark.
 */
@Environment(EnvType.CLIENT)
public final class WebThreadRenderer {
    private static final int WEB = 0xECECE4;
    private static final double RADIUS = 0.02;
    private static final int SIDES = 5;
    private static final int PIECES = 8;
    private static final double SLACK = 0.18;
    private static final float ALPHA = 0.95f;
    private static final float DARKEST = 0.25f;

    private WebThreadRenderer() {
    }

    public static void register() {
        LevelRenderEvents.COLLECT_SUBMITS.register(WebThreadRenderer::draw);
    }

    private record Thread(Vec3 from, Vec3 to, double slack, int color) {
        Vec3 at(double share) {
            return this.from.lerp(this.to, share).subtract(0, this.slack * 4 * share * (1 - share), 0);
        }
    }

    private static void draw(LevelRenderContext context) {
        ClientLevel level = Minecraft.getInstance().level;
        if (level == null) {
            return;
        }
        float partialTick = context.levelState().worldPartialTicks;
        List<Thread> threads = new ArrayList<>();
        for (Entity entity : level.entitiesForRendering()) {
            if (entity instanceof WebBallEntity web && web.getOwner() instanceof ArachnauseaEntity arachnausea) {
                Player caught = web.caught();
                Vec3 to = caught == null ? web.getPosition(partialTick) : caught.getPosition(partialTick).add(0, caught.getBbHeight() * 0.5, 0);
                float light = Math.max(DARKEST, level.getMaxLocalRawBrightness(BlockPos.containing(to)) / 15f);
                threads.add(new Thread(arachnausea.mouth().add(arachnausea.getPosition(partialTick).subtract(arachnausea.position())), to, caught == null ? SLACK : 0, ARGB.scaleRGB(0xFF000000 | WEB, light) & 0xFFFFFF));
            }
        }
        if (threads.isEmpty()) {
            return;
        }
        Vec3 camera = context.levelState().cameraRenderState.pos;
        context.submitNodeCollector().submitCustomGeometry(context.poseStack(), RenderTypes.debugQuads(), (pose, buffer) -> {
            BeamGeometry geometry = new BeamGeometry(pose, buffer, camera);
            for (Thread thread : threads) {
                for (int i = 0; i < PIECES; i++) {
                    geometry.tube(thread.at((double) i / PIECES), thread.at((i + 1.0) / PIECES), RADIUS, RADIUS, thread.color(), ALPHA, ALPHA, SIDES);
                }
            }
        });
    }
}
