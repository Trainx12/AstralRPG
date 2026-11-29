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
            check(options(item("espada_1")).equals(Set.of("matagigantes","ejecutor","combo","saqueo_astral")),"mesa pública: espada sin requisitos de skill");
            check(options(new ItemStack(Material.STICK)).isEmpty(),"rechaza material vanilla sin custom_data");
            check(options(item("varita_curacion")).equals(Set.of("renuevo","purificar","escudo_sagrado")),"filtro varita curación");
            check(options(item("lanza_1")).equals(Set.of("alcance","quiebra","saqueo_astral")),"filtro lanza");
            check(options(item("baston_4")).equals(Set.of("concentracion","escarcha","saqueo_astral")),"bastones sin área no ofrecen Amplitud");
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
            mob.remove();tandaDos();
        } catch(Throwable ex) {failures++;ex.printStackTrace();getLogger().info("MAGIA FAIL excepción "+ex);}
        return true;
    }
    void tandaDos() throws Exception {
        owner.getInventory().setArmorContents(null); owner.getInventory().setItemInOffHand(new ItemStack(Material.AIR));
        for(var entry:Map.ofEntries(Map.entry("arco_1",Set.of("francotirador","rebote","saqueo_astral")),
            Map.entry("guantes_meteoro",Set.of("rafaga","puno_hierro","saqueo_astral")),
            Map.entry("guadana_1",Set.of("cosecha_almas","barrido_amplio","saqueo_astral")),
            Map.entry("cuchillo_1",Set.of("sombra","saqueo_astral")),Map.entry("gomera",Set.of("rebote_piedra","saqueo_astral")),
            Map.entry("taladro_diamante",Set.of("prospector")),Map.entry("motosierra_basica",Set.of("lenador_veloz"))).entrySet())
            check(options(item(entry.getKey())).containsAll(entry.getValue()),"ofertas tanda 2: "+entry.getKey());
        check(options(new ItemStack(Material.FISHING_ROD)).contains("pescador_astral"),"oferta Pesca");
        check(options(new ItemStack(Material.IRON_BOOTS)).contains("agilidad"),"oferta Agilidad");
        check(options(new ItemStack(Material.IRON_CHESTPLATE)).contains("experto"),"oferta Experto");
        var mob=owner.getWorld().spawn(owner.getLocation().add(3,0,0),Zombie.class);mob.setAI(false);
        owner.getInventory().setItemInMainHand(new ItemStack(Material.AIR));
        owner.getInventory().setItemInOffHand(enchant(item("guantes_meteoro"),"rafaga",3));
        for(int i=1;i<=10;i++) near(hit(mob,100,false).getDamage(),i%5==0?130:100,"Ráfaga III secundaria golpe "+i);
        advance(40);near(hit(mob,100,false).getDamage(),100,"Ráfaga expira a los 2 segundos");
        owner.getInventory().setItemInOffHand(enchant(item("guantes_meteoro"),"puno_hierro",2));hit(mob,100,false);
        check(mob.hasPotionEffect(org.bukkit.potion.PotionEffectType.SLOWNESS),"Puño de Hierro aplica aturdimiento");
        mob.removePotionEffect(org.bukkit.potion.PotionEffectType.SLOWNESS);mob.addScoreboardTag("astral.sinestados");hit(mob,100,false);
        check(!mob.hasPotionEffect(org.bukkit.potion.PotionEffectType.SLOWNESS),"Puño excluye jefes");mob.removeScoreboardTag("astral.sinestados");
        mob.remove();mob=owner.getWorld().spawn(owner.getLocation().add(3,0,0),Zombie.class);mob.setAI(false);
        owner.getInventory().setItemInOffHand(new ItemStack(Material.AIR));
        owner.getInventory().setItemInMainHand(enchant(item("cuchillo_1"),"sombra",3));
        var loc=mob.getLocation();loc.setYaw(-90);mob.teleport(loc); // mira +X; jugador está en -X
        near(hit(mob,100,false).getDamage(),172.5,"Sombra primer golpe detrás: +15% sobre espalda de AstralClases");near(hit(mob,100,false).getDamage(),150,"Sombra no se repite; conserva espalda de la clase");
        var front=owner.getWorld().spawn(owner.getLocation().add(3,0,0),Zombie.class);front.setAI(false);loc=front.getLocation();loc.setYaw(90);front.teleport(loc);
        near(hit(front,100,false).getDamage(),100,"Sombra primer golpe frontal sin bono");loc.setYaw(-90);front.teleport(loc);
        near(hit(front,100,false).getDamage(),150,"Sombra no habilita segundo golpe por cambiar ángulo");
        owner.getInventory().setItemInMainHand(new ItemStack(Material.AIR));
        double speed=owner.getAttribute(org.bukkit.attribute.Attribute.MOVEMENT_SPEED).getValue();
        owner.getInventory().setBoots(enchant(new ItemStack(Material.IRON_BOOTS),"agilidad",3));sync();
        near(owner.getAttribute(org.bukkit.attribute.Attribute.MOVEMENT_SPEED).getValue(),speed*1.06,"Agilidad III +6%");
        sync();near(owner.getAttribute(org.bukkit.attribute.Attribute.MOVEMENT_SPEED).getValue(),speed*1.06,"Agilidad no acumula al sincronizar");
        cmd("function astral:encnuevos/apagar");sync();near(owner.getAttribute(org.bukkit.attribute.Attribute.MOVEMENT_SPEED).getValue(),speed,"apagado retira Agilidad");
        cmd("function astral:encnuevos/publico");owner.getInventory().setBoots(null);sync();
        var arrow=owner.launchProjectile(Arrow.class);arrow.setGravity(false);arrow.setVelocity(new org.bukkit.util.Vector());
        mesa.nuevos.snapshot(owner,arrow,enchant(item("arco_1"),"francotirador",3));
        for(int distance:new int[]{9,10,20,30,60}) {
            mob.teleport(owner.getLocation().add(distance,0,0));
            var source=org.bukkit.damage.DamageSource.builder(org.bukkit.damage.DamageType.ARROW).withCausingEntity(owner).withDirectEntity(arrow).build();
            var event=new EntityDamageByEntityEvent(arrow,mob,EntityDamageEvent.DamageCause.PROJECTILE,source,100);
            Bukkit.getPluginManager().callEvent(event);
            near(event.getDamage(),100*(1+.06*Math.min(3,distance/10)),"Francotirador III distancia "+distance);
        }
        owner.getInventory().setChestplate(enchant(new ItemStack(Material.IRON_CHESTPLATE),"experto",5));
        owner.getInventory().setItemInMainHand(enchant(new ItemStack(Material.DIAMOND_AXE),"lenador_veloz",3));
        var user=dev.aurelium.auraskills.api.AuraSkillsApi.get().getUser(owner.getUniqueId());
        var xp=new dev.aurelium.auraskills.api.event.skill.XpGainEvent(owner,user,dev.aurelium.auraskills.api.skill.Skills.FORAGING,null,100);
        Bukkit.getPluginManager().callEvent(xp);near(xp.getAmount(),125,"Experto V y Leñador III suman 10% + 15%");
        xp=new dev.aurelium.auraskills.api.event.skill.XpGainEvent(owner,user,dev.aurelium.auraskills.api.skill.Skills.MINING,null,100);
        Bukkit.getPluginManager().callEvent(xp);near(xp.getAmount(),110,"Experto V en otra skill +10%");
        // Probar la función de pago real sin entregar dinero ni instalar un Vault falso.
        owner.getInventory().setItemInMainHand(enchant(item("espada_1"),"saqueo_astral",3));sync();
        cmd("encnuevossaqueo NuevosOther 109");cmd("function astral:encnuevos/apagar");sync();cmd("encnuevossaqueo NuevosOther 100");
        cmd("function astral:encnuevos/publico");sync();
        owner.getInventory().setItemInMainHand(new ItemStack(Material.AIR));
        owner.getInventory().setItemInOffHand(enchant(item("guantes_meteoro"),"saqueo_astral",3));sync();
        cmd("encnuevossaqueo NuevosOther 109");
        owner.getInventory().setItemInMainHand(enchant(item("espada_1"),"saqueo_astral",1));sync();
        cmd("encnuevossaqueo NuevosOther 109");
        owner.getInventory().setItemInOffHand(new ItemStack(Material.AIR));sync();
        // XP concedida por comandos internos (Progression/Minas), no solo eventos construidos.
        user.setSkillLevel(dev.aurelium.auraskills.api.skill.Skills.MINING,50);
        owner.getInventory().setChestplate(null);
        double previousXp=user.getSkillXp(dev.aurelium.auraskills.api.skill.Skills.MINING);
        cmd("skills xp add NuevosOther mining 100 true");
        double withoutExpert=user.getSkillXp(dev.aurelium.auraskills.api.skill.Skills.MINING)-previousXp;
        owner.getInventory().setChestplate(enchant(new ItemStack(Material.IRON_CHESTPLATE),"experto",5));
        previousXp=user.getSkillXp(dev.aurelium.auraskills.api.skill.Skills.MINING);
        cmd("skills xp add NuevosOther mining 100 true");
        near(user.getSkillXp(dev.aurelium.auraskills.api.skill.Skills.MINING)-previousXp,withoutExpert*1.1,"Experto +10% sobre XP de comandos con bonos AuraSkills");
        owner.getInventory().setItemInMainHand(enchant(item("guadana_1"),"cosecha_almas",3));
        owner.setHealth(max()*.5);mob.setKiller(owner);
        var death=new EntityDeathEvent(mob,org.bukkit.damage.DamageSource.builder(org.bukkit.damage.DamageType.GENERIC).build(),new ArrayList<ItemStack>(),0);
        call("killed",new Class[]{EntityDeathEvent.class},death);near(owner.getHealth(),max()*.53,"Cosecha III cura 3%");
        call("killed",new Class[]{EntityDeathEvent.class},death);near(owner.getHealth(),max()*.53,"Cosecha respeta recarga");
        advance(10);call("killed",new Class[]{EntityDeathEvent.class},death);near(owner.getHealth(),max()*.56,"Cosecha vuelve a los diez ticks");
        owner.getInventory().setItemInMainHand(enchant(item("guadana_1"),"barrido_amplio",2));
        var classes=Bukkit.getPluginManager().getPlugin("AstralClases");
        var radius=classes.getClass().getDeclaredMethod("radioEncantado",Player.class);radius.setAccessible(true);
        near((double)radius.invoke(classes,owner),1,"Barrido Amplio II agrega un bloque al radio de Clases");
        cmd("function astral:encnuevos/apagar");near((double)radius.invoke(classes,owner),0,"apagado retira Barrido Amplio");
        cmd("function astral:encnuevos/publico");
        mob.remove();front.remove();arrow.remove();
        fishingChecks();bounceChecks();
    }
    void fishingChecks() throws Exception {
        var level=((CraftWorld)owner.getWorld()).getHandle();
        var fish=new net.minecraft.world.entity.projectile.FishingHook(((org.bukkit.craftbukkit.entity.CraftPlayer)owner).getHandle(),level,0,0);
        level.addFreshEntity(fish);
        FishHook hook=(FishHook)fish.getBukkitEntity();
        var rod=enchant(new ItemStack(Material.FISHING_ROD),"pescador_astral",3);
        owner.getInventory().setItemInOffHand(rod);
        var cast=new org.bukkit.event.player.PlayerFishEvent(owner,null,hook,EquipmentSlot.OFF_HAND,org.bukkit.event.player.PlayerFishEvent.State.FISHING);
        call("fishing",new Class[]{org.bukkit.event.player.PlayerFishEvent.class},cast);
        owner.getInventory().setItemInOffHand(new ItemStack(Material.AIR));
        var caught=owner.getWorld().dropItem(owner.getLocation().add(0,3,0),new ItemStack(Material.COD));
        Set<UUID> before=new HashSet<>();for(var it:owner.getWorld().getEntitiesByClass(Item.class))before.add(it.getUniqueId());
        var event=new org.bukkit.event.player.PlayerFishEvent(owner,caught,hook,EquipmentSlot.OFF_HAND,org.bukkit.event.player.PlayerFishEvent.State.CAUGHT_FISH);
        call("fishing",new Class[]{org.bukkit.event.player.PlayerFishEvent.class},event);
        var added=owner.getWorld().getEntitiesByClass(Item.class).stream().filter(it->!before.contains(it.getUniqueId())).toList();
        check(added.size()==1,"Pescador Astral agrega un material con probabilidad controlada, caña secundaria capturada");
        if(!added.isEmpty()) check(AstralMesaMagia.itemId(added.getFirst().getItemStack()).equals("corazon_fin"),"Pesca usa material existente T10 del jugador");
        check(caught.getItemStack().getType()==Material.COD,"Pesca conserva el pez original");
        cmd("function astral:encnuevos/apagar");int count=owner.getWorld().getEntitiesByClass(Item.class).size();
        call("fishing",new Class[]{org.bukkit.event.player.PlayerFishEvent.class},event);
        check(owner.getWorld().getEntitiesByClass(Item.class).size()==count,"apagado bloquea material de Pesca");
        cmd("function astral:encnuevos/publico");for(var it:added)it.remove();caught.remove();hook.remove();
    }
    void bounceChecks() throws Exception {
        owner.getInventory().setItemInMainHand(new ItemStack(Material.AIR));
        var world=owner.getWorld(); var center=owner.getLocation().add(20,0,20);
        var original=world.spawn(center,Zombie.class); original.setAI(false);
        var nearest=world.spawn(center.clone().add(1,0,0),Zombie.class); nearest.setAI(false);
        var next=world.spawn(center.clone().add(3,0,0),Zombie.class); next.setAI(false);
        var outside=world.spawn(center.clone().add(6,0,0),Zombie.class); outside.setAI(false);
        var pet=world.spawn(center.clone().add(.5,0,0),Zombie.class); pet.setAI(false);pet.addScoreboardTag("astral.pet");
        for(var m:List.of(original,nearest,next,outside,pet)) {m.getAttribute(org.bukkit.attribute.Attribute.MAX_HEALTH).setBaseValue(1000);m.setHealth(1000);}
        var arrow=owner.launchProjectile(Arrow.class); arrow.setGravity(false);arrow.setVelocity(new org.bukkit.util.Vector());
        mesa.nuevos.snapshot(owner,arrow,enchant(item("arco_1"),"rebote",2));
        var source=org.bukkit.damage.DamageSource.builder(org.bukkit.damage.DamageType.ARROW).withCausingEntity(owner).withDirectEntity(arrow).build();
        var event=new EntityDamageByEntityEvent(arrow,original,EntityDamageEvent.DamageCause.PROJECTILE,source,100);
        call("ricochet",new Class[]{EntityDamageByEntityEvent.class},event);
        Bukkit.getScheduler().runTaskLater(this,()->{
            try {
                check(nearest.getLastDamageCause()!=null,"Rebote pega al enemigo más cercano");
                if(nearest.getLastDamageCause()!=null) near(nearest.getLastDamageCause().getDamage(),50,"Rebote conserva 50% del daño");
                check(next.getLastDamageCause()==null && outside.getLastDamageCause()==null && pet.getLastDamageCause()==null,"Rebote no encadena ni golpea mascotas/fuera de radio");
                nearest.setNoDamageTicks(0);
                var stone=owner.launchProjectile(Snowball.class); stone.setGravity(false);stone.setVelocity(new org.bukkit.util.Vector());
                stone.addScoreboardTag("astral.gomera");
                stone.getPersistentDataContainer().set(new NamespacedKey("astralgomera","gomera_dano"),org.bukkit.persistence.PersistentDataType.DOUBLE,100.0);
                mesa.nuevos.snapshot(owner,stone,enchant(item("gomera"),"rebote_piedra",2));
                var stoneSource=org.bukkit.damage.DamageSource.builder(org.bukkit.damage.DamageType.THROWN).withCausingEntity(owner).withDirectEntity(stone).build();
                var stoneEvent=new EntityDamageByEntityEvent(stone,original,EntityDamageEvent.DamageCause.PROJECTILE,stoneSource,100);
                call("ricochet",new Class[]{EntityDamageByEntityEvent.class},stoneEvent);
                Bukkit.getScheduler().runTaskLater(this,()->{
                    check(next.getLastDamageCause()!=null,"Rebote de Piedra II alcanza al segundo enemigo");
                    if(next.getLastDamageCause()!=null) near(next.getLastDamageCause().getDamage(),50,"Rebote de Piedra aplica 50%");
                    check(original.getLastDamageCause()==null && outside.getLastDamageCause()==null && pet.getLastDamageCause()==null,"Piedra excluye original, mascotas y radio >4");
                    for(var entity:List.of(original,nearest,next,outside,pet,arrow,stone))entity.remove();
                    getLogger().info("MAGIA RESULT failures="+failures);
                },2);
            }catch(Throwable ex){ex.printStackTrace();getLogger().info("MAGIA FAIL rebotes "+ex);}
        },2);
    }
}
