package astral;

import dev.aurelium.auraskills.api.AuraSkillsApi;
import dev.aurelium.auraskills.api.event.skill.DamageXpGainEvent;
import dev.aurelium.auraskills.api.event.skill.XpGainEvent;
import dev.aurelium.auraskills.api.skill.Skills;
import dev.aurelium.auraskills.api.stat.Stats;
import dev.aurelium.auraskills.api.stat.StatModifier;
import dev.aurelium.auraskills.bukkit.AuraSkills;
import org.bukkit.Bukkit;
import org.bukkit.attribute.Attribute;
import org.bukkit.command.*;
import org.bukkit.entity.Player;
import org.bukkit.event.*;
import org.bukkit.event.entity.EntityDamageEvent;
import org.bukkit.event.player.PlayerQuitEvent;
import org.bukkit.plugin.java.JavaPlugin;
import org.bukkit.scoreboard.Objective;

/** AuraSkills 2.4.0: conserva sus comprobaciones; lee el evento tras TODOS los MONITOR. */
public final class AstralDefensaXP extends JavaPlugin implements Listener {
    private static final String MOD = "astral_defensa_nivel";
    private Objective bonus;
    private boolean publico;
    private AuraSkills aura;

    @Override public void onEnable() {
        saveDefaultConfig();
        publico = getConfig().getBoolean("publico", false);
        aura = (AuraSkills) Bukkit.getPluginManager().getPlugin("AuraSkills");
        var board = Bukkit.getScoreboardManager().getMainScoreboard();
        bonus = board.getObjective("astral.dfn");
        if (bonus == null) bonus = board.registerNewObjective("astral.dfn", "dummy");
        Bukkit.getPluginManager().registerEvents(this, this);
        Bukkit.getScheduler().runTaskTimer(this, () -> Bukkit.getOnlinePlayers().forEach(this::sync), 1, 10);
    }

    private boolean activo(Player p) {
        return publico || p.getName().equalsIgnoreCase("ByTrainx");
    }

    public int defensa(int nivel) {
        int n = Math.max(0, nivel);
        return Math.min(n, 14) * getConfig().getInt("nivel.hasta-14", 1)
            + Math.max(0, n - 14) * getConfig().getInt("nivel.desde-15", 2);
    }

    public double xp(double dano, double max, double base) {
        if (!Double.isFinite(dano) || !Double.isFinite(max) || dano <= 0 || max <= 0) return 0;
        return base * Math.min(getConfig().getDouble("xp.tope", 20),
            dano / max * getConfig().getDouble("xp.escala", 20));
    }

    private void sync(Player p) {
        var u = AuraSkillsApi.get().getUser(p.getUniqueId());
        if (!u.isLoaded()) { bonus.getScore(p.getName()).setScore(0); return; }
        boolean on = activo(p) && Skills.DEFENSE.isEnabled() && u.hasSkillPermission(Skills.DEFENSE);
        int nivel = u.getSkillLevel(Skills.DEFENSE);
        bonus.getScore(p.getName()).setScore(on ? defensa(nivel) : 0);
        // Quitar SOLO toughness ganado por esta habilidad. Respeta nivel inicial, rewards
        // personalizados, equipo y otras habilidades; health queda intacto. No toca configs globales.
        double viejo = on ? aura.getRewardManager().getRewardTable(Skills.DEFENSE)
            .getStatLevels(nivel).getOrDefault(Stats.TOUGHNESS, 0.0) : 0;
        var mod = u.getStatModifier(MOD);
        if (viejo == 0) { if (mod != null) u.removeStatModifier(MOD); }
        else if (mod == null || mod.value() != -viejo) {
            var nuevo = new StatModifier(MOD, Stats.TOUGHNESS, -viejo);
            nuevo.setNonPersistent();
            u.addStatModifier(nuevo);
        }
    }

    @EventHandler(priority = EventPriority.HIGHEST, ignoreCancelled = true)
    public void alXp(XpGainEvent event) {
        if (!(event instanceof DamageXpGainEvent e) || !e.getSkill().equals(Skills.DEFENSE)
                || !(e.getOriginalEvent() instanceof EntityDamageEvent golpe)
                || !(golpe.getEntity() instanceof Player p) || !activo(p)) return;
        // Este evento solo existe si AuraSkills aprobo mundo, region, permiso, fuente,
        // escudo, cooldown, supervivencia y dano propio. No poner las fuentes globales a cero.
        e.setCancelled(true);
        if (golpe.getCause() == EntityDamageEvent.DamageCause.FALL) return;
        double vidaAntes = p.getHealth();
        double max = p.getAttribute(Attribute.MAX_HEALTH).getValue();
        double base = e.getSource().getXp();
        Bukkit.getScheduler().runTask(this, () -> {
            // Skript/MythicMobs pueden corregir el evento en un MONITOR posterior al de AuraSkills.
            double dano = golpe.getFinalDamage();
            if (golpe.isCancelled() || !p.isOnline() || p.isDead() || !activo(p)
                    || dano >= vidaAntes || !e.getUser().isLoaded()) return;
            double cantidad = xp(dano, max, base);
            if (cantidad > 0) e.getUser().addSkillXp(Skills.DEFENSE, cantidad, e.getSource());
            sync(p);
        });
    }

    @EventHandler public void salir(PlayerQuitEvent e) { limpiar(e.getPlayer()); }

    private void limpiar(Player p) {
        bonus.getScore(p.getName()).setScore(0);
        var u = AuraSkillsApi.get().getUser(p.getUniqueId());
        if (u.isLoaded() && u.getStatModifier(MOD) != null) u.removeStatModifier(MOD);
    }

    @Override public void onDisable() {
        if (bonus != null) Bukkit.getOnlinePlayers().forEach(this::limpiar);
    }

    @Override public boolean onCommand(CommandSender s, Command c, String label, String[] args) {
        if (!s.hasPermission("astral.defensaxp.admin")) return true;
        if (args.length == 2 && args[0].equalsIgnoreCase("publico")
                && (args[1].equalsIgnoreCase("si") || args[1].equalsIgnoreCase("no"))) {
            publico = args[1].equalsIgnoreCase("si");
            getConfig().set("publico", publico); saveConfig();
            Bukkit.getOnlinePlayers().forEach(this::sync);
        } else if (args.length > 0) {
            s.sendMessage("Uso: /defensaxp [publico si|no]"); return true;
        }
        s.sendMessage("Defensa proporcional y por nivel: " + (publico ? "PUBLICO" : "solo ByTrainx"));
        s.sendMessage("Los golpes fuertes dan mas XP de Defensa.");
        s.sendMessage("Cada nivel de Defensa suma Defensa (+1, y +2 desde el 15).");
        return true;
    }
}
