package com.dofuscraft;

import com.dofuscraft.dungeon.Dungeons;
import com.dofuscraft.registry.DofusItemRegistry;
import net.fabricmc.fabric.api.event.lifecycle.v1.ServerTickEvents;
import net.fabricmc.fabric.api.event.player.AttackBlockCallback;
import net.fabricmc.fabric.api.event.player.PlayerBlockBreakEvents;
import net.fabricmc.fabric.api.event.player.UseBlockCallback;
import net.fabricmc.fabric.api.event.player.UseItemCallback;
import net.minecraft.core.Holder;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.Identifier;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.attributes.Attribute;
import net.minecraft.world.entity.ai.attributes.AttributeInstance;
import net.minecraft.world.entity.ai.attributes.AttributeModifier;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.BucketItem;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.PlaceOnWaterBlockItem;
import net.minecraft.world.phys.AABB;

import java.util.HashSet;
import java.util.List;
import java.util.Set;
import java.util.UUID;

/**
 * The Baguette Rikiki of Dofus (item 15990, a wand): worn as a weapon (see DofusEquipment#WEAPON), it makes its
 * player tiny, an eighth of his size, to get into the Cache de Kankreblath with its insects, which are that small too.
 * Everything that is about his size shrinks with him by the same factor, through the attributes of Minecraft: his size
 * (hitbox, eyes, model, camera), his speed, his jump and his gravity (so that a jump looks the same, an eighth as high),
 * the height he steps up, how far he reaches, and his falls (an eighth as far before they hurt, as hard as eight times
 * the fall). Taking the wand off makes him grow back, but only where he fits at his size: never in the tiny rooms
 * (see DofusEquipmentSlot#mayPickup), and if he lost it where he doesn't fit, as soon as he gets out.
 * <p>
 * The wand doesn't work in the dungeons of normal size and around them (see Dungeons#forbidsMiniature): tiny, the
 * player would slip through the gaps of their walls. He grows back as he comes to them, and gets tiny again as he
 * leaves them, the wand still on. Nor can it be put on or taken off in a fight (see DofusEquipmentSlot#isLocked).
 * <p>
 * Tiny, he can't do anything with the blocks, giant to him: neither place nor break them (in creative too), nor use
 * them (chests, doors, buttons, workshops...), nor take or pour fluids with a bucket. His client doesn't even try
 * (MultiPlayerGameModeMixin): a right click on a block uses the item in his hand, his spells cast on the ground. He
 * sees them as if they were as small as he is, only the eighth of a block he looks at outlined (LevelExtractorMixin);
 * his bombs stand in the middle of these small cells, as the ones of a Rogue of normal size do on the blocks (BombWalls).
 */
public final class Miniature {
    /** How small the wand makes its player, and the size of the insects of the Cache de Kankreblath. */
    public static final float SCALE = 0.125f;
    private static final Identifier MODIFIER = Identifier.fromNamespaceAndPath(DofusCraft.MOD_ID, "rikiki");
    // the attributes about the size, all shrunk by SCALE; the fall damage grows as much
    private static final List<Holder<Attribute>> SHRUNK = List.of(Attributes.SCALE, Attributes.MOVEMENT_SPEED,
            Attributes.JUMP_STRENGTH, Attributes.GRAVITY, Attributes.STEP_HEIGHT, Attributes.SAFE_FALL_DISTANCE,
            Attributes.BLOCK_INTERACTION_RANGE, Attributes.ENTITY_INTERACTION_RANGE);
    // the flying speed of the creative mode, not an attribute
    private static final float FLYING_SPEED = 0.05f;
    // how often the server checks that the players are the size of what they wear, in ticks
    private static final int CHECK_TICKS = 10;
    // the size of a standing player of normal size, to know where he fits
    private static final double PLAYER_WIDTH = 0.6;
    private static final double PLAYER_HEIGHT = 1.8;
    // the players told that the wand doesn't work where they are, not told again until they leave
    private static final Set<UUID> TOLD = new HashSet<>();

    private Miniature() {
    }

    /** Called by the common initializer. */
    public static void register() {
        ServerTickEvents.END_SERVER_TICK.register(server -> {
            if (server.getTickCount() % CHECK_TICKS == 0) {
                for (ServerPlayer player : server.getPlayerList().getPlayers()) {
                    update(player);
                }
            }
        });
        // tiny, nothing done with the blocks, on both sides: his client doesn't try it (with these events, and
        // MultiPlayerGameModeMixin for the right click on a block), the server refuses it anyway, sending the blocks back
        // as they are
        UseBlockCallback.EVENT.register((player, level, hand, hit) -> keepsOffBlocks(player) ? InteractionResult.FAIL
                : InteractionResult.PASS);
        AttackBlockCallback.EVENT.register((player, level, hand, pos, direction) -> keepsOffBlocks(player) ? InteractionResult.FAIL
                : InteractionResult.PASS);
        PlayerBlockBreakEvents.BEFORE.register((level, player, pos, state, blockEntity) -> !keepsOffBlocks(player));
        // the buckets and the lily pads look for their block on their own, as they are used
        UseItemCallback.EVENT.register((player, level, hand) -> {
            Item item = player.getItemInHand(hand).getItem();
            return keepsOffBlocks(player) && (item instanceof BucketItem || item instanceof PlaceOnWaterBlockItem)
                    ? InteractionResult.FAIL : InteractionResult.PASS;
        });
    }

    /**
     * Whether the player can do nothing with the blocks, being tiny: neither place, break nor use them (see the class).
     * On both sides.
     */
    public static boolean keepsOffBlocks(Player player) {
        return isShrunk(player) && !player.isSpectator();
    }

    /**
     * The size of an entity, 1 being its normal size: an eighth for a player with the wand and for the insects. The
     * distances of the spells it casts, their zones and their effects are this many times their size in blocks (see
     * the spells), so that a fight of tiny ones looks like any other.
     */
    public static float scale(Entity entity) {
        return entity instanceof LivingEntity living ? living.getScale() : 1f;
    }

    /** Whether the player wears the wand. */
    public static boolean wearsWand(Player player) {
        return DofusEquipment.get(player, DofusEquipment.WEAPON).is(DofusItemRegistry.RIKIKI_WAND);
    }

    /** Whether the player is made tiny by the wand. */
    public static boolean isShrunk(Player player) {
        AttributeInstance scale = player.getAttribute(Attributes.SCALE);
        return scale != null && scale.hasModifier(MODIFIER);
    }

    /** Whether the player would fit where he stands at his normal size: if not, he can't take the wand off. */
    public static boolean fitsAtNormalSize(Player player) {
        double half = PLAYER_WIDTH / 2;
        AABB box = new AABB(player.getX() - half, player.getY(), player.getZ() - half,
                player.getX() + half, player.getY() + PLAYER_HEIGHT, player.getZ() + half).deflate(1.0E-7);
        return player.level().noCollision(player, box);
    }

    /** Whether the wand can be taken off: he is not tiny, or he fits at his normal size where he is. */
    public static boolean canTakeOff(Player player) {
        return !isShrunk(player) || fitsAtNormalSize(player);
    }

    /**
     * Makes the player the size of what he wears, on the server (the attributes are sent to his client): tiny with the
     * wand, back to his size without it where he fits. Called when his equipment changes and every few ticks.
     */
    public static void update(Player player) {
        if (player.level().isClientSide()) {
            return;
        }
        boolean shrunk = isShrunk(player);
        boolean forbidden = wearsWand(player) && Dungeons.forbidsMiniature(player);
        if (!forbidden) {
            TOLD.remove(player.getUUID());
        } else if (TOLD.add(player.getUUID())) {
            player.sendOverlayMessage(Component.translatable("item.dofuscraft.rikiki_wand.dungeon"));
        }
        if (wearsWand(player) && !shrunk && !forbidden) {
            for (Holder<Attribute> attribute : SHRUNK) {
                set(player, attribute, SCALE - 1);
            }
            set(player, Attributes.FALL_DAMAGE_MULTIPLIER, 1 / SCALE - 1);
            setFlyingSpeed(player, FLYING_SPEED * SCALE);
        } else if ((!wearsWand(player) || forbidden) && shrunk && fitsAtNormalSize(player)) {
            for (Holder<Attribute> attribute : SHRUNK) {
                set(player, attribute, 0);
            }
            set(player, Attributes.FALL_DAMAGE_MULTIPLIER, 0);
            setFlyingSpeed(player, FLYING_SPEED);
        }
    }

    // the attribute times 1 + factor, or as it is for 0
    private static void set(Player player, Holder<Attribute> attribute, double factor) {
        AttributeInstance instance = player.getAttribute(attribute);
        if (instance == null) {
            return;
        }
        if (factor == 0) {
            instance.removeModifier(MODIFIER);
        } else {
            instance.addOrReplacePermanentModifier(new AttributeModifier(MODIFIER, factor, AttributeModifier.Operation.ADD_MULTIPLIED_TOTAL));
        }
    }

    private static void setFlyingSpeed(Player player, float speed) {
        player.getAbilities().setFlyingSpeed(speed);
        player.onUpdateAbilities();
    }
}
