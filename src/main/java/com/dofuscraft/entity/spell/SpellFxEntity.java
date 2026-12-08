package com.dofuscraft.entity.spell;

import com.geckolib.animatable.GeoEntity;
import com.geckolib.animatable.instance.AnimatableInstanceCache;
import com.geckolib.animatable.manager.AnimatableManager;
import com.geckolib.animation.AnimationController;
import com.geckolib.animation.RawAnimation;
import com.geckolib.util.GeckoLibUtil;
import net.minecraft.network.syncher.EntityDataAccessor;
import net.minecraft.network.syncher.EntityDataSerializers;
import net.minecraft.network.syncher.SynchedEntityData;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.level.Level;
import org.jetbrains.annotations.Nullable;

/**
 * The effect of a spell drawn by the clients as a model of GeckoLib playing its animation once, like the effects of the
 * spells of Dofus 3: made by a script of tools/models (see spell_fx.py), drawn by SpellFxRenderer, size times bigger.
 * It lives as long as its animation, its spell timing what it does by its ticks. Never saved.
 */
public abstract class SpellFxEntity extends SpellEntity implements GeoEntity {
    private static final EntityDataAccessor<Float> SIZE = SynchedEntityData.defineId(SpellFxEntity.class, EntityDataSerializers.FLOAT);

    private final AnimatableInstanceCache geoCache = GeckoLibUtil.createInstanceCache(this);

    protected SpellFxEntity(EntityType<?> type, Level level, int lifetimeTicks) {
        super(type, level, lifetimeTicks);
        this.noPhysics = true;
    }

    /** Its animation, played once from its start. */
    protected abstract RawAnimation animation();

    @Override
    protected void defineSynchedData(SynchedEntityData.Builder builder) {
        super.defineSynchedData(builder);
        builder.define(SIZE, 1f);
    }

    /** How many times bigger it is drawn. */
    public float getSize() {
        return this.entityData.get(SIZE);
    }

    protected void setSize(float size) {
        this.entityData.set(SIZE, size);
    }

    /** Whether the creature it follows is still there to be struck, in its world. */
    protected boolean stillThere(@Nullable LivingEntity creature) {
        return creature != null && creature.isAlive() && !creature.isRemoved() && creature.level() == this.level();
    }

    @Override
    public void registerControllers(AnimatableManager.ControllerRegistrar controllers) {
        controllers.add(new AnimationController<>("play", state -> state.setAndContinue(this.animation())));
    }

    @Override
    public AnimatableInstanceCache getAnimatableInstanceCache() {
        return this.geoCache;
    }
}
