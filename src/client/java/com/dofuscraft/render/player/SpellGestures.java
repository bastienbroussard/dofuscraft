package com.dofuscraft.render.player;

import com.dofuscraft.DofusCraft;
import com.dofuscraft.HammerItem;
import com.dofuscraft.AimedSpellItem;
import com.dofuscraft.entity.spell.ConcentrationFistsEntity;
import com.dofuscraft.entity.spell.XelorSpellFxEntity;
import com.dofuscraft.network.SpellGesturePayload;
import com.dofuscraft.spell.IopSpells;
import com.dofuscraft.spell.RogueSpells;
import com.dofuscraft.spell.SpellGesture;
import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.math.Axis;
import net.fabricmc.api.EnvType;
import net.fabricmc.api.Environment;
import net.fabricmc.fabric.api.client.event.lifecycle.v1.ClientTickEvents;
import net.fabricmc.fabric.api.client.networking.v1.ClientPlayNetworking;
import net.fabricmc.fabric.api.client.rendering.v1.RenderStateDataKey;
import net.minecraft.client.Minecraft;
import net.minecraft.client.model.HumanoidModel;
import net.minecraft.client.model.Model;
import net.minecraft.client.model.geom.ModelPart;
import net.minecraft.client.renderer.SubmitNodeCollector;
import net.minecraft.client.renderer.entity.state.ArmedEntityRenderState;
import net.minecraft.client.renderer.entity.state.AvatarRenderState;
import net.minecraft.client.renderer.item.ItemStackRenderState;
import net.minecraft.client.renderer.texture.OverlayTexture;
import net.minecraft.util.Mth;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.HumanoidArm;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemDisplayContext;
import net.minecraft.world.item.ItemStack;
import org.jetbrains.annotations.Nullable;

import java.util.Iterator;
import java.util.Map;
import java.util.WeakHashMap;

/**
 * The gestures of the players casting spells (SpellGesture), played on the client: by the player of this client as he
 * casts them (IopSpells#gesturedByClient), by the others as the server tells (SpellGesturePayload). The players making
 * one have it in their render state (PLAYING), for their model to be posed (PlayerModelMixin) and their sword drawn
 * (ItemInHandLayerMixin); the player of this client sees it in first person too (HeldItemRendererMixin). The Iop plants
 * his sword (SwordPlanting), or readies it then raises it (SwordRaising). A player raises his hammer as long as he uses it, any player
 * seen using one (see HammerItem), and slams it as it strikes: as he lets it go on this client, as the server tells for
 * the others; lowered back if he let go too soon.
 */
@Environment(EnvType.CLIENT)
public final class SpellGestures {
    /** In the render state of a player making a gesture: which, how far into it. */
    public static final RenderStateDataKey<Playing> PLAYING = RenderStateDataKey.create(() -> DofusCraft.MOD_ID + ":spell_gesture");
    /** In the render state of a player making a gesture: his sword, drawn as it is (not by a hand). */
    public static final RenderStateDataKey<ItemStackRenderState> SWORD = RenderStateDataKey.create(() -> DofusCraft.MOD_ID + ":gesture_sword");

    // the sword, drawn twice as big as its texture: twice as wide as those of the items, its pixels as big as theirs
    private static final float SWORD_SIZE = 2;
    // its middle this far from where it is held, along it (its grip in the bottom left of its texture)
    private static final float GRIP = 0.42f;
    // in a hand of the model: the middle of the fist, from the shoulder; 1 pixel outward
    static final float FIST_DOWN = 9.5f;

    // Bond: the Iop striking as he lands, on the ground a few ticks after he leapt (like IopSpells), or given up
    private static final int LEAP_MIN_TICKS = 3;
    private static final int LEAP_MAX_TICKS = 60;
    // a hammer slammed by a player not seen raising it: raised this long before
    private static final int HAMMER_SEEN_RAISED_TICKS = 20;

    // the players making a gesture
    private static final Map<Player, Started> STARTED = new WeakHashMap<>();

    private SpellGestures() {
    }

    /**
     * A player making a gesture: which, how long since he started, since he struck with his raised weapon (negative
     * before, and for the gestures without a strike), and since he lowered it without striking (negative but then), in
     * seconds.
     */
    public record Playing(SpellGesture gesture, float time, float strike, float lowered) {
    }

    // started at that tick count of the player, striking at that one with the raised weapon: -1 until the Iop lands for
    // Bond, until the hammer is slammed, and for the gestures without a strike; the hammer lowered at that one, or -1
    private static final class Started {
        private final SpellGesture gesture;
        private final int start;
        private int strike;
        private int lowered = -1;

        private Started(SpellGesture gesture, int start, int strike) {
            this.gesture = gesture;
            this.start = start;
            this.strike = strike;
        }
    }

    public static void register() {
        IopSpells.gesturedByClient = SpellGestures::start;
        HammerItem.slammedByClient = HammerItem.slammedByClient.andThen(SpellGestures::slam);
        ClientPlayNetworking.registerGlobalReceiver(SpellGesturePayload.TYPE, (payload, context) -> {
            if (context.client().level != null && context.client().level.getEntity(payload.entityId()) instanceof Player player) {
                if (payload.gesture() == SpellGesture.RAISE_HAMMER) {
                    slam(player);
                } else {
                    start(player, payload.gesture());
                }
            }
        });
        ClientTickEvents.END_CLIENT_TICK.register(SpellGestures::tick);
    }

    // the player of this client casts it before he ticks
    private static void start(Player player, SpellGesture gesture) {
        int start = player.tickCount + (player == Minecraft.getInstance().player ? 1 : 0);
        // Concentration: the sword struck down as the fists close; the Rogue throwing, pressing, firing at once
        int strike = switch (gesture) {
            case RAISE_SWORD -> start + ConcentrationFistsEntity.HIT_TICKS - SwordRaising.SWORD.strikeTicks();
            case THROW_BOMB, PRESS_DETONATOR, SHOOT, RAISE_CLOCK_HAND -> start + SwordRaising.READY_TICKS;
            // the Xélor: as the spell strikes
            case POINT_CLOCK_HAND -> start + XelorSpellFxEntity.SHOT_TICKS - SwordRaising.POINT.strikeTicks();
            default -> -1;
        };
        STARTED.put(player, new Started(gesture, start, strike));
    }

    // a hammer slammed, raised since the player started using it: told once, by the client of its player or by the server
    private static void slam(Player player) {
        int now = player.tickCount + (player == Minecraft.getInstance().player ? 1 : 0);
        Started started = STARTED.get(player);
        if (started == null || started.gesture != SpellGesture.RAISE_HAMMER) {
            // not seen raising it (out of sight until then): raised all the way
            STARTED.put(player, new Started(SpellGesture.RAISE_HAMMER, now - HAMMER_SEEN_RAISED_TICKS, now));
        } else if (started.strike < 0) {
            started.strike = now;
            started.lowered = -1;
        }
    }

    // the players raising a hammer, as long as they use it: lowered as they stop, but if they slam it (see slam)
    private static void raiseHammers(Minecraft client) {
        if (client.level == null) {
            return;
        }
        for (Player player : client.level.players()) {
            Started started = STARTED.get(player);
            boolean raising = player.isUsingItem() && player.getUseItem().getItem() instanceof HammerItem;
            boolean raised = started != null && started.gesture == SpellGesture.RAISE_HAMMER && started.strike < 0 && started.lowered < 0;
            if (raising && !raised) {
                STARTED.put(player, new Started(SpellGesture.RAISE_HAMMER, player.tickCount - Math.max(player.getTicksUsingItem(), 0), -1));
            } else if (!raising && raised) {
                started.lowered = player.tickCount;
            }
        }
    }

    // the Iop landing after Bond; done: forgotten, the sword of the player of this client coming back up in his hand
    // after he planted it, like after an item is used (not as he casts it: see LocalPlayerMixin)
    private static void tick(Minecraft client) {
        raiseHammers(client);
        Iterator<Map.Entry<Player, Started>> starts = STARTED.entrySet().iterator();
        while (starts.hasNext()) {
            Map.Entry<Player, Started> entry = starts.next();
            Player player = entry.getKey();
            Started started = entry.getValue();
            int ticks = player.tickCount - started.start;
            if (started.gesture == SpellGesture.LEAP && started.strike < 0
                    && (ticks >= LEAP_MIN_TICKS && (player.onGround() || player.isInWater()) || ticks > LEAP_MAX_TICKS)) {
                started.strike = player.tickCount;
            }
            boolean done = started.gesture == SpellGesture.PLANT_SWORD ? ticks >= SwordPlanting.LENGTH_TICKS
                    : started.strike >= 0 && player.tickCount - started.strike >= SwordRaising.style(started.gesture).lengthTicks()
                    || started.lowered >= 0 && player.tickCount - started.lowered >= SwordRaising.LOWER_TICKS;
            if (player.isRemoved() || done) {
                starts.remove();
                if (player == client.player && started.gesture == SpellGesture.PLANT_SWORD) {
                    client.player.firstPersonHandsAndItems().itemUsed(InteractionHand.MAIN_HAND);
                }
            }
        }
    }

    /** The gesture the player is making, and how far into it; null if he isn't, or doesn't hold its weapon. */
    @Nullable
    public static Playing playing(Entity entity, float partialTick) {
        Started started = entity instanceof Player player ? STARTED.get(player) : null;
        if (started == null || !holdsWeapon((Player) entity, started.gesture)) {
            return null;
        }
        float time = Math.max((entity.tickCount - started.start + partialTick) / 20, 0);
        if (started.gesture == SpellGesture.PLANT_SWORD) {
            return time < SwordPlanting.LENGTH ? new Playing(started.gesture, time, -1, -1) : null;
        }
        float strike = started.strike >= 0 ? (entity.tickCount - started.strike + partialTick) / 20 : -1;
        float lowered = started.lowered >= 0 ? (entity.tickCount - started.lowered + partialTick) / 20 : -1;
        return strike < SwordRaising.style(started.gesture).length() && lowered < SwordRaising.LOWER_TICKS / 20f
                ? new Playing(started.gesture, time, strike, lowered) : null;
    }

    /** Whether the gesture is one of the Rogue or of the Xélor: his arm posed, what he holds drawn as usual (see submitHeld). */
    public static boolean isHeldAsUsual(SpellGesture gesture) {
        return switch (gesture) {
            case THROW_BOMB, PRESS_DETONATOR, SHOOT, POINT_CLOCK_HAND, RAISE_CLOCK_HAND -> true;
            default -> false;
        };
    }

    /** The bomb thrown: gone from the hand until the arm comes back. */
    public static boolean handEmptied(Playing playing) {
        return playing.gesture() == SpellGesture.THROW_BOMB && playing.strike() > 0.05f
                && playing.strike() < SwordRaising.style(playing.gesture()).struck();
    }

    // the hammer for its gesture, the sword for those of the Iop, what the Rogue casts with for his: his blunderbuss as he
    // fires it, spinning a while after it
    private static boolean holdsWeapon(Player player, SpellGesture gesture) {
        ItemStack stack = player.getMainHandItem();
        return switch (gesture) {
            case RAISE_HAMMER -> stack.getItem() instanceof HammerItem;
            case SHOOT -> RogueSpells.isPistol(stack);
            default -> stack.getItem() instanceof AimedSpellItem;
        };
    }

    /** Puts in the render state of the player the gesture he is making, if any, and his sword. */
    public static void extract(Entity entity, ArmedEntityRenderState state, float partialTick) {
        Playing playing = playing(entity, partialTick);
        ItemStackRenderState sword = null;
        if (playing != null && entity instanceof Player player) {
            sword = new ItemStackRenderState();
            Minecraft.getInstance().getItemModelResolver().updateForLiving(sword, player.getMainHandItem(), ItemDisplayContext.NONE, player);
        }
        state.setData(PLAYING, playing);
        state.setData(SWORD, sword);
    }

    /** Poses the player making a gesture, once the model posed him as usual. */
    public static void pose(HumanoidModel<?> model, AvatarRenderState state) {
        Playing playing = state.getData(PLAYING);
        if (playing == null) {
            return;
        }
        if (playing.gesture() == SpellGesture.PLANT_SWORD) {
            SwordPlanting.pose(model, state, playing.time());
        } else {
            SwordRaising.pose(model, state, SwordRaising.style(playing.gesture()), playing.time(), playing.strike(), playing.lowered());
        }
    }

    /**
     * Draws the sword of the player making a gesture in place of the item in this hand: true if it is (or nothing in
     * place of it), false for the item to be drawn as usual.
     */
    public static boolean submitHeld(Model<?> model, ArmedEntityRenderState state, HumanoidArm arm, PoseStack poseStack,
                                     SubmitNodeCollector collector, int light) {
        Playing playing = state.getData(PLAYING);
        ItemStackRenderState sword = state.getData(SWORD);
        if (playing == null || sword == null || !(model instanceof HumanoidModel<?> humanoid)) {
            return false;
        }
        if (playing.gesture() == SpellGesture.PLANT_SWORD) {
            SwordPlanting.submitHeld(humanoid, state, playing.time(), arm, sword, poseStack, collector, light);
            return true;
        }
        if (isHeldAsUsual(playing.gesture())) {
            // in his posed hand as usual, but the bomb thrown
            return arm == state.mainArm && handEmptied(playing);
        }
        return SwordRaising.submitHeld(humanoid, state, SwordRaising.style(playing.gesture()), playing.time(), playing.strike(),
                playing.lowered(), arm, sword, poseStack, collector, light);
    }

    /**
     * Draws the sword, its grip where the pose is, its point along y, its flat facing z (sword: in the context NONE).
     */
    static void submitSword(ItemStackRenderState sword, PoseStack poseStack, SubmitNodeCollector collector, int light, int outlineColor) {
        submitSword(sword, SWORD_SIZE, GRIP, poseStack, collector, light, outlineColor);
    }

    /** The same for a weapon this big, its middle this far from where it is held. */
    static void submitSword(ItemStackRenderState sword, float size, float grip, PoseStack poseStack, SubmitNodeCollector collector,
                            int light, int outlineColor) {
        poseStack.pushPose();
        poseStack.translate(0, grip, 0);
        // the texture drawn from its bottom left corner to its top right one
        poseStack.rotateDegrees(Axis.ZP, 45);
        poseStack.scale(size, size, size);
        sword.submit(poseStack, collector, light, OverlayTexture.NO_OVERLAY, outlineColor);
        poseStack.popPose();
    }

    // the model x of the main arm: -1 on the right (the model faces -z)
    static float side(ArmedEntityRenderState state) {
        return state.mainArm == HumanoidArm.RIGHT ? -1 : 1;
    }

    static ModelPart mainArm(HumanoidModel<?> model, ArmedEntityRenderState state) {
        return state.mainArm == HumanoidArm.RIGHT ? model.rightArm : model.leftArm;
    }

    static ModelPart otherArm(HumanoidModel<?> model, ArmedEntityRenderState state) {
        return state.mainArm == HumanoidArm.RIGHT ? model.leftArm : model.rightArm;
    }

    // --- keys

    interface Ease {
        Ease LINEAR = x -> x;
        Ease IN = x -> x * x;
        Ease OUT = x -> 1 - (1 - x) * (1 - x);
        Ease IN_OUT = x -> x < 0.5f ? 2 * x * x : 1 - 2 * (1 - x) * (1 - x);

        float apply(float x);
    }

    /** A value at a time, reached from the key before as it eases. */
    record Key(float time, float value, Ease ease) {
    }

    static Key key(float time, float value) {
        return new Key(time, value, Ease.LINEAR);
    }

    static Key key(float time, float value, Ease ease) {
        return new Key(time, value, ease);
    }

    // the value of the keys at that time: the first one before them, the last one after
    static float at(Key[] keys, float time) {
        if (time <= keys[0].time()) {
            return keys[0].value();
        }
        for (int i = 1; i < keys.length; i++) {
            Key key = keys[i];
            if (time <= key.time()) {
                Key from = keys[i - 1];
                return Mth.lerp(key.ease().apply((time - from.time()) / (key.time() - from.time())), from.value(), key.value());
            }
        }
        return keys[keys.length - 1].value();
    }
}
