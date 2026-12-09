"""E8 en Paper real aislado, dos clientes offline y reinicio. Nunca usa el servidor remoto."""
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

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'datapack-src'))
import yaml

PROBE=r'''package astral;
import java.util.*;
import java.time.*;
import org.bukkit.*;
import org.bukkit.entity.*;
import org.bukkit.attribute.*;
import org.bukkit.event.entity.*;
import org.bukkit.event.player.*;
import org.bukkit.event.block.*;
import org.bukkit.inventory.*;
import org.bukkit.configuration.file.YamlConfiguration;
public final class E8Probe extends org.bukkit.plugin.java.JavaPlugin {
 AstralMazmods m;int checks;
 void check(boolean ok,String label){if(!ok)throw new AssertionError(label);checks++;getLogger().info("PASS "+label);}
 void later(int delay,Runnable action){Bukkit.getScheduler().runTaskLater(this,()->{try{action.run();}catch(Throwable e){getLogger().severe("E8 FAIL "+e);e.printStackTrace();}},delay);}
 Player p(){return Bukkit.getPlayerExact("ByTrainx");}Player other(){return Bukkit.getPlayerExact("Otro");}
 void cmd(String command){Bukkit.dispatchCommand(Bukkit.getConsoleSender(),command);}
 void use(Player p,int x,int y,int z,Action action){var block=p.getWorld().getBlockAt(x,y,z);var ev=new PlayerInteractEvent(p,action,null,block,org.bukkit.block.BlockFace.UP,EquipmentSlot.HAND);Bukkit.getPluginManager().callEvent(ev);}
 LivingEntity mob(boolean boss){return p().getWorld().spawn(new Location(p().getWorld(),20,80,0),Zombie.class,z->{z.setAI(false);z.addScoreboardTag("ad.probe.wave");if(boss)z.addScoreboardTag("ad.boss.scaled");z.getAttribute(Attribute.MAX_HEALTH).setBaseValue(100);z.setHealth(100);});}
 void positions(){var cfg=new YamlConfiguration();
  cfg.set("secrets.lever",Map.of("type","palanca_escondida","trigger",List.of(2,80,0),"walls",List.of()));
  cfg.set("secrets.wall",Map.of("type","pared_falsa","trigger",List.of(5,80,0),"walls",List.of(List.of(4,80,0)),"wall","minecraft:stone"));
  cfg.set("secrets.parkour",Map.of("type","cofre_parkour","trigger",List.of(7,80,0),"walls",List.of()));
  cfg.set("puzzles.levers",Map.of("type","palancas_orden","nodes",List.of(List.of(2,80,3),List.of(3,80,3)),"chest",List.of(5,80,3)));
  cfg.set("puzzles.plates",Map.of("type","placas_simultaneas","nodes",List.of(List.of(2,80,6),List.of(5,80,6)),"chest",List.of(7,80,6)));
  cfg.set("puzzles.memory",Map.of("type","memoria_bloques","nodes",List.of(List.of(2,80,9),List.of(3,80,9),List.of(4,80,9)),"start",List.of(1,80,9),"chest",List.of(7,80,9)));
  var parsed=new YamlConfiguration();try{parsed.loadFromString(cfg.saveToString());}catch(Exception e){throw new RuntimeException(e);}
  m.secrets.configs.put("mina",parsed);p().getWorld().getBlockAt(4,80,0).setType(Material.STONE);
 }
 public void onEnable(){m=(AstralMazmods)Bukkit.getPluginManager().getPlugin("AstralMazmods");}
 public boolean onCommand(org.bukkit.command.CommandSender sender,org.bukkit.command.Command c,String l,String[] args){try{
  Player p=p(),o=other();if(p==null||o==null)throw new AssertionError("clientes reales");
  if(args[0].equals("restart")){
   Bukkit.createWorld(new WorldCreator("mina").generator(new org.bukkit.generator.ChunkGenerator(){}));
   check(m.sign!=null,"cartel vuelve al cargar su mundo tras reinicio");
   check(!m.publico&&m.enabled(p)&&!m.enabled(o),"privacidad persiste");check(m.state.contains("reports."+p.getUniqueId()),"reporte persiste");check(!m.state.contains("pending."+p.getUniqueId()),"cofre consumido persiste");check(m.state.getConfigurationSection("prizes").getKeys(false).size()==2,"premios pendientes persisten");
   check(Bukkit.getWorld("mina").getBlockAt(4,80,0).getType()==Material.STONE,"pared restaurada tras reinicio");
   check(m.secrets.configs.get("mina").contains("secrets.admin_palanca_escondida"),"ubicacion admin persiste");
   getLogger().info("E8 RESULT checks="+(checks+getConfig().getInt("checks"))+" failures=0");return true;
  }
  p.setGameMode(GameMode.SURVIVAL);o.setOp(true);p.setInvulnerable(false);p.getInventory().clear();
  check(m.enabled(p)&&!m.enabled(o),"piloto excluye OP ajeno");
  check(!o.hasPermission("astral.mazmods.ver")&&p.hasPermission("astral.mazmods.ver"),"permisos de menu privados");
  check(m.papi!=null&&!m.papi.onPlaceholderRequest(p,"linea").isEmpty()&&m.papi.onPlaceholderRequest(o,"linea").isEmpty(),"TAB privado por PlaceholderAPI");
  ZoneId zone=ZoneId.of("America/Argentina/Buenos_Aires");check(AstralMazmods.weekAt(Instant.parse("2026-12-07T07:59:59Z"),zone).equals("2026-11-30"),"lunes antes de 05:00");check(AstralMazmods.weekAt(Instant.parse("2026-12-07T08:00:00Z"),zone).equals("2026-12-07"),"lunes 05:00 exacto");
  check(AstralMazmods.points(600000,600,0,3,0,60)==100,"puntaje maximo");check(AstralMazmods.grade(95)==4&&AstralMazmods.grade(85)==3&&AstralMazmods.grade(70)==2&&AstralMazmods.grade(50)==1&&AstralMazmods.grade(49)==0,"umbrales de cinco notas");
  check(AstralMazmods.points(600000,600,1,3,0,60)==90,"penaliza caidas");check(AstralMazmods.points(1200000,600,0,3,0,60)==80,"penaliza tiempo");check(AstralMazmods.points(600000,600,0,3,10,60)==95,"penaliza daño relativo");
  World w=Bukkit.createWorld(new WorldCreator("mina").generator(new org.bukkit.generator.ChunkGenerator(){}));Bukkit.createWorld(new WorldCreator("mina_2").generator(new org.bukkit.generator.ChunkGenerator(){}));
  for(int x=-2;x<25;x++)for(int z=-2;z<14;z++)w.getBlockAt(x,79,z).setType(Material.STONE);
  p.teleport(new Location(w,0,80,0));o.teleport(new Location(w,1,80,0));
  cmd("mazpuntaje inicio mina");later(4,()->{
   check(!m.runs.containsKey("mina"),"copia mixta no activa mods");o.teleport(Bukkit.getWorlds().get(0).getSpawnLocation());
   cmd("mazpuntaje inicio mina");later(4,()->test(p,o,w));
  });
 }catch(Throwable ex){getLogger().severe("E8 FAIL "+ex);ex.printStackTrace();}return true;}
 void test(Player p,Player o,World w){
  var r=m.runs.get("mina");check(r!=null&&r.members.contains(p.getUniqueId()),"inicio por AstralEstadisticas");
  var control=w.spawn(new Location(w,0,80,0),ArmorStand.class,e->e.addScoreboardTag("e8.probe.control"));
  p.addScoreboardTag("astral.e8.enjambre");cmd("execute as @e[tag=e8.probe.control] at @s run function astral:tanda2/mina/sala1/wave1");
  int queued=Bukkit.getScoreboardManager().getMainScoreboard().getObjective("ad.qm").getScore(control.getUniqueId().toString()).getScore();
  check(queued==getConfig().getInt("waveExpected"),"datapack real aumenta cola 30%");p.removeScoreboardTag("astral.e8.enjambre");control.remove();
  m.begin("infinita");check(!m.runs.containsKey("infinita"),"Infinita excluida");
  for(String affix:AstralMazmods.AFFIX){var t=new AstralMazmods.Run("mina","mina",m.week,affix,"botin_doble");t.members.add(p.getUniqueId());m.runs.put("mina",t);
   var e=mob(false);m.apply(e,t);check(t.mobs.containsKey(e.getUniqueId()),"rastrea "+affix);
   if(affix.equals("enjambre")){check(Math.abs(e.getMaxHealth()-80)<.01,"enjambre vida -20%");m.apply(e,t);check(Math.abs(e.getMaxHealth()-80)<.01,"enjambre idempotente");}
   if(affix.equals("escudados")){for(int i=1;i<=3;i++){var hit=new EntityDamageByEntityEvent(p,e,EntityDamageEvent.DamageCause.ENTITY_ATTACK,10);m.shield(hit);check(hit.getDamage()==(i<3?2:10),"combo escudo "+i);}}
   if(affix.equals("furia_jefe")){var boss=mob(true);double speed=boss.getAttribute(Attribute.MOVEMENT_SPEED).getValue();m.apply(boss,t);check(Math.abs(boss.getAttribute(Attribute.MOVEMENT_SPEED).getValue()-speed*1.25)<.001,"jefe velocidad +25%");boss.remove();}
   check(m.rareMultiplier(p)==2&&m.rareMultiplier(o)==1,"raros x2 sólo copia elegible "+affix);
   m.abort(t);check(Math.abs(e.getMaxHealth()-100)<.01,"restaura atributos "+affix);e.remove();
  }
  var swarm=new AstralMazmods.Run("mina","mina",m.week,"enjambre","prisa");swarm.members.add(p.getUniqueId());m.runs.put("mina",swarm);
  for(int n=0;n<10;n++){var e=mob(false);e.removeScoreboardTag("ad.probe.wave");e.addScoreboardTag("fosa.mob");m.apply(e,swarm);}
  check(swarm.extra.size()==3,"enjambre agrega 30% fuera de cola");check(swarm.mobs.values().stream().allMatch(e->Math.abs(e.getMaxHealth()-80)<.01),"extras conservan escala y 80% vida");
  var extraIds=new HashSet<>(swarm.extra);m.abort(swarm);check(extraIds.stream().noneMatch(id->Bukkit.getEntity(id)!=null),"abandono retira extras");for(var e:swarm.mobs.values())e.remove();
  var heal=new AstralMazmods.Run("mina","mina",m.week,"escudados","curacion_matar");heal.members.add(p.getUniqueId());m.runs.put("mina",heal);p.setHealth(10);
  var slain=mob(false);slain.setKiller(p);m.death(new EntityDeathEvent(slain,org.bukkit.damage.DamageSource.builder(org.bukkit.damage.DamageType.GENERIC).build(),new ArrayList<>()));check(Math.abs(p.getHealth()-10.6)<.01,"cura 3% al matar");slain.remove();m.abort(heal);
  m.runs.put("mina",r);positions();
  use(p,2,80,0,Action.RIGHT_CLICK_BLOCK);use(p,2,80,0,Action.RIGHT_CLICK_BLOCK);check(r.secrets.size()==1,"palanca cuenta una vez");
  use(p,5,80,0,Action.RIGHT_CLICK_BLOCK);check(r.secrets.size()==1,"pared pide apertura");
  use(p,4,80,0,Action.LEFT_CLICK_BLOCK);check(w.getBlockAt(4,80,0).getType()==Material.AIR,"pared falsa abre sin drops");
  use(p,5,80,0,Action.RIGHT_CLICK_BLOCK);use(p,7,80,0,Action.RIGHT_CLICK_BLOCK);check(r.secrets.size()==3,"tres secretos por copia");
  var copy=new AstralMazmods.Run("mina_2","mina",m.week,"escudados","prisa");check(copy.secrets.isEmpty(),"otra copia tiene conteo independiente");
  // Palancas Mastermind: combinación aleatoria por copia/entrada y conteo exacto de aciertos
  boolean[] combo=m.secrets.leverTarget(r,"levers",2);boolean anyCombo=combo[0]||combo[1];check(anyCombo,"Mastermind genera combinación no vacía");
  for(int i=0;i<2;i++)if(combo[i])use(p,2+i,80,3,Action.RIGHT_CLICK_BLOCK);
  check(r.solved.contains("levers"),"palancas Mastermind resuelve al acertar combinación");
  // Pistas de cercanía (~8 bloques, una vez por entrada)
  p.teleport(new Location(w,2.5,80.1,6.5));m.secrets.tick(r);check(r.hinted.stream().anyMatch(h->h.contains("plates")),"pista de cercanía enviada una vez por entrada");
  use(p,5,80,3,Action.RIGHT_CLICK_BLOCK);int count=p.getInventory().all(Material.DIAMOND).values().stream().mapToInt(ItemStack::getAmount).sum();use(p,5,80,3,Action.RIGHT_CLICK_BLOCK);check(count==p.getInventory().all(Material.DIAMOND).values().stream().mapToInt(ItemStack::getAmount).sum(),"cofre acertijo idempotente");
  p.teleport(new Location(w,2.5,80.1,6.5));m.secrets.tick(r);check(!r.solved.contains("plates"),"placas piden jugadores distintos");
  m.publico=true;o.teleport(new Location(w,5.5,80.1,6.5));r.members.add(o.getUniqueId());m.secrets.tick(r);check(r.solved.contains("plates"),"placas simultaneas resuelve");o.teleport(Bukkit.getWorlds().get(0).getSpawnLocation());r.members.remove(o.getUniqueId());m.publico=false;
  use(p,1,80,9,Action.RIGHT_CLICK_BLOCK);check(r.playing.contains("memory.show"),"memoria muestra secuencia");
  later(85,()->{
   check(!m.displays.views.getOrDefault(p.getUniqueId(),Map.of()).isEmpty(),"E15 memoria tiene displays");for(var d:m.displays.views.get(p.getUniqueId()).values())check(!d.isVisibleByDefault()&&p.canSee(d)&&!o.canSee(d),"E15 memoria individual");
   int[] order=m.secrets.sequence(r,"memory",3);for(int index:order)use(p,2+index,80,9,Action.RIGHT_CLICK_BLOCK);check(r.solved.contains("memory"),"memoria valida secuencia");
   p.setHealth(20);var explosion=new AstralMazmods.Run("mina","mina",m.week,"explosivos","prisa");explosion.members.add(p.getUniqueId());m.runs.put("mina",explosion);
   m.hazard(explosion,p.getLocation(),1,1);check(p.getHealth()==20,"explosion tiene aviso antes del daño");
   later(25,()->{check(p.getHealth()<20,"explosion hiere tras aviso");m.abort(explosion);m.runs.put("mina",r);m.secrets.restore(r);check(w.getBlockAt(4,80,0).getType()==Material.STONE,"pared vuelve al reiniciar copia");
    m.open(p);check(p.getOpenInventory().getTopInventory().getSize()==54,"menu 6 filas con arte existente");
    var ev=new org.bukkit.event.inventory.InventoryClickEvent(p.getOpenInventory(),org.bukkit.event.inventory.InventoryType.SlotType.CONTAINER,10,org.bukkit.event.inventory.ClickType.NUMBER_KEY,org.bukkit.event.inventory.InventoryAction.HOTBAR_SWAP,0);Bukkit.getPluginManager().callEvent(ev);check(ev.isCancelled(),"menu bloquea hotbar");p.closeInventory();
    cmd("astralstats muerte ByTrainx");cmd("mazpuntaje fin mina");later(3,()->{check(m.state.getInt("reports."+p.getUniqueId()+".falls")==1,"caidas vienen de Estadisticas");check(m.state.getInt("reports."+p.getUniqueId()+".secrets")==3,"secretos entran en reporte");
    int expected=Math.min(6,m.state.getInt("reports."+p.getUniqueId()+".grade")+3);check(Bukkit.getScoreboardManager().getMainScoreboard().getObjective("astral.nota").getScore(p.getName()).getScore()==expected,"nota E8 llega al cofre Skript");
    check(m.state.contains("pending."+p.getUniqueId()),"cofre extra pendiente");cmd("e8quiet");cmd("astralcofre ByTrainx mina");check(!m.state.contains("pending."+p.getUniqueId()),"cofre extra consumido por cobro real");int inv=p.getInventory().all(Material.DIAMOND).values().stream().mapToInt(ItemStack::getAmount).sum();cmd("astralcofre ByTrainx mina");check(inv==p.getInventory().all(Material.DIAMOND).values().stream().mapToInt(ItemStack::getAmount).sum(),"no duplica extra");
    String wk="2026-11-30",a=p.getUniqueId().toString(),b=o.getUniqueId().toString();m.state.createSection("rank."+wk+".mina."+a,Map.of("grade",4,"millis",90000));m.state.createSection("rank."+wk+".mina."+b,Map.of("grade",3,"millis",1000));check(m.top(wk,"mina").getFirst().equals(a),"nota manda sobre tiempo");m.state.set("rank."+wk+".mina."+b+".grade",4);check(m.top(wk,"mina").getFirst().equals(b),"tiempo desempata misma nota");m.closeWeek(wk);m.closeWeek(wk);check(m.state.getConfigurationSection("prizes").getKeys(false).size()==2,"cierre semanal idempotente y offline");
    m.prizes(p);check(m.state.getInt("prizes."+wk+"_mina_2.next")==m.getConfig().getStringList("rewards.2").size(),"premio semanal avanza todos los pasos");int awarded=p.getInventory().all(Material.DIAMOND).values().stream().mapToInt(ItemStack::getAmount).sum();m.prizes(p);check(awarded==p.getInventory().all(Material.DIAMOND).values().stream().mapToInt(ItemStack::getAmount).sum(),"premio semanal no se repite");
    m.save();m.onCommand(Bukkit.getConsoleSender(),m.getCommand("mazmods"),"mazmods",new String[]{"publico","si"});check(m.enabled(o),"publico si abre");m.onCommand(Bukkit.getConsoleSender(),m.getCommand("mazmods"),"mazmods",new String[]{"publico","no"});check(!m.enabled(o),"publico no cierra");
    p.setOp(true);m.secrets.command(p,"secreto",new String[]{"poner","mina","palanca_escondida"});check(m.secrets.configs.get("mina").contains("secrets.admin_palanca_escondida"),"admin registra origen de prefab");
    m.onCommand(p,m.getCommand("mazmods"),"mazmods",new String[]{"cartel"});check(m.sign!=null&&!m.sign.isVisibleByDefault()&&p.canSee(m.sign)&&!o.canSee(m.sign),"cartel oculto para otra cuenta");
    var prisa=new AstralMazmods.Run("mina","mina",m.week,"tormenta","prisa");prisa.members.add(p.getUniqueId());m.runs.put("mina",prisa);m.pulse();check(p.hasPotionEffect(org.bukkit.potion.PotionEffectType.HASTE),"prisa en partida elegible");m.abort(prisa);
    getConfig().set("checks",checks);saveConfig();getLogger().info("E8 SEEDED checks="+checks);
    });
   });
  });
 }
}'''

DRIVER='''package fixture;
public final class E8Driver extends org.bukkit.plugin.java.JavaPlugin {
 public void onEnable(){try{
  var host=org.bukkit.Bukkit.getPluginManager().getPlugin("AstralMazmods");
  var cls=Class.forName("astral.E8Probe",true,host.getClass().getClassLoader());
  getCommand("e8probe").setExecutor((org.bukkit.command.CommandExecutor)cls.getConstructor(org.bukkit.plugin.java.JavaPlugin.class).newInstance(this));
 }catch(Exception e){throw new RuntimeException(e);}}
}'''


def verify_outputs():
    from mazmods import config,menu_access,wave_hook
    cfg=config();assert not cfg['publico'] and len(cfg['dungeons'])==7 and 'santuario' not in cfg['dungeons']
    assert all(len(d['secrets'])==3 for k,d in cfg['dungeons'].items() if k not in ('fosa','nave','santuario'))
    assert all(not w.startswith('infinita') for d in cfg['dungeons'].values() for w in d['worlds'])
    for name in ('principal','guia_astral','guia_astral_n'):
        if name=='guia_astral_n' and not (ROOT/f'build/accesorios/{name}.yml').exists():
            assert not (ROOT/f'build/mazmods/{name}.yml').exists()
            continue
        body=(ROOT/f'build/mazmods/{name}.yml').read_text(encoding='utf8');assert body==menu_access(body)
        data=yaml.safe_load(body);new=data['items']['e8_mazmods'];slot=new['slot'];assert all(v.get('slot')!=slot and slot not in v.get('slots',[]) for k,v in data['items'].items() if k!='e8_mazmods')
    with zipfile.ZipFile(ROOT/'build/mazmods/zzzzzzzz-AstralRPG-E8.zip') as z:
        waves=[n for n in z.namelist() if n.endswith('.mcfunction')];assert len(waves)>20
        assert all('ad.qm *= #e8' in z.read(n).decode() for n in waves)
    with zipfile.ZipFile(ROOT/'build/mazmods/pack-delta.zip') as z:
        assert 'pack.mcmeta' not in z.namelist();assert len([n for n in z.namelist() if n.endswith('.png')])>=20;assert 'assets/astral/items/items_expansion/acertijo_memoria_activa.json' in z.namelist()
    from preparar_mazmods_final import merge
    base=ROOT/'build/AstralRPG-Textures.zip';combined=merge(base,hashlib.sha1(base.read_bytes()).hexdigest(),ROOT/'build/mazmods/pack-delta.zip')
    with zipfile.ZipFile(base) as z:assert all(combined[n]==z.read(n) for n in z.namelist() if n!='assets/minecraft/font/default.json')
    return 12


def run(a):
    outputs=verify_outputs();work=Path(tempfile.mkdtemp(prefix='e8-paper-',dir=ROOT/'.local'));server=work/'paper';server.mkdir()
    print('Servidor aislado:',work,flush=True)
    for name in ('libraries','versions','cache'):shutil.copytree(a.base/name,server/name,copy_function=shutil.copyfile)
    shutil.copyfile(a.base/'paper.jar',server/'paper.jar');plugins=server/'plugins';plugins.mkdir()
    for name in ('AstralMazmods','AstralEstadisticas'):shutil.copyfile(ROOT/f'build/mazmods/{name}.jar',plugins/(name+'.jar'))
    with zipfile.ZipFile(ROOT/'build/mazmods/zzzzzzzz-AstralRPG-E8.zip') as z:
        wave=z.read('data/astral/function/tanda2/mina/sala1/wave1.mcfunction').decode()
        base_count=int(re.search(r'scoreboard players set @s ad.qm (\d+)',wave).group(1));wave_expected=(base_count*130+99)//100
    for name in ('skript.jar','Vault.jar','EssentialsX.jar'):shutil.copyfile(a.base/'plugins'/name,plugins/name)
    papi=next((p for p in (a.base/'plugins').glob('*.jar') if 'placeholder' in p.name.lower()),ROOT/'.local/party-probe/paper/plugins/placeholderapi.jar')
    shutil.copyfile(papi,plugins/'PlaceholderAPI.jar')
    scripts=plugins/'Skript/scripts';scripts.mkdir(parents=True)
    (scripts/'e8fixture.sk').write_text('function renmaz_tier(w: text, t: number) :: number:\n    return {_t}\n\ncommand /e8quiet:\n    executable by: console\n    trigger:\n        set {_p} to "ByTrainx" parsed as player\n        pz_especial({_p}, 2, "Prueba_E8_PRIVADA")\n'+''.join(f'\ncommand /{name} <text>:\n    executable by: console\n    trigger:\n        stop\n' for name in ['astralgema','lp','crates']),encoding='utf8')
    shutil.copyfile(ROOT/'build/mazmods/astral_puntaje.sk',scripts/'astral_puntaje.sk')
    # El probe se carga con el classloader del plugin para revisar internals sin exponerlos como API pública.
    probe=PROBE.replace('extends org.bukkit.plugin.java.JavaPlugin','implements org.bukkit.command.CommandExecutor')
    probe=probe.replace('AstralMazmods m;int checks;', '''AstralMazmods m;int checks;org.bukkit.plugin.java.JavaPlugin host;
 public E8Probe(org.bukkit.plugin.java.JavaPlugin host){this.host=host;m=(AstralMazmods)Bukkit.getPluginManager().getPlugin("AstralMazmods");}
 java.util.logging.Logger getLogger(){return host.getLogger();}org.bukkit.configuration.file.FileConfiguration getConfig(){return host.getConfig();}void saveConfig(){host.saveConfig();}''')
    probe=probe.replace('runTaskLater(this,','runTaskLater(host,')
    src=work/'E8Probe.java';src.write_text(probe,encoding='utf8');driver=work/'E8Driver.java';driver.write_text(DRIVER,encoding='utf8')
    deps=[*server.joinpath('libraries').rglob('*.jar'),*server.joinpath('versions').rglob('*.jar'),*plugins.glob('*.jar')]
    subprocess.run([str(a.java),'-m','jdk.compiler/com.sun.tools.javac.Main','-encoding','UTF-8','-nowarn','-classpath',os.pathsep.join(map(str,deps)),'-d',str(work),str(src),str(driver)],check=True)
    with zipfile.ZipFile(plugins/'AstralMazmods.jar','a') as z:
        for file in (work/'astral').glob('E8Probe*.class'):z.write(file,file.relative_to(work).as_posix())
    with zipfile.ZipFile(plugins/'E8Probe.jar','w') as z:
        z.write(work/'fixture/E8Driver.class','fixture/E8Driver.class')
        z.writestr('plugin.yml',"name: E8Probe\nversion: 1\nmain: fixture.E8Driver\napi-version: '26.1.2'\ndepend: [AstralMazmods, AstralEstadisticas]\ncommands:\n  e8probe: {}\n");z.writestr('config.yml',f'waveExpected: {wave_expected}\n')
    (server/'eula.txt').write_text('eula=true\n');(server/'server.properties').write_text('server-ip=127.0.0.1\nserver-port=25658\nonline-mode=false\nlevel-name=world\nlevel-type=minecraft:flat\ngenerator-settings={"layers":[{"block":"minecraft:bedrock","height":1}],"biome":"minecraft:plains"}\ngenerate-structures=false\nspawn-protection=0\nmanagement-server-enabled=false\nview-distance=2\nsimulation-distance=2\nspawn-monsters=false\n')
    dp=server/'world/datapacks/e8-fixture';dp.mkdir(parents=True);(dp/'pack.mcmeta').write_text(json.dumps({'pack':{'description':'Test fixture E8','min_format':[101,1],'max_format':[101,1]}}))
    shutil.copyfile(ROOT/'build/mazmods/zzzzzzzz-AstralRPG-E8.zip',dp.parent/'zzzzzzzz-AstralRPG-E8.zip')
    load=dp/'data/astral/function/e8fixture/load.mcfunction';load.parent.mkdir(parents=True)
    objectives=['ad.party','ad.n','ad.i','ad.clock','ad.alive','ad.q','ad.qm','ad.w','ad.spawn','ad.point','ad.jefesduros']
    load.write_text('\n'.join(f'scoreboard objectives add {name} dummy' for name in objectives)+'\n')
    loadtag=dp/'data/minecraft/tags/function/load.json';loadtag.parent.mkdir(parents=True);loadtag.write_text(json.dumps(dict(values=['astral:e8fixture/load'])))
    import economia as E
    from mazmods import config
    ids={'gema_luminica','cristal_refinado','gema_luminica_perfecta','chispa_astral'}
    for tier in range(1,11):
        ids.update(row[0] for row in E.pool(tier) if row[1]);ids.update(E.equipo(tier))
    ids.update(match.group(1) for commands in config()['rewards'].values() for command in commands if (match:=re.search(r'loot astral:item/(\w+)',command)))
    for id in ids:
        file=dp/f'data/astral/loot_table/item/{id}.json';file.parent.mkdir(parents=True,exist_ok=True);file.write_text(json.dumps({'pools':[{'rolls':1,'entries':[{'type':'minecraft:item','name':'minecraft:diamond'}]}]}))
    (load.parent.parent/'xp').mkdir(exist_ok=True);(load.parent.parent/'xp/cofre.mcfunction').write_text('# Fixture: XP ajena a E8\n')
    from probar_sets_armadura_paper import BOT
    BOT+='\nc.on("system_chat",m=>console.log(JSON.stringify(m.content)));\n'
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
                    if 'E8 FAIL' in t or proc.poll() is not None:raise AssertionError(t[-16000:])
                    if s in t:return
                    time.sleep(.5)
                raise TimeoutError(s+'\n'+content()[-16000:])
            try:
                until('For help, type')
                cmd('skript:skript reload astral_puntaje');until('Successfully reloaded astral_puntaje',60)
                if phase=='restart':cmd('minecraft:execute in minecraft:overworld run say E8_RESTART')
                for name in ('ByTrainx','Otro'):
                    f=(work/(name+phase+'.log')).open('w',encoding='utf8');handles.append(f);bots.append(subprocess.Popen([str(a.node),str(work/'bot.cjs'),str(a.node_modules),name,'25658'],stdout=f,stderr=subprocess.STDOUT))
                until('Otro joined the game',60);until('ByTrainx joined the game',60);time.sleep(5)
                cmd('e8probe '+phase);until('E8 SEEDED' if phase=='seed' else 'E8 RESULT',60)
                text=content();assert not re.search('Could not pass event.*Astral|Error occurred while enabling Astral|Falló integración E8|Task .*AstralMazmods.*generated an exception|encountered an error while executing',text)
                if phase=='seed':
                    time.sleep(.5)
                    assert 'Prueba_E8_PRIVADA' in (work/'ByTrainxseed.log').read_text(encoding='utf8',errors='replace')
                    assert 'Prueba_E8_PRIVADA' not in (work/'Otroseed.log').read_text(encoding='utf8',errors='replace')
                total+=len(re.findall(r'\[E8Probe\] PASS ',text))
            finally:
                for b in bots:
                    if b.poll() is None:b.terminate()
                if proc.poll() is None:cmd('stop');proc.wait(timeout=60)
                for f in handles:f.close()
    report=dict(paper='26.1.2',java=25,runtime_checks=total,output_checks=outputs,skript_checks=2,privacy_chat_checks=1,failures=0,restart=True,clients=2,
        economy='Essentials/Vault real',limits=['Sin cliente visual ni consola remota','Prefabs no aplicados en mapas reales','Prueba aislada sin MythicMobs/E7 completos','CrazyCrates/LuckPerms/Gemas y tablas de loot simulados'],
        sha256={n:hashlib.sha256((ROOT/'build/mazmods'/n).read_bytes()).hexdigest() for n in ('AstralMazmods.jar','AstralEstadisticas.jar','AstralRaros.jar')})
    (ROOT/'build/mazmods/pruebas.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8');print(json.dumps(report),flush=True)


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    for name in ('java','base','node','node-modules'):ap.add_argument('--'+name,type=Path,required=True)
    a=ap.parse_args()
    for k,v in vars(a).items():setattr(a,k,v.resolve())
    run(a)
