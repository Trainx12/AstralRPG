package astral;

import java.util.*;
import org.bukkit.*;
import org.bukkit.attribute.*;
import org.bukkit.entity.*;
import org.bukkit.event.*;
import org.bukkit.event.entity.*;
import org.bukkit.inventory.ItemStack;
import org.bukkit.persistence.PersistentDataType;
import org.bukkit.potion.*;

/** Efectos públicos. El scoreboard del datapack es la única llave de emergencia. */
public final class AstralMesaNuevos implements Listener {
    public static final Set<String> IDS = Set.of("crecimiento", "recuperacion", "ultimo_aliento",
        "matagigantes", "ejecutor", "combo", "alcance", "quiebra", "renuevo", "purificar",
        "escudo_sagrado", "amplitud", "concentracion", "escarcha");
    final AstralMesa plugin;
    final NamespacedKey growth = NamespacedKey.fromString("astral:crecimiento"),
        sacred = NamespacedKey.fromString("astral:escudo_sagrado"),
        reach = NamespacedKey.fromString("astral:alcance"), cooldown = NamespacedKey.fromString("astral:ultimo_aliento_hasta");
    final Map<UUID, Long> damaged = new HashMap<>();
    record Chain(UUID target, long at, int hits) {}
    record Break(int level, long until) {}
    record Renew(UUID source, int level, long next, int left) {}
    record Shield(double previous, double granted, long until) {}
    final Map<UUID, Chain> chains = new HashMap<>();
    final Map<UUID, Break> breaks = new HashMap<>();
    final Map<UUID, Renew> renews = new HashMap<>();
    final Map<UUID, Shield> shields = new HashMap<>();
    java.util.function.DoubleSupplier random = Math::random;
    long tick;

    public AstralMesaNuevos(AstralMesa plugin) {
        this.plugin = plugin;
        Bukkit.getPluginManager().registerEvents(this, plugin);
        Bukkit.getScheduler().runTaskTimer(plugin, this::update, 1, 1);
    }
    public boolean enabled() {
        var obj = Bukkit.getScoreboardManager().getMainScoreboard().getObjective("astral.encnuevos");
        return obj == null || obj.getScore("#pub").getScore() != -1;
    }
    public static boolean accepts(String key, ItemStack item) {
        if (item == null) return false;
        String id = AstralMesaMagia.itemId(item), mat = item.getType().name();
        boolean armor = mat.endsWith("_HELMET") || mat.endsWith("_CHESTPLATE") || mat.endsWith("_LEGGINGS") || mat.endsWith("_BOOTS");
        boolean staff = id.matches("baston_([1-9]|10)"), blast = id.equals("varita_estallido");
        return switch (key) {
            case "crecimiento", "recuperacion" -> armor;
            case "ultimo_aliento" -> mat.endsWith("_CHESTPLATE");
            // Espadas, hachas, guadañas y cuchillos Astral; nunca lanzas ni herramientas vanilla.
            case "matagigantes", "ejecutor", "combo" -> id.startsWith("espada_") || id.startsWith("hacha_") || id.startsWith("guadana_") || id.startsWith("cuchillo_");
            case "alcance", "quiebra" -> id.startsWith("lanza_");
            case "renuevo", "purificar", "escudo_sagrado" -> id.equals("varita_curacion");
            case "amplitud" -> blast;
            case "concentracion", "escarcha" -> staff || blast;
            default -> false;
        };
    }
    int level(ItemStack item, String key) {
        if (!enabled() || !accepts(key, item)) return 0;
        var ench = Registry.ENCHANTMENT.get(NamespacedKey.fromString("astral:" + key));
        return ench == null ? 0 : Math.min(ench.getMaxLevel(), item.getEnchantmentLevel(ench));
    }
    int hand(Player p, String key) { return level(p.getInventory().getItemInMainHand(), key); }
    int armor(Player p, String key, boolean sum) {
        int n = 0;
        for (var item : p.getInventory().getArmorContents()) n = sum ? n + level(item,key) : Math.max(n,level(item,key));
        return n;
    }
    void modifier(Player p, Attribute type, NamespacedKey key, double amount, AttributeModifier.Operation operation) {
        var attr = p.getAttribute(type);
        if (attr == null) return;
        var old = attr.getModifiers().stream().filter(m -> m.getKey().equals(key)).findFirst().orElse(null);
        if (old != null && old.getAmount() == amount) return;
        if (old != null) attr.removeModifier(old);
        if (amount != 0) attr.addModifier(new AttributeModifier(key, amount, operation));
        if (type == Attribute.MAX_HEALTH && p.getHealth() > attr.getValue()) p.setHealth(attr.getValue());
    }
    void sync(Player p) {
        // Un cierre abrupto puede guardar el atributo del escudo sin su temporizador en memoria.
        var absorption=p.getAttribute(Attribute.MAX_ABSORPTION);
        if (!shields.containsKey(p.getUniqueId()) && absorption!=null && absorption.getModifiers().stream().anyMatch(m -> m.getKey().equals(sacred))) {
            modifier(p,Attribute.MAX_ABSORPTION,sacred,0,AttributeModifier.Operation.ADD_NUMBER);
            p.setAbsorptionAmount(Math.min(p.getAbsorptionAmount(),absorption.getValue()));
        }
        modifier(p, Attribute.MAX_HEALTH, growth, armor(p,"crecimiento",true)*.01, AttributeModifier.Operation.MULTIPLY_SCALAR_1);
        modifier(p, Attribute.ENTITY_INTERACTION_RANGE, reach, hand(p,"alcance")*.25, AttributeModifier.Operation.ADD_NUMBER);
        for (int n=1;n<=3;n++) {
            String tag="astral.recup"+n;
            if (armor(p,"recuperacion",false)==n) p.addScoreboardTag(tag); else p.removeScoreboardTag(tag);
        }
        if (enabled() && tick-damaged.getOrDefault(p.getUniqueId(),tick-100)>=100) p.addScoreboardTag("astral.concentrado");
        else p.removeScoreboardTag("astral.concentrado");
        if (hand(p,"ejecutor")>0) p.addScoreboardTag("astral.ejecutor"); else p.removeScoreboardTag("astral.ejecutor");
        for(int n=1;n<=2;n++) {
            if(hand(p,"amplitud")==n) p.addScoreboardTag("astral.amplitud"+n); else p.removeScoreboardTag("astral.amplitud"+n);
        }
    }
    void update() {
        tick++;
        for (Player p:Bukkit.getOnlinePlayers()) {
            sync(p);
            Long until=p.getPersistentDataContainer().get(cooldown,PersistentDataType.LONG);
            if (until!=null && until<=System.currentTimeMillis()) {
                p.getPersistentDataContainer().remove(cooldown);
                p.sendActionBar(net.kyori.adventure.text.Component.text("Último Aliento vuelve a estar listo."));
            }
        }
        breaks.values().removeIf(b -> !enabled() || b.until<=tick);
        chains.values().removeIf(c -> !enabled() || tick-c.at>=40);
        shields.entrySet().removeIf(en -> {
            Player p=Bukkit.getPlayer(en.getKey()); Shield s=en.getValue();
            if (p==null) return false;
            if (enabled() && tick<s.until && !p.isDead()) return false;
            clearShield(p,s);
            return true;
        });
        renews.entrySet().removeIf(en -> {
            Player p=Bukkit.getPlayer(en.getKey()); Renew r=en.getValue();
            if (!enabled() || p==null || p.isDead()) return true;
            if (tick<r.next) return false;
            heal(p, max(p)*.01*r.level, r.source);
            en.setValue(new Renew(r.source,r.level,tick+20,r.left-1));
            return r.left<=1;
        });
        // No conservar jugadores desconectados en estructuras por tick.
        if (tick%200==0) damaged.keySet().removeIf(id -> Bukkit.getPlayer(id)==null);
    }
    static double max(Player p) { return p.getAttribute(Attribute.MAX_HEALTH).getValue(); }
    void heal(Player target, double amount, UUID source) {
        var event=new EntityRegainHealthEvent(target,amount,EntityRegainHealthEvent.RegainReason.CUSTOM);
        Bukkit.getPluginManager().callEvent(event);
        if (!event.isCancelled()) {
            double before=target.getHealth(); target.setHealth(Math.min(max(target),before+Math.max(0,event.getAmount())));
            plugin.magia.stats(source,target,target.getHealth()-before);
        }
    }
    /** Se llama una vez por receptor al lanzar la cura, antes de aplicar su curación. */
    void cured(Player source, Player target) {
        int renew=hand(source,"renuevo"), shield=hand(source,"escudo_sagrado");
        if (renew>0) renews.put(target.getUniqueId(),new Renew(source.getUniqueId(),renew,tick+20,3));
        if (hand(source,"purificar")>0) for (var type:List.of(PotionEffectType.WITHER,PotionEffectType.POISON,PotionEffectType.SLOWNESS,PotionEffectType.WEAKNESS,PotionEffectType.BLINDNESS))
            if (target.hasPotionEffect(type)) { target.removePotionEffect(type); break; }
        if (shield>0 && target.getHealth()>=max(target)-.00001) {
            Shield old=shields.get(target.getUniqueId());
            double previous=old==null ? target.getAbsorptionAmount() : Math.min(old.previous,target.getAbsorptionAmount());
            double grant=max(target)*shield*.05;
            modifier(target,Attribute.MAX_ABSORPTION,sacred,grant,AttributeModifier.Operation.ADD_NUMBER);
            target.setAbsorptionAmount(Math.max(previous,grant));
            shields.put(target.getUniqueId(),new Shield(previous,Math.max(0,grant-previous),tick+200));
        }
    }
    void clearShield(Player p, Shield s) {
        double current=p.getAbsorptionAmount();
        p.setAbsorptionAmount(current-Math.min(s.granted,Math.max(0,current-s.previous)));
        modifier(p,Attribute.MAX_ABSORPTION,sacred,0,AttributeModifier.Operation.ADD_NUMBER);
    }
    boolean spell(EntityDamageByEntityEvent e,Player p) { return plugin.magia.spell(e,p); }
    @EventHandler(priority=EventPriority.LOWEST,ignoreCancelled=true)
    public void prepare(EntityDamageByEntityEvent e) {
        if(e.getDamager() instanceof Player p) sync(p);
    }
    double concentration(Player p) {
        return tick-damaged.getOrDefault(p.getUniqueId(),tick-100)>=100 ? hand(p,"concentracion")*.02 : 0;
    }
    int tier(LivingEntity mob,Player p,boolean own) {
        var progression=Bukkit.getPluginManager().getPlugin("AstralProgression");
        if (progression==null) return 0;
        try {
            return (int)(own ? progression.getClass().getMethod("playerTier",Player.class,String.class).invoke(progression,p,"fighting") :
                progression.getClass().getMethod("tier",LivingEntity.class).invoke(progression,mob));
        } catch (ReflectiveOperationException ex) { return 0; }
    }
    @EventHandler(priority=EventPriority.HIGH,ignoreCancelled=true)
    public void combat(EntityDamageByEntityEvent e) {
        if (!(e.getDamager() instanceof Player p) || !(e.getEntity() instanceof LivingEntity mob) || !enabled()) return;
        if (spell(e,p)) {
            // Bastones ya suman Concentración al #pct del cast; Estallido no pasa por cast.
            if (AstralMesaMagia.itemId(p.getInventory().getItemInMainHand()).equals("varita_estallido")) e.setDamage(e.getDamage()*(1+concentration(p)));
            return;
        }
        if (e.getCause()!=EntityDamageEvent.DamageCause.ENTITY_ATTACK && e.getCause()!=EntityDamageEvent.DamageCause.ENTITY_SWEEP_ATTACK) return;
        int giant=hand(p,"matagigantes"), combo=hand(p,"combo");
        double bonus=0;
        int own=tier(mob,p,true);
        if (giant>0 && own>0 && tier(mob,p,false)>own) bonus+=giant*.03;
        if (combo>0) {
            Chain old=chains.get(p.getUniqueId());
            int hits=old!=null && old.target.equals(mob.getUniqueId()) && tick-old.at<40 ? old.hits+1 : 1;
            bonus+=Math.min(hits,combo*5)*.01;
        }
        // Ejecutor se compara con Temple en astral_temple.sk, sin doble multiplicador.
        e.setDamage(e.getDamage()*(1+bonus));
    }
    @EventHandler(priority=EventPriority.HIGH,ignoreCancelled=true)
    public void broken(EntityDamageEvent e) {
        Break b=breaks.get(e.getEntity().getUniqueId());
        if (enabled() && b!=null && tick<b.until) e.setDamage(e.getDamage()*(1+b.level*.03));
    }
    @EventHandler(priority=EventPriority.MONITOR,ignoreCancelled=true)
    public void hit(EntityDamageByEntityEvent e) {
        if (!(e.getDamager() instanceof Player p) || !(e.getEntity() instanceof LivingEntity mob) || !enabled() || e.getFinalDamage()<=0) return;
        if (spell(e,p)) {
            if (hand(p,"escarcha")>0 && !(mob instanceof Player) && !boss(mob) && random.getAsDouble()<.10)
                mob.addPotionEffect(new PotionEffect(PotionEffectType.SLOWNESS,40,1));
            return;
        }
        if (e.getCause()!=EntityDamageEvent.DamageCause.ENTITY_ATTACK && e.getCause()!=EntityDamageEvent.DamageCause.ENTITY_SWEEP_ATTACK) return;
        if (hand(p,"combo")>0) {
            Chain old=chains.get(p.getUniqueId());
            int hits=old!=null && old.target.equals(mob.getUniqueId()) && tick-old.at<40 ? old.hits+1 : 1;
            chains.put(p.getUniqueId(),new Chain(mob.getUniqueId(),tick,Math.min(hits,15)));
        } else chains.remove(p.getUniqueId());
        int n=hand(p,"quiebra");
        if (n>0 && !(mob instanceof Player)) breaks.put(mob.getUniqueId(),new Break(n,tick+80));
    }
    boolean boss(LivingEntity mob) {
        if (mob.getScoreboardTags().contains("astral.sinestados") || mob instanceof Wither || mob instanceof EnderDragon || mob instanceof Warden || mob instanceof ElderGuardian) return true;
        var other=Bukkit.getPluginManager().getPlugin("AstralJefesInmunes");
        if (other!=null) try {
            var m=other.getClass().getDeclaredMethod("esJefe",LivingEntity.class); m.setAccessible(true);
            return (boolean)m.invoke(other,mob);
        } catch (ReflectiveOperationException ex) { return true; } // Fallar sin aplicar estados.
        // Sin detector de jefes no arriesgar estados sobre mobs de plugins.
        return true;
    }
    @EventHandler(priority=EventPriority.MONITOR,ignoreCancelled=true)
    public void damaged(EntityDamageEvent e) {
        if (e.getEntity() instanceof Player p && e.getFinalDamage()>0) {
            damaged.put(p.getUniqueId(),tick);p.removeScoreboardTag("astral.concentrado");
        }
    }
    boolean pvp(EntityDamageEvent e,Player p) {
        if (p.getWorld().getName().toLowerCase(Locale.ROOT).matches(".*(arena|duel).*")) return true;
        if (e instanceof EntityDamageByEntityEvent hit) {
            if (hit.getDamager() instanceof Player) return true;
            if (hit.getDamager() instanceof Projectile arrow && arrow.getShooter() instanceof Player) return true;
            if (hit.getDamageSource().getCausingEntity() instanceof Player) return true;
        }
        return false;
    }
    @EventHandler(priority=EventPriority.HIGHEST,ignoreCancelled=true)
    public void lastBreath(EntityDamageEvent e) {
        if (!(e.getEntity() instanceof Player p) || level(p.getInventory().getChestplate(),"ultimo_aliento")==0 || pvp(e,p) || e.getFinalDamage()<p.getHealth()) return;
        long until=p.getPersistentDataContainer().getOrDefault(cooldown,PersistentDataType.LONG,0L);
        if (until>System.currentTimeMillis() || e.getCause()==EntityDamageEvent.DamageCause.VOID || e.getCause()==EntityDamageEvent.DamageCause.SUICIDE) return;
        e.setCancelled(true);p.setHealth(max(p)*.10);
        damaged.put(p.getUniqueId(),tick);p.removeScoreboardTag("astral.concentrado");
        p.getPersistentDataContainer().set(cooldown,PersistentDataType.LONG,System.currentTimeMillis()+300_000);
        p.sendActionBar(net.kyori.adventure.text.Component.text("¡Último Aliento te salvó! Recarga: 5 minutos."));
    }
    void close() {
        for (Player p:Bukkit.getOnlinePlayers()) {
            modifier(p,Attribute.MAX_HEALTH,growth,0,AttributeModifier.Operation.MULTIPLY_SCALAR_1);
            modifier(p,Attribute.ENTITY_INTERACTION_RANGE,reach,0,AttributeModifier.Operation.ADD_NUMBER);
            p.removeScoreboardTag("astral.concentrado");
            p.removeScoreboardTag("astral.ejecutor");
            for(int n=1;n<=2;n++) p.removeScoreboardTag("astral.amplitud"+n);
            for(int n=1;n<=3;n++) p.removeScoreboardTag("astral.recup"+n);
            Shield shield=shields.remove(p.getUniqueId());
            if(shield!=null) clearShield(p,shield);
        }
    }
    @EventHandler public void quit(org.bukkit.event.player.PlayerQuitEvent e) {
        UUID id=e.getPlayer().getUniqueId();
        damaged.remove(id);chains.remove(id);renews.remove(id);
        Shield shield=shields.remove(id);
        if(shield!=null)clearShield(e.getPlayer(),shield);
    }
}
