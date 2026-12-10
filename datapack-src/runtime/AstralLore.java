package astral;

import java.io.*;
import java.nio.file.*;
import java.util.*;
import org.bukkit.*;
import org.bukkit.block.Block;
import org.bukkit.command.*;
import org.bukkit.configuration.file.YamlConfiguration;
import org.bukkit.entity.*;
import org.bukkit.event.*;
import org.bukkit.event.block.*;
import org.bukkit.event.entity.*;
import org.bukkit.event.inventory.*;
import org.bukkit.event.player.*;
import org.bukkit.inventory.*;
import org.bukkit.inventory.meta.BookMeta;
import org.bukkit.persistence.PersistentDataType;
import org.bukkit.plugin.java.JavaPlugin;
import net.kyori.adventure.text.Component;
import net.kyori.adventure.key.Key;

/** E10. Interacciones indexadas por bloque, sin recorridas por tick ni escrituras de mundo. */
public final class AstralLore extends JavaPlugin implements Listener, CommandExecutor {
    AstralPuzzleDisplay displays;
    AstralExpansionCombat combat;
    YamlConfiguration state;
    boolean healthy=true,publico;
    final Map<String,Point> points=new HashMap<>();
    final Map<UUID,org.bukkit.permissions.PermissionAttachment> access=new HashMap<>();
    final Map<UUID,UUID> bosses=new HashMap<>();
    final Map<UUID,Long> clicks=new HashMap<>();
    final Map<UUID,Long> discoveries=new HashMap<>();
    record Point(String kind,String id,String part) {}
    static final class View implements InventoryHolder {
        final int page; View(int p){page=p;} public Inventory getInventory(){return null;}
    }
    static final class DecisionView implements InventoryHolder {
        final int step; DecisionView(int s){step=s;} public Inventory getInventory(){return null;}
    }
    NamespacedKey bossKey(){return new NamespacedKey(this,"guardian");}
    String path(Player p){return "players."+p.getUniqueId()+".";}
    int quest(Player p){return state.getInt(path(p)+"quest");}
    List<Integer> pages(Player p){return state.getIntegerList(path(p)+"pages");}
    static final List<String> RUIN_ORDER=List.of("cripta","jardin_eco","observatorio","santuario_brasas","pozo_mareas","umbral_vacio");
    /** Zonas reveladas: la primera gratis y una mas cada 5 paginas juntadas. */
    int zonesUnlocked(Player p){return Math.min(6,1+pages(p).size()/5);}
    boolean zoneKnown(Player p,String id){int i=RUIN_ORDER.indexOf(id);return i<0||i<zonesUnlocked(p);}
    String zone(String id){Location l=location("placements."+id);if(l==null)return "";return "Survival, cerca de X "+Math.round(l.getX()/50.0)*50+" · Z "+Math.round(l.getZ()/50.0)*50;}
    final Map<UUID,Long> hintShown=new HashMap<>();
    Set<String> found(Player p){return new HashSet<>(state.getStringList(path(p)+"ruins"));}
    public boolean enabled(Player p){return healthy&&(publico||getConfig().getStringList("owners").contains(p.getUniqueId().toString())||p.getName().equalsIgnoreCase("ByTrainx"));}
    public boolean isPublic(){return publico;}
    public int pageCount(Player p){return enabled(p)?pages(p).size():0;}
    /** E13 consulta progreso validado en memoria; no vuelve a leer playerdata ni archivos. */
    public Set<String> solvedRuins(Player p){
        if(!enabled(p))return Set.of();Set<String> result=new HashSet<>();
        for(String id:getConfig().getConfigurationSection("ruins").getKeys(false))if(solved(p,id))result.add(id);
        return Set.copyOf(result);
    }
    void message(Player p,String s){p.sendMessage(Component.text(s));}
    public void onEnable(){
        combat=new AstralExpansionCombat(this);
        displays=new AstralPuzzleDisplay(this);saveDefaultConfig();publico=getConfig().getBoolean("publico",false);
        try{state=new YamlConfiguration();File f=new File(getDataFolder(),"data.yml");if(f.exists())state.load(f);validateState();}
        catch(Exception e){healthy=false;state=new YamlConfiguration();getLogger().severe("Datos ilegibles; E10 bloqueado, conservar data.yml: "+e);}
        getCommand("lore").setExecutor(this);Bukkit.getPluginManager().registerEvents(this,this);index();
        Bukkit.getOnlinePlayers().forEach(this::attach);
    }
    void validateState(){
        if(state.contains("players")&&!state.isConfigurationSection("players"))throw new IllegalArgumentException("players no es una sección");
        var all=state.getConfigurationSection("players");if(all==null)return;
        for(String id:all.getKeys(false)){UUID.fromString(id);String root="players."+id+".";
            if(state.contains(root+"pages")){var raw=state.getList(root+"pages");if(raw==null||raw.stream().anyMatch(n->!(n instanceof Integer i)||i<1||i>40)||new HashSet<>(raw).size()!=raw.size())throw new IllegalArgumentException("Páginas inválidas: "+id);}
            if(state.getInt(root+"quest")<0||state.getInt(root+"quest")>6)throw new IllegalArgumentException("Misión inválida: "+id);
            if(state.getStringList(root+"ruins").stream().anyMatch(r->!getConfig().contains("ruins."+r)))throw new IllegalArgumentException("Ruina desconocida: "+id);
        }
    }
    void attach(Player p){var a=access.computeIfAbsent(p.getUniqueId(),u->p.addAttachment(this));a.setPermission("astral.lore.ver",enabled(p));}
    boolean save(){
        if(!healthy)return false;
        try{Path dir=getDataFolder().toPath();Files.createDirectories(dir);Path tmp=dir.resolve("data.tmp"),dest=dir.resolve("data.yml");Files.writeString(tmp,state.saveToString());
            try{Files.move(tmp,dest,StandardCopyOption.ATOMIC_MOVE,StandardCopyOption.REPLACE_EXISTING);}
            catch(AtomicMoveNotSupportedException|AccessDeniedException e){try{Files.move(tmp,dest,StandardCopyOption.REPLACE_EXISTING);}catch(AccessDeniedException e2){Files.copy(tmp,dest,StandardCopyOption.REPLACE_EXISTING);Files.deleteIfExists(tmp);}}return true;
        }catch(IOException e){healthy=false;Bukkit.getOnlinePlayers().forEach(this::attach);getLogger().severe("No se pudo guardar E10; bloqueado: "+e);return false;}
    }
    public void onDisable(){if(displays!=null)displays.close();if(combat!=null)combat.close();if(healthy)save();for(var u:new ArrayList<>(bosses.keySet()))clearBoss(u);for(var e:access.entrySet()){Player p=Bukkit.getPlayer(e.getKey());if(p!=null)p.removeAttachment(e.getValue());}}
    String key(Location l){return l.getWorld().getName()+":"+l.getBlockX()+":"+l.getBlockY()+":"+l.getBlockZ();}
    // 09/12 (dueno): pistas de paginas con el lugar concreto (mundo/mazmorra y zona aproximada).
    static final Map<String,String> MUNDO=Map.ofEntries(Map.entry("lobby","Lobby (Refugio)"),Map.entry("world","Survival"),Map.entry("fosa","Mazmorra Fosa del Crustáceo"),
        Map.entry("bosque","Mazmorra del Bosque"),Map.entry("tumba","Mazmorra de la Tumba"),Map.entry("mina","Mazmorra Minas Olvidadas"),Map.entry("cumbre_hielo","Mazmorra Cumbre Helada"),
        Map.entry("forja_volcano","Mazmorra Forja del Volcán"),Map.entry("world_nether","Nether del Survival"),Map.entry("world_minecraft_santuario_azeroth","Santuario"),Map.entry("world_the_end","End del Survival"));
    String lugarPagina(int n){Location l=location("markers."+n);String w=getConfig().getString("markers."+n+".world","");
        String nombre=MUNDO.getOrDefault(w,w);int x=getConfig().getInt("markers."+n+".x"),z=getConfig().getInt("markers."+n+".z");
        if(w.equals("world")){String cerca="";for(String id:RUIN_ORDER){Location r=location("placements."+id);if(r!=null&&l!=null&&r.getWorld().equals(l.getWorld())&&r.distanceSquared(l)<40*40)cerca=" (junto a una ruina)";}
            return nombre+", cerca de X "+Math.round(x/50.0)*50+" · Z "+Math.round(z/50.0)*50+cerca;}
        if(w.equals("lobby"))return nombre+": cerca de un NPC del lobby";
        if(w.startsWith("world_"))return nombre+", cerca de X "+Math.round(x/25.0)*25+" · Z "+Math.round(z/25.0)*25;
        return nombre+", adentro de la mazmorra";}
    Location location(String root){String w=getConfig().getString(root+".world");World world=w==null?null:Bukkit.getWorld(w);return world==null?null:new Location(world,getConfig().getInt(root+".x"),getConfig().getInt(root+".y"),getConfig().getInt(root+".z"));}
    void position(String root,Location l){getConfig().set(root+".world",l.getWorld().getName());getConfig().set(root+".x",l.getBlockX());getConfig().set(root+".y",l.getBlockY());getConfig().set(root+".z",l.getBlockZ());saveConfig();index();}
    void addPoint(Location l,Point p){if(points.putIfAbsent(key(l),p)!=null)throw new IllegalArgumentException("Marcadores E10 superpuestos en "+key(l));}
    void index(){
        points.clear();try{
            for(int n=1;n<=40;n++){Location l=location("markers."+n);if(l!=null){addPoint(l,new Point("page",""+n,""));
                for(String alias:getConfig().getStringList("copies."+l.getWorld().getName())){World w=Bukkit.getWorld(alias);if(w!=null)addPoint(new Location(w,l.getX(),l.getY(),l.getZ()),new Point("page",""+n,""));}}}
            var ruins=getConfig().getConfigurationSection("ruins");if(ruins!=null)for(String id:ruins.getKeys(false)){
                Location origin=location("placements."+id);if(origin==null)continue;
                var parts=ruins.getConfigurationSection(id+".parts");for(String part:parts.getKeys(false)){
                    List<Integer> xyz=parts.getIntegerList(part+".pos");Location l=origin.clone().add(xyz.get(0),xyz.get(1),xyz.get(2));addPoint(l,new Point("ruin",id,part));
                    if(parts.contains(part+".cluster")){List<Integer> c=parts.getIntegerList(part+".cluster");addPoint(origin.clone().add(c.get(0),c.get(1),c.get(2)),new Point("ruin",id,part));}
                }
            }
        }catch(Exception e){healthy=false;getLogger().severe("Configuración E10 inválida; bloqueado: "+e);}
    }
    public boolean collect(Player p,int n){
        if(!enabled(p)||n<1||n>40)return false;List<Integer> all=pages(p);if(all.contains(n))return false;
        all.add(n);Collections.sort(all);state.set(path(p)+"pages",all);if(!save())return false;
        message(p,"Página "+n+": "+getConfig().getString("pages."+n+".titulo")+" · "+all.size()+"/40");
        if(all.size()%5==0&&all.size()/5<6){String id=RUIN_ORDER.get(all.size()/5);if(!found(p).contains(id))message(p,"§bEl Atlas revela una ruina nueva: §f"+getConfig().getString("ruins."+id+".name",id)+" §7("+zone(id)+"). /lore atlas");}
        return true;
    }
    void discover(Player p,String id){
        Set<String> all=found(p);if(!all.add(id))return;state.set(path(p)+"ruins",new ArrayList<>(all));if(!save())return;
        String title=all.size()==6?"Cartógrafo Astral":"Explorador";
        p.showTitle(net.kyori.adventure.title.Title.title(Component.empty(),text("§6✦ "+title+" §7· §f"+getConfig().getString("ruins."+id+".name")),net.kyori.adventure.title.Title.Times.times(java.time.Duration.ofMillis(150),java.time.Duration.ofMillis(1500),java.time.Duration.ofMillis(250))));
        message(p,"Atlas: "+all.size()+"/6 ruinas descubiertas. /lore atlas");
        if(!solved(p,id))message(p,"§eAcertijo: §f"+getConfig().getString("ruins."+id+".hint","")+" §7Resolvelo para abrir el cofre del sello.");
    }
    boolean solved(Player p,String id){return state.getBoolean(path(p)+"puzzles."+id+".solved");}
    void puzzle(Player p,String id,String part){
        if(!enabled(p))return;discover(p,id);String root=path(p)+"puzzles."+id;
        if(part.equals("entrada")){message(p,getConfig().getString("ruins."+id+".hint"));return;}
        if(part.equals("cofre")){
            if(!solved(p,id)){message(p,"El sello sigue cerrado. "+getConfig().getString("ruins."+id+".hint"));return;}
            reward(p,"ruina:"+id,"cronista_1");return;
        }
        if(solved(p,id)){displayPuzzle(p,id,part,true);message(p,"Ya resolviste este acertijo. Buscá el cofre.");return;}
        var cfg=getConfig().getConfigurationSection("ruins."+id+".parts."+part);String role=cfg.getString("rol","");boolean done=false;
        if(role.equals("tablilla_runica")||role.equals("campana_eco")){
            int expected=state.getInt(root+".order")+1;int order=cfg.getInt(role.equals("tablilla_runica")?"orden":"orden_melodia");
            int next=order==expected?expected:0;state.set(root+".order",next);done=next==(id.equals("jardin_eco")?4:3);
            message(p,next==0?"La secuencia se apagó. Escuchá otra vez.":"El eco responde: "+next);
            p.playSound(p.getLocation(),Sound.BLOCK_NOTE_BLOCK_BELL,0.7f,0.6f+0.2f*order);
        }else if(Set.of("pedestal_estelar","palanca_compuerta","brasero_fuego","cristal_rotable").contains(role)){
            int mod=role.equals("pedestal_estelar")||role.equals("cristal_rotable")?4:2;
            int v=(state.getInt(root+".values."+part)+1)%mod;state.set(root+".values."+part,v);
            message(p,part+": "+(role.equals("cristal_rotable")?List.of("norte","este","sur","oeste").get(v):v));
            done=true;var parts=getConfig().getConfigurationSection("ruins."+id+".parts");
            for(String k:parts.getKeys(false)){String r=parts.getString(k+".rol");if(!r.equals(role))continue;
                int target=role.equals("pedestal_estelar")?parts.getInt(k+".estado_objetivo"):role.equals("cristal_rotable")?List.of("north","east","south","west").indexOf(parts.getString(k+".direccion_objetivo")):1;
                if(state.getInt(root+".values."+k)!=target)done=false;
            }
        }else return;
        displayPuzzle(p,id,part,true);
        if(done)state.set(root+".solved",true);if(save()&&done)message(p,"El sello cedió. El cofre te está esperando.");
    }
    void displayPuzzle(Player p,String id,String part,boolean animate){
        String root=path(p)+"puzzles."+id;var cfg=getConfig().getConfigurationSection("ruins."+id+".parts."+part);if(cfg==null)return;String role=cfg.getString("rol","");
        Location origin=location("placements."+id);if(origin!=null){var xyz=cfg.getIntegerList("pos");if(xyz.size()==3){Location at=origin.add(xyz.get(0),xyz.get(1),xyz.get(2));int value=state.getInt(root+".values."+part);
            switch(role){
                case "pedestal_estelar","cristal_rotable"->displays.show(p,at,role.equals("pedestal_estelar")?"acertijo_pedestal":"acertijo_cristal",value*(float)Math.PI/2,0,1);
                case "palanca_compuerta"->displays.show(p,at,"acertijo_compuerta",0,value*.88f,1);
                case "brasero_fuego"->{displays.show(p,at,value==1?"acertijo_brasa_encendida":"acertijo_brasa",0,0,value==1&&animate?1.15f:1);if(animate)Bukkit.getScheduler().runTaskLater(this,()->{if(p.isOnline()&&enabled(p)&&p.getWorld()==at.getWorld())displays.show(p,at,state.getInt(root+".values."+part)==1?"acertijo_brasa_encendida":"acertijo_brasa",0,0,1);},10);}
                case "campana_eco"->{if(animate)displays.bell(p,at);else displays.show(p,at,"acertijo_campana",0,0,1);}
                default->{}
            }
        }}
    }
    boolean reward(Player p,String milestone,String item){
        if(!enabled(p))return false;var plugin=Bukkit.getPluginManager().getPlugin("AstralAccesorios");
        try{boolean ok=plugin!=null&&plugin.isEnabled()&&(boolean)plugin.getClass().getMethod("reward",Player.class,String.class,String.class).invoke(plugin,p,"lore:"+milestone,item);
            message(p,ok?"El Cronista te entrega una reliquia.":"Premio ya cobrado, Bolsa deshabilitada o inventario lleno. Podés volver a comprobarlo.");return ok;
        }catch(ReflectiveOperationException e){getLogger().warning("API E7 no disponible: "+e);message(p,"La Bolsa de Accesorios no está disponible. Conservás tu progreso.");return false;}
    }
    private static final String R_TITLE="\uf700\uf710\uf718\uf702\uf711\uf719\uf712\uf71a\uf702\uf713\uf71b\uf714\uf71c\uf702\uf715\uf71d\uf701";
    static final class AtlasView implements InventoryHolder{public Inventory getInventory(){return null;}}
    static final class MissionView implements InventoryHolder{public Inventory getInventory(){return null;}}
    ItemStack uiBtn(String name,List<String> lines,String fullModel){var i=new ItemStack(Material.PAPER);var m=i.getItemMeta();m.displayName(text(name).decoration(net.kyori.adventure.text.format.TextDecoration.ITALIC,false));m.lore(lines.stream().map(s->text(s).decoration(net.kyori.adventure.text.format.TextDecoration.ITALIC,false)).toList());m.setItemModel(NamespacedKey.fromString(fullModel));i.setItemMeta(m);return i;}
    Component text(String s){return net.kyori.adventure.text.serializer.legacy.LegacyComponentSerializer.legacySection().deserialize(s);}
    ItemStack icon(String name,List<String> lines,String model){return uiBtn(name,lines,"astral:items_expansion/"+model);}
    static final int[] PAGE_SLOTS={14,15,16,23,24,25,32,33,34};
    void open(Player p,int page){
        if(!enabled(p))return;page=Math.max(0,Math.min(4,page));
        Inventory inv=Bukkit.createInventory(new View(page),54,Component.text(R_TITLE,net.kyori.adventure.text.format.NamedTextColor.WHITE).font(Key.key("astral","r_libro_cronista")));
        List<Integer> got=pages(p);
        for(int i=0;i<9;i++){int n=page*9+i+1;if(n>40)break;boolean has=got.contains(n);
            inv.setItem(PAGE_SLOTS[i],icon((has?"§6":"§7")+n+" · "+(has?getConfig().getString("pages."+n+".titulo"):"???"),has?List.of("§7"+getConfig().getString("pages."+n+".texto"),"§e» Clic para leer"):List.of("§7Pista: §f"+getConfig().getString("pages."+n+".pista"),"§6Dónde: §f"+lugarPagina(n),"§8Es un atril: clic derecho para guardarla."),"pagina_cronista"));}
        inv.setItem(5,icon("§e§lPáginas "+got.size()+"/40",List.of("§7Hoja "+(page+1)+"/5 · clic en una página para leerla."),"libro_cronista"));
        inv.setItem(6,icon("§b§lAtlas de Ruinas",List.of("§7Sellos resueltos: §f"+solvedRuins(p).size()+"/6 §8· §7descubiertas "+found(p).size()+"/6","§e» Clic para abrir el mapa"),"menu/lore_atlas"));
        inv.setItem(7,icon("§d§lMisión del Cronista",List.of("§7Cadena de historia, decisiones y Eco.","§e» Clic para abrir"),"libro_cronista"));
        inv.setItem(8,icon("§6§lPremio 40 páginas",List.of("§7Reliquia legendaria del Cronista","§e» Clic para reclamar"),"menu/lore_hito"));
        for(int i=0;i<3;i++)inv.setItem(41+i,icon("§6§lPremio "+((i+1)*10)+" páginas",List.of("§7Clic para reclamar en tu Bolsa de Accesorios."),"menu/lore_hito"));
        inv.setItem(45,uiBtn("§b§lAnterior",List.of("§7Página anterior del Libro"),"astral:ui_r/anterior"));
        inv.setItem(46,uiBtn("§b§lSiguiente",List.of("§7Siguiente página del Libro"),"astral:ui_r/siguiente"));
        inv.setItem(48,uiBtn("§e§lVolver",List.of("§7Volver al Menú Astral"),"astral:ui_r/volver"));
        inv.setItem(49,uiBtn("§b§lAtlas de Ruinas",List.of("§7Sellos resueltos: §f"+solvedRuins(p).size()+"/6 §8· §7descubiertas "+found(p).size()+"/6","§e» Clic para abrir"),"astral:ui_r/atlas"));
        inv.setItem(50,uiBtn("§e§lHistoria y Diarias (Clásico)",List.of("§7Abre las misiones de Historia (Cap. 1–9)","§7y las Diarias de siempre del Cronista.","§e» Clic para cambiar"),"astral:ui_r/mision"));
        inv.setItem(53,icon("§c§lCerrar",List.of(),"menu/lore_cerrar"));p.openInventory(inv);
    }
    void openAtlas(Player p){
        if(!enabled(p))return;
        Inventory inv=Bukkit.createInventory(new AtlasView(),54,Component.text(R_TITLE,net.kyori.adventure.text.format.NamedTextColor.WHITE).font(Key.key("astral","r_atlas_ruinas")));
        Map<String,Integer> pos=Map.of("cripta",11,"jardin_eco",13,"observatorio",15,"pozo_mareas",29,"santuario_brasas",31,"umbral_vacio",33);
        Set<String> fnd=found(p);
        for(String id:getConfig().getConfigurationSection("ruins").getKeys(false)){
            int slot=pos.getOrDefault(id,22);
            boolean has=fnd.contains(id),ok=solved(p,id);
            String nm=getConfig().getString("ruins."+id+".name",id);
            String hint=getConfig().getString("ruins."+id+".hint","");
            List<String> ls=new ArrayList<>();
            ls.add(ok?"§a✔ Sello resuelto":has?"§eDescubierta · sello SIN resolver":"§7Sin descubrir");
            if(!has){if(zoneKnown(p,id))ls.add("§bZona: §f"+zone(id));else ls.add("§8Zona oculta: juntá "+(RUIN_ORDER.indexOf(id)*5)+" páginas del Cronista");}
            ls.add("§7Acertijo: §f"+hint);
            if(!ok)ls.add("§7La Brújula Astral apunta a la ruina más cercana.");
            inv.setItem(slot,uiBtn((ok?"§a§l":has?"§e§l":"§7§l")+nm,ls,ok?"astral:ui_r/confirmar":has?"astral:ui_r/atlas":"astral:ui_r/candado"));
        }
        inv.setItem(45,uiBtn("§e§lVolver",List.of("§7Volver al Libro del Cronista"),"astral:ui_r/volver"));
        inv.setItem(53,uiBtn("§c§lCerrar",List.of(),"astral:ui_r/cerrar"));
        p.openInventory(inv);
    }
    static String fmt(long n){return String.format(Locale.GERMAN,"%,d",n);}
    static final long[] MISSION_SILVER={0,500000L,1000000L,1500000L,3000000L,5000000L};
    static final String[] MISSION_REWARD_TEXT={
        "Elegí tu camino para desbloquear las 5 misiones (11.000.000$ total + materiales, fragmentos y cajas).",
        "§6500.000$ §7+ §b2× Gema Lumínica §7+ §d1× Cristal Refinado",
        "§61.000.000$ §7+ §51× Alma Corrupta §7+ §d2× Cristal Refinado",
        "§61.500.000$ §7+ §e1× Chispa Astral §7+ §d2× Fragmento del Ocaso",
        "§63.000.000$ §7+ §e2× Chispa Astral §7+ §a1× Llave Gacha de Armas",
        "§65.000.000$ §7+ §e3× Chispa Astral §7+ §a2× Llave Armas §7+ §d1× Llave Monturas",
        "§aTodas las misiones completadas y premios entregados."
    };
    boolean paySilver(Player p,long amount){
        if(amount<=0)return true;
        try{
            Class<?> api=Class.forName("net.milkbowl.vault.economy.Economy");
            var reg=Bukkit.getServicesManager().getRegistration(api);
            if(reg==null)return false;
            Object r=api.getMethod("depositPlayer",OfflinePlayer.class,double.class).invoke(reg.getProvider(),p,(double)amount);
            return (boolean)r.getClass().getMethod("transactionSuccess").invoke(r);
        }catch(ReflectiveOperationException ex){return false;}
    }
    void giveLoot(Player p,String id,int count){
        NamespacedKey lk=NamespacedKey.fromString("astral:item/"+id);
        if(lk==null||Bukkit.getLootTable(lk)==null)return;
        var console=Bukkit.getConsoleSender();
        for(int i=0;i<count;i++){try{Bukkit.dispatchCommand(console,"loot give "+p.getName()+" loot astral:item/"+id);}catch(Exception ignored){}}
    }
    void giveCrate(Player p,String crate,int count){
        if(!Bukkit.getPluginManager().isPluginEnabled("CrazyCrates"))return;
        try{Bukkit.dispatchCommand(Bukkit.getConsoleSender(),"crates give virtual "+crate+" "+count+" "+p.getName());}catch(Exception ignored){}
    }
    void grantMissionReward(Player p,int missionNum){
        if(missionNum<1||missionNum>5)return;
        String flag=path(p)+"rewarded."+missionNum;
        if(state.getBoolean(flag,false))return;
        state.set(flag,true);
        save();
        long silver=MISSION_SILVER[missionNum];
        paySilver(p,silver);
        switch(missionNum){
            case 1->{giveLoot(p,"gema_luminica",2);giveLoot(p,"cristal_refinado",1);}
            case 2->{giveLoot(p,"alma_corrupta",1);giveLoot(p,"cristal_refinado",2);}
            case 3->{giveLoot(p,"chispa_astral",1);giveLoot(p,"fragmento_ocaso",2);}
            case 4->{giveLoot(p,"chispa_astral",2);giveCrate(p,"gacha_rpg",1);}
            case 5->{giveLoot(p,"chispa_astral",3);giveCrate(p,"gacha_rpg",2);giveCrate(p,"gacha_monturas",1);}
        }
        p.sendMessage("§a✦ ¡Misión "+missionNum+" entregada! Premio: "+MISSION_REWARD_TEXT[missionNum]);
        p.playSound(p.getLocation(),Sound.ENTITY_PLAYER_LEVELUP,.8f,1.2f);
    }
    public List<Map.Entry<String,Location>> nearbySecrets(Player p,double range){
        List<Map.Entry<String,Location>> out=new ArrayList<>();
        if(!enabled(p))return out;
        Location origin=p.getLocation();double r2=range*range;
        List<Integer> got=pages(p);
        for(int n=1;n<=40;n++){
            if(got.contains(n))continue;
            Location l=location("markers."+n);
            if(l!=null&&l.getWorld()==origin.getWorld()&&l.distanceSquared(origin)<=r2)out.add(Map.entry("Página del Cronista #"+n,l));
        }
        var ruins=getConfig().getConfigurationSection("ruins");
        if(ruins!=null)for(String id:ruins.getKeys(false)){
            if(solved(p,id))continue;
            Location l=location("placements."+id);
            if(l!=null&&l.getWorld()==origin.getWorld())out.add(Map.entry("Ruina · "+getConfig().getString("ruins."+id+".name",id),l));
        }
        return out;
    }
    void openMission(Player p){
        if(!enabled(p))return;
        int q=quest(p);
        if(q==0||q==5){openDecision(p,q);return;}
        Inventory inv=Bukkit.createInventory(new MissionView(),54,Component.text(R_TITLE,net.kyori.adventure.text.format.NamedTextColor.WHITE).font(Key.key("astral","r_mision_cronista")));
        String[] titles={"El margen sin firma","1 · Tinta dispersa","2 · La voz de las piedras","3 · Metal con memoria","4 · El primer Guardián","5 · La página que sigue","Historia completada"};
        String[] descs={
            "Elegí tu camino con el Cronista (recordar o proteger).|Las dos opciones dan los mismos premios.",
            "Juntá 3 páginas perdidas del Cronista.|Están en atriles por el Survival: la Brújula del|Cronista te marca la más cercana. Clic derecho al atril.|Con 3 páginas tocá Entregar.",
            "Resolvé el acertijo de 1 ruina.|El Atlas te dice la zona aproximada de cada ruina.|Al llegar te muestra el acertijo (palancas, placas,|memoria o piso). Al resolverlo se abre su cofre.",
            "Andá al Herrero (Forja) del lobby y hacele clic derecho.|Si no responde, parate al lado de él|y tocá Comprobar progreso.",
            "Peleá contra el Eco del primer Guardián.|Andá a cualquier lugar fuera del lobby (Survival),|tocá Iniciar duelo y vencelo. Escala con tu tier.",
            "Elegí qué hacer con la página original junto al Cronista.|Cualquier opción completa la historia.",
            "Historia completada. Podés seguir juntando páginas|(premios a 10/20/30/40) y resolviendo ruinas."
        };
        int cur=q==1?pages(p).size():q==2?solvedRuins(p).size():q>=6?1:0;
        int goal=q==1?3:1;
        boolean ready=(q==1&&cur>=3)||(q==2&&cur>=1);
        inv.setItem(14,uiBtn("§6§l"+titles[Math.min(6,q)],List.of("§7Misiones nuevas del Cronista ("+Math.min(q,5)+"/5)","§7Camino elegido: §e"+state.getString(path(p)+"choice","recordar")),"astral:ui_r/mision"));
        List<String> obj=new ArrayList<>();for(String l:descs[Math.min(6,q)].split(java.util.regex.Pattern.quote("|")))obj.add("§7"+l);
        inv.setItem(23,uiBtn("§f§lObjetivo",obj,"astral:ui_r/paginas"));
        inv.setItem(32,uiBtn("§b§lProgreso: "+Math.min(cur,goal)+"/"+goal,List.of(ready?"§a✦ ¡Lista para entregar! Hacé clic en Entregar.":q>=6?"§aCompletada.":"§7Seguí avanzando y volvé para entregar."),"astral:ui_r/premios"));
        inv.setItem(29,uiBtn("§6§lPremio al entregar",List.of(MISSION_REWARD_TEXT[Math.min(6,q)],"§8Los premios se entregan automáticamente al completar."),"astral:ui_r/premio_a"));
        if(ready){
            inv.setItem(38,uiBtn("§a§l✦ Entregar misión",List.of("§7Reclamá el premio y pasá a la siguiente misión:","§f"+MISSION_REWARD_TEXT[q],"","§a» Clic para entregar ahora"),"astral:ui_r/entregar"));
        }else if(q==4){
            inv.setItem(38,uiBtn("§d§lIniciar Duelo del Eco",List.of("§7Fuera del lobby (Survival), en un lugar abierto.","§e» Clic para invocar al Eco del primer Guardián"),"astral:ui_r/invocar"));
        }else{
            inv.setItem(38,uiBtn("§e§lComprobar progreso",List.of(q==3?"§7Parado al lado del Herrero (Forja), tocá acá para completar.":q>=6?"§aYa completaste las 5 misiones nuevas.":"§7Todavía te falta completar el objetivo arriba."),"astral:ui_r/mision"));
        }
        inv.setItem(42,uiBtn("§d§lAbrir Atlas de Ruinas",List.of("§7Ver tus 6 ruinas descubiertas y pistas"),"astral:ui_r/atlas"));
        inv.setItem(45,uiBtn("§e§lVolver",List.of("§7Volver al Libro del Cronista"),"astral:ui_r/volver"));
        inv.setItem(49,uiBtn("§e§lHistoria y Diarias (Clásico)",List.of("§7Volvé a las misiones de Historia (Cap. 1–9)","§7y misiones Diarias de siempre del Cronista.","§e» Clic para abrir /misiones"),"astral:ui_r/paginas"));
        inv.setItem(53,uiBtn("§c§lCerrar",List.of(),"astral:ui_r/cerrar"));
        p.openInventory(inv);
    }
    void read(Player p,int n){
        ItemStack i=new ItemStack(Material.WRITTEN_BOOK);BookMeta m=(BookMeta)i.getItemMeta();m.setTitle("Página "+n);m.setAuthor("El Cronista");
        m.addPages(Component.text(pages(p).contains(n)?getConfig().getString("pages."+n+".titulo")+"\n\n"+getConfig().getString("pages."+n+".texto"):"???\n\n"+getConfig().getString("pages."+n+".pista")+"\n\nDónde: "+lugarPagina(n)));i.setItemMeta(m);p.openBook(i);
    }
    void atlas(Player p){openAtlas(p);}
    void openDecision(Player p,int step){
        if(!enabled(p))return;
        Inventory inv=Bukkit.createInventory(new DecisionView(step),54,Component.text(R_TITLE,net.kyori.adventure.text.format.NamedTextColor.WHITE).font(Key.key("astral","r_decision_cronista")));
        if(step==0){
            inv.setItem(4,icon("§6§lMisiones Nuevas · El margen sin firma",List.of("§75 misiones nuevas con premios útiles (11M$ total,","§7materiales, fragmentos, Chispas y llaves de Cajas).","§7Elegí cómo empezar o volvé a Historia/Diarias abajo."),"libro_cronista"));
            inv.setItem(20,uiBtn("§e§l✦ Conservar · Recordar lo perdido",List.of(
                "§7Aceptá las 5 misiones nuevas por el camino de la Memoria.",
                "§a• Misión 1: §6500.000$ §7+ 2 Gemas + 1 Cristal",
                "§a• Misión 2: §61.000.000$ §7+ Alma Corrupta + 2 Cristales",
                "§a• Misión 3–5: §61,5M$ / 3M$ / 5M$ §7+ Chispas + Cajas",
                "§e» Clic para aceptar y empezar"
            ),"astral:ui_r/conservar"));
            inv.setItem(24,uiBtn("§b§l✦ Revelar · Proteger lo que queda",List.of(
                "§7Aceptá las 5 misiones nuevas por el camino del Resguardo.",
                "§a• Misión 1: §6500.000$ §7+ 2 Gemas + 1 Cristal",
                "§a• Misión 2: §61.000.000$ §7+ Alma Corrupta + 2 Cristales",
                "§a• Misión 3–5: §61,5M$ / 3M$ / 5M$ §7+ Chispas + Cajas",
                "§e» Clic para aceptar y empezar"
            ),"astral:ui_r/revelar"));
            inv.setItem(29,uiBtn("§6§lPremios de las 5 Misiones",List.of("§7Total: §611.000.000$","§7+ Gemas, Cristales, Alma, Fragmentos, 6 Chispas","§7+ 3 Llaves Armas y 1 Llave Monturas."),"astral:ui_r/premio_a"));
            inv.setItem(33,uiBtn("§e§lHistoria y Diarias de siempre",List.of("§7Seguir con las misiones clásicas del Cronista","§7(Capítulos 1–9 y Diarias fácil/media/difícil).","§e» Clic para abrir /misiones"),"astral:ui_r/premio_b"));
        }else{
            inv.setItem(4,icon("§6§l5 · La página que sigue (Entregar)",List.of("§7Venciste al Eco del primer Guardián.","§7Elegí el destino final para entregar y cobrar el premio."),"libro_cronista"));
            inv.setItem(20,uiBtn("§6§l✦ Entregar · Conservar el original",List.of(
                "§7El Cronista resguarda la página única en secreto.",
                "§aPremio: "+MISSION_REWARD_TEXT[5],
                "§e» Clic para entregar y cobrar"
            ),"astral:ui_r/conservar"));
            inv.setItem(24,uiBtn("§b§l✦ Entregar · Revelar y compartir",List.of(
                "§7El Cronista deja copias abiertas para futuros viajeros.",
                "§aPremio: "+MISSION_REWARD_TEXT[5],
                "§e» Clic para entregar y cobrar"
            ),"astral:ui_r/revelar"));
            inv.setItem(29,uiBtn("§6§lPremio Final (Misión 5)",List.of(MISSION_REWARD_TEXT[5]),"astral:ui_r/premio_a"));
            inv.setItem(33,uiBtn("§b§lPremio Final (Misión 5)",List.of(MISSION_REWARD_TEXT[5]),"astral:ui_r/premio_b"));
        }
        inv.setItem(45,uiBtn("§e§lVolver",List.of("§7Volver al Libro del Cronista"),"astral:ui_r/volver"));
        inv.setItem(49,uiBtn("§e§lHistoria y Diarias (Clásico)",List.of("§7Abrir misiones clásicas del Cronista (/misiones)"),"astral:ui_r/paginas"));
        inv.setItem(53,icon("§c§lCerrar",List.of(),"menu/lore_cerrar"));
        p.openInventory(inv);
    }
    void story(Player p){
        int q=quest(p);
        if(q==0){
            p.sendMessage(text("§6El Cronista: §fEncontré una página sin firma. ")
                .append(text("§e[Elegir camino]").clickEvent(net.kyori.adventure.text.event.ClickEvent.runCommand("/lore decision"))));
            return;
        }
        if(q==5){
            p.sendMessage(text("§6El Cronista: §fEl Eco cedió. ¿Qué hacemos con la página original? ")
                .append(text("§e[Elegir final]").clickEvent(net.kyori.adventure.text.event.ClickEvent.runCommand("/lore decision"))));
            return;
        }
        String[] texts={"",
            "1 · Tinta dispersa: encontrá 3 páginas (llevás "+pages(p).size()+"/3) y volvé a comprobar.",
            "2 · La voz de las piedras: resolvé 1 ruina (llevás "+solvedRuins(p).size()+"/1) y volvé a comprobar.",
            "3 · Metal con memoria: hablá con el Herrero sobre el margen sin firma.",
            "4 · El primer Guardián: andá al lugar de la memoria y usá /lore duelo. Podés retirarte sin perder tu historia.",
            "",
            "El Cronista guardó tu decisión. La historia sigue abierta."};
        message(p,texts[Math.min(6,q)]);
        if(q>0)message(p,"Tu decisión: "+state.getString(path(p)+"choice","recordar")+". /lore comprobar");
    }
    void advance(Player p,int q){int prev=quest(p);state.set(path(p)+"quest",q);if(save()){if(prev>=1&&prev<=5&&q>prev)grantMissionReward(p,prev);story(p);}}
    int score(Player p,String id,int fallback){var o=Bukkit.getScoreboardManager().getMainScoreboard().getObjective(id);return o==null||!o.getScore(p.getName()).isScoreSet()?fallback:o.getScore(p.getName()).getScore();}
    void duel(Player p){
        // 09/12: antes solo en la sala del dueno (nadie podia). Ahora en cualquier lugar fuera del lobby.
        if(quest(p)!=4)return;if(p.getWorld().getName().equals("lobby")){message(p,"Salí del lobby (por ejemplo al Survival) y volvé a tocar Iniciar duelo.");return;}
        Location arena=p.getLocation().clone().add(p.getLocation().getDirection().setY(0).normalize().multiply(4));arena.setY(p.getLocation().getY());
        if(p.getGameMode()!=GameMode.SURVIVAL||bosses.containsKey(p.getUniqueId())){message(p,"La memoria necesita un viajero en supervivencia y sin otro duelo activo.");return;}
        int t=Math.min(10,Math.max(1,score(p,"astral.wt",1)));
        Zombie z=arena.getWorld().spawn(arena.clone().add(.5,1,.5),Zombie.class,b->{b.setPersistent(false);b.setRemoveWhenFarAway(false);b.setShouldBurnInDay(false);b.customName(Component.text("Eco del primer Guardián"));b.setCustomNameVisible(true);b.getEquipment().clear();});
        z.setSilent(true);
        z.getPersistentDataContainer().set(bossKey(),PersistentDataType.STRING,p.getUniqueId().toString());
        z.getAttribute(org.bukkit.attribute.Attribute.MAX_HEALTH).setBaseValue(getConfig().getDouble("health."+t));
        // Misma clave y operación que AstralProgression: no duplica el renacimiento.
        int renac=0;for(Player near:p.getWorld().getPlayers())if(near.getLocation().distanceSquared(z.getLocation())<=32*32)renac=Math.max(renac,score(near,"astral.renac",0));
        if(renac>0)z.getAttribute(org.bukkit.attribute.Attribute.MAX_HEALTH).addModifier(new org.bukkit.attribute.AttributeModifier(NamespacedKey.fromString("astral:renac"),renac,org.bukkit.attribute.AttributeModifier.Operation.MULTIPLY_SCALAR_1,EquipmentSlotGroup.ANY));
        double requested=getConfig().getDouble("health."+t)*(1+renac);
        if(z.getAttribute(org.bukkit.attribute.Attribute.MAX_HEALTH).getValue()+.01<requested){z.remove();message(p,"La sala no tiene los topes de vida Astral en spigot.yml. Pedile al dueño que los revise.");return;}
        z.setHealth(z.getAttribute(org.bukkit.attribute.Attribute.MAX_HEALTH).getValue());
        z.getAttribute(org.bukkit.attribute.Attribute.ATTACK_DAMAGE).setBaseValue(getConfig().getDouble("damage."+t));z.setTarget(p);bosses.put(p.getUniqueId(),z.getUniqueId());duelCenter.put(p.getUniqueId(),p.getLocation().clone());
        for(Player other:Bukkit.getOnlinePlayers())if(!other.getUniqueId().equals(p.getUniqueId()))other.hideEntity(this,z);
        io.lumine.mythic.bukkit.MythicBukkit.inst().getAPIHelper().castSkill(z,"e10_eco_modelo");
        kr.toxicity.model.api.BetterModel.registry(z.getUniqueId()).ifPresent(registry->{
            for(var tracker:registry.trackers())tracker.spawnCondition(viewer->viewer.uuid().equals(p.getUniqueId()));
        });
        z.addScoreboardTag("astral.jefe");z.addScoreboardTag("astral.sinestados");z.addScoreboardTag("clearlag_exclude");
        combat.watch(z,p,"eco_primer_guardian",()->enabled(p)&&z.getUniqueId().equals(bosses.get(p.getUniqueId())),()->z.getAttribute(org.bukkit.attribute.Attribute.ATTACK_DAMAGE).getValue(),true);
        UUID duelId=z.getUniqueId();Bukkit.getScheduler().runTaskLater(this,()->{if(duelId.equals(bosses.get(p.getUniqueId())))clearBoss(p.getUniqueId());},20*180);
        message(p,"El eco despierta. Tenés tres minutos. Alejarte más de 48 bloques, salir o morir lo desvanece.");
    }
    final Map<UUID,Location> duelCenter=new HashMap<>();
    void clearBoss(UUID owner){duelCenter.remove(owner);UUID u=bosses.remove(owner);if(u!=null){Entity e=Bukkit.getEntity(u);if(e!=null)e.remove();}}
    @EventHandler public void join(PlayerJoinEvent e){attach(e.getPlayer());for(var entry:bosses.entrySet()){Entity entity=Bukkit.getEntity(entry.getValue());if(entity!=null&&!entry.getKey().equals(e.getPlayer().getUniqueId()))e.getPlayer().hideEntity(this,entity);}}
    @EventHandler public void quit(PlayerQuitEvent e){clearBoss(e.getPlayer().getUniqueId());access.remove(e.getPlayer().getUniqueId());clicks.remove(e.getPlayer().getUniqueId());discoveries.remove(e.getPlayer().getUniqueId());}
    @EventHandler public void died(PlayerDeathEvent e){clearBoss(e.getEntity().getUniqueId());}
    @EventHandler public void moved(PlayerMoveEvent e){
        Player p=e.getPlayer();long now=System.currentTimeMillis();
        if(enabled(p)&&now-discoveries.getOrDefault(p.getUniqueId(),0L)>1000){discoveries.put(p.getUniqueId(),now);
            for(String id:getConfig().getConfigurationSection("ruins").getKeys(false)){Location l=location("placements."+id);if(l!=null&&l.getWorld().equals(p.getWorld())&&l.distanceSquared(e.getTo())<20*20){discover(p,id);if(!solved(p,id)&&now-hintShown.getOrDefault(p.getUniqueId(),0L)>3000){hintShown.put(p.getUniqueId(),now);p.sendActionBar(text("§e✦ "+getConfig().getString("ruins."+id+".name",id)+": §f"+getConfig().getString("ruins."+id+".hint","")));}for(String part:getConfig().getConfigurationSection("ruins."+id+".parts").getKeys(false))displayPuzzle(p,id,part,false);}}}
        // 10/12: el duelo se hace donde lo invocaste (antes medía contra la arena vieja y lo borraba al moverse).
        if(!bosses.containsKey(e.getPlayer().getUniqueId()))return;Location arena=duelCenter.get(e.getPlayer().getUniqueId());if(arena==null||!e.getTo().getWorld().equals(arena.getWorld())||e.getTo().distanceSquared(arena)>48*48)clearBoss(e.getPlayer().getUniqueId());
    }
    @EventHandler public void damage(EntityDamageByEntityEvent e){
        if(e.getEntity().getPersistentDataContainer().has(bossKey())){String owner=e.getEntity().getPersistentDataContainer().get(bossKey(),PersistentDataType.STRING);Entity cause=e.getDamageSource().getCausingEntity();
            if(!(cause instanceof Player p)||!enabled(p)||!p.getUniqueId().toString().equals(owner))e.setCancelled(true);}
        if(e.getDamager().getPersistentDataContainer().has(bossKey())&&e.getEntity() instanceof Player p){String owner=e.getDamager().getPersistentDataContainer().get(bossKey(),PersistentDataType.STRING);if(!enabled(p)||!p.getUniqueId().toString().equals(owner))e.setCancelled(true);
            if(Bukkit.getPluginManager().getPlugin("AstralProgression")==null){int n=0;for(Player near:p.getWorld().getPlayers())if(near.getLocation().distanceSquared(p.getLocation())<=32*32)n=Math.max(n,score(near,"astral.renac",0));e.setDamage(e.getDamage()*(1+.5*n));}}
    }
    @EventHandler public void target(EntityTargetLivingEntityEvent e){String owner=e.getEntity().getPersistentDataContainer().get(bossKey(),PersistentDataType.STRING);if(owner!=null&&(!(e.getTarget() instanceof Player p)||!p.getUniqueId().toString().equals(owner)))e.setCancelled(true);}
    @EventHandler public void death(EntityDeathEvent e){String owner=e.getEntity().getPersistentDataContainer().get(bossKey(),PersistentDataType.STRING);if(owner==null)return;e.getDrops().clear();e.setDroppedExp(0);Player p=Bukkit.getPlayer(UUID.fromString(owner));
        UUID active=bosses.get(UUID.fromString(owner));if(e.getEntity().getUniqueId().equals(active)){bosses.remove(UUID.fromString(owner));duelCenter.remove(UUID.fromString(owner));if(p!=null&&enabled(p)&&e.getEntity().getKiller()==p&&quest(p)==4)advance(p,5);}}
    @EventHandler public void chunk(org.bukkit.event.world.ChunkLoadEvent e){for(Entity entity:e.getChunk().getEntities())if(entity.getPersistentDataContainer().has(bossKey())&&!bosses.containsValue(entity.getUniqueId()))entity.remove();}
    @EventHandler public void world(org.bukkit.event.world.WorldLoadEvent e){index();}
    // Consume sólo los puntos indexados antes de las protecciones de uso vanilla.
    // La acción del acertijo es propia; nunca activa campanas, cofres o redstone compartidos.
    @EventHandler(priority=EventPriority.LOWEST) public void interact(PlayerInteractEvent e){
        if(e.getClickedBlock()==null||e.getAction()!=org.bukkit.event.block.Action.RIGHT_CLICK_BLOCK)return;
        Point point=points.get(key(e.getClickedBlock().getLocation()));if(point==null)return;
        e.setUseItemInHand(Event.Result.DENY);e.setUseInteractedBlock(Event.Result.DENY);e.setCancelled(true);
        if(e.getHand()!=EquipmentSlot.HAND)return;
        Player p=e.getPlayer();p.clearActiveItem();if(!enabled(p))return;
        long now=System.currentTimeMillis();if(now-clicks.getOrDefault(p.getUniqueId(),0L)<200)return;clicks.put(p.getUniqueId(),now);
        if(point.kind.equals("page")){int n=Integer.parseInt(point.id);collect(p,n);read(p,n);}else puzzle(p,point.id,point.part);
    }
    @EventHandler public void npc(PlayerInteractEntityEvent e){if(e.getHand()!=EquipmentSlot.HAND)return;Player p=e.getPlayer();if(!enabled(p))return;
        String u=e.getRightClicked().getUniqueId().toString();if((u.equals(getConfig().getString("npcs.herrero"))||esNpc(e.getRightClicked(),"astral_npc_herrero"))&&quest(p)==3){message(p,"Herrero: Esa tinta lleva mi ceniza. El Guardián recuerda lo que yo quise olvidar. Andá con cuidado.");advance(p,4);}
        // El Cronista original conserva su interacción y su GUI; E10 añade solamente el diálogo por chat.
        if(u.equals(getConfig().getString("npcs.cronista"))||esNpc(e.getRightClicked(),"astral_npc_cronista"))story(p);
    }
    // 09/12: el NPC se reconoce por su tipo de MythicMobs (el UUID guardado quedaba viejo si se recreaba el NPC).
    boolean esNpc(Entity en,String tipo){try{var am=io.lumine.mythic.bukkit.MythicBukkit.inst().getMobManager().getActiveMob(en.getUniqueId());return am.isPresent()&&am.get().getMobType().equals(tipo);}catch(Throwable ex){return false;}}
    boolean cercaHerrero(Player p){
        if(!p.getWorld().getName().equals("lobby"))return false;
        for(Entity en:p.getNearbyEntities(8,4,8))if(esNpc(en,"astral_npc_herrero")||en.getUniqueId().toString().equals(getConfig().getString("npcs.herrero")))return true;
        return p.getLocation().distanceSquared(new Location(p.getWorld(),198.657,100,181.429))<64;
    }
    @EventHandler public void inventory(InventoryClickEvent e){
        var holder=e.getView().getTopInventory().getHolder();
        if(holder instanceof AtlasView){
            e.setCancelled(true);
            if(!(e.getWhoClicked() instanceof Player p)||!enabled(p))return;
            if(e.getRawSlot()==45)open(p,0);else if(e.getRawSlot()==53)p.closeInventory();
            return;
        }
        if(holder instanceof MissionView){
            e.setCancelled(true);
            if(!(e.getWhoClicked() instanceof Player p)||!enabled(p))return;
            int s=e.getRawSlot();
            if(s==45)open(p,0);
            else if(s==49){p.closeInventory();Bukkit.dispatchCommand(Bukkit.getConsoleSender(),"dm open misiones "+p.getName());}
            else if(s==53)p.closeInventory();
            else if(s==42)openAtlas(p);
            else if(s==38){
                int q=quest(p);
                if(q==1&&pages(p).size()>=3){advance(p,2);openMission(p);}
                else if(q==2&&!solvedRuins(p).isEmpty()){advance(p,3);openMission(p);}
                else if(q==3&&cercaHerrero(p)){p.closeInventory();message(p,"Herrero: Esa tinta lleva mi ceniza. El Guardián recuerda lo que yo quise olvidar. Andá con cuidado.");advance(p,4);}
                else if(q==4){p.closeInventory();duel(p);}
                else{story(p);openMission(p);}
            }
            return;
        }
        if(holder instanceof DecisionView dv){
            e.setCancelled(true);
            if(!(e.getWhoClicked() instanceof Player p)||!enabled(p)){e.getWhoClicked().closeInventory();return;}
            if(e.getClick()!=ClickType.LEFT)return;
            int s=e.getRawSlot();
            if(s==45){open(p,0);return;}
            if(s==49||(dv.step==0&&s==33)){p.closeInventory();Bukkit.dispatchCommand(Bukkit.getConsoleSender(),"dm open misiones "+p.getName());return;}
            if(s==53){p.closeInventory();return;}
            boolean leftOpt=(s==20||s==23||(dv.step==5&&s==29));
            boolean rightOpt=(s==24||s==25||(dv.step==5&&s==33));
            if(dv.step==0&&quest(p)==0&&(leftOpt||rightOpt)){
                String choice=leftOpt?"recordar":"proteger";
                state.set(path(p)+"choice",choice);p.closeInventory();advance(p,1);
                p.sendMessage("§aElegiste §e"+(choice.equals("recordar")?"Recordar lo perdido":"Proteger lo que queda")+"§a.");
                openMission(p);
                return;
            }
            if(dv.step==5&&quest(p)==5&&(leftOpt||rightOpt)){
                p.closeInventory();
                chooseEnding(p,leftOpt?"guardar":"compartir");
            }
            return;
        }
        if(!(holder instanceof View v))return;e.setCancelled(true);
        if(!(e.getWhoClicked() instanceof Player p)||!enabled(p)){e.getWhoClicked().closeInventory();return;}if(e.getClick()!=ClickType.LEFT||e.getRawSlot()<0||e.getRawSlot()>=54)return;
        int s=e.getRawSlot();if(s==45)open(p,v.page-1);else if(s==46)open(p,v.page+1);else if(s==53)p.closeInventory();else if(s==48){p.closeInventory();p.performCommand("menu");}
        else if(s==50){p.closeInventory();Bukkit.dispatchCommand(Bukkit.getConsoleSender(),"dm open misiones "+p.getName());}
        else if(s==6||s==49){openAtlas(p);}else if(s==7){openMission(p);}else if(s==8)claim(p,40);else if(s>=41&&s<=43)claim(p,(s-40)*10);
        else for(int i=0;i<PAGE_SLOTS.length;i++)if(s==PAGE_SLOTS[i]&&v.page*9+i<40){read(p,v.page*9+i+1);break;}
    }
    void chooseEnding(Player p,String ending){
        String npc=getConfig().getString("npcs.cronista");Entity e=npc==null?null:Bukkit.getEntity(UUID.fromString(npc));
        if(quest(p)==5&&Set.of("guardar","compartir").contains(ending)&&e!=null&&e.getWorld().equals(p.getWorld())&&e.getLocation().distanceSquared(p.getLocation())<=36){
            state.set(path(p)+"ending",ending);advance(p,6);
            message(p,ending.equals("compartir")?"El Cronista: Voy a dejar copias para quienes lleguen mañana.":"El Cronista: Guardaré el original. Vos llevás su memoria.");
        }else{
            if(e==null||!e.getWorld().equals(p.getWorld())||e.getLocation().distanceSquared(p.getLocation())>36)message(p,"Acercate al Cronista (a 6 bloques o menos) para cerrar la historia.");
            else story(p);
        }
    }
    void claim(Player p,int n){int have=pages(p).size();if(have<n){message(p,"Te faltan "+(n-have)+" páginas para este premio (llevás "+have+"/"+n+").");return;}reward(p,"paginas:"+n,"cronista_"+(n==10?1:n==40?3:2));}
    @EventHandler public void drag(InventoryDragEvent e){var h=e.getView().getTopInventory().getHolder();if(h instanceof View||h instanceof DecisionView||h instanceof AtlasView||h instanceof MissionView)e.setCancelled(true);}
    @EventHandler public void breakBlock(BlockBreakEvent e){if(points.containsKey(key(e.getBlock().getLocation())))e.setCancelled(true);}
    @EventHandler public void explode(EntityExplodeEvent e){e.blockList().removeIf(b->points.containsKey(key(b.getLocation())));}
    @EventHandler public void blockExplode(BlockExplodeEvent e){e.blockList().removeIf(b->points.containsKey(key(b.getLocation())));}
    @EventHandler public void piston(BlockPistonExtendEvent e){if(e.getBlocks().stream().anyMatch(b->points.containsKey(key(b.getLocation()))))e.setCancelled(true);}
    @EventHandler public void retract(BlockPistonRetractEvent e){if(e.getBlocks().stream().anyMatch(b->points.containsKey(key(b.getLocation()))))e.setCancelled(true);}
    public boolean onCommand(CommandSender sender,Command command,String label,String[] args){
        try{
            if(args.length>0&&Set.of("publico","poner","quitar","ruina","npc","arena").contains(args[0])){
                if(!sender.hasPermission("astral.lore.admin")){sender.sendMessage("Sólo administración.");return true;}
                if(args[0].equals("publico")&&args.length==2&&Set.of("si","no").contains(args[1])){publico=args[1].equals("si");getConfig().set("publico",publico);saveConfig();Bukkit.getOnlinePlayers().forEach(p->{attach(p);if(!enabled(p)){displays.clear(p.getUniqueId());clearBoss(p.getUniqueId());var h=p.getOpenInventory().getTopInventory().getHolder();if(h instanceof View||h instanceof DecisionView)p.closeInventory();}});sender.sendMessage("Lore público: "+publico);return true;}
                if(!(sender instanceof Player p)){sender.sendMessage("Este registro requiere estar en el lugar.");return true;}
                if(args[0].equals("poner")&&args.length==2){int n=Integer.parseInt(args[1]);if(n<1||n>40)throw new IllegalArgumentException("Página entre 1 y 40");Block b=p.getTargetBlockExact(5);if(b==null||!(b.getType()==Material.LECTERN||b.getState() instanceof org.bukkit.block.Sign||b.getState() instanceof org.bukkit.block.Skull))throw new IllegalArgumentException("Mirá un atril, cartel o cabeza a menos de cinco bloques");Point old=points.get(key(b.getLocation()));if(old!=null&&!(old.kind.equals("page")&&old.id.equals(""+n)))throw new IllegalArgumentException("Ese bloque ya tiene un marcador");position("markers."+n,b.getLocation());message(p,"Página "+n+" registrada. No se consumirá ni cambiará el bloque.");return true;}
                if(args[0].equals("quitar")&&args.length==2){int n=Integer.parseInt(args[1]);if(n<1||n>40)throw new IllegalArgumentException("Página entre 1 y 40");getConfig().set("markers."+n,null);saveConfig();index();return true;}
                if(args[0].equals("ruina")&&args.length==2&&getConfig().contains("ruins."+args[1])){if(!p.getWorld().getName().equals("world"))throw new IllegalArgumentException("Las ruinas se registran en Survival (world)");if(p.getLocation().distanceSquared(p.getWorld().getSpawnLocation())<512*512)throw new IllegalArgumentException("Registrá la ruina a 512 bloques o más del spawn");if(location("placements."+args[1])!=null)throw new IllegalArgumentException("Ya registrada; editar config con respaldo para trasladarla");
                    // Sólo registra el origen sin pegar construcciones ni cargar chunks lejanos.
                    position("placements."+args[1],p.getLocation());message(p,"Origen registrado: debe coincidir con el 0,0,0 del schematic, sin rotación.");return true;}
                if(args[0].equals("arena")&&args.length==1){position("arena",p.getLocation());return true;}
                if(args[0].equals("npc")&&args.length==2&&Set.of("cronista","herrero").contains(args[1])){Entity target=p.getTargetEntity(5);if(target==null||target instanceof Player)throw new IllegalArgumentException("Mirá al NPC existente a menos de cinco bloques");getConfig().set("npcs."+args[1],target.getUniqueId().toString());saveConfig();message(p,"NPC registrado sin reemplazar su interacción.");return true;}
                throw new IllegalArgumentException("Admin: /lore publico si|no, poner <1..40>, quitar <n>, ruina <id>, npc cronista|herrero, arena");
            }
            if(!(sender instanceof Player p))return true;if(!enabled(p)){message(p,"El Libro del Cronista todavía no está disponible.");return true;}
            if(args.length==0){open(p,0);return true;}
            switch(args[0]){
                case "atlas"->atlas(p);
                case "mision"->openMission(p);
                case "historia"->story(p);
                case "decision"->{if(quest(p)==0||quest(p)==5)openDecision(p,quest(p));else story(p);}
                case "premios"->{for(int n:new int[]{10,20,30,40})claim(p,n);}
                case "elegir"->{if(quest(p)==0&&args.length==2&&Set.of("recordar","proteger").contains(args[1])){state.set(path(p)+"choice",args[1]);advance(p,1);}else if(quest(p)==0)openDecision(p,0);else story(p);}
                case "comprobar"->{if(quest(p)==1&&pages(p).size()>=3)advance(p,2);else if(quest(p)==2&&found(p).stream().anyMatch(id->solved(p,id)))advance(p,3);else story(p);}
                case "duelo"->duel(p);
                case "final"->{if(args.length==2)chooseEnding(p,args[1]);else if(quest(p)==5)openDecision(p,5);else story(p);}
                default->message(p,"/lore · atlas · historia · comprobar · premios");
            }
        }catch(IllegalArgumentException e){sender.sendMessage(e.getMessage());}return true;
    }
}
