package astral;

import dev.aurelium.auraskills.api.AuraSkillsApi;
import dev.aurelium.auraskills.api.skill.Skills;
import org.bukkit.entity.Player;
import org.bukkit.event.*;
import org.bukkit.event.entity.EntityDamageByEntityEvent;
import org.bukkit.plugin.java.JavaPlugin;

/** Delta independiente: no recompila ni sustituye clases de AstralDecor. */
public final class AstralNudillos extends JavaPlugin implements Listener {
    public void onEnable() {
        getServer().getPluginManager().registerEvents(this, this);
    }

    @EventHandler(priority = EventPriority.LOWEST, ignoreCancelled = true)
    public void glovesRequirement(EntityDamageByEntityEvent event) {
        if (!(event.getDamager() instanceof Player player)) return;
        var item = player.getInventory().getItemInOffHand();
        if (!item.hasItemMeta()) return;
        // El id Astral vive en custom_data, fuera del PDC de Bukkit.
        if (!java.util.regex.Pattern.compile("[{,]\\s*id:\\s*\"guantes_meteoro\"")
                .matcher(item.getItemMeta().getAsComponentString()).find()) return;
        int level = 0;
        try {
            var user = AuraSkillsApi.get().getUser(player.getUniqueId());
            if (user != null) level = user.getSkillLevel(Skills.FIGHTING);
        } catch (RuntimeException unavailable) {
            // Sin usuario cargado tampoco se permite evadir el requisito.
        }
        if (level < 16) {
            event.setCancelled(true);
            player.sendActionBar(net.kyori.adventure.text.Component.text(
                "Necesitas Combate 16; quita los Nudillos de Rubi de la secundaria.",
                net.kyori.adventure.text.format.NamedTextColor.RED));
        }
    }
}
