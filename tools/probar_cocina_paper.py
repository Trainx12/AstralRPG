"""E6 en Paper aislado con dos clientes. No usa ni modifica el servidor remoto."""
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
PROBE=r'''package astraltest;
import java.util.*;import org.bukkit.*;import org.bukkit.entity.*;import org.bukkit.inventory.*;import org.bukkit.attribute.*;import org.bukkit.event.*;import org.bukkit.event.entity.*;import org.bukkit.event.player.*;import org.bukkit.event.block.*;import org.bukkit.persistence.PersistentDataType;
import astral.AstralCocina;import astral.AstralColecciones;
public final class CocinaProbe extends org.bukkit.plugin.java.JavaPlugin {
 int checks;AstralCocina c;String persisted;
 final Map<String,Double> money=new HashMap<>();
 public void onLoad(){
  var economy=(net.milkbowl.vault.economy.Economy)java.lang.reflect.Proxy.newProxyInstance(getClassLoader(),new Class[]{net.milkbowl.vault.economy.Economy.class},(obj,m,args)->{
   if(m.getName().equals("getName"))return "E6EconomyFixture";
   if(m.getName().equals("format"))return String.valueOf(args[0]);
   if(m.getName().equals("getBalance"))return money.getOrDefault(args[0].toString(),0d);
   if(m.getName().equals("depositPlayer")||m.getName().equals("withdrawPlayer")){String id=args[0].toString();double amount=(Double)args[args.length-1];money.merge(id,m.getName().equals("depositPlayer")?amount:-amount,Double::sum);return new net.milkbowl.vault.economy.EconomyResponse(amount,money.get(id),net.milkbowl.vault.economy.EconomyResponse.ResponseType.SUCCESS,"");}
   if(m.getReturnType()==boolean.class)return true;if(m.getReturnType()==double.class)return 0d;if(m.getReturnType()==int.class)return 2;if(m.getReturnType()==String.class)return "plata";return null;
  });Bukkit.getServicesManager().register(net.milkbowl.vault.economy.Economy.class,economy,this,org.bukkit.plugin.ServicePriority.Highest);
 }
 Object call(String name,Class<?>[] types,Object... args){try{var m=c.getClass().getDeclaredMethod(name,types);m.setAccessible(true);return m.invoke(c,args);}catch(Exception ex){throw new RuntimeException(ex);}}
 void check(boolean yes,String name){if(!yes)throw new AssertionError(name);checks++;getLogger().info("PASS "+name);}
 void consume(Player p,String id){check(c.consume(p,c.item(id)),"consumir "+id);}
 @SuppressWarnings("unchecked") Map<String,Object> buffs(Player p){try{var f=c.getClass().getDeclaredField("states");f.setAccessible(true);return ((Map<UUID,Map<String,Object>>)f.get(c)).get(p.getUniqueId());}catch(Exception e){throw new RuntimeException(e);}}
 void expirar(Player p){try{var constructor=Class.forName("astral.AstralCocina$Buff",true,c.getClass().getClassLoader()).getDeclaredConstructors()[0];constructor.setAccessible(true);buffs(p).put("food",constructor.newInstance("sopa_pescado",1L));call("pulse",new Class[]{});}catch(Exception ex){throw new RuntimeException(ex);}}
 @SuppressWarnings("unchecked") void guaranteedFortune(){try{var f=c.getClass().getDeclaredField("recipes");f.setAccessible(true);Object r=((Map<?,?>)f.get(c)).get("ensalada_raiz");var m=r.getClass().getDeclaredMethod("bonuses");m.setAccessible(true);((Map<String,Double>)m.invoke(r)).put("fortune",100d);}catch(Exception ex){throw new RuntimeException(ex);}}
 public void onEnable(){c=(AstralCocina)Bukkit.getPluginManager().getPlugin("AstralCocina");}
 public boolean onCommand(org.bukkit.command.CommandSender sender,org.bukkit.command.Command cmd,String l,String[] a){try{
  Player p=Bukkit.getPlayerExact("ByTrainx"),other=Bukkit.getPlayerExact("Otro");if(p==null||other==null)throw new AssertionError("clientes");
  if(a[0].equals("seed")){
   p.setGameMode(GameMode.SURVIVAL);other.setOp(true);p.setInvulnerable(true);
   check(c.enabled(p)&&!c.enabled(other),"privado incluso OP");check(!c.consume(other,c.item("fuerza_3")),"otro no consume");
   var bookKey=new NamespacedKey(c,"receta/sopa_pescado");check(Bukkit.getRecipe(bookKey)!=null&&p.hasDiscoveredRecipe(bookKey)&&!other.hasDiscoveredRecipe(bookKey),"recetas visibles sólo al habilitado");
   for(String recipeId:c.getConfig().getConfigurationSection("recipes").getKeys(false)){
    ItemStack[] matrix=new ItemStack[9];int pos=0;var ing=c.getConfig().getConfigurationSection("recipes."+recipeId+".ingredients");for(String material:ing.getKeys(false))for(int n=0;n<ing.getInt(material);n++)matrix[pos++]=new ItemStack(Material.valueOf(material));
    var nativeRecipe=Bukkit.getCraftingRecipe(matrix,p.getWorld());check(nativeRecipe instanceof Keyed k&&k.getKey().equals(new NamespacedKey(c,"receta/"+recipeId)),"libro cantidades exactas "+recipeId);
   }
   check(!(Boolean)call("canBook",new Class[]{Player.class,NamespacedKey.class},p,bookKey),"libro no permite saltar estación/nivel");
   p.getInventory().clear();check(!c.craft(p,"sopa_pescado"),"sin ingredientes");
   p.getInventory().addItem(new ItemStack(Material.COD,4),new ItemStack(Material.CARROT,2),new ItemStack(Material.BOWL));
   check(!c.craft(p,"sopa_pescado"),"colección requerida");
   for(String id:List.of("cod","wheat","carrot","potato","nether_wart","pumpkin","salmon","tropical_fish","pufferfish"))AstralColecciones.add(p,id,100000);
   check(c.craft(p,"sopa_pescado"),"preparación exacta");check(!p.getInventory().contains(Material.COD)&&p.getInventory().contains(Material.PAPER),"gasto y resultado");
   // Mismo material con meta ajena no se sacrifica.
   p.getInventory().clear();ItemStack named=new ItemStack(Material.COD,4);var meta=named.getItemMeta();meta.displayName(net.kyori.adventure.text.Component.text("trofeo ajeno"));named.setItemMeta(meta);p.getInventory().addItem(named,new ItemStack(Material.CARROT,2),new ItemStack(Material.BOWL));
   check(!c.craft(p,"sopa_pescado")&&p.getInventory().containsAtLeast(named,4),"no gasta equipo ni trofeos ajenos");
   p.getInventory().clear();for(int n=0;n<36;n++)p.getInventory().setItem(n,new ItemStack(Material.STONE,64));p.getInventory().setItem(0,new ItemStack(Material.COD,64));p.getInventory().setItem(1,new ItemStack(Material.CARROT,64));p.getInventory().setItem(2,new ItemStack(Material.BOWL,64));
   check(!c.craft(p,"sopa_pescado")&&p.getInventory().getItem(0).getAmount()==64,"inventario lleno transacción atómica");
   p.getInventory().clear();p.getInventory().addItem(new ItemStack(Material.PUMPKIN,3),new ItemStack(Material.MILK_BUCKET),new ItemStack(Material.BOWL));check(c.craft(p,"sopa_calabaza")&&p.getInventory().contains(Material.BUCKET),"GUI devuelve recipiente como mesa vanilla");
   p.getInventory().clear();double hp=p.getAttribute(Attribute.MAX_HEALTH).getValue();consume(p,"sopa_pescado");check(Math.abs(p.getAttribute(Attribute.MAX_HEALTH).getValue()/hp-1.1)<.001,"vida proporcional");
   consume(p,"papa_hierbas");check(c.bonus(p,"health")==0&&c.bonus(p,"mana")==10&&buffs(p).size()==1,"comida reemplaza");
   check(dev.aurelium.auraskills.api.AuraSkillsApi.get().getUser(p.getUniqueId()).getTraitModifiers().containsKey("e6_mana"),"maná AuraSkills");
   consume(p,"pan_campesino");var xp=new dev.aurelium.auraskills.api.event.skill.XpGainEvent(p,dev.aurelium.auraskills.api.AuraSkillsApi.get().getUser(p.getUniqueId()),dev.aurelium.auraskills.api.skill.Skills.MINING,null,100);Bukkit.getPluginManager().callEvent(xp);check(Math.abs(xp.getAmount()-110)<.001,"XP real +10%");
   consume(p,"brocheta_tropical");int[] wait={100,600};FishHook hook=(FishHook)java.lang.reflect.Proxy.newProxyInstance(getClassLoader(),new Class[]{FishHook.class},(obj,m,args)->switch(m.getName()){case "getMinWaitTime"->wait[0];case "getMaxWaitTime"->wait[1];case "setMinWaitTime"->{wait[0]=(Integer)args[0];yield null;}case "setMaxWaitTime"->{wait[1]=(Integer)args[0];yield null;}default->null;});c.fish(new PlayerFishEvent(p,null,hook,PlayerFishEvent.State.FISHING));check(wait[0]==83&&wait[1]==500,"pesca espera /1.2 (boya simulada)");
   consume(p,"fuerza_1");consume(p,"fuerza_3");check(c.bonus(p,"strength")==30&&buffs(p).size()==2,"niveles no suman");
   consume(p,"piel_3");consume(p,"furia");check(buffs(p).size()==4&&c.bonus(p,"defense")==30,"familias apiladas");
   check(p.getAttribute(Attribute.ATTACK_SPEED).getValue()>4,"furia proporcional");
   call("open",new Class[]{Player.class,String.class,boolean.class},p,"olla",false);check(p.getOpenInventory().getTopInventory().getSize()==54,"menú 54");
   var click=new org.bukkit.event.inventory.InventoryClickEvent(p.getOpenInventory(),org.bukkit.event.inventory.InventoryType.SlotType.CONTAINER,10,org.bukkit.event.inventory.ClickType.NUMBER_KEY,org.bukkit.event.inventory.InventoryAction.HOTBAR_SWAP,0);Bukkit.getPluginManager().callEvent(click);check(click.isCancelled(),"tecla número bloqueada");p.closeInventory();
   // Porcentajes sobre daño ya escalado por el proyecto, sin segunda escala T.
   Zombie z=p.getWorld().spawn(p.getLocation().add(3,0,0),Zombie.class);z.setAI(false);var event=new EntityDamageByEntityEvent(p,z,EntityDamageEvent.DamageCause.ENTITY_ATTACK,org.bukkit.damage.DamageSource.builder(org.bukkit.damage.DamageType.PLAYER_ATTACK).withCausingEntity(p).withDirectEntity(p).build(),100);c.damage(event);check(Math.abs(event.getDamage()-130)<.001,"fuerza +30% T1");
   event.setDamage(62500);c.damage(event);check(Math.abs(event.getDamage()-81250)<.001,"fuerza +30% T5");event.setDamage(195312500);c.damage(event);check(Math.abs(event.getDamage()-253906250)<.1,"fuerza +30% T10");z.remove();
   var board=Bukkit.getScoreboardManager().getMainScoreboard();var objective=board.getObjective("astraldef");if(objective==null)objective=board.registerNewObjective("astraldef","dummy");objective.getScore(p.getName()).setScore(500);
   var incoming=new EntityDamageEvent(p,EntityDamageEvent.DamageCause.CUSTOM,org.bukkit.damage.DamageSource.builder(org.bukkit.damage.DamageType.GENERIC).build(),100);c.damage(incoming);check(Math.abs(incoming.getDamage()-80)<.001,"Defensa Hypixel 600/750");
   consume(p,"respiracion");var drowning=new EntityDamageEvent(p,EntityDamageEvent.DamageCause.DROWNING,org.bukkit.damage.DamageSource.builder(org.bukkit.damage.DamageType.DROWN).build(),2);Bukkit.getPluginManager().callEvent(drowning);check(drowning.isCancelled(),"respiración");
   consume(p,"vision");p.addPotionEffect(new org.bukkit.potion.PotionEffect(org.bukkit.potion.PotionEffectType.NIGHT_VISION,1000,1));call("pulse",new Class[]{});check(p.getPotionEffect(org.bukkit.potion.PotionEffectType.NIGHT_VISION).getAmplifier()==1,"visión no pisa efecto real ajeno");
   World arena=Bukkit.createWorld(new WorldCreator("e6_arena").generator(new org.bukkit.generator.ChunkGenerator(){}));var arenas=c.getConfig().getStringList("arenas");arenas.add("e6_arena");c.getConfig().set("arenas",arenas);
   World old=p.getWorld();p.teleport(new Location(arena,0,80,0));check(!c.enabled(p)&&c.bonus(p,"strength")==0&&p.getAttribute(Attribute.ATTACK_SPEED).getValue()==4,"arena suspende todo");check(!c.consume(p,c.item("fuerza_1")),"arena no consume");p.teleport(old.getSpawnLocation());check(c.bonus(p,"strength")==30,"mazmorra/survival restaura");
   expirar(p);check(c.bonus(p,"mana")==0&&!buffs(p).containsKey("food"),"expiración real");
   consume(p,"sopa_pescado");consume(p,"regeneracion");check(c.bonus(p,"regen")==1,"regen porcentual");
   p.setHealth(5);call("pulse",new Class[]{});check(p.getHealth()>5,"regen efectiva");
   // Mueble: interacción y protección. Colocación real se revisa con cliente en /sala.
   var block=p.getWorld().getBlockAt(p.getLocation().getBlockX()+2,70,p.getLocation().getBlockZ());block.setType(Material.BARREL);var tile=(org.bukkit.block.TileState)block.getState();tile.getPersistentDataContainer().set(new NamespacedKey(c,"station"),PersistentDataType.STRING,"olla");tile.update();
   var breaking=new BlockBreakEvent(block,other);Bukkit.getPluginManager().callEvent(breaking);check(breaking.isCancelled(),"otro no retira mueble");
   var stationBlock=p.getLocation().getBlock().getRelative(2,0,0);stationBlock.setType(Material.BARREL);var stationTile=(org.bukkit.block.TileState)stationBlock.getState();stationTile.getPersistentDataContainer().set(new NamespacedKey(c,"station"),PersistentDataType.STRING,"olla");stationTile.update();
   var stationDisplay=p.getWorld().spawn(stationBlock.getLocation().add(.5,1,.5),ItemDisplay.class,d->d.getPersistentDataContainer().set(new NamespacedKey(c,"furniture"),PersistentDataType.STRING,"olla"));
   check((Boolean)call("canBook",new Class[]{Player.class,NamespacedKey.class},p,bookKey),"mesa permite receta cerca de estación");check(!(Boolean)call("canBook",new Class[]{Player.class,NamespacedKey.class},other,bookKey),"otra cuenta no fabrica ni cerca de estación");stationDisplay.remove();stationBlock.setType(Material.AIR);
   var boom=new BlockExplodeEvent(block,block.getState(),new ArrayList<>(List.of(block)),1,org.bukkit.ExplosionResult.DESTROY);Bukkit.getPluginManager().callEvent(boom);check(boom.blockList().isEmpty(),"explosión conserva mueble");
   block.setType(Material.AIR);
   guaranteedFortune();consume(p,"ensalada_raiz");var ore=p.getWorld().getBlockAt(p.getLocation().getBlockX()+3,70,p.getLocation().getBlockZ());ore.setType(Material.DIAMOND_ORE);Item drop=p.getWorld().dropItem(p.getLocation(),new ItemStack(Material.DIAMOND,48));var drops=new ArrayList<Item>(List.of(drop));var de=new BlockDropItemEvent(ore,ore.getState(),p,drops);Bukkit.getPluginManager().callEvent(de);check(drops.stream().mapToInt(i->i.getItemStack().getAmount()).sum()==96&&drops.stream().allMatch(i->i.getItemStack().getAmount()<=64),"Fortuna conserva 96 y límite de pila");drops.forEach(Entity::remove);ore.setType(Material.AIR);
   Bukkit.createWorld(new WorldCreator("astral_minas").generator(new org.bukkit.generator.ChunkGenerator(){}));p.getInventory().setItemInMainHand(new ItemStack(Material.IRON_PICKAXE));getLogger().info("E6 FORTUNE READY");
   c.onCommand(Bukkit.getConsoleSender(),c.getCommand("cocina"),"cocina",new String[]{"publico","si"});check(c.enabled(other),"interruptor público");consume(other,"fuerza_1");c.onCommand(Bukkit.getConsoleSender(),c.getCommand("cocina"),"cocina",new String[]{"publico","no"});check(!c.enabled(other)&&c.bonus(other,"strength")==0,"apagar retira bonus");
   getLogger().info("E6 CORE");
  } else if(a[0].equals("client")){
   p.getInventory().setHeldItemSlot(0);p.getInventory().setItem(0,c.item("papa_hierbas"));getLogger().info("E6 CLIENT READY");
  } else if(a[0].equals("clientcheck")){
   check(c.bonus(p,"mana")==10&&p.getInventory().getItemInMainHand().getType()==Material.AIR,"consumo por cliente real en aire");consume(p,"salmon_dorado");getLogger().info("E6 CLIENT PASS");
  } else if(a[0].equals("persist")){
   consume(p,"sopa_pescado");
   call("save",new Class[]{Player.class},p);persisted=p.getPersistentDataContainer().get(new NamespacedKey(c,"buffs"),PersistentDataType.STRING);getConfig().set("persisted",persisted);getConfig().set("checks",checks);saveConfig();
   p.setHealth(0);Bukkit.getScheduler().runTaskLater(this,()->p.spigot().respawn(),5);Bukkit.getScheduler().runTaskLater(this,()->{check(!p.isDead()&&c.bonus(p,"strength")==30&&c.bonus(p,"health")==10,"muerte real conserva efectos");getLogger().info("E6 DEATH preserved");},15);getLogger().info("E6 SEEDED checks="+checks);
  } else {
   check(c.bonus(p,"strength")==30&&c.bonus(p,"health")==10,"buffs tras reconectar/reiniciar");String expected=getConfig().getString("persisted",persisted);String actual=p.getPersistentDataContainer().get(new NamespacedKey(c,"buffs"),PersistentDataType.STRING);check(expected.equals(actual),"vencimientos no se renuevan");check(!c.enabled(other),"privacidad persiste");getLogger().info("E6 RESULT checks="+checks+" failures=0");
  }
 }catch(Throwable ex){getLogger().severe("E6 FAIL "+ex);ex.printStackTrace();}return true;}
}'''


def verify_outputs():
    sys.path.insert(0,str(ROOT/'datapack-src'))
    from cocina import menu_access,config,merge_pack,write_zip
    from PIL import Image
    import io
    cfg=config();assert len(cfg['recipes'])==22
    assert all(0<sum(r['ingredients'].values())<=9 for r in cfg['recipes'].values())
    for name in ('principal','guia_astral'):
        body=(ROOT/f'build/cocina/{name}.yml').read_text(encoding='utf8');assert menu_access(body)==body
        data=yaml.safe_load(body)['items'];entry=data['e6_cocina'];assert entry['view_requirement']['requirements']['e6']['permission']=='astral.cocina.ver'
        for k,v in data.items():
            if k!='e6_cocina':assert v.get('slot')!=entry['slot'] and entry['slot'] not in v.get('slots',[])
    with zipfile.ZipFile(ROOT/'build/cocina/pack-delta.zip') as z:
        icons=[n for n in z.namelist() if n.startswith('assets/astral/textures/item/e6/') and not n.endswith('muebles.png')]
        assert len(icons)==24 and all(Image.open(io.BytesIO(z.read(n))).size==(72,72) for n in icons)
        for station in ('olla','alquimia'):
            model=json.loads(z.read(f'assets/astral/models/item/e6/{station}.json'));assert len(model['elements'])>=17
        for n in z.namelist():
            if '/models/' not in n or not n.endswith('.json'):continue
            for ref in json.loads(z.read(n)).get('textures',{}).values():
                assert ref.startswith('astral:item/')
                assert 'assets/astral/textures/'+ref.split(':')[1]+'.png' in z.namelist()
    from pack_audit import audit
    assert audit(ROOT/'build/cocina/pack-delta.zip')==24
    with tempfile.TemporaryDirectory(prefix='e6-pack-',dir=ROOT/'.local') as folder:
        base=Path(folder)/'base.zip';prior={'pack.mcmeta':b'{"pack":{}}','assets/astral/font/e2.json':b'{}','assets/astral/font/e3.json':b'{}','assets/other/keep.bin':b'unchanged'};write_zip(base,prior);sha=hashlib.sha1(base.read_bytes()).hexdigest()
        result=merge_pack(base,sha,{'assets/astral/font/e6_test.json':b'{}'});assert all(result[k]==v for k,v in prior.items())
        for bad_sha,delta in [('0'*40,{}),(sha,{'assets/other/keep.bin':b'overwritten'})]:
            try:merge_pack(base,bad_sha,delta)
            except ValueError:pass
            else:raise AssertionError('Base o delta incorrectos aceptados')
    return 10


def run(a):
    outputs=verify_outputs();work=Path(tempfile.mkdtemp(prefix='e6-paper-',dir=ROOT/'.local'));server=work/'paper';server.mkdir();print('Paper aislado: '+str(work),flush=True)
    for name in ('libraries','versions','cache'):shutil.copytree(a.base/name,server/name)
    shutil.copy2(a.base/'paper.jar',server/'paper.jar');plugins=server/'plugins';plugins.mkdir()
    for name in ('mythicmobs.jar','Vault.jar','skript.jar','auraskills.jar','nightcore.jar','excellentenchants.jar'):shutil.copy2(a.base/'plugins'/name,plugins/name)
    for source in ('colecciones/AstralColecciones.jar','cocina/AstralCocina.jar','arbol-minero/AstralArbolMinero.jar'):shutil.copy2(ROOT/'build'/source,plugins)
    shutil.copy2(ROOT/'.local/renacer-minas-probe/plugins/AstralMinasLimite.jar',plugins)
    shutil.copy2(a.papi,plugins/'placeholderapi.jar')
    aura=plugins/'AuraSkills';aura.mkdir()
    for f in (a.base/'plugins/AuraSkills').glob('*.yml'):shutil.copy2(f,aura/f.name)
    scripts=plugins/'Skript/scripts';scripts.mkdir(parents=True)
    for name in ('astral_economia.sk','astral_minas.sk'):shutil.copy2(ROOT/'build/cocina'/name,scripts/name)
    (scripts/'e6hook.sk').write_text('''function rk_sumar(p: player, r: text, n: number):
    stop

command /e6hook:
    executable by: console
    trigger:
        set {_p} to "ByTrainx" parsed as player
        set {_before} to balance of {_p}
        astral_eco_dar({_p}, 100)
        set {_delta} to balance of {_p} - {_before}
        send "E6 SILVER %{_delta}%" to console

command /e6minehook:
    executable by: console
    trigger:
        set {_p} to "ByTrainx" parsed as player
        set {am.rank::%uuid of {_p}%} to 1
        set {_b} to block at location(90, 80, 90, world "astral_minas")
        set block at location(90, 80, 90, world "astral_minas") to coal ore
        set {_d::*} to am_drops({_b}, {_p}'s tool, {_p})
        set {_n} to 0
        loop {_d::*}:
            add item amount of loop-value to {_n}
        send "E6 MINAS %{_n}%" to console
''',encoding='utf8')
    # Registro real de encantamientos sin load/tick ajenos al ensayo.
    packs=server/'world/datapacks';packs.mkdir(parents=True)
    with zipfile.ZipFile(ROOT/'build/AstralRPG-Items.zip') as src,zipfile.ZipFile(packs/'fixture.zip','w') as dest:
        for n in src.namelist():
            if n in ('data/minecraft/tags/function/load.json','data/minecraft/tags/function/tick.json'):continue
            dest.writestr(n,src.read(n))
    source=work/'CocinaProbe.java';source.write_text(PROBE,encoding='utf8');deps=[*(server/'libraries').rglob('*.jar'),*plugins.glob('*.jar')]
    subprocess.run([str(a.java),'-m','jdk.compiler/com.sun.tools.javac.Main','-encoding','UTF-8','-nowarn','-classpath',os.pathsep.join(map(str,deps)),'-d',str(work),str(source)],check=True)
    with zipfile.ZipFile(plugins/'CocinaProbe.jar','w') as z:
        for p in (work/'astraltest').glob('CocinaProbe*.class'):z.write(p,'astraltest/'+p.name)
        z.writestr('plugin.yml',"name: CocinaProbe\nversion: 1\nmain: astraltest.CocinaProbe\napi-version: '26.1.2'\ndepend: [AstralCocina]\ncommands:\n  e6probe: {}\n")
        z.writestr('config.yml','{}\n')
    (server/'eula.txt').write_text('eula=true\n');(server/'server.properties').write_text('server-ip=127.0.0.1\nserver-port=25656\nonline-mode=false\nlevel-name=world\nlevel-type=minecraft:flat\ngenerator-settings={"layers":[{"block":"minecraft:bedrock","height":1}],"biome":"minecraft:plains"}\ngenerate-structures=false\nspawn-protection=0\nmanagement-server-enabled=false\nview-distance=2\nsimulation-distance=2\nspawn-monsters=false\n')
    from probar_sets_armadura_paper import BOT
    client_control=r'''const fs=require('fs');let last='';setInterval(()=>{const path=process.argv[5]+'/use.signal';if(process.argv[3]!=='ByTrainx'||c.state!=='play'||!fs.existsSync(path))return;const signal=fs.readFileSync(path,'utf8');if(signal===last)return;last=signal;c.write('use_item',{hand:'main_hand',sequence:1,rotation:{x:0,y:0}});},100);'''
    (work/'bot.cjs').write_text(BOT+'\n'+client_control,encoding='utf8');bots=[];handles=[]
    total_checks=0
    for phase in ('seed','restart'):
        log=work/(phase+'.log')
        with log.open('w',encoding='utf8') as out:
            proc=subprocess.Popen([str(a.java),'-Xms512M','-Xmx2G','-jar','paper.jar','--nogui'],cwd=server,stdin=subprocess.PIPE,stdout=out,stderr=subprocess.STDOUT,text=True,encoding='utf8')
            def cmd(s):proc.stdin.write(s+'\n');proc.stdin.flush()
            def content():return re.sub(r'\x1b\[[0-9;]*m','',log.read_text(encoding='utf8',errors='replace'))
            def until(s,seconds=180):
                deadline=time.monotonic()+seconds
                while time.monotonic()<deadline:
                    t=content()
                    if 'E6 FAIL' in t or proc.poll() is not None:raise AssertionError(t[-12000:])
                    if s in t:return
                    time.sleep(.5)
                raise TimeoutError(s+'\n'+content()[-12000:])
            def connect(name):
                f=(work/(name+str(len(bots))+'.log')).open('w',encoding='utf8');handles.append(f);p=subprocess.Popen([str(a.node),str(work/'bot.cjs'),str(a.node_modules),name,'25656',str(work)],stdout=f,stderr=subprocess.STDOUT);bots.append(p);return p
            try:
                until('For help, type');cmd('skript:skript reload all');until('All scripts loaded without errors.',60)
                owner=connect('ByTrainx');connect('Otro');until('Otro joined the game',60);until('ByTrainx joined the game',60);time.sleep(8)
                cmd('e6probe '+phase);until('E6 CORE' if phase=='seed' else 'E6 RESULT',60)
                if phase=='seed':
                    cmd('e6minehook');until('E6 MINAS 2',15)
                    cmd('e6probe client');until('E6 CLIENT READY',15);time.sleep(1);(work/'use.signal').write_text('use');time.sleep(1);cmd('e6probe clientcheck');until('E6 CLIENT PASS',15);(work/'use.signal').unlink()
                    cmd('e6hook');until('E6 SILVER 115',15);cmd('e6probe persist');until('E6 SEEDED',15);until('E6 DEATH preserved',15)
                    owner.terminate();owner.wait(timeout=10);until('ByTrainx left the game',20);connect('ByTrainx');time.sleep(8);cmd('e6probe reconnect');until('E6 RESULT',30)
                t=content();result=re.search(r'E6 RESULT checks=(\d+) failures=0',t)
                assert result and not re.search(r'Could not pass event.*AstralCocina|Error occurred while enabling AstralCocina',t)
                total_checks+=int(result[1])
            finally:
                for b in bots:
                    if b.poll() is None:b.terminate()
                if proc.poll() is None:cmd('stop');proc.wait(timeout=60)
    for f in handles:f.close()
    report=dict(paper='26.1.2',runtime_checks=total_checks,output_checks=outputs,skript_checks=2,failures=0,reconnect=True,restart=True,death=True,client_consume=True,skript='Economía y Minas completos cargados, pago real 100→115 con proveedor Vault simulado',fortune_fixture='Probabilidad 100% sólo en el fixture para verificar duplicación sin azar',limits=['Revisión visual en Minecraft y conjunto remoto pendientes','Boya de pesca simulada','E5/E7 aún no implementados'],sha256=hashlib.sha256((ROOT/'build/cocina/AstralCocina.jar').read_bytes()).hexdigest())
    (ROOT/'build/cocina/pruebas.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8');print(json.dumps(report,ensure_ascii=True),flush=True)


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    for name in ('java','base','node','node-modules'):ap.add_argument('--'+name,type=Path,required=True)
    ap.add_argument('--papi',type=Path,default=ROOT/'.local/baston-requisito-probe/paper/plugins/placeholderapi.jar');a=ap.parse_args()
    for k,v in vars(a).items():setattr(a,k,v.resolve())
    run(a)
