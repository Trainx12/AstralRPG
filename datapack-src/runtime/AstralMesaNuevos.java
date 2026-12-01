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
import org.bukkit.event.player.PlayerFishEvent;
import dev.aurelium.auraskills.api.event.skill.XpGainEvent;

/** Efectos públicos. El scoreboard del datapack es la única llave de emergencia. */
public final class AstralMesaNuevos implements Listener {
    public static final Set<String> IDS = Set.of("crecimiento", "recuperacion", "ultimo_aliento",
        "matagigantes", "ejecutor", "combo", "alcance", "quiebra", "renuevo", "purificar",
        "escudo_sagrado", "amplitud", "concentracion", "escarcha", "francotirador", "rebote",
        "rafaga", "puno_hierro", "cosecha_almas", "barrido_amplio", "sombra", "rebote_piedra",
        "prospector", "lenador_veloz", "pescador_astral", "agilidad", "saqueo_astral", "experto");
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
    final Map<UUID, Chain> bursts = new HashMap<>();
    final Map<UUID, Long> harvest = new HashMap<>();
    final NamespacedKey agility = NamespacedKey.fromString("astral:agilidad");
    final NamespacedKey stunKey = NamespacedKey.fromString("astral:puno_hierro");
    record Stun(LivingEntity mob, long until) {}
    final Map<UUID, Stun> stuns = new HashMap<>();
    boolean secondary;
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
    // 30/11 (TPS): itemId serializa el item entero. Durante sync() se calcula una sola vez por item.
    static IdentityHashMap<ItemStack,String> memo;
    public static boolean accepts(String key, ItemStack item) {
        if (item == null) return false;
        String id = memo != null ? memo.computeIfAbsent(item, AstralMesaMagia::itemId) : AstralMesaMagia.itemId(item), mat = item.getType().name();
        boolean armor = mat.endsWith("_HELMET") || mat.endsWith("_CHESTPLATE") || mat.endsWith("_LEGGINGS") || mat.endsWith("_BOOTS");
        boolean staff = id.matches("baston_([1-9]|10)"), blast = id.equals("varita_estallido");
        return switch (key) {
            case "crecimiento", "recuperacion" -> armor;
            case "ultimo_aliento", "experto" -> mat.endsWith("_CHESTPLATE");
            case "agilidad" -> mat.endsWith("_BOOTS");
            case "francotirador", "rebote" -> mat.equals("BOW") || mat.equals("CROSSBOW");
            case "rafaga", "puno_hierro" -> id.equals("guantes_meteoro") || id.startsWith("nudillos_") || id.startsWith("guantes_");
            case "cosecha_almas", "barrido_amplio" -> id.startsWith("guadana_");
            case "sombra" -> id.startsWith("cuchillo_");
            case "rebote_piedra" -> id.equals("gomera");
            case "prospector" -> mat.endsWith("_PICKAXE") || id.startsWith("taladro_");
            case "lenador_veloz" -> mat.endsWith("_AXE") || id.startsWith("motosierra_");
            case "pescador_astral" -> mat.equals("FISHING_ROD");
            case "saqueo_astral" -> mat.endsWith("_SWORD") || mat.endsWith("_AXE") || mat.equals("BOW") || mat.equals("CROSSBOW") || mat.equals("TRIDENT") || mat.equals("MACE") ||
                id.matches("(espada|hacha|guadana|cuchillo|lanza|baston|ballesta|arco|guantes|nudillos)_.*") || id.equals("gomera") || id.equals("varita_estallido");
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
    int fists(Player p, String key) {
        return Math.max(hand(p,key),level(p.getInventory().getItemInOffHand(),key));
    }
    public int enchantLevel(ItemStack item, String key) { return level(item,key); }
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
        // 30/11 (TPS): cada item se lee una vez (antes ~25 lecturas por jugador por tick).
        var inv=p.getInventory();
        ItemStack main=inv.getItemInMainHand(), offhand=inv.getItemInOffHand();
        ItemStack[] worn=inv.getArmorContents();
        memo=new IdentityHashMap<>();
        try {
        int growthSum=0, recup=0;
        for (var item:worn) { growthSum+=level(item,"crecimiento"); recup=Math.max(recup,level(item,"recuperacion")); }
        modifier(p, Attribute.MAX_HEALTH, growth, growthSum*.01, AttributeModifier.Operation.MULTIPLY_SCALAR_1);
        modifier(p, Attribute.ENTITY_INTERACTION_RANGE, reach, level(main,"alcance")*.25, AttributeModifier.Operation.ADD_NUMBER);
        modifier(p, Attribute.MOVEMENT_SPEED, agility, level(worn[0],"agilidad")*.02, AttributeModifier.Operation.MULTIPLY_SCALAR_1);
        boolean on=enabled();
        if(on) p.addScoreboardTag("astral.encnuevos"); else p.removeScoreboardTag("astral.encnuevos");
        int offLoot=accepts("rafaga",offhand)?level(offhand,"saqueo_astral"):0;
        for(int n=1;n<=3;n++) {
            String tag="astral.saqueosec"+n;
            if(offLoot==n) p.addScoreboardTag(tag); else p.removeScoreboardTag(tag);
        }
        for (int n=1;n<=3;n++) {
            String tag="astral.recup"+n;
            if (recup==n) p.addScoreboardTag(tag); else p.removeScoreboardTag(tag);
        }
        if (on && tick-damaged.getOrDefault(p.getUniqueId(),tick-100)>=100) p.addScoreboardTag("astral.concentrado");
        else p.removeScoreboardTag("astral.concentrado");
        if (level(main,"ejecutor")>0) p.addScoreboardTag("astral.ejecutor"); else p.removeScoreboardTag("astral.ejecutor");
        int amp=level(main,"amplitud");
        for(int n=1;n<=2;n++) {
            if(amp==n) p.addScoreboardTag("astral.amplitud"+n); else p.removeScoreboardTag("astral.amplitud"+n);
        }
        } finally { memo=null; }
    }
    // Cambiar de mano o de equipo: se revisa al tick siguiente; el resto cada 10 ticks (y siempre antes de pegar).
    final Set<UUID> dirty = new HashSet<>();
    @EventHandler public void held(org.bukkit.event.player.PlayerItemHeldEvent e) { dirty.add(e.getPlayer().getUniqueId()); }
    @EventHandler public void swap(org.bukkit.event.player.PlayerSwapHandItemsEvent e) { dirty.add(e.getPlayer().getUniqueId()); }
    @EventHandler public void click(org.bukkit.event.inventory.InventoryClickEvent e) { dirty.add(e.getWhoClicked().getUniqueId()); }
    @EventHandler public void close(org.bukkit.event.inventory.InventoryCloseEvent e) { dirty.add(e.getPlayer().getUniqueId()); }
    @EventHandler public void join(org.bukkit.event.player.PlayerJoinEvent e) { dirty.add(e.getPlayer().getUniqueId()); }
    void update() {
        tick++;
        for (Player p:Bukkit.getOnlinePlayers()) {
            if (tick%10==0 || dirty.remove(p.getUniqueId())) sync(p);
            Long until=p.getPersistentDataContainer().get(cooldown,PersistentDataType.LONG);
            if (until!=null && until<=System.currentTimeMillis()) {
                p.getPersistentDataContainer().remove(cooldown);
                p.sendActionBar(net.kyori.adventure.text.Component.text("Último Aliento vuelve a estar listo."));
            }
        }
        breaks.values().removeIf(b -> !enabled() || b.until<=tick);
        chains.values().removeIf(c -> !enabled() || tick-c.at>=40);
        bursts.values().removeIf(c -> !enabled() || tick-c.at>=40);
        harvest.entrySet().removeIf(e -> tick-e.getValue()>=10);
        stuns.values().removeIf(s -> {
            if(enabled() && tick<s.until && !s.mob.isDead()) return false;
            clearStun(s.mob); return true;
        });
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
            // 01/12 (dueno): la absorcion de Minecraft no respeta la barra unica (setHealthScale 20) y con 10.000 de
            // vida dibujaba una columna de cientos de corazones. Ahora es un escudo invisible: el plugin guarda el
            // total (granted) y lo descuenta de los golpes en shieldHit. Mismo valor y duracion que antes.
            Shield old=shields.get(target.getUniqueId());
            double grant=max(target)*shield*.05;
            shields.put(target.getUniqueId(),new Shield(0,Math.max(grant,old==null ? 0 : old.granted),tick+200));
            target.sendActionBar(net.kyori.adventure.text.Component.text(
                "Escudo Sagrado: absorbe " + String.format(Locale.ROOT,"%,d",(long)grant).replace(',','.') + " de daño (10 s)"));
        }
    }
    void clearShield(Player p, Shield s) {
        // El escudo ya no usa absorcion; solo limpia el atributo viejo (1.6.7 y anteriores) si quedo puesto.
        modifier(p,Attribute.MAX_ABSORPTION,sacred,0,AttributeModifier.Operation.ADD_NUMBER);
    }
    @EventHandler(priority=EventPriority.HIGH,ignoreCancelled=true)
    public void shieldHit(EntityDamageEvent e) {
        if (!(e.getEntity() instanceof Player p)) return;
        Shield s=shields.get(p.getUniqueId());
        if (s==null || s.granted<=0 || tick>=s.until) return;
        double fin=e.getFinalDamage();
        if (fin<=0) return;
        double take=Math.min(s.granted,fin);
        shields.put(p.getUniqueId(),new Shield(0,s.granted-take,s.until));
        if (take>=fin) { e.setCancelled(true); p.playSound(p.getLocation(),Sound.ITEM_SHIELD_BLOCK,.6f,1.4f); return; }
        // El dano final es proporcional al base (armadura y resistencias multiplican): achicar el base en la misma proporcion.
        e.setDamage(e.getDamage()*(fin-take)/fin);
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
        if (!(e.getDamager() instanceof Player p) || !(e.getEntity() instanceof LivingEntity mob) || !enabled() || secondary || classSecondary()) return;
        if (spell(e,p)) {
            // Bastones ya suman Concentración al #pct del cast; Estallido no pasa por cast.
            if (AstralMesaMagia.itemId(p.getInventory().getItemInMainHand()).equals("varita_estallido")) e.setDamage(e.getDamage()*(1+concentration(p)));
            return;
        }
        if (e.getCause()!=EntityDamageEvent.DamageCause.ENTITY_ATTACK && e.getCause()!=EntityDamageEvent.DamageCause.ENTITY_SWEEP_ATTACK) return;
        int giant=hand(p,"matagigantes"), combo=hand(p,"combo");
        double bonus=0;
        Chain burst=bursts.get(p.getUniqueId());
        int next=burst!=null && tick-burst.at<40 ? burst.hits+1 : 1;
        if(next%5==0) bonus+=fists(p,"rafaga")*.10;
        if(hand(p,"sombra")>0 && !mob.getPersistentDataContainer().has(shadowKey(p)) && behind(p,mob)) bonus+=hand(p,"sombra")*.05;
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
        if (!(e.getDamager() instanceof Player p) || !(e.getEntity() instanceof LivingEntity mob) || !enabled() || e.getFinalDamage()<=0 || secondary || classSecondary()) return;
        if (spell(e,p)) {
            if (hand(p,"escarcha")>0 && !(mob instanceof Player) && !boss(mob) && random.getAsDouble()<.10)
                mob.addPotionEffect(new PotionEffect(PotionEffectType.SLOWNESS,40,1));
            return;
        }
        if (e.getCause()!=EntityDamageEvent.DamageCause.ENTITY_ATTACK && e.getCause()!=EntityDamageEvent.DamageCause.ENTITY_SWEEP_ATTACK) return;
        if(fists(p,"rafaga")>0) {
            Chain old=bursts.get(p.getUniqueId());
            bursts.put(p.getUniqueId(),new Chain(mob.getUniqueId(),tick,old!=null && tick-old.at<40 ? (old.hits+1)%5 : 1));
        } else bursts.remove(p.getUniqueId());
        int stun=fists(p,"puno_hierro");
        if(stun>0 && !boss(mob) && random.getAsDouble()<stun*.05) {
            mob.addPotionEffect(new PotionEffect(PotionEffectType.SLOWNESS,10,9));
            var jump=mob.getAttribute(Attribute.JUMP_STRENGTH);
            if(jump!=null && jump.getModifier(stunKey)==null)
                jump.addTransientModifier(new AttributeModifier(stunKey,-1,AttributeModifier.Operation.MULTIPLY_SCALAR_1));
            stuns.put(mob.getUniqueId(),new Stun(mob,tick+10));
        }
        if (hand(p,"combo")>0) {
            Chain old=chains.get(p.getUniqueId());
            int hits=old!=null && old.target.equals(mob.getUniqueId()) && tick-old.at<40 ? old.hits+1 : 1;
            chains.put(p.getUniqueId(),new Chain(mob.getUniqueId(),tick,Math.min(hits,15)));
        } else chains.remove(p.getUniqueId());
        int n=hand(p,"quiebra");
        if (n>0 && !(mob instanceof Player)) breaks.put(mob.getUniqueId(),new Break(n,tick+80));
    }
    NamespacedKey shadowKey(Player p) { return new NamespacedKey("astral","sombra_"+p.getUniqueId()); }
    @EventHandler(priority=EventPriority.MONITOR,ignoreCancelled=true)
    public void firstHit(EntityDamageByEntityEvent e) {
        if(!enabled() || e.getFinalDamage()<=0 || !(e.getEntity() instanceof LivingEntity mob)) return;
        Entity source=e.getDamageSource().getCausingEntity();
        if(source instanceof Player p && !mob.getPersistentDataContainer().has(shadowKey(p)))
            mob.getPersistentDataContainer().set(shadowKey(p),PersistentDataType.BYTE,(byte)1);
    }
    void clearStun(LivingEntity mob) {
        var jump=mob.getAttribute(Attribute.JUMP_STRENGTH);
        if(jump!=null) jump.removeModifier(stunKey);
    }
    boolean behind(Player p, LivingEntity mob) {
        var delta=p.getLocation().toVector().subtract(mob.getLocation().toVector()).setY(0);
        return delta.lengthSquared()>1e-8 && mob.getLocation().getDirection().setY(0).dot(delta)<0;
    }
    boolean classSecondary() {
        var other=Bukkit.getPluginManager().getPlugin("AstralClases");
        if(other==null) return false;
        try { return (boolean)other.getClass().getMethod("isInternalDamage").invoke(other); }
        catch(ReflectiveOperationException ex) { return false; }
    }
    @EventHandler(priority=EventPriority.MONITOR)
    public void killed(EntityDeathEvent e) {
        Player p=e.getEntity().getKiller();
        if(p==null || e.getEntity() instanceof Player || !enemy(e.getEntity(),p)) return;
        int n=hand(p,"cosecha_almas");
        if(n>0 && !harvest.containsKey(p.getUniqueId())) {
            harvest.put(p.getUniqueId(),tick);heal(p,max(p)*n*.01,p.getUniqueId());
        }
    }
    NamespacedKey shotKey(String name) { return new NamespacedKey("astral","encnuevos_"+name); }
    /** Captura el arma al disparar; cambiarla en vuelo no cambia los efectos. */
    public void snapshot(Player p, Projectile projectile, ItemStack item) {
        var data=projectile.getPersistentDataContainer();
        for(String key:List.of("francotirador","rebote","rebote_piedra","saqueo_astral"))
            data.set(shotKey(key),PersistentDataType.INTEGER,level(item,key));
        data.set(shotKey("x"),PersistentDataType.DOUBLE,p.getLocation().getX());
        data.set(shotKey("y"),PersistentDataType.DOUBLE,p.getLocation().getY());
        data.set(shotKey("z"),PersistentDataType.DOUBLE,p.getLocation().getZ());
    }
    @EventHandler(priority=EventPriority.MONITOR,ignoreCancelled=true)
    public void bow(EntityShootBowEvent e) {
        if(e.getEntity() instanceof Player p && e.getProjectile() instanceof AbstractArrow arrow) snapshot(p,arrow,e.getBow());
    }
    int shot(Projectile projectile,String key) {
        return enabled()?projectile.getPersistentDataContainer().getOrDefault(shotKey(key),PersistentDataType.INTEGER,0):0;
    }
    @EventHandler(priority=EventPriority.HIGH,ignoreCancelled=true)
    public void sniper(EntityDamageByEntityEvent e) {
        if(secondary || !(e.getDamager() instanceof AbstractArrow arrow) || !(arrow.getShooter() instanceof Player)) return;
        int n=shot(arrow,"francotirador");
        var data=arrow.getPersistentDataContainer();
        if(n==0 || !data.has(shotKey("x"))) return;
        var origin=new Location(arrow.getWorld(),data.get(shotKey("x"),PersistentDataType.DOUBLE),
            data.get(shotKey("y"),PersistentDataType.DOUBLE),data.get(shotKey("z"),PersistentDataType.DOUBLE));
        double steps=Math.min(3,Math.floor(origin.distance(e.getEntity().getLocation())/10));
        e.setDamage(e.getDamage()*(1+.02*n*steps));
    }
    boolean enemy(LivingEntity mob,Player p) {
        if(mob==p || mob.isInvulnerable() || mob instanceof ArmorStand || mob instanceof Villager || mob instanceof WanderingTrader) return false;
        var tags=mob.getScoreboardTags();
        if(tags.stream().anyMatch(t->t.equals("astral.pet") || t.startsWith("astral.pet.") || t.equals("astral.npc") || t.equals("astral.invocacion") || t.equals("astral.no_combat_xp") || t.equals("astral.mercader"))) return false;
        if(mob instanceof Tameable tame && tame.getOwner()!=null) return false;
        if(mob instanceof Player target) return p.getWorld().getName().toLowerCase(Locale.ROOT).matches(".*(arena|duel).*") && p.getWorld().getPVP() &&
            target.getGameMode()!=GameMode.CREATIVE && target.getGameMode()!=GameMode.SPECTATOR;
        return mob instanceof Enemy || mob.hasAI();
    }
    @EventHandler(priority=EventPriority.MONITOR,ignoreCancelled=true)
    public void ricochet(EntityDamageByEntityEvent e) {
        if(secondary || !enabled() || e.getFinalDamage()<=0 || !(e.getDamager() instanceof Projectile projectile) ||
            !(projectile.getShooter() instanceof Player p) || !(e.getEntity() instanceof LivingEntity original)) return;
        int stone=shot(projectile,"rebote_piedra"), arrow=shot(projectile,"rebote");
        if(stone==0 && (arrow==0 || random.getAsDouble()>=(arrow==1?.15:.25))) return;
        double radius=stone>0?4:5;
        int count=stone>0?stone:1;
        var center=original.getLocation();
        var targets=original.getWorld().getNearbyLivingEntities(center,radius).stream()
            .filter(m->m!=original && !m.isDead() && enemy(m,p) && m.getLocation().distanceSquared(center)<=radius*radius && original.hasLineOfSight(m))
            .sorted(Comparator.comparingDouble(m->m.getLocation().distanceSquared(center))).limit(count).toList();
        double amount=e.getDamage()*.5;
        // Diferir hasta finalizar el golpe original. Fuente de proyectil: respeta protecciones/credito y no activa golpes de melee.
        Bukkit.getScheduler().runTask(plugin,()->{
            if(!enabled() || !p.isOnline()) return;
            secondary=true;
            projectile.addScoreboardTag("astral.encnuevos.rebote");
            try {
                for(var target:targets) if(!target.isDead() && target.isValid() && enemy(target,p)) {
                    var source=org.bukkit.damage.DamageSource.builder(stone>0?org.bukkit.damage.DamageType.THROWN:org.bukkit.damage.DamageType.ARROW)
                        .withCausingEntity(p).withDirectEntity(projectile).build();
                    target.damage(amount,source);
                }
            } finally { projectile.removeScoreboardTag("astral.encnuevos.rebote");secondary=false; }
        });
    }
    @EventHandler(priority=EventPriority.HIGHEST,ignoreCancelled=true)
    public void xp(XpGainEvent e) {
        Player p=Bukkit.getPlayer(e.getUser().getUuid());
        if(p==null || e.getAmount()<=0) return;
        double bonus=level(p.getInventory().getChestplate(),"experto")*.02;
        if(e.getSkill().getId().getKey().equals("foraging")) bonus+=hand(p,"lenador_veloz")*.05;
        e.setAmount(e.getAmount()*(1+bonus));
    }
    @EventHandler(priority=EventPriority.MONITOR,ignoreCancelled=true)
    public void fishing(PlayerFishEvent e) {
        if(e.getState()==PlayerFishEvent.State.FISHING) {
            ItemStack rod=e.getHand()==org.bukkit.inventory.EquipmentSlot.OFF_HAND?e.getPlayer().getInventory().getItemInOffHand():e.getPlayer().getInventory().getItemInMainHand();
            e.getHook().getPersistentDataContainer().set(shotKey("pesca"),PersistentDataType.INTEGER,level(rod,"pescador_astral"));
        }
        if(e.getState()!=PlayerFishEvent.State.CAUGHT_FISH || !(e.getCaught() instanceof Item caught) || !enabled()) return;
        int n=e.getHook().getPersistentDataContainer().getOrDefault(shotKey("pesca"),PersistentDataType.INTEGER,0);
        if(random.getAsDouble()>=n*.02) return;
        var progression=Bukkit.getPluginManager().getPlugin("AstralProgression");
        if(progression==null) return;
        try {
            int t=0;
            for(String skill:List.of("fighting","archery","sorcery")) t=Math.max(t,
                (int)progression.getClass().getMethod("playerTier",Player.class,String.class).invoke(progression,e.getPlayer(),skill));
            // Tabla de materiales existente por tier; no crear una economia de pesca paralela.
            String[] materials={"","fragmento_cristal","cristal_arcano","cristal_refinado","netherita_reforzada","nucleo_astral",
                "fragmento_ocaso","esquirla_eclipse","nucleo_supernova","esencia_vacio","corazon_fin"};
            if(t<1 || t>=materials.length) return;
            var table=Bukkit.getLootTable(NamespacedKey.fromString("astral:item/"+materials[t]));
            if(table==null) return;
            for(var item:table.populateLoot(new Random(),new org.bukkit.loot.LootContext.Builder(caught.getLocation()).killer(e.getPlayer()).build()))
                caught.getWorld().dropItem(caught.getLocation(),item).setVelocity(caught.getVelocity());
        } catch(ReflectiveOperationException ex) { plugin.getLogger().warning("No pude consultar el tier de Pesca."); }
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
        for(var stun:stuns.values()) clearStun(stun.mob);
        stuns.clear();
        for (Player p:Bukkit.getOnlinePlayers()) {
            modifier(p,Attribute.MAX_HEALTH,growth,0,AttributeModifier.Operation.MULTIPLY_SCALAR_1);
            modifier(p,Attribute.ENTITY_INTERACTION_RANGE,reach,0,AttributeModifier.Operation.ADD_NUMBER);
            modifier(p,Attribute.MOVEMENT_SPEED,agility,0,AttributeModifier.Operation.MULTIPLY_SCALAR_1);
            p.removeScoreboardTag("astral.concentrado");
            p.removeScoreboardTag("astral.ejecutor");
            p.removeScoreboardTag("astral.encnuevos");
            for(int n=1;n<=3;n++) p.removeScoreboardTag("astral.saqueosec"+n);
            for(int n=1;n<=2;n++) p.removeScoreboardTag("astral.amplitud"+n);
            for(int n=1;n<=3;n++) p.removeScoreboardTag("astral.recup"+n);
            Shield shield=shields.remove(p.getUniqueId());
            if(shield!=null) clearShield(p,shield);
        }
    }
    @EventHandler public void quit(org.bukkit.event.player.PlayerQuitEvent e) {
        UUID id=e.getPlayer().getUniqueId();
        dirty.remove(id);
        damaged.remove(id);chains.remove(id);bursts.remove(id);harvest.remove(id);renews.remove(id);
        Shield shield=shields.remove(id);
        if(shield!=null)clearShield(e.getPlayer(),shield);
    }
}
