package com.dofuscraft.dungeon;

import com.dofuscraft.DofusCraft;
import com.dofuscraft.entity.DofusMobEntity;
import com.google.gson.JsonParser;
import com.mojang.brigadier.CommandDispatcher;
import com.mojang.brigadier.arguments.IntegerArgumentType;
import com.mojang.brigadier.arguments.StringArgumentType;
import com.mojang.brigadier.exceptions.CommandSyntaxException;
import com.mojang.serialization.Codec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import net.fabricmc.fabric.api.command.v2.CommandRegistrationCallback;
import net.fabricmc.fabric.api.event.lifecycle.v1.ServerLifecycleEvents;
import net.fabricmc.fabric.api.event.lifecycle.v1.ServerTickEvents;
import net.fabricmc.fabric.api.event.player.PlayerBlockBreakEvents;
import net.minecraft.commands.CommandSourceStack;
import net.minecraft.commands.Commands;
import net.minecraft.commands.arguments.TemplateRotationArgument;
import net.minecraft.commands.arguments.coordinates.BlockPosArgument;
import net.minecraft.core.BlockPos;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.Identifier;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.server.packs.resources.Resource;
import net.minecraft.util.datafix.DataFixTypes;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.block.Rotation;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.levelgen.structure.BoundingBox;
import net.minecraft.world.level.portal.TeleportTransition;
import net.minecraft.world.level.saveddata.SavedData;
import net.minecraft.world.level.saveddata.SavedDataType;
import net.minecraft.world.phys.Vec3;
import org.jetbrains.annotations.Nullable;

import java.io.Reader;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.Optional;

/**
 * The dungeons of a world (see {@link Dungeon}), saved with it, and the command that places them:
 * <ul>
 * <li>/dofuscraft dungeon add &lt;plan&gt; &lt;pos&gt; &lt;rotation&gt;: the dungeon of the plan
 * data/dofuscraft/dungeon/&lt;plan&gt;.json, its anchor at pos, turned as its templates (run by the function that
 * places them, e.g. dofuscraft:chateau_ensable). It takes the place of the dungeons it is over;</li>
 * <li>/dofuscraft dungeon reset: all the rooms of the closest dungeon get back to their start;</li>
 * <li>/dofuscraft dungeon tp &lt;room&gt;: the player goes into a room of the closest dungeon, e.g. to try its boss;</li>
 * <li>/dofuscraft dungeon remove: forgotten, its doors open.</li>
 * </ul>
 * The players who die in a dungeon come back at its way in (see {@link DungeonPlan#respawn}), not at their bed.
 */
public final class Dungeons extends SavedData {
    private static final Codec<Dungeons> CODEC = RecordCodecBuilder.create(instance -> instance.group(
            Dungeon.CODEC.listOf().fieldOf("dungeons").forGetter(data -> data.dungeons)
    ).apply(instance, Dungeons::new));
    // no fixes of the game for these data (the saved data needs a kind of them): they are of the version of the game
    private static final SavedDataType<Dungeons> TYPE = new SavedDataType<>(
            Identifier.fromNamespaceAndPath(DofusCraft.MOD_ID, "dungeons"), Dungeons::new, CODEC,
            DataFixTypes.SAVED_DATA_COMMAND_STORAGE);
    /** The commands find the closest dungeon up to this far. */
    private static final int NEAR = 128;
    /** The Baguette Rikiki doesn't work this many blocks around a dungeon of normal size either (see forbidsMiniature). */
    private static final int MINIATURE_MARGIN = 4;
    // the plans read, by name (empty: none)
    private static final Map<String, Optional<DungeonPlan>> PLANS = new HashMap<>();

    private final List<Dungeon> dungeons;

    private Dungeons() {
        this(List.of());
    }

    private Dungeons(List<Dungeon> dungeons) {
        this.dungeons = new ArrayList<>(dungeons);
    }

    public static Dungeons get(ServerLevel level) {
        return level.getDataStorage().computeIfAbsent(TYPE);
    }

    public static void register() {
        ServerTickEvents.END_LEVEL_TICK.register(level -> get(level).tick(level));
        // the plans read again after /reload
        ServerLifecycleEvents.END_DATA_PACK_RELOAD.register((server, resources, success) -> PLANS.clear());
        ServerLifecycleEvents.SERVER_STOPPED.register(server -> PLANS.clear());
        CommandRegistrationCallback.EVENT.register((dispatcher, context, selection) -> registerCommand(dispatcher));
        // the doors made of a block of Minecraft (the bars of the Crypte de Kardorim) hold as well as those of the mod
        PlayerBlockBreakEvents.BEFORE.register((level, player, pos, state, blockEntity) ->
                player.isCreative() || !(level instanceof ServerLevel world) || !isClosedDoor(world, pos, state));
    }

    private static boolean isClosedDoor(ServerLevel level, BlockPos pos, BlockState state) {
        for (Dungeon dungeon : get(level).dungeons) {
            DungeonPlan plan = plan(level.getServer(), dungeon.plan);
            if (plan != null && state.is(plan.seal()) && dungeon.isInDoor(plan, pos)) {
                return true;
            }
        }
        return false;
    }

    /**
     * Where a player who died in a dungeon comes back: at the way in of the dungeon, looking at its first room, instead
     * of its bed or the spawn of the world (see ServerPlayerMixin). Null if it died elsewhere.
     * <p>
     * Not by a teleport after it came back: the respawn event of Fabric comes while the connection still has its dead
     * self, which the teleport would move.
     */
    @Nullable
    public static TeleportTransition respawn(ServerPlayer dead, TeleportTransition.PostTeleportTransition then) {
        ServerLevel level = dead.level();
        BlockPos at = dead.blockPosition();
        for (Dungeon dungeon : get(level).dungeons) {
            DungeonPlan plan = plan(level.getServer(), dungeon.plan);
            if (plan != null && dungeon.worldBounds(plan).isInside(at)) {
                Vec3 feet = Vec3.atBottomCenterOf(dungeon.respawn(plan));
                float yaw = DofusMobEntity.yawTowards(feet, Vec3.atBottomCenterOf(dungeon.entry(plan, 0)));
                return new TeleportTransition(level, feet, Vec3.ZERO, yaw, 0.0F, then);
            }
        }
        return null;
    }

    /**
     * Whether the Baguette Rikiki can't make the player tiny where he is: in a dungeon of normal size, or a few blocks
     * around it, so that he can't slip through the gaps of its walls and its decor, past its doors and its rooms. A
     * tiny player coming to it grows back there (see Miniature#update), before he gets to its walls. The dungeons of
     * tiny ones (see DungeonPlan#miniature) are done with the wand.
     */
    public static boolean forbidsMiniature(Player player) {
        if (!(player.level() instanceof ServerLevel level)) {
            return false;
        }
        BlockPos at = player.blockPosition();
        for (Dungeon dungeon : get(level).dungeons) {
            DungeonPlan plan = plan(level.getServer(), dungeon.plan);
            if (plan != null && !plan.miniature() && dungeon.worldBounds(plan).inflatedBy(MINIATURE_MARGIN).isInside(at)) {
                return true;
            }
        }
        return false;
    }

    /** The plan data/dofuscraft/dungeon/&lt;name&gt;.json, null without one. */
    @Nullable
    public static DungeonPlan plan(MinecraftServer server, String name) {
        return PLANS.computeIfAbsent(name, key -> load(server, key)).orElse(null);
    }

    private static Optional<DungeonPlan> load(MinecraftServer server, String name) {
        Identifier id = Identifier.tryBuild(DofusCraft.MOD_ID, "dungeon/" + name + ".json");
        Optional<Resource> resource = id == null ? Optional.empty() : server.getResourceManager().getResource(id);
        if (resource.isEmpty()) {
            DofusCraft.LOGGER.warn("No dungeon plan {}", name);
            return Optional.empty();
        }
        try (Reader reader = resource.get().openAsReader()) {
            return Optional.of(DungeonPlan.parse(JsonParser.parseReader(reader).getAsJsonObject()));
        } catch (Exception e) {
            DofusCraft.LOGGER.error("Can't read the dungeon plan {}", id, e);
            return Optional.empty();
        }
    }

    private void tick(ServerLevel level) {
        for (Dungeon dungeon : this.dungeons) {
            DungeonPlan plan = plan(level.getServer(), dungeon.plan);
            if (plan != null && dungeon.tick(level, plan)) {
                this.setDirty();
            }
        }
    }

    // --- the command --------------------------------------------------------------------------------------------------

    private static void registerCommand(CommandDispatcher<CommandSourceStack> dispatcher) {
        dispatcher.register(Commands.literal("dofuscraft")
                .requires(Commands.hasPermission(Commands.LEVEL_GAMEMASTERS))
                .then(Commands.literal("dungeon")
                        .then(Commands.literal("add")
                                .then(Commands.argument("plan", StringArgumentType.word())
                                        .then(Commands.argument("pos", BlockPosArgument.blockPos())
                                                .then(Commands.argument("rotation", TemplateRotationArgument.templateRotation())
                                                        .executes(context -> add(context.getSource(),
                                                                StringArgumentType.getString(context, "plan"),
                                                                BlockPosArgument.getBlockPos(context, "pos"),
                                                                TemplateRotationArgument.getRotation(context, "rotation")))))))
                        .then(Commands.literal("reset")
                                .executes(context -> reset(context.getSource())))
                        .then(Commands.literal("tp")
                                .then(Commands.argument("room", IntegerArgumentType.integer(1))
                                        .executes(context -> teleport(context.getSource(),
                                                IntegerArgumentType.getInteger(context, "room")))))
                        .then(Commands.literal("remove")
                                .executes(context -> remove(context.getSource())))));
    }

    private static int add(CommandSourceStack source, String name, BlockPos anchor, Rotation rotation) {
        ServerLevel level = source.getLevel();
        DungeonPlan plan = plan(source.getServer(), name);
        if (plan == null) {
            source.sendFailure(Component.translatable("commands.dofuscraft.dungeon.unknown", name));
            return 0;
        }
        Dungeon dungeon = Dungeon.create(name, anchor, rotation, plan.rooms().size());
        BoundingBox bounds = dungeon.worldBounds(plan);
        Dungeons data = get(level);
        // it takes the place of those it is over (the same placed again): their mobs go away
        data.dungeons.removeIf(other -> {
            DungeonPlan otherPlan = plan(source.getServer(), other.plan);
            boolean over = other.anchor.equals(anchor) || otherPlan != null && overlap(other.worldBounds(otherPlan), bounds);
            if (over && otherPlan != null) {
                other.remove(level, otherPlan);
            }
            return over;
        });
        data.dungeons.add(dungeon);
        data.setDirty();
        source.sendSuccess(() -> Component.translatable("commands.dofuscraft.dungeon.added",
                Component.translatable(plan.name()), plan.rooms().size()), true);
        return 1;
    }

    private static int reset(CommandSourceStack source) {
        Dungeon dungeon = nearest(source);
        if (dungeon == null) {
            return 0;
        }
        DungeonPlan plan = plan(source.getServer(), dungeon.plan);
        dungeon.resetAll(source.getLevel());
        get(source.getLevel()).setDirty();
        source.sendSuccess(() -> Component.translatable("commands.dofuscraft.dungeon.reset",
                Component.translatable(plan.name())), true);
        return 1;
    }

    private static int teleport(CommandSourceStack source, int room) throws CommandSyntaxException {
        ServerPlayer player = source.getPlayerOrException();
        Dungeon dungeon = nearest(source);
        if (dungeon == null) {
            return 0;
        }
        DungeonPlan plan = plan(source.getServer(), dungeon.plan);
        int index = Math.min(room, plan.rooms().size()) - 1;
        BlockPos entry = dungeon.entry(plan, index);
        player.teleportTo(entry.getX() + 0.5, entry.getY(), entry.getZ() + 0.5);
        source.sendSuccess(() -> Component.translatable("commands.dofuscraft.dungeon.teleported", index + 1,
                Component.translatable(plan.name())), true);
        return 1;
    }

    private static int remove(CommandSourceStack source) {
        Dungeon dungeon = nearest(source);
        if (dungeon == null) {
            return 0;
        }
        DungeonPlan plan = plan(source.getServer(), dungeon.plan);
        Dungeons data = get(source.getLevel());
        dungeon.remove(source.getLevel(), plan);
        data.dungeons.remove(dungeon);
        data.setDirty();
        source.sendSuccess(() -> Component.translatable("commands.dofuscraft.dungeon.removed",
                Component.translatable(plan.name())), true);
        return 1;
    }

    /** The dungeon closest to the source (its plan known), up to {@link #NEAR} blocks from its middle. */
    @Nullable
    private static Dungeon nearest(CommandSourceStack source) {
        Vec3 at = source.getPosition();
        Dungeon nearest = null;
        double best = NEAR * NEAR;
        for (Dungeon dungeon : get(source.getLevel()).dungeons) {
            DungeonPlan plan = plan(source.getServer(), dungeon.plan);
            if (plan == null) {
                continue;
            }
            double distance = Vec3.atCenterOf(dungeon.worldBounds(plan).getCenter()).distanceToSqr(at);
            if (distance <= best) {
                best = distance;
                nearest = dungeon;
            }
        }
        if (nearest == null) {
            source.sendFailure(Component.translatable("commands.dofuscraft.dungeon.none", NEAR));
        }
        return nearest;
    }

    private static boolean overlap(BoundingBox a, BoundingBox b) {
        return a.minX() <= b.maxX() && a.maxX() >= b.minX() && a.minY() <= b.maxY() && a.maxY() >= b.minY()
                && a.minZ() <= b.maxZ() && a.maxZ() >= b.minZ();
    }
}
