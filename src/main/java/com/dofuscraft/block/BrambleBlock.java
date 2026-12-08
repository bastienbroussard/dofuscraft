package com.dofuscraft.block;

import com.dofuscraft.entity.DofusMobEntity;
import com.dofuscraft.fight.Fights;
import com.dofuscraft.spell.Spell;
import com.dofuscraft.spell.SpellDamage;
import net.minecraft.core.BlockPos;
import net.minecraft.core.particles.BlockParticleOption;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.util.RandomSource;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntitySelector;
import net.minecraft.world.entity.InsideBlockEffectApplier;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.BlockGetter;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.StateDefinition;
import net.minecraft.world.level.block.state.properties.IntegerProperty;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;
import net.minecraft.world.phys.shapes.CollisionContext;
import net.minecraft.world.phys.shapes.VoxelShape;
import org.jetbrains.annotations.Nullable;

import java.util.HashMap;
import java.util.HashSet;
import java.util.Map;
import java.util.Set;
import java.util.UUID;
import java.util.WeakHashMap;
import java.util.function.Consumer;

/**
 * The brambles of the Tournesol Affamé (see FamishedSunflowerEntity), not in Dofus. Sown by its spells, they sprout out
 * of the ground first (stage 0, harmless: the warning), burst out a moment later (stage 1), hitting with the spell the
 * players standing there, and stay a few seconds, their thorns hurting and holding back the players walking into them;
 * then they wither (stage 2) and are gone. They hurt only the players, and the mobs walk around them (a damaging block
 * to their paths, see DofusBlockRegistry). Who sowed them with which spell is kept here while they stand: they hit with
 * the characteristics of the boss, and wither as it dies; without it (placed by hand, the server restarted) they hurt
 * nobody. Textures: tools/textures/block_textures.py.
 */
public class BrambleBlock extends Block {
    public static final IntegerProperty STAGE = IntegerProperty.create("stage", 0, 2);
    public static final int SPROUT = 0;
    public static final int GROWN = 1;
    public static final int WITHERED = 2;
    private static final VoxelShape SPROUT_SHAPE = Block.column(12, 0, 6);
    private static final VoxelShape GROWN_SHAPE = Block.column(14, 0, 15);
    private static final VoxelShape WITHERED_SHAPE = Block.column(14, 0, 10);
    // without a sowing: the time a sprout takes to burst and a bramble stays grown
    private static final int DEFAULT_SPROUT_TICKS = 15;
    private static final int DEFAULT_GROWN_TICKS = 60;
    // the time a withered bramble takes to be gone
    private static final int WITHERED_TICKS = 10;
    // a player is pricked by the thorns at most this often, whichever brambles they walk into
    private static final int THORNS_GAP_TICKS = 20;
    // the players walking in them, as slowed down as in a berry bush
    private static final Vec3 HELD_BACK = new Vec3(0.7, 0.75, 0.7);

    // the brambles standing in each level, with their sowing and when they change next
    private static final Map<ServerLevel, Map<BlockPos, Standing>> STANDING = new WeakHashMap<>();
    // when each player was last pricked by thorns, in game time
    private static final Map<UUID, Long> PRICKED = new HashMap<>();

    public BrambleBlock(Properties settings) {
        super(settings);
        this.registerDefaultState(this.stateDefinition.any().setValue(STAGE, SPROUT));
    }

    /**
     * A spell of brambles: who cast it, the spell they burst with and the one of their thorns, how long they stay
     * grown, and what more their burst does to a player it hits (e.g. throws them back). Each player is hit once by it,
     * whichever of its brambles burst on them.
     */
    public static final class Sowing {
        private final LivingEntity caster;
        private final Spell spell;
        private final Spell thorns;
        private final int grownTicks;
        private final Set<UUID> struck = new HashSet<>();
        @Nullable
        private Consumer<Player> onBurst;
        private long lastSound = -1;

        public Sowing(LivingEntity caster, Spell spell, Spell thorns, int grownTicks) {
            this.caster = caster;
            this.spell = spell;
            this.thorns = thorns;
            this.grownTicks = grownTicks;
        }

        public Sowing onBurst(Consumer<Player> onBurst) {
            this.onBurst = onBurst;
            return this;
        }

        /**
         * Hits this player with its spell now, unless it did already: as one of its brambles bursts on them, or at the
         * feet of the caster, where they don't grow.
         */
        public void strike(ServerLevel level, Player player) {
            if (this.isActive() && canHurt(player) && this.struck.add(player.getUUID())) {
                PRICKED.put(player.getUUID(), level.getGameTime());
                hit(level, this, player, this.spell);
                if (this.onBurst != null) {
                    this.onBurst.accept(player);
                }
            }
        }

        private boolean isActive() {
            return this.caster.isAlive() && !this.caster.isRemoved();
        }
    }

    private static final class Standing {
        @Nullable
        private final Sowing sowing;
        private long nextChange;

        private Standing(@Nullable Sowing sowing, long nextChange) {
            this.sowing = sowing;
            this.nextChange = nextChange;
        }
    }

    // --- sowing them ----------------------------------------------------------------------------------------------

    /**
     * Sows a bramble on the ground at this column, a block or two above or below {@code y} (the feet of whom it is
     * cast at): it bursts {@code sproutTicks} from now. Not where there is no ground to grow on, in water, or where an
     * ally of the caster stands (the brambles spare the mobs). Returns where it sprouts, or null.
     */
    @Nullable
    public BlockPos sow(ServerLevel level, double x, double y, double z, Sowing sowing, int sproutTicks) {
        BlockPos pos = groundAt(level, x, y, z);
        if (pos == null || !level.getEntitiesOfClass(DofusMobEntity.class, new AABB(pos), LivingEntity::isAlive).isEmpty()) {
            return null;
        }
        BlockState old = level.getBlockState(pos);
        if (old.is(this) && old.getValue(STAGE) == GROWN) {
            // already grown there: it stays grown longer, its thorns now the ones of this spell
            standing(level).put(pos.immutable(), new Standing(sowing, level.getGameTime() + sowing.grownTicks));
            return pos;
        }
        standing(level).put(pos.immutable(), new Standing(sowing, level.getGameTime() + sproutTicks));
        level.setBlock(pos, this.defaultBlockState(), Block.UPDATE_ALL);
        level.scheduleTick(pos, this, sproutTicks);
        if (level.getRandom().nextInt(3) == 0) {
            level.playSound(null, pos, SoundEvents.ROOTED_DIRT_PLACE, SoundSource.HOSTILE, 0.5f, 0.8f + level.getRandom().nextFloat() * 0.3f);
        }
        level.sendParticles(new BlockParticleOption(ParticleTypes.BLOCK, Blocks.ROOTED_DIRT.defaultBlockState()),
                pos.getX() + 0.5, pos.getY() + 0.1, pos.getZ() + 0.5, 3, 0.25, 0.02, 0.25, 0.02);
        return pos;
    }

    /** Where a bramble can grow at this column around {@code y}: free (or with grass) above solid ground; null if nowhere. */
    @Nullable
    public BlockPos groundAt(Level level, double x, double y, double z) {
        BlockPos.MutableBlockPos pos = BlockPos.containing(x, y + 0.5, z).mutable().move(0, 1, 0);
        for (int dy = 1; dy >= -2; dy--, pos.move(0, -1, 0)) {
            BlockState state = level.getBlockState(pos);
            boolean free = state.isAir() || state.is(this) || state.canBeReplaced() && state.getFluidState().isEmpty();
            BlockState below = level.getBlockState(pos.below());
            if (free && !below.is(this) && below.getFluidState().isEmpty() && !below.getCollisionShape(level, pos.below()).isEmpty()) {
                return pos.immutable();
            }
        }
        return null;
    }

    /** The brambles of this caster wither at once: they are gone a moment later (as it dies). */
    public static void witherAll(ServerLevel level, LivingEntity caster) {
        long now = level.getGameTime();
        for (Map.Entry<BlockPos, Standing> entry : standing(level).entrySet()) {
            Standing standing = entry.getValue();
            BlockState state = level.getBlockState(entry.getKey());
            if (standing.sowing != null && standing.sowing.caster == caster && state.getBlock() instanceof BrambleBlock block
                    && state.getValue(STAGE) != WITHERED) {
                level.setBlock(entry.getKey(), state.setValue(STAGE, WITHERED), Block.UPDATE_CLIENTS);
                standing.nextChange = now + WITHERED_TICKS;
                level.scheduleTick(entry.getKey(), block, WITHERED_TICKS);
            }
        }
    }

    private static Map<BlockPos, Standing> standing(ServerLevel level) {
        return STANDING.computeIfAbsent(level, world -> new HashMap<>());
    }

    // --- growing and withering ------------------------------------------------------------------------------------

    @Override
    protected void onPlace(BlockState state, Level level, BlockPos pos, BlockState oldState, boolean movedByPiston) {
        // placed by hand (not sown): it grows and withers on its own
        if (!oldState.is(this) && level instanceof ServerLevel world && !standing(world).containsKey(pos)) {
            level.scheduleTick(pos, this, DEFAULT_SPROUT_TICKS);
        }
    }

    @Override
    protected void tick(BlockState state, ServerLevel level, BlockPos pos, RandomSource random) {
        Standing standing = standing(level).get(pos);
        long now = level.getGameTime();
        if (standing != null && now < standing.nextChange) {
            // sown again since, or its caster died: not its time yet
            level.scheduleTick(pos, this, (int) (standing.nextChange - now));
            return;
        }
        Sowing sowing = standing != null ? standing.sowing : null;
        int stage = state.getValue(STAGE);
        if (stage == SPROUT) {
            level.setBlock(pos, state.setValue(STAGE, GROWN), Block.UPDATE_CLIENTS);
            this.burst(level, pos, sowing);
            this.changeLater(level, pos, standing, sowing != null ? sowing.grownTicks : DEFAULT_GROWN_TICKS);
        } else if (stage == GROWN) {
            level.setBlock(pos, state.setValue(STAGE, WITHERED), Block.UPDATE_CLIENTS);
            if (random.nextInt(3) == 0) {
                level.playSound(null, pos, SoundEvents.SWEET_BERRY_BUSH_BREAK, SoundSource.HOSTILE, 0.4f, 0.7f);
            }
            this.changeLater(level, pos, standing, WITHERED_TICKS);
        } else {
            level.sendParticles(new BlockParticleOption(ParticleTypes.BLOCK, state), pos.getX() + 0.5, pos.getY() + 0.3, pos.getZ() + 0.5,
                    4, 0.25, 0.2, 0.25, 0.02);
            level.removeBlock(pos, false);
        }
    }

    private void changeLater(ServerLevel level, BlockPos pos, @Nullable Standing standing, int ticks) {
        if (standing != null) {
            standing.nextChange = level.getGameTime() + ticks;
        }
        level.scheduleTick(pos, this, ticks);
    }

    /** It bursts out of the ground: the players standing there are hit by its spell, once each. */
    private void burst(ServerLevel level, BlockPos pos, @Nullable Sowing sowing) {
        level.sendParticles(new BlockParticleOption(ParticleTypes.BLOCK, this.defaultBlockState().setValue(STAGE, GROWN)),
                pos.getX() + 0.5, pos.getY() + 0.5, pos.getZ() + 0.5, 8, 0.25, 0.4, 0.25, 0.1);
        level.sendParticles(new BlockParticleOption(ParticleTypes.BLOCK, Blocks.ROOTED_DIRT.defaultBlockState()),
                pos.getX() + 0.5, pos.getY() + 0.1, pos.getZ() + 0.5, 5, 0.3, 0.05, 0.3, 0.1);
        if (sowing == null) {
            return;
        }
        long now = level.getGameTime();
        if (sowing.lastSound != now) {
            // one sound a tick for all the brambles of a spell bursting together
            sowing.lastSound = now;
            level.playSound(null, pos, SoundEvents.SWEET_BERRY_BUSH_PLACE, SoundSource.HOSTILE, 1f, 0.6f + level.getRandom().nextFloat() * 0.2f);
            level.playSound(null, pos, SoundEvents.MANGROVE_ROOTS_BREAK, SoundSource.HOSTILE, 0.7f, 0.8f);
        }
        for (Player player : level.getEntitiesOfClass(Player.class, new AABB(pos), BrambleBlock::canHurt)) {
            sowing.strike(level, player);
        }
    }

    @Override
    protected void entityInside(BlockState state, Level level, BlockPos pos, Entity entity, InsideBlockEffectApplier effectApplier,
                                boolean isPrecise) {
        if (state.getValue(STAGE) != GROWN || !(entity instanceof Player player) || !canHurt(player)) {
            return;
        }
        entity.makeStuckInBlock(state, HELD_BACK);
        if (level instanceof ServerLevel world) {
            Standing standing = standing(world).get(pos);
            long now = world.getGameTime();
            Long pricked = PRICKED.get(player.getUUID());
            if (standing == null || standing.sowing == null || !standing.sowing.isActive()
                    || pricked != null && now - pricked < THORNS_GAP_TICKS) {
                return;
            }
            PRICKED.put(player.getUUID(), now);
            hit(world, standing.sowing, player, standing.sowing.thorns);
            world.playSound(null, player.getX(), player.getY(), player.getZ(), SoundEvents.SWEET_BERRY_BUSH_BREAK, SoundSource.HOSTILE, 0.6f, 1.2f);
        }
    }

    private static boolean canHurt(Player player) {
        return player.isAlive() && EntitySelector.NO_CREATIVE_OR_SPECTATOR.test(player);
    }

    /** A hit of the spell, with the characteristics of the caster: the player gets into its fight. */
    private static void hit(ServerLevel level, Sowing sowing, Player player, Spell spell) {
        SpellDamage.cast(sowing.caster, player, spell, level.damageSources().mobAttack(sowing.caster));
        if (sowing.caster instanceof DofusMobEntity mob && player instanceof ServerPlayer serverPlayer) {
            Fights.engage(mob, serverPlayer);
        }
    }

    @Override
    protected void affectNeighborsAfterRemoval(BlockState state, ServerLevel level, BlockPos pos, boolean movedByPiston) {
        standing(level).remove(pos);
    }

    // --- its shape ------------------------------------------------------------------------------------------------

    @Override
    protected VoxelShape getShape(BlockState state, BlockGetter level, BlockPos pos, CollisionContext context) {
        return switch (state.getValue(STAGE)) {
            case SPROUT -> SPROUT_SHAPE;
            case GROWN -> GROWN_SHAPE;
            default -> WITHERED_SHAPE;
        };
    }

    @Override
    protected void createBlockStateDefinition(StateDefinition.Builder<Block, BlockState> builder) {
        builder.add(STAGE);
    }
}
