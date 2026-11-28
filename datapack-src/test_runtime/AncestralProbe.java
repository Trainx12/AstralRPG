package astraltest;

import astral.AstralProgression;
import org.bukkit.*;
import org.bukkit.entity.Zombie;
import org.bukkit.persistence.PersistentDataType;
import org.bukkit.plugin.java.JavaPlugin;

/** Solo servidor local: prueba reward real, configuracion vieja y jefes normales. */
public final class AncestralProbe extends JavaPlugin {
    private int checks, failures;
    private void check(double actual, double expected, String label) {
        checks++;
        if (Math.abs(actual-expected)>0.001) {
            failures++;
            getLogger().severe(label+" actual="+actual+" expected="+expected);
        }
    }
    @Override public void onEnable() {
        Bukkit.getScheduler().runTaskLater(this, () -> {
            try {
                var runtime=(AstralProgression)Bukkit.getPluginManager().getPlugin("AstralProgression");
                var cfg=runtime.getConfig();
                var mob=Bukkit.getWorlds().getFirst().spawn(Bukkit.getWorlds().getFirst().getSpawnLocation(),Zombie.class);
                mob.setAI(false);
                var key=new NamespacedKey(runtime,"mythic");
                double[] xp={0,84.5,110,148,170,193,217,241,265,289,313};
                for (int tier=1;tier<=10;tier++) {
                    mob.getScoreboardTags().forEach(mob::removeScoreboardTag);
                    mob.addScoreboardTag("astral.mt"+tier);
                    mob.getPersistentDataContainer().remove(key);
                    check(runtime.reward(mob),xp[tier],"normal T"+tier);
                    mob.addScoreboardTag("astral.elite1");
                    check(runtime.reward(mob),xp[tier]*1.5,"elite T"+tier);
                    mob.removeScoreboardTag("astral.elite1");
                    for (String id:new String[]{"momia","yeti","golem_forja","cangrejo","chaman"}) {
                        mob.getPersistentDataContainer().set(key,PersistentDataType.STRING,"astral_"+id);
                        check(runtime.reward(mob),xp[tier]*8,"jefe normal "+id+" T"+tier);
                        mob.getPersistentDataContainer().set(key,PersistentDataType.STRING,"astral_"+id+"_ancestral");
                        check(runtime.reward(mob),xp[tier]*10000/110,"ancestral "+id+" T"+tier);
                    }
                }
                mob.removeScoreboardTag("astral.mt10");
                mob.addScoreboardTag("astral.mt2");
                cfg.set("ancestral-xp-t2",null);
                check(runtime.reward(mob),10000,"config viejo sin clave nueva");
                cfg.set("ancestral-xp-t2",20000);
                check(runtime.reward(mob),20000,"config editable");
                mob.remove();
            } catch (Throwable e) {
                failures++;
                getLogger().severe(e.toString());
            }
            getLogger().info("ANCESTRAL RESULT checks="+checks+" failures="+failures);
            Bukkit.shutdown();
        },40);
    }
}
