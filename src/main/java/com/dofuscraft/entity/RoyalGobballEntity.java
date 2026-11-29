package com.dofuscraft.entity;

import com.dofuscraft.entity.ai.EntityState;
import com.dofuscraft.entity.ai.brain.behavior.WaitBehavior;
import com.dofuscraft.particle.ShockwaveParticleEffect;
import com.dofuscraft.particle.SnowstormParticleEffect;
import com.dofuscraft.registry.DofusSoundEventRegistry;
import com.mojang.datafixers.util.Pair;
import net.minecraft.entity.EntityType;
import net.minecraft.entity.attribute.DefaultAttributeContainer;
import net.minecraft.entity.attribute.EntityAttributes;
import net.minecraft.sound.SoundCategory;
import net.minecraft.util.math.Vec3d;
import net.minecraft.world.World;
import software.bernie.geckolib.animatable.GeoEntity;
import software.bernie.geckolib.core.animatable.instance.AnimatableInstanceCache;
import software.bernie.geckolib.core.animation.AnimatableManager;
import software.bernie.geckolib.core.animation.AnimationController;
import software.bernie.geckolib.core.animation.RawAnimation;
import software.bernie.geckolib.util.GeckoLibUtil;

public class RoyalGobballEntity extends DofusMobEntity implements GeoEntity {
    private static final RawAnimation IDLE_ANIM = RawAnimation.begin().thenLoop("animation.model.idle");
    private static final RawAnimation ROAR_ANIM = RawAnimation.begin().thenPlay("animation.model.roar");

    // time between two roars
    private static final int MIN_ROAR_DELAY = 5 * 20;
    private static final int MAX_ROAR_DELAY = 10 * 20;
    // animation.model.roar lasts 3s, its "roar" sound keyframe is at 0.5417s
    private static final int ROAR_TICKS = 60;
    private static final int ROAR_SOUND_TICK = 11;

    // entity status sent when the roar starts, above the vanilla ones (0 to 63)
    private static final byte ROAR_STATUS = 100;
    // 3 rings of air reaching 7 blocks over the ~2s of the roar sound, and a strong shake nearby
    private static final ShockwaveParticleEffect ROAR_SHOCKWAVE = new ShockwaveParticleEffect(7f, 1f, 22, 0.8f, 4, 3);
    private static final String ROAR_DUST_EFFECT = "royal_gobball_roar_dust";
    // where the mouth is while the rings start (0.54s to 1s of animation.model.roar), in blocks from the feet:
    // the gobball rears up (body -52.5°) so it goes from (0.5 forward, 2.1 up) to (0.3, 2.8), with the 1.5 root scale.
    // to update if the roar animation changes
    private static final double MOUTH_DISTANCE = 0.4;
    private static final double MOUTH_HEIGHT = 2.4;

    private final AnimatableInstanceCache geoCache = GeckoLibUtil.createInstanceCache(this);

    public RoyalGobballEntity(EntityType<RoyalGobballEntity> entityType, World world) {
        super(entityType, world);
    }

    public static DefaultAttributeContainer.Builder createRoyalGobballAttributes() {
        return createMobAttributes()
                .add(EntityAttributes.GENERIC_MAX_HEALTH, 100)
                .add(EntityAttributes.GENERIC_KNOCKBACK_RESISTANCE, 1);
    }

    @Override
    protected void initBrain() {
        this.brain.setBehaviors(
                Pair.of(EntityState.IDLING, new WaitBehavior(MIN_ROAR_DELAY, MAX_ROAR_DELAY)
                        .onStop(entity -> entity.getDataTracker().set(STATE, EntityState.ROARING))),
                Pair.of(EntityState.ROARING, new WaitBehavior(ROAR_TICKS)
                        .onStart(entity -> entity.setDelayedEvent(ROAR_SOUND_TICK, () -> {
                            // played by the server so that everyone nearby hears it, even without seeing the animation
                            entity.getWorld().playSound(null, entity.getX(), entity.getY(), entity.getZ(),
                                    DofusSoundEventRegistry.ROYAL_GOBBALL_ROAR, SoundCategory.HOSTILE, 2f, 1f);
                            // tells the clients tracking it to play the visuals, see handleStatus
                            entity.getWorld().sendEntityStatus(entity, ROAR_STATUS);
                        }))
                        .onStop(entity -> entity.getDataTracker().set(STATE, EntityState.IDLING)))
        );
    }

    @Override
    public void handleStatus(byte status) {
        if (status == ROAR_STATUS) {
            // client side: visuals only, from the mouth
            Vec3d mouth = this.getPos()
                    .add(Vec3d.fromPolar(0, this.bodyYaw).multiply(MOUTH_DISTANCE))
                    .add(0, MOUTH_HEIGHT, 0);
            this.getWorld().addParticle(ROAR_SHOCKWAVE, mouth.x, mouth.y, mouth.z, 0, 0, 0);
            // dust blown away on the ground around it, see snowstorm/mob/royal_gobball_roar_dust.json
            SnowstormParticleEffect.spawn(this, ROAR_DUST_EFFECT);
            return;
        }
        super.handleStatus(status);
    }

    @Override
    public void registerControllers(AnimatableManager.ControllerRegistrar controllers) {
        var animationController = new AnimationController<>(this, "animations", animationState -> {
            if (this.dataTracker.get(STATE) == EntityState.ROARING) {
                return animationState.setAndContinue(ROAR_ANIM);
            }
            return animationState.setAndContinue(IDLE_ANIM);
        }).setSoundKeyframeHandler(event -> {
            // the sounds of the animations are played by the AI on the server, see initBrain
        });
        controllers.add(animationController);
    }

    @Override
    public AnimatableInstanceCache getAnimatableInstanceCache() {
        return this.geoCache;
    }
}
