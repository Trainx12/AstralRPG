package astral;

import java.util.*;
import org.bukkit.*;
import org.bukkit.entity.*;
import org.bukkit.event.*;
import org.bukkit.event.player.*;
import org.bukkit.inventory.ItemStack;
import org.bukkit.plugin.java.JavaPlugin;
import org.bukkit.util.Transformation;
import org.joml.*;

/** Displays individuales y efímeros. Nunca modifica los bloques compartidos. */
final class AstralPuzzleDisplay implements Listener {
    final JavaPlugin host;final Map<UUID,Map<String,ItemDisplay>> views=new HashMap<>();
    AstralPuzzleDisplay(JavaPlugin p){host=p;Bukkit.getPluginManager().registerEvents(this,p);
        Bukkit.getScheduler().runTaskTimer(p,()->{for(UUID u:new ArrayList<>(views.keySet())){Player player=Bukkit.getPlayer(u);
            if(player==null||!player.isOnline()){clear(u);continue;}
            views.get(u).values().removeIf(d->{boolean remove=!d.isValid()||d.getWorld()!=player.getWorld()||d.getLocation().distanceSquared(player.getLocation())>48*48;if(remove)d.remove();return remove;});}},100,100);
    }
    ItemDisplay show(Player p,Location at,String model,float angle,float y,float scale){
        String key=at.getWorld().getUID()+":"+at.getBlockX()+":"+at.getBlockY()+":"+at.getBlockZ();
        var rows=views.computeIfAbsent(p.getUniqueId(),u->new HashMap<>());ItemDisplay d=rows.get(key);
        if(d==null||!d.isValid()){d=at.getWorld().spawn(at.clone().add(.5,.6,.5),ItemDisplay.class,e->{e.setVisibleByDefault(false);e.setPersistent(false);e.setInterpolationDuration(10);e.setViewRange(24);e.addScoreboardTag("astral.sincombate");});rows.put(key,d);p.showEntity(host,d);}
        ItemStack i=new ItemStack(Material.PAPER);var m=i.getItemMeta();m.setItemModel(NamespacedKey.fromString("astral:items_expansion/"+model));i.setItemMeta(m);d.setItemStack(i);
        d.setInterpolationDelay(0);d.setTransformation(new Transformation(new Vector3f(0,y,0),new Quaternionf().rotateY(angle),new Vector3f(scale),new Quaternionf()));return d;
    }
    void bell(Player p,Location at){ItemDisplay d=show(p,at,"acertijo_campana",0,0,1);for(int n=0;n<4;n++){final int index=n;
        Bukkit.getScheduler().runTaskLater(host,()->{if(!d.isValid())return;d.setInterpolationDuration(6);d.setInterpolationDelay(0);d.setTransformation(new Transformation(new Vector3f(),new Quaternionf().rotateZ(new float[]{.61f,-.49f,.28f,0}[index]),new Vector3f(1),new Quaternionf()));},n*6L);}}
    void clear(UUID u){var rows=views.remove(u);if(rows!=null)rows.values().forEach(Entity::remove);}
    void clearWorld(String world){for(var rows:views.values())rows.values().removeIf(d->{if(d.getWorld().getName().equals(world)){d.remove();return true;}return false;});}
    void close(){for(UUID u:new ArrayList<>(views.keySet()))clear(u);}
    @EventHandler public void quit(PlayerQuitEvent e){clear(e.getPlayer().getUniqueId());}
    @EventHandler public void world(PlayerChangedWorldEvent e){clear(e.getPlayer().getUniqueId());}
}
