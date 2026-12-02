import java.util.*;
import org.bukkit.*;
import org.bukkit.command.*;
import org.bukkit.entity.*;
import org.bukkit.generator.ChunkGenerator;
import org.bukkit.inventory.ItemStack;
import org.bukkit.plugin.java.JavaPlugin;
import org.bukkit.potion.*;
import org.bukkit.scoreboard.*;

/** Solo se compila/instala dentro del ensayo local. Nunca subir este plugin al servidor. */
public final class LagProbe extends JavaPlugin {
    @Override public void onEnable() {
        try {
            var constructor=Class.forName("astral.AstralEntityWorlds").getDeclaredConstructor(JavaPlugin.class);
            constructor.setAccessible(true);constructor.newInstance(this);
        } catch(Exception ex) {throw new RuntimeException(ex);}
    }
    private final List<World> extra = new ArrayList<>();
    private World nether, far;
    private Item item;
    private Blaze blaze, portable;
    private void cmd(String s) { Bukkit.dispatchCommand(Bukkit.getConsoleSender(), s); }
    private void check(boolean ok, String name) { getLogger().info("LAGPROBE " + (ok ? "PASS " : "FAIL ") + name); }
    private void function(String name) {
        var server=((org.bukkit.craftbukkit.CraftServer)Bukkit.getServer()).getServer();
        server.getCommands().performPrefixedCommand(server.createCommandSourceStack().withSuppressedOutput(),"function "+name);
    }
    private int score(Entity e, String objective) {
        return Bukkit.getScoreboardManager().getMainScoreboard().getObjective(objective).getScore(e.getUniqueId().toString()).getScore();
    }
    @Override public boolean onCommand(CommandSender sender, Command c, String label, String[] args) {
        // Fuera del contexto del comando de consola: las mcfunction terminan antes de
        // leer resultados y medir. Dentro de ese contexto Minecraft las deja en cola.
        Bukkit.getScheduler().runTask(this, this::runProbe);
        return true;
    }
    private void runProbe() {
        try {
            for (int i=0;i<69;i++) {
                World w = new WorldCreator("lag_extra_"+i).generator(new Empty()).createWorld();
                extra.add(w);
                w.setChunkForceLoaded(0,0,true);
                w.setChunkForceLoaded(1,0,true);
                for (int j=0;j<(i<8?30:0);j++) {
                    ArmorStand a = w.spawn(new Location(w,j,80,0), ArmorStand.class);
                    a.setGravity(false);
                }
            }
            nether = Bukkit.getWorlds().stream().filter(w->w.getEnvironment()==World.Environment.NETHER).findFirst().orElseThrow();
            nether.setChunkForceLoaded(0,0,true);
            far = extra.get(0);
            item = far.dropItem(new Location(far,0,80,0),new ItemStack(Material.STICK));
            blaze = nether.spawn(new Location(nether,0,90,0),Blaze.class);
            blaze.setAI(false);blaze.addScoreboardTag("in.checked");
            portable = far.spawn(new Location(far,5,80,0),Blaze.class);
            portable.setAI(false);portable.addScoreboardTag("in.checked");
            Bukkit.getScheduler().runTaskLater(this,this::verify,5);
        } catch(Throwable e) { getLogger().severe("LAGPROBE FAIL "+e);getLogger().info("LAGPROBE DONE"); }
    }
    private void verify() {
        try {
            item.removeScoreboardTag("kohara.ticked");
            function("kohara:main");
            check(item.getScoreboardTags().contains("kohara.ticked"), "item portatil en mundo extra sin jugadores");
            check(Bukkit.getScoreboardManager().getMainScoreboard().getObjective("astral.tmp").getScore("#lag.ready").getScore()==1,"indice fresco utilizado");
            item.removeScoreboardTag("kohara.ticked");cmd("scoreboard players set #lag.epoch astral.tmp -100");
            function("kohara:main");check(item.getScoreboardTags().contains("kohara.ticked"),"respaldo sin indice fresco");
            cmd("scoreboard players set #lag.epoch astral.tmp "+(Bukkit.getWorlds().getFirst().getGameTime()%2147483647L));
            blaze.removeScoreboardTag("in.checked");
            cmd("scoreboard players set $toggle in.constants 0");
            function("incendium:clocks/main");
            check(blaze.getScoreboardTags().contains("in.checked") && score(blaze,"in.eid")>0,"inicializacion Incendium en Nether");
            item.removeScoreboardTag("in.checked");cmd("scoreboard players set $toggle in.constants 1");
            function("incendium:clocks/main");
            check(!item.getScoreboardTags().contains("in.checked"),"descubrimiento Incendium alterna ticks");
            function("incendium:clocks/main");
            check(item.getScoreboardTags().contains("in.checked"),"item Incendium se inicializa al tick siguiente fuera del Nether");
            cmd("scoreboard players set "+blaze.getUniqueId()+" in.frozen 10");
            function("incendium:clocks/main");
            check(score(blaze,"in.frozen")==9,"Incendium frozen Nether una vez por tick");
            cmd("scoreboard players set "+portable.getUniqueId()+" in.frozen 10");
            function("incendium:clocks/main");
            check(score(portable,"in.frozen")==9,"Incendium frozen fuera del Nether");
            cmd("scoreboard players set "+portable.getUniqueId()+" stellarity.item.dragonblade.until_punch_reset 2");
            function("stellarity:item/main");
            check(score(portable,"stellarity.item.dragonblade.until_punch_reset")==1,"Dragonblade temporizador en mundo extra");
            cmd("item replace entity "+portable.getUniqueId()+" weapon.offhand with minecraft:shield[minecraft:custom_data={incendium:{item:\"radiation_shield\"}}]");
            cmd("scoreboard players set "+portable.getUniqueId()+" in.cd_shield 2");
            portable.addPotionEffect(new PotionEffect(PotionEffectType.POISON,200,0));
            function("incendium:clocks/main");
            check(!portable.hasPotionEffect(PotionEffectType.POISON),"escudo Incendium en mob fuera del Nether");
            EnderDragon dragon=far.spawn(new Location(far,20,120,20),EnderDragon.class);
            dragon.addScoreboardTag("stellarity.ender_dragon");dragon.setAI(false);
            function("stellarity:entity/main");
            check(score(dragon,"stellarity.dragon.health")==200,"dragon Stellarity actualiza vida en mundo extra");
            dragon.remove();
            EnderCrystal crystal=far.spawn(new Location(far,24,120,20),EnderCrystal.class);
            crystal.addScoreboardTag("stellarity.end_city.crystal");crystal.addScoreboardTag("stellarity.end_city.crystal_attacked");
            function("stellarity:main");
            check(score(crystal,"stellarity.misc")==1,"cristal de End City inicia animacion original");
            crystal.remove();
            cmd("scoreboard players set "+portable.getUniqueId()+" astral.rem 2");
            cmd("scoreboard players set "+portable.getUniqueId()+" astral.remd 10");
            cmd("scoreboard players set "+portable.getUniqueId()+" astral.bleed 1");
            function("astral:loop/t20");
            check(score(portable,"astral.rem")==1,"remate pendiente avanza sin atacante cerca");
            check(!Bukkit.getScoreboardManager().getMainScoreboard().getObjective("astral.bleed").getScore(portable.getUniqueId().toString()).isScoreSet(),"sangrado antiguo se limpia sin jugadores");
            function("astral:loop/t20");
            check(score(portable,"astral.rem")==0,"remate termina sin atacante cerca");
            check(portable.getScoreboardTags().contains("astral.seen"),"descubrimiento propio mantiene alcance sin jugadores");
            // El publico mantiene tier aun sin jugadores; el privado no marca los jefes lejanos.
            portable.addScoreboardTag("in.hovering_inferno");
            cmd("scoreboard players set #pub astral.jext -1");
            function("astral:jext/loop");
            check(!portable.getScoreboardTags().contains("astral.jx"),"jext apagado");
            cmd("scoreboard players set #pub astral.jext 0");
            function("astral:jext/loop");
            check(!portable.getScoreboardTags().contains("astral.jx"),"jext privado sin dueno");
            cmd("scoreboard players set #pub astral.jext 1");
            function("astral:jext/loop");
            check(portable.getScoreboardTags().contains("astral.jx") && score(portable,"astral.mt")==1,"jext publico T1 sin jugadores mundo extra");
            portable.remove(); blaze.remove(); item.remove();
            // Pares intercalados y salida suprimida: evitar que logging/JIT por bloques
            // domine la comparacion de funciones de aproximadamente un milisegundo.
            for (String ns:List.of("incendium","stellarity","kohara","own")) {
                String after=ns.equals("incendium")?"incendium:clocks/main":ns.equals("own")?"astral:loop/t20":ns+":main";
                String before="lagprobe:before_"+ns;
                for(int i=0;i<100;i++){function(before);function(after);}
                double[] old=new double[500], patched=new double[500];
                for(int i=0;i<500;i++) {
                    if(i%2==0){old[i]=measure(before);patched[i]=measure(after);}
                    else{patched[i]=measure(after);old[i]=measure(before);}
                }
                Arrays.sort(old);Arrays.sort(patched);
                getLogger().info(String.format(Locale.ROOT,"LAGPROBE BENCH %s worlds=%d before_ms=%.4f after_ms=%.4f samples=500",ns,Bukkit.getWorlds().size(),old[250],patched[250]));
            }
        } catch(Throwable e) { getLogger().severe("LAGPROBE FAIL "+e);e.printStackTrace(); }
        finally { getLogger().info("LAGPROBE DONE"); }
    }
    private double measure(String f) {long start=System.nanoTime();function(f);return (System.nanoTime()-start)/1000000.0;}
    public static final class Empty extends ChunkGenerator {
        @Override public Location getFixedSpawnLocation(World world, Random random) {return new Location(world,0,80,0);}
        @Override public ChunkData generateChunkData(World world, Random random, int x, int z, BiomeGrid biome) {return createChunkData(world);}
    }
}
