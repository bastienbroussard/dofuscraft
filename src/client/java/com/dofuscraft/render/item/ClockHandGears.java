package com.dofuscraft.render.item;

import com.dofuscraft.DofusCraft;
import com.dofuscraft.render.player.SpellGestures;
import com.dofuscraft.spell.SpellGesture;
import com.dofuscraft.spell.XelorSpells;
import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.blaze3d.vertex.VertexConsumer;
import com.mojang.math.Axis;
import net.fabricmc.api.EnvType;
import net.fabricmc.api.Environment;
import net.fabricmc.fabric.api.client.rendering.v1.RenderStateDataKey;
import net.minecraft.client.Minecraft;
import net.minecraft.client.renderer.SubmitNodeCollector;
import net.minecraft.client.renderer.rendertype.RenderTypes;
import net.minecraft.util.ARGB;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.HumanoidArm;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemDisplayContext;
import net.minecraft.world.item.ItemStack;
import org.jetbrains.annotations.Nullable;
import org.joml.Vector3f;

/**
 * The two gears of light the Xélor casts Ralentissement and Pétrification through, like in Dofus (AnimAttaque503): a big
 * one and a small one behind it, on the same axle, which is here the hand of the clock he holds: they go along with it,
 * in the hand of any player, in first and third person. They grow as they start turning, slow down, then fade out.
 */
@Environment(EnvType.CLIENT)
public final class ClockHandGears {
    /** How the gears are now: turned that far, in radians, that big, seen that much. */
    public record Turning(float angle, float size, float opacity) {
    }

    /** Put on the render state of the item by ItemModelManagerMixin: null if it has no gears. */
    public static final RenderStateDataKey<Turning> GEARS = RenderStateDataKey.create(() -> DofusCraft.MOD_ID + ":clock_hand_gears");

    // in seconds since he casts: they grow a bit too big, settle, turn fast then slowly, fade out until the end of his gesture
    private static final float GROWN = 0.16f;
    private static final float SETTLED = 0.24f;
    private static final float SLOWED = 0.6f;
    private static final float FADE = 0.8f;
    private static final float END = 1.08f;
    private static final float FAST_TURN = 150 * Mth.DEG_TO_RAD;
    private static final float SLOW_TURN = 50 * Mth.DEG_TO_RAD;
    private static final float OPACITY = 0.85f;

    // the hand of the clock on its texture, going to its top right corner: where the gears are on it, from the bottom left,
    // the big one just past its scrolls
    private static final float BIG_AT = 0.62f;
    private static final float SMALL_AT = 0.4f;
    private static final float SMALL = 0.55f;
    private static final float SMALL_OPACITY = 0.7f;
    // a gear: a ring of that many sides, its corners that far from its middle, a tooth in the middle of each side
    private static final int SIDES = 12;
    private static final float INNER = 0.25f;
    private static final float OUTER = 0.35f;
    private static final float HALF_DEPTH = 0.05f;
    private static final float TOOTH_HALF_WIDTH = 0.05f;
    private static final float TOOTH_HEIGHT = 0.08f;
    private static final int FACE = 0xF5FAFF;
    private static final int OUTSIDE = 0x96C4FF;
    private static final int INSIDE = 0x68A0F6;

    // the gears of the item being drawn, see ItemRenderStateMixin
    @Nullable
    private static Turning drawing;

    private ClockHandGears() {
    }

    /** How the gears turn now around the item held there by the entity: null if it has none. */
    @Nullable
    public static Turning of(@Nullable LivingEntity holder, ItemStack stack, ItemDisplayContext context) {
        boolean inHand = context.firstPerson() || context == ItemDisplayContext.THIRD_PERSON_LEFT_HAND
                || context == ItemDisplayContext.THIRD_PERSON_RIGHT_HAND;
        if (!inHand || !(holder instanceof Player player) || !XelorSpells.isCastThroughGears(stack)
                || context.leftHand() != (player.getMainArm() == HumanoidArm.LEFT)) {
            return null;
        }
        SpellGestures.Playing playing = SpellGestures.playing(player, Minecraft.getInstance().getDeltaTracker().getGameTimeDeltaPartialTick(true));
        if (playing == null || playing.gesture() != SpellGesture.POINT_CLOCK_HAND || playing.time() >= END) {
            return null;
        }
        float time = playing.time();
        float size = time < GROWN ? Mth.lerp(slowing(time / GROWN), 0.1f, 1.12f)
                : Mth.lerp(Math.min((time - GROWN) / (SETTLED - GROWN), 1), 1.12f, 1);
        float angle = FAST_TURN * slowing(Math.min(time / SLOWED, 1)) + SLOW_TURN * Math.max(time - SLOWED, 0) / (END - SLOWED);
        float opacity = OPACITY * Math.min((END - time) / (END - FADE), 1);
        return new Turning(angle, size, opacity);
    }

    private static float slowing(float progress) {
        return 1 - (1 - progress) * (1 - progress);
    }

    /** Called by ItemRenderStateMixin around the drawing of an item, with what ItemModelManagerMixin put on it. */
    public static void beginItem(@Nullable Turning gears) {
        drawing = gears;
    }

    public static void endItem() {
        drawing = null;
    }

    /** Called by ItemLayerRenderStateMixin once a layer of an item is placed, its model going from 0 to 1. */
    public static void onItemLayerPlaced(PoseStack matrices, SubmitNodeCollector queue) {
        Turning turning = drawing;
        if (turning == null) {
            return;
        }
        // the small one turns the other way
        submit(matrices, queue, SMALL_AT, SMALL * turning.size(), -turning.angle(), SMALL_OPACITY * turning.opacity());
        submit(matrices, queue, BIG_AT, turning.size(), turning.angle(), turning.opacity());
    }

    private static void submit(PoseStack matrices, SubmitNodeCollector queue, float at, float size, float angle, float opacity) {
        matrices.pushPose();
        matrices.translate(at, at, 0.5f);
        // its axle, along z, to the top right corner
        matrices.rotate(Axis.ZP.rotationDegrees(45));
        matrices.rotate(Axis.YP.rotationDegrees(90));
        matrices.rotate(Axis.ZP.rotation(angle));
        matrices.scale(size, size, size);
        queue.submitCustomGeometry(matrices, RenderTypes.debugQuads(), (pose, buffer) -> new Gear(pose, buffer, opacity).draw());
        matrices.popPose();
    }

    /** A gear around z being drawn: only its faces turned to the camera, where its pose starts from, as it is see-through. */
    private record Gear(PoseStack.Pose pose, VertexConsumer buffer, float opacity) {
        private void draw() {
            // the middle of a side is nearer than its corners
            float side = OUTER * Mth.cos(Mth.PI / SIDES);
            for (int k = 0; k < SIDES; k++) {
                float middle = k * Mth.TWO_PI / SIDES;
                Vector3f out = new Vector3f(Mth.cos(middle), Mth.sin(middle), 0);
                Vector3f along = new Vector3f(-out.y, out.x, 0);
                float halfOuter = OUTER * Mth.sin(Mth.PI / SIDES);
                float halfInner = INNER * Mth.sin(Mth.PI / SIDES);
                float near = INNER * Mth.cos(Mth.PI / SIDES);
                for (int face = -1; face <= 1; face += 2) {
                    Vector3f normal = new Vector3f(0, 0, face);
                    float z = face * HALF_DEPTH;
                    this.quad(normal, FACE, at(out, along, near, -halfInner, z), at(out, along, near, halfInner, z),
                            at(out, along, side, halfOuter, z), at(out, along, side, -halfOuter, z));
                    this.quad(normal, FACE, at(out, along, side, -TOOTH_HALF_WIDTH, z), at(out, along, side, TOOTH_HALF_WIDTH, z),
                            at(out, along, side + TOOTH_HEIGHT, TOOTH_HALF_WIDTH, z), at(out, along, side + TOOTH_HEIGHT, -TOOTH_HALF_WIDTH, z));
                    // beside its tooth, and the side of the tooth
                    float edge = face * TOOTH_HALF_WIDTH;
                    this.across(out, OUTSIDE, at(out, along, side, edge, 0), at(out, along, side, face * halfOuter, 0));
                    this.across(new Vector3f(along).mul(face), INSIDE, at(out, along, side, edge, 0), at(out, along, side + TOOTH_HEIGHT, edge, 0));
                }
                this.across(new Vector3f(out).negate(), INSIDE, at(out, along, near, -halfInner, 0), at(out, along, near, halfInner, 0));
                this.across(out, OUTSIDE, at(out, along, side + TOOTH_HEIGHT, -TOOTH_HALF_WIDTH, 0),
                        at(out, along, side + TOOTH_HEIGHT, TOOTH_HALF_WIDTH, 0));
            }
        }

        private static Vector3f at(Vector3f out, Vector3f along, float far, float aside, float z) {
            return new Vector3f(out).mul(far).fma(aside, along).add(0, 0, z);
        }

        // through its whole depth, from a point of its middle to another
        private void across(Vector3f normal, int color, Vector3f from, Vector3f to) {
            this.quad(normal, color, new Vector3f(from.x, from.y, -HALF_DEPTH), new Vector3f(to.x, to.y, -HALF_DEPTH),
                    new Vector3f(to.x, to.y, HALF_DEPTH), new Vector3f(from.x, from.y, HALF_DEPTH));
        }

        private void quad(Vector3f normal, int color, Vector3f a, Vector3f b, Vector3f c, Vector3f d) {
            Vector3f middle = new Vector3f(a).add(b).add(c).add(d).div(4);
            Vector3f ahead = new Vector3f(middle).fma(0.01f, normal);
            this.pose.pose().transformPosition(middle);
            this.pose.pose().transformPosition(ahead);
            if (ahead.sub(middle).dot(middle) >= 0) {
                return;
            }
            int tint = ARGB.color(this.opacity, color);
            for (Vector3f corner : new Vector3f[]{a, b, c, d}) {
                this.buffer.addVertex(this.pose, corner.x, corner.y, corner.z).setColor(tint);
            }
        }
    }
}
