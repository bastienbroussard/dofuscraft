package com.dofuscraft.render.hud;

import com.dofuscraft.WeaponHolding;
import com.dofuscraft.network.SelectWeaponPayload;
import com.mojang.blaze3d.platform.InputConstants;
import net.fabricmc.fabric.api.client.event.lifecycle.v1.ClientTickEvents;
import net.fabricmc.fabric.api.client.keymapping.v1.KeyMappingHelper;
import net.fabricmc.fabric.api.client.networking.v1.ClientPlayNetworking;
import net.minecraft.client.KeyMapping;
import net.minecraft.client.Minecraft;

/**
 * The cell of the weapon, at the left of the hotbar (in place of the offhand, see HudMixin): the weapon the player
 * wears, picked with its key, ² on an AZERTY keyboard (the key left of the 1 of the hotbar), as a slot of the hotbar is
 * with its number, or with the wheel like a slot of the hotbar left of its first one (see MouseHandlerMixin). Picking a
 * slot of the hotbar puts it away (see InventoryMixin). Nothing to pick without a weapon.
 */
public final class WeaponCell {
    private static final KeyMapping KEY = new KeyMapping("key.dofuscraft.weapon", InputConstants.KEY_GRAVE, KeyMapping.Category.INVENTORY);

    private WeaponCell() {
    }

    /** Called by the client initializer. */
    public static void register() {
        KeyMappingHelper.registerKeyMapping(KEY);
        WeaponHolding.changedByClient = held -> ClientPlayNetworking.send(new SelectWeaponPayload(held));
        ClientTickEvents.END_CLIENT_TICK.register(WeaponCell::tick);
    }

    private static void tick(Minecraft client) {
        while (KEY.consumeClick()) {
            if (client.player != null && !client.player.isSpectator()) {
                WeaponHolding.setByClient(client.player, true);
            }
        }
    }
}
