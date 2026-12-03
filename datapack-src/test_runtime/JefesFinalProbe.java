package astraltest;

import org.bukkit.*;
import org.bukkit.attribute.Attribute;
import org.bukkit.command.*;
import org.bukkit.entity.LivingEntity;
import org.bukkit.plugin.java.JavaPlugin;
import io.lumine.mythic.bukkit.MythicBukkit;
import kr.toxicity.model.api.BetterModel;

/** Solo ensayo local: verifica el nacimiento y seis segundos despues. */
public final class JefesFinalProbe extends JavaPlugin {
    int tested, failures;
    int adjusted() throws Exception {
        var plugin = Bukkit.getPluginManager().getPlugin("AstralTamanos");
        var field = plugin.getClass().getDeclaredField("ajustados");
        field.setAccessible(true);
        return field.getInt(plugin);
    }
    void check(boolean ok, String detail) {
        if (!ok) failures++;
        getLogger().info("JEFES " + (ok ? "PASS " : "FAIL ") + detail);
    }
    @Override public boolean onCommand(CommandSender sender, Command cmd, String label, String[] args) {
        if (args[0].equals("result")) {
            getLogger().info("JEFES RESULT tested="+tested+" failures="+failures);
            return true;
        }
        String mid=args[0]; double expected=Double.parseDouble(args[1]);
        try {
            int before=adjusted();
            var world=Bukkit.getWorlds().getFirst();
            var at=new Location(world,1000+tested*40,100,1000);
            world.getChunkAt(at).setForceLoaded(true);
            world.getBlockAt(at.clone().subtract(0,1,0)).setType(Material.STONE);
            var e=(LivingEntity)MythicBukkit.inst().getAPIHelper().spawnMythicMob(mid,at);
            e.setAI(false); e.setGravity(false); e.setInvulnerable(true); tested++;
            Bukkit.getScheduler().runTaskLater(this,()->{
                double initial=e.getAttribute(Attribute.SCALE).getValue();
                check(Math.abs(initial-expected)<.00001,mid+" initial="+initial+" expected="+expected);
                Bukkit.getScheduler().runTaskLater(this,()->{
                    try {
                        double after=e.getAttribute(Attribute.SCALE).getValue();
                        check(e.isValid() && Math.abs(initial-after)<.000001,mid+" stable after 6s="+after);
                        check(before==adjusted(),mid+" ajustados="+before+" -> "+adjusted());
                        var registry=BetterModel.registryOrNull(e.getUniqueId());
                        check(registry!=null && registry.displays().count()>0,mid+" displays loaded");
                        Bukkit.dispatchCommand(Bukkit.getConsoleSender(),"tamanos");
                    } catch(Exception ex) { check(false,mid+" "+ex); }
                    finally { e.remove(); }
                },120);
            },2);
        } catch(Exception ex) { check(false,mid+" spawn "+ex); }
        return true;
    }
}
