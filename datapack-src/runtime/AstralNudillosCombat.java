package astral;

import dev.aurelium.auraskills.api.AuraSkillsApi;
import dev.aurelium.auraskills.api.skill.Skills;
import org.bukkit.NamespacedKey;
import org.bukkit.entity.Player;
import org.bukkit.event.EventHandler;
import org.bukkit.event.EventPriority;
import org.bukkit.event.Listener;
import org.bukkit.event.entity.EntityDamageByEntityEvent;
import org.bukkit.persistence.PersistentDataType;
import org.bukkit.plugin.java.JavaPlugin;

/** Actualiza el guardia de secundaria existente al requisito aprobado para T3. */
public final class AstralNudillosCombat extends JavaPlugin implements Listener {
    public void onEnable() {
        getServer().getPluginManager().registerEvents(this, this);
        getServer().getScheduler().runTaskTimer(this, () -> {
            for (Player p : getServer().getOnlinePlayers())
                for (var item : p.getInventory().getContents()) actualizarFicha(item);
        }, 20, 20);
    }

    private void actualizarFicha(org.bukkit.inventory.ItemStack item) {
        if (item == null || !item.hasItemMeta()) return;
        var meta = item.getItemMeta();
        Integer nivel = null;
        for (String tipo : new String[]{"item", "armor"}) {
            var req = meta.getPersistentDataContainer().get(new NamespacedKey("auraskills", tipo+"_requirements"), PersistentDataType.TAG_CONTAINER);
            if (req != null) nivel = req.get(new NamespacedKey("auraskills", "fighting"), PersistentDataType.INTEGER);
            if (nivel != null) break;
        }
        if (nivel == null || meta.lore() == null) return;
        var lore = new java.util.ArrayList<>(meta.lore());
        String texto = "Requiere: Combate " + nivel;
        boolean cambia = false;
        for (int i = 0; i < lore.size(); i++) {
            String anterior = net.kyori.adventure.text.serializer.plain.PlainTextComponentSerializer.plainText().serialize(lore.get(i));
            if (anterior.startsWith("Requiere: Combate ") && !anterior.equals(texto)) {
                lore.set(i, net.kyori.adventure.text.Component.text(texto, net.kyori.adventure.text.format.NamedTextColor.RED)
                        .decoration(net.kyori.adventure.text.format.TextDecoration.ITALIC, false));
                cambia = true;
            }
        }
        if (cambia) { meta.lore(lore); item.setItemMeta(meta); }
    }

    @EventHandler(priority = EventPriority.LOWEST, ignoreCancelled = true)
    public void requisito(EntityDamageByEntityEvent event) {
        if (!(event.getDamager() instanceof Player player)) return;
        var item = player.getInventory().getItemInOffHand();
        if (!item.hasItemMeta() || !java.util.regex.Pattern.compile("[{,]\\s*id:\\s*\"guantes_meteoro\"")
                .matcher(item.getItemMeta().getAsComponentString()).find()) return;
        var req = item.getItemMeta().getPersistentDataContainer().get(
                new NamespacedKey("auraskills", "item_requirements"), PersistentDataType.TAG_CONTAINER);
        int necesario = req == null ? 22 : Math.max(22, req.getOrDefault(
                new NamespacedKey("auraskills", "fighting"), PersistentDataType.INTEGER, 22));
        var user = AuraSkillsApi.get().getUser(player.getUniqueId());
        if (user == null || user.getSkillLevel(Skills.FIGHTING) < necesario) {
            event.setCancelled(true);
            player.sendActionBar(net.kyori.adventure.text.Component.text(
                    "Necesitas Combate " + necesario + "; quita los Nudillos de Rubi de la secundaria.",
                    net.kyori.adventure.text.format.NamedTextColor.RED));
        }
    }
}
