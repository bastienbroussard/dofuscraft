package com.dofuscraft;

import net.minecraft.network.chat.Component;
import net.minecraft.world.inventory.tooltip.TooltipComponent;

import java.util.List;
import java.util.Map;

/**
 * Lines of a tooltip written smaller than its title, the name of the item: its effects, its level... Given by the items
 * as the image of their tooltip, drawn by the client (ClientSmallTooltip).
 *
 * @param icons the characteristics whose icon is before a line, by the number of the line: the effects of the equipment
 */
public record SmallTooltip(List<Component> lines, Map<Integer, Characteristic> icons) implements TooltipComponent {
    public SmallTooltip(List<Component> lines) {
        this(lines, Map.of());
    }
}
