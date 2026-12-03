package astraltest;

import java.util.*;
import org.bukkit.*;
import org.bukkit.entity.Player;
import org.bukkit.inventory.ItemStack;
import org.bukkit.plugin.java.JavaPlugin;
import org.bukkit.event.*;
import org.bukkit.event.entity.PlayerDeathEvent;
import org.bukkit.craftbukkit.CraftServer;
import org.bukkit.craftbukkit.CraftWorld;
import net.minecraft.server.level.*;
import net.minecraft.server.network.*;
import net.minecraft.network.*;
import net.minecraft.network.protocol.PacketFlow;
import com.mojang.authlib.GameProfile;
import com.artillexstudios.axgraves.grave.*;

/** Jugadores NMS sin cliente: muerte real, cadena de listeners real y respawn real. Solo local. */
public final class AlmaTumbaProbe extends JavaPlugin implements Listener {
    int failures, checks, index;
    boolean baseline;
    Player current;
    PlayerDeathEvent death;
    List<Grave> before;
    final String[] cases = {"espada", "baston", "solo_alma", "mesa", "mazmorra"};
    void check(boolean ok, String message) {
        checks++; if (!ok) failures++;
        getLogger().info("ALMA " + (ok ? "PASS " : "FAIL ") + message);
    }
    @Override public void onEnable() {
        try (var in = getResource("priority.txt")) { baseline = new String(in.readAllBytes()).equals("LOW"); }
        catch (Exception e) { throw new IllegalStateException(e); }
        Bukkit.getPluginManager().registerEvents(this, this);
        Bukkit.getScheduler().runTaskLater(this, () -> safe(this::next), 80);
    }
    interface Action { void run() throws Exception; }
    void safe(Action action) {
        try { action.run(); } catch (Throwable t) {
            failures++; getLogger().severe("ALMA ERROR " + t); t.printStackTrace(); finish();
        }
    }
    void finish() {
        getLogger().info("ALMA RESULT failures=" + failures + " checks=" + checks);
        Bukkit.shutdown();
    }
    Player player(String name, World w) throws Exception {
        var server = ((CraftServer) Bukkit.getServer()).getServer();
        var world = ((CraftWorld) w).getHandle();
        var profile = new GameProfile(UUID.nameUUIDFromBytes(("OfflinePlayer:" + name).getBytes()), name);
        var fake = new ServerPlayer(server, world, profile, ClientInformation.createDefault());
        var connection = new Connection(PacketFlow.SERVERBOUND);
        connection.channel = new io.netty.channel.embedded.EmbeddedChannel();
        connection.channel.pipeline().addLast("packet_handler", connection);
        connection.address = new java.net.InetSocketAddress("127.0.0.1", 0);
        fake.connection = new ServerGamePacketListenerImpl(server, connection, fake, CommonListenerCookie.createInitial(profile, false));
        fake.setPos(index * 8, -59, 0); world.addNewPlayer(fake);
        var list = server.getPlayerList(); list.players.add(fake);
        for (String n : List.of("playersByUUID", "playersByName")) {
            var f = net.minecraft.server.players.PlayerList.class.getDeclaredField(n); f.setAccessible(true);
            ((Map) f.get(list)).put(n.equals("playersByUUID") ? profile.id() : name.toLowerCase(Locale.ROOT), fake);
        }
        var p = fake.getBukkitEntity(); p.setGameMode(GameMode.SURVIVAL);
        p.addAttachment(this, "axgraves.allowgraves", true);
        return p;
    }
    static int count(ItemStack[] items, Material material) {
        return Arrays.stream(items).filter(Objects::nonNull).filter(i -> i.getType() == material).mapToInt(ItemStack::getAmount).sum();
    }
    @EventHandler(priority = EventPriority.MONITOR)
    public void death(PlayerDeathEvent e) { if (e.getPlayer() == current) death = e; }
    void next() throws Exception {
        if (index == (baseline ? 1 : cases.length)) { finish(); return; }
        if (index == 0) {
            check(Bukkit.getPluginManager().getPlugin("ExcellentEnchants").getDescription().getVersion().equals("5.4.3"), "ExcellentEnchants 5.4.3");
            check(Bukkit.getPluginManager().getPlugin("AxGraves").getDescription().getVersion().equals("1.32.2"), "AxGraves 1.32.2");
            var registered = Arrays.stream(PlayerDeathEvent.getHandlerList().getRegisteredListeners()).toList();
            check(registered.stream().anyMatch(l -> l.getPlugin().getName().equals("AxGraves") && l.getPriority() == (baseline ? EventPriority.LOW : EventPriority.HIGHEST)), "prioridad real de AxGraves");
        }
        String test = cases[index];
        World w = Bukkit.getWorld("world");
        if (test.equals("mazmorra")) w = Bukkit.createWorld(new WorldCreator("mina").type(WorldType.FLAT)
            .generatorSettings("{\"layers\":[{\"block\":\"minecraft:bedrock\",\"height\":1}],\"biome\":\"minecraft:plains\"}"));
        w.setGameRule(GameRules.KEEP_INVENTORY, false);
        current = player("Alma" + index, w);
        var soul = Registry.ENCHANTMENT.get(new NamespacedKey("excellentenchants", "soulbound"));
        check(soul != null, "encantamiento registrado");
        var item = new ItemStack(test.equals("baston") ? Material.CARROT_ON_A_STICK : Material.NETHERITE_SWORD);
        item.addUnsafeEnchantment(soul, 1);
        current.getInventory().setItem(0, item);
        if (!test.equals("solo_alma")) current.getInventory().setItem(1, new ItemStack(Material.DIAMOND, 7));
        if (test.equals("mesa")) {
            var mesa = Bukkit.getPluginManager().getPlugin("AstralMesa");
            var cls = mesa.getClass();
            var abrir = cls.getDeclaredMethod("abrir", Player.class); abrir.setAccessible(true); abrir.invoke(mesa, current);
            Object holder = current.getOpenInventory().getTopInventory().getHolder();
            var objeto = holder.getClass().getDeclaredField("objeto"); objeto.setAccessible(true);
            objeto.set(holder, new ItemStack(Material.EMERALD, 3));
        }
        if (test.equals("mazmorra")) {
            var party = Bukkit.getPluginManager().getPlugin("AstralParty");
            var f = party.getClass().getDeclaredField("leaders"); f.setAccessible(true);
            ((Map) f.get(party)).put(current.getUniqueId(), current.getUniqueId());
            var g = party.getClass().getField("groups");
            ((Map) g.get(party)).put(current.getUniqueId(), new LinkedHashSet<>(List.of(current.getUniqueId())));
        }
        before = new ArrayList<>(SpawnedGraves.getGraves()); death = null;
        current.setHealth(0);
        check(death != null, test + " evento de muerte real");
        if (!test.equals("mazmorra")) current.spigot().respawn(); // Party lo programa por su cuenta.
        Bukkit.getScheduler().runTaskLater(this, () -> safe(() -> verify(test, item.getType())), 10);
    }
    void verify(String test, Material material) throws Exception {
        current = Bukkit.getPlayer(current.getUniqueId()); // Paper reemplaza ServerPlayer al reaparecer.
        check(current != null && !current.isDead(), test + " reaparecio");
        int kept = count(current.getInventory().getContents(), material);
        var graves = SpawnedGraves.getGraves().stream().filter(g -> !before.contains(g)).toList();
        int buried = graves.stream().mapToInt(g -> count(g.getGui().getContents(), material)).sum();
        check(kept == 1, test + " inventario alma=" + kept);
        check(buried == (baseline ? 1 : 0), test + " tumba alma=" + buried + (baseline ? " duplicado reproducido" : ""));
        check(death.getDrops().isEmpty(), test + " sin drops sueltos");
        if (test.equals("mazmorra")) {
            check(death.getKeepInventory() && graves.isEmpty(), "Party conserva inventario sin tumba");
            check(count(current.getInventory().getContents(), Material.DIAMOND) == 7, "Party conserva otros items");
        } else {
            int diamonds = graves.stream().mapToInt(g -> count(g.getGui().getContents(), Material.DIAMOND)).sum();
            check(diamonds == (test.equals("solo_alma") ? 0 : 7), test + " otros items en tumba=" + diamonds);
            check(count(current.getInventory().getContents(), Material.DIAMOND) == 0, test + " otros items no duplicados");
        }
        if (test.equals("mesa")) {
            int emeralds = graves.stream().mapToInt(g -> count(g.getGui().getContents(), Material.EMERALD)).sum();
            check(emeralds == 3 && count(current.getInventory().getContents(), Material.EMERALD) == 0, "Mesa objeto en tumba una vez");
            current.closeInventory();
        }
        index++;
        Bukkit.getScheduler().runTaskLater(this, () -> safe(this::next), 5);
    }
}
