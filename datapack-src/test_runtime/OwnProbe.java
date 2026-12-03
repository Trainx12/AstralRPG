import java.util.*;
import org.bukkit.*;
import org.bukkit.command.*;
import org.bukkit.entity.*;
import org.bukkit.generator.ChunkGenerator;
import org.bukkit.plugin.java.JavaPlugin;
import org.bukkit.craftbukkit.*;
import net.minecraft.server.level.*;
import net.minecraft.server.network.*;
import net.minecraft.network.*;
import net.minecraft.network.protocol.PacketFlow;
import com.mojang.authlib.GameProfile;

/** Ensayo aislado: jugadores NMS sin cliente. Nunca instalar en produccion. */
public final class OwnProbe extends JavaPlugin {
    @Override public void onEnable() {
        try {
            var c=Class.forName("astral.AstralEntityWorlds").getDeclaredConstructor(JavaPlugin.class);
            c.setAccessible(true);c.newInstance(this);
        } catch(Exception e) {throw new RuntimeException(e);}
    }
    List<String> candidates;
    List<Player> players=new ArrayList<>();
    int failures;
    void check(boolean ok,String text) {if(!ok)failures++; getLogger().info("OWNPROBE "+(ok?"PASS ":"FAIL ")+text);}
    void command(String text) {
        var server=((CraftServer)Bukkit.getServer()).getServer();
        server.getCommands().performPrefixedCommand(server.createCommandSourceStack().withSuppressedOutput(),text);
    }
    void function(String f) {command("function "+f);}
    Player fake(String name) throws Exception {
        var server=((CraftServer)Bukkit.getServer()).getServer();
        var world=((CraftWorld)Bukkit.getWorlds().getFirst()).getHandle();
        var profile=new GameProfile(UUID.nameUUIDFromBytes(("OwnProbe:"+name).getBytes()),name);
        var fake=new ServerPlayer(server,world,profile,ClientInformation.createDefault());
        var conn=new Connection(PacketFlow.SERVERBOUND);
        conn.channel=new io.netty.channel.embedded.EmbeddedChannel();
        conn.channel.pipeline().addLast("packet_handler",conn);
        conn.address=new java.net.InetSocketAddress("127.0.0.1",0);
        fake.connection=new ServerGamePacketListenerImpl(server,conn,fake,CommonListenerCookie.createInitial(profile,false));
        fake.setPos(0,80,0);world.addNewPlayer(fake);
        var list=server.getPlayerList();list.players.add(fake);
        for(String key:List.of("playersByUUID","playersByName")) {
            var field=net.minecraft.server.players.PlayerList.class.getDeclaredField(key);field.setAccessible(true);
            ((Map)field.get(list)).put(key.equals("playersByUUID")?profile.id():name.toLowerCase(Locale.ROOT),fake);
        }
        Player p=fake.getBukkitEntity();p.setInvulnerable(true);p.setGravity(false);
        return p;
    }
    public boolean onCommand(CommandSender s,Command c,String l,String[] a) {
        Bukkit.getScheduler().runTask(this,()->{try { setup(); } catch(Throwable e){fail(e);}});return true;
    }
    void fail(Throwable e) {getLogger().severe("OWNPROBE FAIL "+e);e.printStackTrace();getLogger().info("OWNPROBE DONE");}
    void setup() throws Exception {
        candidates=new ArrayList<>(new String(getResource("candidates.txt").readAllBytes(),java.nio.charset.StandardCharsets.UTF_8).lines().toList());
        List<String> worldnames=new ArrayList<>(new String(getResource("worldnames.txt").readAllBytes(),java.nio.charset.StandardCharsets.UTF_8).lines().toList());
        for(int i=0;i<69;i++)worldnames.add("own_extra_"+i);
        for(String name:worldnames) {
            if(Bukkit.getWorlds().size()>=78)break;
            if(Bukkit.getWorld(NamespacedKey.minecraft(name))!=null)continue;
            World w=new WorldCreator(name).generator(new Empty()).createWorld();
            w.setChunkForceLoaded(0,0,true);w.setChunkForceLoaded(1,0,true);
        }
        check(Bukkit.getWorlds().size()==78,"78 mundos");
        for(int i=0;i<3;i++)players.add(fake("OwnPlayer"+i));
        var worlds=Bukkit.getWorlds();
        for(int i=0;i<1000;i++) {
            World w=i<120?worlds.getFirst():worlds.get(9+i%69);
            Zombie mob=w.spawn(new Location(w,i%16,80,(i/16)%16),Zombie.class);
            mob.setAI(false);mob.setGravity(false);mob.setInvulnerable(true);
            mob.addScoreboardTag("astral.seen");mob.addScoreboardTag("astral.hpname");mob.addScoreboardTag("ownprobe.mob");
        }
        // Todos los benchmarks corren sin schedules duplicados. Los clocks reales
        // entre muestras no forman parte de los tiempos declarados.
        Bukkit.getScheduler().runTaskLater(this,()->{try {verify();equipBenchmark();benchmark(0,-50,new double[200],new double[200]);}catch(Throwable e){fail(e);}},5);
    }
    void equipBenchmark() {
        for(int i=0;i<players.size();i++) {
            Player p=players.get(i);int t=1+i*4;p.getInventory().clear();
            for(String[] piece:new String[][]{{"head","helmet"},{"chest","chestplate"},{"legs","leggings"},{"feet","boots"}})
                command("loot replace entity "+p.getName()+" armor."+piece[0]+" loot astral:item/berserker_"+t+"_"+piece[1]);
            command("loot replace entity "+p.getName()+" weapon.mainhand loot astral:item/espada_"+t);
            for(int slot=1;slot<27;slot++)command("item replace entity "+p.getName()+" container."+slot+" with minecraft:cobblestone 64");
            command("execute as "+p.getName()+" run function astral:upgrade/check");
        }
    }
    void verify() {
        check(Bukkit.getOnlinePlayers().size()==3,"tres jugadores NMS con equipo Astral");
        Player p=players.getFirst();
        for(int tier=1;tier<=10;tier++) {
            p.getInventory().clear();
            for(String slot:List.of("armor.head","weapon.mainhand","weapon.offhand","container.35")) {
                command("item replace entity "+p.getName()+" "+slot+" with minecraft:diamond_sword[minecraft:custom_data={astral:{type:\"weapon\",tier:"+tier+",v:32}}]");
                compareLevel(p,"T"+tier+" "+slot);
            }
            command("item replace entity "+p.getName()+" weapon.mainhand with minecraft:carrot_on_a_stick[minecraft:custom_data={astral:{type:\"staff\",tier:"+tier+",v:32}}]");
            compareLevel(p,"baston T"+tier);
            command("item replace entity "+p.getName()+" weapon.mainhand with minecraft:carrot_on_a_stick[minecraft:custom_data={astral:{type:\"staff\",id:\"varita_curacion\",tier:10,v:32}}]");
            compareLevel(p,"varita excluida T"+tier);
            command("item replace entity "+p.getName()+" armor.chest with minecraft:diamond_chestplate[minecraft:custom_data={astral:{type:\"armor\",tier:"+tier+",v:32}}]");
            compareLevel(p,"armadura T"+tier);
        }
        p.getInventory().clear();compareLevel(p,"sin equipo");
        for(String slot:List.of("container.0","container.35","armor.head","weapon.offhand")) {
            p.getInventory().clear();
            command("loot replace entity "+p.getName()+" "+slot+" loot astral:item/espada_1");
            command("item modify entity "+p.getName()+" "+slot+" ownprobe:old_version");
            var initial=cloneItems(p);
            check(Arrays.stream(initial).anyMatch(Objects::nonNull),"objeto real para migracion "+slot);
            command("execute as "+p.getName()+" run function astral:upgrade/check");
            var expected=cloneItems(p);
            check(!Arrays.equals(initial,expected),"objeto viejo actualizado "+slot);
            p.getInventory().setContents(initial);
            command("execute as "+p.getName()+" run function ownprobe:after/upgrade/check");
            check(Arrays.equals(expected,cloneItems(p)),"migracion equivalente "+slot);
        }
        for(String data:List.of("{}","{PublicBukkitValues:{otro:1}}","{PublicBukkitValues:{\"expendablebackpacks:backpack_uuid\":\"prueba\"}}")) {
            p.getInventory().clear();
            command("item replace entity "+p.getName()+" armor.head with minecraft:player_head[minecraft:custom_data="+data+"]");
            var initial=cloneItems(p);function("ownprobe:before_wrap/loop/t5");var expected=cloneItems(p);
            p.getInventory().setContents(initial);function("ownprobe:after_wrap/loop/t5");
            check(Arrays.equals(expected,cloneItems(p)),"mochila misma deteccion "+data);
        }
        p.getInventory().clear();
    }
    org.bukkit.inventory.ItemStack[] cloneItems(Player p) {
        return Arrays.stream(p.getInventory().getContents()).map(i->i==null?null:i.clone()).toArray(org.bukkit.inventory.ItemStack[]::new);
    }
    List<Integer> levels(Player p) {
        return List.of("lvl","ht","wt","at").stream().map(k->Bukkit.getScoreboardManager().getMainScoreboard().getObjective("astral."+k).getScore(p.getName()).getScore()).toList();
    }
    void compareLevel(Player p,String text) {
        command("execute as "+p.getName()+" run function astral:player/lvl");var before=levels(p);
        var tags=new HashSet<>(p.getScoreboardTags());
        command("execute as "+p.getName()+" run function ownprobe:after/player/lvl");
        check(before.equals(levels(p)) && tags.equals(p.getScoreboardTags()),"nivel equivalente "+text);
    }
    double measure(String f) {int calls=f.endsWith("/total")?1:5;long start=System.nanoTime();for(int i=0;i<calls;i++)function(f);return (System.nanoTime()-start)/(calls*1000000.0);}
    void benchmark(int group,int sample,double[] old,double[] next) {
        try {
            String n=candidates.get(group);int end=Math.min(sample+(n.equals("total")?1:10),200);
            for(int i=sample;i<end;i++) {
                double a,b;
                if(i%2==0){a=measure("ownprobe:before_wrap/"+n);b=measure("ownprobe:after_wrap/"+n);}
                else {b=measure("ownprobe:after_wrap/"+n);a=measure("ownprobe:before_wrap/"+n);}
                if(i>=0){old[i]=a;next[i]=b;}
            }
            if(end<200)Bukkit.getScheduler().runTaskLater(this,()->benchmark(group,end,old,next),1);
            else {
                getLogger().info(String.format(Locale.ROOT,"OWNPROBE BENCH %s before_ms_call=%.5f after_ms_call=%.5f samples=200 calls=%d",n,Arrays.stream(old).average().orElseThrow(),Arrays.stream(next).average().orElseThrow(),n.equals("total")?1:5));
                if(group+1<candidates.size())Bukkit.getScheduler().runTaskLater(this,()->benchmark(group+1,-50,new double[200],new double[200]),1);
                else getLogger().info("OWNPROBE DONE failures="+failures);
            }
        }catch(Throwable e){fail(e);}
    }
    public static final class Empty extends ChunkGenerator {
        @Override public Location getFixedSpawnLocation(World w,Random r){return new Location(w,0,80,0);}
        @Override public ChunkData generateChunkData(World w,Random r,int x,int z,BiomeGrid b){return createChunkData(w);}
    }
}
