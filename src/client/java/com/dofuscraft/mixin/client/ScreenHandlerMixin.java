package com.dofuscraft.mixin.client;

import com.dofuscraft.DofusEquipmentItem;
import net.fabricmc.api.EnvType;
import net.fabricmc.api.Environment;
import net.minecraft.core.component.DataComponents;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.inventory.AbstractContainerMenu;
import net.minecraft.world.inventory.ContainerInput;
import net.minecraft.world.inventory.CraftingMenu;
import net.minecraft.world.item.component.CustomData;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

import java.util.Random;

@Environment(EnvType.CLIENT)
@Mixin(AbstractContainerMenu.class)
public abstract class ScreenHandlerMixin {
    @Inject(at = @At("HEAD"), method = "clicked")
    public void getStack(int slotIndex, int button, ContainerInput actionType, Player player, CallbackInfo callback) {
        if ((AbstractContainerMenu)(Object)this instanceof CraftingMenu craftingScreenHandler) {
            int resultSlotIndex = craftingScreenHandler.getResultSlot().index;
            if (slotIndex == resultSlotIndex) {
                var resultSlot = craftingScreenHandler.getSlot(resultSlotIndex);
                if (resultSlot.hasItem()) {
                    var stack = resultSlot.getItem();
                    var item = stack.getItem();
                    if (item instanceof DofusEquipmentItem equipmentItem) {
                        var random = new Random();
                        CustomData.update(DataComponents.CUSTOM_DATA, stack, data -> {
                            CompoundTag effects = data.getCompoundOrEmpty(DofusEquipmentItem.ROLLED_EFFECTS);
                            for (var effect : equipmentItem.getEffects()) {
                                int value = random.nextInt(effect.getMaxValue() - effect.getMinValue() + 1) + effect.getMinValue();
                                effects.putInt(effect.getEffect().getName(), value);
                            }
                            data.put(DofusEquipmentItem.ROLLED_EFFECTS, effects);
                        });
                    }
                }
            }
        }
    }
}
