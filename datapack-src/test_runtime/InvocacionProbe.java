package astraltest;

import dev.aurelium.auraskills.api.AuraSkillsApi;
import dev.aurelium.auraskills.api.skill.Skills;
import org.bukkit.*;
import org.bukkit.attribute.Attribute;
import org.bukkit.block.BlockFace;
import org.bukkit.entity.*;
import org.bukkit.event.EventHandler;
import org.bukkit.event.EventPriority;
import org.bukkit.event.Listener;
import org.bukkit.event.block.Action;
import org.bukkit.event.entity.EntityDamageByEntityEvent;
import org.bukkit.event.player.PlayerInteractEvent;
import org.bukkit.event.player.PlayerJoinEvent;
import org.bukkit.inventory.EquipmentSlot;
import org.bukkit.inventory.ItemStack;
import org.bukkit.plugin.java.JavaPlugin;

import java.util.ArrayList;
import java.util.List;

/** Ensayo de la invocacion del 26/11 (tools/probar_invocacion_paper.py), con AstralProgression cargado:
 *  no es invulnerable, vida 220 / golpe 167 en T1, aguanta 3 golpes, pega sin doble golpe, va al enemigo
 *  mas cercano, dura 30 s y el libro muestra los numeros nuevos. Imprime "INV PASS/FAIL ..." e "INV RESULT". */
public final class InvocacionProbe extends JavaPlugin implements Listener {
    private final List<String> fallas = new ArrayList<>();
    private int pasos;
    private final List<Double> recibidos = new ArrayList<>();
    private final List<Long> golpesDados = new ArrayList<>();
    private final List<Double> danosDados = new ArrayList<>();
    private final java.util.Map<java.util.UUID, Integer> impactos = new java.util.HashMap<>();

    @Override public void onEnable() { getServer().getPluginManager().registerEvents(this, this); }

    private void ok(boolean c, String s) {
        pasos++;
        getLogger().info("INV " + (c ? "PASS " : "FAIL ") + s);
        if (!c) fallas.add(s);
    }

    private void cmd(String s) { Bukkit.dispatchCommand(Bukkit.getConsoleSender(), s); }

    private LivingEntity invocacion(World w) {
        for (Entity e : w.getEntities())
            if (e.isValid() && e.getScoreboardTags().contains("astral.invocacion") && e instanceof LivingEntity le && !le.isDead()) return le;
        return null;
    }

    @EventHandler(priority = EventPriority.MONITOR, ignoreCancelled = true)
    public void golpes(EntityDamageByEntityEvent e) {
        if (e.getEntity().getScoreboardTags().contains("astral.invocacion")) recibidos.add(e.getFinalDamage());
        if (e.getDamager().getScoreboardTags().contains("astral.invocacion")) {
            if (e.getFinalDamage() > 0) impactos.merge(e.getEntity().getUniqueId(), 1, Integer::sum);
            golpesDados.add(System.currentTimeMillis());
            danosDados.add(e.getFinalDamage());
        }
    }

    @EventHandler
    public void alEntrar(PlayerJoinEvent e) {
        Player p = e.getPlayer();
        Bukkit.getScheduler().runTaskLater(this, () -> paso1(p), 60);
    }

    private Zombie husk(World w, Location l, double ataque) {
        return w.spawn(l, Zombie.class, x -> {
            x.setShouldBurnInDay(false);
            x.addScoreboardTag("astral.mt1");
            x.addScoreboardTag("astral.seen");
            x.getAttribute(Attribute.MAX_HEALTH).setBaseValue(50000); x.setHealth(50000);
            x.getAttribute(Attribute.MOVEMENT_SPEED).setBaseValue(0);
            x.getAttribute(Attribute.ATTACK_DAMAGE).setBaseValue(ataque);
        });
    }

    private void paso1(Player p) {
        ok(Bukkit.getPluginManager().isPluginEnabled("AstralProgression"), "AstralProgression habilitado");
        ok(Bukkit.getPluginManager().isPluginEnabled("AstralNudillos"), "guardia de Combat habilitado");
        World w = new WorldCreator("bosque").type(WorldType.FLAT).generateStructures(false).createWorld();
        w.setSpawnFlags(false, false);
        w.setGameRule(GameRule.DO_MOB_SPAWNING, false);
        w.setGameRule(GameRule.MOB_GRIEFING, false);
        limpiar(w);
        w.setTime(6000);
        w.setDifficulty(Difficulty.EASY);
        p.teleport(new Location(w, 0.5, -60, 0.5));
        p.setGameMode(GameMode.SURVIVAL);
        var max = p.getAttribute(Attribute.MAX_HEALTH);
        max.setBaseValue(1000000); p.setHealth(1000000);
        var u = AuraSkillsApi.get().getUser(p.getUniqueId());
        u.setSkillLevel(Skills.SORCERY, 60);
        Bukkit.getScheduler().runTaskLater(this, () -> {
            AuraSkillsApi.get().getUser(p.getUniqueId()).setMana(100000);
            p.getInventory().clear();
            probarNudillos(p, w);
            p.getInventory().clear();
            probarMigracion(p);
            AuraSkillsApi.get().getUser(p.getUniqueId()).setMana(100000);
            cmd("loot give " + p.getName() + " loot astral:item/libro_invocador_1");
            ItemStack libro = null;
            for (ItemStack it : p.getInventory().getContents())
                if (it != null && it.hasItemMeta() && it.getItemMeta().getPersistentDataContainer().getKeys().stream()
                        .anyMatch(k -> k.getKey().equals("clase_arma"))) libro = it;
            ok(libro != null, "libro de invocador entregado");
            if (libro == null) { fin(); return; }
            p.getInventory().setItemInMainHand(libro);
            Bukkit.getPluginManager().callEvent(new PlayerInteractEvent(p, Action.RIGHT_CLICK_AIR, libro, null, BlockFace.SELF, EquipmentSlot.HAND));
            Bukkit.getScheduler().runTaskLater(this, () -> paso2(p, w), 30);
        }, 40);
    }

    private void probarNudillos(Player p, World w) {
        cmd("loot give " + p.getName() + " loot astral:item/guantes_meteoro");
        ItemStack guantes = null;
        for (ItemStack it : p.getInventory().getContents())
            if (it != null && it.hasItemMeta() && it.getItemMeta().getAsComponentString().contains("guantes_meteoro")) guantes = it;
        ok(guantes != null, "Nudillos T3 entregados para limite Combat");
        if (guantes == null) return;
        p.getInventory().clear(); p.getInventory().setItemInOffHand(guantes);
        Zombie objetivo = husk(w, p.getLocation().clone().add(5, 0, 0), 3);
        objetivo.setAI(false);
        var user = AuraSkillsApi.get().getUser(p.getUniqueId());
        double vida = objetivo.getHealth();
        user.setSkillLevel(Skills.FIGHTING, 21);
        objetivo.damage(10, p);
        ok(objetivo.getHealth() == vida, "Nudillos T3 bloqueados en Combat 21");
        user.setSkillLevel(Skills.FIGHTING, 22); objetivo.setNoDamageTicks(0);
        objetivo.damage(10, p);
        ok(objetivo.getHealth() < vida, "Nudillos T3 habilitados en Combat 22");
        objetivo.remove(); p.getInventory().setItemInOffHand(new ItemStack(Material.AIR));
    }

    private void probarMigracion(Player p) {
        cmd("loot give " + p.getName() + " loot astral:item/espada_3");
        ItemStack espada = p.getInventory().getItemInMainHand();
        var meta = espada.getItemMeta();
        meta.getPersistentDataContainer().set(new NamespacedKey("probe", "gema"), org.bukkit.persistence.PersistentDataType.STRING, "conservar");
        meta.addEnchant(org.bukkit.enchantments.Enchantment.SHARPNESS, 3, true);
        ((org.bukkit.inventory.meta.Damageable) meta).setDamage(5);
        meta.displayName(net.kyori.adventure.text.Component.text("Mi espada"));
        var loreViejo = new java.util.ArrayList<>(meta.lore());
        for (int i = 0; i < loreViejo.size(); i++)
            if (net.kyori.adventure.text.serializer.plain.PlainTextComponentSerializer.plainText().serialize(loreViejo.get(i)).startsWith("Requiere: Combate "))
                loreViejo.set(i, net.kyori.adventure.text.Component.text("Requiere: Combate 20"));
        meta.lore(loreViejo);
        meta.addAttributeModifier(Attribute.ATTACK_DAMAGE, new org.bukkit.attribute.AttributeModifier(
                new NamespacedKey("probe", "conservar"), .123, org.bukkit.attribute.AttributeModifier.Operation.ADD_NUMBER));
        espada.setItemMeta(meta); p.getInventory().setItemInOffHand(espada);
        p.getInventory().setItemInMainHand(new ItemStack(Material.AIR));
        cmd("item modify entity " + p.getName() + " weapon.offhand {function:\"minecraft:set_custom_data\",tag:\"{astral:{v:31}}\"}");
        cmd("execute as " + p.getName() + " run function astral:upgrade/slot/weapon_offhand");
        var actualizado = p.getInventory().getItemInOffHand().getItemMeta();
        ok("conservar".equals(actualizado.getPersistentDataContainer().get(new NamespacedKey("probe", "gema"), org.bukkit.persistence.PersistentDataType.STRING)), "migracion conserva gema/PDC");
        ok(actualizado.getEnchantLevel(org.bukkit.enchantments.Enchantment.SHARPNESS) == 3, "migracion conserva encantamientos");
        ok(((org.bukkit.inventory.meta.Damageable) actualizado).getDamage() == 5 && actualizado.hasDisplayName(), "migracion conserva desgaste y nombre");
        ok(actualizado.getAttributeModifiers(Attribute.ATTACK_DAMAGE).stream().anyMatch(a -> a.getKey().getNamespace().equals("probe")), "migracion conserva modificadores ajenos");
        var req = actualizado.getPersistentDataContainer().get(new NamespacedKey("auraskills", "item_requirements"), org.bukkit.persistence.PersistentDataType.TAG_CONTAINER);
        ok(req != null && req.getOrDefault(new NamespacedKey("auraskills", "fighting"), org.bukkit.persistence.PersistentDataType.INTEGER, 0) == 22, "migracion aplica Combat 22");
        Bukkit.getScheduler().runTaskLater(this, () -> {
            String lore = p.getInventory().getItemInOffHand().lore().toString();
            ok(lore.contains("Combate 22"), "ficha de equipo existente indica Combat 22");
            p.getInventory().setItemInOffHand(new ItemStack(Material.AIR));
        }, 25);
    }

    private void paso2(Player p, World w) {
        LivingEntity yo = invocacion(w);
        ok(yo != null, "aparecio la invocacion");
        if (yo == null) { fin(); return; }
        ok(!yo.isInvulnerable(), "no es invulnerable (AstralProgression ya no la toma por mascota)");
        double vida = yo.getAttribute(Attribute.MAX_HEALTH).getValue();
        double ataque = yo.getAttribute(Attribute.ATTACK_DAMAGE).getValue();
        ok(Math.abs(vida - 220) < 1, "vida T1 = 220: " + vida);
        ok(Math.abs(ataque - 167) < 1, "golpe T1 = 167: " + ataque);
        var plano = net.kyori.adventure.text.serializer.plain.PlainTextComponentSerializer.plainText();
        String lore = String.join(" | ", p.getInventory().getItemInMainHand().lore().stream().map(plano::serialize).toList());
        getLogger().info("INV lore: " + lore);
        ok(lore.contains("por 30 s") && lore.contains("220 de vida") && lore.contains("167 de dano"), "libro con numeros nuevos");
        long t0 = System.currentTimeMillis();
        // A los 20 s sigue (antes duraba 20). Sin mobs cerca.
        Bukkit.getScheduler().runTaskLater(this, () -> {
            LivingEntity y = invocacion(w);
            ok(y != null, "sigue viva a los ~21 s");
            if (y == null) { fin(); return; }
            Location c = y.getLocation();
            limpiar(w);
            // Enemigo lejos primero; despues uno pegado: tiene que cambiar al mas cercano.
            // Los dos a la vez: el lejano como objetivo actual y uno pegado; tiene que pasarse al pegado.
            Zombie lejos = husk(w, c.clone().add(7, 0, 0), 3);
            Zombie cerca = husk(w, c.clone().add(0, 0, 1.4), 20);   // pega fuerte: el tope de 1/3,5 la protege
            lejos.customName(net.kyori.adventure.text.Component.text("lejos"));
            cerca.customName(net.kyori.adventure.text.Component.text("cerca"));
            ((Mob) y).setTarget(lejos);
            cerca.setTarget((Mob) y);
            Bukkit.getScheduler().runTaskLater(this, () -> {
                var t = ((Mob) y).getTarget();
                ok(cerca.equals(t), "cambio al enemigo mas cercano: " + (t == null ? "nada" : t.getName()));
            }, 15);
            Bukkit.getScheduler().runTaskLater(this, () -> paso3(w, y, cerca, lejos, t0), 120);
        }, 400);
    }

    private void paso3(World w, LivingEntity y, Zombie cerca, Zombie lejos, long t0) {
        getLogger().info("INV recibidos: " + recibidos + " dados: " + danosDados);
        ok(!recibidos.isEmpty(), "los mobs le pegan (" + recibidos.size() + " golpes)");
        double tope = 220 / 3.5 + 0.5;
        ok(recibidos.stream().allMatch(x -> x <= tope), "ningun golpe de su tier pasa 1/3,5 de la vida");
        ok(!danosDados.isEmpty() && danosDados.stream().anyMatch(x -> x > 150), "pega con ~167 (159 por la armadura natural del husk) (" + danosDados.size() + " golpes)");
        boolean sinDoble = true;
        for (int i = 1; i < golpesDados.size(); i++) if (golpesDados.get(i) - golpesDados.get(i - 1) < 800) sinDoble = false;
        ok(sinDoble, "sin doble golpe");
        cerca.remove(); lejos.remove();
        long falta = 31000 - (System.currentTimeMillis() - t0);
        Bukkit.getScheduler().runTaskLater(this, () -> {
            ok(invocacion(w) == null, "se va al terminar los 30 s");
            matriz(Bukkit.getOnlinePlayers().iterator().next(), 0);
        }, Math.max(20, falta / 50));
    }

    // Sin setTarget artificial: la invocacion debe elegir al zombi y el zombi devolverle golpes.
    private void matriz(Player p, int i) {
        String[] tipos = {"SKELETON", "SPIDER", "CREEPER", "ENDERMAN", "astral_esq_guardian", "astral_mapache", "astral_esq_arquero"};
        if (i == 4 + tipos.length * 4) { fin(); return; }
        String mundo = i < 4 ? (i < 2 ? "world" : "bosque") : (i < 4 + tipos.length * 2 ? "world" : "bosque");
        GameMode[] modos = {GameMode.SURVIVAL, GameMode.CREATIVE};
        GameMode modo = i < 4 ? modos[i % 2] : modos[((i - 4) / tipos.length) % 2];
        String tipo = i < 4 ? "ZOMBIE" : tipos[(i - 4) % tipos.length];
        World w = Bukkit.getWorld(mundo);
        w.setGameRule(GameRule.MOB_GRIEFING, false);
        p.teleport(new Location(w, 30.5, -60, 30.5));
        p.setGameMode(modo);
        p.setInvulnerable(true); // La matriz mide combate entre mobs, sin perder al dueno del ensayo.
        limpiar(w);
        try {
            var plugin = Bukkit.getPluginManager().getPlugin("AstralClases");
            var campo = plugin.getClass().getDeclaredField("invCdHasta");
            campo.setAccessible(true);
            ((java.util.Map<?, ?>) campo.get(plugin)).clear();
        } catch (ReflectiveOperationException ex) { throw new RuntimeException(ex); }
        AuraSkillsApi.get().getUser(p.getUniqueId()).setMana(100000);
        ItemStack libro = p.getInventory().getItemInMainHand();
        Bukkit.getPluginManager().callEvent(new PlayerInteractEvent(p, Action.RIGHT_CLICK_AIR, libro, null, BlockFace.SELF, EquipmentSlot.HAND));
        LivingEntity y = invocacion(w);
        ok(y != null, "invoca en " + mundo + " / " + modo);
        if (y == null) { matriz(p, i + 1); return; }
        // Esta matriz aisla la IA: ambos bandos sobreviven lo suficiente para responder.
        // La vida real T1 y su presupuesto de golpes ya se comprobaron arriba sin modificarla.
        y.getAttribute(Attribute.MAX_HEALTH).setBaseValue(10000); y.setHealth(10000);
        var invMythic = io.lumine.mythic.bukkit.MythicBukkit.inst().getMobManager().getActiveMob(y.getUniqueId());
        invMythic.ifPresent(am -> {
            am.getStatRegistry().putBaseValue(io.lumine.mythic.core.skills.stats.Stats.HEALTH, 10000);
            am.getStatRegistry().updateDirtyStats();
        });
        y.setHealth(10000);
        y.getAttribute(Attribute.KNOCKBACK_RESISTANCE).setBaseValue(1);
        Location sitio = y.getLocation().clone().add(0, 0, 1.3);
        LivingEntity z;
        if (tipo.startsWith("astral_")) {
            z = (LivingEntity) io.lumine.mythic.bukkit.MythicBukkit.inst().getMobManager().spawnMob(tipo, sitio).getEntity().getBukkitEntity();
        } else if (tipo.equals("ZOMBIE")) z = husk(w, sitio, 3);
        else z = (LivingEntity) w.spawnEntity(sitio, EntityType.valueOf(tipo));
        // Mapache ejecuta mob/roll al aparecer: quitar su tier aleatorio antes de fijar el ensayo T1.
        for (int t = 1; t <= 10; t++) {
            z.removeScoreboardTag("astral.mt" + t);
            z.removeScoreboardTag("astral.jm" + t);
        }
        z.addScoreboardTag("astral.seen"); z.addScoreboardTag("astral.mt1");
        z.getAttribute(Attribute.MAX_HEALTH).setBaseValue(50000); z.setHealth(50000);
        var enemigoMythic = io.lumine.mythic.bukkit.MythicBukkit.inst().getMobManager().getActiveMob(z.getUniqueId());
        enemigoMythic.ifPresent(am -> {
            am.getStatRegistry().putBaseValue(io.lumine.mythic.core.skills.stats.Stats.HEALTH, 50000);
            am.getStatRegistry().updateDirtyStats();
        });
        z.setHealth(50000);
        z.getAttribute(Attribute.MOVEMENT_SPEED).setBaseValue(.25);
        if (z.getAttribute(Attribute.ATTACK_DAMAGE) != null) z.getAttribute(Attribute.ATTACK_DAMAGE).setBaseValue(3);
        if (z instanceof Skeleton s) s.setShouldBurnInDay(false);
        z.getAttribute(Attribute.KNOCKBACK_RESISTANCE).setBaseValue(1);
        double vida = y.getHealth(), vidaZ = z.getHealth();
        int golpesAntes = golpesDados.size();
        Runnable comprobar = new Runnable() {
            int ticks;
            public void run() {
                ticks += 20;
                boolean da = impactos.getOrDefault(z.getUniqueId(), 0) > 0;
                boolean recibe = y.isDead() || y.getHealth() < vida;
                if ((!da || !recibe) && ticks < 120) {
                    Bukkit.getScheduler().runTaskLater(InvocacionProbe.this, this, 20); return;
                }
                getLogger().info("INV objetivo " + tipo + "=" + (z instanceof Mob m && m.getTarget() != null ? m.getTarget().getType() : "nada")
                        + " distancia=" + z.getLocation().distance(y.getLocation()) + " vidaInv=" + y.getHealth());
                if (!da) getLogger().info("INV diagnostico enemigo: hp="+z.getHealth()+" inicial="+vidaZ+" AI="+z.hasAI()+" invulnerable="+z.isInvulnerable()
                        +" tags="+z.getScoreboardTags()+" invTarget="+((Mob)y).getTarget()+" vision="+y.hasLineOfSight(z)+" dano="+y.getAttribute(Attribute.ATTACK_DAMAGE).getValue());
                ok(da, "ataca " + tipo + " sin forzar objetivo: " + mundo + " / " + modo);
                ok(recibe, "recibe dano de " + tipo + ": " + mundo + " / " + modo);
                z.remove(); y.remove();
                Bukkit.getScheduler().runTaskLater(InvocacionProbe.this, () -> matriz(p, i + 1), 1);
            }
        };
        Bukkit.getScheduler().runTaskLater(this, comprobar, 20);
    }

    /** Saca mobs que aparecieron solos (slimes del mundo plano); deja jugadores, la invocacion y los husks de prueba. */
    private void limpiar(World w) {
        for (LivingEntity e : w.getLivingEntities())
            if (!(e instanceof Player) && !(e instanceof Husk) && !e.getScoreboardTags().contains("astral.invocacion")) e.remove();
    }

    private void fin() {
        getLogger().info("INV RESULT pasos=" + pasos + " failures=" + fallas.size() + " " + fallas);
        Bukkit.getScheduler().runTaskLater(this, Bukkit::shutdown, 20);
    }
}
