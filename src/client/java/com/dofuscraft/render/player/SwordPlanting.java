package com.dofuscraft.render.player;

import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.math.Axis;
import net.fabricmc.api.EnvType;
import net.fabricmc.api.Environment;
import net.minecraft.client.Minecraft;
import net.minecraft.client.model.HumanoidModel;
import net.minecraft.client.model.geom.ModelPart;
import net.minecraft.client.renderer.SubmitNodeCollector;
import net.minecraft.client.renderer.entity.state.ArmedEntityRenderState;
import net.minecraft.client.renderer.entity.state.AvatarRenderState;
import net.minecraft.client.renderer.item.ItemStackRenderState;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.HumanoidArm;
import net.minecraft.world.item.ItemDisplayContext;
import net.minecraft.world.item.ItemStack;
import org.joml.Quaternionf;
import org.joml.Vector3f;
import org.jetbrains.annotations.Nullable;

import java.util.function.BiConsumer;

import static com.dofuscraft.render.player.SpellGestures.Ease;
import static com.dofuscraft.render.player.SpellGestures.Key;
import static com.dofuscraft.render.player.SpellGestures.at;
import static com.dofuscraft.render.player.SpellGestures.key;
import static com.dofuscraft.render.player.SpellGestures.mainArm;
import static com.dofuscraft.render.player.SpellGestures.otherArm;
import static com.dofuscraft.render.player.SpellGestures.side;

/**
 * The Iop planting his sword in the ground for Pression (IopSpells#pressure), like in Dofus: he takes it in both hands,
 * lifts it before his face, point down, and plunges it into the ground in front of him at his SHOT, as the earth bursts
 * on his target (PressureRocksEntity#SHOT_TICKS); he holds it there a moment, pulls it out and takes it back in his
 * hand (a gesture, see SpellGestures). In third person, his arms reaching for its hilt and his sword between his hands;
 * in first person, both his hands on the hilt.
 */
@Environment(EnvType.CLIENT)
public final class SwordPlanting {
    // its steps, in seconds: the hands on the hilt, the sword lifted, held up a moment, plunged into the ground at the
    // SHOT (PressureRocksEntity#SHOT_TICKS), bouncing back a bit, held there, pulled out, and the arms back as they were
    private static final float GRABBED = 0.1f;
    private static final float RAISED = 0.2f;
    private static final float POISED = 0.27f;
    private static final float SHOT = 0.4f;
    private static final float REBOUND = 0.46f;
    private static final float HELD = 0.58f;
    private static final float PULLED = 0.72f;
    static final float LENGTH = 0.84f;
    static final int LENGTH_TICKS = Mth.ceil(LENGTH * 20);

    // third person, in pixels of the model. How far from the shoulders the hands reach, the hilt between them: at an
    // angle around the line of the shoulders (0 hanging down, 90 forward, 180 up); each fist this far from the hilt
    private static final float REACH = 9.07f;
    private static final float FIST_APART = 2f;
    // how much of a crouch the Iop goes down to as he plants it (see HumanoidModel#setupAnim)
    private static final float CROUCH_LEAN = 0.5f;
    private static final float CROUCH_DROP = 3.2f;
    private static final float CROUCH_HEAD_DROP = 4.2f;
    private static final float CROUCH_LEGS_BACK = 4f;
    // how much of the way from the arms as they were to their pose
    private static final Key[] BLEND = {key(0, 0), key(GRABBED, 1, Ease.OUT), key(PULLED, 1), key(LENGTH, 0, Ease.IN_OUT)};
    // the angle of the hands, in degrees
    private static final Key[] ANGLE = {key(0, 70), key(RAISED, 125, Ease.OUT), key(POISED, 132), key(SHOT, 30, Ease.IN),
            key(REBOUND, 34, Ease.OUT), key(HELD, 33), key(PULLED, 70, Ease.IN_OUT)};
    private static final Key[] CROUCH = {key(POISED, 0), key(SHOT, 0.7f, Ease.IN), key(HELD, 0.7f), key(PULLED, 0, Ease.IN_OUT)};
    // how far its point goes forward from straight down, in degrees, and turned about its blade: held by a hand, it points
    // forward, its flat to the sides; between the hands, its flat to the front
    private static final Key[] TILT = {key(0, 100), key(GRABBED, 25, Ease.OUT), key(RAISED, 25), key(SHOT, 8, Ease.IN), key(HELD, 8),
            key(PULLED, 30, Ease.IN_OUT), key(LENGTH, 100, Ease.IN_OUT)};
    private static final Key[] ROLL = {key(0, 90), key(GRABBED, 0, Ease.OUT), key(PULLED, 0), key(LENGTH, 90, Ease.IN_OUT)};

    // first person, in blocks from the eye (x to the right, y up, z backward): where the hilt is. Coming up from below
    // the screen, lifted under the middle of it (higher, the arms would fill it), the blade hanging under it, then
    // plunged down through it, the fists left at its bottom edge, and let go further down
    private static final Key[] HILT_Y = {key(0, -0.75f), key(RAISED, -0.2f, Ease.OUT), key(POISED, -0.17f), key(SHOT, -0.5f, Ease.IN),
            key(REBOUND, -0.46f, Ease.OUT), key(HELD, -0.46f), key(PULLED, -1.1f, Ease.IN)};
    private static final Key[] HILT_Z = {key(0, -0.55f), key(RAISED, -0.56f, Ease.OUT), key(POISED, -0.56f), key(SHOT, -0.62f, Ease.IN),
            key(HELD, -0.62f), key(PULLED, -0.55f)};
    // its point away from the eye, in degrees
    private static final Key[] FIRST_PERSON_TILT = {key(0, 10), key(RAISED, 10), key(SHOT, 25, Ease.IN), key(HELD, 25),
            key(PULLED, 35)};
    private static final float FIRST_PERSON_SIZE = 0.75f;
    // the fists on the hilt, side by side, the one of the main hand a bit higher; the arms coming from the shoulders,
    // beside and below the eye (above the screen with the sword lifted, under it with the sword planted)
    private static final Vector3f MAIN_FIST = new Vector3f(0.07f, 0.04f, 0.02f);
    private static final Vector3f OTHER_FIST = new Vector3f(-0.07f, -0.04f, 0.02f);
    private static final Vector3f MAIN_SHOULDER = new Vector3f(0.33f, -0.28f, 0.05f);
    // the arm drawn as by AvatarRenderer#renderHand, tilted 0.1 rad: its fist, in blocks, and the way from its shoulder
    // to it, for the right arm (the left one mirrored)
    private static final Vector3f ARM_FIST = new Vector3f(-6.94f / 16, 11.35f / 16, 0);
    private static final Vector3f ARM_ALONG = new Vector3f(-Mth.sin(0.1f), Mth.cos(0.1f), 0);

    private SwordPlanting() {
    }

    // --- third person

    /** Poses the player planting his sword, this long since he started: his arms reaching for its hilt. */
    static void pose(HumanoidModel<?> model, AvatarRenderState state, float time) {
        float blend = at(BLEND, time);
        float crouch = at(CROUCH, time);
        if (crouch > 0 && !state.isCrouching) {
            model.body.xRot += CROUCH_LEAN * crouch;
            model.body.y += CROUCH_DROP * crouch;
            model.head.y += CROUCH_HEAD_DROP * crouch;
            model.rightArm.y += CROUCH_DROP * crouch;
            model.leftArm.y += CROUCH_DROP * crouch;
            model.rightLeg.z += CROUCH_LEGS_BACK * crouch;
            model.leftLeg.z += CROUCH_LEGS_BACK * crouch;
        }
        float angle = at(ANGLE, time) * Mth.DEG_TO_RAD;
        float y = (model.rightArm.y + model.leftArm.y) / 2 + REACH * Mth.cos(angle);
        float z = (model.rightArm.z + model.leftArm.z) / 2 - REACH * Mth.sin(angle);
        float side = side(state);
        reach(mainArm(model, state), side * FIST_APART, y, z, blend);
        reach(otherArm(model, state), -side * FIST_APART, y, z, blend);
    }

    // turns the arm so that its fist points at the spot, this much of the way from how it was
    private static void reach(ModelPart arm, float x, float y, float z, float blend) {
        float dx = x - arm.x;
        float dy = y - arm.y;
        float dz = z - arm.z;
        arm.xRot = Mth.lerp(blend, arm.xRot, (float) Mth.atan2(-Math.sqrt(dx * dx + dz * dz), dy));
        arm.yRot = Mth.lerp(blend, arm.yRot, (float) Mth.atan2(-dx, -dz));
        arm.zRot = Mth.lerp(blend, arm.zRot, 0);
    }

    /**
     * Draws the sword of the player planting it, this long since he started, between his hands, in place of the item in
     * this one: by the main hand, nothing by the other one (both hands on the sword).
     */
    static void submitHeld(HumanoidModel<?> model, ArmedEntityRenderState state, float time, HumanoidArm arm, ItemStackRenderState sword,
                           PoseStack poseStack, SubmitNodeCollector collector, int light) {
        if (arm != state.mainArm || sword.isEmpty()) {
            return;
        }
        // the hilt by the fist of the main hand, toward the other one
        ModelPart main = mainArm(model, state);
        float side = side(state);
        Vector3f hilt = new Vector3f(side, SpellGestures.FIST_DOWN, 0);
        new Quaternionf().rotationZYX(main.zRot, main.yRot, main.xRot).transform(hilt);
        hilt.add(main.x - side * FIST_APART * at(BLEND, time), main.y, main.z);
        poseStack.pushPose();
        model.root().translateAndRotate(poseStack);
        poseStack.translate(hilt.x / 16, hilt.y / 16, hilt.z / 16);
        // its point down (y is down here), forward (-z)
        poseStack.rotateDegrees(Axis.XP, -at(TILT, time));
        poseStack.rotateDegrees(Axis.YP, at(ROLL, time));
        SpellGestures.submitSword(sword, poseStack, collector, light, state.outlineColor);
        poseStack.popPose();
    }

    // --- first person

    /**
     * Draws in first person the sword the player is planting, this long since he started, and his arms holding it if
     * they are seen (hands draws one: AvatarRenderer#renderRightHand or renderLeftHand, from the pose).
     */
    public static void submitFirstPerson(float time, ItemStack stack, HumanoidArm mainArm, PoseStack poseStack, SubmitNodeCollector collector,
                                         int light, @Nullable BiConsumer<HumanoidArm, PoseStack> hands) {
        Minecraft client = Minecraft.getInstance();
        ItemStackRenderState sword = new ItemStackRenderState();
        client.getItemModelResolver().updateForTopItem(sword, stack, ItemDisplayContext.NONE, client.level, client.player, 0);
        Vector3f hilt = new Vector3f(0, at(HILT_Y, time), at(HILT_Z, time));
        poseStack.pushPose();
        poseStack.translate(hilt.x, hilt.y, hilt.z);
        poseStack.rotateDegrees(Axis.XP, at(FIRST_PERSON_TILT, time));
        poseStack.scale(FIRST_PERSON_SIZE, FIRST_PERSON_SIZE, FIRST_PERSON_SIZE);
        // its point down (y is up here), its flat to the eye
        poseStack.rotateDegrees(Axis.ZP, 180);
        SpellGestures.submitSword(sword, poseStack, collector, light, 0);
        poseStack.popPose();
        if (hands == null) {
            return;
        }
        float side = mainArm == HumanoidArm.RIGHT ? 1 : -1;
        arm(poseStack, hands, mainArm, mirrored(MAIN_FIST, side).add(hilt), mirrored(MAIN_SHOULDER, side));
        arm(poseStack, hands, mainArm.getOpposite(), mirrored(OTHER_FIST, side).add(hilt), mirrored(MAIN_SHOULDER, -side));
    }

    // draws an arm of the player, its fist at the spot, its shoulder toward that one
    private static void arm(PoseStack poseStack, BiConsumer<HumanoidArm, PoseStack> hands, HumanoidArm arm, Vector3f fist,
                            Vector3f shoulder) {
        float side = arm == HumanoidArm.RIGHT ? 1 : -1;
        poseStack.pushPose();
        poseStack.translate(fist.x, fist.y, fist.z);
        poseStack.rotate(new Quaternionf().rotationTo(mirrored(ARM_ALONG, side), new Vector3f(fist).sub(shoulder).normalize()));
        Vector3f armFist = mirrored(ARM_FIST, side);
        poseStack.translate(-armFist.x, -armFist.y, -armFist.z);
        hands.accept(arm, poseStack);
        poseStack.popPose();
    }

    private static Vector3f mirrored(Vector3f vector, float side) {
        return new Vector3f(vector.x * side, vector.y, vector.z);
    }
}
