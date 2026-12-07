"""Ensayo E2 en Paper aislado: nunca conecta al servidor remoto."""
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

ROOT=Path(__file__).resolve().parents[1]
PROBE=r'''package astraltest;
import astral.AstralColecciones;
import org.bukkit.*;
import org.bukkit.attribute.Attribute;
import org.bukkit.command.*;
import org.bukkit.entity.*;
import org.bukkit.event.*;
import org.bukkit.event.entity.*;
import org.bukkit.event.player.*;
import org.bukkit.plugin.java.JavaPlugin;
import org.bukkit.scoreboard.Criteria;
import java.util.*;
public class ColeccionesProbe extends JavaPlugin implements Listener {
 int checks=0;boolean cancel;double money;
 void check(boolean ok,String name){if(!ok)throw new AssertionError(name);checks++;}
 Player p(){return Bukkit.getPlayerExact("ByTrainx");}
 EntityDamageByEntityEvent hit(Entity from,Entity to){return new EntityDamageByEntityEvent(from,to,EntityDamageEvent.DamageCause.ENTITY_ATTACK,org.bukkit.damage.DamageSource.builder(org.bukkit.damage.DamageType.PLAYER_ATTACK).withCausingEntity(from).withDirectEntity(from).build(),100);}
 public void onEnable(){Bukkit.getPluginManager().registerEvents(this,this);
  var economy=(net.milkbowl.vault.economy.Economy)java.lang.reflect.Proxy.newProxyInstance(getClassLoader(),new Class[]{net.milkbowl.vault.economy.Economy.class},(obj,m,args)->{
   if(m.getName().equals("depositPlayer")){double amount=(Double)args[args.length-1];money+=amount;return new net.milkbowl.vault.economy.EconomyResponse(amount,money,net.milkbowl.vault.economy.EconomyResponse.ResponseType.SUCCESS,"");}
   if(m.getReturnType()==boolean.class)return true;if(m.getReturnType()==double.class)return money;if(m.getReturnType()==int.class)return 0;if(m.getReturnType()==String.class)return "Prueba E2";return null;});
  Bukkit.getServicesManager().register(net.milkbowl.vault.economy.Economy.class,economy,this,org.bukkit.plugin.ServicePriority.Highest);
 }
 @EventHandler(priority=EventPriority.LOWEST) public void cancel(EntityDamageByEntityEvent e){if(cancel)e.setCancelled(true);}
 Zombie zombie(){var z=p().getWorld().spawn(p().getLocation(),Zombie.class);z.setAI(false);z.setSilent(true);z.getAttribute(Attribute.MAX_HEALTH).setBaseValue(1000);z.setHealth(1000);return z;}
 void suite(String action){try{
  Player p=p(),other=Bukkit.getPlayerExact("Otro");var plugin=(AstralColecciones)Bukkit.getPluginManager().getPlugin("AstralColecciones");
  if(action.equals("seed")){
   p.setStatistic(Statistic.MINE_BLOCK,Material.DIAMOND_ORE,23);p.setStatistic(Statistic.MINE_BLOCK,Material.DEEPSLATE_DIAMOND_ORE,7);
   p.setStatistic(Statistic.PICKUP,Material.BONE,55);p.setStatistic(Statistic.KILL_ENTITY,EntityType.ZOMBIE,100);
   p.setStatistic(Statistic.FISH_CAUGHT,12);
   // Limpiar sólo los marcadores de este jugador del fixture para simular primer ingreso con estadísticas previas.
   var f=plugin.getClass().getDeclaredField("states");f.setAccessible(true);Object s=((Map<?,?>)f.get(plugin)).get(p.getUniqueId());
   var marks=s.getClass().getDeclaredField("seeded");marks.setAccessible(true);((Set<?>)marks.get(s)).clear();
   plugin.seed(p);
   check(AstralColecciones.count(p,"diamond")==30,"siembra suma variantes de mena");
   check(AstralColecciones.count(p,"bone")==55,"siembra pickup");check(AstralColecciones.count(p,"capturas")==12,"siembra pesca");
   check(AstralColecciones.count(p,"vanilla_zombie")==100,"siembra bajas");
   check(AstralColecciones.level(p,"vanilla_zombie")==4,"nivel bestiario");plugin.seed(p);check(AstralColecciones.count(p,"diamond")==30,"semilla idempotente");
   check(!AstralColecciones.add(other,"diamond",50),"privado bloquea API");
   check(p.hasPermission("astral.colecciones.ver")&&!other.hasPermission("astral.colecciones.ver"),"permiso privado");
   Bukkit.dispatchCommand(other,"colecciones publico si");check(!other.hasPermission("astral.colecciones.ver"),"sin admin no abre");
   // Deltas reales del evento no vuelven a leer el total histórico.
   Bukkit.getPluginManager().callEvent(new PlayerStatisticIncrementEvent(p,Statistic.MINE_BLOCK,23,24,Material.DIAMOND_ORE));
   check(AstralColecciones.count(p,"diamond")==31,"delta vivo una vez");
   var canceled=new PlayerStatisticIncrementEvent(p,Statistic.MINE_BLOCK,24,25,Material.DIAMOND_ORE);canceled.setCancelled(true);Bukkit.getPluginManager().callEvent(canceled);
   check(AstralColecciones.count(p,"diamond")==31,"evento cancelado no suma");
   long start=System.nanoTime();for(int i=0;i<1000;i++)Bukkit.getPluginManager().callEvent(new PlayerStatisticIncrementEvent(p,Statistic.MINE_BLOCK,24+i,25+i,Material.DIAMOND_ORE));
   long ms=(System.nanoTime()-start)/1000000;check(AstralColecciones.count(p,"diamond")==1031,"1000 eventos sin pérdida");check(ms<1000,"1000 eventos menos de 1 segundo");getLogger().info("E2 PERF 1000_events_ms="+ms);
   var z=zombie();var hit=hit(p,z);Bukkit.getPluginManager().callEvent(hit);check(Math.abs(hit.getDamage()-104)<.001,"bonus de daño +4%: "+hit.getDamage());
   var sb=Bukkit.getScoreboardManager().getMainScoreboard();var def=sb.getObjective("astraldef");if(def==null)def=sb.registerNewObjective("astraldef",Criteria.DUMMY,net.kyori.adventure.text.Component.text("Defensa"));def.getScore(p.getName()).setScore(500);
   var incoming=hit(z,p);Bukkit.getPluginManager().callEvent(incoming);
   check(Math.abs(incoming.getDamage()-100*600d/620)<.001,"Defensa Hypixel +4%");
   cancel=true;var blocked=hit(p,z);Bukkit.getPluginManager().callEvent(blocked);cancel=false;
   check(blocked.isCancelled()&&blocked.getDamage()==100,"daño cancelado intacto");
   z.setKiller(p);Bukkit.getPluginManager().callEvent(new EntityDeathEvent(z,org.bukkit.damage.DamageSource.builder(org.bukkit.damage.DamageType.PLAYER_ATTACK).withCausingEntity(p).withDirectEntity(p).build(),new ArrayList<>(),0));check(AstralColecciones.count(p,"vanilla_zombie")==101,"muerte suma una baja");z.remove();
   // Identidad real MythicMobs y aislamiento del tipo vanilla.
   var mm=io.lumine.mythic.bukkit.MythicBukkit.inst();var custom=mm.getAPIHelper().spawnMythicMob("astral_e2_prueba",p.getLocation());
   ((LivingEntity)custom).setKiller(p);
   var first=hit(p,custom);Bukkit.getPluginManager().callEvent(first);check(first.getDamage()==100,"custom sin bonus vanilla");
   Bukkit.getPluginManager().callEvent(new EntityDeathEvent((LivingEntity)custom,org.bukkit.damage.DamageSource.builder(org.bukkit.damage.DamageType.PLAYER_ATTACK).withCausingEntity(p).withDirectEntity(p).build(),new ArrayList<>(),0));check(AstralColecciones.count(p,"mythic_astral_e2_prueba")==1,"Mythic ID interno");custom.remove();
   Bukkit.dispatchCommand(Bukkit.getConsoleSender(),"colecciones ranking ByTrainx minas semilla 600");
   Bukkit.dispatchCommand(Bukkit.getConsoleSender(),"colecciones ranking ByTrainx minas semilla 600");
   Bukkit.dispatchCommand(Bukkit.getConsoleSender(),"colecciones ranking ByTrainx minas sumar 2");check(AstralColecciones.count(p,"minas_astrales")==602,"ranking semilla única + delta");
   Bukkit.dispatchCommand(p,"colecciones");check(p.getOpenInventory().getTopInventory().getSize()==54,"menu abre");check(money==4100,"premios por nivel exactos: "+money);
   Bukkit.dispatchCommand(p,"colecciones");check(money==4100,"abrir dos veces no repaga");
   plugin.open(p,"mineria",0);check(p.getOpenInventory().getTopInventory().getItem(9)!=null,"categoría con progreso");p.closeInventory();
   Bukkit.dispatchCommand(Bukkit.getConsoleSender(),"colecciones publico si");check(other.hasPermission("astral.colecciones.ver"),"interruptor público");check(AstralColecciones.add(other,"diamond",1),"API pública");
   Bukkit.dispatchCommand(Bukkit.getConsoleSender(),"colecciones publico no");check(!other.hasPermission("astral.colecciones.ver"),"cierre público");
   AstralColecciones.add(p,"vanilla_zombie",100000);var cap=hit(p,zombie());Bukkit.getPluginManager().callEvent(cap);check(Math.abs(cap.getDamage()-115)<.001,"tope daño 15%");
   check(!plugin.getConfig().getBoolean("publico"),"cierre se persiste");
   getLogger().info("E2 SEEDED checks="+checks);
  }else{
   check(AstralColecciones.count(p,"diamond")==1031,"reconexión conserva contador exacto");check(AstralColecciones.count(p,"minas_astrales")==602,"reconexión conserva ranking");
   check(AstralColecciones.count(p,"mythic_astral_e2_prueba")==1,"persistencia custom");
   plugin.seed(p);check(AstralColecciones.count(p,"diamond")==1031,"reconexión no duplica retroactivo");
   Bukkit.dispatchCommand(p,"colecciones");check(money==4100,"reconexión no duplica pago");
   getLogger().info("E2 RESULT checks="+checks+" failures=0");
  }
 }catch(Throwable ex){getLogger().severe("E2 FAIL "+ex);ex.printStackTrace();}}
 public boolean onCommand(CommandSender s,Command c,String l,String[] a){Bukkit.getScheduler().runTask(this,()->suite(a[0]));return true;}
}'''


def run(a):
    work=Path(tempfile.mkdtemp(prefix='e2-paper-',dir=ROOT/'.local'));server=work/'paper';server.mkdir()
    print('Paper aislado: '+str(work),flush=True)
    for name in ('libraries','versions','cache'):shutil.copytree(a.base/name,server/name)
    shutil.copy2(a.base/'paper.jar',server/'paper.jar');plugins=server/'plugins';plugins.mkdir()
    for name in ('mythicmobs.jar','Vault.jar','skript.jar'):shutil.copy2(a.base/'plugins'/name,plugins/name)
    shutil.copy2(ROOT/'build/colecciones/AstralColecciones.jar',plugins)
    # Agregar un ID de prueba sólo en la copia del servidor, nunca en el JAR entregable.
    import yaml
    cfg=yaml.safe_load((ROOT/'build/colecciones/catalogo.yml').read_text(encoding='utf8'))
    cfg['bestiary']['mythic_astral_e2_prueba']={'name':'Prueba','internal':'astral_e2_prueba'}
    pc=plugins/'AstralColecciones';pc.mkdir();(pc/'config.yml').write_text(yaml.safe_dump(cfg,allow_unicode=True),encoding='utf8')
    mm=plugins/'MythicMobs/mobs';mm.mkdir(parents=True);(mm/'e2.yml').write_text('astral_e2_prueba:\n  Type: ZOMBIE\n  Health: 100\n  Options:\n    PreventOtherDrops: true\n    Silent: true\n')
    scripts=plugins/'Skript/scripts';scripts.mkdir(parents=True)
    ranking=(ROOT/'build/colecciones/astral_rankings.sk').read_text(encoding='utf8')
    hook=ranking.split('function rk_sumar(p: player, r: text, n: number):',1)[1].split('# Lo llama astral_renacimiento',1)[0]
    (scripts/'e2_ranking.sk').write_text('function rk_sumar(p: player, r: text, n: number):'+hook+'\non join:\n    set {astral.rk.sem::minas::%uuid of player%} to 600\n',encoding='utf8')
    shutil.copy2(ROOT/'build/colecciones/astral_colecciones.sk',scripts)
    source=work/'ColeccionesProbe.java';source.write_text(PROBE,encoding='utf8')
    deps=[*server.joinpath('libraries').rglob('*.jar'),*plugins.glob('*.jar')]
    subprocess.run([str(a.java),'-m','jdk.compiler/com.sun.tools.javac.Main','-encoding','UTF-8','-nowarn','-classpath',os.pathsep.join(map(str,deps)),'-d',str(work),str(source)],check=True)
    with zipfile.ZipFile(plugins/'ColeccionesProbe.jar','w') as z:
        for p in (work/'astraltest').glob('*.class'):z.write(p,'astraltest/'+p.name)
        z.writestr('plugin.yml',"name: ColeccionesProbe\nversion: 1\nmain: astraltest.ColeccionesProbe\napi-version: '26.1.2'\ndepend: [AstralColecciones, MythicMobs, Vault, Skript]\ncommands:\n  e2probe: {}\n")
    (server/'eula.txt').write_text('eula=true\n')
    (server/'server.properties').write_text('server-ip=127.0.0.1\nserver-port=25644\nonline-mode=false\nlevel-name=world\nlevel-type=minecraft:flat\ngenerator-settings={"layers":[{"block":"minecraft:bedrock","height":1},{"block":"minecraft:dirt","height":3}],"biome":"minecraft:plains"}\ngenerate-structures=false\nspawn-protection=0\nmanagement-server-enabled=false\nview-distance=2\nsimulation-distance=2\nspawn-monsters=false\n')
    from probar_sets_armadura_paper import BOT
    (work/'bot.cjs').write_text(BOT,encoding='utf8')
    log=work/'paper.log';bots=[];handles=[]
    with log.open('w',encoding='utf8') as out:
        proc=subprocess.Popen([str(a.java),'-Xms512M','-Xmx2G','-jar','paper.jar','--nogui'],cwd=server,stdin=subprocess.PIPE,stdout=out,stderr=subprocess.STDOUT,text=True,encoding='utf8')
        def cmd(s):proc.stdin.write(s+'\n');proc.stdin.flush()
        def content():return re.sub(r'\x1b\[[0-9;]*m','',log.read_text(encoding='utf8',errors='replace'))
        def until(s,seconds=180):
            deadline=time.monotonic()+seconds
            while time.monotonic()<deadline:
                text=content()
                if 'E2 FAIL' in text or proc.poll() is not None:raise AssertionError(text[-9000:])
                if s in text:return
                time.sleep(.5)
            raise TimeoutError(s+'\n'+content()[-9000:])
        def connect(name):
            f=(work/(name+str(len(bots))+'.log')).open('w',encoding='utf8');handles.append(f)
            p=subprocess.Popen([str(a.node),str(work/'bot.cjs'),str(a.node_modules),name,'25644'],stdout=f,stderr=subprocess.STDOUT);bots.append(p);return p
        try:
            until('For help, type');owner=connect('ByTrainx');connect('Otro');until('Otro joined the game',60);until('ByTrainx joined the game',60);time.sleep(3)
            cmd('op ByTrainx');cmd('e2probe seed');until('E2 SEEDED',60)
            owner.terminate();owner.wait(timeout=10);until('ByTrainx left the game',20);time.sleep(1);connect('ByTrainx');time.sleep(5)
            cmd('e2probe reconnect');until('E2 RESULT',30)
            result=re.search(r'E2 RESULT checks=(\d+) failures=0',content());perf=re.search(r'1000_events_ms=(\d+)',content())
            if 'All scripts loaded without errors.' not in content() or re.search(r'Line \d+:.*e2_|Could not pass event.*AstralColecciones|\[AstralColecciones\].*(?:WARN|ERROR)',content()):raise AssertionError(content()[-12000:])
            report=dict(paper='26.1.2',checks=int(result[1]),failures=0,events_1000_ms=int(perf[1]),economy='Vault real, proveedor simulado',skript='Puente e2 y función rk_sumar generados cargados',limits=['Cliente real y conjunto remoto pendientes'],sha256=hashlib.sha256((ROOT/'build/colecciones/AstralColecciones.jar').read_bytes()).hexdigest())
            print(json.dumps(report,ensure_ascii=False),flush=True)
            (ROOT/'build/colecciones/pruebas.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
        finally:
            for bot in bots:
                if bot.poll() is None:bot.terminate()
            if proc.poll() is None:cmd('stop');proc.wait(timeout=60)
            for f in handles:f.close()


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    for arg in ('java','base','node','node-modules'):ap.add_argument('--'+arg,type=Path,required=True)
    a=ap.parse_args()
    for k,v in vars(a).items():setattr(a,k,v.resolve())
    run(a)
