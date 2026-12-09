package astral;

import java.util.*;
import java.util.regex.Pattern;
import net.kyori.adventure.text.Component;
import net.kyori.adventure.text.format.NamedTextColor;
import net.kyori.adventure.text.format.TextDecoration;
import net.kyori.adventure.text.serializer.plain.PlainTextComponentSerializer;
import org.bukkit.*;
import org.bukkit.attribute.Attribute;
import org.bukkit.command.Command;
import org.bukkit.command.CommandSender;
import org.bukkit.damage.DamageSource;
import org.bukkit.damage.DamageType;
import org.bukkit.entity.*;
import org.bukkit.event.EventHandler;
import org.bukkit.event.EventPriority;
import org.bukkit.event.Listener;
import org.bukkit.event.block.Action;
import org.bukkit.event.entity.*;
import org.bukkit.event.player.PlayerInteractEvent;
import org.bukkit.event.player.PlayerQuitEvent;
import org.bukkit.inventory.EquipmentSlot;
import org.bukkit.inventory.ItemStack;
import org.bukkit.persistence.PersistentDataType;
import org.bukkit.plugin.java.JavaPlugin;
import org.bukkit.potion.PotionEffect;
import org.bukkit.potion.PotionEffectType;

/**
 * Armas especiales que se adaptan al tier del jugador (datapack-src/especiales_tier.py, 07/12/2026).
 *
 * Pedido del dueno: Carnivora, Asura, Mareas, Tormenta, Ender... quedaban inutiles al subir de tier. Cada golpe (directo,
 * flecha, hechizo o habilidad atribuida al jugador) de un arma especial de tier T, con el jugador en tier W > T
 * (score astral.wt = mejor equipo Astral del inventario, el mismo que usan los mobs), se multiplica por DANO[W]/DANO[T]
 * (x5 por tier, la escala de las armas normales). Las habilidades se conservan: solo sube el dano.
 *
 * El rayo de Tormenta sale del golpe ya escalado: no se vuelve a escalar. Contra jugadores (arenas/PvP) no se escala.
 *
 * Habilidades nuevas para las armas Carnivora que no tenian (todas en este plugin):
 *  espada  Mordida   PASIVA  20%: +60% de dano y Lentitud II 2 s.
 *  hacha   Tajo Voraz PASIVA +40% de dano a enemigos con menos del 35% de vida.
 *  lanza   Espinas   PASIVA  cada golpe: 35% del dano a hasta 2 enemigos a 3 bloques del golpeado.
 *  guadana Cosecha   PASIVA  al matar, +30% de dano por 5 s.
 *  martillo Raices   CLIC DERECHO  enemigos a 4 bloques: 100% de tu golpe y Lentitud IV 3 s. Recarga 10 s.
 *
 * Mientras `publico` es false solo actua para los jugadores de `probadores`.
 */
public final class AstralEspecialesTier extends JavaPlugin implements Listener {
    private static final Pattern ID = Pattern.compile("[{,]\\s*id:\\s*\"([a-z0-9_]+)\"");
    private static final Pattern TIER = Pattern.compile("[{,]\\s*tier:\\s*(\\d+)");
    private static final String MARCA = "Se adapta a tu tier";
    private final Map<Integer, Double> dano = new HashMap<>();
    private final Set<String> armas = new HashSet<>();
    private final Set<String> materiales = new HashSet<>();
    private Set<String> probadores = Set.of();
    private boolean publico;
    private boolean aplicando;
    private NamespacedKey keyId, keyTier;
    private final Map<UUID, Integer> cosecha = new HashMap<>(), martillo = new HashMap<>();
    private final Random random = new Random();
    private long escalados;

    private record Arma(String id, int tier) {}

    @Override public void onEnable() {
        saveDefaultConfig();
        keyId = new NamespacedKey(this, "arma");
        keyTier = new NamespacedKey(this, "tier");
        leer();
        getServer().getPluginManager().registerEvents(this, this);
        // Descripcion: agrega "Se adapta a tu tier" y las habilidades nuevas a las armas de quien lo tiene activo.
        getServer().getScheduler().runTaskTimer(this, () -> {
            for (Player p : getServer().getOnlinePlayers()) if (activo(p))
                for (ItemStack it : p.getInventory().getContents()) descripcion(it);
        }, 40, 40);
    }

    private void leer() {
        reloadConfig();
        probadores = new HashSet<>(getConfig().getStringList("probadores"));
        publico = getConfig().getBoolean("publico", false);
        armas.clear();
        armas.addAll(getConfig().getStringList("armas"));
        materiales.clear();
        materiales.addAll(getConfig().getStringList("materiales"));
        dano.clear();
        var sec = getConfig().getConfigurationSection("dano");
        if (sec != null) for (String k : sec.getKeys(false)) dano.put(Integer.parseInt(k), sec.getDouble(k));
    }

    private boolean activo(Player p) { return publico || probadores.contains(p.getName()); }

    private Arma arma(ItemStack it) {
        if (it == null || !materiales.contains(it.getType().name()) || !it.hasItemMeta()) return null;
        String s = it.getItemMeta().getAsComponentString();
        var m = ID.matcher(s);
        if (!m.find() || !armas.contains(m.group(1))) return null;
        var t = TIER.matcher(s);
        return t.find() ? new Arma(m.group(1), Integer.parseInt(t.group(1))) : null;
    }

    public int tierJugador(Player p) {
        var obj = Bukkit.getScoreboardManager().getMainScoreboard().getObjective("astral.wt");
        if (obj == null) return 0;
        var sc = obj.getScore(p.getName());
        return sc.isScoreSet() ? sc.getScore() : 0;
    }

    /** Multiplicador del arma de tier t para un jugador de tier w (1 si el jugador no la supera). */
    public double factor(int t, int w) {
        if (w <= t || !dano.containsKey(t) || !dano.containsKey(w)) return 1;
        return dano.get(w) / dano.get(t);
    }

    private static boolean enemigo(Entity e, Player p) {
        if (!(e instanceof LivingEntity le) || e == p || e instanceof Player || e instanceof ArmorStand) return false;
        if (le.isInvulnerable() || le.isDead()) return false;
        if (e instanceof Tameable t && t.isTamed()) return false;
        var tags = e.getScoreboardTags();
        if (tags.contains("astral.invocacion") || tags.contains("astral.mascota") || tags.contains("asw.protected")) return false;
        return e instanceof Enemy;
    }

    /** Golpe extra atribuido al jugador, ya escalado (no se vuelve a escalar aca). */
    private void herir(Player p, LivingEntity v, double amount) {
        if (!v.isValid() || v.isDead()) return;
        int ticks = v.getNoDamageTicks();
        v.setNoDamageTicks(0);
        aplicando = true;
        try {
            v.damage(amount, DamageSource.builder(DamageType.PLAYER_ATTACK).withCausingEntity(p).withDirectEntity(p).build());
        } finally {
            aplicando = false;
            v.setNoDamageTicks(ticks);
        }
    }

    @EventHandler(priority = EventPriority.MONITOR, ignoreCancelled = true)
    public void disparo(EntityShootBowEvent e) {
        if (!(e.getEntity() instanceof Player p) || !activo(p)) return;
        Arma a = arma(e.getBow());
        if (a == null) return;
        var pdc = e.getProjectile().getPersistentDataContainer();
        pdc.set(keyId, PersistentDataType.STRING, a.id());
        pdc.set(keyTier, PersistentDataType.INTEGER, a.tier());
    }

    // HIGHEST: va despues de los plugins que ponen el dano fijo (disparo de agua de AstralOceano lo pone en HIGH).
    @EventHandler(priority = EventPriority.HIGHEST, ignoreCancelled = true)
    public void golpe(EntityDamageEvent e) {
        if (aplicando || !(e.getEntity() instanceof LivingEntity victim) || victim instanceof Player) return;
        DamageSource src = e.getDamageSource();
        if (!(src.getCausingEntity() instanceof Player p) || !activo(p)) return;
        if (src.getDamageType() == DamageType.LIGHTNING_BOLT) return;   // rayo de Tormenta: sale del golpe ya escalado
        Arma a;
        Entity direct = src.getDirectEntity();
        if (direct instanceof Projectile proj && proj.getPersistentDataContainer().has(keyId)) {
            var pdc = proj.getPersistentDataContainer();
            a = new Arma(pdc.get(keyId, PersistentDataType.STRING), pdc.getOrDefault(keyTier, PersistentDataType.INTEGER, 0));
        } else if (direct instanceof Projectile proj && proj.getScoreboardTags().contains("astral.water_sword")) {
            a = new Arma("agua_espada", getConfig().getInt("tier_agua_espada", 3));   // disparo de agua (AstralOceano)
        } else if (direct instanceof Projectile) {
            return;
        } else {
            a = arma(p.getInventory().getItemInMainHand());
        }
        if (a == null) return;
        double f = factor(a.tier(), tierJugador(p));
        if (f > 1) { e.setDamage(e.getDamage() * f); escalados++; }
        if (direct != p || e.getCause() != EntityDamageEvent.DamageCause.ENTITY_ATTACK) return;
        int now = Bukkit.getCurrentTick();
        switch (a.id()) {
            case "carnivora_espada" -> {
                if (random.nextDouble() < getConfig().getDouble("mordida.chance", .2)) {
                    e.setDamage(e.getDamage() * (1 + getConfig().getDouble("mordida.extra", .6)));
                    victim.addPotionEffect(new PotionEffect(PotionEffectType.SLOWNESS, 40, 1));
                    victim.getWorld().playSound(victim.getLocation(), Sound.ENTITY_EVOKER_FANGS_ATTACK, 1, 1.2f);
                    victim.getWorld().spawnParticle(Particle.ITEM_SLIME, victim.getLocation().add(0, 1, 0), 12, .3, .4, .3, .05);
                }
            }
            case "carnivora_hacha" -> {
                var max = victim.getAttribute(Attribute.MAX_HEALTH);
                if (max != null && victim.getHealth() < max.getValue() * getConfig().getDouble("tajo.vida", .35)) {
                    e.setDamage(e.getDamage() * (1 + getConfig().getDouble("tajo.extra", .4)));
                    victim.getWorld().spawnParticle(Particle.DAMAGE_INDICATOR, victim.getLocation().add(0, 1, 0), 6, .3, .3, .3, .1);
                }
            }
            case "carnivora_guadana" -> {
                if (cosecha.getOrDefault(p.getUniqueId(), 0) >= now)
                    e.setDamage(e.getDamage() * (1 + getConfig().getDouble("cosecha.extra", .3)));
            }
            case "carnivora_lanza" -> {
                double extra = e.getDamage() * getConfig().getDouble("espinas.pct", .35);
                int max = getConfig().getInt("espinas.max", 2);
                double radio = getConfig().getDouble("espinas.radio", 3);
                Location c = victim.getLocation();
                Bukkit.getScheduler().runTask(this, () -> {
                    if (!p.isOnline() || p.getWorld() != c.getWorld()) return;
                    int n = 0;
                    for (Entity o : c.getWorld().getNearbyEntities(c, radio, radio, radio)) {
                        if (o == victim || !enemigo(o, p)) continue;
                        c.getWorld().spawnParticle(Particle.CRIT, ((LivingEntity) o).getEyeLocation(), 8, .2, .2, .2, .1);
                        herir(p, (LivingEntity) o, extra);
                        if (++n >= max) break;
                    }
                    if (n > 0) c.getWorld().playSound(c, Sound.BLOCK_SWEET_BERRY_BUSH_BREAK, 1, .8f);
                });
            }
            default -> { }
        }
    }

    @EventHandler(priority = EventPriority.MONITOR)
    public void muerte(EntityDeathEvent e) {
        Player p = e.getEntity().getKiller();
        if (p == null || e.getEntity() instanceof Player || !activo(p)) return;
        Arma a = arma(p.getInventory().getItemInMainHand());
        if (a == null || !a.id().equals("carnivora_guadana")) return;
        int segundos = getConfig().getInt("cosecha.segundos", 5);
        cosecha.put(p.getUniqueId(), Bukkit.getCurrentTick() + segundos * 20);
        p.sendActionBar(Component.text("Cosecha: +" + Math.round(getConfig().getDouble("cosecha.extra", .3) * 100)
                + "% de dano por " + segundos + " s", NamedTextColor.GREEN));
    }

    @EventHandler(priority = EventPriority.HIGH)
    public void raices(PlayerInteractEvent e) {
        if (e.getHand() != EquipmentSlot.HAND) return;
        if (e.getAction() != Action.RIGHT_CLICK_AIR && e.getAction() != Action.RIGHT_CLICK_BLOCK) return;
        Player p = e.getPlayer();
        if (!activo(p) || p.getGameMode() == GameMode.SPECTATOR) return;
        ItemStack it = p.getInventory().getItemInMainHand();
        Arma a = arma(it);
        if (a == null || !a.id().equals("carnivora_martillo")) return;
        e.setCancelled(true);   // no descortezar troncos con el martillo
        int now = Bukkit.getCurrentTick();
        int listo = martillo.getOrDefault(p.getUniqueId(), 0);
        if (listo > now) {
            p.sendActionBar(Component.text("Raices: recarga " + (int) Math.ceil((listo - now) / 20.0) + " s", NamedTextColor.RED));
            return;
        }
        if (!nivelCombate(p, it)) {
            p.sendActionBar(Component.text("No tenes el nivel de Combate para usar este martillo.", NamedTextColor.RED));
            return;
        }
        martillo.put(p.getUniqueId(), now + getConfig().getInt("raices.recarga", 10) * 20);
        var atk = p.getAttribute(Attribute.ATTACK_DAMAGE);
        double golpe = (atk == null ? 1 : atk.getValue()) * getConfig().getDouble("raices.pct", 1.0) * factor(a.tier(), tierJugador(p));
        double radio = getConfig().getDouble("raices.radio", 4);
        Location c = p.getLocation();
        World w = c.getWorld();
        w.playSound(c, Sound.BLOCK_ROOTED_DIRT_BREAK, 1.2f, .6f);
        w.playSound(c, Sound.ENTITY_EVOKER_FANGS_ATTACK, 1, .7f);
        for (int i = 0; i < 24; i++) {
            double ang = Math.PI * 2 * i / 24;
            w.spawnParticle(Particle.BLOCK, c.clone().add(Math.cos(ang) * radio * .7, .2, Math.sin(ang) * radio * .7), 4, .2, .1, .2, 0,
                    Material.ROOTED_DIRT.createBlockData());
        }
        for (Entity o : w.getNearbyEntities(c, radio, 2.5, radio)) {
            if (!enemigo(o, p) || o.getLocation().distanceSquared(c) > radio * radio) continue;
            LivingEntity le = (LivingEntity) o;
            herir(p, le, golpe);
            le.addPotionEffect(new PotionEffect(PotionEffectType.SLOWNESS, 60, 3));
            w.spawnParticle(Particle.HAPPY_VILLAGER, le.getLocation().add(0, .5, 0), 10, .3, .3, .3, 0);
        }
    }

    private boolean nivelCombate(Player p, ItemStack it) {
        var req = it.getItemMeta().getPersistentDataContainer().get(
                NamespacedKey.fromString("auraskills:item_requirements"), PersistentDataType.TAG_CONTAINER);
        if (req == null) return true;
        Integer necesario = req.get(NamespacedKey.fromString("auraskills:fighting"), PersistentDataType.INTEGER);
        if (necesario == null) return true;
        try {
            var plugin = Bukkit.getPluginManager().getPlugin("AuraSkills");
            if (plugin == null || !plugin.isEnabled()) return true;
            var loader = plugin.getClass().getClassLoader();
            var api = Class.forName("dev.aurelium.auraskills.api.AuraSkillsApi", true, loader);
            var skills = Class.forName("dev.aurelium.auraskills.api.skill.Skills", true, loader);
            var skill = Class.forName("dev.aurelium.auraskills.api.skill.Skill", true, loader);
            var userType = Class.forName("dev.aurelium.auraskills.api.user.SkillsUser", true, loader);
            Object user = api.getMethod("getUser", UUID.class).invoke(api.getMethod("get").invoke(null), p.getUniqueId());
            return (int) userType.getMethod("getSkillLevel", skill).invoke(user, skills.getField("FIGHTING").get(null)) >= necesario;
        } catch (ReflectiveOperationException | RuntimeException ex) { return true; }
    }

    @EventHandler public void salir(PlayerQuitEvent e) {
        cosecha.remove(e.getPlayer().getUniqueId());
        martillo.remove(e.getPlayer().getUniqueId());
    }

    /** Agrega a la descripcion la habilidad nueva (si tiene) y la linea "Se adapta a tu tier". Una sola vez por item. */
    private void descripcion(ItemStack it) {
        Arma a = arma(it);
        if (a == null) return;
        var meta = it.getItemMeta();
        List<Component> lore = meta.lore() == null ? new ArrayList<>() : new ArrayList<>(meta.lore());
        var plain = PlainTextComponentSerializer.plainText();
        for (Component c : lore) if (plain.serialize(c).startsWith(MARCA)) return;
        int pos = lore.size();
        for (int i = 0; i < lore.size(); i++) {
            String s = plain.serialize(lore.get(i));
            if (s.startsWith("Durabilidad:") || s.startsWith("Tier:")) { pos = i; break; }
        }
        List<Component> add = new ArrayList<>();
        String hab = getConfig().getString("habilidades." + a.id() + ".nombre");
        if (hab != null) {
            add.add(linea("Habilidad: " + hab, NamedTextColor.GOLD));
            for (String d : getConfig().getStringList("habilidades." + a.id() + ".texto")) add.add(linea(d, NamedTextColor.GRAY));
        }
        add.add(linea(MARCA + ": pega como tu mejor equipo Astral.", NamedTextColor.AQUA));
        lore.addAll(pos, add);
        meta.lore(lore);
        it.setItemMeta(meta);
    }

    private static Component linea(String s, NamedTextColor color) {
        return Component.text(s, color).decoration(TextDecoration.ITALIC, false);
    }

    @Override public boolean onCommand(CommandSender s, Command c, String l, String[] a) {
        if (a.length > 0) {
            switch (a[0].toLowerCase(Locale.ROOT)) {
                case "reload" -> { leer(); s.sendMessage(ChatColor.GREEN + "Config recargada."); }
                case "publico" -> {
                    if (a.length < 2) { s.sendMessage("Uso: /especialestier publico <si|no>"); return true; }
                    getConfig().set("publico", a[1].equalsIgnoreCase("si") || a[1].equalsIgnoreCase("true"));
                    saveConfig();
                    leer();
                }
                case "ver" -> {
                    Player p = a.length > 1 ? Bukkit.getPlayerExact(a[1]) : (s instanceof Player pl ? pl : null);
                    if (p == null) { s.sendMessage("Uso: /especialestier ver <jugador>"); return true; }
                    Arma ar = arma(p.getInventory().getItemInMainHand());
                    int w = tierJugador(p);
                    s.sendMessage(ChatColor.GOLD + p.getName() + ChatColor.WHITE + ": tier " + w + ", en la mano "
                            + (ar == null ? "nada especial" : ar.id() + " T" + ar.tier() + " -> x" + String.format(Locale.ROOT, "%.0f", factor(ar.tier(), w)))
                            + (activo(p) ? "" : ChatColor.GRAY + " (no activo para este jugador)"));
                    return true;
                }
                default -> { }
            }
        }
        s.sendMessage(ChatColor.GOLD + "Armas especiales por tier: " + ChatColor.WHITE
                + (publico ? "ABIERTO A TODOS" : "solo " + probadores) + ChatColor.GRAY + " (golpes escalados: " + escalados + ")");
        return true;
    }
}
