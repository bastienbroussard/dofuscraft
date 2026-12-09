package com.dofuscraft.render.effect;

import com.dofuscraft.HammerItem;
import com.dofuscraft.Miniature;
import com.dofuscraft.SpellItem;
import com.dofuscraft.AimedSpellItem;
import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.blaze3d.vertex.VertexConsumer;
import net.fabricmc.api.EnvType;
import net.fabricmc.api.Environment;
import net.fabricmc.fabric.api.client.rendering.v1.level.LevelRenderContext;
import net.fabricmc.fabric.api.client.rendering.v1.level.LevelRenderEvents;
import net.minecraft.client.Minecraft;
import net.minecraft.client.player.LocalPlayer;
import net.minecraft.client.renderer.rendertype.RenderTypes;
import net.minecraft.util.Mth;
import net.minecraft.util.Util;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.phys.HitResult;
import net.minecraft.world.phys.Vec3;

/**
 * Where the spell in the main hand of the player would be cast, drawn on the ground while he holds it, like the cells
 * lit up under the cursor in Dofus: a disc under the creature it would hit, as wide as it, in red, or on the ground, in
 * green. Nothing out of its range. As a spell struck with the sword is cast, the disc is pressed down and springs
 * back, lit up. The spells struck with the sword aim the way they are cast (AimedSpellItem#aim), the others
 * (SpellItem) at the block looked at. A hammer raised: the zone it would strike, in front of the player (HammerItem),
 * faint until it is raised enough to strike, pressed down as it is slammed. All as small as the player
 * (Miniature#scale): a tiny player sees his cells an eighth as wide.
 */
@Environment(EnvType.CLIENT)
public final class SpellTelegraph {
    // the disc on the ground, a cell; past the box of a creature (these distances, its edge and its lift times the size
    // of the player)
    private static final double CELL = 0.5;
    private static final double AROUND = 0.15;
    // its edge this wide
    private static final double EDGE = 0.08;
    // just above the ground
    private static final float LIFT = 0.02f;
    private static final int SEGMENTS = 32;
    private static final int GROUND = 0x40E040;
    private static final int CREATURE = 0xE04030;
    private static final float FILL = 0.3f;
    private static final float LINE = 0.85f;
    // cast: pressed down to this size, then springing back a bit past its own, lit up this much, in that long
    private static final float PRESSED = 0.7f;
    private static final float PRESS = 0.25f;
    private static final float CAST_FILL = 0.6f;
    private static final long PULSE_MILLIS = 300;

    // a hammer not raised enough yet to strike: fainter
    private static final float UNREADY = 0.4f;

    // when the player last cast a spell struck with the sword, slammed his hammer
    private static long castAt = Long.MIN_VALUE;
    private static long slammedAt = Long.MIN_VALUE;

    private SpellTelegraph() {
    }

    public static void register() {
        LevelRenderEvents.COLLECT_SUBMITS.register(SpellTelegraph::draw);
        AimedSpellItem.castByClient = aim -> castAt = Util.getMillis();
        HammerItem.slammedByClient = HammerItem.slammedByClient.andThen(player -> slammedAt = Util.getMillis());
    }

    private static void draw(LevelRenderContext context) {
        Minecraft client = Minecraft.getInstance();
        LocalPlayer player = client.player;
        if (player == null || client.level == null || player.isSpectator()) {
            return;
        }
        float partialTick = context.levelState().worldPartialTicks;
        float scale = Miniature.scale(player);
        ItemStack stack = player.getMainHandItem();
        Vec3 spot;
        double radius = CELL * scale;
        int color = GROUND;
        float fill = FILL;
        float line = LINE;
        if (stack.getItem() instanceof HammerItem) {
            long since = Util.getMillis() - slammedAt;
            boolean pulsing = since >= 0 && since < PULSE_MILLIS;
            boolean raised = player.isUsingItem() && player.getUseItem().getItem() instanceof HammerItem;
            if (!raised && !pulsing) {
                return;
            }
            spot = HammerItem.impact(client.level, player, partialTick);
            radius = HammerItem.zoneRadius(player);
            if (pulsing) {
                float progress = (float) since / PULSE_MILLIS;
                radius *= pressed(progress);
                fill = Mth.lerp(progress, CAST_FILL, FILL);
            } else if (player.getTicksUsingItem() < HammerItem.MIN_RAISE_TICKS) {
                fill *= UNREADY;
                line *= UNREADY;
            }
        } else if (stack.getItem() instanceof AimedSpellItem spell) {
            // seen from where the player is drawn, not from where he was at the last tick: it would jump each tick
            AimedSpellItem.Aim aim = spell.aim(client.level, player, stack, partialTick);
            if (aim == null) {
                return;
            }
            LivingEntity creature = aim.creature();
            if (creature != null) {
                // where it is drawn, between two ticks
                spot = creature.getPosition(partialTick);
                radius = creature.getBbWidth() / 2 + AROUND * scale;
                color = CREATURE;
            } else {
                spot = aim.spot();
            }
            long since = Util.getMillis() - castAt;
            if (since >= 0 && since < PULSE_MILLIS) {
                float progress = (float) since / PULSE_MILLIS;
                radius *= pressed(progress);
                fill = Mth.lerp(progress, CAST_FILL, FILL);
            }
        } else if (stack.getItem() instanceof SpellItem) {
            HitResult hit = player.pick(1000, partialTick, false);
            if (hit.getType() != HitResult.Type.BLOCK) {
                return;
            }
            spot = hit.getLocation();
        } else {
            return;
        }

        // the world is drawn around the camera, its rotation applied apart
        Vec3 camera = context.levelState().cameraRenderState.pos;
        PoseStack poseStack = context.poseStack();
        poseStack.pushPose();
        poseStack.translate(spot.x - camera.x, spot.y - camera.y + LIFT * scale, spot.z - camera.z);
        double disc = radius;
        double edge = EDGE * scale;
        int discColor = color;
        float discFill = fill;
        float discLine = line;
        context.submitNodeCollector().submitCustomGeometry(poseStack, RenderTypes.debugQuads(), (pose, buffer) -> {
            ring(pose, buffer, 0, disc - edge, discColor, discFill);
            ring(pose, buffer, disc - edge, disc, discColor, discLine);
        });
        poseStack.popPose();
    }

    /**
     * How big the disc is that far into its pulse (0 to 1) as a spell is cast: quickly pressed down, then springing back
     * a bit past its size and settling.
     */
    private static float pressed(float progress) {
        if (progress < PRESS) {
            float t = progress / PRESS;
            return 1 - (1 - PRESSED) * (1 - (1 - t) * (1 - t));
        }
        // easeOutBack
        float t = (progress - PRESS) / (1 - PRESS) - 1;
        float back = 1 + 2.70158f * t * t * t + 1.70158f * t * t;
        return PRESSED + (1 - PRESSED) * back;
    }

    /** A flat ring from this radius to that one around the origin, a disc from 0: one quad per segment. */
    private static void ring(PoseStack.Pose pose, VertexConsumer buffer, double inner, double outer, int color, float alpha) {
        float red = (color >> 16 & 0xFF) / 255f;
        float green = (color >> 8 & 0xFF) / 255f;
        float blue = (color & 0xFF) / 255f;
        for (int i = 0; i < SEGMENTS; i++) {
            float from = i * Mth.TWO_PI / SEGMENTS;
            float to = (i + 1) * Mth.TWO_PI / SEGMENTS;
            vertex(pose, buffer, inner, from, red, green, blue, alpha);
            vertex(pose, buffer, outer, from, red, green, blue, alpha);
            vertex(pose, buffer, outer, to, red, green, blue, alpha);
            vertex(pose, buffer, inner, to, red, green, blue, alpha);
        }
    }

    private static void vertex(PoseStack.Pose pose, VertexConsumer buffer, double radius, float angle, float red, float green,
                               float blue, float alpha) {
        buffer.addVertex(pose, (float) (Mth.cos(angle) * radius), 0, (float) (Mth.sin(angle) * radius)).setColor(red, green, blue, alpha);
    }
}
