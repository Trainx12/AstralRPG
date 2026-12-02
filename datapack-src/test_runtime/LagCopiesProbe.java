package astraltest;

import java.util.*;
import org.bukkit.*;
import org.bukkit.entity.*;
import org.bukkit.persistence.PersistentDataType;

/** Ensayo local: reloj inyectado a la limpieza real, Skript y controladores reales. */
public final class LagCopiesProbe extends MountProbe {
    final String sanctuary="world_minecraft_santuario_azeroth";
    Player second;
    void cleanup(long now) throws Exception {
        var plugin=Bukkit.getPluginManager().getPlugin("AstralDecor");
        var field=plugin.getClass().getDeclaredField("mounts");field.setAccessible(true);
        Object mounts=field.get(plugin);
        var method=mounts.getClass().getDeclaredMethod("cleanupAbandoned",long.class);method.setAccessible(true);
        method.invoke(mounts,now);
    }
    void natural(Entity e) {
        var mob=io.lumine.mythic.bukkit.MythicBukkit.inst().getMobManager().getActiveMob(e.getUniqueId()).orElseThrow();
        var reason=new io.lumine.mythic.api.mobs.entities.SpawnReason(org.bukkit.event.entity.CreatureSpawnEvent.SpawnReason.NATURAL);
        Bukkit.getPluginManager().callEvent(new io.lumine.mythic.bukkit.events.MythicMobSpawnEvent(mob,1,reason));
        check(e.getPersistentDataContainer().get(new NamespacedKey("astral","mount_natural"),PersistentDataType.BYTE)==1,"evento NATURAL registra candidato");
    }
    int tickets(World w) {return w.getForceLoadedChunks().size();}
    Entity controller(World w) {return w.getEntities().stream().filter(e->e.getScoreboardTags().contains("santuario.control")).findFirst().orElse(null);}
    @Override public boolean onCommand(org.bukkit.command.CommandSender sender,org.bukkit.command.Command command,String label,String[] args) {
        try {
            if(command.getName().equals("spawn")) {
                Player p=Bukkit.getPlayerExact(args[0]);if(p!=null)p.teleport(new Location(Bukkit.getWorld("world"),0,100,0));return true;
            }
            World w=Bukkit.getWorld("world"), s=Bukkit.getWorld(sanctuary);
            switch(args[0]) {
            case "mounts" -> {
                player=fake(w);player.setOp(true);player.setGravity(false);player.setGameMode(GameMode.CREATIVE);
                second=fake(w);second.setOp(true);second.setGravity(false);second.setGameMode(GameMode.CREATIVE);
                Location at=new Location(w,512,100,512);w.getChunkAt(at).setForceLoaded(true);
                var legacy=spawn("astral_lagarto",at);legacy.getPersistentDataContainer().remove(new NamespacedKey("astral","mount_natural"));
                var owned=spawn("astral_lagarto",at);natural(owned);
                ((Tameable)owned).setOwner(Bukkit.getOfflinePlayer(UUID.randomUUID()));
                var pdc=spawn("astral_ave",at);natural(pdc);
                pdc.getPersistentDataContainer().set(new NamespacedKey("astral","mount_owner"),PersistentDataType.STRING,UUID.randomUUID().toString());
                var passenger=spawn("astral_grillo",at);natural(passenger);
                var rider=w.spawn(at,ArmorStand.class);passenger.addPassenger(rider);
                var summoned=spawn("astral_lagarto",at); // COMMAND/OTHER: no es natural
                List<Entity> wild=new ArrayList<>();
                for(String id:List.of("astral_grillo","astral_chocobo","astral_escarabajo","astral_ave","astral_pterodactilo")) {Entity e=spawn(id,at);natural(e);wild.add(e);}
                later(10,()->{try {
                    cleanup(1_000_000);cleanup(1_299_999);
                    check(legacy.isValid(),"legacy vive antes de cinco minutos");
                    cleanup(1_300_001);
                    check(!legacy.isValid(),"lagarto antiguo sin propietario retirado");
                    check(wild.stream().noneMatch(Entity::isValid),"las otras cinco especies naturales se retiran");
                    check(owned.isValid(),"dueno nativo desconectado protegido");
                    check(pdc.isValid(),"dueno PDC desconectado protegido");
                    check(passenger.isValid(),"pasajero protegido");check(summoned.isValid(),"invocacion/comando excluido");
                    Entity near=spawn("astral_lagarto",player.getLocation());natural(near);
                    cleanup(2_000_000);cleanup(2_600_000);check(near.isValid(),"jugador creativo cercano protege");
                    near.teleport(at);cleanup(2_600_001);cleanup(2_899_999);check(near.isValid(),"proximidad reinicia los cinco minutos");
                    cleanup(2_900_002);check(!near.isValid(),"nuevo periodo completo retira la montura");
                    owned.remove();pdc.remove();passenger.remove();rider.remove();summoned.remove();
                    getLogger().info("LAG STEP mounts DONE");
                }catch(Exception ex){throw new RuntimeException(ex);}});
            }
            case "empty" -> {
                player.setGameMode(GameMode.SURVIVAL);second.setGameMode(GameMode.SURVIVAL);
                check(s!=null,"dimension real del Santuario cargada");
                check(tickets(s)==0,"Santuario vacio sin chunks forzados");
                for(int i=2;i<=6;i++)check(tickets(Bukkit.getWorld(sanctuary+"_"+i))==0,"copia "+i+" vacia sin tickets");
                cmd("mazentrar "+player.getName()+" santuario");
                cmd("mazentrar "+second.getName()+" santuario");
            }
            case "active" -> {
                check(player.getWorld()==s,"primera entrada teletransporta");
                check(second.getWorld()==Bukkit.getWorld(sanctuary+"_2"),"reserva evita dos grupos en la misma copia");
                check(tickets(s)==25,"25 chunks durante el uso");
                check(s.getEntities().stream().anyMatch(e->e.getScoreboardTags().contains("santuario.on")),"controlador inicia pelea normal");
                player.teleport(new Location(w,0,100,0));second.teleport(new Location(w,0,100,0));
            }
            case "released" -> {
                check(tickets(s)==0,"salir libera tickets");
                check(s.getEntities().stream().noneMatch(e->e.getScoreboardTags().contains("santuario.on")),"controlador reseteado antes de liberar");
                cmd("mazentrar "+player.getName()+" santuario");
            }
            case "again" -> {
                check(player.getWorld()==s && tickets(s)==25,"segunda entrada vuelve a cargar");
                check(s.getEntities().stream().anyMatch(e->e.getScoreboardTags().contains("santuario.on")),"segunda pelea inicia");
                cmd("mazfin "+sanctuary);
            }
            case "finished" -> {check(player.getWorld()==w,"vencimiento tras jefe devuelve al spawn");check(tickets(s)==0,"vencimiento libera tickets");}
            case "result" -> getLogger().info("LAG RESULT failures="+failures);
            }
        } catch(Throwable ex) {failures++;getLogger().log(java.util.logging.Level.SEVERE,"LAG FAIL",ex);}
        return true;
    }
}
