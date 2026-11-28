package astraltest;

import java.util.*;
import org.bukkit.*;
import org.bukkit.entity.Player;
import org.bukkit.inventory.*;
import org.bukkit.persistence.PersistentDataType;
import org.bukkit.plugin.java.JavaPlugin;
import com.shweit.expendablebackpacks.storage.BackpackManager;
import net.minecraft.server.level.*;
import net.minecraft.server.network.*;
import net.minecraft.network.*;
import net.minecraft.network.protocol.PacketFlow;
import org.bukkit.craftbukkit.*;
import com.mojang.authlib.GameProfile;

/** Local Paper regression: real upstream manager, YAML roundtrip and item modifier. */
public final class MochilasSegurasProbe extends JavaPlugin {
    int checks, failures;
    Player player;
    void check(boolean ok, String label) {
        checks++;
        if (!ok) failures++;
        getLogger().info("MOCHILAS " + (ok ? "PASS " : "FAIL ") + label);
    }
    @Override public void onEnable() {
        getCommand("mochilassegurasprobe").setExecutor((sender, cmd, label, args) -> {
            try { run(); } catch (Throwable ex) { failures++; ex.printStackTrace(); finish(); }
            return true;
        });
    }
    void finish() { getLogger().info("MOCHILAS RESULT checks=" + checks + " failures=" + failures); }
    void createPlayer() throws Exception {
        var server = ((CraftServer) Bukkit.getServer()).getServer();
        var world = ((CraftWorld) Bukkit.getWorlds().getFirst()).getHandle();
        var profile = new GameProfile(UUID.fromString("173b8ccf-b657-4093-bc4c-7c8527d0a502"), "TandaProbe");
        var fake = new ServerPlayer(server, world, profile, ClientInformation.createDefault());
        var connection = new Connection(PacketFlow.SERVERBOUND);
        connection.channel = new io.netty.channel.embedded.EmbeddedChannel();
        connection.channel.pipeline().addLast("packet_handler", connection);
        connection.address = new java.net.InetSocketAddress("127.0.0.1", 0);
        fake.connection = new ServerGamePacketListenerImpl(server, connection, fake, CommonListenerCookie.createInitial(profile, false));
        fake.setPos(0, 64, 0);
        world.addNewPlayer(fake);
        var list = server.getPlayerList();
        list.players.add(fake);
        for (String name : List.of("playersByUUID", "playersByName")) {
            var field = net.minecraft.server.players.PlayerList.class.getDeclaredField(name);
            field.setAccessible(true);
            ((Map) field.get(list)).put(name.equals("playersByUUID") ? profile.id() : profile.name().toLowerCase(Locale.ROOT), fake);
        }
        player = fake.getBukkitEntity();
        player.setInvulnerable(true);
    }
    void run() throws Exception {
        var manager = new BackpackManager(this);
        UUID id = UUID.randomUUID();
        var gold = manager.getInventory(id, "Oro", 36);
        ItemStack axe = new ItemStack(Material.NETHERITE_AXE);
        var meta = axe.getItemMeta();
        meta.displayName(net.kyori.adventure.text.Component.text("Hacha de prueba"));
        meta.addEnchant(org.bukkit.enchantments.Enchantment.SHARPNESS, 4, true);
        ((org.bukkit.inventory.meta.Damageable)meta).setDamage(17);
        axe.setItemMeta(meta);
        ItemStack spear = new ItemStack(Material.TRIDENT);
        gold.setItem(27, axe); gold.setItem(35, spear);
        manager.saveInventory(id, gold);
        var iron = manager.getInventory(id, "Hierro", 27);
        check(iron == gold && iron.getSize() == 36, "hierro no achica oro en cache");
        check(axe.equals(iron.getItem(27)) && spear.equals(iron.getItem(35)), "conserva ultima fila, dano, nombre y encantamiento");
        for (int i = 0; i < 10; i++) {
            manager.getInventory(id, "Hierro", 27);
            manager.getInventory(id, "Oro", 36);
        }
        check(axe.equals(gold.getItem(27)) && spear.equals(gold.getItem(35)), "alternancia repetida conserva ambos objetos");
        manager.saveAllInventories();
        var cold = new BackpackManager(this);
        var diskIron = cold.getInventory(id, "Hierro", 27);
        check(diskIron.getSize() == 36, "primera apertura hierro tras reinicio conserva 36");
        check(axe.equals(diskIron.getItem(27)) && spear.equals(diskIron.getItem(35)), "roundtrip YAML conserva objetos exactos");
        check(cold.getInventory(id, "Admin", 27) == diskIron, "apertura administrativa predeterminada no achica");
        UUID large = UUID.randomUUID();
        var nether = cold.getInventory(large, "Netherite", 54);
        nether.setItem(53, axe); cold.saveInventory(large, nether);
        var largeDisk = new BackpackManager(this).getInventory(large, "Cuero", 9);
        check(largeDisk.getSize() == 54 && axe.equals(largeDisk.getItem(53)), "54 a 9 en disco preserva ultima ranura");
        UUID smallId = UUID.randomUUID();
        var small = cold.getInventory(smallId, "Hierro", 27);
        small.setItem(26, axe);
        createPlayer();
        player.openInventory(small);
        check(small.getViewers().contains(player), "vista real abierta antes de mejorar");
        var grown = cold.getInventory(smallId, "Oro", 36);
        check(small.getViewers().isEmpty() && player.getOpenInventory().getTopInventory() != small,
            "mejora cierra vista vieja antes de reemplazarla");
        check(grown.getSize() == 36 && axe.equals(grown.getItem(26)), "mejora con vista abierta conserva ultima edicion");
        testRepair();
    }
    void testRepair() throws Exception {
        var key = NamespacedKey.fromString("expendablebackpacks:backpack_uuid");
        var tier = NamespacedKey.fromString("expendablebackpacks:backpack_tier");
        String old = "0c5670b1-3dba-4007-8c21-560d1c19caad";
        ItemStack iron = new ItemStack(Material.PLAYER_HEAD);
        var meta = iron.getItemMeta();
        meta.displayName(net.kyori.adventure.text.Component.text("Iron Backpack"));
        meta.setItemModel(NamespacedKey.fromString("astral:mochila_iron"));
        meta.getPersistentDataContainer().set(key, PersistentDataType.STRING, old);
        meta.getPersistentDataContainer().set(tier, PersistentDataType.INTEGER, 3);
        iron.setItemMeta(meta);
        player.getInventory().setItem(4, iron.clone());
        ItemStack gold = iron.clone();
        meta = gold.getItemMeta(); meta.getPersistentDataContainer().set(tier, PersistentDataType.INTEGER, 4);
        gold.setItemMeta(meta); player.getInventory().setItem(13, gold.clone());
        for (String line : java.nio.file.Files.readAllLines(getDataFolder().toPath().resolve("repair-commands.txt")))
            Bukkit.dispatchCommand(Bukkit.getConsoleSender(), line);
        // Paper's console dispatch queues native commands. Inspect after execution, not submission.
        getServer().getScheduler().runTaskLater(this, () -> {
            try {
                var repaired = player.getInventory().getItem(4);
                check(!old.equals(repaired.getItemMeta().getPersistentDataContainer().get(key, PersistentDataType.STRING)), "reparacion cambia identidad hierro");
                var expected = repaired.clone(); var restored = expected.getItemMeta();
                restored.getPersistentDataContainer().set(key, PersistentDataType.STRING, old); expected.setItemMeta(restored);
                check(expected.equals(iron), "reparacion conserva TODOS los demas componentes");
                check(gold.equals(player.getInventory().getItem(13)), "oro conserva identidad y contenido compartido");
                var snapshot = repaired.clone();
                for (String line : java.nio.file.Files.readAllLines(getDataFolder().toPath().resolve("repair-commands.txt")))
                    Bukkit.dispatchCommand(Bukkit.getConsoleSender(), line);
                player.getInventory().setItemInOffHand(iron.clone());
                Bukkit.dispatchCommand(Bukkit.getConsoleSender(), "astralrepararmochila");
                getServer().getScheduler().runTaskLater(this, () -> {
                    check(snapshot.equals(player.getInventory().getItem(4)), "segunda reparacion es idempotente");
                    check(!old.equals(player.getInventory().getItemInOffHand().getItemMeta().getPersistentDataContainer().get(key, PersistentDataType.STRING)),
                        "Skript generado repara mano secundaria");
                    player.getInventory().setItem(31, iron.clone());
                    Bukkit.getPluginManager().callEvent(new org.bukkit.event.player.PlayerJoinEvent(player, net.kyori.adventure.text.Component.empty()));
                    getServer().getScheduler().runTaskLater(this, () -> {
                        check(!old.equals(player.getInventory().getItem(31).getItemMeta().getPersistentDataContainer().get(key, PersistentDataType.STRING)),
                            "reparacion automatica al conectarse");
                        finish();
                    }, 3L);
                }, 3L);
            } catch (Throwable ex) { failures++; ex.printStackTrace(); finish(); }
        }, 3L);
    }
}
