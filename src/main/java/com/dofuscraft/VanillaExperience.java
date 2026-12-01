package com.dofuscraft;

import net.fabricmc.fabric.api.event.player.UseBlockCallback;
import net.minecraft.network.chat.Component;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.level.block.AnvilBlock;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.EnchantingTableBlock;

/**
 * The experience of Minecraft gives way to the one of Dofus (see PlayerLevel), won only by killing the Dofus mobs: no
 * experience orbs at all (ExperienceOrbMixin, ServerLevelMixin), none from the advancements (AdvancementRewardsMixin),
 * and the /xp command gives the one of Dofus (PlayerEntityMixin, ServerPlayerMixin). Nothing spends it either: the
 * anvils and the enchanting tables can't be used. Its bar on the HUD gives way to the action points.
 */
public final class VanillaExperience {
    private VanillaExperience() {
    }

    public static void register() {
        UseBlockCallback.EVENT.register((player, world, hand, hit) -> {
            Block block = world.getBlockState(hit.getBlockPos()).getBlock();
            if (!(block instanceof AnvilBlock || block instanceof EnchantingTableBlock)
                    // crouching with something in hand places it against the block instead of opening it
                    || player.isSecondaryUseActive() && !player.getItemInHand(hand).isEmpty()) {
                return InteractionResult.PASS;
            }
            if (!world.isClientSide()) {
                player.sendOverlayMessage(Component.translatable("dofuscraft.vanilla_experience.disabled"));
            }
            return InteractionResult.FAIL;
        });
    }
}
