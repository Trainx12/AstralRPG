package astral;

import java.util.*;
import net.kyori.adventure.text.Component;
import net.kyori.adventure.key.Key;
import org.bukkit.*;
import org.bukkit.attribute.*;
import org.bukkit.command.*;
import org.bukkit.entity.*;
import org.bukkit.event.*;
import org.bukkit.event.block.BlockDropItemEvent;
import org.bukkit.event.entity.*;
import org.bukkit.event.inventory.*;
import org.bukkit.event.player.*;
import org.bukkit.inventory.*;
import org.bukkit.persistence.PersistentDataType;
import org.bukkit.permissions.PermissionAttachment;
import org.bukkit.plugin.java.JavaPlugin;
import dev.aurelium.auraskills.api.AuraSkillsApi;
import dev.aurelium.auraskills.api.trait.*;
import dev.aurelium.auraskills.api.util.AuraSkillsModifier;
import ch.njol.skript.Skript;
import ch.njol.skript.lang.*;
import ch.njol.skript.lang.util.SimpleExpression;
import ch.njol.util.Kleenean;

/** E7: bolsa transaccional de objetos con UUID; sólo suma la mejor pieza de cada línea. */
public final class AstralAccesorios extends JavaPlugin implements Listener {
    static AstralAccesorios instance;
    boolean publico;
    record Accessory(String id,String name,String line,int stage,int power,String rarity,String source,Map<String,Double> bonuses) {}
    static final class State {
        final List<ItemStack> bag=new ArrayList<>();
        final Set<String> claims=new HashSet<>();
        final Map<String,Double> bonus=new HashMap<>();
        int rows=2,power;String tuning="equilibrada";
    }
    static final class View implements InventoryHolder {
        final boolean catalog;final Map<Integer,String> actions=new HashMap<>();
        View(boolean c){catalog=c;}public Inventory getInventory(){return null;}
    }
    final Map<String,Accessory> catalog=new LinkedHashMap<>();
    final Map<UUID,State> states=new HashMap<>();
    final Map<UUID,PermissionAttachment> access=new HashMap<>();
    final Map<UUID,Long> cooldown=new HashMap<>();
    AstralAccesoriosWeapons weapons;
    NamespacedKey key(String s){return new NamespacedKey(this,s);}
    Component text(String s){return net.kyori.adventure.text.serializer.legacy.LegacyComponentSerializer.legacySection().deserialize(s);}
    static String fmt(long n){return String.format(Locale.GERMAN,"%,d",n);}
    public void onEnable(){
        instance=this;saveDefaultConfig();publico=getConfig().getBoolean("publico",false);
        if(List.of(0,0,2500,10000,40000,150000).equals(getConfig().getIntegerList("expansion_cost"))){
            getConfig().set("expansion_cost",List.of(0,0,250000,1000000,3000000,8000000));saveConfig();
        }
        var all=getConfig().getConfigurationSection("items");
        for(String id:all.getKeys(false)){
            var c=all.getConfigurationSection(id);Map<String,Double> b=new HashMap<>();var bs=c.getConfigurationSection("bonuses");
            for(String k:bs.getKeys(false))b.put(k,bs.getDouble(k));
            catalog.put(id,new Accessory(id,c.getString("name"),c.getString("line"),c.getInt("stage"),c.getInt("power"),c.getString("rarity"),c.getString("source"),b));
        }
        Skript.registerExpression(Value.class,Number.class,ExpressionType.COMBINED,"astral accesorios %string% of %player%");
        Bukkit.getPluginManager().registerEvents(this,this);weapons=new AstralAccesoriosWeapons(this);Bukkit.getPluginManager().registerEvents(weapons,this);Bukkit.getOnlinePlayers().forEach(this::load);Bukkit.getOnlinePlayers().forEach(weapons::renameInventory);
        // Aura puede terminar de cargar después del evento Join. Sin recorridas por tick.
        Bukkit.getScheduler().runTaskTimer(this,()->Bukkit.getOnlinePlayers().forEach(this::attributes),100,100);
        Bukkit.getScheduler().runTaskLater(this,()->Bukkit.getPluginManager().registerEvents(new Listener(){
            @EventHandler(priority=EventPriority.MONITOR,ignoreCancelled=true) public void finalDamage(EntityDamageEvent e){damage(e);}
        },this),80);
    }
    boolean allowed(Player p){return publico||p.getName().equalsIgnoreCase("ByTrainx")||p.getUniqueId().toString().equals("20e59728-e27a-35f1-9062-ab65fa0453b8");}
    public boolean enabled(Player p){return allowed(p)&&!getConfig().getStringList("arenas").contains(p.getWorld().getName())&&states.containsKey(p.getUniqueId());}
    public double bonus(Player p,String kind){return enabled(p)?states.get(p.getUniqueId()).bonus.getOrDefault(kind,0d):0;}
    public static double magicLuck(Player p){return instance==null?0:instance.bonus(p,"luck");}
    public static double fishingSpeed(Player p){return instance==null?0:instance.bonus(p,"fishing");}
    void load(Player p){
        State s=new State();var d=p.getPersistentDataContainer();s.rows=Math.clamp(d.getOrDefault(key("rows"),PersistentDataType.INTEGER,2),2,6);
        s.tuning=d.getOrDefault(key("tuning"),PersistentDataType.STRING,"equilibrada");if(!getConfig().isConfigurationSection("tuning."+s.tuning))s.tuning="equilibrada";
        for(String v:d.getOrDefault(key("bag"),PersistentDataType.STRING,"").split(";"))if(!v.isEmpty()){
            // No ignorar datos corruptos silenciosamente: impedir uso hasta reparar conservando PDC.
            try{ItemStack i=ItemStack.deserializeBytes(Base64.getDecoder().decode(v));if(identify(i)==null)throw new IllegalArgumentException("Accesorio desconocido");s.bag.add(i);}catch(RuntimeException ex){getLogger().severe("Bolsa ilegible: "+p.getUniqueId()+"; datos conservados");return;}
        }
        if(s.bag.size()>(s.rows-1)*9){getLogger().severe("Bolsa excedida: "+p.getUniqueId()+"; datos conservados");return;}
        for(String c:d.getOrDefault(key("claims"),PersistentDataType.STRING,"").split(";"))if(!c.isEmpty())s.claims.add(c);
        states.put(p.getUniqueId(),s);recalculate(p);
    }
    void save(Player p){State s=states.get(p.getUniqueId());if(s==null)return;var d=p.getPersistentDataContainer();StringJoiner raw=new StringJoiner(";");for(ItemStack i:s.bag)raw.add(Base64.getEncoder().encodeToString(i.serializeAsBytes()));d.set(key("bag"),PersistentDataType.STRING,raw.toString());d.set(key("rows"),PersistentDataType.INTEGER,s.rows);d.set(key("tuning"),PersistentDataType.STRING,s.tuning);d.set(key("claims"),PersistentDataType.STRING,String.join(";",new TreeSet<>(s.claims)));}
    List<Component> compassLore(){
        return List.of(
            text("§7Bastón de exploración · su daño se adapta a tu tier"),
            text("§eClic derecho: §7dispara un rayo estelar (24 bloques, daño x1,2)"),
            text("§7  Costo: 20 maná · recarga 2 s"),
            text("§eAgachado + clic derecho: §7revela secretos/páginas a 24 bloques"),
            text("§7  Costo: 20 maná · recarga 10 s")
        );
    }
    public ItemStack item(String id){
        if(getConfig().isConfigurationSection("weapons."+id))return weapons.item(id);
        if(id.equals("brujula_astral")){
            ItemStack i=new ItemStack(Material.CARROT_ON_A_STICK);var m=i.getItemMeta();m.displayName(text("§dBrújula Astral"));m.setItemModel(new NamespacedKey("astral","e7/brujula_astral"));m.getPersistentDataContainer().set(key("weapon"),PersistentDataType.BOOLEAN,true);m.getPersistentDataContainer().set(key("serial"),PersistentDataType.STRING,UUID.randomUUID().toString());m.lore(compassLore());i.setItemMeta(m);return i;
        }
        Accessory a=catalog.get(id);if(a==null)return null;
        ItemStack i=new ItemStack(Material.PAPER);var m=i.getItemMeta();m.displayName(text("§d"+a.name));m.setMaxStackSize(1);m.setItemModel(new NamespacedKey("astral","e7/"+id));
        m.getPersistentDataContainer().set(key("id"),PersistentDataType.STRING,id);m.getPersistentDataContainer().set(key("serial"),PersistentDataType.STRING,UUID.randomUUID().toString());
        List<Component> lore=new ArrayList<>();lore.add(text("§8"+a.rarity+" · Poder Mágico "+a.power));
        a.bonuses.forEach((k,v)->lore.add(text("§7+"+v+"% "+getConfig().getString("labels."+k,k))));
        lore.add(text("§7Bolsa: sólo cuenta el mejor de "+a.line));lore.add(text("§8Origen: "+a.source));lore.add(text("§eComerciable por /ah sell"));m.lore(lore);i.setItemMeta(m);return i;
    }
    public String identify(ItemStack i){if(i==null||!i.hasItemMeta())return null;String id=i.getItemMeta().getPersistentDataContainer().get(key("id"),PersistentDataType.STRING);return catalog.containsKey(id)&&i.getAmount()==1&&i.getItemMeta().getPersistentDataContainer().has(key("serial"),PersistentDataType.STRING)?id:null;}
    void recalculate(Player p){
        State s=states.get(p.getUniqueId());s.bonus.clear();s.power=0;Map<String,Accessory> best=new HashMap<>();
        for(ItemStack i:s.bag){Accessory a=catalog.get(identify(i));if(a!=null&&(best.get(a.line)==null||best.get(a.line).stage<a.stage))best.put(a.line,a);}
        for(Accessory a:best.values()){s.power+=a.power;a.bonuses.forEach((k,v)->s.bonus.merge(k,v,Double::sum));}
        var tuning=getConfig().getConfigurationSection("tuning."+s.tuning);for(String k:tuning.getKeys(false))s.bonus.merge(k,Math.min(400,s.power)*tuning.getDouble(k),Double::sum);
        save(p);attributes(p);
    }
    void modifier(Player p,Attribute a,String id,double pct){var attr=p.getAttribute(a);if(attr==null)return;var old=attr.getModifier(key(id));if(old!=null&&Math.abs(old.getAmount()-pct/100)<1e-9)return;attr.removeModifier(key(id));if(pct!=0)attr.addTransientModifier(new AttributeModifier(key(id),pct/100,AttributeModifier.Operation.MULTIPLY_SCALAR_1));}
    void attributes(Player p){
        access.computeIfAbsent(p.getUniqueId(),id->p.addAttachment(this)).setPermission("astral.accesorios.ver",allowed(p));
        modifier(p,Attribute.MAX_HEALTH,"health",bonus(p,"health"));modifier(p,Attribute.MOVEMENT_SPEED,"speed",bonus(p,"speed"));
        if(!p.isDead()&&p.getHealth()>p.getAttribute(Attribute.MAX_HEALTH).getValue())p.setHealth(p.getAttribute(Attribute.MAX_HEALTH).getValue());
        var u=AuraSkillsApi.get().getUser(p.getUniqueId());if(u!=null&&u.isLoaded()){
            double value=bonus(p,"mana");var old=u.getTraitModifiers().get("e7_mana");
            if(old==null||Math.abs(old.value()-value)>1e-9){u.removeTraitModifier("e7_mana");if(value!=0){var m=new TraitModifier("e7_mana",Traits.MAX_MANA,value,AuraSkillsModifier.Operation.ADD_PERCENT);m.setNonPersistent();u.addTraitModifier(m);}}
        }
    }
    public boolean deposit(Player p,int inventorySlot){
        if(!enabled(p)||inventorySlot<0||inventorySlot>=36)return false;State s=states.get(p.getUniqueId());ItemStack i=p.getInventory().getItem(inventorySlot);String id=identify(i);
        if(id==null||s.bag.size()>=(s.rows-1)*9)return false;
        String serial=i.getItemMeta().getPersistentDataContainer().get(key("serial"),PersistentDataType.STRING);
        if(s.bag.stream().anyMatch(b->serial.equals(b.getItemMeta().getPersistentDataContainer().get(key("serial"),PersistentDataType.STRING))))return false;
        s.bag.add(i.clone());p.getInventory().setItem(inventorySlot,null);recalculate(p);return true;
    }
    public boolean withdraw(Player p,int slot){if(!enabled(p))return false;State s=states.get(p.getUniqueId());if(slot<0||slot>=s.bag.size()||p.getInventory().firstEmpty()<0)return false;p.getInventory().addItem(s.bag.remove(slot));recalculate(p);return true;}
    int collectionTotal(Player p){int n=0;for(String id:List.of("oak","iron","amethyst","wheat","cod","vanilla_zombie"))n+=AstralColecciones.level(p,id);return n;}
    public boolean expand(Player p){
        if(!enabled(p))return false;State s=states.get(p.getUniqueId());if(s.rows>=6){p.sendMessage("§eTu Bolsa ya está al máximo (6 filas).");return false;}
        double price=getConfig().getIntegerList("expansion_cost").get(s.rows);int required=getConfig().getIntegerList("collection_levels").get(s.rows);
        int haveLevels=collectionTotal(p);
        if(haveLevels<required){p.sendMessage("§cTe faltan §f"+(required-haveLevels)+" §cniveles de colección para ampliar (tenés "+haveLevels+"/"+required+" sumando Roble, Hierro, Amatista, Trigo, Bacalao y Zombi).");return false;}
        var reg=Bukkit.getServicesManager().getRegistration(net.milkbowl.vault.economy.Economy.class);
        if(reg==null){p.sendMessage("§cLa economía del servidor no está disponible.");return false;}
        double bal=reg.getProvider().getBalance(p);
        if(!reg.getProvider().withdrawPlayer(p,price).transactionSuccess()){p.sendMessage("§cTe faltan §f"+fmt((long)Math.max(0,Math.ceil(price-bal)))+"$ §cpara ampliar la Bolsa (cuesta "+fmt((long)price)+"$, tenés "+fmt((long)bal)+"$).");return false;}
        s.rows++;save(p);p.sendMessage("§a¡Bolsa ampliada a "+s.rows+" filas ("+((s.rows-1)*9)+" espacios)!");return true;
    }
    String upgradeFailReason(Player p){
        String id=identify(p.getInventory().getItemInMainHand());Accessory a=catalog.get(id);
        if(a==null)return "§cSostené en tu mano principal el accesorio que querés combinar.";
        if(a.stage>=3)return "§e"+a.name+" ya está en su etapa máxima (Reliquia).";
        int have=0;for(int n=0;n<36;n++)if(id.equals(identify(p.getInventory().getItem(n))))have++;
        if(have<3)return "§cTe faltan §f"+(3-have)+" §ccopias más de "+a.name+" en tu inventario (tenés "+have+"/3; sacalas de la Bolsa primero).";
        return "§cNo se pudo combinar "+a.name+".";
    }
    String claimFailReason(Player p,String id){
        Accessory a=catalog.get(id);if(a==null)return "§cAccesorio desconocido.";
        if(a.source.contains(":"))return "§e"+a.name+" no se reclama acá: se consigue en §f"+a.source+"§e.";
        if(states.get(p.getUniqueId()).claims.contains("collection:"+id))return "§eYa reclamaste "+a.name+" anteriormente.";
        int need=new int[]{0,3,6,10}[a.stage],have=AstralColecciones.level(p,a.source);
        if(have<need){long miss=AstralColecciones.missing(p,a.source,need);return "§cNecesitás Colección "+a.source+" nivel "+need+" para reclamar "+a.name+" (tenés Nv "+have+(miss>0?", te faltan "+fmt(miss):"")+").";}
        if(p.getInventory().firstEmpty()<0)return "§cLiberá al menos 1 lugar en tu inventario para reclamar "+a.name+".";
        return "§cNo se pudo reclamar "+a.name+".";
    }
    public boolean upgrade(Player p){
        if(!enabled(p))return false;String id=identify(p.getInventory().getItemInMainHand());Accessory a=catalog.get(id);if(a==null||a.stage>=3)return false;
        List<Integer> slots=new ArrayList<>();for(int n=0;n<36;n++)if(id.equals(identify(p.getInventory().getItem(n))))slots.add(n);
        if(slots.size()<3)return false;
        // Tres objetos singulares -> uno, siempre libera espacio. No usa objetos de la Bolsa.
        ItemStack result=item(a.line+"_"+(a.stage+1));for(int n:slots.subList(0,3))p.getInventory().setItem(n,null);p.getInventory().addItem(result);return true;
    }
    /** Recompensa única por hito. E4/E5/E10 llaman desde su lógica autorizada, nunca desde un comando de jugador. */
    public boolean reward(Player p,String milestone,String id){
        if(!enabled(p)||!milestone.matches("[a-z0-9_:.-]{1,100}")||states.get(p.getUniqueId()).claims.contains(milestone)||p.getInventory().firstEmpty()<0)return false;
        ItemStack result=item(id);if(result==null)return false;p.getInventory().addItem(result);states.get(p.getUniqueId()).claims.add(milestone);save(p);return true;
    }
    public boolean claim(Player p,String id){
        if(!enabled(p))return false;Accessory a=catalog.get(id);if(a==null||a.source.contains(":"))return false;
        if(AstralColecciones.level(p,a.source)<new int[]{0,3,6,10}[a.stage])return false;
        return reward(p,"collection:"+id,id);
    }
    ItemStack button(String title,String lore){ItemStack i=new ItemStack(Material.BOOK);var m=i.getItemMeta();m.displayName(text(title));m.lore(List.of(text(lore)));i.setItemMeta(m);return i;}
    public boolean isPublic(){return publico;}
    public Component title(String kind,String caption){return Component.text("\uec00\uec01\uec02\uec03\uec05 "+caption).font(Key.key("astral:e7_"+kind));}
    public void open(Player p,boolean guide){
        if(!enabled(p))return;State s=states.get(p.getUniqueId());View view=new View(guide);int rows=guide?6:s.rows;Inventory inv=Bukkit.createInventory(view,rows*9,title("bolsa_"+rows,"Bolsa · PM "+s.power+" · "+s.tuning));
        if(guide){int n=0;for(Accessory a:catalog.values()){inv.setItem(n,item(a.id));view.actions.put(n++,a.id);}inv.setItem(49,button("§eVolver a la Bolsa","§7Clic en una pieza de colección para reclamarla."));}
        else{
            for(int n=0;n<s.bag.size();n++)inv.setItem(n,s.bag.get(n).clone());
            int bottom=(rows-1)*9;inv.setItem(bottom,button("§eAmpliar Bolsa",s.rows==6?"§aMáxima capacidad":"§7"+fmt(getConfig().getIntegerList("expansion_cost").get(s.rows))+"$ · "+getConfig().getIntegerList("collection_levels").get(s.rows)+" niveles de colección (tenés "+collectionTotal(p)+")"));
            inv.setItem(bottom+2,button("§dAfinación: "+s.tuning,"§7Clic para cambiar: ofensiva, defensiva, equilibrada."));
            inv.setItem(bottom+4,button("§eCombinar tres iguales","§7Sostené una pieza; usa tres del inventario."));
            inv.setItem(bottom+6,button("§eCatálogo y obtención","§7Colecciones 3 / 6 / 10. Fuentes futuras indicadas."));inv.setItem(bottom+8,button("§dDrops raros","§7Ver tablas y probabilidades."));
        }p.openInventory(inv);
    }
    @EventHandler public void click(InventoryClickEvent e){
        if(!(e.getView().getTopInventory().getHolder() instanceof View v))return;e.setCancelled(true);Player p=(Player)e.getWhoClicked();
        if(!enabled(p)){p.closeInventory();return;}
        // Sólo clic izquierdo/derecho simple: no shift, números, doble clic ni offhand.
        if(e.getClick()!=ClickType.LEFT&&e.getClick()!=ClickType.RIGHT)return;
        int raw=e.getRawSlot(),size=e.getView().getTopInventory().getSize();
        if(v.catalog){if(raw==49)open(p,false);else if(v.actions.containsKey(raw)){String id=v.actions.get(raw);if(claim(p,id)){p.sendMessage("§a¡Reclamaste "+catalog.get(id).name+"!");open(p,true);}else p.sendMessage(claimFailReason(p,id));}return;}
        if(raw>=size){if(e.getClickedInventory()==p.getInventory())deposit(p,e.getSlot());open(p,false);return;}
        State s=states.get(p.getUniqueId());int bottom=(s.rows-1)*9;
        if(raw>=0&&raw<bottom)withdraw(p,raw);
        else if(raw==bottom)expand(p);
        else if(raw==bottom+2){List<String> modes=List.of("ofensiva","defensiva","equilibrada");s.tuning=modes.get((modes.indexOf(s.tuning)+1)%3);recalculate(p);}
        else if(raw==bottom+4){if(!upgrade(p))p.sendMessage(upgradeFailReason(p));else p.sendMessage("§a¡Accesorio mejorado a la siguiente etapa!");}
        else if(raw==bottom+6){open(p,true);return;}
        else if(raw==bottom+8){p.closeInventory();p.performCommand("raros");return;}
        open(p,false);
    }
    @EventHandler public void drag(InventoryDragEvent e){if(e.getView().getTopInventory().getHolder() instanceof View)e.setCancelled(true);}
    @EventHandler public void join(PlayerJoinEvent e){load(e.getPlayer());}
    @EventHandler public void quit(PlayerQuitEvent e){Player p=e.getPlayer();save(p);states.remove(p.getUniqueId());clear(p);access.remove(p.getUniqueId());cooldown.remove(p.getUniqueId());}
    @EventHandler public void world(PlayerChangedWorldEvent e){attributes(e.getPlayer());e.getPlayer().closeInventory();}
    @EventHandler public void respawn(PlayerRespawnEvent e){Bukkit.getScheduler().runTask(this,()->attributes(e.getPlayer()));}
    void clear(Player p){modifier(p,Attribute.MAX_HEALTH,"health",0);modifier(p,Attribute.MOVEMENT_SPEED,"speed",0);var u=AuraSkillsApi.get().getUser(p.getUniqueId());if(u!=null&&u.isLoaded())u.removeTraitModifier("e7_mana");}
    public void onDisable(){for(Player p:Bukkit.getOnlinePlayers()){save(p);clear(p);if(access.containsKey(p.getUniqueId()))p.removeAttachment(access.get(p.getUniqueId()));}instance=null;}
    public void damage(EntityDamageEvent e){
        Entity source=e.getDamageSource().getCausingEntity();
        if(source instanceof Player p&&!(e.getEntity() instanceof Player)){
            double extra=bonus(p,"damage");String type=e.getEntity().getType().name();
            if(Set.of("SPIDER","CAVE_SPIDER","SILVERFISH","ENDERMITE","BEE").contains(type))extra+=bonus(p,"vs_arthropod");
            if(Set.of("ZOMBIE","HUSK","DROWNED","SKELETON","STRAY","WITHER_SKELETON","WITHER","ZOMBIFIED_PIGLIN","PHANTOM").contains(type))extra+=bonus(p,"vs_undead");
            if(Set.of("BLAZE","MAGMA_CUBE","GHAST","WITHER_SKELETON","PIGLIN","PIGLIN_BRUTE","HOGLIN","ZOGLIN","ZOMBIFIED_PIGLIN").contains(type))extra+=bonus(p,"vs_nether");
            e.setDamage(e.getDamage()*(1+extra/100));
        }
        if(e.getEntity() instanceof Player p&&!(source instanceof Player)){
            double pct=bonus(p,"defense");var o=Bukkit.getScoreboardManager().getMainScoreboard().getObjective("astraldef");double d=o==null?0:Math.max(0,o.getScore(p.getName()).getScore());
            // Compone aditivamente con E6, que se registra antes; evita multiplicar dos Defensas.
            double food=externalBonus("AstralCocina",p,"defense");if(pct>0)e.setDamage(e.getDamage()*(100+d*(1+food/100))/(100+d*(1+(food+pct)/100)));
        }
    }
    public static double externalBonus(String plugin,Player p,String stat){var x=Bukkit.getPluginManager().getPlugin(plugin);if(x==null||!x.isEnabled())return 0;try{return ((Number)x.getClass().getMethod("bonus",Player.class,String.class).invoke(x,p,stat)).doubleValue();}catch(ReflectiveOperationException e){return 0;}}
    @EventHandler(priority=EventPriority.HIGHEST,ignoreCancelled=true) public void fish(PlayerFishEvent e){if(e.getState()!=PlayerFishEvent.State.FISHING)return;double speed=bonus(e.getPlayer(),"fishing");if(speed<=0)return;FishHook h=e.getHook();h.setMinWaitTime(Math.max(1,(int)(h.getMinWaitTime()/(1+speed/100))));h.setMaxWaitTime(Math.max(h.getMinWaitTime(),(int)(h.getMaxWaitTime()/(1+speed/100))));}
    @EventHandler(priority=EventPriority.HIGHEST,ignoreCancelled=true) public void drops(BlockDropItemEvent e){
        Player p=e.getPlayer();String type=e.getBlockState().getType().name();if(p.getGameMode()!=GameMode.SURVIVAL||p.getWorld().getName().equals("astral_minas")||!type.endsWith("_ORE")&& !type.equals("ANCIENT_DEBRIS")&&!type.equals("AMETHYST_CLUSTER"))return;
        double chance=bonus(p,"fortune");for(Item i:List.copyOf(e.getItems()))if(java.util.concurrent.ThreadLocalRandom.current().nextDouble(100)<chance){ItemStack copy=i.getItemStack().clone();Item extra=p.getWorld().dropItem(i.getLocation(),copy);e.getItems().add(extra);}
    }
    public boolean onCommand(CommandSender sender,Command cmd,String label,String[] a){
        if(a.length==2&&a[0].equalsIgnoreCase("publico")){
            if(!sender.hasPermission("astral.accesorios.admin"))return true;if(!Set.of("si","no").contains(a[1])){sender.sendMessage("Usá /accesorios publico si|no");return true;}
            publico=a[1].equals("si");getConfig().set("publico",publico);saveConfig();for(Player p:Bukkit.getOnlinePlayers()){attributes(p);if(!enabled(p)&&p.getOpenInventory().getTopInventory().getHolder() instanceof View)p.closeInventory();}sender.sendMessage("Accesorios público: "+publico);return true;
        }
        if(a.length==3&&a[0].equals("dar")&&sender.hasPermission("astral.accesorios.admin")){Player target=Bukkit.getPlayerExact(a[2]);ItemStack i=item(a[1]);if(target!=null&&enabled(target)&&i!=null&&target.getInventory().firstEmpty()>=0)target.getInventory().addItem(i);return true;}
        if(!(sender instanceof Player p)||!enabled(p)){sender.sendMessage("§7Este sistema todavía está en preparación.");return true;}
        if(a.length==1&&a[0].equals("mejorar")){p.sendMessage(upgrade(p)?"§aAccesorio mejorado.":upgradeFailReason(p));return true;}
        open(p,a.length>0&&a[0].equals("catalogo"));return true;
    }
    /** E10 registra secretos descubiertos mediante entidades marcadoras etiquetadas. No carga chunks. */
    @EventHandler(priority=EventPriority.HIGHEST) public void wand(PlayerInteractEvent e){
        if(e.getHand()!=EquipmentSlot.HAND||!e.getAction().isRightClick()||e.useItemInHand()==Event.Result.DENY)return;Player p=e.getPlayer();ItemStack i=p.getInventory().getItemInMainHand();if(!i.hasItemMeta()||!i.getItemMeta().getPersistentDataContainer().has(key("weapon")))return;e.setCancelled(true);
        if(!enabled(p)||p.isDead())return;
        long cdLeft=cooldown.getOrDefault(p.getUniqueId(),0L)-System.currentTimeMillis();
        if(cdLeft>0){p.sendActionBar(text("§eBrújula en recarga: "+((cdLeft+999)/1000)+" s"));return;}
        var user=AuraSkillsApi.get().getUser(p.getUniqueId());if(user==null||!user.isLoaded()||user.getMana()<20){p.sendMessage("§cTe faltan "+(user==null||!user.isLoaded()?20:(int)Math.ceil(20-user.getMana()))+" de maná (necesitás 20).");return;}
        user.setMana(user.getMana()-20);cooldown.put(p.getUniqueId(),System.currentTimeMillis()+(p.isSneaking()?10000:2000));
        if(p.isSneaking()){
            List<Entity> secrets=p.getNearbyEntities(24,24,24).stream().filter(x->x.getScoreboardTags().contains("astral.secreto")&&x.getScoreboardTags().contains("astral.secreto.descubrible")).sorted(Comparator.comparingDouble(x->x.getLocation().distanceSquared(p.getLocation()))).limit(3).toList();
            if(secrets.isEmpty())p.sendMessage("§7La Brújula no siente secretos cerca.");
            for(Entity x:secrets){p.sendMessage("§d✦ Una señal a "+Math.round(x.getLocation().distance(p.getLocation()))+" bloques.");if(fx(p)>0){var dir=x.getLocation().toVector().subtract(p.getEyeLocation().toVector()).normalize();for(int n=1;n<=12;n++)p.spawnParticle(Particle.END_ROD,p.getEyeLocation().add(dir.clone().multiply(n)),1,0,0,0,0);}}
            return;
        }
        var hit=p.getWorld().rayTrace(p.getEyeLocation(),p.getEyeLocation().getDirection(),24,FluidCollisionMode.NEVER,true,.5,AstralAccesoriosWeapons::enemy);
        Location end=hit==null?p.getEyeLocation().add(p.getEyeLocation().getDirection().multiply(24)):hit.getHitPosition().toLocation(p.getWorld());
        if(fx(p)>0){var dir=end.toVector().subtract(p.getEyeLocation().toVector());int steps=Math.min(48,(int)(dir.length()*2));for(int n=0;n<steps;n++)p.spawnParticle(Particle.END_ROD,p.getEyeLocation().add(dir.clone().multiply(n/(double)Math.max(1,steps))),1,0,0,0,0);}
        if(hit!=null&&hit.getHitEntity() instanceof LivingEntity target){var o=Bukkit.getScoreboardManager().getMainScoreboard().getObjective("astral.wt");int tier=o==null?1:Math.clamp(o.getScore(p.getName()).getScore(),1,10);double damage=getConfig().getDouble("damage."+tier,100)*1.2;target.damage(damage,p);}
    }
    public static int fx(Player p){var o=Bukkit.getScoreboardManager().getMainScoreboard().getObjective("astral.fx");return o==null?1:o.getScore(p.getName()).isScoreSet()?o.getScore(p.getName()).getScore():1;}
    public static final class Value extends SimpleExpression<Number>{
        Expression<String> kind;Expression<Player> player;
        @SuppressWarnings("unchecked") public boolean init(Expression<?>[] e,int m,Kleenean d,SkriptParser.ParseResult r){kind=(Expression<String>)e[0];player=(Expression<Player>)e[1];return true;}
        protected Number[] get(Event e){Player p=player.getSingle(e);String k=kind.getSingle(e);return new Number[]{p==null||k==null||instance==null?0:instance.bonus(p,k)};}
        public boolean isSingle(){return true;}public Class<? extends Number> getReturnType(){return Number.class;}public String toString(Event e,boolean debug){return "bonus de accesorios";}
    }
}
