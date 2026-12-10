package com.dofuscraft.mixin.client;

import com.dofuscraft.Miniature;
import net.fabricmc.api.EnvType;
import net.fabricmc.api.Environment;
import net.minecraft.client.multiplayer.MultiPlayerGameMode;
import net.minecraft.client.player.LocalPlayer;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.phys.BlockHitResult;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;

/**
 * A tiny player uses no block (see Miniature#keepsOffBlocks): his right click on one is not even tried, nothing sent to
 * the server and no block placed or opened ahead of it, and goes on to the item in his hand (Minecraft#startUseItem),
 * as if he had clicked in the air: his spells are cast on the ground looked at. Refusing it with the event of Fabric
 * would stop the right click there, the spells with it. Breaking the blocks is refused by the event (AttackBlockCallback).
 */
@Environment(EnvType.CLIENT)
@Mixin(MultiPlayerGameMode.class)
public abstract class MultiPlayerGameModeMixin {
    @Inject(method = "useItemOn", at = @At("HEAD"), cancellable = true)
    private void dofuscraft$noBlockUseWhenTiny(LocalPlayer player, InteractionHand hand, BlockHitResult hit,
                                               CallbackInfoReturnable<InteractionResult> callback) {
        if (Miniature.keepsOffBlocks(player)) {
            callback.setReturnValue(InteractionResult.PASS);
        }
    }
}
