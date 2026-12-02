package astraltest;

import java.util.*;
import org.bukkit.*;
import org.bukkit.attribute.Attribute;
import org.bukkit.command.*;
import org.bukkit.entity.*;
import org.bukkit.event.*;
import org.bukkit.event.entity.*;
import org.bukkit.plugin.java.JavaPlugin;
import org.bukkit.craftbukkit.CraftServer;
import org.bukkit.craftbukkit.CraftWorld;
import net.minecraft.server.level.*;
import net.minecraft.server.network.*;
import net.minecraft.network.*;
import net.minecraft.network.protocol.PacketFlow;
import com.mojang.authlib.GameProfile;
import dev.aurelium.auraskills.api.AuraSkillsApi;
import dev.aurelium.auraskills.api.skill.Skills;
import dev.aurelium.auraskills.api.stat.Stats;
import astral.AstralDefensaXP;

/** Jugadores NMS sin cliente; eventos sinteticos por la cadena real de AuraSkills/Paper. */
public final class DefensaXPProbe extends JavaPlugin implements Listener {
    int failures, checks;
    Map<String,Player> players = new HashMap<>();
    EntityDamageEvent actual;
    double finalDamage;
    boolean cancel;
    Zombie mob;
    void check(boolean ok, String text) {
        checks++; if (!ok) failures++;
        getLogger().info("DFXP " + (ok ? "PASS " : "FAIL ") + text);
    }
    void cmd(String text) { Bukkit.dispatchCommand(Bukkit.getConsoleSender(), text); }
    int score(Player p, String o) {
        return Bukkit.getScoreboardManager().getMainScoreboard().getObjective(o).getScore(p.getName()).getScore();
    }
    Player player(String name) throws Exception {
        var server = ((CraftServer)Bukkit.getServer()).getServer();
        var world = ((CraftWorld)Bukkit.getWorlds().getFirst()).getHandle();
        var profile = new GameProfile(UUID.nameUUIDFromBytes(("OfflinePlayer:"+name).getBytes()), name);
        var fake = new ServerPlayer(server, world, profile, ClientInformation.createDefault());
        var connection = new Connection(PacketFlow.SERVERBOUND);
        connection.channel = new io.netty.channel.embedded.EmbeddedChannel();
        connection.channel.pipeline().addLast("packet_handler", connection);
        connection.address = new java.net.InetSocketAddress("127.0.0.1", 0);
        fake.connection = new ServerGamePacketListenerImpl(server,connection,fake,CommonListenerCookie.createInitial(profile,false));
        fake.setPos(0,-59,0); world.addNewPlayer(fake);
        var list=server.getPlayerList(); list.players.add(fake);
        for (String fieldName : List.of("playersByUUID","playersByName")) {
            var f=net.minecraft.server.players.PlayerList.class.getDeclaredField(fieldName); f.setAccessible(true);
            ((Map)f.get(list)).put(fieldName.equals("playersByUUID")?profile.id():name.toLowerCase(Locale.ROOT),fake);
        }
        Player p=fake.getBukkitEntity(); p.setGameMode(GameMode.SURVIVAL); p.setInvulnerable(true);
        p.addAttachment(this,"auraskills.skill.defense",true);
        Bukkit.getPluginManager().callEvent(new org.bukkit.event.player.PlayerJoinEvent(p,net.kyori.adventure.text.Component.empty()));
        AuraSkillsApi.get().getUserManager().loadUser(p.getUniqueId());
        p.getAttribute(Attribute.MAX_HEALTH).setBaseValue(1000); p.setHealth(1000);
        players.put(name,p); return p;
    }
    @EventHandler(priority=EventPriority.MONITOR)
    public void last(EntityDamageEvent e) {
        if (e==actual) { e.setDamage(finalDamage); if (cancel) e.setCancelled(true); }
    }
    @Override public boolean onCommand(CommandSender s, Command c, String l, String[] a) {
      try {
        switch(a[0]) {
          case "players" -> {
            player("ByTrainx"); player("DefOtro");
            mob=players.get("ByTrainx").getWorld().spawn(new Location(Bukkit.getWorlds().getFirst(),3,-59,0),Zombie.class);
            mob.setAI(false);
            Bukkit.getPluginManager().registerEvents(this,this); // despues de AuraSkills
          }
          case "level" -> {
            for (Player p:players.values()) {
                var u=AuraSkillsApi.get().getUser(p.getUniqueId());
                check(u.isLoaded(),"usuario cargado "+p.getName());
                u.setSkillLevel(Skills.DEFENSE,Integer.parseInt(a[1]));
                u.setSkillXp(Skills.DEFENSE,0);
            }
          }
          case "bonus" -> {
            Player p=players.get(a[1]); int expected=Integer.parseInt(a[2]);
            check(score(p,"astral.dfn")==expected,"bonus "+a[1]+"="+expected);
            cmd("execute as "+a[1]+" run function astral:player/def");
            Bukkit.getScheduler().runTaskLater(this,()->{
            int display=score(p,"astraldef"), bits=0;
            for(int i=0;i<12;i++) if(p.getScoreboardTags().contains("astral.db"+i)) bits+=1<<i;
            check(display==expected && bits==expected,"barra y formula "+display+"/"+bits);
            cmd("execute as "+a[1]+" run function astral:player/def");
            Bukkit.getScheduler().runTaskLater(this,()->check(score(p,"astraldef")==expected,"sin duplicar en siguiente calculo"),2);
            var u=AuraSkillsApi.get().getUser(p.getUniqueId());
            double reward=((dev.aurelium.auraskills.bukkit.AuraSkills)Bukkit.getPluginManager().getPlugin("AuraSkills"))
                .getRewardManager().getRewardTable(Skills.DEFENSE).getStatLevels(u.getSkillLevel(Skills.DEFENSE)).getOrDefault(Stats.TOUGHNESS,0.0);
            var mod=u.getStatModifier("astral_defensa_nivel");
            check(expected>0 ? mod!=null && mod.value()==-reward : mod==null,"toughness solo del circuito activo");
            },2);
          }
          case "hit" -> {
            Player p=players.get(a[1]); var u=AuraSkillsApi.get().getUser(p.getUniqueId());
            p.getAttribute(Attribute.MAX_HEALTH).setBaseValue(1000);p.setHealth(1000);
            double before=u.getSkillXp(Skills.DEFENSE);
            finalDamage=Double.parseDouble(a[2])*p.getAttribute(Attribute.MAX_HEALTH).getValue()/1000;
            cancel=a[3].equals("cancel");
            Entity damager=a[3].equals("player")?players.get("DefOtro"):mob;
            if(a[3].equals("self")) damager=p;
            if(a[3].equals("arrow")) {
                var arrow=p.getWorld().spawn(p.getLocation().add(0,3,0),Arrow.class);
                arrow.setShooter(mob); damager=arrow;
            }
            if(a[3].equals("fall")) actual=new EntityDamageEvent(p,EntityDamageEvent.DamageCause.FALL,1);
            else actual=new EntityDamageByEntityEvent(damager,p,EntityDamageEvent.DamageCause.ENTITY_ATTACK,1);
            Bukkit.getPluginManager().callEvent(actual);
            var aura=(dev.aurelium.auraskills.bukkit.AuraSkills)Bukkit.getPluginManager().getPlugin("AuraSkills");
            double multiplier=aura.getLevelManager().calculateMultiplier(aura.getUser(p),Skills.DEFENSE);
            double expected=Double.parseDouble(a[4])*multiplier;
            Bukkit.getScheduler().runTaskLater(this,()->{
                double gain=u.getSkillXp(Skills.DEFENSE)-before;
                check(Math.abs(gain-expected)<.00001,"XP "+String.join(" ",a)+" real="+gain+" multiplicador="+multiplier);
            },3);
          }
          case "math" -> {
            var plugin=(AstralDefensaXP)Bukkit.getPluginManager().getPlugin("AstralDefensaXP");
            check(plugin.xp(3000,1000,1)==20 && plugin.xp(3000,1000,2)==40,"tope mob/player");
            check(plugin.xp(0,1000,1)==0 && plugin.xp(1,0,1)==0,"dano cero/vida invalida");
          }
          case "permission" -> players.get(a[1]).addAttachment(this,"auraskills.skill.defense",Boolean.parseBoolean(a[2]));
          case "world" -> {
            Player p=players.get("ByTrainx");
            World w=Bukkit.getWorld(a[1]);
            if(w==null) w=Bukkit.createWorld(new WorldCreator(a[1]).type(WorldType.FLAT).generateStructures(false)
                .generatorSettings("{\"layers\":[{\"block\":\"minecraft:bedrock\",\"height\":1}],\"biome\":\"minecraft:plains\"}"));
            p.teleport(new Location(w,0,-59,0));
          }
          case "result" -> getLogger().info("DFXP RESULT checks="+checks+" failures="+failures);
        }
      } catch(Throwable ex) { failures++;ex.printStackTrace(); }
      return true;
    }
}
