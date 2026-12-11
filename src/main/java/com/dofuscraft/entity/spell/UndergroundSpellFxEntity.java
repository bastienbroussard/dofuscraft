package com.dofuscraft.entity.spell;

import com.geckolib.animation.RawAnimation;
import net.minecraft.network.syncher.EntityDataAccessor;
import net.minecraft.network.syncher.EntityDataSerializers;
import net.minecraft.network.syncher.SynchedEntityData;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntitySpawnReason;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.Vec3;
import org.jetbrains.annotations.Nullable;

/**
 * The effects of the spells of the mobs of the undergrounds and of the sewers of Astrub (see UndergroundMobEntity) and of
 * those of Incarnam and the crypt of Kardorim (see IncarnamMobEntity), after those of Dofus 3, made by
 * tools/models/undergrounds_spell_fx.py, sewers_spell_fx.py, incarnam_spell_fx.py and crypt_spell_fx.py: each plays its
 * animation once, then is gone. Some follow a creature meanwhile.
 */
public class UndergroundSpellFxEntity extends SpellFxEntity {
    private static final RawAnimation PLAY = RawAnimation.begin().thenPlay("animation.model.play");
    // the creature it follows, its id + 1, 0 for none, and how far over its feet: for the clients, which move it with it
    private static final EntityDataAccessor<Integer> FOLLOWED = SynchedEntityData.defineId(UndergroundSpellFxEntity.class, EntityDataSerializers.INT);
    private static final EntityDataAccessor<Float> HEIGHT = SynchedEntityData.defineId(UndergroundSpellFxEntity.class, EntityDataSerializers.FLOAT);

    // how long each one plays, in ticks, as in their scripts
    // the sick tofu: Béco Morveux on what it pecks, Tentative d'Envol around those it lifts
    public static final int BEAK_SNAP_TICKS = 12;
    public static final int FEEBLE_FLIGHT_TICKS = 24;
    // the sick arachnee: Frappe Morveuse where it crashes, Glaire Obscure where it lands
    public static final int SNOTTY_STOMP_TICKS = 20;
    public static final int SNOT_SPLASH_TICKS = 22;
    // the arachnausea: Rejet Acide out of its mouth
    public static final int ACID_JET_TICKS = 16;
    // the arachmutated: Jet de Poussière around it, Regard Effrayant under it and before the eyes of who looked at it, its death
    public static final int DUST_WHIRL_TICKS = 30;
    public static final int DREAD_FLASH_TICKS = 18;
    public static final int DREAD_GAZE_TICKS = 16;
    public static final int SLIME_BURST_TICKS = 34;
    // the milirat: Lancer de Lance on what it hits, Air Empoisonné around it
    public static final int LANCE_IMPACT_TICKS = 10;
    public static final int POISONED_AIR_TICKS = 30;
    // the raeman: Roblochon ancestral where it falls, Trou d'Emmental on the rats, the one a kolerat comes out of, its staff
    public static final int ANCESTRAL_ROBLOCHON_TICKS = 50;
    public static final int EMMENTAL_RAIN_TICKS = 28;
    public static final int EMMENTAL_WHEEL_TICKS = 34;
    public static final int RAEMAN_HALO_TICKS = 20;
    // the sickrat: a bite of Mordillage, Coup de dents
    public static final int NIBBLE_SNAP_TICKS = 8;
    public static final int CHOMP_SNAP_TICKS = 12;
    // the sewer arachnee: Mandibules where they close, Mère Porteuse where it lands, its egg
    public static final int GIANT_MANDIBLES_TICKS = 18;
    public static final int BROOD_BURST_TICKS = 18;
    public static final int SPIDER_EGG_TICKS = 34;
    // the kolerat: Morstrubien on what it bites, Hypnose Brûlante out of its eyes and under its target
    public static final int MORSTRUBIAN_SNAP_TICKS = 12;
    public static final int HYPNOSIS_RINGS_TICKS = 18;
    public static final int BURNING_COLUMN_TICKS = 40;
    // the tiny arachnee: Mandibules Toxiques around it
    public static final int FIRE_WHIRL_TICKS = 18;
    // the mobs of Incarnam. The living fires: Brûlure légère off them; their death, the one of the cats
    public static final int LIGHT_BURN_TICKS = 10;
    public static final int FIRE_SWIRL_TICKS = 22;
    // the tigrimas: Lancer de Feu Vif where it lands, Reconstitution Céleste around it
    public static final int HIGH_HEAT_BURST_TICKS = 16;
    public static final int CELESTIAL_RECOVERY_TICKS = 27;
    // the chakrobat: Souffle Céleste ahead of it, its glyph; the ronronchon: Ron-Ron under its target, Écrasement
    public static final int CELESTIAL_BREATH_TICKS = 24;
    public static final int SPIRIT_GLYPH_TICKS = 240;
    public static final int PURR_COLUMN_TICKS = 15;
    public static final int BELLY_SMASH_TICKS = 14;
    // the aminite: Coup de Piléus on what it hits, its death
    public static final int CAP_SMASH_TICKS = 10;
    public static final int SPORE_BURST_TICKS = 14;
    // the gloots: Glougloutte on what it hits, Plouf, Splotch, their death
    public static final int TONGUE_IMPACT_TICKS = 6;
    public static final int WATER_SPLASH_TICKS = 16;
    public static final int SPLOTCH_TICKS = 13;
    public static final int WATER_SPOUT_TICKS = 34;
    // the misty plants: Racine Barbelée under its target and around the sunflower, Empoisonnement of the rose
    public static final int BARBED_ROOT_TICKS = 26;
    public static final int SUNFLOWER_RING_TICKS = 12;
    public static final int POISON_DRIP_TICKS = 24;
    // the ethereal gobbalator: Fureur du Bouftou and Morsure du Bouftou on what it hits
    public static final int FURY_IMPACT_TICKS = 16;
    public static final int GOBBALL_BITE_TICKS = 18;
    // the chafers: their slash, Souffle Spectral where it lands; the scout: Flèche de Feu on what it hits, Flèches Critiques
    // on itself; the pikeman: Empalement, Euphorie malsaine under it and on its group; the sergeant: Frénésie
    public static final int CHAFER_SLASH_TICKS = 6;
    public static final int SPECTRAL_BURST_TICKS = 25;
    public static final int FIRE_ARROW_BURST_TICKS = 19;
    public static final int CRITICAL_ARROWS_TICKS = 30;
    public static final int PIKE_THRUST_TICKS = 10;
    public static final int EUPHORIA_TICKS = 16;
    public static final int FRENZY_BLADES_TICKS = 8;
    // the kardorib: Embrochement; Kardorim: Casse-crâne, Craquement d'Os around him and under his group, his bones, Appel
    // de Kardorib, his death
    public static final int SKEWERING_TICKS = 25;
    public static final int HEAD_CRACKER_TICKS = 10;
    public static final int BONE_AURA_TICKS = 28;
    public static final int BONE_CRACKING_TICKS = 22;
    public static final int BONE_SPIKE_TICKS = 24;
    public static final int KARDORIB_CALL_TICKS = 14;
    public static final int SKULL_GHOST_TICKS = 26;

    public UndergroundSpellFxEntity(EntityType<?> type, Level level, int lifetimeTicks) {
        super(type, level, lifetimeTicks);
    }

    /** Plays this effect at this spot, turned this way (its front, -z of its model, facing it); null if it can't. */
    @Nullable
    public static UndergroundSpellFxEntity play(ServerLevel level, EntityType<UndergroundSpellFxEntity> type, Vec3 at, float yaw) {
        return play(level, type, at, yaw, 1);
    }

    /** The same, that many times its size. */
    @Nullable
    public static UndergroundSpellFxEntity play(ServerLevel level, EntityType<UndergroundSpellFxEntity> type, Vec3 at, float yaw, float size) {
        return play(level, type, at, yaw, size, null);
    }

    /** Plays this effect on this creature, that high over its feet, going along with it, turned this way. */
    public static void playOn(ServerLevel level, EntityType<UndergroundSpellFxEntity> type, LivingEntity creature, double height, float yaw) {
        playOn(level, type, creature, height, yaw, 1);
    }

    /** The same, that many times its size. */
    public static void playOn(ServerLevel level, EntityType<UndergroundSpellFxEntity> type, LivingEntity creature, double height, float yaw,
                              float size) {
        play(level, type, creature.position().add(0, height, 0), yaw, size, creature);
    }

    @Nullable
    private static UndergroundSpellFxEntity play(ServerLevel level, EntityType<UndergroundSpellFxEntity> type, Vec3 at, float yaw, float size,
                                                 @Nullable LivingEntity followed) {
        // made by its type, with its lifetime (see DofusEntityRegistry)
        UndergroundSpellFxEntity fx = type.create(level, EntitySpawnReason.TRIGGERED);
        if (fx == null) {
            return null;
        }
        fx.setPos(at);
        fx.setYRot(yaw);
        fx.setSize(size);
        if (followed != null) {
            fx.entityData.set(FOLLOWED, followed.getId() + 1);
            fx.entityData.set(HEIGHT, (float) (at.y - followed.getY()));
        }
        level.addFreshEntity(fx);
        return fx;
    }

    @Override
    protected void defineSynchedData(SynchedEntityData.Builder builder) {
        super.defineSynchedData(builder);
        builder.define(FOLLOWED, 0);
        builder.define(HEIGHT, 0f);
    }

    @Override
    public void tick() {
        super.tick();
        int id = this.entityData.get(FOLLOWED);
        Entity followed = id > 0 ? this.level().getEntity(id - 1) : null;
        if (followed != null) {
            this.setPos(followed.getX(), followed.getY() + this.entityData.get(HEIGHT), followed.getZ());
        }
    }

    @Override
    protected RawAnimation animation() {
        return PLAY;
    }
}
