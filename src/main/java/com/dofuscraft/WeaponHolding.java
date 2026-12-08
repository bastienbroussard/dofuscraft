package com.dofuscraft;

import com.dofuscraft.network.SelectWeaponPayload;
import net.fabricmc.fabric.api.attachment.v1.AttachmentRegistry;
import net.fabricmc.fabric.api.attachment.v1.AttachmentSyncPredicate;
import net.fabricmc.fabric.api.attachment.v1.AttachmentType;
import net.fabricmc.fabric.api.networking.v1.PayloadTypeRegistry;
import net.fabricmc.fabric.api.networking.v1.ServerPlayNetworking;
import net.minecraft.network.codec.ByteBufCodecs;
import net.minecraft.resources.Identifier;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;

import java.util.function.Consumer;

/**
 * The weapon a player wears (see DofusEquipment#WEAPON), held in his main hand in place of the item of his hotbar while
 * he picks it, like the cell of the weapon in the spell bar of Dofus: picked with its key (² on an AZERTY keyboard, see
 * the client), put away by picking a slot of the hotbar. Held, it is drawn in his hand and struck with (see
 * HammerItem), its slot lit up at the left of the hotbar. Its bonuses don't depend on it: they come from the slot.
 * Known by both sides and by the players around (an attachment synced with all of them), the client of the player
 * asking the server (SelectWeaponPayload) as it takes it or puts it away itself.
 */
public final class WeaponHolding {
    /** Whether the player picked his weapon: true, or none. Not saved: he holds the item of his hotbar as he joins. */
    public static final AttachmentType<Boolean> HELD = AttachmentRegistry.create(
            Identifier.fromNamespaceAndPath(DofusCraft.MOD_ID, "weapon_held"),
            builder -> builder.syncWith(ByteBufCodecs.BOOL, AttachmentSyncPredicate.all()));

    /** Called on the client as its player takes his weapon (true) or puts it away (false): to tell the server. */
    public static Consumer<Boolean> changedByClient = held -> {
    };

    private WeaponHolding() {
    }

    /** Called by the common initializer. */
    public static void register() {
        PayloadTypeRegistry.serverboundPlay().register(SelectWeaponPayload.TYPE, SelectWeaponPayload.CODEC);
        ServerPlayNetworking.registerGlobalReceiver(SelectWeaponPayload.TYPE, (payload, context) -> set(context.player(), payload.held()));
    }

    /** Whether the player holds his weapon: he picked it, and wears one. */
    public static boolean isHeld(Player player) {
        return Boolean.TRUE.equals(player.getAttached(HELD)) && !weapon(player).isEmpty();
    }

    /** The weapon the player wears, or an empty stack. */
    public static ItemStack weapon(Player player) {
        return DofusEquipment.get(player, DofusEquipment.WEAPON);
    }

    /** Takes the weapon (if he wears one) or puts it away, on the side it is called on. */
    public static void set(Player player, boolean held) {
        if (held && !weapon(player).isEmpty()) {
            player.setAttached(HELD, true);
        } else {
            player.removeAttached(HELD);
        }
    }

    /** On the client of the player: takes it or puts it away at once, and tells the server. */
    public static void setByClient(Player player, boolean held) {
        boolean before = isHeld(player);
        set(player, held);
        if (isHeld(player) != before) {
            changedByClient.accept(isHeld(player));
        }
    }
}
