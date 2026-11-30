package com.dofuscraft.mixin;

import net.minecraft.world.food.FoodData;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.ModifyVariable;

@Mixin(FoodData.class)
public abstract class FoodDataMixin {
    // a full hunger bar no longer heals: the health comes back on its own, see HealthRegeneration. Starving still hurts
    @ModifyVariable(method = "tick", at = @At("STORE"), ordinal = 0)
    private boolean dofuscraft$noFoodRegeneration(boolean naturalRegeneration) {
        return false;
    }
}
