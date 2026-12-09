package astraltest;

import java.util.*;
import java.util.concurrent.ConcurrentHashMap;
import net.kyori.adventure.text.serializer.plain.PlainTextComponentSerializer;
import org.bukkit.*;
import org.bukkit.attribute.Attribute;
import org.bukkit.command.*;
import org.bukkit.entity.*;
import org.bukkit.plugin.java.JavaPlugin;
import org.bukkit.craftbukkit.CraftServer;
import org.bukkit.craftbukkit.CraftWorld;
import net.minecraft.server.level.*;
import net.minecraft.server.network.*;
import net.minecraft.network.*;
import net.minecraft.network.protocol.PacketFlow;
import net.minecraft.network.protocol.game.*;
import com.mojang.authlib.GameProfile;
import io.lumine.mythic.bukkit.MythicBukkit;
import kr.toxicity.model.api.BetterModel;
import kr.toxicity.model.api.bukkit.platform.BukkitAdapter;
import kr.toxicity.model.api.event.CreateEntityTrackerEvent;

/** Ensayo aislado local (no instalar en produccion):
 *  1) Escala final sincronica al nacer == a los 6 s (CreateEntityTrackerEvent en Server thread, ajustados 0->0)
 *     para Forja, Bosque, Tumba, Cumbre, Minas, Nave, Infinita, Ancestrales y Cazas E4.
 *  2) Dos clientes NMS simulados (Matute_85 presente desde el spawn + ByTrainx llegando despues): mismos paquetes
 *     Vector3f de escala por hueso en Forja y tambien tras un cambio dinamico de escala (AstralTamanos 1.4.0).
 *  3) Ayudantes del Santuario (T5 normal y T10 renacida) y Minis: [T#] Nombre ❤ vida, astral.hpname,
 *     actualizacion de vida al pegarles, sin cambiar vida ni dano.
 */
public final class JefeForjaProbe extends JavaPlugin {
    int checks, failures;
    final Map<UUID, Boolean> createdSync = new ConcurrentHashMap<>();
    final Map<UUID, Double> createdAttrScale = new ConcurrentHashMap<>();
    final Map<String, Map<Integer, float[]>> lastScaleByPlayer = new ConcurrentHashMap<>();
    final Map<String, Integer> removeCount = new ConcurrentHashMap<>();
    Player matute, trainx;

    int fieldInt(String name) throws Exception {
        var plugin = Bukkit.getPluginManager().getPlugin("AstralTamanos");
        var f = plugin.getClass().getDeclaredField(name);
        f.setAccessible(true);
        return f.getInt(plugin);
    }

    void check(boolean ok, String detail) {
        checks++;
        if (!ok) failures++;
        getLogger().info("FORJA_PROBE " + (ok ? "PASS " : "FAIL ") + detail);
    }

    @Override public void onEnable() {
        BetterModel.eventBus().subscribe(this::isEnabled, CreateEntityTrackerEvent.class, ev -> {
            var t = ev.tracker();
            UUID id = t.sourceEntity().uuid();
            boolean primary = Bukkit.isPrimaryThread();
            createdSync.put(id, primary);
            if (primary) {
                Entity ent = Bukkit.getEntity(id);
                if (ent instanceof LivingEntity le && le.getAttribute(Attribute.SCALE) != null)
                    createdAttrScale.put(id, le.getAttribute(Attribute.SCALE).getValue());
            }
        });
    }

    void inspectPacket(String playerName, Object msg) {
        if (msg instanceof ClientboundBundlePacket bundle) {
            for (var sub : bundle.subPackets()) inspectPacket(playerName, sub);
            return;
        }
        if (msg instanceof ClientboundRemoveEntitiesPacket rem) {
            removeCount.merge(playerName, rem.getEntityIds().size(), Integer::sum);
        } else if (msg instanceof ClientboundSetEntityDataPacket data) {
            for (var item : data.packedItems()) {
                if (item.id() == 12 && item.value() instanceof org.joml.Vector3fc v) {
                    lastScaleByPlayer.computeIfAbsent(playerName, k -> new ConcurrentHashMap<>())
                        .put(data.id(), new float[]{v.x(), v.y(), v.z()});
                }
            }
        }
    }

    static Map<Integer, float[]> onlyDisplays(Map<Integer, float[]> raw, kr.toxicity.model.api.tracker.EntityTrackerRegistry reg) {
        Set<Integer> ids = new HashSet<>();
        reg.displays().forEach(d -> ids.add(d.id()));
        Map<Integer, float[]> out = new HashMap<>();
        for (var e : raw.entrySet()) if (ids.contains(e.getKey())) out.put(e.getKey(), e.getValue());
        return out;
    }

    static boolean scalesMatch(Map<Integer, float[]> a, Map<Integer, float[]> b, double maxBoneRelDiff, double maxMedianRelDiff, double minMatchingFraction) {
        if (a.isEmpty() || !a.keySet().equals(b.keySet())) return false;
        List<Double> ratios = new ArrayList<>();
        int matchingBones = 0;
        for (var entry : a.entrySet()) {
            float[] va = entry.getValue(), vb = b.get(entry.getKey());
            boolean boneOk = true;
            for (int i = 0; i < 3; i++) {
                double denom = Math.max(1e-4, Math.max(Math.abs(va[i]), Math.abs(vb[i])));
                if (Math.abs(va[i] - vb[i]) / denom > maxBoneRelDiff) boneOk = false;
                if (Math.abs(vb[i]) > 1e-4) ratios.add((double) va[i] / vb[i]);
            }
            if (boneOk) matchingBones++;
        }
        Collections.sort(ratios);
        double median = ratios.get(ratios.size() / 2);
        return Math.abs(median - 1.0) <= maxMedianRelDiff && matchingBones >= Math.ceil(a.size() * minMatchingFraction);
    }

    static String fmtScales(Map<Integer, float[]> m) {
        StringBuilder sb = new StringBuilder("{");
        for (var e : m.entrySet()) {
            float[] v = e.getValue();
            sb.append(e.getKey()).append(String.format(Locale.ROOT, "=(%.3f,%.3f,%.3f), ", v[0], v[1], v[2]));
        }
        return sb.append("}").toString();
    }

    Player spawnFake(String name, World w, double x, double y, double z) throws Exception {
        var server = ((CraftServer) Bukkit.getServer()).getServer();
        var world = ((CraftWorld) w).getHandle();
        var profile = new GameProfile(UUID.nameUUIDFromBytes(("OfflinePlayer:" + name).getBytes()), name);
        var fake = new ServerPlayer(server, world, profile, ClientInformation.createDefault());
        var connection = new Connection(PacketFlow.SERVERBOUND);
        connection.channel = new io.netty.channel.embedded.EmbeddedChannel(new io.netty.channel.ChannelOutboundHandlerAdapter() {
            @Override public void write(io.netty.channel.ChannelHandlerContext ctx, Object msg, io.netty.channel.ChannelPromise promise) {
                try { inspectPacket(name, msg); } catch (Throwable ignored) {}
                io.netty.util.ReferenceCountUtil.release(msg);
                promise.setSuccess();
            }
        });
        connection.channel.pipeline().addLast("packet_handler", connection);
        connection.address = new java.net.InetSocketAddress("127.0.0.1", 0);
        fake.connection = new ServerGamePacketListenerImpl(server, connection, fake, CommonListenerCookie.createInitial(profile, false));
        fake.setPos(x, y, z);
        world.addNewPlayer(fake);
        var list = server.getPlayerList();
        list.players.add(fake);
        for (String n : List.of("playersByUUID", "playersByName")) {
            var f = net.minecraft.server.players.PlayerList.class.getDeclaredField(n);
            f.setAccessible(true);
            ((Map) f.get(list)).put(n.equals("playersByUUID") ? profile.id() : name.toLowerCase(Locale.ROOT), fake);
        }
        var p = fake.getBukkitEntity();
        p.setGameMode(GameMode.SPECTATOR);
        Bukkit.getPluginManager().callEvent(new org.bukkit.event.player.PlayerJoinEvent(p, net.kyori.adventure.text.Component.empty()));
        return p;
    }

    void resetPackets() {
        lastScaleByPlayer.clear();
        removeCount.clear();
    }

    String plainName(LivingEntity e) {
        return e.customName() == null ? "" : PlainTextComponentSerializer.plainText().serialize(e.customName());
    }

    @Override public boolean onCommand(CommandSender sender, Command cmd, String label, String[] args) {
        try {
            if (args[0].equals("setup")) {
                World w = Bukkit.getWorlds().getFirst();
                for (int dx = -4; dx <= 4; dx++) for (int dz = -4; dz <= 4; dz++)
                    w.getBlockAt(1000 + dx, 99, 1000 + dz).setType(Material.STONE);
                w.getChunkAt(1000 >> 4, 1000 >> 4).setForceLoaded(true);
                matute = spawnFake("Matute_85", w, 1006.5, 100, 1000.5);
                trainx = spawnFake("ByTrainx", w, 5000.5, 100, 5000.5);
                // Crear mundo dimension Santuario para probar renacido T10
                if (Bukkit.getWorld("world_minecraft_santuario_azeroth") == null) {
                    new WorldCreator("world_minecraft_santuario_azeroth").type(WorldType.FLAT).generateStructures(false).createWorld();
                }
                check(matute != null && trainx != null, "two fake players joined");
                return true;
            }
            if (args[0].equals("boss")) {
                String mid = args[1];
                double expected = Double.parseDouble(args[2]);
                boolean twoClient = args.length > 3 && args[3].equals("clients");
                int beforeAdj = fieldInt("ajustados");
                World w = Bukkit.getWorlds().getFirst();
                Location at = new Location(w, 1000.5, 100, 1000.5);
                w.getChunkAt(at).setForceLoaded(true);
                if (twoClient) {
                    // En astral_nave_capitan, NAVE_CAP_SALTO dispara a @PlayersInRadius{r=40} (encoge a 0.05x en pleno salto):
                    // observar desde 42 bloques (dentro de view-distance=4 y d=48, fuera de r=40) aisla la prueba de tamano.
                    matute.teleport(new Location(w, mid.equals("astral_nave_capitan") ? 1042.5 : 1006.5, 100, 1000.5));
                }
                resetPackets();
                var e = (LivingEntity) MythicBukkit.inst().getAPIHelper().spawnMythicMob(mid, at);
                e.setAI(false); e.setGravity(false); e.setInvulnerable(true);
                Bukkit.getScheduler().runTaskLater(this, () -> {
                    double initial = e.getAttribute(Attribute.SCALE).getValue();
                    boolean sync = Boolean.TRUE.equals(createdSync.get(e.getUniqueId()));
                    Double atCreate = createdAttrScale.get(e.getUniqueId());
                    check(Math.abs(initial - expected) < 0.0001, mid + " initial=" + initial + " expected=" + expected);
                    check(sync, mid + " CreateEntityTrackerEvent on primary thread");
                    check(atCreate != null && Math.abs(atCreate - expected) < 0.0001, mid + " scale at tracker creation=" + atCreate);
                    if (twoClient) {
                        // astral_nave_capitan tiene animacion 'aparece' (2.0 s, arranca en 0.1x); esperar a que termine para
                        // no congelar el frame 0 en el jugador falso sin ChunkMap tracking.
                        long matuteDelay = mid.equals("astral_nave_capitan") ? 46 : 0;
                        Runnable showMatute = () -> {
                            var reg = BetterModel.registryOrNull(e.getUniqueId());
                            if (reg != null) reg.spawn(BukkitAdapter.adapt(matute));
                        };
                        if (matuteDelay == 0) showMatute.run();
                        else Bukkit.getScheduler().runTaskLater(this, showMatute, matuteDelay);
                    }
                    Bukkit.getScheduler().runTaskLater(this, () -> {
                        try {
                            double after = e.getAttribute(Attribute.SCALE).getValue();
                            int afterAdj = fieldInt("ajustados");
                            check(e.isValid() && Math.abs(initial - after) < 0.00001, mid + " stable after 6s=" + after);
                            check(beforeAdj == afterAdj, mid + " ajustados=" + beforeAdj + " -> " + afterAdj);
                            var reg = BetterModel.registryOrNull(e.getUniqueId());
                            check(reg != null && reg.displays().count() > 0, mid + " displays loaded");
                            if (twoClient && reg != null) {
                                trainx.teleport(new Location(w, 1006.5, 100, 1004.5));
                                reg.spawn(BukkitAdapter.adapt(trainx));
                                Bukkit.getScheduler().runTaskLater(this, () -> {
                                    var mScales = onlyDisplays(lastScaleByPlayer.getOrDefault("Matute_85", Map.of()), reg);
                                    var tScales = onlyDisplays(lastScaleByPlayer.getOrDefault("ByTrainx", Map.of()), reg);
                                    boolean eq = scalesMatch(mScales, tScales, 0.05, 0.02, 0.75);
                                    if (!eq) {
                                        getLogger().info("FORJA_PROBE DIFF " + mid + " Matute_85=" + fmtScales(mScales) + " ByTrainx=" + fmtScales(tScales));
                                    }
                                    check(eq,
                                        mid + " two-client scales equal bones=" + mScales.size() + " vs " + tScales.size());
                                    trainx.teleport(new Location(w, 5000.5, 100, 5000.5));
                                    e.remove();
                                    getLogger().info("FORJA_PROBE STEP_DONE " + mid);
                                }, 5);
                                return;
                            }
                        } catch (Exception ex) { check(false, mid + " " + ex); }
                        finally { if (!twoClient) { e.remove(); getLogger().info("FORJA_PROBE STEP_DONE " + mid); } }
                    }, 120);
                }, 4);
                return true;
            }
            if (args[0].equals("rescale")) {
                // Prueba de red de seguridad (AstralTamanos 1.4.0): cambiar escala DESPUES del spawn con Matute_85 mirando
                World w = Bukkit.getWorlds().getFirst();
                Location at = new Location(w, 1000.5, 100, 1000.5);
                resetPackets();
                int beforeReenv = fieldInt("reenviados");
                var e = (LivingEntity) MythicBukkit.inst().getAPIHelper().spawnMythicMob("astral_forja_golem_forja", at);
                e.setAI(false); e.setGravity(false); e.setInvulnerable(true);
                Bukkit.getScheduler().runTaskLater(this, () -> {
                    var reg = BetterModel.registryOrNull(e.getUniqueId());
                    check(reg != null, "rescale registry present");
                    if (reg == null) { e.remove(); getLogger().info("FORJA_PROBE STEP_DONE rescale"); return; }
                    reg.spawn(BukkitAdapter.adapt(matute));
                    Bukkit.getScheduler().runTaskLater(this, () -> {
                        var beforeMap = new HashMap<Integer, float[]>();
                        for (var ent : onlyDisplays(lastScaleByPlayer.getOrDefault("Matute_85", Map.of()), reg).entrySet())
                            beforeMap.put(ent.getKey(), ent.getValue().clone());
                        check(!beforeMap.isEmpty(), "rescale Matute_85 received initial bone scales=" + beforeMap.size());
                        // Cambiar escala drasticamente (5.876 -> 2.0) mientras Matute_85 ya lo esta viendo
                        e.getAttribute(Attribute.SCALE).setBaseValue(2.0);
                        Bukkit.getScheduler().runTaskLater(this, () -> {
                            try {
                                int afterReenv = fieldInt("reenviados");
                                check(afterReenv > beforeReenv, "rescale AstralTamanos reenviados " + beforeReenv + " -> " + afterReenv);
                                check(removeCount.getOrDefault("Matute_85", 0) > 0, "rescale Matute_85 received RemoveEntities=" + removeCount.getOrDefault("Matute_85", 0));
                                trainx.teleport(new Location(w, 1006.5, 100, 1004.5));
                                reg.spawn(BukkitAdapter.adapt(trainx));
                                Bukkit.getScheduler().runTaskLater(this, () -> {
                                    var mAfter = onlyDisplays(lastScaleByPlayer.getOrDefault("Matute_85", Map.of()), reg);
                                    var tAfter = onlyDisplays(lastScaleByPlayer.getOrDefault("ByTrainx", Map.of()), reg);
                                    check(!mAfter.isEmpty() && !scalesMatch(mAfter, beforeMap, 0.30, 0.30, 0.50), "rescale Matute_85 bone scales actually changed");
                                    boolean eq = scalesMatch(mAfter, tAfter, 0.05, 0.02, 0.75);
                                    if (!eq) {
                                        getLogger().info("FORJA_PROBE DIFF rescale Matute_85=" + fmtScales(mAfter) + " ByTrainx=" + fmtScales(tAfter));
                                    }
                                    check(eq, "rescale Matute_85 == ByTrainx after dynamic scale change (" + mAfter.size() + " bones)");
                                    trainx.teleport(new Location(w, 5000.5, 100, 5000.5));
                                    e.remove();
                                    getLogger().info("FORJA_PROBE STEP_DONE rescale");
                                }, 5);
                            } catch (Exception ex) { check(false, "rescale " + ex); e.remove(); getLogger().info("FORJA_PROBE STEP_DONE rescale"); }
                        }, 20);
                    }, 5);
                }, 5);
                return true;
            }
            if (args[0].equals("santuario_adds")) {
                World sw = Bukkit.getWorld("world_minecraft_santuario_azeroth");
                Location at = new Location(sw, 256.5, 64, 256.5);
                sw.getBlockAt(256, 63, 256).setType(Material.GLASS);
                sw.getChunkAt(at).setForceLoaded(true);
                // 1) Normal Santuario (T5)
                Bukkit.dispatchCommand(Bukkit.getConsoleSender(), "scoreboard players set santuario_azeroth astral.renmaz 0");
                String[] kinds = {"guardian", "momia", "arquero", "rescoldo", "nigromante"};
                List<LivingEntity> spawned = new ArrayList<>();
                for (String k : kinds) {
                    var e = (LivingEntity) MythicBukkit.inst().getAPIHelper().spawnMythicMob("astral_santuario_add_" + k, at);
                    e.setAI(false); e.setGravity(false);
                    spawned.add(e);
                }
                Bukkit.getScheduler().runTaskLater(this, () -> {
                    for (int i = 0; i < kinds.length; i++) {
                        LivingEntity e = spawned.get(i);
                        String k = kinds[i];
                        String name = plainName(e);
                        double maxHp = e.getAttribute(Attribute.MAX_HEALTH).getValue();
                        double expectedHp = k.equals("guardian") ? 210000.0 : 157500.0;
                        check(name.startsWith("[T5] ") && name.contains("Eco del Santuario:") && name.contains("❤"),
                            "add T5 " + k + " name='" + name + "'");
                        check(e.isCustomNameVisible() && e.getScoreboardTags().contains("astral.hpname"),
                            "add T5 " + k + " visible & hpname");
                        check(Math.abs(maxHp - expectedHp) < 1.0 && e.getScoreboardTags().contains("astral.mt5"),
                            "add T5 " + k + " hp=" + maxHp + " expected=" + expectedHp + " mt5=" + e.getScoreboardTags().contains("astral.mt5"));
                    }
                    // Pegar al guardian y verificar que la vida en el nombre se actualiza
                    LivingEntity g = spawned.get(0);
                    String beforeDmg = plainName(g);
                    g.damage(50000.0);
                    Bukkit.getScheduler().runTaskLater(this, () -> {
                        String afterDmg = plainName(g);
                        check(!afterDmg.equals(beforeDmg) && afterDmg.contains("160.000"),
                            "add T5 guardian hp updated on hit: '" + beforeDmg + "' -> '" + afterDmg + "'");
                        for (var e : spawned) e.remove();
                        // 2) Santuario renacido (T10)
                        Bukkit.dispatchCommand(Bukkit.getConsoleSender(), "scoreboard players set santuario_azeroth astral.renmaz 1");
                        try {
                            var e10 = (LivingEntity) MythicBukkit.inst().getAPIHelper().spawnMythicMob("astral_santuario_add_guardian", at);
                            e10.setAI(false); e10.setGravity(false);
                            Bukkit.getScheduler().runTaskLater(this, () -> {
                                String n10 = plainName(e10);
                                double hp10 = e10.getAttribute(Attribute.MAX_HEALTH).getValue();
                                check(n10.startsWith("[T10] ") && n10.contains("Eco del Santuario: Guardian") && n10.contains("❤"),
                                    "add T10 renacido name='" + n10 + "'");
                                check(Math.abs(hp10 - 210000.0) < 1.0 && e10.getScoreboardTags().contains("astral.mt5"),
                                    "add T10 hp unchanged=" + hp10);
                                e10.remove();
                                Bukkit.dispatchCommand(Bukkit.getConsoleSender(), "scoreboard players set santuario_azeroth astral.renmaz 0");
                                // 3) Mini del Invocador
                                try {
                                    World w = Bukkit.getWorlds().getFirst();
                                    var mini = (LivingEntity) MythicBukkit.inst().getAPIHelper().spawnMythicMob("astral_golem_forja_mini", new Location(w, 1002.5, 100, 1000.5));
                                    mini.setAI(false); mini.setGravity(false);
                                    Bukkit.getScheduler().runTaskLater(this, () -> {
                                        String nm = plainName(mini);
                                        check(nm.matches("\\[T\\d+\\] .*Mini Golem.*❤.*") && mini.getScoreboardTags().contains("astral.hpname"),
                                            "mini golem name='" + nm + "'");
                                        mini.remove();
                                        getLogger().info("FORJA_PROBE STEP_DONE santuario_adds");
                                    }, 4);
                                } catch (Exception ex) { check(false, "mini " + ex); getLogger().info("FORJA_PROBE STEP_DONE santuario_adds"); }
                            }, 4);
                        } catch (Exception ex) { check(false, "add T10 " + ex); getLogger().info("FORJA_PROBE STEP_DONE santuario_adds"); }
                    }, 4);
                }, 4);
                return true;
            }
            if (args[0].equals("result")) {
                Bukkit.dispatchCommand(Bukkit.getConsoleSender(), "tamanos");
                getLogger().info("FORJA_PROBE RESULT checks=" + checks + " failures=" + failures);
                return true;
            }
        } catch (Exception ex) {
            check(false, "exception " + ex);
            ex.printStackTrace();
        }
        return true;
    }
}
