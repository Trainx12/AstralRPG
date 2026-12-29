"""Ensayo aislado Paper 26.1.2: dos clientes, AuraSkills/Mythic/Vault/Essentials reales; no toca servidor remoto.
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
import java.math.BigDecimal;
public final class PetsProbe extends JavaPlugin {
 AstralMascotas pets;int checks; String soldUuid;
 public void onEnable(){Bukkit.getPluginManager().registerEvents(new org.bukkit.event.Listener(){
  @org.bukkit.event.EventHandler(priority=org.bukkit.event.EventPriority.MONITOR,ignoreCancelled=true)
  public void restore(EntityDamageEvent e){if(e.getEntity().getScoreboardTags().contains("astral.test.reponer")){e.getEntity().removeScoreboardTag("astral.test.reponer");e.setDamage(10);}}
 },this);}
 void check(boolean b,String msg){if(!b)throw new AssertionError(msg);checks++;getLogger().info("PETS PASS "+msg);}
 void near(double a,double b,String msg){check(Math.abs(a-b)<.01,msg+" ("+a+"/"+b+")");}
 public boolean onCommand(org.bukkit.command.CommandSender sender,org.bukkit.command.Command c,String label,String[] args){
  try {pets=(AstralMascotas)Bukkit.getPluginManager().getPlugin("AstralMascotas");Player p=Bukkit.getPlayerExact("ByTrainx"),other=Bukkit.getPlayerExact("PetGuest");
   switch(args[0]) {
    case "base" -> {
     check(p!=null&&other!=null,"dos clientes reales");
     check(pets.enabled(p)&&!pets.enabled(other),"interruptor privado");
     check(pets.newBalance(p)&&!pets.newBalance(other),"balance nuevo solo ByTrainx por defecto");
     check(!pets.deposit(other,0),"comun no deposita");
     var board=Bukkit.getScoreboardManager().getMainScoreboard();var o=board.getObjective("plv_llamita");if(o==null)o=board.registerNewObjective("plv_llamita","dummy");o.getScore(p.getName()).setScore(23);
     var perm=p.addAttachment(this);perm.setPermission("astral.mascota.llamita",true);pets.migrate(p);
     int count=pets.state(p).pets.size();pets.migrate(p);check(count==pets.state(p).pets.size(),"migracion unica");
     ItemStack migrated=pets.state(p).pets.getFirst();check(pets.level(migrated)==23&&pets.experience(migrated)==0,"migracion conserva nv23 XP0");
     check(pets.create("fenix",100).getType()==Material.PAPER,"item no utilizable");
     var item=pets.create("encapuchado",37,"epic");byte[] bytes=item.serializeAsBytes();var clone=ItemStack.deserializeBytes(bytes);
     check(pets.pet(clone)&&pets.level(clone)==37&&pets.str(clone,"uuid").equals(pets.str(item,"uuid")),"PDC serializacion nativa Paper");
     check(item.getItemMeta().getMaxStackSize()==1,"no apilable");
     double total=0;var curve=pets.getConfig().getIntegerList("curva");for(int n:curve)total+=n;
     check(curve.size()==99&&curve.getFirst()==100,"curva 99 pasos 1 a 100");
     for(String rarity:new String[]{"common","rare","epic","legendary"})getLogger().info("PETS TOTAL "+rarity+"="+total*pets.getConfig().getDouble("rareza-xp."+rarity));
     p.getInventory().setItem(0,item);check(pets.deposit(p,0),"depositar");check(p.getInventory().getItem(0)==null,"deposito retira item");
     pets.menu(p,0);var view=p.getOpenInventory();ItemStack shown=view.getTopInventory().getItem(20);
     check(pets.pet(shown),"menu muestra mascota almacenada");
     check(view.getTopInventory().getItem(48)!=null&&view.getTopInventory().getItem(48).getType()==Material.AMETHYST_CLUSTER,"boton Criadora presente para ByTrainx");
     // Lore con proyeccion Nv 25/50/100
     String loreJoined=String.join(" | ",shown.getItemMeta().getLore());
     check(loreJoined.contains("25:")&&loreJoined.contains("50:")&&loreJoined.contains("100:"),"lore muestra proyeccion Nv25/50/100");
     var event=new InventoryClickEvent(view,InventoryType.SlotType.CONTAINER,20,ClickType.NUMBER_KEY,InventoryAction.HOTBAR_SWAP,0);
     Bukkit.getPluginManager().callEvent(event);check(event.isCancelled(),"tecla numerica no roba item visual");p.closeInventory();
     double hp=p.getAttribute(Attribute.MAX_HEALTH).getValue(),speed=p.getAttribute(Attribute.MOVEMENT_SPEED).getValue();
     pets.select(p,pets.str(migrated,"uuid"));
     double expectedVida=4.0*(0.2+0.8*(23-1)/99.0);
     near(p.getAttribute(Attribute.MAX_HEALTH).getValue(),hp*(1+expectedVida/100.0),"vida porcentual con escala temprana 20-100%");
     check(p.getAttribute(Attribute.MOVEMENT_SPEED).getValue()>speed,"velocidad aplicada");
     // Bonus temprano Nv 1 = 20% del valor final (Nube Rara al Nv 1 = 20%, Comun = 13.33%)
     near(pets.ability(pets.create("ghastito",1,"rare"),"nube",true),20.0,"Nube Rara Nv1 arranca en 20%");
     near(pets.ability(pets.create("ghastito",1,"common"),"nube",true),13.333,"Nube Comun Nv1 escala por rareza");
     check(pets.xpFactor(migrated,"fighting")==1,"Todo recibe XP completa");
     pets.select(p,pets.str(item,"uuid"));var active=pets.active(p);
     near(pets.xpFactor(active,"fighting"),1,"tipo combate 100%");near(pets.xpFactor(active,"mining"),.33,"otro tipo 33%");
     double xp=pets.experience(active);pets.addXp(p,1,"mining");
     near(pets.experience(active)-xp,pets.getConfig().getDouble("xp-multiplicador")*0.4*0.33,"XP convertida con peso mineria 0.4 y otro tipo 0.33");
     pets.select(p,pets.str(active,"uuid"));near(p.getAttribute(Attribute.MAX_HEALTH).getValue(),hp,"guardar quita vida");near(p.getAttribute(Attribute.MOVEMENT_SPEED).getValue(),speed,"guardar quita velocidad");
     check(pets.withdraw(p,1),"sacar item");check(pets.level(p.getInventory().getItem(0))==37,"sacar conserva nivel");
     check(pets.state(p).pets.size()==1,"sacar no duplica");
     // AuraSkills real: ritmo normal sigue igual
     ItemStack combat=pets.create("canonero",1,"rare");pets.state(p).pets.add(combat);pets.select(p,pets.str(combat,"uuid"));
     var u=AuraSkillsApi.get().getUser(p.getUniqueId());
     Bukkit.getPluginManager().callEvent(new XpGainEvent(p,u,Skills.FIGHTING,null,.1));
     Bukkit.getScheduler().runTaskLater(this,()->{near(pets.experience(pets.active(p)),.1*pets.getConfig().getDouble("xp-multiplicador"),"evento real AuraSkills otorga XP ritmo normal");getLogger().info("PETS ASYNC DONE");},3);
    }
    case "combat" -> {
     // Fenix Legendario Nv 100: rescate por evento Bukkit, defensa % y cooldown entre invocaciones.
     var f=pets.create("fenix",100,"legendary");pets.state(p).pets.add(f);pets.select(p,pets.str(f,"uuid"));p.setGameMode(GameMode.SURVIVAL);p.setHealth(2);
     check(Bukkit.getScoreboardManager().getMainScoreboard().getObjective("pet.defpct").getScore(p.getName()).getScore()==800,"Fenix Nv100 da +8% Defensa (pet.defpct=800)");
     check(Bukkit.getScoreboardManager().getMainScoreboard().getObjective("pet.def").getScore(p.getName()).getScore()==0,"balance nuevo no usa pet.def plano");
     p.addScoreboardTag("astral.test.reponer");var hit=new EntityDamageEvent(p,EntityDamageEvent.DamageCause.CUSTOM,.1);Bukkit.getPluginManager().callEvent(hit);
     check(hit.isCancelled()&&p.getHealth()>2,"Fenix Legendario rescata dano repuesto por MONITOR anterior");
     pets.select(p,pets.str(f,"uuid"));pets.select(p,pets.str(f,"uuid"));p.setHealth(2);
     var again=new EntityDamageEvent(p,EntityDamageEvent.DamageCause.CUSTOM,10);Bukkit.getPluginManager().callEvent(again);check(!again.isCancelled(),"guardar/reinvocar no borra cooldown");
     var pig=p.getWorld().spawn(p.getLocation().add(2,0,0),Pig.class);pig.setAI(false);p.setHealth(10);
     var source=org.bukkit.damage.DamageSource.builder(org.bukkit.damage.DamageType.PLAYER_ATTACK).withCausingEntity(p).withDirectEntity(p).build();
     var damage=new EntityDamageByEntityEvent(p,pig,EntityDamageEvent.DamageCause.ENTITY_ATTACK,source,5);
     Bukkit.getPluginManager().callEvent(damage);check(damage.getDamage()>5,"dano extra de mascota");
     pig.setFireTicks(0);pig.addScoreboardTag("astral.sinestados");Bukkit.getPluginManager().callEvent(new EntityDamageByEntityEvent(p,pig,EntityDamageEvent.DamageCause.ENTITY_ATTACK,source,1));check(pig.getFireTicks()<=0,"jefe inmune no arde");pig.remove();
     var witch=pets.create("brujita",100,"legendary");pets.state(p).pets.add(witch);pets.select(p,pets.str(witch,"uuid"));near(pets.manaCost(p,100),80,"Escoba descuenta antes de cobrar");
     var u=AuraSkillsApi.get().getUser(p.getUniqueId());near(u.getTraitModifier("astral_pet_mana").value(),20,"mana porcentual camino AuraSkills");
     pets.select(p,pets.str(witch,"uuid"));check(u.getTraitModifier("astral_pet_mana")==null,"quitar limpia rasgos AuraSkills");
     var snow=pets.create("nieve",100,"rare");pets.state(p).pets.add(snow);pets.select(p,pets.str(snow,"uuid"));
     check(Bukkit.getScoreboardManager().getMainScoreboard().getObjective("pet.defpct").getScore(p.getName()).getScore()==500,"Nieve Rara Nv100 da +5% Defensa (pet.defpct=500)");
     pets.select(p,pets.str(snow,"uuid"));check(Bukkit.getScoreboardManager().getMainScoreboard().getObjective("pet.defpct").getScore(p.getName()).getScore()==0,"guardar limpia Defensa %");
     check(pets.ability(pets.create("brujita",1,"legendary"),"escoba",true)==0&&pets.ability(pets.create("brujita",50,"legendary"),"constelacion",true)>0,"habilidades desbloqueo 25/50");
     check(pets.ability(pets.create("honguito",50,"common"),"esporas_oro",true)==0&&pets.ability(pets.create("honguito",50,"rare"),"esporas_oro",true)>0,"habilidades por rareza: Comun 1, Rara 2");
     check(pets.special(pets.create("honguito",100,"epic"),"fortuna_total",true)==0&&pets.special(pets.create("honguito",100,"legendary"),"fortuna_total",true)==10.0,"especial Legendaria solo en Legendaria");
     // Tope de XP por minuto: minar en rafaga NO supera el tope, y es 0.4x del tope de combate!
     var minerBurst=pets.create("honguito",1,"common");pets.state(p).pets.add(minerBurst);pets.select(p,pets.str(minerBurst,"uuid"));
     // Forzar ventana limpia en ByTrainx para medir exactamente 1 minuto de rafaga minera vs combate.
     var stP=pets.state(p);
     try{var fws=stP.getClass().getDeclaredField("xpWindowStart");fws.setAccessible(true);fws.setLong(stP,0L);}catch(Exception ex){throw new RuntimeException(ex);}
     double beforeTot=pets.totalXp(pets.level(minerBurst),pets.experience(minerBurst),"common",true);
     pets.addXp(p,1e9,"mining",true);
     double gainedMine=pets.totalXp(pets.level(minerBurst),pets.experience(minerBurst),"common",true)-beforeTot;
     double expectedMineCap=pets.getConfig().getDouble("xp-tope-por-minuto")*0.4;
     near(gainedMine,expectedMineCap,"minar en rafaga respeta tope estricto (x0.4)");
     check(pets.isCapped(p),"estado marcado como tope alcanzado");
     check(pets.level(minerBurst)<35,"rafaga minera de 1e9 XP no dispara a Nv66+");
     // Comparar contra rafaga de combate (ventana limpia)
     var fighterBurst=pets.create("canonero",1,"common");pets.state(p).pets.add(fighterBurst);pets.select(p,pets.str(fighterBurst,"uuid"));
     try{var fws=stP.getClass().getDeclaredField("xpWindowStart");fws.setAccessible(true);fws.setLong(stP,0L);}catch(Exception ex){throw new RuntimeException(ex);}
     double beforeFight=pets.totalXp(pets.level(fighterBurst),pets.experience(fighterBurst),"common",true);
     pets.addXp(p,1e9,"fighting",true);
     double gainedFight=pets.totalXp(pets.level(fighterBurst),pets.experience(fighterBurst),"common",true)-beforeFight;
     double expectedFightCap=pets.getConfig().getDouble("xp-tope-por-minuto")*pets.getConfig().getDouble("xp-margen-tope");
     near(gainedFight,expectedFightCap,"combate en rafaga respeta tope de combate");
     check(gainedFight>gainedMine*2.0,"minar en rafaga da mucho menos XP por minuto que pelear");
     // Admin uncapped llega a 100 exacto
     var capped=pets.create("llamita",1,"common");pets.state(p).pets.add(capped);pets.select(p,pets.str(capped,"uuid"));
     pets.addXp(p,1e12,"mining",false);check(pets.level(pets.active(p))==100&&pets.experience(pets.active(p))==0,"XP tope 100 y sin sobrante");
     pets.select(p,pets.str(capped,"uuid"));
     // Honguito Legendario: Esporas de oro (tags astral.pmv*) + Fortuna del Honguito (+10% toda plata excepto /pay)
     var hongLeg=pets.create("honguito",100,"legendary");pets.state(p).pets.add(hongLeg);pets.select(p,pets.str(hongLeg,"uuid"));
     int pmv=0;for(int b=0;b<6;b++)if(p.getScoreboardTags().contains("astral.pmv"+b))pmv+=(1<<b);
     check(pmv==15,"Honguito Legendario Nv100 activa astral.pmv=15% (10% x 3/2)");
     var evBal=new net.ess3.api.events.UserBalanceUpdateEvent(p,BigDecimal.valueOf(1000),BigDecimal.valueOf(2000),net.ess3.api.events.UserBalanceUpdateEvent.Cause.API);
     Bukkit.getPluginManager().callEvent(evBal);
     near(evBal.getNewBalance().doubleValue(),2100.0,"Honguito Legendario da +10% a plata ganada (API/mobs/minas)");
     var evPay=new net.ess3.api.events.UserBalanceUpdateEvent(p,BigDecimal.valueOf(1000),BigDecimal.valueOf(2000),net.ess3.api.events.UserBalanceUpdateEvent.Cause.COMMAND_PAY);
     Bukkit.getPluginManager().callEvent(evPay);
     near(evPay.getNewBalance().doubleValue(),2000.0,"Honguito Legendario NO multiplica /pay");
     // Doble mineral por evento real
     pets.getConfig().set("mascotas.honguito.habilidades.mineral.por-nivel",.5);
     var block=p.getWorld().getBlockAt(50,80,50);block.setType(Material.DIAMOND_ORE);var before=block.getState();block.setType(Material.AIR);
     var drop=p.getWorld().dropItem(block.getLocation(),new ItemStack(Material.DIAMOND));
     var ev=new org.bukkit.event.block.BlockDropItemEvent(block,before,p,new java.util.ArrayList<>(java.util.List.of(drop)));
     long countBefore=block.getWorld().getNearbyEntities(block.getLocation(),2,2,2).stream().filter(x->x instanceof Item).count();Bukkit.getPluginManager().callEvent(ev);
     check(block.getWorld().getNearbyEntities(block.getLocation(),2,2,2).stream().filter(x->x instanceof Item).count()>countBefore,"mineral doble por evento sin tocar bloques");
     pets.select(p,pets.str(hongLeg,"uuid"));
     var legacy=pets.create("encapuchado",42,"rare");p.getInventory().setHeldItemSlot(0);p.getInventory().setItem(0,legacy);
     var useLegacy=new org.bukkit.event.player.PlayerInteractEvent(p,org.bukkit.event.block.Action.RIGHT_CLICK_AIR,legacy,null,org.bukkit.block.BlockFace.UP,EquipmentSlot.HAND);
     Bukkit.getPluginManager().callEvent(useLegacy);
     check(useLegacy.isCancelled()&&p.getInventory().getItem(0)==null&&pets.state(p).pets.stream().anyMatch(i->pets.str(i,"uuid").equals(pets.str(legacy,"uuid"))),"clic derecho migra objeto antiguo conservando UUID");
     // Punto 2c: Sorteo gacha, repetidas (siempre mascota salvo Legendaria -> 100.000$) y fusion de 4 iguales!
     int prevPets=pets.state(p).pets.size();
     String res1=pets.awardGachaPet(p,"pradera");
     check(res1.startsWith("pet:"),"gacha sortea rareza y entrega mascota");
     String res2=pets.awardGachaPet(p,"pradera","common");
     check(res2.equals("pet:common")&&pets.state(p).pets.size()==prevPets+2,"repetida no Legendaria entrega mascota para fusionar");
     // Agregar 3 copias mas de pradera comun (1 a Nv100) y fusionar 4 -> 1 Rara conservando XP total!
     var bestPrad=pets.create("pradera",100,"common");
     pets.state(p).pets.add(bestPrad);pets.state(p).pets.add(pets.create("pradera",1,"common"));pets.state(p).pets.add(pets.create("pradera",5,"common"));
     int beforeFuse=pets.state(p).pets.size();
     pets.openCriadora(p);check(p.getOpenInventory().getTitle().contains("Criadora"),"Criadora abre ventana sin comandos");p.closeInventory();
     ItemStack fused=pets.fuse(p,"pradera","common");
     check(pets.state(p).pets.size()==beforeFuse-3,"fusion consume exactamente 3 copias");
     check("rare".equals(pets.str(fused,"rareza")),"fusion sube rareza Comun -> Rara");
     check(pets.level(fused)>40&&pets.level(fused)<100,"fusion convierte XP total de Comun Nv100 a curva Rara (Nv "+pets.level(fused)+")");
     // Fusionar Todo en cadena: 16 sabana Comun (1 a Nv100, otra activa) + 4 frondoso Comun -> 1 sabana Epica (activa) + 1 frondoso Raro!
     var sabBest=pets.create("sabana",100,"common");
     var sabAct=pets.create("sabana",1,"common");
     pets.state(p).pets.add(sabBest);pets.state(p).pets.add(sabAct);
     for(int k=0;k<14;k++)pets.state(p).pets.add(pets.create("sabana",1,"common"));
     for(int k=0;k<4;k++)pets.state(p).pets.add(pets.create("frondoso",1,"common"));
     pets.select(p,pets.str(sabAct,"uuid"));
     int beforeAll=pets.state(p).pets.size();
     int plannedAll=pets.countPossibleFusions(p);
     check(plannedAll>=6,"countPossibleFusions detecta cadena completa ("+plannedAll+")");
     pets.openCriadora(p);
     ItemStack fuseAllBtn=p.getOpenInventory().getTopInventory().getItem(49);
     check(fuseAllBtn!=null&&fuseAllBtn.getType()==Material.ANVIL,"boton Fusionar Todo visible en Criadora");
     p.closeInventory();
     pets.openFusionAllConfirm(p);
     check(p.getOpenInventory().getTitle().contains("Confirmar Fusionar Todo"),"ventana de confirmacion Fusionar Todo abre");
     p.closeInventory();
     int fusedAll=pets.fuseAll(p);
     check(fusedAll==plannedAll,"fuseAll ejecuta exactamente las fusiones planeadas ("+fusedAll+")");
     check(pets.state(p).pets.size()==beforeAll-fusedAll*3,"fuseAll consume 3 copias por cada fusion");
     check(pets.countPossibleFusions(p)==0,"despues de fuseAll no quedan fusiones pendientes");
     check(pets.fuseAll(p)==0,"fuseAll sin pendientes devuelve 0 sin error");
     var sabEpic=pets.state(p).pets.stream().filter(x->"sabana".equals(pets.str(x,"tipo"))&&"epic".equals(pets.str(x,"rareza"))).findFirst().orElse(null);
     check(sabEpic!=null&&pets.level(sabEpic)>20&&pets.level(sabEpic)<100,"cadena 16 Comun -> 1 Epica conserva XP total (Nv "+(sabEpic==null?-1:pets.level(sabEpic))+")");
     check(pets.active(p)!=null&&pets.str(pets.active(p),"uuid").equals(pets.str(sabEpic,"uuid")),"mascota activa consumida se transfiere a la resultante de la cadena");
     check(pets.state(p).pets.stream().anyMatch(x->"frondoso".equals(pets.str(x,"tipo"))&&"rare".equals(pets.str(x,"rareza"))),"fuseAll fusiona multiples especies a la vez");
     pets.openCriadora(p);
     ItemStack fuseAllEmpty=p.getOpenInventory().getTopInventory().getItem(49);
     check(fuseAllEmpty!=null&&fuseAllEmpty.getType()==Material.GRAY_DYE,"sin pendientes el boton Fusionar Todo pasa a inactivo");
     p.closeInventory();
     // Si ya tiene Legendaria -> compensa $100.000 en vez de dar item
     int beforeComp=pets.state(p).pets.size();
     String resComp=pets.awardGachaPet(p,"honguito");
     check(resComp.equals("comp_legendary")&&pets.state(p).pets.size()==beforeComp,"duplicada teniendo Legendaria compensa $100.000 sin dar item");
     int priorCollection=pets.state(p).pets.size();long priorInventory=java.util.Arrays.stream(p.getInventory().getContents()).filter(pets::pet).count();
     for(int n=0;n<60;n++)pets.onCommand(Bukkit.getConsoleSender(),pets.getCommand("mascotaadmin"),"mascotaadmin",new String[]{"dar","encapuchado","1",p.getName(),"common"});
     check(pets.state(p).pets.size()==priorCollection+60,"admin entrega más de 54 directamente a colección");
     check(java.util.Arrays.stream(p.getInventory().getContents()).filter(pets::pet).count()==priorInventory,"premios nunca entran al inventario");
     pets.save(p);getLogger().info("PETS RESULT checks="+checks+" failures=0");
    }
    case "publiccheck" -> {
     // Modo publico con balance-nuevo-publico=false: PetGuest ve UI clasica, balance viejo (pet.def plano), pero YA tiene tope de XP!
     check(pets.enabled(other)&&pets.newUi(p)&&!pets.newUi(other),"interruptor publico habilita segundo jugador con UI clasica");
     check(!pets.newBalance(other),"segundo jugador mantiene balance viejo mientras balance-nuevo-publico=false");
     var gSnow=pets.create("nieve",100,"rare");pets.state(other).pets.add(gSnow);pets.select(other,pets.str(gSnow,"uuid"));
     check(Bukkit.getScoreboardManager().getMainScoreboard().getObjective("pet.def").getScore(other.getName()).getScore()==20,"jugador comun usa pet.def plano (20) en modo viejo");
     check(Bukkit.getScoreboardManager().getMainScoreboard().getObjective("pet.defpct").getScore(other.getName()).getScore()==0,"jugador comun no usa pet.defpct en modo viejo");
     // Tope de XP publico aplica a jugador comun en modo viejo!
     var gHong=pets.create("honguito",1,"epic");pets.state(other).pets.add(gHong);pets.select(other,pets.str(gHong,"uuid"));
     pets.addXp(other,1e9,"mining",true);
     check(pets.level(gHong)<25&&pets.isCapped(other),"tope de XP urgente frena rafaga minera en jugador comun (Nv "+pets.level(gHong)+")");
     pets.select(other,pets.str(gHong,"uuid"));
     pets.menu(other,0);check(other.getOpenInventory().getTopInventory().getItem(49).getType()==Material.BONE,"segundo jugador ve ventana clasica de Mascotas");other.closeInventory();
     pets.save(other);
     getLogger().info("PETS PUBLIC DONE");
    }
    case "balancecheck" -> {
     // Al abrir /mascotasnuevas balance si: PetGuest migra una vez a Comun sin bajar nivel y pasa a balance nuevo!
     check(pets.newBalance(other),"balance nuevo abierto a todos");
     boolean allCommon=pets.state(other).pets.stream().allMatch(x->"common".equals(pets.str(x,"rareza")));
     check(allCommon,"migracion unica pasa mascotas existentes de PetGuest a Comun");
     check(pets.state(other).pets.stream().anyMatch(x->"nieve".equals(pets.str(x,"tipo"))&&pets.level(x)==100),"migracion conserva nivel 100 sin bajar");
     // Verifica respaldo previo creado
     var backups=pets.getDataFolder().listFiles((d,n)->n.startsWith("respaldo-pre-rarezas-"));
     check(backups!=null&&backups.length>0,"respaldo automatico creado al abrir balance nuevo");
     getLogger().info("PETS BALANCE DONE");
    }
    case "privatecheck" -> {check(!pets.enabled(other)&&!other.getScoreboardTags().contains("astral.pet.new"),"volver privado libera sistema viejo");getLogger().info("PETS PRIVATE DONE");}
    case "auction-sell" -> {
     p.setOp(true);other.setOp(true);Bukkit.dispatchCommand(Bukkit.getConsoleSender(),"eco give PetGuest 10000");
     var i=pets.create("encapuchado",37,"epic");soldUuid=pets.str(i,"uuid");p.getInventory().setHeldItemSlot(0);p.getInventory().setItem(0,i);p.performCommand("ah sell 100");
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
     var pending=pets.create("llamita",41,"common");p.getInventory().setItem(1,pending);p.getInventory().setItem(2,pets.create("encapuchado",43,"rare"));p.saveData();
     var journal=new org.bukkit.configuration.file.YamlConfiguration();journal.set("item",pending);journal.set("accion","guardar");
     journal.save(new java.io.File(pets.getDataFolder(),"jugadores/"+p.getUniqueId()+".transferencia.yml"));
     pets.save(p);getLogger().info("PETS JOURNAL DONE");
    }
    case "restart" -> {check(pets.state(p).pets.size()>54,"persistencia de colecci?n ampliada tras reinicio");check(pets.state(p).pets.stream().anyMatch(i->pets.level(i)==43)&&java.util.Arrays.stream(p.getInventory().getContents()).noneMatch(i->pets.pet(i)&&pets.level(i)==43),"entrada convierte mascota antigua a colecci?n");
     check(pets.state(p).pets.stream().filter(i->pets.level(i)==41).count()==1,"diario recupera deposito una sola vez");
     check(java.util.Arrays.stream(p.getInventory().getContents()).noneMatch(i->pets.pet(i)&&pets.level(i)==41),"recuperacion retira copia del inventario");check(pets.state(p).pets.stream().anyMatch(i->pets.level(i)==100),"niveles persistidos");getLogger().info("PETS RESTART DONE");}
   }
  }catch(Throwable ex){getLogger().severe("PETS FAIL "+ex);ex.printStackTrace();}return true;
 }
}'''

BOT=r'''const mc=require(process.argv[2]+'/minecraft-protocol');
const c=mc.createClient({host:'127.0.0.1',port:25639,username:process.argv[3],auth:'offline',version:'26.1.2',checkTimeoutInterval:120000});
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
    for jar in ('auraskills.jar','mythicmobs.jar','bettermodel.jar','Vault.jar','EssentialsX.jar'):
        shutil.copyfile(a.base/'plugins'/jar,plugins/jar)
    shutil.copytree(a.base/'plugins/AuraSkills',plugins/'AuraSkills',ignore=shutil.ignore_patterns('userdata','backups'))
    for sub in ('mobs','skills'):
        target=plugins/'MythicMobs'/sub;target.mkdir(parents=True)
        shutil.copyfile(ROOT/f'build/mythicmobs/{sub}/mascotas.yml',target/'mascotas.yml')
    shutil.copyfile(ROOT/'build/mascotas-hypixel/AstralMascotas.jar',plugins/'AstralMascotas.jar')
    if a.auctions:
        shutil.copyfile(a.auctions,plugins/'CrazyAuctions.jar')
        target=plugins/'CrazyAuctions';target.mkdir()
        with zipfile.ZipFile(a.auctions) as z:
            cfg=z.read('config.yml').decode().replace("Sold-Item-Sound: 'UI_BUTTON_CLICK'","Sold-Item-Sound: 'entity.experience_orb.pickup'").replace("    Sound: 'UI_BUTTON_CLICK'","    Sound: 'ui.button.click'")
        (target/'config.yml').write_text(cfg,encoding='utf8')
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
                    command('mascotasnuevas balance si');time.sleep(2);command('petsprobe balancecheck');waitfor('PETS BALANCE DONE',start,15)
                    command('mascotasnuevas balance no');time.sleep(1)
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
