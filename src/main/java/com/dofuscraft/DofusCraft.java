package com.dofuscraft;

import com.dofuscraft.network.DamageNumberPayload;
import com.dofuscraft.particle.ShockwaveParticleEffect;
import com.dofuscraft.particle.SnowstormParticleEffect;
import com.dofuscraft.registry.DofusAttributeRegistry;
import com.dofuscraft.registry.DofusBlockRegistry;
import com.dofuscraft.registry.DofusEntityRegistry;
import com.dofuscraft.registry.DofusItemRegistry;
import com.dofuscraft.registry.DofusSoundEventRegistry;
import com.dofuscraft.spell.ActionPoints;
import net.fabricmc.api.ModInitializer;
import net.fabricmc.fabric.api.networking.v1.PayloadTypeRegistry;
import net.minecraft.core.Registry;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.resources.Identifier;
import net.minecraft.world.entity.ai.attributes.Attribute;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

import java.util.HashMap;
import java.util.Map;

public class DofusCraft implements ModInitializer {
	public static final String MOD_ID = "dofuscraft";
    public static final Logger LOGGER = LoggerFactory.getLogger("dofuscraft");

	public static final Map<Characteristic, Attribute> ATTRIBUTES = new HashMap<>();

	@Override
	public void onInitialize() {
		// first: the attributes of the players are made as soon as anything needs them
		DofusAttributeRegistry.registerAll();
		DofusSoundEventRegistry.registerAll();
		// also on a dedicated server, where nothing else loads the item registry
		DofusItemRegistry.registerAll();
		DofusEquipment.register();
		DofusBlockRegistry.registerAll();
		DofusEntityRegistry.registerAttributes();
		// register characteristic attributes
		/*for (var characteristic : Characteristic.values()) {
			var attribute = new ClampedEntityAttribute(characteristic.getTranslationKey(), 0, 0, Integer.MAX_VALUE);
			ATTRIBUTES.put(characteristic, attribute);
			Registry.register(Registries.ATTRIBUTE, characteristic.getName(), attribute);
		}*/

		// particles
		Registry.register(BuiltInRegistries.PARTICLE_TYPE, Identifier.fromNamespaceAndPath(MOD_ID, "snowstorm"), SnowstormParticleEffect.TYPE);
		Registry.register(BuiltInRegistries.PARTICLE_TYPE, Identifier.fromNamespaceAndPath(MOD_ID, "shockwave"), ShockwaveParticleEffect.TYPE);

		// network
		PayloadTypeRegistry.clientboundPlay().register(DamageNumberPayload.TYPE, DamageNumberPayload.CODEC);

		// spells cost action points, the experience of Minecraft is no longer spent
		ActionPoints.register();
		VanillaExperience.register();
	}
}