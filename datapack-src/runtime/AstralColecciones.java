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
    // 09/12 (dueno): los jefes no se MUESTRAN en el Bestiario (siguen registrados: Armaduras especiales los usa).
    private static final Set<String> JEFES_OCULTOS=Set.of("vanilla_wither","vanilla_ender_dragon","external_in_hovering_inferno","external_stellarity_empress_of_light",
        "mythic_astral_rey_colmena","mythic_astral_lobo_eclipse","mythic_astral_senor_brasas","mythic_astral_coloso_vacio",
        "mythic_astral_momia_ancestral","mythic_astral_yeti_ancestral","mythic_astral_golem_forja_ancestral",
        "mythic_astral_cangrejo_ancestral","mythic_astral_chaman_ancestral","mythic_astral_cav_jefe_amatista",
        "mythic_astral_cav_jefe_jade","mythic_astral_cav_jefe_rubi","mythic_astral_cav_jefe_zafiro","mythic_astral_cav_jefe_corazon",
        "mythic_astral_cumbre_yeti","mythic_astral_fosa_cangrejo","mythic_astral_mina_guardian","mythic_astral_nave_capitan",
        "mythic_astral_nave_timonel","mythic_astral_santuario_trainx","mythic_astral_tumba_momia","mythic_astral_vac_coloso");
    private static final Set<String> ICONO_ATLAS=Set.of("abejorro","arana","cangrejo","cara","chaman","espantapajaros","goblin","golem_forja","mapache","momia","pinguino","yeti");
    private static final Map<String,String> BUILTIN_ALIASES=Map.ofEntries(
        Map.entry("mythic_astral_santuario_add_arquero","vanilla_skeleton"),
        Map.entry("mythic_astral_santuario_add_guardian","vanilla_skeleton"),
        Map.entry("mythic_astral_santuario_add_nigromante","vanilla_skeleton"),
        Map.entry("mythic_astral_santuario_add_momia","vanilla_husk"),
        Map.entry("mythic_astral_santuario_add_rescoldo","vanilla_wither_skeleton"),
        Map.entry("mythic_astral_santuario_chaman_eco","mythic_astral_chaman_ancestral"),
        Map.entry("mythic_astral_santuario_coloso_musgoso_eco","mythic_astral_mina_guardian"),
        Map.entry("mythic_astral_santuario_golem_forja_eco","mythic_astral_golem_forja_ancestral"),
        Map.entry("mythic_astral_santuario_momia_eco","mythic_astral_momia_ancestral"),
        Map.entry("mythic_astral_santuario_yeti_eco","mythic_astral_yeti_ancestral"),
        Map.entry("mythic_astral_bosque_chaman","mythic_astral_chaman"),
        Map.entry("mythic_astral_bosque_planta","mythic_astral_planta_salvaje"),
        Map.entry("mythic_astral_forja_golem_forja","mythic_astral_golem_forja"),
        Map.entry("mythic_astral_nave_cria","vanilla_endermite"),
        Map.entry("mythic_astral_nave_ojo","vanilla_vex"),
        Map.entry("mythic_astral_cav_arana","mythic_astral_arana"),
        Map.entry("mythic_astral_cangrejo_mini","mythic_astral_cangrejo"),
        Map.entry("mythic_astral_chaman_mini","mythic_astral_chaman"),
        Map.entry("mythic_astral_golem_forja_mini","mythic_astral_golem_forja"),
        Map.entry("mythic_astral_momia_mini","mythic_astral_momia"),
        Map.entry("mythic_astral_yeti_mini","mythic_astral_yeti"),
        Map.entry("mythic_astral_abejorro_elite","mythic_astral_abejorro"),
        Map.entry("mythic_astral_arana_elite","mythic_astral_arana"),
        Map.entry("mythic_astral_cangrejo_elite","mythic_astral_cangrejo"),
        Map.entry("mythic_astral_cara_elite","mythic_astral_cara"),
        Map.entry("mythic_astral_espantapajaros_elite","mythic_astral_espantapajaros"));
    private static final Map<String,String> CLEAN_MYTHIC_NAMES=Map.ofEntries(
        Map.entry("mythic_astral_abejorro","Escarabajo Acorazado"),
        Map.entry("mythic_astral_arana","Araña Amatista"),
        Map.entry("mythic_astral_cangrejo","Cangrejo Ermitaño Gigante"),
        Map.entry("mythic_astral_cangrejo_ancestral","Cangrejo Ancestral"),
        Map.entry("mythic_astral_cara","Cara Voladora"),
        Map.entry("mythic_astral_cav_golem_amatista","Gólem de Amatista"),
        Map.entry("mythic_astral_cav_golem_jade","Gólem de Jade"),
        Map.entry("mythic_astral_cav_golem_onix","Gólem de Ónix"),
        Map.entry("mythic_astral_cav_golem_rubi","Gólem de Rubí"),
        Map.entry("mythic_astral_cav_golem_zafiro","Gólem de Zafiro"),
        Map.entry("mythic_astral_cav_jefe_amatista","Guardián de Amatista"),
        Map.entry("mythic_astral_cav_jefe_corazon","Corazón de Ónix"),
        Map.entry("mythic_astral_cav_jefe_jade","Guardián de Jade"),
        Map.entry("mythic_astral_cav_jefe_rubi","Guardián de la Forja"),
        Map.entry("mythic_astral_cav_jefe_zafiro","Guardián del Lago"),
        Map.entry("mythic_astral_chaman","Chamán del Pantano"),
        Map.entry("mythic_astral_chaman_ancestral","Gran Chamán Ancestral"),
        Map.entry("mythic_astral_creeper_nuclear","Creeper Nuclear"),
        Map.entry("mythic_astral_cumbre_yeti","Yeti de las Cumbres"),
        Map.entry("mythic_astral_espantapajaros","Espantapájaros Maldito"),
        Map.entry("mythic_astral_fosa_cangrejo","Cangrejo de la Fosa"),
        Map.entry("mythic_astral_goblin","Goblin"),
        Map.entry("mythic_astral_golem_bosque","Gólem del Bosque"),
        Map.entry("mythic_astral_golem_cristal","Gólem de Cristal"),
        Map.entry("mythic_astral_golem_forja","Gólem de la Forja"),
        Map.entry("mythic_astral_golem_forja_ancestral","Coloso de la Forja Ancestral"),
        Map.entry("mythic_astral_golem_hielo","Gólem de Hielo"),
        Map.entry("mythic_astral_mapache","Mapache Rabioso"),
        Map.entry("mythic_astral_mina_guardian","Coloso Musgoso"),
        Map.entry("mythic_astral_momia","Momia Ancestral"),
        Map.entry("mythic_astral_momia_ancestral","Faraón Ancestral"),
        Map.entry("mythic_astral_nave_capitan","Capitán del Vacío"),
        Map.entry("mythic_astral_nave_timonel","Timonel del Vacío"),
        Map.entry("mythic_astral_pinguino","Pingüino de Hielo"),
        Map.entry("mythic_astral_planta_salvaje","Planta Carnívora"),
        Map.entry("mythic_astral_santuario_trainx","Trainx"),
        Map.entry("mythic_astral_tumba_momia","Momia de la Tumba"),
        Map.entry("mythic_astral_vac_acechador","Acechador Estelar"),
        Map.entry("mythic_astral_vac_coloso","Coloso Estelar"),
        Map.entry("mythic_astral_vac_golem","Gólem de Meteorito"),
        Map.entry("mythic_astral_vac_ojo","Ojo del Vacío"),
        Map.entry("mythic_astral_yeti","Yeti de las Cumbres"),
        Map.entry("mythic_astral_yeti_ancestral","Yeti Ancestral"));
    private static final Map<String,String> EXTERNAL_NAMES=Map.of(
        "in.hovering_inferno","Inferno Flotante",
        "stellarity.empress_of_light","Emperatriz de la Luz",
        "stellarity.shulking.body","Rey Shulker");
    private final Map<String,String> aliases=new HashMap<>();
    public String canonicalBestiaryId(String id){
        if(id==null||id.isEmpty())return "";
        String mapped=aliases.get(id);
        if(mapped!=null)return mapped;
        mapped=BUILTIN_ALIASES.get(id);
        if(mapped!=null)return mapped;
        if(id.startsWith("mythic_astral_esq_"))return "vanilla_skeleton";
        for(String base:List.of("mythic_astral_golem_bosque","mythic_astral_golem_cristal","mythic_astral_golem_hielo")){
            if(id.startsWith(base+"_"))return base;
        }
        return id;
    }
    @Override public void onEnable(){
        instance=this;saveDefaultConfig();publico=getConfig().getBoolean("publico",false);
        players=getDataFolder().toPath().resolve("players");
        try{Files.createDirectories(players);}catch(IOException ex){throw new IllegalStateException(ex);}
        aliases.clear();aliases.putAll(BUILTIN_ALIASES);
        var alSec=getConfig().getConfigurationSection("bestiary_aliases");
        if(alSec!=null)for(String k:alSec.getKeys(false))aliases.put(k,alSec.getString(k,k));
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
        if(section!=null)for(String id:section.getKeys(false)){
            if(EXCLUDED_MYTHIC.contains(id))continue;
            String canon=canonicalBestiaryId(id);
            if(!canon.equals(id)){aliases.put(id,canon);continue;}
            String cleanName=CLEAN_MYTHIC_NAMES.getOrDefault(id,section.getString(id+".name",id));
            register(new Entry(id,cleanName,"bestiario","CUSTOM",List.of(),getConfig().getIntegerList("best_thresholds")));
        }
        for(String id:List.of("in.hovering_inferno","stellarity.empress_of_light","stellarity.shulking.body"))
            register(new Entry("external_"+id.replace('.','_'),EXTERNAL_NAMES.getOrDefault(id,id.replace('.',' ')),"bestiario","CUSTOM",List.of(),getConfig().getIntegerList("best_thresholds")));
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
                // Migrar variantes de mazmorra/oleada/add guardadas hacia su mob base sin perder bajas.
                boolean migrated=false;
                for(String k:new ArrayList<>(s.counts.keySet())){
                    String canon=canonicalBestiaryId(k);
                    if(!canon.equals(k)&&entries.containsKey(canon)){
                        long moved=s.counts.remove(k);
                        if(moved>0){
                            long prev=s.counts.getOrDefault(canon,0L);
                            s.counts.put(canon,prev>Long.MAX_VALUE-moved?Long.MAX_VALUE:prev+moved);
                        }
                        migrated=true;
                    }
                }
                for(Entry e:entries.values())s.levels.put(e.id,lvl(e,s.counts.getOrDefault(e.id,0L)));
                states.put(id,s);if(allowed(p))seed(p);if(migrated)save(id);permission(p);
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
                if(mob.isPresent()){
                    String canon=canonicalBestiaryId("mythic_"+mob.get().getType().getInternalName());
                    return entries.containsKey(canon)?canon:"";
                }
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
    private static final String R_TITLE = "\uf700\uf710\uf718\uf702\uf711\uf719\uf712\uf71a\uf702\uf713\uf71b\uf714\uf71c\uf702\uf715\uf71d\uf701";
    private ItemStack itemMat(Material mat,String name,List<String> lore,String model){
        var i=new ItemStack(mat);var m=i.getItemMeta();
        var ser=net.kyori.adventure.text.serializer.legacy.LegacyComponentSerializer.legacySection();
        m.displayName(ser.deserialize(name).decoration(net.kyori.adventure.text.format.TextDecoration.ITALIC,false));
        m.lore(lore.stream().map(s->ser.deserialize(s).decoration(net.kyori.adventure.text.format.TextDecoration.ITALIC,false)).toList());
        if(model!=null)m.setItemModel(NamespacedKey.fromString(model));i.setItemMeta(m);return i;
    }
    private ItemStack item(String name,List<String> lore,String model){return itemMat(Material.PAPER,name,lore,model);}
    private static final Set<String> MODELO_FALTA=Set.of("astral_fragmento_estelar","astral_nucleo_meteorito");
    private String iconModel(Entry e){
        if(e.id.startsWith("astral_")&&!MODELO_FALTA.contains(e.id))return "astral:"+e.id.substring(7);
        if(e.id.startsWith("mythic_astral_")&&ICONO_ATLAS.contains(e.id.substring(14)))return "astral:atlas_ui/mob_"+e.id.substring(7);
        return null;
    }
    private Material entryMaterial(Entry e){
        if(!e.materials.isEmpty())return e.materials.iterator().next();
        if(e.category.equals("bestiario")){
            String id=e.id;
            if(id.startsWith("vanilla_")){
                Material egg=Material.matchMaterial(id.substring(8).toUpperCase(Locale.ROOT)+"_SPAWN_EGG");
                if(egg!=null)return egg;
            }
            if(id.contains("golem")||id.contains("coloso"))return Material.IRON_GOLEM_SPAWN_EGG;
            if(id.contains("creeper"))return Material.CREEPER_HEAD;
            if(id.contains("planta"))return Material.BIG_DRIPLEAF;
            if(id.contains("vac_ojo"))return Material.ENDER_EYE;
            if(id.contains("acechador"))return Material.ENDERMAN_SPAWN_EGG;
            return Material.ZOMBIE_HEAD;
        }
        return switch(e.category){
            case "mineria" -> Material.DIAMOND_ORE;
            case "bosque" -> Material.OAK_LOG;
            case "pesca" -> Material.COD;
            case "cultivos" -> Material.WHEAT;
            default -> Material.BONE;
        };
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
        String fontKey=category.equals("bestiario")?"r_bestiario":"r_colecciones";
        v.inventory=Bukkit.createInventory(v,54,Component.text(R_TITLE,net.kyori.adventure.text.format.NamedTextColor.WHITE).font(Key.key("astral",fontKey)));
        if(category.equals("inicio")){
            Object[][] cards={
                {"mineria",10,Material.DIAMOND_ORE,"§b§lMinas","§7Minerales y piedras de tus minas"},
                {"bosque",12,Material.OAK_LOG,"§a§lBosque","§7Maderas y tala del Bosque Astral"},
                {"cultivos",14,Material.WHEAT,"§e§lCultivos","§7Trigo, zanahorias y semillas"},
                {"pesca",16,Material.COD,"§3§lPesca","§7Capturas y tesoros del mar"},
                {"caceria",30,Material.BONE,"§c§lCacería","§7Botín de criaturas y jefes"},
                {"bestiario",32,Material.PAPER,"§6§lBestiario","§7Registro de criaturas hostiles (+15%)"}
            };
            for(Object[] c:cards){
                String cat=(String)c[0];int slot=(int)c[1];Material mat=(Material)c[2];
                List<Entry> list=entries.values().stream().filter(e->e.category.equals(cat)&&!JEFES_OCULTOS.contains(e.id)).toList();
                long done=list.stream().filter(e->lvl(e,count(p,e.id))>0).count();
                int bars=list.isEmpty()?0:(int)Math.min(10,done*10/list.size());
                String mod=cat.equals("bestiario")?"astral:ui_r/bestiario":null;
                v.inventory.setItem(slot,itemMat(mat,(String)c[3],List.of((String)c[4],"§a"+"▰".repeat(bars)+"§8"+"▱".repeat(10-bars),"§fDescubiertas: §e"+done+"/"+list.size(),"","§e» Clic para abrir"),mod));
                v.actions.put(slot,cat);
            }
            v.inventory.setItem(4,itemMat(Material.PAPER,"§e§l¿Para qué sirve coleccionar?",List.of(
                "§7Todo suma solo mientras jugás: minar, talar,","§7cosechar, pescar y juntar botín de mobs.","",
                "§a✔ §fAccesorios: §7muchos piden colección Nv 3, 6 o 10.",
                "§a✔ §fCocina: §7recetas nuevas se abren con colección.",
                "§a✔ §fArmaduras especiales: §7piezas que piden colección.",
                "§a✔ §fÁrbol Minero: §7tus minerales dan puntos.",
                "§a✔ §fBestiario: §7+1% daño y Defensa por nivel contra ese mob.",
                "§a✔ §fPlata §7cada vez que subís de nivel.",
                "§a✔ §fTítulo §7«Coleccionista de...» al nivel máximo."),"astral:ui_r/que_es"));
            v.inventory.setItem(45,item("§e§lVolver",List.of("§7Volver al Menú Astral"),"astral:ui_r/volver"));v.actions.put(45,"menu");
            v.inventory.setItem(49,item("§6§lBestiario",List.of("§7Ver registro de mobs hostiles."), "astral:ui_r/bestiario"));v.actions.put(49,"bestiario");
            v.inventory.setItem(53,item("§c§lCerrar",List.of(),"astral:ui_r/cerrar"));v.actions.put(53,"cerrar");
        }else{
            List<Entry> rows=entries.values().stream().filter(e->e.category.equals(category)&&!JEFES_OCULTOS.contains(e.id)).toList();
            boolean isBest=category.equals("bestiario");
            int perPage=isBest?21:27;
            int totalPages=Math.max(1,(rows.size()+perPage-1)/perPage);
            page=Math.max(0,Math.min(page,totalPages-1));
            for(int i=0;i<perPage&&page*perPage+i<rows.size();i++){
                Entry e=rows.get(page*perPage+i);long count=count(p,e.id);int l=lvl(e,count);long goal=l==e.thresholds.size()?e.thresholds.getLast():e.thresholds.get(l);
                long miss=Math.max(0,goal-count);
                int bars=(int)Math.min(10,count*10d/Math.max(1,goal));
                List<String> lore=new ArrayList<>(List.of(
                    "§7"+category+" · Nivel "+l+"/"+e.thresholds.size(),
                    "§a"+"▰".repeat(bars)+"§8"+"▱".repeat(10-bars),
                    l>=e.thresholds.size()?"§a¡Nivel máximo! ("+fmt(count)+")":"§f"+fmt(count)+" / "+fmt(goal)+" §7(faltan "+fmt(miss)+" para Nv "+(l+1)+")"
                ));
                lore.add(isBest?"§b+"+l+"% daño y Defensa contra este mob":"§6Plata por nivel: 100 × nivel");
                if(p.hasPermission("astral.armadurasnuevas.ver")&&armorSources.containsKey(e.id))lore.add("§d"+armorSources.get(e.id));
                if(l<e.thresholds.size())lore.add("§7Sube solo "+howToRaise(e)+" (no se compra).");
                lore.add("§eAl máximo (Nv "+e.thresholds.size()+"): título «"+title(e)+"»");
                if(l==e.thresholds.size())lore.add("§a» Clic para equipar título");
                int slot=isBest?(10+(i/7)*9+(i%7)):(9+i);
                v.inventory.setItem(slot,itemMat(entryMaterial(e),"§e§l"+e.name+" §7(Nv "+l+")",lore,iconModel(e)));
                v.actions.put(slot,"titulo:"+e.id);
            }
            v.inventory.setItem(45,item("§e§lVolver",List.of("§7Volver a Colecciones"),"astral:ui_r/volver"));v.actions.put(45,"inicio");
            if(page>0){v.actions.put(48,"prev");v.inventory.setItem(48,item("§b§lAnterior",List.of("§7Página "+page+"/"+totalPages),"astral:ui_r/anterior"));}
            v.inventory.setItem(49,itemMat(Material.BOOK,"§f§lPágina "+(page+1)+"/"+totalPages,List.of("§7Las colecciones suben solas al jugar."),null));
            if(page+1<totalPages){v.actions.put(50,"next");v.inventory.setItem(50,item("§b§lSiguiente",List.of("§7Página "+(page+2)+"/"+totalPages),"astral:ui_r/siguiente"));}
            v.inventory.setItem(53,item("§c§lCerrar",List.of(),"astral:ui_r/cerrar"));v.actions.put(53,"cerrar");
        }
        p.openInventory(v.inventory);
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
        Bukkit.getScheduler().runTask(this,()->{if(!enabled(p))return;if(a.equals("cerrar")){p.closeInventory();return;}if(a.equals("menu")){p.closeInventory();p.performCommand("menu");return;}if(a.startsWith("titulo:"))equip(p,a.substring(7));else open(p,a.equals("next")||a.equals("prev")?v.category:a,a.equals("next")?v.page+1:a.equals("prev")?v.page-1:0);});}
    @EventHandler public void drag(InventoryDragEvent e){if(e.getView().getTopInventory().getHolder() instanceof View)e.setCancelled(true);}
    @Override public void onDisable(){stopping=true;for(UUID id:states.keySet())save(id);access.forEach((id,a)->{Player p=Bukkit.getPlayer(id);if(p!=null)p.removeAttachment(a);});io.shutdown();try{if(!io.awaitTermination(30,TimeUnit.SECONDS))getLogger().severe("Guardados E2 aún pendientes al apagar");}catch(InterruptedException ex){Thread.currentThread().interrupt();}instance=null;}
}
