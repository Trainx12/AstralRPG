package astraltest;

import com.mojang.authlib.GameProfile;
import java.nio.charset.StandardCharsets;
import java.util.*;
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
import org.bukkit.plugin.java.JavaPlugin;

/** Ensayo real de filtro auto-eliminar de gachas en Paper 26.1.2 + CrazyCrates + AstralDecor. */
public final class GachaFiltroProbe extends JavaPlugin {
    private int failures;

    private void check(boolean ok, String label) {
        if (!ok) failures++;
        getLogger().info("FILTRO " + (ok ? "PASS " : "FAIL ") + label);
    }

    private void cmd(String s) { Bukkit.dispatchCommand(Bukkit.getConsoleSender(), s); }

    private Player fake(String name) throws Exception {
        var server = ((CraftServer) Bukkit.getServer()).getServer();
        var world = ((CraftWorld) Bukkit.getWorlds().getFirst()).getHandle();
        var profile = new GameProfile(UUID.nameUUIDFromBytes(("Probe_" + name).getBytes(StandardCharsets.UTF_8)), name);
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

    private void clickSlot(Player p, int rawSlot) {
        InventoryView view = p.getOpenInventory();
        InventoryClickEvent ev = new InventoryClickEvent(
            view, InventoryType.SlotType.CONTAINER, rawSlot, ClickType.LEFT, InventoryAction.PICKUP_ALL);
        Bukkit.getPluginManager().callEvent(ev);
        check(ev.isCancelled(), "clic en slot " + rawSlot + " cancelado (sin sacar items del menu)");
    }

    private int countItems(Player p) {
        int total = 0;
        for (ItemStack it : p.getInventory().getStorageContents()) {
            if (it != null && !it.getType().isAir()) total += it.getAmount();
        }
        return total;
    }

    @Override
    public boolean onCommand(CommandSender sender, Command command, String label, String[] args) {
        // Ejecutar fuera del ExecutionContext de Brigadier para que performCommand/dispatchCommand sean sincronos.
        Bukkit.getScheduler().runTask(this, this::runTests);
        return true;
    }

    private void runTests() {
        try {
            Player owner = fake("ByTrainx");
            Player normal = fake("JugadorComun");
            NamespacedKey montKey = new NamespacedKey("astral", "gacha_del_monturas");
            NamespacedKey rpgKey = new NamespacedKey("astral", "gacha_del_rpg");

            // 1. Regla del dueno: privado por defecto. JugadorComun NO abre FilterView ni /gachafiltro.
            normal.performCommand("gachafiltro");
            check(normal.getOpenInventory().getTopInventory().getSize() != 27, "privado: JugadorComun no abre /gachafiltro");
            cmd("astralgacha JugadorComun gacha_monturas preview none");
            check(!normal.getOpenInventory().getTitle().contains("Premios"), "privado: JugadorComun no ve FilterView");
            normal.closeInventory();

            // 2. ByTrainx SI abre FilterView en preview y /gachafiltro.
            owner.performCommand("gachafiltro");
            check(owner.getOpenInventory().getTopInventory().getSize() == 27, "ByTrainx abre selector /gachafiltro");
            clickSlot(owner, 13); // Gacha de Monturas
            Inventory inv = owner.getOpenInventory().getTopInventory();
            check(inv.getSize() == 54, "ByTrainx abre FilterView de Monturas (54 slots)");
            check(inv.getItem(9) != null && inv.getItem(9).getType() == Material.LIME_STAINED_GLASS_PANE, "estado inicial slot 9 = LIME (guardar)");

            // 3. Clic en premio (slot 0) marca auto-eliminar -> slot 9 pasa a BARRIER y se guarda en PDC.
            clickSlot(owner, 0);
            check(inv.getItem(9) != null && inv.getItem(9).getType() == Material.BARRIER, "tras clic slot 0: slot 9 = BARRIER (auto-eliminar)");
            String saved1 = owner.getPersistentDataContainer().getOrDefault(montKey, PersistentDataType.STRING, "");
            check(!saved1.isEmpty(), "seleccion persistida en PDC: " + saved1);

            // 4. Clic en el indicador de estado (slot 9) desmarca -> vuelve a LIME.
            clickSlot(owner, 9);
            check(inv.getItem(9) != null && inv.getItem(9).getType() == Material.LIME_STAINED_GLASS_PANE, "tras clic slot 9: vuelve a LIME");
            check(!owner.getPersistentDataContainer().has(montKey, PersistentDataType.STRING), "PDC limpio al desmarcar");

            // 5. Boton rapido de rareza Basura (slot 36 en Monturas) marca los 10 premios Basura de una vez.
            clickSlot(owner, 36);
            String trashIds = owner.getPersistentDataContainer().getOrDefault(montKey, PersistentDataType.STRING, "");
            int trashCount = trashIds.isEmpty() ? 0 : trashIds.split(",").length;
            check(trashCount == 10, "boton Basura marco 10 premios (hay " + trashCount + ")");

            // 6. Paginacion: ir a pagina 2 (slot 51) y volver a pagina 1 (slot 47).
            clickSlot(owner, 51);
            check(owner.getOpenInventory().getTitle().contains("(2/"), "pagina 2 abierta");
            clickSlot(owner, 47);
            check(owner.getOpenInventory().getTitle().contains("(1/"), "vuelta a pagina 1");

            // 7. Entrega real: premio Basura marcado NO entra al inventario; premio NO marcado SI entra.
            owner.closeInventory();
            owner.getInventory().clear();
            cmd("astralgacha ByTrainx gacha_monturas deliver un_punado_de_tierra_x4");
            check(countItems(owner) == 0, "premio marcado (tierra x4) auto-eliminado: 0 items en inventario");
            cmd("astralgacha ByTrainx gacha_monturas deliver montura_extra_silla");
            check(countItems(owner) == 2, "premio NO marcado (silla x2) entregado normalmente: 2 items");

            // 8. Limpiar todo (slot 44) desmarca todo.
            cmd("astralgacha ByTrainx gacha_monturas preview none");
            clickSlot(owner, 44);
            check(!owner.getPersistentDataContainer().has(montKey, PersistentDataType.STRING), "Limpiar todo vacio PDC");
            owner.closeInventory();

            // 9. Pity + inventario lleno: marcar TODOS los premios de gacha_rpg, llenar inventario (36 slots)
            // y tirar x10 con pity inicial 48 (en la tirada 2 llega a 50 -> garantia -> reset a 0).
            cmd("astralgacha ByTrainx gacha_rpg preview none");
            for (int r = 36; r <= 40; r++) clickSlot(owner, r); // common, uncommon, rare, epic, legendary
            String allRpg = owner.getPersistentDataContainer().getOrDefault(rpgKey, PersistentDataType.STRING, "");
            int allCount = allRpg.isEmpty() ? 0 : allRpg.split(",").length;
            check(allCount == 67, "todos los 67 premios de gacha_rpg marcados (" + allCount + ")");
            owner.closeInventory();

            owner.getInventory().clear();
            for (int i = 0; i < 36; i++) owner.getInventory().setItem(i, new ItemStack(Material.COBBLESTONE, 1));
            var board = Bukkit.getScoreboardManager().getMainScoreboard();
            if (board.getObjective("pity_rpg") == null) cmd("scoreboard objectives add pity_rpg dummy");
            cmd("scoreboard players set ByTrainx pity_rpg 48");
            cmd("astralgacha ByTrainx gacha_rpg 10 false");

            // Esperar a que termine la cola x10 (CSGO gira ~140 ticks + 9 tiradas rapidas).
            Bukkit.getScheduler().runTaskLater(this, () -> {
                String pend = owner.getPersistentDataContainer().getOrDefault(new NamespacedKey("astral", "gacha_pending"), PersistentDataType.STRING, "");
                check(pend.isEmpty(), "lote x10 con inventario lleno y todo marcado termino sin trabarse (pending=" + pend + ")");
                check(countItems(owner) == 36, "inventario sigue con solo los 36 adoquines originales (count=" + countItems(owner) + ")");
                int pityNow = board.getObjective("pity_rpg").getScore("ByTrainx").getScore();
                check(pityNow < 10, "pity se reinicio al salir Epico/Legendario aunque estuviera marcado (pity=" + pityNow + ")");

                // 10. Anti-exploit de inventario lleno: desmarcar todo, inventario lleno, simular pending first=false
                // -> debe pausarse y guardar el mismo premio en gacha_flight sin re-sortear.
                owner.getPersistentDataContainer().remove(rpgKey);
                owner.getPersistentDataContainer().set(new NamespacedKey("astral", "gacha_pending"), PersistentDataType.STRING, "gacha_rpg,1,false,false,1,0");
                Bukkit.getScheduler().runTaskLater(this, () -> {
                    String fl1 = owner.getPersistentDataContainer().getOrDefault(new NamespacedKey("astral", "gacha_flight"), PersistentDataType.STRING, "");
                    check(fl1.split(",").length == 3, "pausa por inventario lleno guarda premio fijado en flight: " + fl1);
                    Bukkit.getScheduler().runTaskLater(this, () -> {
                        String fl2 = owner.getPersistentDataContainer().getOrDefault(new NamespacedKey("astral", "gacha_flight"), PersistentDataType.STRING, "");
                        check(fl1.equals(fl2), "no re-sortea mientras sigue lleno (" + fl1 + " == " + fl2 + ")");
                        // Liberar 4 espacios -> entrega ese premio y vacia cola.
                        for (int i = 0; i < 4; i++) owner.getInventory().setItem(i, null);
                        Bukkit.getScheduler().runTaskLater(this, () -> {
                            String pendAfter = owner.getPersistentDataContainer().getOrDefault(new NamespacedKey("astral", "gacha_pending"), PersistentDataType.STRING, "");
                            check(pendAfter.isEmpty(), "al liberar lugar se entrega el premio fijado y termina cola");
                            check(countItems(owner) > 32, "el premio sin marcar entro al inventario (count=" + countItems(owner) + ")");

                            // 11. /gachafiltro publico si abre el sistema a JugadorComun.
                            cmd("gachafiltro publico si");
                            normal.performCommand("gachafiltro monturas");
                            check(normal.getOpenInventory().getTopInventory().getSize() == 54, "publico si: JugadorComun abre FilterView");
                            clickSlot(normal, 36); // marca Basura
                            normal.closeInventory();
                            normal.getInventory().clear();
                            cmd("astralgacha JugadorComun gacha_monturas deliver un_punado_de_tierra_x4");
                            check(countItems(normal) == 0, "publico si: auto-eliminar funciona para JugadorComun");

                            getLogger().info("FILTRO RESULT failures=" + failures);
                            cmd("tick rate 20");
                        }, 40L);
                    }, 30L);
                }, 30L);
            }, 350L);
        } catch (Exception ex) {
            failures++;
            ex.printStackTrace();
            getLogger().info("FILTRO RESULT failures=" + failures);
        }
    }
}
