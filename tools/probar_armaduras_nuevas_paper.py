"""E13: Paper real aislado, dos clientes, E1/E2/E7/E10 y persistencia. Sin remoto."""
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
import org.bukkit.command.*;
import org.bukkit.attribute.*;
import org.bukkit.inventory.*;
import org.bukkit.event.*;
import org.bukkit.event.entity.*;
import org.bukkit.plugin.java.JavaPlugin;
import org.bukkit.persistence.PersistentDataType;
public final class E13Probe implements CommandExecutor,Listener {
 final JavaPlugin host;final AstralArmadurasNuevas m;int checks;
 public E13Probe(JavaPlugin h){host=h;m=(AstralArmadurasNuevas)Bukkit.getPluginManager().getPlugin("AstralArmadurasNuevas");Bukkit.getPluginManager().registerEvents(this,h);}
 void check(boolean ok,String why){if(!ok)throw new AssertionError(why);checks++;host.getLogger().info("PASS "+why);}
 void near(double a,double b,String s){check(Math.abs(a-b)<.05,s+" "+a+" = "+b);}
 void cmd(String args){m.onCommand(Bukkit.getConsoleSender(),m.getCommand("armadurasnuevas"),"armadurasnuevas",args.split(" "));}
 void score(Player p,String id,int n){var sb=Bukkit.getScoreboardManager().getMainScoreboard();var o=sb.getObjective(id);if(o==null)o=sb.registerNewObjective(id,org.bukkit.scoreboard.Criteria.DUMMY,net.kyori.adventure.text.Component.text(id));o.getScore(p.getName()).setScore(n);}
 void equip(Player p,String set,int n){p.getInventory().setArmorContents(new ItemStack[4]);int k=0;for(String piece:List.of("boots","leggings","chestplate","helmet")){if(k<n)p.getInventory().setItem(36+k,m.item(set+"_"+piece));k++;}m.sets.refresh(p);m.refresh(p);}
 Zombie mob(Player p){Zombie z=p.getWorld().spawn(p.getLocation().add(3,0,0),Zombie.class);z.setAI(false);z.setSilent(true);z.setShouldBurnInDay(false);z.getAttribute(Attribute.MAX_HEALTH).setBaseValue(1e7);z.setHealth(1e7);return z;}
 EntityDamageByEntityEvent event(Entity attacker,LivingEntity target,double amount){var source=org.bukkit.damage.DamageSource.builder(attacker instanceof Player?org.bukkit.damage.DamageType.PLAYER_ATTACK:org.bukkit.damage.DamageType.MOB_ATTACK).withCausingEntity(attacker).withDirectEntity(attacker).build();return new EntityDamageByEntityEvent(attacker,target,EntityDamageEvent.DamageCause.ENTITY_ATTACK,source,amount);}
 double damage(Player p,LivingEntity v,double amount){var e=event(p,v,amount);m.damage(e);return e.getDamage();}
 boolean cancel;
 @EventHandler(priority=EventPriority.LOWEST) public void deny(EntityDamageByEntityEvent e){if(cancel)e.setCancelled(true);}
 int count(Player p,String id){int n=0;for(ItemStack i:p.getInventory().getStorageContents())if(i!=null&&i.getItemMeta().getAsComponentString().contains("e13_"+id))n+=i.getAmount();return n;}
 void result(String s){host.getLogger().info("E13 "+s+" checks="+checks+" failures=0");}
 public boolean onCommand(CommandSender sender,Command c,String label,String[] args){try{
  Player p=Bukkit.getPlayerExact("ByTrainx"),o=Bukkit.getPlayerExact("Otro");check(p!=null&&o!=null,"dos clientes reales");p.setGameMode(GameMode.CREATIVE);o.setGameMode(GameMode.CREATIVE);p.setOp(true);o.setOp(true);
  if(args[0].equals("restart")){
   check(!m.publico&&!m.enabled(o),"interruptor privado persiste");check(m.pages(p)==40,"E10 conserva cuarenta páginas");
   p.getInventory().clear();m.rewards(p);check(count(p,"reliquia_antigua")==0&&count(p,"golem_hierro")==0,"reinicio no duplica hitos");
   check(m.summons.isEmpty(),"no quedan invocaciones tras reiniciar");check(m.breaths.getOrDefault(p.getUniqueId(),0L)>0,"recarga guardada en PDC tras reinicio");equip(p,"escarcha",4);check(m.has(p,"escarcha",4),"equipo sigue reconocido tras reinicio");result("RESTART");return true;
  }
  if(args[0].equals("hidden")){
   var s=m.states.get(p.getUniqueId());check(s!=null&&s.hidden&&p.isInvisible()&&!o.canSee(p),"invisibilidad real tras dos segundos");Zombie z=mob(p);near(damage(p,z,100),200,"primer golpe x2");
   cancel=true;var e=event(p,z,100);Bukkit.getPluginManager().callEvent(e);cancel=false;check(e.isCancelled()&&s.hidden,"golpe cancelado conserva carga");
   m.accepted(event(p,z,100));check(!s.hidden&&o.canSee(p)&&!p.isInvisible(),"golpe aceptado revela y consume carga");
   p.setSneaking(false);z.remove();equip(p,"nigromante",4);s=m.states.get(p.getUniqueId());for(int n=0;n<4;n++)m.summon(p,s);check(s.allies.size()==3,"límite duro tres aliados");
   for(UUID id:s.allies){var a=(LivingEntity)Bukkit.getEntity(id);check(a.getScoreboardTags().contains("astral.invocacion")&&!a.isPersistent(),"aliado sin persistencia y etiquetado");check(!m.enemy(a),"no se ataca al propio aliado");}
   result("HIDDEN");return true;
  }
  if(args[0].equals("expiry")){var s=m.states.get(p.getUniqueId());check(s.allies.isEmpty()&&m.summons.isEmpty(),"aliados expiran a veinte segundos");
   m.summon(p,s);equip(p,"golem_hierro",4);check(m.summons.isEmpty(),"quitar set retira aliados");
   var pos=p.getLocation();World arena=Bukkit.createWorld(new WorldCreator("arena").generator(new org.bukkit.generator.ChunkGenerator(){}));p.teleport(new Location(arena,0,100,0));m.refresh(p);check(!m.enabled(p)&&!m.has(p,"golem_hierro",4),"arena desactiva sistema");near(p.getAttribute(Attribute.MOVEMENT_SPEED).getModifier(m.key("speed"))==null?0:1,0,"arena retira velocidad");p.teleport(pos);
   cmd("publico no");result("EXPIRY");return true;
  }
  World w=p.getWorld();w.setTime(6000);w.setStorm(false);p.teleport(new Location(w,0,5,0));o.teleport(p.getLocation().add(2,0,0));p.setInvulnerable(false);o.setInvulnerable(false);
  check(m.enabled(p)&&!m.enabled(o),"privado aun otro OP");check(!o.hasPermission("astral.armadurasnuevas.ver"),"permiso OP no abre menú");
  check(m.item("desconocido")==null,"ID inválido sin objeto");
  for(String set:AstralArmadurasNuevas.IDS){
   for(String piece:AstralArmadurasNuevas.PIECES){ItemStack it=m.item(set+"_"+piece);check(it!=null&&it.getItemMeta().getAsComponentString().contains("e13_"+set+"_"+piece),"item real "+set+" "+piece);}
   for(int n:List.of(2,4)){equip(p,set,n);check(m.pieces(p,set)==n,"conteo "+set+" "+n);}
   for(int t:List.of(1,5,10)){score(p,"astral.wt",t);equip(p,set,4);int expected=Math.max(0,m.sets.getConfig().getInt("defense."+t+".boots")-m.sets.getConfig().getInt("defense.1.boots"));check(m.score(p,"sets.feet",-1)==expected,"E1 Defensa x0,9 "+set+" T"+t);}
  }
  score(p,"astral.wt",1);equip(o,"escarcha",4);check(!m.has(o,"escarcha",4)&&m.score(o,"sets.feet",0)==0,"otro no activa ni adapta");
  cmd("publico si");m.sets.onCommand(Bukkit.getConsoleSender(),m.sets.getCommand("sets"),"sets",new String[]{"publico","si"});m.sets.refresh(o);m.refresh(o);check(m.has(o,"escarcha",4),"doble interruptor E1/E13 habilita");cmd("publico no");check(!m.has(o,"escarcha",4),"cerrar E13 corta aun E1 abierto");m.sets.onCommand(Bukkit.getConsoleSender(),m.sets.getCommand("sets"),"sets",new String[]{"publico","no"});
  equip(p,"escarcha",4);Zombie z=mob(p);var s=m.states.get(p.getUniqueId());s.hits=5;m.accepted(event(p,z,100));check(z.hasPotionEffect(org.bukkit.potion.PotionEffectType.SLOWNESS),"sexto golpe congela normal");near(damage(p,z,100),130,"marca da treinta por ciento");
  z.removePotionEffect(org.bukkit.potion.PotionEffectType.SLOWNESS);z.addScoreboardTag("astral.sinestados");s.hits=5;m.accepted(event(p,z,100));check(!z.hasPotionEffect(org.bukkit.potion.PotionEffectType.SLOWNESS),"jefe sin estado negativo");near(damage(p,z,100),130,"jefe recibe bonus marca");z.remove();
  equip(p,"tormenta",4);z=mob(p);List<Zombie> chain=new ArrayList<>();for(int n=0;n<7;n++)chain.add(mob(p));s=m.states.get(p.getUniqueId());s.hits=4;m.accepted(event(p,z,100));check(chain.stream().filter(a->a.getHealth()<1e7).count()==3,"rayo seco tres enemigos");for(Zombie a:chain){a.setHealth(1e7);a.setNoDamageTicks(0);}w.setStorm(true);s.hits=4;m.accepted(event(p,z,100));check(chain.stream().filter(a->a.getHealth()<1e7).count()==6,"rayo lluvia seis enemigos");near(damage(p,z,100),105,"Tormenta 2p bajo lluvia");chain.forEach(Entity::remove);z.remove();w.setStorm(false);
  var party=Bukkit.getPluginManager().getPlugin("AstralParty");var field=party.getClass().getDeclaredField("leaders");field.setAccessible(true);var leaders=(Map<UUID,UUID>)field.get(party);leaders.put(p.getUniqueId(),p.getUniqueId());leaders.put(o.getUniqueId(),p.getUniqueId());((Map<UUID,LinkedHashSet<UUID>>)party.getClass().getField("groups").get(party)).put(p.getUniqueId(),new LinkedHashSet<>(List.of(p.getUniqueId(),o.getUniqueId())));
  equip(p,"paladin_solar",4);p.setHealth(10);double before=p.getHealth();z=mob(p);m.accepted(event(p,z,100));near(p.getHealth(),before+p.getAttribute(Attribute.MAX_HEALTH).getValue()*.01,"Paladín cura uno por ciento");near(m.defense(p),15,"Paladín 2p más aura propia");
  cmd("publico si");o.setHealth(10);double old=o.getHealth();m.accepted(event(p,z,100));near(o.getHealth(),old+o.getAttribute(Attribute.MAX_HEALTH).getValue()*.01,"cura party cercana");near(m.defense(o),10,"aura party sin set propio");o.teleport(p.getLocation().add(40,0,0));old=o.getHealth();m.accepted(event(p,z,100));near(o.getHealth(),old,"party lejana sin cura");near(m.defense(o),0,"party lejana sin aura");o.teleport(p.getLocation().add(2,0,0));cmd("publico no");z.remove();
  equip(p,"golem_hierro",4);near(m.defense(p),30,"Gólem reemplaza dos piezas");near(p.getAttribute(Attribute.MOVEMENT_SPEED).getModifier(m.key("speed")).getAmount(),-.15,"Gólem penalidad quince por ciento");
  score(p,"astraldef",100);z=mob(p);var incoming=event(z,p,100);m.incoming(incoming);near(incoming.getDamage(),100*200d/230,"Defensa fórmula Hypixel");z.remove();
  equip(p,"nigromante",4);for(int n=0;n<9;n++){z=mob(p);z.setKiller(p);m.death(new EntityDeathEvent(z,org.bukkit.damage.DamageSource.builder(org.bukkit.damage.DamageType.PLAYER_ATTACK).withCausingEntity(p).withDirectEntity(p).build(),new ArrayList<>()));z.remove();}check(m.states.get(p.getUniqueId()).allies.size()==3,"nueve kills producen tres esqueletos");equip(p,"escarcha",4);check(m.summons.isEmpty(),"cambio de set limpia invocaciones");
  var lore=Bukkit.getPluginManager().getPlugin("AstralLore");lore.getClass().getMethod("collect",Player.class,int.class).invoke(lore,p,40);check(m.pages(p)==40,"cuarenta páginas E10 reales");
  equip(p,"reliquia_antigua",2);near(m.all(p),5,"Reliquia dos piezas tope cinco");equip(p,"reliquia_antigua",4);near(m.all(p),40,"Reliquia cuatro tope cuarenta");z=mob(p);near(damage(p,z,100),140,"Reliquia aumenta daño");z.remove();
  for(int n=0;n<4;n++){p.getPersistentDataContainer().remove(m.key("premio_reliquia_antigua_"+n));p.getPersistentDataContainer().remove(m.key("premio_golem_hierro_"+n));}
  p.getInventory().clear();for(int n=0;n<36;n++)p.getInventory().setItem(n,new ItemStack(Material.STONE,64));m.rewards(p);check(!p.getPersistentDataContainer().has(m.key("premio_reliquia_antigua_0")),"inventario lleno posterga hito");p.getInventory().clear();AstralColecciones.add(p,"iron",10000000);check(AstralColecciones.level(p,"iron")==10,"colección hierro real E2");m.rewards(p);check(count(p,"reliquia_antigua")==4&&count(p,"golem_hierro")==4,"ocho piezas por hitos");m.rewards(p);check(count(p,"reliquia_antigua")==4&&count(p,"golem_hierro")==4,"repetir no duplica hitos");
  check(m.solvedRuins(p).contains("observatorio"),"ruina resuelta real E10");p.getPersistentDataContainer().remove(m.key("ruina_observatorio"));m.rewards(p);check(p.getPersistentDataContainer().has(m.key("ruina_observatorio")),"una tirada por ruina resuelta");int drops=w.getEntitiesByClass(Item.class).size();m.rewards(p);check(w.getEntitiesByClass(Item.class).size()==drops,"ruina no repite tirada");
  equip(p,"dragon_estelar",4);z=mob(p);s=m.states.get(p.getUniqueId());p.teleport(p.getLocation().setDirection(z.getEyeLocation().toVector().subtract(p.getEyeLocation().toVector())));m.accepted(event(p,z,100));check(s.breath>System.currentTimeMillis()+39000,"aliento cuarenta segundos");check(z.getHealth()<1e7,"aliento daña blanco en cono");long cd=s.breath;m.accepted(event(p,z,100));check(s.breath==cd,"aliento respeta recarga");equip(p,"escarcha",4);equip(p,"dragon_estelar",4);check(m.states.get(p.getUniqueId()).breath==cd,"cambiar equipo no reinicia aliento");near(m.all(p),0,"Dragón fuera del End sin diez por ciento");z.remove();
  check(m.raros.armorTable("e13","noche").size()==4&&m.raros.armorTable("e13","lluvia").size()==4,"tablas E7 cuatro piezas separadas");
  check(!m.raros.rollArmor(o,"e13","noche",o.getLocation()),"raros rechaza OP privado");
  z=mob(p);w.setTime(6000);w.setStorm(false);check(m.dropSources(p,z).isEmpty(),"d?a seco sin fuentes raras");w.setTime(18000);w.setStorm(true);check(m.dropSources(p,z).containsAll(List.of("lluvia","noche")),"lluvia nocturna ambas fuentes");z.addScoreboardTag("astral.sinestados");check(m.dropSources(p,z).isEmpty(),"jefes sin raros de mob com?n");z.remove();w.setTime(6000);w.setStorm(false);
  var award=m.raros.getClass().getDeclaredMethod("awardStack",Player.class,ItemStack.class,int.class,Location.class,boolean.class);award.setAccessible(true);Item drop=(Item)award.invoke(m.raros,p,m.item("escarcha_helmet"),20,p.getLocation(),false);check(m.raros.protectedItem(drop),"drop E13 protegido sesenta segundos");var pickup=new EntityPickupItemEvent(o,drop,0);m.raros.pickup(pickup);check(pickup.isCancelled(),"otro no recoge drop protegido");pickup=new EntityPickupItemEvent(p,drop,0);m.raros.pickup(pickup);check(!pickup.isCancelled(),"due?o s? recoge drop");drop.remove();
  m.open(p);check(p.getOpenInventory().getTopInventory().getSize()==54,"cat?logo ilustrado de seis filas");int items=0;for(ItemStack it:p.getOpenInventory().getTopInventory().getContents())if(it!=null&&it.getType().name().startsWith("LEATHER_"))items++;check(items==32,"treinta y dos iconos son items reales");check(p.getOpenInventory().getTopInventory().getItem(45)!=null&&p.getOpenInventory().getTopInventory().getItem(53)!=null,"botones volver y cerrar");p.closeInventory();
  World end=Bukkit.getWorld("world_the_end");var origin=p.getLocation();p.teleport(new Location(end,0,100,0));equip(p,"dragon_estelar",4);near(m.all(p),10,"Drag?n diez por ciento en End");p.teleport(origin);
  check(m.sets.getConfig().getConfigurationSection("ascensions")==null,"Ascender retirado de E1");
  // Punto 10: otro jugador NO puede recibir piezas de Gólem de Hierro mientras E13 siga oculto (publico=false).
  o.getInventory().clear();AstralColecciones.add(o,"iron",10000000);if(m.enabled(o))m.rewards(o);check(!m.enabled(o)&&count(o,"golem_hierro")==0,"otro jugador nunca recibe Golem de Hierro con E13 oculto");
  equip(p,"espectro",4);p.setSneaking(true);s=m.states.get(p.getUniqueId());s.anchor=p.getLocation();s.still=System.currentTimeMillis();result("SEEDED");
 }catch(Throwable ex){host.getLogger().severe("E13 FAIL "+ex);ex.printStackTrace();}return true;}
}'''
DRIVER='''package fixture;
public final class E13Driver extends org.bukkit.plugin.java.JavaPlugin {
 public void onEnable(){try{var p=org.bukkit.Bukkit.getPluginManager().getPlugin("AstralArmadurasNuevas");var c=Class.forName("astral.E13Probe",true,p.getClass().getClassLoader());getCommand("e13probe").setExecutor((org.bukkit.command.CommandExecutor)c.getConstructor(org.bukkit.plugin.java.JavaPlugin.class).newInstance(this));}catch(Exception e){throw new RuntimeException(e);}}
}'''

def outputs():
    from armaduras_nuevas_runtime import config,art,merge,menu_access
    cfg=config();assert not cfg['publico'] and len(cfg['items'])==32 and len(cfg['sets'])==8
    for name in ('principal','guia_astral'):
        data=yaml.safe_load((ROOT/f'build/armaduras-nuevas/{name}.yml').read_text(encoding='utf8'))
        access=[v for k,v in data['items'].items() if k.startswith('e13_')];assert access
        assert all(v['view_requirement']['requirements']['e13']['permission']=='astral.armadurasnuevas.ver' for v in access)
        assert all(v.get('shift_left_click_commands',v.get('click_commands'))==['[close]','[player] armadurasnuevas<delay=3>'] for v in access)
    delta=art();assert sum(n.startswith('assets/astral/items/') for n in delta)==32
    base=ROOT/'build/AstralRPG-Textures.zip';sha=hashlib.sha1(base.read_bytes()).hexdigest();files=merge(base,sha,ROOT/'build/armaduras-nuevas/pack-delta.zip')
    with zipfile.ZipFile(base) as z:assert all(files[n]==z.read(n) for n in z.namelist() if n not in delta)
    try:merge(base,'bad',ROOT/'build/armaduras-nuevas/pack-delta.zip');raise AssertionError('SHA incorrecto aceptado')
    except ValueError:pass
    return 9

def run(a):
    tested=outputs();work=Path(tempfile.mkdtemp(prefix='e13-paper-',dir=ROOT/'.local'));server=work/'paper';server.mkdir();print('Paper aislado:',work,flush=True)
    for n in ('libraries','versions','cache'):shutil.copytree(a.base/n,server/n,copy_function=shutil.copyfile)
    shutil.copyfile(a.base/'paper.jar',server/'paper.jar');plugins=server/'plugins';plugins.mkdir()
    for n in ('mythicmobs.jar','Vault.jar','skript.jar','auraskills.jar','bettermodel.jar'):shutil.copyfile(a.base/'plugins'/n,plugins/n)
    for path in ('armaduras-nuevas/AstralArmadurasNuevas.jar','armaduras-nuevas/AstralSets.jar','armaduras-nuevas/AstralColecciones.jar','armaduras-nuevas/AstralRaros.jar','accesorios/AstralAccesorios.jar','armaduras-nuevas/AstralLore.jar','runtime/AstralParty.jar'):
        shutil.copyfile(ROOT/'build'/path,plugins/Path(path).name)
    shutil.copyfile(ROOT/'.local/baston-requisito-probe/paper/plugins/placeholderapi.jar',plugins/'placeholderapi.jar')
    lore=plugins/'AstralLore';lore.mkdir();(lore/'data.yml').write_text(yaml.safe_dump({'players':{'20e59728-e27a-35f1-9062-ab65fa0453b8':{'pages':list(range(1,40)),'puzzles':{'observatorio':{'solved':True}}}}}),encoding='utf8')
    aura=plugins/'AuraSkills';aura.mkdir()
    for p in (a.base/'plugins/AuraSkills').glob('*.yml'):shutil.copyfile(p,aura/p.name)
    src=work/'E13Probe.java';src.write_text(PROBE,encoding='utf8');driver=work/'E13Driver.java';driver.write_text(DRIVER,encoding='utf8')
    deps=[p for p in (server/'libraries').rglob('*.jar') if any(k in p.name for k in ('paper-api','adventure-','guava-','annotations-','jspecify-','bungeecord-chat','examination-'))]+list(plugins.glob('*.jar'))
    subprocess.run([str(a.java),'-m','jdk.compiler/com.sun.tools.javac.Main','-encoding','UTF-8','-nowarn','-classpath',os.pathsep.join(map(str,deps)),'-d',str(work),str(src),str(driver)],check=True)
    with zipfile.ZipFile(plugins/'AstralArmadurasNuevas.jar','a') as z:
        for p in (work/'astral').glob('E13Probe*.class'):z.write(p,p.relative_to(work).as_posix())
    with zipfile.ZipFile(plugins/'E13Probe.jar','w') as z:z.write(work/'fixture/E13Driver.class','fixture/E13Driver.class');z.writestr('plugin.yml',"name: E13Probe\nversion: 1\nmain: fixture.E13Driver\napi-version: '26.1.2'\ndepend: [AstralArmadurasNuevas, AstralParty]\ncommands:\n  e13probe: {}\n")
    (server/'eula.txt').write_text('eula=true\n');(server/'server.properties').write_text('server-ip=127.0.0.1\nserver-port=25668\nonline-mode=false\nlevel-name=world\nlevel-type=minecraft:flat\ngenerator-settings={"layers":[{"block":"minecraft:bedrock","height":1},{"block":"minecraft:dirt","height":3}],"biome":"minecraft:plains"}\ngenerate-structures=false\nspawn-protection=0\nmanagement-server-enabled=false\nview-distance=2\nsimulation-distance=2\nspawn-monsters=false\n')
    (server/'spigot.yml').write_text('settings:\n  attribute:\n    maxHealth:\n      max: 1000000000000.0\n    attackDamage:\n      max: 1000000000000.0\n')
    from probar_sets_armadura_paper import BOT
    (work/'bot.cjs').write_text(BOT,encoding='utf8');total=0
    for phase in ('seed','restart'):
        log=work/(phase+'.log');bots=[];handles=[]
        with log.open('w',encoding='utf8') as out:
            proc=subprocess.Popen([str(a.java),'-Xms512M','-Xmx2G','-jar','paper.jar','--nogui'],cwd=server,stdin=subprocess.PIPE,stdout=out,stderr=subprocess.STDOUT,text=True,encoding='utf8')
            def cmd(s):proc.stdin.write(s+'\n');proc.stdin.flush()
            def content():return re.sub(r'\x1b\[[0-9;]*m','',log.read_text(encoding='utf8',errors='replace'))
            def until(text,seconds=180):
                end=time.monotonic()+seconds
                while time.monotonic()<end:
                    t=content()
                    if 'E13 FAIL' in t or 'Unknown/missing dependency plugins:' in t or 'Error occurred while enabling Astral' in t or proc.poll() is not None:raise AssertionError(t[-12000:])
                    if text in t:return
                    time.sleep(.5)
                raise TimeoutError(text+'\n'+content()[-12000:])
            try:
                until('For help, type')
                for name in ('ByTrainx','Otro'):
                    f=(work/(name+phase+'.log')).open('w',encoding='utf8');handles.append(f);bots.append(subprocess.Popen([str(a.node),str(work/'bot.cjs'),str(a.node_modules),name,'25668'],stdout=f,stderr=subprocess.STDOUT))
                until('Otro joined the game',60);until('ByTrainx joined the game',60);time.sleep(3)
                cmd('e13probe '+phase);until('E13 '+('SEEDED' if phase=='seed' else 'RESTART'),60)
                if phase=='seed':
                    time.sleep(4);cmd('e13probe hidden');until('E13 HIDDEN',60)
                    time.sleep(21);cmd('e13probe expiry');until('E13 EXPIRY',60)
                t=content();assert not re.search('Could not pass event.*AstralArmadurasNuevas|Error occurred while enabling Astral|Task .*AstralArmadurasNuevas.*generated an exception',t)
                total+=len(re.findall(r'\[E13Probe\] PASS ',t));print(phase,'aprobada',flush=True)
            finally:
                for b in bots:
                    if b.poll() is None:b.terminate()
                if proc.poll() is None:cmd('stop');proc.wait(timeout=60)
                for b in bots:b.wait(timeout=10)
                for f in handles:f.close()
    report=dict(runtime_checks=total,output_checks=tested,failures=0,sha256={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in (ROOT/'build/armaduras-nuevas').iterdir() if p.suffix in ('.jar','.zip','.yml')})
    (ROOT/'build/armaduras-nuevas/pruebas.json').write_text(json.dumps(report,indent=2)+'\n');print('E13 RESULT',total,tested,'failures=0',flush=True)

if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    for name in ('java','base','node','node-modules'):ap.add_argument('--'+name,type=Path,required=True)
    a=ap.parse_args()
    for k,v in vars(a).items():setattr(a,k,v.resolve())
    run(a)
