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
 * A weapon readied as a spell is cast, then struck with as it hits; then held as usual (a gesture, see SpellGestures).
 * The Iop points his sword forward as he casts Concentration or Bond, then raises it sharply up and back as it hits,
 * unleashing its power: for Concentration as the fists close on his target (ConcentrationFistsEntity#HIT_TICKS),
 * for Bond as he lands. A hammer is raised up and behind the head as long as the use key is held (see HammerItem), the
 * same way in the hand all along, then slammed on the ground in front of the player, its head down; lowered back if let
 * go too soon. Readied slower and slower, nearing the pose as the player waits. In third person, the arm and the weapon
 * in its hand posed; in first person, the weapon moved about the hand, and for the hammer swung like a vanilla swing.
 * Each its own way (Style).
 */
@Environment(EnvType.CLIENT)
public final class SwordRaising {
    /**
     * The pose of the arm in third person, in radians: forward (negative), inward, outward (raised, the arm away from
     * the head); and of the weapon in its hand, in degrees: tilted forward from along the arm, rolled about itself (0:
     * its flat facing forward as the arm hangs, 90: to the sides, as it is held).
     */
    public record Arm(float pitch, float in, float out, float tilt, float roll) {
        private Pose pose(float side) {
            return new Pose(this.pitch, side * this.in, side * this.out, this.tilt, this.roll);
        }
    }

    /**
     * The weapon in first person, from where it is held as usual: moved outward, up and back toward the eyes, in blocks;
     * turned upright and its top tilted back toward the eyes, in degrees, about the hand holding it.
     */
    public record Hand(float out, float up, float back, float upright, float tilt) {
        static final Hand USUAL = new Hand(0, 0, 0, 0, 0);

        private Hand lerp(float delta, Hand to) {
            return new Hand(Mth.lerp(delta, this.out, to.out), Mth.lerp(delta, this.up, to.up), Mth.lerp(delta, this.back, to.back),
                    Mth.lerp(delta, this.upright, to.upright), Mth.lerp(delta, this.tilt, to.tilt));
        }
    }

    /**
     * How a weapon is readied and struck with. Readied this far after this long, in seconds: 1 - e^(-time / charge), two
     * thirds of the way after charge; then struck that fast, in ticks, held there, brought back as usual. Readied and
     * struck: the poses of the arm in third person, and of the weapon in first person, where it is also swung down this
     * far into a vanilla swing as it strikes (0: not swung). Drawn this big, its middle this far from where it is held,
     * along it (see SpellGestures#submitSword). While it is held there, it settles from the struck pose to another one:
     * the same for most.
     */
    public record Style(float charge, int strikeTicks, int struckTicks, int backTicks, Arm readiedArm, Arm struckArm, Hand readiedHand,
                        Hand struckHand, float swung, float size, float grip, Arm settledArm, Hand settledHand) {
        public Style(float charge, int strikeTicks, int struckTicks, int backTicks, Arm readiedArm, Arm struckArm, Hand readiedHand,
                     Hand struckHand, float swung, float size, float grip) {
            this(charge, strikeTicks, struckTicks, backTicks, readiedArm, struckArm, readiedHand, struckHand, swung, size, grip,
                    struckArm, struckHand);
        }

        /** From the strike to the weapon held as usual, in ticks. */
        public int lengthTicks() {
            return this.strikeTicks + this.struckTicks + this.backTicks;
        }

        float strike() {
            return this.strikeTicks / 20f;
        }

        /** From the strike to the weapon held there, in seconds. */
        public float struck() {
            return (this.strikeTicks + this.struckTicks) / 20f;
        }

        /** From the strike to the weapon held as usual, in seconds. */
        public float length() {
            return this.lengthTicks() / 20f;
        }
    }

    /**
     * The sword of the Iop: brought quickly in front of him, a bit inward, its point forward and up, its flat forward;
     * raised sharply as it hits, up and back, a bit outward, held there a moment.
     */
    public static final Style SWORD = new Style(0.35f, 2, 6, 6,
            new Arm(-1.25f, 0.3f, 0, 65, 0), new Arm(-2.9f, 0, 0.2f, 45, 0),
            new Hand(-0.2f, 0.05f, 0.1f, 25, -20), new Hand(-0.1f, 0.5f, 0, 25, 35), 0, 2, 0.42f);
    /**
     * A hammer: heavier, raised slower, up and behind the head (the arm past the top), continuing the arm, then slammed
     * on the ground in front of the player, its head down, left there a moment; held the same way in the hand all along,
     * seen from the side (a texture of an item, half as big as the swords: its grip in its bottom left corner too).
     */
    public static final Style HAMMER = new Style(0.45f, 3, 4, 6,
            new Arm(-3.5f, 0, 0.15f, 10, 90), new Arm(-0.6f, 0.05f, 0, 10, 90),
            new Hand(0, 0.6f, 0.15f, 25, 40), Hand.USUAL, 0.35f, 1, 0.48f);
    /**
     * The gestures of the Rogue, readied this long before he throws, presses, fires (see SpellGestures#start): at once,
     * his spells cast as he uses them.
     */
    public static final int READY_TICKS = 2;
    /**
     * Explobombe: the bomb raised over the shoulder, the arm up and back, then thrown forward and down, the hand empty
     * a moment (SpellGestures#handEmptied), swung like a vanilla swing in first person.
     */
    public static final Style THROW = new Style(0.05f, 3, 3, 6,
            new Arm(-2.7f, 0, 0.15f, 0, 0), new Arm(-1.1f, 0.25f, 0, 0, 0),
            new Hand(0.05f, 0.35f, 0.25f, 0, -35), new Hand(-0.05f, -0.1f, -0.2f, 0, 30), 0.45f, 1, 0.5f);
    /** Détonateur: the detonator raised in front, then its handle pushed down, the arm with it. */
    public static final Style PRESS = new Style(0.05f, 2, 5, 6,
            new Arm(-1.9f, 0.2f, 0, 0, 0), new Arm(-0.9f, 0.2f, 0, 0, 0),
            new Hand(-0.05f, 0.25f, 0.05f, 0, -15), new Hand(-0.05f, -0.15f, 0, 0, 10), 0, 1, 0.5f);
    /**
     * Pulsar, Botte: the blunderbuss pointed forward, then fired, its kick throwing it up, the arm settling in front as
     * it spins around the finger (PistolSpin); back as usual as he can fire again (RogueSpells#PISTOL_SPIN_TICKS).
     */
    public static final Style SHOOT = new Style(0.05f, 1, 13, 4,
            new Arm(-1.55f, 0.15f, 0, 0, 0), new Arm(-2.15f, 0.1f, 0, 0, 0),
            new Hand(-0.12f, 0.08f, -0.05f, 0, 0), new Hand(-0.12f, 0.18f, 0.18f, 0, 30), 0, 1, 0.5f,
            new Arm(-1.6f, 0.1f, 0, 0, 0), new Hand(-0.16f, 0.2f, 0, 0, 0));
    /**
     * The Xélor: the hand of his clock pointed at his target, his arm out, then struck down a little as the spell hits,
     * like a clock striking the hour.
     */
    public static final Style POINT = new Style(0.12f, 2, 4, 6,
            new Arm(-1.6f, 0.15f, 0, 0, 0), new Arm(-1.0f, 0.25f, 0, 0, 0),
            new Hand(-0.15f, 0.12f, -0.08f, 0, -50), new Hand(-0.2f, -0.02f, -0.12f, 0, -75), 0, 1, 0.5f);
    /** Téléportation: the hand of his clock raised over his head, upright, then lowered. */
    public static final Style RAISE = new Style(0.05f, 2, 5, 7,
            new Arm(-2.2f, 0.1f, 0, 0, 0), new Arm(-2.9f, 0, 0.1f, 0, 0),
            new Hand(-0.1f, 0.15f, 0, 0, 10), new Hand(-0.15f, 0.35f, 0, 0, 25), 0, 1, 0.5f);
    // let go before it struck: lowered back that fast, in ticks
    public static final int LOWER_TICKS = 5;
    private static final float LOWER = LOWER_TICKS / 20f;

    // the sword as it is held by a hand, from the arm: its point forward, in degrees from along it, its flat to the sides
    private static final float HELD_TILT = 100;
    private static final float HELD_ROLL = 90;

    // first person: the hand holding the weapon, where it is put (see FirstPersonHandsAndItemsRenderer#applyItemArmTransform)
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

    /** The way a weapon is readied for a gesture. */
    public static Style style(SpellGesture gesture) {
        return switch (gesture) {
            case RAISE_HAMMER -> HAMMER;
            case THROW_BOMB -> THROW;
            case PRESS_DETONATOR -> PRESS;
            case SHOOT -> SHOOT;
            case POINT_CLOCK_HAND -> POINT;
            case RAISE_CLOCK_HAND -> RAISE;
            default -> SWORD;
        };
    }

    // how far the weapon is readied, from 0 to 1, this long since the gesture started, in seconds
    private static float charged(Style style, float time) {
        return 1 - (float) Math.exp(-Math.max(time, 0) / style.charge());
    }

    // how far it is readied this long since the gesture started, and since it was lowered without striking (or -1)
    private static float readied(Style style, float time, float lowered) {
        if (lowered < 0) {
            return charged(style, time);
        }
        return charged(style, time - lowered) * (1 - Ease.IN_OUT.apply(Math.min(lowered / LOWER, 1)));
    }

    // from the usual pose to the readied one, then the struck one, then back: how far this long since the gesture
    // started and since the player struck (negative before), or lowered it without striking (negative but then)
    private interface Lerp<P> {
        P lerp(P from, float delta, P to);
    }

    private static <P> P between(Style style, P usual, P readied, P struck, P settled, Lerp<P> lerp, float time, float strike,
                                 float lowered) {
        if (strike < 0) {
            return lerp.lerp(usual, readied(style, time, lowered), readied);
        }
        if (strike < style.strike()) {
            return lerp.lerp(lerp.lerp(usual, charged(style, time - strike), readied), Ease.IN.apply(strike / style.strike()), struck);
        }
        // settled halfway through it, the weapon still held there
        P held = lerp.lerp(struck, Ease.IN_OUT.apply(Math.clamp(2 * (strike - style.strike()) / (style.struck() - style.strike()), 0, 1)), settled);
        return lerp.lerp(held, Ease.IN_OUT.apply(Math.clamp((strike - style.struck()) / (style.length() - style.struck()), 0, 1)), usual);
    }

    /**
     * The pose of the arm and the weapon this long since the gesture started and since the player struck (negative
     * before), or lowered it without striking (negative but then), in seconds, from the one they have as usual.
     */
    private static Pose pose(Style style, Pose usual, float side, float time, float strike, float lowered) {
        return between(style, usual, style.readiedArm().pose(side), style.struckArm().pose(side), style.settledArm().pose(side),
                (from, delta, to) -> from.lerp(delta, to), time, strike, lowered);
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
     * Moves the weapon in the main hand of the player of this client, in first person, before it is drawn as usual:
     * this long since the gesture started and since he struck, or lowered it. Pushes a pose, the hand where it is: to be
     * swung (swing), then put back (fromHand), and popped once the weapon is drawn.
     */
    public static void lift(PoseStack poseStack, HumanoidArm arm, Style style, float time, float strike, float lowered) {
        Hand hand = between(style, Hand.USUAL, style.readiedHand(), style.struckHand(), style.settledHand(),
                (from, delta, to) -> from.lerp(delta, to), time, strike, lowered);
        float side = arm == HumanoidArm.RIGHT ? 1 : -1;
        poseStack.pushPose();
        poseStack.translate(side * (HAND_X + hand.out()), HAND_Y + hand.up(), HAND_Z + hand.back());
        poseStack.rotateDegrees(Axis.ZP, side * hand.upright());
        poseStack.rotateDegrees(Axis.XP, hand.tilt());
    }

    /**
     * How far into a vanilla swing the weapon is, in first person, this long since the player struck (negative before):
     * 0 if it isn't swung.
     */
    public static float swing(Style style, float strike) {
        if (strike < 0 || style.swung() <= 0) {
            return 0;
        }
        if (strike < style.struck()) {
            return style.swung() * Ease.IN.apply(Math.min(strike / style.strike(), 1));
        }
        return Math.min(style.swung() + (1 - style.swung()) * (strike - style.struck()) / (style.length() - style.struck()), 1);
    }

    /** Puts the hand back where it was, once the weapon is moved and swung about it. */
    public static void fromHand(PoseStack poseStack, HumanoidArm arm) {
        float side = arm == HumanoidArm.RIGHT ? 1 : -1;
        poseStack.translate(-side * HAND_X, -HAND_Y, -HAND_Z);
    }
}
