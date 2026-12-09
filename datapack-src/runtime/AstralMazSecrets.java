package astral;

import java.io.File;
import java.util.*;
import org.bukkit.*;
import org.bukkit.block.Block;
import org.bukkit.command.CommandSender;
import org.bukkit.configuration.ConfigurationSection;
import org.bukkit.configuration.file.YamlConfiguration;
import org.bukkit.entity.Player;
import org.bukkit.event.*;
import org.bukkit.event.block.*;
import org.bukkit.event.player.PlayerInteractEvent;
import org.bukkit.event.player.PlayerMoveEvent;
import org.bukkit.event.world.WorldLoadEvent;
import org.bukkit.inventory.EquipmentSlot;

/** Sólo lógica sobre las posiciones construidas por Antigravity. No pega prefabs ni cambia mapas completos. */
final class AstralMazSecrets implements Listener {
    final AstralMazmods host;final Map<String,YamlConfiguration> configs=new HashMap<>();
    final Map<String,Map<String,String>> opened=new HashMap<>();
    AstralMazSecrets(AstralMazmods h){
        host=h;
        for(String key:h.getConfig().getConfigurationSection("dungeons").getKeys(false)){
            File file=new File(h.getDataFolder(),"posiciones/"+key+".yml");
            YamlConfiguration cfg=YamlConfiguration.loadConfiguration(file);
            if(!file.exists()){
                var source=h.getConfig().getConfigurationSection("dungeons."+key);
                cfg.set("secrets",source.getConfigurationSection("secrets"));cfg.set("puzzles",source.getConfigurationSection("puzzles"));
                write(cfg,file);
            }
            configs.put(key,cfg);
        }
        // Recuperación de paredes abiertas incluso después de una parada abrupta.
        var journal=h.state.getConfigurationSection("walls");if(journal!=null)for(String world:journal.getKeys(false))restoreWorld(world);
        Bukkit.getPluginManager().registerEvents(this,h);
    }
    void write(YamlConfiguration cfg,File file){try{cfg.save(file);}catch(Exception ex){throw new IllegalStateException("No se pudo guardar posiciones",ex);}}
    List<ConfigurationSection> entries(AstralMazmods.Run r,String type){
        var s=configs.get(r.key).getConfigurationSection(type);if(s==null)return List.of();
        return s.getKeys(false).stream().map(s::getConfigurationSection).filter(Objects::nonNull).toList();
    }
    static List<Integer> pos(ConfigurationSection s,String key){return s.getIntegerList(key);}
    static boolean same(Block b,List<Integer> p){return p.size()==3&&b.getX()==p.get(0)&&b.getY()==p.get(1)&&b.getZ()==p.get(2);}
    static Location at(World w,List<Integer> p){return new Location(w,p.get(0),p.get(1),p.get(2));}
    static List<List<Integer>> points(ConfigurationSection s,String key){
        List<List<Integer>> out=new ArrayList<>();for(Object o:s.getList(key,List.of()))if(o instanceof List<?> list&&list.size()==3)out.add(list.stream().map(x->((Number)x).intValue()).toList());return out;
    }
    void reset(AstralMazmods.Run r){restore(r);}
    @EventHandler public void worldLoaded(WorldLoadEvent e){restoreWorld(e.getWorld().getName());}
    void restore(AstralMazmods.Run r){host.displays.clearWorld(r.world);restoreWorld(r.world);opened.remove(r.world);r.hinted.clear();r.leverStates.clear();
        World w=Bukkit.getWorld(r.world);if(w!=null)for(var s:entries(r,"puzzles")){
            String kind=s.getString("type","");
            if(kind.equals("memoria_bloques")||kind.equals("palancas_orden"))
                for(var xyz:points(s,"nodes")){Location at=at(w,xyz);for(Player p:w.getPlayers())if(host.member(p,r))p.sendBlockChange(at,at.getBlock().getBlockData());}
        }
    }
    void restoreWorld(String name){
        World world=Bukkit.getWorld(name);if(world==null)return;
        var saved=host.state.getConfigurationSection("walls."+name);if(saved==null)return;
        for(String key:saved.getKeys(false)){
            String[] xyz=key.split(",");Block b=world.getBlockAt(Integer.parseInt(xyz[0]),Integer.parseInt(xyz[1]),Integer.parseInt(xyz[2]));
            // No pisar ediciones manuales posteriores a la apertura.
            if(b.getType().isAir())b.setBlockData(Bukkit.createBlockData(saved.getString(key)),false);
        }
        host.state.set("walls."+name,null);host.save();
    }
    void openWall(AstralMazmods.Run r,ConfigurationSection s){
        World w=Bukkit.getWorld(r.world);if(w==null)return;
        for(List<Integer> xyz:points(s,"walls")){
            Block b=at(w,xyz).getBlock();if(!b.getBlockData().matches(Bukkit.createBlockData(s.getString("wall","minecraft:stone"))))continue;
            String key=b.getX()+","+b.getY()+","+b.getZ();host.state.set("walls."+r.world+"."+key,b.getBlockData().getAsString());
        }
        host.save(); // Diario durable ANTES de retirar bloques.
        var section=host.state.getConfigurationSection("walls."+r.world);
        if(section!=null)for(String key:section.getKeys(false)){String[] xyz=key.split(",");w.getBlockAt(Integer.parseInt(xyz[0]),Integer.parseInt(xyz[1]),Integer.parseInt(xyz[2])).setType(Material.AIR,false);}
        opened.computeIfAbsent(r.world,k->new HashMap<>()).put(s.getName(),"open");
    }
    void found(Player p,AstralMazmods.Run r,String id){
        if(!r.secrets.add(id))return;
        for(UUID uid:r.members){Player member=Bukkit.getPlayer(uid);if(member!=null&&member.getWorld()==p.getWorld()&&host.member(member,r)){
            member.sendMessage("§6¡Secreto encontrado! §e"+r.secrets.size()+"/3 §7· "+p.getName());reward(member,"gema_luminica");
        }}
    }
    void reward(Player p,String id){Bukkit.dispatchCommand(Bukkit.getConsoleSender(),"loot give "+p.getName()+" loot astral:item/"+id);}
    void solved(AstralMazmods.Run r,ConfigurationSection s){
        if(!r.solved.add(s.getName()))return;
        World w=Bukkit.getWorld(r.world);if(w==null)return;
        for(Player p:w.getPlayers())if(host.member(p,r)){p.sendMessage("§a¡Acertijo resuelto! Buscá el cofre de la sala.");p.playSound(p.getLocation(),Sound.BLOCK_NOTE_BLOCK_CHIME,.7f,1.2f);}
    }
    @EventHandler(priority=EventPriority.HIGHEST) public void breakBlock(BlockBreakEvent e){
        Player p=e.getPlayer();AstralMazmods.Run r=host.runs.get(p.getWorld().getName());if(!host.member(p,r))return;
        for(var s:entries(r,"secrets"))if(s.getString("type").equals("pared_falsa")&&points(s,"walls").stream().anyMatch(x->same(e.getBlock(),x))){
            e.setCancelled(true);openWall(r,s);p.sendMessage("§eLa pared era falsa. Buscá el cofre.");return;
        }
    }
    /** Combinación aleatoria Mastermind por copia/entrada (al menos una palanca activada). */
    boolean[] leverTarget(AstralMazmods.Run r,String id,int size){
        Random random=new Random(r.start^id.hashCode()^r.world.hashCode());
        boolean[] target=new boolean[size];
        boolean anyOn=false;
        for(int i=0;i<size;i++){target[i]=random.nextBoolean();if(target[i])anyOn=true;}
        if(!anyOn&&size>0)target[random.nextInt(size)]=true;
        return target;
    }
    List<Map.Entry<String,Location>> nearbySecrets(Player p,double range){
        List<Map.Entry<String,Location>> out=new ArrayList<>();
        AstralMazmods.Run r=host.runs.get(p.getWorld().getName());
        if(!host.member(p,r))return out;
        World w=p.getWorld();Location origin=p.getLocation();double r2=range*range;
        for(var s:entries(r,"secrets")){
            if(r.secrets.contains(s.getName()))continue;
            List<Integer> xyz=pos(s,"trigger");
            if(xyz.size()!=3){var ws=points(s,"walls");if(!ws.isEmpty())xyz=ws.get(0);}
            if(xyz.size()==3){Location l=at(w,xyz).add(.5,.5,.5);if(l.distanceSquared(origin)<=r2)out.add(Map.entry("Secreto",l));}
        }
        for(var s:entries(r,"puzzles")){
            if(r.solved.contains(s.getName()))continue;
            List<Integer> xyz=pos(s,"start");
            if(xyz.size()!=3){var ns=points(s,"nodes");if(!ns.isEmpty())xyz=ns.get(0);}
            if(xyz.size()!=3)xyz=pos(s,"chest");
            if(xyz.size()==3){Location l=at(w,xyz).add(.5,.5,.5);if(l.distanceSquared(origin)<=r2)out.add(Map.entry("Acertijo",l));}
        }
        return out;
    }
    String hintFor(String kind){
        return switch(kind){
            case "placas_simultaneas"->"§e✦ Pista: §fPisá las placas en el orden que marcan las antorchas.";
            case "piso_prohibido"->"§e✦ Pista: §fCruzá desde el inicio hasta el cofre sin pisar las losas rojas.";
            case "memoria_bloques"->"§e✦ Pista: §fTocá el botón, memorizá el orden en que brillan los bloques y repetilo.";
            case "palancas_orden"->"§e✦ Pista: §fAdiviná la combinación de palancas: cada intento te dice cuántas están bien.";
            case "pared_falsa"->"§e✦ Pista: §fEsta pared suena hueca… probá golpearla para descubrir el pasaje.";
            case "cofre_parkour"->"§e✦ Pista: §fHay un cofre oculto arriba: seguí los salientes del parkour.";
            case "palanca_escondida"->"§e✦ Pista: §fAlgo brilla oculto cerca… buscá una palanca escondida en las paredes.";
            default->"";
        };
    }
    void sendNearbyHints(AstralMazmods.Run r,World w){
        List<Player> members=w.getPlayers().stream().filter(p->host.member(p,r)).toList();
        if(members.isEmpty())return;
        for(var s:entries(r,"secrets")){
            if(r.secrets.contains(s.getName()))continue;
            List<Integer> xyz=pos(s,"trigger");
            if(xyz.size()!=3){var ws=points(s,"walls");if(!ws.isEmpty())xyz=ws.get(0);}
            if(xyz.size()!=3)continue;
            Location loc=at(w,xyz).add(.5,.5,.5);
            String hint=hintFor(s.getString("type",""));
            if(hint.isEmpty())continue;
            for(Player p:members){
                if(p.getLocation().distanceSquared(loc)<=64&&r.hinted.add("s:"+s.getName()+":"+p.getUniqueId())){
                    p.sendActionBar(net.kyori.adventure.text.serializer.legacy.LegacyComponentSerializer.legacySection().deserialize(hint));
                    p.playSound(p.getLocation(),Sound.BLOCK_AMETHYST_BLOCK_CHIME,.5f,1.4f);
                }
            }
        }
        for(var s:entries(r,"puzzles")){
            if(r.solved.contains(s.getName()))continue;
            List<Integer> xyz=pos(s,"start");
            if(xyz.size()!=3){var ns=points(s,"nodes");if(!ns.isEmpty())xyz=ns.get(0);}
            if(xyz.size()!=3)xyz=pos(s,"chest");
            if(xyz.size()!=3)continue;
            Location loc=at(w,xyz).add(.5,.5,.5);
            String hint=hintFor(s.getString("type",""));
            if(hint.isEmpty())continue;
            for(Player p:members){
                if(p.getLocation().distanceSquared(loc)<=64&&r.hinted.add("p:"+s.getName()+":"+p.getUniqueId())){
                    p.sendActionBar(net.kyori.adventure.text.serializer.legacy.LegacyComponentSerializer.legacySection().deserialize(hint));
                    p.playSound(p.getLocation(),Sound.BLOCK_AMETHYST_BLOCK_CHIME,.5f,1.4f);
                }
            }
        }
    }
    @EventHandler(priority=EventPriority.HIGHEST) public void interact(PlayerInteractEvent e){
        if(e.getClickedBlock()==null)return;
        Player p=e.getPlayer();AstralMazmods.Run r=host.runs.get(p.getWorld().getName());if(!host.member(p,r))return;
        Block b=e.getClickedBlock();
        for(var s:entries(r,"secrets")){
            if(same(b,pos(s,"trigger"))){e.setUseItemInHand(Event.Result.DENY);e.setUseInteractedBlock(Event.Result.DENY);e.setCancelled(true);
                if(e.getHand()!=EquipmentSlot.HAND||!e.getAction().isRightClick())return;
                p.clearActiveItem();
                if(s.getString("type").equals("pared_falsa")&&!opened.getOrDefault(r.world,Map.of()).containsKey(s.getName()))return;
                found(p,r,s.getName());return;
            }
            if(s.getString("type").equals("pared_falsa")&&points(s,"walls").stream().anyMatch(x->same(b,x))){e.setUseItemInHand(Event.Result.DENY);e.setUseInteractedBlock(Event.Result.DENY);e.setCancelled(true);if(e.getHand()==EquipmentSlot.HAND&&e.getAction().isLeftClick()){p.clearActiveItem();openWall(r,s);}return;}
        }
        for(var s:entries(r,"puzzles")){
            String id=s.getName(),kind=s.getString("type");List<List<Integer>> nodes=points(s,"nodes");
            if(same(b,pos(s,"chest"))){e.setUseItemInHand(Event.Result.DENY);e.setUseInteractedBlock(Event.Result.DENY);e.setCancelled(true);if(e.getHand()==EquipmentSlot.HAND&&e.getAction().isRightClick()&&r.solved.contains(id)&&r.solved.add(id+".claimed")){
                p.clearActiveItem();
                for(Player member:p.getWorld().getPlayers())if(host.member(member,r))reward(member,"cristal_refinado");
            }return;}
            if(r.solved.contains(id))continue;
            if(kind.equals("memoria_bloques")&&same(b,pos(s,"start"))&&e.getAction().isRightClick()){
                e.setUseItemInHand(Event.Result.DENY);e.setUseInteractedBlock(Event.Result.DENY);e.setCancelled(true);
                if(e.getHand()!=EquipmentSlot.HAND)return;
                p.clearActiveItem();if(r.playing.add(id)){r.steps.put(id,0);show(r,s);}return;
            }
            int index=-1;for(int i=0;i<nodes.size();i++)if(same(b,nodes.get(i)))index=i;
            if(index<0)continue;
            e.setUseItemInHand(Event.Result.DENY);e.setUseInteractedBlock(Event.Result.DENY);e.setCancelled(true);
            if(e.getHand()!=EquipmentSlot.HAND||(!e.getAction().isRightClick()&&!e.getAction().isLeftClick()))return;
            p.clearActiveItem();
            if(kind.equals("palancas_orden")){
                if(e.getAction().isLeftClick())return;
                int size=nodes.size();
                boolean[] target=leverTarget(r,id,size);
                boolean[] cur=r.leverStates.computeIfAbsent(id,k->new boolean[size]);
                cur[index]=!cur[index];
                // Actualizar visualmente la palanca para la party sin modificar el mapa base
                if(b.getBlockData() instanceof org.bukkit.block.data.Powerable pw){
                    var copy=(org.bukkit.block.data.Powerable)pw.clone();
                    copy.setPowered(cur[index]);
                    for(Player member:b.getWorld().getPlayers())if(host.member(member,r))member.sendBlockChange(b.getLocation(),copy);
                }
                int exact=0;for(int i=0;i<size;i++)if(cur[i]==target[i])exact++;
                r.steps.put(id,exact);
                if(exact==size){
                    p.sendActionBar(net.kyori.adventure.text.serializer.legacy.LegacyComponentSerializer.legacySection().deserialize("§a✦ ¡Combinación exacta ("+size+"/"+size+")! Cofre desbloqueado."));
                    solved(r,s);
                }else{
                    String msg="§eCombinación: §f"+exact+"/"+size+" §epalancas están bien.";
                    p.sendActionBar(net.kyori.adventure.text.serializer.legacy.LegacyComponentSerializer.legacySection().deserialize(msg));
                    p.sendMessage(msg);
                    p.playSound(b.getLocation(),Sound.BLOCK_LEVER_CLICK,.7f,cur[index]?1.1f:0.8f);
                }
                return;
            }
            if(kind.equals("memoria_bloques")&&r.playing.contains(id)&&!r.playing.contains(id+".show")){
                int n=r.steps.getOrDefault(id,0);int[] order=sequence(r,id,nodes.size());
                if(index!=order[n]){r.steps.put(id,0);r.playing.remove(id);p.sendMessage("§cProbá otra vez con el botón.");return;}
                r.steps.put(id,n+1);if(n+1==order.length){r.playing.remove(id);solved(r,s);}return;
            }
        }
    }
    int[] sequence(AstralMazmods.Run r,String id,int size){Random random=new Random(r.start^id.hashCode());int[] order=new int[4];for(int i=0;i<4;i++)order[i]=random.nextInt(size);return order;}
    void show(AstralMazmods.Run r,ConfigurationSection s){
        String id=s.getName();var nodes=points(s,"nodes");if(nodes.isEmpty()){r.playing.remove(id);return;}
        r.playing.add(id+".show");int[] order=sequence(r,id,nodes.size());
        for(int i=0;i<order.length;i++){
            Location location=at(Bukkit.getWorld(r.world),nodes.get(order[i]));
            Bukkit.getScheduler().runTaskLater(host,()->flash(r,location,true),i*20L);
            Bukkit.getScheduler().runTaskLater(host,()->flash(r,location,false),i*20L+12);
        }
        Bukkit.getScheduler().runTaskLater(host,()->{r.playing.remove(id+".show");},order.length*20L);
    }
    void flash(AstralMazmods.Run r,Location location,boolean on){
        if(host.runs.get(r.world)!=r)return;
        for(Player p:location.getWorld().getPlayers())if(host.member(p,r)){p.sendBlockChange(location,on?Bukkit.createBlockData(Material.SEA_LANTERN):location.getBlock().getBlockData());host.displays.show(p,location,on?"acertijo_memoria_activa":"acertijo_memoria",0,on?.12f:0,1);}
    }
    void tick(AstralMazmods.Run r){
        World w=Bukkit.getWorld(r.world);if(w==null)return;
        sendNearbyHints(r,w);
        for(var s:entries(r,"puzzles")){
            if(r.solved.contains(s.getName()))continue;
            if(s.getString("type").equals("placas_simultaneas")){
                Set<UUID> used=new HashSet<>();boolean all=true;
                for(List<Integer> xyz:points(s,"nodes")){
                    Player candidate=w.getPlayers().stream().filter(p->host.member(p,r)&&!used.contains(p.getUniqueId())&&
                        p.getLocation().distanceSquared(at(w,xyz).add(.5,.1,.5))<1).findFirst().orElse(null);
                    if(candidate==null){all=false;break;}used.add(candidate.getUniqueId());
                }
                if(all&&!used.isEmpty())solved(r,s);
            }else if(s.getString("type").equals("piso_prohibido")){
                for(Player p:w.getPlayers())if(host.member(p,r)){
                    String progress=s.getName()+"."+p.getUniqueId();
                    if(p.getLocation().distanceSquared(at(w,pos(s,"start")).add(.5,0,.5))<2)r.steps.put(progress,1);
                    if(points(s,"red").stream().anyMatch(x->same(p.getLocation().clone().subtract(0,1,0).getBlock(),x))){r.steps.remove(progress);}
                    if(r.steps.containsKey(progress)&&p.getLocation().distanceSquared(at(w,pos(s,"chest")).add(.5,0,.5))<3)solved(r,s);
                }
            }
        }
    }
    @EventHandler(ignoreCancelled=true) public void move(PlayerMoveEvent e){
        if(!e.hasChangedBlock())return;Player p=e.getPlayer();var r=host.runs.get(p.getWorld().getName());if(!host.member(p,r))return;
        Block floor=e.getTo().clone().subtract(0,1,0).getBlock();
        for(var s:entries(r,"puzzles"))if(s.getString("type").equals("piso_prohibido")&&points(s,"red").stream().anyMatch(x->same(floor,x)))
            r.steps.remove(s.getName()+"."+p.getUniqueId());
    }
    boolean command(CommandSender sender,String command,String[] args){
        if(!(sender instanceof Player p)||!p.hasPermission("astral.mazmods.admin"))return true;
        if(args.length!=3||!args[0].equals("poner")){p.sendMessage("/"+command+" poner <mazmorra> <tipo> (parado en el origen del prefab ya colocado)");return true;}
        String key=args[1],kind=args[2];var cfg=configs.get(key);var prefab=host.getConfig().getConfigurationSection("prefabs."+kind);
        boolean secret=command.equals("secreto");
        if(cfg==null||prefab==null||secret!=List.of("palanca_escondida","pared_falsa","cofre_parkour").contains(kind)){
            p.sendMessage("§cMazmorra/tipo inválido. Secretos: palanca_escondida, pared_falsa, cofre_parkour. Acertijos: palancas_orden, placas_simultaneas, memoria_bloques, piso_prohibido.");return true;
        }
        if(!key.equals(host.worlds.get(p.getWorld().getName()))){p.sendMessage("§cParate en una copia de esa mazmorra.");return true;}
        if(host.runs.values().stream().anyMatch(r->r.key.equals(key))){p.sendMessage("§cEsperá a que terminen las copias activas de esa mazmorra.");return true;}
        String section=secret?"secrets":"puzzles";
        // Tres tipos de secreto por mazmorra: reemplazar la ubicación de ese tipo, nunca sumar un cuarto.
        var old=cfg.getConfigurationSection(section);if(old!=null)for(String id:new HashSet<>(old.getKeys(false)))
            if(kind.equals(old.getString(id+".type")))cfg.set(section+"."+id,null);
        String path=section+".admin_"+kind;cfg.createSection(path,prefab.getValues(true));
        var dest=cfg.getConfigurationSection(path);int[] origin={p.getLocation().getBlockX(),p.getLocation().getBlockY(),p.getLocation().getBlockZ()};
        for(String field:List.of("trigger","chest","start")){var xyz=dest.getIntegerList(field);if(xyz.size()==3)dest.set(field,offset(xyz,origin));}
        for(String field:List.of("walls","nodes","red"))dest.set(field,points(dest,field).stream().map(x->offset(x,origin)).toList());
        write(cfg,new File(host.getDataFolder(),"posiciones/"+key+".yml"));
        p.sendMessage("§aOrigen registrado en "+key+" para todas sus copias. No se colocó ni reemplazó ningún bloque.");return true;
    }
    List<Integer> offset(List<Integer> xyz,int[] origin){return List.of(xyz.get(0)+origin[0],xyz.get(1)+origin[1],xyz.get(2)+origin[2]);}
}
