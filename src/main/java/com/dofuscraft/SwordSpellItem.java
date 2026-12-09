package com.dofuscraft;

import com.dofuscraft.spell.ActionPoints;
import com.dofuscraft.spell.Spell;
import com.dofuscraft.spell.SpellTooltip;
import net.minecraft.network.chat.Component;
import net.minecraft.stats.Stats;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.inventory.tooltip.TooltipComponent;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.Vec3;
import org.jetbrains.annotations.Nullable;

import java.util.List;
import java.util.Optional;
import java.util.function.Consumer;
import java.util.function.ToIntFunction;

/**
 * An Iop spell struck with his sword: used (right click), it is cast at once where the player looks, for action
 * points, on a creature or on the ground, if it is in its range: only then are they spent and its cooldown starts. The
 * player doesn't swing his sword as for an item: he casts it with a gesture of his own (see IopSpells). Where it would be cast is shown on the ground while it is in the hand (SpellTelegraph). In
 * the hand it looks like the sword of the Iop, in the inventory like the icon of the spell. See IopSpells.
 */
public class SwordSpellItem extends Item {
    /**
     * Where a rank of the spell would be cast, the player looking where he does: null if nowhere (out of its range).
     * Found by both sides as it is cast (partialTick 1: from where he is), and by the client for its telegraph, from
     * where he is drawn between two ticks.
     */
    @FunctionalInterface
    public interface Aiming {
        @Nullable
        Aim aim(Level level, Player player, Spell.Rank rank, float partialTick);
    }

    /** Where the spell is cast: on the ground at the spot, on the creature standing there if any (the spot is its feet). */
    public record Aim(Vec3 spot, @Nullable LivingEntity creature) {
    }

    /** Casts a rank of the spell where it aims, on both sides (the client moves its own player, the server does the rest). */
    @FunctionalInterface
    public interface Cast {
        void cast(Level level, Player player, Spell.Rank rank, Aim aim);
    }

    /** What else a rank of the spell does, written under its damage. */
    @FunctionalInterface
    public interface Details {
        List<Component> of(Spell.Rank rank);
    }

    /** Called on the client as its player casts one of these spells, with where: to show it (SpellTelegraph). */
    public static Consumer<Aim> castByClient = aim -> { };

    private final Spell spell;
    private final Aiming aiming;
    private final Cast cast;
    private final Details details;
    // in ticks, 0 for none
    private final ToIntFunction<Spell.Rank> cooldown;

    public SwordSpellItem(Item.Properties settings, Spell spell, Aiming aiming, Cast cast, Details details,
                          ToIntFunction<Spell.Rank> cooldown) {
        super(settings.stacksTo(1));
        this.spell = spell;
        this.aiming = aiming;
        this.cast = cast;
        this.details = details;
        this.cooldown = cooldown;
    }

    /** Where the spell would be cast by the player holding it, seen from where he is drawn: null if nowhere. */
    @Nullable
    public Aim aim(Level level, Player player, ItemStack stack, float partialTick) {
        return this.aiming.aim(level, player, this.spell.rank(stack), partialTick);
    }

    @Override
    public InteractionResult use(Level level, Player user, InteractionHand hand) {
        ItemStack stack = user.getItemInHand(hand);
        Spell.Rank rank = this.spell.rank(stack);
        if (!ActionPoints.canAfford(user, rank.actionPoints())) {
            if (level.isClientSide()) {
                ActionPoints.refused.accept(user);
            }
            return InteractionResult.FAIL;
        }
        Aim aim = this.aiming.aim(level, user, rank, 1f);
        if (aim == null) {
            return InteractionResult.FAIL;
        }
        this.cast.cast(level, user, rank, aim);
        if (level.isClientSide()) {
            castByClient.accept(aim);
        }
        ActionPoints.spend(user, rank.actionPoints());
        // none in creative, like its action points
        int cooldown = this.cooldown.applyAsInt(rank);
        if (cooldown > 0 && !ActionPoints.isFree(user)) {
            user.getCooldowns().addCooldown(stack, cooldown);
        }
        user.awardStat(Stats.ITEM_USED.get(this));
        // no swing: the gesture of the spell instead
        return InteractionResult.CONSUME;
    }

    @Override
    public Optional<TooltipComponent> getTooltipImage(ItemStack stack) {
        Spell.Rank rank = this.spell.rank(stack);
        return SpellTooltip.of(this.spell, rank, this.details.of(rank));
    }
}
