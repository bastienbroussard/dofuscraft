package com.dofuscraft.entity;

import com.dofuscraft.Characteristic;
import com.dofuscraft.Miniature;
import com.dofuscraft.entity.ai.navigation.FineMoveControl;
import com.dofuscraft.entity.ai.navigation.FinePathNavigation;
import com.dofuscraft.registry.DofusSoundEventRegistry;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.entity.EntitySelector;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.ai.attributes.AttributeSupplier;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.ai.navigation.PathNavigation;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;
import org.jetbrains.annotations.Nullable;

import java.util.List;

/**
 * The Vilinsekts of Dofus 3 (race 135): the insects of the Cache de Kankreblath, armed with what they found in the
 * attic (a paperclip bow, a match, a pencil, a cotton bud), level 32 to 40. They are tiny, an eighth of a block like a
 * player with the Baguette Rikiki (see Miniature): their size, step, jump, gravity and falls are those of a mob shrunk
 * that much, their speed covers as many cells at their size (see DofusMobEntity#updateSpeed), and they find their way
 * between the small objects on a grid of pixels (see FinePathNavigation). Every distance of their spells is in cells at
 * their size, {@link #cells}: seen by a tiny player, they fight like the other mobs. They use the brain of the plants of
 * the fields, two spells each (animation.model.attack and animation.model.cast, made by tools/models/&lt;id&gt;.py).
 * Peaceful outside their dungeon, like every mob.
 */
public abstract class VilinsektEntity extends FieldPlantEntity {
    /** Their size, the one of a player with the Baguette Rikiki. */
    public static final float SCALE = Miniature.SCALE;
    // the attributes of vanilla about the size, times their scale (the fall damage divided by it: a fall of a block
    // at their size hurts like a fall of 8 at ours)
    private static final double GRAVITY = 0.08;
    private static final double JUMP_STRENGTH = 0.42;
    private static final double STEP_HEIGHT = 0.6;
    private static final double SAFE_FALL_DISTANCE = 3;
    // how far above or below a spot a player is still struck by a zone, at their size
    private static final double ZONE_HEIGHT = 2;
    // the upward speed of a push or a pull at the size of a player, and how far it carries for a horizontal speed of 1
    // (airborne then sliding: the same for a tiny player, his gravity shrunk as much)
    private static final double KNOCK_LIFT = 0.3;
    private static final double KNOCK_CARRY = 6.5;

    protected VilinsektEntity(EntityType<? extends VilinsektEntity> entityType, Level world) {
        super(entityType, world);
        this.moveControl = new FineMoveControl(this);
        this.mouthDistance *= SCALE;
        this.mouthHeight *= SCALE;
        // vanilla shrinks the hitbox only as the scale attribute changes, never for its default value: without this,
        // a tiny insect would collide as big as its type
        this.refreshDimensions();
    }

    /** This many cells of Dofus at their size, in blocks: an eighth of the cell of the other mobs. */
    protected static double cells(double cells) {
        return cells * CELL * SCALE;
    }

    /** Their grades, movement points and dodge (Fuite), at their size. */
    public static AttributeSupplier.Builder createVilinsektAttributes(List<MobGrade> grades, int movementPoints, int dodge) {
        return createPlantAttributes(grades, movementPoints)
                .add(Characteristic.DODGE.getAttribute(), dodge)
                .add(Attributes.SCALE, SCALE)
                .add(Attributes.GRAVITY, GRAVITY * SCALE)
                .add(Attributes.JUMP_STRENGTH, JUMP_STRENGTH * SCALE)
                .add(Attributes.STEP_HEIGHT, STEP_HEIGHT * SCALE)
                .add(Attributes.SAFE_FALL_DISTANCE, SAFE_FALL_DISTANCE * SCALE)
                .add(Attributes.FALL_DAMAGE_MULTIPLIER, 1 / SCALE);
    }

    @Override
    protected PathNavigation createNavigation(Level world) {
        return new FinePathNavigation(this, world);
    }

    /** The players within this radius of a point, as for the plants, at their height: an eighth as high too. */
    @Override
    protected List<Player> playersAround(Vec3 center, double radius) {
        double height = ZONE_HEIGHT * SCALE;
        return this.level().getEntitiesOfClass(Player.class, new AABB(center, center).inflate(radius, height, radius),
                player -> player.isAlive() && EntitySelector.NO_CREATIVE_OR_SPECTATOR.test(player)
                        && horizontalDistance(player.position(), center) <= radius + player.getBbWidth() / 2
                        && Math.abs(player.getY() - center.y) < height);
    }

    /** The spot {@code distance} blocks from it toward a point, on its ground. */
    protected Vec3 toward(Vec3 target, double distance) {
        Vec3 flat = new Vec3(target.x - this.getX(), 0, target.z - this.getZ());
        Vec3 direction = flat.lengthSqr() > 1.0E-8 ? flat.normalize() : Vec3.directionFromRotation(0, this.getYRot());
        return this.position().add(direction.scale(distance));
    }

    /**
     * Pushes (or pulls, toward it) a player this many blocks along a horizontal direction, like the pulls of the
     * scarecro: thrown up a little, at the size of the player, then sliding.
     */
    protected void knock(Player player, Vec3 direction, double blocks) {
        Vec3 flat = new Vec3(direction.x, 0, direction.z);
        if (flat.lengthSqr() < 1.0E-8 || blocks <= 0) {
            return;
        }
        Vec3 speed = flat.normalize().scale(blocks / KNOCK_CARRY);
        player.setDeltaMovement(speed.x, KNOCK_LIFT * player.getScale(), speed.z);
        player.needsSync = true;
    }

    // --- sounds ---------------------------------------------------------------------------------------------------

    @Override
    @Nullable
    protected SoundEvent getStepSound(boolean running) {
        return DofusSoundEventRegistry.VILINSEKT_STEP;
    }

    @Override
    protected int getStepSoundGap(boolean running) {
        return 4;
    }

    /** Its cry as it dies, of Dofus. */
    protected abstract SoundEvent getDyingSound();

    @Override
    protected SoundEvent getDeathSound() {
        return this.getDyingSound();
    }

    @Override
    protected SoundEvent getHurtSound(DamageSource source) {
        return DofusSoundEventRegistry.FIELD_PLANT_HURT;
    }
}
