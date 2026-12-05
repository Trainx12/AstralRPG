import java.util.*;
import org.bukkit.*;
import org.bukkit.command.*;
import org.bukkit.entity.*;
import org.bukkit.inventory.*;
import org.bukkit.plugin.java.JavaPlugin;
import org.bukkit.craftbukkit.*;
import net.minecraft.server.level.*;
import net.minecraft.server.network.*;
import net.minecraft.network.*;
import net.minecraft.network.protocol.PacketFlow;
import com.mojang.authlib.GameProfile;

/** Solo ensayo local, con jugadores NMS y recetas reales. */
public final class ForjaRenacerProbe extends JavaPlugin {
    int failures, checks;
    void check(boolean ok,String text) {checks++;if(!ok)failures++;getLogger().info("FORJATEST "+(ok?"PASS ":"FAIL ")+text);}
    void command(String text) {
        var server=((CraftServer)Bukkit.getServer()).getServer();
        server.getCommands().performPrefixedCommand(server.createCommandSourceStack().withSuppressedOutput(),text);
    }
    Player fake(String name) throws Exception {
        var server=((CraftServer)Bukkit.getServer()).getServer();
        var world=((CraftWorld)Bukkit.getWorlds().getFirst()).getHandle();
        var profile=new GameProfile(UUID.randomUUID(),name);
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
        Player p=fake.getBukkitEntity();p.setInvulnerable(true);p.setGravity(false);return p;
    }
    ItemStack item(String id) {
        return Bukkit.getLootTable(NamespacedKey.fromString("astral:item/"+id)).populateLoot(new Random(1),
            new org.bukkit.loot.LootContext.Builder(Bukkit.getWorlds().getFirst().getSpawnLocation()).build()).iterator().next();
    }
    List<ItemStack> ingredients(com.google.gson.JsonObject row) {
        List<ItemStack> items=new ArrayList<>();
        for(var el:row.getAsJsonArray("ingredients")) {
            var a=el.getAsJsonArray();
            ItemStack it=a.get(0).getAsString().equals("c")?item(a.get(1).getAsString()):new ItemStack(Material.matchMaterial(a.get(1).getAsString()));
            it.setAmount(a.get(2).getAsInt());items.add(it);
        }
        return items;
    }
    boolean has(ItemStack it,String id) {return it!=null && it.hasItemMeta() && java.util.regex.Pattern.compile("\\bid:\\s*\""+id+"\"").matcher(it.getItemMeta().getAsComponentString()).find();}
    void scores(Player p,int r,int s) {
        for(var e:Map.of("astral.renac",r,"astral.santuario",s).entrySet()) {
            if(e.getValue()<0)command("scoreboard players reset "+p.getName()+" "+e.getKey());
            else command("scoreboard players set "+p.getName()+" "+e.getKey()+" "+e.getValue());
        }
    }
    public boolean onCommand(CommandSender s,Command c,String l,String[] args) {
        Bukkit.getScheduler().runTask(this,()->runTests());return true;
    }
    void runTests() {
        try {
            command("scoreboard objectives add astral.tmp dummy");
            command("scoreboard objectives add astral.renac dummy");
            command("scoreboard objectives add astral.santuario dummy");
            command("scoreboard players set #fq astral.tmp 0");
            var rows=com.google.gson.JsonParser.parseReader(new java.io.InputStreamReader(getResource("mesa.json"))).getAsJsonArray();
            Bukkit.getWorlds().getFirst().getChunkAt(0,0).setForceLoaded(true);
            Player p=fake("ByTrainx");p.setOp(true);p.setSneaking(true);
            long delay=1;
            for(String id:List.of("espada_6","berserker_6_helmet","taladro_titanio","espada_5")) {
                int rid=0;com.google.gson.JsonObject row=null;
                for(int i=0;i<rows.size();i++)if(rows.get(i).getAsJsonObject().get("output").getAsString().equals(id)){rid=i+1;row=rows.get(i).getAsJsonObject();break;}
                if(row==null)throw new IllegalStateException(id);
                final var chosenRow=row;final int chosenRid=rid;
                for(int[] rs:List.of(new int[]{0,1},new int[]{1,1},new int[]{1,0},new int[]{-1,1})) {
                    boolean expected=id.equals("espada_5") || rs[0]>=1 && rs[1]==1;
                    Bukkit.getScheduler().runTaskLater(this,()->{
                    scores(p,rs[0],rs[1]);p.getInventory().clear();
                    for(var it:ingredients(chosenRow))p.getInventory().addItem(it);
                    var before=Arrays.stream(p.getInventory().getStorageContents()).map(it->it==null?null:it.clone()).toArray(ItemStack[]::new);
                    command("execute as "+p.getName()+" at @s run function astral:forge/r/"+chosenRid);
                    boolean made=Arrays.stream(p.getInventory().getContents()).anyMatch(it->has(it,id));
                    check(made==expected,"guia OP "+id+" renac="+rs[0]+" sant="+rs[1]);
                    if(!expected)check(Arrays.equals(before,p.getInventory().getStorageContents()),"sin consumo guia "+id);
                    // Mismos ingredientes tirados sobre el altar: ambos logros en el mismo jugador.
                    for(var ent:p.getWorld().getEntities())if(ent instanceof Item)ent.remove();
                    List<Item> dropped=new ArrayList<>();
                    for(var it:ingredients(chosenRow)) {
                        var drop=p.getWorld().dropItem(p.getLocation(),it);drop.setVelocity(new org.bukkit.util.Vector());drop.setGravity(false);drop.setPickupDelay(32767);dropped.add(drop);
                    }
                    var anchor=dropped.getFirst();anchor.addScoreboardTag("forjatest");
                    Bukkit.getScheduler().runTaskLater(this,()->{
                    p.setSneaking(true); // El cliente NMS simulado no envia paquetes de agacharse.
                    ((org.bukkit.craftbukkit.entity.CraftPlayer)p).getHandle().setPose(net.minecraft.world.entity.Pose.CROUCHING);
                    command("execute as @e[tag=forjatest,limit=1] at @s store result score #altar astral.tmp run function astral:altar/r/"+id);
                    boolean altarMade=p.getWorld().getEntities().stream().anyMatch(ent->ent instanceof Item it && has(it.getItemStack(),id));
                    check(altarMade==expected,"altar OP "+id+" renac="+rs[0]+" sant="+rs[1]);
                    if(expected && !altarMade) {
                        command("execute at "+p.getName()+" store result score #items astral.tmp if entity @e[type=item,distance=..5]");
                        command("execute at "+p.getName()+" store result score #near astral.tmp if entity @a[distance=..5]");
                        command("execute at "+p.getName()+" store result score #sneak astral.tmp if entity @a[distance=..5,predicate=astral:sneaking]");
                        command("execute at "+p.getName()+" store result score #ren astral.tmp if entity @a[distance=..5,scores={astral.renac=1..,astral.santuario=1}]");
                        var objective=Bukkit.getScoreboardManager().getMainScoreboard().getObjective("astral.tmp");
                        getLogger().info("FORJADEBUG altar="+objective.getScore("#altar").getScore()+" items="+objective.getScore("#items").getScore()+" near="+objective.getScore("#near").getScore()+" sneak="+objective.getScore("#sneak").getScore()+" ren="+objective.getScore("#ren").getScore());
                    }
                    if(!expected)check(dropped.stream().noneMatch(Item::isDead),"sin consumo altar "+id);
                    },1L);
                    },delay);
                    delay+=3;
                }
            }
            Bukkit.getScheduler().runTaskLater(this,()->getLogger().info("FORJATEST DONE checks="+checks+" failures="+failures),delay+2);
        } catch(Throwable e) {getLogger().severe("FORJATEST FAIL "+e);e.printStackTrace();}
    }
}
