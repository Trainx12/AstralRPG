package astraltest;

import java.util.*;
import org.bukkit.*;
import org.bukkit.entity.*;
import org.bukkit.persistence.PersistentDataType;

/** Plazos reales en PDC y descarga real; no espera cinco minutos para simular edad. */
public final class MountCleanupProbe extends MountProbe {
    final NamespacedKey last=new NamespacedKey("astral","mount_last_near");
    final NamespacedKey natural=new NamespacedKey("astral","mount_natural");
    Object mounts;
    void cleanup() throws Exception {
        var plugin=Bukkit.getPluginManager().getPlugin("AstralDecor");
        var field=plugin.getClass().getDeclaredField("mounts");field.setAccessible(true);mounts=field.get(plugin);
        var method=mounts.getClass().getDeclaredMethod("cleanupAbandoned",long.class);method.setAccessible(true);
        method.invoke(mounts,System.currentTimeMillis());
    }
    Entity candidate(String id,Location at) {
        Entity e=spawn(id,at);
        e.setGravity(false);e.getPersistentDataContainer().set(natural,PersistentDataType.BYTE,(byte)1);
        e.getPersistentDataContainer().set(last,PersistentDataType.LONG,System.currentTimeMillis()-301_000);
        return e;
    }
    @Override public boolean onCommand(org.bukkit.command.CommandSender sender,org.bukkit.command.Command command,String label,String[] args) {
        try {
            if(args[0].equals("result")) {getLogger().info("MOUNT RESULT failures="+failures);return true;}
            World w=Bukkit.getWorld("world");
            player=fake(w);player.setGameMode(GameMode.CREATIVE);
            Location far=new Location(w,512,100,512);w.getChunkAt(far).setForceLoaded(true);
            Entity owned=candidate("astral_grillo",far);
            ((Tameable)owned).setOwner(Bukkit.getOfflinePlayer(UUID.randomUUID()));
            Entity pdc=candidate("astral_chocobo",far);
            pdc.getPersistentDataContainer().set(new NamespacedKey("astral","mount_owner"),PersistentDataType.STRING,UUID.randomUUID().toString());
            Entity passenger=candidate("astral_lagarto",far);
            Entity rider=w.spawn(far,ArmorStand.class);passenger.addPassenger(rider);
            Entity tagged=candidate("astral_escarabajo",far);tagged.addScoreboardTag("astral.dueno");
            Entity pet=candidate("astral_grillo",far);pet.addScoreboardTag("astral.pet");
            Entity mythicOwned=candidate("astral_chocobo",far);
            io.lumine.mythic.bukkit.MythicBukkit.inst().getMobManager().getActiveMob(mythicOwned.getUniqueId()).orElseThrow().setOwnerUUID(UUID.randomUUID());
            Entity commandMount=spawn("astral_grillo",far);commandMount.setGravity(false);
            Entity expired=candidate("astral_escarabajo",far);
            Entity near=candidate("astral_grillo",player.getLocation());
            Entity fresh=candidate("astral_grillo",far);fresh.getPersistentDataContainer().remove(last);
            later(10,()->{try {
                cleanup();
                check(!expired.isValid(),"natural vencida retirada");
                check(owned.isValid(),"dueno nativo desconectado protegido");
                check(pdc.isValid(),"dueno Astral desconectado protegido");
                check(tagged.isValid(),"marca astral.dueno protegida");
                check(pet.isValid(),"mascota protegida");
                check(mythicOwned.isValid(),"propietario Mythic desconectado protegido");
                check(passenger.isValid(),"montura con pasajero protegida");
                check(commandMount.isValid(),"invocacion no natural protegida");
                check(near.isValid() && System.currentTimeMillis()-near.getPersistentDataContainer().get(last,PersistentDataType.LONG)<2000,"jugador cercano renueva plazo persistido");
                check(fresh.isValid() && fresh.getPersistentDataContainer().has(last),"legacy recibe plazo completo");
                owned.remove();pdc.remove();tagged.remove();pet.remove();mythicOwned.remove();passenger.remove();rider.remove();commandMount.remove();near.remove();fresh.remove();
                // El septimo nacimiento NATURAL se cancela; el huevo/comando permanece permitido.
                List<Entity> six=new ArrayList<>();
                for(int i=0;i<6;i++) {Entity e=candidate("astral_chocobo",far);e.getPersistentDataContainer().remove(last);six.add(e);}
                Entity seventh=spawn("astral_chocobo",far);
                var mob=io.lumine.mythic.bukkit.MythicBukkit.inst().getMobManager().getActiveMob(seventh.getUniqueId()).orElseThrow();
                var reason=new io.lumine.mythic.api.mobs.entities.SpawnReason(org.bukkit.event.entity.CreatureSpawnEvent.SpawnReason.NATURAL);
                var event=new io.lumine.mythic.bukkit.events.MythicMobSpawnEvent(mob,1,reason);
                Bukkit.getPluginManager().callEvent(event);
                check(event.isCancelled(),"tope seis naturales de una especie en 128 bloques");
                var custom=new io.lumine.mythic.bukkit.events.MythicMobSpawnEvent(mob,1);
                Bukkit.getPluginManager().callEvent(custom);check(!custom.isCancelled(),"tope no cancela huevos/comandos");
                six.forEach(Entity::remove);seventh.remove();
                // Descarga fisica con NBT guardado, no solo un evento artificial.
                Location at=new Location(w,808,100,808);w.getChunkAt(at);
                Entity persisted=candidate("astral_lagarto",at);UUID uuid=persisted.getUniqueId();
                later(10,()->{
                    w.save();w.unloadChunk(50,50,true);
                    later(40,()->{
                        check(!w.isChunkLoaded(50,50),"chunk realmente descargado");
                        player.teleport(at); // Regreso de un jugador: no debe reiniciar el plazo vencido.
                        w.getChunkAt(50,50).setForceLoaded(true);
                        later(30,()->{
                            check(Bukkit.getEntity(uuid)==null,"plazo PDC sobrevive descarga y retira al cargar");
                            w.getChunkAt(50,50).setForceLoaded(false);
                            getLogger().info("MOUNT CLEANUP DONE");
                        });
                    });
                });
            }catch(Exception ex){throw new RuntimeException(ex);}});
        }catch(Exception ex){failures++;getLogger().log(java.util.logging.Level.SEVERE,"MOUNT FAIL",ex);}
        return true;
    }
}
