package astraltest;
import java.util.*;
import org.bukkit.*;
import org.bukkit.entity.Player;
import org.bukkit.inventory.*;
import org.bukkit.plugin.java.JavaPlugin;
import org.bukkit.craftbukkit.*;
import net.minecraft.server.level.*;
import net.minecraft.server.network.*;
import net.minecraft.network.*;
import net.minecraft.network.protocol.PacketFlow;
import com.mojang.authlib.GameProfile;

/** Jugadores NMS locales, sin red ni cambios remotos. */
public final class NavePremiosProbe extends JavaPlugin {
    int failures, checks; Player owner, other;
    void check(boolean ok,String msg){checks++;if(!ok)failures++;getLogger().info("NAVE "+(ok?"PASS ":"FAIL ")+msg);}
    void cmd(String c){Bukkit.dispatchCommand(Bukkit.getConsoleSender(),c);}
    Player fake(String name) throws Exception {
        var server=((CraftServer)Bukkit.getServer()).getServer();
        var world=((CraftWorld)Bukkit.getWorld("world")).getHandle();
        var profile=new GameProfile(UUID.nameUUIDFromBytes(("OfflinePlayer:"+name).getBytes(java.nio.charset.StandardCharsets.UTF_8)),name);
        var fake=new ServerPlayer(server,world,profile,ClientInformation.createDefault());
        var connection=new Connection(PacketFlow.SERVERBOUND);
        connection.channel=new io.netty.channel.embedded.EmbeddedChannel();
        connection.channel.pipeline().addLast("packet_handler",connection);
        connection.address=new java.net.InetSocketAddress("127.0.0.1",0);
        fake.connection=new ServerGamePacketListenerImpl(server,connection,fake,CommonListenerCookie.createInitial(profile,false));
        world.getWorld().getChunkAt(0,0).setForceLoaded(true);fake.setPos(0,100,0);world.addNewPlayer(fake);
        var list=server.getPlayerList();list.players.add(fake);
        for(String key:List.of("playersByUUID","playersByName")) {
            var field=net.minecraft.server.players.PlayerList.class.getDeclaredField(key);field.setAccessible(true);
            ((Map)field.get(list)).put(key.equals("playersByUUID")?profile.id():profile.name().toLowerCase(Locale.ROOT),fake);
        }
        var p=fake.getBukkitEntity();p.setInvulnerable(true);p.setGravity(false);return p;
    }
    ItemStack item(String id,Player p){return Bukkit.getLootTable(NamespacedKey.fromString("astral:item/"+id)).populateLoot(new Random(),new org.bukkit.loot.LootContext.Builder(p.getLocation()).build()).iterator().next();}
    void identify(Player p){cmd("execute as "+p.getName()+" run function astral:navepremios/identify");}
    void reset(Player p){ch.njol.skript.variables.Variables.setVariable("-np.uso::"+p.getUniqueId(),null,null,false);p.setVelocity(new org.bukkit.util.Vector());}
    void gesture(Player p,boolean starting){p.setSneaking(!starting);Bukkit.getPluginManager().callEvent(new org.bukkit.event.player.PlayerToggleSneakEvent(p,starting));}
    void pending(Player p,String key,int note){
        ch.njol.skript.variables.Variables.setVariable("pz.pend.key::"+p.getUniqueId(),key,null,false);
        ch.njol.skript.variables.Variables.setVariable("pz.pend.nota::"+p.getUniqueId(),note,null,false);
    }
    int cores(Player p){return Arrays.stream(p.getInventory().getContents()).filter(Objects::nonNull).filter(i->i.getType()==Material.ECHO_SHARD).mapToInt(ItemStack::getAmount).sum();}
    boolean starts(Player p){p.setGliding(false);var e=new org.bukkit.event.entity.EntityToggleGlideEvent(p,true);Bukkit.getPluginManager().callEvent(e);return !e.isCancelled();}
    void tests() throws Exception {
        owner=fake("ByTrainx");other=fake("OtroJugador");
        cmd("navepremios privado");
        cmd("scoreboard objectives add astral.nota dummy");
        pending(owner,"nave",6);cmd("astralcofre ByTrainx nave");
        check(cores(owner)==2,"nota S da dos nucleos");
        check(owner.hasMetadata("cofre_previos"),"conserva llamada a premios previos");
        cmd("astralcofre ByTrainx nave");check(cores(owner)==2,"repetir reclamo no duplica");
        pending(owner,"nave",1);cmd("astralcofre ByTrainx nave");check(cores(owner)==3,"nota F da un nucleo");
        pending(owner,"bosque",6);cmd("astralcofre ByTrainx bosque");check(cores(owner)==3,"otra mazmorra sin nucleo");
        pending(other,"nave",6);cmd("astralcofre OtroJugador nave");check(cores(other)==0,"otro no recibe en privado");
        cmd("navepremios publico");pending(other,"nave",6);cmd("astralcofre OtroJugador nave");check(cores(other)==2,"publico recibe nota S");
        cmd("navepremios privado");
        var wings=item("alas_vacio",owner);var core=item("nucleo_vacio",owner);
        check(wings.getType()==Material.ELYTRA,"elytra real");
        check(wings.getItemMeta().isUnbreakable(),"indestructible");
        check(core.getType()==Material.ECHO_SHARD && core.getMaxStackSize()==64,"material apilable");
        owner.getInventory().setChestplate(wings);identify(owner);
        check(owner.getScoreboardTags().contains("astral.alas_vacio"),"identifica pecho por custom_data");
        owner.getInventory().setChestplate(new ItemStack(Material.ELYTRA));identify(owner);
        check(!owner.getScoreboardTags().contains("astral.alas_vacio"),"retira etiqueta antigua");
        var renamed=new ItemStack(Material.ELYTRA);var meta=renamed.getItemMeta();meta.setDisplayName("Alas del Vacio");renamed.setItemMeta(meta);
        owner.getInventory().setChestplate(renamed);identify(owner);
        check(!owner.getScoreboardTags().contains("astral.alas_vacio"),"renombrar no identifica");
        owner.getInventory().setItemInOffHand(wings);identify(owner);
        check(!owner.getScoreboardTags().contains("astral.alas_vacio"),"secundaria no sirve");
        owner.getInventory().setChestplate(wings);other.getInventory().setChestplate(wings.clone());
        check(starts(owner),"dueno inicia vuelo privado");
        check(!starts(other),"otro no inicia vuelo privado");
        owner.setGliding(true);reset(owner);gesture(owner,true);
        check(Math.abs(owner.getVelocity().length()-1.6)<0.01,"impulso 1.6");
        owner.setVelocity(new org.bukkit.util.Vector());gesture(owner,true);
        check(owner.getVelocity().length()==0,"recarga evita segundo impulso");
        reset(owner);gesture(owner,false);check(owner.getVelocity().length()==0,"soltar Shift no impulsa");
        owner.setGliding(false);gesture(owner,true);check(owner.getVelocity().length()==0,"en suelo no impulsa");
        other.setGliding(true);reset(other);gesture(other,true);check(other.getVelocity().length()==0,"otro sin impulso privado");
        cmd("navepremios publico");check(starts(other),"apertura publica permite vuelo");
        other.setGliding(true);reset(other);gesture(other,true);check(other.getVelocity().length()>1.59,"publico permite impulso");
        var lobby=Bukkit.createWorld(new WorldCreator("lobby").type(WorldType.FLAT));
        owner.teleport(new Location(lobby,0,100,0));reset(owner);
        check(!starts(owner),"lobby bloqueado");
        owner.setGliding(true);gesture(owner,true);check(owner.getVelocity().length()==0,"lobby sin impulso");
        owner.teleport(new Location(Bukkit.getWorld("world"),0,100,0));owner.setGliding(true);
        reset(owner);
        ch.njol.skript.variables.Variables.setVariable("-np.uso::"+owner.getUniqueId(),new ch.njol.skript.util.Date(System.currentTimeMillis()-4100),null,false);
        gesture(owner,true);check(owner.getVelocity().length()>1.59,"recarga vencida permite impulso");
        cmd("navepremios privado");
        other.setGliding(true);
        Bukkit.getScheduler().runTaskLater(this,()->{
            check(!other.isGliding(),"cerrar acceso revoca vuelo en curso");
            cmd("navepremios publico");
            getLogger().info("NAVE RESULT checks="+checks+" failures="+failures);
        },7);
    }
    @Override public void onEnable(){getCommand("naveprobe").setExecutor((s,c,l,a)->{Bukkit.getScheduler().runTask(this,()->{try{
        if(a.length>0 && a[0].equals("persist")){
            check(Boolean.TRUE.equals(ch.njol.skript.variables.Variables.getVariable("navepremios.publico",null,false)),"interruptor persiste tras reinicio");
            cmd("navepremios privado");
            getLogger().info("NAVE PERSIST failures="+failures);
        }else tests();
    }catch(Throwable t){failures++;t.printStackTrace();getLogger().info("NAVE EXCEPTION failures="+failures);}});return true;});}
}
