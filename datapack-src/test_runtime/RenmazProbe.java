package astraltest;

import java.util.*;
import org.bukkit.*;
import org.bukkit.entity.*;
import org.bukkit.plugin.java.JavaPlugin;
import org.bukkit.craftbukkit.*;
import net.minecraft.server.level.*;
import net.minecraft.server.network.*;
import net.minecraft.network.*;
import net.minecraft.network.protocol.PacketFlow;
import com.mojang.authlib.GameProfile;

/** Ensayo local de las copias de mazmorra (Skript): party, copia libre, ocupada y salida por tiempo. */
public final class RenmazProbe extends JavaPlugin {
    final Map<String, Player> p = new LinkedHashMap<>(); int failures;
    static final String FLAT = "{\"layers\":[{\"block\":\"minecraft:air\",\"height\":1}],\"biome\":\"minecraft:the_void\"}";
    World world(String name) {
        var w = Bukkit.getWorld(name);
        return w != null ? w : Bukkit.createWorld(new WorldCreator(name).type(WorldType.FLAT).generatorSettings(FLAT).generateStructures(false));
    }
    void cmd(String c) {
        var server=((CraftServer)Bukkit.getServer()).getServer();
        server.getCommands().performPrefixedCommand(server.createCommandSourceStack(),c);
    }
    Object variable(String key) { return ch.njol.skript.variables.Variables.getVariable(key,null,false); }
    void variable(String key,Object value) { ch.njol.skript.variables.Variables.setVariable(key,value,null,false); }
    int score(String holder,String objective) { return Bukkit.getScoreboardManager().getMainScoreboard().getObjective(objective).getScore(holder).getScore(); }
    void move(Player player,String w) { player.teleport(new Location(world(w),0.5,100,0.5)); }
    LivingEntity mob;
    interface Action { void run() throws Exception; }
    void later(Action action) {
        Bukkit.getScheduler().runTaskLater(this,()->{try {action.run();} catch(Throwable ex) {
            failures++;getLogger().severe("RENMAZ EXCEPTION "+ex);ex.printStackTrace();
        }},4);
    }
    LivingEntity roll(String w) {
        var z=world(w).spawn(new Location(world(w),0.5,100,0.5),Zombie.class);
        z.setAI(false);z.setSilent(true);
        cmd("execute as "+z.getUniqueId()+" at @s run function astral:mob/roll");
        return z;
    }
    void bossHealth(double want) {
        var a=mob.getAttribute(org.bukkit.attribute.Attribute.MAX_HEALTH);
        check(Math.abs(a.getValue()/want-1)<0.0001,"jefe vida="+a.getValue()+" esperada="+want);
    }
    int encounterTier(World w) throws Exception {
        var plugin=Bukkit.getPluginManager().getPlugin("AstralEncuentros");
        var method=plugin.getClass().getDeclaredMethod("tier",World.class);method.setAccessible(true);
        return ((Number)method.invoke(null,w)).intValue();
    }
    @Override public boolean onCommand(org.bukkit.command.CommandSender sender,org.bukkit.command.Command command,String label,String[] args) {
      try {
        var runtime=(astral.AstralProgression)Bukkit.getPluginManager().getPlugin("AstralProgression");
        switch(args[0]) {
        case "setup" -> {
            runtime.getConfig().set("mythic.astral_renmaz_probe.boss",true);
            runtime.getConfig().set("mythic.astral_renmaz_probe.tier",1);
            for(String w:List.of("lobby","bosque","bosque_2","infinita","fosa","nave")) {
                World world=world(w);world.getBlockAt(0,99,0).setType(Material.STONE);
                world.setDifficulty(Difficulty.NORMAL);
                world.setGameRule(GameRules.SPAWN_MOBS,false);
            }
            for(String o:List.of("astral.tmp","astral.mt","astral.renac","astral.wt")) cmd("scoreboard objectives add "+o+" dummy");
            p.put("owner",fake("ByTrainx"));p.put("other",fake("OtroJugador"));
            for(Player player:p.values()){player.setInvulnerable(true);player.setAllowFlight(true);player.setFlying(true);}
            cmd("scoreboard players set ByTrainx astral.renac 1");
            cmd("scoreboard players set OtroJugador astral.renac 3");
            variable("astral.renac::"+p.get("owner").getUniqueId(),1L);
            variable("astral.renac::"+p.get("other").getUniqueId(),3L);
            cmd("renmaz publico no");
        }
        case "private" -> {
            cmd("rmtest ByTrainx habilita");cmd("rmtest OtroJugador habilita");
            later(()->{
            check(p.get("owner").getScoreboardTags().contains("probe.ok"),"privado habilita dueno renacido");
            check(!p.get("other").getScoreboardTags().contains("probe.ok"),"privado no habilita otro renacido");
            cmd("renmaz publico si");cmd("rmtest OtroJugador habilita");
            later(()->{
            check(p.get("other").getScoreboardTags().contains("probe.ok"),"publico habilita otro N3");
            cmd("renmaz publico no");
            });});
        }
        case "normal" -> {
            cmd("mazentrar OtroJugador bosque");
            later(()->{
            check(p.get("other").getWorld().getName().equals("bosque"),"entrada comun no renacida en privado");
            check(score("bosque","astral.renmaz")==0,"copia normal sigue 0");
            check(encounterTier(world("bosque"))==1,"balance de grupo normal sigue T1");
            var z=roll("bosque");later(()->{check(z.getScoreboardTags().contains("astral.mt1"),"mob normal T1");
            check(Math.abs(z.getAttribute(org.bukkit.attribute.Attribute.MAX_HEALTH).getValue()-500)<1,"vida normal T1");
            });});
        }
        case "reborn" -> {
            cmd("mazentrar ByTrainx bosque");
            later(()->{
            check(p.get("owner").getWorld().getName().equals("bosque_2"),"entrada dueno en segunda copia");
            check(score("bosque_2","astral.renmaz")==1,"marca antes de apariciones");
            check(encounterTier(world("bosque_2"))==6,"balance de grupo usa T6 real");
            var z=roll("bosque_2");later(()->{check(z.getScoreboardTags().contains("astral.mt6"),"mob renacido T6");
            check(Math.abs(z.getAttribute(org.bukkit.attribute.Attribute.MAX_HEALTH).getValue()-1250000)<1,"vida T6");
            check(z.customName()!=null && net.kyori.adventure.text.serializer.plain.PlainTextComponentSerializer.plainText().serialize(z.customName()).contains("T6"),"nombre muestra T6");
            });});
        }
        case "boss" -> {
            later(()->{
                var at=p.get("owner").getLocation().clone().add(2,0,0);
                at.getChunk().load();at.getWorld().addPluginChunkTicket(at.getBlockX()>>4,at.getBlockZ()>>4,this);
                mob=(LivingEntity)io.lumine.mythic.bukkit.MythicBukkit.inst().getAPIHelper().spawnMythicMob("astral_renmaz_probe",at);
            });
        }
        case "bosscheck" -> {
            getLogger().info("RENMAZ jefe diagnostico mundo="+mob.getWorld().getName()+" valid="+mob.isValid()+" dead="+mob.isDead()+" tags="+mob.getScoreboardTags()+" marca="+score("bosque_2","astral.renmaz"));
            bossHealth(31250000);
            check(mob.getScoreboardTags().contains("astral.rmjt6"),"jefe snapshot T6");
            check(runtime.tier(mob)==6,"XP jefe usa tier6");
            check(Math.abs(runtime.reward(mob)-217*8)<0.01,"recompensa XP tier6 de jefe");
            cmd("rmtest ByTrainx damage");
            later(()->{
            check(p.get("owner").hasMetadata("rm.damage") && p.get("owner").getMetadata("rm.damage").getFirst().asDouble()==1120,"dano jefe T6");
            });
        }
        case "late" -> {
            move(p.get("owner"),"lobby");
            variable("-party.lider::"+p.get("owner").getUniqueId(),"test");
            variable("-party.miembros::test::1",p.get("other"));variable("-party.miembros::test::2",p.get("owner"));
            cmd("mazentrar ByTrainx bosque");
            later(()->{
            check(p.get("owner").getWorld().getName().equals("bosque"),"companero tardio entra a copia existente");
            check(score("bosque","astral.renmaz")==1,"entrada tardia activa marca");
            cmd("scoreboard players set ByTrainx astral.renac 3");cmd("mazentrar ByTrainx bosque");
            variable("astral.renac::"+p.get("owner").getUniqueId(),3L);
            later(()->{
            check(score("bosque","astral.renmaz")==1,"N3 no acumula otro +5");
            cmd("rmtest ByTrainx tier");later(()->{check(p.get("owner").getMetadata("rm.tier").getFirst().asDouble()==6,"tier efectivo sigue 6");
            variable("-party.lider::"+p.get("owner").getUniqueId(),null);
            });});});
        }
        case "infinite" -> {
            move(p.get("owner"),"lobby");
            cmd("infelegir ByTrainx tier 8");cmd("infelegir ByTrainx vel 1");
            later(()->{
            check(((Number)variable("-inf.tier::infinita")).intValue()==11,"Infinita VIII+5 usa X+");
            check(((Number)variable("-inf.plus::infinita")).intValue()==2,"X+ base1 mas2 = tres niveles");
            check(((Number)variable("-inf.t0::infinita")).intValue()==13,"ranking arranque real13");
            });
        }
        case "reward" -> {
            move(p.get("owner"),"bosque");cmd("mazpuntaje inicio bosque");cmd("mazpuntaje fin bosque");
            later(()->{
            check(((Number)variable("pz.pend.tier::"+p.get("owner").getUniqueId())).intValue()==6,"cofre guarda tier6 de victoria");
            move(p.get("owner"),"lobby");
            });
        }
        case "leave" -> {for(Player player:p.values()) move(player,"lobby");}
        case "empty" -> {
            check(score("bosque","astral.renmaz")==0 && score("bosque_2","astral.renmaz")==0,"copias vacias vuelven a0");
            check(((Number)variable("pz.pend.tier::"+p.get("owner").getUniqueId())).intValue()==6,"cofre no pierde tier al vaciar copia");
            check(score("infinita","astral.renmaz")==0,"Infinita vacia limpia marca");
        }
        case "extras" -> {
            cmd("scoreboard players set fosa astral.renmaz 1");
            cmd("scoreboard players set nave astral.renmaz 1");
            cmd("scoreboard players set santuario_azeroth astral.renmaz 1");
            later(()->{
                var f=roll("fosa");var n=roll("nave");var s=roll("world_minecraft_santuario_azeroth");
                later(()->{
                    check(f.getScoreboardTags().contains("astral.mt8"),"Fosa T8");
                    check(n.getScoreboardTags().contains("astral.mt10"),"Nave T10");
                    check(s.getScoreboardTags().contains("astral.mt10"),"Santuario T10");
                    for(var entity:List.of(n,s)) check(Math.abs(entity.getAttribute(org.bukkit.attribute.Attribute.MAX_HEALTH).getValue()/937500000-1)<0.0001,"T10 conserva x1.5 de vida");
                });
            });
        }
        case "claim" -> {
            var economy=Bukkit.getServicesManager().getRegistration(net.milkbowl.vault.economy.Economy.class).getProvider();
            double before=economy.getBalance(p.get("owner"));
            cmd("astralcofre ByTrainx bosque");
            later(()->{
                double paid=economy.getBalance(p.get("owner"))-before;
                check(paid>=48000,"cobro usa ruleta T6 tras salir: "+paid);
                check(variable("pz.pend.tier::"+p.get("owner").getUniqueId())==null,"cobro consume snapshot");
                double total=economy.getBalance(p.get("owner"));cmd("astralcofre ByTrainx bosque");
                later(()->check(economy.getBalance(p.get("owner"))==total,"reclamo repetido no duplica"));
            });
        }
        case "result" -> getLogger().info("RENMAZ RESULT failures="+failures);
        }
      } catch(Throwable ex) {failures++;getLogger().severe("RENMAZ EXCEPTION "+ex);ex.printStackTrace();}
      return true;
    }
    void check(boolean ok, String s) { if (!ok) failures++; getLogger().info("RENMAZ " + (ok ? "PASS " : "FAIL ") + s); }
    Player fake(String name) throws Exception {
        var server = ((CraftServer) Bukkit.getServer()).getServer(); var w = ((CraftWorld) world("lobby")).getHandle();
        var profile = new GameProfile(UUID.randomUUID(), name); var fake = new ServerPlayer(server, w, profile, ClientInformation.createDefault());
        var connection = new Connection(PacketFlow.SERVERBOUND); connection.channel = new io.netty.channel.embedded.EmbeddedChannel();
        connection.channel.pipeline().addLast("packet_handler", connection); connection.address = new java.net.InetSocketAddress("127.0.0.1", 0);
        fake.connection = new ServerGamePacketListenerImpl(server, connection, fake, CommonListenerCookie.createInitial(profile, false));
        fake.setPos(0.5, 100, 0.5); w.addNewPlayer(fake); var list = server.getPlayerList(); list.players.add(fake);
        for (String key : List.of("playersByUUID", "playersByName")) {
            var f = net.minecraft.server.players.PlayerList.class.getDeclaredField(key); f.setAccessible(true);
            ((Map) f.get(list)).put(key.equals("playersByUUID") ? profile.id() : profile.name().toLowerCase(Locale.ROOT), fake);
        }
        var ch = (io.netty.channel.embedded.EmbeddedChannel) connection.channel;
        Bukkit.getScheduler().runTaskTimer(this, () -> ch.releaseOutbound(), 1, 1);
        var player = fake.getBukkitEntity(); player.setGameMode(GameMode.SURVIVAL); return player;
    }
}
