package com.dofuscraft;

import com.dofuscraft.particle.ShockwaveParticle;
import com.dofuscraft.particle.ShockwaveParticleEffect;
import com.dofuscraft.particle.SnowstormParticleEffect;
import com.dofuscraft.particle.snowstorm.SnowstormEffects;
import com.dofuscraft.particle.snowstorm.SnowstormEmitter;
import com.dofuscraft.render.effect.ScreenShake;
import com.dofuscraft.render.effect.Shockwaves;
import com.dofuscraft.render.item.BowSpellItemRendering;
import com.mojang.blaze3d.systems.RenderSystem;
import net.fabricmc.api.ClientModInitializer;
import net.fabricmc.api.EnvType;
import net.fabricmc.api.Environment;
import net.fabricmc.fabric.api.client.event.lifecycle.v1.ClientTickEvents;
import net.fabricmc.fabric.api.client.particle.v1.ParticleFactoryRegistry;
import net.fabricmc.fabric.api.client.rendering.v1.CoreShaderRegistrationCallback;
import net.fabricmc.fabric.api.client.rendering.v1.WorldRenderEvents;
import net.fabricmc.fabric.api.resource.ResourceManagerHelper;
import net.minecraft.client.MinecraftClient;
import net.minecraft.client.render.*;
import net.minecraft.client.util.math.MatrixStack;
import net.minecraft.resource.ResourceType;
import net.minecraft.util.Identifier;
import net.minecraft.util.math.RotationAxis;
import net.minecraft.util.math.Vec3d;
import org.joml.Matrix4f;
import software.bernie.geckolib.network.GeckoLibNetwork;

@Environment(EnvType.CLIENT)
public class DofusCraftClient implements ClientModInitializer {
	@Override
	public void onInitializeClient() {
		DofusEquipmentRendererRegistry.registerAll();
		DofusEntityRendererRegistry.registerAll();
		DofusBlockRendererRegistry.registerAll();
		// spells shot with a bow: a bow in the hand, their icon elsewhere
		BowSpellItemRendering.registerAll();
		GeckoLibNetwork.registerClientReceiverPackets();

		// Snowstorm (Blockbench) particle effects
		ResourceManagerHelper.get(ResourceType.CLIENT_RESOURCES).registerReloadListener(SnowstormEffects.INSTANCE);
		ParticleFactoryRegistry.getInstance().register(SnowstormParticleEffect.TYPE, new SnowstormEmitter.Factory());

		// shockwaves: air distortion and screen shake (e.g. the royal gobball roar)
		ParticleFactoryRegistry.getInstance().register(ShockwaveParticleEffect.TYPE, new ShockwaveParticle.Factory());
		CoreShaderRegistrationCallback.EVENT.register(context ->
				context.register(new Identifier(DofusCraft.MOD_ID, "shockwave"), VertexFormats.POSITION_TEXTURE, Shockwaves::setProgram));
		WorldRenderEvents.END.register(Shockwaves::render);
		ClientTickEvents.END_CLIENT_TICK.register(client -> {
			if (client.world == null) {
				ScreenShake.clear();
				Shockwaves.clear();
			} else if (!client.isPaused()) {
				ScreenShake.tick();
				Shockwaves.tick();
			}
		});

		WorldRenderEvents.END.register(context -> {
			var player = MinecraftClient.getInstance().player;
			if (player == null) {
				return;
			}

			var telegraphEntity = ((SpellTelegraphAccessor)player).dofuscraft$getSpellTelegraph();
			if (telegraphEntity == null) {
				return;
			}

			var camera = context.camera();
			var targetPosition = telegraphEntity.getPos();
			var transformedPosition = targetPosition.subtract(camera.getPos());

			MatrixStack matrixStack = new MatrixStack();
			matrixStack.multiply(RotationAxis.POSITIVE_X.rotationDegrees(camera.getPitch()));
			matrixStack.multiply(RotationAxis.POSITIVE_Y.rotationDegrees(camera.getYaw() + 180.0F));
			matrixStack.translate(transformedPosition.x, transformedPosition.y, transformedPosition.z);

			Matrix4f positionMatrix = matrixStack.peek().getPositionMatrix();
			Tessellator tessellator = Tessellator.getInstance();

			BufferBuilder buffer = tessellator.getBuffer();

			buffer.begin(VertexFormat.DrawMode.TRIANGLE_FAN, VertexFormats.POSITION_COLOR);
			buffer.vertex(positionMatrix, 0, 0.02f, 0).color(0f, 1f, 0f, 1f).next();
			for (double i = Math.PI; i >= -Math.PI; i -= Math.PI / 20) {
				var target = new Vec3d(Math.cos(i), 0.02f, Math.sin(i)).multiply(0.5).toVector3f();
				buffer.vertex(positionMatrix, target.x, target.y, target.z).color(0f, 1f, 0f, 0.5f).next();
			}

			RenderSystem.setShader(GameRenderer::getPositionColorProgram);
			RenderSystem.disableCull();
			RenderSystem.enableBlend();

			tessellator.draw();

			RenderSystem.disableBlend();
			RenderSystem.enableCull();
		});
	}
}