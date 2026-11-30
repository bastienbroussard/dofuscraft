package com.dofuscraft.entity.spell;

import com.dofuscraft.particle.SnowstormParticleEffect;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.level.Level;
import software.bernie.geckolib.animatable.GeoEntity;
import software.bernie.geckolib.animatable.instance.AnimatableInstanceCache;
import software.bernie.geckolib.animatable.manager.AnimatableManager;
import software.bernie.geckolib.animation.AnimationController;
import software.bernie.geckolib.animation.RawAnimation;
import software.bernie.geckolib.util.GeckoLibUtil;

public class HandEntity extends SpellEntity implements GeoEntity {
    private static final RawAnimation ANIM = RawAnimation.begin().thenPlay("hand.model.execute");

    private final AnimatableInstanceCache geoCache = GeckoLibUtil.createInstanceCache(this);

    // hand.model.execute lasts 2.58s, its particles are gone by then
    private static final int LIFETIME_TICKS = 52;

    public HandEntity(EntityType<?> type, Level world) {
        super(type, world, LIFETIME_TICKS);
    }

    @Override
    public void registerControllers(AnimatableManager.ControllerRegistrar controllers) {
        var controller = new AnimationController<>("animations", animationState -> animationState.setAndContinue(ANIM))
                .setParticleKeyframeHandler(SnowstormParticleEffect.keyframeHandler());

        controllers.add(controller);
    }

    @Override
    public AnimatableInstanceCache getAnimatableInstanceCache() {
        return this.geoCache;
    }
}
