"""Ensayo aislado Paper 26.1.2: dos clientes, AuraSkills/Mythic reales; no toca servidor remoto.
--java <java25.exe> --base .local/testsrv --node <node.exe> --node-modules .local/asw-test/node_modules
"""
import argparse
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import time
import zipfile

ROOT=Path(__file__).resolve().parents[1]
PROBE=r'''package astral;
import astral.AstralMascotas;
import org.bukkit.*;import org.bukkit.entity.*;import org.bukkit.attribute.*;import org.bukkit.inventory.*;
import org.bukkit.event.*;import org.bukkit.event.entity.*;import org.bukkit.event.inventory.*;
import org.bukkit.plugin.java.JavaPlugin;
import dev.aurelium.auraskills.api.*;import dev.aurelium.auraskills.api.skill.*;import dev.aurelium.auraskills.api.trait.*;
import dev.aurelium.auraskills.api.event.skill.*;
public final class PetsProbe extends JavaPlugin {
 AstralMascotas pets;int checks; String soldUuid;
 public void onEnable(){Bukkit.getPluginManager().registerEvents(new org.bukkit.event.Listener(){
  @org.bukkit.event.EventHandler(priority=org.bukkit.event.EventPriority.MONITOR,ignoreCancelled=true)
  public void restore(EntityDamageEvent e){if(e.getEntity().getScoreboardTags().contains("astral.test.reponer")){e.getEntity().removeScoreboardTag("astral.test.reponer");e.setDamage(10);}}
 },this);}
 void check(boolean b,String msg){if(!b)throw new AssertionError(msg);checks++;getLogger().info("PETS PASS "+msg);}
 void near(double a,double b,String msg){check(Math.abs(a-b)<.001,msg+" ("+a+"/"+b+")");}
 public boolean onCommand(org.bukkit.command.CommandSender sender,org.bukkit.command.Command c,String label,String[] args){
  try {pets=(AstralMascotas)Bukkit.getPluginManager().getPlugin("AstralMascotas");Player p=Bukkit.getPlayerExact("ByTrainx"),other=Bukkit.getPlayerExact("PetGuest");
   switch(args[0]) {
    case "base" -> {
     check(p!=null&&other!=null,"dos clientes reales");
     check(pets.enabled(p)&&!pets.enabled(other),"interruptor privado");
     check(!pets.deposit(other,0),"comun no deposita");
     var board=Bukkit.getScoreboardManager().getMainScoreboard();var o=board.getObjective("plv_llamita");if(o==null)o=board.registerNewObjective("plv_llamita","dummy");o.getScore(p.getName()).setScore(23);
     var perm=p.addAttachment(this);perm.setPermission("astral.mascota.llamita",true);pets.migrate(p);
     int count=pets.state(p).pets.size();pets.migrate(p);check(count==pets.state(p).pets.size(),"migracion unica");
     ItemStack migrated=pets.state(p).pets.getFirst();check(pets.level(migrated)==23&&pets.experience(migrated)==0,"migracion conserva nv23 XP0");
     check(pets.create("fenix",100).getType()==Material.PAPER,"item no utilizable");
     var item=pets.create("encapuchado",37);byte[] bytes=item.serializeAsBytes();var clone=ItemStack.deserializeBytes(bytes);
     check(pets.pet(clone)&&pets.level(clone)==37&&pets.str(clone,"uuid").equals(pets.str(item,"uuid")),"PDC serializacion nativa Paper");
     check(item.getItemMeta().getMaxStackSize()==1,"no apilable");
     double total=0;var curve=pets.getConfig().getIntegerList("curva");for(int n:curve)total+=n;
     check(curve.size()==99&&curve.getFirst()==100,"curva 99 pasos 1 a 100");
     for(String rarity:new String[]{"common","rare","epic","legendary"})getLogger().info("PETS TOTAL "+rarity+"="+total*pets.getConfig().getDouble("rareza-xp."+rarity));
     p.getInventory().setItem(0,item);check(pets.deposit(p,0),"depositar");check(p.getInventory().getItem(0)==null,"deposito retira item");
     pets.menu(p,0);var view=p.getOpenInventory();ItemStack shown=view.getTopInventory().getItem(20);
     check(pets.pet(shown),"menu muestra mascota almacenada");
     // El inventario visual nunca contiene la propiedad real.
     var event=new InventoryClickEvent(view,InventoryType.SlotType.CONTAINER,20,ClickType.NUMBER_KEY,InventoryAction.HOTBAR_SWAP,0);
     Bukkit.getPluginManager().callEvent(event);check(event.isCancelled(),"tecla numerica no roba item visual");p.closeInventory();
     double hp=p.getAttribute(Attribute.MAX_HEALTH).getValue(),speed=p.getAttribute(Attribute.MOVEMENT_SPEED).getValue();
     pets.select(p,pets.str(migrated,"uuid"));near(p.getAttribute(Attribute.MAX_HEALTH).getValue(),hp*1.0092,"vida porcentual al invocar");
     check(p.getAttribute(Attribute.MOVEMENT_SPEED).getValue()>speed,"velocidad aplicada");
     check(pets.xpFactor(migrated,"fighting")==1,"Todo recibe XP completa");
     pets.select(p,pets.str(item,"uuid"));var active=pets.active(p);
     near(pets.xpFactor(active,"fighting"),1,"tipo combate 100%");near(pets.xpFactor(active,"mining"),.33,"otro tipo 33%");
     double xp=pets.experience(active);pets.addXp(p,1,"mining");near(pets.experience(active)-xp,pets.getConfig().getDouble("xp-multiplicador")*.33,"XP convertida");
     pets.select(p,pets.str(active,"uuid"));near(p.getAttribute(Attribute.MAX_HEALTH).getValue(),hp,"guardar quita vida");near(p.getAttribute(Attribute.MOVEMENT_SPEED).getValue(),speed,"guardar quita velocidad");
     check(pets.withdraw(p,1),"sacar item");check(pets.level(p.getInventory().getItem(0))==37,"sacar conserva nivel");
     check(pets.state(p).pets.size()==1,"sacar no duplica");
     // AuraSkills real: el mismo evento que emite al ganar experiencia.
     ItemStack combat=pets.create("canonero",1);pets.state(p).pets.add(combat);pets.select(p,pets.str(combat,"uuid"));
     var u=AuraSkillsApi.get().getUser(p.getUniqueId());
     Bukkit.getPluginManager().callEvent(new XpGainEvent(p,u,Skills.FIGHTING,null,.1));
     Bukkit.getScheduler().runTaskLater(this,()->{near(pets.experience(pets.active(p)),.1*pets.getConfig().getDouble("xp-multiplicador"),"evento real AuraSkills otorga XP");getLogger().info("PETS ASYNC DONE");},3);
    }
    case "combat" -> {
     // Fenix nivel 100: rescate por evento Bukkit y enfriamiento entre invocaciones.
     var f=pets.create("fenix",100);pets.state(p).pets.add(f);pets.select(p,pets.str(f,"uuid"));p.setGameMode(GameMode.SURVIVAL);p.setHealth(2);
     p.addScoreboardTag("astral.test.reponer");var hit=new EntityDamageEvent(p,EntityDamageEvent.DamageCause.CUSTOM,.1);Bukkit.getPluginManager().callEvent(hit);
     check(hit.isCancelled()&&p.getHealth()>2,"Fenix rescata dano repuesto por MONITOR anterior");
     pets.select(p,pets.str(f,"uuid"));pets.select(p,pets.str(f,"uuid"));p.setHealth(2);
     var again=new EntityDamageEvent(p,EntityDamageEvent.DamageCause.CUSTOM,10);Bukkit.getPluginManager().callEvent(again);check(!again.isCancelled(),"guardar/reinvocar no borra cooldown");
     var pig=p.getWorld().spawn(p.getLocation().add(2,0,0),Pig.class);pig.setAI(false);p.setHealth(10);
     var source=org.bukkit.damage.DamageSource.builder(org.bukkit.damage.DamageType.PLAYER_ATTACK).withCausingEntity(p).withDirectEntity(p).build();
     var damage=new EntityDamageByEntityEvent(p,pig,EntityDamageEvent.DamageCause.ENTITY_ATTACK,source,5);
     Bukkit.getPluginManager().callEvent(damage);check(damage.getDamage()>5,"dano extra de mascota");
     pig.setFireTicks(0);pig.addScoreboardTag("astral.sinestados");Bukkit.getPluginManager().callEvent(new EntityDamageByEntityEvent(p,pig,EntityDamageEvent.DamageCause.ENTITY_ATTACK,source,1));check(pig.getFireTicks()<=0,"jefe inmune no arde");pig.remove();
     var witch=pets.create("brujita",100);pets.state(p).pets.add(witch);pets.select(p,pets.str(witch,"uuid"));near(pets.manaCost(p,100),80,"Escoba descuenta antes de cobrar");
     var u=AuraSkillsApi.get().getUser(p.getUniqueId());near(u.getTraitModifier("astral_pet_mana").value(),20,"mana porcentual camino AuraSkills");
     pets.select(p,pets.str(witch,"uuid"));check(u.getTraitModifier("astral_pet_mana")==null,"quitar limpia rasgos AuraSkills");
     var snow=pets.create("nieve",100);pets.state(p).pets.add(snow);pets.select(p,pets.str(snow,"uuid"));
     check(Bukkit.getScoreboardManager().getMainScoreboard().getObjective("pet.def").getScore(p.getName()).getScore()==20,"Defensa integrada scoreboard");
     pets.select(p,pets.str(snow,"uuid"));check(Bukkit.getScoreboardManager().getMainScoreboard().getObjective("pet.def").getScore(p.getName()).getScore()==0,"guardar limpia Defensa");
     check(pets.ability(pets.create("brujita",1),"escoba")==0&&pets.ability(pets.create("brujita",50),"constelacion")>0,"habilidades desbloqueo 25/50");
     var capped=pets.create("llamita",1);pets.state(p).pets.add(capped);pets.select(p,pets.str(capped,"uuid"));pets.addXp(p,1e12,"mining");check(pets.level(pets.active(p))==100&&pets.experience(pets.active(p))==0,"XP tope 100 y sin sobrante");
     pets.select(p,pets.str(capped,"uuid"));
     // Doble mineral por evento real: hacer determinista SOLO la config del ensayo.
     var miner=pets.create("honguito",100);pets.state(p).pets.add(miner);pets.getConfig().set("mascotas.honguito.habilidades.mineral.por-nivel",.5);pets.select(p,pets.str(miner,"uuid"));
     var block=p.getWorld().getBlockAt(50,80,50);block.setType(Material.DIAMOND_ORE);var before=block.getState();block.setType(Material.AIR);
     var drop=p.getWorld().dropItem(block.getLocation(),new ItemStack(Material.DIAMOND));
     var ev=new org.bukkit.event.block.BlockDropItemEvent(block,before,p,new java.util.ArrayList<>(java.util.List.of(drop)));
     long countBefore=block.getWorld().getNearbyEntities(block.getLocation(),2,2,2).stream().filter(x->x instanceof Item).count();Bukkit.getPluginManager().callEvent(ev);
     check(block.getWorld().getNearbyEntities(block.getLocation(),2,2,2).stream().filter(x->x instanceof Item).count()>countBefore,"mineral doble por evento sin tocar bloques");
     pets.select(p,pets.str(miner,"uuid"));
     pets.save(p);getLogger().info("PETS RESULT checks="+checks+" failures=0");
    }
    case "publiccheck" -> {check(pets.enabled(other),"interruptor publico habilita segundo jugador");getLogger().info("PETS PUBLIC DONE");}
    case "privatecheck" -> {check(!pets.enabled(other)&&!other.getScoreboardTags().contains("astral.pet.new"),"volver privado libera sistema viejo");getLogger().info("PETS PRIVATE DONE");}
    case "auction-sell" -> {
     p.setOp(true);other.setOp(true);Bukkit.dispatchCommand(Bukkit.getConsoleSender(),"eco give PetGuest 10000");
     var i=pets.create("encapuchado",37);soldUuid=pets.str(i,"uuid");p.getInventory().setHeldItemSlot(0);p.getInventory().setItem(0,i);p.performCommand("ah sell 100");
     getLogger().info("PETS AUCTION SELL SENT");
    }
    case "auction-open" -> {
     check(p.getInventory().getItem(0)==null||!pets.pet(p.getInventory().getItem(0)),"CrazyAuctions venta retira item");
     other.performCommand("ah");getLogger().info("PETS AUCTION OPEN SENT");
    }
    case "auction-click" -> {
     var view=other.getOpenInventory();int slot=-1;for(int n=0;n<view.getTopInventory().getSize();n++)if(pets.pet(view.getTopInventory().getItem(n))){slot=n;break;}
     check(slot>=0,"CrazyAuctions listado conserva PDC");
     Bukkit.getPluginManager().callEvent(new InventoryClickEvent(view,InventoryType.SlotType.CONTAINER,slot,ClickType.LEFT,InventoryAction.PICKUP_ALL));
     getLogger().info("PETS AUCTION CLICK SENT");
    }
    case "auction-confirm" -> {
     var view=other.getOpenInventory();int slot=-1;for(int n=0;n<view.getTopInventory().getSize();n++){var i=view.getTopInventory().getItem(n);if(i!=null&&i.getType()==Material.LIME_STAINED_GLASS_PANE){slot=n;break;}}
     check(slot>=0,"CrazyAuctions abre confirmacion compra");
     Bukkit.getPluginManager().callEvent(new InventoryClickEvent(view,InventoryType.SlotType.CONTAINER,slot,ClickType.LEFT,InventoryAction.PICKUP_ALL));
     getLogger().info("PETS AUCTION CONFIRM SENT");
    }
    case "auction-check" -> {
     ItemStack bought=null;for(var i:other.getInventory().getContents())if(pets.pet(i)&&pets.str(i,"uuid").equals(soldUuid))bought=i;
     check(bought!=null&&pets.level(bought)==37,"CrazyAuctions compra conserva UUID y nivel37");
     check(bought.getItemMeta().getLore().getFirst().contains("EPICA"),"CrazyAuctions compra conserva lore");
     getLogger().info("PETS AUCTION DONE");
    }
    case "journal" -> {
     // Simular caida entre escribir diario y completar deposito; recuperar al iniciar.
     var pending=pets.create("llamita",41);p.getInventory().setItem(1,pending);p.saveData();
     var journal=new org.bukkit.configuration.file.YamlConfiguration();journal.set("item",pending);journal.set("accion","guardar");
     journal.save(new java.io.File(pets.getDataFolder(),"jugadores/"+p.getUniqueId()+".transferencia.yml"));
     pets.save(p);getLogger().info("PETS JOURNAL DONE");
    }
    case "restart" -> {check(pets.state(p).pets.size()>4,"persistencia tras reinicio");
     check(pets.state(p).pets.stream().filter(i->pets.level(i)==41).count()==1,"diario recupera deposito una sola vez");
     check(java.util.Arrays.stream(p.getInventory().getContents()).noneMatch(i->pets.pet(i)&&pets.level(i)==41),"recuperacion retira copia del inventario");check(pets.state(p).pets.stream().anyMatch(i->pets.level(i)==100),"niveles persistidos");getLogger().info("PETS RESTART DONE");}
   }
  }catch(Throwable ex){getLogger().severe("PETS FAIL "+ex);ex.printStackTrace();}return true;
 }
}'''

BOT=r'''const mc=require(process.argv[2]+'/minecraft-protocol');
const c=mc.createClient({host:'127.0.0.1',port:25639,username:process.argv[3],auth:'offline',version:'26.1.2'});
c.on('position',p=>c.write('teleport_confirm',{teleportId:p.teleportId}));c.on('error',e=>console.log(e.message));'''

def run(a):
    work=Path(tempfile.mkdtemp(prefix='mascotas-paper-',dir=ROOT/'.local'))
    server=work/'paper';server.mkdir()
    for name in ('libraries','versions','cache'):
        shutil.copytree(a.base/name,server/name)
    shutil.copyfile(a.base/'paper.jar',server/'paper.jar')
    (server/'eula.txt').write_text('eula=true\n')
    (server/'server.properties').write_text('server-ip=127.0.0.1\nserver-port=25639\nonline-mode=false\nlevel-name=probe\nlevel-type=minecraft:flat\ngenerate-structures=false\nspawn-protection=0\nmanagement-server-enabled=false\nview-distance=2\nsimulation-distance=2\n')
    plugins=server/'plugins';plugins.mkdir()
    for jar in ('auraskills.jar','mythicmobs.jar','bettermodel.jar'):
        shutil.copyfile(a.base/'plugins'/jar,plugins/jar)
    shutil.copytree(a.base/'plugins/AuraSkills',plugins/'AuraSkills',ignore=shutil.ignore_patterns('userdata','backups'))
    for sub in ('mobs','skills'):
        target=plugins/'MythicMobs'/sub;target.mkdir(parents=True)
        shutil.copyfile(ROOT/f'build/mythicmobs/{sub}/mascotas.yml',target/'mascotas.yml')
    shutil.copyfile(ROOT/'build/mascotas-hypixel/AstralMascotas.jar',plugins/'AstralMascotas.jar')
    if a.auctions:
        shutil.copyfile(a.auctions,plugins/'CrazyAuctions.jar')
        # Mismo ajuste que traducciones.py ya instala en remoto: los defaults viejos
        # de CrazyAuctions no son NamespacedKey validas en Paper 26.1.
        target=plugins/'CrazyAuctions';target.mkdir()
        with zipfile.ZipFile(a.auctions) as z:
            cfg=z.read('config.yml').decode().replace("Sold-Item-Sound: 'UI_BUTTON_CLICK'","Sold-Item-Sound: 'entity.experience_orb.pickup'").replace("    Sound: 'UI_BUTTON_CLICK'","    Sound: 'ui.button.click'")
        (target/'config.yml').write_text(cfg,encoding='utf8')
        for name in ('Vault.jar','EssentialsX.jar'):shutil.copyfile(a.base/'plugins'/name,plugins/name)
    src=work/'PetsProbe.java';src.write_text(PROBE,encoding='utf8')
    deps=[*server.joinpath('libraries').rglob('*.jar'),*plugins.glob('*.jar')]
    subprocess.run([str(a.java),'-m','jdk.compiler/com.sun.tools.javac.Main','-encoding','UTF-8','-classpath',os.pathsep.join(map(str,deps)),'-d',str(work),str(src)],check=True)
    with zipfile.ZipFile(plugins/'PetsProbe.jar','w') as z:
        for cls in sorted((work/'astral').glob('PetsProbe*.class')):z.write(cls,'astral/'+cls.name)
        z.writestr('plugin.yml',"name: PetsProbe\nversion: 1\nmain: astral.PetsProbe\napi-version: '26.1.2'\ndepend: [AstralMascotas]\nsoftdepend: [CrazyAuctions, Essentials]\ncommands:\n  petsprobe: {}\n")
    bot=work/'bot.cjs';bot.write_text(BOT)
    logfile=work/'paper.log';print('Ensayo:',work,flush=True)
    def log():return logfile.read_text(encoding='utf8',errors='replace')
    with logfile.open('w',encoding='utf8') as output:
        for phase in range(2):
            process=subprocess.Popen([str(a.java),'-Xms512M','-Xmx1800M','-jar','paper.jar','--nogui'],cwd=server,stdin=subprocess.PIPE,stdout=output,stderr=subprocess.STDOUT,text=True,encoding='utf8')
            bots=[]
            def command(s):process.stdin.write(s+'\n');process.stdin.flush()
            def waitfor(text,start=0,timeout=120):
                for _ in range(timeout):
                    if 'PETS FAIL' in log():raise AssertionError('Fallo del probe; '+str(logfile))
                    if text in log()[start:]:return
                    if process.poll() is not None:raise RuntimeError('Paper termino: '+str(logfile))
                    time.sleep(1)
                raise TimeoutError(text+'; '+str(logfile))
            start=0 if phase==0 else len(log())
            try:
                waitfor('For help, type',start)
                for name in ('ByTrainx','PetGuest'):
                    bots.append(subprocess.Popen([str(a.node),str(bot),str(a.node_modules),name],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL))
                waitfor('PetGuest joined the game',start);waitfor('ByTrainx joined the game',start);time.sleep(5)
                if phase==0:
                    command('petsprobe base');waitfor('PETS ASYNC DONE',start,30)
                    command('petsprobe combat');waitfor('PETS RESULT',start,30)
                    command('mascotasnuevas publico');time.sleep(2);command('petsprobe publiccheck');waitfor('PETS PUBLIC DONE',start,15)
                    command('mascotasnuevas privado');time.sleep(2);command('petsprobe privatecheck');waitfor('PETS PRIVATE DONE',start,15)
                    if a.auctions:
                        for step in ('sell','open','click','confirm','check'):
                            command('petsprobe auction-'+step);time.sleep(2)
                        waitfor('PETS AUCTION DONE',start,30)
                    command('petsprobe journal');waitfor('PETS JOURNAL DONE',start,15)
                else:
                    command('petsprobe restart');waitfor('PETS RESTART DONE',start,30)
                if 'PETS FAIL' in log():raise AssertionError(str(logfile))
            finally:
                for b in bots:b.terminate()
                if process.poll() is None:command('stop');process.wait(timeout=60)
    print('\n'.join(l for l in log().splitlines() if 'PETS ' in l),flush=True)
    print('CrazyAuctions: compraventa local probada.' if a.auctions else 'CrazyAuctions: falta pasar --auctions para ensayar compraventa.')

if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    for name in ('java','base','node','node-modules'):ap.add_argument('--'+name,type=Path,required=True)
    ap.add_argument('--auctions',type=Path)
    a=ap.parse_args()
    for k,v in vars(a).items():
        if v is not None:setattr(a,k,v.resolve())
    run(a)
