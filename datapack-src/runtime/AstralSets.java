package astral;

import java.util.*;
import java.util.regex.Pattern;
import net.kyori.adventure.text.Component;
import net.kyori.adventure.text.format.NamedTextColor;
import net.kyori.adventure.text.format.TextDecoration;
import net.kyori.adventure.text.serializer.plain.PlainTextComponentSerializer;
import org.bukkit.*;
import org.bukkit.attribute.*;
import org.bukkit.command.*;
import org.bukkit.configuration.ConfigurationSection;
import org.bukkit.entity.*;
import org.bukkit.event.*;
import org.bukkit.event.block.*;
import org.bukkit.event.entity.*;
import org.bukkit.event.inventory.*;
import org.bukkit.event.player.*;
import org.bukkit.inventory.*;
import org.bukkit.inventory.meta.Damageable;
import org.bukkit.persistence.PersistentDataType;
import org.bukkit.plugin.java.JavaPlugin;
import org.bukkit.scheduler.BukkitTask;
import org.bukkit.scoreboard.Criteria;
import org.bukkit.potion.*;
import com.destroystokyo.paper.event.player.PlayerArmorChangeEvent;

/** E1. Equipo cacheado por eventos; nada de NBT del jugador en golpes ni tareas globales por tick. */
public final class AstralSets extends JavaPlugin implements Listener {
    private static final Pattern ID = Pattern.compile("[{,]\\s*id:\\s*\"([a-z0-9_]+)\"");
    private static final String MARK = "Bonus de set (", SCALE = "Se adapta a tu tier: Defensa ";
    private static final String[] SLOTS = {"feet", "legs", "chest", "head"};
    private final NamespacedKey healthKey = new NamespacedKey(this, "vida");
    private final NamespacedKey summonOwner = new NamespacedKey("astral", "invocacion_dueno");
    private final Map<String, Armor> armor = new HashMap<>();
    private final Map<String, java.util.function.Predicate<Player>> externalSets = new HashMap<>();
    private final Map<UUID, State> states = new HashMap<>();
    private final Map<UUID, Quote> quotes = new HashMap<>();
    private final Map<UUID, BukkitTask> tierTasks = new HashMap<>();
    private final Set<UUID> queued = new HashSet<>();
    private final Set<Mob> stunned = new HashSet<>();
    private final Map<String, BukkitTask> effects = new HashMap<>();
    private Set<String> excluded;
    private boolean publico, ascPublico, extra;
    private double extraAmount;
    private record Armor(String id, String set, int tier, String piece, String slot, int defense, double health, boolean special) {
        String group() { return special ? set : set + ":" + tier; }
    }
    private static final class State {
        final Map<String, Integer> counts = new HashMap<>();
        final Map<String, Integer> groups = new HashMap<>();
        final List<Armor> pieces = new ArrayList<>();
        final Map<String, Long> cooldowns = new HashMap<>();
        int tier, hits, arrows; long fury; boolean charge;
        org.bukkit.permissions.PermissionAttachment access;
        boolean has(String sid, int n) { return counts.getOrDefault(sid, 0) >= n; }
    }
    private record Quote(byte[] item, String id, long until) {}

    @Override public void onEnable() {
        saveDefaultConfig();
        publico = getConfig().getBoolean("publico", false);
        ascPublico = getConfig().getBoolean("ascender-publico", false);
        excluded = new HashSet<>(getConfig().getStringList("excluded_worlds"));
        var section = getConfig().getConfigurationSection("armor");
        if (section == null) throw new IllegalStateException("Falta registro de armaduras");
        for (String id : section.getKeys(false)) {
            var c = section.getConfigurationSection(id);
            armor.put(id, new Armor(id, c.getString("set"), c.getInt("tier"), c.getString("piece"), c.getString("slot"),
                c.getInt("defense"), c.getDouble("health"), c.getBoolean("special")));
        }
        for (String slot : SLOTS) objective("sets." + slot);
        objective("sets.ok");
        Bukkit.getPluginManager().registerEvents(this, this);
        Bukkit.getOnlinePlayers().forEach(this::queue);
    }
    @Override public void onDisable() {
        for (Player p : Bukkit.getOnlinePlayers()) clear(p);
        tierTasks.values().forEach(BukkitTask::cancel);
        effects.values().forEach(BukkitTask::cancel); effects.clear();
        stunned.forEach(m -> { if (m.isValid()) m.setAI(true); }); stunned.clear();
        states.clear(); quotes.clear(); queued.clear(); tierTasks.clear();
    }
    private void objective(String name) {
        var sb = Bukkit.getScoreboardManager().getMainScoreboard();
        if (sb.getObjective(name) == null) sb.registerNewObjective(name, Criteria.DUMMY, Component.text(name));
    }
    private int score(Player p, String name, int fallback) {
        var o = Bukkit.getScoreboardManager().getMainScoreboard().getObjective(name);
        if (o == null || !o.getScore(p.getName()).isScoreSet()) return fallback;
        return o.getScore(p.getName()).getScore();
    }
    private void score(Player p, String name, int value, boolean write) {
        var o = Bukkit.getScoreboardManager().getMainScoreboard().getObjective(name);
        if (o != null) o.getScore(p.getName()).setScore(value);
    }
    private boolean owner(Player p) { return getConfig().getStringList("probadores").contains(p.getName()); }
    private boolean enabled(Player p) { return (publico || owner(p)) && !excluded(p); }
    private boolean canAscend(Player p) { return (ascPublico || owner(p)) && !excluded(p); }
    private boolean excluded(Player p) {
        String name = p.getWorld().getName(), key = p.getWorld().getKey().getKey();
        return excluded.contains(name) || excluded.contains(key) || excluded.stream().anyMatch(w -> name.equals("world_minecraft_" + w));
    }
    private String id(ItemStack it) {
        if (it == null || it.getType().isAir() || !it.hasItemMeta()) return "";
        var m = ID.matcher(it.getItemMeta().getAsComponentString());
        return m.find() ? m.group(1) : "";
    }
    private Armor armor(ItemStack it) { return armor.get(id(it)); }
    /** Registro E4: conserva config/datos E1 y usa su misma escala y cache de equipo. */
    public void registerHuntArmor(String sid, String name, String two, String four) {
        if (!Set.of("colmena", "eclipse", "brasas", "vacio").contains(sid)) throw new IllegalArgumentException(sid);
        getConfig().set("sets." + sid + ".name", name);
        getConfig().set("sets." + sid + ".two", two);
        getConfig().set("sets." + sid + ".four", four);
        String[] pieces = {"boots", "leggings", "chestplate", "helmet"};
        for (int i = 0; i < 4; i++) {
            String aid = "caza_" + sid + "_" + pieces[i];
            armor.put(aid, new Armor(aid, sid, 1, pieces[i], SLOTS[i],
                getConfig().getInt("defense.1." + pieces[i]), getConfig().getDouble("health.1") * .9, true));
        }
        Bukkit.getOnlinePlayers().forEach(this::queue);
    }
    public int huntPieces(Player p, String sid) {
        State s = state(p); return s == null ? 0 : s.counts.getOrDefault(sid, 0);
    }
    /** E13: registro independiente, sin recetas de ascenso ni cambio de config E1. */
    public void registerSpecialArmor(String sid, String prefix, String name, String two, String four,
                                     java.util.function.Predicate<Player> access) {
        if (!sid.matches("[a-z_]+") || !prefix.matches("[a-z0-9_]+")) throw new IllegalArgumentException(sid);
        externalSets.put(sid, access);
        getConfig().set("sets." + sid + ".name", name);
        getConfig().set("sets." + sid + ".two", two);
        getConfig().set("sets." + sid + ".four", four);
        String[] pieces = {"boots", "leggings", "chestplate", "helmet"};
        for (int i = 0; i < 4; i++) {
            String aid = prefix + pieces[i];
            armor.put(aid, new Armor(aid, sid, 1, pieces[i], SLOTS[i],
                getConfig().getInt("defense.1." + pieces[i]), getConfig().getDouble("health.1") * .9, true));
        }
        Bukkit.getOnlinePlayers().forEach(this::queue);
    }
    public void unregisterSpecialArmor(String sid) {
        externalSets.remove(sid); armor.values().removeIf(a -> a.set.equals(sid));
        Bukkit.getOnlinePlayers().forEach(this::queue);
    }
    private boolean armorEnabled(Player p, Armor a) {
        return enabled(p) && (!externalSets.containsKey(a.set) || externalSets.get(a.set).test(p));
    }
    private int tier(Player p) { return Math.max(1, Math.min(10, score(p, "astral.wt", 1))); }
    private void clear(Player p) {
        clearEffect(p, "asesino", Attribute.MOVEMENT_SPEED);
        clearEffect(p, "talador", Attribute.MOVEMENT_SPEED);
        clearEffect(p, "minero", Attribute.BLOCK_BREAK_SPEED);
        var attr = p.getAttribute(Attribute.MAX_HEALTH);
        if (attr != null) {
            attr.removeModifier(healthKey);
            if (!p.isDead() && p.getHealth() > attr.getValue()) p.setHealth(attr.getValue());
        }
        for (String slot : SLOTS) score(p, "sets." + slot, 0, true);
        State old = states.get(p.getUniqueId());
        if (old != null && old.access != null) { p.removeAttachment(old.access); old.access = null; }
    }
    private void queue(Player p) {
        if (!queued.add(p.getUniqueId())) return;
        Bukkit.getScheduler().runTask(this, () -> {
            queued.remove(p.getUniqueId());
            if (p.isOnline()) refresh(p);
        });
    }
    public void refresh(Player p) {
        State old = states.get(p.getUniqueId());
        State s = new State(); s.tier = tier(p);
        var items = p.getInventory().getArmorContents();
        for (int i = 0; i < items.length; i++) {
            Armor a = armor(items[i]);
            if (a == null || !a.slot.equals(SLOTS[i])) continue;
            s.pieces.add(a);
            if (armorEnabled(p, a)) s.groups.merge(a.group(), 1, Integer::sum);
        }
        for (Armor a : s.pieces) s.counts.merge(a.set, s.groups.getOrDefault(a.group(), 0), Math::max);
        // No renovar counters ni enfriamientos por abrir el inventario/lore; cambiar de set los reinicia.
        if (old != null && old.groups.equals(s.groups)) {
            s.hits = old.hits; s.arrows = old.arrows; s.fury = old.fury; s.charge = old.charge;
        }
        if (old != null) s.cooldowns.putAll(old.cooldowns);
        // Evitar bajar temporalmente vida maxima al refrescar el mismo equipo.
        double hp = 0;
        for (Armor a : s.pieces) {
            int delta = 0;
            if (armorEnabled(p, a) && a.special && s.tier > a.tier) {
                delta = Math.max(0, getConfig().getInt("defense." + s.tier + "." + a.piece) - a.defense);
                hp += Math.max(0, getConfig().getDouble("health." + s.tier) * .9 - a.health);
            }
            score(p, "sets." + a.slot, delta, true);
        }
        for (String slot : SLOTS) if (s.pieces.stream().noneMatch(a -> a.slot.equals(slot))) score(p, "sets." + slot, 0, true);
        var attr = p.getAttribute(Attribute.MAX_HEALTH);
        if (attr != null) {
            attr.removeModifier(healthKey);
            if (hp > 0) attr.addModifier(new AttributeModifier(healthKey, hp, AttributeModifier.Operation.ADD_NUMBER));
            if (!p.isDead() && p.getHealth() > attr.getValue()) p.setHealth(attr.getValue());
        }
        boolean access = (publico || ascPublico || owner(p)) && !excluded(p);
        s.access = old == null ? null : old.access;
        if (access && s.access == null) s.access = p.addAttachment(this, "astral.sets.ver", true);
        if (!access && s.access != null) { p.removeAttachment(s.access); s.access = null; }
        states.put(p.getUniqueId(), s);
        if (!s.has("asesino", 4)) clearEffect(p, "asesino", Attribute.MOVEMENT_SPEED);
        if (!s.has("talador", 4)) clearEffect(p, "talador", Attribute.MOVEMENT_SPEED);
        if (!s.has("minero", 4)) clearEffect(p, "minero", Attribute.BLOCK_BREAK_SPEED);
        for (ItemStack it : p.getInventory().getContents()) lore(p, it, s);
        for (String sid : s.counts.keySet()) if (s.has(sid, 4) && (old == null || !old.has(sid, 4))) activation(p);
        boolean track = enabled(p) && s.pieces.stream().anyMatch(a -> a.special);
        if (!track) {
            var task = tierTasks.remove(p.getUniqueId()); if (task != null) task.cancel();
        } else if (!tierTasks.containsKey(p.getUniqueId())) {
            // Solamente especiales equipados: mirar un score, sin leer equipo/inventario mientras no cambia.
            tierTasks.put(p.getUniqueId(), Bukkit.getScheduler().runTaskTimer(this, () -> {
                State current = states.get(p.getUniqueId());
                if (current != null && current.tier != tier(p)) queue(p);
            }, 20, 20));
        }
    }
    private void lore(Player p, ItemStack it, State s) {
        Armor a = armor(it); if (a == null) return;
        var meta = it.getItemMeta();
        var lines = new ArrayList<>(meta.lore() == null ? List.<Component>of() : meta.lore());
        var plain = PlainTextComponentSerializer.plainText();
        // Solo quitar lineas E1. No tocar los bonus historicos ni descripciones de otros plugins.
        lines.removeIf(c -> { String t = plain.serialize(c); return t.startsWith(MARK) || t.startsWith("E1 · ") || t.startsWith(SCALE); });
        if (armorEnabled(p, a)) {
            int count = s.groups.getOrDefault(a.group(), 0);
            lines.add(line(MARK + count + "/4) — " + getConfig().getString("sets." + a.set + ".name"), count >= 4));
            lines.add(line("E1 · " + getConfig().getString("sets." + a.set + ".two"), count >= 2));
            lines.add(line("E1 · " + getConfig().getString("sets." + a.set + ".four"), count >= 4));
            if (a.special && s.tier > a.tier) lines.add(line(SCALE + Math.max(a.defense,
                getConfig().getInt("defense." + s.tier + "." + a.piece)), true));
        }
        if (!Objects.equals(meta.lore(), lines)) { meta.lore(lines); it.setItemMeta(meta); }
    }
    private Component line(String text, boolean active) {
        return Component.text(text, active ? NamedTextColor.GREEN : NamedTextColor.GRAY).decoration(TextDecoration.ITALIC, false);
    }
    private void activation(Player p) {
        for (Player viewer : p.getWorld().getPlayers()) {
            if (!publico && !owner(viewer)) continue;
            if (!viewer.canSee(p) || viewer.getLocation().distanceSquared(p.getLocation()) > 32 * 32) continue;
            int fx = score(viewer, "astral.fx", 1);
            if (fx == 0 || score(viewer, "astral.fx.armadura", 1) == 0) continue;
            viewer.spawnParticle(Particle.ENCHANT, p.getLocation().add(0, 1, 0), fx == 2 ? 14 : 6, .35, .5, .35, .05);
        }
    }
    @EventHandler public void join(PlayerJoinEvent e) { queue(e.getPlayer()); }
    @EventHandler public void commands(PlayerCommandSendEvent e) {
        Player p = e.getPlayer();
        if (!(publico || ascPublico || owner(p)) || excluded(p)) e.getCommands().removeIf(c -> c.equals("sets") || c.equals("astralsets:sets"));
        if (!canAscend(p)) e.getCommands().removeIf(c -> c.equals("ascender") || c.equals("astralsets:ascender"));
    }
    @EventHandler public void world(PlayerChangedWorldEvent e) { quotes.remove(e.getPlayer().getUniqueId()); refresh(e.getPlayer()); }
    @EventHandler public void respawn(PlayerRespawnEvent e) { queue(e.getPlayer()); }
    @EventHandler public void equipment(PlayerArmorChangeEvent e) { queue(e.getPlayer()); }
    @EventHandler(priority=EventPriority.MONITOR) public void click(InventoryClickEvent e) { if (e.getWhoClicked() instanceof Player p) queue(p); }
    @EventHandler(priority=EventPriority.MONITOR) public void drag(InventoryDragEvent e) { if (e.getWhoClicked() instanceof Player p) queue(p); }
    @EventHandler(priority=EventPriority.MONITOR) public void close(InventoryCloseEvent e) { if (e.getPlayer() instanceof Player p) queue(p); }
    @EventHandler(priority=EventPriority.MONITOR) public void open(InventoryOpenEvent e) { if (e.getPlayer() instanceof Player p) queue(p); }
    @EventHandler public void quit(PlayerQuitEvent e) {
        Player p = e.getPlayer(); clear(p);
        var task = tierTasks.remove(p.getUniqueId()); if (task != null) task.cancel();
        for (ItemStack it : p.getInventory().getContents()) loreOff(it);
        states.remove(p.getUniqueId()); quotes.remove(p.getUniqueId()); queued.remove(p.getUniqueId());
    }
    private void loreOff(ItemStack it) {
        if (armor(it) == null) return;
        var m = it.getItemMeta(); var ls = m.lore(); if (ls == null) return;
        var plain = PlainTextComponentSerializer.plainText();
        ls.removeIf(c -> { String t = plain.serialize(c); return t.startsWith(MARK) || t.startsWith("E1 · ") || t.startsWith(SCALE); });
        m.lore(ls); it.setItemMeta(m);
    }
    private State state(Player p) { return enabled(p) ? states.get(p.getUniqueId()) : null; }
    private Player attacker(EntityDamageEvent e) {
        Entity causing = e.getDamageSource().getCausingEntity();
        if (causing instanceof Player p) return p;
        return summonOwner(causing);
    }
    private Player summonOwner(Entity e) {
        if (e == null) return null;
        String owner = e.getPersistentDataContainer().get(summonOwner, PersistentDataType.STRING);
        try { return owner == null ? null : Bukkit.getPlayer(UUID.fromString(owner)); } catch (IllegalArgumentException ex) { return null; }
    }
    private boolean enemy(LivingEntity v) {
        if (!(v instanceof Mob) || v instanceof Player || v.isInvulnerable() || v.isDead()) return false;
        if (v instanceof Tameable t && t.isTamed()) return false;
        var tags = v.getScoreboardTags();
        if (tags.contains("astral.invocacion") || tags.contains("astral.mascota") || tags.contains("asw.protected")
                || tags.contains("astral.mercader") || tags.contains("astral.no_combat_xp")) return false;
        return v instanceof Enemy || tags.stream().anyMatch(t -> t.startsWith("astral.mt") || t.startsWith("astral.jm") || t.equals("astral.jefe"));
    }
    private boolean arrow(EntityDamageEvent e) { return e.getDamageSource().getDirectEntity() instanceof AbstractArrow; }
    private boolean spell(EntityDamageEvent e) {
        var t = e.getDamageSource().getDamageType();
        return t == org.bukkit.damage.DamageType.MAGIC || t == org.bukkit.damage.DamageType.INDIRECT_MAGIC;
    }
    private boolean melee(EntityDamageEvent e) { return e.getDamageSource().getDirectEntity() instanceof Player && !spell(e)
        && (e.getCause() == EntityDamageEvent.DamageCause.ENTITY_ATTACK || e.getCause() == EntityDamageEvent.DamageCause.ENTITY_SWEEP_ATTACK); }
    private boolean back(Player p, LivingEntity victim) {
        var offset = p.getLocation().toVector().subtract(victim.getLocation().toVector()).setY(0);
        return offset.lengthSquared() > .001 && victim.getLocation().getDirection().setY(0).normalize().dot(offset.normalize()) < -.5;
    }
    private boolean wet(Player p) { return p.isInWater() || (p.getWorld().hasStorm() && p.getWorld().getHighestBlockYAt(p.getLocation()) <= p.getLocation().getBlockY()); }
    private boolean ready(State s, String key, long millis) {
        long now = System.currentTimeMillis(); if (s.cooldowns.getOrDefault(key, 0L) > now) return false;
        s.cooldowns.put(key, now + millis); return true;
    }
    private double damage(Player p) { return getConfig().getDouble("damage." + tier(p), 100); }
    private double rule(String sid, String key) { return getConfig().getDouble("rules." + sid + "." + key); }
    private void heal(Player p, double pct) {
        if (p.isDead()) return;
        double max = p.getAttribute(Attribute.MAX_HEALTH).getValue();
        p.setHealth(Math.min(max, p.getHealth() + max * pct));
    }
    @EventHandler(priority=EventPriority.HIGHEST, ignoreCancelled=true)
    public void damage(EntityDamageEvent e) {
        if (extra) { if (!(e.getEntity() instanceof Player)) e.setDamage(extraAmount); return; }
        Player p = attacker(e);
        if (p == null || !(e.getEntity() instanceof LivingEntity v) || !enemy(v)) return;
        State s = state(p); if (s == null) return;
        double bonus = 0;
        boolean summon = summonOwner(e.getDamageSource().getCausingEntity()) != null;
        if (summon && s.has("invocador", 2)) bonus += rule("invocador", "damage");
        if (melee(e) && s.has("berserker", 2)) bonus += rule("berserker", "damage");
        if (spell(e) && s.has("mago", 2)) bonus += rule("mago", "damage");
        if (arrow(e) && s.has("arquero", 2)) bonus += rule("arquero", "damage");
        if (melee(e) && back(p, v) && s.has("asesino", 2)) bonus += rule("asesino", "back");
        if (melee(e) && s.has("asesino", 4) && s.charge) bonus += rule("asesino", "charge");
        if (s.has("agua", 2) && wet(p)) bonus += rule("agua", s.has("agua", 4) ? "damage_four" : "damage_two");
        if (s.has("carnivora", 2) && v.getHealth() < v.getAttribute(Attribute.MAX_HEALTH).getValue() * rule("carnivora", "below")) bonus += rule("carnivora", "damage");
        if (s.has("berserker", 4) && s.fury > System.currentTimeMillis()) bonus += rule("berserker", "fury");
        e.setDamage(e.getDamage() * (1 + bonus));
    }
    @EventHandler(priority=EventPriority.MONITOR, ignoreCancelled=true)
    public void afterDamage(EntityDamageEvent e) {
        if (extra || e.getFinalDamage() <= 0) return;
        if (e.getEntity() instanceof Player victim) {
            State st = state(victim); if (st != null && st.has("agua", 4) && wet(victim)) victim.setRemainingAir(victim.getMaximumAir());
            return;
        }
        Player p = attacker(e);
        if (p == null || !(e.getEntity() instanceof LivingEntity v) || !enemy(v)) return;
        State s = state(p); if (s == null) return;
        if (s.has("agua", 4) && wet(p)) p.setRemainingAir(p.getMaximumAir());
        if (melee(e)) {
            if (s.has("asesino", 4) && s.charge) { s.charge = false; effect(p, "asesino", Attribute.MOVEMENT_SPEED, (long)rule("asesino", "speed_ticks")); }
            s.hits++;
            if (s.has("berserker", 4) && s.hits % (int)rule("berserker", "hits") == 0) { s.fury = System.currentTimeMillis() + (long)rule("berserker", "fury_ms"); wave(p, v, rule("berserker", "wave"), true); }
            if (s.has("segador", 4) && s.hits % (int)rule("segador", "hits") == 0) wave(p, v, rule("segador", "wave"), false);
        }
        if (s.has("arquero", 4) && arrow(e) && e.getDamageSource().getDirectEntity().getPersistentDataContainer().has(new NamespacedKey(this, "quinta"))) {
            var projectile = e.getDamageSource().getDirectEntity();
            projectile.getPersistentDataContainer().remove(new NamespacedKey(this, "quinta"));
            wave(p, v, rule("arquero", "wave"), false);
        }
        if (e.getFinalDamage() < v.getHealth()) return;
        if (s.has("segador", 2)) heal(p, rule("segador", "heal"));
        if (s.has("carnivora", 4)) heal(p, rule("carnivora", "heal"));
        if (s.has("mago", 4) && spell(e) && ready(s, "mana", (long)rule("mago", "cooldown_ms"))) mana(p, getConfig().getDouble("spell_cost." + tier(p)) * rule("mago", "refund"), false);
        if (s.has("invocador", 4) && summonOwner(e.getDamageSource().getCausingEntity()) != null && ready(s, "invocador", (long)rule("invocador", "cooldown_ms"))) {
            heal(p, rule("invocador", "heal")); mana(p, rule("invocador", "refund"), true);
        }
        if (s.has("asesino", 4) && melee(e) && back(p, v) && ready(s, "asesino", (long)rule("asesino", "cooldown_ms"))) s.charge = true;
    }
    @EventHandler(priority=EventPriority.MONITOR, ignoreCancelled=true)
    public void shoot(EntityShootBowEvent e) {
        if (!(e.getEntity() instanceof Player p) || !(e.getProjectile() instanceof AbstractArrow a)) return;
        State s = state(p); if (s == null || !s.has("arquero", 4)) return;
        if (++s.arrows % (int)rule("arquero", "shots") == 0) {
            a.setPierceLevel(Math.max((int)rule("arquero", "pierce"), a.getPierceLevel()));
            a.getPersistentDataContainer().set(new NamespacedKey(this, "quinta"), PersistentDataType.BYTE, (byte) 1);
        }
    }
    private void wave(Player p, LivingEntity target, double pct, boolean stun) {
        Location center = target.getLocation(); double amount = damage(p) * pct;
        Bukkit.getScheduler().runTask(this, () -> {
            if (!p.isOnline() || !enabled(p) || p.getWorld() != center.getWorld()) return;
            int n = 0;
            double radius = rule("onda", "radius");
            for (Entity e : center.getWorld().getNearbyEntities(center, radius, radius, radius)) {
                if (!(e instanceof LivingEntity le) || !enemy(le)) continue;
                int ticks = le.getNoDamageTicks(); double before = le.getHealth(); le.setNoDamageTicks(0);
                extra = true; extraAmount = amount;
                try { le.damage(amount, p); } finally { extra = false; le.setNoDamageTicks(ticks); }
                // Paper efectua la cancelacion de daño normalmente; inmovilizar solo si perdio vida.
                if (stun && le.getHealth() < before && !le.getScoreboardTags().contains("astral.sinestados") && le instanceof Mob mob && mob.hasAI()) {
                    mob.setAI(false);
                    stunned.add(mob);
                    Bukkit.getScheduler().runTaskLater(this, () -> { if (mob.isValid()) mob.setAI(true); stunned.remove(mob); }, (long)rule("berserker", "stun_ticks"));
                }
                if (++n >= (int)rule("onda", "targets")) break;
            }
        });
    }
    private void clearEffect(Player p, String sid, Attribute type) {
        var task = effects.remove(p.getUniqueId() + ":" + sid); if (task != null) task.cancel();
        var attr = p.getAttribute(type); if (attr != null) attr.removeModifier(new NamespacedKey(this, sid));
    }
    private void effect(Player p, String sid, Attribute type, long duration) {
        clearEffect(p, sid, type);
        var attr = p.getAttribute(type); if (attr == null) return;
        attr.addModifier(new AttributeModifier(new NamespacedKey(this, sid), rule("velocidad", "amount"), AttributeModifier.Operation.ADD_SCALAR));
        effects.put(p.getUniqueId() + ":" + sid, Bukkit.getScheduler().runTaskLater(this, () -> clearEffect(p, sid, type), duration));
    }
    /** API publica opcional por reflexion: no exigir ni empaquetar AuraSkills/Vault. */
    private void mana(Player p, double amount, boolean fraction) {
        if (!Bukkit.getPluginManager().isPluginEnabled("AuraSkills")) return;
        try {
            Class<?> api = Class.forName("dev.aurelium.auraskills.api.AuraSkillsApi");
            Object instance = api.getMethod("get").invoke(null);
            Object user = api.getMethod("getUser", UUID.class).invoke(instance, p.getUniqueId());
            Class<?> u = Class.forName("dev.aurelium.auraskills.api.user.SkillsUser");
            double max = ((Number)u.getMethod("getMaxMana").invoke(user)).doubleValue();
            double now = ((Number)u.getMethod("getMana").invoke(user)).doubleValue();
            u.getMethod("setMana", double.class).invoke(user, Math.min(max, now + (fraction ? max * amount : amount)));
        } catch (ReflectiveOperationException ex) {
            getLogger().warning("No se pudo devolver mana: " + ex.getClass().getSimpleName());
        }
    }
    @EventHandler(priority=EventPriority.MONITOR, ignoreCancelled=true)
    public void block(BlockBreakEvent e) {
        Player p = e.getPlayer(); State s = state(p);
        if (s == null || p.getGameMode() != GameMode.SURVIVAL || !e.isDropItems()) return;
        String name = e.getBlock().getType().name();
        String sid = name.endsWith("_ORE") || name.equals("ANCIENT_DEBRIS") ? "minero" : Tag.LOGS.isTagged(e.getBlock().getType()) ? "talador" : "";
        if (sid.isEmpty()) return;
        if (s.has(sid, 2) && Math.random() < rule("recoleccion", "chance") && ready(s, "recoleccion", (long)rule("recoleccion", "cooldown_ms"))) heal(p, rule("recoleccion", "heal"));
        if (s.has(sid, 4)) effect(p, sid, sid.equals("minero") ? Attribute.BLOCK_BREAK_SPEED : Attribute.MOVEMENT_SPEED, (long)rule("recoleccion", "effect_ticks"));
    }
    @Override public boolean onCommand(CommandSender sender, Command cmd, String label, String[] args) {
        boolean asc = cmd.getName().equalsIgnoreCase("ascender");
        if (args.length > 0 && args[0].equalsIgnoreCase("publico")) {
            if (!sender.hasPermission("astral.sets.admin")) return true;
            if (args.length != 2 || !(args[1].equalsIgnoreCase("si") || args[1].equalsIgnoreCase("no"))) {
                sender.sendMessage("Uso: /" + cmd.getName() + " publico si|no"); return true;
            }
            boolean value = args[1].equalsIgnoreCase("si");
            if (asc) ascPublico = value; else publico = value;
            getConfig().set(asc ? "ascender-publico" : "publico", value); saveConfig();
            quotes.clear(); Bukkit.getOnlinePlayers().forEach(player -> { refresh(player); player.updateCommands(); });
            sender.sendMessage(cmd.getName() + ": " + (value ? "público" : "solo ByTrainx")); return true;
        }
        if (!(sender instanceof Player p)) { sender.sendMessage("Usá este comando dentro del juego."); return true; }
        if (asc) {
            if (!canAscend(p)) { p.sendMessage("Este sistema todavía no está disponible."); return true; }
            boolean confirm = args.length == 1 && args[0].equalsIgnoreCase("confirmar");
            // Los comandos nativos anidados en 26.1 se encolan hasta salir del contexto actual.
            // Transaccion completa fuera de ese contexto para verificar /item antes de cobrar.
            Bukkit.getScheduler().runTask(this, () -> {
                if (p.isOnline() && canAscend(p)) ascend(p, confirm);
            }); return true;
        }
        if (!(publico || ascPublico || owner(p)) || excluded(p)) { p.sendMessage("Este sistema todavía no está disponible."); return true; }
        if (args.length == 0) {
            Bukkit.dispatchCommand(Bukkit.getConsoleSender(), "dialog show " + p.getName() + " astral_sets:inicio");
            return true;
        }
        Bukkit.dispatchCommand(Bukkit.getConsoleSender(), "dialog clear " + p.getName());
        refresh(p); State s = states.get(p.getUniqueId());
        p.sendMessage(Component.text("Armaduras — tus bonus (tier " + tier(p) + ")", NamedTextColor.GOLD));
        for (String sid : getConfig().getConfigurationSection("sets").getKeys(false)) {
            int n = s.counts.getOrDefault(sid, 0);
            p.sendMessage(line(getConfig().getString("sets." + sid + ".name") + " (" + n + "/4)", n >= 4));
            p.sendMessage(line(getConfig().getString("sets." + sid + ".two"), n >= 2));
            p.sendMessage(line(getConfig().getString("sets." + sid + ".four"), n >= 4));
        }
        p.sendMessage(Component.text("Forja: sostené una armadura común y hacé clic para ascender.", NamedTextColor.YELLOW)
            .clickEvent(net.kyori.adventure.text.event.ClickEvent.runCommand("/ascender")));
        return true;
    }
    @SuppressWarnings({"rawtypes", "unchecked"})
    private Object economy() throws ReflectiveOperationException {
        Class api = Class.forName("net.milkbowl.vault.economy.Economy");
        var reg = Bukkit.getServicesManager().getRegistration(api);
        if (reg == null) throw new IllegalStateException("Sin proveedor de economía");
        return reg.getProvider();
    }
    private boolean withdraw(Player p, double price) throws ReflectiveOperationException {
        Object econ = economy(); Class<?> api = Class.forName("net.milkbowl.vault.economy.Economy");
        Object response = api.getMethod("withdrawPlayer", OfflinePlayer.class, double.class).invoke(econ, p, price);
        return (boolean) response.getClass().getMethod("transactionSuccess").invoke(response);
    }
    private void ascend(Player p, boolean confirm) {
        Bukkit.dispatchCommand(Bukkit.getConsoleSender(), "dialog clear " + p.getName());
        ItemStack held = p.getInventory().getItemInMainHand(); String iid = id(held);
        var recipe = getConfig().getConfigurationSection("ascensions." + iid);
        if (recipe == null) { p.sendMessage("Sostené una armadura común con tier siguiente existente. Las especiales no se ascienden."); return; }
        int targetTier = recipe.getInt("tier");
        if (targetTier >= 6 && (score(p, "astral.renac", 0) < 1 || score(p, "astral.santuario", 0) < 1)) {
            List<String> falta = new ArrayList<>();
            if (score(p, "astral.renac", 0) < 1) falta.add("Renacimiento (al menos 1)");
            if (score(p, "astral.santuario", 0) < 1) falta.add("vencer el Santuario");
            p.sendMessage("§cPara ascender a T" + targetTier + " te falta: " + String.join(" y ", falta) + "."); return;
        }
        double price = recipe.getDouble("price");
        if (!confirm) {
            quotes.put(p.getUniqueId(), new Quote(held.serializeAsBytes(), iid, System.currentTimeMillis() + 30000));
            p.sendMessage("Ascender a T" + targetTier + ": " + (long)price + "$ y materiales:");
            for (var ing : recipe.getMapList("ingredients")) p.sendMessage("• " + ing.get("count") + " × " + ing.get("id"));
            p.sendMessage(Component.text("Confirmar ascenso (30 s). Conserva tus mejoras y desgaste.", NamedTextColor.GREEN)
                .clickEvent(net.kyori.adventure.text.event.ClickEvent.runCommand("/ascender confirmar"))); return;
        }
        Quote quote = quotes.remove(p.getUniqueId());
        if (quote == null || quote.until < System.currentTimeMillis() || !quote.id.equals(iid) || !Arrays.equals(quote.item, held.serializeAsBytes())) {
            p.sendMessage("La cotización venció o cambió tu objeto. Usá /ascender de nuevo."); return;
        }
        ItemStack[] original = p.getInventory().getStorageContents();
        ItemStack[] remaining = Arrays.stream(original).map(it -> it == null ? null : it.clone()).toArray(ItemStack[]::new);
        int handSlot = p.getInventory().getHeldItemSlot();
        for (var ing : recipe.getMapList("ingredients")) {
            int needed = ((Number)ing.get("count")).intValue();
            for (int i = 0; i < remaining.length && needed > 0; i++) {
                ItemStack it = remaining[i]; if (it == null || i == handSlot) continue;
                boolean match = ing.get("kind").equals("c") ? id(it).equals(ing.get("id")) :
                    it.getType().getKey().toString().equals(ing.get("id")) && id(it).isEmpty();
                if (!match) continue;
                int take = Math.min(needed, it.getAmount()); needed -= take;
                it.setAmount(it.getAmount() - take); if (it.getAmount() == 0) remaining[i] = null;
            }
            if (needed != 0) { p.sendMessage("§cTe faltan " + needed + " × " + ing.get("id") + " para ascender a T" + targetTier + "."); return; }
        }
        try {
            economy(); // Fallar antes de tocar objetos si Vault no está disponible.
            int level = held.getEnchantments().entrySet().stream().filter(e -> e.getKey().getKey().toString().equals("astral:mejora_armadura"))
                .mapToInt(Map.Entry::getValue).max().orElse(0);
            if (level < 0 || level > 10) { p.sendMessage("Nivel de mejora inválido."); return; }
            ItemStack before = held.clone(); score(p, "sets.ok", 0, true);
            Bukkit.dispatchCommand(Bukkit.getConsoleSender(), "execute as " + p.getName() + " store success score @s sets.ok run item modify entity @s weapon.mainhand astral_sets:ascender/" + iid + "/" + level);
            ItemStack after = p.getInventory().getItemInMainHand();
            if (score(p, "sets.ok", 0) != 1 || !id(after).equals(recipe.getString("target"))) {
                p.getInventory().setItemInMainHand(before);
                p.sendMessage("Falta el complemento E1 al final de los datapacks. No se cobró nada."); return;
            }
            after = after.withType(Material.matchMaterial(getConfig().getString("armor." + recipe.getString("target") + ".base")));
            // Mantener modificadores personales (reforja, plugins) que no pertenecen a la plantilla anterior.
            var meta = after.getItemMeta(); var oldMeta = before.getItemMeta(); var mods = oldMeta.getAttributeModifiers();
            if (mods != null) for (var entry : mods.entries()) {
                var m = entry.getValue();
                if (m.getKey().toString().startsWith("astral:" + iid + ".")) continue;
                var current = meta.getAttributeModifiers(entry.getKey());
                if (current != null) for (var cm : new ArrayList<>(current)) if (cm.getKey().equals(m.getKey())) meta.removeAttributeModifier(entry.getKey(), cm);
                meta.addAttributeModifier(entry.getKey(), m);
            }
            if (oldMeta.hasCustomName()) meta.customName(oldMeta.customName());
            if (meta instanceof Damageable d && oldMeta instanceof Damageable old) d.setDamage(old.getDamage());
            after.setItemMeta(meta); remaining[handSlot] = after;
            // Un solo hilo: la cotización y toda la validación se completan antes del cobro final.
            if (!withdraw(p, price)) { p.sendMessage("§cNecesitás " + String.format(Locale.GERMAN, "%,d", (long)price) + "$ para ascender a T" + targetTier + ". No se consumió nada."); p.getInventory().setItemInMainHand(before); return; }
            p.getInventory().setStorageContents(remaining);
            quotes.remove(p.getUniqueId()); refresh(p);
            p.sendMessage("Listo: ascendiste a T" + targetTier + " y conservaste tus mejoras.");
        } catch (ReflectiveOperationException | IllegalStateException ex) {
            p.getInventory().setStorageContents(original);
            p.sendMessage("La economía no está disponible. No se consumió tu equipo.");
            getLogger().warning("Ascender: " + ex.getClass().getSimpleName());
        }
    }
}
