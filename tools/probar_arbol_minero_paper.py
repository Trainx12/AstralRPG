"""E3 en Paper real aislado, dos clientes y Skript completo de Minas. Sin conexión remota."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import time
import zipfile
import yaml

ROOT=Path(__file__).resolve().parents[1]
PROBE=r'''package astral;
import org.bukkit.*;import org.bukkit.entity.*;import org.bukkit.command.*;import org.bukkit.event.*;import org.bukkit.event.player.*;import org.bukkit.event.block.*;import org.bukkit.inventory.*;
import dev.aurelium.auraskills.api.AuraSkillsApi;import dev.aurelium.auraskills.api.skill.Skills;
public final class ArbolProbe extends org.bukkit.plugin.java.JavaPlugin implements Listener {
 int checks;double money=1000000;boolean cancel;
 Object field(Object o,String key){try{var f=o.getClass().getDeclaredField(key);f.setAccessible(true);return f.get(o);}catch(Exception ex){throw new RuntimeException(ex);}}
 void set(Object o,String key,Object value){try{var f=o.getClass().getDeclaredField(key);f.setAccessible(true);f.set(o,value);}catch(Exception ex){throw new RuntimeException(ex);}}
 long lng(Object o,String key){return ((Number)field(o,key)).longValue();}
 double dbl(Object o,String key){return ((Number)field(o,key)).doubleValue();}
 @SuppressWarnings("unchecked") java.util.Map<String,Integer> levels(Object o){return (java.util.Map<String,Integer>)field(o,"levels");}
 @SuppressWarnings("unchecked") Object state(AstralArbolMinero plugin,Player p){return ((java.util.Map<java.util.UUID,Object>)field(plugin,"states")).get(p.getUniqueId());}
 Object call(Object o,String name,Class<?>[] types,Object... args){try{var m=o.getClass().getDeclaredMethod(name,types);m.setAccessible(true);return m.invoke(o,args);}catch(Exception ex){throw new RuntimeException(ex);}}
 void check(boolean ok,String name){if(!ok)throw new AssertionError(name);checks++;}
 public void onEnable(){Bukkit.getPluginManager().registerEvents(this,this);
  var economy=(net.milkbowl.vault.economy.Economy)java.lang.reflect.Proxy.newProxyInstance(getClassLoader(),new Class[]{net.milkbowl.vault.economy.Economy.class},(obj,m,args)->{
   if(m.getName().equals("depositPlayer")||m.getName().equals("withdrawPlayer")){double a=(Double)args[args.length-1];boolean debit=m.getName().equals("withdrawPlayer");boolean ok=!debit||money>=a;if(ok)money+=debit?-a:a;return new net.milkbowl.vault.economy.EconomyResponse(a,money,ok?net.milkbowl.vault.economy.EconomyResponse.ResponseType.SUCCESS:net.milkbowl.vault.economy.EconomyResponse.ResponseType.FAILURE,"");}
   if(m.getReturnType()==boolean.class)return true;if(m.getReturnType()==double.class)return money;if(m.getReturnType()==int.class)return 0;if(m.getReturnType()==String.class)return "Prueba E3";return null;});
  Bukkit.getServicesManager().register(net.milkbowl.vault.economy.Economy.class,economy,this,org.bukkit.plugin.ServicePriority.Highest);
  Bukkit.getScheduler().runTask(this,()->Bukkit.createWorld(new WorldCreator("astral_minas").type(WorldType.FLAT).generatorSettings("{\"layers\":[{\"block\":\"minecraft:bedrock\",\"height\":1}],\"biome\":\"minecraft:plains\"}")));
 }
 @EventHandler(priority=EventPriority.HIGHEST) public void protect(BlockBreakEvent e){if(cancel)e.setCancelled(true);}
 void activate(AstralArbolMinero plugin,Player p,String id){var s=plugin.states.get(p.getUniqueId());s.active=id;s.levels.put(id,1);s.next=0;plugin.activate(new PlayerInteractEvent(p,org.bukkit.event.block.Action.RIGHT_CLICK_AIR,p.getInventory().getItemInMainHand(),null,org.bukkit.block.BlockFace.UP,org.bukkit.inventory.EquipmentSlot.HAND));}
 void suite(String mode){try{
  var plugin=AstralArbolMinero.instance;Player p=Bukkit.getPlayerExact("ByTrainx"),other=Bukkit.getPlayerExact("Otro");var s=plugin.states.get(p.getUniqueId());
  if(mode.equals("seed")){
   p.setGameMode(GameMode.SURVIVAL);p.teleport(new Location(p.getWorld(),0,81,0));p.getInventory().setItemInMainHand(new ItemStack(Material.DIAMOND_PICKAXE));
   check(!plugin.publico&&plugin.allowed(p)&&!plugin.allowed(other),"privacidad por defecto incluso OP");
   check(!plugin.buy(other,"velocidad1"),"otro no compra");
   AstralColecciones.add(p,"diamond",500000);AstralColecciones.add(p,"minas_astrales",1000000);
   var u=AuraSkillsApi.get().getUser(p.getUniqueId());u.setSkillLevel(Skills.MINING,1);u.setSkillXp(Skills.MINING,1000);
   s.seeded=false;s.powder=0;s.progress=0;plugin.refresh(p);
   check(Math.abs(s.progress-5000100)<.01,"ponderacion y max sin doble conteo mas Aura XP: "+s.progress+" e2="+AstralColecciones.count(p,"diamond")+" xp="+u.getSkillXp(Skills.MINING)+" lv="+u.getSkillLevel(Skills.MINING)+" enabled="+plugin.enabled(p));
   check(s.powder==10000&&s.seeded,"semilla tope 10000");plugin.refresh(p);check(s.powder==10000,"semilla idempotente");
   check(plugin.level(p)==10&&plugin.points(p)==30,"nivel y puntos retroactivos");
   check(!plugin.buy(p,"velocidad2"),"dependencia impide saltar rama");
   check(plugin.buy(p,"velocidad1")&&plugin.buy(p,"velocidad1")&&plugin.buy(p,"velocidad1"),"tres rangos");check(!plugin.buy(p,"velocidad1"),"tope de rango");
   check(s.powder==8600&&s.spent==1400&&plugin.points(p)==27,"costos crecientes y puntos");
   check(plugin.buy(p,"plata1")&&plugin.value(p,"silver")==1,"plata acotada");
   check(plugin.buy(p,"polvo1"),"rama polvo");long before=s.powder;plugin.mined(p,20);check(s.powder==before+21,"polvo vivo y fraccion 5%");
   check(p.hasPotionEffect(org.bukkit.potion.PotionEffectType.HASTE),"Prisa al minar");
   long spent=s.spent,old=s.powder;double balance=money;check(plugin.reset(p),"reinicio con plata");check(s.powder==old+spent&&s.spent==0&&money==balance-10000,"devolucion exacta y precio");
   check(plugin.buy(p,"fortuna1"),"comprar antes de fallo de saldo");money=0;old=s.powder;check(!plugin.reset(p)&&s.powder==old&&plugin.rank(p,"fortuna1")==1,"saldo insuficiente atomico");money=1000000;
   plugin.open(p);check(p.getOpenInventory().getTopInventory().getSize()==54&&p.getOpenInventory().getTopInventory().getItem(38).getItemMeta().getItemModel()!=null,"menu ilustrado y nodos");p.closeInventory();
   p.setSneaking(true);activate(plugin,p,"lluvia");check(plugin.value(p,"fortune")>=100&&s.next>System.currentTimeMillis()+170000,"lluvia y cooldown 180s");long next=s.next;plugin.activate(new PlayerInteractEvent(p,org.bukkit.event.block.Action.RIGHT_CLICK_AIR,p.getInventory().getItemInMainHand(),null,org.bukkit.block.BlockFace.UP,org.bukkit.inventory.EquipmentSlot.HAND));check(next==s.next,"no reinicia cooldown activo");
   var copper=p.getWorld().getBlockAt(2,80,2);copper.setType(Material.COPPER_ORE);var copperState=copper.getState();
   var copperItem=p.getWorld().dropItem(copper.getLocation(),new ItemStack(Material.RAW_COPPER,48));
   var dropEvent=new BlockDropItemEvent(copper,copperState,p,new java.util.ArrayList<>(java.util.List.of(copperItem)));plugin.drops(dropEvent);
   check(dropEvent.getItems().stream().mapToInt(i->i.getItemStack().getAmount()).sum()==96&&dropEvent.getItems().stream().allMatch(i->i.getItemStack().getAmount()<=64),"doble drop sin perder excedente de pila");dropEvent.getItems().forEach(org.bukkit.entity.Entity::remove);
   activate(plugin,p,"pulso");check(plugin.value(p,"pulse")==1&&s.until-System.currentTimeMillis()<=5000,"pulso cinco segundos");
   p.getWorld().getBlockAt(p.getLocation().getBlockX()+1,80,p.getLocation().getBlockZ()).setType(Material.DIAMOND_ORE);activate(plugin,p,"ojo");check(!plugin.eyeMarks.isEmpty()&&s.until-System.currentTimeMillis()<=15000&&s.next-System.currentTimeMillis()<=120000,"ojo personal acotado 15s y cooldown120");
   World world=p.getWorld();p.teleport(new Location(Bukkit.getWorld("astral_minas"),90,81,90));check(s.until==0,"cambiar mundo corta activa");
   s.active="lluvia";s.until=System.currentTimeMillis()+10000;Bukkit.dispatchCommand(Bukkit.getConsoleSender(),"e3mineprobe ByTrainx");
   check(java.util.Arrays.stream(p.getInventory().getContents()).filter(i->i!=null&&i.getType()==Material.COAL).anyMatch(i->!i.getItemMeta().getPersistentDataContainer().isEmpty()),"drops de Minas conservan marca PDC del limite");
   s.active="pulso";s.until=System.currentTimeMillis()+5000;Bukkit.dispatchCommand(Bukkit.getConsoleSender(),"e3pulseprobe ByTrainx");
   p.teleport(new Location(world,0,81,0));p.setSneaking(false);s.active="pulso";s.until=System.currentTimeMillis()+5000;
   for(int x=-1;x<=1;x++)for(int y=-1;y<=1;y++)world.getBlockAt(x,80+y,2).setType(Material.DIAMOND_ORE);
   cancel=true;check(!p.breakBlock(world.getBlockAt(0,80,2)),"proteccion cancela bloque central");cancel=false;
   check(p.breakBlock(world.getBlockAt(0,80,2)),"pulso central valido");
   Bukkit.getScheduler().runTaskLater(this,()->{try{check(world.getBlockAt(1,80,2).getType().isAir(),"pulso rompe adyacentes mediante eventos");s.until=0;plugin.publico=true;plugin.refresh(other);check(plugin.enabled(other),"apertura E3 con E2 publico");Bukkit.dispatchCommand(Bukkit.getConsoleSender(),"arbolminero publico no");check(!plugin.enabled(other)&&!other.hasPermission("astral.arbolminero.ver"),"cierre revoca acceso");s.active="lluvia";s.until=0;plugin.save(p.getUniqueId());getLogger().info("E3 SEEDED checks="+checks+" powder="+s.powder);}catch(Throwable ex){fail(ex);}},10);
  }else{
   check(s.seeded&&s.powder>0&&s.progress>=5000100,"persistencia al reconectar");long before=s.powder;plugin.refresh(p);check(s.powder==before,"reconexion no repite semilla");check(s.active.equals("lluvia")&&s.until==0,"activa persistida sin renovar duracion");
   long start=System.nanoTime();for(int i=0;i<1000;i++)plugin.mined(p,1);long ms=(System.nanoTime()-start)/1000000;getLogger().info("E3 RESULT checks="+checks+" failures=0 events_1000_ms="+ms);
  }
 }catch(Throwable ex){fail(ex);}}
 void fail(Throwable ex){getLogger().severe("E3 FAIL "+ex);ex.printStackTrace();}
 public boolean onCommand(CommandSender s,Command c,String l,String[] a){Bukkit.getScheduler().runTask(this,()->suite(a[0]));return true;}
}'''

SCRIPT='''function rk_sumar(p: player, tipo: text, valor: number):
    stop

command /e3mineprobe <player>:
    executable by: console
    trigger:
        set {_p} to arg-1
        set {am.rank::%uuid of {_p}%} to 1
        set {_b} to block at location(90, 80, 90, world "astral_minas")
        set block at location(90, 80, 90, world "astral_minas") to coal ore
        set {_d::*} to am_drops({_b}, {_p}'s tool, {_p})
        set {_n} to 0
        loop {_d::*}:
            add item amount of loop-value to {_n}
        if {_n} is 2:
            send "E3 MINAS doubled=2" to console
        else:
            send "E3 FAIL drops=%{_n}%" to console
        am_give({_p}, {_d::*})
        astral mining count 10 for {_p}
        set {_inside} to am_can_break({_b}, {_p})
        set {_floor} to am_in_pit(location(90, 72, 90, world "astral_minas"), 1)
        if {_inside} is true:
            if {_floor} is false:
                send "E3 MINAS bounds=true false" to console

command /e3pulseprobe <player>:
    executable by: console
    trigger:
        set {_area} to am_drill_area(arg-1)
        if {_area} is 4:
            set {_tool} to arg-1's tool
            set arg-1's tool to netherite pickaxe with lore "Area de minado: 4x4"
            set {_big} to am_drill_area(arg-1)
            set arg-1's tool to {_tool}
            if {_big} is 5:
                send "E3 MINAS pulse=4 drill=5" to console
'''


def reflective_probe():
    """Inspección del estado privado sin agregar accesos de prueba al JAR entregado."""
    text=PROBE.replace('AstralArbolMinero.instance','(AstralArbolMinero)Bukkit.getPluginManager().getPlugin("AstralArbolMinero")')
    text=text.replace('plugin.states.get(p.getUniqueId())','state(plugin,p)').replace('!plugin.publico','!(Boolean)field(plugin,"publico")')
    text=text.replace('plugin.publico=true','set(plugin,"publico",true)')
    for key,expr in [('active','id'),('next','0L'),('seeded','false'),('powder','0L'),('progress','0d'),('active','"lluvia"'),('active','"pulso"'),('until','0L'),('until','System.currentTimeMillis()+10000'),('until','System.currentTimeMillis()+5000')]:
        literal=expr[:-1] if expr in ('0L','0d') else expr
        text=text.replace(f's.{key}={literal};',f'set(s,"{key}",{expr});')
    text=text.replace('s.levels','levels(s)')
    text=text.replace('s.active','((String)field(s,"active"))').replace('s.seeded','((Boolean)field(s,"seeded"))')
    for key in ('powder','spent','next','until'):text=text.replace('s.'+key,f'lng(s,"{key}")')
    text=text.replace('s.progress','dbl(s,"progress")')
    text=text.replace('plugin.rank(p,"fortuna1")','levels(s).get("fortuna1")')
    text=text.replace('plugin.eyeMarks','((java.util.Set<?>)field(plugin,"eyeMarks"))')
    text=text.replace('plugin.save(p.getUniqueId())','call(plugin,"save",new Class[]{java.util.UUID.class},p.getUniqueId())')
    return text


def verify_outputs():
    """Regresiones de entrega: conservar E1/E2, privacidad e idempotencia de regeneración."""
    import sys
    sys.path.insert(0,str(ROOT/'datapack-src'))
    from arbol_minero import menu_access
    from PIL import Image
    import io
    count=0
    for name,guide in [('principal',False),('guia_astral',True)]:
        body=(ROOT/f'build/arbol-minero/{name}.yml').read_text(encoding='utf8')
        assert menu_access(body,guide)==body,'Regeneración de menú no idempotente'
        source=yaml.safe_load((ROOT/f'build/colecciones/{name}.yml').read_text(encoding='utf8'))['items']
        target=yaml.safe_load(body)['items']
        for key,row in source.items():
            assert key in target
            for command,value in row.items():
                if command.endswith('_commands'):assert target[key][command]==value
        variants=[r for k,r in target.items() if k.endswith('_e3')]
        assert variants and all(r['view_requirement']['requirements']['e3']['permission']=='astral.arbolminero.ver' for r in variants)
        if not guide:
            for permission in (False,True):
                eligible=[r for r in target.values() if r.get('slot')==source['guia']['slot'] and
                          all(permission or x['permission']!='astral.arbolminero.ver' for x in r.get('view_requirement',{}).get('requirements',{}).values())]
                selected=min(eligible,key=lambda r:r.get('priority',10))
                assert any('sets' in c for c in selected['right_click_commands'])
                assert any('colecciones' in c for c in selected['shift_left_click_commands'])
                assert ('shift_right_click_commands' in selected)==permission
        count+=1
    with zipfile.ZipFile(ROOT/'build/arbol-minero/pack-delta.zip') as z:
        icons=[n for n in z.namelist() if n.startswith('assets/astral/textures/e3/')]
        assert len(icons)==22 and all(Image.open(io.BytesIO(z.read(n))).size==(72,72) for n in icons)
        assert all(n.startswith('assets/astral/') for n in z.namelist())
    return count+1


def run(a):
    outputs=verify_outputs()
    work=Path(tempfile.mkdtemp(prefix='e3-paper-',dir=ROOT/'.local'));server=work/'paper';server.mkdir();print('Paper aislado: '+str(work),flush=True)
    for name in ('libraries','versions','cache'):shutil.copytree(a.base/name,server/name)
    shutil.copy2(a.base/'paper.jar',server/'paper.jar');plugins=server/'plugins';plugins.mkdir()
    for name in ('mythicmobs.jar','Vault.jar','skript.jar','auraskills.jar','nightcore.jar','excellentenchants.jar'):shutil.copy2(a.base/'plugins'/name,plugins/name)
    shutil.copy2(a.limite,plugins/'AstralMinasLimite.jar')
    for source in ('colecciones/AstralColecciones.jar','arbol-minero/AstralArbolMinero.jar'):shutil.copy2(ROOT/'build'/source,plugins)
    # E2 publico en el fixture permite probar el interruptor independiente E3.
    cfg=yaml.safe_load((ROOT/'build/colecciones/catalogo.yml').read_text(encoding='utf8'));cfg['publico']=True
    folder=plugins/'AstralColecciones';folder.mkdir();(folder/'config.yml').write_text(yaml.safe_dump(cfg,allow_unicode=True),encoding='utf8')
    aura=plugins/'AuraSkills';aura.mkdir()
    for f in (a.base/'plugins/AuraSkills').glob('*.yml'):shutil.copy2(f,aura/f.name)
    scripts=plugins/'Skript/scripts';scripts.mkdir(parents=True);shutil.copy2(ROOT/'build/arbol-minero/astral_minas.sk',scripts)
    (scripts/'e3probe.sk').write_text(SCRIPT,encoding='utf8')
    # Sólo registro de encantamientos del datapack existente, sin ejecutar load/tick ajenos.
    packs=server/'world/datapacks';packs.mkdir(parents=True)
    with zipfile.ZipFile(ROOT/'build/AstralRPG-Items.zip') as src,zipfile.ZipFile(packs/'fixture.zip','w') as dest:
        for n in src.namelist():
            if n in ('data/minecraft/tags/function/load.json','data/minecraft/tags/function/tick.json'):continue
            dest.writestr(n,src.read(n))
    source=work/'ArbolProbe.java';source.write_text(reflective_probe(),encoding='utf8');deps=[*(server/'libraries').rglob('*.jar'),*plugins.glob('*.jar')]
    subprocess.run([str(a.java),'-m','jdk.compiler/com.sun.tools.javac.Main','-encoding','UTF-8','-nowarn','-classpath',os.pathsep.join(map(str,deps)),'-d',str(work),str(source)],check=True)
    with zipfile.ZipFile(plugins/'ArbolProbe.jar','w') as z:
        for p in (work/'astral').glob('ArbolProbe*.class'):z.write(p,'astral/'+p.name)
        z.writestr('plugin.yml',"name: ArbolProbe\nversion: 1\nmain: astral.ArbolProbe\napi-version: '26.1.2'\ndepend: [AstralArbolMinero]\ncommands:\n  e3probe: {}\n")
    (server/'eula.txt').write_text('eula=true\n');(server/'server.properties').write_text('server-ip=127.0.0.1\nserver-port=25648\nonline-mode=false\nlevel-name=world\nlevel-type=minecraft:flat\ngenerator-settings={"layers":[{"block":"minecraft:bedrock","height":1}],"biome":"minecraft:plains"}\ngenerate-structures=false\nspawn-protection=0\nmanagement-server-enabled=false\nview-distance=2\nsimulation-distance=2\nspawn-monsters=false\n')
    from probar_sets_armadura_paper import BOT
    (work/'bot.cjs').write_text(BOT,encoding='utf8');log=work/'paper.log';bots=[];handles=[]
    with log.open('w',encoding='utf8') as out:
        proc=subprocess.Popen([str(a.java),'-Xms512M','-Xmx2G','-jar','paper.jar','--nogui'],cwd=server,stdin=subprocess.PIPE,stdout=out,stderr=subprocess.STDOUT,text=True,encoding='utf8')
        def cmd(s):proc.stdin.write(s+'\n');proc.stdin.flush()
        def content():return re.sub(r'\x1b\[[0-9;]*m','',log.read_text(encoding='utf8',errors='replace'))
        def until(s,seconds=180):
            deadline=time.monotonic()+seconds
            while time.monotonic()<deadline:
                t=content()
                if 'E3 FAIL' in t or proc.poll() is not None:raise AssertionError(t[-10000:])
                if s in t:return
                time.sleep(.5)
            raise TimeoutError(s+'\n'+content()[-12000:])
        def connect(name):
            f=(work/(name+str(len(bots))+'.log')).open('w',encoding='utf8');handles.append(f);p=subprocess.Popen([str(a.node),str(work/'bot.cjs'),str(a.node_modules),name,'25648'],stdout=f,stderr=subprocess.STDOUT);bots.append(p);return p
        try:
            until('For help, type');cmd('skript reload all');until('All scripts loaded without errors.',60)
            owner=connect('ByTrainx');connect('Otro');until('Otro joined the game',60);until('ByTrainx joined the game',60);time.sleep(12)
            cmd('op Otro');cmd('e3probe seed');until('E3 SEEDED',60)
            for marker in ('E3 MINAS doubled=2','E3 MINAS bounds=true false','E3 MINAS pulse=4 drill=5'):until(marker,15)
            owner.terminate();owner.wait(timeout=10);until('ByTrainx left the game',20);time.sleep(1);connect('ByTrainx');time.sleep(12);cmd('e3probe reconnect');until('E3 RESULT',30)
            t=content();result=re.search(r'E3 RESULT checks=(\d+) failures=0 events_1000_ms=(\d+)',t)
            if re.search(r'Could not pass event.*AstralArbolMinero|Error occurred while enabling AstralArbolMinero',t):raise AssertionError(t[-12000:])
            report=dict(paper='26.1.2',checks=int(result[1]),output_checks=outputs,skript_checks=3,failures=0,events_1000_ms=int(result[2]),skript='Minas completo, AstralMinasLimite real y doble drop',economy='Vault real, proveedor simulado',limits=['Cliente real, reinicio remoto y protecciones del servidor pendientes'],sha256=hashlib.sha256((ROOT/'build/arbol-minero/AstralArbolMinero.jar').read_bytes()).hexdigest())
            (ROOT/'build/arbol-minero/pruebas.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8');print(json.dumps(report,ensure_ascii=False),flush=True)
        finally:
            for b in bots:
                if b.poll() is None:b.terminate()
            if proc.poll() is None:cmd('stop');proc.wait(timeout=60)
            for f in handles:f.close()


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    for name in ('java','base','node','node-modules'):ap.add_argument('--'+name,type=Path,required=True)
    ap.add_argument('--limite',type=Path,default=ROOT/'.local/renacer-minas-probe/plugins/AstralMinasLimite.jar');a=ap.parse_args()
    for k,v in vars(a).items():setattr(a,k,v.resolve())
    run(a)
