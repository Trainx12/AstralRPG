package astral;
import java.util.*;
import org.bukkit.*;
import org.bukkit.command.CommandSender;
import org.bukkit.configuration.file.YamlConfiguration;
import org.bukkit.entity.Player;
import org.bukkit.event.*;
import org.bukkit.event.world.WorldLoadEvent;

/** Migration only: recover old wall journals; dungeon secrets are retired. */
final class AstralMazSecrets implements Listener {
 final AstralMazmods host;
 AstralMazSecrets(AstralMazmods h){host=h;for(World w:Bukkit.getWorlds())restoreWorld(w.getName());Bukkit.getPluginManager().registerEvents(this,h);}
 void restoreWorld(String name){
  World world=Bukkit.getWorld(name);if(world==null)return;
  var saved=host.state.getConfigurationSection("walls."+name);if(saved==null)return;
  for(String key:saved.getKeys(false)){
   String[] xyz=key.split(",");var b=world.getBlockAt(Integer.parseInt(xyz[0]),Integer.parseInt(xyz[1]),Integer.parseInt(xyz[2]));
   if(b.getType().isAir())b.setBlockData(Bukkit.createBlockData(saved.getString(key)),false);
  }
  host.state.set("walls."+name,null);host.save();
 }
 @EventHandler public void loaded(WorldLoadEvent e){restoreWorld(e.getWorld().getName());}
 void reset(AstralMazmods.Run r){restoreWorld(r.world);}
 void restore(AstralMazmods.Run r){host.displays.clearWorld(r.world);restoreWorld(r.world);}
 void tick(AstralMazmods.Run r){}
 List<Map.Entry<String,Location>> nearbySecrets(Player p,double range){return List.of();}
 boolean command(CommandSender sender,String command,String[] args){sender.sendMessage("Los secretos y acertijos de mazmorras fueron retirados.");return true;}
}
