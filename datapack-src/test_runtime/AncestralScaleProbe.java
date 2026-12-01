package astraltest;
import org.bukkit.*;
import org.bukkit.attribute.Attribute;
import org.bukkit.entity.*;
import org.bukkit.command.*;
import org.bukkit.plugin.java.JavaPlugin;
import kr.toxicity.model.api.BetterModel;
import java.util.*;

/** Instrumentacion exclusiva de Paper local; no instalar en produccion. */
public final class AncestralScaleProbe extends JavaPlugin implements org.bukkit.event.Listener {
 int tick=0, failures=0, samples=0, redrawBefore=0, redrawRecreate=0;
 final Set<Integer> unloaded=new HashSet<>();
 int redraws(){try{var p=Bukkit.getPluginManager().getPlugin("AstralTamanos");var f=p.getClass().getDeclaredField("redibujados");f.setAccessible(true);return f.getInt(p);}catch(Exception ex){throw new RuntimeException(ex);}}
 @org.bukkit.event.EventHandler public void unload(org.bukkit.event.world.ChunkUnloadEvent e){if(e.getChunk().getZ()==(3000>>4) && Set.of(187,191,195,199,203,207).contains(e.getChunk().getX())){unloaded.add(e.getChunk().getX());getLogger().info("ANCESTRAL UNLOADED x="+e.getChunk().getX());}}

 @Override public void onEnable(){Bukkit.getPluginManager().registerEvents(this,this);BetterModel.eventBus().subscribe(this::isEnabled,kr.toxicity.model.api.event.CreateEntityTrackerEvent.class,event->{
  var t=event.tracker();getLogger().info("ANCESTRAL CREATE uuid="+t.sourceEntity().uuid()+" model="+t.name()+" entityScale="+t.sourceEntity().scale()+" scaler="+t.scaler().scale(t));
 });}
 final Map<UUID,String> names=new LinkedHashMap<>();
 final Map<UUID,Double> initial=new HashMap<>();
 final Map<UUID,Object> trackers=new HashMap<>();
 @Override public boolean onCommand(CommandSender s,Command c,String l,String[] a) {
  if(a[0].equals("start")) {
   String[] mids={"momia_ancestral","yeti_ancestral","golem_forja_ancestral","cangrejo_ancestral","chaman_ancestral","yeti"};
   World w=Bukkit.getWorlds().getFirst(); int i=0;
   for(int k=0;k<6;k++)w.getChunkAt((3000+k*64)>>4,3000>>4).setForceLoaded(true);
   for(LivingEntity e:w.getLivingEntities())if(e.getLocation().getX()>=3000 && e.getLocation().getX()<3400 && Math.abs(e.getLocation().getZ()-3000)<10 && !(e instanceof Player))e.remove();
   for(String mid:mids){int x=3000+i++*64;w.getChunkAt(x>>4,3000>>4).setForceLoaded(true);w.getBlockAt(x,-61,3000).setType(Material.STONE);
    Bukkit.dispatchCommand(Bukkit.getConsoleSender(),"mm mobs spawn astral_"+mid+" 1 "+w.getName()+","+x+",-60,3000");
   }
   Bukkit.getScheduler().runTaskTimer(this,this::sample,1,1);
  }else if(a[0].equals("result")){if(unloaded.size()!=6 || redraws()-redrawBefore<6)failures++;getLogger().info("ANCESTRAL REDRAW before="+redrawBefore+" after="+redraws()+" unloaded="+unloaded);getLogger().info("ANCESTRAL RESULT entities="+names.size()+" samples="+samples+" failures="+failures); for(UUID id:names.keySet()){Entity e=Bukkit.getEntity(id);if(e!=null)e.remove();}World w=Bukkit.getWorlds().getFirst();for(int k=0;k<6;k++)w.getChunkAt((3000+k*64)>>4,3000>>4).setForceLoaded(false);}
  return true;
 }
 void sample(){tick++; if(tick>420)return;
  if(tick==219)redrawRecreate=redraws();
  if(tick==240){getLogger().info("ANCESTRAL RECREATE before="+redrawRecreate+" after="+redraws());if(redraws()-redrawRecreate<6)failures++;}
  World world=Bukkit.getWorlds().getFirst();
  if(tick==321){for(int k=0;k<6;k++){int cx=(3000+k*64)>>4,cz=3000>>4;world.getChunkAt(cx,cz).setForceLoaded(false);boolean unloaded=world.unloadChunk(cx,cz,true);getLogger().info("ANCESTRAL UNLOAD x="+cx+" ok="+unloaded);}return;}
  if(tick>321 && tick<341)return;
  if(tick==341)for(int k=0;k<6;k++)world.getChunkAt((3000+k*64)>>4,3000>>4).setForceLoaded(true);
  World w=Bukkit.getWorlds().getFirst();
   for(LivingEntity e:w.getLivingEntities())if(e.getLocation().getX()>=3000 && e.getLocation().getX()<3400 && Math.abs(e.getLocation().getZ()-3000)<10 && !(e instanceof Player)){
    var mm=io.lumine.mythic.bukkit.MythicBukkit.inst().getMobManager().getActiveMob(e.getUniqueId());
    if(mm.isEmpty() || !Set.of("astral_momia_ancestral","astral_yeti_ancestral","astral_golem_forja_ancestral","astral_cangrejo_ancestral","astral_chaman_ancestral","astral_yeti").contains(mm.get().getType().getInternalName()))continue; if(names.containsKey(e.getUniqueId()))continue; names.put(e.getUniqueId(),mm.get().getType().getInternalName());e.setAI(false);e.setGravity(false);e.setInvulnerable(true);e.setPersistent(true);
   }

  for(var entry:names.entrySet()){
   Entity raw=Bukkit.getEntity(entry.getKey());if(!(raw instanceof LivingEntity e))continue;
   var r=BetterModel.registryOrNull(e.getUniqueId());if(r==null){if(tick<20 || (tick>=220 && tick<231) || (tick>=341 && tick<361))continue;getLogger().info("ANCESTRAL tick="+tick+" mob="+entry.getValue()+" missing_tracker");failures++;continue;}
   for(var t:r.trackers()){
    double attr=e.getAttribute(Attribute.SCALE).getValue(), scaler=t.scaler().scale(t);
    Double before=initial.putIfAbsent(e.getUniqueId(),scaler);
    Object old=trackers.put(e.getUniqueId(),t);
    if(before!=null && ((tick<220 || tick>230) && (tick<321 || tick>365)) && Math.abs(before-scaler)>0.0001)failures++;
    samples++;
    getLogger().info("ANCESTRAL tick="+tick+" mob="+entry.getValue()+" attr="+attr+" scaler="+scaler+" total="+scaler+" age="+e.getTicksLived()+" height="+e.getHeight()+" tracker="+System.identityHashCode(t)+" recreated="+(old!=null&&old!=t)+" pdc="+e.getPersistentDataContainer().getKeys());
   }
   if(tick==120 || tick==150){String base=entry.getValue().replace("_ancestral","");io.lumine.mythic.bukkit.MythicBukkit.inst().getAPIHelper().castSkill(e,"AST_FASE_"+base+"_"+(tick==120?2:3));}
   if(tick==200 && entry.getValue().endsWith("_ancestral"))for(String af:new String[]{"vamp","expl","blind","veloz","invoc","mald"})io.lumine.mythic.bukkit.MythicBukkit.inst().getAPIHelper().castSkill(e,"AST_AFIJO_"+entry.getValue()+"_"+af);
   if(tick==220){for(var t:new ArrayList<>(r.trackers()))t.close();String base=entry.getValue().replace("_ancestral","");io.lumine.mythic.bukkit.MythicBukkit.inst().getAPIHelper().castSkill(e,"AST_MODEL_"+base+(entry.getValue().endsWith("_ancestral")?"_ancestral_mundo":"_mundo"));}
   if(tick==300)redrawBefore=redraws();
   if(tick==180)e.teleport(e.getLocation().add(1,0,1));
  }
 }
}
