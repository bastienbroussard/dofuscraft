package com.dofuscraft;

import com.dofuscraft.entity.spell.HandEntity;
import com.dofuscraft.registry.DofusEntityRegistry;
import com.dofuscraft.registry.DofusSoundEventRegistry;
import com.dofuscraft.spell.ActionPoints;
import net.minecraft.network.chat.Component;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.TooltipFlag;
import net.minecraft.world.item.component.TooltipDisplay;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.HitResult;

import java.util.function.Consumer;

/** A spell cast where the player looks, for action points. */
public class SpellItem extends Item {
    private final int actionPoints;

    public SpellItem(Item.Properties settings, int actionPoints) {
        super(settings.stacksTo(1));
        this.actionPoints = actionPoints;
    }

    @Override
    public InteractionResult use(Level world, Player user, InteractionHand hand) {
        if (hand == InteractionHand.MAIN_HAND) {
            var hit = user.pick(1000, 0, false);
            switch (hit.getType()) {
                case HitResult.Type.BLOCK:
                    if (!ActionPoints.spend(user, this.actionPoints)) {
                        if (world.isClientSide()) {
                            ActionPoints.refused.accept(user);
                        }
                        return InteractionResult.FAIL;
                    }
                    var handEntity = new HandEntity(DofusEntityRegistry.HAND, world);
                    handEntity.setPos(hit.getLocation().x, hit.getLocation().y, hit.getLocation().z);
                    world.addFreshEntity(handEntity);

                    world.playSound(null, ((BlockHitResult)hit).getBlockPos(), DofusSoundEventRegistry.HAND, SoundSource.PLAYERS);
                    break;
            }
        }

        return super.use(world, user, hand);
    }

    @Override
    public void appendHoverText(ItemStack stack, Item.TooltipContext context, TooltipDisplay display, Consumer<Component> builder, TooltipFlag flag) {
        builder.accept(ActionPoints.costTooltip(this.actionPoints));
    }
}
