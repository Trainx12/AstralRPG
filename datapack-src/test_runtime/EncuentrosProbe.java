package astraltest;

import org.bukkit.*;
import org.bukkit.attribute.Attribute;
import org.bukkit.command.*;
import org.bukkit.entity.*;
import org.bukkit.event.*;
import org.bukkit.event.entity.*;
import org.bukkit.plugin.java.JavaPlugin;
import org.bukkit.craftbukkit.*;
import net.minecraft.server.level.*;
import net.minecraft.server.network.*;
import net.minecraft.network.*;
import net.minecraft.network.protocol.PacketFlow;
import com.mojang.authlib.GameProfile;
import io.lumine.mythic.bukkit.MythicBukkit;
import io.lumine.mythic.bukkit.events.MythicMobSpawnEvent;
import kr.toxicity.model.api.BetterModel;
import java.util.*;

/** Piso sintetico propio, jugadores NMS locales: no certifica el mapa ni la imagen en cliente. */
public final class EncuentrosProbe extends JavaPlugin implements Listener {
    static final class MemoryConnection extends Connection {
        MemoryConnection(){super(PacketFlow.SERVERBOUND);}
        @Override public void send(net.minecraft.network.protocol.Packet<?> p) {}
        @Override public void send(net.minecraft.network.protocol.Packet<?> p,io.netty.channel.ChannelFutureListener l) {}
        @Override public void send(net.minecraft.network.protocol.Packet<?> p,io.netty.channel.ChannelFutureListener l,boolean f) {}
    }
    int failures,checks; final List<Player> players=new ArrayList<>(); final List<LivingEntity> bosses=new ArrayList<>();
    final List<World> worlds=new ArrayList<>(); JavaPlugin encounters;
    final Set<UUID> waveSeen=new HashSet<>();
    void check(boolean ok,String s){checks++;if(!ok)failures++;getLogger().info("R2 "+(ok?"PASS ":"FAIL ")+s);}
    @Override public void onEnable(){Bukkit.getPluginManager().registerEvents(this,this); encounters=(JavaPlugin)Bukkit.getPluginManager().getPlugin("AstralEncuentros");}
    @EventHandler public void spawn(MythicMobSpawnEvent ev){if(ev.getEntity() instanceof LivingEntity e){e.setAI(false);e.setGravity(false);}}
    @EventHandler public void vanilla(CreatureSpawnEvent ev) {
        ev.getEntity().setAI(false);ev.getEntity().setGravity(false);ev.getEntity().setRemoveWhenFarAway(false);
    }
    @EventHandler public void removed(EntityRemoveEvent ev) {
        if(ev.getEntity().getScoreboardTags().contains("ad.forja.sala1.wave"))
            getLogger().info("R2 REMOVE "+ev.getEntity().getType()+" cause="+ev.getCause()+" at="+ev.getEntity().getLocation());
    }
    World world(String name){return Bukkit.createWorld(new WorldCreator(name).type(WorldType.FLAT).generatorSettings("{\"layers\":[{\"block\":\"minecraft:bedrock\",\"height\":1}],\"biome\":\"minecraft:plains\"}").generateStructures(false));}
    Player fake(String name,World world) throws Exception {
        var server=((CraftServer)Bukkit.getServer()).getServer();var w=((CraftWorld)world).getHandle();
        var property=new com.mojang.authlib.properties.Property("textures",Base64.getEncoder().encodeToString(("{\"textures\":{\"SKIN\":{\"url\":\"https://textures.minecraft.net/texture/"+"0".repeat(64)+"\"}}}").getBytes(java.nio.charset.StandardCharsets.UTF_8)));
        var profile=new GameProfile(UUID.randomUUID(),name,new com.mojang.authlib.properties.PropertyMap(com.google.common.collect.ImmutableMultimap.of("textures",property)));
        var fake=new ServerPlayer(server,w,profile,ClientInformation.createDefault());var connection=new MemoryConnection();
        connection.channel=new io.netty.channel.embedded.EmbeddedChannel();connection.channel.pipeline().addLast("packet_handler",connection);connection.address=new java.net.InetSocketAddress("127.0.0.1",0);
        fake.connection=new ServerGamePacketListenerImpl(server,connection,fake,CommonListenerCookie.createInitial(profile,false));
        fake.setPos(256.5,64,256.5);w.addNewPlayer(fake);var list=server.getPlayerList();list.players.add(fake);
        for(String key:List.of("playersByUUID","playersByName")){var f=net.minecraft.server.players.PlayerList.class.getDeclaredField(key);f.setAccessible(true);((Map)f.get(list)).put(key.equals("playersByUUID")?profile.id():profile.name().toLowerCase(Locale.ROOT),fake);}
        var p=fake.getBukkitEntity();p.setGravity(false);p.setGameMode(GameMode.SURVIVAL);p.setInvulnerable(true);return p;
    }
    Object call(String method,Class<?>[] types,Object... args) throws Exception {var m=encounters.getClass().getDeclaredMethod(method,types);m.setAccessible(true);return m.invoke(encounters,args);}
    double factor(Object g,String name) throws Exception {var m=g.getClass().getDeclaredMethod(name);m.setAccessible(true);return (double)m.invoke(g);}
    void group(World w,double hp,double damage,double wave,String label) throws Exception {
        Object g=call("grupo",new Class<?>[]{World.class},w);
        check(Math.abs(factor(g,"vida")-hp)<1e-8 && Math.abs(factor(g,"dano")-damage)<1e-8 && Math.abs(factor(g,"oleada")-wave)<1e-8,label);
        for(boolean boss:List.of(true,false)) {
            var e=w.spawn(new Location(w,280,64,256),Zombie.class);e.getAttribute(Attribute.MAX_HEALTH).setBaseValue(100);e.setHealth(50);
            call("aplicar",new Class<?>[]{LivingEntity.class,g.getClass(),boolean.class,String.class},e,g,boss,"");
            double k=boss?hp:wave;
            check(Math.abs(e.getAttribute(Attribute.MAX_HEALTH).getValue()-100*k)<.001 && Math.abs(e.getHealth()-50*k)<.001,label+" atributos reales boss="+boss);
            e.remove();
        }
    }
    void scale(LivingEntity boss,int index,String time) {
        if(index==5)return;
        var reg=BetterModel.registryOrNull(boss.getUniqueId());
        double scale=boss.getAttribute(Attribute.SCALE).getBaseValue();
        double total=reg==null?-1:reg.trackers().iterator().next().scaler().scale(reg.trackers().iterator().next());
        check(Math.abs(scale-1)<1e-5 && Math.abs(total-2)<1e-5,"tamano jefe="+index+" t="+time+" scale="+scale+" total="+total+" valid="+boss.isValid()+" age="+boss.getTicksLived());
    }
    long helpers(World w){return w.getLivingEntities().stream().filter(e->e.getScoreboardTags().contains("santuario.adds")).count();}
    int jumps() throws Exception {
        var f=encounters.getClass().getDeclaredField("saltos");f.setAccessible(true);return f.getInt(encounters);
    }
    void regressionDash() throws Exception {
        var board=Bukkit.getScoreboardManager().getMainScoreboard();
        for(String name:List.of("astral.solo","astral.wt","astral.jefesduros"))
            if(board.getObjective(name)==null)board.registerNewObjective(name,"dummy");
        board.getObjective("astral.solo").getScore("#pub").setScore(0);
        board.getObjective("astral.jefesduros").getScore("#pub").setScore(1);
        var sanctuary=world("world_minecraft_santuario_azeroth");var common=world("mina");
        for(var w:List.of(sanctuary,common)) {
            for(int x=230;x<=285;x++)for(int z=240;z<=275;z++)w.getBlockAt(x,63,z).setType(Material.GLASS);
            for(int x=14;x<=18;x++)for(int z=14;z<=18;z++)w.getChunkAt(x,z).setForceLoaded(true);
        }
        var normal=fake("R3Normal",sanctuary);var owner=fake("ByTrainx",Bukkit.getWorlds().getFirst());
        // PlayersInRing excluye invulnerables por defecto: usar supervivencia real con vida de ensayo.
        for(var p:List.of(normal,owner)) {
            p.setInvulnerable(false);p.getAttribute(Attribute.MAX_HEALTH).setBaseValue(100000000);p.setHealth(100000000);
        }
        dashStage(0,sanctuary,common,normal,owner);
    }
    void dashStage(int stage,World sanctuary,World common,Player normal,Player owner) throws Exception {
        if(stage==4){getLogger().info("R3 DONE");return;}
        boolean hidden=stage>=2;var w=stage%2==0?sanctuary:common;
        normal.teleport(new Location(w,266.5,64,256.5));
        owner.teleport(hidden?normal.getLocation():new Location(Bukkit.getWorlds().getFirst(),0,100,0));
        String id=stage%2==0?"astral_santuario_momia_eco":"astral_mina_guardian";
        Location start=new Location(w,256.5,64,256.5);
        var boss=(LivingEntity)MythicBukkit.inst().getAPIHelper().spawnMythicMob(id,start);
        // Los otros ensayos congelan mobs en onSpawn. Para lunge necesitamos fisica real,
        // pero sin persecucion de IA que pueda confundirse con una embestida.
        boss.setAI(true);boss.setGravity(true);
        if(boss instanceof Mob mob){mob.setAware(false);mob.setTarget(normal);}
        final int before=jumps();final double[] max={0},speed={0};
        Bukkit.getScheduler().runTaskLater(this,()->{
            check(boss.getScoreboardTags().contains("astral.solo.activo")==hidden,"r3 activo="+hidden+" jefe="+id);
            check(boss.getScoreboardTags().contains("astral.duro_ok"),"r3 jefesduros publico jefe="+id);
        },120);
        var monitor=new org.bukkit.scheduler.BukkitRunnable(){public void run(){if(boss.isValid()){
            max[0]=Math.max(max[0],boss.getLocation().distance(start));speed[0]=Math.max(speed[0],boss.getVelocity().length());
        }}};
        monitor.runTaskTimer(this,1,1);
        // Se ejecuta el timer REAL de 240 ticks, sin invocar salto ni la metaskill desde el test.
        Bukkit.getScheduler().runTaskLater(this,()->{
            try {
                monitor.cancel();
                check(max[0]>2,"r3 embestida timer real hidden="+hidden+" jefe="+id+" desplazamiento="+max[0]
                    +" velocidad="+speed[0]+" base="+boss.getScoreboardTags().contains("r3.dash.base")+" AI="+boss.hasAI());
                check(boss.getScoreboardTags().contains("r3.dash.base")!=hidden,"r3 cuerpo anterior exclusivo hidden="+hidden+" jefe="+id);
                check(hidden?jumps()>before:jumps()==before,"r3 ruta "+(hidden?"salto nuevo":"dash anterior")+" jefe="+id);
                if(hidden)check(boss.getLocation().distance(normal.getLocation())<.5,"r3 salto aterriza jefe="+id);
                boss.remove();
                if(stage==2) {
                    checkAllActive(w);
                    Bukkit.getScheduler().runTaskLater(this,()->{
                        try{dashStage(stage+1,sanctuary,common,normal,owner);}
                        catch(Exception ex){failures++;getLogger().severe("R2 EXCEPTION "+ex);}
                    },20);
                }else dashStage(stage+1,sanctuary,common,normal,owner);
            }catch(Exception ex){failures++;getLogger().severe("R2 EXCEPTION "+ex);}
        },290);
    }
    void checkAllActive(World w) throws Exception {
        var ids=List.of("astral_santuario_coloso_musgoso_eco","astral_santuario_chaman_eco","astral_santuario_momia_eco",
            "astral_santuario_yeti_eco","astral_santuario_golem_forja_eco","astral_santuario_trainx",
            "astral_mina_guardian","astral_bosque_chaman","astral_tumba_momia","astral_cumbre_yeti","astral_forja_golem_forja");
        for(String id:ids) {
            var e=(LivingEntity)MythicBukkit.inst().getAPIHelper().spawnMythicMob(id,new Location(w,244.5,64,250.5));
            Bukkit.getScheduler().runTaskLater(this,()->{
                check(e.getScoreboardTags().contains("astral.solo.activo"),"r3 tag todos los jefes "+id);
                if(id.equals("astral_bosque_chaman"))try {
                    int count=jumps();Location original=e.getLocation();call("salto",new Class<?>[]{LivingEntity.class},e);
                    var field=encounters.getClass().getDeclaredField("saltando");field.setAccessible(true);
                    check(e.getLocation().equals(original) && jumps()==count && !((Set<?>)field.get(encounters)).contains(e.getUniqueId()),
                        "r3 excepcion Chaman del Bosque");
                }catch(Exception ex){failures++;getLogger().severe("R2 EXCEPTION "+ex);}
                e.remove();
            },5);
        }
    }
    int score(Entity e,String name){var o=Bukkit.getScoreboardManager().getMainScoreboard().getObjective(name);return o==null?0:o.getScore(e.getUniqueId().toString()).getScore();}
    void forja() throws Exception {
        for(int copy=0;copy<2;copy++) {
            World w=world("forja_volcano"+(copy==0?"":"_2"));
            var arrival=getConfig().getDoubleList("forja-arrival");
            for(Object raw:getConfig().getList("forja-points")) {
                var pt=(List<?>)raw;int x=(int)Math.floor(((Number)pt.get(0)).doubleValue()),y=((Number)pt.get(1)).intValue(),z=(int)Math.floor(((Number)pt.get(2)).doubleValue());
                w.getChunkAt(x>>4,z>>4).setForceLoaded(true);w.getBlockAt(x,y-1,z).setType(Material.matchMaterial(pt.get(3).toString()));
                for(int dy=0;dy<4;dy++)w.getBlockAt(x,y+dy,z).setType(Material.AIR);
            }
            Player p=fake("R2Forja"+copy,w);p.teleport(new Location(w,arrival.get(0),arrival.get(1),arrival.get(2)));
            var ctrl=w.spawn(p.getLocation(),ArmorStand.class);ctrl.setGravity(false);ctrl.setVisible(false);ctrl.addScoreboardTag("forja.on");
            String prefix="execute as "+ctrl.getUniqueId()+" at @s run function astral:tanda2/forja/sala1/";
            Bukkit.dispatchCommand(Bukkit.getConsoleSender(),prefix+"wave1");
            final int[] previous={0};
            for(int second=0;second<=12;second++) {
                final int sec=second;
                Bukkit.getScheduler().runTaskLater(this,()->{
                    var wave=w.getLivingEntities().stream().filter(e->e.getScoreboardTags().contains("ad.forja.sala1.wave")).toList();
                    int queued=score(ctrl,"ad.q");
                    check(sec==0?wave.size()==2:wave.size()>=previous[0] && wave.size()<=Math.min(12,previous[0]+1),
                        "Forja "+w.getName()+" t="+sec+" vivos="+wave.size()+" cola="+queued);
                    check(wave.size()==queued,"Forja cola solo consume apariciones reales");previous[0]=wave.size();
                    for(var e:wave)if(waveSeen.add(e.getUniqueId())) {
                        double d=e.getLocation().distance(p.getLocation());check(d>=8 && d<=18.001,"Forja rango 8-18 "+d);
                        check(wave.stream().filter(other->other!=e).allMatch(other->other.getLocation().distanceSquared(e.getLocation())>=24.99),"Forja separacion minima");
                    }
                    // Simular que los enemigos caminan y dejan libres sus puntos, manteniendolos vivos para medir el tope.
                    for(int i=0;i<wave.size();i++) {
                        Location parking=new Location(w,70.5+(i%6)*6,13,-140.5+(i/6)*6);w.getChunkAt(parking).setForceLoaded(true);
                        wave.get(i).teleport(parking);
                    }
                    if(sec<12) Bukkit.dispatchCommand(Bukkit.getConsoleSender(),prefix+"tick_copias");
                    else {
                        check(wave.size()==12,"Forja alcanzo tope doce");
                        int before=score(ctrl,"ad.q");
                        // Sin participantes no hay punto valido: la cola debe quedar intacta.
                        for(var e:wave)e.remove();p.teleport(new Location(Bukkit.getWorlds().getFirst(),0,100,0));
                        Bukkit.dispatchCommand(Bukkit.getConsoleSender(),prefix+"pop");
                        Bukkit.getScheduler().runTaskLater(this,()->{
                            check(score(ctrl,"ad.q")==before,"Forja conserva cola sin punto");
                            p.teleport(ctrl.getLocation());Bukkit.dispatchCommand(Bukkit.getConsoleSender(),prefix+"pop");
                            Bukkit.getScheduler().runTaskLater(this,()->check(score(ctrl,"ad.q")==before+1,"Forja reintenta cola pendiente"),1);
                        },1);
                    }
                },1+20L*second);
            }
        }
    }
    void projectile() throws Exception {
        World w=worlds.get(1);Player p=players.get(1);
        w.setDifficulty(Difficulty.NORMAL);
        // Aislar el proyectil real de los timers de jefe; la copia no tiene a ByTrainx.
        bosses.get(1).remove();for(var e:w.getLivingEntities())if(!(e instanceof Player))e.remove();
        p.teleport(new Location(w,252.5,64,256.5));p.setInvulnerable(false);p.setNoDamageTicks(0);
        var handle=((org.bukkit.craftbukkit.entity.CraftPlayer)p).getHandle();
        var loaded=ServerGamePacketListenerImpl.class.getDeclaredMethod("markClientLoaded");loaded.setAccessible(true);loaded.invoke(handle.connection);
        var f=ServerGamePacketListenerImpl.class.getDeclaredField("awaitingTeleport");f.setAccessible(true);
        handle.connection.handleAcceptTeleportPacket(new net.minecraft.network.protocol.game.ServerboundAcceptTeleportationPacket(f.getInt(handle.connection)));
        p.getAttribute(Attribute.MAX_HEALTH).setBaseValue(10000000);p.setHealth(10000000);
        LivingEntity caster=(LivingEntity)MythicBukkit.inst().getAPIHelper().spawnMythicMob("r2_shooter",new Location(w,240.5,64,256.5));
        LivingEntity helper=(LivingEntity)MythicBukkit.inst().getAPIHelper().spawnMythicMob("astral_santuario_add_guardian",new Location(w,246.5,64,256.5));
        double hp=helper.getHealth(),before=p.getHealth();
        boolean cast=MythicBukkit.inst().getAPIHelper().castSkill(caster,"AST_JEFE_DISPARO_astral_momia",caster.getLocation(),List.of(p),List.of(p.getLocation()),1f);
        check(cast,"proyectil real lanzado");
        Bukkit.getScheduler().runTaskLater(this,()->{
            double actual=before-p.getHealth(),expected=12.5*getConfig().getDouble("dano-t5");
            check(Math.abs(actual-expected)<.01,"proyectil con ayudante, dano publico una vez actual="+actual+" esperado="+expected);
            check(helper.getHealth()==hp,"proyectil no pega ayudante interpuesto");
            damageCase(caster,p,0);
        },60);
    }
    void damageCase(LivingEntity caster,Player p,int which) {
        if(which>=4){p.setInvulnerable(true);return;}
        for(String tag:List.of("astral.san.trainx","astral.solo.d140","astral.solo.d110"))caster.removeScoreboardTag(tag);
        if(which==1)caster.addScoreboardTag("astral.san.trainx");
        if(which==2)caster.addScoreboardTag("astral.solo.d140");
        if(which==3)caster.addScoreboardTag("astral.solo.d110");
        p.setNoDamageTicks(0);p.setHealth(10000000);
        double base=which==1?50:45, mult=which==2?1.4:which==3?1.1:1;
        boolean cast=MythicBukkit.inst().getAPIHelper().castSkill(caster,"TRAINX_RAYO",caster.getLocation(),List.of(p),List.of(p.getLocation()),1f);
        check(cast,"rayo Trainx lanzado caso="+which);
        Bukkit.getScheduler().runTaskLater(this,()->{
            double actual=10000000-p.getHealth(),expected=base*mult*getConfig().getDouble("dano-t5");
            check(Math.abs(actual-expected)<.01,"dano real caso="+which+" actual="+actual+" esperado="+expected);
            damageCase(caster,p,which+1);
        },80);
    }
    void setup() throws Exception {
        var score=Bukkit.getScoreboardManager().getMainScoreboard();
        for(String n:List.of("astral.solo","astral.wt","astral.jefesduros"))if(score.getObjective(n)==null)score.registerNewObjective(n,"dummy");
        String[] ids={"coloso_musgoso_eco","chaman_eco","momia_eco","yeti_eco","golem_forja_eco","trainx"};
        for(int i=0;i<6;i++) {
            World w=world("world_minecraft_santuario_azeroth"+(i==0?"":"_"+(i+1)));worlds.add(w);
            for(int cx=11;cx<=20;cx++)for(int cz=14;cz<=18;cz++)w.getChunkAt(cx,cz).setForceLoaded(true);
            for(int x=180;x<=330;x++)for(int z=240;z<=273;z++)w.getBlockAt(x,63,z).setType(Material.GLASS);
            Player p=fake(i==0?"ByTrainx":"R2Player"+i,w);players.add(p);
            score.getObjective("astral.wt").getScore(p.getName()).setScore(5);
            LivingEntity boss=(LivingEntity)MythicBukkit.inst().getAPIHelper().spawnMythicMob("astral_santuario_"+ids[i],new Location(w,256.5,64,260.5));
            bosses.add(boss);final int index=i;
            Bukkit.getScheduler().runTaskLater(this,()->scale(boss,index,"0+1tick"),1);
            Bukkit.getScheduler().runTaskLater(this,()->scale(boss,index,"3"),60);
            Bukkit.getScheduler().runTaskLater(this,()->scale(boss,index,"10"),200);
        }
        Bukkit.getScheduler().runTaskTimer(this,()->{
            for(World w:worlds)if(helpers(w)>4)check(false,"cap ayudantes "+w.getName());
        },20,20);
        Bukkit.getScheduler().runTaskLater(this,()->{
            for(int i=0;i<6;i++) {
                long n=helpers(worlds.get(i)); check(n==4,"ayudantes seis jefes 90 s jefe="+i+" cantidad="+n);
                boolean solo=bosses.get(i).getScoreboardTags().contains("astral.solo.d140");
                for(var add:worlds.get(i).getLivingEntities())if(add.getScoreboardTags().contains("santuario.adds"))
                    check(add.getScoreboardTags().contains("astral.solo.d140")==solo && !add.getScoreboardTags().contains("astral.san.damage"),
                        "ayudante hereda dano del encuentro, sin +15% de jefe");
            }
        },1801);
        Bukkit.getScheduler().runTaskLater(this,()->{
            var w=worlds.get(4);var p=players.get(4);var id=bosses.get(4).getUniqueId();
            p.teleport(new Location(Bukkit.getWorlds().getFirst(),0,100,0));
            for(var chunk:w.getForceLoadedChunks())chunk.setForceLoaded(false);
            Bukkit.getScheduler().runTaskLater(this,()->{
                boolean unloaded=!w.isChunkLoaded(16,16) || w.unloadChunk(16,16,true);check(unloaded,"descarga chunk real");
                for(int cx=11;cx<=20;cx++)for(int cz=14;cz<=18;cz++)w.getChunkAt(cx,cz).setForceLoaded(true);
                p.teleport(new Location(w,256.5,64,256.5));
                Bukkit.getScheduler().runTaskLater(this,()->{
                    Entity restored=Bukkit.getEntity(id);
                    check(restored instanceof LivingEntity,"entidad recuperada tras chunk");
                    if(restored instanceof LivingEntity living){bosses.set(4,living);scale(living,4,"chunk");}
                },20);
            },45);
        },400);
        getLogger().info("R2 READY");
    }
    @Override public boolean onCommand(CommandSender s,Command c,String l,String[] args) {
        try {
            switch(args[0]) {
                case "setup" -> setup();
                case "regressiondash" -> regressionDash();
                case "balance" -> {
                    World a=worlds.getFirst(),b=worlds.get(1);Player owner=players.getFirst(),p2=players.get(1),p3=players.get(2);
                    var objective=Bukkit.getScoreboardManager().getMainScoreboard().getObjective("astral.wt");
                    group(a,2,1.4,1.5,"solo T5 oculto");group(b,1,1,1,"otra copia sin dueno");
                    objective.getScore(owner.getName()).setScore(6);group(a,1,1,1,"solo T6 exento");objective.getScore(owner.getName()).setScore(5);
                    Location old2=p2.getLocation(),old3=p3.getLocation();p2.teleport(owner.getLocation());group(a,1.2,1.1,1,"duo");
                    p3.teleport(owner.getLocation());group(a,1,1,1,"tres");p2.teleport(old2);p3.teleport(old3);
                    var boss=bosses.getFirst();double before=boss.getHealth();boss.setHealth(before/2);double half=boss.getHealth();
                    Bukkit.getScheduler().runTaskLater(this,()->check(Math.abs(boss.getHealth()-half)<1e-5,"no cura pelea activa"),30);
                    var pub=Bukkit.getScoreboardManager().getMainScoreboard().getObjective("astral.solo");pub.getScore("#pub").setScore(1);
                    group(b,2,1.4,1.5,"interruptor publico");pub.getScore("#pub").setScore(0);
                    group(b,1,1,1,"vuelve privado");
                }
                case "forja" -> forja();
                case "projectile" -> projectile();
                case "dash" -> {
                    int distance=Integer.parseInt(args[1]);var boss=bosses.getFirst();var p=players.getFirst();
                    boss.teleport(new Location(worlds.getFirst(),200.5,64,250.5));Location dest=new Location(worlds.getFirst(),200.5+distance,64,250.5);p.teleport(dest);
                    call("salto",new Class<?>[]{LivingEntity.class},boss);
                    Bukkit.getScheduler().runTaskLater(this,()->check(boss.getLocation().distance(dest)<.3,"embestida distancia="+distance+" llego="+boss.getLocation().distance(dest)),45);
                }
                case "result" -> {
                    Bukkit.dispatchCommand(Bukkit.getConsoleSender(),"astralencuentro estado");
                    getLogger().info("R2 RESULT failures="+failures+" checks="+checks);
                }
            }
        } catch(Exception ex) {failures++;getLogger().severe("R2 EXCEPTION "+ex);ex.printStackTrace();}
        return true;
    }
}
