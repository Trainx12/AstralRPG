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
        if(w==null) w=Bukkit.getWorld(NamespacedKey.minecraft(name));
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
    void later(Action action) { after(4,action); }
    void entryLater(Action action) { after(50,action); }
    void after(long ticks, Action action) {
        Bukkit.getScheduler().runTaskLater(this,()->{try {action.run();} catch(Throwable ex) {
            failures++;getLogger().severe("RENMAZ EXCEPTION "+ex);ex.printStackTrace();
        }},ticks);
    }
    LivingEntity roll(String w) {
        double pos=w.equals("cavernas_cristal")?200.5:0.5;
        var z=world(w).spawn(new Location(world(w),pos,100,pos),Zombie.class);
        z.setAI(false);z.setSilent(true);
        cmd("execute as "+z.getUniqueId()+" at @s run function astral:mob/roll");
        return z;
    }
    void steps(Action... actions) { next(new ArrayDeque<>(List.of(actions))); }
    void next(Deque<Action> actions) {
        if(actions.isEmpty()) return;
        later(()->{actions.removeFirst().run();next(actions);});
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
            entryLater(()->{
            check(p.get("other").getWorld().getName().equals("bosque"),"entrada comun no renacida en privado");
            check(score("bosque","astral.renmaz")==0,"copia normal sigue 0");
            check(encounterTier(world("bosque"))==1,"balance de grupo normal sigue T1");
            var z=roll("bosque");later(()->{check(z.getScoreboardTags().contains("astral.mt1"),"mob normal T1");
            check(Math.abs(z.getAttribute(org.bukkit.attribute.Attribute.MAX_HEALTH).getValue()-500)<1,"vida normal T1");
            });});
        }
        case "reborn" -> {
            cmd("mazentrar ByTrainx bosque");
            entryLater(()->{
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
            entryLater(()->{
            check(p.get("owner").getWorld().getName().equals("bosque"),"companero tardio entra a copia existente");
            check(score("bosque","astral.renmaz")==1,"entrada tardia activa marca");
            cmd("scoreboard players set ByTrainx astral.renac 3");cmd("mazentrar ByTrainx bosque");
            variable("astral.renac::"+p.get("owner").getUniqueId(),3L);
            entryLater(()->{
            check(score("bosque","astral.renmaz")==1,"N3 no acumula otro +5");
            cmd("rmtest ByTrainx tier");later(()->{check(p.get("owner").getMetadata("rm.tier").getFirst().asDouble()==6,"tier efectivo sigue 6");
            variable("-party.lider::"+p.get("owner").getUniqueId(),null);
            });});});
        }
        case "infinite" -> {
            move(p.get("owner"),"lobby");
            cmd("infelegir ByTrainx tier 8");cmd("infelegir ByTrainx vel 1");
            entryLater(()->{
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
            var owner=p.get("owner");var other=p.get("other");
            var u=dev.aurelium.auraskills.api.AuraSkillsApi.get().getUser(owner.getUniqueId());
            var v=dev.aurelium.auraskills.api.AuraSkillsApi.get().getUser(other.getUniqueId());
            LivingEntity[] snapshots=new LivingEntity[2];
            steps(
            ()->{
                for(var skill:List.of(dev.aurelium.auraskills.api.skill.Skills.FIGHTING,
                        dev.aurelium.auraskills.api.skill.Skills.SORCERY,dev.aurelium.auraskills.api.skill.Skills.ARCHERY)) {
                    u.setSkillLevel(skill,1);v.setSkillLevel(skill,1);
                }
                u.setSkillLevel(dev.aurelium.auraskills.api.skill.Skills.SORCERY,42);
                cmd("renmaz publico si");move(owner,"cavernas_cristal");
                owner.teleport(new Location(owner.getWorld(),200.5,100,200.5));
            },
            ()->{
                check(runtime.renmazSkill(owner)==7,"mayor skill: magia T7 sin arma");
                check(runtime.renmazTarget("cavernas_cristal",owner.getLocation(),4)==7,"Cavernas T7");
                snapshots[0]=roll("cavernas_cristal");
                check(runtime.tier(snapshots[0])==7,"datapack Cavernas T7");
                u.setSkillLevel(dev.aurelium.auraskills.api.skill.Skills.SORCERY,20);
            },
            ()->{
                check(runtime.tier(roll("cavernas_cristal"))==4,"Cavernas piso T4");
                owner.teleport(new Location(owner.getWorld(),500,100,200.5));
            },
            ()->{
                check(runtime.tier(roll("cavernas_cristal"))==4,"fuera de128 no escala");move(owner,"lobby");
                cmd("scoreboard players set fosa astral.renmaz 1");cmd("scoreboard players set nave astral.renmaz 1");
                check(runtime.tier(roll("fosa"))==3,"Fosa sin skill conserva T3, no +5");
                check(runtime.tier(roll("nave"))==5,"Nave sin skill conserva T5, no +5");
                u.setSkillLevel(dev.aurelium.auraskills.api.skill.Skills.FIGHTING,40);
                v.setSkillLevel(dev.aurelium.auraskills.api.skill.Skills.ARCHERY,50);
            },
            ()->{cmd("rmcapture ByTrainx nave");cmd("rmcapture OtroJugador nave");},
            ()->{
                getLogger().info("RENMAZ diagnostico grupo own="+runtime.renmazSkill(owner)+" other="+runtime.renmazSkill(other)+" snapshot="+score("nave","astral.rmt"));
                check(score("nave","astral.rmt")==9,"grupo T6/T9 captura T9");
                check(other.getMetadata("rm.capture.tier").getFirst().asInt()==9,"cofre Nave consulta snapshot T9");
                check(runtime.tier(roll("nave"))==9,"Nave usa T9 del grupo");
                u.setSkillLevel(dev.aurelium.auraskills.api.skill.Skills.FIGHTING,200);
            },
            ()->{cmd("rmcapture ByTrainx nave");},
            ()->{
                var n=roll("nave");check(runtime.tier(n)==10,"Nave tope T10");
                check(Math.abs(n.getAttribute(org.bukkit.attribute.Attribute.MAX_HEALTH).getValue()/937500000-1)<0.0001,"Nave conserva x1.5");
                cmd("rmcapture ByTrainx fosa");
            },
            ()->{
                check(runtime.tier(roll("fosa"))==10,"Fosa usa skill T10");
                check(runtime.tier(snapshots[0])==7,"mob anterior conserva snapshot T7");
                cmd("renmaz publico no");
            },
            ()->{
                check(runtime.renmazSkill(other)==0,"modo privado excluye otro renacido");cmd("renmaz publico si");
                move(owner,"cavernas_cristal");owner.teleport(new Location(owner.getWorld(),200.5,100,200.5));
                owner.getLocation().getChunk().load();owner.getWorld().addPluginChunkTicket(12,12,this);
                runtime.getConfig().set("mythic.astral_renmaz_probe.tier",4);
            },
            ()->{snapshots[1]=(LivingEntity)io.lumine.mythic.bukkit.MythicBukkit.inst().getAPIHelper()
                .spawnMythicMob("astral_renmaz_probe",new Location(world("cavernas_cristal"),200.5,100,200.5));},
            ()->{
                var boss=snapshots[1];
                check(runtime.tier(boss)==10,"jefe abierto snapshot T10 para XP/dano");
                double want=12500.0*625000000/55000;
                check(Math.abs(boss.getAttribute(org.bukkit.attribute.Attribute.MAX_HEALTH).getValue()/want-1)<0.0001,"jefe cociente VIDA_REF exacto");
                check(boss.getAttribute(org.bukkit.attribute.Attribute.MAX_HEALTH).getModifiers().stream()
                    .filter(m->m.getKey().toString().equals("astral:renmaz")).count()==1,"un solo modificador de tier");
                check(boss.customName()!=null && net.kyori.adventure.text.serializer.plain.PlainTextComponentSerializer.plainText().serialize(boss.customName()).contains("[T10]"),"cartel del jefe T10");
                move(owner,"lobby");
            });
        }
        case "guardian" -> {
            move(p.get("other"),"lobby");
            var owner=p.get("owner");
            var user=dev.aurelium.auraskills.api.AuraSkillsApi.get().getUser(owner.getUniqueId());
            for(var skill:List.of(dev.aurelium.auraskills.api.skill.Skills.FIGHTING,
                dev.aurelium.auraskills.api.skill.Skills.SORCERY,dev.aurelium.auraskills.api.skill.Skills.ARCHERY))
                user.setSkillLevel(skill,42);
            move(owner,"bosque_2");
            cmd("scoreboard players set ByTrainx astral.renac 1");
            cmd("scoreboard players set bosque_2 astral.renmaz 1");
            var mm=io.lumine.mythic.bukkit.MythicBukkit.inst();
            String id=mm.getMobManager().getMobNames().stream()
                .filter(n->n.startsWith("astral_esq_guardian_bosque_")).findFirst().orElseThrow();
            // Installed config from 1.9.0 remains wrong: the runtime must still be safe.
            runtime.getConfig().set("mythic."+id+".boss",true);
            List<String> worlds=List.of("bosque_2","mina","tumba","cumbre_hielo","forja_volcano",
                "santuario_azeroth","nave","fosa","oceano","cavernas_cristal","vacio_estelar");
            Deque<Action> tests=new ArrayDeque<>();
            for(String w:worlds) for(boolean reborn:List.of(false,true)) {
                LivingEntity[] sample=new LivingEntity[1];
                tests.add(()->{
                    move(owner,w);owner.getLocation().getChunk().load();
                    owner.getWorld().addPluginChunkTicket(0,0,this);
                    cmd("scoreboard players set "+w+" astral.renmaz "+(reborn?1:0));
                    cmd("scoreboard players set "+w+" astral.rmt "+(reborn?7:0));
                    cmd("scoreboard players set ByTrainx astral.renac "+(reborn?1:0));
                    cmd("renmazskill ByTrainx"); // sync before spawning in this same tick
                    sample[0]=(LivingEntity)mm.getAPIHelper().spawnMythicMob(id,owner.getLocation().clone().add(2,0,0));
                });
                tests.add(()->{
                    var g=sample[0];var h=g.getAttribute(org.bukkit.attribute.Attribute.MAX_HEALTH);
                    var key=NamespacedKey.fromString("astral:renmaz");
                    check(h.getModifier(key)==null,"guardian sin doble tier "+w+" renac="+reborn+" vida="+h.getValue());
                    int tier=runtime.tier(g);
                    int base=switch(w) {
                        case "bosque_2"->1; case "mina","oceano"->2; case "tumba","fosa"->3;
                        case "cumbre_hielo","cavernas_cristal"->4; case "vacio_estelar"->6; default->5;
                    };
                    if(!reborn) check(Math.abs(tier-base)<=1,"sin renacer conserva tier local "+w);
                    else if(List.of("nave","fosa","oceano","cavernas_cristal","vacio_estelar").contains(w))
                        check(tier==7,"renacido skill T7 sincronizada "+w);
                    double[] ref={20,500,2400,11500,55000,262500,1250000,5937500,28125000,132812500,625000000};
                    double expected=26*ref[tier]/20;
                    if(w.startsWith("santuario") || w.equals("nave")) expected*=1.5;
                    var elite=h.getModifier(NamespacedKey.fromString("astral:elite"));
                    if(elite!=null) expected*=1+elite.getAmount();
                    check(Math.abs(h.getValue()/expected-1)<0.0001,"guardian escala T"+tier+" "+w+" esperada="+expected);
                    if(reborn) {
                        // Exercise the health method used by the damage listener twice (x2).
                        var method=runtime.getClass().getDeclaredMethod("renacHealth",LivingEntity.class,int.class);
                        method.setAccessible(true);method.invoke(runtime,g,1);method.invoke(runtime,g,1);
                        check(Math.abs(h.getValue()/(expected*2)-1)<0.0001,"guardian renacimiento x2 estable "+w);
                        // Simulate a persisted old mob at 40% HP and load its chunk.
                        h.addModifier(new org.bukkit.attribute.AttributeModifier(key,2499,
                            org.bukkit.attribute.AttributeModifier.Operation.MULTIPLY_SCALAR_1));
                        g.setHealth(h.getValue()*0.4);
                        Bukkit.getPluginManager().callEvent(new org.bukkit.event.world.EntitiesLoadEvent(g.getChunk(),List.of(g)));
                        check(h.getModifier(key)==null && Math.abs(g.getHealth()/(expected*2)-0.4)<0.0001,
                            "repara viejo conserva porcentaje "+w);
                        Bukkit.getPluginManager().callEvent(new org.bukkit.event.world.EntitiesLoadEvent(g.getChunk(),List.of(g)));
                        check(Math.abs(g.getHealth()/(expected*2)-0.4)<0.0001,"recarga idempotente "+w);
                    }
                    g.remove();
                });
            }
            tests.add(()->getLogger().info("RENMAZ guardian terminado"));
            next(tests);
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
        var player = fake.getBukkitEntity(); player.setGameMode(GameMode.SURVIVAL);
        player.setGravity(false);
        Bukkit.getPluginManager().callEvent(new org.bukkit.event.player.PlayerJoinEvent(player,net.kyori.adventure.text.Component.empty()));
        return player;
    }
}
