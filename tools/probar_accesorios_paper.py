"""E7 sobre Paper aislado: dos clientes, Vault simulado, persistencia y protección real."""
import argparse
import hashlib
import io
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
PROBE=r'''package astral;
import java.util.*;import org.bukkit.*;import org.bukkit.entity.*;import org.bukkit.inventory.*;import org.bukkit.event.*;import org.bukkit.event.entity.*;import org.bukkit.event.inventory.*;import org.bukkit.persistence.PersistentDataType;
public final class E7Probe implements org.bukkit.command.CommandExecutor {
 final org.bukkit.plugin.java.JavaPlugin host;
 public E7Probe(org.bukkit.plugin.java.JavaPlugin h){host=h;onLoad();onEnable();}
 org.bukkit.configuration.file.FileConfiguration getConfig(){return host.getConfig();}
 void saveConfig(){host.saveConfig();}java.util.logging.Logger getLogger(){return host.getLogger();}
 ClassLoader getClassLoader(){return getClass().getClassLoader();}
 AstralAccesorios c;AstralRaros r;int checks;double money=1000000;
 public void onLoad(){
  var economy=(net.milkbowl.vault.economy.Economy)java.lang.reflect.Proxy.newProxyInstance(getClassLoader(),new Class[]{net.milkbowl.vault.economy.Economy.class},(obj,m,args)->{
   if(m.getName().equals("getName"))return "E7Fixture";
   if(m.getName().equals("getBalance"))return money;
   if(m.getName().equals("depositPlayer")||m.getName().equals("withdrawPlayer")){double n=(Double)args[args.length-1];if(m.getName().equals("withdrawPlayer")&&money<n)return new net.milkbowl.vault.economy.EconomyResponse(n,money,net.milkbowl.vault.economy.EconomyResponse.ResponseType.FAILURE,"saldo");money+=m.getName().equals("depositPlayer")?n:-n;return new net.milkbowl.vault.economy.EconomyResponse(n,money,net.milkbowl.vault.economy.EconomyResponse.ResponseType.SUCCESS,"");}
   if(m.getReturnType()==boolean.class)return true;if(m.getReturnType()==double.class)return 0d;if(m.getReturnType()==int.class)return 2;if(m.getReturnType()==String.class)return "plata";return null;
  });Bukkit.getServicesManager().register(net.milkbowl.vault.economy.Economy.class,economy,host,org.bukkit.plugin.ServicePriority.Highest);
 }
 public void onEnable(){c=(AstralAccesorios)Bukkit.getPluginManager().getPlugin("AstralAccesorios");r=(AstralRaros)Bukkit.getPluginManager().getPlugin("AstralRaros");}
 void check(boolean yes,String name){if(!yes)throw new AssertionError(name);checks++;getLogger().info("PASS "+name);}
 void put(Player p,String id,int slot){p.getInventory().setItem(slot,c.item(id));check(c.deposit(p,slot),"depositar "+id);}
 public boolean onCommand(org.bukkit.command.CommandSender sender,org.bukkit.command.Command command,String label,String[] args){try{
  Player p=Bukkit.getPlayerExact("ByTrainx"),other=Bukkit.getPlayerExact("Otro");if(p==null||other==null)throw new AssertionError("clientes");
  if(args[0].equals("seed")){
   other.setOp(true);p.setGameMode(GameMode.SURVIVAL);p.getInventory().clear();
   check(c.enabled(p)&&r.enabled(p)&&!c.enabled(other)&&!r.enabled(other),"privado incluso OP");
   check(c.catalog.size()==42,"42 accesorios");
   for(var entry:AstralAccesoriosWeapons.NAMES.entrySet())check(c.item(entry.getKey()).getItemMeta().displayName().equals(c.text("§d"+entry.getValue())),"nombre nuevo "+entry.getKey());
   ItemStack oldWeapon=c.item("aguijon_colmena");var meta=oldWeapon.getItemMeta();meta.displayName(c.text("§dAguijón de la Colmena"));oldWeapon.setItemMeta(meta);var beforeMeta=oldWeapon.getItemMeta();c.weapons.rename(oldWeapon);
   check(oldWeapon.getItemMeta().displayName().equals(c.text("§dColmillo de la Colmena"))&&beforeMeta.getPersistentDataContainer().equals(oldWeapon.getItemMeta().getPersistentDataContainer()),"migración conserva PDC y UUID");
   meta=oldWeapon.getItemMeta();meta.displayName(c.text("Mi arma"));oldWeapon.setItemMeta(meta);c.weapons.rename(oldWeapon);check(oldWeapon.getItemMeta().displayName().equals(c.text("Mi arma")),"nombre personalizado intacto");

   for(String id:c.catalog.keySet()){ItemStack i=c.item(id);check(id.equals(c.identify(i))&&i.getMaxStackSize()==1&&!i.isSimilar(c.item(id)),"objeto singular "+id);}
   check(!c.claim(p,"hierro_1"),"sin colección no reclama");
   for(String id:List.of("oak","iron","amethyst","wheat","cod","vanilla_zombie"))AstralColecciones.add(p,id,100000000);
   check(c.claim(p,"hierro_1")&&!c.claim(p,"hierro_1"),"hito único");p.getInventory().clear();
   put(p,"hierro_1",0);put(p,"hierro_3",0);put(p,"hierro_2",0);put(p,"hierro_3",0);
   var s=c.states.get(p.getUniqueId());check(s.power==12,"sólo mejor de línea suma PM");check(Math.abs(c.bonus(p,"defense")-3.42)<.001,"mejor pieza y afinación");
   var board=Bukkit.getScoreboardManager().getMainScoreboard();var defense=board.getObjective("astraldef");if(defense==null)defense=board.registerNewObjective("astraldef","dummy");defense.getScore(p.getName()).setScore(500);
   var incoming=new EntityDamageEvent(p,EntityDamageEvent.DamageCause.CUSTOM,org.bukkit.damage.DamageSource.builder(org.bukkit.damage.DamageType.GENERIC).build(),100);c.damage(incoming);check(Math.abs(incoming.getDamage()-100*600/(600+500*.0342))<.001,"Defensa Hypixel");
   p.getInventory().clear();check(c.withdraw(p,1),"retira item real");check(s.power==12,"duplicado mejor sigue contando una vez");check(c.withdraw(p,2)&&s.power==8,"PM recalcula tras retirar ambas mejores");p.getInventory().clear();
   for(int n=0;n<36;n++)p.getInventory().setItem(n,new ItemStack(Material.STONE,64));int size=s.bag.size();check(!c.withdraw(p,0)&&s.bag.size()==size,"inventario lleno no pierde");p.getInventory().clear();
   while(s.bag.size()<9)put(p,"roble_1",0);p.getInventory().setItem(0,c.item("coral_1"));check(!c.deposit(p,0)&&c.identify(p.getInventory().getItem(0)).equals("coral_1"),"Bolsa llena no consume");p.getInventory().clear();
   double before=money;check(c.expand(p)&&s.rows==3&&money==before-250000,"ampliación cobra exacto");money=0;check(!c.expand(p)&&s.rows==3,"saldo insuficiente");money=1000000;
   for(int n=0;n<3;n++)p.getInventory().setItem(n,c.item("coral_1"));p.getInventory().setHeldItemSlot(0);check(c.upgrade(p)&&"coral_2".equals(c.identify(p.getInventory().getItem(0)))&&p.getInventory().getItem(1)==null,"tres iguales a etapa siguiente");check(!c.upgrade(p),"sin tres no combina");
   p.getInventory().clear();check(c.reward(p,"exploracion:prueba","cronista_3")&&!c.reward(p,"exploracion:prueba","cronista_3"),"API de hitos idempotente");check(!c.reward(other,"exploracion:prueba","cronista_3"),"API privada");
   c.open(p,false);check(p.getOpenInventory().getTopInventory().getSize()==54&&s.rows==3,"Bolsa ilustrada 6 filas con 3 filas desbloqueadas");
   var click=new InventoryClickEvent(p.getOpenInventory(),org.bukkit.event.inventory.InventoryType.SlotType.CONTAINER,0,ClickType.NUMBER_KEY,InventoryAction.HOTBAR_SWAP,0);Bukkit.getPluginManager().callEvent(click);check(click.isCancelled(),"números bloqueados");
   var drag=new InventoryDragEvent(p.getOpenInventory(),c.item("hierro_1"),c.item("hierro_1"),false,Map.of(0,c.item("hierro_1")));Bukkit.getPluginManager().callEvent(drag);check(drag.isCancelled(),"arrastre bloqueado");p.closeInventory();
   double luck=c.bonus(p,"luck");check(Math.abs(r.chance(p,5000)-(1+luck/100)/5000)<1e-10,"suerte compone probabilidad");
   var food=(AstralCocina)Bukkit.getPluginManager().getPlugin("AstralCocina");check(food.consume(p,food.item("bacalao_miel")),"comida E6 cargada");check(Math.abs(r.chance(p,5000)-(1+(luck+15)/100)/5000)<1e-10,"suerte E6 y Bolsa suman");
   Item drop=r.award(p,"dragon_1",5000,p.getLocation());check(drop!=null&&r.protectedItem(drop),"drop protegido");
   var pickup=new EntityPickupItemEvent(other,drop,0);Bukkit.getPluginManager().callEvent(pickup);check(pickup.isCancelled(),"otra cuenta bloqueada");var owner=new EntityPickupItemEvent(p,drop,0);Bukkit.getPluginManager().callEvent(owner);check(!owner.isCancelled(),"dueño recoge");
   Inventory hopper=Bukkit.createInventory(null,org.bukkit.event.inventory.InventoryType.HOPPER);var ho=new InventoryPickupItemEvent(hopper,drop);Bukkit.getPluginManager().callEvent(ho);check(ho.isCancelled(),"tolva bloqueada");
   drop.getPersistentDataContainer().set(new NamespacedKey(r,"until"),PersistentDataType.LONG,1L);var after=new EntityPickupItemEvent(other,drop,0);Bukkit.getPluginManager().callEvent(after);check(!after.isCancelled(),"protección expira");drop.remove();
   check(!r.roll(other,"ZOMBIE",p.getLocation()),"otros no tiran raros");
   for(int n=0;n<3;n++){int tier=new int[]{1,5,10}[n];var wt=board.getObjective("astral.wt");if(wt==null)wt=board.registerNewObjective("astral.wt","dummy");wt.getScore(p.getName()).setScore(tier);for(String id:c.getConfig().getConfigurationSection("weapons").getKeys(false)){ItemStack weapon=c.item(id);check(weapon!=null&&Math.abs(c.weapons.damage(p,id)/c.getConfig().getDouble("weapons."+id+".factor")-100*Math.pow(5,tier-1))<.01,"arma "+id+" T"+tier);}}
   var wt=board.getObjective("astral.wt");wt.getScore(p.getName()).setScore(1);p.teleport(new Location(p.getWorld(),40,70,40,0,0));p.getInventory().setHeldItemSlot(0);p.getInventory().setItem(0,c.item("brujula_astral"));
   Zombie target=p.getWorld().spawn(p.getLocation().add(0,0,5),Zombie.class);target.setAI(false);target.getAttribute(org.bukkit.attribute.Attribute.MAX_HEALTH).setBaseValue(500);target.setHealth(500);
   var user=dev.aurelium.auraskills.api.AuraSkillsApi.get().getUser(p.getUniqueId());user.setMana(100);
   var blocked=new org.bukkit.event.player.PlayerInteractEvent(p,org.bukkit.event.block.Action.RIGHT_CLICK_AIR,p.getInventory().getItemInMainHand(),null,org.bukkit.block.BlockFace.SELF,EquipmentSlot.HAND);blocked.setUseItemInHand(Event.Result.DENY);Bukkit.getPluginManager().callEvent(blocked);check(user.getMana()==100&&target.getHealth()==500,"interacción denegada no dispara ni cobra");
   var secretMark=p.getWorld().spawn(p.getLocation().add(0,0,-12),ArmorStand.class);secretMark.addScoreboardTag("astral.secreto");secretMark.addScoreboardTag("astral.secreto.descubrible");
   var cast=new org.bukkit.event.player.PlayerInteractEvent(p,org.bukkit.event.block.Action.RIGHT_CLICK_AIR,p.getInventory().getItemInMainHand(),null,org.bukkit.block.BlockFace.SELF,EquipmentSlot.HAND);Bukkit.getPluginManager().callEvent(cast);check(user.getMana()==90&&target.getHealth()==500,"Brújula explora sin hacer daño y cobra 10");check(c.item("brujula_astral").getItemMeta().lore().size()==3,"Brújula tiene lore claro en 3 líneas");c.wand(new org.bukkit.event.player.PlayerInteractEvent(p,org.bukkit.event.block.Action.RIGHT_CLICK_AIR,p.getInventory().getItemInMainHand(),null,org.bukkit.block.BlockFace.SELF,EquipmentSlot.HAND));check(user.getMana()==90&&target.getHealth()==500,"Brújula respeta recarga");secretMark.remove();target.remove();
   World arena=Bukkit.createWorld(new WorldCreator("e7_arena").generator(new org.bukkit.generator.ChunkGenerator(){}));var arenas=c.getConfig().getStringList("arenas");arenas.add("e7_arena");c.getConfig().set("arenas",arenas);World old=p.getWorld();p.teleport(new Location(arena,0,80,0));check(!c.enabled(p)&&c.bonus(p,"defense")==0&&!r.enabled(p),"arenas suspenden ambos");p.teleport(old.getSpawnLocation());check(c.enabled(p)&&c.bonus(p,"defense")>0,"volver restaura");
   c.onCommand(Bukkit.getConsoleSender(),c.getCommand("accesorios"),"accesorios",new String[]{"publico","si"});r.onCommand(Bukkit.getConsoleSender(),r.getCommand("raros"),"raros",new String[]{"publico","si"});check(c.enabled(other)&&r.enabled(other),"interruptores abren");
   c.onCommand(Bukkit.getConsoleSender(),c.getCommand("accesorios"),"accesorios",new String[]{"publico","no"});r.onCommand(Bukkit.getConsoleSender(),r.getCommand("raros"),"raros",new String[]{"publico","no"});check(!c.enabled(other)&&!r.enabled(other),"interruptores cierran");
   c.save(p);getConfig().set("bag",p.getPersistentDataContainer().get(c.key("bag"),PersistentDataType.STRING));getConfig().set("claims",p.getPersistentDataContainer().get(c.key("claims"),PersistentDataType.STRING));getConfig().set("checks",checks);saveConfig();
   p.setHealth(0);Bukkit.getScheduler().runTaskLater(host,()->p.spigot().respawn(),5);Bukkit.getScheduler().runTaskLater(host,()->{check(c.states.get(p.getUniqueId()).bag.size()==9,"muerte conserva Bolsa");getLogger().info("E7 SEEDED checks="+checks);},20);
  }else{
   check(c.states.get(p.getUniqueId()).rows==3&&c.states.get(p.getUniqueId()).bag.size()==9,"filas y Bolsa persisten");String[] expected=getConfig().getString("bag").split(";"),actual=p.getPersistentDataContainer().get(c.key("bag"),PersistentDataType.STRING).split(";");check(expected.length==actual.length,"cantidad de objetos intacta");for(int n=0;n<expected.length;n++)check(ItemStack.deserializeBytes(Base64.getDecoder().decode(expected[n])).equals(ItemStack.deserializeBytes(Base64.getDecoder().decode(actual[n]))),"objeto completo y UUID intactos "+n);check(getConfig().getString("claims").equals(p.getPersistentDataContainer().get(c.key("claims"),PersistentDataType.STRING)),"hitos persisten");check(!c.enabled(other)&&!r.enabled(other),"privacidad persiste");getLogger().info("E7 RESULT checks="+(checks+getConfig().getInt("checks"))+" failures=0");
  }
 }catch(Throwable ex){getLogger().severe("E7 FAIL "+ex);ex.printStackTrace();}return true;}
}'''


def verify_outputs():
    sys.path.insert(0,str(ROOT/'datapack-src'))
    from accesorios import config,menu_access,merge_pack
    from cocina import write_zip
    from PIL import Image
    cfg=config();assert len(cfg['items'])==42 and len(cfg['weapons'])==6
    for name in ('principal','guia_astral'):
        body=(ROOT/f'build/accesorios/{name}.yml').read_text(encoding='utf8');assert menu_access(body)==body
        items=yaml.safe_load(body)['items'];slot=items['e7_accesorios']['slot'];assert all(v.get('slot')!=slot and slot not in v.get('slots',[]) for k,v in items.items() if k!='e7_accesorios')
        old=yaml.safe_load((ROOT/f'build/cocina/{name}.yml').read_text(encoding='utf8'))['items'];assert all(items[k]==v for k,v in old.items())
    with zipfile.ZipFile(ROOT/'build/accesorios/pack-delta.zip') as z:
        icons=[n for n in z.namelist() if '/textures/item/e7/' in n and not n.endswith('brujula_atlas.png')];assert len(icons)==42
        assert all(Image.open(io.BytesIO(z.read(n))).size==(72,72) for n in icons)
        assert len({z.read(n) for n in icons})==42
        for id in ['brujula_astral',*cfg['weapons']]:assert len(json.loads(z.read(f'assets/astral/models/item/e7/{id}.json'))['elements'])>=10
        assert len([n for n in z.namelist() if n.startswith('assets/astral/font/')])==5
    with tempfile.TemporaryDirectory(prefix='e7-pack-',dir=ROOT/'.local') as folder:
        base=Path(folder)/'base.zip';prior={'pack.mcmeta':b'{}','assets/prior.bin':b'keep'};write_zip(base,prior);sha=hashlib.sha1(base.read_bytes()).hexdigest();result=merge_pack(base,sha,{'assets/astral/font/e7_test.json':b'{}'});assert all(result[k]==v for k,v in prior.items())
        for bad,delta in [('0'*40,{}),(sha,{'assets/prior.bin':b'overwrite'})]:
            try:merge_pack(base,bad,delta)
            except ValueError:pass
            else:raise AssertionError('No rechazó base/delta incorrecto')
    return 12


def run(a):
    outputs=verify_outputs();work=Path(tempfile.mkdtemp(prefix='e7-paper-',dir=ROOT/'.local'));server=work/'paper';server.mkdir();print(str(work),flush=True)
    for name in ('libraries','versions','cache'):shutil.copytree(a.base/name,server/name)
    shutil.copy2(a.base/'paper.jar',server/'paper.jar');plugins=server/'plugins';plugins.mkdir()
    for name in ('mythicmobs.jar','Vault.jar','skript.jar','auraskills.jar'):shutil.copy2(a.base/'plugins'/name,plugins/name)
    for name in ('accesorios/AstralAccesorios.jar','accesorios/AstralRaros.jar','colecciones/AstralColecciones.jar','cocina/AstralCocina.jar'):shutil.copy2(ROOT/'build'/name,plugins)
    aura=plugins/'AuraSkills';aura.mkdir()
    for f in (a.base/'plugins/AuraSkills').glob('*.yml'):shutil.copy2(f,aura/f.name)
    scripts=plugins/'Skript/scripts';scripts.mkdir(parents=True);(scripts/'e7hook.sk').write_text('command /e7hook:\n    executable by: console\n    trigger:\n        set {_p} to "ByTrainx" parsed as player\n        set {_v} to astral accesorios "defense" of {_p}\n        send "E7 SKRIPT %{_v}%" to console\n',encoding='utf8')
    source=work/'E7Probe.java';source.write_text(PROBE,encoding='utf8');deps=[*(server/'libraries').rglob('*.jar'),*plugins.glob('*.jar')]
    driver=work/'E7Driver.java';driver.write_text('package fixture; public final class E7Driver extends org.bukkit.plugin.java.JavaPlugin { public void onEnable(){try{var p=org.bukkit.Bukkit.getPluginManager().getPlugin("AstralAccesorios");var type=Class.forName("astral.E7Probe",true,p.getClass().getClassLoader());getCommand("e7probe").setExecutor((org.bukkit.command.CommandExecutor)type.getConstructor(org.bukkit.plugin.java.JavaPlugin.class).newInstance(this));}catch(Exception ex){throw new RuntimeException(ex);}}}',encoding='utf8')
    subprocess.run([str(a.java),'-m','jdk.compiler/com.sun.tools.javac.Main','-encoding','UTF-8','-nowarn','-classpath',os.pathsep.join(map(str,deps)),'-d',str(work),str(source),str(driver)],check=True,stdout=(work/'compile.log').open('w'),stderr=subprocess.STDOUT)
    with zipfile.ZipFile(plugins/'AstralAccesorios.jar','a') as z:
        for p in (work/'astral').glob('E7Probe*.class'):z.write(p,'astral/'+p.name)
    with zipfile.ZipFile(plugins/'E7Probe.jar','w') as z:
        z.write(work/'fixture/E7Driver.class','fixture/E7Driver.class')
        z.writestr('plugin.yml',"name: E7Probe\nversion: 1\nmain: fixture.E7Driver\napi-version: '26.1.2'\ndepend: [AstralAccesorios, AstralRaros]\ncommands:\n  e7probe: {}\n");z.writestr('config.yml','{}\n')
    (server/'eula.txt').write_text('eula=true\n');(server/'server.properties').write_text('server-ip=127.0.0.1\nserver-port=25657\nonline-mode=false\nlevel-name=world\nlevel-type=minecraft:flat\ngenerator-settings={"layers":[{"block":"minecraft:bedrock","height":1}],"biome":"minecraft:plains"}\ngenerate-structures=false\nspawn-protection=0\nmanagement-server-enabled=false\nview-distance=2\nsimulation-distance=2\nspawn-monsters=false\n')
    from probar_sets_armadura_paper import BOT
    (work/'bot.cjs').write_text(BOT,encoding='utf8');total=0
    for phase in ('seed','restart'):
        log=work/(phase+'.log');bots=[];handles=[]
        with log.open('w',encoding='utf8') as out:
            proc=subprocess.Popen([str(a.java),'-Xms512M','-Xmx2G','-jar','paper.jar','--nogui'],cwd=server,stdin=subprocess.PIPE,stdout=out,stderr=subprocess.STDOUT,text=True,encoding='utf8')
            def cmd(s):proc.stdin.write(s+'\n');proc.stdin.flush()
            def content():return re.sub(r'\x1b\[[0-9;]*m','',log.read_text(encoding='utf8',errors='replace'))
            def until(s,seconds=180):
                end=time.monotonic()+seconds
                while time.monotonic()<end:
                    t=content()
                    if 'E7 FAIL' in t or proc.poll() is not None:raise AssertionError(t[-10000:])
                    if s in t:return
                    time.sleep(.5)
                raise TimeoutError(s+'\n'+content()[-10000:])
            def connect(name):
                f=(work/(name+phase+str(len(bots))+'.log')).open('w',encoding='utf8');handles.append(f);b=subprocess.Popen([str(a.node),str(work/'bot.cjs'),str(a.node_modules),name,'25657'],stdout=f,stderr=subprocess.STDOUT);bots.append(b);return b
            try:
                until('For help, type');owner=connect('ByTrainx');connect('Otro');until('Otro joined the game',60);until('ByTrainx joined the game',60);time.sleep(8)
                cmd('e7probe '+phase);until('E7 SEEDED' if phase=='seed' else 'E7 RESULT',60)
                if phase=='seed':
                    cmd('skript:skript reload e7hook');until('Successfully reloaded',30);cmd('e7hook');until('E7 SKRIPT',15)
                    owner.terminate();owner.wait(timeout=10);until('ByTrainx left the game',20);connect('ByTrainx');time.sleep(8);cmd('e7probe reconnect');until('E7 RESULT',30)
                text=content();m=re.search(r'E7 RESULT checks=(\d+) failures=0',text);assert m and not re.search('Error occurred while enabling Astral|Could not pass event.*AstralAccesorios|Could not pass event.*AstralRaros',text);total+=len(re.findall(r'\[E7Probe\] PASS ',text))
            finally:
                for b in bots:
                    if b.poll() is None:b.terminate()
                if proc.poll() is None:cmd('stop');proc.wait(timeout=60)
                for f in handles:f.close()
    report=dict(paper='26.1.2',java=25,runtime_checks=total,output_checks=outputs,skript_checks=1,failures=0,reconnect=True,restart=True,death=True,economy='Vault simulado',limits=['Sin cliente visual ni servidor remoto','Subasta real pendiente','Integración conjunta E4/E5/E10 cubierta en sus ensayos separados'],sha256={n:hashlib.sha256((ROOT/'build/accesorios'/n).read_bytes()).hexdigest() for n in ('AstralAccesorios.jar','AstralRaros.jar')})
    (ROOT/'build/accesorios/pruebas.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8');print(json.dumps(report),flush=True)


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    for name in ('java','base','node','node-modules'):ap.add_argument('--'+name,type=Path,required=True)
    a=ap.parse_args()
    for k,v in vars(a).items():setattr(a,k,v.resolve())
    run(a)
