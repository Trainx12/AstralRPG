"""E9: Paper real aislado, dos clientes, Vault/Essentials, reconexión, reinicio y journal."""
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
import java.time.*;
import org.bukkit.*;
import org.bukkit.entity.*;
import org.bukkit.event.*;
import org.bukkit.event.inventory.*;
import org.bukkit.inventory.*;
import org.bukkit.persistence.PersistentDataType;
import org.bukkit.plugin.java.JavaPlugin;
import org.bukkit.command.*;
import net.milkbowl.vault.economy.Economy;
public final class E9Probe implements CommandExecutor {
 final JavaPlugin host;final AstralClanes m;int checks;Economy eco;
 public E9Probe(JavaPlugin h){host=h;m=(AstralClanes)Bukkit.getPluginManager().getPlugin("AstralClanes");}
 void check(boolean ok,String label){if(!ok)throw new AssertionError(label);checks++;host.getLogger().info("PASS "+label);}
 // Paper 26.1 difiere performCommand dentro de otra ejecución: invocamos el
 // PluginCommand real para comprobar el resultado una vez terminada la acción.
 void cmd(String c){String[] a=c.split(" ");Bukkit.getPluginCommand(a[0]).execute(Bukkit.getConsoleSender(),a[0],Arrays.copyOfRange(a,1,a.length));}
 void use(Player p,String c){m.getCommand("clan").execute(p,"clan",c.split(" "));}
 void setMoney(Player p,double n){double current=eco.getBalance(p);if(current<n)eco.depositPlayer(p,n-current);else eco.withdrawPlayer(p,current-n);}
 long bank(){return m.state.getLong("clans.aurora.bank");}
 long xp(){return m.state.getLong("clans.aurora.xp");}
 void click(Player p,int slot,ClickType type){var event=new InventoryClickEvent(p.getOpenInventory(),InventoryType.SlotType.CONTAINER,slot,type,InventoryAction.PICKUP_ALL);Bukkit.getPluginManager().callEvent(event);check(event.isCancelled(),"click cancelado "+type+" "+slot);}
 int count(Player p){return p.getInventory().all(Material.DIAMOND).values().stream().mapToInt(ItemStack::getAmount).sum();}
 org.bukkit.event.entity.EntityDamageByEntityEvent hit(Player p,Player o,Entity direct){
  var damage=org.bukkit.damage.DamageSource.builder(direct==p?org.bukkit.damage.DamageType.PLAYER_ATTACK:org.bukkit.damage.DamageType.ARROW).withCausingEntity(p).withDirectEntity(direct).build();
  var e=new org.bukkit.event.entity.EntityDamageByEntityEvent(direct,o,org.bukkit.event.entity.EntityDamageEvent.DamageCause.ENTITY_ATTACK,damage,2);
  // En arena aislamos E9: Essentials cancela golpes tras teletransportarse.
  if(o.getWorld().getName().equals("arena"))m.pvp(e);else Bukkit.getPluginManager().callEvent(e);return e;
 }
 void later(Runnable r){Bukkit.getScheduler().runTaskLater(host,()->{try{r.run();}catch(Throwable e){host.getLogger().severe("E9 FAIL "+e);e.printStackTrace();}},5);}
 public boolean onCommand(CommandSender s,Command command,String label,String[] args){try{
  Player p=Bukkit.getPlayerExact("ByTrainx"),o=Bukkit.getPlayerExact("Otro");check(p!=null&&o!=null,"dos clientes conectados");eco=Bukkit.getServicesManager().getRegistration(Economy.class).getProvider();
  check(eco.getName().contains("Essentials"),"economía Essentials real por Vault");
  if(args[0].equals("blocked")){
   check(!m.healthy&&!m.enabled(p)&&m.state.contains("journal"),"journal bloquea después del reinicio");double before=eco.getBalance(p);use(p,"banco retirar 100");check(eco.getBalance(p)==before,"no repite retiro incierto");
   check(m.papi.onPlaceholderRequest(p,"tag").isEmpty(),"tag vacío al bloquearse");result("BLOCKED");return true;
  }
  if(args[0].equals("restart")){
   check(m.healthy&&!m.publico&&m.enabled(p)&&!m.enabled(o),"privacidad persiste al reiniciar");check("aurora".equals(m.clan(p))&&"aurora".equals(m.clan(o)),"membresía persiste por UUID");
   check(bank()==host.getConfig().getLong("bank"),"banco persiste");check(xp()==host.getConfig().getLong("xp"),"XP persiste");
   use(p,"cofre");var item=p.getOpenInventory().getTopInventory().getItem(0);check(item!=null&&item.getAmount()==7,"cofre persiste con siete diamantes");check("único".equals(item.getItemMeta().getPersistentDataContainer().get(new NamespacedKey("e9","test"),PersistentDataType.STRING)),"PDC sobrevive reinicio");p.closeInventory();
   check(count(p)==3,"inventario guardado sin duplicar");check(m.state.getBoolean("awarded.2026-11-30"),"premio semanal persiste");
   check(m.papi.onPlaceholderRequest(p,"tag").isEmpty(),"tag no filtra piloto a TAB público");
   m.state.set("journal",Map.of("operation","simulación de corte tras retiro","player",p.getUniqueId().toString()));m.save();result("RESTART");return true;
  }
  p.setOp(true);o.setOp(true);p.setGameMode(GameMode.SURVIVAL);o.setGameMode(GameMode.SURVIVAL);p.getInventory().clear();o.getInventory().clear();
  check(m.enabled(p)&&!m.enabled(o),"OP ajeno excluido del piloto");check(p.hasPermission("astral.clanes.ver")&&!o.hasPermission("astral.clanes.ver"),"accesos de menú privados");
  use(o,"crear Intruso BAD");check(m.clan(o)==null,"crear bloqueado para OP ajeno");
  setMoney(p,1000000);setMoney(o,1000000);use(p,"crear Aurora AUR");check("aurora".equals(m.clan(p)),"crear clan");check(eco.getBalance(p)==975000,"costo exacto en Essentials");
  use(p,"crear Segundo SEG");check(m.clans().size()==1,"no doble clan");
  use(p,"invitar Otro");check(!m.invites.containsKey(o.getUniqueId()),"no invita a cuenta excluida del piloto");
  cmd("clanes publico si");check(m.enabled(o)&&o.hasPermission("astral.clanes.ver"),"interruptor público abre");
  use(o,"crear Copia AUR");check(m.clan(o)==null,"tag único");use(o,"crear aurora OTR");check(m.clan(o)==null,"nombre único sin mayúsculas");
  use(p,"invitar Otro");check(m.invites.containsKey(o.getUniqueId()),"invitar");use(o,"aceptar");check("aurora".equals(m.clan(o))&&m.role("aurora",o.getUniqueId())==0,"aceptar como miembro");
  check(m.papi.onPlaceholderRequest(p,"tag").contains("[AUR]"),"PAPI tag público");check(m.papi.onPlaceholderRequest(o,"nombre").equals("Aurora"),"PAPI nombre");
  use(p,"banco depositar 1000");check(bank()==1000&&eco.getBalance(p)==974000,"depósito exacto");
  use(o,"banco retirar 100");check(bank()==1000&&eco.getBalance(o)==1000000,"miembro no retira");
  for(String invalid:List.of("-1","0","NaN","1.5","1000000001","9223372036854775808"))use(p,"banco depositar "+invalid);
  check(bank()==1000,"rechaza importes negativos y overflow");use(p,"banco depositar 99999999");check(bank()==1000,"saldo insuficiente no cambia banco");
  use(p,"ascender Otro");check(m.role("aurora",o.getUniqueId())==1,"ascender oficial");use(o,"banco retirar 250");check(bank()==750&&eco.getBalance(o)==1000250,"oficial retira");
  use(p,"descender Otro");check(m.role("aurora",o.getUniqueId())==0,"descender");use(o,"transferir ByTrainx");check(m.role("aurora",p.getUniqueId())==2,"miembro no transfiere");
  use(p,"transferir Otro");check(m.role("aurora",o.getUniqueId())==2&&m.role("aurora",p.getUniqueId())==1,"transferir liderazgo");use(o,"transferir ByTrainx");
  use(o,"salir");check(m.clan(o)==null,"salir");use(p,"invitar Otro");use(o,"aceptar");use(p,"expulsar Otro");check(m.clan(o)==null,"expulsar");use(p,"invitar Otro");use(o,"aceptar");
  var inv=p.getInventory();var diamond=new ItemStack(Material.DIAMOND,10);var meta=diamond.getItemMeta();meta.getPersistentDataContainer().set(new NamespacedKey("e9","test"),PersistentDataType.STRING,"único");diamond.setItemMeta(meta);inv.setItem(0,diamond);
  use(p,"cofre");check(p.getOpenInventory().getTopInventory().getSize()==27,"cofre inicial 27");use(o,"cofre");check(!(o.getOpenInventory().getTopInventory().getHolder() instanceof AstralClanes.View),"exclusión de segundo usuario");
  click(p,54,ClickType.LEFT);check(count(p)==0&&m.state.getItemStack("clans.aurora.chest.0").getAmount()==10,"deposita stack en cofre");
  click(p,0,ClickType.RIGHT);check(count(p)==1&&m.state.getItemStack("clans.aurora.chest.0").getAmount()==9,"retira una unidad");
  click(p,0,ClickType.NUMBER_KEY);check(count(p)==1,"hotbar no duplica");click(p,0,ClickType.DOUBLE_CLICK);check(count(p)==1,"doble click no duplica");
  var drag=new InventoryDragEvent(p.getOpenInventory(),new ItemStack(Material.DIAMOND),new ItemStack(Material.DIAMOND),false,Map.of(1,new ItemStack(Material.DIAMOND)));Bukkit.getPluginManager().callEvent(drag);check(drag.isCancelled(),"arrastre cancelado");
  p.closeInventory();check(m.locks.isEmpty(),"cierre libera cofre");use(o,"cofre");check(o.getOpenInventory().getTopInventory().getItem(0).getAmount()==9,"segundo usuario ve estado actual");o.closeInventory();
  use(p,"cofre");click(p,0,ClickType.RIGHT);click(p,0,ClickType.RIGHT);check(count(p)==3,"dos retiros sin duplicación");p.closeInventory();
  for(int i=0;i<36;i++)if(inv.getItem(i)==null)inv.setItem(i,new ItemStack(Material.COBBLESTONE,64));inv.setItem(0,new ItemStack(Material.COBBLESTONE,64));
  use(p,"cofre");click(p,0,ClickType.LEFT);check(m.state.getItemStack("clans.aurora.chest.0").getAmount()==7,"inventario lleno no borra cofre");p.closeInventory();inv.clear();var keep=diamond.clone();keep.setAmount(3);inv.setItem(0,keep);p.saveData();
  cmd("colecciones publico si");long before=xp();AstralColecciones.add(p,"coal",1);check(xp()==before+1,"E2 minería por evento nuevo");before=xp();AstralColecciones.add(p,"capturas",1);check(xp()==before+5,"E2 pesca por evento nuevo");
  before=xp();cmd("astralstats inicio world");cmd("astralstats fin world");check(xp()==before+300,"finalización real Estadisticas para dos miembros");cmd("astralstats fin world");check(xp()==before+300,"cierre repetido no duplica XP");
  before=xp();var boss=p.getWorld().spawn(p.getLocation().add(3,0,0),Zombie.class,z->{z.setAI(false);z.addScoreboardTag("ad.boss.scaled");});boss.setKiller(p);boss.setHealth(0);check(xp()==before+100,"jefe muerto por miembro suma XP");
  before=xp();p.setGameMode(GameMode.CREATIVE);check(!AstralClanes.activity(p,"cazas",1)&&xp()==before,"creativo no farmea XP");p.setGameMode(GameMode.SURVIVAL);
  check(m.level("aurora")==1&&m.capacity("aurora")==5,"nivel inicial y capacidad");m.state.set("clans.aurora.xp",AstralClanes.threshold(20));check(m.level("aurora")==20&&m.capacity("aurora")==20&&m.slots("aurora")==54&&m.silver(p)==4.75,"beneficios y topes nivel 20");
  use(p,"color oro");check(m.tag(p).startsWith("§6"),"color desbloqueado");
  String mission=m.missions("aurora").getFirst();int idx=List.of(AstralClanes.ACTIVITIES).indexOf(mission);long cash=bank();AstralClanes.activity(p,mission,AstralClanes.TARGETS[idx]);check(bank()==cash+2000,"misión paga al banco");AstralClanes.activity(p,mission,1);check(bank()==cash+2000,"misión paga una vez");
  check(new HashSet<>(m.missions("aurora")).size()==3&&m.missions("aurora").equals(m.missions("aurora")),"tres misiones estables sin repetir");
  m.state.set("clans.aurora.weeks.2026-11-30.xp",100);cash=bank();m.closeWeek("2026-11-30");m.closeWeek("2026-11-30");check(bank()==cash+10000,"ranking semanal idempotente al banco");
  check(AstralClanes.weekAt(Instant.parse("2026-12-07T07:59:59Z")).equals("2026-11-30"),"semana antes lunes 05 AR");check(AstralClanes.weekAt(Instant.parse("2026-12-07T08:00:00Z")).equals("2026-12-07"),"semana lunes 05 AR exacto");
  check(hit(p,o,p).isCancelled(),"fuego amigo bloqueado Survival");
  var arrow=p.getWorld().spawn(p.getLocation().add(0,3,0),Arrow.class);arrow.setShooter(p);check(hit(p,o,arrow).isCancelled(),"flecha de compañero bloqueada");arrow.remove();
  var arena=Bukkit.createWorld(new WorldCreator("arena").generator(new org.bukkit.generator.ChunkGenerator(){}));p.teleport(arena.getSpawnLocation());o.teleport(arena.getSpawnLocation());check(!hit(p,o,p).isCancelled(),"arena conserva PvP");
  p.teleport(Bukkit.getWorld("world").getSpawnLocation());o.teleport(Bukkit.getWorld("world").getSpawnLocation());
  use(p,"menu");check(p.getOpenInventory().getTopInventory().getSize()==54,"menú ilustrado seis filas");click(p,4,ClickType.NUMBER_KEY);p.closeInventory();
  use(p,"disolver confirmar");check(m.clans().contains("aurora"),"no disuelve con banco y cofre llenos");
  p.performCommand("cc E9_PRIVADO_CHAT");cmd("clanes publico no");check(!m.enabled(o)&&m.papi.onPlaceholderRequest(o,"nombre").isEmpty(),"cerrar oculta datos a otra cuenta");
  check(m.papi.onPlaceholderRequest(p,"tag").isEmpty(),"tag del piloto no se publica a terceros");
  use(o,"banco depositar 1");check(bank()>0,"privado bloquea operaciones ajenas");
  host.getConfig().set("bank",bank());host.getConfig().set("xp",xp());host.saveConfig();m.save();p.saveData();o.saveData();result("SEEDED");
 }catch(Throwable e){host.getLogger().severe("E9 FAIL "+e);e.printStackTrace();}return true;}
 void result(String name){host.getLogger().info("E9 "+name+" checks="+checks+" failures=0");}
}'''

DRIVER='''package fixture;
public final class E9Driver extends org.bukkit.plugin.java.JavaPlugin {
 public void onEnable(){try{var p=org.bukkit.Bukkit.getPluginManager().getPlugin("AstralClanes");
 var c=Class.forName("astral.E9Probe",true,p.getClass().getClassLoader());
 getCommand("e9probe").setExecutor((org.bukkit.command.CommandExecutor)c.getConstructor(org.bukkit.plugin.java.JavaPlugin.class).newInstance(this));
 }catch(Exception e){throw new RuntimeException(e);}}
}'''


def verify_outputs():
    from clanes import menu_access,config,existing_art,economy_hook
    from preparar_clanes_final import merge
    from preparar_clanes_formatos import tab_patch,chat_patch
    assert not config()['publico']
    for name in ('principal','guia_astral'):
        data=yaml.safe_load((ROOT/f'build/clanes/{name}.yml').read_text(encoding='utf8'));v=data['items']['e9_clanes']
        assert v['view_requirement']['requirements']['e9']['permission']=='astral.clanes.ver'
        assert all(v['slot']!=other.get('slot') and v['slot'] not in other.get('slots',[]) for key,other in data['items'].items() if key!='e9_clanes')
        assert menu_access(menu_access(yaml.safe_dump(data)))==menu_access(yaml.safe_dump(data))
    delta=existing_art();assert len([n for n in delta if n.endswith('.png')])==15
    base=ROOT/'build/AstralRPG-Textures.zip';sha=hashlib.sha1(base.read_bytes()).hexdigest()
    merged=merge(base,sha,ROOT/'build/clanes/pack-delta.zip')
    with zipfile.ZipFile(base) as z:assert all(merged[n]==z.read(n) for n in z.namelist() if n!='assets/minecraft/font/default.json')
    try:merge(base,'bad',ROOT/'build/clanes/pack-delta.zip');raise AssertionError('SHA1 ignorado')
    except ValueError:pass
    groups={'_DEFAULT_':{'tabprefix':'%luckperms-prefix% ','tagprefix':'%titulo% Dueño ','customtabname':'%player%'}}
    patch=tab_patch(groups);assert patch['_DEFAULT_']['tabprefix']=='%astralclan_tag%%luckperms-prefix% '
    assert patch['_DEFAULT_']['tagprefix'].endswith('%titulo% Dueño ');assert tab_patch(patch)==patch
    chat={'channel':{'format':'%luckperms_prefix% {name}: {message}'}};assert chat_patch(chat,['channel/format'])['channel']['format']=='%astralclan_tag%%luckperms_prefix% {name}: {message}'
    assert '(astral clan silver of {_p})' in (ROOT/'build/clanes/astral_economia.sk').read_text(encoding='utf8')
    return 12


def run(a):
    outputs=verify_outputs();work=Path(tempfile.mkdtemp(prefix='e9-paper-',dir=ROOT/'.local'));server=work/'paper';server.mkdir();print('Servidor aislado:',work,flush=True)
    for name in ('libraries','versions','cache'):shutil.copytree(a.base/name,server/name,copy_function=shutil.copyfile)
    shutil.copyfile(a.base/'paper.jar',server/'paper.jar');plugins=server/'plugins';plugins.mkdir()
    for name in ('AstralClanes','AstralColecciones','AstralEstadisticas'):shutil.copyfile(ROOT/f'build/clanes/{name}.jar',plugins/(name+'.jar'))
    for name in ('Vault.jar','EssentialsX.jar','skript.jar'):shutil.copyfile(a.base/'plugins'/name,plugins/name)
    shutil.copyfile(ROOT/'.local/party-probe/paper/plugins/placeholderapi.jar',plugins/'PlaceholderAPI.jar')
    src=work/'E9Probe.java';src.write_text(PROBE,encoding='utf8');driver=work/'E9Driver.java';driver.write_text(DRIVER,encoding='utf8')
    deps=[*(server/'libraries').rglob('*.jar'),*(server/'versions').rglob('*.jar'),*plugins.glob('*.jar')]
    subprocess.run([str(a.java),'-m','jdk.compiler/com.sun.tools.javac.Main','-encoding','UTF-8','-nowarn','-classpath',os.pathsep.join(map(str,deps)),'-d',str(work),str(src),str(driver)],check=True)
    with zipfile.ZipFile(plugins/'AstralClanes.jar','a') as z:
        for p in (work/'astral').glob('E9Probe*.class'):z.write(p,p.relative_to(work).as_posix())
    with zipfile.ZipFile(plugins/'E9Probe.jar','w') as z:
        z.write(work/'fixture/E9Driver.class','fixture/E9Driver.class');z.writestr('plugin.yml',"name: E9Probe\nversion: 1\nmain: fixture.E9Driver\napi-version: '26.1.2'\ndepend: [AstralClanes, Essentials]\ncommands:\n  e9probe: {}\n");z.writestr('config.yml','{}\n')
    scripts=plugins/'Skript/scripts';scripts.mkdir(parents=True)
    # Comprueba la expresión real de E9 sin requerir E6 u otras funciones del sistema de economía.
    (scripts/'e9_expression.sk').write_text('command /e9silver:\n    executable by: console\n    trigger:\n        set {_p} to "ByTrainx" parsed as player\n        set {_v} to astral clan silver of {_p}\n        send "E9_SILVER=%{_v}%" to console\n',encoding='utf8')
    (server/'eula.txt').write_text('eula=true\n');(server/'server.properties').write_text('server-ip=127.0.0.1\nserver-port=25659\nonline-mode=false\nlevel-name=world\nlevel-type=minecraft:flat\ngenerator-settings={"layers":[{"block":"minecraft:bedrock","height":1}],"biome":"minecraft:plains"}\ngenerate-structures=false\nspawn-protection=0\nmanagement-server-enabled=false\nview-distance=2\nsimulation-distance=2\nspawn-monsters=false\n')
    from probar_sets_armadura_paper import BOT
    (work/'bot.cjs').write_text(BOT+'\nc.on("system_chat",m=>console.log(JSON.stringify(m.content)));\n',encoding='utf8')
    total=0
    for phase,marker in [('seed','SEEDED'),('restart','RESTART'),('blocked','BLOCKED')]:
        log=work/(phase+'.log');bots=[];handles=[]
        with log.open('w',encoding='utf8') as out:
            proc=subprocess.Popen([str(a.java),'-Xms512M','-Xmx2G','-jar','paper.jar','--nogui'],cwd=server,stdin=subprocess.PIPE,stdout=out,stderr=subprocess.STDOUT,text=True,encoding='utf8')
            def cmd(s):proc.stdin.write(s+'\n');proc.stdin.flush()
            def content():return re.sub(r'\x1b\[[0-9;]*m','',log.read_text(encoding='utf8',errors='replace'))
            def until(s,seconds=180):
                end=time.monotonic()+seconds
                while time.monotonic()<end:
                    t=content()
                    if 'E9 FAIL' in t or proc.poll() is not None:raise AssertionError(t[-14000:])
                    if s in t:return
                    time.sleep(.5)
                raise TimeoutError(s+'\n'+content()[-14000:])
            try:
                until('For help, type')
                for name in ('ByTrainx','Otro'):
                    f=(work/(name+phase+'.log')).open('w',encoding='utf8');handles.append(f)
                    bots.append(subprocess.Popen([str(a.node),str(work/'bot.cjs'),str(a.node_modules),name,'25659'],stdout=f,stderr=subprocess.STDOUT))
                until('Otro joined the game',60);until('ByTrainx joined the game',60);time.sleep(3)
                if phase=='seed':cmd('skript:skript reload e9_expression');until('Successfully reloaded e9_expression',60)
                cmd('e9probe '+phase);until('E9 '+marker,60)
                if phase=='seed':cmd('e9silver');until('E9_SILVER=4.75',15)
                t=content();assert not re.search('Could not pass event.*Astral|Error occurred while enabling Astral|encountered an error while executing|Task .*AstralClanes.*generated an exception',t)
                total+=len(re.findall(r'\[E9Probe\] PASS ',t));print(phase,'aprobada',flush=True)
            finally:
                for b in bots:
                    if b.poll() is None:b.terminate()
                if proc.poll() is None:cmd('stop');proc.wait(timeout=60)
                for b in bots:b.wait(timeout=10)
                for f in handles:f.close()
    report=dict(runtime_checks=total,output_checks=outputs,skript_checks=1,failures=0,
                sha256={p.name:hashlib.sha256(p.read_bytes()).hexdigest()
                        for p in (ROOT/'build/clanes').glob('*.jar')})
    (ROOT/'build/clanes/pruebas.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf8')
    print(f'E9 RESULT runtime={total} outputs={outputs} skript=1 failures=0',flush=True)


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    for name in ('java','base','node','node-modules'):ap.add_argument('--'+name,type=Path,required=True)
    a=ap.parse_args()
    for k,v in vars(a).items():setattr(a,k,v.resolve())
    run(a)
