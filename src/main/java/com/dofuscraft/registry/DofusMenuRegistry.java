package com.dofuscraft.registry;

import com.dofuscraft.workshop.WorkshopBlock;
import com.dofuscraft.workshop.WorkshopMenu;
import com.dofuscraft.workshop.WorkshopRecipe;
import net.fabricmc.fabric.api.event.registry.DynamicRegistries;
import net.minecraft.core.Registry;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.world.flag.FeatureFlags;
import net.minecraft.world.inventory.ContainerLevelAccess;
import net.minecraft.world.inventory.MenuType;
import net.minecraft.world.level.block.Block;

import java.util.HashMap;
import java.util.List;
import java.util.Map;

/**
 * The menus of the mod: one per workshop, which the client opens with the recipes of its workshop.
 */
public final class DofusMenuRegistry {
    private static final Map<Block, MenuType<WorkshopMenu>> WORKSHOPS = new HashMap<>();

    public static final MenuType<WorkshopMenu> SEWING_MACHINE = register(DofusBlockRegistry.SEWING_MACHINE);
    public static final MenuType<WorkshopMenu> SHOEMAKER_WORKBENCH = register(DofusBlockRegistry.SHOEMAKER_WORKBENCH);
    public static final MenuType<WorkshopMenu> JEWELLER_WORKBENCH = register(DofusBlockRegistry.JEWELLER_WORKBENCH);

    private DofusMenuRegistry() {
    }

    public static void registerAll() {
        // the recipes of the workshops, read from the data packs and sent to the clients
        DynamicRegistries.registerSynced(WorkshopRecipe.REGISTRY, WorkshopRecipe.CODEC);
    }

    /** The menu of a workshop. */
    public static MenuType<WorkshopMenu> workshop(Block workshop) {
        return WORKSHOPS.get(workshop);
    }

    public static List<MenuType<WorkshopMenu>> workshops() {
        return List.of(SEWING_MACHINE, SHOEMAKER_WORKBENCH, JEWELLER_WORKBENCH);
    }

    private static MenuType<WorkshopMenu> register(WorkshopBlock workshop) {
        // the client opens it without the workshop at hand: no access to the level
        MenuType<WorkshopMenu> type = new MenuType<>((containerId, inventory) ->
                new WorkshopMenu(containerId, inventory, ContainerLevelAccess.NULL, workshop), FeatureFlags.VANILLA_SET);
        WORKSHOPS.put(workshop, type);
        return Registry.register(BuiltInRegistries.MENU, BuiltInRegistries.BLOCK.getKey(workshop), type);
    }
}
