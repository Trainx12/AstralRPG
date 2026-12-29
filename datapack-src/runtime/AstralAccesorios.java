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
        final String mode;final int page;final String selected;final Map<Integer,String> actions=new HashMap<>();
        View(String m,int pg,String sel){mode=m;page=pg;selected=sel;}public Inventory getInventory(){return null;}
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
        Bukkit.getPluginManager().registerEvents(this,this);try{registrarMythic();}catch(Throwable ex){getLogger().warning("Sin MythicMobs para Cripta: "+ex);}weapons=new AstralAccesoriosWeapons(this);Bukkit.getPluginManager().registerEvents(weapons,this);Bukkit.getOnlinePlayers().forEach(this::load);Bukkit.getOnlinePlayers().forEach(weapons::renameInventory);
        registrarBrujula();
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
            text("§7Herramienta de exploración Astral (sin daño)."),
            text("§eClic derecho: §7marca el secreto más cercano con estrella y partículas (10 maná · 4 s)"),
            text("§eAgachado + clic derecho: §7muestra hasta 3 secretos cercanos (15 maná · 10 s)")
        );
    }
    // 09/12 (dueno): la Brujula Astral se craftea en una mesa de crafteo normal (antes no salia de ningun lado).
    static final NamespacedKey BRUJULA_RECETA=new NamespacedKey("astral","brujula_astral");
    void registrarBrujula(){
        Bukkit.removeRecipe(BRUJULA_RECETA);
        ShapedRecipe r=new ShapedRecipe(BRUJULA_RECETA,item("brujula_astral"));
        r.shape(" D ","ACA"," G ");r.setIngredient('D',Material.DIAMOND);r.setIngredient('A',Material.AMETHYST_SHARD);
        r.setIngredient('C',Material.COMPASS);r.setIngredient('G',Material.GOLD_INGOT);
        Bukkit.addRecipe(r);
    }
    @EventHandler(ignoreCancelled=true)
    public void craftBrujula(CraftItemEvent e){
        if(!(e.getRecipe() instanceof ShapedRecipe r)||!BRUJULA_RECETA.equals(r.getKey()))return;
        if(e.isShiftClick()){e.setCancelled(true);e.getWhoClicked().sendMessage(text("§eCrafteá la Brújula Astral de a una (sin Shift)."));return;}
        e.setCurrentItem(item("brujula_astral"));
    }
    @EventHandler
    public void descubrirBrujula(PlayerJoinEvent e){e.getPlayer().discoverRecipe(BRUJULA_RECETA);}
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
    void sincronizarTag(Player p){if(allowed(p))p.addScoreboardTag("astral.e7_tier");else p.removeScoreboardTag("astral.e7_tier");}
    void attributes(Player p){
        sincronizarTag(p);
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
    private static final String R_TITLE="\uf700\uf710\uf718\uf702\uf711\uf719\uf712\uf71a\uf702\uf713\uf71b\uf714\uf71c\uf702\uf715\uf71d\uf701";
    ItemStack uiBtn(String model,String title,String... lore){ItemStack i=new ItemStack(Material.PAPER);var m=i.getItemMeta();m.displayName(text(title).decoration(net.kyori.adventure.text.format.TextDecoration.ITALIC,false));m.lore(Arrays.stream(lore).map(s->text(s).decoration(net.kyori.adventure.text.format.TextDecoration.ITALIC,false)).toList());if(model!=null)m.setItemModel(NamespacedKey.fromString(model));i.setItemMeta(m);return i;}
    ItemStack button(String title,String lore){return uiBtn("astral:ui_r/catalogo",title,lore);}
    public boolean isPublic(){return publico;}
    public Component title(String kind,String caption){return Component.text(R_TITLE,net.kyori.adventure.text.format.NamedTextColor.WHITE).font(Key.key("astral",kind.startsWith("r_")?kind:"r_accesorios_bolsa"));}
    public boolean upgradeById(Player p,String id){
        if(!enabled(p)||id==null)return false;Accessory a=catalog.get(id);if(a==null||a.stage>=3)return false;
        List<Integer> slots=new ArrayList<>();for(int n=0;n<36;n++)if(id.equals(identify(p.getInventory().getItem(n))))slots.add(n);
        if(slots.size()<3)return false;
        ItemStack result=item(a.line+"_"+(a.stage+1));for(int n:slots.subList(0,3))p.getInventory().setItem(n,null);p.getInventory().addItem(result);return true;
    }
    public void open(Player p,boolean guide){if(guide)openCatalog(p,0);else openBag(p);}
    public void openBag(Player p){
        if(!enabled(p))return;State s=states.get(p.getUniqueId());View view=new View("bolsa",0,null);
        Inventory inv=Bukkit.createInventory(view,54,Component.text(R_TITLE,net.kyori.adventure.text.format.NamedTextColor.WHITE).font(Key.key("astral","r_accesorios_bolsa")));
        int cap=Math.min(36,(s.rows-1)*9);
        for(int n=0;n<cap;n++){
            if(n<s.bag.size())inv.setItem(n,s.bag.get(n).clone());
        }
        for(int n=cap;n<36;n++){
            inv.setItem(n,uiBtn("astral:ui_r/candado","§8Espacio bloqueado","§7Usá §eAmpliar Bolsa §7abajo para desbloquear más lugares."));
        }
        // Fila 4 (ref 09-accesorios-bolsa): Mejorar (38), Info/Afinación (40), Catálogo (42)
        inv.setItem(38,uiBtn("astral:ui_r/mejorar","§d§lMejorar accesorio","§7Combiná 3 copias iguales a la etapa siguiente.","§e» Clic para abrir mesa de mejora"));
        inv.setItem(40,uiBtn("astral:ui_r/efectos","§b§lBolsa · "+s.bag.size()+"/"+cap+" · PM "+s.power,"§7Afinación actual: §d"+s.tuning,"§7Clic en tu inventario abajo para guardar.","§7Clic en un accesorio arriba para sacar.","§e» Clic para cambiar afinación"));
        inv.setItem(42,uiBtn("astral:ui_r/catalogo","§e§lCatálogo","§7Ver los 42 accesorios y reclamar los de colección.","§e» Clic para abrir"));
        // Fila 5: Volver (45), Ampliar (47), Drops raros (51), Cerrar (53)
        inv.setItem(45,uiBtn("astral:ui_r/volver","§e§lVolver","§7Volver al Menú Astral"));
        inv.setItem(47,uiBtn("astral:ui_r/banco","§a§lAmpliar Bolsa",s.rows==6?"§aMáxima capacidad alcanzada":"§7Costo: §6"+fmt(getConfig().getIntegerList("expansion_cost").get(s.rows))+"$","§7Requiere §e"+getConfig().getIntegerList("collection_levels").get(s.rows)+" §7niveles de colección (tenés "+collectionTotal(p)+")"));
        inv.setItem(51,uiBtn("astral:ui_r/filtros","§d§lDrops Raros","§7Ver tablas de drops raros y tus probabilidades."));
        inv.setItem(53,uiBtn("astral:ui_r/cerrar","§c§lCerrar"));
        p.openInventory(inv);
    }
    // 09/12 (dueno): el catalogo explica de donde sale cada accesorio y si se puede reclamar.
    static final Map<String,String> COLECCION_NOMBRE=Map.of("oak","Roble","iron","Hierro","amethyst","Amatista","wheat","Trigo","cod","Bacalao","vanilla_zombie","Zombi (Bestiario)");
    static final Map<String,String> RARO=Map.of("estrella","zombis 1/1000","cripta","esqueletos 1/1500 · Momia 1/1000 (Anillo)","colmena","arañas 1/1000",
        "vacio","endermans 1/2500","brasas","blazes 1/1500","perla","guardianes 1/2000 · Guardián anciano 1/500 (Anillo)","dragon","Wither 1/10000 (Reliquia)");
    String comoSeConsigue(Accessory a){
        if(!a.source.contains(":"))return "Colección "+COLECCION_NOMBRE.getOrDefault(a.source,a.source)+" Nv "+new int[]{0,3,6,10}[a.stage]+" → reclamalo acá gratis (1 vez).";
        String k=a.source.substring(a.source.indexOf(':')+1);
        return switch(a.source.substring(0,a.source.indexOf(':'))){
            case "caza"->"Botín de contratos de caza "+switch(k){case "colmena"->"Colmena";case "eclipse"->"Eclipse";case "brasas"->"Brasas";default->"Coloso Vacío";}+" (Gremio).";
            case "pesca"->"Pesca: hitos de criaturas marinas y canje de trofeo de oro.";
            case "raro"->"Al matar al Wither (todos los que estén cerca).";
            case "mazmorra"->"Al vencer a la Momia de la Tumba (mazmorra).";
            case "exploracion"->"Lore: 10/20/30/40 páginas y cofres de ruinas.";
            default->a.source;};
    }
    String estadoReclamo(Player p,Accessory a,boolean owned){
        if(a.source.contains(":"))return a.stage>1?"§7Etapa "+a.stage+": combiná 3 copias de la etapa anterior.":owned?"§a✓ Ya lo tenés":"§7No se reclama acá.";
        if(states.get(p.getUniqueId()).claims.contains("collection:"+a.id))return "§a✓ Ya reclamado";
        int need=new int[]{0,3,6,10}[a.stage],have=AstralColecciones.level(p,a.source);
        return have>=need?"§a§l» ¡LISTO! Clic para reclamar":"§c✗ Te falta Colección Nv "+need+" (tenés Nv "+have+")";
    }
    void dar(Player p,String id){ItemStack it=item(id);if(it==null)return;for(ItemStack rest:p.getInventory().addItem(it).values())p.getWorld().dropItemNaturally(p.getLocation(),rest);p.sendMessage("§d✦ Conseguiste un accesorio: §f"+catalog.get(id).name);}
    @EventHandler public void dragonDeath(EntityDeathEvent e){
        if(e.getEntityType()!=EntityType.WITHER)return;
        for(Player p:e.getEntity().getWorld().getPlayers())if(enabled(p)&&p.getLocation().distanceSquared(e.getEntity().getLocation())<200*200)dar(p,"dragon_1");
    }
    void registrarMythic(){
        if(!Bukkit.getPluginManager().isPluginEnabled("MythicMobs"))return;
        Bukkit.getPluginManager().registerEvents(new Listener(){
            @EventHandler public void muerte(io.lumine.mythic.bukkit.events.MythicMobDeathEvent e){
                if(!e.getMobType().getInternalName().equals("astral_tumba_momia")||!(e.getKiller() instanceof Player p)||!enabled(p))return;
                if(new Random().nextInt(100)<35)dar(p,"cripta_1");
            }
        },this);
    }
    public void openCatalog(Player p,int page){
        if(!enabled(p))return;
        List<Accessory> all=new ArrayList<>(catalog.values());
        int totalPages=Math.max(1,(all.size()+20)/21);page=Math.max(0,Math.min(page,totalPages-1));
        View view=new View("catalogo",page,null);
        Inventory inv=Bukkit.createInventory(view,54,Component.text(R_TITLE,net.kyori.adventure.text.format.NamedTextColor.WHITE).font(Key.key("astral","r_catalogo_accesorios")));
        State s=states.get(p.getUniqueId());
        for(int i=0;i<21&&page*21+i<all.size();i++){
            Accessory a=all.get(page*21+i);int slot=10+(i/7)*9+(i%7);
            ItemStack it=item(a.id);var m=it.getItemMeta();
            List<Component> ls=new ArrayList<>(m.lore()==null?List.of():m.lore());
            boolean owned=s.bag.stream().anyMatch(x->a.id.equals(identify(x)))||s.claims.contains("collection:"+a.id);
            ls.add(text(""));ls.add(text("§6Cómo se consigue: §f"+comoSeConsigue(a)));String raro=RARO.get(a.line);if(raro!=null)ls.add(text("§dDrop raro: §f"+raro+" §7(más chance con Suerte mágica)"));
            ls.add(text(estadoReclamo(p,a,owned)));
            m.lore(ls);it.setItemMeta(m);inv.setItem(slot,it);view.actions.put(slot,a.id);
        }
        inv.setItem(45,uiBtn("astral:ui_r/volver","§e§lVolver","§7Volver a tu Bolsa"));
        if(page>0)inv.setItem(47,uiBtn("astral:ui_r/anterior","§b§lAnterior","§7Página "+page+"/"+totalPages));
        inv.setItem(49,uiBtn("astral:ui_r/catalogo","§f§lPágina "+(page+1)+"/"+totalPages,"§7Catálogo completo de 42 accesorios."));
        if(page+1<totalPages)inv.setItem(51,uiBtn("astral:ui_r/siguiente","§b§lSiguiente","§7Página "+(page+2)+"/"+totalPages));
        inv.setItem(53,uiBtn("astral:ui_r/cerrar","§c§lCerrar"));
        p.openInventory(inv);
    }
    public void openUpgrade(Player p,String sel){
        if(!enabled(p))return;
        if(sel==null){
            String handId=identify(p.getInventory().getItemInMainHand());
            if(catalog.containsKey(handId)&&catalog.get(handId).stage<3)sel=handId;
            else for(int n=0;n<36;n++){String cid=identify(p.getInventory().getItem(n));if(catalog.containsKey(cid)&&catalog.get(cid).stage<3){sel=cid;break;}}
        }
        View view=new View("mejorar",0,sel);
        Inventory inv=Bukkit.createInventory(view,54,Component.text(R_TITLE,net.kyori.adventure.text.format.NamedTextColor.WHITE).font(Key.key("astral","r_mejorar_accesorio")));
        Accessory a=sel==null?null:catalog.get(sel);
        if(a!=null&&a.stage<3){
            String nextId=a.line+"_"+(a.stage+1);
            int have=0;for(int n=0;n<36;n++)if(a.id.equals(identify(p.getInventory().getItem(n))))have++;
            inv.setItem(11,item(a.id));
            inv.setItem(15,item(nextId));
            for(int i=0;i<3;i++){
                ItemStack req=item(a.id);var rm=req.getItemMeta();
                rm.displayName(text((have>i?"§a✓ Copia "+(i+1)+"/3":"§c✗ Falta copia "+(i+1)+"/3")+" · "+a.name).decoration(net.kyori.adventure.text.format.TextDecoration.ITALIC,false));
                req.setItemMeta(rm);inv.setItem(29+i,req);
            }
            boolean ok=have>=3;
            inv.setItem(41,uiBtn(ok?"astral:ui_r/mejorar":"astral:ui_r/candado",ok?"§a§lMejorar a "+catalog.get(nextId).name:"§c§lFaltan copias ("+have+"/3)",ok?"§e» Clic para combinar 3 copias ahora":"§7Necesitás 3 copias iguales en tu inventario.","§7(Sacalas de la Bolsa si están guardadas)"));
        }else{
            inv.setItem(11,uiBtn("astral:ui_r/candado","§eElegí un accesorio","§7Hacé clic en cualquier accesorio etapa I o II","§7de tu inventario abajo para seleccionarlo."));
            inv.setItem(41,uiBtn("astral:ui_r/candado","§7Mejorar","§7Seleccioná un accesorio mejorable."));
        }
        inv.setItem(45,uiBtn("astral:ui_r/volver","§e§lVolver","§7Volver a tu Bolsa"));
        inv.setItem(53,uiBtn("astral:ui_r/cerrar","§c§lCerrar"));
        p.openInventory(inv);
    }
    @EventHandler public void click(InventoryClickEvent e){
        if(!(e.getView().getTopInventory().getHolder() instanceof View v))return;e.setCancelled(true);Player p=(Player)e.getWhoClicked();
        if(!enabled(p)){p.closeInventory();return;}
        if(e.getClick()!=ClickType.LEFT&&e.getClick()!=ClickType.RIGHT)return;
        int raw=e.getRawSlot(),size=e.getView().getTopInventory().getSize();
        if(raw==53){p.closeInventory();return;}
        if(v.mode.equals("catalogo")){
            if(raw==45)openBag(p);
            else if(raw==47&&v.page>0)openCatalog(p,v.page-1);
            else if(raw==51)openCatalog(p,v.page+1);
            else if(v.actions.containsKey(raw)){String id=v.actions.get(raw);if(claim(p,id)){p.sendMessage("§a¡Reclamaste "+catalog.get(id).name+"!");openCatalog(p,v.page);}else p.sendMessage(claimFailReason(p,id));}
            return;
        }
        if(v.mode.equals("mejorar")){
            if(raw>=size&&e.getClickedInventory()==p.getInventory()){
                String cid=identify(e.getCurrentItem());
                if(catalog.containsKey(cid)&&catalog.get(cid).stage<3)openUpgrade(p,cid);
                return;
            }
            if(raw==45){openBag(p);return;}
            if(raw==41&&v.selected!=null){
                if(upgradeById(p,v.selected)){p.sendMessage("§a¡Accesorio mejorado a la siguiente etapa!");openUpgrade(p,null);}
                else p.sendMessage("§cNecesitás 3 copias iguales de "+catalog.get(v.selected).name+" en tu inventario.");
            }
            return;
        }
        if(raw>=size){if(e.getClickedInventory()==p.getInventory())deposit(p,e.getSlot());openBag(p);return;}
        State s=states.get(p.getUniqueId());int cap=Math.min(36,(s.rows-1)*9);
        if(raw>=0&&raw<cap){withdraw(p,raw);openBag(p);}
        else if(raw==38)openUpgrade(p,null);
        else if(raw==40){List<String> modes=List.of("ofensiva","defensiva","equilibrada");s.tuning=modes.get((modes.indexOf(s.tuning)+1)%3);recalculate(p);openBag(p);}
        else if(raw==42)openCatalog(p,0);
        else if(raw==45){p.closeInventory();p.performCommand("menu");}
        else if(raw==47){expand(p);openBag(p);}
        else if(raw==51){p.closeInventory();p.performCommand("raros");}
    }
    @EventHandler public void drag(InventoryDragEvent e){if(e.getView().getTopInventory().getHolder() instanceof View)e.setCancelled(true);}
    @EventHandler public void join(PlayerJoinEvent e){load(e.getPlayer());}
    @EventHandler public void quit(PlayerQuitEvent e){Player p=e.getPlayer();save(p);states.remove(p.getUniqueId());clear(p);access.remove(p.getUniqueId());cooldown.remove(p.getUniqueId());}
    @EventHandler public void world(PlayerChangedWorldEvent e){attributes(e.getPlayer());e.getPlayer().closeInventory();}
    @EventHandler public void respawn(PlayerRespawnEvent e){Bukkit.getScheduler().runTask(this,()->attributes(e.getPlayer()));}
    void clear(Player p){modifier(p,Attribute.MAX_HEALTH,"health",0);modifier(p,Attribute.MOVEMENT_SPEED,"speed",0);var u=AuraSkillsApi.get().getUser(p.getUniqueId());if(u!=null&&u.isLoaded())u.removeTraitModifier("e7_mana");}
    public void onDisable(){for(Player p:Bukkit.getOnlinePlayers()){save(p);clear(p);p.removeScoreboardTag("astral.e7_tier");if(access.containsKey(p.getUniqueId()))p.removeAttachment(access.get(p.getUniqueId()));}instance=null;}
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
        if(a.length==1&&a[0].equals("mejorar")){openUpgrade(p,null);return true;}
        open(p,a.length>0&&a[0].equals("catalogo"));return true;
    }
    static String cardinal(Location from,Location to){
        double dx=to.getX()-from.getX(),dz=to.getZ()-from.getZ();
        if(dx*dx+dz*dz<1)return "acá mismo";
        double ang=Math.toDegrees(Math.atan2(dz,dx)); // 0=E, 90=S, -90=N, 180/-180=W
        if(ang>=-22.5&&ang<22.5)return "al este";
        if(ang>=22.5&&ang<67.5)return "al sureste";
        if(ang>=67.5&&ang<112.5)return "al sur";
        if(ang>=112.5&&ang<157.5)return "al suroeste";
        if(ang>=-67.5&&ang<-22.5)return "al noreste";
        if(ang>=-112.5&&ang<-67.5)return "al norte";
        if(ang>=-157.5&&ang<-112.5)return "al noroeste";
        return "al oeste";
    }
    @SuppressWarnings("unchecked") List<Map.Entry<String,Location>> findSecrets(Player p,double range){
        List<Map.Entry<String,Location>> out=new ArrayList<>();
        Location origin=p.getLocation();
        for(String pluginName:List.of("AstralLore","AstralMazmods")){
            var pl=Bukkit.getPluginManager().getPlugin(pluginName);
            if(pl==null||!pl.isEnabled())continue;
            try{
                Object res=pl.getClass().getMethod("nearbySecrets",Player.class,double.class).invoke(pl,p,range);
                if(res instanceof List<?> list)for(Object item:list)if(item instanceof Map.Entry<?,?> en&&en.getKey() instanceof String lbl&&en.getValue() instanceof Location loc&&loc.getWorld()==origin.getWorld())out.add(Map.entry(lbl,loc));
            }catch(ReflectiveOperationException ignored){}
        }
        for(Entity x:p.getNearbyEntities(range,range,range)){
            if(x.getScoreboardTags().contains("astral.secreto")&&x.getScoreboardTags().contains("astral.secreto.descubrible"))out.add(Map.entry("Secreto",x.getLocation()));
        }
        out.sort(Comparator.comparingDouble(en->en.getValue().distanceSquared(origin)));
        return out;
    }
    void spawnCompassArrow(Player p,Location target,boolean star){
        if(fx(p)<=0)return;
        Location eye=p.getEyeLocation();
        org.bukkit.util.Vector delta=target.toVector().subtract(eye.toVector());
        double dist=delta.length();if(dist<0.2)return;
        org.bukkit.util.Vector dir=delta.clone().normalize();
        int steps=Math.min(14,Math.max(4,(int)Math.round(dist)));
        for(int n=1;n<=steps;n++){
            Location pt=eye.clone().add(dir.clone().multiply(n*0.85));
            p.spawnParticle(Particle.END_ROD,pt,1,0,0,0,0);
        }
        if(star){
            // Estrella y punta de flecha apuntando hacia el secreto
            Location tip=eye.clone().add(dir.clone().multiply(Math.min(steps*0.85,dist)));
            p.spawnParticle(Particle.FIREWORK,tip,8,0.18,0.18,0.18,0.02);
            org.bukkit.util.Vector side=new org.bukkit.util.Vector(-dir.getZ(),0,dir.getX());
            if(side.lengthSquared()>1e-4){
                side.normalize();
                for(double s=0.4;s<=1.0;s+=0.3){
                    p.spawnParticle(Particle.ELECTRIC_SPARK,tip.clone().subtract(dir.clone().multiply(s)).add(side.clone().multiply(s*0.6)),1,0,0,0,0);
                    p.spawnParticle(Particle.ELECTRIC_SPARK,tip.clone().subtract(dir.clone().multiply(s)).subtract(side.clone().multiply(s*0.6)),1,0,0,0,0);
                }
            }
            if(dist<=32)p.spawnParticle(Particle.END_ROD,target.clone().add(0,0.8,0),10,0.25,0.4,0.25,0.02);
        }
    }
    /** Herramienta pura de exploración (sin daño): señala páginas, ruinas y secretos cercanos. No carga chunks. */
    @EventHandler(priority=EventPriority.HIGHEST) public void wand(PlayerInteractEvent e){
        if(!e.getAction().isRightClick())return;
        Player p=e.getPlayer();ItemStack i=p.getInventory().getItemInMainHand();
        if(!i.hasItemMeta()||!i.getItemMeta().getPersistentDataContainer().has(key("weapon")))return;
        if(e.getHand()!=EquipmentSlot.HAND){e.setUseItemInHand(Event.Result.DENY);e.setUseInteractedBlock(Event.Result.DENY);e.setCancelled(true);return;}
        if(e.useItemInHand()==Event.Result.DENY)return;
        e.setUseItemInHand(Event.Result.DENY);e.setUseInteractedBlock(Event.Result.DENY);e.setCancelled(true);p.clearActiveItem();
        if(!enabled(p)||p.isDead())return;
        long cdLeft=cooldown.getOrDefault(p.getUniqueId(),0L)-System.currentTimeMillis();
        if(cdLeft>0){p.sendActionBar(text("§eBrújula en recarga: "+((cdLeft+999)/1000)+" s"));return;}
        boolean multi=p.isSneaking();
        int manaCost=multi?15:10;
        long cdMs=multi?10000:4000;
        var user=AuraSkillsApi.get().getUser(p.getUniqueId());
        if(user==null||!user.isLoaded()||user.getMana()<manaCost){p.sendMessage("§cTe faltan "+(user==null||!user.isLoaded()?manaCost:(int)Math.ceil(manaCost-user.getMana()))+" de maná (necesitás "+manaCost+").");return;}
        user.setMana(user.getMana()-manaCost);cooldown.put(p.getUniqueId(),System.currentTimeMillis()+cdMs);
        List<Map.Entry<String,Location>> found=findSecrets(p,64);
        if(found.isEmpty()){
            p.sendActionBar(text("§7La Brújula no siente páginas, ruinas ni secretos cerca."));
            return;
        }
        p.playSound(p.getLocation(),Sound.BLOCK_AMETHYST_BLOCK_CHIME,.8f,1.3f);
        if(multi){
            int lim=Math.min(3,found.size());
            p.sendActionBar(text("§d✦ "+lim+" señal"+(lim==1?"":"es")+" cercana"+(lim==1?"":"s")+" detectada"+(lim==1?"":"s")));
            for(int k=0;k<lim;k++){
                var en=found.get(k);
                long dist=Math.round(en.getValue().distance(p.getLocation()));
                p.sendMessage("§d✦ "+en.getKey()+" a §f"+dist+" bloques §e"+cardinal(p.getLocation(),en.getValue())+"§7.");
                spawnCompassArrow(p,en.getValue(),k==0);
            }
            return;
        }
        var nearest=found.get(0);
        long dist=Math.round(nearest.getValue().distance(p.getLocation()));
        String dirText=cardinal(p.getLocation(),nearest.getValue());
        p.sendActionBar(text("§d✦ "+nearest.getKey()+" a §f"+dist+" bloques §e"+dirText));
        spawnCompassArrow(p,nearest.getValue(),true);
    }
    public static int fx(Player p){var o=Bukkit.getScoreboardManager().getMainScoreboard().getObjective("astral.fx");return o==null?1:o.getScore(p.getName()).isScoreSet()?o.getScore(p.getName()).getScore():1;}
    public static final class Value extends SimpleExpression<Number>{
        Expression<String> kind;Expression<Player> player;
        @SuppressWarnings("unchecked") public boolean init(Expression<?>[] e,int m,Kleenean d,SkriptParser.ParseResult r){kind=(Expression<String>)e[0];player=(Expression<Player>)e[1];return true;}
        protected Number[] get(Event e){Player p=player.getSingle(e);String k=kind.getSingle(e);return new Number[]{p==null||k==null||instance==null?0:instance.bonus(p,k)};}
        public boolean isSingle(){return true;}public Class<? extends Number> getReturnType(){return Number.class;}public String toString(Event e,boolean debug){return "bonus de accesorios";}
    }
}
