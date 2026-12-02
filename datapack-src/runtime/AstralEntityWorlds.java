package astral;

import java.util.*;
import org.bukkit.*;
import org.bukkit.entity.Entity;
import org.bukkit.entity.EntityType;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import org.bukkit.event.*;
import org.bukkit.plugin.java.JavaPlugin;
import com.destroystokyo.paper.event.entity.EntityAddToWorldEvent;
import com.destroystokyo.paper.event.entity.EntityRemoveFromWorldEvent;

/** Indice por eventos: incluye mundos sin jugadores y nunca carga chunks. */
final class AstralEntityWorlds implements Listener {
    private final Map<UUID,World> entities=new HashMap<>();
    private final Map<World,EnumMap<EntityType,Integer>> counts=new LinkedHashMap<>();
    private final Map<String,Set<EntityType>> groups=new LinkedHashMap<>();
    private final Map<String,String> published=new HashMap<>();
    private boolean initializing=true;
    private final JavaPlugin plugin;
    AstralEntityWorlds(JavaPlugin plugin) {
        this.plugin=plugin;
        Bukkit.getPluginManager().registerEvents(this,plugin);
        command("data remove storage astral:lag worlds");
        try(var input=plugin.getResource("astral-lag-groups.txt")) {
            if(input==null)throw new IllegalStateException("Faltan grupos de selectores");
            for(String definition:new String(input.readAllBytes(),StandardCharsets.UTF_8).split("\\R")) {
                if(definition.isBlank())continue;
                boolean negative=definition.startsWith("!");
                String name=negative?definition.substring(1):definition;
                Set<EntityType> types=EnumSet.noneOf(EntityType.class);
                if(name.equals("all"))types.addAll(Arrays.asList(EntityType.values()));
                else if(name.startsWith("#")) {
                    var tag=Bukkit.getTag("entity_types",NamespacedKey.fromString(name.substring(1)),EntityType.class);
                    if(tag==null)continue; // El consumidor usa el selector original si el grupo no existe.
                    types.addAll(tag.getValues());
                } else {
                    NamespacedKey key=NamespacedKey.fromString(name);
                    for(EntityType type:EntityType.values())if(type!=EntityType.UNKNOWN && type.getKey().equals(key))types.add(type);
                }
                if(negative) {Set<EntityType> complement=EnumSet.allOf(EntityType.class);complement.removeAll(types);types=complement;}
                String key="g"+HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(definition.getBytes(StandardCharsets.UTF_8))).substring(0,16);
                groups.put(key,types);
            }
        } catch(Exception ex) {throw new IllegalStateException("No se pudo crear el indice de entidades",ex);}
        for(World w:Bukkit.getWorlds())for(Entity e:w.getEntities())add(e);
        initializing=false;
        publish();
        Bukkit.getScheduler().runTaskTimer(plugin,()-> {
            // Una sola escritura barata por tick; los consumidores comprueban su frescura.
            command("scoreboard players set #lag.epoch astral.tmp "+(Bukkit.getWorlds().getFirst().getGameTime()%2147483647L));
        },1,1);
    }
    private void command(String text) {
        var server=((org.bukkit.craftbukkit.CraftServer)Bukkit.getServer()).getServer();
        server.getCommands().performPrefixedCommand(server.createCommandSourceStack().withSuppressedOutput(),text);
    }
    private void add(Entity e) {
        World previous=entities.put(e.getUniqueId(),e.getWorld());
        if(previous==e.getWorld())return;
        if(previous!=null)removeCount(previous,e.getType());
        var types=counts.computeIfAbsent(e.getWorld(),w->new EnumMap<>(EntityType.class));
        int before=types.getOrDefault(e.getType(),0);
        types.put(e.getType(),before+1);
        if(before==0 && !initializing)publish();
    }
    private void removeCount(World w,EntityType type) {
        var types=counts.get(w);if(types==null)return;
        int remaining=types.getOrDefault(type,1)-1;
        if(remaining<=0) {types.remove(type);if(types.isEmpty())counts.remove(w);publish();} else types.put(type,remaining);
    }
    @EventHandler public void added(EntityAddToWorldEvent event) {add(event.getEntity());}
    @EventHandler public void removed(EntityRemoveFromWorldEvent event) {
        World previous=entities.remove(event.getEntity().getUniqueId());
        if(previous!=null)removeCount(previous,event.getEntity().getType());
    }
    @EventHandler public void disabled(org.bukkit.event.server.PluginDisableEvent event) {
        if(event.getPlugin()==plugin)command("data remove storage astral:lag worlds");
    }
    private void publish() {
        for(var group:groups.entrySet()) {
            StringJoiner values=new StringJoiner(",","[","]");int i=0;
            for(World w:Bukkit.getWorlds()) {
                var types=counts.get(w);
                if(types!=null && group.getValue().stream().anyMatch(type->types.getOrDefault(type,0)>0))
                    values.add("{dimension:\""+w.getKey()+"\",next:"+(++i)+"}");
            }
            String value=values.toString();
            if(!value.equals(published.put(group.getKey(),value)))
                command("data modify storage astral:lag worlds."+group.getKey()+" set value "+value);
        }
    }
}
