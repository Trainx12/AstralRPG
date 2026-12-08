"""E5 en Paper aislado: dos clientes, cañas nativas, capturas, API E2/E7 y reinicio."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import time
import zipfile
import yaml
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'datapack-src'))
PROBE=r'''package astral;
import java.util.*;
import org.bukkit.*;
import org.bukkit.entity.*;
import org.bukkit.event.*;
import org.bukkit.event.player.*;
import org.bukkit.inventory.*;
import org.bukkit.command.*;
import org.bukkit.attribute.Attribute;
public final class E5Probe implements CommandExecutor,Listener {
 final org.bukkit.plugin.java.JavaPlugin host;final AstralPesca m;int checks,caught,bites;long before;
 public E5Probe(org.bukkit.plugin.java.JavaPlugin h){host=h;m=(AstralPesca)Bukkit.getPluginManager().getPlugin("AstralPesca");Bukkit.getPluginManager().registerEvents(this,h);}
 void check(boolean ok,String label){if(!ok)throw new AssertionError(label);checks++;host.getLogger().info("PASS "+label);}
 void result(String phase){host.getLogger().info("E5 "+phase+" checks="+checks+" failures=0");}
 Object field(Object instance,String name)throws Exception{var f=instance.getClass().getDeclaredField(name);f.setAccessible(true);return f.get(instance);}
 void use(Player p){Bukkit.getPluginManager().callEvent(new PlayerInteractEvent(p,org.bukkit.event.block.Action.RIGHT_CLICK_AIR,p.getInventory().getItemInMainHand(),null,org.bukkit.block.BlockFace.SELF,EquipmentSlot.HAND));}
 @EventHandler(priority=EventPriority.MONITOR,ignoreCancelled=true) public void fish(PlayerFishEvent e){if(!e.getPlayer().getWorld().getName().equals("world"))host.getLogger().info("E5 FISH "+e.getState());if(e.getState()==PlayerFishEvent.State.CAUGHT_FISH)caught++;if(e.getState()==PlayerFishEvent.State.BITE){bites++;host.getLogger().info("E5 BITE");}}
 public boolean onCommand(CommandSender sender,Command command,String label,String[] args){try{
 Player p=Bukkit.getPlayerExact("ByTrainx"),o=Bukkit.getPlayerExact("Otro");check(p!=null&&o!=null,"dos clientes");p.setOp(true);o.setOp(true);p.setGameMode(GameMode.SURVIVAL);p.setInvulnerable(true);
 if(args[0].equals("combat")){
 p.setInvulnerable(false);o.setInvulnerable(false);
 var sbCombat=Bukkit.getScoreboardManager().getMainScoreboard().getObjective("astral.wt");if(sbCombat!=null)sbCombat.getScore(p.getName()).setScore(1);
 try{var fx=Bukkit.getPluginManager().getPlugin("AstralEfectos");fx.getClass().getMethod("golpePrivado",Location.class,double.class,Collection.class).invoke(fx,p.getLocation(),3.0,List.of(p.getUniqueId()));check(fx.isEnabled(),"E15 API astralfx privada habilitada");for(var d:p.getWorld().getEntitiesByClass(ItemDisplay.class))check(!o.canSee(d),"E15 astralfx excluye otro OP");}catch(Exception ex){throw new RuntimeException(ex);}
p.getAttribute(org.bukkit.attribute.Attribute.MAX_HEALTH).setBaseValue(1000);p.setHealth(1000);
 String[] ids=m.getConfig().getConfigurationSection("creatures").getKeys(false).toArray(String[]::new);final int[] index={0};
 new org.bukkit.scheduler.BukkitRunnable(){public void run(){try{
   m.retire(p.getUniqueId());if(index[0]>=ids.length){if(sbCombat!=null)sbCombat.getScore(p.getName()).setScore(10);p.setInvulnerable(true);result("COMBAT");cancel();return;}
   String id=ids[index[0]++];AstralPesca.Cast c=new AstralPesca.Cast();c.hook=p.launchProjectile(FishHook.class);c.hook.teleport(new Location(p.getWorld(),.5,63,4.5));
   check(m.spawn(p,c,id),"E15 aparición "+id);c.hook.remove();LivingEntity mob=(LivingEntity)Bukkit.getEntity(m.creatures.keySet().iterator().next());if(mob instanceof Mob mm)mm.setAI(false);
   p.teleport(mob.getLocation().clone().add(1,0,0));p.setHealth(1000);p.setNoDamageTicks(0);var fight=m.combat.fights.get(mob.getUniqueId());check(fight!=null,"E15 combate registrado "+id);fight.next=Long.MAX_VALUE;
   if(id.contains("leviatan")){fight.busy=0;mob.setHealth(mob.getMaxHealth()*.3);m.combat.pulse();check(fight.phase==2&&fight.bar!=null,"E15 fase33 y barra Leviatán");fight.busy=0;fight.step=2;}
   m.combat.special(fight);check(p.getHealth()==1000,"E15 sin daño antes del impacto "+id);
   double hp=o.getHealth();Bukkit.getScheduler().runTaskLater(host,()->{try{check(p.getHealth()<1000,"E15 impacto diferido "+id);check(o.getHealth()==hp,"E15 especial excluye otro OP "+id);check(!o.canSee(mob),"E15 modelo oculto "+id);}catch(Throwable e){host.getLogger().severe("E5 FAIL "+e);}},22);
 }catch(Throwable e){host.getLogger().severe("E5 FAIL "+e);cancel();}}}.runTaskTimer(host,1,45);return true;}
 if(args[0].equals("restart")){check(!m.publico&&m.enabled(p)&&!m.enabled(o),"privacidad persiste");check(p.getPersistentDataContainer().getOrDefault(m.key("trofeo_pez_lumen_3"),org.bukkit.persistence.PersistentDataType.INTEGER,0)==2,"calidad persiste");check(AstralColecciones.count(p,"trofeo_pez_lumen")>=2,"E2 persiste");check(m.creatures.isEmpty()&&m.casts.isEmpty(),"sin encuentros duplicados tras reinicio");result("RESTART");return true;}
 if(args[0].equals("prepare")){
 p.getInventory().clear();p.getInventory().setHeldItemSlot(0);p.getInventory().setItemInMainHand(m.item(args[1]));
 var sb=Bukkit.getScoreboardManager().getMainScoreboard();if(sb.getObjective("astral.wt")==null)sb.registerNewObjective("astral.wt",org.bukkit.scoreboard.Criteria.DUMMY,net.kyori.adventure.text.Component.text("tier"));sb.getObjective("astral.wt").getScore(p.getName()).setScore(10);
 int top=args.length>2&&args[2].equals("oceano")?70:64;World w=Bukkit.getWorld(args.length>2?args[2]:"world");if(w==null)w=Bukkit.createWorld(new WorldCreator(args[2]).type(WorldType.FLAT));for(int x=-11;x<=11;x++)for(int z=0;z<=21;z++)for(int y=60;y<=top;y++)if(y==60||x==-11||x==11||z==0||z==21)w.getBlockAt(x,y,z).setType(Material.STONE,false);for(int x=-10;x<=10;x++)for(int z=1;z<=20;z++)for(int y=61;y<=top;y++)w.getBlockAt(x,y,z).setType(args.length>2&&args[2].equals("world_nether")?Material.LAVA:Material.WATER,false);w.getBlockAt(0,64,0).setType(Material.STONE,false);p.teleport(new Location(w,.5,top+1,.5,0,20));before=p.getStatistic(Statistic.FISH_CAUGHT);caught=0;bites=0;result("PREPARED");return true;}
 if(args[0].equals("cast")){var c=m.casts.get(p.getUniqueId());check(c!=null&&c.hook.isValid(),"use_item lanzó anzuelo nativo");check(c.rod.equals(args[1]),"snapshot ID caña "+args[1]);check(p.getInventory().getItemInMainHand().getType()==Material.FISHING_ROD,"material nativo "+args[1]);
 c.hook.teleport(new Location(p.getWorld(),.5,64.2,4.5));c.hook.setVelocity(new org.bukkit.util.Vector(0,0,0));if(p.getWorld().getName().equals("world")){c.hook.setWaitTime(2);c.hook.setMinWaitTime(1);c.hook.setMaxWaitTime(2);c.hook.setMinLureTime(1);c.hook.setMaxLureTime(2);}else new org.bukkit.scheduler.BukkitRunnable(){int ticks;public void run(){if(c.ready){host.getLogger().info("E5 READY");cancel();}else if(++ticks>100){host.getLogger().severe("E5 FAIL sin picada especial: zone="+c.zone+" ticks="+c.ticks+" hook="+c.hook.isValid()+" block="+c.hook.getLocation().getBlock().getType()+" active="+m.casts.containsKey(p.getUniqueId()));cancel();}}}.runTaskTimer(host,1,5);result("CAST");return true;}
 if(args[0].equals("caught")){check(caught==1,"recoger produjo CAUGHT_FISH real");check(bites>=1,"picada BITE real");check(p.getStatistic(Statistic.FISH_CAUGHT)==before+1,"estadística exactamente una captura");check(!m.casts.containsKey(p.getUniqueId()),"captura limpia sesión");result("CAUGHT");return true;}
 if(args[0].equals("custom")){check(p.getStatistic(Statistic.FISH_CAUGHT)==before+1,"recogida nativa especial cuenta una captura");check(caught==1,"captura especial emite un evento compatible con AstralMesa y AuraSkills");check(!m.casts.containsKey(p.getUniqueId()),"recogida especial limpia anzuelo");result("CUSTOM");return true;}
 check(!m.publico&&m.enabled(p)&&!m.enabled(o),"otro OP no habilita E5");
 m.onCommand(o,m.getCommand("pesca"),"pesca",new String[0]);check(!(o.getOpenInventory().getTopInventory().getHolder() instanceof AstralPesca.View),"OP no abre menú");
 for(String tab:List.of("peces","criaturas","equipo")){m.open(p,tab);check(p.getOpenInventory().getTopInventory().getSize()==54,"panel "+tab);p.closeInventory();}
 p.getInventory().clear();check(!m.craft(p,"cana_t1_t2"),"sin materiales no fabrica");p.getInventory().addItem(new ItemStack(Material.FISHING_ROD),new ItemStack(Material.IRON_INGOT,8),new ItemStack(Material.STRING,16));check(m.craft(p,"cana_t1_t2"),"receta inicial");check(p.getInventory().contains(Material.FISHING_ROD)&&!p.getInventory().contains(Material.IRON_INGOT),"receta consume exactamente");
 p.getInventory().setItemInOffHand(m.item("carnada_rapida").asQuantity(2));p.getInventory().setItem(3,m.item("carnada_criaturas"));check(m.consumeBait(p).equals("carnada_rapida")&&p.getInventory().getItemInOffHand().getAmount()==1,"secundaria primero y consume una");
 var c=new AstralPesca.Cast();c.rod="cana_t9_t10";c.bait="ninguna";c.zone="oceano";check(m.selectCreature(c,0).equals("astral_leviatan_astral"),"Leviatán 1/3000 oceánico");c.zone="survival";check(!m.selectCreature(c,0).equals("astral_leviatan_astral"),"sin Leviatán survival");c.zone="lava";check(!m.selectCreature(c,0).equals("astral_leviatan_astral"),"sin Leviatán lava");
 check(Math.abs(m.chance(p,c)-.045)<.000001,"base 2% más caña 2.5 puntos");c.bait="carnada_criaturas";check(Math.abs(m.chance(p,c)-.095)<.000001,"carnada suma cinco puntos");
 var sets=(AstralSets)Bukkit.getPluginManager().getPlugin("AstralSets");String[] armorParts={"boots","leggings","chestplate","helmet"};ItemStack[] armor=new ItemStack[4];
 for(String aid:sets.getConfig().getConfigurationSection("armor").getKeys(false)){var row=sets.getConfig().getConfigurationSection("armor."+aid);if(!row.getString("set","").equals("agua"))continue;int index=Arrays.asList(armorParts).indexOf(row.getString("piece"));if(index>=0)armor[index]=Bukkit.getItemFactory().createItemStack("minecraft:leather_"+armorParts[index]+"[minecraft:custom_data={astral:{id:\""+aid+"\"}}]");}
 p.getInventory().setArmorContents(armor);sets.refresh(p);check(m.pieces(p)==4,"Mareas existente cuatro piezas");check(Math.abs(m.chance(p,c)-.125)<.000001,"Mareas suma tres puntos");m.aquatic(p);check(p.hasPotionEffect(org.bukkit.potion.PotionEffectType.WATER_BREATHING)&&p.hasPotionEffect(org.bukkit.potion.PotionEffectType.DOLPHINS_GRACE),"Mareas respirar y nadar");
 p.getInventory().setArmorContents(new ItemStack[4]);sets.refresh(p);
 c.hook=p.launchProjectile(FishHook.class);c.hook.teleport(new Location(p.getWorld(),.5,63,4.5));long captures=AstralColecciones.count(p,"capturas");int stat=p.getStatistic(Statistic.FISH_CAUGHT);var aura=dev.aurelium.auraskills.api.AuraSkillsApi.get().getUser(p.getUniqueId());double xp=aura.getSkillXp(dev.aurelium.auraskills.api.skill.Skills.FISHING);int fishingLevel=aura.getSkillLevel(dev.aurelium.auraskills.api.skill.Skills.FISHING);
 c.zone="lava";c.bait="ninguna";Item manual=p.getWorld().dropItem(p.getLocation(),new ItemStack(Material.COD));m.catchItem(p,c,manual,true);check(p.getStatistic(Statistic.FISH_CAUGHT)==stat+1,"lava incrementa estadística una vez");check(AstralColecciones.count(p,"capturas")==captures+1,"lava alimenta E2 una vez");check(aura.getSkillLevel(dev.aurelium.auraskills.api.skill.Skills.FISHING)>fishingLevel||aura.getSkillXp(dev.aurelium.auraskills.api.skill.Skills.FISHING)>xp,"lava da XP Fishing incluso al subir de nivel");manual.remove();
 c.zone="oceano";manual=p.getWorld().dropItem(p.getLocation(),new ItemStack(Material.COD));m.catchItem(p,c,manual,true);check(AstralColecciones.count(p,"capturas")==captures+2,"sumergida alimenta E2 una vez");manual.remove();
 c.zone="oceano";
 m.retire(p.getUniqueId());var objective=Bukkit.getScoreboardManager().getMainScoreboard().getObjective("astral.wt");
 for(int tier:List.of(1,5,10)){objective.getScore(p.getName()).setScore(tier);check(m.spawn(p,c,"astral_calamar_abisal"),"Mythic aparece T"+tier);UUID uuid=m.creatures.keySet().iterator().next();var mob=(LivingEntity)Bukkit.getEntity(uuid);mob.setAI(false);check(mob.getAttribute(Attribute.MAX_HEALTH).getValue()==m.getConfig().getDouble("health."+tier),"vida canónica T"+tier);check(!o.canSee(mob),"criatura oculta al otro OP");mob.setKiller(p);mob.setHealth(0);check(m.creatures.isEmpty(),"muerte limpia encuentro");}
 check(AstralColecciones.count(p,"mythic_astral_calamar_abisal")==3,"Bestiario E2 exacto");
 var score=Bukkit.getScoreboardManager().getMainScoreboard();if(score.getObjective("astral.renac")==null)score.registerNewObjective("astral.renac",org.bukkit.scoreboard.Criteria.DUMMY,net.kyori.adventure.text.Component.text("renac"));score.getObjective("astral.renac").getScore(p.getName()).setScore(2);
 check(m.spawn(p,c,"astral_calamar_abisal"),"encuentro renacido");var reborn=(LivingEntity)Bukkit.getEntity(m.creatures.keySet().iterator().next());check(reborn.getScoreboardTags().contains("astral.seen"),"datapack no reescala criatura");check(!reborn.isPersistent(),"encuentro no persiste en chunks");check(reborn.getAttribute(Attribute.MAX_HEALTH).getBaseValue()==m.getConfig().getDouble("health.10"),"renacimiento conserva base canónica");check(reborn.getAttribute(Attribute.MAX_HEALTH).getValue()==3*m.getConfig().getDouble("health.10"),"renacimiento se aplica una vez");m.retire(p.getUniqueId());check(m.creatures.isEmpty(),"retiro limpia dueño");score.getObjective("astral.renac").getScore(p.getName()).setScore(0);
 for(String fid:m.getConfig().getConfigurationSection("fish").getKeys(false))check(m.item(fid).getItemMeta().hasItemModel(),"icono propio "+fid);
 check(m.externalItem("arpon_abisal")!=null&&m.externalItem("cana_batalla")!=null,"armas E7 canónicas");
 var e7=(AstralAccesorios)Bukkit.getPluginManager().getPlugin("AstralAccesorios");Object weapons=field(e7,"weapons");var harpoons=(Map<UUID,Double>)field(weapons,"harpoons");var cooldown=(Map<UUID,Long>)field(weapons,"cooldown");
 objective.getScore(p.getName()).setScore(1);p.teleport(new Location(p.getWorld(),40,70,40,0,0));p.getInventory().setItemInMainHand(m.externalItem("arpon_abisal"));aura.setMana(100);
 var denied=new PlayerInteractEvent(p,org.bukkit.event.block.Action.RIGHT_CLICK_AIR,p.getInventory().getItemInMainHand(),null,org.bukkit.block.BlockFace.SELF,EquipmentSlot.HAND);denied.setUseItemInHand(Event.Result.DENY);Bukkit.getPluginManager().callEvent(denied);check(harpoons.isEmpty()&&aura.getMana()==100,"arpón denegado no lanza ni cobra");
 Zombie target=p.getWorld().spawn(p.getLocation().add(0,0,5),Zombie.class);target.setAI(false);target.getAttribute(Attribute.MAX_HEALTH).setBaseValue(1000);target.setHealth(1000);
 use(p);check(harpoons.size()==1&&aura.getMana()==80,"arpón lanza objeto y cobra 20 maná");Projectile spear=(Projectile)Bukkit.getEntity(harpoons.keySet().iterator().next());Bukkit.getPluginManager().callEvent(new org.bukkit.event.entity.ProjectileHitEvent(spear,target));check(target.getHealth()<1000&&harpoons.isEmpty(),"impacto del arpón aplica daño canónico");check(!spear.isValid()&&p.getInventory().getItemInMainHand().getAmount()==1,"regreso visual no retira ni duplica inventario");
 cooldown.remove(p.getUniqueId());aura.setMana(100);target.setNoDamageTicks(0);target.setHealth(1000);p.getInventory().setItemInMainHand(m.externalItem("cana_batalla"));use(p);host.getLogger().info("E14 caña hp="+target.getHealth()+" velocity="+target.getVelocity()+" mana="+aura.getMana()+" dir="+p.getLocation().getDirection());check(target.getHealth()<1000&&target.getVelocity().getZ()<0&&aura.getMana()==80,"caña golpea, atrae y cobra maná");use(p);check(aura.getMana()==80,"caña respeta recarga");target.remove();
 for(String id:List.of("trofeo_pez_lumen")){AstralColecciones.add(p,id,2);check(AstralColecciones.count(p,id)>=2,"colección propia E2");}p.getPersistentDataContainer().set(m.key("trofeo_pez_lumen_3"),org.bukkit.persistence.PersistentDataType.INTEGER,2);
 m.onCommand(Bukkit.getConsoleSender(),m.getCommand("pesca"),"pesca",new String[]{"publico","si"});check(m.enabled(o),"abre mediante interruptor");m.onCommand(Bukkit.getConsoleSender(),m.getCommand("pesca"),"pesca",new String[]{"publico","no"});check(!m.enabled(o),"vuelve privado");
 c.hook.remove();p.saveData();result("SEEDED");
 }catch(Throwable e){host.getLogger().severe("E5 FAIL "+e);e.printStackTrace();}return true;}
}'''
DRIVER='''package fixture;
public final class E5Driver extends org.bukkit.plugin.java.JavaPlugin {
 public void onEnable(){try{var p=org.bukkit.Bukkit.getPluginManager().getPlugin("AstralPesca");var c=Class.forName("astral.E5Probe",true,p.getClass().getClassLoader());getCommand("e5probe").setExecutor((org.bukkit.command.CommandExecutor)c.getConstructor(org.bukkit.plugin.java.JavaPlugin.class).newInstance(this));}catch(Exception e){throw new RuntimeException(e);}}
}'''


def outputs():
    from pesca import config,menu_access,existing_art
    from preparar_pesca_final import merge
    c=config();assert len(c['fish'])==12 and len(c['creatures'])==11 and len(c['rods'])==6 and not c['publico']
    assert sum(r['rarity']=='Normal' for r in c['creatures'].values())==8
    for name in ('principal','guia_astral'):
        text=(ROOT/f'build/pesca/{name}.yml').read_text(encoding='utf8');assert menu_access(text)==text
    for id in c['rods']:
        assert c['items'][id]['material']=='FISHING_ROD'
        with zipfile.ZipFile(ROOT/'build/pesca/pack-delta.zip') as z:assert b'minecraft:fishing_rod/cast' in z.read(f'assets/astral/items/items_expansion/{id}.json')
    base=ROOT/'build/AstralRPG-Textures.zip';sha=hashlib.sha1(base.read_bytes()).hexdigest();delta=ROOT/'build/pesca/pack-delta.zip';files=merge(base,sha,delta)
    own=existing_art()
    with zipfile.ZipFile(base) as z:assert all(files[n]==z.read(n) for n in z.namelist() if n!='assets/minecraft/font/default.json' and n not in own)
    try:merge(base,'bad',delta);raise AssertionError('SHA incorrecto aceptado')
    except ValueError:pass
    return 12


def run(a):
    outchecks=outputs();work=Path(tempfile.mkdtemp(prefix='e5-paper-',dir=ROOT/'.local'));server=work/'paper';server.mkdir();print('Servidor aislado:',work,flush=True)
    for name in ('libraries','versions','cache'):shutil.copytree(a.base/name,server/name,copy_function=shutil.copyfile)
    shutil.copyfile(a.base/'paper.jar',server/'paper.jar');plugins=server/'plugins';plugins.mkdir()
    for name in ('mythicmobs.jar','Vault.jar','skript.jar','auraskills.jar','EssentialsX.jar','bettermodel.jar'):shutil.copyfile(a.base/'plugins'/name,plugins/name)
    for path in ('pesca/AstralPesca.jar','pesca/AstralColecciones.jar','pesca/AstralAccesorios.jar','cazas/AstralSets.jar'):shutil.copyfile(ROOT/'build'/path,plugins/Path(path).name)
    shutil.copyfile(ROOT/'build/runtime/AstralEfectos.jar',plugins/'AstralEfectos.jar')
    shutil.copyfile(a.base/'plugins/packetevents.jar',plugins/'packetevents.jar')
    mm=plugins/'MythicMobs/Mobs';mm.mkdir(parents=True);shutil.copyfile(ROOT/'build/pesca/pesca.yml',mm/'pesca.yml')
    skills=plugins/'MythicMobs/Skills';skills.mkdir(parents=True);shutil.copyfile(ROOT/'build/pesca/pesca-skills.yml',skills/'pesca-skills.yml')
    from pesca import config
    models=plugins/'BetterModel/models';models.mkdir(parents=True)
    (models.parent/'config.yml').write_text('pack:\n  use-obfuscation: false\nnamespace: bettermodel\npack-type: zip\nversion-check: false\nmetrics: false\n',encoding='utf8')
    for r in config()['creatures'].values():
        if r['model']:shutil.copyfile(ROOT/f'build/models/{r["model"]}.bbmodel',models/(r['model']+'.bbmodel'))
    aura=plugins/'AuraSkills';aura.mkdir()
    for p in (a.base/'plugins/AuraSkills').glob('*.yml'):shutil.copyfile(p,aura/p.name)
    src=work/'E5Probe.java';src.write_text(PROBE,encoding='utf8');driver=work/'E5Driver.java';driver.write_text(DRIVER,encoding='utf8');deps=[*(server/'libraries').rglob('*.jar'),*(server/'versions').rglob('*.jar'),*plugins.glob('*.jar')]
    subprocess.run([str(a.java),'-m','jdk.compiler/com.sun.tools.javac.Main','-encoding','UTF-8','-nowarn','-classpath',os.pathsep.join(map(str,deps)),'-d',str(work),str(src),str(driver)],check=True)
    with zipfile.ZipFile(plugins/'AstralPesca.jar','a') as z:
        for p in (work/'astral').glob('E5Probe*.class'):z.write(p,p.relative_to(work).as_posix())
    with zipfile.ZipFile(plugins/'E5Probe.jar','w') as z:
        z.write(work/'fixture/E5Driver.class','fixture/E5Driver.class');z.writestr('plugin.yml',"name: E5Probe\nversion: 1\nmain: fixture.E5Driver\napi-version: '26.1.2'\ndepend: [AstralPesca]\ncommands:\n  e5probe: {}\n")
    (server/'eula.txt').write_text('eula=true\n');(server/'server.properties').write_text('server-ip=127.0.0.1\nserver-port=25665\nonline-mode=false\nlevel-name=world\nlevel-type=minecraft:flat\ngenerator-settings={"layers":[{"block":"minecraft:bedrock","height":1}],"biome":"minecraft:plains"}\ngenerate-structures=false\nspawn-protection=0\nmanagement-server-enabled=false\nview-distance=2\nsimulation-distance=2\nspawn-monsters=false\n')
    (server/'spigot.yml').write_text('settings:\n  attribute:\n    maxHealth:\n      max: 1000000000000.0\n    attackDamage:\n      max: 1000000000000.0\n',encoding='utf8')
    from probar_sets_armadura_paper import BOT
    control=r'''const fs=require('fs');let last='';setInterval(()=>{let path=process.argv[5]+'/use.signal';if(process.argv[3]!=='ByTrainx'||c.state!=='play'||!fs.existsSync(path))return;let signal=fs.readFileSync(path,'utf8');if(signal===last)return;last=signal;c.write('use_item',{hand:'main_hand',sequence:1,rotation:{x:0,y:20}});},100);'''
    (work/'bot.cjs').write_text(BOT+'\n'+control,encoding='utf8');total=0
    for phase in ('seed','restart'):
        log=work/(phase+'.log');bots=[];handles=[]
        with log.open('w',encoding='utf8') as out:
            proc=subprocess.Popen([str(a.java),'-Xms512M','-Xmx2G','-jar','paper.jar','--nogui'],cwd=server,stdin=subprocess.PIPE,stdout=out,stderr=subprocess.STDOUT,text=True,encoding='utf8')
            def cmd(s):proc.stdin.write(s+'\n');proc.stdin.flush()
            def content():return re.sub(r'\x1b\[[0-9;]*m','',log.read_text(encoding='utf8',errors='replace'))
            def until(s,seconds=180,start=0):
                deadline=time.monotonic()+seconds
                while time.monotonic()<deadline:
                    t=content()[start:]
                    if 'E5 FAIL' in t or 'Unknown/missing dependency plugins:' in t or proc.poll() is not None:raise AssertionError(t[-12000:])
                    if s in t:return
                    time.sleep(.25)
                raise TimeoutError(s+'\n'+content()[-12000:])
            def action(text,marker):
                start=len(content());cmd('e5probe '+text);until('E5 '+marker,60,start)
            try:
                until('For help, type')
                for name in ('ByTrainx','Otro'):
                    f=(work/(name+phase+'.log')).open('w',encoding='utf8');handles.append(f);bots.append(subprocess.Popen([str(a.node),str(work/'bot.cjs'),str(a.node_modules),name,'25665',str(work)],stdout=f,stderr=subprocess.STDOUT))
                until('Otro joined the game',60);until('ByTrainx joined the game',60);time.sleep(3)
                if phase=='seed':
                    for zone in ('oceano','world_nether'):
                        action('prepare cana_lava '+zone,'PREPARED');start=len(content());(work/'use.signal').write_text(zone+' cast');time.sleep(1);action('cast cana_lava','CAST');until('E5 READY',30,start);(work/'use.signal').write_text(zone+' reel');time.sleep(1);action('custom','CUSTOM');print('Captura especial:',zone,'OK',flush=True)
                    for id in config()['rods']:
                        action('prepare '+id,'PREPARED');start=len(content());(work/'use.signal').write_text(id+' cast');time.sleep(1);action('cast '+id,'CAST');until('E5 BITE',60,start);(work/'use.signal').write_text(id+' reel');time.sleep(1);action('caught','CAUGHT');print('Caña nativa:',id,'OK',flush=True)
                    action('prepare cana_t9_t10','PREPARED')
                    action('combat','COMBAT')
                    action('seed','SEEDED')
                else:action('restart','RESTART')
                assert not re.search('Could not pass event.*AstralPesca|Error occurred while enabling AstralPesca|Task .*AstralPesca.*generated an exception',content())
                total+=len(re.findall(r'\[E5Probe\] PASS ',content()));print(phase,'aprobada',flush=True)
            finally:
                for b in bots:
                    if b.poll() is None:b.terminate()
                if proc.poll() is None:
                    cmd('stop')
                    try:proc.wait(timeout=60)
                    except subprocess.TimeoutExpired:proc.terminate();proc.wait(timeout=15)
                for b in bots:b.wait(timeout=10)
                for f in handles:f.close()
    report=dict(runtime_checks=total,output_checks=outchecks,failures=0,sha256=hashlib.sha256((ROOT/'build/pesca/AstralPesca.jar').read_bytes()).hexdigest());(ROOT/'build/pesca/pruebas.json').write_text(json.dumps(report,indent=2)+'\n');print(report,flush=True)


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    for name in ('java','base','node','node-modules'):ap.add_argument('--'+name,type=Path,required=True)
    a=ap.parse_args()
    for k,v in vars(a).items():setattr(a,k,v.resolve())
    run(a)
