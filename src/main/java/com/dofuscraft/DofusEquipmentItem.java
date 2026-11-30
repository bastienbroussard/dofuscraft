package com.dofuscraft;

import net.minecraft.ChatFormatting;
import net.minecraft.core.Holder;
import net.minecraft.core.component.DataComponents;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.chat.Component;
import net.minecraft.network.chat.MutableComponent;
import net.minecraft.network.chat.contents.PlainTextContents;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.util.RandomSource;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.TooltipFlag;
import net.minecraft.world.item.component.CustomData;
import net.minecraft.world.item.component.TooltipDisplay;
import org.jetbrains.annotations.Nullable;

import java.util.List;
import java.util.function.Consumer;

public class DofusEquipmentItem extends Item {
    // the values rolled for its effects when crafted, in the custom data of the stack (its NBT before 1.20.5, moved
    // there as it is by Minecraft). Until then, its tooltip gives what they can be
    public static final String ROLLED_EFFECTS = "effects";

    private final DofusEquipmentType type;
    private final int level;
    private final List<EquipmentEffect> effects;
    private final SoundEvent equipSound;

    public DofusEquipmentItem(Item.Properties settings, DofusEquipmentType type, int level, List<EquipmentEffect> effects, Holder<SoundEvent> equipSound) {
        super(settings.stacksTo(1));
        this.type = type;
        this.level = level;
        this.effects = effects;
        this.equipSound = equipSound.value();
    }

    @Override
    public void appendHoverText(ItemStack stack, Item.TooltipContext context, TooltipDisplay displayComponent,
                              Consumer<Component> tooltip, TooltipFlag type) {
        tooltip.accept(Component.translatable("item.modifiers." + this.type.getName()).withStyle(ChatFormatting.GRAY));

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
                value = String.valueOf(effectsNbt.getIntOr(characteristic.getName(), 0));
            }

            var text = MutableComponent.create(new PlainTextContents.LiteralContents("+" + value + " "))
                    .append(Component.translatable(key)
                    .withStyle(characteristic.getColor()));

            tooltip.accept(text);
        }
    }

    /** Rolls its effects when crafted, on the server, which sends them to the client. */
    @Override
    public void onCraftedBy(ItemStack stack, Player player) {
        super.onCraftedBy(stack, player);
        if (!player.level().isClientSide()) {
            roll(stack, player.getRandom());
        }
    }

    /** Rolls the values of the effects of a stack between their minimum and maximum, unless already done. */
    public static void roll(ItemStack stack, RandomSource random) {
        if (!(stack.getItem() instanceof DofusEquipmentItem item) || getRolledEffects(stack) != null) {
            return;
        }
        CustomData.update(DataComponents.CUSTOM_DATA, stack, data -> {
            CompoundTag effects = new CompoundTag();
            for (EquipmentEffect effect : item.getEffects()) {
                effects.putInt(effect.getEffect().getName(), random.nextIntBetweenInclusive(effect.getMinValue(), effect.getMaxValue()));
            }
            data.put(ROLLED_EFFECTS, effects);
        });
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
