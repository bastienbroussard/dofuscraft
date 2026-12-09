package com.dofuscraft;

import net.minecraft.ChatFormatting;
import net.minecraft.core.Holder;
import net.minecraft.network.chat.Component;
import net.minecraft.sounds.SoundEvents;

import java.util.List;

/**
 * The Baguette Rikiki (Dofus item 15990, a wand): worn as a weapon, it makes its player tiny (see Miniature). No
 * characteristics, no blow: its tooltip says what it does.
 */
public class RikikiWandItem extends DofusEquipmentItem {
    public RikikiWandItem(Properties settings) {
        super(settings, DofusEquipmentType.WEAPON, 1, List.of(), Holder.direct(SoundEvents.AMETHYST_BLOCK_CHIME));
    }

    @Override
    protected void appendWeaponTooltip(List<Component> lines) {
        lines.add(Component.translatable("item.dofuscraft.rikiki_wand.effect").withStyle(ChatFormatting.LIGHT_PURPLE));
        lines.add(Component.translatable("item.dofuscraft.rikiki_wand.locked").withStyle(ChatFormatting.GRAY));
    }
}
