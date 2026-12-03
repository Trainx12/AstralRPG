package astraltest;

import java.util.*;
import org.bukkit.*;
import org.bukkit.entity.*;
import org.bukkit.event.*;
import org.bukkit.event.entity.CreatureSpawnEvent.SpawnReason;
import org.bukkit.persistence.PersistentDataType;
import io.lumine.mythic.bukkit.events.MythicMobSpawnEvent;

/** Recorre el listener REPLACE real: no fabrica MythicMobSpawnEvent. */
public final class MountReplaceProbe extends MountProbe {
    final NamespacedKey natural=new NamespacedKey("astral","mount_natural");
    final NamespacedKey excess=new NamespacedKey("astral","mount_excess_since");
    final NamespacedKey last=new NamespacedKey("astral","mount_last_near");
    final String[] species={"grillo","chocobo","escarabajo","lagarto","ave","pterodactilo"};
    final org.bukkit.block.Biome[] biomes={org.bukkit.block.Biome.PLAINS,org.bukkit.block.Biome.DESERT,
        org.bukkit.block.Biome.SAVANNA,org.bukkit.block.Biome.SWAMP,org.bukkit.block.Biome.FOREST,org.bukkit.block.Biome.JUNGLE};
    int events;
    @Override public void onEnable(){Bukkit.getPluginManager().registerEvents(this,this);}
    @EventHandler(priority=EventPriority.MONITOR)
    public void observed(MythicMobSpawnEvent e){
        if(!Arrays.stream(species).anyMatch(s->e.getMobType().getInternalName().equals("astral_"+s)))return;
        events++;
        getLogger().info("REPLACE id="+e.getMobType().getInternalName()+" reason="+e.getSpawnReason().getBukkitReason()+" singleton="+
            (e.getSpawnReason()==io.lumine.mythic.api.mobs.entities.SpawnReason.NATURAL)+
            " cancelled="+e.isCancelled()+" valid="+e.getEntity().isValid());
    }
    long count(World w,String id){return w.getEntities().stream().filter(e->e.isValid() && e.getScoreboardTags().contains(id)).count();}
    void cleanup(){try{
        var plugin=Bukkit.getPluginManager().getPlugin("AstralDecor");
        var f=plugin.getClass().getDeclaredField("mounts");f.setAccessible(true);Object mounts=f.get(plugin);
        var m=mounts.getClass().getDeclaredMethod("cleanupAbandoned",long.class);m.setAccessible(true);m.invoke(mounts,System.currentTimeMillis());
    }catch(Exception ex){throw new RuntimeException(ex);}}
    void age(Entity e){
        e.getPersistentDataContainer().set(natural,PersistentDataType.BYTE,(byte)1);
        e.getPersistentDataContainer().set(excess,PersistentDataType.LONG,System.currentTimeMillis()-301_000);
        e.getPersistentDataContainer().set(last,PersistentDataType.LONG,System.currentTimeMillis());
    }
    @Override public boolean onCommand(org.bukkit.command.CommandSender sender,org.bukkit.command.Command command,String label,String[] args){
        if(args[0].equals("result")){getLogger().info("MOUNT RESULT failures="+failures);return true;}
        try{
            World w=Bukkit.getWorld("world");w.setGameRule(GameRules.SPAWN_MOBS,false);
            player=fake(w);player.setGameMode(GameMode.CREATIVE);
            Location[] points=new Location[species.length];
            for(int s=0;s<species.length;s++){
                Location at=points[s]=new Location(w,s*512+8.5,100,8.5);w.getChunkAt(at).setForceLoaded(true);
                // Paper consulta biomas interpolados en 3D: cubrir tambien celdas
                // vecinas, no solo el bloque de nacimiento.
                for(int x=at.getBlockX()-8;x<=at.getBlockX()+8;x++)for(int z=0;z<=16;z++)
                    for(int y=80;y<=120;y+=4)w.setBiome(x,y,z,biomes[s]);
                for(int x=at.getBlockX()-3;x<=at.getBlockX()+3;x++)for(int z=5;z<12;z++){
                    w.getBlockAt(x,99,z).setType(Material.STONE);w.setBiome(x,100,z,biomes[s]);
                }
                check(w.getBiome(at)==biomes[s],"bioma de ensayo "+species[s]);
                for(int i=0;i<16;i++)later(i*2+1,()->w.spawn(at,Cow.class,SpawnReason.NATURAL));
            }
            later(40,()->{
                getLogger().info("REPLACE actual events="+events);
                check(events>=96,"REPLACE real ejecutado 96 veces");
                for(int s=0;s<species.length;s++){
                    String id="astral_"+species[s];Location at=points[s];
                    getLogger().info("REPLACE actual "+id+"="+count(w,id));
                    check(count(w,id)==6,"REPLACE real conserva seis "+id);
                    long before=count(w,id);
                    int beforeEvents=events;
                    w.spawn(at.clone().add(0,-10,0),Cow.class,SpawnReason.NATURAL);
                    check(events==beforeEvents,"YAML rechaza cueva antes del runtime "+id);
                    check(count(w,id)==before,"REPLACE no aparece bajo techo "+id);
                    // Bypass de YAML: la segunda barrera tambien exige superficie.
                    var mm=io.lumine.mythic.bukkit.MythicBukkit.inst();
                    Location cave=at.clone().add(160,-10,0);w.getChunkAt(cave).setForceLoaded(true);
                    w.getBlockAt(cave.getBlockX(),99,cave.getBlockZ()).setType(Material.STONE);
                    mm.getMobManager().spawnMob(id,io.lumine.mythic.bukkit.BukkitAdapter.adapt(cave),
                        new io.lumine.mythic.api.mobs.entities.SpawnReason(SpawnReason.NATURAL),1);
                    check(count(w,id)==before,"runtime bloquea natural subterranea "+id);
                    for(int j=0;j<4;j++){Entity e=spawn(id,at);e.setGravity(false);age(e);}
                    check(count(w,id)==10,"comandos siguen permitidos "+id);
                }
                cleanup();
                for(String s:species)check(count(w,"astral_"+s)==6,"limpieza reduce excedente antiguo "+s);
                Entity underground=spawn("astral_grillo",points[0].clone().add(160,-10,0));age(underground);
                cleanup();check(!underground.isValid(),"natural antigua en cueva retirada sin exceso local");
                List<Entity> protectedMounts=new ArrayList<>();
                String[] keys={"mount_owner","mount_follow","mount_name"};
                for(String key:keys){Entity e=spawn("astral_grillo",points[0]);age(e);
                    if(key.equals("mount_follow"))e.getPersistentDataContainer().set(new NamespacedKey("astral",key),PersistentDataType.BYTE,(byte)0);
                    else e.getPersistentDataContainer().set(new NamespacedKey("astral",key),PersistentDataType.STRING,"protegida");
                    protectedMounts.add(e);
                }
                for(String tag:List.of("astral.pet","astral.pet.grillo","astral.invocacion","astral.dueno")){
                    Entity e=spawn("astral_grillo",points[0]);age(e);e.addScoreboardTag(tag);protectedMounts.add(e);
                }
                Entity owned=spawn("astral_grillo",points[0]);age(owned);((Tameable)owned).setOwner(Bukkit.getOfflinePlayer(UUID.randomUUID()));protectedMounts.add(owned);
                Entity passenger=spawn("astral_grillo",points[0]);age(passenger);passenger.addPassenger(w.spawn(points[0],ArmorStand.class));protectedMounts.add(passenger);
                Entity mythic=spawn("astral_grillo",points[0]);age(mythic);io.lumine.mythic.bukkit.MythicBukkit.inst().getMobManager().getActiveMob(mythic.getUniqueId()).orElseThrow().setParent(io.lumine.mythic.bukkit.MythicBukkit.inst().getMobManager().getActiveMob(owned.getUniqueId()).orElseThrow());protectedMounts.add(mythic);
                Entity commandMount=spawn("astral_grillo",points[0]);protectedMounts.add(commandMount);
                cleanup();
                for(int i=0;i<protectedMounts.size();i++){
                    Entity e=protectedMounts.get(i);check(e.isValid(),"excedente protegido caso "+i);
                    // Origen COMMAND queda protegido por su motivo, no por identidad.
                    if(i<protectedMounts.size()-1){
                        var mob=io.lumine.mythic.bukkit.MythicBukkit.inst().getMobManager().getActiveMob(e.getUniqueId()).orElseThrow();
                        var event=new MythicMobSpawnEvent(mob,1,new io.lumine.mythic.api.mobs.entities.SpawnReason(SpawnReason.NATURAL));
                        Bukkit.getPluginManager().callEvent(event);
                        check(!event.isCancelled(),"nacimiento con proteccion no cancelado caso "+i);
                    }
                }
                // La primera pasada solo inicia el plazo del exceso recien descubierto.
                Entity fresh=spawn("astral_grillo",points[0]);fresh.getPersistentDataContainer().set(natural,PersistentDataType.BYTE,(byte)1);
                cleanup();check(fresh.isValid() && fresh.getPersistentDataContainer().has(excess),"exceso nuevo recibe cinco minutos completos");
                getLogger().info("MOUNT REPLACE DONE");
            });
        }catch(Exception ex){failures++;getLogger().log(java.util.logging.Level.SEVERE,"MOUNT FAIL",ex);}
        return true;
    }
}
