package com.dofuscraft;

import com.dofuscraft.dungeon.Dungeons;
import com.dofuscraft.fight.Fights;
import com.dofuscraft.fight.MovementPoints;
import com.dofuscraft.network.BuyCharacteristicPayload;
import com.dofuscraft.network.DamageNumberPayload;
import com.dofuscraft.network.ResetCharacteristicsPayload;
import com.dofuscraft.network.ScaledParticlesPayload;
import com.dofuscraft.network.SpellGesturePayload;
import com.dofuscraft.particle.ShockwaveParticleEffect;
import com.dofuscraft.particle.SnowstormParticleEffect;
import com.dofuscraft.registry.DofusAttributeRegistry;
import com.dofuscraft.registry.DofusBlockRegistry;
import com.dofuscraft.registry.DofusEffectRegistry;
import com.dofuscraft.registry.DofusEntityRegistry;
import com.dofuscraft.registry.DofusItemRegistry;
import com.dofuscraft.registry.DofusMenuRegistry;
import com.dofuscraft.registry.DofusSoundEventRegistry;
import com.dofuscraft.registry.DofusSpawnEggs;
import com.dofuscraft.registry.DofusWoodRegistry;
import com.dofuscraft.spell.ActionPoints;
import com.dofuscraft.spell.CreatureStates;
import com.dofuscraft.spell.Erosion;
import com.dofuscraft.spell.IopSpells;
import com.dofuscraft.spell.PushDamage;
import com.dofuscraft.spell.RogueSpells;
import com.dofuscraft.spell.XelorSpells;
import com.dofuscraft.wood.VanillaWood;
import net.fabricmc.api.ModInitializer;
import net.fabricmc.fabric.api.networking.v1.PayloadTypeRegistry;
import net.fabricmc.fabric.api.networking.v1.ServerPlayNetworking;
import net.minecraft.core.Registry;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.resources.Identifier;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;


public class DofusCraft implements ModInitializer {
	public static final String MOD_ID = "dofuscraft";
    public static final Logger LOGGER = LoggerFactory.getLogger("dofuscraft");


	@Override
	public void onInitialize() {
		// first: the characteristics are attributes of the players, made as soon as anything needs them
		DofusAttributeRegistry.registerAll();
		DofusSoundEventRegistry.registerAll();
		DofusEffectRegistry.registerAll();
		// also on a dedicated server, where nothing else loads the item registry
		DofusItemRegistry.registerAll();
		DofusEquipment.register();
		// the weapon worn, held in the hand in place of the item of the hotbar
		WeaponHolding.register();
		DofusBlockRegistry.registerAll();
		DofusWoodRegistry.registerAll();
		// the workshops of the jobs: their menus and their recipes
		DofusMenuRegistry.registerAll();
		DofusEntityRegistry.registerAttributes();
		// a spawn egg for each mob, in the creative tab of the spawn eggs
		DofusSpawnEggs.registerAll();
		// the characteristics of the players, from their equipment and their level
		EquipmentCharacteristics.register();
		// the Baguette Rikiki, which makes its player tiny
		Miniature.register();
		PlayerLevel.register();

		// particles
		Registry.register(BuiltInRegistries.PARTICLE_TYPE, Identifier.fromNamespaceAndPath(MOD_ID, "snowstorm"), SnowstormParticleEffect.TYPE);
		Registry.register(BuiltInRegistries.PARTICLE_TYPE, Identifier.fromNamespaceAndPath(MOD_ID, "shockwave"), ShockwaveParticleEffect.TYPE);

		// network
		PayloadTypeRegistry.clientboundPlay().register(DamageNumberPayload.TYPE, DamageNumberPayload.CODEC);
		// particles made at another size than the normal one, see ParticleScale
		PayloadTypeRegistry.clientboundPlay().register(ScaledParticlesPayload.TYPE, ScaledParticlesPayload.CODEC);
		PayloadTypeRegistry.clientboundPlay().register(SpellGesturePayload.TYPE, SpellGesturePayload.CODEC);
		PayloadTypeRegistry.serverboundPlay().register(BuyCharacteristicPayload.TYPE, BuyCharacteristicPayload.CODEC);
		ServerPlayNetworking.registerGlobalReceiver(BuyCharacteristicPayload.TYPE, BuyCharacteristicPayload::receive);
		PayloadTypeRegistry.serverboundPlay().register(ResetCharacteristicsPayload.TYPE, ResetCharacteristicsPayload.CODEC);
		ServerPlayNetworking.registerGlobalReceiver(ResetCharacteristicsPayload.TYPE, ResetCharacteristicsPayload::receive);

		// spells cost action points, the experience of Minecraft is no longer spent
		ActionPoints.register();
		Erosion.register();
		IopSpells.register();
		RogueSpells.register();
		XelorSpells.register();
		CreatureStates.register();
		PushDamage.register();
		VanillaExperience.register();
		// no mobs of Minecraft, those of Dofus take their place
		VanillaMobs.register();
		// no wood of Minecraft, the ash and the chestnut take its place
		VanillaWood.register();
		// no ores nor fish of Minecraft that Dofus does not have
		VanillaResources.register();
		// the health comes back on its own, whatever the hunger
		HealthRegeneration.register();
		Fights.register();
		MovementPoints.register();
		// the rooms of the dungeons: their mobs, their doors
		Dungeons.register();
		HealCommand.register();
	}
}