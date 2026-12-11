package com.dofuscraft.dungeon;

import com.dofuscraft.DofusCraft;
import com.dofuscraft.Miniature;
import com.dofuscraft.entity.DofusMobEntity;
import com.dofuscraft.fight.Fights;
import com.dofuscraft.particle.ParticleScale;
import com.dofuscraft.registry.DofusBlockRegistry;
import com.mojang.serialization.Codec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import net.minecraft.core.BlockPos;
import net.minecraft.core.UUIDUtil;
import net.minecraft.core.particles.BlockParticleOption;
import net.minecraft.core.particles.DustParticleOptions;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.util.StringRepresentable;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntitySpawnReason;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.level.ChunkPos;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.LevelEvent;
import net.minecraft.world.level.block.Rotation;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.levelgen.structure.BoundingBox;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;

import java.util.ArrayList;
import java.util.HashSet;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Set;
import java.util.TreeSet;
import java.util.UUID;

/**
 * A dungeon placed in a world, done room after room as in Dofus, by several groups at once, each in its own room. Each
 * room has an entrance and an exit (see {@link DungeonPlan.Room}):
 * <ul>
 * <li>waiting for players, its entrance is open, its exit closed;</li>
 * <li>a player able to fight (see {@link Fights#canFight}) coming in wakes it: {@link #COUNTDOWN_TICKS} later, the
 * others having had time to come in, its entrance closes and its mobs come out of the ground (sand, loose earth: see
 * {@link DungeonPlan#ground}), always the same ones, as many as the players in it (see
 * {@link DungeonPlan.Room#mobCount}). Meanwhile the ground stirs where they will come out, more and more as it
 * closes;</li>
 * <li>all its mobs dead, its exit opens, its entrance stays closed (no way back);</li>
 * <li>once all its players went out by its exit, its exit closes and its entrance opens: the next group can come.</li>
 * </ul>
 * A room in a fight with no player left in it (dead, gone) for {@link #ROOM_RESET_TICKS} gets back to its start: its
 * mobs go away, its entrance opens.
 * <p>
 * The doors are blocks of the seal of the dungeon ({@link DofusBlockRegistry#SAND_SEAL},
 * {@link DofusBlockRegistry#BRAMBLE_SEAL}, or a block of Minecraft: see {@link DungeonPlan#seal}) filling the doorways,
 * rising from the ground to close them, crumbling from the top to open them. The plan of the dungeon (its rooms, their doors and their mobs) is in its
 * {@link DungeonPlan}, turned and moved as its templates were. Saved with the world, see {@link Dungeons}.
 */
public final class Dungeon {
    /** The rooms of the players are worked out this often. */
    static final int INTERVAL = 10;
    /** A room in a fight with no player left in it for this long gets back to its start. */
    public static final int ROOM_RESET_TICKS = 200;
    /**
     * A room closes this long after a player came in, so that the others have time to come too: it tells them every
     * second. All those in it then fight.
     */
    public static final int COUNTDOWN_TICKS = 100;
    /** The doors close and open a row of blocks this often. */
    static final int DOOR_ROW_TICKS = 4;
    // a mob not found this long after the dungeon was loaded is dead
    private static final int LOAD_TICKS = 200;
    // the countdown of a room is told to the players between rooms up to this far from its entrance
    private static final double CALL_DISTANCE = 32;
    // where the mobs of a waking room will come out: a ring of dust turning around the spot, this wide
    private static final double SPAWN_RING_RADIUS = 0.8;
    private static final int SPAWN_RING_POINTS = 10;
    private static final int SPAWN_RING_TICKS = 5;

    public enum State implements StringRepresentable {
        /** Waiting for players: its entrance open, its exit closed. */
        IDLE,
        /** A player came in: its entrance closes at the end of its countdown (saved as IDLE). */
        WAKING,
        /** Its mobs are out, its entrance and its exit closed. */
        FIGHTING,
        /** All its mobs dead: its exit open, its entrance closed, until its players are gone. */
        CLEARED;

        static final Codec<State> CODEC = StringRepresentable.fromEnum(State::values);

        @Override
        public String getSerializedName() {
            return this.name().toLowerCase();
        }
    }

    /** A mob of a room, and where it was last seen. */
    static final class TrackedMob {
        static final Codec<TrackedMob> CODEC = RecordCodecBuilder.create(instance -> instance.group(
                UUIDUtil.CODEC.fieldOf("id").forGetter(mob -> mob.id),
                BlockPos.CODEC.fieldOf("pos").forGetter(mob -> mob.pos)
        ).apply(instance, TrackedMob::new));

        final UUID id;
        BlockPos pos;

        TrackedMob(UUID id, BlockPos pos) {
            this.id = id;
            this.pos = pos;
        }
    }

    static final class Room {
        static final Codec<Room> CODEC = RecordCodecBuilder.create(instance -> instance.group(
                State.CODEC.fieldOf("state").forGetter(room -> room.state == State.WAKING ? State.IDLE : room.state),
                TrackedMob.CODEC.listOf().optionalFieldOf("mobs", List.of()).forGetter(room -> room.mobs)
        ).apply(instance, Room::new));

        State state;
        final List<TrackedMob> mobs;
        int emptyTicks;
        int countdown;
        // while it wakes: how many of its mobs will come, for the players there now
        int coming;

        Room(State state, List<TrackedMob> mobs) {
            this.state = state;
            this.mobs = new ArrayList<>(mobs);
        }

        Room() {
            this(State.IDLE, List.of());
        }
    }

    public static final Codec<Dungeon> CODEC = RecordCodecBuilder.create(instance -> instance.group(
            Codec.STRING.fieldOf("plan").forGetter(dungeon -> dungeon.plan),
            BlockPos.CODEC.fieldOf("anchor").forGetter(dungeon -> dungeon.anchor),
            Rotation.CODEC.fieldOf("rotation").forGetter(dungeon -> dungeon.rotation),
            Room.CODEC.listOf().fieldOf("rooms").forGetter(dungeon -> dungeon.rooms),
            UUIDUtil.CODEC.listOf().optionalFieldOf("stale", List.of()).forGetter(dungeon -> List.copyOf(dungeon.stale))
    ).apply(instance, Dungeon::new));

    /** The name of its plan, see {@link Dungeons#plan}. */
    final String plan;
    /** Where the anchor of its plan is in the world, and how the plan is turned. */
    final BlockPos anchor;
    final Rotation rotation;
    final List<Room> rooms;
    // mobs of rooms got back to their start while not loaded: they go away as soon as they are
    private final Set<UUID> stale;

    private int ticks;
    // the doors (2 per room: its entrance, then its exit, see door) as they are in the world (null: not known, put as
    // they should be at once), the way each one goes and how many of its rows are done
    private Boolean[] shown = new Boolean[0];
    private boolean[] target = new boolean[0];
    private int[] progress = new int[0];

    private Dungeon(String plan, BlockPos anchor, Rotation rotation, List<Room> rooms, List<UUID> stale) {
        this.plan = plan;
        this.anchor = anchor;
        this.rotation = rotation;
        this.rooms = new ArrayList<>(rooms);
        this.stale = new HashSet<>(stale);
    }

    static Dungeon create(String plan, BlockPos anchor, Rotation rotation, int rooms) {
        List<Room> list = new ArrayList<>();
        for (int i = 0; i < rooms; i++) {
            list.add(new Room());
        }
        return new Dungeon(plan, anchor, rotation, list, List.of());
    }

    // --- where things are ---------------------------------------------------------------------------------------------

    BlockPos toWorld(DungeonPlan plan, BlockPos local) {
        return this.anchor.offset(local.subtract(plan.anchor()).rotate(this.rotation));
    }

    BlockPos toLocal(DungeonPlan plan, BlockPos world) {
        Rotation back = switch (this.rotation) {
            case CLOCKWISE_90 -> Rotation.COUNTERCLOCKWISE_90;
            case COUNTERCLOCKWISE_90 -> Rotation.CLOCKWISE_90;
            default -> this.rotation;
        };
        return plan.anchor().offset(world.subtract(this.anchor).rotate(back));
    }

    BoundingBox worldBounds(DungeonPlan plan) {
        BoundingBox bounds = plan.bounds();
        return BoundingBox.fromCorners(this.toWorld(plan, new BlockPos(bounds.minX(), bounds.minY(), bounds.minZ())),
                this.toWorld(plan, new BlockPos(bounds.maxX(), bounds.maxY(), bounds.maxZ())));
    }

    BlockPos entry(DungeonPlan plan, int room) {
        return this.toWorld(plan, plan.rooms().get(room).entry());
    }

    /** Where a mob of the plan comes out (feet): the middle of its block, moved by its offset turned as the plan is. */
    Vec3 feet(DungeonPlan plan, DungeonPlan.Mob mob) {
        Vec3 middle = Vec3.atBottomCenterOf(this.toWorld(plan, mob.pos()));
        double dx = mob.offset().x, dz = mob.offset().z;
        // as BlockPos#rotate turns the blocks around the anchor
        return switch (this.rotation) {
            case CLOCKWISE_90 -> middle.add(-dz, 0, dx);
            case CLOCKWISE_180 -> middle.add(-dx, 0, -dz);
            case COUNTERCLOCKWISE_90 -> middle.add(dz, 0, -dx);
            case NONE -> middle.add(dx, 0, dz);
        };
    }

    /** Where the players who died in it come back (feet), see {@link DungeonPlan#respawn}. */
    BlockPos respawn(DungeonPlan plan) {
        return this.toWorld(plan, plan.respawn());
    }

    /** The cells of a door: 2 per room, door 2k the entrance of room k, door 2k + 1 its exit. */
    private static List<BlockPos> door(DungeonPlan plan, int door) {
        DungeonPlan.Room room = plan.rooms().get(door / 2);
        return door % 2 == 0 ? room.entrance() : room.exit();
    }

    private static boolean isEntrance(int door) {
        return door % 2 == 0;
    }

    /** Whether this place is in one of its doors. */
    boolean isInDoor(DungeonPlan plan, BlockPos pos) {
        if (!this.worldBounds(plan).isInside(pos)) {
            return false;
        }
        BlockPos local = this.toLocal(plan, pos);
        return plan.rooms().stream().anyMatch(room -> room.entrance().contains(local) || room.exit().contains(local));
    }

    /** The entrance of a room is open while it waits for players, its exit once its mobs are dead. */
    boolean isDoorOpen(int door) {
        State state = this.rooms.get(door / 2).state;
        return isEntrance(door) ? state == State.IDLE || state == State.WAKING : state == State.CLEARED;
    }

    /** Whether the player is in one of the cells, e.g. of a door. */
    private boolean isIn(DungeonPlan plan, List<BlockPos> cells, ServerPlayer player) {
        for (BlockPos cell : cells) {
            if (new AABB(this.toWorld(plan, cell)).intersects(player.getBoundingBox())) {
                return true;
            }
        }
        return false;
    }

    // --- every tick ---------------------------------------------------------------------------------------------------

    /** Returns whether something to save changed. */
    boolean tick(ServerLevel level, DungeonPlan plan) {
        boolean changed = false;
        if (this.rooms.size() != plan.rooms().size()) {
            // its plan changed (the castle made again): the rooms of the new plan, from their start
            this.rooms.forEach(room -> this.discardMobs(level, room));
            this.rooms.clear();
            plan.rooms().forEach(room -> this.rooms.add(new Room()));
            changed = true;
        }
        int doors = 2 * this.rooms.size();
        if (this.shown.length != doors) {
            this.shown = new Boolean[doors];
            this.target = new boolean[doors];
            this.progress = new int[doors];
        }
        if (this.ticks++ % INTERVAL == 0) {
            changed |= this.update(level, plan);
        }
        for (int i = 0; i < this.rooms.size(); i++) {
            if (this.rooms.get(i).state == State.WAKING) {
                this.stirSpawns(level, plan, i);
            }
        }
        this.moveDoors(level, plan);
        return changed;
    }

    private boolean update(ServerLevel level, DungeonPlan plan) {
        boolean changed = false;
        if (!this.stale.isEmpty()) {
            changed = this.stale.removeIf(id -> {
                Entity entity = level.getEntity(id);
                if (entity != null) {
                    entity.discard();
                }
                return entity != null;
            });
        }

        // who is where: in each room, or between them (the sas, the doorways, the inside of the pineapple...)
        List<List<ServerPlayer>> present = new ArrayList<>();
        plan.rooms().forEach(room -> present.add(new ArrayList<>()));
        List<ServerPlayer> between = new ArrayList<>();
        BoundingBox bounds = this.worldBounds(plan);
        for (ServerPlayer player : level.players()) {
            if (!Fights.canFight(player) || !bounds.isInside(player.blockPosition())) {
                continue;
            }
            BlockPos local = this.toLocal(plan, player.blockPosition());
            boolean inRoom = false;
            for (int i = 0; i < plan.rooms().size() && !inRoom; i++) {
                if (plan.rooms().get(i).contains(local)) {
                    present.get(i).add(player);
                    inRoom = true;
                }
            }
            if (!inRoom) {
                between.add(player);
            }
        }

        for (int i = 0; i < this.rooms.size(); i++) {
            Room room = this.rooms.get(i);
            List<ServerPlayer> players = present.get(i);
            switch (room.state) {
                case IDLE -> {
                    if (!players.isEmpty()) {
                        room.state = State.WAKING;
                        room.countdown = COUNTDOWN_TICKS;
                        this.countDown(level, plan, i, present, between);
                    }
                }
                case WAKING -> {
                    if (players.isEmpty()) {
                        // they all went back out
                        room.state = State.IDLE;
                    } else if ((room.countdown -= INTERVAL) <= 0) {
                        this.start(level, plan, i, players);
                        changed = true;
                    } else {
                        this.countDown(level, plan, i, present, between);
                    }
                }
                case FIGHTING -> {
                    changed |= room.mobs.removeIf(mob -> this.isGone(level, mob));
                    if (room.mobs.isEmpty()) {
                        this.clear(plan, i, players);
                        changed = true;
                    } else if (players.isEmpty()) {
                        room.emptyTicks += INTERVAL;
                        if (room.emptyTicks >= ROOM_RESET_TICKS) {
                            this.reset(level, room);
                            changed = true;
                        }
                    } else {
                        // the players in it fight its mobs, also those who came in late
                        room.emptyTicks = 0;
                        for (TrackedMob tracked : room.mobs) {
                            if (level.getEntity(tracked.id) instanceof DofusMobEntity mob) {
                                players.forEach(player -> Fights.engage(mob, player));
                            }
                        }
                    }
                }
                case CLEARED -> {
                    // all its players went out by its exit (or died): it waits for the next group
                    List<BlockPos> exit = plan.rooms().get(i).exit();
                    if (players.isEmpty() && between.stream().noneMatch(player -> this.isIn(plan, exit, player))) {
                        room.state = State.IDLE;
                        changed = true;
                    }
                }
            }
        }
        return changed;
    }

    /** Whether the mob is dead or gone; where it is otherwise. */
    private boolean isGone(ServerLevel level, TrackedMob tracked) {
        Entity entity = level.getEntity(tracked.id);
        if (entity != null) {
            tracked.pos = entity.blockPosition();
            return !entity.isAlive();
        }
        // not in the world while its chunk is, with its entities: dead or taken away (not just after the dungeon was
        // loaded, its mob maybe in a chunk loaded a little later than the one it was last seen in)
        return this.ticks > LOAD_TICKS && level.areEntitiesLoaded(ChunkPos.pack(tracked.pos));
    }

    // --- the rooms ----------------------------------------------------------------------------------------------------

    /**
     * The room closes soon: every second, the players in it and those coming to it (in the room before, done, or
     * between rooms close to its entrance) are told when, with a beat of drum at its entrance; the ground stirs in its
     * doorway all along.
     */
    private void countDown(ServerLevel level, DungeonPlan plan, int index, List<List<ServerPlayer>> present,
                           List<ServerPlayer> between) {
        Room room = this.rooms.get(index);
        room.coming = plan.rooms().get(index).mobCount(this.fighters(level, plan, index, present.get(index)).size());
        List<BlockPos> entrance = plan.rooms().get(index).entrance();
        int bottom = entrance.stream().mapToInt(BlockPos::getY).min().orElse(0);
        BlockParticleOption ground = ground(plan);
        double size = size(plan);
        for (BlockPos cell : entrance) {
            if (cell.getY() == bottom) {
                BlockPos pos = this.toWorld(plan, cell);
                ParticleScale.send(level, (float) size, ground, pos.getX() + 0.5, pos.getY() + 0.1 * size, pos.getZ() + 0.5, 3,
                        0.3 * size, 0.05 * size, 0.3 * size, 0.05);
            }
        }
        if (room.countdown % 20 != 0 || entrance.isEmpty()) {
            return;
        }
        int seconds = room.countdown / 20;
        BlockPos door = this.toWorld(plan, entrance.get(entrance.size() / 2));
        Set<ServerPlayer> told = new LinkedHashSet<>(present.get(index));
        if (index > 0 && this.rooms.get(index - 1).state == State.CLEARED) {
            told.addAll(present.get(index - 1));
        }
        for (ServerPlayer player : between) {
            if (player.position().distanceTo(Vec3.atCenterOf(door)) <= CALL_DISTANCE) {
                told.add(player);
            }
        }
        Component message = Component.translatable("dungeon.dofuscraft.room_closing", index + 1, this.rooms.size(),
                Component.translatable(plan.rooms().get(index).name()), seconds);
        told.forEach(player -> player.sendOverlayMessage(message));
        level.playSound(null, door, SoundEvents.NOTE_BLOCK_BASEDRUM.value(), SoundSource.BLOCKS, 2.0F,
                seconds == 1 ? 0.8F : 0.6F);
    }

    /**
     * While the room wakes, the ground stirs where its mobs will come out (as many as for the players there now): a
     * ring of dust turning around each spot, bits of ground jumping in it, higher and higher as the room is about to
     * close.
     */
    private void stirSpawns(ServerLevel level, DungeonPlan plan, int index) {
        Room room = this.rooms.get(index);
        List<DungeonPlan.Mob> mobs = plan.rooms().get(index).mobs();
        // from 0 as it wakes to 1 as it closes
        float closing = 1.0F - (float) room.countdown / COUNTDOWN_TICKS;
        boolean ring = this.ticks % SPAWN_RING_TICKS == 0;
        BlockParticleOption ground = ground(plan);
        double size = size(plan);
        DustParticleOptions dust = new DustParticleOptions(plan.dust(), 1.0F);
        for (DungeonPlan.Mob mob : mobs.subList(0, Math.min(room.coming, mobs.size()))) {
            Vec3 feet = this.feet(plan, mob);
            ParticleScale.send(level, (float) size, ground, feet.x, feet.y + 0.05 * size, feet.z, 1 + Math.round(closing * 3),
                    0.3 * size, 0.02 * size, 0.3 * size, 0.04 + closing * 0.12);
            if (ring) {
                for (int k = 0; k < SPAWN_RING_POINTS; k++) {
                    double angle = 2 * Math.PI * k / SPAWN_RING_POINTS + this.ticks * 0.04;
                    ParticleScale.send(level, (float) size, dust, feet.x + Math.cos(angle) * SPAWN_RING_RADIUS * size,
                            feet.y + 0.1 * size, feet.z + Math.sin(angle) * SPAWN_RING_RADIUS * size, 1, 0, 0, 0, 0);
                }
            }
        }
    }

    /** The players who will fight in the room as it closes: those in it, and those in its entrance (they go in). */
    private List<ServerPlayer> fighters(ServerLevel level, DungeonPlan plan, int index, List<ServerPlayer> present) {
        List<ServerPlayer> players = new ArrayList<>(present);
        for (ServerPlayer player : level.players()) {
            if (Fights.canFight(player) && !players.contains(player)
                    && this.isIn(plan, plan.rooms().get(index).entrance(), player)) {
                players.add(player);
            }
        }
        return players;
    }

    /**
     * The countdown of the room is over: its mobs come out of the ground, as many as there are players (see
     * {@link DungeonPlan.Room#mobCount}), counting those in its entrance (they go in as it closes), and its entrance
     * closes.
     */
    void start(ServerLevel level, DungeonPlan plan, int index, List<ServerPlayer> present) {
        Room room = this.rooms.get(index);
        DungeonPlan.Room roomPlan = plan.rooms().get(index);
        room.state = State.FIGHTING;
        room.emptyTicks = 0;
        room.mobs.clear();
        List<ServerPlayer> players = this.fighters(level, plan, index, present);
        BlockPos entry = this.entry(plan, index);
        List<DofusMobEntity> spawned = new ArrayList<>();
        for (DungeonPlan.Mob mob : roomPlan.mobs().subList(0, roomPlan.mobCount(players.size()))) {
            EntityType<?> type = BuiltInRegistries.ENTITY_TYPE.getOptional(mob.type()).orElse(null);
            Entity entity = type == null ? null : type.create(level, EntitySpawnReason.TRIGGERED);
            if (entity == null) {
                DofusCraft.LOGGER.warn("Dungeon {}: no mob {}", this.plan, mob.type());
                continue;
            }
            Vec3 feet = this.feet(plan, mob);
            BlockPos pos = BlockPos.containing(feet);
            float yaw = DofusMobEntity.yawTowards(feet, Vec3.atBottomCenterOf(entry));
            entity.snapTo(feet.x, feet.y, feet.z, yaw, 0.0F);
            entity.setYHeadRot(yaw);
            if (entity instanceof Mob spawnedMob) {
                spawnedMob.finalizeSpawn(level, level.getCurrentDifficultyAt(pos), EntitySpawnReason.TRIGGERED, null);
                spawnedMob.setPersistenceRequired();
            }
            if (entity instanceof DofusMobEntity dofusMob) {
                dofusMob.setGrade(roomPlan.grade());
            }
            if (!level.addFreshEntity(entity)) {
                continue;
            }
            room.mobs.add(new TrackedMob(entity.getUUID(), pos));
            if (entity instanceof DofusMobEntity dofusMob) {
                spawned.add(dofusMob);
            }
            // out of the ground
            double size = size(plan);
            ParticleScale.send(level, (float) size, ground(plan), feet.x, feet.y + 0.3 * size, feet.z, 40, 0.4 * size, 0.3 * size,
                    0.4 * size, 0.15);
            level.playSound(null, pos, plan.ground().defaultBlockState().getSoundType().getBreakSound(), SoundSource.HOSTILE,
                    1.2F, 0.6F);
        }
        for (DofusMobEntity mob : spawned) {
            players.forEach(player -> Fights.engage(mob, player));
        }
        spawned.forEach(DofusMobEntity::onFightJoined);
    }

    /** All the mobs of the room are dead: its exit opens (the last one: the dungeon is done). */
    private void clear(DungeonPlan plan, int index, List<ServerPlayer> players) {
        Room room = this.rooms.get(index);
        room.state = State.CLEARED;
        room.mobs.clear();
        if (index < this.rooms.size() - 1) {
            return;
        }
        Component message = Component.translatable("dungeon.dofuscraft.cleared", Component.translatable(plan.name()));
        for (ServerPlayer player : players) {
            player.sendOverlayMessage(message);
            player.level().playSound(null, player.blockPosition(), SoundEvents.UI_TOAST_CHALLENGE_COMPLETE,
                    SoundSource.PLAYERS, 1.0F, 1.0F);
        }
    }

    /** The room gets back to its start: its mobs go away. */
    void reset(ServerLevel level, Room room) {
        this.discardMobs(level, room);
        room.state = State.IDLE;
        room.emptyTicks = 0;
    }

    /** All its rooms get back to their start (a command). */
    void resetAll(ServerLevel level) {
        this.rooms.forEach(room -> this.reset(level, room));
    }

    void discardMobs(ServerLevel level, Room room) {
        for (TrackedMob tracked : room.mobs) {
            Entity entity = level.getEntity(tracked.id);
            if (entity != null) {
                entity.discard();
            } else {
                this.stale.add(tracked.id);
            }
        }
        room.mobs.clear();
    }

    // --- the doors ----------------------------------------------------------------------------------------------------

    /** The doors go the way they should, a row of blocks at a time (at once when not known, e.g. once loaded). */
    private void moveDoors(ServerLevel level, DungeonPlan plan) {
        for (int door = 0; door < this.shown.length; door++) {
            boolean open = this.isDoorOpen(door);
            if (this.shown[door] == null) {
                if (this.setDoor(level, plan, door, open)) {
                    this.shown[door] = open;
                }
                continue;
            }
            if (this.shown[door] == open && this.progress[door] == 0) {
                continue;
            }
            if (this.target[door] != open) {
                // to go the other way (also when turned back halfway): all its rows, from the first one
                this.target[door] = open;
                this.progress[door] = 0;
                this.shown[door] = !open;
            }
            if (this.ticks % DOOR_ROW_TICKS != 0) {
                continue;
            }
            // closing from the bottom, opening from the top
            List<Integer> rows = new ArrayList<>(this.rows(plan, door));
            if (open) {
                rows = rows.reversed();
            }
            if (!this.setRow(level, plan, door, rows.get(this.progress[door]), open, true)) {
                continue;
            }
            if (++this.progress[door] >= rows.size()) {
                this.shown[door] = open;
                this.progress[door] = 0;
            }
        }
    }

    private TreeSet<Integer> rows(DungeonPlan plan, int door) {
        TreeSet<Integer> rows = new TreeSet<>();
        door(plan, door).forEach(cell -> rows.add(cell.getY()));
        return rows;
    }

    /** Puts the door as it should be at once, without a sound. Returns false if it is not loaded or not free yet. */
    boolean setDoor(ServerLevel level, DungeonPlan plan, int door, boolean open) {
        for (BlockPos cell : door(plan, door)) {
            if (!level.isLoaded(this.toWorld(plan, cell))) {
                return false;
            }
        }
        boolean done = true;
        for (int y : this.rows(plan, door)) {
            done &= this.setRow(level, plan, door, y, open, false);
        }
        return done;
    }

    /**
     * Closes or opens a row of the door. Returns false if it is not loaded, or for an exit closing on a player (it
     * waits for the way to be free).
     */
    private boolean setRow(ServerLevel level, DungeonPlan plan, int door, int y, boolean open, boolean effects) {
        List<BlockPos> cells = new ArrayList<>();
        for (BlockPos cell : door(plan, door)) {
            if (cell.getY() == y) {
                BlockPos pos = this.toWorld(plan, cell);
                if (!level.isLoaded(pos)) {
                    return false;
                }
                cells.add(pos);
            }
        }
        if (!open && !isEntrance(door)) {
            for (BlockPos pos : cells) {
                if (!level.getEntitiesOfClass(ServerPlayer.class, new AABB(pos)).isEmpty()) {
                    return false;
                }
            }
        }
        BlockState seal = plan.seal().defaultBlockState();
        BlockPos entry = this.entry(plan, door / 2);
        for (BlockPos pos : cells) {
            BlockState state = level.getBlockState(pos);
            if (open) {
                if (state.is(plan.seal())) {
                    if (effects && plan.miniature()) {
                        // tiny crumbs, where vanilla breaks a block in bits bigger than a tiny player
                        crumble(level, plan, new BlockParticleOption(ParticleTypes.BLOCK, state), pos);
                        level.playSound(null, pos, state.getSoundType().getBreakSound(), SoundSource.BLOCKS, 1.0F, 0.8F);
                    } else if (effects) {
                        level.levelEvent(null, LevelEvent.PARTICLES_AND_SOUND_DESTROY_BLOCK, pos, Block.getId(state));
                    }
                    level.setBlock(pos, Blocks.AIR.defaultBlockState(), Block.UPDATE_ALL);
                }
            } else if (!state.is(plan.seal()) && (state.isAir() || state.canBeReplaced())) {
                // the players in an entrance closing go into its room
                for (ServerPlayer player : level.getEntitiesOfClass(ServerPlayer.class, new AABB(pos))) {
                    player.teleportTo(entry.getX() + 0.5, entry.getY(), entry.getZ() + 0.5);
                }
                // the bars of some joined to each other and to the wall
                level.setBlock(pos, Block.updateFromNeighbourShapes(seal, level, pos), Block.UPDATE_ALL);
                if (effects) {
                    crumble(level, plan, ground(plan), pos);
                }
            }
        }
        if (effects && !cells.isEmpty() && !open) {
            level.playSound(null, cells.get(cells.size() / 2), seal.getSoundType().getPlaceSound(), SoundSource.BLOCKS, 1.0F, 0.6F);
        }
        return true;
    }

    /** Bits flying all over a block of a door: more of them, an eighth as big, in a dungeon of tiny ones. */
    private static void crumble(ServerLevel level, DungeonPlan plan, BlockParticleOption bits, BlockPos pos) {
        ParticleScale.send(level, (float) size(plan), bits, pos.getX() + 0.5, pos.getY() + 0.5, pos.getZ() + 0.5,
                plan.miniature() ? 60 : 10, 0.35, 0.35, 0.35, 0.05);
    }

    /**
     * How big the effects around the mobs are, their particles too (see ParticleScale): those of a dungeon of tiny ones
     * are an eighth as big as they are.
     */
    private static double size(DungeonPlan plan) {
        return plan.miniature() ? Miniature.SCALE : 1.0;
    }

    /** Bits of the ground of the dungeon flying. */
    private static BlockParticleOption ground(DungeonPlan plan) {
        return new BlockParticleOption(ParticleTypes.BLOCK, plan.ground().defaultBlockState());
    }

    /** All its doors open at once, its mobs gone: before it is forgotten. */
    void remove(ServerLevel level, DungeonPlan plan) {
        this.rooms.forEach(room -> this.discardMobs(level, room));
        for (int door = 0; door < 2 * plan.rooms().size(); door++) {
            this.setDoor(level, plan, door, true);
        }
    }
}
