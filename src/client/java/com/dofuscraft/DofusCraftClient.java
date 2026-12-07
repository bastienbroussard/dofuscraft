package com.dofuscraft;

import com.dofuscraft.SmallTooltip;
import com.dofuscraft.entity.TelegraphEntity;
import com.dofuscraft.particle.ShockwaveParticle;
import com.dofuscraft.particle.ShockwaveParticleEffect;
import com.dofuscraft.particle.SnowstormParticleEffect;
import com.dofuscraft.particle.snowstorm.SnowstormEffects;
import com.dofuscraft.particle.snowstorm.SnowstormEmitter;
import com.dofuscraft.particle.snowstorm.SnowstormParticleRenderer;
import com.dofuscraft.render.effect.DamageNumbers;
import com.dofuscraft.render.effect.ScreenShake;
import com.dofuscraft.render.effect.Shockwaves;
import com.dofuscraft.render.entity.MobLabels;
import com.dofuscraft.render.hud.FightHud;
import com.dofuscraft.render.hud.HealthHud;
import com.dofuscraft.render.hud.PointsHud;
import com.dofuscraft.render.hud.PointsLossHud;
import com.dofuscraft.render.item.BowSpellItemRendering;
import com.dofuscraft.mixin.client.ContainerScreenAccessor;
import com.dofuscraft.render.screen.CharacteristicsPanel;
import com.dofuscraft.render.screen.ClientSmallTooltip;
import com.dofuscraft.render.screen.WorkshopScreen;
import com.dofuscraft.registry.DofusMenuRegistry;
import com.dofuscraft.workshop.WorkshopMenu;
import com.dofuscraft.spell.SpellTooltip;
import com.mojang.blaze3d.vertex.PoseStack;
import net.fabricmc.api.ClientModInitializer;
import net.fabricmc.api.EnvType;
import net.fabricmc.api.Environment;
import net.fabricmc.fabric.api.client.event.lifecycle.v1.ClientTickEvents;
import net.fabricmc.fabric.api.client.particle.v1.ParticleGroupRegistry;
import net.fabricmc.fabric.api.client.particle.v1.ParticleProviderRegistry;
import net.fabricmc.fabric.api.client.rendering.v1.ClientTooltipComponentCallback;
import net.fabricmc.fabric.api.client.rendering.v1.hud.HudElementRegistry;
import net.fabricmc.fabric.api.client.rendering.v1.hud.VanillaHudElements;
import net.fabricmc.fabric.api.client.rendering.v1.level.LevelRenderContext;
import net.fabricmc.fabric.api.client.rendering.v1.level.LevelRenderEvents;
import net.fabricmc.fabric.api.client.screen.v1.ScreenEvents;
import net.fabricmc.fabric.api.client.screen.v1.ScreenMouseEvents;
import net.fabricmc.fabric.api.resource.ResourceManagerHelper;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.screens.MenuScreens;
import net.minecraft.client.gui.screens.inventory.InventoryScreen;
import net.minecraft.client.player.LocalPlayer;
import net.minecraft.client.renderer.rendertype.RenderTypes;
import net.minecraft.resources.Identifier;
import net.minecraft.server.packs.PackType;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.inventory.MenuType;
import net.minecraft.world.phys.HitResult;
import net.minecraft.world.phys.Vec3;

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

		ClientTickEvents.END_CLIENT_TICK.register(DofusCraftClient::updateSpellTelegraph);
		LevelRenderEvents.COLLECT_SUBMITS.register(DofusCraftClient::renderSpellTelegraph);

		// the tooltips of the Dofus items, smaller under their name, the damage of the spells with the characteristics of the
		// player reading them
		ClientTooltipComponentCallback.EVENT.register(data -> data instanceof SmallTooltip tooltip ? new ClientSmallTooltip(tooltip) : null);
		SpellTooltip.viewer = () -> Minecraft.getInstance().player;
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
		PointsLossHud.register();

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

	// a spell in the main hand: where it would land, the block looked at
	private static void updateSpellTelegraph(Minecraft client) {
		LocalPlayer player = client.player;
		if (player == null) {
			return;
		}
		var accessor = (SpellTelegraphAccessor) player;
		if (!(player.getItemInHand(InteractionHand.MAIN_HAND).getItem() instanceof SpellItem)) {
			accessor.dofuscraft$setSpellTelegraph(null);
			return;
		}
		if (client.getCameraEntity() == null || client.level == null) {
			return;
		}
		HitResult hit = client.getCameraEntity().pick(1000, 1, false);
		if (hit.getType() == HitResult.Type.BLOCK) {
			var telegraphEntity = accessor.dofuscraft$getSpellTelegraph();
			if (telegraphEntity == null) {
				telegraphEntity = new TelegraphEntity(player.level(), player);
				accessor.dofuscraft$setSpellTelegraph(telegraphEntity);
				player.level().addFreshEntity(telegraphEntity);
			}
			telegraphEntity.absSnapTo(hit.getLocation().x, (int) hit.getLocation().y, hit.getLocation().z);
		}
	}

	// where the spell in hand would land: a disc on the ground
	private static void renderSpellTelegraph(LevelRenderContext context) {
		var player = Minecraft.getInstance().player;
		if (player == null) {
			return;
		}

		var telegraphEntity = ((SpellTelegraphAccessor)player).dofuscraft$getSpellTelegraph();
		if (telegraphEntity == null) {
			return;
		}

		// the world is drawn around the camera, the view rotation is applied apart
		Vec3 transformedPosition = telegraphEntity.position().subtract(context.levelState().cameraRenderState.pos);
		PoseStack matrixStack = context.poseStack();
		matrixStack.pushPose();
		matrixStack.translate(transformedPosition.x, transformedPosition.y, transformedPosition.z);
		context.submitNodeCollector().submitCustomGeometry(matrixStack, RenderTypes.debugTriangleFan(), (pose, buffer) -> {
			buffer.addVertex(pose, 0, 0.02f, 0).setColor(0f, 1f, 0f, 1f);
			for (double i = Math.PI; i >= -Math.PI; i -= Math.PI / 20) {
				var target = new Vec3(Math.cos(i), 0.02f, Math.sin(i)).scale(0.5).toVector3f();
				buffer.addVertex(pose, target.x, target.y, target.z).setColor(0f, 1f, 0f, 0.5f);
			}
		});
		matrixStack.popPose();
	}
}
