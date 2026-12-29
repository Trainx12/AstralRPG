package astral;

import com.google.gson.*;
import java.io.InputStreamReader;
import java.nio.charset.StandardCharsets;
import java.util.*;
import java.util.concurrent.ConcurrentHashMap;
import net.kyori.adventure.text.Component;
import net.kyori.adventure.text.minimessage.MiniMessage;
import net.kyori.adventure.text.serializer.plain.PlainTextComponentSerializer;
import org.bukkit.*;
import org.bukkit.command.CommandSender;
import org.bukkit.entity.Player;
import org.bukkit.event.*;
import org.bukkit.event.inventory.*;
import org.bukkit.event.player.PlayerQuitEvent;
import org.bukkit.inventory.*;
import org.bukkit.inventory.meta.ItemMeta;
import org.bukkit.persistence.PersistentDataType;
import org.bukkit.plugin.java.JavaPlugin;

/** Cola pagada persistente, entrega, tiradas personalizadas y filtro auto-eliminar de gachas. */
final class AstralGacha implements Listener {
    static final int MAX_CUSTOM_ROLLS = 10_000;
    private static final long CUSTOM_PROMPT_TIMEOUT_MS = 30_000L;
    private static final MiniMessage MM = MiniMessage.miniMessage();
    private static final int PER_PAGE = 18;
    private static final List<String> RARITY_FILTER_ORDER = List.of("trash", "common", "uncommon", "rare", "epic", "legendary");
    private static final Map<String, Integer> LIMITS = Map.of("gacha_rpg", 50, "gacha_monturas", 40, "gacha_cosmeticos", 20);
    /** Lugares libres maximos que puede necesitar un premio de cada gacha si no se auto-elimina. */
    private static final Map<String, Integer> NEED = Map.of("gacha_rpg", 4, "gacha_monturas", 2, "gacha_cosmeticos", 1);

    private final JavaPlugin plugin;
    private final NamespacedKey pending = new NamespacedKey("astral", "gacha_pending");
    private final NamespacedKey flight = new NamespacedKey("astral", "gacha_flight");
    private final NamespacedKey luck = new NamespacedKey("astral", "suerte_hasta");
    private final Map<UUID, String> waiting = new HashMap<>();
    private final Map<UUID, Integer> batchDeleted = new HashMap<>();
    private final Map<UUID, Long> full = new HashMap<>();
    private final Map<UUID, CustomPrompt> customPrompts = new ConcurrentHashMap<>();
    private final Map<String, GachaDef> catalog = new LinkedHashMap<>();

    private static final class PrizeDef {
        final String id, name, rarity, material, model, broadcast;
        final int amount, slots;
        final double weight, weightLuck;
        final List<String> commands;

        PrizeDef(JsonObject o) {
            this.id = o.get("id").getAsString();
            this.name = o.get("name").getAsString();
            this.rarity = o.get("rarity").getAsString();
            this.material = o.get("material").getAsString();
            this.model = o.has("model") ? o.get("model").getAsString() : "";
            this.broadcast = o.has("broadcast") ? o.get("broadcast").getAsString() : "";
            this.amount = o.get("amount").getAsInt();
            this.slots = o.get("slots").getAsInt();
            this.weight = o.get("weight").getAsDouble();
            this.weightLuck = o.get("weight_luck").getAsDouble();
            List<String> cmds = new ArrayList<>();
            for (JsonElement el : o.getAsJsonArray("commands")) cmds.add(el.getAsString());
            this.commands = List.copyOf(cmds);
        }
    }

    private static final class GachaDef {
        final String gid, nameMini, title, color;
        final int cost, pity, need;
        final List<PrizeDef> prizes;
        final Map<String, PrizeDef> byId;
        final List<String> rarities;

        GachaDef(String gid, JsonObject o) {
            this.gid = gid;
            this.nameMini = o.get("name_mini").getAsString();
            this.title = o.get("title").getAsString();
            this.color = o.get("color").getAsString();
            this.cost = o.get("cost").getAsInt();
            this.pity = o.get("pity").getAsInt();
            this.need = o.get("need").getAsInt();
            List<PrizeDef> list = new ArrayList<>();
            Map<String, PrizeDef> map = new LinkedHashMap<>();
            Set<String> present = new HashSet<>();
            for (JsonElement el : o.getAsJsonArray("prizes")) {
                PrizeDef p = new PrizeDef(el.getAsJsonObject());
                list.add(p);
                map.put(p.id, p);
                present.add(p.rarity);
            }
            this.prizes = List.copyOf(list);
            this.byId = Map.copyOf(map);
            List<String> rars = new ArrayList<>();
            for (String r : RARITY_FILTER_ORDER) if (present.contains(r)) rars.add(r);
            this.rarities = List.copyOf(rars);
        }
    }

    private static final class FilterView implements InventoryHolder {
        final UUID owner;
        final String gid;
        final int page;
        final String backMenu;
        Inventory inv;

        FilterView(UUID owner, String gid, int page, String backMenu) {
            this.owner = owner;
            this.gid = gid;
            this.page = page;
            this.backMenu = backMenu;
        }

        @Override public Inventory getInventory() { return inv; }
    }

    private static final class SelectorView implements InventoryHolder {
        final UUID owner;
        Inventory inv;

        SelectorView(UUID owner) { this.owner = owner; }

        @Override public Inventory getInventory() { return inv; }
    }

    private static final class CustomPrompt {
        final String gid, backMenu;
        final long deadline;

        CustomPrompt(String gid, String backMenu, long deadline) {
            this.gid = gid;
            this.backMenu = backMenu;
            this.deadline = deadline;
        }
    }

    private static final class ConfirmCustomView implements InventoryHolder {
        final UUID owner;
        final String gid, backMenu;
        int count;
        boolean consumed;
        Inventory inv;

        ConfirmCustomView(UUID owner, String gid, String backMenu, int count) {
            this.owner = owner;
            this.gid = gid;
            this.backMenu = backMenu;
            this.count = count;
        }

        @Override public Inventory getInventory() { return inv; }
    }

    AstralGacha(JavaPlugin plugin) {
        this.plugin = plugin;
        loadCatalog();
        Bukkit.getPluginManager().registerEvents(this, plugin);
        Bukkit.getScheduler().runTaskTimer(plugin, () -> {
            for (Player p : Bukkit.getOnlinePlayers()) pump(p);
            waiting.keySet().removeIf(id -> Bukkit.getPlayer(id) == null);
            batchDeleted.keySet().removeIf(id -> Bukkit.getPlayer(id) == null);
        }, 20, 20);
    }

    private void loadCatalog() {
        try (var in = plugin.getResource("gachas.json")) {
            if (in == null) {
                plugin.getLogger().warning("Falta gachas.json en AstralDecor.jar");
                return;
            }
            JsonObject root = JsonParser.parseReader(new InputStreamReader(in, StandardCharsets.UTF_8)).getAsJsonObject();
            for (var entry : root.entrySet()) {
                catalog.put(entry.getKey(), new GachaDef(entry.getKey(), entry.getValue().getAsJsonObject()));
            }
        } catch (Exception ex) {
            throw new IllegalStateException("No se pudo cargar gachas.json", ex);
        }
    }

    // ------------------------------------------------------------------ Acceso y persistencia del filtro
    boolean filtroEnabled(Player p) {
        if (plugin.getConfig().getBoolean("gacha-filtro-publico", false)) return true;
        if (p.hasPermission("astral.gacha.filtro")) return true;
        List<String> testers = plugin.getConfig().getStringList("gacha-filtro-probadores");
        if (testers.isEmpty()) return p.getName().equalsIgnoreCase("ByTrainx");
        for (String name : testers) {
            if (p.getName().equalsIgnoreCase(name)) return true;
        }
        return false;
    }

    private NamespacedKey filterKey(String gid) {
        return new NamespacedKey("astral", "gacha_del_" + gid.substring(6));
    }

    Set<String> marked(Player p, String gid) {
        GachaDef g = catalog.get(gid);
        if (g == null) return Set.of();
        String raw = p.getPersistentDataContainer().getOrDefault(filterKey(gid), PersistentDataType.STRING, "");
        if (raw.isEmpty()) return new LinkedHashSet<>();
        Set<String> ids = new LinkedHashSet<>();
        for (String part : raw.split(",")) {
            if (!part.isEmpty() && g.byId.containsKey(part)) ids.add(part);
        }
        return ids;
    }

    private void saveMarked(Player p, String gid, Set<String> ids) {
        NamespacedKey key = filterKey(gid);
        if (ids.isEmpty()) p.getPersistentDataContainer().remove(key);
        else p.getPersistentDataContainer().set(key, PersistentDataType.STRING, String.join(",", ids));
    }

    boolean isMarked(Player p, String gid, String pid) {
        return marked(p, gid).contains(pid);
    }

    private boolean toggleMarked(Player p, String gid, String pid) {
        Set<String> ids = marked(p, gid);
        boolean nowMarked;
        if (ids.contains(pid)) {
            ids.remove(pid);
            nowMarked = false;
        } else {
            ids.add(pid);
            nowMarked = true;
        }
        saveMarked(p, gid, ids);
        return nowMarked;
    }

    private boolean toggleRarity(Player p, String gid, String rarity) {
        GachaDef g = catalog.get(gid);
        if (g == null) return false;
        Set<String> ids = marked(p, gid);
        List<String> inRarity = new ArrayList<>();
        for (PrizeDef pr : g.prizes) if (pr.rarity.equals(rarity)) inRarity.add(pr.id);
        boolean allMarked = !inRarity.isEmpty() && ids.containsAll(inRarity);
        if (allMarked) ids.removeAll(inRarity);
        else ids.addAll(inRarity);
        saveMarked(p, gid, ids);
        return !allMarked;
    }

    private void clearMarked(Player p, String gid) {
        p.getPersistentDataContainer().remove(filterKey(gid));
    }

    // ------------------------------------------------------------------ Comando /gachafiltro
    boolean command(CommandSender sender, String[] args) {
        if (args.length >= 1 && args[0].equalsIgnoreCase("publico")) {
            if (!sender.isOp() && !sender.hasPermission("astral.gacha.admin")) {
                sender.sendMessage(MM.deserialize("<red>No tenes permiso para cambiar esto."));
                return true;
            }
            if (args.length < 2) {
                boolean pub = plugin.getConfig().getBoolean("gacha-filtro-publico", false);
                sender.sendMessage(MM.deserialize("<gray>Filtro de gachas publico: " + (pub ? "<green>si" : "<red>no")
                    + " <gray>(usa <white>/gachafiltro publico si|no<gray>)."));
                return true;
            }
            String v = args[1].toLowerCase(Locale.ROOT);
            boolean enable;
            if (v.equals("si") || v.equals("sí") || v.equals("true") || v.equals("on")) enable = true;
            else if (v.equals("no") || v.equals("false") || v.equals("off")) enable = false;
            else {
                sender.sendMessage(MM.deserialize("<red>Usa: <white>/gachafiltro publico si|no"));
                return true;
            }
            plugin.getConfig().set("gacha-filtro-publico", enable);
            plugin.saveConfig();
            sender.sendMessage(MM.deserialize(enable
                ? "<green>Filtro auto-eliminar de gachas abierto a TODOS los jugadores."
                : "<yellow>Filtro auto-eliminar de gachas puesto en modo PRIVADO (solo probadores)."));
            return true;
        }
        if (args.length >= 1 && args[0].equalsIgnoreCase("estado")) {
            if (!sender.isOp() && !sender.hasPermission("astral.gacha.admin")) {
                sender.sendMessage(MM.deserialize("<red>No tenes permiso."));
                return true;
            }
            boolean pub = plugin.getConfig().getBoolean("gacha-filtro-publico", false);
            List<String> testers = plugin.getConfig().getStringList("gacha-filtro-probadores");
            sender.sendMessage(MM.deserialize("<gray>Filtro de gachas: " + (pub ? "<green>PUBLICO" : "<yellow>PRIVADO")
                + " <gray>· Probadores: <white>" + String.join(", ", testers)));
            return true;
        }
        if (!(sender instanceof Player p)) {
            sender.sendMessage("Usa /gachafiltro publico si|no o /gachafiltro estado.");
            return true;
        }
        if (!authenticated(p)) {
            p.sendMessage(MM.deserialize("<red>Primero inicia sesion."));
            return true;
        }
        if (!filtroEnabled(p)) {
            p.sendMessage(MM.deserialize("<red>El filtro de gachas todavia no esta habilitado."));
            return true;
        }
        if (args.length == 0) {
            openSelector(p);
            return true;
        }
        String gid = resolveGacha(args[0]);
        if (gid == null) {
            p.sendMessage(MM.deserialize("<red>Gacha desconocida. Usa: <white>/gachafiltro [armas|monturas|cosmeticos]"));
            return true;
        }
        openFilter(p, gid, 0, "selector");
        return true;
    }

    private static String resolveGacha(String raw) {
        return switch (raw.toLowerCase(Locale.ROOT)) {
            case "armas", "rpg", "gacha_rpg" -> "gacha_rpg";
            case "monturas", "mascotas", "gacha_monturas" -> "gacha_monturas";
            case "cosmeticos", "gacha_cosmeticos" -> "gacha_cosmeticos";
            default -> null;
        };
    }

    // ------------------------------------------------------------------ Preview y GUI Auto-eliminar
    void openPreview(Player p, String gid, String backMenu) {
        if (!catalog.containsKey(gid)) return;
        if (!filtroEnabled(p)) {
            Bukkit.dispatchCommand(Bukkit.getConsoleSender(), "sudo " + p.getName() + " crates preview " + gid);
            return;
        }
        openFilter(p, gid, 0, backMenu == null || backMenu.isEmpty() ? "none" : backMenu);
    }

    void openSelector(Player p) {
        SelectorView holder = new SelectorView(p.getUniqueId());
        Inventory inv = Bukkit.createInventory(holder, 27, MM.deserialize("<dark_gray>Auto-eliminar · <gold><bold>Gachas"));
        holder.inv = inv;
        ItemStack fill = pane(Material.BLACK_STAINED_GLASS_PANE, " ");
        for (int i = 0; i < 27; i++) inv.setItem(i, fill);
        placeSelectorItem(inv, 11, p, "gacha_rpg", Material.AMETHYST_SHARD);
        placeSelectorItem(inv, 13, p, "gacha_monturas", Material.SADDLE);
        placeSelectorItem(inv, 15, p, "gacha_cosmeticos", Material.NAME_TAG);
        inv.setItem(22, simpleItem(Material.BARRIER, "<!italic><red>Cerrar", List.of()));
        p.openInventory(inv);
    }

    private void placeSelectorItem(Inventory inv, int slot, Player p, String gid, Material mat) {
        GachaDef g = catalog.get(gid);
        if (g == null) return;
        int count = marked(p, gid).size();
        ItemStack it = simpleItem(mat, "<!italic><color:" + g.color + "><bold>" + g.title,
            List.of("<!italic><gray>Marca los premios que queres",
                "<!italic><gray>eliminar automaticamente al tirar.",
                "<!italic>",
                "<!italic><gray>Marcados: <red>" + count + "<gray>/<white>" + g.prizes.size(),
                "<!italic>",
                "<!italic><yellow>Clic para configurar"));
        inv.setItem(slot, it);
    }

    void openFilter(Player p, String gid, int page, String backMenu) {
        GachaDef g = catalog.get(gid);
        if (g == null) return;
        int totalPages = Math.max(1, (g.prizes.size() + PER_PAGE - 1) / PER_PAGE);
        int clamped = Math.max(0, Math.min(page, totalPages - 1));
        FilterView holder = new FilterView(p.getUniqueId(), gid, clamped, backMenu);
        Component title = MM.deserialize("<dark_gray>Premios · <color:" + g.color + "><bold>" + g.title
            + "</bold> <gray>(" + (clamped + 1) + "/" + totalPages + ")");
        Inventory inv = Bukkit.createInventory(holder, 54, title);
        holder.inv = inv;
        renderFilter(p, holder);
        p.openInventory(inv);
    }

    private void renderFilter(Player p, FilterView view) {
        GachaDef g = catalog.get(view.gid);
        if (g == null) return;
        Inventory inv = view.inv;
        inv.clear();
        Set<String> del = marked(p, view.gid);
        boolean lucky = p.getPersistentDataContainer().getOrDefault(luck, PersistentDataType.LONG, 0L) > System.currentTimeMillis();
        int totalPages = Math.max(1, (g.prizes.size() + PER_PAGE - 1) / PER_PAGE);
        int start = view.page * PER_PAGE;
        ItemStack emptyStatus = pane(Material.GRAY_STAINED_GLASS_PANE, " ");
        ItemStack barFill = pane(Material.BLACK_STAINED_GLASS_PANE, " ");

        for (int i = 0; i < PER_PAGE; i++) {
            int rowBase = (i < 9) ? 0 : 18;
            int col = i % 9;
            int prizeSlot = rowBase + col;
            int statusSlot = rowBase + 9 + col;
            int idx = start + i;
            if (idx >= g.prizes.size()) {
                inv.setItem(statusSlot, emptyStatus);
                continue;
            }
            PrizeDef pr = g.prizes.get(idx);
            boolean isDel = del.contains(pr.id);
            inv.setItem(prizeSlot, prizeItem(pr, isDel, lucky));
            inv.setItem(statusSlot, statusItem(pr, isDel));
        }

        for (int s = 36; s < 54; s++) inv.setItem(s, barFill);

        // Fila 4 (36..44): filtros rapidos por rareza + limpiar todo.
        int slot = 36;
        for (String rar : g.rarities) {
            int totalR = 0, markedR = 0;
            for (PrizeDef pr : g.prizes) {
                if (pr.rarity.equals(rar)) {
                    totalR++;
                    if (del.contains(pr.id)) markedR++;
                }
            }
            boolean all = totalR > 0 && markedR == totalR;
            List<String> lore = new ArrayList<>();
            lore.add("<!italic><gray>Marcados: " + (all ? "<red>" : "<white>") + markedR + "<gray>/<white>" + totalR);
            lore.add("<!italic>");
            if (all) {
                lore.add("<!italic><red>Toda esta rareza se auto-elimina.");
                lore.add("<!italic><yellow>Clic para desmarcar esta rareza");
            } else {
                lore.add("<!italic><gray>Marca todos los premios de rareza " + rarityName(rar) + ".");
                lore.add("<!italic><yellow>Clic para auto-eliminar toda esta rareza");
            }
            ItemStack btn = simpleItem(rarityMaterial(rar),
                "<!italic>" + rarityColor(rar) + "<bold>" + rarityName(rar) + " <gray>(" + markedR + "/" + totalR + ")", lore);
            if (all) {
                ItemMeta m = btn.getItemMeta();
                m.setEnchantmentGlintOverride(true);
                btn.setItemMeta(m);
            }
            inv.setItem(slot++, btn);
        }

        inv.setItem(44, simpleItem(Material.BUCKET, "<!italic><yellow><bold>Limpiar todo",
            List.of("<!italic><gray>Desmarca todos los premios de esta gacha.",
                "<!italic><gray>Marcados ahora: <red>" + del.size() + "<gray>/<white>" + g.prizes.size(),
                "<!italic>",
                "<!italic><yellow>Clic para guardar todo de nuevo")));

        // Fila 5 (45..53): navegacion y resumen.
        String backLabel = view.backMenu.equals("selector") ? "<!italic><white>Volver a Gachas"
            : view.backMenu.equals("none") ? "<!italic><white>Cerrar"
            : "<!italic><white>Volver al Gacha";
        inv.setItem(45, simpleItem(Material.ARROW, backLabel, List.of()));
        if (view.page > 0) {
            inv.setItem(47, simpleItem(Material.ARROW, "<!italic><yellow>◀ Pagina anterior",
                List.of("<!italic><gray>Ir a la pagina " + view.page + "/" + totalPages)));
        }
        inv.setItem(49, simpleItem(Material.HOPPER,
            "<!italic><gold><bold>Auto-eliminar: <red>" + del.size() + "<gray>/<white>" + g.prizes.size(),
            List.of("<!italic><gray>Lo marcado con <red>✖<gray> se elimina al salir.",
                "<!italic><gray>No entra ni ocupa espacio en tu inventario.",
                "<!italic><gray>Tu garantia (pity) funciona igual.",
                "<!italic><dark_gray>Los cambios se guardan solos.")));
        if (view.page + 1 < totalPages) {
            inv.setItem(51, simpleItem(Material.ARROW, "<!italic><yellow>Pagina siguiente ▶",
                List.of("<!italic><gray>Ir a la pagina " + (view.page + 2) + "/" + totalPages)));
        }
        inv.setItem(53, simpleItem(Material.BARRIER, "<!italic><red>Cerrar", List.of()));
    }

    private ItemStack prizeItem(PrizeDef pr, boolean isDel, boolean lucky) {
        Material mat = Material.matchMaterial(pr.material.toUpperCase(Locale.ROOT));
        if (mat == null || !mat.isItem()) mat = Material.PAPER;
        ItemStack it = new ItemStack(mat, Math.max(1, Math.min(64, pr.amount)));
        ItemMeta meta = it.getItemMeta();
        if (!pr.model.isEmpty()) {
            NamespacedKey mk = NamespacedKey.fromString("astral:" + pr.model);
            if (mk != null) meta.setItemModel(mk);
        }
        String rCol = rarityColor(pr.rarity);
        meta.displayName(MM.deserialize(isDel
            ? "<!italic><red><bold>✖ </bold></red><gray><strikethrough>" + pr.name + "</strikethrough> <red>[ELIMINAR]"
            : "<!italic>" + rCol + "<bold>" + pr.name));
        List<Component> lore = new ArrayList<>();
        lore.add(MM.deserialize("<!italic><dark_gray>━━━━━━━━━━━━━━━━━━"));
        lore.add(MM.deserialize("<!italic><gray>Rareza: " + rarityMini(pr.rarity)));
        lore.add(MM.deserialize("<!italic>" + starsMini(pr.rarity)));
        lore.add(MM.deserialize("<!italic><gray>Probabilidad: <yellow><bold>" + fmtPct(pr.weight) + "%"));
        if (lucky && Math.abs(pr.weightLuck - pr.weight) > 0.0001) {
            lore.add(MM.deserialize("<!italic><green>Con suerte activa: <yellow><bold>" + fmtPct(pr.weightLuck) + "%"));
        }
        lore.add(MM.deserialize("<!italic><dark_gray>━━━━━━━━━━━━━━━━━━"));
        if (isDel) {
            lore.add(MM.deserialize("<!italic><red><bold>✖ SE AUTO-ELIMINA"));
            lore.add(MM.deserialize("<!italic><yellow>Clic para volver a guardar"));
        } else {
            lore.add(MM.deserialize("<!italic><green><bold>✔ SE GUARDA"));
            lore.add(MM.deserialize("<!italic><yellow>Clic para marcar auto-eliminar"));
        }
        meta.lore(lore);
        if (!isDel && (pr.rarity.equals("epic") || pr.rarity.equals("legendary"))) {
            meta.setEnchantmentGlintOverride(true);
        }
        meta.addItemFlags(ItemFlag.values());
        it.setItemMeta(meta);
        return it;
    }

    private ItemStack statusItem(PrizeDef pr, boolean isDel) {
        if (isDel) {
            return simpleItem(Material.BARRIER, "<!italic><red><bold>✖ AUTO-ELIMINAR",
                List.of("<!italic><red>" + pr.name,
                    "<!italic><gray>Si te sale, se elimina al instante.",
                    "<!italic><gray>No ocupa espacio en tu inventario.",
                    "<!italic><yellow>Clic para volver a guardar"));
        }
        return simpleItem(Material.LIME_STAINED_GLASS_PANE, "<!italic><green><bold>✔ GUARDAR",
            List.of("<!italic><white>" + pr.name,
                "<!italic><gray>Si te sale, lo recibis normal.",
                "<!italic><yellow>Clic para marcar auto-eliminar"));
    }

    @EventHandler(priority = EventPriority.HIGHEST)
    public void onFilterDrag(InventoryDragEvent e) {
        InventoryHolder h = e.getView().getTopInventory().getHolder();
        if (h instanceof FilterView || h instanceof SelectorView || h instanceof ConfirmCustomView) e.setCancelled(true);
    }

    @EventHandler(priority = EventPriority.HIGHEST)
    public void onFilterClick(InventoryClickEvent e) {
        InventoryHolder h = e.getView().getTopInventory().getHolder();
        if (!(h instanceof FilterView) && !(h instanceof SelectorView) && !(h instanceof ConfirmCustomView)) return;
        e.setCancelled(true);
        if (!(e.getWhoClicked() instanceof Player p)) return;
        int raw = e.getRawSlot();
        if (raw < 0 || raw >= e.getView().getTopInventory().getSize()) return;

        if (h instanceof ConfirmCustomView) {
            handleConfirmCustomClick(p, (ConfirmCustomView) h, raw);
            return;
        }

        if (h instanceof SelectorView) {
            if (raw == 11) { p.playSound(p.getLocation(), Sound.UI_BUTTON_CLICK, 0.7f, 1.0f); openFilter(p, "gacha_rpg", 0, "selector"); }
            else if (raw == 13) { p.playSound(p.getLocation(), Sound.UI_BUTTON_CLICK, 0.7f, 1.0f); openFilter(p, "gacha_monturas", 0, "selector"); }
            else if (raw == 15) { p.playSound(p.getLocation(), Sound.UI_BUTTON_CLICK, 0.7f, 1.0f); openFilter(p, "gacha_cosmeticos", 0, "selector"); }
            else if (raw == 22) p.closeInventory();
            return;
        }

        FilterView view = (FilterView) h;
        GachaDef g = catalog.get(view.gid);
        if (g == null) return;

        // Filas 0..3: premio o boton de estado justo debajo.
        if (raw < 36) {
            int row = raw / 9;
            int col = raw % 9;
            int slotIndex = (row < 2 ? 0 : 9) + col;
            int prizeIndex = view.page * PER_PAGE + slotIndex;
            if (prizeIndex >= g.prizes.size()) return;
            PrizeDef pr = g.prizes.get(prizeIndex);
            boolean nowMarked = toggleMarked(p, view.gid, pr.id);
            p.playSound(p.getLocation(), nowMarked ? Sound.BLOCK_NOTE_BLOCK_BASS : Sound.BLOCK_NOTE_BLOCK_PLING, 0.7f, nowMarked ? 0.8f : 1.4f);
            renderFilter(p, view);
            return;
        }

        // Fila 4: botones rapidos de rareza (36..36+rarities-1) y Limpiar todo (44).
        if (raw >= 36 && raw < 36 + g.rarities.size()) {
            String rar = g.rarities.get(raw - 36);
            boolean nowAllMarked = toggleRarity(p, view.gid, rar);
            p.playSound(p.getLocation(), nowAllMarked ? Sound.BLOCK_NOTE_BLOCK_BASS : Sound.BLOCK_NOTE_BLOCK_PLING, 0.8f, nowAllMarked ? 0.75f : 1.5f);
            renderFilter(p, view);
            return;
        }
        if (raw == 44) {
            clearMarked(p, view.gid);
            p.playSound(p.getLocation(), Sound.BLOCK_NOTE_BLOCK_PLING, 0.8f, 1.6f);
            renderFilter(p, view);
            return;
        }

        // Fila 5: navegacion.
        int totalPages = Math.max(1, (g.prizes.size() + PER_PAGE - 1) / PER_PAGE);
        if (raw == 45) {
            p.playSound(p.getLocation(), Sound.UI_BUTTON_CLICK, 0.7f, 1.0f);
            if (view.backMenu.equals("selector")) {
                openSelector(p);
            } else if (view.backMenu.equals("none")) {
                p.closeInventory();
            } else {
                String target = view.backMenu;
                p.closeInventory();
                Bukkit.getScheduler().runTaskLater(plugin, () -> {
                    if (p.isOnline()) Bukkit.dispatchCommand(Bukkit.getConsoleSender(), "dm open " + target + " " + p.getName());
                }, 1L);
            }
        } else if (raw == 47 && view.page > 0) {
            p.playSound(p.getLocation(), Sound.UI_BUTTON_CLICK, 0.7f, 1.0f);
            openFilter(p, view.gid, view.page - 1, view.backMenu);
        } else if (raw == 51 && view.page + 1 < totalPages) {
            p.playSound(p.getLocation(), Sound.UI_BUTTON_CLICK, 0.7f, 1.0f);
            openFilter(p, view.gid, view.page + 1, view.backMenu);
        } else if (raw == 53) {
            p.closeInventory();
        }
    }

    private static ItemStack pane(Material mat, String name) {
        ItemStack it = new ItemStack(mat);
        ItemMeta m = it.getItemMeta();
        m.displayName(Component.text(name));
        m.addItemFlags(ItemFlag.values());
        it.setItemMeta(m);
        return it;
    }

    private static ItemStack simpleItem(Material mat, String nameMini, List<String> loreMini) {
        ItemStack it = new ItemStack(mat);
        ItemMeta m = it.getItemMeta();
        m.displayName(MM.deserialize(nameMini));
        if (!loreMini.isEmpty()) {
            List<Component> l = new ArrayList<>();
            for (String line : loreMini) l.add(MM.deserialize(line));
            m.lore(l);
        }
        m.addItemFlags(ItemFlag.values());
        it.setItemMeta(m);
        return it;
    }

    private static String rarityColor(String r) {
        return switch (r) {
            case "trash" -> "<dark_gray>";
            case "uncommon" -> "<green>";
            case "rare" -> "<aqua>";
            case "epic" -> "<light_purple>";
            case "legendary" -> "<gold>";
            default -> "<white>";
        };
    }

    private static String rarityName(String r) {
        return switch (r) {
            case "trash" -> "Basura";
            case "uncommon" -> "Poco comun";
            case "rare" -> "Raro";
            case "epic" -> "Epico";
            case "legendary" -> "Legendario";
            default -> "Comun";
        };
    }

    private static String rarityMini(String r) {
        return rarityColor(r) + (r.equals("legendary") ? "<bold>" : "") + rarityName(r);
    }

    private static Material rarityMaterial(String r) {
        return switch (r) {
            case "trash" -> Material.DIRT;
            case "uncommon" -> Material.LIME_DYE;
            case "rare" -> Material.LIGHT_BLUE_DYE;
            case "epic" -> Material.MAGENTA_DYE;
            case "legendary" -> Material.GOLD_INGOT;
            default -> Material.WHITE_DYE;
        };
    }

    private static String starsMini(String r) {
        if (r.equals("trash")) return "<dark_gray>☆☆☆☆☆";
        int s = switch (r) {
            case "legendary" -> 5;
            case "epic" -> 4;
            case "rare" -> 3;
            case "uncommon" -> 2;
            default -> 1;
        };
        return rarityColor(r) + "★".repeat(s) + "<dark_gray>" + "★".repeat(5 - s);
    }

    private static String fmtPct(double v) {
        return String.format(Locale.ROOT, "%.2f", v).replaceAll("0+$", "").replaceAll("\\.$", "");
    }

    private static String fmtInt(long v) {
        return String.format(Locale.ROOT, "%,d", v).replace(',', '.');
    }

    private static String fmtMoney(long v) {
        return fmtInt(v) + "$";
    }

    private static String fmtMoneyDouble(double v) {
        return fmtInt((long) Math.floor(Math.max(0.0, v))) + "$";
    }

    private static Material gachaIcon(String gid) {
        return switch (gid) {
            case "gacha_monturas" -> Material.SADDLE;
            case "gacha_cosmeticos" -> Material.NAME_TAG;
            default -> Material.AMETHYST_SHARD;
        };
    }

    // ------------------------------------------------------------------ Tiradas personalizadas (+50)
    static int parseCustomCount(String raw) {
        if (raw == null) return -1;
        String s = raw.strip();
        if (s.matches("\\d{1,3}([.,]\\d{3})+")) s = s.replace(".", "").replace(",", "");
        if (!s.matches("\\d+")) return -1;
        try {
            long val = Long.parseLong(s);
            if (val < 1 || val > MAX_CUSTOM_ROLLS) return -1;
            return (int) val;
        } catch (NumberFormatException ex) {
            return -1;
        }
    }

    private Object[] vaultEconomy() {
        try {
            var vault = Bukkit.getPluginManager().getPlugin("Vault");
            if (vault == null || !vault.isEnabled()) return null;
            Class<?> economyClass = Class.forName("net.milkbowl.vault.economy.Economy", true, vault.getClass().getClassLoader());
            var reg = Bukkit.getServicesManager().getRegistration(economyClass);
            if (reg == null) return null;
            Object provider = reg.getProvider();
            if (provider == null) return null;
            return new Object[] { economyClass, provider };
        } catch (ReflectiveOperationException | RuntimeException ex) {
            plugin.getLogger().warning("Vault no disponible en AstralGacha: " + ex.getClass().getSimpleName());
            return null;
        }
    }

    private double economyBalance(Player p) {
        Object[] eco = vaultEconomy();
        if (eco == null) return -1.0;
        try {
            Class<?> economyClass = (Class<?>) eco[0];
            return (double) economyClass.getMethod("getBalance", OfflinePlayer.class).invoke(eco[1], p);
        } catch (ReflectiveOperationException | RuntimeException ex) {
            plugin.getLogger().warning("No se pudo leer saldo Vault: " + ex.getClass().getSimpleName());
            return -1.0;
        }
    }

    private boolean economyWithdraw(Player p, double amount) {
        if (amount <= 0 || !Double.isFinite(amount)) return false;
        Object[] eco = vaultEconomy();
        if (eco == null) return false;
        try {
            Class<?> economyClass = (Class<?>) eco[0];
            boolean has = (boolean) economyClass.getMethod("has", OfflinePlayer.class, double.class).invoke(eco[1], p, amount);
            if (!has) return false;
            Object res = economyClass.getMethod("withdrawPlayer", OfflinePlayer.class, double.class).invoke(eco[1], p, amount);
            return res != null && (boolean) res.getClass().getMethod("transactionSuccess").invoke(res);
        } catch (ReflectiveOperationException | RuntimeException ex) {
            plugin.getLogger().warning("Error al cobrar tirada personalizada: " + ex.getClass().getSimpleName());
            return false;
        }
    }

    void startCustom(Player p, String gid, String backMenu) {
        GachaDef g = catalog.get(gid);
        if (g == null) return;
        p.closeInventory();
        String safeBack = (backMenu == null || backMenu.isEmpty()) ? "none" : backMenu;
        long deadline = System.currentTimeMillis() + CUSTOM_PROMPT_TIMEOUT_MS;
        CustomPrompt prompt = new CustomPrompt(gid, safeBack, deadline);
        customPrompts.put(p.getUniqueId(), prompt);

        double bal = economyBalance(p);
        String balInfo = "";
        if (bal >= 0) {
            long maxAff = Math.min((long) MAX_CUSTOM_ROLLS, (long) Math.floor(bal / g.cost));
            balInfo = " <dark_gray>· <gray>Tu saldo: <yellow>" + fmtMoneyDouble(bal)
                + "</yellow> <gray>(hasta <white>" + fmtInt(maxAff) + "</white> tiradas)";
        }
        p.sendMessage(MM.deserialize("<color:" + g.color + "><bold>✦ " + g.title + " — Otra cantidad</bold></color>"));
        p.sendMessage(MM.deserialize("<white>Escribi en el chat cuantas tiradas queres <gray>(1 a " + fmtInt(MAX_CUSTOM_ROLLS) + ", incluso mas de 50)."));
        p.sendMessage(MM.deserialize("<gray>Precio por tirada: <yellow>" + fmtMoney(g.cost) + "</yellow>" + balInfo));
        p.sendMessage(MM.deserialize("<dark_gray>Antes de cobrar te mostramos cuanto vas a pagar. Escribi <white>cancelar</white> para salir (30 s)."));
        p.playSound(p.getLocation(), Sound.UI_BUTTON_CLICK, 0.7f, 1.1f);

        Bukkit.getScheduler().runTaskLater(plugin, () -> {
            if (customPrompts.remove(p.getUniqueId(), prompt) && p.isOnline()) {
                p.sendMessage(MM.deserialize("<gray>Se acabo el tiempo para elegir la cantidad de tiradas."));
            }
        }, 600L);
    }

    @EventHandler(priority = EventPriority.LOWEST)
    public void onCustomChat(io.papermc.paper.event.player.AsyncChatEvent e) {
        if (!customPrompts.containsKey(e.getPlayer().getUniqueId())) return;
        e.setCancelled(true);
        String text = PlainTextComponentSerializer.plainText().serialize(e.message());
        Bukkit.getScheduler().runTask(plugin, () -> acceptCustomInput(e.getPlayer(), text));
    }

    @EventHandler
    public void onCustomQuit(PlayerQuitEvent e) {
        customPrompts.remove(e.getPlayer().getUniqueId());
    }

    void acceptCustomInput(Player p, String raw) {
        CustomPrompt prompt = customPrompts.get(p.getUniqueId());
        if (prompt == null) return;
        if (System.currentTimeMillis() > prompt.deadline) {
            customPrompts.remove(p.getUniqueId(), prompt);
            p.sendMessage(MM.deserialize("<gray>Se acabo el tiempo para elegir la cantidad de tiradas."));
            return;
        }
        String text = raw == null ? "" : raw.strip();
        if (text.equalsIgnoreCase("cancelar") || text.equalsIgnoreCase("salir")) {
            customPrompts.remove(p.getUniqueId(), prompt);
            p.sendMessage(MM.deserialize("<gray>Tirada cancelada."));
            reopenBackMenu(p, prompt.backMenu);
            return;
        }
        int count = parseCustomCount(text);
        if (count < 1) {
            p.sendMessage(MM.deserialize("<red>Numero invalido. <gray>Escribi un numero entero entre <white>1</white> y <white>"
                + fmtInt(MAX_CUSTOM_ROLLS) + "</white> (o <white>cancelar</white>)."));
            p.playSound(p.getLocation(), Sound.ENTITY_VILLAGER_NO, 0.7f, 1.0f);
            return;
        }
        customPrompts.remove(p.getUniqueId(), prompt);
        openConfirmCustom(p, prompt.gid, count, prompt.backMenu);
    }

    void openConfirmCustom(Player p, String gid, int count, String backMenu) {
        GachaDef g = catalog.get(gid);
        if (g == null) return;
        int clamped = Math.max(1, Math.min(MAX_CUSTOM_ROLLS, count));
        ConfirmCustomView holder = new ConfirmCustomView(p.getUniqueId(), gid, backMenu == null ? "none" : backMenu, clamped);
        Component title = MM.deserialize("<dark_gray>Confirmar · <color:" + g.color + "><bold>" + g.title);
        Inventory inv = Bukkit.createInventory(holder, 27, title);
        holder.inv = inv;
        renderConfirmCustom(p, holder);
        p.openInventory(inv);
    }

    private void renderConfirmCustom(Player p, ConfirmCustomView view) {
        GachaDef g = catalog.get(view.gid);
        if (g == null) return;
        Inventory inv = view.inv;
        ItemStack fill = pane(Material.BLACK_STAINED_GLASS_PANE, " ");
        for (int i = 0; i < 27; i++) inv.setItem(i, fill);

        long totalCost = Math.multiplyExact((long) g.cost, (long) view.count);
        double bal = economyBalance(p);
        boolean ecoOk = bal >= 0;
        boolean canAfford = ecoOk && bal + 1e-6 >= (double) totalCost;
        long maxAff = ecoOk ? Math.min((long) MAX_CUSTOM_ROLLS, (long) Math.floor(bal / g.cost)) : 0L;

        // Fila 0: saldo actual
        List<String> saldoLore = ecoOk
            ? List.of("<!italic><yellow><bold>" + fmtMoneyDouble(bal),
                "<!italic><gray>Te alcanza hasta <white>" + fmtInt(maxAff) + " <gray>tiradas.")
            : List.of("<!italic><red>Economia no disponible.");
        inv.setItem(4, simpleItem(Material.GOLD_NUGGET, "<!italic><gold><bold>Tu saldo", saldoLore));

        // Fila 1: ajustes rapidos + resumen con precio total bien visible
        if (view.count > 1) {
            int n50 = Math.max(1, view.count - 50);
            inv.setItem(10, simpleItem(Material.RED_DYE, "<!italic><red><bold>-50 tiradas",
                List.of("<!italic><gray>Pasar a <white>" + fmtInt(n50) + " <gray>tiradas",
                    "<!italic><gray>Total: <yellow>" + fmtMoney((long) g.cost * n50))));
            int n10 = Math.max(1, view.count - 10);
            inv.setItem(11, simpleItem(Material.ORANGE_DYE, "<!italic><gold><bold>-10 tiradas",
                List.of("<!italic><gray>Pasar a <white>" + fmtInt(n10) + " <gray>tiradas",
                    "<!italic><gray>Total: <yellow>" + fmtMoney((long) g.cost * n10))));
        }

        List<String> summaryLore = new ArrayList<>();
        summaryLore.add("<!italic><dark_gray>━━━━━━━━━━━━━━━━━━");
        summaryLore.add("<!italic><gray>Gacha: <color:" + g.color + ">" + g.title);
        summaryLore.add("<!italic><gray>Tiradas: <white><bold>" + fmtInt(view.count));
        summaryLore.add("<!italic><gray>Precio por tirada: <yellow>" + fmtMoney(g.cost));
        summaryLore.add("<!italic>");
        summaryLore.add("<!italic><gold><bold>Vas a pagar: <yellow><bold>" + fmtMoney(totalCost));
        if (ecoOk) {
            summaryLore.add("<!italic><gray>Tu saldo: <white>" + fmtMoneyDouble(bal));
            if (canAfford) {
                summaryLore.add("<!italic><gray>Saldo despues: <green>" + fmtMoneyDouble(bal - totalCost));
            } else {
                summaryLore.add("<!italic><red><bold>Te faltan: <yellow>" + fmtMoneyDouble(totalCost - bal));
            }
        } else {
            summaryLore.add("<!italic><red>Economia no disponible.");
        }
        summaryLore.add("<!italic><dark_gray>━━━━━━━━━━━━━━━━━━");
        summaryLore.add("<!italic><gray>Suma <white>" + fmtInt(view.count) + " <gray>" + (view.count == 1 ? "tirada" : "tiradas") + " a tu garantia.");
        if (view.count > 1) {
            summaryLore.add("<!italic><dark_gray>Gira 1 ruleta y despues llegan los otros " + fmtInt(view.count - 1) + " premios.");
        }
        ItemStack summary = simpleItem(gachaIcon(view.gid), "<!italic><color:" + g.color + "><bold>Tirar x" + fmtInt(view.count), summaryLore);
        ItemMeta sm = summary.getItemMeta();
        sm.setEnchantmentGlintOverride(true);
        summary.setItemMeta(sm);
        inv.setItem(13, summary);

        if (view.count < MAX_CUSTOM_ROLLS) {
            int p10 = Math.min(MAX_CUSTOM_ROLLS, view.count + 10);
            inv.setItem(15, simpleItem(Material.LIME_DYE, "<!italic><green><bold>+10 tiradas",
                List.of("<!italic><gray>Pasar a <white>" + fmtInt(p10) + " <gray>tiradas",
                    "<!italic><gray>Total: <yellow>" + fmtMoney((long) g.cost * p10))));
            int p50 = Math.min(MAX_CUSTOM_ROLLS, view.count + 50);
            inv.setItem(16, simpleItem(Material.GREEN_DYE, "<!italic><dark_green><bold>+50 tiradas",
                List.of("<!italic><gray>Pasar a <white>" + fmtInt(p50) + " <gray>tiradas",
                    "<!italic><gray>Total: <yellow>" + fmtMoney((long) g.cost * p50))));
        }

        // Fila 2: volver, escribir otro numero, confirmar, maximo que alcanza, cerrar
        String backLabel = view.backMenu.equals("none") ? "<!italic><white>Cerrar" : "<!italic><white>Volver al Gacha";
        inv.setItem(18, simpleItem(Material.ARROW, backLabel, List.of()));
        inv.setItem(20, simpleItem(Material.NAME_TAG, "<!italic><yellow><bold>Escribir otro numero",
            List.of("<!italic><gray>Volve al chat para poner",
                "<!italic><gray>el numero de tiradas que quieras.")));

        if (canAfford) {
            ItemStack confirm = simpleItem(Material.EMERALD_BLOCK, "<!italic><green><bold>✔ Confirmar y pagar",
                List.of("<!italic><gray>Tiradas: <white><bold>" + fmtInt(view.count),
                    "<!italic><gray>Total a pagar: <gold><bold>" + fmtMoney(totalCost),
                    "<!italic><gray>Saldo despues: <green>" + fmtMoneyDouble(bal - totalCost),
                    "<!italic>",
                    "<!italic><green><bold>Clic para pagar y tirar"));
            ItemMeta cm = confirm.getItemMeta();
            cm.setEnchantmentGlintOverride(true);
            confirm.setItemMeta(cm);
            inv.setItem(22, confirm);
        } else {
            List<String> noLore = new ArrayList<>();
            noLore.add("<!italic><gray>Total a pagar: <yellow>" + fmtMoney(totalCost));
            if (ecoOk) {
                noLore.add("<!italic><gray>Tu saldo: <white>" + fmtMoneyDouble(bal));
                noLore.add("<!italic><red>Te faltan: <yellow>" + fmtMoneyDouble(totalCost - bal));
            } else {
                noLore.add("<!italic><red>La economia no esta disponible.");
            }
            noLore.add("<!italic>");
            noLore.add("<!italic><yellow>Baja la cantidad o escribi otro numero.");
            inv.setItem(22, simpleItem(Material.BARRIER, "<!italic><red><bold>✖ No te alcanza", noLore));
        }

        if (maxAff >= 1) {
            inv.setItem(24, simpleItem(Material.GOLD_INGOT, "<!italic><gold><bold>Maximo que me alcanza (x" + fmtInt(maxAff) + ")",
                List.of("<!italic><gray>Total: <yellow>" + fmtMoney(maxAff * (long) g.cost),
                    "<!italic><yellow>Clic para poner esta cantidad")));
        }
        inv.setItem(26, simpleItem(Material.BARRIER, "<!italic><red>Cancelar", List.of()));
    }

    private void handleConfirmCustomClick(Player p, ConfirmCustomView view, int raw) {
        if (!p.getUniqueId().equals(view.owner)) return;
        GachaDef g = catalog.get(view.gid);
        if (g == null) return;
        if (raw == 10 && view.count > 1) {
            view.count = Math.max(1, view.count - 50);
            p.playSound(p.getLocation(), Sound.UI_BUTTON_CLICK, 0.7f, 0.9f);
            renderConfirmCustom(p, view);
        } else if (raw == 11 && view.count > 1) {
            view.count = Math.max(1, view.count - 10);
            p.playSound(p.getLocation(), Sound.UI_BUTTON_CLICK, 0.7f, 0.95f);
            renderConfirmCustom(p, view);
        } else if (raw == 15 && view.count < MAX_CUSTOM_ROLLS) {
            view.count = Math.min(MAX_CUSTOM_ROLLS, view.count + 10);
            p.playSound(p.getLocation(), Sound.UI_BUTTON_CLICK, 0.7f, 1.05f);
            renderConfirmCustom(p, view);
        } else if (raw == 16 && view.count < MAX_CUSTOM_ROLLS) {
            view.count = Math.min(MAX_CUSTOM_ROLLS, view.count + 50);
            p.playSound(p.getLocation(), Sound.UI_BUTTON_CLICK, 0.7f, 1.1f);
            renderConfirmCustom(p, view);
        } else if (raw == 24) {
            double bal = economyBalance(p);
            if (bal >= g.cost) {
                view.count = (int) Math.min((long) MAX_CUSTOM_ROLLS, (long) Math.floor(bal / g.cost));
                p.playSound(p.getLocation(), Sound.UI_BUTTON_CLICK, 0.7f, 1.2f);
                renderConfirmCustom(p, view);
            }
        } else if (raw == 20) {
            startCustom(p, view.gid, view.backMenu);
        } else if (raw == 18) {
            p.playSound(p.getLocation(), Sound.UI_BUTTON_CLICK, 0.7f, 1.0f);
            p.closeInventory();
            reopenBackMenu(p, view.backMenu);
        } else if (raw == 26) {
            p.closeInventory();
        } else if (raw == 22) {
            if (view.consumed) return;
            if (!authenticated(p)) {
                p.sendMessage(MM.deserialize("<red>Primero inicia sesion."));
                p.closeInventory();
                return;
            }
            int count = view.count;
            if (count < 1 || count > MAX_CUSTOM_ROLLS) return;
            long totalCost = Math.multiplyExact((long) g.cost, (long) count);
            double bal = economyBalance(p);
            if (bal < 0) {
                p.playSound(p.getLocation(), Sound.ENTITY_VILLAGER_NO, 0.9f, 1.0f);
                p.sendMessage(MM.deserialize("<red>La economia no esta disponible en este momento."));
                renderConfirmCustom(p, view);
                return;
            }
            if (bal + 1e-6 < (double) totalCost) {
                p.playSound(p.getLocation(), Sound.ENTITY_VILLAGER_NO, 0.9f, 1.0f);
                p.sendMessage(MM.deserialize("<red>No te alcanza: cuesta <yellow>" + fmtMoney(totalCost)
                    + "<red> y te faltan <yellow>" + fmtMoneyDouble(totalCost - bal) + "<red>. <gray>(/balance)"));
                renderConfirmCustom(p, view);
                return;
            }
            view.consumed = true;
            if (!economyWithdraw(p, (double) totalCost)) {
                view.consumed = false;
                p.playSound(p.getLocation(), Sound.ENTITY_VILLAGER_NO, 0.9f, 1.0f);
                p.sendMessage(MM.deserialize("<red>No te alcanza: cuesta <yellow>" + fmtMoney(totalCost) + "<red>. <gray>(/balance)"));
                renderConfirmCustom(p, view);
                return;
            }
            p.closeInventory();
            p.playSound(p.getLocation(), Sound.BLOCK_AMETHYST_BLOCK_CHIME, 1.0f, 1.0f);
            p.sendMessage(MM.deserialize("<green>Pagaste <yellow>" + fmtMoney(totalCost) + "<green> por <white>"
                + fmtInt(count) + (count == 1 ? " tirada" : " tiradas") + "<green> en la " + g.nameMini + "<green>."));
            if (count > 1) {
                p.sendMessage(MM.deserialize("<gray>Gira la ruleta... cuando termine te llegan los otros <yellow>"
                    + fmtInt(count - 1) + "<gray> premios."));
            }
            enqueue(p, view.gid, count);
        }
    }

    private void reopenBackMenu(Player p, String backMenu) {
        if (backMenu == null || backMenu.isEmpty() || backMenu.equals("none") || backMenu.equals("selector")) return;
        Bukkit.getScheduler().runTaskLater(plugin, () -> {
            if (p.isOnline()) Bukkit.dispatchCommand(Bukkit.getConsoleSender(), "dm open " + backMenu + " " + p.getName());
        }, 1L);
    }

    // ------------------------------------------------------------------ Entrega con filtro auto-eliminar
    void deliver(Player p, String gid, String pid) {
        GachaDef g = catalog.get(gid);
        if (g == null) return;
        PrizeDef pr = g.byId.get(pid);
        if (pr == null) {
            plugin.getLogger().warning("Premio desconocido en " + gid + ": " + pid);
            return;
        }
        boolean autoDel = filtroEnabled(p) && isMarked(p, gid, pid);
        int batchTotal = 1;
        boolean isFirst = true;
        String raw = data(p);
        if (gid.equals(waiting.get(p.getUniqueId())) && !raw.isEmpty()) {
            String[] job = raw.split(";", 2)[0].split(",");
            isFirst = Boolean.parseBoolean(job[3]);
            batchTotal = job.length >= 5 ? Integer.parseInt(job[4]) : Integer.parseInt(job[1]);
        }
        if (autoDel) {
            if (batchTotal > 1) {
                batchDeleted.merge(p.getUniqueId(), 1, Integer::sum);
                if (isFirst) {
                    p.sendMessage(MM.deserialize("<dark_gray>✖ Auto-eliminado: <gray>" + pr.name + " <dark_gray>(filtro activo)"));
                    p.playSound(p.getLocation(), Sound.ENTITY_ITEM_BREAK, 0.35f, 1.4f);
                }
            } else {
                p.sendMessage(MM.deserialize("<dark_gray>✖ Auto-eliminado: <gray>" + pr.name + " <dark_gray>(filtro de " + g.title + ")"));
                p.playSound(p.getLocation(), Sound.ENTITY_ITEM_BREAK, 0.35f, 1.4f);
            }
            return;
        }
        for (String cmd : pr.commands) {
            Bukkit.dispatchCommand(Bukkit.getConsoleSender(), cmd.replace("%player%", p.getName()));
        }
        p.sendMessage(MM.deserialize("<gray>Ganaste <white>" + pr.name + " <gray>en la " + g.nameMini + "<gray>!"));
        if (!pr.broadcast.isEmpty()) {
            Bukkit.dispatchCommand(Bukkit.getConsoleSender(), pr.broadcast.replace("%player%", p.getName()));
        }
    }

    // ------------------------------------------------------------------ Cola pagada persistente
    private void warnFull(Player p, int need, String left) {
        p.sendActionBar(MM.deserialize(
            "<red>Inventario lleno</red> <gray>- libera <yellow>" + need + "</yellow> lugar" + (need > 1 ? "es" : "")
                + " para seguir (" + left + " tirada" + (left.equals("1") ? "" : "s") + " guardada" + (left.equals("1") ? "" : "s") + ")"));
        long now = System.currentTimeMillis();
        Long last = full.get(p.getUniqueId());
        if (last == null || now - last > 60000) {
            full.put(p.getUniqueId(), now);
            p.sendMessage(MM.deserialize(
                "<gold>(!)</gold> <gray>Tus premios del gacha estan en pausa porque tu inventario esta lleno. "
                    + "Libera <yellow>" + need + "</yellow> lugar" + (need > 1 ? "es" : "") + " y siguen solos: no se pierde ninguna tirada."));
            p.playSound(p.getLocation(), Sound.BLOCK_NOTE_BLOCK_BASS, 1f, 0.8f);
        }
    }

    void enqueue(Player p, String gid, int count) {
        boolean lucky = p.getPersistentDataContainer().getOrDefault(luck, PersistentDataType.LONG, 0L) > System.currentTimeMillis();
        String data = data(p);
        save(p, data + (data.isEmpty() ? "" : ";") + gid + "," + count + "," + lucky + ",true," + count + ",0");
        pump(p);
    }

    private String data(Player p) { return p.getPersistentDataContainer().getOrDefault(pending, PersistentDataType.STRING, ""); }

    private void save(Player p, String data) {
        if (data.isEmpty()) p.getPersistentDataContainer().remove(pending);
        else p.getPersistentDataContainer().set(pending, PersistentDataType.STRING, data);
    }

    void ack(Player p, String gid) {
        if (!gid.equals(waiting.get(p.getUniqueId()))) return;
        String raw = data(p);
        if (raw.isEmpty()) { waiting.remove(p.getUniqueId()); return; }
        String[] jobs = raw.split(";", 2), job = jobs[0].split(",");
        int left = Integer.parseInt(job[1]) - 1;
        int total = job.length >= 5 ? Integer.parseInt(job[4]) : Integer.parseInt(job[1]);
        int deleted = (job.length >= 6 ? Integer.parseInt(job[5]) : 0) + Optional.ofNullable(batchDeleted.remove(p.getUniqueId())).orElse(0);
        if (left > 0) {
            save(p, job[0] + "," + left + "," + job[2] + ",false," + total + "," + deleted + (jobs.length > 1 ? ";" + jobs[1] : ""));
            if (total > 50) {
                GachaDef gd = catalog.get(gid);
                String label = gd != null ? "<color:" + gd.color + ">✦ " + gd.title + "</color>" : "<gold>✦ Gacha</gold>";
                p.sendActionBar(MM.deserialize(label + " <gray>· Progreso: <yellow>" + fmtInt(total - left) + "<gray>/<white>" + fmtInt(total)));
            }
        } else {
            save(p, jobs.length > 1 ? jobs[1] : "");
            if (total > 50) {
                GachaDef gd = catalog.get(gid);
                String gname = gd != null ? gd.nameMini : gid;
                p.sendMessage(MM.deserialize("<green>Listo: <white>" + fmtInt(total) + " tiradas <green>en la " + gname + "<green>."));
            }
            if (total > 1 && deleted > 0) {
                p.sendMessage(MM.deserialize("<dark_gray>✖ Auto-eliminados en esta tirada: <red>" + deleted + "</red> de "
                    + total + " premios <dark_gray>(filtro activo)."));
            }
        }
        waiting.remove(p.getUniqueId());
        p.getPersistentDataContainer().remove(flight);
        Bukkit.getScheduler().runTask(plugin, () -> pump(p));
    }

    private boolean authenticated(Player p) {
        var auth = Bukkit.getPluginManager().getPlugin("AuthMe");
        if (auth == null || !auth.isEnabled()) return true;
        try {
            var api = Class.forName("fr.xephi.authme.api.v3.AuthMeApi", true, auth.getClass().getClassLoader());
            return (boolean) api.getMethod("isAuthenticated", Player.class).invoke(api.getMethod("getInstance").invoke(null), p);
        } catch (ReflectiveOperationException ex) { return false; }
    }

    private Object crate(String name) throws ReflectiveOperationException {
        var cc = Bukkit.getPluginManager().getPlugin("CrazyCrates");
        if (cc == null || !cc.isEnabled()) throw new IllegalStateException("CrazyCrates no disponible");
        Object platform = cc.getClass().getMethod("getPlatform").invoke(cc);
        Object manager = platform.getClass().getMethod("getCrateManager").invoke(platform);
        Object result = manager.getClass().getMethod("getCrateFromName", String.class).invoke(manager, name);
        if (result == null) throw new IllegalStateException("Falta caja " + name);
        return result;
    }

    private int maxNeededSlots(Player p, String gid, boolean guaranteed) {
        GachaDef g = catalog.get(gid);
        if (g == null) return NEED.getOrDefault(gid, 1);
        Set<String> del = filtroEnabled(p) ? marked(p, gid) : Set.of();
        int max = 0;
        for (PrizeDef pr : g.prizes) {
            if (guaranteed && !pr.rarity.equals("epic") && !pr.rarity.equals("legendary")) continue;
            if (del.contains(pr.id)) continue;
            if (pr.slots > max) max = pr.slots;
        }
        return max;
    }

    private String extractDeliverId(Object prizeObj) {
        try {
            @SuppressWarnings("unchecked")
            List<String> cmds = (List<String>) prizeObj.getClass().getMethod("getCommands").invoke(prizeObj);
            if (cmds == null) return null;
            for (String cmd : cmds) {
                String[] parts = cmd.trim().split("\\s+");
                if (parts.length >= 5 && parts[0].equalsIgnoreCase("astralgacha") && parts[3].equalsIgnoreCase("deliver")) {
                    return parts[4];
                }
            }
        } catch (ReflectiveOperationException ignored) {}
        return null;
    }

    private void pump(Player p) {
        if (!p.isOnline() || data(p).isEmpty() || waiting.containsKey(p.getUniqueId())) return;
        try {
            if (!authenticated(p)) return;
            String[] job = data(p).split(";", 2)[0].split(",");
            String gid = job[0];
            String objective = "pity_" + gid.substring(6);
            var board = Bukkit.getScoreboardManager().getMainScoreboard();
            var obj = board.getObjective(objective);
            if (obj == null) obj = board.registerNewObjective(objective, org.bukkit.scoreboard.Criteria.DUMMY, objective);
            var score = obj.getScore(p.getName());
            int before = score.getScore();
            String pausedSection = null;
            String recovery = p.getPersistentDataContainer().get(flight, PersistentDataType.STRING);
            if (recovery != null) {
                String[] previous = recovery.split(",", 3);
                if (previous.length == 3 && previous[0].equals(gid)) {
                    // Pausa previa por inventario lleno en first=false: conservar el mismo premio sin re-sortear.
                    pausedSection = previous[2];
                } else {
                    // Reinicio/logout durante la animacion sin premio confirmado: repetir la misma tirada.
                    if (previous[0].equals(gid)) { before = Integer.parseInt(previous[1]); score.setScore(before); }
                    p.getPersistentDataContainer().remove(flight);
                }
            }
            boolean guaranteed = before + 1 >= LIMITS.get(gid);
            String name = gid + (guaranteed ? "_garantia" : "") + (Boolean.parseBoolean(job[2]) ? "_suerte" : "");
            Object c = crate(name);
            Object cc = Bukkit.getPluginManager().getPlugin("CrazyCrates");
            Object platform = cc.getClass().getMethod("getPlatform").invoke(cc);
            Object cache = platform.getClass().getMethod("getCacheManager").invoke(platform);
            if ((boolean) cache.getClass().getMethod("hasOpeningCrate", UUID.class).invoke(cache, p.getUniqueId())) return;
            ClassLoader loader = c.getClass().getClassLoader();
            Class<?> prize = Class.forName("com.badbones69.crazycrates.paper.api.objects.Prize", true, loader);
            var give = Class.forName("com.badbones69.crazycrates.paper.api.PrizeManager", true, loader)
                .getMethod("givePrize", Player.class, c.getClass(), prize);
            boolean first = Boolean.parseBoolean(job[3]);
            int free = 0;
            for (var it : p.getInventory().getStorageContents()) if (it == null || it.getType().isAir()) free++;

            Object chosen = null;
            int need;
            boolean animate = first;
            if (first) {
                need = maxNeededSlots(p, gid, guaranteed);
                if (free < need) { warnFull(p, need, job[1]); return; }
                // CrazyCrates forceopen exige al menos 1 espacio libre; si todo lo posible esta marcado (need==0) y free==0, entregar directo.
                if (free == 0) animate = false;
            }
            if (!animate) {
                if (pausedSection != null) {
                    chosen = c.getClass().getMethod("getPrize", String.class).invoke(c, pausedSection);
                }
                if (chosen == null) chosen = c.getClass().getMethod("pickPrize", Player.class).invoke(c, p);
                if (chosen == null) throw new IllegalStateException("Sin premio disponible");
                String pid = extractDeliverId(chosen);
                GachaDef gd = catalog.get(gid);
                PrizeDef pr = (gd != null && pid != null) ? gd.byId.get(pid) : null;
                boolean autoDel = pid != null && filtroEnabled(p) && isMarked(p, gid, pid);
                need = autoDel ? 0 : (pr != null ? pr.slots : NEED.get(gid));
                if (free < need) {
                    String sec = (String) chosen.getClass().getMethod("getSectionName").invoke(chosen);
                    p.getPersistentDataContainer().set(flight, PersistentDataType.STRING, gid + "," + before + "," + sec);
                    warnFull(p, need, job[1]);
                    return;
                }
            }
            full.remove(p.getUniqueId());
            p.getPersistentDataContainer().set(flight, PersistentDataType.STRING, gid + "," + before);
            score.setScore(before + 1);
            waiting.put(p.getUniqueId(), gid);
            if (animate) {
                Bukkit.dispatchCommand(Bukkit.getConsoleSender(), "crates forceopen " + name + " " + p.getName());
                var counter = score;
                int prior = before;
                Bukkit.getScheduler().runTaskLater(plugin, () -> {
                    try {
                        if (waiting.containsKey(p.getUniqueId()) && !(boolean) cache.getClass()
                            .getMethod("hasOpeningCrate", UUID.class).invoke(cache, p.getUniqueId())) {
                            waiting.remove(p.getUniqueId());
                            counter.setScore(prior);
                            p.getPersistentDataContainer().remove(flight);
                        }
                    } catch (ReflectiveOperationException ex) { plugin.getLogger().warning(ex.toString()); }
                }, 2);
            } else give.invoke(null, p, c, chosen);
        } catch (Exception ex) {
            plugin.getLogger().warning("Gacha pendiente para " + p.getName() + ": " + ex.getClass().getSimpleName() + " " + ex.getMessage());
        }
    }
}
