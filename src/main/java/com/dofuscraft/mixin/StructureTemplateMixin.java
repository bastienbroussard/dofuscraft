package com.dofuscraft.mixin;

import com.dofuscraft.wood.VanillaWood;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.levelgen.structure.templatesystem.StructureTemplate;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.ModifyArg;

/**
 * The wood of Minecraft in a structure template becomes that of Dofus wherever the template is placed (VanillaWood):
 * by /place template, a structure block or the code, not only while a chunk generates (WorldGenRegionMixin).
 */
@Mixin(StructureTemplate.class)
public abstract class StructureTemplateMixin {
    @ModifyArg(method = "placeInWorld", index = 1, at = @At(value = "INVOKE",
            target = "Lnet/minecraft/world/level/ServerLevelAccessor;setBlock(Lnet/minecraft/core/BlockPos;Lnet/minecraft/world/level/block/state/BlockState;I)Z"))
    private BlockState dofuscraft$substituteWood(BlockState state) {
        return VanillaWood.substitute(state);
    }
}
