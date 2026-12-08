package com.dofuscraft.render.player;

import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.math.Axis;
import net.fabricmc.api.EnvType;
import net.fabricmc.api.Environment;
import net.minecraft.client.model.HumanoidModel;
import net.minecraft.client.model.geom.ModelPart;
import net.minecraft.client.renderer.SubmitNodeCollector;
import net.minecraft.client.renderer.entity.state.ArmedEntityRenderState;
import net.minecraft.client.renderer.entity.state.AvatarRenderState;
import net.minecraft.client.renderer.item.ItemStackRenderState;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.HumanoidArm;

import static com.dofuscraft.render.player.SpellGestures.Ease;
import static com.dofuscraft.render.player.SpellGestures.mainArm;
import static com.dofuscraft.render.player.SpellGestures.side;

/**
 * The Iop raising his sword in the air as he casts a spell, like in Dofus, and striking forward with it as it hits: for
 * Concentration as the fists close on his target (ConcentrationFistsEntity#HIT_TICKS), charging the rocks then knocking
 * them together, for Bond as he lands; then he holds it as usual (a gesture, see SpellGestures). He raises it slower
 * and slower, nearing the top as he waits. In third person, his arm raised, the sword continuing it, its point to the
 * sky, then brought down forward; in first person, his sword lifted up in his hand, then swung like a vanilla swing.
 */
@Environment(EnvType.CLIENT)
public final class SwordRaising {
    // raised this far after this long, in seconds: 1 - e^(-time / CHARGE), two thirds of the way after CHARGE
    private static final float CHARGE = 0.35f;
    // then struck forward that fast, in ticks, held there, brought back as usual
    static final int STRIKE_TICKS = 2;
    private static final int STRUCK_TICKS = 2;
    private static final int BACK_TICKS = 5;
    // from the strike to the sword held as usual
    static final int LENGTH_TICKS = STRIKE_TICKS + STRUCK_TICKS + BACK_TICKS;
    private static final float STRIKE = STRIKE_TICKS / 20f;
    private static final float STRUCK = (STRIKE_TICKS + STRUCK_TICKS) / 20f;
    static final float LENGTH = LENGTH_TICKS / 20f;

    // third person, raised: the arm up, a bit forward and outward, in radians
    private static final float ARM_UP = -2.85f;
    private static final float ARM_OUT = 0.15f;
    // struck: the arm forward and down, a bit inward, the sword pointing a bit higher, its edge down
    private static final float ARM_FORWARD = -1.0f;
    private static final float ARM_IN = 0.1f;
    private static final float STRUCK_TILT = 15;
    // the sword as it is held by a hand, from the arm: its point forward, in degrees from along it, its flat to the sides
    private static final float HELD_TILT = 100;
    private static final float HELD_ROLL = 90;

    // first person: the sword lifted this far, in blocks, and turned upright this much, in degrees, about the hand
    // holding it, where it is put (see FirstPersonHandsAndItemsRenderer#applyItemArmTransform); swung down as far as a
    // vanilla swing goes (a quarter into it), then back up as it does
    private static final float LIFT = 0.45f;
    private static final float UPRIGHT = 25;
    private static final float HAND_X = 0.56f;
    private static final float HAND_Y = -0.52f;
    private static final float HAND_Z = -0.72f;
    private static final float SWUNG = 0.25f;

    private SwordRaising() {
    }

    /**
     * The pose of the arm, in radians, and of the sword in its hand, in degrees: tilted forward from along the arm,
     * rolled about itself.
     */
    private record Pose(float x, float y, float z, float tilt, float roll) {
        private Pose lerp(float delta, Pose to) {
            return new Pose(Mth.lerp(delta, this.x, to.x), Mth.lerp(delta, this.y, to.y), Mth.lerp(delta, this.z, to.z),
                    Mth.lerp(delta, this.tilt, to.tilt), Mth.lerp(delta, this.roll, to.roll));
        }
    }

    // how far the sword is raised, from 0 to 1, this long since the gesture started, in seconds
    private static float charged(float time) {
        return 1 - (float) Math.exp(-Math.max(time, 0) / CHARGE);
    }

    /**
     * The pose of the arm and the sword this long since the gesture started and since the Iop struck (negative before),
     * in seconds, from the one they have as usual.
     */
    private static Pose pose(Pose usual, float side, float time, float strike) {
        Pose raised = new Pose(ARM_UP, 0, side * ARM_OUT, 0, 0);
        if (strike < 0) {
            return usual.lerp(charged(time), raised);
        }
        Pose struck = new Pose(ARM_FORWARD, side * ARM_IN, 0, STRUCK_TILT, HELD_ROLL);
        if (strike < STRIKE) {
            return usual.lerp(charged(time - strike), raised).lerp(Ease.IN.apply(strike / STRIKE), struck);
        }
        return struck.lerp(Ease.IN_OUT.apply(Math.clamp((strike - STRUCK) / (LENGTH - STRUCK), 0, 1)), usual);
    }

    /** Poses the main arm of the player, this long since the gesture started and since he struck. */
    static void pose(HumanoidModel<?> model, AvatarRenderState state, float time, float strike) {
        ModelPart arm = mainArm(model, state);
        Pose pose = pose(new Pose(arm.xRot, arm.yRot, arm.zRot, HELD_TILT, HELD_ROLL), side(state), time, strike);
        arm.xRot = pose.x;
        arm.yRot = pose.y;
        arm.zRot = pose.z;
    }

    /**
     * Draws the sword in the main hand, in place of its item, this long since the gesture started and since the Iop
     * struck: true for it, false for the other hand (its item drawn as usual).
     */
    static boolean submitHeld(HumanoidModel<?> model, ArmedEntityRenderState state, float time, float strike, HumanoidArm arm,
                              ItemStackRenderState sword, PoseStack poseStack, SubmitNodeCollector collector, int light) {
        if (arm != state.mainArm) {
            return false;
        }
        if (sword.isEmpty()) {
            return true;
        }
        Pose pose = pose(new Pose(0, 0, 0, HELD_TILT, HELD_ROLL), side(state), time, strike);
        poseStack.pushPose();
        model.root().translateAndRotate(poseStack);
        mainArm(model, state).translateAndRotate(poseStack);
        poseStack.translate(side(state) / 16, SpellGestures.FIST_DOWN / 16, 0);
        poseStack.rotateDegrees(Axis.XP, -pose.tilt);
        poseStack.rotateDegrees(Axis.YP, pose.roll);
        SpellGestures.submitSword(sword, poseStack, collector, light, state.outlineColor);
        poseStack.popPose();
        return true;
    }

    /**
     * Lifts the sword in the main hand of the player of this client, in first person, before it is drawn as usual: this
     * long since the gesture started and since he struck. Pushes a pose, the hand where it is: to be swung (swing), then
     * put back (fromHand), and popped once the sword is drawn.
     */
    public static void lift(PoseStack poseStack, HumanoidArm arm, float time, float strike) {
        float raised = strike < 0 ? charged(time) : strike < STRIKE ? charged(time - strike) * (1 - Ease.IN.apply(strike / STRIKE)) : 0;
        float side = arm == HumanoidArm.RIGHT ? 1 : -1;
        poseStack.pushPose();
        poseStack.translate(side * HAND_X, HAND_Y + LIFT * raised, HAND_Z);
        poseStack.rotateDegrees(Axis.ZP, side * UPRIGHT * raised);
    }

    /**
     * How far into a vanilla swing the sword is, in first person, this long since the Iop struck (negative before): 0
     * if it isn't swung.
     */
    public static float swing(float strike) {
        if (strike < 0) {
            return 0;
        }
        if (strike < STRUCK) {
            return SWUNG * Ease.IN.apply(Math.min(strike / STRIKE, 1));
        }
        return Math.min(SWUNG + (1 - SWUNG) * (strike - STRUCK) / (LENGTH - STRUCK), 1);
    }

    /** Puts the hand back where it was, once the sword is lifted and swung about it. */
    public static void fromHand(PoseStack poseStack, HumanoidArm arm) {
        float side = arm == HumanoidArm.RIGHT ? 1 : -1;
        poseStack.translate(-side * HAND_X, -HAND_Y, -HAND_Z);
    }
}
