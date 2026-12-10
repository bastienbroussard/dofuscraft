package com.dofuscraft.entity.ai.navigation;

import com.dofuscraft.spell.RogueSpells;
import net.minecraft.core.Direction;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.ai.navigation.GroundPathNavigation;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.pathfinder.Path;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;
import net.minecraft.world.phys.shapes.Shapes;
import org.jetbrains.annotations.Nullable;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.PriorityQueue;

/**
 * How a tiny mob finds its way (the insects of the Cache de Kankreblath, an eighth of a block, see Miniature): the
 * paths of vanilla go from block to block, a whole block being an obstacle or a floor, when a tiny mob walks between
 * the small objects of a block (pixel-shaped blocks), under a table or along a book. This one searches a grid of
 * pixels by A*, each spot tested against the real collision shapes: where the mob stands there, whether it fits, how
 * high it steps up or jumps (the scale of a block) and how far it drops (three times that). The path found is
 * straightened where it can walk in a line, then followed waypoint by waypoint through its move control (see
 * FineMoveControl). It goes round the walls of fire of the Rogues (RogueSpells#isBarred), through them only if the way
 * round is too long or if there is none. The behaviors of the mobs use it like any navigation: moveTo, isDone, stop.
 */
public class FinePathNavigation extends GroundPathNavigation {
    // the most spots it tests for a path, beyond which it goes to the closest one it found
    private static final int MAX_NODES = 4000;
    // ticks between two checks that it moves along its path, and the share of a grid step it must have moved by then
    private static final int STUCK_CHECK_TICKS = 30;
    private static final double STUCK_MOVE = 0.5;
    // a step in the fire of a wall is this many times its size longer, so that it goes about fifteen times its size
    // further rather than through one; it keeps this far from it, in grid steps
    private static final double FIRE_STEP = 3;
    private static final double FIRE_MARGIN = 0.75;
    private static final double[][] DIRECTIONS = {{1, 0}, {-1, 0}, {0, 1}, {0, -1}, {1, 1}, {1, -1}, {-1, 1}, {-1, -1}};

    @Nullable
    private List<Vec3> waypoints;
    private int next;
    @Nullable
    private Vec3 destination;
    private int ticks;
    private int lastCheckTick;
    private Vec3 lastCheckPos = Vec3.ZERO;
    private boolean replanned;

    public FinePathNavigation(Mob mob, Level level) {
        super(mob, level);
    }

    /**
     * A spot to stroll to, up to {@code distance} blocks away in any direction: the navigation then goes as close to it
     * as it can, the random spots of vanilla being whole blocks.
     */
    public static Vec3 randomSpot(Mob mob, double distance) {
        double angle = mob.getRandom().nextDouble() * Math.PI * 2;
        double radius = distance * (0.3 + 0.7 * mob.getRandom().nextDouble());
        return mob.position().add(Math.cos(angle) * radius, 0, Math.sin(angle) * radius);
    }

    /** A spot {@code distance} blocks away from {@code from}, give or take an eighth of a turn. */
    public static Vec3 spotAway(Mob mob, double distance, Vec3 from) {
        Vec3 away = new Vec3(mob.getX() - from.x, 0, mob.getZ() - from.z);
        double angle = (away.lengthSqr() > 1.0E-8 ? Math.atan2(away.z, away.x) : mob.getRandom().nextDouble() * Math.PI * 2)
                + (mob.getRandom().nextDouble() - 0.5) * Math.PI / 2;
        return mob.position().add(Math.cos(angle) * distance, 0, Math.sin(angle) * distance);
    }

    /** The side of a cell of its grid, in blocks: a pixel for an eighth of a block, half a block at its normal size. */
    private double grid() {
        return Math.max(1.0 / 16, 0.5 * this.mob.getScale());
    }

    // how high it gets up: a block at its scale, jumping above its step height
    private double climb() {
        return Math.max(this.mob.maxUpStep(), this.mob.getScale()) + 1.0E-3;
    }

    // how far it lets itself drop
    private double maxDrop() {
        return 3 * this.mob.getScale();
    }

    @Override
    public boolean moveTo(double x, double y, double z, double speedModifier) {
        return this.plan(new Vec3(x, y, z), speedModifier);
    }

    @Override
    public boolean moveTo(double x, double y, double z, int reachRange, double speedModifier) {
        return this.plan(new Vec3(x, y, z), speedModifier);
    }

    @Override
    public boolean moveTo(Entity target, double speedModifier) {
        return this.plan(target.position(), speedModifier);
    }

    @Override
    public boolean moveTo(Entity target, int reachRange, double speedModifier) {
        return this.plan(target.position(), speedModifier);
    }

    /** A path of vanilla given to follow: to where it ends, on its grid. */
    @Override
    public boolean moveTo(@Nullable Path path, double speedModifier) {
        if (path == null || path.getEndNode() == null) {
            this.stop();
            return false;
        }
        return this.plan(Vec3.atBottomCenterOf(path.getTarget()), speedModifier);
    }

    @Override
    public boolean isDone() {
        return this.waypoints == null;
    }

    @Override
    public boolean isInProgress() {
        return this.waypoints != null;
    }

    @Override
    public void stop() {
        this.waypoints = null;
        this.destination = null;
        super.stop();
    }

    @Override
    public void tick() {
        this.ticks++;
        if (this.waypoints == null) {
            return;
        }
        Vec3 position = this.mob.position();
        double reach = Math.max(this.mob.getBbWidth() / 2, this.grid() * 0.75);
        Vec3 waypoint = this.waypoints.get(this.next);
        while (horizontalDistance(position, waypoint) < reach && Math.abs(position.y - waypoint.y) < this.mob.getBbHeight()) {
            if (++this.next >= this.waypoints.size()) {
                this.stop();
                return;
            }
            waypoint = this.waypoints.get(this.next);
        }
        // stuck against something the path didn't know (a mob, a block placed since): a new path once, else it gives up
        if (this.ticks - this.lastCheckTick >= STUCK_CHECK_TICKS) {
            boolean stuck = position.distanceTo(this.lastCheckPos) < this.grid() * STUCK_MOVE;
            this.lastCheckTick = this.ticks;
            this.lastCheckPos = position;
            if (stuck) {
                if (this.replanned || this.destination == null || !this.replan()) {
                    this.stop();
                    return;
                }
                this.replanned = true;
                waypoint = this.waypoints.get(this.next);
            }
        }
        this.mob.getMoveControl().setWantedPosition(waypoint.x, waypoint.y, waypoint.z, this.speedModifier);
    }

    /** A new path to where it goes, e.g. a wall of fire just made on its way. */
    @Override
    public void recomputePath() {
        if (this.waypoints != null && this.destination != null && !this.replan()) {
            this.stop();
        }
    }

    private boolean plan(Vec3 target, double speedModifier) {
        this.speedModifier = speedModifier;
        this.destination = target;
        this.replanned = false;
        if (!this.replan()) {
            this.stop();
            return false;
        }
        return true;
    }

    // a path from where it stands to the destination, or to the closest spot it can get to
    private boolean replan() {
        List<Vec3> found = this.findPath(this.mob.position(), this.destination);
        if (found == null || found.isEmpty()) {
            return false;
        }
        this.waypoints = this.straighten(found);
        this.next = 0;
        this.lastCheckTick = this.ticks;
        this.lastCheckPos = this.mob.position();
        return true;
    }

    // --- the search -----------------------------------------------------------------------------------------------

    private record Node(int i, int j, double y, double cost, double estimate, @Nullable Node parent) {
        double total() {
            return this.cost + this.estimate;
        }
    }

    @Nullable
    private List<Vec3> findPath(Vec3 start, Vec3 target) {
        double grid = this.grid();
        double climb = this.climb();
        double height = this.mob.getBbHeight();
        Map<Long, Double> stands = new HashMap<>();
        Map<Long, Double> bestCost = new HashMap<>();
        PriorityQueue<Node> open = new PriorityQueue<>((a, b) -> Double.compare(a.total(), b.total()));
        Node first = new Node(0, 0, start.y, 0, horizontalDistance(start, target), null);
        open.add(first);
        bestCost.put(key(0, 0, start.y, grid), 0.0);
        Node closest = first;
        int visited = 0;
        while (!open.isEmpty() && visited++ < MAX_NODES) {
            Node node = open.poll();
            Vec3 at = new Vec3(start.x + node.i * grid, node.y, start.z + node.j * grid);
            if (horizontalDistance(at, target) <= grid && Math.abs(at.y - target.y) <= height) {
                return this.pathTo(node, start, grid);
            }
            if (node.estimate < closest.estimate) {
                closest = node;
            }
            for (double[] direction : DIRECTIONS) {
                int i = node.i + (int) direction[0];
                int j = node.j + (int) direction[1];
                double y = this.standAt(stands, start, grid, i, j, node.y);
                if (Double.isNaN(y)) {
                    continue;
                }
                // not cutting a corner: both sides of a diagonal step are free
                if (direction[0] != 0 && direction[1] != 0
                        && (Double.isNaN(this.standAt(stands, start, grid, node.i + (int) direction[0], node.j, node.y))
                        || Double.isNaN(this.standAt(stands, start, grid, node.i, node.j + (int) direction[1], node.y)))) {
                    continue;
                }
                double step = grid * Math.hypot(direction[0], direction[1]);
                // a jump or a drop costs a little more than walking, so that it goes round a small object rather
                double rise = y - node.y;
                double extra = rise > this.mob.maxUpStep() ? grid * 2 : rise < -climb ? grid : 0;
                double cost = node.cost + step + extra;
                long key = key(i, j, y, grid);
                if (cost >= bestCost.getOrDefault(key, Double.MAX_VALUE)) {
                    continue;
                }
                Vec3 spot = new Vec3(start.x + i * grid, y, start.z + j * grid);
                if (this.isBarred(spot)) {
                    cost += FIRE_STEP * this.mob.getScale();
                    if (cost >= bestCost.getOrDefault(key, Double.MAX_VALUE)) {
                        continue;
                    }
                }
                bestCost.put(key, cost);
                open.add(new Node(i, j, y, cost, horizontalDistance(spot, target) + Math.abs(y - target.y), node));
            }
        }
        return closest == first ? null : this.pathTo(closest, start, grid);
    }

    private List<Vec3> pathTo(Node last, Vec3 start, double grid) {
        List<Vec3> path = new ArrayList<>();
        for (Node node = last; node != null && node.parent != null; node = node.parent) {
            path.addFirst(new Vec3(start.x + node.i * grid, node.y, start.z + node.j * grid));
        }
        return path;
    }

    // the spots told apart by their cell and their height, to a sixty-fourth of a block
    private static long key(int i, int j, double y, double grid) {
        long height = Math.round(y * 64);
        return ((long) (i & 0xFFFFF) << 44) | ((long) (j & 0xFFFFF) << 24) | (height & 0xFFFFFF);
    }

    private double standAt(Map<Long, Double> stands, Vec3 start, double grid, int i, int j, double fromY) {
        long key = key(i, j, fromY, grid);
        Double known = stands.get(key);
        if (known == null) {
            known = this.standAt(start.x + i * grid, start.z + j * grid, fromY);
            stands.put(key, known);
        }
        return known;
    }

    /**
     * The height it would stand at on (x, z) coming from a floor at fromY: the top of what is under it there, at most
     * its climb above and its drop below; NaN where it doesn't fit (a wall too high, a ceiling too low) or would fall
     * further.
     */
    private double standAt(double x, double z, double fromY) {
        double half = this.mob.getBbWidth() / 2 - 1.0E-4;
        double height = this.mob.getBbHeight();
        double lift = this.climb();
        AABB lifted = new AABB(x - half, fromY + lift, z - half, x + half, fromY + lift + height, z + half);
        if (!this.level.noCollision(this.mob, lifted)) {
            // no room to jump there: walking only, up its step
            lift = this.mob.maxUpStep() + 1.0E-3;
            lifted = new AABB(x - half, fromY + lift, z - half, x + half, fromY + lift + height, z + half);
            if (!this.level.noCollision(this.mob, lifted)) {
                return Double.NaN;
            }
        }
        double fall = lift + this.maxDrop();
        double moved = Shapes.collide(Direction.Axis.Y, lifted, this.level.getBlockCollisions(this.mob, lifted.expandTowards(0, -fall, 0)), -fall);
        if (moved <= -fall + 1.0E-7) {
            return Double.NaN;
        }
        return fromY + lift + moved;
    }

    // a wall of fire would burn it there, or close to it, or one of its bombs is there
    private boolean isBarred(Vec3 spot) {
        double half = this.mob.getBbWidth() / 2 + this.grid() * FIRE_MARGIN;
        return RogueSpells.isBarred(this.mob, new AABB(spot.x - half, spot.y, spot.z - half, spot.x + half, spot.y + this.mob.getBbHeight(),
                spot.z + half));
    }

    // --- straight lines -------------------------------------------------------------------------------------------

    /** Keeps only the waypoints where it turns: from each one, it goes straight to the furthest it walks to in a line. */
    private List<Vec3> straighten(List<Vec3> path) {
        List<Vec3> straight = new ArrayList<>();
        Vec3 from = this.mob.position();
        int index = 0;
        while (index < path.size()) {
            int furthest = index;
            for (int k = path.size() - 1; k > index; k--) {
                if (this.walksStraight(from, path.get(k))) {
                    furthest = k;
                    break;
                }
            }
            straight.add(path.get(furthest));
            from = path.get(furthest);
            index = furthest + 1;
        }
        return straight;
    }

    // whether it walks from one spot to the other in a line, without jumping nor dropping, out of the walls of fire
    private boolean walksStraight(Vec3 from, Vec3 to) {
        double step = this.grid() / 2;
        double length = horizontalDistance(from, to);
        int samples = Mth.ceil(length / step);
        double y = from.y;
        for (int k = 1; k <= samples; k++) {
            double t = (double) k / samples;
            double next = this.standAt(Mth.lerp(t, from.x, to.x), Mth.lerp(t, from.z, to.z), y);
            if (Double.isNaN(next) || Math.abs(next - y) > this.mob.maxUpStep()
                    || this.isBarred(new Vec3(Mth.lerp(t, from.x, to.x), next, Mth.lerp(t, from.z, to.z)))) {
                return false;
            }
            y = next;
        }
        return Math.abs(y - to.y) <= this.mob.maxUpStep();
    }

    private static double horizontalDistance(Vec3 a, Vec3 b) {
        return Math.hypot(a.x - b.x, a.z - b.z);
    }
}
