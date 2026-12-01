package com.dofuscraft;

import net.minecraft.network.chat.Component;
import net.minecraft.world.inventory.tooltip.TooltipComponent;

import java.util.List;

/**
 * Lines of a tooltip written smaller than its title, the name of the item: its effects, its level... Given by the items
 * as the image of their tooltip, drawn by the client (ClientSmallTooltip).
 */
public record SmallTooltip(List<Component> lines) implements TooltipComponent {
}
