package com.dofuscraft.render.player;

import com.dofuscraft.spell.SpellGesture;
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
 * A hammer is raised the same way, as long as the use key is held (see HammerItem), heavier: then slammed on the ground
 * in front of the player, its head down; lowered back if let go too soon. Each its own way (Style).
 */
@Environment(EnvType.CLIENT)
public final class SwordRaising {
    /**
     * How a weapon is raised and struck with. Raised this far after this long, in seconds: 1 - e^(-time / charge), two
     * thirds of the way after charge; then struck that fast, in ticks, held there, brought back as usual. Struck: the arm
     * forward and down this far, in radians, a bit inward, the weapon tilted forward from along it (higher), in degrees,
     * its edge down. Drawn this big, its middle this far from where it is held, along it (see SpellGestures#submitSword).
     * In first person, swung down this far into a vanilla swing.
     */
    public record Style(float charge, int strikeTicks, int struckTicks, int backTicks, float armForward, float armIn, float struckTilt,
                        float size, float grip, float swung) {
        /** From the strike to the weapon held as usual, in ticks. */
        public int lengthTicks() {
            return this.strikeTicks + this.struckTicks + this.backTicks;
        }

        float strike() {
            return this.strikeTicks / 20f;
        }

        float struck() {
            return (this.strikeTicks + this.struckTicks) / 20f;
        }

        /** From the strike to the weapon held as usual, in seconds. */
        public float length() {
            return this.lengthTicks() / 20f;
        }
    }

    /** The sword of the Iop: raised quickly, struck forward, pointing a bit higher. */
    public static final Style SWORD = new Style(0.35f, 2, 2, 5, -1.0f, 0.1f, 15, 2, 0.42f, 0.25f);
    /**
     * A hammer: heavier, raised slower, slammed on the ground in front of the player, its head down, left there a moment
     * (a texture of an item, half as big as the swords: its grip in its bottom left corner too).
     */
    public static final Style HAMMER = new Style(0.45f, 3, 4, 6, -1.1f, 0.05f, -45, 1, 0.48f, 0.3f);
    // let go before it struck: lowered back that fast, in ticks
    public static final int LOWER_TICKS = 5;
    private static final float LOWER = LOWER_TICKS / 20f;

    // third person, raised: the arm up, a bit forward and outward, in radians
    private static final float ARM_UP = -2.85f;
    private static final float ARM_OUT = 0.15f;
    // the sword as it is held by a hand, from the arm: its point forward, in degrees from along it, its flat to the sides
    private static final float HELD_TILT = 100;
    private static final float HELD_ROLL = 90;

    // first person: the weapon lifted this far, in blocks, and turned upright this much, in degrees, about the hand
    // holding it, where it is put (see FirstPersonHandsAndItemsRenderer#applyItemArmTransform); swung down as far as a
    // vanilla swing goes (a quarter into it for the sword), then back up as it does
    private static final float LIFT = 0.45f;
    private static final float UPRIGHT = 25;
    private static final float HAND_X = 0.56f;
    private static final float HAND_Y = -0.52f;
    private static final float HAND_Z = -0.72f;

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

    /** The way a weapon is raised for a gesture. */
    public static Style style(SpellGesture gesture) {
        return gesture == SpellGesture.RAISE_HAMMER ? HAMMER : SWORD;
    }

    // how far the weapon is raised, from 0 to 1, this long since the gesture started, in seconds
    private static float charged(Style style, float time) {
        return 1 - (float) Math.exp(-Math.max(time, 0) / style.charge());
    }

    // how far it is raised this long since the gesture started, and since it was lowered without striking (or -1)
    private static float raised(Style style, float time, float lowered) {
        if (lowered < 0) {
            return charged(style, time);
        }
        return charged(style, time - lowered) * (1 - Ease.IN_OUT.apply(Math.min(lowered / LOWER, 1)));
    }

    /**
     * The pose of the arm and the weapon this long since the gesture started and since the player struck (negative
     * before), or lowered it without striking (negative but then), in seconds, from the one they have as usual.
     */
    private static Pose pose(Style style, Pose usual, float side, float time, float strike, float lowered) {
        Pose raised = new Pose(ARM_UP, 0, side * ARM_OUT, 0, 0);
        if (strike < 0) {
            return usual.lerp(raised(style, time, lowered), raised);
        }
        Pose struck = new Pose(style.armForward(), side * style.armIn(), 0, style.struckTilt(), HELD_ROLL);
        if (strike < style.strike()) {
            return usual.lerp(charged(style, time - strike), raised).lerp(Ease.IN.apply(strike / style.strike()), struck);
        }
        return struck.lerp(Ease.IN_OUT.apply(Math.clamp((strike - style.struck()) / (style.length() - style.struck()), 0, 1)), usual);
    }

    /** Poses the main arm of the player, this long since the gesture started and since he struck, or lowered it. */
    static void pose(HumanoidModel<?> model, AvatarRenderState state, Style style, float time, float strike, float lowered) {
        ModelPart arm = mainArm(model, state);
        Pose pose = pose(style, new Pose(arm.xRot, arm.yRot, arm.zRot, HELD_TILT, HELD_ROLL), side(state), time, strike, lowered);
        arm.xRot = pose.x;
        arm.yRot = pose.y;
        arm.zRot = pose.z;
    }

    /**
     * Draws the weapon in the main hand, in place of its item, this long since the gesture started and since the player
     * struck, or lowered it: true for it, false for the other hand (its item drawn as usual).
     */
    static boolean submitHeld(HumanoidModel<?> model, ArmedEntityRenderState state, Style style, float time, float strike, float lowered,
                              HumanoidArm arm, ItemStackRenderState sword, PoseStack poseStack, SubmitNodeCollector collector, int light) {
        if (arm != state.mainArm) {
            return false;
        }
        if (sword.isEmpty()) {
            return true;
        }
        Pose pose = pose(style, new Pose(0, 0, 0, HELD_TILT, HELD_ROLL), side(state), time, strike, lowered);
        poseStack.pushPose();
        model.root().translateAndRotate(poseStack);
        mainArm(model, state).translateAndRotate(poseStack);
        poseStack.translate(side(state) / 16, SpellGestures.FIST_DOWN / 16, 0);
        poseStack.rotateDegrees(Axis.XP, -pose.tilt);
        poseStack.rotateDegrees(Axis.YP, pose.roll);
        SpellGestures.submitSword(sword, style.size(), style.grip(), poseStack, collector, light, state.outlineColor);
        poseStack.popPose();
        return true;
    }

    /**
     * Lifts the weapon in the main hand of the player of this client, in first person, before it is drawn as usual: this
     * long since the gesture started and since he struck, or lowered it. Pushes a pose, the hand where it is: to be swung
     * (swing), then put back (fromHand), and popped once the weapon is drawn.
     */
    public static void lift(PoseStack poseStack, HumanoidArm arm, Style style, float time, float strike, float lowered) {
        float raised = strike < 0 ? raised(style, time, lowered)
                : strike < style.strike() ? charged(style, time - strike) * (1 - Ease.IN.apply(strike / style.strike())) : 0;
        float side = arm == HumanoidArm.RIGHT ? 1 : -1;
        poseStack.pushPose();
        poseStack.translate(side * HAND_X, HAND_Y + LIFT * raised, HAND_Z);
        poseStack.rotateDegrees(Axis.ZP, side * UPRIGHT * raised);
    }

    /**
     * How far into a vanilla swing the weapon is, in first person, this long since the player struck (negative before):
     * 0 if it isn't swung.
     */
    public static float swing(Style style, float strike) {
        if (strike < 0) {
            return 0;
        }
        if (strike < style.struck()) {
            return style.swung() * Ease.IN.apply(Math.min(strike / style.strike(), 1));
        }
        return Math.min(style.swung() + (1 - style.swung()) * (strike - style.struck()) / (style.length() - style.struck()), 1);
    }

    /** Puts the hand back where it was, once the sword is lifted and swung about it. */
    public static void fromHand(PoseStack poseStack, HumanoidArm arm) {
        float side = arm == HumanoidArm.RIGHT ? 1 : -1;
        poseStack.translate(-side * HAND_X, -HAND_Y, -HAND_Z);
    }
}
