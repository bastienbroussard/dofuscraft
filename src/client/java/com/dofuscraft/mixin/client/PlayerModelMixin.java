package com.dofuscraft.mixin.client;

import com.dofuscraft.render.player.SpellGestures;
import net.fabricmc.api.EnvType;
import net.fabricmc.api.Environment;
import net.minecraft.client.model.player.PlayerModel;
import net.minecraft.client.renderer.entity.state.AvatarRenderState;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

/** A player casting a spell with a gesture, posed for it once posed as usual (see SpellGestures). */
@Environment(EnvType.CLIENT)
@Mixin(PlayerModel.class)
public abstract class PlayerModelMixin {
    @Inject(at = @At("TAIL"), method = "setupAnim(Lnet/minecraft/client/renderer/entity/state/AvatarRenderState;)V")
    private void dofuscraft$spellGesture(AvatarRenderState state, CallbackInfo callback) {
        SpellGestures.pose((PlayerModel) (Object) this, state);
    }
}
