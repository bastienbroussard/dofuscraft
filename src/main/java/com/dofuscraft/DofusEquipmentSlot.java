package com.dofuscraft;

import com.dofuscraft.fight.Fights;
import net.minecraft.resources.Identifier;
import net.minecraft.world.Container;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.inventory.Slot;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.gameevent.GameEvent;

import java.util.Iterator;

public class DofusEquipmentSlot extends Slot {
    public static final Identifier EMPTY_HAT_SLOT_TEXTURE = Identifier.fromNamespaceAndPath(DofusCraft.MOD_ID, "container/slot/hat");
    public static final Identifier EMPTY_CLOAK_SLOT_TEXTURE = Identifier.fromNamespaceAndPath(DofusCraft.MOD_ID, "container/slot/cloak");
    public static final Identifier EMPTY_AMULET_SLOT_TEXTURE = Identifier.fromNamespaceAndPath(DofusCraft.MOD_ID, "container/slot/amulet");
    public static final Identifier EMPTY_RING_SLOT_TEXTURE = Identifier.fromNamespaceAndPath(DofusCraft.MOD_ID, "container/slot/ring");
    public static final Identifier EMPTY_BELT_SLOT_TEXTURE = Identifier.fromNamespaceAndPath(DofusCraft.MOD_ID, "container/slot/belt");
    public static final Identifier EMPTY_BOOTS_SLOT_TEXTURE = Identifier.fromNamespaceAndPath(DofusCraft.MOD_ID, "container/slot/boots");
    public static final Identifier EMPTY_WEAPON_SLOT_TEXTURE = Identifier.fromNamespaceAndPath(DofusCraft.MOD_ID, "container/slot/weapon");
    public static final Identifier EMPTY_SHIELD_SLOT_TEXTURE = Identifier.fromNamespaceAndPath(DofusCraft.MOD_ID, "container/slot/shield");
    public static final Identifier EMPTY_DOFUS_SLOT_TEXTURE = Identifier.fromNamespaceAndPath(DofusCraft.MOD_ID, "container/slot/dofus");

    private final Player owner;

    @Override
    public String toString() {
        return super.toString();
    }

    private final DofusEquipmentType slotType;

    public DofusEquipmentSlot(Container inventory, Player owner, int index, int x, int y, DofusEquipmentType slotType) {
        super(inventory, index, x, y);
        this.owner = owner;
        this.slotType = slotType;
    }

    @Override
    public void setByPlayer(ItemStack stack, ItemStack previousStack) {
        super.setByPlayer(stack, previousStack);
        if (this.hasItem()) {
            var item = (DofusEquipmentItem) stack.getItem();
            this.owner.level().playSound(null, this.owner.getX(), this.owner.getY(), this.owner.getZ(),
                    item.getEquipSound(), this.owner.getSoundSource(), 1.0f, 1.0f);
            this.owner.gameEvent(GameEvent.EQUIP);
        }
        else {
            this.owner.gameEvent(GameEvent.UNEQUIP);
        }
    }

    @Override
    public int getMaxStackSize() {
        return 1;
    }

    /**
     * Like in Dofus, the equipment can't be changed in a fight: its slots greyed out (see AbstractContainerScreenMixin),
     * nothing taken from them nor put in them, the Baguette Rikiki neither (see Miniature). Known by the client too.
     */
    public boolean isLocked() {
        return Fights.isInFight(this.owner);
    }

    @Override
    public boolean isHighlightable() {
        return !this.isLocked();
    }

    /** The Baguette Rikiki can't be taken off where its tiny player wouldn't fit at his size (see Miniature). */
    @Override
    public boolean mayPickup(Player player) {
        if (this.isLocked()) {
            return false;
        }
        if (this.slotType == DofusEquipmentType.WEAPON && this.getItem().getItem() instanceof RikikiWandItem
                && !Miniature.canTakeOff(this.owner)) {
            return false;
        }
        return super.mayPickup(player);
    }

    @Override
    public boolean mayPlace(ItemStack stack) {
        if (this.isLocked()) {
            return false;
        }
        var item = stack.getItem();
        if (item instanceof DofusEquipmentItem dofusEquipmentItem) {
            if (dofusEquipmentItem.getType() != this.slotType) {
                return false;
            }
            // like in Dofus, only from its level
            if (PlayerLevel.getLevel(this.owner) < dofusEquipmentItem.getLevel()) {
                return false;
            }
            // like in Dofus, an item of a set can't be worn twice: not the same ring on both hands
            if (dofusEquipmentItem.getItemSet() != null && this.slotType == DofusEquipmentType.RING) {
                int otherRing = this.getContainerSlot() == DofusEquipment.SECOND_RING ? DofusEquipmentType.RING.getId() : DofusEquipment.SECOND_RING;
                return DofusEquipment.get(this.owner, otherRing).getItem() != item;
            }
            // nor the same Dofus twice
            if (this.slotType == DofusEquipmentType.DOFUS) {
                for (int slot = DofusEquipment.FIRST_DOFUS; slot < DofusEquipment.FIRST_DOFUS + DofusEquipment.DOFUS_SLOTS; slot++) {
                    if (slot != this.getContainerSlot() && DofusEquipment.get(this.owner, slot).getItem() == item) {
                        return false;
                    }
                }
            }
            // like in Dofus, no shield with a weapon held in both hands
            if (this.slotType == DofusEquipmentType.WEAPON && dofusEquipmentItem.isTwoHanded()) {
                return DofusEquipment.get(this.owner, DofusEquipment.SHIELD).isEmpty();
            }
            if (this.slotType == DofusEquipmentType.SHIELD) {
                return !(DofusEquipment.get(this.owner, DofusEquipment.WEAPON).getItem() instanceof DofusEquipmentItem weapon && weapon.isTwoHanded());
            }
            return true;
        }
        else {
            return false;
        }
    }

    /**
     * What the creative inventory put there, on the server (see ServerGamePacketListenerMixin): its client changes the
     * slot itself, then tells it. Only what a click could do there, the rest refused.
     */
    public void setByCreative(Player player, ItemStack stack) {
        // told again as he opens it, or as the server rolled the effects of the stack
        if (ItemStack.matches(stack, this.getItem())) {
            return;
        }
        boolean free = !this.hasItem() || this.mayPickup(player);
        if (free && (stack.isEmpty() || stack.getCount() <= this.getMaxStackSize() && this.mayPlace(stack))) {
            this.setByPlayer(stack);
        }
    }

    @Override
    public Identifier getNoItemIcon() {
        Identifier textureIdentifier = null;
        switch (this.slotType) {
            case HAT -> textureIdentifier = EMPTY_HAT_SLOT_TEXTURE;
            case CLOAK -> textureIdentifier = EMPTY_CLOAK_SLOT_TEXTURE;
            case AMULET -> textureIdentifier = EMPTY_AMULET_SLOT_TEXTURE;
            case RING -> textureIdentifier = EMPTY_RING_SLOT_TEXTURE;
            case BELT -> textureIdentifier = EMPTY_BELT_SLOT_TEXTURE;
            case BOOTS -> textureIdentifier = EMPTY_BOOTS_SLOT_TEXTURE;
            case WEAPON -> textureIdentifier = EMPTY_WEAPON_SLOT_TEXTURE;
            case SHIELD -> textureIdentifier = EMPTY_SHIELD_SLOT_TEXTURE;
            case DOFUS -> textureIdentifier = EMPTY_DOFUS_SLOT_TEXTURE;
        }
        return textureIdentifier;
    }
}
