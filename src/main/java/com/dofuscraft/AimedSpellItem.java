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
 * A spell cast where the player looks: used (right click), it is cast at once, for action points, on a creature or on
 * the ground, if it is in its range: only then are they spent and its cooldown starts. The player doesn't swing the item
 * in his hand: he casts it with a gesture of his own (see IopSpells, RogueSpells, XelorSpells). Where it would be cast is shown on
 * the ground while it is in the hand (SpellTelegraph). In the hand it looks like what the class casts it with (the
 * sword of the Iop, the bomb, the detonator or the blunderbuss of the Rogue, the clock hand of the Xélor), in the inventory like the icon of the
 * spell.
 */
public class AimedSpellItem extends Item {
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

    /** The action points a rank of the spell costs the player now: its own by default. */
    @FunctionalInterface
    public interface Cost {
        int of(Player player, Spell.Rank rank);
    }

    /** Why the spell can't be cast there, shown to the player; null if it can. On both sides. */
    @FunctionalInterface
    public interface Refusal {
        @Nullable
        Component of(Player player, Spell.Rank rank, Aim aim);
    }

    /** Called on the client as its player casts one of these spells, with where: to show it (SpellTelegraph). */
    public static Consumer<Aim> castByClient = aim -> { };

    private final Spell spell;
    private final Aiming aiming;
    private final Cast cast;
    private final Details details;
    // in ticks, 0 for none
    private final ToIntFunction<Spell.Rank> cooldown;
    private Cost cost = (player, rank) -> rank.actionPoints();
    private Refusal refusal = (player, rank, aim) -> null;
    // given back as it is cast (Détonateur): needed, not spent
    private int refund;

    public AimedSpellItem(Item.Properties settings, Spell spell, Aiming aiming, Cast cast, Details details,
                          ToIntFunction<Spell.Rank> cooldown) {
        super(settings.stacksTo(1));
        this.spell = spell;
        this.aiming = aiming;
        this.cast = cast;
        this.details = details;
        this.cooldown = cooldown;
    }

    /** What it costs the player now, if not its own cost (Explobombe, dearer for each bomb of the Rogue). */
    public AimedSpellItem cost(Cost cost) {
        this.cost = cost;
        return this;
    }

    /** When it can't be cast, and why (Explobombe, the Rogue having all his bombs already). */
    public AimedSpellItem refusal(Refusal refusal) {
        this.refusal = refusal;
        return this;
    }

    /** That many of its action points given back as it is cast: needed to cast it, not spent. */
    public AimedSpellItem refund(int points) {
        this.refund = points;
        return this;
    }

    public Spell spell() {
        return this.spell;
    }

    /** Where the spell would be cast by the player holding it, seen from where he is drawn: null if nowhere. */
    @Nullable
    public Aim aim(Level level, Player player, ItemStack stack, float partialTick) {
        return this.aiming.aim(level, player, this.spell.rank(stack), partialTick);
    }

    /** Why the player can't cast it there, null if he can. */
    @Nullable
    public Component refused(Player player, ItemStack stack, Aim aim) {
        return this.refusal.of(player, this.spell.rank(stack), aim);
    }

    @Override
    public InteractionResult use(Level level, Player user, InteractionHand hand) {
        ItemStack stack = user.getItemInHand(hand);
        Spell.Rank rank = this.spell.rank(stack);
        int cost = this.cost.of(user, rank);
        if (!ActionPoints.canAfford(user, cost)) {
            if (level.isClientSide()) {
                ActionPoints.refused.accept(user);
            }
            return InteractionResult.FAIL;
        }
        Aim aim = this.aiming.aim(level, user, rank, 1f);
        if (aim == null) {
            return InteractionResult.FAIL;
        }
        Component refused = this.refusal.of(user, rank, aim);
        if (refused != null) {
            if (level.isClientSide()) {
                user.sendOverlayMessage(refused);
            }
            return InteractionResult.FAIL;
        }
        this.cast.cast(level, user, rank, aim);
        if (level.isClientSide()) {
            castByClient.accept(aim);
        }
        ActionPoints.spend(user, Math.max(0, cost - this.refund));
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
