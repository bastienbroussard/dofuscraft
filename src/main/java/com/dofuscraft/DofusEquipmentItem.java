package com.dofuscraft;

import com.dofuscraft.spell.SpellTooltip;
import net.minecraft.ChatFormatting;
import net.minecraft.core.Holder;
import net.minecraft.core.component.DataComponents;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.chat.Component;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.util.RandomSource;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.inventory.tooltip.TooltipComponent;
import net.minecraft.world.item.component.CustomData;
import org.jetbrains.annotations.Nullable;

import java.util.ArrayList;
import java.util.List;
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
     * theoretical effects in place of the rolled ones, greyed like in Dofus 3 (see showTheoretical).
     */
    @Override
    public Optional<TooltipComponent> getTooltipImage(ItemStack stack) {
        List<Component> lines = new ArrayList<>();
        // in red when the player reading it can't wear it yet
        Player viewer = SpellTooltip.viewer.get();
        boolean tooHigh = viewer != null && PlayerLevel.getLevel(viewer) < this.level;
        lines.add(Component.translatable("dofuscraft.item.level", this.level).withStyle(tooHigh ? ChatFormatting.RED : ChatFormatting.GRAY));
        this.appendWeaponTooltip(lines);
        CompoundTag rolled = getRolledEffects(stack);
        boolean theoretical = rolled != null && showTheoretical.getAsBoolean();
        for (EquipmentEffect effect : this.effects) {
            Characteristic characteristic = effect.getEffect();
            Component line;
            if (!theoretical && rolled != null && rolled.contains(characteristic.getName())) {
                line = effectLine(characteristic, signed(rolled.getIntOr(characteristic.getName(), 0)));
            } else if (effect.getMinValue() == effect.getMaxValue()) {
                line = effectLine(characteristic, signed(effect.getMinValue()));
            } else {
                line = effectLine(characteristic, signed(effect.getMinValue()) + "-" + effect.getMaxValue());
            }
            lines.add(theoretical ? line.copy().withStyle(ChatFormatting.GRAY) : line);
        }

        if (this.itemSet != null) {
            int worn = viewer != null ? this.itemSet.countWorn(viewer) : 0;
            lines.add(Component.empty());
            lines.add(Component.translatable(this.itemSet.getTranslationKey())
                    .append(" (" + worn + "/" + this.itemSet.getItems().size() + ")").withStyle(ChatFormatting.GOLD));
            for (EquipmentEffect bonus : this.itemSet.getBonus(worn)) {
                lines.add(effectLine(bonus.getEffect(), signed(bonus.getMinValue())));
            }
        }
        return Optional.of(new SmallTooltip(lines));
    }

    /** What a weapon does when struck with, under its level: nothing for the other items. */
    protected void appendWeaponTooltip(List<Component> lines) {
    }

    private static Component effectLine(Characteristic characteristic, String value) {
        // like in Dofus, the AP, MP and range by their short name: "+1 PA"
        String key = switch (characteristic) {
            case ACTION_POINTS, MOVEMENT_POINTS, RANGE -> "dofuscraft.characteristics.short." + characteristic.getName();
            default -> characteristic.getTranslationKey();
        };
        return Component.literal(value + (characteristic.isPercent() ? "% " : " "))
                .append(Component.translatable(key).withStyle(characteristic.getColor()));
    }

    private static String signed(int value) {
        return value < 0 ? String.valueOf(value) : "+" + value;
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
