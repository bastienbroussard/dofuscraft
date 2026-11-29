package com.dofuscraft;

import com.dofuscraft.particle.SnowstormParticleEffect;
import net.fabricmc.fabric.api.item.v1.FabricItemSettings;
import net.minecraft.entity.LivingEntity;
import net.minecraft.entity.player.PlayerEntity;
import net.minecraft.entity.projectile.ProjectileEntity;
import net.minecraft.item.BowItem;
import net.minecraft.item.Item;
import net.minecraft.item.ItemStack;
import net.minecraft.server.world.ServerWorld;
import net.minecraft.sound.SoundCategory;
import net.minecraft.sound.SoundEvent;
import net.minecraft.stat.Stats;
import net.minecraft.util.Arm;
import net.minecraft.util.Hand;
import net.minecraft.util.TypedActionResult;
import net.minecraft.util.UseAction;
import net.minecraft.util.math.MathHelper;
import net.minecraft.util.math.Vec3d;
import net.minecraft.world.World;
import org.jetbrains.annotations.Nullable;

import java.util.function.BiConsumer;
import java.util.function.Supplier;

/**
 * A Cra spell shot with a bow, used like the vanilla bow: hold to draw it, release to shoot, the further it was drawn
 * the stronger the shot. Needs no arrow. In the hand it looks like a bow, in the inventory like the icon of the spell
 * (see BowSpellItemRendering on the client, which also plays its effects on the head of the arrow).
 */
public class BowSpellItem extends Item {
    /** Makes the projectile of the spell, aimed and launched; pull goes from 0.1 (barely drawn) to 1 (fully drawn). */
    @FunctionalInterface
    public interface Shot {
        ProjectileEntity shoot(World world, LivingEntity shooter, float pull);
    }

    /**
     * Snowstorm effects played on the head of the arrow, like the casting animation of the spell in Dofus: while
     * drawing, every few ticks (or null), and when shooting, given the direction of the shot.
     */
    public record Effects(@Nullable String drawing, String... shot) {
    }

    /**
     * Plays the effects of a shot on the client of the shooter, where it sees the head of its arrow: set by the client.
     * The server sends them to the other players.
     */
    public static BiConsumer<LivingEntity, Effects> clientShot = (user, effects) -> { };

    // like the vanilla bow: shorter draws don't shoot
    private static final float MIN_PULL = 0.1f;
    private static final int MAX_USE_TICKS = 72000;
    // where the head of the arrow roughly is, seen from the outside, from the eyes: the shoulder of the arm holding the
    // bow is a little below and to the side, the arm and the bow point where the eyes look
    private static final double SHOULDER_BELOW = 0.25;
    private static final double SHOULDER_SIDE = 0.31;
    private static final double ARROW_HEAD_AHEAD = 1.1;

    private final Shot shot;
    // read when used: the sound events may not be registered yet when the item is made
    private final Supplier<SoundEvent> drawSound;
    private final Supplier<SoundEvent> shootSound;
    private final int cooldownTicks;
    private final Effects effects;

    public BowSpellItem(Shot shot, Supplier<SoundEvent> drawSound, Supplier<SoundEvent> shootSound, int cooldownTicks, Effects effects) {
        super(new FabricItemSettings().maxCount(1));
        this.shot = shot;
        this.drawSound = drawSound;
        this.shootSound = shootSound;
        this.cooldownTicks = cooldownTicks;
        this.effects = effects;
    }

    public Effects getEffects() {
        return this.effects;
    }

    @Override
    public TypedActionResult<ItemStack> use(World world, PlayerEntity user, Hand hand) {
        ItemStack stack = user.getStackInHand(hand);
        user.setCurrentHand(hand);
        world.playSound(null, user.getX(), user.getY(), user.getZ(), this.drawSound.get(), SoundCategory.PLAYERS, 1f, 1f);
        return TypedActionResult.consume(stack);
    }

    @Override
    public void onStoppedUsing(ItemStack stack, World world, LivingEntity user, int remainingUseTicks) {
        float pull = BowItem.getPullProgress(this.getMaxUseTime(stack) - remainingUseTicks);
        if (pull < MIN_PULL) {
            return;
        }
        if (world instanceof ServerWorld serverWorld) {
            world.spawnEntity(this.shot.shoot(world, user, pull));
            Vec3d at = arrowHead(user);
            Vec3d direction = user.getRotationVec(1);
            for (String effect : this.effects.shot()) {
                SnowstormParticleEffect.spawnForOthers(serverWorld, effect, at, direction, user);
            }
        } else {
            clientShot.accept(user, this.effects);
        }
        world.playSound(null, user.getX(), user.getY(), user.getZ(), this.shootSound.get(), SoundCategory.PLAYERS, 1f, 1f);
        if (user instanceof PlayerEntity player) {
            player.getItemCooldownManager().set(this, this.cooldownTicks);
            player.incrementStat(Stats.USED.getOrCreateStat(this));
        }
    }

    /**
     * Where the head of the arrow of an entity drawing a bow roughly is, seen from the outside. The client knows better
     * where it draws it, see BowSpellItemRendering.
     */
    public static Vec3d arrowHead(LivingEntity user) {
        Vec3d look = user.getRotationVec(1);
        float yaw = user.getBodyYaw() * MathHelper.RADIANS_PER_DEGREE;
        // the hand holding the bow: the main hand when drawing
        double side = user.getMainArm() == Arm.RIGHT ? SHOULDER_SIDE : -SHOULDER_SIDE;
        return user.getEyePos()
                .add(-MathHelper.cos(yaw) * side, -SHOULDER_BELOW, -MathHelper.sin(yaw) * side)
                .add(look.multiply(ARROW_HEAD_AHEAD));
    }

    @Override
    public UseAction getUseAction(ItemStack stack) {
        return UseAction.BOW;
    }

    @Override
    public int getMaxUseTime(ItemStack stack) {
        return MAX_USE_TICKS;
    }
}
