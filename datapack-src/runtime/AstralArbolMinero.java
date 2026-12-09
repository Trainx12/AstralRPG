package astral;

import java.nio.file.*;
import java.util.*;
import java.util.concurrent.*;
import org.bukkit.*;
import org.bukkit.block.Block;
import org.bukkit.command.*;
import org.bukkit.configuration.file.YamlConfiguration;
import org.bukkit.entity.*;
import org.bukkit.event.*;
import org.bukkit.event.block.*;
import org.bukkit.event.player.*;
import org.bukkit.event.inventory.*;
import org.bukkit.inventory.*;
import org.bukkit.permissions.PermissionAttachment;
import org.bukkit.plugin.java.JavaPlugin;
import net.kyori.adventure.text.Component;
import net.kyori.adventure.key.Key;
import net.kyori.adventure.text.serializer.legacy.LegacyComponentSerializer;
import net.milkbowl.vault.economy.Economy;
import dev.aurelium.auraskills.api.AuraSkillsApi;
import dev.aurelium.auraskills.api.skill.Skills;
import ch.njol.skript.Skript;
import ch.njol.skript.lang.*;
import ch.njol.skript.lang.util.SimpleExpression;
import ch.njol.util.Kleenean;

/** E3. La mina conserva la autoridad sobre bloques, pagos y procedencia de drops. */
public final class AstralArbolMinero extends JavaPlugin implements Listener {
    static AstralArbolMinero instance;
    public record Node(String id,String name,String branch,int slot,int max,int unlock,String parent,String effect) {}
    final List<Node> nodes=new ArrayList<>();
    final Map<UUID,State> states=new HashMap<>();
    final Map<UUID,PermissionAttachment> access=new HashMap<>();
    final Set<UUID> busy=new HashSet<>();
    final Set<BlockDisplay> eyeMarks=new HashSet<>();
    final ExecutorService io=Executors.newSingleThreadExecutor();
    volatile boolean stopping;
    boolean publico;
    int saveCycle;
    public static final long[] THRESHOLDS={0,1000,5000,15000,40000,100000,250000,600000,1500000,4000000};
    static final class State {
        long powder,spent,next,until; double progress,fraction; boolean seeded; String active="";
        final Map<String,Integer> levels=new HashMap<>();
    }
    static final class View implements InventoryHolder {
        public Inventory getInventory(){return null;}
    }
    public void onEnable(){
        instance=this;saveDefaultConfig();publico=getConfig().getBoolean("publico",false);
        var section=getConfig().getConfigurationSection("nodes");
        for(String id:section.getKeys(false)){var c=section.getConfigurationSection(id);nodes.add(new Node(id,c.getString("name"),c.getString("branch"),c.getInt("slot"),c.getInt("max"),c.getInt("unlock"),c.getString("parent",""),c.getString("effect")));}
        Skript.registerExpression(Value.class,Number.class,ExpressionType.COMBINED,"astral mining %string% of %player%");
        Skript.registerEffect(Count.class,"astral mining count %number% for %player%");
        Bukkit.getPluginManager().registerEvents(this,this);
        Bukkit.getOnlinePlayers().forEach(this::load);
        Bukkit.getScheduler().runTaskTimer(this,()->{saveCycle++;for(Player p:Bukkit.getOnlinePlayers()){refresh(p);if(saveCycle%12==0)save(p.getUniqueId());}},100,100);
    }
    public boolean allowed(Player p){return publico||p.getUniqueId().toString().equals("20e59728-e27a-35f1-9062-ab65fa0453b8")||p.getName().equalsIgnoreCase("ByTrainx");}
    public boolean enabled(Player p){return allowed(p)&&states.containsKey(p.getUniqueId())&&p.hasPermission("astral.colecciones.ver");}
    boolean miningWorld(Player p){return getConfig().getStringList("mining-worlds").contains(p.getWorld().getName());}
    void permission(Player p){access.computeIfAbsent(p.getUniqueId(),k->p.addAttachment(this)).setPermission("astral.arbolminero.ver",enabled(p));}
    Path file(UUID id){return getDataFolder().toPath().resolve("players").resolve(id+".yml");}
    void load(Player p){
        UUID id=p.getUniqueId();io.execute(()->{State s=new State();Exception failure=null;
            try{if(Files.exists(file(id))){var y=new YamlConfiguration();y.load(file(id).toFile());s.powder=y.getLong("powder");s.spent=y.getLong("spent");s.seeded=y.getBoolean("seeded");s.progress=y.getDouble("progress");s.fraction=y.getDouble("fraction");s.active=y.getString("active","");s.next=y.getLong("cooldown");var c=y.getConfigurationSection("levels");if(c!=null)for(String k:c.getKeys(false))s.levels.put(k,c.getInt(k));validate(s);}}
            catch(Exception ex){failure=ex;}
            final Exception error=failure;if(stopping)return;
            Bukkit.getScheduler().runTask(this,()->{if(!p.isOnline()||Bukkit.getPlayer(id)!=p)return;if(error!=null){getLogger().severe("E3 bloqueado por datos invalidos de "+id+": "+error);return;}states.put(id,s);refresh(p);});
        });
    }
    void validate(State s){
        if(s.powder<0||s.spent<0||!Double.isFinite(s.progress)||s.progress<0||!Double.isFinite(s.fraction)||s.fraction<0||s.fraction>=1)throw new IllegalArgumentException("saldo/progreso invalido");
        for(var e:s.levels.entrySet()){Node n=node(e.getKey());if(n==null||e.getValue()<0||e.getValue()>n.max)throw new IllegalArgumentException("nodo invalido");}
        if(!s.active.isEmpty()&&(node(s.active)==null||!node(s.active).branch.equals("Activas")||s.levels.getOrDefault(s.active,0)==0))throw new IllegalArgumentException("activa invalida");
    }
    void save(UUID id){
        State s=states.get(id);if(s==null)return;var y=new YamlConfiguration();y.set("powder",s.powder);y.set("spent",s.spent);y.set("seeded",s.seeded);y.set("progress",s.progress);y.set("fraction",s.fraction);y.set("active",s.active);y.set("cooldown",s.next);y.set("levels",new HashMap<>(s.levels));String body=y.saveToString();
        io.execute(()->{try{Path dest=file(id);Files.createDirectories(dest.getParent());Path tmp=dest.resolveSibling(id+".tmp");Files.writeString(tmp,body);try{Files.move(tmp,dest,StandardCopyOption.ATOMIC_MOVE,StandardCopyOption.REPLACE_EXISTING);}catch(AtomicMoveNotSupportedException ex){Files.move(tmp,dest,StandardCopyOption.REPLACE_EXISTING);}}catch(Exception ex){getLogger().severe("No se guardo E3: "+ex);}});
    }
    public double historical(Player p){
        double ores=0;var weights=getConfig().getConfigurationSection("weights");
        for(String id:weights.getKeys(false))ores+=AstralColecciones.count(p,id)*weights.getDouble(id);
        // El ranking general puede representar los mismos minerales: usar el mayor, no sumarlos.
        double blocks=Math.max(ores,AstralColecciones.count(p,"minas_astrales"));
        var u=AuraSkillsApi.get().getUser(p.getUniqueId());
        if(u==null||!u.isLoaded())return -1;
        double xp=u.getSkillXp(Skills.MINING);
        int lv=u.getSkillLevel(Skills.MINING);
        // Aura consulta el nivel de DESTINO (1 -> 2 usa requisito 2).
        for(int i=2;i<=lv;i++)xp+=AuraSkillsApi.get().getXpRequirements().getXpRequired(Skills.MINING,i);
        return blocks+Math.max(0,xp)/10d;
    }
    public void refresh(Player p){
        State s=states.get(p.getUniqueId());if(enabled(p)){double history=historical(p);if(history>=0){s.progress=Math.max(s.progress,history);if(!s.seeded&&p.getTicksLived()>=200){s.powder+=Math.min(10000,(long)(history/20));s.seeded=true;save(p.getUniqueId());}}}
        permission(p);
    }
    public int level(Player p){State s=states.get(p.getUniqueId());if(s==null)return 1;int n=1;for(int i=1;i<THRESHOLDS.length;i++)if(s.progress>=THRESHOLDS[i])n=i+1;return n;}
    public int points(Player p){return 3*level(p)-states.get(p.getUniqueId()).levels.values().stream().mapToInt(Integer::intValue).sum();}
    Node node(String id){return nodes.stream().filter(n->n.id.equals(id)).findFirst().orElse(null);}
    int rank(Player p,String id){State s=states.get(p.getUniqueId());return s==null?0:s.levels.getOrDefault(id,0);}
    boolean drill(Player p){return p.getInventory().getItemInMainHand().getItemMeta()!=null&&p.getInventory().getItemInMainHand().getItemMeta().hasLore()&&p.getInventory().getItemInMainHand().getItemMeta().getLore().stream().anyMatch(l->ChatColor.stripColor(l).contains("de minado"));}
    public double value(Player p,String kind){
        if(!enabled(p)||!miningWorld(p)||p.getGameMode()!=GameMode.SURVIVAL)return 0;
        State s=states.get(p.getUniqueId());
        return switch(kind){
            case "fortune" -> 2*(rank(p,"fortuna1")+rank(p,"fortuna2")+rank(p,"fortuna3"))+rank(p,"reserva2")+(drill(p)?2*rank(p,"taladro3"):0)+(s.active.equals("lluvia")&&s.until>System.currentTimeMillis()?100:0);
            case "silver" -> rank(p,"plata1")+rank(p,"plata2")+rank(p,"plata3");
            case "powder" -> 5*(rank(p,"polvo1")+rank(p,"polvo2")+rank(p,"polvo3")+rank(p,"reserva3"))+(drill(p)?5*rank(p,"taladro2"):0);
            case "speed" -> rank(p,"velocidad1")+rank(p,"velocidad2")+rank(p,"velocidad3")+rank(p,"reserva1")+(drill(p)?rank(p,"taladro1"):0);
            case "pulse" -> s.active.equals("pulso")&&s.until>System.currentTimeMillis()?1:0;
            default -> 0;
        };
    }
    public void mined(Player p,int amount){
        if(!enabled(p)||!miningWorld(p)||p.getGameMode()!=GameMode.SURVIVAL||amount<=0||amount>4096)return;
        State s=states.get(p.getUniqueId());if(!s.seeded)return;
        // Fracciones deterministas: 1 polvo por bloque + bonus porcentual acumulado.
        s.fraction+=amount*value(p,"powder")/100;
        s.powder+=amount+(long)s.fraction;s.fraction-=(long)s.fraction;
        double speed=value(p,"speed");if(speed>0)p.addPotionEffect(new org.bukkit.potion.PotionEffect(org.bukkit.potion.PotionEffectType.HASTE,60,Math.min(2,(int)(speed-1)/3),true,false,true));
    }
    public boolean buy(Player p,String id){
        if(!enabled(p))return false;refresh(p);State s=states.get(p.getUniqueId());Node n=node(id);if(n==null)return false;
        int r=rank(p,id);long cost=100L*(r+1)*(r+1);
        if(r>=n.max||level(p)<n.unlock||points(p)<1||s.powder<cost||(!n.parent.isEmpty()&&rank(p,n.parent)==0))return false;
        s.powder-=cost;s.spent+=cost;s.levels.put(id,r+1);if(n.branch.equals("Activas")){s.active=id;s.until=0;}save(p.getUniqueId());return true;
    }
    public boolean reset(Player p){
        if(!enabled(p))return false;State s=states.get(p.getUniqueId());if(s.levels.isEmpty())return false;
        var reg=Bukkit.getServicesManager().getRegistration(Economy.class);if(reg==null)return false;
        double price=1000d*level(p);if(!reg.getProvider().withdrawPlayer(p,price).transactionSuccess())return false;
        s.powder+=s.spent;s.spent=0;s.levels.clear();s.active="";s.until=0;save(p.getUniqueId());return true;
    }
    static String fmt(long n){return String.format(Locale.GERMAN,"%,d",n);}
    long missingForHeart(State s,int targetHeart){
        if(targetHeart<=1||targetHeart>THRESHOLDS.length)return 0;
        return Math.max(0L,THRESHOLDS[targetHeart-1]-(long)s.progress);
    }
    String buyFailReason(Player p,Node n){
        State s=states.get(p.getUniqueId());int r=rank(p,n.id);long cost=100L*(r+1)*(r+1);
        if(r>=n.max)return "§e"+n.name+" ya está en su nivel máximo ("+n.max+"/"+n.max+").";
        if(level(p)<n.unlock){long miss=missingForHeart(s,n.unlock);return "§cNecesitás Corazón Astral nivel "+n.unlock+" (sos nivel "+level(p)+"). Subilo minando: te faltan §f"+fmt(miss)+" §cpuntos de progreso.";}
        if(!n.parent.isEmpty()&&rank(p,n.parent)==0)return "§cPrimero tenés que aprender el nodo anterior: §f"+node(n.parent).name+"§c.";
        if(points(p)<1)return "§cTe falta 1 punto de árbol (tenés 0 libres). Subí tu Corazón Astral minando para ganar +3 puntos por nivel.";
        if(s.powder<cost)return "§cTe faltan §f"+fmt(cost-s.powder)+" §cde Polvo de Minas para mejorar "+n.name+" (tenés "+fmt(s.powder)+"/"+fmt(cost)+").";
        return "§cNo se pudo mejorar "+n.name+".";
    }
    String resetFailReason(Player p){
        State s=states.get(p.getUniqueId());
        if(s.levels.isEmpty())return "§eTodavía no aprendiste ningún nodo para reiniciar.";
        var reg=Bukkit.getServicesManager().getRegistration(Economy.class);
        if(reg==null)return "§cLa economía del servidor no está disponible en este momento.";
        double price=1000d*level(p);double bal=reg.getProvider().getBalance(p);
        if(bal<price)return "§cTe faltan §f"+fmt((long)Math.ceil(price-bal))+"$ §cpara reiniciar el árbol (cuesta "+fmt((long)price)+"$, tenés "+fmt((long)bal)+"$).";
        return "§cNo se pudo reiniciar el árbol.";
    }
    private static final String R_TITLE="\uf700\uf710\uf718\uf702\uf711\uf719\uf712\uf71a\uf702\uf713\uf71b\uf714\uf71c\uf702\uf715\uf71d\uf701";
    private static final int[] TREE_SLOTS={9,10,11,12,13,14,15,16,17, 19,20,21,22,23,24,25, 29,33};
    // 09/12 (dueno): cada rama es una COLUMNA; fila 1 = nivel 1, fila 2 = nivel 2, fila 3 = nivel 3 (se aprende de arriba hacia abajo).
    private static final List<String> RAMAS=List.of("Velocidad","Fortuna","Taladros","Plata","Polvo","Reserva");
    private static final int[] COLS={1,2,3,5,6,7};
    private int uiSlot(Node n,int passiveIdx){if(n.branch.equals("Activas"))return n.slot;int b=RAMAS.indexOf(n.branch);if(b<0)return TREE_SLOTS[Math.min(passiveIdx,TREE_SLOTS.length-1)];
        int tier=1;Node x=n;while(!x.parent.isEmpty()&&tier<3){x=node(x.parent);if(x==null)break;tier++;}return 9*tier+COLS[b];}
    public void open(Player p){
        if(!enabled(p)){p.sendMessage("§eEl Árbol Minero todavía está en prueba privada, o las colecciones están cargando.");return;}refresh(p);
        State s=states.get(p.getUniqueId());int lv=level(p),pts=points(p);
        Inventory inv=Bukkit.createInventory(new View(),54,Component.text(R_TITLE,net.kyori.adventure.text.format.NamedTextColor.WHITE).font(Key.key("astral","r_arbol_minero")));
        int pi=0;
        for(Node n:nodes){
            int slot=uiSlot(n,n.branch.equals("Activas")?0:pi++);
            int r=rank(p,n.id);long cost=100L*(r+1)*(r+1);
            ItemStack item=new ItemStack(Material.PAPER);var m=item.getItemMeta();m.setItemModel(new NamespacedKey("astral","e3/"+n.id));
            m.displayName(text("§6"+n.name+" §e"+r+"/"+n.max));
            List<Component> lore=new ArrayList<>();
            lore.add(text("§7"+n.effect));
            if(lv<n.unlock){
                long miss=missingForHeart(s,n.unlock);
                lore.add(text("§cNecesita Corazón Astral Nv "+n.unlock+" (nivel del árbol)"));
                lore.add(text("§7Se sube minando: te faltan §f"+fmt(miss)+" §7puntos"));
            }else{
                lore.add(text("§aCorazón Astral Nv "+n.unlock+" desbloqueado ✓"));
            }
            if(n.parent.isEmpty())lore.add(text("§7Nodo inicial de la rama "+n.branch));
            else if(rank(p,n.parent)>0)lore.add(text("§aRequiere "+node(n.parent).name+" ✓"));
            else lore.add(text("§cRequiere aprender antes: "+node(n.parent).name));
            if(r>=n.max){
                lore.add(text("§a¡Nivel máximo alcanzado!"));
                if(n.branch.equals("Activas"))lore.add(text(s.active.equals(n.id)?"§6Activa seleccionada ✓":"§eClic derecho: seleccionar como habilidad activa"));
            }else{
                lore.add(text("§bCosto: "+fmt(cost)+" polvo + 1 punto §7(tenés "+fmt(s.powder)+" polvo, "+pts+" pts)"));
                lore.add(text(n.branch.equals("Activas")?"§aIzq: aprender · Der: elegir (sólo 1 activa)":"§aClic para mejorar"));
            }
            m.lore(lore);item.setItemMeta(m);inv.setItem(slot,item);
        }
        List<String> heartLore=new ArrayList<>();
        heartLore.add("§7Es tu nivel del Árbol Minero (+3 puntos por nivel).");
        heartLore.add("§7Se sube minando minerales, en Minas Astrales y con XP de Minería.");
        if(lv<THRESHOLDS.length){
            long missNext=missingForHeart(s,lv+1);
            heartLore.add("§fProgreso: "+fmt((long)s.progress)+" / "+fmt(THRESHOLDS[lv])+" §7(faltan "+fmt(missNext)+" para Nv "+(lv+1)+")");
        }else heartLore.add("§a¡Corazón Astral al máximo (Nv 10/10)!");
        heartLore.add("§bPolvo de Minas: §f"+fmt(s.powder)+" §7(ganás al minar bloques)");
        heartLore.add("§ePuntos libres: §f"+pts+" / "+(3*lv));
        Node act=s.active.isEmpty()?null:node(s.active);
        heartLore.add("§7Habilidad activa: §e"+(act==null?"Ninguna elegida":act.name));
        inv.setItem(31,buttonModel("§d§lCorazón Astral · Nv "+lv+"/10", heartLore, "astral:ui_r/corazon"));
        inv.setItem(4,buttonModel("§e§l¿Cómo funciona? · Tus recursos",List.of(
            "§bPolvo de Minas: §f"+fmt(s.powder)+"   §ePuntos libres: §f"+pts,"§dCorazón Astral: §fNv "+lv+"/10","",
            "§fCada §ecolumna §fes una rama (Velocidad, Fortuna,","§fTaladros, Plata, Polvo, Reserva).",
            "§fSe aprende §ede arriba hacia abajo§f:","§7 Fila 1 → necesita Corazón Nv 1","§7 Fila 2 → Corazón Nv 4 + la de arriba","§7 Fila 3 → Corazón Nv 7 + la de arriba",
            "§fAbajo: 3 habilidades activas (Corazón Nv 3), elegís 1.","",
            "§fCada mejora cuesta §b1 punto + polvo§f.","§7Polvo: minando bloques. Puntos: +3 por nivel de Corazón.","§7El Corazón sube minando y con XP de Minería."),"astral:ui_r/que_es"));
        inv.setItem(45,buttonModel("§e§lVolver", List.of("§7Volver al Menú Astral"), "astral:ui_r/volver"));
        inv.setItem(49,buttonModel("§b§lReiniciar árbol", List.of("§7Devuelve "+fmt(s.spent)+" polvo y libera todos tus puntos.","§6Costo: "+fmt(1000L*lv)+"$","§eShift + clic para confirmar."), "astral:ui_r/reiniciar"));
        inv.setItem(53,buttonModel("§c§lCerrar", List.of(), "astral:ui_r/cerrar"));
        p.openInventory(inv);
    }
    Component text(String value){return LegacyComponentSerializer.legacySection().deserialize(value).decoration(net.kyori.adventure.text.format.TextDecoration.ITALIC,false);}
    ItemStack buttonModel(String name,List<String> lore,String model){ItemStack i=new ItemStack(Material.PAPER);var m=i.getItemMeta();m.displayName(text(name));m.lore(lore.stream().map(this::text).toList());m.setItemModel(NamespacedKey.fromString(model));i.setItemMeta(m);return i;}
    ItemStack button(String name,List<String> lore){return buttonModel("§e"+name,lore,"astral:e3/info");}
    @EventHandler public void click(InventoryClickEvent e){if(!(e.getView().getTopInventory().getHolder() instanceof View))return;e.setCancelled(true);if(!(e.getWhoClicked() instanceof Player p)||!enabled(p)){e.getWhoClicked().closeInventory();return;}int slot=e.getRawSlot();if(slot==53){p.closeInventory();return;}if(slot==45){p.closeInventory();p.performCommand("menu");return;}if(slot==49&&e.isShiftClick()){p.sendMessage(reset(p)?"§aÁrbol reiniciado. Recuperaste todo tu polvo y puntos.":resetFailReason(p));open(p);return;}if(slot==49){p.sendMessage("§eHacé Shift + clic en Reiniciar árbol para confirmar ("+fmt(1000L*level(p))+"$).");return;}int pi=0;for(Node n:nodes){int ns=uiSlot(n,n.branch.equals("Activas")?0:pi++);if(ns==slot){if(e.isRightClick()&&n.branch.equals("Activas")&&rank(p,n.id)>0){states.get(p.getUniqueId()).active=n.id;states.get(p.getUniqueId()).until=0;save(p.getUniqueId());p.sendMessage("§aElegiste como habilidad activa: §e"+n.name);}else if(!buy(p,n.id))p.sendMessage(buyFailReason(p,n));else p.sendMessage("§aMejoraste §6"+n.name+" §aa nivel "+rank(p,n.id)+"/"+n.max+".");open(p);break;}}}
    @EventHandler public void drag(InventoryDragEvent e){if(e.getView().getTopInventory().getHolder() instanceof View)e.setCancelled(true);}
    @EventHandler public void join(PlayerJoinEvent e){load(e.getPlayer());}
    @EventHandler public void quit(PlayerQuitEvent e){UUID id=e.getPlayer().getUniqueId();save(id);states.remove(id);access.remove(id);}
    @EventHandler public void world(PlayerChangedWorldEvent e){State s=states.get(e.getPlayer().getUniqueId());if(s!=null)s.until=0;}
    @EventHandler(priority=EventPriority.HIGHEST) public void activate(PlayerInteractEvent e){
        Player p=e.getPlayer();if(!p.isSneaking()||!e.getAction().isRightClick()||!p.getInventory().getItemInMainHand().getType().name().endsWith("_PICKAXE")||!enabled(p)||!miningWorld(p)||p.getGameMode()!=GameMode.SURVIVAL)return;
        if(e.getHand()!=org.bukkit.inventory.EquipmentSlot.HAND){e.setUseItemInHand(Event.Result.DENY);e.setUseInteractedBlock(Event.Result.DENY);e.setCancelled(true);return;}
        if(e.useItemInHand()==Event.Result.DENY)return;
        e.setUseItemInHand(Event.Result.DENY);e.setUseInteractedBlock(Event.Result.DENY);e.setCancelled(true);p.clearActiveItem();State s=states.get(p.getUniqueId());if(s.active.isEmpty()){p.sendMessage("§eElegí una habilidad en /arbolminero.");return;}long now=System.currentTimeMillis();if(now<s.next){p.sendMessage("§eFaltan "+((s.next-now+999)/1000)+" s para tu habilidad.");return;}
        s.next=now+(s.active.equals("ojo")?120000:180000);s.until=now+(s.active.equals("pulso")?5000:s.active.equals("lluvia")?10000:15000);save(p.getUniqueId());p.sendMessage("§6✦ "+node(s.active).name+" activado.");if(s.active.equals("ojo"))eye(p,s);
    }
    void eye(Player p,State s){
        List<BlockDisplay> marks=new ArrayList<>();Block origin=p.getLocation().getBlock();
        for(int x=-4;x<=4;x++)for(int y=-4;y<=4;y++)for(int z=-4;z<=4;z++){int bx=origin.getX()+x,bz=origin.getZ()+z;if(origin.getY()+y<p.getWorld().getMinHeight()||origin.getY()+y>=p.getWorld().getMaxHeight()||!p.getWorld().isChunkLoaded(bx>>4,bz>>4))continue;Block b=origin.getRelative(x,y,z);if(!ore(b.getType())||marks.size()>=32)continue;BlockDisplay d=p.getWorld().spawn(b.getLocation(),BlockDisplay.class,a->{a.setVisibleByDefault(false);a.setBlock(b.getBlockData());a.setGlowing(true);a.setPersistent(false);});p.showEntity(this,d);marks.add(d);}
        eyeMarks.addAll(marks);UUID world=p.getWorld().getUID();new org.bukkit.scheduler.BukkitRunnable(){public void run(){if(!p.isOnline()||!enabled(p)||!p.getWorld().getUID().equals(world)||System.currentTimeMillis()>=s.until||!s.active.equals("ojo")){marks.forEach(Entity::remove);eyeMarks.removeAll(marks);cancel();}}}.runTaskTimer(this,10,10);
    }
    boolean ore(Material m){return m.name().endsWith("_ORE")||m==Material.ANCIENT_DEBRIS||m==Material.AMETHYST_CLUSTER||m==Material.OBSIDIAN;}
    boolean mineable(Material m){return ore(m)||Set.of(Material.STONE,Material.DEEPSLATE,Material.COBBLESTONE,Material.NETHERRACK,Material.END_STONE,Material.GRANITE,Material.DIORITE,Material.ANDESITE,Material.TUFF,Material.CALCITE).contains(m);}
    @EventHandler(priority=EventPriority.MONITOR,ignoreCancelled=true) public void breaking(BlockBreakEvent e){
        Player p=e.getPlayer();if(p.getWorld().getName().equals("astral_minas")||!enabled(p)||!miningWorld(p)||!mineable(e.getBlock().getType())||p.getGameMode()!=GameMode.SURVIVAL)return;
        Block b=e.getBlock();boolean pulse=value(p,"pulse")>0&&!busy.contains(p.getUniqueId());
        var look=p.getLocation().getDirection();int axis=Math.abs(look.getY())>.7?1:Math.abs(look.getX())>.7?0:2;
        Bukkit.getScheduler().runTask(this,()->{if(e.isCancelled()||!p.isOnline()||p.getWorld()!=b.getWorld()||p.getLocation().distanceSquared(b.getLocation())>64||!b.getType().isAir())return;mined(p,1);if(pulse&&value(p,"pulse")>0){busy.add(p.getUniqueId());try{for(int x=-1;x<=1;x++)for(int y=-1;y<=1;y++){int bx=b.getX()+(axis==0?0:x),by=b.getY()+(axis==1?0:y),bz=b.getZ()+(axis==2?0:axis==0?x:y);if(by<b.getWorld().getMinHeight()||by>=b.getWorld().getMaxHeight()||!b.getWorld().isChunkLoaded(bx>>4,bz>>4))continue;Block extra=b.getWorld().getBlockAt(bx,by,bz);if(mineable(extra.getType()))p.breakBlock(extra);}}finally{busy.remove(p.getUniqueId());}}});
    }
    @EventHandler(priority=EventPriority.HIGHEST,ignoreCancelled=true) public void drops(BlockDropItemEvent e){
        Player p=e.getPlayer();if(p.getWorld().getName().equals("astral_minas")||!ore(e.getBlockState().getType()))return;
        double chance=value(p,"fortune");if(chance<=0)return;
        for(Item item:List.copyOf(e.getItems()))if(ThreadLocalRandom.current().nextDouble(100)<Math.min(100,chance)){
            ItemStack stack=item.getItemStack();int total=stack.getAmount()*2,limit=stack.getMaxStackSize();
            stack.setAmount(Math.min(limit,total));item.setItemStack(stack);total-=stack.getAmount();
            while(total>0){ItemStack extra=stack.clone();extra.setAmount(Math.min(limit,total));total-=extra.getAmount();
                e.getItems().add(item.getWorld().dropItem(item.getLocation(),extra));}
        }
    }
    public boolean onCommand(CommandSender sender,Command command,String label,String[] args){
        if(args.length==2&&args[0].equalsIgnoreCase("publico")&&sender.hasPermission("astral.arbolminero.admin")&&(args[1].equalsIgnoreCase("si")||args[1].equalsIgnoreCase("no"))){publico=args[1].equalsIgnoreCase("si");getConfig().set("publico",publico);saveConfig();for(Player p:Bukkit.getOnlinePlayers()){State s=states.get(p.getUniqueId());if(s!=null)s.until=0;refresh(p);if(!enabled(p)&&p.getOpenInventory().getTopInventory().getHolder() instanceof View)p.closeInventory();}sender.sendMessage("Árbol Minero: "+(publico?"público":"solo ByTrainx"));return true;}
        if(sender instanceof Player p)open(p);return true;
    }
    public void onDisable(){stopping=true;for(UUID id:states.keySet())save(id);for(var a:access.values())a.remove();eyeMarks.forEach(Entity::remove);io.shutdown();try{io.awaitTermination(30,TimeUnit.SECONDS);}catch(InterruptedException ex){Thread.currentThread().interrupt();}}
    public static final class Value extends SimpleExpression<Number>{Expression<String> kind;Expression<Player> player;
        @SuppressWarnings("unchecked") public boolean init(Expression<?>[] e,int m,Kleenean k,SkriptParser.ParseResult r){kind=(Expression<String>)e[0];player=(Expression<Player>)e[1];return true;}
        protected Number[] get(Event e){Player p=player.getSingle(e);String k=kind.getSingle(e);return new Number[]{p==null||k==null?0:instance.value(p,k)};}
        public boolean isSingle(){return true;}public Class<? extends Number> getReturnType(){return Number.class;}public String toString(Event e,boolean d){return "bonus del Árbol Minero";}
    }
    public static final class Count extends ch.njol.skript.lang.Effect {Expression<Number> amount;Expression<Player> player;
        @SuppressWarnings("unchecked") public boolean init(Expression<?>[] e,int m,Kleenean k,SkriptParser.ParseResult r){amount=(Expression<Number>)e[0];player=(Expression<Player>)e[1];return true;}
        protected void execute(Event e){Player p=player.getSingle(e);Number n=amount.getSingle(e);if(p!=null&&n!=null)instance.mined(p,n.intValue());}public String toString(Event e,boolean d){return "polvo por minado validado";}
    }
}
