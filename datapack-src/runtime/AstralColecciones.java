package astral;

import java.nio.file.*;
import java.io.IOException;
import java.time.Duration;
import java.util.*;
import java.util.concurrent.*;
import net.kyori.adventure.key.Key;
import net.kyori.adventure.text.Component;
import net.kyori.adventure.text.event.ClickEvent;
import net.kyori.adventure.title.Title;
import org.bukkit.*;
import org.bukkit.command.*;
import org.bukkit.configuration.file.YamlConfiguration;
import org.bukkit.entity.*;
import org.bukkit.event.*;
import org.bukkit.event.entity.*;
import org.bukkit.event.inventory.*;
import org.bukkit.event.player.*;
import org.bukkit.inventory.*;
import org.bukkit.plugin.java.JavaPlugin;
import org.bukkit.permissions.PermissionAttachment;
import io.lumine.mythic.bukkit.MythicBukkit;

/** E2. Contadores de estadísticas por delta, identidad de mob por UUID y guardados serializados. */
public final class AstralColecciones extends JavaPlugin implements Listener {
    private static AstralColecciones instance;
    private final Map<UUID,State> states=new HashMap<>();
    private final Map<UUID,String> identities=new HashMap<>();
    private final Map<String,Entry> entries=new LinkedHashMap<>();
    private final Map<String,List<String>> statIndex=new HashMap<>();
    private final Map<UUID,PermissionAttachment> access=new HashMap<>();
    private final ExecutorService io=Executors.newSingleThreadExecutor(r->new Thread(r,"AstralColecciones-IO"));
    private boolean publico;
    private volatile boolean stopping;
    private Path players;
    private record Entry(String id,String name,String category,String stat,List<Material> materials,List<Integer> thresholds) {}
    private static final class State {
        final Map<String,Long> counts=new HashMap<>();
        final Map<String,Integer> levels=new HashMap<>();
        final Set<String> seeded=new HashSet<>();
        long pendingMoney;
    }
    public static final class UnlockEvent extends Event {
        private static final HandlerList HANDLERS=new HandlerList();
        public final Player player; public final String collection; public final int level;
        UnlockEvent(Player p,String c,int l){player=p;collection=c;level=l;}
        public HandlerList getHandlers(){return HANDLERS;} public static HandlerList getHandlerList(){return HANDLERS;}
    }
    /** Progreso nuevo, nunca sembrado retroactivo. E9 y futuras actividades consumen deltas. */
    public static final class ProgressEvent extends Event {
        private static final HandlerList HANDLERS=new HandlerList();
        public final Player player; public final String collection,category,statistic; public final long amount;
        ProgressEvent(Player p,Entry e,long n){player=p;collection=e.id;category=e.category;statistic=e.stat;amount=n;}
        public HandlerList getHandlers(){return HANDLERS;} public static HandlerList getHandlerList(){return HANDLERS;}
    }
    private static final class View implements InventoryHolder {
        Inventory inventory; final String category; final int page;
        final Map<Integer,String> actions=new HashMap<>();
        View(String c,int p){category=c;page=p;} public Inventory getInventory(){return inventory;}
    }
    private static final Set<String> HOSTILE_VANILLA=Set.of(
        "BLAZE","BOGGED","BREEZE","CAVE_SPIDER","CREAKING","CREEPER","DROWNED","ELDER_GUARDIAN",
        "ENDER_DRAGON","ENDERMAN","ENDERMITE","EVOKER","GHAST","GUARDIAN","HOGLIN","HUSK",
        "ILLUSIONER","MAGMA_CUBE","PHANTOM","PIGLIN","PIGLIN_BRUTE","PILLAGER","RAVAGER",
        "SHULKER","SILVERFISH","SKELETON","SLIME","SPIDER","STRAY","VEX","VINDICATOR",
        "WARDEN","WITCH","WITHER","WITHER_SKELETON","ZOGLIN","ZOMBIE","ZOMBIE_VILLAGER","ZOMBIFIED_PIGLIN");
    private static final Set<String> EXCLUDED_MYTHIC=Set.of(
        "mythic_astral_grillo","mythic_astral_chocobo","mythic_astral_escarabajo",
        "mythic_astral_lagarto","mythic_astral_ave","mythic_astral_pterodactilo");
    @Override public void onEnable(){
        instance=this;saveDefaultConfig();publico=getConfig().getBoolean("publico",false);
        players=getDataFolder().toPath().resolve("players");
        try{Files.createDirectories(players);}catch(IOException ex){throw new IllegalStateException(ex);}
        var section=getConfig().getConfigurationSection("collections");
        for(String id:section.getKeys(false)){
            var c=section.getConfigurationSection(id);List<Material> mats=new ArrayList<>();
            for(String name:c.getStringList("materials")){Material m=Material.matchMaterial(name);if(m==null)throw new IllegalStateException(name);mats.add(m);}
            register(new Entry(id,c.getString("name"),c.getString("category"),c.getString("statistic"),mats,c.getIntegerList("thresholds")));
        }
        for(EntityType type:EntityType.values())if(HOSTILE_VANILLA.contains(type.name())){
            register(new Entry("vanilla_"+type.name().toLowerCase(Locale.ROOT),getConfig().getString("vanilla_names."+type.name(),type.name().toLowerCase(Locale.ROOT).replace('_',' ')),"bestiario","KILL_ENTITY",List.of(),getConfig().getIntegerList("best_thresholds")));
        }
        section=getConfig().getConfigurationSection("bestiary");
        if(section!=null)for(String id:section.getKeys(false))if(!EXCLUDED_MYTHIC.contains(id))register(new Entry(id,section.getString(id+".name"),"bestiario","CUSTOM",List.of(),getConfig().getIntegerList("best_thresholds")));
        for(String id:List.of("in.hovering_inferno","stellarity.empress_of_light","stellarity.shulking.body"))
            register(new Entry("external_"+id.replace('.','_'),id.replace('.',' '),"bestiario","CUSTOM",List.of(),getConfig().getIntegerList("best_thresholds")));
        Bukkit.getPluginManager().registerEvents(this,this);
        Bukkit.getOnlinePlayers().forEach(this::load);
        // Sólo cada 60 segundos se recorren estados conectados; ningún trabajo por tick.
        Bukkit.getScheduler().runTaskTimer(this,()->{for(Player p:Bukkit.getOnlinePlayers())if(enabled(p)){pay(p);save(p.getUniqueId());}},1200,1200);
    }
    private void register(Entry e){entries.put(e.id,e);for(Material m:e.materials)statIndex.computeIfAbsent(e.stat+":"+m.name(),k->new ArrayList<>()).add(e.id);}
    /** E5 añade trofeos y especies sin reemplazar el catálogo instalado ni sembrar historia inventada. */
    public void registerFishing(String id,String name,boolean creature){
        if(!id.matches("(trofeo_[a-z0-9_]+|astral_[a-z0-9_]+)"))throw new IllegalArgumentException(id);
        String key=creature?"mythic_"+id:id;
        register(new Entry(key,name,creature?"bestiario":"pesca","CUSTOM",List.of(),getConfig().getIntegerList(creature?"best_thresholds":"collections.capturas.thresholds")));
    }
    /** E4 registra IDs Mythic sin sustituir catálogos/configuraciones instalados. */
    public void registerHuntBoss(String mythic, String name) {
        if (!mythic.matches("astral_(rey_colmena|lobo_eclipse|senor_brasas|coloso_vacio)")) throw new IllegalArgumentException(mythic);
        register(new Entry("mythic_"+mythic,name,"bestiario","CUSTOM",List.of(),getConfig().getIntegerList("best_thresholds")));
    }
    private final Map<String,String> armorSources = new HashMap<>();
    public void registerArmorSource(String entry,String info) {
        if (!entries.containsKey(entry) && entry.startsWith("mythic_astral_"))
            register(new Entry(entry,entry.substring(7).replace('_',' '),"bestiario","CUSTOM",List.of(),getConfig().getIntegerList("best_thresholds")));
        if (!entries.containsKey(entry)) throw new IllegalArgumentException(entry);
        armorSources.put(entry,info);
    }
    public void unregisterArmorSources(){armorSources.clear();}
    private boolean allowed(Player p){return publico||p.getName().equalsIgnoreCase("ByTrainx");}
    private boolean enabled(Player p){return allowed(p)&&states.containsKey(p.getUniqueId())&&!getConfig().getStringList("excluded_worlds").contains(p.getWorld().getName());}
    private void permission(Player p){var a=access.computeIfAbsent(p.getUniqueId(),k->p.addAttachment(this));a.setPermission("astral.colecciones.ver",enabled(p));}
    private void load(Player p){
        UUID id=p.getUniqueId();if(states.containsKey(id)){permission(p);return;}
        io.execute(()->{
            State s=new State();Exception error=null;Path file=players.resolve(id+".yml");
            try{if(Files.exists(file)){var y=new YamlConfiguration();y.load(file.toFile());var c=y.getConfigurationSection("counts");if(c!=null)for(String k:c.getKeys(false))s.counts.put(k,c.getLong(k));s.seeded.addAll(y.getStringList("seeded"));s.pendingMoney=y.getLong("pending_money");}}
            catch(Exception ex){error=ex;}
            final Exception failure=error;
            if(stopping)return;
            Bukkit.getScheduler().runTask(this,()->{
                if(!p.isOnline()||Bukkit.getPlayer(id)!=p)return;
                if(failure!=null){getLogger().severe("No se cargó E2 de "+id+": "+failure);return;}
                for(Entry e:entries.values())s.levels.put(e.id,lvl(e,s.counts.getOrDefault(e.id,0L)));
                states.put(id,s);if(allowed(p))seed(p);permission(p);
            });
        });
    }
    /** Primer ingreso habilitado: estadísticas históricas una sola vez por ID. */
    public void seed(Player p){
        State s=states.get(p.getUniqueId());if(s==null||!allowed(p))return;
        for(Entry e:entries.values()){
            if(e.stat.equals("CUSTOM")||s.seeded.contains(e.id))continue;
            long value=0;
            try{
                if(e.stat.equals("KILL_ENTITY"))value=p.getStatistic(Statistic.KILL_ENTITY,EntityType.valueOf(e.id.substring(8).toUpperCase(Locale.ROOT)));
                else if(e.stat.equals("FISH_CAUGHT"))value=p.getStatistic(Statistic.FISH_CAUGHT);
                else for(Material m:e.materials)value+=p.getStatistic(Statistic.valueOf(e.stat),m);
            }catch(IllegalArgumentException ex){getLogger().warning("Estadística no disponible: "+e.id);continue;}
            s.seeded.add(e.id);set(p,e,Math.max(value,s.counts.getOrDefault(e.id,0L)),false);
        }
        save(p.getUniqueId());
    }
    public static long count(Player p,String id){State s=instance.states.get(p.getUniqueId());return s==null?0:s.counts.getOrDefault(id,0L);}
    public static int level(Player p,String id){State s=instance.states.get(p.getUniqueId());return s==null?0:s.levels.getOrDefault(id,0);}
    /** E3-E7: llamar en el hilo principal; IDs del catálogo. Retorna falso si está oculto/no cargó. */
    public static boolean add(Player p,String id,long amount){
        if(!Bukkit.isPrimaryThread())throw new IllegalStateException("E2 API requiere hilo principal");
        Entry e=instance.entries.get(id);if(e==null||amount<=0||!instance.enabled(p))return false;
        long before=count(p,id),after=before>Long.MAX_VALUE-amount?Long.MAX_VALUE:before+amount;
        instance.set(p,e,after,true);
        if(after>before)Bukkit.getPluginManager().callEvent(new ProgressEvent(p,e,after-before));return true;
    }
    private int lvl(Entry e,long n){int l=0;for(int t:e.thresholds)if(n>=t)l++;return l;}
    private void set(Player p,Entry e,long n,boolean notify){
        State s=states.get(p.getUniqueId());int old=lvl(e,s.counts.getOrDefault(e.id,0L));s.counts.put(e.id,n);int now=lvl(e,n);
        s.levels.put(e.id,now);
        if(now<=old)return;
        if(!e.category.equals("bestiario"))for(int l=old+1;l<=now;l++)s.pendingMoney+=100L*l;
        for(int l=old+1;l<=now;l++)Bukkit.getPluginManager().callEvent(new UnlockEvent(p,e.id,l));
        if(notify){p.sendActionBar(net.kyori.adventure.text.serializer.legacy.LegacyComponentSerializer.legacySection().deserialize("§a✦ "+e.name+" · Nivel "+now));p.playSound(p.getLocation(),Sound.ENTITY_PLAYER_LEVELUP,.5f,1.3f);p.sendMessage("§a✦ "+e.name+" llegó a Nivel "+now+". Mirá tus premios en /colecciones.");}
    }
    private void pay(Player p){
        State s=states.get(p.getUniqueId());if(s==null||s.pendingMoney<=0||!Bukkit.getPluginManager().isPluginEnabled("Vault"))return;
        var provider=Bukkit.getServicesManager().getRegistration(net.milkbowl.vault.economy.Economy.class);
        if(provider!=null&&provider.getProvider().depositPlayer(p,s.pendingMoney).transactionSuccess())s.pendingMoney=0;
    }
    private void save(UUID id){
        State s=states.get(id);if(s==null)return;
        var y=new YamlConfiguration();y.set("counts",new TreeMap<>(s.counts));y.set("seeded",new ArrayList<>(s.seeded));y.set("pending_money",s.pendingMoney);
        String text=y.saveToString();io.execute(()->{
            try{Path target=players.resolve(id+".yml"),tmp=players.resolve(id+".tmp");Files.writeString(tmp,text);try{Files.move(tmp,target,StandardCopyOption.ATOMIC_MOVE,StandardCopyOption.REPLACE_EXISTING);}catch(AtomicMoveNotSupportedException ex){Files.move(tmp,target,StandardCopyOption.REPLACE_EXISTING);}}
            catch(IOException ex){getLogger().severe("No se guardó E2 de "+id+": "+ex);}
        });
    }
    @EventHandler public void join(PlayerJoinEvent e){load(e.getPlayer());}
    @EventHandler public void quit(PlayerQuitEvent e){UUID id=e.getPlayer().getUniqueId();save(id);states.remove(id);access.remove(id);}
    @EventHandler public void world(PlayerChangedWorldEvent e){permission(e.getPlayer());}
    @EventHandler(priority=EventPriority.MONITOR,ignoreCancelled=true) public void stat(PlayerStatisticIncrementEvent e){
        Player p=e.getPlayer();if(!enabled(p))return;
        String stat=e.getStatistic().name();if(stat.equals("KILL_ENTITY"))return; // muerte identifica custom y vanilla por separado
        if(stat.equals("FISH_CAUGHT"))add(p,"capturas",e.getNewValue()-e.getPreviousValue());
        else if(e.getMaterial()!=null)for(String id:statIndex.getOrDefault(stat+":"+e.getMaterial().name(),List.of()))add(p,id,e.getNewValue()-e.getPreviousValue());
    }
    @EventHandler(priority=EventPriority.MONITOR,ignoreCancelled=true) public void pickup(EntityPickupItemEvent e){
        if(!(e.getEntity() instanceof Player p)||!enabled(p))return;
        ItemStack stack=e.getItem().getItemStack();if(!stack.hasItemMeta())return;
        var matcher=java.util.regex.Pattern.compile("[{,]\\s*id:\\s*\"([a-z0-9_]+)\"").matcher(stack.getItemMeta().getAsComponentString());
        if(matcher.find())add(p,"astral_"+matcher.group(1),stack.getAmount()-e.getRemaining());
    }
    private String identity(Entity e){
        if(e instanceof Player||e instanceof ArmorStand||e.getScoreboardTags().contains("astral.pet")||e.getScoreboardTags().contains("astral.no_combat_xp")||(e instanceof Tameable t&&t.isTamed()))return "";
        // Los tags de jefes pueden agregarse después de aparecer; prevalecen sobre la identidad cacheada.
        for(String tag:e.getScoreboardTags())if(entries.containsKey("external_"+tag.replace('.','_')))return "external_"+tag.replace('.','_');
        if(e.getScoreboardTags().contains("stellarity.empress_of_light.death_animation"))return "external_stellarity_empress_of_light";
        return identities.computeIfAbsent(e.getUniqueId(),k->{
            if(Bukkit.getPluginManager().isPluginEnabled("MythicMobs")){
                var mob=MythicBukkit.inst().getMobManager().getActiveMob(e.getUniqueId());
                if(mob.isPresent())return entries.containsKey("mythic_"+mob.get().getType().getInternalName())?"mythic_"+mob.get().getType().getInternalName():"";
            }
            for(String tag:e.getScoreboardTags())if(entries.containsKey("external_"+tag.replace('.','_')))return "external_"+tag.replace('.','_');
            String id="vanilla_"+e.getType().name().toLowerCase(Locale.ROOT);return entries.containsKey(id)?id:"";
        });
    }
    @EventHandler(priority=EventPriority.LOWEST) public void identifyDeath(EntityDeathEvent e){identity(e.getEntity());}
    @EventHandler(priority=EventPriority.MONITOR,ignoreCancelled=true) public void death(EntityDeathEvent e){
        String id=identity(e.getEntity());Player p=e.getEntity().getKiller();if(p!=null&&!id.isEmpty())add(p,id,1);identities.remove(e.getEntity().getUniqueId());
    }
    @EventHandler public void unload(org.bukkit.event.world.EntitiesUnloadEvent e){for(Entity entity:e.getEntities())identities.remove(entity.getUniqueId());}
    /** +1% daño; Defensa efectiva D'=D*(1+n/100), ratio Hypixel (100+D)/(100+D'). */
    @EventHandler(priority=EventPriority.HIGHEST,ignoreCancelled=true) public void damage(EntityDamageByEntityEvent e){
        Entity source=e.getDamageSource().getCausingEntity();
        if(source instanceof Player p&&enabled(p)&&!(e.getEntity() instanceof Player)){
            String id=identity(e.getEntity());if(!id.isEmpty())e.setDamage(e.getDamage()*(1+Math.min(15,level(p,id))*.01));
        }
        if(e.getEntity() instanceof Player p&&enabled(p)&&source!=null&&!(source instanceof Player)){
            String id=identity(source);if(id.isEmpty())return;int n=Math.min(15,level(p,id));
            var o=Bukkit.getScoreboardManager().getMainScoreboard().getObjective("astraldef");double d=o==null?0:Math.max(0,o.getScore(p.getName()).getScore());
            e.setDamage(e.getDamage()*(100+d)/(100+d*(1+n*.01)));
        }
    }
    @Override public boolean onCommand(CommandSender sender,Command cmd,String label,String[] args){
        if(args.length>0&&args[0].equalsIgnoreCase("publico")){
            if(!sender.hasPermission("astral.colecciones.admin"))return true;
            if(args.length!=2||!Set.of("si","no").contains(args[1])){sender.sendMessage("/colecciones publico si|no");return true;}
            publico=args[1].equals("si");getConfig().set("publico",publico);saveConfig();
            for(Player p:Bukkit.getOnlinePlayers()){if(allowed(p))seed(p);permission(p);if(!allowed(p)&&p.getOpenInventory().getTopInventory().getHolder() instanceof View)p.closeInventory();}
            sender.sendMessage("Colecciones: "+(publico?"público":"privado, solo ByTrainx"));return true;
        }
        // Puente de rankings: consola únicamente. histórico una sola vez; vivo suma exactamente el rk_sumar.
        if(args.length==5&&args[0].equals("ranking")&&sender instanceof ConsoleCommandSender){
            Player p=Bukkit.getPlayerExact(args[1]);if(p==null||!enabled(p))return true;
            String id=args[2].equals("minas")?"minas_astrales":args[2].equals("bosque")?"bosque_astral":"";
            if(id.isEmpty())return true;
            try{long n=Long.parseLong(args[4]);State s=states.get(p.getUniqueId());
                if(args[3].equals("semilla")){if(s.seeded.add(id)){set(p,entries.get(id),Math.max(0,n),false);save(p.getUniqueId());}}
                else if(args[3].equals("sumar")){if(!s.seeded.contains(id))return true;add(p,id,n);}
            }catch(NumberFormatException ignored){}return true;
        }
        if(!(sender instanceof Player p))return true;
        if(!enabled(p)){p.sendMessage("§7Colecciones todavía no está disponible.");return true;}
        if(args.length==2&&args[0].equals("titulo")){equip(p,args[1]);return true;}
        open(p,cmd.getName().equals("bestiario")?"bestiario":"inicio",0);pay(p);save(p.getUniqueId());return true;
    }
    private ItemStack item(String name,List<String> lore,String model){
        var i=new ItemStack(Material.PAPER);var m=i.getItemMeta();m.displayName(Component.text(name));m.lore(lore.stream().map(Component::text).toList());if(model!=null)m.setItemModel(NamespacedKey.fromString(model));i.setItemMeta(m);return i;
    }
    private static String fmt(long n){return String.format(Locale.GERMAN,"%,d",n);}
    public static long missing(Player p,String id,int targetLevel){
        if(instance==null)return 0;Entry e=instance.entries.get(id);if(e==null||targetLevel<=0||targetLevel>e.thresholds.size())return 0;
        return Math.max(0,e.thresholds.get(targetLevel-1)-count(p,id));
    }
    private String howToRaise(Entry e){
        if(e.category.equals("bestiario"))return "matando "+e.name;
        if(e.category.equals("mineria"))return "minando "+e.name;
        if(e.category.equals("bosque"))return "talando "+e.name;
        if(e.category.equals("pesca"))return "pescando "+e.name;
        if(e.category.equals("cultivos"))return "cosechando "+e.name;
        return "juntando "+e.name;
    }
    public void open(Player p,String category,int page){
        if(!enabled(p))return;View v=new View(category,page);
        v.inventory=Bukkit.createInventory(v,54,Component.text("\ue900\ue901\ue902\ue903\ue905\ue904").font(Key.key("astral:e2")));
        if(category.equals("inicio")){
            String[] cats={"mineria","bosque","pesca","caceria","cultivos","bestiario"};
            for(int n=0;n<6;n++)for(int r=0;r<2;r++)for(int c=0;c<3;c++){
                int slot=(n/3*2+1+r)*9+(n%3*3)+c;
                v.inventory.setItem(slot,item(cats[n],List.of("§7Tu progreso y tus premios","§eClic para abrir"),"astral:e2/"+cats[n]+"_"+r+"_"+c));v.actions.put(slot,cats[n]);
            }
        }else{
            List<Entry> rows=entries.values().stream().filter(e->e.category.equals(category)).toList();
            page=Math.max(0,Math.min(page,(rows.size()-1)/36));
            for(int n=page*36;n<Math.min(rows.size(),(page+1)*36);n++){
                Entry e=rows.get(n);long count=count(p,e.id);int l=lvl(e,count);long goal=l==e.thresholds.size()?e.thresholds.getLast():e.thresholds.get(l);
                long miss=Math.max(0,goal-count);
                int bars=(int)Math.min(10,count*10d/goal);
                List<String> lore=new ArrayList<>(List.of(
                    "§7"+category+" · Nivel "+l+"/"+e.thresholds.size(),
                    "§a"+"▰".repeat(bars)+"§8"+"▱".repeat(10-bars),
                    l>=e.thresholds.size()?"§a¡Nivel máximo! ("+fmt(count)+")":"§f"+fmt(count)+" / "+fmt(goal)+" §7(faltan "+fmt(miss)+" para Nv "+(l+1)+")"
                ));
                lore.add(e.category.equals("bestiario")?"§b+"+l+"% daño y Defensa contra este mob":"§6Plata por nivel: 100 × nivel");
                if(p.hasPermission("astral.armadurasnuevas.ver")&&armorSources.containsKey(e.id))lore.add("§d"+armorSources.get(e.id));
                if(l<e.thresholds.size())lore.add("§7Sube solo "+howToRaise(e)+" (no se compra).");
                lore.add("§eAl máximo (Nv "+e.thresholds.size()+"): título «"+title(e)+"»");
                if(l==e.thresholds.size())lore.add("§aClic para equipar título");
                v.inventory.setItem(9+n%36,item(e.name,lore,null));v.actions.put(9+n%36,"titulo:"+e.id);
            }
            if(page>0){v.actions.put(45,"prev");v.inventory.setItem(45,item("§eAnterior",List.of(),null));}
            if((page+1)*36<rows.size()){v.actions.put(53,"next");v.inventory.setItem(53,item("§eSiguiente",List.of(),null));}
        }
        v.inventory.setItem(49,item("§eColecciones y Bestiario",List.of("§7Volver a las categorías","§7Las colecciones suben solas al jugar."),null));v.actions.put(49,"inicio");p.openInventory(v.inventory);
    }
    private String title(Entry e){return (e.category.equals("bestiario")?"Azote de ":"Coleccionista de ")+e.name;}
    private void equip(Player p,String id){
        Entry e=entries.get(id);if(e==null){p.sendMessage("§cNo se encontró esa colección.");return;}
        long count=count(p,e.id);int l=lvl(e,count);
        if(l<e.thresholds.size()){
            long goal=e.thresholds.get(l);long miss=Math.max(0,goal-count);
            p.sendMessage("§e"+e.name+" §7sube automático "+howToRaise(e)+". Te faltan §f"+fmt(miss)+" §7para Nivel "+(l+1)+" (llevás "+fmt(count)+"/"+fmt(goal)+"). El título se desbloquea al Nivel "+e.thresholds.size()+".");
            return;
        }
        if(!Bukkit.getPluginManager().isPluginEnabled("LuckPerms")){p.sendMessage("§7Falta LuckPerms para equipar el título.");return;}
        Bukkit.dispatchCommand(Bukkit.getConsoleSender(),"e2titulolimpiar "+p.getName());
        Bukkit.dispatchCommand(Bukkit.getConsoleSender(),"lp user "+p.getUniqueId()+" meta setprefix 100 \"&6«"+title(e)+"»\"");Bukkit.dispatchCommand(Bukkit.getConsoleSender(),"lp user "+p.getUniqueId()+" meta removeprefix 110");p.sendMessage("§aTítulo equipado: "+title(e));
    }
    @EventHandler(priority=EventPriority.HIGH,ignoreCancelled=true) public void titles(PlayerCommandPreprocessEvent e){
        Player p=e.getPlayer();if(!enabled(p))return;String[] a=e.getMessage().split(" ");String cmd=a[0].toLowerCase(Locale.ROOT);
        if(!Set.of("/titulos","/titulo","/trofeos").contains(cmd))return;
        if(a.length==2&&a[1].startsWith("e2_")){e.setCancelled(true);equip(p,a[1].substring(3));return;}
        if(a.length==1)for(Entry row:entries.values())if(level(p,row.id)==row.thresholds.size())p.sendMessage(Component.text("§6«"+title(row)+"» §a[Equipar]").clickEvent(ClickEvent.runCommand("/colecciones titulo "+row.id)));
    }
    @EventHandler public void click(InventoryClickEvent e){if(!(e.getView().getTopInventory().getHolder() instanceof View v))return;e.setCancelled(true);if(!(e.getWhoClicked() instanceof Player p)||!enabled(p))return;String a=v.actions.get(e.getRawSlot());if(a==null)return;
        Bukkit.getScheduler().runTask(this,()->{if(!enabled(p))return;if(a.startsWith("titulo:"))equip(p,a.substring(7));else open(p,a.equals("next")||a.equals("prev")?v.category:a,a.equals("next")?v.page+1:a.equals("prev")?v.page-1:0);});}
    @EventHandler public void drag(InventoryDragEvent e){if(e.getView().getTopInventory().getHolder() instanceof View)e.setCancelled(true);}
    @Override public void onDisable(){stopping=true;for(UUID id:states.keySet())save(id);access.forEach((id,a)->{Player p=Bukkit.getPlayer(id);if(p!=null)p.removeAttachment(a);});io.shutdown();try{if(!io.awaitTermination(30,TimeUnit.SECONDS))getLogger().severe("Guardados E2 aún pendientes al apagar");}catch(InterruptedException ex){Thread.currentThread().interrupt();}instance=null;}
}
