package com.dofuscraft;

import com.dofuscraft.SmallTooltip;
import com.dofuscraft.DofusEquipmentItem;
import com.mojang.blaze3d.platform.InputConstants;
import com.dofuscraft.network.ScaledParticlesPayload;
import com.dofuscraft.particle.ParticleScale;
import com.dofuscraft.particle.ShockwaveParticle;
import com.dofuscraft.particle.ShockwaveParticleEffect;
import com.dofuscraft.particle.SnowstormParticleEffect;
import com.dofuscraft.particle.snowstorm.SnowstormEffects;
import com.dofuscraft.particle.snowstorm.SnowstormEmitter;
import com.dofuscraft.particle.snowstorm.SnowstormParticleRenderer;
import com.dofuscraft.render.effect.DamageNumbers;
import com.dofuscraft.render.effect.DustFog;
import com.dofuscraft.render.effect.ScreenShake;
import com.dofuscraft.render.effect.BombWallRenderer;
import com.dofuscraft.render.effect.LaserRenderer;
import com.dofuscraft.render.effect.SpellTelegraph;
import com.dofuscraft.render.effect.Shockwaves;
import com.dofuscraft.render.effect.SunbeamRenderer;
import com.dofuscraft.render.effect.WebThreadRenderer;
import com.dofuscraft.render.effect.ZoneMarkRenderer;
import com.dofuscraft.render.entity.MobLabels;
import com.dofuscraft.render.hud.FightHud;
import com.dofuscraft.render.hud.HealthHud;
import com.dofuscraft.render.hud.PointsHud;
import com.dofuscraft.render.hud.StatesHud;
import com.dofuscraft.render.hud.SunGlare;
import com.dofuscraft.render.hud.WeaponCell;
import com.dofuscraft.render.item.BowSpellItemRendering;
import com.dofuscraft.mixin.client.ContainerScreenAccessor;
import com.dofuscraft.render.player.SpellGestures;
import com.dofuscraft.render.screen.CharacteristicsPanel;
import com.dofuscraft.render.screen.ClientSmallTooltip;
import com.dofuscraft.render.screen.WorkshopScreen;
import com.dofuscraft.registry.DofusMenuRegistry;
import com.dofuscraft.workshop.WorkshopMenu;
import com.dofuscraft.spell.SpellTooltip;
import net.fabricmc.api.ClientModInitializer;
import net.fabricmc.api.EnvType;
import net.fabricmc.api.Environment;
import net.fabricmc.fabric.api.client.event.lifecycle.v1.ClientTickEvents;
import net.fabricmc.fabric.api.client.networking.v1.ClientPlayNetworking;
import net.fabricmc.fabric.api.client.particle.v1.ParticleGroupRegistry;
import net.fabricmc.fabric.api.client.particle.v1.ParticleProviderRegistry;
import net.fabricmc.fabric.api.client.rendering.v1.ClientTooltipComponentCallback;
import net.fabricmc.fabric.api.client.rendering.v1.hud.HudElementRegistry;
import net.fabricmc.fabric.api.client.rendering.v1.hud.VanillaHudElements;
import net.fabricmc.fabric.api.client.rendering.v1.level.LevelRenderEvents;
import net.fabricmc.fabric.api.client.screen.v1.ScreenEvents;
import net.fabricmc.fabric.api.client.screen.v1.ScreenMouseEvents;
import net.fabricmc.fabric.api.resource.ResourceManagerHelper;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.screens.MenuScreens;
import net.minecraft.client.gui.screens.inventory.InventoryScreen;
import net.minecraft.resources.Identifier;
import net.minecraft.server.packs.PackType;
import net.minecraft.world.inventory.MenuType;

@Environment(EnvType.CLIENT)
public class DofusCraftClient implements ClientModInitializer {
	@Override
	public void onInitializeClient() {
		DofusEquipmentRendererRegistry.registerAll();
		DofusEntityRendererRegistry.registerAll();
		DofusBlockRendererRegistry.registerAll();
		DofusWoodRendering.registerAll();
		// spells shot with a bow: their effects on the head of the arrow (their models: assets/dofuscraft/items)
		BowSpellItemRendering.registerAll();

		// the screens of the workshops of the jobs
		for (MenuType<WorkshopMenu> workshop : DofusMenuRegistry.workshops()) {
			MenuScreens.register(workshop, WorkshopScreen::new);
		}

		// Snowstorm (Blockbench) particle effects
		ResourceManagerHelper.get(PackType.CLIENT_RESOURCES).registerReloadListener(SnowstormEffects.INSTANCE);
		ParticleProviderRegistry.getInstance().register(SnowstormParticleEffect.TYPE, new SnowstormEmitter.Factory());
		ParticleGroupRegistry.register(SnowstormParticleRenderer.SHEET, SnowstormParticleRenderer::new);
		// particles sent by the server made at another size than the normal one (see ParticleScale)
		ClientPlayNetworking.registerGlobalReceiver(ScaledParticlesPayload.TYPE, (payload, context) -> ParticleScale.run(payload.scale(),
				() -> context.player().connection.handleParticleEvent(payload.particles())));

		// shockwaves: air distortion and screen shake (e.g. the royal gobball roar)
		ParticleProviderRegistry.getInstance().register(ShockwaveParticleEffect.TYPE, new ShockwaveParticle.Factory());
		LevelRenderEvents.END_EXTRACTION.register(Shockwaves::extract);
		LevelRenderEvents.END_MAIN.register(Shockwaves::render);
		ClientTickEvents.END_CLIENT_TICK.register(client -> {
			if (client.level == null) {
				ScreenShake.clear();
				Shockwaves.clear();
			} else if (!client.isPaused()) {
				ScreenShake.tick();
				Shockwaves.tick();
			}
		});

		// where the spell in the hand would be cast, on the ground
		SpellTelegraph.register();
		// the walls of fire between the bombs of the Rogues
		BombWallRenderer.register();
		// the laser of the Kankreblath, and the sunlight its ring gathers
		LaserRenderer.register();
		SunbeamRenderer.register();
		// the zones the spells of the mobs are about to strike, and the thread of the arachnausea
		ZoneMarkRenderer.register();
		WebThreadRenderer.register();
		// the Iop planting his sword in the ground for Pression
		SpellGestures.register();

		// the tooltips of the Dofus items, smaller under their name, the damage of the spells with the characteristics of the
		// player reading them
		ClientTooltipComponentCallback.EVENT.register(data -> data instanceof SmallTooltip tooltip ? new ClientSmallTooltip(tooltip) : null);
		SpellTooltip.viewer = () -> Minecraft.getInstance().player;
		// like in Dofus 3, Ctrl held for the theoretical effects of the equipment, in the screens too where the keys of
		// Minecraft are not told: read from the keyboard
		DofusEquipmentItem.showTheoretical = () -> InputConstants.isKeyDown(InputConstants.KEY_LCONTROL)
				|| InputConstants.isKeyDown(InputConstants.KEY_RCONTROL);
		// the "+" of the characteristics panel at the left of the inventory, and no item dropped by a click on it
		ScreenEvents.AFTER_INIT.register((client, screen, width, height) -> {
			if (screen instanceof InventoryScreen) {
				ScreenMouseEvents.allowMouseClick(screen).register((current, event) -> {
					ContainerScreenAccessor container = (ContainerScreenAccessor) current;
					return client.player == null || !CharacteristicsPanel.mouseClicked(client.player, container.dofuscraft$getLeftPos(),
							container.dofuscraft$getTopPos(), container.dofuscraft$getImageHeight(), event);
				});
			}
		});

		// the weapon worn, in a cell at the left of the hotbar, picked with ² (AZERTY)
		WeaponCell.register();

		// the action and movement points, in place of the experience bar
		PointsHud.register();
		ClientTickEvents.END_CLIENT_TICK.register(PointsHud::tick);
		// and the health in health points above them, instead of the hearts
		HealthHud.register();
		ClientTickEvents.END_CLIENT_TICK.register(HealthHud::tick);
		// the fight mode: crossed swords at their left, and the jingle of Dofus as a fight starts
		FightHud.register();
		ClientTickEvents.END_CLIENT_TICK.register(FightHud::tick);
		// the points taken off by a spell: how many and for how long, on the icons of their effects
		StatesHud.register();
		ClientTickEvents.END_CLIENT_TICK.register(StatesHud::tick);
		// and the range lost to the dust of the dustmight, its dust in the eyes: a fog close around
		ClientTickEvents.END_CLIENT_TICK.register(DustFog::tick);
		// dazzled by the sunlight the ring of the Kankreblath gathers on him
		SunGlare.register();
		ClientTickEvents.END_CLIENT_TICK.register(SunGlare::tick);

		// the name and health of the mobs looked at or hurt
		ClientTickEvents.END_CLIENT_TICK.register(MobLabels::tick);
		// and the health they lose, popping out of them (sent by DofusMobEntity)
		DamageNumbers.register();
		ClientTickEvents.END_CLIENT_TICK.register(client -> {
			if (client.level == null) {
				DamageNumbers.clear();
			} else if (!client.isPaused()) {
				DamageNumbers.tick();
			}
		});
		// both drawn on the HUD over the world: sharp, and not distorted by the shockwaves
		HudElementRegistry.attachElementBefore(VanillaHudElements.MISC_OVERLAYS, Identifier.fromNamespaceAndPath(DofusCraft.MOD_ID, "mob_overlays"),
				(graphics, deltaTracker) -> {
					MobLabels.draw(graphics);
					DamageNumbers.draw(graphics);
				});
	}
}
