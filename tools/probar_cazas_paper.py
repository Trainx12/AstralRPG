"""E4: Paper real, dos clientes, Vault/Essentials, party y persistencia. Sin servidor remoto."""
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
import org.bukkit.attribute.Attribute;
import org.bukkit.event.*;
import org.bukkit.event.inventory.*;
import org.bukkit.inventory.*;
import org.bukkit.event.entity.*;
import org.bukkit.plugin.java.JavaPlugin;
public final class E4Probe implements CommandExecutor {
 final JavaPlugin host;final AstralCazas m;int checks;
 public E4Probe(JavaPlugin h){host=h;m=(AstralCazas)Bukkit.getPluginManager().getPlugin("AstralCazas");}
 void check(boolean ok,String label){if(!ok)throw new AssertionError(label);checks++;host.getLogger().info("PASS "+label);}
 void use(Player p,String text){m.onCommand(p,m.getCommand("cazas"),"cazas",text.split(" "));}
 void cmd(String text){m.onCommand(Bukkit.getConsoleSender(),m.getCommand("cazas"),"cazas",text.split(" "));}
 void result(String mark){host.getLogger().info("E4 "+mark+" checks="+checks+" failures=0");}
 public boolean onCommand(CommandSender sender,Command c,String label,String[] args){try{
  Player p=Bukkit.getPlayerExact("ByTrainx"),o=Bukkit.getPlayerExact("Otro");check(p!=null&&o!=null,"dos clientes reales");p.setOp(true);o.setOp(true);
  if(args[0].equals("wait")){Bukkit.getScheduler().runTaskLater(host,()->result("WAIT "+args[1]),60);return true;}
  if(args[0].equals("blocked")){check(!m.healthy&&!m.enabled(p),"datos corruptos bloquean sin borrar");check(!m.accept(p,"colmena",1),"corrupción impide pagar");result("BLOCKED");return true;}
  if(args[0].equals("restart")){
   check(m.healthy&&!m.publico&&m.enabled(p)&&!m.enabled(o),"privacidad persiste");
   check(m.data.getLong(m.path(p)+"xp")>=14000,"XP cazador persiste");check(m.data.getInt("weeks."+m.week()+"."+p.getUniqueId())==4,"ranking semanal persiste");
   check(m.hunts.containsKey(p.getUniqueId())&&m.hunts.get(p.getUniqueId()).kills==3,"contrato y progreso persisten");
   check(m.hunts.get(p.getUniqueId()).boss==null,"reinicio no duplica jefe");
   check(!m.data.getList(m.path(p)+"rewards",List.of()).isEmpty(),"botín pendiente persiste");
   check(!m.ready(p,"fenix",300000),"recarga Fénix persiste");m.open(p,5);check(p.getOpenInventory().getTopInventory().getSize()==54,"menú tras reinicio");p.closeInventory();result("RESTART");return true;
  }
  if(args[0].equals("delayed")){
   var h=m.hunts.get(p.getUniqueId());host.getLogger().info("E14 shield="+(h==null?-1:h.shield)+" kind="+(h==null?"null":h.kind)+" boss="+(h==null?"null":m.boss(h))+" eligible="+m.eligible(p)+" loc="+p.getLocation());check(h!=null&&h.shield==3,"escudo se activa después del aviso");
   m.cancel(p);check(m.accept(p,"vacio",1),"contrato real para clones");h=m.hunts.get(p.getUniqueId());h.kills=m.goal(h);m.summon(p,h);var v=m.boss(h);v.setAI(false);h.step=1;m.ability(h,p,v);result("DELAYED");return true;
  }
  if(args[0].equals("clones")){
   var h=m.hunts.get(p.getUniqueId());
   var boss=m.boss(h);check(boss!=null&&h.adds.size()==3,"clones falsos aparecen tras aviso");
   Entity clone=Bukkit.getEntity(h.adds.iterator().next());var source=org.bukkit.damage.DamageSource.builder(org.bukkit.damage.DamageType.PLAYER_ATTACK).withCausingEntity(p).withDirectEntity(p).build();
   var hit=new EntityDamageByEntityEvent(p,clone,EntityDamageEvent.DamageCause.ENTITY_ATTACK,source,10);Bukkit.getPluginManager().callEvent(hit);check(hit.isCancelled()&&!clone.isValid(),"clon desaparece sin drop al golpear");
   p.setGameMode(GameMode.SURVIVAL);h.born=m.clock-601;m.pulse();check(h.boss==null&&h.adds.isEmpty(),"timeout limpia jefe y clones");
   h.kills=3;m.store(h);m.data.set(m.path(p)+"rewards",List.of(m.material("colmena",3)));m.ready(p,"fenix",300000);m.save();p.saveData();result("CLONES");return true;
  }
  p.getInventory().clear();o.getInventory().clear();p.setGameMode(GameMode.SURVIVAL);o.setGameMode(GameMode.SURVIVAL);p.setInvulnerable(true);o.setInvulnerable(true);
  World w=p.getWorld();for(int x=60;x<=140;x++)for(int z=60;z<=140;z++)w.getBlockAt(x,69,z).setType(Material.STONE);
  Location at=new Location(w,100,70,100);p.teleport(at);o.teleport(at.clone().add(2,0,0));
  check(m.enabled(p)&&!m.enabled(o),"otro OP excluido del piloto");check(p.hasPermission("astral.cazas.ver")&&!o.hasPermission("astral.cazas.ver"),"accesos privados");check(!m.accept(o,"colmena",1),"contrato privado denegado");
  check(!m.accept(p,"invalid",1)&&!m.accept(p,"colmena",0)&&!m.accept(p,"colmena",6),"IDs y límites de contrato");check(!m.accept(p,"brasas",1),"Nether exige mundo correcto");
  m.open(p,1);var inv=p.getOpenInventory().getTopInventory();check(inv.getSize()==54&&inv.getItem(10)!=null&&inv.getItem(19)!=null&&inv.getItem(28)!=null&&inv.getItem(37)!=null&&inv.getItem(0)==null,"panel calza slots del manifiesto");
  for(var click:List.of(ClickType.NUMBER_KEY,ClickType.SHIFT_LEFT,ClickType.DOUBLE_CLICK)){var e=new InventoryClickEvent(p.getOpenInventory(),InventoryType.SlotType.CONTAINER,10,click,InventoryAction.PICKUP_ALL);Bukkit.getPluginManager().callEvent(e);check(e.isCancelled(),"GUI bloquea "+click);}
  var drag=new InventoryDragEvent(p.getOpenInventory(),new ItemStack(Material.PAPER),new ItemStack(Material.PAPER),false,Map.of(10,new ItemStack(Material.PAPER)));Bukkit.getPluginManager().callEvent(drag);check(drag.isCancelled(),"GUI bloquea arrastre");p.closeInventory();
  var sets=(AstralSets)Bukkit.getPluginManager().getPlugin("AstralSets");
  for(String k:AstralCazas.IDS){for(String piece:AstralCazas.PIECES){ItemStack i=m.armor(k,piece);check(i!=null&&i.getItemMeta().getItemModel().toString().equals("astral:"+k+"_"+piece),"equipo existente "+k+" "+piece);check(i.getItemMeta().getAsComponentString().contains("astral")&&i.getItemMeta().getAsComponentString().contains("def"),"equipo custom_data canónico");}
   p.getInventory().setArmorContents(new ItemStack[]{m.armor(k,"boots"),m.armor(k,"leggings"),m.armor(k,"chestplate"),m.armor(k,"helmet")});sets.refresh(p);check(sets.huntPieces(p,k)==4,"registro E1 set "+k);
  }
  var sb=Bukkit.getScoreboardManager().getMainScoreboard();for(String id:List.of("astral.wt","astral.renac"))if(sb.getObjective(id)==null)sb.registerNewObjective(id,org.bukkit.scoreboard.Criteria.DUMMY,net.kyori.adventure.text.Component.text(id));
  for(int t:List.of(1,5,10)){sb.getObjective("astral.wt").getScore(p.getName()).setScore(t);sets.refresh(p);int want=sets.getConfig().getInt("defense."+t+".helmet")-sets.getConfig().getInt("defense.1.helmet");check(sb.getObjective("sets.head").getScore(p.getName()).getScore()==want,"Defensa x0.9 T"+t);}
  p.getInventory().setArmorContents(new ItemStack[4]);sets.refresh(p);sb.getObjective("astral.wt").getScore(p.getName()).setScore(1);sb.getObjective("astral.renac").getScore(p.getName()).setScore(2);
  var eco=Bukkit.getServicesManager().getRegistration(net.milkbowl.vault.economy.Economy.class).getProvider();eco.withdrawPlayer(p,eco.getBalance(p));check(!m.accept(p,"colmena",1),"sin plata no inicia");eco.depositPlayer(p,10000000);eco.depositPlayer(o,10000000);
  check(!m.accept(p,"colmena",2),"nivel Cazador bloquea encargos altos");check(m.accept(p,"colmena",1),"pago Vault acepta contrato");check(!m.accept(p,"colmena",1),"no cobra contrato duplicado");
  Object party=Bukkit.getPluginManager().getPlugin("AstralParty");var f=party.getClass().getDeclaredField("leaders");f.setAccessible(true);@SuppressWarnings("unchecked") Map<UUID,UUID> leaders=(Map<UUID,UUID>)f.get(party);leaders.put(p.getUniqueId(),p.getUniqueId());leaders.put(o.getUniqueId(),p.getUniqueId());var g=party.getClass().getField("groups");@SuppressWarnings("unchecked") Map<UUID,LinkedHashSet<UUID>> groups=(Map<UUID,LinkedHashSet<UUID>>)g.get(party);groups.put(p.getUniqueId(),new LinkedHashSet<>(List.of(p.getUniqueId(),o.getUniqueId())));
  cmd("publico si");check(m.enabled(o),"interruptor abre sin permiso OP implícito");check(m.accept(o,"colmena",1),"otro miembro puede contratar");
  var killed=(Spider)w.spawnEntity(at,EntityType.SPIDER);killed.setKiller(o);killed.setHealth(0);check(m.hunts.get(p.getUniqueId()).kills==1&&m.hunts.get(o.getUniqueId()).kills==1,"una kill propia compartida con party cercana");
  o.teleport(at.clone().add(70,0,0));killed=(Spider)w.spawnEntity(o.getLocation(),EntityType.SPIDER);killed.setKiller(o);killed.setHealth(0);check(m.hunts.get(p.getUniqueId()).kills==1,"party lejana no progresa");o.teleport(at.clone().add(2,0,0));
  m.cancel(o);cmd("publico no");var h=m.hunts.get(p.getUniqueId());h.kills=m.goal(h);m.store(h);check(m.summon(p,h),"invocación Mythic en piso seguro");var boss=m.boss(h);boss.setAI(false);check(boss.getAttribute(Attribute.MAX_HEALTH).getValue()==6000,"vida T1 nivel1 y renacimiento x3");check(boss.getScoreboardTags().contains("astral.sinestados"),"jefe respeta inmunidades");check(!o.canSee(boss),"jefe oculto al otro OP");
  var source=org.bukkit.damage.DamageSource.builder(org.bukkit.damage.DamageType.PLAYER_ATTACK).withCausingEntity(o).withDirectEntity(o).build();var attack=new EntityDamageByEntityEvent(o,boss,EntityDamageEvent.DamageCause.ENTITY_ATTACK,source,5);Bukkit.getPluginManager().callEvent(attack);check(attack.isCancelled(),"tercero no roba jefe");
  h.boss=null;boss.remove();check(m.safe(p,8)!=null,"búsqueda de lugar sin destruir bloques");m.summon(p,h);p.teleport(at.clone().add(60,0,0));m.pulse();check(h.boss==null&&h.adds.isEmpty(),"distancia retira jefe");p.teleport(at);
  m.cancel(p);m.data.set(m.path(p)+"xp",14000);check(m.hunter(p)==9,"Cazador Nv9 desbloquea niveles");
  for(String k:AstralCazas.IDS){m.getConfig().set("hunts."+k+".worlds",List.of("world"));check(m.accept(p,k,1),"acepta "+k);h=m.hunts.get(p.getUniqueId());h.kills=m.goal(h);check(m.summon(p,h),"jefe propio "+k);boss=m.boss(h);boss.setAI(false);
   boss.setHealth(boss.getMaxHealth()*.65);m.ability(h,p,boss);check(h.phaseLevel==1,"E15 fase66 "+k);h.busy=0;
   boss.setHealth(boss.getMaxHealth()*.32);m.ability(h,p,boss);check(h.phaseLevel==2,"E15 fase33 "+k);
   for(int skill=0;skill<4;skill++){h.busy=0;h.step=skill;m.ability(h,p,boss);check(io.lumine.mythic.bukkit.MythicBukkit.inst().getAPIHelper().castSkill(boss,"e4_"+k+"_"+skill),"E15 skill ejecutable "+k+" "+skill);}
   for(String clip:List.of("e4_attack","e4_hurt","e4_enrage"))check(io.lumine.mythic.bukkit.MythicBukkit.inst().getAPIHelper().castSkill(boss,clip),"E15 clip "+clip+" "+k);
   boss.setKiller(p);boss.setHealth(0);check(!m.hunts.containsKey(p.getUniqueId()),"victoria termina una vez "+k);check(!m.data.getList(m.path(p)+"rewards",List.of()).isEmpty(),"botín guardado "+k);m.claim(p);check(m.data.getList(m.path(p)+"rewards",List.of()).isEmpty(),"cobra una vez "+k);}
  for(String k:AstralCazas.IDS)check(AstralColecciones.count(p,"mythic_"+m.cfg(k,"mob"))==1,"Bestiario cuenta una vez "+k);
  check(m.data.getInt("weeks."+m.week()+"."+p.getUniqueId())==4,"ranking cuenta sólo cuatro victorias");check(m.data.getLong(m.path(p)+"xp")==14200,"XP exacta por contrato");
  for(int t:List.of(1,5,10)){sb.getObjective("astral.wt").getScore(p.getName()).setScore(t);check(m.accept(p,"colmena",1),"contrato T"+t);h=m.hunts.get(p.getUniqueId());h.kills=m.goal(h);check(m.summon(p,h),"aparición T"+t);boss=m.boss(h);boss.setAI(false);check(boss.getAttribute(Attribute.MAX_HEALTH).getValue()==m.getConfig().getDouble("health."+t)*12,"vida canónica T"+t);check((io.lumine.mythic.bukkit.MythicBukkit.inst().getMobManager().getActiveMob(boss.getUniqueId()).get().getDamage()<=0)&&boss.getAttribute(Attribute.ATTACK_DAMAGE).getValue()==m.hit(h),"Mythic conserva atributo de daño T"+t);m.cancel(p);}sb.getObjective("astral.wt").getScore(p.getName()).setScore(1);
  check(m.externalItem("aguijon_colmena")!=null&&m.externalItem("colmillo_eclipse")!=null&&m.externalItem("martillo_brasas")!=null&&m.externalItem("daga_vacio")!=null,"cuatro armas reales E7");
  p.getInventory().clear();p.getInventory().addItem(m.material("colmena",32));m.craft(p,"colmena","helmet");check(p.getInventory().contains(Material.LEATHER_HELMET)&&!p.getInventory().contains(Material.PAPER),"32 materiales fabrican pieza sin perder aspecto");
  m.data.set(m.path(p)+"rewards",List.of(m.material("colmena",3)));p.getInventory().clear();for(int n=0;n<36;n++)p.getInventory().setItem(n,new ItemStack(Material.STONE,64));m.claim(p);check(!m.data.getList(m.path(p)+"rewards",List.of()).isEmpty(),"inventario lleno conserva botín");p.getInventory().clear();m.claim(p);m.claim(p);check(p.getInventory().getItem(0).getAmount()==3,"cobro repetido no duplica");
  check(m.accept(p,"brasas",1),"contrato para habilidades");h=m.hunts.get(p.getUniqueId());h.kills=m.goal(h);m.summon(p,h);boss=m.boss(h);boss.setAI(false);h.step=1;m.ability(h,p,boss);
  m.save();result("SEEDED");
 }catch(Throwable e){host.getLogger().severe("E4 FAIL "+e);e.printStackTrace();}return true;}
}'''
DRIVER='''package fixture;
public final class E4Driver extends org.bukkit.plugin.java.JavaPlugin {
 public void onEnable(){try{var p=org.bukkit.Bukkit.getPluginManager().getPlugin("AstralCazas");
 var c=Class.forName("astral.E4Probe",true,p.getClass().getClassLoader());
 getCommand("e4probe").setExecutor((org.bukkit.command.CommandExecutor)c.getConstructor(org.bukkit.plugin.java.JavaPlugin.class).newInstance(this));
 }catch(Exception e){throw new RuntimeException(e);}}
}'''

def verify_outputs():
    from cazas import config,menu_access,existing_art
    from preparar_cazas_final import merge
    cfg=config();assert not cfg['publico'] and len(cfg['hunts'])==4 and len(cfg['levels'])==5
    assert list(cfg['xp-levels'].values())==sorted(cfg['xp-levels'].values())
    for name in ('principal','guia_astral'):
        body=(ROOT/f'build/cazas/{name}.yml').read_text(encoding='utf8');assert menu_access(body)==body
        data=yaml.safe_load(body);item=data['items']['e4_cazas'];assert item['view_requirement']['requirements']['e4']['permission']=='astral.cazas.ver'
        assert all(item['slot']!=v.get('slot') and item['slot'] not in v.get('slots',[]) for k,v in data['items'].items() if k!='e4_cazas')
    delta=existing_art();assert 'assets/astral/font/e4.json' in delta
    for k in cfg['hunts']:
        assert all('assets/astral/items/'+k+'_'+p+'.json' in delta for p in ('helmet','chestplate','leggings','boots'))
    base=ROOT/'build/AstralRPG-Textures.zip';sha=hashlib.sha1(base.read_bytes()).hexdigest();result=merge(base,sha,ROOT/'build/cazas/pack-delta.zip')
    with zipfile.ZipFile(base) as z:assert all(result[n]==z.read(n) for n in z.namelist() if n!='assets/minecraft/font/default.json' and n not in delta)
    try:merge(base,'bad',ROOT/'build/cazas/pack-delta.zip');raise AssertionError('Aceptó SHA incorrecto')
    except ValueError:pass
    return 13


def run(a):
    outputs=verify_outputs();work=Path(tempfile.mkdtemp(prefix='e4-paper-',dir=ROOT/'.local'));server=work/'paper';server.mkdir();print('Servidor aislado:',work,flush=True)
    for name in ('libraries','versions','cache'):shutil.copytree(a.base/name,server/name,copy_function=shutil.copyfile)
    shutil.copyfile(a.base/'paper.jar',server/'paper.jar');plugins=server/'plugins';plugins.mkdir()
    for name in ('mythicmobs.jar','Vault.jar','skript.jar','auraskills.jar','EssentialsX.jar','bettermodel.jar'):shutil.copyfile(a.base/'plugins'/name,plugins/name)
    for path in ('cazas/AstralCazas.jar','cazas/AstralSets.jar','cazas/AstralColecciones.jar','accesorios/AstralAccesorios.jar','runtime/AstralParty.jar'):shutil.copyfile(ROOT/'build'/path,plugins/Path(path).name)
    mm=plugins/'MythicMobs';(mm/'Mobs').mkdir(parents=True);(mm/'Skills').mkdir();shutil.copyfile(ROOT/'build/cazas/cazas.yml',mm/'Mobs/cazas.yml');shutil.copyfile(ROOT/'build/cazas/cazas-skills.yml',mm/'Skills/cazas-skills.yml')
    models=plugins/'BetterModel/models';models.mkdir(parents=True)
    (models.parent/'config.yml').write_text('pack:\n  use-obfuscation: false\nnamespace: bettermodel\npack-type: zip\nversion-check: false\nmetrics: false\n',encoding='utf8')
    for id in ['astral_rey_colmena','astral_lobo_eclipse','astral_senor_brasas','astral_coloso_vacio','astral_npc_maestra_gremio']:shutil.copyfile(ROOT/f'build/models/{id}.bbmodel',models/(id+'.bbmodel'))
    shutil.copyfile(ROOT/'.local/baston-requisito-probe/paper/plugins/placeholderapi.jar',plugins/'placeholderapi.jar')
    aura=plugins/'AuraSkills';aura.mkdir()
    for p in (a.base/'plugins/AuraSkills').glob('*.yml'):shutil.copyfile(p,aura/p.name)
    src=work/'E4Probe.java';src.write_text(PROBE,encoding='utf8');driver=work/'E4Driver.java';driver.write_text(DRIVER,encoding='utf8')
    deps=[*(server/'libraries').rglob('*.jar'),*(server/'versions').rglob('*.jar'),*plugins.glob('*.jar')]
    subprocess.run([str(a.java),'-m','jdk.compiler/com.sun.tools.javac.Main','-encoding','UTF-8','-nowarn','-classpath',os.pathsep.join(map(str,deps)),'-d',str(work),str(src),str(driver)],check=True)
    with zipfile.ZipFile(plugins/'AstralCazas.jar','a') as z:
        for p in (work/'astral').glob('E4Probe*.class'):z.write(p,p.relative_to(work).as_posix())
    with zipfile.ZipFile(plugins/'E4Probe.jar','w') as z:
        z.write(work/'fixture/E4Driver.class','fixture/E4Driver.class');z.writestr('plugin.yml',"name: E4Probe\nversion: 1\nmain: fixture.E4Driver\napi-version: '26.1.2'\ndepend: [AstralCazas, AstralAccesorios, AstralParty]\ncommands:\n  e4probe: {}\n")
    (server/'eula.txt').write_text('eula=true\n');(server/'server.properties').write_text('server-ip=127.0.0.1\nserver-port=25664\nonline-mode=false\nlevel-name=world\nlevel-type=minecraft:flat\ngenerator-settings={"layers":[{"block":"minecraft:bedrock","height":1}],"biome":"minecraft:plains"}\ngenerate-structures=false\nspawn-protection=0\nmanagement-server-enabled=false\nview-distance=2\nsimulation-distance=2\nspawn-monsters=false\n')
    (server/'spigot.yml').write_text('settings:\n  attribute:\n    maxHealth:\n      max: 1000000000000.0\n    attackDamage:\n      max: 1000000000000.0\n',encoding='utf8')
    from probar_sets_armadura_paper import BOT
    (work/'bot.cjs').write_text(BOT,encoding='utf8');total=0
    for phase,marker in [('seed','SEEDED'),('restart','RESTART'),('blocked','BLOCKED')]:
        if phase=='blocked':(plugins/'AstralCazas/data.yml').write_text('players: [unclosed',encoding='utf8')
        log=work/(phase+'.log');bots=[];handles=[]
        with log.open('w',encoding='utf8') as out:
            proc=subprocess.Popen([str(a.java),'-Xms512M','-Xmx2G','-jar','paper.jar','--nogui'],cwd=server,stdin=subprocess.PIPE,stdout=out,stderr=subprocess.STDOUT,text=True,encoding='utf8')
            def cmd(s):proc.stdin.write(s+'\n');proc.stdin.flush()
            def content():return re.sub(r'\x1b\[[0-9;]*m','',log.read_text(encoding='utf8',errors='replace'))
            def until(s,seconds=180):
                end=time.monotonic()+seconds
                while time.monotonic()<end:
                    t=content()
                    if 'E4 FAIL' in t or 'Unknown/missing dependency plugins:' in t or proc.poll() is not None:raise AssertionError(t[-14000:])
                    if s in t:return
                    time.sleep(.5)
                raise TimeoutError(s+'\n'+content()[-14000:])
            try:
                until('For help, type')
                for name in ('ByTrainx','Otro'):
                    f=(work/(name+phase+'.log')).open('w',encoding='utf8');handles.append(f)
                    bots.append(subprocess.Popen([str(a.node),str(work/'bot.cjs'),str(a.node_modules),name,'25664'],stdout=f,stderr=subprocess.STDOUT))
                until('Otro joined the game',60);until('ByTrainx joined the game',60);time.sleep(3)
                cmd('e4probe '+phase);until('E4 '+marker,60)
                if phase=='seed':
                    cmd('e4probe wait shield');until('E4 WAIT shield',60);cmd('e4probe delayed');until('E4 DELAYED',60)
                    cmd('e4probe wait clones');until('E4 WAIT clones',60);cmd('e4probe clones');until('E4 CLONES',60)
                t=content()
                assert not re.search('Could not pass event.*AstralCazas|Error occurred while enabling AstralCazas|Task .*AstralCazas.*generated an exception',t)
                total+=len(re.findall(r'\[E4Probe\] PASS ',t));print(phase,'aprobada',flush=True)
            finally:
                for b in bots:
                    if b.poll() is None:b.terminate()
                if proc.poll() is None:cmd('stop');proc.wait(timeout=60)
                for b in bots:b.wait(timeout=10)
                for f in handles:f.close()
        if phase=='blocked':assert (plugins/'AstralCazas/data.yml').read_text(encoding='utf8')=='players: [unclosed'
    report=dict(runtime_checks=total,output_checks=outputs,failures=0,sha256=hashlib.sha256((ROOT/'build/cazas/AstralCazas.jar').read_bytes()).hexdigest());(ROOT/'build/cazas/pruebas.json').write_text(json.dumps(report,indent=2)+'\n');print(f'E4 RESULT runtime={total} outputs={outputs} failures=0',flush=True)


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    for name in ('java','base','node','node-modules'):ap.add_argument('--'+name,type=Path,required=True)
    a=ap.parse_args()
    for k,v in vars(a).items():setattr(a,k,v.resolve())
    run(a)
