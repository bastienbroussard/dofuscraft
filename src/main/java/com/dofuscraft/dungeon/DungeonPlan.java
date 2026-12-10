package com.dofuscraft.dungeon;

import com.dofuscraft.registry.DofusBlockRegistry;
import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.resources.Identifier;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.levelgen.structure.BoundingBox;
import net.minecraft.world.phys.Vec3;

import java.util.ArrayList;
import java.util.HashSet;
import java.util.List;
import java.util.Set;

/**
 * The plan of a dungeon, in data/dofuscraft/dungeon/&lt;name&gt;.json, made with its templates by its generator (the
 * Château Ensablé: tools/structures/sandy_castle.py, the Grange du Tournesol Affamé:
 * tools/structures/grange_tournesol_affame.py, the Cour du Bouftou Royal: tools/structures/cour_du_bouftou_royal.py,
 * the Cache de Kankreblath: tools/structures/cache_de_kankreblath.py). All in the coordinates of the generator, the
 * anchor being where the player who placed the dungeon stood.
 *
 * @param name    the translation key of its name
 * @param bounds  the whole dungeon, its way in too
 * @param respawn where the players who died in it come back (feet): at its way in, looking at the first room
 * @param rooms   its rooms, in the order they are done
 * @param seal    what its doors are made of ("seal", sand by default)
 * @param ground  what its mobs come out of, and its doors rise from: its bits fly ("ground", sand by default)
 * @param dust    the color of the dust turning where its mobs will come out ("dust", that of sand by default)
 * @param miniature whether it is a dungeon of tiny ones, done with the Baguette Rikiki ("miniature", false by
 *                default): in the others, the wand doesn't work (see Dungeons#forbidsMiniature)
 */
public record DungeonPlan(String name, BlockPos anchor, BoundingBox bounds, BlockPos respawn, List<Room> rooms,
                          Block seal, Block ground, int dust, boolean miniature) {
    /**
     * A room.
     *
     * @param columns  where the players are in it, between minY and maxY (see {@link #column})
     * @param entrance the cells of its door in, sealed from its fight on until its players went out
     * @param exit     the cells of its door out, open once its mobs are dead until its players went out
     * @param entry    where the players caught in its entrance as it closes are put (feet)
     * @param grade   the grade of its mobs
     * @param base    how many of its mobs are always there, for up to as many players: one more of the others for
     *                each player after them (see {@link #mobCount})
     * @param mobs    its mobs, in the order they come
     */
    public record Room(String name, int minY, int maxY, Set<Long> columns, List<BlockPos> entrance, List<BlockPos> exit,
                       BlockPos entry, int grade, int base, List<Mob> mobs) {
        /** How many of its mobs come for this many players: 4 from 1 to 4 players, then one each, up to 8 (Dofus). */
        public int mobCount(int players) {
            return Math.min(this.mobs.size(), Math.max(this.base, players));
        }

        public boolean contains(BlockPos local) {
            return local.getY() >= this.minY && local.getY() <= this.maxY && this.columns.contains(column(local.getX(), local.getZ()));
        }
    }

    /**
     * A mob of a room, where it comes out of the sand (feet): the middle of its block, moved by its offset (x, z,
     * "offset", none by default). The tiny mobs of a dungeon of tiny ones come out several to a block.
     */
    public record Mob(Identifier type, BlockPos pos, Vec3 offset) {
    }

    public static long column(int x, int z) {
        return ((long) x << 32) | (z & 0xFFFFFFFFL);
    }

    static DungeonPlan parse(JsonObject json) {
        List<Room> rooms = new ArrayList<>();
        for (JsonElement element : json.getAsJsonArray("rooms")) {
            JsonObject room = element.getAsJsonObject();
            JsonArray y = room.getAsJsonArray("y");
            Set<Long> columns = new HashSet<>();
            // rows of columns: z, from x, to x
            for (JsonElement row : room.getAsJsonArray("columns")) {
                JsonArray run = row.getAsJsonArray();
                for (int x = run.get(1).getAsInt(); x <= run.get(2).getAsInt(); x++) {
                    columns.add(column(x, run.get(0).getAsInt()));
                }
            }
            List<Mob> mobs = new ArrayList<>();
            for (JsonElement mob : room.getAsJsonArray("mobs")) {
                JsonObject object = mob.getAsJsonObject();
                JsonArray offset = object.has("offset") ? object.getAsJsonArray("offset") : null;
                mobs.add(new Mob(Identifier.parse(object.get("type").getAsString()), pos(object.getAsJsonArray("pos")),
                        offset == null ? Vec3.ZERO : new Vec3(offset.get(0).getAsDouble(), 0, offset.get(1).getAsDouble())));
            }
            rooms.add(new Room(room.get("name").getAsString(), y.get(0).getAsInt(), y.get(1).getAsInt(), columns,
                    cells(room.getAsJsonArray("entrance")), cells(room.getAsJsonArray("exit")), pos(room.getAsJsonArray("entry")), room.get("grade").getAsInt(),
                    room.has("base") ? room.get("base").getAsInt() : mobs.size(), List.copyOf(mobs)));
        }
        JsonArray bounds = json.getAsJsonArray("bounds");
        return new DungeonPlan(json.get("name").getAsString(), pos(json.getAsJsonArray("anchor")),
                new BoundingBox(bounds.get(0).getAsInt(), bounds.get(1).getAsInt(), bounds.get(2).getAsInt(),
                        bounds.get(3).getAsInt(), bounds.get(4).getAsInt(), bounds.get(5).getAsInt()),
                json.has("respawn") ? pos(json.getAsJsonArray("respawn")) : rooms.getFirst().entry(),
                List.copyOf(rooms),
                json.has("seal") ? block(json.get("seal").getAsString()) : DofusBlockRegistry.SAND_SEAL,
                json.has("ground") ? block(json.get("ground").getAsString()) : Blocks.SAND,
                json.has("dust") ? json.get("dust").getAsInt() : 0xD9C08A,
                json.has("miniature") && json.get("miniature").getAsBoolean());
    }

    private static Block block(String id) {
        return BuiltInRegistries.BLOCK.getOptional(Identifier.parse(id))
                .orElseThrow(() -> new IllegalArgumentException("No block " + id));
    }

    private static List<BlockPos> cells(JsonArray array) {
        List<BlockPos> cells = new ArrayList<>();
        array.forEach(cell -> cells.add(pos(cell.getAsJsonArray())));
        return List.copyOf(cells);
    }

    private static BlockPos pos(JsonArray array) {
        return new BlockPos(array.get(0).getAsInt(), array.get(1).getAsInt(), array.get(2).getAsInt());
    }
}
