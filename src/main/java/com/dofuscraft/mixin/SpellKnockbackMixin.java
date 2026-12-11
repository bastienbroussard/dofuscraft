package com.dofuscraft.mixin;

import com.dofuscraft.spell.SpellDamage;
import com.llamalad7.mixinextras.injector.v2.WrapWithCondition;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.entity.LivingEntity;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;

/** The damage of a spell doesn't knock back: the spells which push in Dofus do it themselves, the others hit in place. */
@Mixin(LivingEntity.class)
public abstract class SpellKnockbackMixin {
    @WrapWithCondition(method = "dealDefaultKnockback", at = @At(value = "INVOKE",
            target = "Lnet/minecraft/world/entity/LivingEntity;knockback(DDDLnet/minecraft/world/damagesource/DamageSource;F)V"))
    private boolean dofuscraft$noSpellKnockback(LivingEntity entity, double power, double xd, double zd, DamageSource source, float damage) {
        return !SpellDamage.isHurting();
    }
}
