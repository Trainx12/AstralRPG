package astral;

import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;
import kr.toxicity.model.api.BetterModel;
import kr.toxicity.model.api.tracker.EntityTracker;
import kr.toxicity.model.api.tracker.EntityTrackerRegistry;
import kr.toxicity.model.api.tracker.ModelScaler;
import kr.toxicity.model.api.event.CreateEntityTrackerEvent;
import kr.toxicity.model.api.event.ModelEventListener;
import kr.toxicity.model.api.event.hitbox.HitBoxCreateEvent;
import kr.toxicity.model.api.event.hitbox.HitBoxRemoveEvent;
import org.bukkit.Bukkit;
import org.bukkit.World;
import org.bukkit.attribute.Attribute;
import org.bukkit.attribute.AttributeInstance;
import org.bukkit.command.Command;
import org.bukkit.command.CommandSender;
import org.bukkit.entity.Enemy;
import org.bukkit.entity.IronGolem;
import org.bukkit.entity.LivingEntity;
import org.bukkit.entity.Player;
import org.bukkit.event.EventHandler;
import org.bukkit.event.Listener;
import org.bukkit.event.player.PlayerJoinEvent;
import org.bukkit.event.player.PlayerQuitEvent;
import org.bukkit.persistence.PersistentDataType;
import org.bukkit.plugin.java.JavaPlugin;

import java.io.File;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.util.*;
import java.util.concurrent.ConcurrentHashMap;
import java.util.concurrent.atomic.AtomicInteger;

/**
 * Cajas de golpe iguales al modelo 3D (datapack-src/tamanos_runtime.py, 23/11/2026).
 *
 * BetterModel dibuja el modelo a (alto del .bbmodel) x (s de model{}) x (escala de la entidad), pero la caja de golpe es
 * solo (alto vanilla) x (escala de la entidad): casi todos los mobs se veian mas grandes que donde se les pega.
 * Cada 2 s, a cada mob hostil con modelo: escala de la entidad = factor x alto visible / alto vanilla, y el modelo se
 * compensa para que se siga viendo igual. Lee los altos de plugins/BetterModel/models (mismos archivos que dibuja).
 */
public final class AstralTamanos extends JavaPlugin implements Listener {
    static final String GUARD_HANDLER = "astral_hitbox_guard";
    final Map<String, Double> altos = new HashMap<>();
    double factor; List<String> excluir; List<String> mundosExcluidos;
    int ajustados, redibujados, reenviados;
    final AtomicInteger bloqueados = new AtomicInteger();
    /** Identidad del tracker: un mismo UUID recibe trackers nuevos al cargar el chunk. */
    final Map<EntityTracker, Double> ultimaEscala = new IdentityHashMap<>();
    final Set<EntityTracker> reenviando = Collections.newSetFromMap(new IdentityHashMap<>());
    /** IDs de HitBoxImpl de BetterModel (0 = activo, >0 = timestamp ms de baja; se retiene 60 s por la carrera Netty). */
    final Map<Integer, Long> hitBoxIds = new ConcurrentHashMap<>();
    final Map<UUID, io.netty.channel.Channel> guardChannels = new ConcurrentHashMap<>();
    net.minecraft.network.syncher.EntityDataSerializer<?>[] itemDisplaySerializers = new net.minecraft.network.syncher.EntityDataSerializer<?>[0];
    int entityMaxId = 7;
    int posRotId = -1;
    net.minecraft.network.syncher.EntityDataSerializer<?> posRotSerializer;
    java.lang.reflect.Field fGlobalState, fPerPlayerState, fUpdateCurrent;
    boolean reflexionLista;
    ModelEventListener creaciones, hitBoxCreaciones, hitBoxBajas;
    org.bukkit.NamespacedKey kVisible;

    @Override public void onEnable() {
        saveDefaultConfig();
        kVisible = new org.bukkit.NamespacedKey(this, "visible");
        factor = getConfig().getDouble("factor", 0.9);
        excluir = getConfig().getStringList("excluir-modelos");
        mundosExcluidos = getConfig().getStringList("mundos-excluidos");
        initItemDisplaySchema();
        creaciones = BetterModel.eventBus().subscribe(this::isEnabled, CreateEntityTrackerEvent.class, event -> {
            // 08/12: capturar la escala en el instante de creacion (incluso si el evento llega desde un hilo async
            // antes de que termine el comando attribute en el hilo principal) para detectar cualquier cambio posterior.
            EntityTracker t = event.tracker();
            double inicial = t.scaler().scale(t);
            Bukkit.getScheduler().runTask(this, () -> {
                if (t.isClosed()) return;
                ultimaEscala.putIfAbsent(t, inicial);
                redibujar(t);
            });
        });
        hitBoxCreaciones = BetterModel.eventBus().subscribe(this::isEnabled, HitBoxCreateEvent.class,
            event -> hitBoxIds.put(event.hitBox().id(), 0L));
        hitBoxBajas = BetterModel.eventBus().subscribe(this::isEnabled, HitBoxRemoveEvent.class,
            event -> hitBoxIds.put(event.hitBox().id(), System.currentTimeMillis()));
        Bukkit.getPluginManager().registerEvents(this, this);
        for (Player p : Bukkit.getOnlinePlayers()) attachGuard(p);
        Bukkit.getScheduler().runTaskTimer(this, this::vigilar, 1, 1);
        Bukkit.getScheduler().runTaskLater(this, this::leerModelos, 40);
        Bukkit.getScheduler().runTaskTimer(this, this::ajustar, 100, 40);
    }

    @Override public void onDisable() {
        if (creaciones != null) creaciones.unregister();
        if (hitBoxCreaciones != null) hitBoxCreaciones.unregister();
        if (hitBoxBajas != null) hitBoxBajas.unregister();
        for (UUID id : new ArrayList<>(guardChannels.keySet())) detachGuard(id);
        hitBoxIds.clear();
        ultimaEscala.clear();
        reenviando.clear();
    }

    /**
     * 29/12/2026: BetterModel 3.6.0 disfraza cada HitBoxImpl (ArmorStand) como ItemDisplay en el cliente, pero
     * en su handler Netty consulta level.getEntity(id) para reescribir ClientboundSetEntityDataPacket. Si el jefe
     * (p.ej. Trainx) muere y su HitBoxImpl se borra mientras queda un paquete de metadatos en vuelo, BetterModel
     * deja pasar el paquete crudo de ArmorStand (campo 9 = 20.0f Float) hacia un ItemDisplay (campo 9 = Integer),
     * lo que desconecta al cliente por Network Protocol Error (BetterModel #445).
     */
    void initItemDisplaySchema() {
        Map<Integer, net.minecraft.network.syncher.EntityDataSerializer<?>> map = new HashMap<>();
        int maxId = -1, baseMax = -1;
        for (Class<?> cls : new Class<?>[]{
            net.minecraft.world.entity.Entity.class,
            net.minecraft.world.entity.Display.class,
            net.minecraft.world.entity.Display.ItemDisplay.class
        }) {
            for (java.lang.reflect.Field f : cls.getDeclaredFields()) {
                if (!java.lang.reflect.Modifier.isStatic(f.getModifiers())) continue;
                if (!net.minecraft.network.syncher.EntityDataAccessor.class.isAssignableFrom(f.getType())) continue;
                try {
                    f.setAccessible(true);
                    var acc = (net.minecraft.network.syncher.EntityDataAccessor<?>) f.get(null);
                    if (acc == null) continue;
                    map.put(acc.id(), acc.serializer());
                    if (acc.id() > maxId) maxId = acc.id();
                    if (cls == net.minecraft.world.entity.Entity.class && acc.id() > baseMax) baseMax = acc.id();
                } catch (Throwable ignored) {}
            }
        }
        var arr = new net.minecraft.network.syncher.EntityDataSerializer<?>[maxId + 1];
        map.forEach((k, v) -> arr[k] = v);
        itemDisplaySerializers = arr;
        if (baseMax >= 0) entityMaxId = baseMax;
        posRotId = net.minecraft.world.entity.Display.DATA_POS_ROT_INTERPOLATION_DURATION_ID.id();
        posRotSerializer = net.minecraft.world.entity.Display.DATA_POS_ROT_INTERPOLATION_DURATION_ID.serializer();
        getLogger().info("Guardia ItemDisplay/HitBox activa (" + map.size() + " campos).");
    }

    @EventHandler public void alEntrar(PlayerJoinEvent e) {
        attachGuard(e.getPlayer());
        Bukkit.getScheduler().runTask(this, () -> { if (e.getPlayer().isOnline()) attachGuard(e.getPlayer()); });
    }

    @EventHandler public void alSalir(PlayerQuitEvent e) { detachGuard(e.getPlayer().getUniqueId()); }

    void attachGuard(Player p) {
        io.netty.channel.Channel channel;
        try {
            channel = ((org.bukkit.craftbukkit.entity.CraftPlayer) p).getHandle().connection.connection.channel;
        } catch (Throwable ex) {
            return;
        }
        if (channel == null || !channel.isOpen()) return;
        guardChannels.put(p.getUniqueId(), channel);
        channel.eventLoop().execute(() -> {
            if (!isEnabled() || !channel.isOpen()) return;
            var pipeline = channel.pipeline();
            if (pipeline.get(GUARD_HANDLER) != null) return;
            String anchor = pipeline.get("bettermodel_channel_handler") != null ? "bettermodel_channel_handler"
                : (pipeline.get("packet_handler") != null ? "packet_handler" : null);
            if (anchor == null) return;
            // En Netty la salida recorre Tail -> Head: addBefore(bettermodel_channel_handler) corre DESPUES de BetterModel.
            final Set<Integer> itemDisplays = new HashSet<>();
            pipeline.addBefore(anchor, GUARD_HANDLER, new io.netty.channel.ChannelOutboundHandlerAdapter() {
                @Override public void write(io.netty.channel.ChannelHandlerContext ctx, Object msg, io.netty.channel.ChannelPromise promise) throws Exception {
                    Object filtered = filterOutbound(msg, itemDisplays);
                    if (filtered == null) {
                        promise.trySuccess();
                        return;
                    }
                    super.write(ctx, filtered, promise);
                }
            });
        });
    }

    void detachGuard(UUID id) {
        var channel = guardChannels.remove(id);
        if (channel == null) return;
        channel.eventLoop().execute(() -> {
            var pipeline = channel.pipeline();
            if (pipeline.get(GUARD_HANDLER) != null) pipeline.remove(GUARD_HANDLER);
        });
    }

    @SuppressWarnings("unchecked")
    Object filterOutbound(Object msg, Set<Integer> itemDisplays) {
        if (msg instanceof net.minecraft.network.protocol.game.ClientboundBundlePacket bundle) {
            List<net.minecraft.network.protocol.Packet<? super net.minecraft.network.protocol.game.ClientGamePacketListener>> kept = null;
            boolean changed = false;
            int seen = 0;
            for (var sub : bundle.subPackets()) {
                Object out = filterOutbound(sub, itemDisplays);
                if (out != sub) {
                    if (!changed) {
                        changed = true;
                        kept = new ArrayList<>();
                        int i = 0;
                        for (var prev : bundle.subPackets()) {
                            if (i++ >= seen) break;
                            kept.add(prev);
                        }
                    }
                    if (out != null) kept.add((net.minecraft.network.protocol.Packet<? super net.minecraft.network.protocol.game.ClientGamePacketListener>) out);
                } else if (changed) {
                    kept.add(sub);
                }
                seen++;
            }
            if (!changed) return bundle;
            return kept.isEmpty() ? null : new net.minecraft.network.protocol.game.ClientboundBundlePacket(kept);
        }
        if (msg instanceof net.minecraft.network.protocol.game.ClientboundAddEntityPacket add) {
            if (add.getType() == net.minecraft.world.entity.EntityType.ITEM_DISPLAY) itemDisplays.add(add.getId());
            else itemDisplays.remove(add.getId());
            return msg;
        }
        if (msg instanceof net.minecraft.network.protocol.game.ClientboundRemoveEntitiesPacket rem) {
            for (int id : rem.getEntityIds()) itemDisplays.remove(id);
            return msg;
        }
        if (msg instanceof net.minecraft.network.protocol.game.ClientboundLoginPacket
                || msg instanceof net.minecraft.network.protocol.game.ClientboundRespawnPacket) {
            itemDisplays.clear();
            return msg;
        }
        if (msg instanceof net.minecraft.network.protocol.game.ClientboundSetEntityDataPacket data) {
            int id = data.id();
            boolean isDisplay = itemDisplays.contains(id);
            boolean isHitBox = hitBoxIds.containsKey(id);
            if (isDisplay || isHitBox) {
                for (var v : data.packedItems()) {
                    int idx = v.id();
                    if (itemDisplaySerializers.length > 0
                            && (idx < 0 || idx >= itemDisplaySerializers.length || itemDisplaySerializers[idx] != v.serializer())) {
                        bloqueados.incrementAndGet();
                        return null;
                    }
                    if (isHitBox && idx > entityMaxId && !(idx == posRotId && v.serializer() == posRotSerializer)) {
                        bloqueados.incrementAndGet();
                        return null;
                    }
                }
            }
            return msg;
        }
        if (msg instanceof net.minecraft.network.protocol.game.ClientboundUpdateAttributesPacket attr) {
            if (itemDisplays.contains(attr.getEntityId()) || hitBoxIds.containsKey(attr.getEntityId())) {
                bloqueados.incrementAndGet();
                return null;
            }
            return msg;
        }
        if (msg instanceof net.minecraft.network.protocol.game.ClientboundSetEquipmentPacket eq) {
            if (itemDisplays.contains(eq.getEntity()) || hitBoxIds.containsKey(eq.getEntity())) {
                bloqueados.incrementAndGet();
                return null;
            }
            return msg;
        }
        return msg;
    }

    void vigilar() {
        for (EntityTracker t : new ArrayList<>(ultimaEscala.keySet())) {
            if (t.isClosed()) { ultimaEscala.remove(t); reenviando.remove(t); }
            else redibujar(t);
        }
    }

    void leerModelos() {
        altos.clear();
        File dir = new File(getDataFolder().getParentFile(), "BetterModel/models");
        Deque<File> pila = new ArrayDeque<>(List.of(dir));
        while (!pila.isEmpty()) {
            File[] fs = pila.pop().listFiles();
            if (fs == null) continue;
            for (File f : fs) {
                if (f.isDirectory()) { pila.push(f); continue; }
                if (!f.getName().endsWith(".bbmodel")) continue;
                try {
                    double h = alto(JsonParser.parseString(Files.readString(f.toPath(), StandardCharsets.UTF_8)).getAsJsonObject());
                    if (h > 0.05) altos.put(f.getName().substring(0, f.getName().length() - 8), h);
                } catch (Exception ex) { getLogger().warning("No pude leer " + f.getName() + ": " + ex.getMessage()); }
            }
        }
        getLogger().info("Altos de " + altos.size() + " modelos leidos.");
    }

    // ------------------------------------------------------------------ alto del modelo (igual que mobs/tamanos.py)
    static double[] rot(double[] p, double[] o, double[] a) {
        double x = p[0] - o[0], y = p[1] - o[1], z = p[2] - o[2];
        for (int axis = 0; axis < 3; axis++) {
            double s = Math.sin(Math.toRadians(a[axis])), c = Math.cos(Math.toRadians(a[axis]));
            if (axis == 0) { double ny = y * c - z * s, nz = y * s + z * c; y = ny; z = nz; }
            else if (axis == 1) { double nx = x * c + z * s, nz = -x * s + z * c; x = nx; z = nz; }
            else { double nx = x * c - y * s, ny = x * s + y * c; x = nx; y = ny; }
        }
        return new double[]{x + o[0], y + o[1], z + o[2]};
    }
    static double[] vec(JsonObject o, String k) {
        JsonArray a = o.has(k) ? o.getAsJsonArray(k) : null;
        return a == null ? new double[3] : new double[]{a.get(0).getAsDouble(), a.get(1).getAsDouble(), a.get(2).getAsDouble()};
    }
    static double alto(JsonObject d) {
        Map<String, JsonObject> el = new HashMap<>(), gr = new HashMap<>();
        for (JsonElement e : d.getAsJsonArray("elements")) {
            JsonObject o = e.getAsJsonObject();
            if (!o.has("type") || o.get("type").getAsString().equals("cube")) el.put(o.get("uuid").getAsString(), o);
        }
        if (d.has("groups")) for (JsonElement g : d.getAsJsonArray("groups")) gr.put(g.getAsJsonObject().get("uuid").getAsString(), g.getAsJsonObject());
        double[] mm = {Double.MAX_VALUE, -Double.MAX_VALUE};
        for (JsonElement n : d.getAsJsonArray("outliner")) visitar(n, new ArrayList<>(), el, gr, mm);
        return mm[1] < mm[0] ? 0 : (mm[1] - mm[0]) / 16;
    }
    static void visitar(JsonElement n, List<JsonObject> padres, Map<String, JsonObject> el, Map<String, JsonObject> gr, double[] mm) {
        if (n.isJsonPrimitive()) {
            JsonObject e = el.get(n.getAsString());
            if (e == null) return;
            double inf = e.has("inflate") ? e.get("inflate").getAsDouble() : 0;
            double[] from = vec(e, "from"), to = vec(e, "to"), o = vec(e, "origin"), r = vec(e, "rotation");
            for (int i = 0; i < 8; i++) {
                double[] p = {(i & 1) == 0 ? from[0] - inf : to[0] + inf, (i & 2) == 0 ? from[1] - inf : to[1] + inf, (i & 4) == 0 ? from[2] - inf : to[2] + inf};
                p = rot(p, o, r);
                for (int k = padres.size() - 1; k >= 0; k--) p = rot(p, vec(padres.get(k), "origin"), vec(padres.get(k), "rotation"));
                mm[0] = Math.min(mm[0], p[1]); mm[1] = Math.max(mm[1], p[1]);
            }
            return;
        }
        JsonObject node = n.getAsJsonObject();
        JsonObject g = gr.getOrDefault(node.has("uuid") ? node.get("uuid").getAsString() : "", node);
        List<JsonObject> np = new ArrayList<>(padres); np.add(g);
        if (node.has("children")) for (JsonElement c : node.getAsJsonArray("children")) visitar(c, np, el, gr, mm);
    }

    // ------------------------------------------------------------------ ajuste
    boolean excluido(String modelo) { for (String p : excluir) if (modelo.startsWith(p)) return true; return false; }

    void ajustar() {
        long cutoff = System.currentTimeMillis() - 60_000L;
        hitBoxIds.entrySet().removeIf(en -> en.getValue() > 0L && en.getValue() < cutoff);
        if (altos.isEmpty()) return;
        for (World w : Bukkit.getWorlds()) {
            if (w.getPlayers().isEmpty()) continue;
            // Tambien con configs previas: Paper antepone world_minecraft_ a las dimensiones.
            String normal = w.getName().replaceFirst("^world_minecraft_", "");
            if (normal.startsWith("santuario")) continue;
            boolean fuera = false;
            for (String m : mundosExcluidos) if (w.getName().startsWith(m)) fuera = true;
            if (fuera) continue;
            for (LivingEntity e : w.getLivingEntities()) {
                if (e instanceof Player || !(e instanceof Enemy || e instanceof IronGolem) || e.isDead() || e.getTicksLived() < 60) continue;
                EntityTrackerRegistry reg = BetterModel.registryOrNull(e.getUniqueId());
                if (reg == null) continue;
                for (EntityTracker t : reg.trackers()) { if (ajustar(e, t)) ajustados++; break; }
                for (EntityTracker t : reg.trackers()) redibujar(t);
            }
        }
    }

    /**
     * 26/11/2026: jefes "desarmados" (cabeza flotando, piezas separadas). BetterModel lee la escala en vivo pero solo
     * reenvia las piezas que la animacion mueve; si la escala cambia despues de aparecer (este plugin, skills de MythicMobs),
     * las piezas quietas quedan con el tamano viejo.
     * 08/12/2026 (v1.4.0): en BetterModel 3.6.0, hide()/show() y forceUpdate() solo reenvian sendEntityData, NO recalculan
     * ni reenvian DisplayTransformer. Hay que marcar updateCurrent en cada hueso (global + por jugador) para que el frame
     * siguiente recalcule todas las transformaciones con la escala nueva, y luego remove+spawn en el registry para quienes
     * ya miraban, dejandolos igual que un jugador que llega despues.
     */
    void marcarHuesos(EntityTracker t) {
        try {
            if (!reflexionLista) {
                var boneCls = kr.toxicity.model.api.bone.RenderedBone.class;
                fGlobalState = boneCls.getDeclaredField("globalState"); fGlobalState.setAccessible(true);
                fPerPlayerState = boneCls.getDeclaredField("perPlayerState"); fPerPlayerState.setAccessible(true);
                fUpdateCurrent = fGlobalState.getType().getDeclaredField("updateCurrent"); fUpdateCurrent.setAccessible(true);
                reflexionLista = true;
            }
            for (var bone : t.bones()) {
                Object gs = fGlobalState.get(bone);
                if (gs != null) ((java.util.concurrent.atomic.AtomicBoolean) fUpdateCurrent.get(gs)).set(true);
                Object map = fPerPlayerState.get(bone);
                if (map instanceof Map<?, ?> per) {
                    for (Object st : per.values())
                        if (st != null) ((java.util.concurrent.atomic.AtomicBoolean) fUpdateCurrent.get(st)).set(true);
                }
            }
        } catch (Throwable ex) {
            getLogger().warning("No pude marcar huesos de " + t.name() + ": " + ex.getMessage());
        }
    }

    void redibujar(EntityTracker t) {
        // ModelScaler.entity() YA incluye el atributo de la entidad. No multiplicarlo otra vez.
        double total = t.scaler().scale(t);
        Double antes = ultimaEscala.put(t, total);
        if (antes != null && Math.abs(antes - total) < 1e-4) return;
        marcarHuesos(t);
        t.forceUpdate(true);
        t.refresh();
        Bukkit.getScheduler().runTaskLater(this, () -> {
            if (!t.isClosed()) { marcarHuesos(t); t.forceUpdate(true); }
        }, 2);
        if (antes != null) volverAMandar(t);
        redibujados++;
    }

    void volverAMandar(EntityTracker t) {
        if (!reenviando.add(t)) return;
        // Esperar 2 ticks a que BetterModel (loop de 25 ms) recalcule todas las transformaciones con la escala nueva,
        // y luego retirar y volver a spawnear el modelo completo para cada espectador que ya lo estaba viendo.
        Bukkit.getScheduler().runTaskLater(this, () -> {
            try {
                if (t.isClosed()) { reenviando.remove(t); return; }
                marcarHuesos(t);
                var reg = t.registry();
                List<Player> vistos = new ArrayList<>();
                for (Player p : Bukkit.getOnlinePlayers()) {
                    var pp = kr.toxicity.model.api.bukkit.platform.BukkitAdapter.adapt(p);
                    if (t.isSpawned(p.getUniqueId()) && !t.isHide(pp) && reg.remove(pp)) vistos.add(p);
                }
                if (vistos.isEmpty()) { reenviando.remove(t); return; }
                reenviados += vistos.size();
                Bukkit.getScheduler().runTaskLater(this, () -> {
                    reenviando.remove(t);
                    if (t.isClosed()) return;
                    for (Player p : vistos) {
                        if (!p.isOnline()) continue;
                        var pp = kr.toxicity.model.api.bukkit.platform.BukkitAdapter.adapt(p);
                        if (!t.isHide(pp)) reg.spawn(pp);
                    }
                }, 2);
            } catch (Throwable ex) {
                reenviando.remove(t);
                getLogger().warning("No pude reenviar " + t.name() + ": " + ex.getMessage());
            }
        }, 2);
    }

    boolean ajustar(LivingEntity e, EntityTracker t) {
        String nombre = t.name();
        Double h = altos.get(nombre);
        if (h == null || excluido(nombre)) return false;
        AttributeInstance sc = e.getAttribute(Attribute.SCALE);
        if (sc == null) return false;
        double a = sc.getValue(), total = t.scaler().scale(t);
        if (a <= 0 || total <= 0) return false;
        // El alto visible se guarda la primera vez: si MythicMobs vuelve a poner el modelo (al cargar el chunk) sin
        // volver a poner la escala, no se agranda de nuevo.
        var pdc = e.getPersistentDataContainer();
        Double guardado = pdc.get(kVisible, PersistentDataType.DOUBLE);
        double visible = guardado != null ? guardado : h * total, base = e.getHeight() / a;
        if (guardado == null) pdc.set(kVisible, PersistentDataType.DOUBLE, visible);
        double nueva = Math.max(0.0625, Math.min(16, factor * visible / base));
        if (Math.abs(nueva - a) / a < 0.02 && Math.abs(h * total - visible) / visible < 0.02) return false;
        sc.setBaseValue(sc.getBaseValue() * nueva / a);
        AttributeInstance step = e.getAttribute(Attribute.STEP_HEIGHT);
        if (step != null) step.setBaseValue(Math.max(0.6, Math.min(8, nueva * 0.6)));
        t.scaler(ModelScaler.entity().multiply((float) (visible / (h * nueva))));
        return true;
    }

    @Override public boolean onCommand(CommandSender s, Command c, String l, String[] a) {
        if (a.length > 0 && a[0].equals("recargar")) { reloadConfig(); factor = getConfig().getDouble("factor", 0.9);
            excluir = getConfig().getStringList("excluir-modelos"); mundosExcluidos = getConfig().getStringList("mundos-excluidos"); leerModelos(); }
        s.sendMessage("AstralTamanos: " + altos.size() + " modelos, factor " + factor + ", ajustados " + ajustados + ", redibujados " + redibujados + ", reenviados " + reenviados + ", bloqueados " + bloqueados.get());
        return true;
    }
}
