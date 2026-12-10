package com.dofuscraft;

import com.dofuscraft.network.SpellGesturePayload;
import com.dofuscraft.particle.ParticleScale;
import com.dofuscraft.particle.ShockwaveParticleEffect;
import com.dofuscraft.spell.ActionPoints;
import com.dofuscraft.spell.BombWalls;
import com.dofuscraft.spell.Spell;
import com.dofuscraft.spell.SpellDamage;
import com.dofuscraft.spell.SpellGesture;
import com.dofuscraft.spell.SpellTooltip;
import net.minecraft.ChatFormatting;
import net.minecraft.core.BlockPos;
import net.minecraft.core.particles.BlockParticleOption;
import net.minecraft.core.particles.DustParticleOptions;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.stats.Stats;
import net.minecraft.util.Mth;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.ItemUseAnimation;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;

import java.util.List;
import java.util.function.Consumer;

/**
 * A hammer of Dofus (Marteau), worn in the slot of the weapon for its bonuses and struck with while held (see
 * WeaponHolding), not from the inventory. Raised while the use key (right click) is held, as long as wanted, and
 * slammed on the ground as it is let go, if it was raised long enough and the player has its action points: like in
 * Dofus, its damage all around where it strikes, on the cell in front of the player (a circle of a cell in Dofus, 10 %
 * less damage a cell away from its middle), one critical roll for all. Once per turn, like in Dofus (its cooldown).
 * The player raises it and slams it with a gesture (SpellGesture#RAISE_HAMMER), the zone it would strike drawn on the
 * ground meanwhile (SpellTelegraph). Its distances are the ones of a player of normal size, times his size
 * (Miniature#scale): an eighth for a tiny one.
 */
public class HammerItem extends DofusEquipmentItem {
    /** Raised at least this long to strike, in ticks: let go sooner, it is lowered without striking. */
    public static final int MIN_RAISE_TICKS = 8;
    /** The middle of the zone it strikes, this far in front of the player, in blocks: the cell next to him. */
    public static final double REACH = 1.5;
    /** The radius of the zone: the cells around the middle one. See zoneRadius for the one of a player. */
    public static final double ZONE_RADIUS = 1.5;
    // what is in the middle cell takes all the damage, the rest 10 % less
    private static final double MIDDLE_RADIUS = 0.75;
    private static final float AWAY_SHARE = 0.9f;
    private static final int MAX_USE_TICKS = 72000;
    // the ground looked for this many cells above and below the feet of the player: blocks at his normal size
    private static final int GROUND_ABOVE = 1;
    private static final int GROUND_BELOW = 3;

    private static final ShockwaveParticleEffect SHOCKWAVE = new ShockwaveParticleEffect(2f, 0.5f, 8, 0.25f, 1, 0);
    private static final DustParticleOptions DUST = new DustParticleOptions(0x8A6A3F, 1.4f);

    /** Called on the client as its player slams his hammer: to strike with it (see SpellGestures), the zone lit up. */
    public static Consumer<Player> slammedByClient = player -> {
    };

    // its lines of damage, all struck at once, the first one giving its cost and its critical chance
    private final List<Spell> lines;

    public HammerItem(Properties settings, int level, List<EquipmentEffect> effects, List<Spell> lines) {
        super(settings, DofusEquipmentType.WEAPON, level, effects, SoundEvents.ARMOR_EQUIP_IRON);
        this.lines = List.copyOf(lines);
    }

    private int cost() {
        return this.lines.getFirst().actionPoints();
    }

    @Override
    public InteractionResult use(Level level, Player player, InteractionHand hand) {
        ItemStack stack = player.getItemInHand(hand);
        // only the one worn, held in the hand
        if (hand != InteractionHand.MAIN_HAND || !WeaponHolding.isHeld(player) || player.getCooldowns().isOnCooldown(stack)) {
            return InteractionResult.PASS;
        }
        if (!ActionPoints.canAfford(player, this.cost())) {
            if (level.isClientSide()) {
                ActionPoints.refused.accept(player);
            }
            return InteractionResult.FAIL;
        }
        player.startUsingItem(hand);
        return InteractionResult.CONSUME;
    }

    @Override
    public boolean releaseUsing(ItemStack stack, Level level, LivingEntity entity, int remainingTime) {
        int raised = this.getUseDuration(stack, entity) - remainingTime;
        if (raised < MIN_RAISE_TICKS || !(entity instanceof Player player) || !WeaponHolding.isHeld(player)
                || !ActionPoints.spend(player, this.cost())) {
            return false;
        }
        // none in creative, like its action points
        if (!ActionPoints.isFree(player)) {
            player.getCooldowns().addCooldown(stack, Spell.TURN_TICKS);
        }
        if (level instanceof ServerLevel serverLevel) {
            this.slam(serverLevel, player);
        } else {
            slammedByClient.accept(player);
        }
        player.awardStat(Stats.ITEM_USED.get(this));
        return true;
    }

    private void slam(ServerLevel level, Player player) {
        float scale = Miniature.scale(player);
        double radius = zoneRadius(player);
        Vec3 middle = impact(level, player, 1);
        boolean critical = SpellDamage.rollCritical(player, this.lines.getFirst(), player.getRandom());
        AABB around = new AABB(middle.x - radius, middle.y - scale, middle.z - radius,
                middle.x + radius, middle.y + 2 * scale, middle.z + radius);
        for (LivingEntity target : level.getEntitiesOfClass(LivingEntity.class, around, entity -> canHit(player, entity))) {
            double away = Math.max(0, Math.hypot(target.getX() - middle.x, target.getZ() - middle.z) - target.getBbWidth() / 2);
            if (away > radius) {
                continue;
            }
            // always its whole damage, however soon after another hit, like a spell
            target.setInvulnerableTime(0);
            SpellDamage.cast(player, target, this.lines, critical, away <= MIDDLE_RADIUS * scale ? 1 : AWAY_SHARE,
                    player.damageSources().playerAttack(player));
        }

        // the ground cracking and thrown up all around, as small as the player (see ParticleScale), a wave through the
        // air (its rings in blocks, as wide as the player is big: they are not particles shrunk with him)
        BlockState ground = ground(level, middle);
        ParticleScale.send(level, scale, new BlockParticleOption(ParticleTypes.BLOCK, ground), middle.x, middle.y + 0.1 * scale, middle.z,
                50, radius / 2, 0.05 * scale, radius / 2, 0.25);
        ParticleScale.send(level, scale, DUST, middle.x, middle.y + 0.2 * scale, middle.z, 20, radius / 2, 0.1 * scale, radius / 2, 0.02);
        ShockwaveParticleEffect wave = new ShockwaveParticleEffect(SHOCKWAVE.radius() * scale, SHOCKWAVE.strength(), SHOCKWAVE.duration(),
                SHOCKWAVE.shake(), SHOCKWAVE.waves(), SHOCKWAVE.interval());
        level.sendParticles(wave, middle.x, middle.y + 0.2 * scale, middle.z, 1, 0, 0, 0, 0);
        level.playSound(null, middle.x, middle.y, middle.z, critical ? SoundEvents.MACE_SMASH_GROUND_HEAVY : SoundEvents.MACE_SMASH_GROUND,
                SoundSource.PLAYERS, 1f, 0.9f);
        if (player instanceof ServerPlayer serverPlayer) {
            SpellGesturePayload.sendAround(serverPlayer, SpellGesture.RAISE_HAMMER);
        }
    }

    /** The radius of the zone a hammer struck by the player hits, as big as he is. */
    public static double zoneRadius(Player player) {
        return ZONE_RADIUS * Miniature.scale(player);
    }

    /**
     * Where a hammer raised by the player would strike, on the ground: the cell in front of him, where he looks
     * (horizontally), on the ground there near the height of his feet, or at it. Seen from where he is between two ticks
     * (1 for where he is now). The cells are as wide as he is big: the blocks at his normal size, an eighth of them for
     * a tiny player, the ground found in them (see BombWalls#collisionTop).
     */
    public static Vec3 impact(Level level, Player player, float partialTick) {
        float scale = Miniature.scale(player);
        Vec3 feet = player.getPosition(partialTick);
        Vec3 forward = Vec3.directionFromRotation(0, player.getViewYRot(partialTick));
        Vec3 at = feet.add(forward.scale(REACH * scale));
        double minX = Mth.floor(at.x / scale) * (double) scale;
        double minZ = Mth.floor(at.z / scale) * (double) scale;
        int feetY = Mth.floor(feet.y / scale + 0.5);
        for (int y = feetY + GROUND_ABOVE; y >= feetY - GROUND_BELOW; y--) {
            AABB cell = new AABB(minX, y * (double) scale, minZ, minX + scale, (y + 1) * (double) scale, minZ + scale);
            double top = BombWalls.collisionTop(level, cell);
            if (!Double.isNaN(top) && Double.isNaN(BombWalls.collisionTop(level, cell.move(0, scale, 0)))) {
                return new Vec3(at.x, top, at.z);
            }
        }
        return new Vec3(at.x, feet.y, at.z);
    }

    private static boolean canHit(Player player, Entity entity) {
        if (!(entity instanceof LivingEntity living) || entity == player || !living.isAlive() || entity.isSpectator() || !entity.isPickable()) {
            return false;
        }
        return !(entity instanceof Player other) || player.canHarmPlayer(other);
    }

    // the block under this place, for the earth thrown up: dirt in the air
    private static BlockState ground(Level level, Vec3 at) {
        BlockState state = level.getBlockState(BlockPos.containing(at.x, at.y - 0.1, at.z));
        return state.isAir() ? Blocks.DIRT.defaultBlockState() : state;
    }

    @Override
    protected void appendWeaponTooltip(List<Component> lines) {
        SpellTooltip.appendWeapon(this.lines, lines::add);
        lines.add(Component.translatable("dofuscraft.spell.cooldown", Spell.TURN_TICKS / 20).withStyle(ChatFormatting.GRAY));
    }

    @Override
    public ItemUseAnimation getUseAnimation(ItemStack stack) {
        // raised with a gesture of its own (see SpellGestures)
        return ItemUseAnimation.NONE;
    }

    @Override
    public int getUseDuration(ItemStack stack, LivingEntity user) {
        return MAX_USE_TICKS;
    }
}
