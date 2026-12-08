package astral;

import java.util.*;
import net.kyori.adventure.text.Component;
import net.kyori.adventure.title.Title;
import org.bukkit.*;
import org.bukkit.command.*;
import org.bukkit.entity.*;
import org.bukkit.event.*;
import org.bukkit.event.entity.*;
import org.bukkit.event.inventory.*;
import org.bukkit.inventory.*;
import org.bukkit.persistence.PersistentDataType;
import org.bukkit.plugin.java.JavaPlugin;

/** Tablas independientes por ID, protección persistente por 60 s; sin tareas por tick. */
public final class AstralRaros extends JavaPlugin implements Listener {
    record Drop(String item,int denominator) {}
    final Map<String,List<Drop>> tables=new LinkedHashMap<>();
    AstralAccesorios accessories;boolean publico;
    record External(java.util.function.Function<String,ItemStack> items, java.util.function.Predicate<Player> access,
                    Map<String,List<Drop>> tables) {}
    final Map<String,External> external=new HashMap<>();
    public void registerArmorDrops(String system,java.util.function.Function<String,ItemStack> items,
                                    java.util.function.Predicate<Player> access,Map<String,Map<String,Integer>> rows){
        Map<String,List<Drop>> result=new LinkedHashMap<>();
        rows.forEach((source,table)->{List<Drop> list=new ArrayList<>();table.forEach((id,den)->{
            if(den<1||den>10000||items.apply(id)==null)throw new IllegalArgumentException(id);
            list.add(new Drop(id,den));});result.put(source,list);});
        external.put(system,new External(items,access,result));
    }
    public void unregisterArmorDrops(String system){external.remove(system);}
    public Map<String,Integer> armorTable(String system,String source){
        External x=external.get(system);if(x==null)return Map.of();
        Map<String,Integer> result=new LinkedHashMap<>();for(Drop d:x.tables.getOrDefault(source,List.of()))result.put(d.item,d.denominator);return Collections.unmodifiableMap(result);
    }
    public boolean rollArmor(Player p,String system,String source,Location at){
        External x=external.get(system);if(x==null||!x.access.test(p)||!p.getWorld().equals(at.getWorld()))return false;
        boolean won=false;for(Drop d:x.tables.getOrDefault(source,List.of()))
            if(java.util.concurrent.ThreadLocalRandom.current().nextDouble()<chance(p,d.denominator)){
                awardStack(p,x.items.apply(d.item),d.denominator,at,false);won=true;
            }return won;
    }
    static final class View implements InventoryHolder{public Inventory getInventory(){return null;}}
    NamespacedKey key(String s){return new NamespacedKey(this,s);}
    public void onEnable(){
        saveDefaultConfig();publico=getConfig().getBoolean("publico",false);accessories=(AstralAccesorios)Bukkit.getPluginManager().getPlugin("AstralAccesorios");
        var section=getConfig().getConfigurationSection("tables");for(String mob:section.getKeys(false)){
            List<Drop> list=new ArrayList<>();for(Map<?,?> row:section.getMapList(mob)){String id=row.get("item").toString();int den=((Number)row.get("denominator")).intValue();if(accessories.item(id)==null||den<500||den>10000)throw new IllegalArgumentException("Tabla inválida: "+mob);list.add(new Drop(id,den));}tables.put(mob,list);
        }Bukkit.getPluginManager().registerEvents(this,this);
    }
    public boolean enabled(Player p){return accessories.enabled(p)&&(publico||p.getName().equalsIgnoreCase("ByTrainx")||p.getUniqueId().toString().equals("20e59728-e27a-35f1-9062-ab65fa0453b8"));}
    /** E4/E5 usan este ID exacto de tabla al terminar su encuentro. No llamar además del evento Death. */
    public double chance(Player p,int denominator){double luck=Math.max(0,AstralAccesorios.magicLuck(p)+AstralAccesorios.externalBonus("AstralCocina",p,"luck"));return Math.min(.25,(1+luck/100)/denominator*mazmodsMultiplier(p));}
    double mazmodsMultiplier(Player p){
        var plugin=Bukkit.getPluginManager().getPlugin("AstralMazmods");
        if(plugin==null||!plugin.isEnabled())return 1;
        try{return ((Number)plugin.getClass().getMethod("rareMultiplier",Player.class).invoke(plugin,p)).doubleValue();}
        catch(ReflectiveOperationException ex){return 1;}
    }
    public boolean roll(Player p,String mob,Location where){
        if(!enabled(p)||!p.getWorld().equals(where.getWorld()))return false;boolean won=false;
        for(Drop d:tables.getOrDefault(mob,List.of()))if(java.util.concurrent.ThreadLocalRandom.current().nextDouble()<chance(p,d.denominator)){award(p,d.item,d.denominator,where);won=true;}return won;
    }
    public Item award(Player p,String id,int denominator,Location at){
        if(!enabled(p)||!p.getWorld().equals(at.getWorld()))return null;ItemStack result=accessories.item(id);if(result==null)return null;
        return awardStack(p,result,denominator,at,publico&&accessories.isPublic());
    }
    private Item awardStack(Player p,ItemStack result,int denominator,Location at,boolean announce){
        Item item=at.getWorld().dropItem(at,result);item.setPickupDelay(0);item.getPersistentDataContainer().set(key("owner"),PersistentDataType.STRING,p.getUniqueId().toString());item.getPersistentDataContainer().set(key("until"),PersistentDataType.LONG,System.currentTimeMillis()+60000);
        Component message=Component.text("¡"+p.getName()+" consiguió ").append(result.displayName().hoverEvent(result.asHoverEvent())).append(Component.text(" (1/"+denominator+")!"));
        // El piloto nunca revela contenido al público aunque un OP pruebe comandos.
        if(announce)Bukkit.broadcast(message);else p.sendMessage(message);
        p.showTitle(Title.title(Component.empty(),net.kyori.adventure.text.serializer.legacy.LegacyComponentSerializer.legacySection().deserialize("§6✦ Drop raro: ").append(result.displayName()),Title.Times.times(java.time.Duration.ofMillis(150),java.time.Duration.ofMillis(1800),java.time.Duration.ofMillis(250))));p.playSound(p.getLocation(),Sound.UI_TOAST_CHALLENGE_COMPLETE,.7f,1.2f);
        int fx=AstralAccesorios.fx(p);if(fx>0)p.spawnParticle(Particle.END_ROD,p.getLocation().add(0,1,0),fx==1?8:24,.5,.8,.5,.03);return item;
    }
    public boolean protectedItem(Item item){return item.getPersistentDataContainer().getOrDefault(key("until"),PersistentDataType.LONG,0L)>System.currentTimeMillis();}
    @EventHandler(priority=EventPriority.HIGHEST,ignoreCancelled=true) public void pickup(EntityPickupItemEvent e){if(!protectedItem(e.getItem()))return;String owner=e.getItem().getPersistentDataContainer().get(key("owner"),PersistentDataType.STRING);if(!e.getEntity().getUniqueId().toString().equals(owner))e.setCancelled(true);}
    @EventHandler(priority=EventPriority.HIGHEST,ignoreCancelled=true) public void hopper(InventoryPickupItemEvent e){if(protectedItem(e.getItem()))e.setCancelled(true);}
    @EventHandler(priority=EventPriority.HIGHEST,ignoreCancelled=true) public void merge(ItemMergeEvent e){if(protectedItem(e.getEntity())||protectedItem(e.getTarget()))e.setCancelled(true);}
    public String mobId(LivingEntity e){
        if(Bukkit.getPluginManager().isPluginEnabled("MythicMobs")){
            var mob=io.lumine.mythic.bukkit.MythicBukkit.inst().getMobManager().getActiveMob(e.getUniqueId());
            if(mob.isPresent())return "mythic:"+mob.get().getType().getInternalName();
        }return e.getType().name();
    }
    @EventHandler(priority=EventPriority.MONITOR) public void death(EntityDeathEvent e){Player p=e.getEntity().getKiller();if(p!=null)roll(p,mobId(e.getEntity()),e.getEntity().getLocation());}
    void open(Player p){
        Inventory inv=Bukkit.createInventory(new View(),54,accessories.title("bolsa_6","Guía · Drops raros"));int n=0;
        for(var row:tables.entrySet())for(Drop d:row.getValue()){
            ItemStack i=accessories.item(d.item);var m=i.getItemMeta();List<Component> lore=new ArrayList<>(m.lore());lore.add(Component.text("Origen: "+row.getKey()));lore.add(Component.text("Base: 1/"+d.denominator+" · Con tu suerte: "+String.format(Locale.ROOT,"%.4f%%",chance(p,d.denominator)*100)));m.lore(lore);i.setItemMeta(m);inv.setItem(n++,i);
        }p.openInventory(inv);
    }
    @EventHandler public void click(InventoryClickEvent e){if(e.getView().getTopInventory().getHolder() instanceof View)e.setCancelled(true);}
    @EventHandler public void drag(InventoryDragEvent e){if(e.getView().getTopInventory().getHolder() instanceof View)e.setCancelled(true);}
    public boolean onCommand(CommandSender sender,Command cmd,String label,String[] a){
        if(a.length==1&&a[0].equals("armaduras")&&sender instanceof Player p){
            External x=external.get("e13");if(x!=null&&x.access.test(p))p.performCommand("armadurasnuevas");return true;
        }
        if(a.length==2&&a[0].equals("publico")&&sender.hasPermission("astral.raros.admin")){
            if(!Set.of("si","no").contains(a[1])){sender.sendMessage("Usá /raros publico si|no");return true;}
            publico=a[1].equals("si");getConfig().set("publico",publico);saveConfig();for(Player p:Bukkit.getOnlinePlayers())if(!enabled(p)&&p.getOpenInventory().getTopInventory().getHolder() instanceof View)p.closeInventory();sender.sendMessage("Raros público: "+publico);return true;
        }
        if(sender instanceof Player p&&enabled(p))open(p);else sender.sendMessage("Este sistema todavía está en preparación.");return true;
    }
}
