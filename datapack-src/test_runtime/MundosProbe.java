package astraltest;

import java.util.*;
import org.bukkit.*;
import org.bukkit.entity.*;
import org.bukkit.scheduler.BukkitTask;
import org.bukkit.plugin.java.JavaPlugin;
import org.bukkit.craftbukkit.*;
import net.minecraft.server.level.*;
import net.minecraft.server.network.*;
import net.minecraft.network.*;
import net.minecraft.network.protocol.PacketFlow;
import com.mojang.authlib.GameProfile;

/** Solo banco local. Recorre oleadas reales sobre pisos sinteticos, sin mapas privados. */
public final class MundosProbe extends JavaPlugin {
    Player player;
    int failures;
    void cmd(String s) {Bukkit.dispatchCommand(Bukkit.getConsoleSender(),s);}
    Entity spawn(String id,Location at) {
        try {return io.lumine.mythic.bukkit.MythicBukkit.inst().getAPIHelper().spawnMythicMob(id,at);}
        catch(Exception ex) {throw new IllegalStateException(ex);}
    }
    Player fake(World w) throws Exception {
        var server=((CraftServer)Bukkit.getServer()).getServer();var level=((CraftWorld)w).getHandle();
        var profile=new GameProfile(UUID.randomUUID(),"Mundo"+UUID.randomUUID().toString().substring(0,8));
        var fake=new ServerPlayer(server,level,profile,ClientInformation.createDefault());
        var connection=new Connection(PacketFlow.SERVERBOUND);
        connection.channel=new io.netty.channel.embedded.EmbeddedChannel();
        connection.channel.pipeline().addLast("packet_handler",connection);
        connection.address=new java.net.InetSocketAddress("127.0.0.1",0);
        fake.connection=new ServerGamePacketListenerImpl(server,connection,fake,CommonListenerCookie.createInitial(profile,false));
        fake.setPos(0,100,0);level.addNewPlayer(fake);
        var list=server.getPlayerList();list.players.add(fake);
        for(String key:List.of("playersByUUID","playersByName")) {
            var field=net.minecraft.server.players.PlayerList.class.getDeclaredField(key);field.setAccessible(true);
            ((Map)field.get(list)).put(key.equals("playersByUUID")?profile.id():profile.name().toLowerCase(Locale.ROOT),fake);
        }
        var ch=(io.netty.channel.embedded.EmbeddedChannel)connection.channel;
        Bukkit.getScheduler().runTaskTimer(this,()->ch.releaseOutbound(),1,1);
        var player=fake.getBukkitEntity();player.setInvulnerable(true);player.setGravity(false);return player;
    }
    List<Map<?,?>> dungeons;
    Player other;
    BukkitTask fight;
    UUID lobbyNpc, parkourConsole;
    int idlePolls;
    int polls() {var objective=Bukkit.getScoreboardManager().getMainScoreboard().getObjective("probe.poll");return objective.getScore("#pp3").getScore();}
    final Map<String,Integer> baseline = new HashMap<>();
    final Set<String> seen = new HashSet<>();
    int roomIndex, seconds, killed;
    World world(String name) {
        World w = Bukkit.getWorld(name);
        return w != null ? w : Bukkit.createWorld(new WorldCreator(name).type(WorldType.FLAT)
            .generatorSettings("{\"layers\":[{\"block\":\"minecraft:air\",\"height\":1}],\"biome\":\"minecraft:the_void\"}").generateStructures(false));
    }
    double n(Object o) {return ((Number)o).doubleValue();}
    Location at(World w, Object coords) {
        List<?> p = (List<?>)coords;
        return new Location(w,n(p.get(0)),n(p.get(1)),n(p.get(2)));
    }
    @Override public void onEnable() {
        dungeons = getConfig().getMapList("mazmorras");
        for (Map<?,?> d : dungeons) for (String suffix : List.of("", "_2")) world(d.get("world") + suffix);
        for(String name:List.of("lobby","arena","parkour_paradise3","parkour_spiral2","infinita","infinita_6")) world(name);
    }
    Map<?,?> dungeon(String key) {return dungeons.stream().filter(d -> key.equals(d.get("key"))).findFirst().orElseThrow();}
    List<Map<?,?>> rooms(Map<?,?> d) {return (List<Map<?,?>>)d.get("rooms");}
    void log(String s) {getLogger().info("MUNDOS " + s);}
    void verify(boolean ok,String msg) {if(!ok)failures++;log((ok?"PASS ":"FAIL ")+msg);}
    Entity control(World w, String key, String id) {
        return w.getEntities().stream().filter(e -> {
            var am=io.lumine.mythic.bukkit.MythicBukkit.inst().getMobManager().getActiveMob(e.getUniqueId()).orElse(null);
            return am!=null && am.getType().getInternalName().equals("astral_"+key+"_control_"+id);
        }).findFirst().orElse(null);
    }
    void outside() {player.teleport(new Location(world("world"),0,100,0));other.teleport(new Location(world("world"),0,100,0));}
    void startFight(Map<?,?> d) {
        String key=d.get("key").toString(); World w=world(d.get("world").toString());
        roomIndex=0;seconds=0;killed=0;seen.clear();
        fight=Bukkit.getScheduler().runTaskTimer(this,()->{
            try {
                seconds++;
                var rooms=rooms(d); var room=rooms.get(roomIndex);
                Entity c=control(w,key,room.get("id").toString());
                if(c!=null) {
                    for(String tag:c.getScoreboardTags()) if(tag.startsWith(key+".ola"))seen.add(room.get("id")+":"+tag);
                    if(c.getScoreboardTags().contains(key+".fin")) {
                        verify(seen.stream().filter(t->t.startsWith(room.get("id")+":")).count()==((Number)room.get("waves")).intValue(), key+" "+room.get("id")+" todas las oleadas");
                        if(++roomIndex==rooms.size()) {
                            fight.cancel();
                            Bukkit.getScheduler().runTaskLater(this,()->{
                                verify(w.getEntities().stream().anyMatch(e->e.getScoreboardTags().contains("ad."+key+".end")),key+" cofre/guia reales");
                                verify(killed>0,key+" enemigos reales derrotados");
                                log("DUNGEON DONE "+key);if(!key.equals("forja"))outside();
                            },40);
                            return;
                        }
                        player.teleport(at(w,rooms.get(roomIndex).get("arrival")));
                    }
                }
                for(LivingEntity e:new ArrayList<>(w.getLivingEntities())) {
                    if(e instanceof Player || e instanceof ArmorStand || e.getScoreboardTags().contains("ad."+key+".end"))continue;
                    if(e.getScoreboardTags().stream().anyMatch(t->t.startsWith("ad."+key+"."))) {
                        e.setHealth(0);killed++;
                    }
                }
                if(seconds>170) {verify(false,key+" recorrido agotado sala "+roomIndex+" tags="+(c==null?"sin control":c.getScoreboardTags()));log("DUNGEON DONE "+key);fight.cancel();outside();}
            }catch(Throwable ex){failures++;log("FAIL recorrido "+ex);fight.cancel();log("DUNGEON DONE "+key);outside();}
        },20,20);
    }
    @Override public boolean onCommand(org.bukkit.command.CommandSender sender,org.bukkit.command.Command command,String label,String[] args) {
        try {
            if(command.getName().equals("spawn")) {Player p=Bukkit.getPlayerExact(args[0]);if(p!=null)p.teleport(new Location(world("world"),0,100,0));return true;}
            switch(args[0]) {
            case "seed" -> {
                cmd("scoreboard objectives add probe.poll dummy");
                for(var d:dungeons)for(String suffix:List.of("","_2")) {
                    World w=world(d.get("world")+suffix);
                    cmd("execute in minecraft:"+w.getName()+" run gamerule minecraft:spawn_mobs false");
                    for(var r:rooms(d)) {
                        Location center=at(w,r.get("center"));center.getChunk().setForceLoaded(true);
                        for(Object pos:(List<?>)r.get("npcs")) {
                            Location p=at(w,pos);
                            for(int dx=-2;dx<=2;dx++)for(int dz=-2;dz<=2;dz++)w.getBlockAt(p.getBlockX()+dx,p.getBlockY()-1,p.getBlockZ()+dz).setType(Material.STONE,false);
                        }
                        for(Object o:(List<?>)r.get("floors")) {
                            var p=(List<?>)o;int x=(int)n(p.get(0)),y=(int)n(p.get(1)),z=(int)n(p.get(2));
                            Material floor=Material.matchMaterial(p.get(3).toString());
                            for(int dx=-1;dx<=1;dx++)for(int dz=-1;dz<=1;dz++) {
                                w.getBlockAt(x+dx,y-1,z+dz).setType(floor==null?Material.STONE:floor,false);
                                for(int dy=0;dy<=3;dy++)w.getBlockAt(x+dx,y+dy,z+dz).setType(Material.AIR,false);
                            }
                        }
                    }
                }
                world("lobby").getChunkAt(11,11).setForceLoaded(true);
                for(int x=8;x<=13;x++)for(int z=16;z<=20;z++)world("lobby").getChunkAt(x,z).setForceLoaded(true);
                for(String name:List.of("arena","infinita_6"))world(name).getChunkAt(0,0).setForceLoaded(true);
                world("parkour_paradise3").getChunkAt(-3,47).setForceLoaded(true);
                world("parkour_spiral2").getChunkAt(0,-6).setForceLoaded(true);
                cmd("skript reload astral_mundos_cargados");cmd("skript reload astral_infinita");
            }
            case "controllers" -> {
                for(var d:dungeons)for(String suffix:List.of("","_2"))for(var r:rooms(d))
                    spawn("astral_"+d.get("key")+"_control_"+r.get("id"),at(world(d.get("world")+suffix),r.get("center")));
                Entity npc=spawn("astral_npc_herrero",new Location(world("lobby"),150,100,300));npc.setGravity(false);lobbyNpc=npc.getUniqueId();
                parkourConsole=world("parkour_paradise3").spawnEntity(new Location(world("parkour_paradise3"),-34,100,766),EntityType.MARKER).getUniqueId();
            }
            case "empty" -> {
                for(var d:dungeons)for(String suffix:List.of("","_2")) {
                    World w=world(d.get("world")+suffix);verify(w.getForceLoadedChunks().isEmpty(),w.getName()+" vacia sin tickets");
                    baseline.put(w.getName(),w.getLoadedChunks().length);log("METRIC empty "+w.getName()+" chunks="+w.getLoadedChunks().length);
                }
                player=fake(world("world"));other=fake(world("world"));player.setOp(true);other.setOp(true);
                player.setGameMode(GameMode.SURVIVAL);other.setGameMode(GameMode.SURVIVAL);
            }
            case "enter" -> {cmd("mazentrar "+player.getName()+" "+args[1]);cmd("mazentrar "+other.getName()+" "+args[1]);}
            case "active" -> {
                var d=dungeon(args[1]);World w=world(d.get("world").toString());
                verify(player.getWorld()==w,args[1]+" entrada");verify(other.getWorld()==world(d.get("world")+"_2"),args[1]+" reserva concurrente");
                verify(w.getForceLoadedChunks().size()==((Number)d.get("tickets")).intValue(),args[1]+" tickets de controladores");
                log("METRIC active "+w.getName()+" chunks="+w.getLoadedChunks().length+" tickets="+w.getForceLoadedChunks().size());
                startFight(d);
            }
            case "released" -> {
                var d=dungeon(args[1]);World w=world(d.get("world").toString());
                if(args[1].equals("forja"))verify(player.getWorld()==world("world"),"vencimiento del cofre devuelve al spawn");
                verify(w.getForceLoadedChunks().isEmpty(),args[1]+" salida libera tickets");
                log("METRIC released "+w.getName()+" chunks="+w.getLoadedChunks().length);
                cmd("mazentrar "+player.getName()+" "+args[1]);
            }
            case "reentered" -> {
                var d=dungeon(args[1]);World w=world(d.get("world").toString());
                verify(player.getWorld()==w && !w.getForceLoadedChunks().isEmpty(),args[1]+" reentrada carga copia");
                Entity c=control(w,args[1],rooms(d).get(0).get("id").toString());
                verify(c!=null && c.getScoreboardTags().contains(args[1]+".on"),args[1]+" reentrada inicia pelea");outside();
            }
            case "extras" -> {
                verify(world("lobby").getForceLoadedChunks().size()==1,"lobby conserva solo control global");
                verify(world("arena").getForceLoadedChunks().isEmpty(),"arena vacia sin ticket");
                verify(world("parkour_paradise3").getForceLoadedChunks().isEmpty(),"parkour vacio sin ticket");
                verify(world("infinita_6").getForceLoadedChunks().isEmpty(),"Infinita residual retirada al cargar");
                idlePolls=polls();verify(idlePolls==0,"temporizador privado no corre con parkour vacio");
                player.teleport(new Location(world("lobby"),150,100,300));other.teleport(new Location(world("parkour_paradise3"),0,100,0));
            }
            case "extras-active" -> {
                verify(world("lobby").getForceLoadedChunks().size()==31,"lobby ocupado recupera 30 tickets NPC");
                verify(Bukkit.getEntity(lobbyNpc)!=null,"NPC Mythic del lobby persiste tras descargar y cargar");
                verify(world("parkour_paradise3").getForceLoadedChunks().size()==1,"parkour ocupado carga consola");outside();
                verify(Bukkit.getEntity(parkourConsole)!=null,"marcador de consola del parkour vuelve a cargar");
                verify(polls()>idlePolls,"temporizador original retoma al entrar");idlePolls=polls();
            }
            case "extras-empty" -> {verify(world("lobby").getForceLoadedChunks().size()==1,"lobby vuelve a un ticket");verify(world("parkour_paradise3").getForceLoadedChunks().isEmpty(),"parkour libera consola");}
            case "extras-idle" -> verify(polls()==idlePolls,"temporizador vuelve a esperar al salir");
            case "inf-enter" -> {cmd("infelegir "+player.getName()+" vel 1");cmd("infelegir "+other.getName()+" vel 1");}
            case "inf-active" -> {verify(player.getWorld().getName().equals("infinita"),"Infinita carga antes de entrar");verify(!world("infinita").getForceLoadedChunks().isEmpty(),"Infinita arena cargada");outside();}
            case "inf-empty" -> verify(world("infinita").getForceLoadedChunks().isEmpty(),"Infinita libera al vaciarse");
            case "cancel-start" -> {
                cmd("mazentrar "+player.getName()+" mina");
                Bukkit.getScheduler().runTaskLater(this,()->{
                    verify(!world("mina").getForceLoadedChunks().isEmpty(),"cancelacion ocurre con reserva ya cargando");
                    verify(player.teleport(new Location(world("lobby"),150,100,300)),"teletransporte de cancelacion aceptado");
                    verify(player.getWorld()==world("lobby"),"jugador cambia de mundo durante la espera");
                },1);
            }
            case "cancel-finished" -> {verify(player.getWorld()==world("lobby"),"cambiar de mundo durante carga cancela el tp");verify(world("mina").getForceLoadedChunks().isEmpty(),"carga cancelada no deja tickets");outside();}
            case "party-start" -> {
                cmd("astralpartysync add "+player.getUniqueId()+" "+player.getName());
                cmd("astralpartysync add "+player.getUniqueId()+" "+other.getName());
                cmd("mazentrar "+player.getName()+" mina");
            }
            case "party-active" -> {verify(player.getWorld().getName().matches("mina(?:_[2-6])?")&&other.getWorld()==player.getWorld(),"party completa entra junta despues de cargar");cmd("astralpartysync clear x");outside();}
            case "result" -> log("RESULT failures="+failures);
            }
        }catch(Throwable ex){failures++;getLogger().log(java.util.logging.Level.SEVERE,"MUNDOS FAIL",ex);}
        return true;
    }
}
