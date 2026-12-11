package com.dofuscraft.spell;

import com.dofuscraft.SmallTooltip;
import net.minecraft.ChatFormatting;
import net.minecraft.network.chat.Component;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.inventory.tooltip.TooltipComponent;
import org.jetbrains.annotations.Nullable;

import java.util.ArrayList;
import java.util.List;
import java.util.Optional;
import java.util.function.Consumer;
import java.util.function.Supplier;

/**
 * The tooltip of a spell, like in Dofus: its level, its cost, and its damage as cast by the player reading it, its
 * characteristics included.
 */
public final class SpellTooltip {
    /** The player reading the tooltips, set by the client: none on the server. */
    public static Supplier<@Nullable Player> viewer = () -> null;

    private SpellTooltip() {
    }

    /** Under its name, smaller (see SmallTooltip). */
    public static Optional<TooltipComponent> of(Spell spell, Spell.Rank rank) {
        return of(spell, rank, List.of());
    }

    /** The same, with what else the spell does at the end (e.g. its erosion, its cooldown). */
    public static Optional<TooltipComponent> of(Spell spell, Spell.Rank rank, List<Component> details) {
        List<Component> lines = new ArrayList<>();
        append(spell, rank, lines::add);
        lines.addAll(details);
        return Optional.of(new SmallTooltip(lines));
    }

    public static void append(Spell spell, Spell.Rank rank, Consumer<Component> tooltip) {
        tooltip.accept(Component.translatable("dofuscraft.spell.level", rank.level()).withStyle(ChatFormatting.GRAY));
        tooltip.accept(ActionPoints.costTooltip(rank.actionPoints()));
        if (spell.range() != null) {
            tooltip.accept(range(spell, spell.range(), rank));
        }

        // the points it takes off, first like in Dofus: "-2 MP for 6 s"
        Spell.Removal removal = spell.removal();
        if (removal != null) {
            tooltip.accept(Component.translatable("dofuscraft.spell.removal", removal.amount(),
                            Component.translatable("dofuscraft.characteristics.short." + removal.points().getName()), removal.ticks() / 20)
                    .withStyle(removal.points().getColor()));
        }

        // no damage (Bond): none written
        if (rank.maxDamage() <= 0) {
            return;
        }
        Player player = viewer.get();
        Element element = spell.element();
        Component elementName = Component.translatable(element.getTranslationKey());
        tooltip.accept(Component.translatable("dofuscraft.spell.damage",
                damage(player, element, rank.minDamage(), false), damage(player, element, rank.maxDamage(), false), elementName)
                .withStyle(element.getColor()));
        int criticalChance = player != null ? SpellDamage.criticalChance(player, rank) : rank.criticalChance();
        tooltip.accept(Component.translatable("dofuscraft.spell.critical", criticalChance,
                        damage(player, element, rank.minCriticalDamage(), true), damage(player, element, rank.maxCriticalDamage(), true),
                        elementName)
                .withStyle(ChatFormatting.GRAY));
    }

    /**
     * The lines of a weapon of Dofus, all struck at once: its cost, the damage of each line, then the damage of each on a
     * critical hit, as struck by the player reading it.
     */
    public static void appendWeapon(List<Spell> lines, Consumer<Component> tooltip) {
        Spell first = lines.getFirst();
        tooltip.accept(ActionPoints.costTooltip(first.ranks().getFirst().actionPoints()));
        Player player = viewer.get();
        for (Spell spell : lines) {
            Spell.Rank rank = spell.ranks().getFirst();
            Element element = spell.element();
            tooltip.accept(Component.translatable("dofuscraft.spell.damage", damage(player, element, rank.minDamage(), false),
                    damage(player, element, rank.maxDamage(), false), Component.translatable(element.getTranslationKey()))
                    .withStyle(element.getColor()));
        }
        Spell.Rank firstRank = first.ranks().getFirst();
        int criticalChance = player != null ? SpellDamage.criticalChance(player, firstRank) : firstRank.criticalChance();
        for (Spell spell : lines) {
            Spell.Rank rank = spell.ranks().getFirst();
            Element element = spell.element();
            tooltip.accept(Component.translatable("dofuscraft.spell.critical", criticalChance,
                            damage(player, element, rank.minCriticalDamage(), true), damage(player, element, rank.maxCriticalDamage(), true),
                            Component.translatable(element.getTranslationKey()))
                    .withStyle(ChatFormatting.GRAY));
        }
    }

    // "Range: 1 to 6 (7 blocks), modifiable", with the Portée of the player reading it
    private static Component range(Spell spell, Spell.Range range, Spell.Rank rank) {
        Player player = viewer.get();
        int max = range.max(rank, player);
        Component cells = max > range.min() ? Component.translatable("dofuscraft.spell.range.cells", range.min(), max)
                : Component.literal(String.valueOf(max));
        return Component.translatable(range.modifiable() ? "dofuscraft.spell.range.modifiable" : "dofuscraft.spell.range", cells,
                (int) spell.reach(rank, player)).withStyle(ChatFormatting.GRAY);
    }

    private static int damage(@Nullable Player player, Element element, int base, boolean critical) {
        return player != null ? SpellDamage.damage(player, element, base, critical) : base;
    }
}
