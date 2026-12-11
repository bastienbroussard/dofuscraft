package com.dofuscraft;

import com.dofuscraft.spell.SpellTooltip;
import net.minecraft.ChatFormatting;
import net.minecraft.core.Holder;
import net.minecraft.core.component.DataComponents;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.chat.Component;
import net.minecraft.network.chat.MutableComponent;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.util.RandomSource;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.inventory.tooltip.TooltipComponent;
import net.minecraft.world.item.component.CustomData;
import org.jetbrains.annotations.Nullable;

import java.util.ArrayList;
import java.util.Comparator;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.Optional;
import java.util.function.BooleanSupplier;

/**
 * A piece of Dofus equipment, worn in its slot (see DofusEquipment): its effects on the characteristics of the player,
 * rolled between their minimum and maximum when crafted (see EquipmentCharacteristics), and the set it may belong to.
 */
public class DofusEquipmentItem extends Item {
    // the values rolled for its effects when crafted, in the custom data of the stack (its NBT before 1.20.5, moved
    // there as it is by Minecraft). Until then, its tooltip gives what they can be
    public static final String ROLLED_EFFECTS = "effects";
    // the colors of the effects in the tooltips of Dofus 3: the ones which help, the ones which harm, the ones at 0
    private static final int BONUS = 0x90E052;
    private static final int MALUS = 0xFF8080;
    private static final int NOTHING = 0x6B6B6B;
    // and the exotic ones, which the item doesn't have by itself, before all the others: none yet
    private static final int EXOTIC = 0x66A8FD;
    /**
     * Whether the player reading the tooltips holds Ctrl, the key of Dofus 3 to show the theoretical effects: what
     * the effects can be, from their minimum to their maximum, in place of what they rolled. Told by the client.
     */
    public static BooleanSupplier showTheoretical = () -> false;

    private final DofusEquipmentType type;
    private final int level;
    private final List<EquipmentEffect> effects;
    private final SoundEvent equipSound;
    @Nullable
    private ItemSet itemSet;
    private boolean twoHanded;

    /** The level a player needs to wear it. */
    public int getLevel() {
        return this.level;
    }

    public DofusEquipmentItem(Item.Properties settings, DofusEquipmentType type, int level, List<EquipmentEffect> effects, Holder<SoundEvent> equipSound) {
        super(settings.stacksTo(1));
        this.type = type;
        this.level = level;
        this.effects = effects;
        this.equipSound = equipSound.value();
    }

    /** Puts it in a set, when registered. */
    public DofusEquipmentItem inSet(ItemSet itemSet) {
        this.itemSet = itemSet;
        itemSet.add(this);
        return this;
    }

    @Nullable
    public ItemSet getItemSet() {
        return this.itemSet;
    }

    /** A weapon held in both hands, when registered: like in Dofus, no shield with it. */
    public DofusEquipmentItem twoHanded() {
        this.twoHanded = true;
        return this;
    }

    public boolean isTwoHanded() {
        return this.twoHanded;
    }

    /**
     * Like in Dofus, under its name, smaller (see SmallTooltip): its level, its effects (rolled, or what they can be),
     * and its set with how many of its items the player wears and, from two, the bonus they give. Ctrl held, the
     * theoretical effects in place of the rolled ones, greyed like in Dofus 3 (see showTheoretical). Each effect has the
     * icon of its characteristic and the color of Dofus 3: green for a bonus, red for a malus. In its order too (see
     * sorted).
     */
    @Override
    public Optional<TooltipComponent> getTooltipImage(ItemStack stack) {
        List<Component> lines = new ArrayList<>();
        Map<Integer, Characteristic> icons = new HashMap<>();
        // in red when the player reading it can't wear it yet
        Player viewer = SpellTooltip.viewer.get();
        boolean tooHigh = viewer != null && PlayerLevel.getLevel(viewer) < this.level;
        lines.add(Component.translatable("dofuscraft.item.level", this.level).withStyle(tooHigh ? ChatFormatting.RED : ChatFormatting.GRAY));
        this.appendWeaponTooltip(lines);
        CompoundTag rolled = getRolledEffects(stack);
        boolean theoretical = rolled != null && showTheoretical.getAsBoolean();
        for (EquipmentEffect effect : sorted(this.effects, rolled)) {
            Characteristic characteristic = effect.getEffect();
            int value = value(effect, rolled);
            boolean known = !theoretical && rolled != null && rolled.contains(characteristic.getName());
            MutableComponent line = effectLine(characteristic, known ? Component.literal(String.valueOf(value)) : range(effect));
            icons.put(lines.size(), characteristic);
            lines.add(theoretical ? line.withStyle(ChatFormatting.GRAY) : line.withColor(color(value)));
        }

        if (this.itemSet != null) {
            int worn = viewer != null ? this.itemSet.countWorn(viewer) : 0;
            lines.add(Component.empty());
            lines.add(Component.translatable(this.itemSet.getTranslationKey())
                    .append(" (" + worn + "/" + this.itemSet.getItems().size() + ")").withStyle(ChatFormatting.GOLD));
            for (EquipmentEffect bonus : sorted(this.itemSet.getBonus(worn), null)) {
                int value = value(bonus, null);
                icons.put(lines.size(), bonus.getEffect());
                lines.add(effectLine(bonus.getEffect(), Component.literal(String.valueOf(value))).withColor(color(value)));
            }
        }
        return Optional.of(new SmallTooltip(lines, icons));
    }

    /** What a weapon does when struck with, under its level: nothing for the other items. */
    protected void appendWeaponTooltip(List<Component> lines) {
    }

    /** What an effect rolled, or, when it didn't yet, the most it can be. */
    private static int value(EquipmentEffect effect, @Nullable CompoundTag rolled) {
        return rolled != null ? rolled.getIntOr(effect.getEffect().getName(), effect.getMaxValue()) : effect.getMaxValue();
    }

    /** What it can be: "16 to 20". */
    private static Component range(EquipmentEffect effect) {
        return effect.getMinValue() == effect.getMaxValue() ? Component.literal(String.valueOf(effect.getMinValue()))
                : Component.translatable("dofuscraft.item.effect.range", effect.getMinValue(), effect.getMaxValue());
    }

    /** In the order of the tooltips of Dofus 3 (see Characteristic.getPriority), the ones at 0 last. */
    private static List<EquipmentEffect> sorted(List<EquipmentEffect> effects, @Nullable CompoundTag rolled) {
        return effects.stream().sorted(Comparator.comparing((EquipmentEffect effect) -> value(effect, rolled) == 0)
                .thenComparing(effect -> effect.getEffect().getPriority(value(effect, rolled) < 0))).toList();
    }

    /** Without a "+" for a bonus since Dofus 3: its color tells it. */
    private static MutableComponent effectLine(Characteristic characteristic, Component value) {
        // like in Dofus, the AP, MP and range by their short name: "1 PA"
        String key = switch (characteristic) {
            case ACTION_POINTS, MOVEMENT_POINTS, RANGE -> "dofuscraft.characteristics.short." + characteristic.getName();
            // the name of the ones in percent begins with its %, already after the value
            case NEUTRAL_RESISTANCE -> Characteristic.NEUTRAL_FIXED_RESISTANCE.getTranslationKey();
            case EARTH_RESISTANCE -> Characteristic.EARTH_FIXED_RESISTANCE.getTranslationKey();
            case FIRE_RESISTANCE -> Characteristic.FIRE_FIXED_RESISTANCE.getTranslationKey();
            case WATER_RESISTANCE -> Characteristic.WATER_FIXED_RESISTANCE.getTranslationKey();
            case AIR_RESISTANCE -> Characteristic.AIR_FIXED_RESISTANCE.getTranslationKey();
            default -> characteristic.getTranslationKey();
        };
        return Component.empty().append(value).append(characteristic.isPercent() ? "% " : " ").append(Component.translatable(key));
    }

    private static int color(int value) {
        return value > 0 ? BONUS : value < 0 ? MALUS : NOTHING;
    }

    /** Rolls its effects when crafted, on the server, which sends them to the client. */
    @Override
    public void onCraftedBy(ItemStack stack, Player player) {
        super.onCraftedBy(stack, player);
        if (!player.level().isClientSide()) {
            roll(stack, player.getRandom());
        }
    }

    /**
     * Rolls the values of the effects of a stack between their minimum and maximum, those it doesn't have yet: all of
     * them when never rolled, the new ones of an item whose effects changed since (and the ones it no longer has go).
     */
    public static void roll(ItemStack stack, RandomSource random) {
        if (!(stack.getItem() instanceof DofusEquipmentItem item) || item.isRolled(stack)) {
            return;
        }
        CompoundTag before = getRolledEffects(stack);
        CustomData.update(DataComponents.CUSTOM_DATA, stack, data -> {
            CompoundTag effects = new CompoundTag();
            for (EquipmentEffect effect : item.getEffects()) {
                String name = effect.getEffect().getName();
                effects.putInt(name, before != null && before.contains(name)
                        ? before.getIntOr(name, 0) : random.nextIntBetweenInclusive(effect.getMinValue(), effect.getMaxValue()));
            }
            data.put(ROLLED_EFFECTS, effects);
        });
    }

    /** Whether all its effects have a value rolled, and only them. */
    public boolean isRolled(ItemStack stack) {
        CompoundTag rolled = getRolledEffects(stack);
        return rolled != null && rolled.size() == this.effects.size()
                && this.effects.stream().allMatch(effect -> rolled.contains(effect.getEffect().getName()));
    }

    /** The values rolled for the effects of a stack, by name, or null if it has none (not crafted). */
    @Nullable
    public static CompoundTag getRolledEffects(ItemStack stack) {
        CustomData data = stack.get(DataComponents.CUSTOM_DATA);
        return data != null ? data.copyTag().getCompound(ROLLED_EFFECTS).orElse(null) : null;
    }

    public DofusEquipmentType getType() {
        return this.type;
    }

    public SoundEvent getEquipSound() {
        return this.equipSound;
    }

    public List<EquipmentEffect> getEffects() {
        return this.effects;
    }
}
