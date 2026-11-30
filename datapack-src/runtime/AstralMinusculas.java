package astral;

import org.bukkit.ChatColor;
import org.bukkit.command.Command;
import org.bukkit.command.CommandSender;
import org.bukkit.event.EventHandler;
import org.bukkit.event.EventPriority;
import org.bukkit.event.Listener;
import org.bukkit.event.player.PlayerCommandPreprocessEvent;
import org.bukkit.plugin.java.JavaPlugin;

import java.util.HashSet;
import java.util.Locale;
import java.util.Set;

/**
 * Comandos en mayuscula (datapack-src/minusculas.py, 29/11/2026). Pedido del dueno: que /MENU o /Menu anden igual que /menu.
 *
 * Desde Brigadier los comandos distinguen mayusculas. Antes de que el server lea el comando se pasa a minuscula SOLO el
 * nombre (lo que va entre "/" y el primer espacio, con o sin "plugin:"). Los argumentos (jugadores, textos, montos) no se tocan.
 * Mientras `publico` es false solo actua para los jugadores de `probadores`.
 */
public final class AstralMinusculas extends JavaPlugin implements Listener {
    private Set<String> probadores = Set.of();
    private boolean publico;
    private int arreglados;

    @Override public void onEnable() {
        saveDefaultConfig();
        leer();
        getServer().getPluginManager().registerEvents(this, this);
    }

    private void leer() {
        reloadConfig();
        probadores = new HashSet<>(getConfig().getStringList("probadores"));
        publico = getConfig().getBoolean("publico", false);
    }

    /** "/MENU Ab" -> "/menu Ab". Devuelve el mismo texto si no hay nada que cambiar. */
    public static String arreglar(String msg) {
        if (msg == null || msg.length() < 2 || msg.charAt(0) != '/') return msg;
        int fin = msg.indexOf(' ');
        if (fin < 0) fin = msg.length();
        String nombre = msg.substring(1, fin);
        String bajo = nombre.toLowerCase(Locale.ROOT);
        if (bajo.equals(nombre)) return msg;
        return "/" + bajo + msg.substring(fin);
    }

    @EventHandler(priority = EventPriority.LOWEST, ignoreCancelled = true)
    public void alComando(PlayerCommandPreprocessEvent e) {
        if (!publico && !probadores.contains(e.getPlayer().getName())) return;
        String nuevo = arreglar(e.getMessage());
        if (!nuevo.equals(e.getMessage())) {
            e.setMessage(nuevo);
            arreglados++;
        }
    }

    @Override public boolean onCommand(CommandSender s, Command c, String l, String[] a) {
        if (a.length > 0) {
            switch (a[0].toLowerCase(Locale.ROOT)) {
                case "reload" -> { leer(); s.sendMessage(ChatColor.GREEN + "Config recargada."); }
                case "publico" -> {
                    if (a.length < 2) { s.sendMessage("Uso: /minusculas publico <si|no>"); return true; }
                    getConfig().set("publico", a[1].equalsIgnoreCase("si") || a[1].equalsIgnoreCase("true"));
                    saveConfig();
                    leer();
                }
                default -> { }
            }
        }
        s.sendMessage(ChatColor.GOLD + "Comandos en mayuscula: " + ChatColor.WHITE
                + (publico ? "ABIERTO A TODOS" : "solo " + probadores) + ChatColor.GRAY + " (arreglados: " + arreglados + ")");
        return true;
    }
}
