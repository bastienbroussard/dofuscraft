package com.dofuscraft.mixin;

import com.llamalad7.mixinextras.injector.ModifyReturnValue;
import net.minecraft.world.entity.player.Player;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;

/**
 * How fast a player steers in the air, at his size (see Miniature): made for the normal size, it would carry a tiny
 * player, who walks an eighth as fast, eight times as far as he runs at each jump. The flight of the creative mode is
 * already shrunk with him.
 */
@Mixin(Player.class)
public abstract class PlayerSizeMixin {
    @ModifyReturnValue(method = "getFlyingSpeed", at = @At("RETURN"))
    private float dofuscraft$airControlAtSize(float speed) {
        Player player = (Player) (Object) this;
        if (player.getAbilities().flying && !player.isPassenger()) {
            return speed;
        }
        return speed * Math.min(1f, player.getScale());
    }
}
