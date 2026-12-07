package com.dofuscraft.mixin;

import com.dofuscraft.wood.VanillaWood;
import net.minecraft.server.level.WorldGenRegion;
import net.minecraft.world.level.block.state.BlockState;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.ModifyVariable;

/** The wood of Minecraft placed while a chunk generates (structures, features) becomes that of Dofus (VanillaWood). */
@Mixin(WorldGenRegion.class)
public abstract class WorldGenRegionMixin {
    @ModifyVariable(method = "setBlock", at = @At("HEAD"), argsOnly = true)
    private BlockState dofuscraft$substituteWood(BlockState state) {
        return VanillaWood.substitute(state);
    }
}
