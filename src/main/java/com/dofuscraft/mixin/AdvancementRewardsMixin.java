package com.dofuscraft.mixin;

import com.llamalad7.mixinextras.injector.v2.WrapWithCondition;
import net.minecraft.advancements.AdvancementRewards;
import net.minecraft.server.level.ServerPlayer;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;

/** The advancements give no experience: only the Dofus mobs do, see VanillaExperience. */
@Mixin(AdvancementRewards.class)
public abstract class AdvancementRewardsMixin {
    @WrapWithCondition(method = "grant", at = @At(value = "INVOKE",
            target = "Lnet/minecraft/server/level/ServerPlayer;giveExperiencePoints(I)V"))
    private boolean dofuscraft$noExperience(ServerPlayer player, int experience) {
        return false;
    }
}
