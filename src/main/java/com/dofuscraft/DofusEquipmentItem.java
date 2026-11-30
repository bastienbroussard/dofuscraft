package com.dofuscraft;

import net.minecraft.component.DataComponentTypes;
import net.minecraft.component.type.NbtComponent;
import net.minecraft.component.type.TooltipDisplayComponent;
import net.minecraft.item.Item;
import net.minecraft.item.ItemStack;
import net.minecraft.item.tooltip.TooltipType;
import net.minecraft.nbt.NbtCompound;
import net.minecraft.registry.entry.RegistryEntry;
import net.minecraft.sound.SoundEvent;
import net.minecraft.text.MutableText;
import net.minecraft.text.PlainTextContent;
import net.minecraft.text.Text;
import net.minecraft.util.Formatting;
import org.jetbrains.annotations.Nullable;

import java.util.List;
import java.util.function.Consumer;

public class DofusEquipmentItem extends Item {
    // the values rolled for its effects when crafted, in the custom data of the stack (its NBT before 1.20.5, moved
    // there as it is by Minecraft)
    public static final String ROLLED_EFFECTS = "effects";

    private final DofusEquipmentType type;
    private final int level;
    private final List<EquipmentEffect> effects;
    private final SoundEvent equipSound;

    public DofusEquipmentItem(Item.Settings settings, DofusEquipmentType type, int level, List<EquipmentEffect> effects, RegistryEntry<SoundEvent> equipSound) {
        super(settings.maxCount(1));
        this.type = type;
        this.level = level;
        this.effects = effects;
        this.equipSound = equipSound.value();
    }

    @Override
    public void appendTooltip(ItemStack stack, Item.TooltipContext context, TooltipDisplayComponent displayComponent,
                              Consumer<Text> tooltip, TooltipType type) {
        tooltip.accept(Text.translatable("item.modifiers." + this.type.getName()).formatted(Formatting.GRAY));

        var effectsNbt = getRolledEffects(stack);
        for (var effect : this.effects) {
            var characteristic = effect.getEffect();
            var key = characteristic.getTranslationKey();

            String value;
            if (effectsNbt == null) {
                // item doesn't have nbt: we display possible values
                if (effect.getMinValue() == effect.getMaxValue()) {
                    value = String.valueOf(effect.getMinValue());
                }
                else {
                    value = effect.getMinValue() + "-" + effect.getMaxValue();
                }
            }
            else {
                // item does have nbt: we display its value
                value = String.valueOf(effectsNbt.getInt(characteristic.getName(), 0));
            }

            var text = MutableText.of(new PlainTextContent.Literal("+" + value + " "))
                    .append(Text.translatable(key)
                    .formatted(characteristic.getColor()));

            tooltip.accept(text);
        }
    }

    /** The values rolled for the effects of a stack, by name, or null if it has none (not crafted). */
    @Nullable
    public static NbtCompound getRolledEffects(ItemStack stack) {
        NbtComponent data = stack.get(DataComponentTypes.CUSTOM_DATA);
        return data != null ? data.copyNbt().getCompound(ROLLED_EFFECTS).orElse(null) : null;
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
