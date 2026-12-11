package com.dofuscraft.mixin.client;

import com.dofuscraft.BowSpellItem;
import com.dofuscraft.render.item.BowSpellItemRendering;
import com.dofuscraft.render.item.ClockHandGears;
import com.dofuscraft.render.item.PistolSpin;
import net.fabricmc.api.EnvType;
import net.fabricmc.api.Environment;
import net.minecraft.client.renderer.item.ItemModelResolver;
import net.minecraft.client.renderer.item.ItemStackRenderState;
import net.minecraft.world.entity.ItemOwner;
import net.minecraft.world.item.ItemDisplayContext;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.Level;
import org.jetbrains.annotations.Nullable;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

@Environment(EnvType.CLIENT)
@Mixin(ItemModelResolver.class)
public abstract class ItemModelManagerMixin {
    // a bow spell held by an entity: who holds it, for the drawing of its model (see BowSpellItemRendering); how the
    // blunderbuss of a Rogue spins in his hand (see PistolSpin); the gears around the hand of the clock of a Xélor (see
    // ClockHandGears)
    @Inject(method = "appendItemLayers", at = @At("TAIL"))
    private void dofuscraft$spellHolder(ItemStackRenderState renderState, ItemStack stack, ItemDisplayContext displayContext, @Nullable Level world,
                                           @Nullable ItemOwner heldItemContext, int seed, CallbackInfo callback) {
        var holder = heldItemContext != null ? heldItemContext.asLivingEntity() : null;
        renderState.setData(BowSpellItemRendering.HELD, holder != null && stack.getItem() instanceof BowSpellItem
                ? new BowSpellItemRendering.Held(holder, stack, displayContext) : null);
        renderState.setData(PistolSpin.SPIN, PistolSpin.of(holder, stack, displayContext));
        renderState.setData(ClockHandGears.GEARS, ClockHandGears.of(holder, stack, displayContext));
    }
}
