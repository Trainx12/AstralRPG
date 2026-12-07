"""E1 en Paper real con dos clientes offline. Siempre crea un servidor temporal nuevo en .local.

python tools/probar_sets_armadura_paper.py --java <java25> --base .local/testsrv
  --node <node.exe> --node-modules .local/asw-test/node_modules
No toca el servidor remoto ni borra carpetas existentes. El proveedor económico es un doble de prueba.
"""
import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import zipfile
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'datapack-src'))

PROBE = r'''package astraltest;
import java.util.*; import java.lang.reflect.*;
import org.bukkit.*; import org.bukkit.entity.*; import org.bukkit.inventory.*; import org.bukkit.attribute.*;
import org.bukkit.persistence.PersistentDataType;
import net.kyori.adventure.text.Component;
public final class SetsProbe extends org.bukkit.plugin.java.JavaPlugin implements org.bukkit.event.Listener {
 int checks=0; double money=1e8; boolean cancel=false; int damageEvents=0;
 org.bukkit.plugin.Plugin sets;
 public void onEnable() {
   saveDefaultConfig(); sets=Bukkit.getPluginManager().getPlugin("AstralSets");
   Bukkit.getPluginManager().registerEvents(this,this);
   try {
    Class api=Class.forName("net.milkbowl.vault.economy.Economy");
    Object proxy=Proxy.newProxyInstance(api.getClassLoader(),new Class[]{api},(o,m,a)-> {
     if(m.getName().equals("toString") || m.getName().equals("getName")) return "E1TestEconomy";
     if(m.getName().equals("isEnabled") || m.getName().equals("hasAccount")) return true;
     if(m.getName().equals("getBalance")) return money;
     if(m.getName().equals("has")) return money>=((Number)a[a.length-1]).doubleValue();
     if(m.getName().equals("withdrawPlayer")) {
      double amount=((Number)a[a.length-1]).doubleValue(); boolean ok=money>=amount; if(ok)money-=amount;
      Class rt=Class.forName("net.milkbowl.vault.economy.EconomyResponse$ResponseType");
      return Class.forName("net.milkbowl.vault.economy.EconomyResponse").getConstructor(double.class,double.class,rt,String.class)
       .newInstance(ok?amount:0,money,Enum.valueOf(rt,ok?"SUCCESS":"FAILURE"),ok?null:"No money");
     }
     if(m.getReturnType()==boolean.class)return false;
     if(m.getReturnType()==double.class)return 0d;
     if(m.getReturnType()==int.class)return 0;
     return null;
    });
    Bukkit.getServicesManager().register(api,proxy,this,org.bukkit.plugin.ServicePriority.Highest);
   } catch(Exception ex){throw new RuntimeException(ex);}
 }
 @org.bukkit.event.EventHandler(priority=org.bukkit.event.EventPriority.HIGHEST)
 public void damage(org.bukkit.event.entity.EntityDamageEvent e){ if(cancel)e.setCancelled(true); damageEvents++; }
 void check(boolean ok,String msg){if(!ok)throw new AssertionError(msg);getLogger().info("E1 PASS "+(++checks)+" "+msg);}
 Player p(String name){return Bukkit.getPlayerExact(name);}
 void refresh(Player p)throws Exception{sets.getClass().getMethod("refresh",Player.class).invoke(sets,p);}
 ItemStack item(String id){return Bukkit.getItemFactory().createItemStack(getConfig().getString("items."+id));}
 String data(ItemStack it){return it.getItemMeta().getAsComponentString();}
 void command(Player p,String c)throws Exception{
  if(c.startsWith("ascender")){
   var method=sets.getClass().getDeclaredMethod("ascend",Player.class,boolean.class);method.setAccessible(true);method.invoke(sets,p,c.endsWith("confirmar"));
  }else{String[] parts=c.split(" ");((org.bukkit.plugin.java.JavaPlugin)sets).getCommand(parts[0]).execute(p,parts[0],Arrays.copyOfRange(parts,1,parts.length));}
 }
 void score(Player p,String name,int n){var sb=Bukkit.getScoreboardManager().getMainScoreboard();var o=sb.getObjective(name);
  if(o==null)o=sb.registerNewObjective(name,org.bukkit.scoreboard.Criteria.DUMMY,Component.text(name));o.getScore(p.getName()).setScore(n);}
 int score(Player p,String name){return Bukkit.getScoreboardManager().getMainScoreboard().getObjective(name).getScore(p.getName()).getScore();}
 void equip(Player p,String sid,int tier,int n)throws Exception{
  String[] pieces={"boots","leggings","chestplate","helmet"};var contents=new ItemStack[4];
  for(int i=0;i<n;i++)contents[i]=item(sid+(sid.equals("agua")||sid.equals("carnivora")||sid.equals("minero")||sid.equals("talador")?"_":"_"+tier+"_")+pieces[i]);
  p.getInventory().setArmorContents(contents);refresh(p);
 }
 LivingEntity mob(Player p){var z=p.getWorld().spawn(p.getLocation().add(2,0,0),Husk.class);z.setAI(false);z.setSilent(true);
  z.getAttribute(Attribute.ARMOR).setBaseValue(0);z.getAttribute(Attribute.MAX_HEALTH).setBaseValue(1000);z.setHealth(1000);return z;}
 double hit(Player p,double amount){var z=mob(p);z.damage(amount,org.bukkit.damage.DamageSource.builder(org.bukkit.damage.DamageType.PLAYER_ATTACK).withCausingEntity(p).withDirectEntity(p).build());double d=1000-z.getHealth();z.remove();return d;}
 String lore(Player p){return net.kyori.adventure.text.serializer.plain.PlainTextComponentSerializer.plainText().serialize(Component.join(net.kyori.adventure.text.JoinConfiguration.separator(Component.text("|")),p.getInventory().getBoots().getItemMeta().lore()));}
 void mats(Player p,String iid){for(var ing:getConfig().getMapList("ascensions."+iid+".ingredients")){
   ItemStack it=ing.get("kind").equals("c")?item((String)ing.get("id")):new ItemStack(Material.matchMaterial((String)ing.get("id")));
   it.setAmount(((Number)ing.get("count")).intValue());p.getInventory().addItem(it);}}
 public boolean onCommand(org.bukkit.command.CommandSender sender,org.bukkit.command.Command cmd,String l,String[] a){
  try {
   if(a[0].equals("suite")){
    Bukkit.getScheduler().runTask(this,()->onCommand(sender,cmd,l,new String[]{"actual"}));return true;
   }
   Player p=p("ByTrainx"),other=p("Otro");
   if(a[0].equals("events")){
    Bukkit.getScheduler().runTaskLater(this,()->onCommand(sender,cmd,l,new String[]{"actualevents"}),5);return true;
   }
   if(a[0].equals("actualevents")){
    // Esperar equipo aplicado por Paper antes de medir el atributo de barra vanilla.
    for(String objective:List.of("astral.tmp","astraldef","astral.defp","astral.protdef","astral.filo","astral.vandef","astral.vanp"))score(p,objective,0);
    Bukkit.dispatchCommand(Bukkit.getConsoleSender(),"execute as ByTrainx run function astral:player/def");
    check(score(p,"astraldef")==900,"Defensa real T8: "+score(p,"astraldef")+" esperado 900");
    var boots=p.getInventory().getBoots();boots.addUnsafeEnchantment(Registry.ENCHANTMENT.get(NamespacedKey.minecraft("protection")),4);
    boots.addUnsafeEnchantment(Registry.ENCHANTMENT.get(new NamespacedKey("astral","gema_opalo_armadura_1")),1);
    p.getInventory().setBoots(boots);refresh(p);p.addScoreboardTag("astral.protdef");
    Bukkit.dispatchCommand(Bukkit.getConsoleSender(),"execute as ByTrainx run function astral:player/def");
    check(score(p,"astraldef")>943,"Proteccion y Opalo calculan sobre Defensa adaptada: "+score(p,"astraldef"));
    // Cambio de tier sin cambiar equipo: tarea restringida a especiales equipados.
    score(p,"astral.wt",5);
    Bukkit.getScheduler().runTaskLater(this,()->{
     try {
      check(score(p,"sets.feet")==getConfig().getInt("defense.5.boots")-getConfig().getInt("armor.agua_boots.defense"),"tier cambia sin tocar equipo");
    // Cambios reales de equipo: Paper dispara su evento, sin llamar refresh desde la prueba.
    p.getInventory().setArmorContents(new ItemStack[4]);
    Bukkit.getScheduler().runTaskLater(this,()->{
     try{check(score(p,"sets.feet")==0,"evento de equipo limpia Defensa");check(p.getAttribute(Attribute.MAX_HEALTH).getModifier(new NamespacedKey(sets,"vida"))==null,"evento limpia vida");
      // Via real de comandos, incluida confirmacion diferida fuera del contexto nativo.
      p.getInventory().clear();p.getInventory().setItemInMainHand(item("berserker_1_helmet"));mats(p,"berserker_1_helmet");
      double balance=money;Bukkit.dispatchCommand(p,"ascender");
      Bukkit.getScheduler().runTaskLater(this,()->{
       Bukkit.dispatchCommand(p,"ascender confirmar");
       Bukkit.getScheduler().runTaskLater(this,()->{
        try{check(data(p.getInventory().getItemInMainHand()).contains("berserker_2_helmet"),"comando real asciende fuera de cola");check(money==balance-2500,"comando real cobra una vez");
         getLogger().info("E1 RESULT checks="+checks+" failures=0");}catch(Throwable ex){getLogger().severe("E1 FAIL "+ex);}
       },5);
      },5);
     }catch(Throwable ex){getLogger().severe("E1 FAIL "+ex);}
    },5);
     }catch(Throwable ex){getLogger().severe("E1 FAIL "+ex);}
    },25);return true;
   }
   p.getInventory().clear(); other.getInventory().clear(); p.setGameMode(GameMode.SURVIVAL);other.setGameMode(GameMode.SURVIVAL);
   score(p,"astral.wt",1);score(other,"astral.wt",8);
   p.getAttribute(Attribute.MAX_HEALTH).setBaseValue(100);other.getAttribute(Attribute.MAX_HEALTH).setBaseValue(100);
   equip(p,"berserker",1,1);check(Math.abs(hit(p,100)-100)<.01,"1p sin bonus");
   equip(p,"berserker",1,2);check(Math.abs(hit(p,100)-105)<.01,"2p bonus daño");check(lore(p).contains("Bonus de set (2/4)"),"lore 2p");
   equip(p,"berserker",1,4);check(lore(p).contains("Bonus de set (4/4)"),"lore 4p");
   equip(p,"berserker",1,1);check(Math.abs(hit(p,100)-100)<.01,"quitar piezas desactiva");
   equip(p,"mago",1,2);var magic=mob(p);magic.damage(100,org.bukkit.damage.DamageSource.builder(org.bukkit.damage.DamageType.MAGIC).withCausingEntity(p).withDirectEntity(p).build());check(Math.abs(magic.getHealth()-895)<.01,"Mago bonus solo hechizos");magic.remove();
   equip(p,"invocador",1,4);var summon=p.getWorld().spawn(p.getLocation(),Skeleton.class);summon.setAI(false);summon.getPersistentDataContainer().set(new NamespacedKey("astral","invocacion_dueno"),PersistentDataType.STRING,p.getUniqueId().toString());
   var mob=mob(p);mob.damage(100,summon);check(Math.abs(mob.getHealth()-890)<.01,"Invocador daño de su invocacion");mob.remove();
   double injured=p.getAttribute(Attribute.MAX_HEALTH).getValue()/2;p.setHealth(injured);mob=mob(p);mob.setHealth(1);mob.damage(10,summon);check(p.getHealth()>injured,"Invocador cura por kill de invocacion");mob.remove();summon.remove();
   equip(p,"arquero",1,4);org.bukkit.entity.Arrow fifth=null;
   for(int n=1;n<=5;n++){var ar=p.getWorld().spawn(p.getLocation(),org.bukkit.entity.Arrow.class);ar.setShooter(p);
    Bukkit.getPluginManager().callEvent(new org.bukkit.event.entity.EntityShootBowEvent(p,new ItemStack(Material.BOW),new ItemStack(Material.ARROW),ar,org.bukkit.inventory.EquipmentSlot.HAND,1f,false));
    check(ar.getPierceLevel()==(n==5?3:0),"flecha "+n+" perfora solo quinta");if(n==5)fifth=ar;else ar.remove();}
   var victim=mob(p);victim.damage(100,org.bukkit.damage.DamageSource.builder(org.bukkit.damage.DamageType.ARROW).withCausingEntity(p).withDirectEntity(fifth).build());
   check(Math.abs(victim.getHealth()-895)<.01,"Arquero bonus de flecha");victim.remove();fifth.remove();
   equip(other,"berserker",1,4);check(Math.abs(hit(other,100)-100)<.01,"Otro sin bonus privado");
   check(!other.hasPermission("astral.sets.ver")&&p.hasPermission("astral.sets.ver"),"menu privado");
   for(String sid:List.of("berserker","mago","arquero","segador","invocador","asesino","agua","carnivora","minero","talador")){
    equip(p,sid,1,2);check(lore(p).contains("Bonus de set (2/4)"),sid+" 2p");
    equip(p,sid,1,4);check(lore(p).contains("Bonus de set (4/4)"),sid+" 4p");
   }
   equip(p,"berserker",1,4);p.getInventory().setHelmet(item("berserker_2_helmet"));refresh(p);
   check(!lore(p).contains("Bonus de set (4/4)"),"no mezclar tiers comunes");
   for(int tier:List.of(5,8)){
    score(p,"astral.wt",tier);
    for(String sid:List.of("agua","carnivora","minero","talador")){
     equip(p,sid,1,4);var boot=p.getInventory().getBoots();String id=sid+"_boots";
     int expected=getConfig().getInt("defense."+tier+".boots")-getConfig().getInt("armor."+id+".defense");
     check(score(p,"sets.feet")==expected,sid+" Defensa T"+tier);
     double expectedHp=(getConfig().getDouble("health."+tier)*.9-getConfig().getDouble("armor."+id+".health"))*4;
     check(Math.abs(p.getAttribute(Attribute.MAX_HEALTH).getModifier(new NamespacedKey(sets,"vida")).getAmount()-expectedHp)<.01,sid+" vida T"+tier);
    }
    equip(p,"berserker",1,4);check(score(p,"sets.feet")==0,"comun no escala T"+tier);
    check(p.getAttribute(Attribute.MAX_HEALTH).getModifier(new NamespacedKey(sets,"vida"))==null,"comun sin vida extra");
   }
   equip(other,"agua",1,4);check(score(other,"sets.feet")==0,"Otro especial privado");
   command(p,"sets publico si");refresh(other);check(score(other,"sets.feet")>0,"apertura publica");
   command(p,"sets publico no");check(score(other,"sets.feet")==0,"cierre publico limpia extra");
   equip(p,"carnivora",1,4);p.setHealth(100);var z=mob(p);z.setHealth(1);z.damage(10,p);check(p.getHealth()>100,"Carnivora cura al matar");z.remove();
   p.setHealth(100);cancel=true;hit(p,2000);cancel=false;check(p.getHealth()==100,"daño cancelado no cura");
   // Arena real de prueba, exclusiones de produccion se toman de su config.
   var arena=Bukkit.createWorld(new WorldCreator(getConfig().getStringList("excluded_worlds").getFirst()));
   var origin=p.getLocation();p.teleport(new Location(arena,0,100,0));refresh(p);
   check(score(p,"sets.feet")==0,"arena sin Defensa escalada");check(!p.hasPermission("astral.sets.ver"),"arena oculta menu");
   check(Math.abs(hit(p,100)-100)<.01,"arena daño historico");p.teleport(origin);refresh(p);
   p.getInventory().clear();p.getInventory().setArmorContents(new ItemStack[4]);refresh(p);
   ItemStack old=item("berserker_1_helmet");
   var meta=old.getItemMeta();((org.bukkit.inventory.meta.Damageable)meta).setDamage(321);
   meta.customName(Component.text("Mi casco"));meta.getPersistentDataContainer().set(new NamespacedKey("probe","reforja"),PersistentDataType.STRING,"feroz");
   meta.addAttributeModifier(Attribute.LUCK,new AttributeModifier(new NamespacedKey("probe","reforja"),2,AttributeModifier.Operation.ADD_NUMBER));
   meta.addEnchant(Registry.ENCHANTMENT.get(NamespacedKey.minecraft("protection")),4,true);
   meta.addEnchant(Registry.ENCHANTMENT.get(new NamespacedKey("astral","mejora_armadura")),5,true);
   meta.addEnchant(Registry.ENCHANTMENT.get(new NamespacedKey("astral","gema_opalo_armadura_1")),1,true);
   old.setItemMeta(meta);p.getInventory().setItemInMainHand(old);byte[] saved=old.serializeAsBytes();double initial=money;
   command(p,"ascender");command(p,"ascender confirmar");check(Arrays.equals(saved,p.getInventory().getItemInMainHand().serializeAsBytes()),"sin materiales conserva objeto");check(money==initial,"sin materiales no cobra");
   mats(p,"berserker_1_helmet");money=0;command(p,"ascender");command(p,"ascender confirmar");check(Arrays.equals(saved,p.getInventory().getItemInMainHand().serializeAsBytes()),"sin plata conserva objeto");
   money=initial;command(p,"ascender");command(p,"ascender confirmar");var upgraded=p.getInventory().getItemInMainHand();
   check(data(upgraded).contains("berserker_2_helmet"),"ascenso T2");check(upgraded.getType()==Material.IRON_HELMET,"base destino actualizada");
   check(((org.bukkit.inventory.meta.Damageable)upgraded.getItemMeta()).getDamage()==321,"conserva desgaste");
   check(upgraded.getEnchantments().equals(old.getEnchantments()),"conserva encantamientos, gema y +N");
   check("feroz".equals(upgraded.getItemMeta().getPersistentDataContainer().get(new NamespacedKey("probe","reforja"),PersistentDataType.STRING)),"conserva PDC reforja");
   check(upgraded.getItemMeta().getAttributeModifiers(Attribute.LUCK).stream().anyMatch(m->m.getKey().toString().equals("probe:reforja")),"conserva atributo personal");
   check(upgraded.getItemMeta().customName().equals(Component.text("Mi casco")),"conserva nombre");
   check(money==initial-2500,"cobra plata exacta");byte[] done=upgraded.serializeAsBytes();
   command(p,"ascender confirmar");check(Arrays.equals(done,p.getInventory().getItemInMainHand().serializeAsBytes()),"doble confirmacion no transforma");check(money==initial-2500,"no doble cobro");
   p.getInventory().clear();p.getInventory().setItemInMainHand(item("berserker_5_helmet"));mats(p,"berserker_5_helmet");
   score(p,"astral.renac",0);score(p,"astral.santuario",1);command(p,"ascender");command(p,"ascender confirmar");check(data(p.getInventory().getItemInMainHand()).contains("berserker_5_helmet"),"T6 exige renacer aun OP");
   score(p,"astral.renac",1);score(p,"astral.santuario",0);command(p,"ascender");command(p,"ascender confirmar");check(data(p.getInventory().getItemInMainHand()).contains("berserker_5_helmet"),"T6 exige Santuario");
   score(p,"astral.santuario",1);command(p,"ascender");command(p,"ascender confirmar");check(data(p.getInventory().getItemInMainHand()).contains("berserker_6_helmet"),"T6 con progreso permite");
   score(p,"astral.wt",8);equip(p,"agua",1,4);
   getLogger().info("E1 SUITE checks="+checks);
  }catch(Throwable ex){getLogger().severe("E1 FAIL "+ex);ex.printStackTrace();}
  return true;
 }
}'''

BOT = r'''const mc=require(process.argv[2]+'/minecraft-protocol');
const c=mc.createClient({host:'127.0.0.1',port:Number(process.argv[4]),username:process.argv[3],auth:'offline',version:'26.1.2'});
c.on('position',p=>c.write('teleport_confirm',{teleportId:p.teleportId}));
c.on('error',e=>console.log(e.message));'''


def run(args):
    from sets_armadura import registry
    b = registry()
    work = Path(tempfile.mkdtemp(prefix='e1-paper-', dir=ROOT / '.local'))
    server = work / 'paper'
    server.mkdir()
    print(f'Servidor aislado: {work}', flush=True)
    for name in ('libraries', 'versions', 'cache'):
        shutil.copytree(args.base / name, server / name)
    shutil.copy2(args.base / 'paper.jar', server / 'paper.jar')
    plugins = server / 'plugins'
    plugins.mkdir()
    shutil.copy2(ROOT / 'build/sets-armadura/AstralSets.jar', plugins / 'AstralSets.jar')
    shutil.copy2(args.base / 'plugins/Vault.jar', plugins / 'Vault.jar')
    dp = server / 'world/datapacks'
    dp.mkdir(parents=True)
    shutil.copy2(ROOT / 'build/sets-armadura/zzzzz-AstralRPG-Sets.zip', dp)
    # Registro real de encantamientos; funciones recurrentes del RPG no intervienen en este ensayo aislado.
    with zipfile.ZipFile(dp / 'fixtures.zip', 'w', zipfile.ZIP_DEFLATED) as z:
        z.writestr('pack.mcmeta', json.dumps({'pack': {'min_format': [101, 1], 'max_format': [101, 1], 'description': 'E1 fixture'}}))
        for path, content in b.files.items():
            if '/enchantment/' in path or '/tags/enchantment/' in path or '/tags/item/' in path or '/function/player/def_' in path:
                z.writestr(path, content)
    fixture = json.loads((ROOT / 'build/sets-armadura/registro.json').read_text(encoding='utf8'))
    ids = set(fixture['armor']) | {x['id'] for r in fixture['ascensions'].values() for x in r['ingredients'] if x['kind'] == 'c'}
    fixture['items'] = {i: b.ITEMS[i]['base'] + '[' + ','.join(b.comp_arg(k, v) for k, v in b.ITEMS[i]['components'].items()) + ']' for i in ids}
    src = work / 'SetsProbe.java'
    src.write_text(PROBE, encoding='utf8')
    deps = [p for p in server.joinpath('libraries').rglob('*.jar') if any(k in p.name for k in
        ('paper-api', 'adventure-', 'guava-', 'annotations-', 'jspecify-', 'bungeecord-chat', 'examination-'))]
    subprocess.run([str(args.java), '-m', 'jdk.compiler/com.sun.tools.javac.Main', '-encoding', 'UTF-8', '-nowarn',
        '-classpath', os.pathsep.join(map(str, deps)), '-d', str(work), str(src)], check=True)
    with zipfile.ZipFile(plugins / 'SetsProbe.jar', 'w') as z:
        for p in (work / 'astraltest').glob('SetsProbe*.class'):
            z.write(p, 'astraltest/' + p.name)
        z.writestr('plugin.yml', "name: SetsProbe\nversion: 1\nmain: astraltest.SetsProbe\napi-version: '26.1.2'\ndepend: [AstralSets, Vault]\ncommands:\n  e1probe: {}\n")
        z.writestr('config.yml', yaml.safe_dump(fixture, allow_unicode=True, sort_keys=False))
    (server / 'eula.txt').write_text('eula=true\n')
    (server / 'server.properties').write_text('server-ip=127.0.0.1\nserver-port=25643\nonline-mode=false\nlevel-name=world\nlevel-type=minecraft:flat\ngenerator-settings={"layers":[{"block":"minecraft:bedrock","height":1},{"block":"minecraft:dirt","height":3}],"biome":"minecraft:plains"}\ngenerate-structures=false\nspawn-protection=0\nmanagement-server-enabled=false\nview-distance=2\nsimulation-distance=2\nspawn-monsters=false\n')
    (server / 'spigot.yml').write_text('settings:\n  attribute:\n    maxHealth:\n      max: 1000000000.0\n    attackDamage:\n      max: 1000000000.0\n')
    (work / 'bot.cjs').write_text(BOT, encoding='utf8')
    log = work / 'paper.log'
    bots = []
    with log.open('w', encoding='utf8') as out:
        process = subprocess.Popen([str(args.java), '-Xms512M', '-Xmx2G', '-jar', 'paper.jar', '--nogui'], cwd=server,
            stdin=subprocess.PIPE, stdout=out, stderr=subprocess.STDOUT, text=True, encoding='utf8')

        def content():
            return re.sub(r'\x1b\[[0-9;]*m', '', log.read_text(encoding='utf8', errors='replace'))

        def cmd(c):
            process.stdin.write(c + '\n')
            process.stdin.flush()

        def until(pattern, seconds=180):
            deadline = time.monotonic() + seconds
            while time.monotonic() < deadline:
                if pattern in content():
                    return
                if process.poll() is not None or 'E1 FAIL' in content():
                    raise AssertionError(content()[-8000:])
                time.sleep(1)
            raise TimeoutError(pattern + '\n' + content()[-8000:])

        try:
            until('For help, type')
            if 'Error occurred while enabling' in content() or 'Failed to load datapacks' in content():
                raise AssertionError(content()[-8000:])
            for name in ('ByTrainx', 'Otro'):
                f = (work / (name + '.log')).open('w', encoding='utf8')
                bots.append(subprocess.Popen([str(args.node), str(work / 'bot.cjs'), str(args.node_modules), name, '25643'], stdout=f, stderr=subprocess.STDOUT))
            until('Otro joined the game', 60)
            until('ByTrainx joined the game', 60)
            cmd('op ByTrainx')
            cmd('e1probe suite')
            until('E1 SUITE', 60)
            cmd('e1probe events')
            until('E1 RESULT', 25)
            result = re.search(r'E1 RESULT checks=\d+ failures=0', content()).group()
            errors = [line for line in content().splitlines() if ('[AstralSets]' in line and ('WARN' in line or 'ERROR' in line)) or 'Exception' in line or 'Couldn\'t parse' in line]
            if errors:
                raise AssertionError('\n'.join(errors))
            print(result, flush=True)
            print('Log privado: ' + str(log), flush=True)
        finally:
            for bot in bots:
                if bot.poll() is None:
                    bot.terminate()
            if process.poll() is None:
                cmd('stop')
                process.wait(timeout=60)
    report = dict(paper='26.1.2-74', checks=int(re.search(r'checks=(\d+)', result)[1]), failures=0,
                  clients=['ByTrainx', 'Otro'], economy='Vault real, proveedor simulado',
                  limits=['Sin render de cliente real', 'Sin AuraSkills, AstralClases, WorldGuard ni stack remoto completo'],
                  sha256={name: hashlib.sha256((ROOT / 'build/sets-armadura' / name).read_bytes()).hexdigest()
                          for name in ('AstralSets.jar', 'zzzzz-AstralRPG-Sets.zip', 'principal.yml', 'astral_servicios.sk')})
    (ROOT / 'build/sets-armadura/pruebas.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf8')


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    for key in ('java', 'base', 'node', 'node-modules'):
        ap.add_argument('--' + key, type=Path, required=True)
    a = ap.parse_args()
    for k, v in vars(a).items():
        setattr(a, k, v.resolve())
    run(a)
