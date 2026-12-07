package com.dofuscraft;

import net.fabricmc.fabric.api.biome.v1.BiomeModifications;
import net.fabricmc.fabric.api.biome.v1.BiomeSelectors;
import net.fabricmc.fabric.api.biome.v1.ModificationPhase;
import net.fabricmc.fabric.api.creativetab.v1.CreativeModeTabEvents;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.resources.Identifier;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.item.CreativeModeTabs;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.SpawnEggItem;

/**
 * The mobs of Minecraft give way to those of Dofus: there are none in the world, whatever their kind (animals,
 * monsters, villagers, golems, fish, bosses...). No list of them: a mob is kept out when its type is one of Minecraft.
 * The other entities of Minecraft stay (players, items, arrows, armor stands, boats...), and so do the mobs of the mod.
 * <ul>
 * <li>The biomes no longer spawn them, neither when a chunk is generated nor later (here).</li>
 * <li>Nothing else gets one into a level: spawn eggs, spawners, commands, structures placed by hand, golems built,
 * phantoms, patrols... (ServerLevelMixin). Their spawn eggs are out of the creative inventory (here).</li>
 * <li>The structures generated with a chunk (villages, igloos, monuments...) come without theirs
 * (ServerLevelMixin).</li>
 * <li>Those of the chunks saved before go away at their first tick, as a mob despawns (MobMixin).</li>
 * </ul>
 * The wool comes from the gobball wool, one making a block of white wool
 * (data/dofuscraft/recipe/white_wool_from_gobball_wool.json).
 */
public final class VanillaMobs {
    private VanillaMobs() {
    }

    public static void register() {
        BiomeModifications.create(Identifier.fromNamespaceAndPath(DofusCraft.MOD_ID, "no_vanilla_mobs"))
                .add(ModificationPhase.REMOVALS, BiomeSelectors.all(), context -> context.getMobSpawnSettings()
                        .removeSpawns((category, spawn) -> isOfMinecraft(spawn.type())));
        CreativeModeTabEvents.modifyOutputEvent(CreativeModeTabs.SPAWN_EGGS).register(entries -> {
            entries.getDisplayStacks().removeIf(VanillaMobs::isVanillaSpawnEgg);
            entries.getSearchTabStacks().removeIf(VanillaMobs::isVanillaSpawnEgg);
        });
    }

    /** Whether an entity is kept out of the levels, for being a mob of Minecraft. */
    public static boolean isKeptOut(Entity entity) {
        return entity instanceof Mob && isOfMinecraft(entity.getType());
    }

    private static boolean isOfMinecraft(EntityType<?> type) {
        return BuiltInRegistries.ENTITY_TYPE.getKey(type).getNamespace().equals("minecraft");
    }

    private static boolean isVanillaSpawnEgg(ItemStack stack) {
        if (!(stack.getItem() instanceof SpawnEggItem)) {
            return false;
        }
        EntityType<?> type = SpawnEggItem.getType(stack);
        return type != null && isOfMinecraft(type);
    }
}
