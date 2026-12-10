package com.dofuscraft;

import com.dofuscraft.particle.ParticleScale;
import com.dofuscraft.particle.SnowstormParticleEffect;
import com.dofuscraft.spell.ActionPoints;
import com.dofuscraft.spell.PushDamage;
import com.dofuscraft.spell.Spell;
import com.dofuscraft.spell.SpellTooltip;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.sounds.SoundSource;
import net.minecraft.stats.Stats;
import net.minecraft.util.Mth;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.entity.HumanoidArm;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.entity.projectile.Projectile;
import net.minecraft.world.item.BowItem;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.ItemUseAnimation;
import net.minecraft.world.inventory.tooltip.TooltipComponent;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.Vec3;
import org.jetbrains.annotations.Nullable;

import java.util.function.BiConsumer;
import java.util.List;
import java.util.Optional;
import java.util.function.Supplier;

/**
 * A Cra spell shot with a bow, used like the vanilla bow: hold to draw it, release to shoot, the further it was drawn
 * the stronger the shot. Needs no arrow, but action points: enough to start drawing, spent when shooting. In the hand it looks like a bow, in the inventory like the icon of the spell
 * (see BowSpellItemRendering on the client, which also plays its effects on the head of the arrow). A tiny shooter
 * (Miniature#scale) shoots an arrow as small as he is, its effects too.
 */
public class BowSpellItem extends Item {
    /**
     * Makes the projectile of a rank of the spell, aimed and launched; pull goes from 0.1 (barely drawn) to 1 (fully
     * drawn).
     */
    @FunctionalInterface
    public interface Shot {
        Projectile shoot(Level world, LivingEntity shooter, float pull, Spell.Rank rank);
    }

    /**
     * Snowstorm effects played on the head of the arrow, like the casting animation of the spell in Dofus: while
     * drawing, every few ticks (or null), and when shooting, given the direction of the shot.
     */
    public record Effects(@Nullable String drawing, String... shot) {
    }

    /**
     * Plays the effects of a shot on the client of the shooter, where it sees the head of its arrow: set by the client.
     * The server sends them to the other players.
     */
    public static BiConsumer<LivingEntity, Effects> clientShot = (user, effects) -> { };

    // like the vanilla bow: shorter draws don't shoot
    private static final float MIN_PULL = 0.1f;
    private static final int MAX_USE_TICKS = 72000;
    // where the head of the arrow roughly is, seen from the outside, from the eyes: the shoulder of the arm holding the
    // bow is a little below and to the side, the arm and the bow point where the eyes look
    private static final double SHOULDER_BELOW = 0.25;
    private static final double SHOULDER_SIDE = 0.31;
    private static final double ARROW_HEAD_AHEAD = 1.1;

    private final Shot shot;
    // read when used: the sound events may not be registered yet when the item is made
    private final Supplier<SoundEvent> drawSound;
    private final Supplier<SoundEvent> shootSound;
    private final Spell spell;
    private final Effects effects;
    // how many cells it pushes back, for its tooltip (see PushDamage)
    private int pushedCells;

    public BowSpellItem(Item.Properties settings, Shot shot, Supplier<SoundEvent> drawSound, Supplier<SoundEvent> shootSound, Spell spell, Effects effects) {
        super(settings.stacksTo(1));
        this.shot = shot;
        this.drawSound = drawSound;
        this.shootSound = shootSound;
        this.spell = spell;
        this.effects = effects;
    }

    /** It pushes back that many cells in Dofus: its tooltip tells its push damage. */
    public BowSpellItem pushes(int cells) {
        this.pushedCells = cells;
        return this;
    }

    public Effects getEffects() {
        return this.effects;
    }

    @Override
    public InteractionResult use(Level world, Player user, InteractionHand hand) {
        if (!ActionPoints.canAfford(user, this.spell.rank(user.getItemInHand(hand)).actionPoints())) {
            if (world.isClientSide()) {
                ActionPoints.refused.accept(user);
            }
            return InteractionResult.FAIL;
        }
        user.startUsingItem(hand);
        world.playSound(null, user.getX(), user.getY(), user.getZ(), this.drawSound.get(), SoundSource.PLAYERS, 1f, 1f);
        return InteractionResult.CONSUME;
    }

    @Override
    public boolean releaseUsing(ItemStack stack, Level world, LivingEntity user, int remainingUseTicks) {
        float pull = BowItem.getPowerForTime(this.getUseDuration(stack, user) - remainingUseTicks);
        Spell.Rank rank = this.spell.rank(stack);
        if (pull < MIN_PULL || user instanceof Player player && !ActionPoints.spend(player, rank.actionPoints())) {
            return false;
        }
        if (world instanceof ServerLevel serverWorld) {
            world.addFreshEntity(this.shot.shoot(world, user, pull, rank));
            Vec3 at = arrowHead(user);
            Vec3 direction = user.getViewVector(1);
            // as small as the shooter, like his arrow
            ParticleScale.run(Miniature.scale(user), () -> {
                for (String effect : this.effects.shot()) {
                    SnowstormParticleEffect.spawnForOthers(serverWorld, effect, at, direction, user);
                }
            });
        } else {
            clientShot.accept(user, this.effects);
        }
        world.playSound(null, user.getX(), user.getY(), user.getZ(), this.shootSound.get(), SoundSource.PLAYERS, 1f, 1f);
        if (user instanceof Player player) {
            player.awardStat(Stats.ITEM_USED.get(this));
        }
        return true;
    }

    /**
     * Where the head of the arrow of an entity drawing a bow roughly is, seen from the outside, as close to its eyes as
     * it is small (Miniature#scale). The client knows better where it draws it, see BowSpellItemRendering.
     */
    public static Vec3 arrowHead(LivingEntity user) {
        float scale = Miniature.scale(user);
        Vec3 look = user.getViewVector(1);
        float yaw = user.getVisualRotationYInDegrees() * Mth.DEG_TO_RAD;
        // the hand holding the bow: the main hand when drawing
        double side = (user.getMainArm() == HumanoidArm.RIGHT ? SHOULDER_SIDE : -SHOULDER_SIDE) * scale;
        return user.getEyePosition()
                .add(-Mth.cos(yaw) * side, -SHOULDER_BELOW * scale, -Mth.sin(yaw) * side)
                .add(look.scale(ARROW_HEAD_AHEAD * scale));
    }

    @Override
    public Optional<TooltipComponent> getTooltipImage(ItemStack stack) {
        return SpellTooltip.of(this.spell, this.spell.rank(stack),
                this.pushedCells > 0 ? List.of(PushDamage.detail(this.pushedCells)) : List.of());
    }

    @Override
    public ItemUseAnimation getUseAnimation(ItemStack stack) {
        return ItemUseAnimation.BOW;
    }

    @Override
    public int getUseDuration(ItemStack stack, LivingEntity user) {
        return MAX_USE_TICKS;
    }
}
