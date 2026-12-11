package com.dofuscraft.render.item;

import com.dofuscraft.DofusCraft;
import com.dofuscraft.render.player.SpellGestures;
import com.dofuscraft.spell.RogueSpells;
import com.dofuscraft.spell.SpellGesture;
import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.blaze3d.vertex.VertexConsumer;
import com.mojang.math.Axis;
import net.fabricmc.api.EnvType;
import net.fabricmc.api.Environment;
import net.fabricmc.fabric.api.client.rendering.v1.RenderStateDataKey;
import net.minecraft.client.Minecraft;
import net.minecraft.client.renderer.SubmitNodeCollector;
import net.minecraft.client.renderer.rendertype.RenderTypes;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.HumanoidArm;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemDisplayContext;
import net.minecraft.world.item.ItemStack;
import org.jetbrains.annotations.Nullable;

/**
 * The blunderbuss of the Rogue spinning around his finger after he fires it (Pulsar, Botte), like in Dofus: once its
 * kick threw it up, it turns twice about its trigger guard, its mouth going up then back, streaks following its ends,
 * and is caught with a small bounce, the clicks of the catch in the sounds of the two spells. In the hand of any player,
 * in first and third person, the arm held up meanwhile (SwordRaising#SHOOT). It lasts as long as he can't fire again
 * (RogueSpells#PISTOL_SPIN_TICKS); in creative he can, and it starts over.
 */
@Environment(EnvType.CLIENT)
public final class PistolSpin {
    /** How a blunderbuss is turned now, in radians, and how strong its streaks are, from 0 to 1. */
    public record Spin(float angle, float streaks) {
    }

    /** Put on the render state of the item by ItemModelManagerMixin: null if it isn't spinning. */
    public static final RenderStateDataKey<Spin> SPIN = RenderStateDataKey.create(() -> DofusCraft.MOD_ID + ":pistol_spin");

    // in seconds since he fired: it spins, then bounces as it is caught (the clicks of pulsar_cast and kick_cast)
    private static final float START = 0.38f;
    private static final float CATCH = 0.74f;
    private static final float BOUNCE = 0.14f;
    private static final int TURNS = 2;
    private static final float BOUNCE_ANGLE = 22 * Mth.DEG_TO_RAD;

    // its trigger guard on its texture (16 pixels, its barrel going to the top right corner), from the bottom left
    private static final float GUARD_X = 7.5f / 16;
    private static final float GUARD_Y = 4.5f / 16;
    // the streaks of its mouth and of its grip: how far from the guard, at what angle, how wide, how far back they go
    private static final float MOUTH_RADIUS = 0.66f;
    private static final float MOUTH_ANGLE = 55 * Mth.DEG_TO_RAD;
    private static final float GRIP_RADIUS = 0.34f;
    private static final float GRIP_ANGLE = 215 * Mth.DEG_TO_RAD;
    private static final float STREAK_WIDTH = 0.1f;
    private static final float STREAK_LENGTH = 150 * Mth.DEG_TO_RAD;
    private static final int STREAK_SEGMENTS = 12;
    private static final float STREAK_ALPHA = 0.5f;
    private static final int STREAK_COLOR = 0xE4E2DC;

    // the spin of the item being drawn, see ItemRenderStateMixin
    @Nullable
    private static Spin drawing;

    private PistolSpin() {
    }

    /** How the item held there by the entity spins now: null if it doesn't. */
    @Nullable
    public static Spin of(@Nullable LivingEntity holder, ItemStack stack, ItemDisplayContext context) {
        boolean inHand = context.firstPerson() || context == ItemDisplayContext.THIRD_PERSON_LEFT_HAND
                || context == ItemDisplayContext.THIRD_PERSON_RIGHT_HAND;
        if (!inHand || !(holder instanceof Player player) || !RogueSpells.isPistol(stack)
                || context.leftHand() != (player.getMainArm() == HumanoidArm.LEFT)) {
            return null;
        }
        SpellGestures.Playing playing = SpellGestures.playing(player, Minecraft.getInstance().getDeltaTracker().getGameTimeDeltaPartialTick(true));
        if (playing == null || playing.gesture() != SpellGesture.SHOOT) {
            return null;
        }
        float time = playing.time();
        if (time <= START || time >= CATCH + BOUNCE) {
            return null;
        }
        if (time < CATCH) {
            // off quickly, a bit slower as it is caught
            float progress = (time - START) / (CATCH - START);
            float turned = Mth.lerp(0.5f, progress, progress * progress * (3 - 2 * progress));
            return new Spin(turned * TURNS * Mth.TWO_PI, Math.min(1, 5 * Math.min(progress, 1 - progress)));
        }
        float progress = (time - CATCH) / BOUNCE;
        return new Spin(Mth.sin(progress * Mth.PI) * (1 - progress) * BOUNCE_ANGLE, 0);
    }

    /** Called by ItemRenderStateMixin around the drawing of an item, with what ItemModelManagerMixin put on it. */
    public static void beginItem(@Nullable Spin spin) {
        drawing = spin;
    }

    public static void endItem() {
        drawing = null;
    }

    /**
     * Called by ItemLayerRenderStateMixin once a layer of an item is placed, its model going from 0 to 1: turned about
     * its trigger guard, its flat facing z.
     */
    public static void onItemLayerPlaced(PoseStack matrices, SubmitNodeCollector queue) {
        Spin spin = drawing;
        if (spin == null) {
            return;
        }
        matrices.translate(GUARD_X, GUARD_Y, 0.5f);
        matrices.rotate(Axis.ZP.rotation(spin.angle()));
        if (spin.streaks() > 0) {
            queue.submitCustomGeometry(matrices, RenderTypes.debugQuads(), (pose, buffer) -> {
                streak(pose, buffer, MOUTH_RADIUS, MOUTH_ANGLE, spin.streaks());
                streak(pose, buffer, GRIP_RADIUS, GRIP_ANGLE, spin.streaks());
            });
        }
        matrices.translate(-GUARD_X, -GUARD_Y, -0.5f);
    }

    // an arc behind a point of the blunderbuss turning, fading and thinning away from it
    private static void streak(PoseStack.Pose pose, VertexConsumer buffer, float radius, float angle, float strength) {
        for (int i = 0; i < STREAK_SEGMENTS; i++) {
            float from = (float) i / STREAK_SEGMENTS;
            float to = (float) (i + 1) / STREAK_SEGMENTS;
            streakVertex(pose, buffer, radius, angle, from, -1, strength);
            streakVertex(pose, buffer, radius, angle, from, 1, strength);
            streakVertex(pose, buffer, radius, angle, to, 1, strength);
            streakVertex(pose, buffer, radius, angle, to, -1, strength);
        }
    }

    private static void streakVertex(PoseStack.Pose pose, VertexConsumer buffer, float radius, float angle, float back, int side,
                                     float strength) {
        float at = angle - back * STREAK_LENGTH;
        float distance = radius + side * STREAK_WIDTH / 2 * (1 - 0.7f * back);
        buffer.addVertex(pose, Mth.cos(at) * distance, Mth.sin(at) * distance, 0)
                .setColor((STREAK_COLOR >> 16 & 0xFF) / 255f, (STREAK_COLOR >> 8 & 0xFF) / 255f, (STREAK_COLOR & 0xFF) / 255f,
                        STREAK_ALPHA * strength * (1 - back));
    }
}
