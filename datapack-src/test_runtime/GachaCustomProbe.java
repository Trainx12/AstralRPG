package astraltest;

import com.mojang.authlib.GameProfile;
import io.papermc.paper.event.player.AsyncChatEvent;
import java.lang.reflect.Proxy;
import java.nio.charset.StandardCharsets;
import java.util.*;
import net.kyori.adventure.text.Component;
import net.kyori.adventure.text.serializer.plain.PlainTextComponentSerializer;
import net.minecraft.network.Connection;
import net.minecraft.network.protocol.PacketFlow;
import net.minecraft.server.level.ClientInformation;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.server.network.CommonListenerCookie;
import net.minecraft.server.network.ServerGamePacketListenerImpl;
import org.bukkit.*;
import org.bukkit.command.Command;
import org.bukkit.command.CommandSender;
import org.bukkit.craftbukkit.CraftServer;
import org.bukkit.craftbukkit.CraftWorld;
import org.bukkit.entity.Player;
import org.bukkit.event.inventory.ClickType;
import org.bukkit.event.inventory.InventoryAction;
import org.bukkit.event.inventory.InventoryClickEvent;
import org.bukkit.event.inventory.InventoryType;
import org.bukkit.inventory.Inventory;
import org.bukkit.inventory.InventoryView;
import org.bukkit.inventory.ItemStack;
import org.bukkit.persistence.PersistentDataType;
import org.bukkit.plugin.ServicePriority;
import org.bukkit.plugin.java.JavaPlugin;

/** Ensayo real en Paper 26.1.2 + CrazyCrates + Vault + AstralDecor de tiradas personalizadas (+50). */
public final class GachaCustomProbe extends JavaPlugin {
    private int failures;
    private final Map<UUID, Double> balances = new HashMap<>();

    private void check(boolean ok, String label) {
        if (!ok) failures++;
        getLogger().info("CUSTOM " + (ok ? "PASS " : "FAIL ") + label);
    }

    private void cmd(String s) { Bukkit.dispatchCommand(Bukkit.getConsoleSender(), s); }

    @SuppressWarnings({"unchecked", "rawtypes"})
    private void registerMockVaultEconomy() throws Exception {
        var vault = Bukkit.getPluginManager().getPlugin("Vault");
        if (vault == null || !vault.isEnabled()) throw new IllegalStateException("Vault no activo");
        ClassLoader cl = vault.getClass().getClassLoader();
        Class ecoClass = Class.forName("net.milkbowl.vault.economy.Economy", true, cl);
        Class respClass = Class.forName("net.milkbowl.vault.economy.EconomyResponse", true, cl);
        Class typeClass = Class.forName("net.milkbowl.vault.economy.EconomyResponse$ResponseType", true, cl);
        Object successType = Enum.valueOf(typeClass, "SUCCESS");
        Object failType = Enum.valueOf(typeClass, "FAILURE");
        var respCtor = respClass.getConstructor(double.class, double.class, typeClass, String.class);

        Object provider = Proxy.newProxyInstance(cl, new Class<?>[] { ecoClass }, (proxy, method, args) -> {
            String name = method.getName();
            if (name.equals("isEnabled")) return true;
            if (name.equals("getName")) return "MockEconomy";
            if (name.equals("getBalance") && args != null && args.length == 1 && args[0] instanceof OfflinePlayer op) {
                return balances.getOrDefault(op.getUniqueId(), 0.0);
            }
            if (name.equals("has") && args != null && args.length == 2 && args[0] instanceof OfflinePlayer op) {
                double amt = (double) args[1];
                return balances.getOrDefault(op.getUniqueId(), 0.0) + 1e-6 >= amt;
            }
            if (name.equals("withdrawPlayer") && args != null && args.length == 2 && args[0] instanceof OfflinePlayer op) {
                double amt = (double) args[1];
                double cur = balances.getOrDefault(op.getUniqueId(), 0.0);
                if (amt < 0 || cur + 1e-6 < amt) {
                    return respCtor.newInstance(0.0, cur, failType, "Saldo insuficiente");
                }
                double next = Math.max(0.0, cur - amt);
                balances.put(op.getUniqueId(), next);
                return respCtor.newInstance(amt, next, successType, "");
            }
            if (method.getReturnType() == boolean.class) return false;
            if (method.getReturnType() == double.class) return 0.0;
            if (method.getReturnType() == int.class) return 0;
            return null;
        });
        Bukkit.getServicesManager().register(ecoClass, provider, this, ServicePriority.Highest);
    }

    private Player fake(String name) throws Exception {
        var server = ((CraftServer) Bukkit.getServer()).getServer();
        var world = ((CraftWorld) Bukkit.getWorlds().getFirst()).getHandle();
        var profile = new GameProfile(UUID.nameUUIDFromBytes(("CustomProbe_" + name).getBytes(StandardCharsets.UTF_8)), name);
        var fake = new ServerPlayer(server, world, profile, ClientInformation.createDefault());
        var connection = new Connection(PacketFlow.SERVERBOUND);
        connection.channel = new io.netty.channel.embedded.EmbeddedChannel();
        var embedded = (io.netty.channel.embedded.EmbeddedChannel) connection.channel;
        Bukkit.getScheduler().runTaskTimer(this, () -> {
            Object packet;
            while ((packet = embedded.readOutbound()) != null) io.netty.util.ReferenceCountUtil.release(packet);
        }, 1, 1);
        connection.channel.pipeline().addLast("packet_handler", connection);
        connection.address = new java.net.InetSocketAddress("127.0.0.1", 0);
        fake.connection = new ServerGamePacketListenerImpl(server, connection, fake, CommonListenerCookie.createInitial(profile, false));
        world.getWorld().getChunkAt(0, 0).setForceLoaded(true);
        fake.setPos(0, 100, 0);
        world.addNewPlayer(fake);
        var list = server.getPlayerList();
        list.players.add(fake);
        for (String key : List.of("playersByUUID", "playersByName")) {
            var f = net.minecraft.server.players.PlayerList.class.getDeclaredField(key);
            f.setAccessible(true);
            @SuppressWarnings("unchecked")
            Map<Object, Object> map = (Map<Object, Object>) f.get(list);
            map.put(key.equals("playersByUUID") ? profile.id() : profile.name().toLowerCase(Locale.ROOT), fake);
        }
        var p = fake.getBukkitEntity();
        p.setInvulnerable(true);
        p.setGravity(false);
        p.setGameMode(GameMode.ADVENTURE);
        return p;
    }

    private void simulateChat(Player p, String msg) {
        AsyncChatEvent ev = new AsyncChatEvent(false, p, Set.of(), null, Component.text(msg), Component.text(msg), null);
        Bukkit.getPluginManager().callEvent(ev);
        check(ev.isCancelled(), "chat '" + msg + "' interceptado (no sale al chat publico)");
    }

    private void clickSlot(Player p, int rawSlot) {
        InventoryView view = p.getOpenInventory();
        InventoryClickEvent ev = new InventoryClickEvent(
            view, InventoryType.SlotType.CONTAINER, rawSlot, ClickType.LEFT, InventoryAction.PICKUP_ALL);
        Bukkit.getPluginManager().callEvent(ev);
        check(ev.isCancelled(), "clic en slot " + rawSlot + " cancelado");
    }

    private String plainName(ItemStack it) {
        if (it == null || !it.hasItemMeta() || it.getItemMeta().displayName() == null) return "";
        return PlainTextComponentSerializer.plainText().serialize(it.getItemMeta().displayName());
    }

    private String plainLore(ItemStack it) {
        if (it == null || !it.hasItemMeta() || it.getItemMeta().lore() == null) return "";
        StringBuilder sb = new StringBuilder();
        for (Component c : it.getItemMeta().lore()) {
            sb.append(PlainTextComponentSerializer.plainText().serialize(c)).append("\n");
        }
        return sb.toString();
    }

    @Override
    public boolean onCommand(CommandSender sender, Command command, String label, String[] args) {
        Bukkit.getScheduler().runTask(this, this::runTests);
        return true;
    }

    private void runTests() {
        try {
            registerMockVaultEconomy();
            Player p = fake("JugadorGacha");
            balances.put(p.getUniqueId(), 100_000_000.0); // 100M$

            // 1. Iniciar prompt y probar entradas invalidas (no deben abrir GUI ni cerrar prompt).
            cmd("astralgacha JugadorGacha gacha_rpg custom gacha_rpg");
            simulateChat(p, "abc");
            simulateChat(p, "0");
            simulateChat(p, "-20");
            simulateChat(p, "1.5");
            simulateChat(p, "99999");

            Bukkit.getScheduler().runTaskLater(this, () -> {
                check(p.getOpenInventory().getTopInventory().getSize() != 27, "entradas invalidas no abren GUI");

                // 2. Escribir 75 (>50!) -> abre ConfirmCustomView con precio exacto 30.000.000$.
                simulateChat(p, "75");
                Bukkit.getScheduler().runTaskLater(this, () -> {
                    Inventory inv = p.getOpenInventory().getTopInventory();
                    check(inv.getSize() == 27, "GUI de confirmacion abierta (27 slots)");
                    check(plainName(inv.getItem(13)).contains("Tirar x75"), "resumen muestra Tirar x75: " + plainName(inv.getItem(13)));
                    String lore75 = plainLore(inv.getItem(13));
                    check(lore75.contains("30.000.000$"), "muestra total exacto 30.000.000$");
                    check(lore75.contains("70.000.000$"), "muestra saldo despues 70.000.000$");
                    check(inv.getItem(22) != null && inv.getItem(22).getType() == Material.EMERALD_BLOCK, "confirmar activo (EMERALD_BLOCK)");

                    // 3. Ajustar +50 -> 125 tiradas (50.000.000$), luego -10 -> 115 tiradas (46.000.000$).
                    clickSlot(p, 16);
                    check(plainName(inv.getItem(13)).contains("Tirar x125"), "+50 sube a Tirar x125");
                    check(plainLore(inv.getItem(13)).contains("50.000.000$"), "+50 recalcula total a 50.000.000$");
                    clickSlot(p, 11);
                    check(plainName(inv.getItem(13)).contains("Tirar x115"), "-10 baja a Tirar x115");
                    check(plainLore(inv.getItem(13)).contains("46.000.000$"), "-10 recalcula total a 46.000.000$");

                    // 4. Saldo insuficiente: bajar saldo a 10M$ -> al confirmar NO cobra, cambia a BARRIER y muestra faltante.
                    balances.put(p.getUniqueId(), 10_000_000.0);
                    clickSlot(p, 22);
                    check(Math.abs(balances.get(p.getUniqueId()) - 10_000_000.0) < 0.01, "sin saldo suficiente no cobra");
                    check(inv.getItem(22) != null && inv.getItem(22).getType() == Material.BARRIER, "boton cambia a BARRIER (no te alcanza)");
                    check(plainLore(inv.getItem(22)).contains("36.000.000$"), "muestra cuanto falta (36.000.000$)");

                    // 5. Boton Maximo que me alcanza (slot 24) con 10M$ -> pone 25 tiradas (10.000.000$) sin cobrar aun.
                    clickSlot(p, 24);
                    check(plainName(inv.getItem(13)).contains("Tirar x25"), "maximo que alcanza pone Tirar x25");
                    check(inv.getItem(22) != null && inv.getItem(22).getType() == Material.EMERALD_BLOCK, "ahora alcanza y habilita EMERALD_BLOCK");
                    check(Math.abs(balances.get(p.getUniqueId()) - 10_000_000.0) < 0.01, "poner maximo no cobra hasta confirmar");

                    // 6. Probar separador de miles "1.000" -> 1.000 tiradas = 400.000.000$.
                    clickSlot(p, 20); // Escribir otro numero
                    simulateChat(p, "1.000");
                    Bukkit.getScheduler().runTaskLater(this, () -> {
                        Inventory inv2 = p.getOpenInventory().getTopInventory();
                        check(plainName(inv2.getItem(13)).contains("Tirar x1.000"), "acepta '1.000' -> Tirar x1.000");
                        check(plainLore(inv2.getItem(13)).contains("400.000.000$"), "muestra 400.000.000$ para 1.000 tiradas");

                        // 7. Probar cancelar en chat.
                        clickSlot(p, 20);
                        simulateChat(p, "cancelar");
                        Bukkit.getScheduler().runTaskLater(this, () -> {
                            check(p.getOpenInventory().getTopInventory().getSize() != 27, "cancelar cierra sin abrir confirmacion");

                            // 8. Compra real de 75 tiradas (>50) en gacha_cosmeticos (75 * 50.000$ = 3.750.000$).
                            // Habilitar filtro y marcar todo para que corran las 75 sin pausar por inventario lleno.
                            cmd("gachafiltro publico si");
                            cmd("astralgacha JugadorGacha gacha_cosmeticos preview none");
                            for (int r = 36; r <= 40; r++) clickSlot(p, r);
                            p.closeInventory();

                            balances.put(p.getUniqueId(), 5_000_000.0);
                            var board = Bukkit.getScoreboardManager().getMainScoreboard();
                            if (board.getObjective("pity_cosmeticos") == null) cmd("scoreboard objectives add pity_cosmeticos dummy");
                            cmd("scoreboard players set JugadorGacha pity_cosmeticos 0");

                            cmd("astralgacha JugadorGacha gacha_cosmeticos custom none");
                            simulateChat(p, "75");
                            Bukkit.getScheduler().runTaskLater(this, () -> {
                                Inventory inv3 = p.getOpenInventory().getTopInventory();
                                check(plainLore(inv3.getItem(13)).contains("3.750.000$"), "cosmeticos x75 muestra 3.750.000$");
                                // Confirmar dos veces seguidas -> debe cobrar SOLO UNA VEZ (anti doble clic).
                                clickSlot(p, 22);
                                clickSlot(p, 22);
                                check(Math.abs(balances.get(p.getUniqueId()) - 1_250_000.0) < 0.01,
                                    "cobro exacto 3.750.000$ una sola vez (saldo=" + balances.get(p.getUniqueId()) + ")");

                                // Esperar a que terminen las 75 tiradas (~140 ticks ruleta + 74 ticks resto).
                                Bukkit.getScheduler().runTaskLater(this, () -> {
                                    String pend = p.getPersistentDataContainer().getOrDefault(
                                        new NamespacedKey("astral", "gacha_pending"), PersistentDataType.STRING, "");
                                    check(pend.isEmpty(), "las 75 tiradas terminaron completas (pending=" + pend + ")");
                                    int pityEnd = board.getObjective("pity_cosmeticos").getScore("JugadorGacha").getScore();
                                    check(pityEnd >= 0 && pityEnd < 20, "pity cosmeticos valido tras 75 tiradas (pity=" + pityEnd + ")");

                                    getLogger().info("CUSTOM RESULT failures=" + failures);
                                    cmd("tick rate 20");
                                }, 450L);
                            }, 5L);
                        }, 5L);
                    }, 5L);
                }, 5L);
            }, 5L);
        } catch (Exception ex) {
            failures++;
            ex.printStackTrace();
            getLogger().info("CUSTOM RESULT failures=" + failures);
        }
    }
}
