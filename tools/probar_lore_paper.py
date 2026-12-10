"""E10: Paper aislado, dos clientes, E7 real, persistencia y bloqueo ante datos corruptos."""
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
import org.bukkit.event.*;
import org.bukkit.event.player.*;
import org.bukkit.event.inventory.*;
import org.bukkit.event.block.*;
import org.bukkit.inventory.*;
import org.bukkit.plugin.java.JavaPlugin;
public final class E10Probe implements CommandExecutor {
 final JavaPlugin host;final AstralLore m;int checks;
 public E10Probe(JavaPlugin h){host=h;m=(AstralLore)Bukkit.getPluginManager().getPlugin("AstralLore");}
 void check(boolean ok,String label){if(!ok)throw new AssertionError(label);checks++;host.getLogger().info("PASS "+label);}
 void use(Player p,String c){m.onCommand(p,m.getCommand("lore"),"lore",c.split(" "));}
 void cmd(String s){m.onCommand(Bukkit.getConsoleSender(),m.getCommand("lore"),"lore",s.split(" "));}
 void click(Player p,int slot,ClickType type){var e=new InventoryClickEvent(p.getOpenInventory(),InventoryType.SlotType.CONTAINER,slot,type,InventoryAction.PICKUP_ALL);Bukkit.getPluginManager().callEvent(e);check(e.isCancelled(),"GUI cancela "+type+" "+slot);}
 int accessories(Player p)throws Exception{var a=Bukkit.getPluginManager().getPlugin("AstralAccesorios");int n=0;for(ItemStack i:p.getInventory().getContents())if(i!=null&&a.getClass().getMethod("identify",ItemStack.class).invoke(a,i)!=null)n+=i.getAmount();return n;}
 void touch(Player p,Location l){m.clicks.clear();var e=new PlayerInteractEvent(p,Action.RIGHT_CLICK_BLOCK,null,l.getBlock(),org.bukkit.block.BlockFace.UP,EquipmentSlot.HAND);Bukkit.getPluginManager().callEvent(e);check(e.isCancelled(),"marcador cancela interacción vanilla");}
 public boolean onCommand(CommandSender s,Command c,String label,String[] args){try{
  Player p=Bukkit.getPlayerExact("ByTrainx"),o=Bukkit.getPlayerExact("Otro");check(p!=null&&o!=null,"dos clientes reales");p.setOp(true);o.setOp(true);
  if(args[0].equals("blocked")){check(!m.healthy&&!m.enabled(p),"datos corruptos bloquean sin borrar");check(!m.collect(p,1),"datos corruptos no mutan progreso");result("BLOCKED");return true;}
  if(args[0].equals("restart")){
   check(m.healthy&&!m.publico&&m.enabled(p)&&!m.enabled(o),"privacidad persiste");check(m.pages(p).size()==40&&m.pages(o).size()==1,"páginas por UUID persisten");
   check(m.found(p).size()==6&&m.found(o).size()==1,"Atlas por UUID persiste");check(m.quest(p)==6&&m.state.getString(m.path(p)+"ending").equals("compartir"),"historia y decisión persisten");
   check(m.solved(p,"observatorio")&&!m.solved(o,"observatorio"),"acertijos individuales persisten");int n=accessories(p);use(p,"premios");check(accessories(p)==n,"E7 no duplica premios tras reinicio");check(m.bosses.isEmpty(),"ningún duelo sobrevive al reinicio");
   m.open(p,0);check(p.getOpenInventory().getTopInventory().getSize()==54,"menú abre tras reinicio");p.closeInventory();result("RESTART");return true;
  }
  p.getInventory().clear();o.getInventory().clear();p.setGameMode(GameMode.CREATIVE);o.setGameMode(GameMode.CREATIVE);
  Location base=new Location(p.getWorld(),100,70,100);p.teleport(base);o.teleport(base.clone().add(2,0,0));p.setInvulnerable(true);o.setInvulnerable(true);
  check(m.enabled(p)&&!m.enabled(o),"piloto excluye otro OP");check(p.hasPermission("astral.lore.ver")&&!o.hasPermission("astral.lore.ver"),"permisos de accesos privados");
  check(!m.collect(o,1)&&m.pages(o).isEmpty(),"colección privada bloqueada");check(!m.collect(p,0)&&!m.collect(p,41),"límites 1..40");
  use(p,"elegir proteger");check(m.quest(p)==1&&m.state.getString(m.path(p)+"choice").equals("proteger"),"primera misión y elección");use(p,"comprobar");check(m.quest(p)==1,"sin páginas no avanza");
  for(int i=1;i<=3;i++)check(m.collect(p,i),"recoge página "+i);check(!m.collect(p,1)&&m.pageCount(p)==3,"página repetida no duplica");
  use(p,"comprobar");check(m.quest(p)==2,"segunda misión después de tres páginas");use(p,"comprobar");check(m.quest(p)==2,"sin ruina no avanza");
  Location mark=base.clone().add(3,0,0);mark.getBlock().setType(Material.LECTERN);m.position("markers.4",mark);touch(p,mark);check(m.pages(p).contains(4)&&mark.getBlock().getType()==Material.LECTERN,"clic suma sin consumir atril");
  touch(o,mark);check(m.pages(o).isEmpty(),"marcador público no filtra progreso privado");var breaking=new BlockBreakEvent(mark.getBlock(),p);Bukkit.getPluginManager().callEvent(breaking);check(breaking.isCancelled(),"marcador protegido al romper");
  m.open(p,0);var inv=p.getOpenInventory().getTopInventory();check(inv.getSize()==54&&inv.getItem(14)!=null&&inv.getItem(32)!=null&&inv.getItem(0)==null,"panel usa slots reales de Antigravity");
  click(p,14,ClickType.NUMBER_KEY);click(p,14,ClickType.SHIFT_LEFT);click(p,14,ClickType.DOUBLE_CLICK);check(p.getInventory().isEmpty(),"GUI no extrae iconos");
  var drag=new InventoryDragEvent(p.getOpenInventory(),new ItemStack(Material.PAPER),new ItemStack(Material.PAPER),false,Map.of(14,new ItemStack(Material.PAPER)));Bukkit.getPluginManager().callEvent(drag);check(drag.isCancelled(),"arrastre bloqueado");click(p,46,ClickType.LEFT);check(((AstralLore.View)p.getOpenInventory().getTopInventory().getHolder()).page==1,"navega hoja siguiente");p.closeInventory();
  int placement=0;for(String ruin:m.getConfig().getConfigurationSection("ruins").getKeys(false)){String root="placements."+ruin;Location loc=base.clone().add((placement++)*30,0,0);m.getConfig().set(root+".world",loc.getWorld().getName());m.getConfig().set(root+".x",loc.getBlockX());m.getConfig().set(root+".y",loc.getBlockY());m.getConfig().set(root+".z",loc.getBlockZ());}
  int prior=accessories(p);m.puzzle(p,"observatorio","cofre");check(accessories(p)==prior,"cofre sellado no paga");
  m.puzzle(p,"observatorio","pedestal_1");check(!m.solved(p,"observatorio"),"pedestal parcial no abre");m.puzzle(p,"observatorio","pedestal_1");
  for(String part:List.of("pedestal_2","pedestal_3")){m.puzzle(p,"observatorio",part);m.puzzle(p,"observatorio",part);}check(m.solved(p,"observatorio"),"observatorio alinea tres pedestales");
  use(p,"comprobar");check(m.quest(p)==3,"tercera misión exige sello abierto");
  var smith=p.getWorld().spawn(base.clone().add(0,0,3),Villager.class);smith.setAI(false);m.getConfig().set("npcs.herrero",smith.getUniqueId().toString());
  Bukkit.getPluginManager().callEvent(new PlayerInteractEntityEvent(p,smith,EquipmentSlot.OFF_HAND));check(m.quest(p)==3,"segunda mano no duplica NPC");
  Bukkit.getPluginManager().callEvent(new PlayerInteractEntityEvent(p,smith,EquipmentSlot.HAND));check(m.quest(p)==4,"hablar con Herrero registrado avanza");smith.remove();
  m.puzzle(p,"cripta","tablilla_2");check(m.state.getInt(m.path(p)+"puzzles.cripta.order")==0,"orden incorrecto reinicia cripta");
  for(String k:List.of("tablilla_1","tablilla_2","tablilla_3"))m.puzzle(p,"cripta",k);check(m.solved(p,"cripta"),"cripta secuencia completa");
  for(String k:List.of("canal_1","canal_2","canal_3"))m.puzzle(p,"pozo_mareas",k);check(m.solved(p,"pozo_mareas"),"tres compuertas abiertas");
  for(String k:List.of("brasa_1","brasa_2","brasa_3"))m.puzzle(p,"santuario_brasas",k);check(m.solved(p,"santuario_brasas"),"tres brasas encendidas");
  m.puzzle(p,"jardin_eco","campana_4");m.index();
  var wg=com.sk89q.worldguard.WorldGuard.getInstance().getPlatform().getRegionContainer().get(com.sk89q.worldedit.bukkit.BukkitAdapter.adapt(p.getWorld()));
  var origin=m.location("placements.jardin_eco");
  var region=new com.sk89q.worldguard.protection.regions.ProtectedCuboidRegion("ruina_jardin_eco",com.sk89q.worldedit.math.BlockVector3.at(origin.getBlockX()-2,66,origin.getBlockZ()-1),com.sk89q.worldedit.math.BlockVector3.at(origin.getBlockX()+16,100,origin.getBlockZ()+17));
  region.setFlag(com.sk89q.worldguard.protection.flags.Flags.BLOCK_BREAK,com.sk89q.worldguard.protection.flags.StateFlag.State.DENY);
  region.setFlag(com.sk89q.worldguard.protection.flags.Flags.BLOCK_PLACE,com.sk89q.worldguard.protection.flags.StateFlag.State.DENY);
  region.setFlag(com.sk89q.worldguard.protection.flags.Flags.USE,com.sk89q.worldguard.protection.flags.StateFlag.State.ALLOW);wg.addRegion(region);p.setOp(false);
  for(int i=1;i<=4;i++){
   var xyz=m.getConfig().getIntegerList("ruins.jardin_eco.parts.campana_"+i+".pos");
   var loc=m.location("placements.jardin_eco").add(xyz.get(0),xyz.get(1),xyz.get(2));loc.getBlock().setType(Material.BELL);
   touch(p,loc);
  }check(m.solved(p,"jardin_eco"),"melodía de cuatro campanas");
  m.puzzle(p,"umbral_vacio","cristal_1");for(int i=0;i<4;i++)m.puzzle(p,"umbral_vacio","cristal_2");for(int i=0;i<3;i++)m.puzzle(p,"umbral_vacio","cristal_3");check(m.solved(p,"umbral_vacio"),"cristales este norte oeste");
  check(m.found(p).size()==6,"Atlas completo Cartógrafo Astral");
  check(!m.displays.views.getOrDefault(p.getUniqueId(),Map.of()).isEmpty(),"E15 displays de ruinas creados");
  for(var display:m.displays.views.get(p.getUniqueId()).values()){check(!display.isVisibleByDefault()&&!o.canSee(display)&&p.canSee(display),"E15 display individual");check(display.getItemStack().getItemMeta().getItemModel().getKey().startsWith("items_expansion/acertijo_"),"E15 modelo de acertijo");}
  m.open(p,0);var icons=p.getOpenInventory().getTopInventory();check(icons.getItem(6).getItemMeta().getItemModel().getKey().equals("items_expansion/menu/lore_atlas")&&icons.getItem(53).getItemMeta().getItemModel().getKey().equals("items_expansion/menu/lore_cerrar"),"E15 navegación final");p.closeInventory();for(int i=5;i<=40;i++)m.collect(p,i);check(m.pageCount(p)==40,"40 páginas completas");
  use(p,"premios");check(accessories(p)==4,"cuatro premios reales E7");prior=accessories(p);use(p,"premios");check(accessories(p)==prior,"E7 premios idempotentes");
  var acc=Bukkit.getPluginManager().getPlugin("AstralAccesorios");boolean legend=false;for(ItemStack i:p.getInventory().getContents())if(i!=null&&"cronista_3".equals(acc.getClass().getMethod("identify",ItemStack.class).invoke(acc,i)))legend=true;check(legend,"página 40 entrega accesorio legendario E7");
  for(String id:m.getConfig().getConfigurationSection("ruins").getKeys(false))m.puzzle(p,id,"cofre");check(accessories(p)==10,"seis cofres individuales por API E7");m.puzzle(p,"observatorio","cofre");check(accessories(p)==10,"cofre no repite premio");
  cmd("publico si");check(m.enabled(o)&&o.hasPermission("astral.lore.ver"),"interruptor abre E10");m.collect(o,1);m.puzzle(o,"observatorio","pedestal_1");check(!m.solved(o,"observatorio")&&m.pages(o).size()==1,"segundo jugador independiente");m.open(o,0);cmd("publico no");check(!m.enabled(o)&&!(o.getOpenInventory().getTopInventory().getHolder() instanceof AstralLore.View),"cerrar piloto expulsa GUI ajena");
  m.position("arena",base.clone().add(500,0,0));m.duel(p);check(m.bosses.isEmpty(),"creativo no inicia duelo");p.setGameMode(GameMode.SURVIVAL);
  var board=Bukkit.getScoreboardManager().getMainScoreboard();for(String id:List.of("astral.wt","astral.renac"))if(board.getObjective(id)==null)board.registerNewObjective(id,org.bukkit.scoreboard.Criteria.DUMMY,net.kyori.adventure.text.Component.text(id));board.getObjective("astral.wt").getScore(p.getName()).setScore(1);board.getObjective("astral.renac").getScore(p.getName()).setScore(2);
  m.duel(p);check(m.bosses.size()==1,"duelo crea eco");Zombie boss=(Zombie)Bukkit.getEntity(m.bosses.get(p.getUniqueId()));boss.setAI(false);
  p.teleport(base.clone().add(3,0,0));m.moved(new PlayerMoveEvent(p,base,p.getLocation()));check(boss.isValid()&&m.bosses.size()==1,"Eco sigue vivo al caminar en world lejos de arena vieja");
  check(!boss.getRemoveWhenFarAway(),"Eco no depende de despawn natural");check(boss.isSilent(),"Eco silencioso");check(kr.toxicity.model.api.BetterModel.registry(boss.getUniqueId()).map(r->!r.trackers().isEmpty()).orElse(false),"Eco tiene tracker asociado");check(io.lumine.mythic.bukkit.MythicBukkit.inst().getAPIHelper().castSkill(boss,"e10_eco_memoria"),"skill eco_astral ejecutable");check(kr.toxicity.model.api.BetterModel.model("astral_eco_primer_guardian").isPresent(),"Eco BetterModel registrado");check(boss.getMaxHealth()==1500,"vida canónica T1 y renacimiento x3");m.duel(p);check(m.bosses.size()==1,"no duplica duelo activo");
  var source=org.bukkit.damage.DamageSource.builder(org.bukkit.damage.DamageType.PLAYER_ATTACK).withCausingEntity(o).withDirectEntity(o).build();var hit=new org.bukkit.event.entity.EntityDamageByEntityEvent(o,boss,org.bukkit.event.entity.EntityDamageEvent.DamageCause.ENTITY_ATTACK,source,1);Bukkit.getPluginManager().callEvent(hit);check(hit.isCancelled(),"tercero no roba jefe");
  boss.setKiller(p);boss.setHealth(0);check(m.quest(p)==5&&m.bosses.isEmpty(),"victoria exclusiva abre última misión");use(p,"final compartir");check(m.quest(p)==5,"final exige Cronista cercano");
  var npc=p.getWorld().spawn(base.clone().add(1,0,1),Villager.class);npc.setAI(false);m.getConfig().set("npcs.cronista",npc.getUniqueId().toString());m.saveConfig();use(p,"final compartir");check(m.quest(p)==6&&"compartir".equals(m.state.getString(m.path(p)+"ending")),"quinta misión cierra con elección");
  m.state.set(m.path(p)+"quest",4);m.duel(p);check(!m.bosses.isEmpty(),"segundo ensayo de retirada");check(!o.canSee(Bukkit.getEntity(m.bosses.get(p.getUniqueId()))),"eco oculto a otra cuenta");p.teleport(base.clone().add(60,0,0));m.moved(new PlayerMoveEvent(p,base,p.getLocation()));check(m.bosses.isEmpty(),"alejarse limpia eco");m.state.set(m.path(p)+"quest",6);p.teleport(base);
  m.getConfig().set("copies.world",List.of("world_nether"));m.index();Location duplicate=new Location(Bukkit.getWorld("world_nether"),mark.getX(),mark.getY(),mark.getZ());check(m.points.containsKey(m.key(duplicate)),"índice replica página en mundo alias cargado");
  m.save();p.saveData();o.saveData();result("SEEDED");
 }catch(Throwable e){host.getLogger().severe("E10 FAIL "+e);e.printStackTrace();}return true;}
 void result(String marker){host.getLogger().info("E10 "+marker+" checks="+checks+" failures=0");}
}'''

DRIVER='''package fixture;
public final class E10Driver extends org.bukkit.plugin.java.JavaPlugin {
 public void onEnable(){try{var p=org.bukkit.Bukkit.getPluginManager().getPlugin("AstralLore");
 var c=Class.forName("astral.E10Probe",true,p.getClass().getClassLoader());
 getCommand("e10probe").setExecutor((org.bukkit.command.CommandExecutor)c.getConstructor(org.bukkit.plugin.java.JavaPlugin.class).newInstance(this));
 }catch(Exception e){throw new RuntimeException(e);}}
}'''


def verify_outputs():
    from lore_exploracion import config,menu_access,existing_art
    from preparar_lore_final import merge
    cfg=config();assert not cfg['publico'] and len(cfg['pages'])==40 and len(cfg['ruins'])==6
    assert not cfg['markers'] and not cfg['placements']
    assert len({p['titulo'] for p in cfg['pages'].values()})==40
    assert all(35<len(p['texto'])<450 and p['pista'] for p in cfg['pages'].values())
    for name in ('principal','guia_astral','misiones'):
        body=(ROOT/f'build/lore/{name}.yml').read_text(encoding='utf8');assert menu_access(body)==body
        data=yaml.safe_load(body);item=data['items']['e10_lore'];assert item['view_requirement']['requirements']['e10']['permission']=='astral.lore.ver'
        assert all(item['slot']!=v.get('slot') and item['slot'] not in v.get('slots',[]) for k,v in data['items'].items() if k!='e10_lore')
    delta=existing_art();assert len([n for n in delta if n.endswith('.png')])>=13
    assert all('assets/astral/items/items_expansion/menu/'+id+'.json' in delta for id in ('lore_atlas','lore_anterior','lore_siguiente','lore_hito','lore_cerrar'))
    assert all('assets/astral/items/items_expansion/'+id+'.json' in delta for id in ('acertijo_pedestal','acertijo_cristal','acertijo_brasa','acertijo_campana','acertijo_compuerta'))
    base=ROOT/'build/AstralRPG-Textures.zip';sha=hashlib.sha1(base.read_bytes()).hexdigest()
    result=merge(base,sha,ROOT/'build/lore/pack-delta.zip')
    with zipfile.ZipFile(base) as z:assert all(result[n]==z.read(n) for n in z.namelist() if n!='assets/minecraft/font/default.json')
    try:merge(base,'bad',ROOT/'build/lore/pack-delta.zip');raise AssertionError('Aceptó SHA incorrecto')
    except ValueError:pass
    return 15


def run(a):
    outputs=verify_outputs();work=Path(tempfile.mkdtemp(prefix='e10-paper-',dir=ROOT/'.local'));server=work/'paper';server.mkdir();print('Servidor aislado:',work,flush=True)
    for name in ('libraries','versions','cache'):shutil.copytree(a.base/name,server/name,copy_function=shutil.copyfile)
    shutil.copyfile(a.base/'paper.jar',server/'paper.jar');plugins=server/'plugins';plugins.mkdir()
    for name in ('mythicmobs.jar','Vault.jar','skript.jar','auraskills.jar','EssentialsX.jar','bettermodel.jar'):shutil.copyfile(a.base/'plugins'/name,plugins/name)
    for path in ('lore/AstralLore.jar','accesorios/AstralAccesorios.jar','colecciones/AstralColecciones.jar'):shutil.copyfile(ROOT/'build'/path,plugins/Path(path).name)
    for name in ('worldguard.jar','worldedit.jar'):shutil.copyfile(ROOT/'.local/tanda4a-paper/plugins'/name,plugins/name)
    skills=plugins/'MythicMobs/Skills';skills.mkdir(parents=True)
    shutil.copyfile(ROOT/'build/lore/lore-skills.yml',skills/'lore-skills.yml')
    models=plugins/'BetterModel/models';models.mkdir(parents=True)
    shutil.copyfile(ROOT/'build/models/astral_eco_primer_guardian.bbmodel',models/'astral_eco_primer_guardian.bbmodel')
    (models.parent/'config.yml').write_text('pack:\n  use-obfuscation: false\nnamespace: bettermodel\npack-type: zip\nversion-check: false\nmetrics: false\n',encoding='utf8')
    aura=plugins/'AuraSkills';aura.mkdir()
    for p in (a.base/'plugins/AuraSkills').glob('*.yml'):shutil.copyfile(p,aura/p.name)
    src=work/'E10Probe.java';src.write_text(PROBE,encoding='utf8');driver=work/'E10Driver.java';driver.write_text(DRIVER,encoding='utf8')
    deps=[*(server/'libraries').rglob('*.jar'),*(server/'versions').rglob('*.jar'),*plugins.glob('*.jar')]
    subprocess.run([str(a.java),'-m','jdk.compiler/com.sun.tools.javac.Main','-encoding','UTF-8','-nowarn','-classpath',os.pathsep.join(map(str,deps)),'-d',str(work),str(src),str(driver)],check=True)
    with zipfile.ZipFile(plugins/'AstralLore.jar','a') as z:
        for p in (work/'astral').glob('E10Probe*.class'):z.write(p,p.relative_to(work).as_posix())
    with zipfile.ZipFile(plugins/'E10Probe.jar','w') as z:
        z.write(work/'fixture/E10Driver.class','fixture/E10Driver.class');z.writestr('plugin.yml',"name: E10Probe\nversion: 1\nmain: fixture.E10Driver\napi-version: '26.1.2'\ndepend: [AstralLore, AstralAccesorios]\ncommands:\n  e10probe: {}\n")
    (server/'eula.txt').write_text('eula=true\n');(server/'server.properties').write_text('server-ip=127.0.0.1\nserver-port=25660\nonline-mode=false\nlevel-name=world\nlevel-type=minecraft:flat\ngenerator-settings={"layers":[{"block":"minecraft:bedrock","height":1}],"biome":"minecraft:plains"}\ngenerate-structures=false\nspawn-protection=0\nmanagement-server-enabled=false\nview-distance=2\nsimulation-distance=2\nspawn-monsters=false\n')
    (server/'spigot.yml').write_text('settings:\n  attribute:\n    maxHealth:\n      max: 1000000000000.0\n    attackDamage:\n      max: 1000000000000.0\n',encoding='utf8')
    from probar_sets_armadura_paper import BOT
    (work/'bot.cjs').write_text(BOT,encoding='utf8');total=0
    for phase,marker in [('seed','SEEDED'),('restart','RESTART'),('blocked','BLOCKED')]:
        if phase=='blocked':(plugins/'AstralLore/data.yml').write_text('players: [unclosed',encoding='utf8')
        log=work/(phase+'.log');bots=[];handles=[]
        with log.open('w',encoding='utf8') as out:
            proc=subprocess.Popen([str(a.java),'-Xms512M','-Xmx2G','-jar','paper.jar','--nogui'],cwd=server,stdin=subprocess.PIPE,stdout=out,stderr=subprocess.STDOUT,text=True,encoding='utf8')
            def cmd(s):proc.stdin.write(s+'\n');proc.stdin.flush()
            def content():return re.sub(r'\x1b\[[0-9;]*m','',log.read_text(encoding='utf8',errors='replace'))
            def until(s,seconds=180):
                end=time.monotonic()+seconds
                while time.monotonic()<end:
                    t=content()
                    if 'E10 FAIL' in t or proc.poll() is not None:raise AssertionError(t[-14000:])
                    if s in t:return
                    time.sleep(.5)
                raise TimeoutError(s+'\n'+content()[-14000:])
            try:
                until('For help, type')
                for name in ('ByTrainx','Otro'):
                    f=(work/(name+phase+'.log')).open('w',encoding='utf8');handles.append(f)
                    bots.append(subprocess.Popen([str(a.node),str(work/'bot.cjs'),str(a.node_modules),name,'25660'],stdout=f,stderr=subprocess.STDOUT))
                until('Otro joined the game',60);until('ByTrainx joined the game',60);time.sleep(3)
                cmd('e10probe '+phase);until('E10 '+marker,60);t=content()
                assert not re.search('Could not pass event.*AstralLore|Error occurred while enabling AstralLore|Task .*AstralLore.*generated an exception',t)
                total+=len(re.findall(r'\[E10Probe\] PASS ',t));print(phase,'aprobada',flush=True)
            finally:
                for b in bots:
                    if b.poll() is None:b.terminate()
                if proc.poll() is None:cmd('stop');proc.wait(timeout=60)
                for b in bots:b.wait(timeout=10)
                for f in handles:f.close()
        if phase=='blocked':assert (plugins/'AstralLore/data.yml').read_text(encoding='utf8')=='players: [unclosed'
    report=dict(runtime_checks=total,output_checks=outputs,failures=0,
                sha256=hashlib.sha256((ROOT/'build/lore/AstralLore.jar').read_bytes()).hexdigest())
    (ROOT/'build/lore/pruebas.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf8')
    print(f'E10 RESULT runtime={total} outputs={outputs} failures=0',flush=True)


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    for name in ('java','base','node','node-modules'):ap.add_argument('--'+name,type=Path,required=True)
    a=ap.parse_args()
    for k,v in vars(a).items():setattr(a,k,v.resolve())
    run(a)
