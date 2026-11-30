package com.dofuscraft;

import com.dofuscraft.particle.ShockwaveParticle;
import com.dofuscraft.particle.ShockwaveParticleEffect;
import com.dofuscraft.particle.SnowstormParticleEffect;
import com.dofuscraft.particle.snowstorm.SnowstormEffects;
import com.dofuscraft.particle.snowstorm.SnowstormEmitter;
import com.dofuscraft.particle.snowstorm.SnowstormParticleRenderer;
import com.dofuscraft.render.effect.ScreenShake;
import com.dofuscraft.render.effect.Shockwaves;
import com.dofuscraft.render.item.BowSpellItemRendering;
import net.fabricmc.api.ClientModInitializer;
import net.fabricmc.api.EnvType;
import net.fabricmc.api.Environment;
import net.fabricmc.fabric.api.client.event.lifecycle.v1.ClientTickEvents;
import net.fabricmc.fabric.api.client.particle.v1.ParticleFactoryRegistry;
import net.fabricmc.fabric.api.client.particle.v1.ParticleRendererRegistry;
import net.fabricmc.fabric.api.client.rendering.v1.world.WorldRenderContext;
import net.fabricmc.fabric.api.client.rendering.v1.world.WorldRenderEvents;
import net.fabricmc.fabric.api.resource.ResourceManagerHelper;
import net.minecraft.client.MinecraftClient;
import net.minecraft.client.render.RenderLayer;
import net.minecraft.client.render.RenderLayers;
import net.minecraft.client.render.VertexConsumer;
import net.minecraft.client.render.VertexConsumerProvider;
import net.minecraft.client.util.math.MatrixStack;
import net.minecraft.resource.ResourceType;
import net.minecraft.util.math.Vec3d;
import org.joml.Matrix4f;

@Environment(EnvType.CLIENT)
public class DofusCraftClient implements ClientModInitializer {
	@Override
	public void onInitializeClient() {
		DofusEquipmentRendererRegistry.registerAll();
		DofusEntityRendererRegistry.registerAll();
		DofusBlockRendererRegistry.registerAll();
		// spells shot with a bow: their effects on the head of the arrow (their models: assets/dofuscraft/items)
		BowSpellItemRendering.registerAll();

		// Snowstorm (Blockbench) particle effects
		ResourceManagerHelper.get(ResourceType.CLIENT_RESOURCES).registerReloadListener(SnowstormEffects.INSTANCE);
		ParticleFactoryRegistry.getInstance().register(SnowstormParticleEffect.TYPE, new SnowstormEmitter.Factory());
		ParticleRendererRegistry.register(SnowstormParticleRenderer.SHEET, SnowstormParticleRenderer::new);

		// shockwaves: air distortion and screen shake (e.g. the royal gobball roar)
		ParticleFactoryRegistry.getInstance().register(ShockwaveParticleEffect.TYPE, new ShockwaveParticle.Factory());
		WorldRenderEvents.END_EXTRACTION.register(Shockwaves::extract);
		WorldRenderEvents.END_MAIN.register(Shockwaves::render);
		ClientTickEvents.END_CLIENT_TICK.register(client -> {
			if (client.world == null) {
				ScreenShake.clear();
				Shockwaves.clear();
			} else if (!client.isPaused()) {
				ScreenShake.tick();
				Shockwaves.tick();
			}
		});

		WorldRenderEvents.BEFORE_TRANSLUCENT.register(DofusCraftClient::renderSpellTelegraph);
	}

	// where the spell in hand would land: a disc on the ground
	private static void renderSpellTelegraph(WorldRenderContext context) {
		var player = MinecraftClient.getInstance().player;
		if (player == null) {
			return;
		}

		var telegraphEntity = ((SpellTelegraphAccessor)player).dofuscraft$getSpellTelegraph();
		if (telegraphEntity == null) {
			return;
		}

		// the world is drawn around the camera, the view rotation is applied apart
		Vec3d transformedPosition = telegraphEntity.getEntityPos().subtract(context.worldState().cameraRenderState.pos);
		MatrixStack matrixStack = context.matrices();
		matrixStack.push();
		matrixStack.translate(transformedPosition.x, transformedPosition.y, transformedPosition.z);
		Matrix4f positionMatrix = matrixStack.peek().getPositionMatrix();

		RenderLayer layer = RenderLayers.debugTriangleFan();
		VertexConsumer buffer = context.consumers().getBuffer(layer);
		buffer.vertex(positionMatrix, 0, 0.02f, 0).color(0f, 1f, 0f, 1f);
		for (double i = Math.PI; i >= -Math.PI; i -= Math.PI / 20) {
			var target = new Vec3d(Math.cos(i), 0.02f, Math.sin(i)).multiply(0.5).toVector3f();
			buffer.vertex(positionMatrix, target.x, target.y, target.z).color(0f, 1f, 0f, 0.5f);
		}
		matrixStack.pop();
		// a fan of its own: drawn before anything else is added to it
		if (context.consumers() instanceof VertexConsumerProvider.Immediate immediate) {
			immediate.draw(layer);
		}
	}
}
