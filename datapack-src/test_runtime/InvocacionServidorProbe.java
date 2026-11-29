package astraltest;

import dev.aurelium.auraskills.api.AuraSkillsApi;
import dev.aurelium.auraskills.api.skill.Skills;
import org.bukkit.*;
import org.bukkit.attribute.Attribute;
import org.bukkit.block.BlockFace;
import org.bukkit.entity.*;
import org.bukkit.event.*;
import org.bukkit.event.block.Action;
import org.bukkit.event.entity.EntityDamageByEntityEvent;
import org.bukkit.event.entity.EntityTargetLivingEntityEvent;
import org.bukkit.event.player.PlayerInteractEvent;
import org.bukkit.event.player.PlayerJoinEvent;
import org.bukkit.inventory.EquipmentSlot;
import org.bukkit.inventory.ItemStack;
import org.bukkit.plugin.java.JavaPlugin;
import java.util.*;

/** Survival real: libro T3, zombis T3/T4, sin alterar vida, IA ni objetivos de la invocacion. */
public final class InvocacionServidorProbe extends JavaPlugin implements Listener {
    private int pasos, fallas;
    private boolean cancelarAntes, sintetico;
    @EventHandler(priority=EventPriority.LOW)
    public void proteccionDano(EntityDamageByEntityEvent e) {
        if (cancelarAntes) e.setCancelled(true);
    }
    @EventHandler(priority=EventPriority.LOW)
    public void proteccionObjetivo(EntityTargetLivingEntityEvent e) {
        if (cancelarAntes) e.setCancelled(true);
    }
    private final Map<UUID, Integer> dados = new HashMap<>(), recibidos = new HashMap<>();
    private void ok(boolean valor, String mensaje) {
        pasos++; if (!valor) fallas++;
        getLogger().info("INV " + (valor ? "PASS " : "FAIL ") + mensaje);
    }
    public void onEnable() { Bukkit.getPluginManager().registerEvents(this, this); }
    private void cmd(String texto) { Bukkit.dispatchCommand(Bukkit.getConsoleSender(), texto); }
    @EventHandler(priority=EventPriority.MONITOR)
    public void dano(EntityDamageByEntityEvent e) {
        if (sintetico) return;
        if (!e.getDamager().getScoreboardTags().contains("astral.invocacion")
                && !e.getEntity().getScoreboardTags().contains("astral.invocacion")) return;
        getLogger().info("INV golpe " + e.getDamager().getType() + " -> " + e.getEntity().getType()
                + " cancelado=" + e.isCancelled() + " final=" + e.getFinalDamage());
        if (!e.isCancelled() && e.getFinalDamage()>0) {
            if(e.getDamager().getScoreboardTags().contains("astral.invocacion"))
                ok(Math.abs(e.getDamage()-3833)<.1,"golpe base T3 conserva 3833 (antes de armadura vanilla)");
            dados.merge(e.getEntity().getUniqueId(), 1, Integer::sum);
            recibidos.merge(e.getDamager().getUniqueId(), 1, Integer::sum);
            if(e.getEntity() instanceof LivingEntity le) {
                double vida=le.getHealth();
                Bukkit.getScheduler().runTask(this, () -> {
                    ok(le.isDead() || le.getHealth()<vida,
                            "cada golpe aceptado reduce vida real: "+e.getDamager().getType()+" -> "+le.getType());
                    if(!le.isDead() && le.getScoreboardTags().contains("astral.invocacion")) {
                        String hp=java.text.NumberFormat.getIntegerInstance(Locale.GERMANY).format(Math.ceil(le.getHealth()));
                        ok(le.getPassengers().stream().anyMatch(x -> x instanceof TextDisplay td && plano(td.text()).contains("❤ "+hp+" / 600")),
                                "cartel de invocacion muestra vida real despues del golpe");
                    }
                });
            }
        }
    }
    @EventHandler public void entrar(PlayerJoinEvent evento) {
        if(!evento.getPlayer().getName().equals("InvProbe"))return;
        Bukkit.getScheduler().runTaskLater(this, () -> escenario(evento.getPlayer(), 3), 80);
    }
    private void escenario(Player p, int tier) {
        World w = Bukkit.getWorld("world");
        if(tier==3) for(String nombre:List.of("AstralDecor","AstralClases","AstralProgression","AstralMesa",
                "AstralParty","AstralJefesInmunes","AstralTamanos","MythicMobs","BetterModel","GriefPrevention"))
            ok(Bukkit.getPluginManager().isPluginEnabled(nombre),nombre+" habilitado en la reproduccion");
        w.setGameRule(GameRule.DO_MOB_SPAWNING, false); w.setTime(18000); w.setDifficulty(Difficulty.NORMAL);
        for (LivingEntity e : w.getLivingEntities()) if (!(e instanceof Player)) e.remove();
        p.teleport(new Location(w, 40.5, -60, 40.5)); p.setGameMode(GameMode.SURVIVAL);
        p.setInvulnerable(true);
        var user = AuraSkillsApi.get().getUser(p.getUniqueId());
        user.setSkillLevel(Skills.SORCERY, 100); user.setMana(100000);
        try {
            var plugin = Bukkit.getPluginManager().getPlugin("AstralClases");
            var campo = plugin.getClass().getDeclaredField("invCdHasta"); campo.setAccessible(true);
            ((Map<?,?>) campo.get(plugin)).clear();
        } catch (ReflectiveOperationException ex) { throw new RuntimeException(ex); }
        p.getInventory().clear(); cmd("loot give " + p.getName() + " loot astral:item/libro_invocador_3");
        ItemStack libro = p.getInventory().getItemInMainHand();
        Bukkit.getPluginManager().callEvent(new PlayerInteractEvent(p, Action.RIGHT_CLICK_AIR, libro, null, BlockFace.SELF, EquipmentSlot.HAND));
        List<LivingEntity> invs = w.getLivingEntities().stream().filter(e -> e.getScoreboardTags().contains("astral.invocacion")).toList();
        ok(invs.size()==2, "libro T3 crea dos cuerpos");
        if (invs.isEmpty()) { fin(); return; }
        LivingEntity inv = invs.getFirst();
        ok(inv.getHealth()==600 && !inv.isInvulnerable(), "T3 tiene 600 de vida vulnerable");
        ok(!inv.isCustomNameVisible() && inv.getPassengers().stream().filter(e -> e instanceof TextDisplay).count()==1,
                "un solo cartel por cuerpo (sin nombre duplicado por AstralDecor)");
        protecciones(p, w, inv);
        Zombie z = w.spawn(inv.getLocation().add(0,0,1.3), Zombie.class, mob -> {
            mob.setShouldBurnInDay(false);
            mob.addScoreboardTag("astral.seen"); mob.addScoreboardTag("astral.mt"+tier);
            mob.getAttribute(Attribute.MAX_HEALTH).setBaseValue(tier==3 ? 11000 : 55000);
            mob.setHealth(tier==3 ? 11000 : 55000);
            mob.getAttribute(Attribute.KNOCKBACK_RESISTANCE).setBaseValue(1);
        });
        cmd("scoreboard players set #mt astral.tmp "+tier);
        cmd("execute as "+z.getUniqueId()+" run function astral:mob/nombre");
        String nombreInicial=plano(z.customName());
        double inicial = z.getHealth();
        Bukkit.getScheduler().runTaskLater(this, () -> {
            ok(z.isDead() || z.getHealth()<inicial, "invocacion baja vida real de zombi T"+tier);
            ok(dados.getOrDefault(z.getUniqueId(),0)>0, "hay evento de dano saliente T"+tier);
            ok(recibidos.getOrDefault(z.getUniqueId(),0)>0, "zombi T"+tier+" devuelve golpes sin setTarget");
            ok(invs.stream().anyMatch(e -> e.isDead() || e.getHealth()<600), "baja vida de invocacion contra T"+tier);
            if(!z.isDead())ok(!plano(z.customName()).equals(nombreInicial),"nombre del zombi actualiza la vida visible");
            getLogger().info("INV estado z="+z.getHealth()+" objetivo="+z.getTarget()+" inv="+inv.getHealth());
            for (LivingEntity e : invs) e.remove(); z.remove();
            if (tier==3) escenario(p,4); else fin();
        },120);
    }
    private String plano(net.kyori.adventure.text.Component c) {
        return c==null?"":net.kyori.adventure.text.serializer.plain.PlainTextComponentSerializer.plainText().serialize(c);
    }
    private void protecciones(Player p, World w, LivingEntity inv) {
        Zombie uno=w.spawn(p.getLocation().add(20,0,0),Zombie.class);
        Zombie dos=w.spawn(p.getLocation().add(21,0,0),Zombie.class);
        double vida=dos.getHealth(); dos.damage(5,uno);
        ok(dos.getHealth()==vida,"mobs comunes siguen sin lastimarse");
        var objetivo=new org.bukkit.event.entity.EntityTargetLivingEntityEvent(uno,dos,
                org.bukkit.event.entity.EntityTargetEvent.TargetReason.CUSTOM);
        Bukkit.getPluginManager().callEvent(objetivo);
        ok(objetivo.isCancelled(),"mobs comunes siguen sin elegirse como objetivo");
        // Simula una proteccion previa a NORMAL, sin modificar claims/config del servidor.
        cancelarAntes=true;
        try {
            for (Mob a : List.of((Mob) inv, uno)) {
                LivingEntity b = a==inv ? uno : inv;
                var golpe = new EntityDamageByEntityEvent(a,b,
                        org.bukkit.event.entity.EntityDamageEvent.DamageCause.ENTITY_ATTACK,5);
                Bukkit.getPluginManager().callEvent(golpe);
                ok(golpe.isCancelled(),"cancelacion previa de dano se conserva en ambas direcciones");
                var target = new EntityTargetLivingEntityEvent(a,b,
                        org.bukkit.event.entity.EntityTargetEvent.TargetReason.CUSTOM);
                Bukkit.getPluginManager().callEvent(target);
                ok(target.isCancelled(),"cancelacion previa de objetivo se conserva en ambas direcciones");
            }
        } finally { cancelarAntes=false; }
        Arrow flecha=w.spawn(uno.getLocation(),Arrow.class);
        flecha.setShooter(uno);
        var proyectil=new EntityDamageByEntityEvent(flecha,inv,
                org.bukkit.event.entity.EntityDamageEvent.DamageCause.PROJECTILE,5);
        sintetico=true;
        try { Bukkit.getPluginManager().callEvent(proyectil); } finally { sintetico=false; }
        ok(!proyectil.isCancelled(),"proyectil de enemigo puede danar invocacion");
        flecha.remove();
        try {
            var plugin=Bukkit.getPluginManager().getPlugin("AstralClases");
            var campo=plugin.getClass().getDeclaredField("cancelacionPrevia");
            campo.setAccessible(true);
            ok(((Map<?,?>)campo.get(plugin)).isEmpty(),"MONITOR limpia eventos registrados");
        } catch (NoSuchFieldException ex) {
            ok(false,"version anterior sin seguimiento de cancelaciones");
        } catch (ReflectiveOperationException ex) { throw new RuntimeException(ex); }
        Wolf mascota=w.spawn(p.getLocation().add(0,0,3),Wolf.class);
        mascota.setOwner(p); mascota.addScoreboardTag("astral.mt3");
        double vidaInv=inv.getHealth(), vidaPet=mascota.getHealth();
        inv.damage(5,mascota); mascota.damage(5,inv);
        ok(inv.getHealth()==vidaInv && mascota.getHealth()==vidaPet,"mascota e invocacion no se lastiman");
        for(Mob a:List.of((Mob)inv,mascota)) {
            LivingEntity b=a==inv?mascota:inv;
            var evento=new org.bukkit.event.entity.EntityTargetLivingEntityEvent(a,b,
                    org.bukkit.event.entity.EntityTargetEvent.TargetReason.CUSTOM);
            Bukkit.getPluginManager().callEvent(evento);
            ok(evento.isCancelled(),"mascota e invocacion no se eligen como objetivo");
        }
        p.setInvulnerable(false);
        double vidaPlayer=p.getHealth(); p.damage(5,inv); inv.damage(5,p);
        ok(p.getHealth()==vidaPlayer && inv.getHealth()==vidaInv,"dueno e invocacion no se lastiman");
        p.setInvulnerable(true);
        Player otro=Bukkit.getPlayerExact("InvFriend");
        ok(otro!=null,"segundo jugador conectado");
        if(otro!=null) {
            otro.teleport(p.getLocation()); otro.setInvulnerable(false);
            double hp=otro.getHealth(); otro.damage(5,inv); inv.damage(5,otro);
            ok(otro.getHealth()==hp && inv.getHealth()==vidaInv,"otro jugador e invocacion no se lastiman");
            otro.setGameMode(GameMode.SPECTATOR);
        }
        uno.remove();dos.remove();mascota.remove();
    }
    private void fin() {
        getLogger().info("INV RESULT pasos="+pasos+" failures="+fallas);
        Bukkit.getScheduler().runTaskLater(this, Bukkit::shutdown, 20);
    }
}
