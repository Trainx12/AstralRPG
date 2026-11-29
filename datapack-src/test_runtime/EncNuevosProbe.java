package astral;

import java.util.*;
import org.bukkit.*;
import org.bukkit.entity.*;
import org.bukkit.inventory.*;
import org.bukkit.event.*;
import org.bukkit.event.entity.*;
import org.bukkit.plugin.java.JavaPlugin;
import org.bukkit.craftbukkit.*;
import net.minecraft.server.level.*;
import net.minecraft.server.network.*;
import net.minecraft.network.*;
import net.minecraft.network.protocol.PacketFlow;
import com.mojang.authlib.GameProfile;

/** Jugador NMS, atributos, eventos reales, funciones y Skript del paquete. */
public final class EncNuevosProbe extends JavaPlugin {
    Player owner; AstralMesa mesa; Object effects; int failures;
    void check(boolean ok,String message) { if(!ok) failures++; getLogger().info("MAGIA "+(ok?"PASS ":"FAIL ")+message); }
    void near(double a,double b,String m) {check(Math.abs(a-b)<.001,m+" actual="+a+" esperado="+b);}
    Player fake() throws Exception {
        var server=((CraftServer)Bukkit.getServer()).getServer();
        var world=((CraftWorld)Bukkit.getWorlds().getFirst()).getHandle();
        var profile=new GameProfile(UUID.nameUUIDFromBytes("EncNuevos".getBytes()),"NuevosOther");
        var player=new ServerPlayer(server,world,profile,ClientInformation.createDefault());
        var connection=new Connection(PacketFlow.SERVERBOUND);
        connection.channel=new io.netty.channel.embedded.EmbeddedChannel();
        connection.channel.pipeline().addLast("packet_handler",connection);
        connection.address=new java.net.InetSocketAddress("127.0.0.1",0);
        player.connection=new ServerGamePacketListenerImpl(server,connection,player,CommonListenerCookie.createInitial(profile,false));
        world.getWorld().getChunkAt(0,0).setForceLoaded(true);player.setPos(0,100,0);world.addNewPlayer(player);
        var list=server.getPlayerList();list.players.add(player);
        for(String key:List.of("playersByUUID","playersByName")) {
            var f=net.minecraft.server.players.PlayerList.class.getDeclaredField(key);f.setAccessible(true);
            ((Map)f.get(list)).put(key.equals("playersByUUID")?profile.id():profile.name().toLowerCase(Locale.ROOT),player);
        }
        Player p=player.getBukkitEntity();p.setInvulnerable(true);p.setGravity(false);
        Bukkit.getPluginManager().callEvent(new org.bukkit.event.player.PlayerJoinEvent(p,net.kyori.adventure.text.Component.empty()));
        return p;
    }
    Object call(String name,Class<?>[] types,Object... args) throws Exception {
        var m=effects.getClass().getDeclaredMethod(name,types);m.setAccessible(true);return m.invoke(effects,args);
    }
    void sync() throws Exception {call("sync",new Class[]{Player.class},owner);}
    void advance(int n) throws Exception {for(int i=0;i<n;i++)call("update",new Class[]{});}
    void cmd(String s) {Bukkit.dispatchCommand(Bukkit.getConsoleSender(),s);}
    ItemStack item(String id) {return Bukkit.getLootTable(NamespacedKey.fromString("astral:item/"+id)).populateLoot(new Random(),new org.bukkit.loot.LootContext.Builder(owner.getLocation()).build()).iterator().next();}
    ItemStack enchant(ItemStack it,String id,int n) {it.addUnsafeEnchantment(Registry.ENCHANTMENT.get(NamespacedKey.fromString("astral:"+id)),n);return it;}
    double max() {return owner.getAttribute(org.bukkit.attribute.Attribute.MAX_HEALTH).getValue();}
    EntityDamageByEntityEvent hit(LivingEntity mob,double amount,boolean spell) {
        var source=org.bukkit.damage.DamageSource.builder(spell?org.bukkit.damage.DamageType.MAGIC:org.bukkit.damage.DamageType.PLAYER_ATTACK).withCausingEntity(owner).withDirectEntity(owner).build();
        var e=new EntityDamageByEntityEvent(owner,mob,spell?EntityDamageEvent.DamageCause.MAGIC:EntityDamageEvent.DamageCause.ENTITY_ATTACK,source,amount);
        if(spell){owner.addScoreboardTag("astral.caster");mob.addScoreboardTag("astral.spell.hit");}
        Bukkit.getPluginManager().callEvent(e);
        owner.removeScoreboardTag("astral.caster");mob.removeScoreboardTag("astral.spell.hit");return e;
    }
    EntityDamageEvent lethal() {
        var e=new EntityDamageEvent(owner,EntityDamageEvent.DamageCause.CUSTOM,org.bukkit.damage.DamageSource.builder(org.bukkit.damage.DamageType.GENERIC).build(),max()*100);
        Bukkit.getPluginManager().callEvent(e);return e;
    }
    int score(String key) {return Bukkit.getScoreboardManager().getMainScoreboard().getObjective("astral.tmp").getScore(key).getScore();}
    Set<String> options(ItemStack it) {
        var set=new HashSet<String>();for(var o:mesa.opciones(owner,it)) if(AstralMesaNuevos.IDS.contains(o.ench().getKey().getKey()))set.add(o.ench().getKey().getKey());return set;
    }
    public boolean onCommand(org.bukkit.command.CommandSender s,org.bukkit.command.Command c,String label,String[] args) {
        try {
            if(args[0].equals("start")) {mesa=(AstralMesa)Bukkit.getPluginManager().getPlugin("AstralMesa");effects=mesa.nuevos;owner=fake();return true;}
            if(args[0].equals("run")) {Bukkit.getScheduler().runTask(this,()->onCommand(s,c,label,new String[]{"checks"}));return true;}
            check(options(item("espada_1")).equals(Set.of("matagigantes","ejecutor","combo")),"mesa pública: espada sin requisitos de skill");
            check(options(new ItemStack(Material.STICK)).isEmpty(),"rechaza material vanilla sin custom_data");
            check(options(item("varita_curacion")).equals(Set.of("renuevo","purificar","escudo_sagrado")),"filtro varita curación");
            check(options(item("lanza_1")).equals(Set.of("alcance","quiebra")),"filtro lanza");
            check(options(item("baston_4")).equals(Set.of("concentracion","escarcha")),"bastones sin área no ofrecen Amplitud");
            var user=dev.aurelium.auraskills.api.AuraSkillsApi.get().getUser(owner.getUniqueId());
            user.setSkillLevel(dev.aurelium.auraskills.api.skill.Skills.FIGHTING,70);
            user.setSkillLevel(dev.aurelium.auraskills.api.skill.Skills.SORCERY,60);
            // Aislar los porcentajes de los encantamientos de Fuerza/críticos aleatorios de AuraSkills.
            // La API y los niveles siguen activos para probar el tier real de Progression.
            for(var listener:EntityDamageEvent.getHandlerList().getRegisteredListeners())
                if(listener.getPlugin().getName().equals("AuraSkills")) EntityDamageEvent.getHandlerList().unregister(listener);
            double base=max();
            var armor=new ItemStack[]{new ItemStack(Material.IRON_BOOTS),new ItemStack(Material.IRON_LEGGINGS),new ItemStack(Material.IRON_CHESTPLATE),new ItemStack(Material.IRON_HELMET)};
            for(var it:armor)enchant(it,"crecimiento",5);
            owner.getInventory().setArmorContents(armor);sync();near(max(),base*1.2,"Crecimiento V x4 = +20%");
            advance(50);near(max(),base*1.2,"recalcular no dispara vida");
            owner.getAttribute(org.bukkit.attribute.Attribute.MAX_HEALTH).setBaseValue(base*2);sync();near(max(),base*2*1.2,"recalculo base conserva porcentaje");
            owner.getAttribute(org.bukkit.attribute.Attribute.MAX_HEALTH).setBaseValue(base);
            owner.getInventory().setArmorContents(null);sync();near(max(),base,"retirar armadura elimina bono");
            cmd("encnuevosespera NuevosOther true");
            enchant(armor[0],"recuperacion",1);enchant(armor[1],"recuperacion",3);enchant(armor[2],"recuperacion",2);enchant(armor[3],"recuperacion",3);
            owner.getInventory().setArmorContents(armor);sync();
            check(owner.getScoreboardTags().contains("astral.recup3")&&!owner.getScoreboardTags().contains("astral.recup1"),"Recuperacion usa solo nivel máximo");
            cmd("encnuevosespera NuevosOther false");owner.getInventory().setArmorContents(null);sync();
            var mob=owner.getWorld().spawn(owner.getLocation().add(3,0,0),Zombie.class);mob.setAI(false);mob.setSilent(true);
            mob.getAttribute(org.bukkit.attribute.Attribute.MAX_HEALTH).setBaseValue(100);mob.setHealth(20);
            user.setSkillLevel(dev.aurelium.auraskills.api.skill.Skills.FIGHTING,4);
            owner.getInventory().setItemInMainHand(enchant(item("espada_1"),"matagigantes",3));mob.addScoreboardTag("astral.mt2");
            near(hit(mob,100,false).getDamage(),109,"Matagigantes III contra tier mayor usando Progression real");
            mob.removeScoreboardTag("astral.mt2");mob.addScoreboardTag("astral.mt1");near(hit(mob,100,false).getDamage(),100,"Matagigantes no mejora tier igual");
            user.setSkillLevel(dev.aurelium.auraskills.api.skill.Skills.FIGHTING,70);
            var sword=enchant(item("espada_1"),"ejecutor",4);
            var temper=Registry.ENCHANTMENT.get(NamespacedKey.fromString("excellentenchants:temper"));sword.addUnsafeEnchantment(temper,1);
            owner.getInventory().setItemInMainHand(sword);owner.setHealth(max()*.5);cmd("temple publico");
            near(hit(mob,100,false).getDamage(),116,"Ejecutor IV gana a Temple, sin sumarse");
            enchant(sword,"ejecutor",1);owner.getInventory().setItemInMainHand(sword);owner.setHealth(max()*.01);
            near(hit(mob,100,false).getDamage(),109.9,"Temple gana a Ejecutor I");
            owner.getInventory().setItemInMainHand(enchant(item("lanza_1"),"alcance",2));sync();
            near(owner.getAttribute(org.bukkit.attribute.Attribute.ENTITY_INTERACTION_RANGE).getValue(),3.5,"Alcance II +0,5");
            var combo=enchant(item("espada_1"),"combo",1);owner.getInventory().setItemInMainHand(combo);
            for(int i=1;i<=7;i++)near(hit(mob,100,false).getDamage(),100+Math.min(i,5),"Combo golpe "+i);
            advance(40);near(hit(mob,100,false).getDamage(),101,"Combo reinicia tras 2 segundos");
            owner.getInventory().setItemInMainHand(enchant(item("lanza_1"),"quiebra",3));hit(mob,100,false);
            owner.getInventory().setItemInMainHand(new ItemStack(Material.AIR));near(hit(mob,100,false).getDamage(),109,"Quiebra potencia cualquier fuente");
            advance(80);near(hit(mob,100,false).getDamage(),100,"Quiebra expira");
            owner.getInventory().setItemInMainHand(item("baston_1"));sync();cmd("scoreboard players set NuevosOther astral.cd 0");
            cmd("execute as NuevosOther at @s run function astral:spell/cast");int before=score("#pct");
            owner.getInventory().setItemInMainHand(enchant(item("baston_1"),"concentracion",5));advance(100);cmd("scoreboard players set NuevosOther astral.cd 0");
            cmd("execute as NuevosOther at @s run function astral:spell/cast");near(score("#pct"),before+10,"Concentración V suma +10% en cast real");
            var hurt=new EntityDamageEvent(owner,EntityDamageEvent.DamageCause.CUSTOM,org.bukkit.damage.DamageSource.builder(org.bukkit.damage.DamageType.GENERIC).build(),1);Bukkit.getPluginManager().callEvent(hurt);sync();
            check(!owner.getScoreboardTags().contains("astral.concentrado"),"daño corta Concentración");
            var random=effects.getClass().getDeclaredField("random");random.setAccessible(true);random.set(effects,(java.util.function.DoubleSupplier)()->0.0);
            owner.getInventory().setItemInMainHand(enchant(item("baston_1"),"escarcha",3));hit(mob,100,true);
            check(mob.hasPotionEffect(org.bukkit.potion.PotionEffectType.SLOWNESS),"Escarcha aplica lentitud al acertar la probabilidad");
            mob.removePotionEffect(org.bukkit.potion.PotionEffectType.SLOWNESS);mob.addScoreboardTag("astral.sinestados");hit(mob,100,true);
            check(!mob.hasPotionEffect(org.bukkit.potion.PotionEffectType.SLOWNESS),"Escarcha nunca aplica a jefe sinestados");
            owner.getInventory().setChestplate(enchant(new ItemStack(Material.IRON_CHESTPLATE),"ultimo_aliento",1));owner.setHealth(max());
            check(lethal().isCancelled(),"Último Aliento salva golpe mortal");near(owner.getHealth(),max()*.10,"deja 10% de vida máxima");
            check(!lethal().isCancelled(),"recarga impide segunda salvación");
            var key=NamespacedKey.fromString("astral:ultimo_aliento_hasta");
            check(owner.getPersistentDataContainer().get(key,org.bukkit.persistence.PersistentDataType.LONG)>System.currentTimeMillis()+290000,"recarga persistente de cinco minutos");
            owner.getPersistentDataContainer().set(key,org.bukkit.persistence.PersistentDataType.LONG,0L);advance(1);check(lethal().isCancelled(),"vuelve a salvar después de recarga");
            var wand=enchant(enchant(item("varita_curacion"),"renuevo",3),"purificar",1);owner.getInventory().setItemInMainHand(wand);owner.setHealth(max()*.5);
            owner.addPotionEffect(new org.bukkit.potion.PotionEffect(org.bukkit.potion.PotionEffectType.WITHER,200,0));owner.addPotionEffect(new org.bukkit.potion.PotionEffect(org.bukkit.potion.PotionEffectType.POISON,200,0));
            cmd("encmagia_interno cura NuevosOther 7 5 5");
            check(!owner.hasPotionEffect(org.bukkit.potion.PotionEffectType.WITHER)&&owner.hasPotionEffect(org.bukkit.potion.PotionEffectType.POISON),"Purificar quita solo Wither primero");
            double health=owner.getHealth();advance(60);near(owner.getHealth(),health+max()*.09,"Renuevo III cura 9% en tres pulsos sin acumular");
            owner.getInventory().setItemInMainHand(enchant(item("varita_curacion"),"escudo_sagrado",3));owner.setHealth(max());cmd("encmagia_interno cura NuevosOther 7 5 5");
            near(owner.getAbsorptionAmount(),max()*.15,"Escudo Sagrado III da 15%");cmd("encmagia_interno cura NuevosOther 7 5 5");near(owner.getAbsorptionAmount(),max()*.15,"escudo renueva sin acumular");
            cmd("function astral:encnuevos/apagar");sync();check(options(item("espada_1")).isEmpty(),"apagado retira ofertas para todos");
            check(!lethal().isCancelled(),"apagado retira Último Aliento");advance(1);near(owner.getAbsorptionAmount(),0,"apagado retira escudo");
            cmd("function astral:encnuevos/publico");check(!options(item("espada_1")).isEmpty(),"público restaura ofertas");
            mob.remove();getLogger().info("MAGIA RESULT failures="+failures);
        } catch(Throwable ex) {failures++;ex.printStackTrace();getLogger().info("MAGIA FAIL excepción "+ex);}
        return true;
    }
}
