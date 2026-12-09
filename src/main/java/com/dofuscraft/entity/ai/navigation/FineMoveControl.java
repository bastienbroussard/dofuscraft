package com.dofuscraft.entity.ai.navigation;

import net.minecraft.util.Mth;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.ai.control.MoveControl;

/**
 * The move control of a tiny mob (see FinePathNavigation): like the one of vanilla, but jumping only up to the next
 * waypoint, when it is higher than its step and close. Vanilla also jumps as soon as the block it stands in has a
 * collision shape above its feet, which a tiny mob next to a small object of the same block always has.
 */
public class FineMoveControl extends MoveControl<Mob> {
    public FineMoveControl(Mob mob) {
        super(mob);
    }

    @Override
    public void tick() {
        if (this.operation != Operation.MOVE_TO) {
            super.tick();
            return;
        }
        this.operation = Operation.WAIT;
        double xd = this.wantedX - this.mob.getX();
        double zd = this.wantedZ - this.mob.getZ();
        double yd = this.wantedY - this.mob.getY();
        double scale = this.mob.getScale();
        if (xd * xd + yd * yd + zd * zd < MIN_SPEED_SQR * scale * scale) {
            this.mob.setZza(0.0F);
            return;
        }
        float yaw = (float) (Mth.atan2(zd, xd) * Mth.RAD_TO_DEG) - 90.0F;
        this.mob.setYRot(this.rotlerp(this.mob.getYRot(), yaw, MAX_TURN));
        this.mob.setSpeed((float) (this.speedModifier * this.mob.getAttributeValue(Attributes.MOVEMENT_SPEED)));
        double close = this.mob.getBbWidth() + scale;
        if (yd > this.mob.maxUpStep() && xd * xd + zd * zd < close * close) {
            this.mob.getJumpControl().jump();
            this.operation = Operation.JUMPING;
        }
    }
}
