package astral;

import java.util.*;
import java.nio.file.*;
import java.nio.channels.FileChannel;
import java.nio.ByteBuffer;
import java.nio.charset.StandardCharsets;
import java.time.*;
import java.time.temporal.TemporalAdjusters;
import org.bukkit.*;
import org.bukkit.command.*;
import org.bukkit.configuration.file.YamlConfiguration;
import org.bukkit.entity.*;
import org.bukkit.event.*;
import org.bukkit.event.entity.*;
import org.bukkit.event.inventory.*;
import org.bukkit.event.player.*;
import org.bukkit.inventory.*;
import org.bukkit.permissions.PermissionAttachment;
import org.bukkit.plugin.java.JavaPlugin;
import net.milkbowl.vault.economy.Economy;
import net.kyori.adventure.text.Component;
import net.kyori.adventure.key.Key;
import ch.njol.skript.Skript;
import ch.njol.skript.lang.*;
import ch.njol.skript.lang.util.SimpleExpression;
import ch.njol.util.Kleenean;

/** E9. Todas las mutaciones en hilo principal. Journal durable antes de tocar Vault/inventario. */
public final class AstralClanes extends JavaPlugin implements Listener {
    static AstralClanes instance;
    YamlConfiguration state;
    volatile boolean publico, healthy=true;
    boolean dirty;
    final Map<UUID,String> members=new java.util.concurrent.ConcurrentHashMap<>();
    final Map<UUID,PermissionAttachment> permissions=new HashMap<>();
    final Map<UUID,Invite> invites=new HashMap<>();
    final Set<UUID> chatting=java.util.concurrent.ConcurrentHashMap.newKeySet();
    final Map<UUID,String> prompts=new java.util.concurrent.ConcurrentHashMap<>();
    final Map<UUID,String> draftNames=new java.util.concurrent.ConcurrentHashMap<>();
    final Map<UUID,String> draftTags=new java.util.concurrent.ConcurrentHashMap<>();
    private static final String R_TITLE="\uf700\uf710\uf718\uf702\uf711\uf719\uf712\uf71a\uf702\uf713\uf71b\uf714\uf71c\uf702\uf715\uf71d\uf701";
    final Map<String,UUID> locks=new HashMap<>();
    final Map<UUID,Map<String,String>> placeholders=new java.util.concurrent.ConcurrentHashMap<>();
    Set<String> owners=Set.of();
    Papi papi;
    record Invite(String clan, long until) {}
    static final String[] ACTIVITIES={"jefes","mazmorras","cazas","pesca","mineria"};
    static final int[] TARGETS={10,8,10,100,3000}, XP={100,150,80,5,1};
    static final class View implements InventoryHolder {
        Inventory inv;final String clan,kind;final int page;
        final Map<Integer,String> actions=new HashMap<>();
        View(String c,String k,int p){clan=c;kind=k;page=p;}
        public Inventory getInventory(){return inv;}
    }
    public void onEnable(){
        instance=this;saveDefaultConfig();publico=getConfig().getBoolean("publico",false);
        owners=Set.copyOf(getConfig().getStringList("owners"));
        try{Files.createDirectories(getDataFolder().toPath());state=new YamlConfiguration();
            Path file=getDataFolder().toPath().resolve("state.yml");if(Files.exists(file))state.load(file.toFile());
        }catch(Exception e){throw new IllegalStateException("No se pudo leer estado de clanes; no se reemplaza",e);}
        healthy=!state.contains("journal");
        if(!healthy)getLogger().severe("Transacción interrumpida: clanes bloqueados. Conservar state.yml y revisar journal; ver docs/CLANES.md.");
        for(String c:clans())for(String u:section(c,"members")){
            UUID id=UUID.fromString(u);if(members.put(id,c)!=null)throw new IllegalStateException("Miembro en dos clanes: "+id);
        }
        Bukkit.getPluginManager().registerEvents(this,this);
        if(Bukkit.getPluginManager().isPluginEnabled("AstralColecciones"))Bukkit.getPluginManager().registerEvents(new CollectionsListener(),this);
        if(Bukkit.getPluginManager().isPluginEnabled("PlaceholderAPI")){papi=new Papi();papi.register();}
        if(Bukkit.getPluginManager().isPluginEnabled("Skript"))Skript.registerExpression(SilverExpression.class,Number.class,ExpressionType.SIMPLE,"astral clan silver of %player%");
        refresh();for(Player p:Bukkit.getOnlinePlayers())permission(p);
        Bukkit.getScheduler().runTaskTimer(this,()->{if(healthy){rollover();if(dirty)save();}},600,600);
    }
    public void onDisable(){
        for(Player p:Bukkit.getOnlinePlayers()){if(p.getOpenInventory().getTopInventory().getHolder() instanceof View)p.closeInventory();}
        if(state!=null&&healthy)save();
        permissions.forEach((u,a)->{Player p=Bukkit.getPlayer(u);if(p!=null)p.removeAttachment(a);});
        if(papi!=null)papi.unregister();instance=null;
    }
    Set<String> clans(){var s=state.getConfigurationSection("clans");return s==null?Set.of():new TreeSet<>(s.getKeys(false));}
    Set<String> section(String c,String suffix){var s=state.getConfigurationSection(path(c,suffix));return s==null?Set.of():new TreeSet<>(s.getKeys(false));}
    String path(String c,String s){return "clans."+c+"."+s;}
    String clan(Player p){return members.get(p.getUniqueId());}
    boolean enabled(Player p){return p!=null&&healthy&&(publico||p.getName().equalsIgnoreCase("ByTrainx")||owners.contains(p.getUniqueId().toString()));}
    boolean active(Player p){return enabled(p)&&p.getGameMode()==GameMode.SURVIVAL&&!excluded(p);}
    boolean excluded(Player p){String w=p.getWorld().getName();return w.equals("arena")||w.startsWith("arena_")||w.startsWith("duel")||p.getScoreboardTags().contains("astral.duelo")||p.hasMetadata("duel");}
    void permission(Player p){PermissionAttachment a=permissions.computeIfAbsent(p.getUniqueId(),u->p.addAttachment(this));a.setPermission("astral.clanes.ver",enabled(p));}
    int role(String c,UUID u){return state.getInt(path(c,"members."+u+".rank"),-1);}
    int level(String c){long x=state.getLong(path(c,"xp"));int l=1;while(l<20&&x>=threshold(l+1))l++;return l;}
    static long threshold(int l){return 500L*(l-1)*l;}
    int capacity(String c){return Math.min(20,5+level(c)-1);}
    int slots(String c){return 27+9*Math.min(3,(level(c)-1)/5);}
    double silver(Player p){String c=clan(p);return enabled(p)&&!excluded(p)&&c!=null?(level(c)-1)*.25:0;}
    static String weekAt(Instant instant){return instant.atZone(ZoneId.of("America/Argentina/Buenos_Aires")).minusHours(5).toLocalDate().with(TemporalAdjusters.previousOrSame(DayOfWeek.MONDAY)).toString();}
    String week(){return weekAt(Instant.now());}
    List<String> missions(String c){List<String> a=new ArrayList<>(List.of(ACTIVITIES));Collections.shuffle(a,new Random((c+":"+week()).hashCode()));return a.subList(0,3);}
    void rollover(){String old=state.getString("week",week());if(!old.equals(week())){
        closeWeek(old);state.set("week",week());dirty=true;
    }else if(!state.contains("week")){state.set("week",week());dirty=true;}}
    List<String> ranking(String w){List<String> a=new ArrayList<>(clans());a.removeIf(c->state.getLong(path(c,"weeks."+w+".xp"))<=0);a.sort(Comparator.<String>comparingLong(c->state.getLong(path(c,"weeks."+w+".xp"))).reversed().thenComparing(c->c));return a;}
    void closeWeek(String w){if(state.getBoolean("awarded."+w))return;List<String> a=ranking(w);for(int i=0;i<Math.min(3,a.size());i++){
        String c=a.get(i);long reward=getConfig().getLong("weekly-prize",10000)/(i+1);state.set(path(c,"bank"),Math.addExact(state.getLong(path(c,"bank")),reward));log(c,"premio ranking "+w+" #"+(i+1)+" +"+reward);
    }state.set("awarded."+w,true);save();}
    /** API para las actividades E4/E5/E8: sólo llamar una vez al completar, en hilo principal. */
    public static boolean activity(Player p,String kind,long amount){
        if(instance==null)return false;if(!Bukkit.isPrimaryThread())throw new IllegalStateException("E9 requiere hilo principal");return instance.progress(p,kind,amount);
    }
    boolean progress(Player p,String kind,long amount){
        if(!active(p)||amount<=0)return false;String c=clan(p);int i=List.of(ACTIVITIES).indexOf(kind);if(c==null||i<0)return false;
        rollover();amount=Math.min(amount,1000000);long xp=amount*XP[i];
        state.set(path(c,"xp"),Math.min(1000000000L,state.getLong(path(c,"xp"))+xp));String base="weeks."+week()+".";
        state.set(path(c,base+"xp"),Math.min(1000000000L,state.getLong(path(c,base+"xp"))+xp));
        state.set(path(c,base+kind),Math.min(1000000000L,state.getLong(path(c,base+kind))+amount));
        if(missions(c).contains(kind)&&state.getLong(path(c,base+kind))>=TARGETS[i]&&!state.getBoolean(path(c,base+"paid_"+kind))){
            state.set(path(c,base+"paid_"+kind),true);state.set(path(c,"bank"),state.getLong(path(c,"bank"))+getConfig().getLong("mission-prize",2000));log(c,"misión "+kind+" "+week());
        }dirty=true;refreshClan(c);return true;
    }
    final class CollectionsListener implements Listener {
        @EventHandler public void progress(AstralColecciones.ProgressEvent e){
            // E2 ya identifica mascotas, criaturas y bloques. Nunca se usa el sembrado retroactivo.
            if(e.category.equals("mineria")&&(e.statistic.equals("MINE_BLOCK")||e.collection.equals("minas_astrales")))AstralClanes.activity(e.player,"mineria",e.amount);
            if(e.collection.equals("capturas"))AstralClanes.activity(e.player,"pesca",e.amount);
        }
    }
    @EventHandler(priority=EventPriority.MONITOR) public void death(EntityDeathEvent e){
        Player p=e.getEntity().getKiller();if(p==null)return;var tags=e.getEntity().getScoreboardTags();
        if(tags.contains("astral.pet")||tags.contains("astral.no_combat_xp")||e.getEntity() instanceof Tameable t&&t.isTamed())return;
        if(tags.contains("ad.boss.scaled")||tags.contains("astral.jefe"))activity(p,"jefes",1);
    }
    void save(){
        try{Path target=getDataFolder().toPath().resolve("state.yml"),tmp=target.resolveSibling("state.tmp");
            byte[] bytes=state.saveToString().getBytes(StandardCharsets.UTF_8);
            try(FileChannel f=FileChannel.open(tmp,StandardOpenOption.CREATE,StandardOpenOption.TRUNCATE_EXISTING,StandardOpenOption.WRITE)){ByteBuffer b=ByteBuffer.wrap(bytes);while(b.hasRemaining())f.write(b);f.force(true);}
            Files.move(tmp,target,StandardCopyOption.ATOMIC_MOVE,StandardCopyOption.REPLACE_EXISTING);dirty=false;refresh();
        }catch(Exception e){healthy=false;throw new IllegalStateException("Clanes bloqueado: falló guardado durable",e);}
    }
    void log(String c,String text){List<String> log=state.getStringList(path(c,"ledger"));log.add(Instant.now()+" "+text);while(log.size()>200)log.removeFirst();state.set(path(c,"ledger"),log);}
    void transaction(Player p,String c,String description,Runnable action){
        if(!healthy)throw new IllegalArgumentException("Guardado bloqueado. Avisale al dueño.");
        state.set("journal",Map.of("id",UUID.randomUUID().toString(),"player",p.getUniqueId().toString(),"clan",c,"operation",description,"time",Instant.now().toString()));
        state.set("journal.bank-before",state.getLong(path(c,"bank")));
        state.set("journal.inventory-before",Arrays.asList(p.getInventory().getContents()));
        var chest=state.getConfigurationSection(path(c,"chest"));
        if(chest!=null)state.set("journal.chest-before",chest.getValues(false));save();
        try{action.run();p.saveData();log(c,p.getUniqueId()+" "+description);save();state.set("journal",null);save();}
        catch(Exception ex){healthy=false;getLogger().severe("Revisar journal antes de habilitar: "+ex);throw new IllegalArgumentException("Operación detenida. Avisale al dueño; no la repitas.");}
    }
    Economy economy(){var r=Bukkit.getServicesManager().getRegistration(Economy.class);if(r==null)throw new IllegalArgumentException("La economía no está disponible.");return r.getProvider();}
    void bank(Player p,String c,String[] args){
        if(args.length<3){say(p,"Banco: "+state.getLong(path(c,"bank"))+" plata. /clan banco depositar|retirar <cantidad> | registro");return;}
        String op=args[2];if(op.equals("registro")){for(String s:state.getStringList(path(c,"ledger")))say(p,s);return;}
        require(args.length==4,"Usá /clan banco depositar|retirar <cantidad>.");long n;
        try{n=Long.parseLong(args[3]);}catch(Exception e){throw new IllegalArgumentException("Poné una cantidad entera.");}
        require(n>0&&n<=1000000000,"Cantidad fuera de rango (1..1.000.000.000).");long balance=state.getLong(path(c,"bank"));Economy eco=economy();
        if(op.equals("depositar")){require(balance<=1000000000000L-n,"Banco lleno.");require(eco.has(p,n),"No tenés esa plata.");
            transaction(p,c,"depósito +"+n,()->{if(!eco.withdrawPlayer(p,n).transactionSuccess())throw new IllegalStateException("Vault rechazó retiro");state.set(path(c,"bank"),balance+n);});
        }else if(op.equals("retirar")){require(role(c,p.getUniqueId())>=1,"Sólo Líder y Oficial pueden retirar.");require(n<=balance,"No alcanza el banco.");
            transaction(p,c,"retiro -"+n,()->{state.set(path(c,"bank"),balance-n);if(!eco.depositPlayer(p,n).transactionSuccess())throw new IllegalStateException("Vault rechazó depósito");});
        }else throw new IllegalArgumentException("Usá depositar, retirar o registro.");say(p,"Banco actualizado: "+state.getLong(path(c,"bank"))+" plata.");
    }
    void require(boolean ok,String msg){if(!ok)throw new IllegalArgumentException(msg);}
    void say(CommandSender p,String text){p.sendMessage("§6[Clanes] §f"+text);}
    String name(String c){return state.getString(path(c,"name"),c);}
    String tag(Player p){String c=clan(p);return c==null||!enabled(p)?"":state.getString(path(c,"color"),"§7")+"["+state.getString(path(c,"tag"))+ "]§r ";}
    void refresh(){placeholders.clear();for(String c:clans())refreshClan(c);}
    void refreshClan(String c){for(String u:section(c,"members"))placeholders.put(UUID.fromString(u),Map.of(
        "tag",state.getString(path(c,"color"),"§7")+"["+state.getString(path(c,"tag"))+"]§r ","nombre",name(c),"nivel",""+level(c),"banco",""+state.getLong(path(c,"bank")),"miembros",""+section(c,"members").size()));}
    void chat(Player p,String text){String c=clan(p);require(c!=null,"No tenés clan.");for(String u:section(c,"members")){Player other=Bukkit.getPlayer(UUID.fromString(u));if(other!=null&&enabled(other))other.sendMessage("§b[Clan] "+p.getName()+"§7: §f"+text);}}
    public boolean onCommand(CommandSender sender,Command command,String label,String[] args){try{
        String cmd=command.getName();
        if(cmd.equals("clanesinternal")){
            require(sender instanceof ConsoleCommandSender,"Sólo consola.");require(args.length==3,"clanesinternal <jugador> <actividad> <cantidad>");Player p=Bukkit.getPlayerExact(args[0]);require(p!=null,"Jugador desconectado.");require(activity(p,args[1],Long.parseLong(args[2])),"Actividad no aplicada.");return true;
        }
        if(args.length>0&&args[0].equalsIgnoreCase("publico")){
            require(sender.hasPermission("astral.clanes.admin"),"Sin permiso.");require(args.length==2&&Set.of("si","no").contains(args[1]),"/clanes publico si|no");
            publico=args[1].equals("si");getConfig().set("publico",publico);saveConfig();for(Player p:Bukkit.getOnlinePlayers()){permission(p);if(!enabled(p)&&p.getOpenInventory().getTopInventory().getHolder() instanceof View)p.closeInventory();}say(sender,"Público: "+(publico?"sí":"no"));return true;
        }
        require(sender instanceof Player,"Usalo dentro del juego.");Player p=(Player)sender;require(enabled(p),"Sistema en prueba privada.");
        if(cmd.equals("cc")){require(args.length>0,"/cc <mensaje>");chat(p,String.join(" ",args));return true;}
        String op=args.length==0?"menu":args[0].toLowerCase(Locale.ROOT),c=clan(p);rollover();
        if(op.equals("crear")){
            if(args.length==1){open(p,c,"crear",0);return true;}
            require(c==null,"Ya tenés clan.");require(args.length==3,"/clan crear <nombre> <tag>");
            require(args[1].matches("[A-Za-z0-9_]{3,20}")&&args[2].matches("[A-Za-z0-9]{2,5}"),"Nombre: 3–20 letras/números/_; tag: 2–5 letras/números.");
            String id=args[1].toLowerCase(Locale.ROOT);require(!clans().contains(id),"Ese nombre ya existe.");require(clans().stream().noneMatch(x->state.getString(path(x,"tag"),"").equalsIgnoreCase(args[2])),"Ese tag ya existe.");
            Economy eco=economy();long cost=getConfig().getLong("creation-cost",25000);require(eco.has(p,cost),"Crear cuesta "+cost+" plata.");
            transaction(p,id,"crear -"+cost,()->{if(!eco.withdrawPlayer(p,cost).transactionSuccess())throw new IllegalStateException("Vault rechazó cobro");state.set(path(id,"name"),args[1]);state.set(path(id,"tag"),args[2].toUpperCase(Locale.ROOT));state.set(path(id,"xp"),0);state.set(path(id,"bank"),0);member(id,p,2);});say(p,"Creaste "+args[1]+".");return true;
        }
        if(op.equals("lista")||op.equals("ranking")){open(p,c,"lista",0);return true;}
        if(op.equals("aceptar")){
            Invite i=invites.get(p.getUniqueId());require(c==null,"Ya tenés clan.");require(i!=null&&i.until>System.currentTimeMillis()&&clans().contains(i.clan),"No tenés invitación vigente.");
            require(section(i.clan,"members").size()<capacity(i.clan),"El clan está lleno.");member(i.clan,p,0);invites.remove(p.getUniqueId());save();say(p,"Entraste a "+name(i.clan)+".");return true;
        }
        if(op.equals("menu")){open(p,c,c==null?"lista":"menu",0);return true;}
        require(c!=null,"Primero creá un clan o aceptá una invitación.");int rank=role(c,p.getUniqueId());
        switch(op){
            case "info" -> say(p,name(c)+" · Nv. "+level(c)+" · "+section(c,"members").size()+"/"+capacity(c)+" miembros · cofre "+slots(c)+" · +"+silver(p)+"% plata.");
            case "miembros","misiones","nivel","invitar" -> {if(op.equals("invitar")&&args.length==2){require(rank>=1,"Sólo Líder y Oficial invitan.");Player target=Bukkit.getPlayerExact(args[1]);require(target!=null&&enabled(target),"Jugador no disponible.");require(clan(target)==null,"Ese jugador ya tiene clan.");require(section(c,"members").size()<capacity(c),"Clan lleno.");invites.put(target.getUniqueId(),new Invite(c,System.currentTimeMillis()+120000));say(target,p.getName()+" te invitó a "+name(c)+". Abrí /clan menu para aceptar (2 minutos).");say(p,"Invitación enviada.");}else open(p,c,op.equals("invitar")?"crear":op,0);}
            case "banco" -> {if(args.length==1){open(p,c,"banco",0);}else{String[] a=new String[args.length+1];a[0]="clan";System.arraycopy(args,0,a,1,args.length);bank(p,c,a);}}
            case "cofre" -> open(p,c,"cofre",0);
            case "chat" -> {if(args.length>1)chat(p,String.join(" ",Arrays.copyOfRange(args,1,args.length)));else{if(!chatting.remove(p.getUniqueId()))chatting.add(p.getUniqueId());say(p,"Chat de clan: "+chatting.contains(p.getUniqueId()));}}
            case "salir" -> {require(rank<2,"Transferí el liderazgo o disolvé el clan.");remove(c,p.getUniqueId());save();say(p,"Saliste del clan.");}
            case "expulsar","ascender","descender","transferir" -> {
                require(args.length==2,"/clan "+op+" <jugador>");UUID target=section(c,"members").stream().map(UUID::fromString).filter(u->state.getString(path(c,"members."+u+".name"),"").equalsIgnoreCase(args[1])).findFirst().orElse(null);
                require(target!=null&&!target.equals(p.getUniqueId()),"Elegí otro miembro del clan.");int tr=role(c,target);
                require(rank>=1&&rank>tr,"No podés modificar ese rango.");
                if(op.equals("expulsar"))remove(c,target);
                else{require(rank==2,"Sólo el Líder cambia rangos.");if(op.equals("transferir")){state.set(path(c,"members."+target+".rank"),2);state.set(path(c,"members."+p.getUniqueId()+".rank"),1);}
                    else{require(op.equals("ascender")?tr==0:tr==1,"El miembro ya tiene ese rango.");state.set(path(c,"members."+target+".rank"),op.equals("ascender")?1:0);}}
                save();say(p,"Miembros actualizados.");
            }
            case "color" -> {require(rank==2&&args.length==2,"/clan color <gris|verde|azul|oro>");int idx=List.of("gris","verde","azul","oro").indexOf(args[1]);require(idx>=0&&level(c)>=1+idx*5,"Ese color todavía no está desbloqueado.");state.set(path(c,"color"),List.of("§7","§a","§b","§6").get(idx));save();}
            case "disolver" -> {require(rank==2,"Sólo el Líder.");require(args.length==2&&args[1].equals("confirmar"),"Vaciá banco y cofre, después /clan disolver confirmar.");require(state.getLong(path(c,"bank"))==0&&section(c,"chest").isEmpty(),"Primero vaciá banco y cofre.");for(String u:section(c,"members"))remove(c,UUID.fromString(u));state.set("clans."+c,null);invites.entrySet().removeIf(e->e.getValue().clan.equals(c));save();say(p,"Clan disuelto.");}
            default -> say(p,"/clan crear|invitar|aceptar|salir|expulsar|ascender|descender|transferir|disolver|chat|info|lista|ranking|menu|banco|cofre|color");
        }
    }catch(IllegalArgumentException e){say(sender,e.getMessage());}catch(Exception e){getLogger().severe("Error de clanes: "+e);say(sender,"Operación bloqueada. Avisale al dueño.");}return true;}
    void member(String c,Player p,int rank){members.put(p.getUniqueId(),c);state.set(path(c,"members."+p.getUniqueId()+".rank"),rank);state.set(path(c,"members."+p.getUniqueId()+".name"),p.getName());}
    void remove(String c,UUID u){Player p=Bukkit.getPlayer(u);if(p!=null&&p.getOpenInventory().getTopInventory().getHolder() instanceof View)p.closeInventory();members.remove(u);chatting.remove(u);state.set(path(c,"members."+u),null);}
    private static String fmt(long n){return String.format(Locale.GERMAN,"%,d",n);}
    ItemStack uiBtn(String model,String title,String... lore){
        ItemStack i=new ItemStack(Material.PAPER);var m=i.getItemMeta();
        var ser=net.kyori.adventure.text.serializer.legacy.LegacyComponentSerializer.legacySection();
        m.setItemModel(NamespacedKey.fromString(model));
        m.displayName(ser.deserialize(title).decoration(net.kyori.adventure.text.format.TextDecoration.ITALIC,false));
        m.lore(Arrays.stream(lore).map(s->ser.deserialize(s).decoration(net.kyori.adventure.text.format.TextDecoration.ITALIC,false)).toList());
        i.setItemMeta(m);return i;
    }
    ItemStack headItem(OfflinePlayer op,String title,String... lore){
        ItemStack i=new ItemStack(Material.PLAYER_HEAD);
        var m=(org.bukkit.inventory.meta.SkullMeta)i.getItemMeta();
        var ser=net.kyori.adventure.text.serializer.legacy.LegacyComponentSerializer.legacySection();
        m.setOwningPlayer(op);
        m.displayName(ser.deserialize(title).decoration(net.kyori.adventure.text.format.TextDecoration.ITALIC,false));
        m.lore(Arrays.stream(lore).map(s->ser.deserialize(s).decoration(net.kyori.adventure.text.format.TextDecoration.ITALIC,false)).toList());
        i.setItemMeta(m);return i;
    }
    void btn(View v,int slot,String model,String title,String action,String... lore){v.inv.setItem(slot,uiBtn(model,title,lore));if(action!=null)v.actions.put(slot,action);}
    void bankMove(Player p,String c,boolean dep,long rawAmount){
        long bal=state.getLong(path(c,"bank"));Economy eco=economy();
        long maxOp=1000000000L; // mismo tope que el banco personal (1.000M por operación)
        long amt=Math.min(rawAmount,maxOp);
        if(dep){
            long have=(long)Math.floor(eco.getBalance(p));
            long space=1000000000000L-bal;
            amt=Math.min(amt,Math.min(have,space));
            require(amt>=1,"No tenés plata suficiente para depositar.");
            final long finalAmt=amt;
            transaction(p,c,"depósito +"+finalAmt,()->{if(!eco.withdrawPlayer(p,finalAmt).transactionSuccess())throw new IllegalStateException("Vault rechazó retiro");state.set(path(c,"bank"),bal+finalAmt);});
            say(p,"Depositaste §a"+fmt(finalAmt)+"$ §fal banco del clan (Saldo: §6"+fmt(state.getLong(path(c,"bank")))+"$§f).");
        }else{
            require(role(c,p.getUniqueId())>=1,"Sólo Líder y Oficial pueden retirar.");
            amt=Math.min(amt,bal);
            require(amt>=1,"No hay saldo suficiente en el banco del clan.");
            final long finalAmt=amt;
            transaction(p,c,"retiro -"+finalAmt,()->{state.set(path(c,"bank"),bal-finalAmt);if(!eco.depositPlayer(p,finalAmt).transactionSuccess())throw new IllegalStateException("Vault rechazó depósito");});
            say(p,"Retiraste §e"+fmt(finalAmt)+"$ §fdel banco del clan (Saldo: §6"+fmt(state.getLong(path(c,"bank")))+"$§f).");
        }
    }
    void open(Player p,String c,String kind,int page){
        require(enabled(p),"Sistema privado.");p.closeInventory();
        if(kind.equals("cofre")){require(c!=null,"No tenés clan.");require(!locks.containsKey(c),"Otro miembro está usando el cofre.");locks.put(c,p.getUniqueId());}
        String fontKey=switch(kind){
            case "lista" -> "r_clanes";
            case "banco","registro" -> "r_banco_clan";
            case "crear" -> "r_crear_clan";
            default -> "r_mi_clan";
        };
        View v=new View(c,kind,page);
        Component title=kind.equals("cofre")?Component.text("Cofre · "+name(c)):
            Component.text(R_TITLE,net.kyori.adventure.text.format.NamedTextColor.WHITE).font(Key.key("astral",fontKey));
        v.inv=Bukkit.createInventory(v,kind.equals("cofre")?slots(c):54,title);
        if(kind.equals("cofre")){for(String slot:section(c,"chest"))v.inv.setItem(Integer.parseInt(slot),state.getItemStack(path(c,"chest."+slot)));p.openInventory(v.inv);return;}

        if(kind.equals("lista")){
            List<String> all=new ArrayList<>(ranking(week()));
            for(String x:clans())if(!all.contains(x))all.add(x);
            int totalPages=Math.max(1,(all.size()+11)/12);page=Math.max(0,Math.min(page,totalPages-1));
            for(int i=0;i<12&&page*12+i<all.size();i++){
                String id=all.get(page*12+i);int slot=(i<6?10+i:28+(i-6));
                btn(v,slot,"astral:items_expansion/menu/clan_estandarte",
                    state.getString(path(id,"color"),"§a")+"["+state.getString(path(id,"tag"))+"] §f§l"+name(id),
                    null,"§7Nivel: §e"+level(id)+" §7· Miembros: §f"+section(id,"members").size()+"/"+capacity(id),
                    "§7XP semanal: §b"+fmt(state.getLong(path(id,"weeks."+week()+".xp"))));
            }
            btn(v,45,"astral:ui_r/volver","§e§lVolver",c!=null?"open:menu":"back_menu",c!=null?"§7Volver a Mi Clan":"§7Volver al Menú Astral");
            if(page>0)btn(v,47,"astral:ui_r/anterior","§b§lAnterior","lista:"+(page-1),"§7Página "+page+"/"+totalPages);
            if(c==null){
                btn(v,49,"astral:ui_r/crear_clan","§a§lCrear clan / Invitaciones","open:crear","§7Creá tu clan (25.000$) o aceptá una invitación.");
            }else{
                btn(v,48,"astral:items_expansion/menu/clan_estandarte","§a§lMi Clan ("+name(c)+")","open:menu","§7Ir a tu panel de Mi Clan.");
                btn(v,50,"astral:ui_r/crear_clan","§a§lInvitar jugadores","open:crear","§7Invitá jugadores conectados a tu clan.");
            }
            if(page+1<totalPages)btn(v,51,"astral:ui_r/siguiente","§b§lSiguiente","lista:"+(page+1),"§7Página "+(page+2)+"/"+totalPages);
            btn(v,53,"astral:ui_r/cerrar","§c§lCerrar","close");
            p.openInventory(v.inv);return;
        }

        if(kind.equals("banco")){
            require(c!=null,"No tenés clan.");
            long bal=state.getLong(path(c,"bank"));
            long own=0;try{own=(long)Math.floor(economy().getBalance(p));}catch(Exception ignored){}
            boolean canWithdraw=role(c,p.getUniqueId())>=1;
            btn(v,4,"astral:ui_r/banco","§6§lSaldo del Clan: "+fmt(bal)+"$",null,
                "§7Tu saldo personal: §e"+fmt(own)+"$",
                "§7Tope por operación: §f1.000.000.000$",
                canWithdraw?"§aTu rango puede depositar y retirar.":"§eTu rango sólo puede depositar.");
            // Depositar (fila 1: 10k, 100k, 1M, Mitad, Todo, Otra)
            btn(v,10,"astral:ui_r/depositar","§a§lDepositar 10k","dep:10000","§7Deposita 10.000$ de tu saldo.");
            btn(v,11,"astral:ui_r/depositar","§a§lDepositar 100k","dep:100000","§7Deposita 100.000$ de tu saldo.");
            btn(v,12,"astral:ui_r/depositar","§a§lDepositar 1M","dep:1000000","§7Deposita 1.000.000$ de tu saldo.");
            btn(v,13,"astral:ui_r/mitad","§a§lDepositar Mitad","dep:mitad","§7Deposita el 50% de tu saldo (§e"+fmt(own/2)+"$§7).");
            btn(v,14,"astral:ui_r/todo","§a§lDepositar Todo","dep:todo","§7Deposita todo tu saldo (tope 1.000M).");
            btn(v,15,"astral:ui_r/otra","§a§lDepositar otra cantidad","prompt:bank_dep","§7Escribí el monto en el chat (o cancelar).");
            // Registro (fila 2 col 7 = slot 25)
            btn(v,25,"astral:ui_r/registro","§e§lRegistro de movimientos","open:registro","§7Ver últimos movimientos del banco.");
            // Retirar (fila 3: 10k, 100k, 1M, Mitad, Todo, Otra — con candado si es miembro raso)
            String rMod=canWithdraw?"astral:ui_r/retirar":"astral:ui_r/candado";
            String rHint=canWithdraw?"§e» Clic para retirar":"§cRequiere rango Oficial o Líder";
            btn(v,28,rMod,"§6§lRetirar 10k",canWithdraw?"ret:10000":null,rHint);
            btn(v,29,rMod,"§6§lRetirar 100k",canWithdraw?"ret:100000":null,rHint);
            btn(v,30,rMod,"§6§lRetirar 1M",canWithdraw?"ret:1000000":null,rHint);
            btn(v,31,canWithdraw?"astral:ui_r/mitad":"astral:ui_r/candado","§6§lRetirar Mitad",canWithdraw?"ret:mitad":null,canWithdraw?"§7Retira el 50% del banco (§6"+fmt(bal/2)+"$§7).":rHint);
            btn(v,32,canWithdraw?"astral:ui_r/todo":"astral:ui_r/candado","§6§lRetirar Todo",canWithdraw?"ret:todo":null,canWithdraw?"§7Retira todo el banco (tope 1.000M).":rHint);
            btn(v,33,canWithdraw?"astral:ui_r/otra":"astral:ui_r/candado","§6§lRetirar otra cantidad",canWithdraw?"prompt:bank_ret":null,canWithdraw?"§7Escribí el monto en el chat (o cancelar).":rHint);
            btn(v,45,"astral:ui_r/volver","§e§lVolver","open:menu","§7Volver a Mi Clan");
            btn(v,53,"astral:ui_r/cerrar","§c§lCerrar","close");
            p.openInventory(v.inv);return;
        }

        if(kind.equals("registro")){
            require(c!=null,"No tenés clan.");
            List<String> log=new ArrayList<>(state.getStringList(path(c,"ledger")));
            Collections.reverse(log);
            for(int i=0;i<21&&i<log.size();i++){
                btn(v,10+(i/7)*9+(i%7),"astral:ui_r/registro","§eMovimiento #"+(i+1),null,"§f"+log.get(i));
            }
            btn(v,45,"astral:ui_r/volver","§e§lVolver","open:banco","§7Volver al Banco del Clan");
            btn(v,53,"astral:ui_r/cerrar","§c§lCerrar","close");
            p.openInventory(v.inv);return;
        }

        if(kind.equals("crear")){
            if(c==null){
                String dn=draftNames.getOrDefault(p.getUniqueId(),"(sin elegir)");
                String dt=draftTags.getOrDefault(p.getUniqueId(),"(sin elegir)");
                btn(v,2,"astral:ui_r/nombre","§e§lNombre: §f"+dn,"prompt:clan_name","§73–20 letras, números o _.","§e» Clic para escribir el nombre en chat");
                btn(v,6,"astral:ui_r/tag","§e§lTag: §f"+dt,"prompt:clan_tag","§72–5 letras o números.","§e» Clic para escribir el tag en chat");
                boolean ready=draftNames.containsKey(p.getUniqueId())&&draftTags.containsKey(p.getUniqueId());
                long cost=getConfig().getLong("creation-cost",25000);
                btn(v,13,ready?"astral:ui_r/crear_clan":"astral:ui_r/candado",
                    ready?"§a§lCrear clan ahora":"§7Completá Nombre y Tag",
                    ready?"do_create":null,"§7Costo: §6"+fmt(cost)+"$","§7Nombre: §f"+dn+" §7· Tag: §f"+dt);
                Invite invObj=invites.get(p.getUniqueId());
                if(invObj!=null&&invObj.until>System.currentTimeMillis()&&clans().contains(invObj.clan)){
                    btn(v,29,"astral:ui_r/misiones_clan","§a§lInvitación de "+name(invObj.clan),null,"§7Te invitaron a unirte a este clan.");
                    btn(v,38,"astral:ui_r/aceptar","§a§lAceptar invitación","do_accept","§e» Clic para unirte ahora");
                    btn(v,42,"astral:ui_r/rechazar","§c§lRechazar invitación","do_reject","§7Descarta la invitación pendiente.");
                }else{
                    btn(v,29,"astral:ui_r/candado","§7Sin invitaciones pendientes",null,"§7Cuando otro clan te invite aparecerá acá.");
                }
            }else{
                int r=role(c,p.getUniqueId());
                List<Player> candidates=new ArrayList<>();
                for(Player q:Bukkit.getOnlinePlayers())if(!q.getUniqueId().equals(p.getUniqueId())&&enabled(q)&&clan(q)==null)candidates.add(q);
                int totalPages=Math.max(1,(candidates.size()+6)/7);page=Math.max(0,Math.min(page,totalPages-1));
                for(int i=0;i<7&&page*7+i<candidates.size();i++){
                    Player q=candidates.get(page*7+i);
                    v.inv.setItem(19+i,headItem(q,"§a§l"+q.getName(),r>=1?"§e» Clic para invitar a "+name(c):"§cSólo Líder y Oficial invitan."));
                    if(r>=1)v.actions.put(19+i,"inv:"+q.getName());
                }
                if(candidates.isEmpty())btn(v,22,"astral:ui_r/miembros","§7No hay jugadores sin clan conectados",null);
                if(page+1<totalPages)btn(v,49,"astral:ui_r/siguiente","§b§lSiguiente","crear:"+(page+1));
            }
            btn(v,45,"astral:ui_r/volver","§e§lVolver",c!=null?"open:menu":"open:lista","§7Volver");
            btn(v,53,"astral:ui_r/cerrar","§c§lCerrar","close");
            p.openInventory(v.inv);return;
        }

        if(kind.equals("miembros")){
            require(c!=null,"No tenés clan.");
            List<String> users=new ArrayList<>(section(c,"members"));
            int myRank=role(c,p.getUniqueId());
            int totalPages=Math.max(1,(users.size()+13)/14);page=Math.max(0,Math.min(page,totalPages-1));
            for(int i=0;i<14&&page*14+i<users.size();i++){
                UUID uid=UUID.fromString(users.get(page*14+i));
                int tr=role(c,uid);String nm=state.getString(path(c,"members."+uid+".name"),"Miembro");
                String rName=List.of("Miembro","Oficial","Líder").get(tr);
                List<String> ls=new ArrayList<>(List.of("§7Rango: §e"+rName));
                if(myRank==2&&!uid.equals(p.getUniqueId()))ls.add("§aClic izq: "+(tr==0?"Ascender a Oficial":"Descender a Miembro"));
                if(myRank>=1&&myRank>tr&&!uid.equals(p.getUniqueId()))ls.add("§cShift + clic der: Expulsar");
                int slot=10+(i/7)*9+(i%7);
                v.inv.setItem(slot,headItem(Bukkit.getOfflinePlayer(uid),"§f§l"+nm,ls.toArray(String[]::new)));
                v.actions.put(slot,"mem:"+uid);
            }
            btn(v,45,"astral:ui_r/volver","§e§lVolver","open:menu","§7Volver a Mi Clan");
            if(page>0)btn(v,48,"astral:ui_r/anterior","§b§lAnterior","miembros:"+(page-1));
            if(page+1<totalPages)btn(v,50,"astral:ui_r/siguiente","§b§lSiguiente","miembros:"+(page+1));
            btn(v,53,"astral:ui_r/cerrar","§c§lCerrar","close");
            p.openInventory(v.inv);return;
        }

        if(kind.equals("misiones")){
            require(c!=null,"No tenés clan.");
            int j=0;
            for(String k:missions(c)){
                int idx=List.of(ACTIVITIES).indexOf(k);
                long cur=state.getLong(path(c,"weeks."+week()+"."+k)),goal=TARGETS[idx];
                btn(v,11+j*2,"astral:ui_r/misiones_clan","§e§lMisión: "+k,null,
                    "§fProgreso: "+(cur>=goal?"§a":"§e")+cur+"/"+goal,
                    "§6Premio al banco: "+fmt(getConfig().getLong("mission-prize",2000))+"$",
                    "§7Cambian cada lunes 05:00 AR.");
                j++;
            }
            btn(v,45,"astral:ui_r/volver","§e§lVolver","open:menu","§7Volver a Mi Clan");
            btn(v,53,"astral:ui_r/cerrar","§c§lCerrar","close");
            p.openInventory(v.inv);return;
        }

        // Vista principal Mi Clan (ref 06-mi-clan)
        if(c==null){open(p,null,"lista",0);return;}
        btn(v,4,"astral:items_expansion/menu/clan_estandarte",
            state.getString(path(c,"color"),"§a")+"["+state.getString(path(c,"tag"))+"] §f§l"+name(c),
            null,"§7Nivel §e"+level(c)+" §7· XP §b"+fmt(state.getLong(path(c,"xp"))),
            "§7Bonus plata: §a+"+silver(p)+"%");
        btn(v,10,"astral:ui_r/banco","§6§lBanco del Clan","open:banco","§7Saldo: §6"+fmt(state.getLong(path(c,"bank")))+"$","§e» Clic para depositar / retirar");
        btn(v,12,"astral:ui_r/cofre_clan","§e§lCofre compartido","cofre","§7"+slots(c)+" espacios · un miembro a la vez","§e» Clic para abrir");
        btn(v,14,"astral:ui_r/misiones_clan","§b§lMisiones semanales","open:misiones","§73 misiones compartidas cada semana.","§e» Clic para ver progreso");
        btn(v,16,"astral:ui_r/nivel_clan","§a§lNivel "+level(c),"cycle_color",
            "§7Siguiente: "+(level(c)==20?"§a¡Máximo!":fmt(threshold(level(c)+1))+" XP"),
            "§7Bonus: §a+"+silver(p)+"% plata · Cofre "+slots(c)+" slots",
            role(c,p.getUniqueId())==2?"§e» Clic para cambiar color del tag":"");
        btn(v,29,"astral:ui_r/miembros","§b§lMiembros ("+section(c,"members").size()+"/"+capacity(c)+")","open:miembros","§7Ver y gestionar miembros del clan.","§e» Clic para abrir");
        btn(v,31,"astral:ui_r/ranking","§6§lRanking y Clanes","open:lista","§7Ver lista y ranking semanal de clanes.","§e» Clic para ver");
        btn(v,33,"astral:ui_r/invitar","§a§lInvitar jugadores","open:crear","§7Invitá jugadores conectados con un clic.","§e» Clic para abrir");
        btn(v,45,"astral:ui_r/volver","§e§lVolver","back_menu","§7Volver al Menú Astral");
        btn(v,49,"astral:items_expansion/menu/clan_estandarte","§b§lChat del Clan: "+(chatting.contains(p.getUniqueId())?"§aON":"§7OFF"),"chat","§7Clic para alternar chat del clan.");
        btn(v,53,"astral:ui_r/cerrar","§c§lCerrar","close");
        p.openInventory(v.inv);
    }
    @EventHandler(priority=EventPriority.HIGHEST) public void click(InventoryClickEvent e){
        if(!(e.getView().getTopInventory().getHolder() instanceof View v))return;e.setCancelled(true);
        if(!(e.getWhoClicked() instanceof Player p)||!enabled(p)||!Objects.equals(v.clan,clan(p)))return;
        if(!v.kind.equals("cofre")){
            String action=v.actions.get(e.getRawSlot());
            if(action==null)return;
            boolean shiftRight=e.isShiftClick()&&e.isRightClick();
            Bukkit.getScheduler().runTask(this,()->{
                if(!enabled(p)||!Objects.equals(v.clan,clan(p)))return;
                try{
                    if(action.equals("close"))p.closeInventory();
                    else if(action.equals("back_menu")){p.closeInventory();p.performCommand("menu");}
                    else if(action.equals("cofre"))open(p,v.clan,"cofre",0);
                    else if(action.equals("chat")){if(!chatting.remove(p.getUniqueId()))chatting.add(p.getUniqueId());say(p,"Chat de clan: "+(chatting.contains(p.getUniqueId())?"activado":"desactivado"));open(p,v.clan,"menu",0);}
                    else if(action.startsWith("open:"))open(p,v.clan,action.substring(5),0);
                    else if(action.startsWith("lista:"))open(p,v.clan,"lista",Integer.parseInt(action.substring(6)));
                    else if(action.startsWith("crear:"))open(p,v.clan,"crear",Integer.parseInt(action.substring(6)));
                    else if(action.startsWith("miembros:"))open(p,v.clan,"miembros",Integer.parseInt(action.substring(9)));
                    else if(action.startsWith("dep:")){
                        String val=action.substring(4);
                        long own=(long)Math.floor(economy().getBalance(p));
                        long amt=val.equals("todo")?own:val.equals("mitad")?own/2:Long.parseLong(val);
                        bankMove(p,v.clan,true,amt);open(p,v.clan,"banco",0);
                    }else if(action.startsWith("ret:")){
                        String val=action.substring(4);
                        long bal=state.getLong(path(v.clan,"bank"));
                        long amt=val.equals("todo")?bal:val.equals("mitad")?bal/2:Long.parseLong(val);
                        bankMove(p,v.clan,false,amt);open(p,v.clan,"banco",0);
                    }else if(action.startsWith("prompt:")){
                        String kind=action.substring(7);prompts.put(p.getUniqueId(),kind);p.closeInventory();
                        say(p,switch(kind){
                            case "bank_dep" -> "Escribí en el chat cuánto querés §adepositar §f(o §ecancelar§f).";
                            case "bank_ret" -> "Escribí en el chat cuánto querés §6retirar §f(o §ecancelar§f).";
                            case "clan_name" -> "Escribí en el chat el §enombre §fdel clan (3–20 letras/números/_, o §ecancelar§f).";
                            default -> "Escribí en el chat el §etag §fdel clan (2–5 letras/números, o §ecancelar§f).";
                        });
                    }else if(action.equals("do_create")){
                        String nm=draftNames.get(p.getUniqueId()),tg=draftTags.get(p.getUniqueId());
                        require(nm!=null&&tg!=null,"Elegí nombre y tag primero.");
                        p.performCommand("clan crear "+nm+" "+tg);
                        if(clan(p)!=null){draftNames.remove(p.getUniqueId());draftTags.remove(p.getUniqueId());open(p,clan(p),"menu",0);}
                    }else if(action.equals("do_accept")){p.performCommand("clan aceptar");if(clan(p)!=null)open(p,clan(p),"menu",0);}
                    else if(action.equals("do_reject")){invites.remove(p.getUniqueId());say(p,"Invitación rechazada.");open(p,null,"crear",0);}
                    else if(action.startsWith("inv:")){p.performCommand("clan invitar "+action.substring(4));open(p,v.clan,"crear",v.page);}
                    else if(action.equals("cycle_color")&&role(v.clan,p.getUniqueId())==2){
                        List<String> codes=List.of("§7","§a","§b","§6"),names=List.of("gris","verde","azul","oro");
                        int cur=Math.max(0,codes.indexOf(state.getString(path(v.clan,"color"),"§7")));
                        int unlocked=Math.min(4,1+(level(v.clan)-1)/5);
                        int next=(cur+1)%unlocked;
                        state.set(path(v.clan,"color"),codes.get(next));save();say(p,"Color del clan cambiado a "+names.get(next)+".");open(p,v.clan,"menu",0);
                    }else if(action.startsWith("mem:")){
                        UUID uid=UUID.fromString(action.substring(4));int myR=role(v.clan,p.getUniqueId()),tR=role(v.clan,uid);
                        String nm=state.getString(path(v.clan,"members."+uid+".name"),"");
                        if(shiftRight&&myR>=1&&myR>tR&&!uid.equals(p.getUniqueId())){remove(v.clan,uid);save();say(p,"Expulsaste a "+nm+".");open(p,v.clan,"miembros",v.page);}
                        else if(myR==2&&!uid.equals(p.getUniqueId())&&tR<2){state.set(path(v.clan,"members."+uid+".rank"),tR==0?1:0);save();say(p,"Rango de "+nm+" actualizado.");open(p,v.clan,"miembros",v.page);}
                    }
                }catch(IllegalArgumentException ex){say(p,ex.getMessage());}
            });return;
        }
        if(!Objects.equals(locks.get(v.clan),p.getUniqueId())||e.getCursor()!=null&&!e.getCursor().isEmpty())return;
        if(e.getClick()!=ClickType.LEFT&&e.getClick()!=ClickType.RIGHT&&e.getClick()!=ClickType.SHIFT_LEFT&&e.getClick()!=ClickType.SHIFT_RIGHT)return;
        int raw=e.getRawSlot();if(raw<0||raw>=e.getView().countSlots())return;
        Inventory source=raw<v.inv.getSize()?v.inv:p.getInventory(),dest=source==v.inv?p.getInventory():v.inv;
        int slot=source==v.inv?raw:e.getSlot();ItemStack item=source.getItem(slot);if(item==null||item.isEmpty())return;
        ItemStack transfer=item.clone();transfer.setAmount(e.getClick()==ClickType.RIGHT?1:item.getAmount());
        int remaining=transfer.getAmount();for(int s=0;s<dest.getSize();s++){if(dest==p.getInventory()&&s>=36)break;ItemStack at=dest.getItem(s);remaining-=at==null||at.isEmpty()?transfer.getMaxStackSize():(at.isSimilar(transfer)?Math.max(0,at.getMaxStackSize()-at.getAmount()):0);}
        if(remaining>0){say(p,"No hay espacio para ese stack.");return;}
        try{transaction(p,v.clan,"cofre "+(source==v.inv?"retirar ":"depositar ")+transfer.getAmount()+" "+item.getType(),()->{
            ItemStack rest=item.clone();rest.setAmount(item.getAmount()-transfer.getAmount());source.setItem(slot,rest.getAmount()==0?null:rest);
            if(!dest.addItem(transfer).isEmpty())throw new IllegalStateException("Espacio cambió");
            state.set(path(v.clan,"chest"),null);for(int s=0;s<v.inv.getSize();s++){ItemStack it=v.inv.getItem(s);if(it!=null&&!it.isEmpty())state.set(path(v.clan,"chest."+s),it);}
        });}catch(IllegalArgumentException ex){say(p,ex.getMessage());p.closeInventory();}
    }
    @EventHandler public void drag(InventoryDragEvent e){if(e.getView().getTopInventory().getHolder() instanceof View)e.setCancelled(true);}
    @EventHandler public void close(InventoryCloseEvent e){if(e.getInventory().getHolder() instanceof View v&&v.kind.equals("cofre"))locks.remove(v.clan,e.getPlayer().getUniqueId());}
    @EventHandler public void join(PlayerJoinEvent e){permission(e.getPlayer());String c=clan(e.getPlayer());if(c!=null)state.set(path(c,"members."+e.getPlayer().getUniqueId()+".name"),e.getPlayer().getName());}
    @EventHandler public void quit(PlayerQuitEvent e){Player p=e.getPlayer();p.closeInventory();var a=permissions.remove(p.getUniqueId());if(a!=null)p.removeAttachment(a);chatting.remove(p.getUniqueId());prompts.remove(p.getUniqueId());draftNames.remove(p.getUniqueId());draftTags.remove(p.getUniqueId());}
    @EventHandler public void world(PlayerChangedWorldEvent e){if(e.getPlayer().getOpenInventory().getTopInventory().getHolder() instanceof View)e.getPlayer().closeInventory();}
    @EventHandler(priority=EventPriority.HIGHEST,ignoreCancelled=true) public void chat(org.bukkit.event.player.AsyncPlayerChatEvent e){
        Player p=e.getPlayer();
        String pr=prompts.remove(p.getUniqueId());
        if(pr!=null){
            e.setCancelled(true);
            String msg=e.getMessage().trim();
            Bukkit.getScheduler().runTask(this,()->{
                if(!enabled(p))return;
                if(msg.equalsIgnoreCase("cancelar")){say(p,"Operación cancelada.");open(p,clan(p),pr.startsWith("bank_")?"banco":"crear",0);return;}
                try{
                    if(pr.equals("bank_dep")||pr.equals("bank_ret")){
                        String clean=msg.replace(".","").replace(",","").replace("$","").replace(" ","");
                        long n=Long.parseLong(clean);
                        bankMove(p,clan(p),pr.equals("bank_dep"),n);
                        open(p,clan(p),"banco",0);
                    }else if(pr.equals("clan_name")){
                        require(msg.matches("[A-Za-z0-9_]{3,20}"),"Nombre inválido (3–20 letras/números/_).");
                        draftNames.put(p.getUniqueId(),msg);open(p,null,"crear",0);
                    }else if(pr.equals("clan_tag")){
                        require(msg.matches("[A-Za-z0-9]{2,5}"),"Tag inválido (2–5 letras/números).");
                        draftTags.put(p.getUniqueId(),msg.toUpperCase(Locale.ROOT));open(p,null,"crear",0);
                    }
                }catch(NumberFormatException ex){say(p,"Poné una cantidad entera válida.");open(p,clan(p),"banco",0);}
                catch(IllegalArgumentException ex){say(p,ex.getMessage());open(p,clan(p),pr.startsWith("bank_")?"banco":"crear",0);}
            });
            return;
        }
        // No se modifica el formato global de nonchat; sólo el canal explícitamente elegido.
        if(!chatting.contains(p.getUniqueId()))return;e.setCancelled(true);String text=e.getMessage();Bukkit.getScheduler().runTask(this,()->{if(enabled(p)&&clan(p)!=null)chat(p,text);});
    }
    @EventHandler(priority=EventPriority.HIGHEST,ignoreCancelled=true) public void pvp(EntityDamageByEntityEvent e){
        if(!(e.getEntity() instanceof Player victim)||!victim.getWorld().getName().equals("world")||!enabled(victim)||excluded(victim))return;
        Entity source=e.getDamageSource().getCausingEntity();if(!(source instanceof Player p)||!enabled(p)||excluded(p))return;
        String c=clan(p);if(c!=null&&c.equals(clan(victim)))e.setCancelled(true);
    }
    public final class Papi extends me.clip.placeholderapi.expansion.PlaceholderExpansion {
        public String getIdentifier(){return "astralclan";}public String getAuthor(){return "AstralRPG";}public String getVersion(){return "1.0.0";}public boolean persist(){return true;}
        public String onPlaceholderRequest(Player p,String key){if(p==null||!enabled(p)||key.equals("tag")&&!publico)return "";return placeholders.getOrDefault(p.getUniqueId(),Map.of()).getOrDefault(key,"");}
    }
    public static final class SilverExpression extends SimpleExpression<Number> {
        Expression<Player> player;
        @SuppressWarnings("unchecked") public boolean init(Expression<?>[] e,int m,Kleenean k,SkriptParser.ParseResult r){player=(Expression<Player>)e[0];return true;}
        protected Number[] get(Event e){Player p=player.getSingle(e);return new Number[]{p==null||instance==null?0:instance.silver(p)};}
        public boolean isSingle(){return true;}public Class<? extends Number> getReturnType(){return Number.class;}public String toString(Event e,boolean d){return "plata de clan";}
    }
}
