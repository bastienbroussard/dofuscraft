package com.dofuscraft.mixin;

import net.minecraft.world.effect.MobEffectInstance;
import org.jetbrains.annotations.Nullable;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.gen.Accessor;

/** The weaker and longer instance an effect falls back to once it is over, for PointsRemoval. */
@Mixin(MobEffectInstance.class)
public interface MobEffectInstanceAccessor {
    @Nullable
    @Accessor("hiddenEffect")
    MobEffectInstance dofuscraft$getHiddenEffect();
}
