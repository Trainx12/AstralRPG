package astral.gomera;

import java.util.HashSet;
import java.util.List;
import java.util.Set;
import java.util.regex.Pattern;
import org.bukkit.*;
import org.bukkit.command.*;
import org.bukkit.entity.*;
import org.bukkit.event.*;
import org.bukkit.event.block.Action;
import org.bukkit.event.entity.EntityDamageByEntityEvent;
import org.bukkit.event.entity.ProjectileHitEvent;
import org.bukkit.damage.DamageSource;
import org.bukkit.damage.DamageType;
import org.bukkit.event.player.PlayerInteractEvent;
import org.bukkit.inventory.ItemStack;
import org.bukkit.persistence.PersistentDataType;
import org.bukkit.plugin.java.JavaPlugin;
import io.papermc.paper.event.player.PlayerStopUsingItemEvent;
import net.kyori.adventure.text.Component;
import net.kyori.adventure.text.format.NamedTextColor;

/**
 * Gomera del Refugio, item del Modo Historia (historia_items.py). Plugin propio (26/11/2026): antes vivia dentro
 * de AstralDecor 1.25, que nunca se subio, asi que en el server la Gomera no disparaba.
 * El item tiene animacion de arco (consumable que no termina nunca). Al soltar el clic se tira una piedra con
 * fuerza segun cuanto se estiro. Paquete propio (astral.gomera) para no chocar con las clases de AstralDecor.
 * Generador: gomera.py. publico=false -> solo los probadores (ByTrainx).
 */
public final class AstralGomera extends JavaPlugin implements Listener {
    private static final Pattern ID = Pattern.compile("[{,]\\s*id:\\s*\"([a-z0-9_]+)\"");
    private static final Set<String> MONTURAS = Set.of("astral_grillo","astral_chocobo","astral_escarabajo","astral_lagarto","astral_ave","astral_pterodactilo");
    private NamespacedKey damageKey;
    private double damage, speed, minimum;
    private int chargeTicks, cooldownTicks;
    private ItemStack pebble;
    private Set<String> arenas = Set.of();
    private final Set<java.util.UUID> charging = new HashSet<>();

    @Override public void onEnable() {
        saveDefaultConfig();
        damageKey = new NamespacedKey(this, "gomera_dano");
        try (var in = getResource("gomera.json")) {
            var o = com.google.gson.JsonParser.parseReader(new java.io.InputStreamReader(in, java.nio.charset.StandardCharsets.UTF_8)).getAsJsonObject();
            damage = o.get("dano").getAsDouble(); speed = o.get("velocidad").getAsDouble(); minimum = o.get("minima").getAsDouble();
            chargeTicks = o.get("carga_ticks").getAsInt(); cooldownTicks = o.get("recarga_ticks").getAsInt();
        } catch (Exception ex) { throw new IllegalStateException("Gomera sin datos", ex); }
        try (var in = getResource("spell-arenas.txt")) {
            if (in != null) arenas = Set.copyOf(new String(in.readAllBytes(), java.nio.charset.StandardCharsets.UTF_8).lines().toList());
        } catch (java.io.IOException ex) { throw new IllegalStateException(ex); }
        // La piedra se ve con el dibujo de la Gomera (historia_arte.py: astral:gomera_piedra).
        pebble = new ItemStack(Material.FLINT);
        var meta = pebble.getItemMeta(); meta.setItemModel(new NamespacedKey("astral", "gomera_piedra")); pebble.setItemMeta(meta);
        Bukkit.getPluginManager().registerEvents(this, this);
    }

    private boolean allowed(Player p) {
        return getConfig().getBoolean("publico") || getConfig().getStringList("probadores").contains(p.getName());
    }

    @Override public boolean onCommand(CommandSender s, Command c, String label, String[] a) {
        if (a.length == 2 && a[0].equalsIgnoreCase("publico")) {
            getConfig().set("publico", a[1].equalsIgnoreCase("si")); saveConfig();
        }
        s.sendMessage("Gomera: " + (getConfig().getBoolean("publico") ? "ABIERTA A TODOS" : "solo " + getConfig().getStringList("probadores"))
            + " (/gomera publico si|no)");
        return true;
    }

    static String astralId(ItemStack it) {
        if (it == null || !it.hasItemMeta()) return "";
        var m = ID.matcher(it.getItemMeta().getAsComponentString());
        return m.find() ? m.group(1) : "";
    }

    private static boolean lobby(World w) { return w.getName().equals("lobby") || w.getName().endsWith(":lobby"); }

    /** Mismo criterio que los hechizos de AstralDecor (AstralSpell.eligible). */
    private boolean eligible(LivingEntity e, Player caster) {
        if (e == caster || e.isDead() || e.isInvulnerable() || e instanceof ArmorStand || e instanceof Villager || e instanceof WanderingTrader) return false;
        if (e.getScoreboardTags().stream().anyMatch(t -> t.equals("astral.pet") || t.startsWith("astral.pet.") ||
            t.equals("astral.no_combat_xp") || t.equals("astral.mercader"))) return false;
        if (e instanceof Player p) return arenas.contains(p.getWorld().getName()) &&
            p.getGameMode() != GameMode.CREATIVE && p.getGameMode() != GameMode.SPECTATOR;
        if ((!e.hasAI() && !(e instanceof Enemy)) || (e instanceof Tameable tame && tame.getOwner() != null)) return false;
        if (Bukkit.getPluginManager().isPluginEnabled("MythicMobs")) {
            var active = io.lumine.mythic.bukkit.MythicBukkit.inst().getMobManager().getActiveMob(e.getUniqueId());
            if (active.isPresent()) {
                var mob = active.get(); String id = mob.getType().getInternalName();
                if (id.startsWith("astral_pet_") || id.startsWith("astral_npc_") || id.startsWith("astral_estatua_") ||
                    id.equals("astral_goblin_vendedor") || (mob.getOwner().isPresent() && MONTURAS.contains(id))) return false;
            }
        }
        return true;
    }

    @EventHandler(priority = EventPriority.HIGH)
    public void click(PlayerInteractEvent e) {
        if (e.getAction() != Action.RIGHT_CLICK_AIR && e.getAction() != Action.RIGHT_CLICK_BLOCK) return;
        Player p = e.getPlayer(); ItemStack item = e.getItem();
        if (!astralId(item).equals("gomera") || p.hasCooldown(item)) return;
        if (lobby(p.getWorld())) {
            e.setCancelled(true);
            p.sendActionBar(Component.text("La Gomera no se usa en el lobby.", NamedTextColor.RED));
            return;
        }
        if (!allowed(p)) return;
        // Estirar: la goma cruje al empezar y hace "clic" cuando queda tensada a fondo.
        p.getWorld().playSound(p.getLocation(), Sound.ITEM_CROSSBOW_LOADING_START, .7f, 1.5f);
        if (!charging.add(p.getUniqueId())) return;
        Bukkit.getScheduler().runTaskLater(this, () -> {
            charging.remove(p.getUniqueId());
            if (p.isOnline() && p.hasActiveItem() && astralId(p.getActiveItem()).equals("gomera"))
                p.playSound(p.getLocation(), Sound.ITEM_CROSSBOW_LOADING_END, .8f, 1.6f);
        }, chargeTicks);
    }

    @EventHandler
    public void release(PlayerStopUsingItemEvent e) {
        Player p = e.getPlayer(); ItemStack item = e.getItem();
        if (!astralId(item).equals("gomera") || lobby(p.getWorld()) || p.getGameMode() == GameMode.SPECTATOR || !allowed(p)) return;
        double charge = Math.min(1.0, e.getTicksHeldFor() / (double) chargeTicks);
        if (charge < minimum) return; // un clic suelto no dispara
        Snowball stone = p.launchProjectile(Snowball.class, p.getEyeLocation().getDirection().multiply(speed * (0.35 + 0.65 * charge)));
        stone.setItem(pebble);
        stone.addScoreboardTag("astral.gomera");
        var mesa = Bukkit.getPluginManager().getPlugin("AstralMesa");
        if (mesa != null) try {
            Object effects = mesa.getClass().getField("nuevos").get(mesa);
            effects.getClass().getMethod("snapshot", Player.class, Projectile.class, ItemStack.class).invoke(effects,p,stone,item);
        } catch (ReflectiveOperationException ex) { getLogger().warning("No pude guardar los encantamientos de la Gomera."); }
        stone.getPersistentDataContainer().set(damageKey, PersistentDataType.DOUBLE, damage * charge);
        Bukkit.getScheduler().runTaskLater(this, stone::remove, 60);
        p.setCooldown(item, cooldownTicks);
        // Chasquido de la goma + la piedra que sale (mas agudo cuanto mas estirada).
        var w = p.getWorld();
        w.playSound(p.getLocation(), Sound.ITEM_CROSSBOW_SHOOT, .9f, 1.3f + 0.4f * (float) charge);
        w.playSound(p.getLocation(), Sound.ENTITY_SNOWBALL_THROW, .6f, 0.6f + 0.4f * (float) charge);
        if (charge >= 1) w.spawnParticle(Particle.CRIT, p.getEyeLocation().add(p.getEyeLocation().getDirection()), 4, .1, .1, .1, 0);
    }

    // La bola de nieve vanilla pega 0: con el mob recien golpeado el juego la ignora. Se cancela ese
    // golpe y se aplica el dano real con la fuente "thrown" del jugador (cuenta para indicadores y XP).
    @EventHandler(priority = EventPriority.HIGH, ignoreCancelled = true)
    public void land(ProjectileHitEvent e) {
        if (!(e.getEntity() instanceof Snowball stone) || !stone.getScoreboardTags().contains("astral.gomera")) return;
        if (!(e.getHitEntity() instanceof LivingEntity victim)) {
            if (e.getHitBlock() != null) stone.getWorld().playSound(stone.getLocation(), Sound.BLOCK_STONE_HIT, .6f, 1.4f);
            return;
        }
        e.setCancelled(true);
        Double amount = stone.getPersistentDataContainer().get(damageKey, PersistentDataType.DOUBLE);
        stone.remove();
        if (!(stone.getShooter() instanceof Player shooter) || amount == null || !eligible(victim, shooter)) return;
        var source = DamageSource.builder(DamageType.THROWN).withCausingEntity(shooter).withDirectEntity(stone)
            .withDamageLocation(stone.getLocation()).build();
        victim.damage(amount, source);
        victim.getWorld().playSound(victim.getLocation(), Sound.BLOCK_STONE_HIT, .9f, 1.2f);
        // "toc" para el que tiro, como el sonido de acertar con flecha
        shooter.playSound(shooter.getLocation(), Sound.ENTITY_ARROW_HIT_PLAYER, .5f, 1.6f);
    }

    // Por si otra cosa dispara el golpe vanilla de la piedra: nunca pega a quien no corresponde.
    @EventHandler(priority = EventPriority.HIGH, ignoreCancelled = true)
    public void hit(EntityDamageByEntityEvent e) {
        if (!(e.getDamager() instanceof Snowball stone) || !stone.getScoreboardTags().contains("astral.gomera")) return;
        Double amount = stone.getPersistentDataContainer().get(damageKey, PersistentDataType.DOUBLE);
        if (!(e.getEntity() instanceof LivingEntity victim) || !(stone.getShooter() instanceof Player shooter) || amount == null
            || !eligible(victim, shooter)) { e.setCancelled(true); return; }
        if (!stone.getScoreboardTags().contains("astral.encnuevos.rebote")) e.setDamage(amount);
    }
}
