package astral.stellarity;

import java.util.*;
import com.google.gson.*;
import org.bukkit.*;
import org.bukkit.attribute.*;
import org.bukkit.command.*;
import org.bukkit.entity.*;
import org.bukkit.event.*;
import org.bukkit.event.block.BlockBreakEvent;
import org.bukkit.event.entity.*;
import org.bukkit.event.inventory.*;
import org.bukkit.event.player.*;
import org.bukkit.inventory.*;
import org.bukkit.inventory.meta.ItemMeta;
import org.bukkit.persistence.PersistentDataType;
import org.bukkit.plugin.java.JavaPlugin;
import org.bukkit.craftbukkit.inventory.CraftItemStack;
import net.minecraft.core.component.DataComponents;
import net.minecraft.world.item.component.CustomData;
import net.minecraft.nbt.CompoundTag;
import net.kyori.adventure.text.Component;
import net.kyori.adventure.text.format.*;
import net.kyori.adventure.text.serializer.plain.PlainTextComponentSerializer;
import net.kyori.adventure.text.serializer.gson.GsonComponentSerializer;
import io.papermc.paper.datacomponent.DataComponentTypes;
import io.papermc.paper.datacomponent.item.TooltipDisplay;

/** Paper 26.1.2 / Java 25. Datos generados; los componentes stellarity:* nunca se reemplazan. */
public final class AstralStellarity extends JavaPlugin implements Listener {
    volatile JsonObject rows;
    NamespacedKey original;
    final Map<UUID, UUID> meleeTargets = new HashMap<>();
    final Map<UUID, String> projectiles = new HashMap<>();
    void remember(Entity projectile, String key) {
        projectiles.put(projectile.getUniqueId(),key);
        Bukkit.getScheduler().runTaskLater(this,()->projectiles.remove(projectile.getUniqueId()),1200);
    }
    public String[] priceInfo(ItemMeta meta) {
        var m=java.util.regex.Pattern.compile("[\"']?stellarity:item[\"']?\\s*:\\s*[\"']([a-z0-9_]+)[\"']").matcher(meta.getAsComponentString());
        if(!m.find() || !rows.has(m.group(1))) return null;
        var r=rows.getAsJsonObject(m.group(1));
        return new String[]{"stellarity_"+m.group(1),"stellarity_"+str(r,"kind"),Integer.toString(num(r,"tier"))};
    }
    public long fixedPrice(String id) { return val(rows.getAsJsonObject(id.substring("stellarity_".length())),"price")>0 ? (long)val(rows.getAsJsonObject(id.substring("stellarity_".length())),"price") : 0; }
    public boolean allowed(Player p) { return getConfig().getBoolean("publico", false) || p.getName().equals("ByTrainx"); }
    @Override public void onEnable() {
        original = new NamespacedKey(this, "original");
        saveDefaultConfig();
        if(!new java.io.File(getDataFolder(),"tiers.json").isFile()) saveResource("tiers.json",false);
        loadTable();
        getServer().getPluginManager().registerEvents(this, this);
        // Un tick: cubre loot por funciones y recalculos de Harvester sin recorrer entidades del mundo.
        getServer().getScheduler().runTaskTimer(this, () -> Bukkit.getOnlinePlayers().forEach(this::scan), 1, 1);
    }
    void loadTable() {
        try (var r = java.nio.file.Files.newBufferedReader(new java.io.File(getDataFolder(),"tiers.json").toPath(), java.nio.charset.StandardCharsets.UTF_8)) {
            rows = JsonParser.parseReader(r).getAsJsonObject();
        } catch (Exception e) { throw new IllegalStateException(e); }
    }
    public String id(ItemStack it) {
        if (it == null || it.getType().isAir()) return "";
        var n = CraftItemStack.asNMSCopy(it).get(DataComponents.CUSTOM_DATA);
        return n == null ? "" : n.copyTag().getStringOr("stellarity:item", "");
    }
    JsonObject row(ItemStack it) { return rows.has(id(it)) ? rows.getAsJsonObject(id(it)) : null; }
    static int num(JsonObject r, String k) { return r.has(k) ? r.get(k).getAsInt() : 0; }
    static double val(JsonObject r, String k) { return r.has(k) ? r.get(k).getAsDouble() : 0; }
    static String str(JsonObject r, String k) { return r.has(k) ? r.get(k).getAsString() : ""; }
    static boolean gear(JsonObject r) { return r != null && num(r,"tier") > 0 && !str(r,"kind").equals("horse"); }
    static boolean mine(AttributeModifier m) { return m.getKey().getNamespace().equals("astralstellarity"); }
    void attr(ItemMeta m, Attribute a, double value, String key, EquipmentSlotGroup slot) {
        m.addAttributeModifier(a, new AttributeModifier(new NamespacedKey(this, key), value, AttributeModifier.Operation.ADD_NUMBER, slot));
    }
    void remove(ItemMeta m, Attribute a) { m.removeAttributeModifier(a); }
    public double attackSpeed(ItemStack it) {
        var meta=it.getItemMeta();
        var mods=meta.hasAttributeModifiers() ? meta.getAttributeModifiers(Attribute.ATTACK_SPEED)
            : it.getType().getDefaultAttributeModifiers(EquipmentSlot.HAND).get(Attribute.ATTACK_SPEED);
        double base=4, scalar=0, multiplier=1;
        if(mods!=null) for(var m:mods) {
            if(!m.getSlotGroup().test(EquipmentSlot.HAND)) continue;
            switch(m.getOperation()) {
                case ADD_NUMBER -> base+=m.getAmount();
                case ADD_SCALAR -> scalar+=m.getAmount();
                case MULTIPLY_SCALAR_1 -> multiplier*=1+m.getAmount();
            }
        }
        return Math.max(0,Math.min(1024,base*(1+scalar)*multiplier));
    }
    public ItemStack convert(Player p, ItemStack it) {
        JsonObject r = row(it);
        if (!gear(r)) return it; // apilables y caballo intactos, tambien su lore y PDC
        var meta = it.getItemMeta();
        byte[] backup = meta.getPersistentDataContainer().get(original, PersistentDataType.BYTE_ARRAY);
        if (!allowed(p)) {
            if (backup == null) return it;
            ItemStack base = ItemStack.deserializeBytes(backup);
            var bm = base.getItemMeta();
            // Restaurar solo nuestros atributos y lineas; conservar encantamientos, dano, nombre y datos del autor actuales.
            for (Attribute a : List.of(Attribute.ATTACK_DAMAGE, Attribute.ATTACK_SPEED, Attribute.ARMOR, Attribute.ARMOR_TOUGHNESS, Attribute.MAX_HEALTH)) {
                meta.removeAttributeModifier(a);
                var modifiers = bm.getAttributeModifiers(a);
                if (modifiers != null) modifiers.forEach(x -> meta.addAttributeModifier(a,x));
            }
            meta.lore(bm.lore());
            meta.itemName(bm.itemName());
            meta.getPersistentDataContainer().remove(original);
            for (String kind : List.of("item", "armor")) meta.getPersistentDataContainer().remove(NamespacedKey.fromString("auraskills:"+kind+"_requirements"));
            ItemStack result=it.clone(); result.setItemMeta(meta);
            var restored=CraftItemStack.asNMSCopy(result);
            var display=CraftItemStack.asNMSCopy(base).get(DataComponents.TOOLTIP_DISPLAY);
            if(display==null) restored.remove(DataComponents.TOOLTIP_DISPLAY); else restored.set(DataComponents.TOOLTIP_DISPLAY,display);
            result=CraftItemStack.asBukkitCopy(restored);
            return data(result,null);
        }
        // Validacion estructural, no solo version: el datapack puede reescribir atributos/lore de Harvester.
        if (backup != null && correct(it,r)) return it;
        ItemStack out = it.clone();
        if (backup == null) meta.getPersistentDataContainer().set(original,PersistentDataType.BYTE_ARRAY,it.serializeAsBytes());
        cleanLore(meta);
        if (str(r,"kind").equals("weapon") && !List.of("bow","crossbow").contains(str(r,"family"))) {
            remove(meta,Attribute.ATTACK_DAMAGE);
            attr(meta,Attribute.ATTACK_DAMAGE,val(r,"damage")-1,"damage",EquipmentSlotGroup.MAINHAND);
            ItemStack base=backup==null ? it : ItemStack.deserializeBytes(backup);
            // Reaplicar desde el original tambien al migrar equipo convertido con la tabla anterior.
            remove(meta,Attribute.ATTACK_SPEED);
            if(attackSpeed(base)>val(r,"max_attack_speed")) {
                attr(meta,Attribute.ATTACK_SPEED,val(r,"max_attack_speed")-4,"speed",EquipmentSlotGroup.MAINHAND);
            } else {
                var bm=base.getItemMeta();
                var mods=bm.hasAttributeModifiers() ? bm.getAttributeModifiers(Attribute.ATTACK_SPEED)
                    : base.getType().getDefaultAttributeModifiers(EquipmentSlot.HAND).get(Attribute.ATTACK_SPEED);
                if(mods!=null) mods.forEach(x -> meta.addAttributeModifier(Attribute.ATTACK_SPEED,x));
            }
        }
        if (str(r,"kind").equals("armor")) {
            remove(meta,Attribute.ARMOR); remove(meta,Attribute.ARMOR_TOUGHNESS); remove(meta,Attribute.MAX_HEALTH);
            // Un modificador cero evita que reaparezcan los atributos por defecto del material.
            var slot=switch(str(r,"piece")) { case "helmet" -> EquipmentSlotGroup.HEAD; case "leggings" -> EquipmentSlotGroup.LEGS; case "boots" -> EquipmentSlotGroup.FEET; default -> EquipmentSlotGroup.CHEST; };
            attr(meta,Attribute.ARMOR,0,"armor_zero",slot);
            attr(meta,Attribute.MAX_HEALTH,val(r,"health"),"health",slot);
        }
        var req = meta.getPersistentDataContainer().getAdapterContext().newPersistentDataContainer();
        req.set(NamespacedKey.fromString("auraskills:"+str(r,"skill")),PersistentDataType.INTEGER,num(r,"level"));
        meta.getPersistentDataContainer().set(NamespacedKey.fromString("auraskills:"+(str(r,"kind").equals("armor")?"armor":"item")+"_requirements"),PersistentDataType.TAG_CONTAINER,req);
        meta.itemName(GsonComponentSerializer.gson().deserialize(r.get("item_name").toString()));
        out.setItemMeta(meta);
        var decoratedMeta=out.getItemMeta();decoratedMeta.lore(fichaLore(out,r));out.setItemMeta(decoratedMeta);
        var display=out.getData(DataComponentTypes.TOOLTIP_DISPLAY);
        var hidden=new HashSet<io.papermc.paper.datacomponent.DataComponentType>();
        if(display!=null) hidden.addAll(display.hiddenComponents());
        hidden.add(DataComponentTypes.ATTRIBUTE_MODIFIERS);
        out.setData(DataComponentTypes.TOOLTIP_DISPLAY,TooltipDisplay.tooltipDisplay().hiddenComponents(hidden).build());
        return data(out,r);
    }
    List<Component> fichaLore(ItemStack it, JsonObject r) {
        var lines=new ArrayList<Component>();
        String speed=java.math.BigDecimal.valueOf(attackSpeed(it)).setScale(3,java.math.RoundingMode.HALF_UP).stripTrailingZeros().toPlainString().replace('.',',');
        for(var line:r.getAsJsonArray("ficha")) lines.add(GsonComponentSerializer.gson().deserialize(line.toString().replace("$ATTACK_SPEED",speed)));
        return lines;
    }
    void cleanLore(ItemMeta m) {
        if (m.lore()!=null) m.lore(m.lore().stream().filter(c -> !PlainTextComponentSerializer.plainText().serialize(c).startsWith("Astral | ")).toList());
    }
    boolean correct(ItemStack it, JsonObject r) {
        var n=CraftItemStack.asNMSCopy(it).get(DataComponents.CUSTOM_DATA);
        if(n==null) return false;
        var a=n.copyTag().getCompoundOrEmpty("astral");
        if(a.getIntOr("stellarity",0)!=num(r,"version")) return false;
        var m=it.getItemMeta();
        if(!Objects.equals(m.lore(),fichaLore(it,r))) return false;
        if(!Objects.equals(m.itemName(),GsonComponentSerializer.gson().deserialize(r.get("item_name").toString()))) return false;
        var display=it.getData(DataComponentTypes.TOOLTIP_DISPLAY);
        if(display==null || !display.hiddenComponents().contains(DataComponentTypes.ATTRIBUTE_MODIFIERS)) return false;
        if(str(r,"kind").equals("weapon") && !List.of("bow","crossbow").contains(str(r,"family"))) {
            if(attackSpeed(it)>val(r,"max_attack_speed")+.000001) return false;
            var mods=m.getAttributeModifiers(Attribute.ATTACK_DAMAGE);
            return mods!=null && mods.stream().anyMatch(x -> mine(x) && Math.abs(x.getAmount()-(val(r,"damage")-1))<.001);
        }
        return true;
    }
    ItemStack data(ItemStack it, JsonObject r) {
        var n=CraftItemStack.asNMSCopy(it);
        CustomData.update(DataComponents.CUSTOM_DATA,n,t -> {
            if(r==null) { t.remove("astral"); return; }
            var a=new CompoundTag();
            a.putString("id","stellarity_"+id(it)); a.putString("type",str(r,"kind"));
            a.putString("w",str(r,"family")); a.putInt("tier",num(r,"tier")); a.putInt("stellarity",num(r,"version"));
            if(r.has("defense")) a.putInt("def",num(r,"defense"));
            if(r.has("damage")) a.putDouble("damage",val(r,"damage"));
            t.put("astral",a);
        });
        return CraftItemStack.asBukkitCopy(n);
    }
    public void scan(Player p) {
        var inv=p.getInventory();
        for(int i=0;i<inv.getSize();i++) {
            ItemStack old=inv.getItem(i), n=convert(p,old);
            if(n!=old) inv.setItem(i,n);
        }
        var armor=inv.getArmorContents(); boolean changed=false;
        for(int i=0;i<armor.length;i++) if(gear(row(armor[i])) && allowed(p) && !meets(p,row(armor[i]))) {
            ItemStack removed=armor[i]; armor[i]=null; changed=true;
            inv.setArmorContents(armor);
            for(var left:inv.addItem(removed).values()) p.getWorld().dropItem(p.getLocation(),left).setOwner(p.getUniqueId());
        }
        if(changed) inv.setArmorContents(armor);
    }
    public boolean meets(Player p, JsonObject r) {
        if(!gear(r)) return true;
        return skill(p,str(r,"skill"))>=num(r,"level");
    }
    int skill(Player p,String name) {
        try {
            var plugin=Bukkit.getPluginManager().getPlugin("AuraSkills");
            if(plugin==null || !plugin.isEnabled()) return -1;
            var loader=plugin.getClass().getClassLoader();
            var api=Class.forName("dev.aurelium.auraskills.api.AuraSkillsApi",true,loader);
            var userType=Class.forName("dev.aurelium.auraskills.api.user.SkillsUser",true,loader);
            Object user=api.getMethod("getUser",UUID.class).invoke(api.getMethod("get").invoke(null),p.getUniqueId());
            if(user==null || !(boolean)userType.getMethod("isLoaded").invoke(user)) return -1;
            Object skill=Class.forName("dev.aurelium.auraskills.api.skill.Skills",true,loader).getField(name.toUpperCase(Locale.ROOT)).get(null);
            return (int)userType.getMethod("getSkillLevel",Class.forName("dev.aurelium.auraskills.api.skill.Skill",true,loader)).invoke(user,skill);
        } catch(ReflectiveOperationException | RuntimeException ex) { return -1; }
    }
    boolean blocked(Player p, ItemStack it) { return allowed(p) && gear(row(it)) && !meets(p,row(it)); }
    @EventHandler(priority=EventPriority.LOWEST) public void interact(PlayerInteractEvent e) {
        scan(e.getPlayer()); if(blocked(e.getPlayer(),e.getItem())) { e.setCancelled(true); e.getPlayer().sendMessage("§cNo cumplis el requisito de este objeto Stellarity."); }
    }
    @EventHandler(priority=EventPriority.LOWEST) public void block(BlockBreakEvent e) { if(blocked(e.getPlayer(),e.getPlayer().getInventory().getItemInMainHand())) e.setCancelled(true); }
    @EventHandler(priority=EventPriority.LOWEST) public void shoot(EntityShootBowEvent e) {
        if(e.getEntity() instanceof Player p) { scan(p); if(blocked(p,e.getBow())) { e.setCancelled(true); return; }
            if(allowed(p)&&gear(row(e.getBow()))) remember(e.getProjectile(),id(e.getBow())); }
    }
    @EventHandler(priority=EventPriority.LOWEST) public void launch(ProjectileLaunchEvent e) {
        if(e.getEntity().getShooter() instanceof Player p) {
            scan(p); var it=p.getInventory().getItemInMainHand();
            if(blocked(p,it)) { e.setCancelled(true); return; }
            if(allowed(p)&&gear(row(it))) remember(e.getEntity(),id(it));
        }
    }
    @EventHandler(priority=EventPriority.MONITOR) public void hit(ProjectileHitEvent e) { Bukkit.getScheduler().runTaskLater(this,()->projectiles.remove(e.getEntity().getUniqueId()),2); }
    @EventHandler(priority=EventPriority.LOWEST) public void preAttack(io.papermc.paper.event.player.PrePlayerAttackEntityEvent e) {
        meleeTargets.put(e.getPlayer().getUniqueId(),e.getAttacked().getUniqueId());
        Bukkit.getScheduler().runTask(this,()->meleeTargets.remove(e.getPlayer().getUniqueId()));
    }
    @EventHandler(priority=EventPriority.LOWEST,ignoreCancelled=true) public void damage(EntityDamageEvent e) {
        Entity causing=e.getDamageSource().getCausingEntity();
        String type=e.getDamageSource().getDamageType().getKey().toString();
        if(causing==null && type.startsWith("kohara:") && e.getEntity().getScoreboardTags().stream().anyMatch(t -> t.startsWith("stellarity.damage."))) {
            // Kohara quita el atacante del segundo impacto de penetracion. Su marca transitoria es la prueba de autoria.
            var owners=Bukkit.getOnlinePlayers().stream().filter(q -> q.getWorld().equals(e.getEntity().getWorld()) && q.getScoreboardTags().contains("kohara.attacker")).toList();
            if(owners.size()==1) causing=owners.getFirst();
        }
        if(!(causing instanceof Player p)) return;
        scan(p);
        Entity direct=e.getDamageSource().getDirectEntity();
        String key=direct==null?"":projectiles.getOrDefault(direct.getUniqueId(),"");
        if(key.isEmpty()) key=id(p.getInventory().getItemInMainHand());
        String off=id(p.getInventory().getItemInOffHand());
        if((type.equals("stellarity:electric") && off.equals("copper_elektra_shield")) ||
           (type.equals("kohara:simulated_explosion") && off.equals("crest_of_the_end")) ||
           ((type.equals("stellarity:carcanet") || e.getEntity().getScoreboardTags().contains("stellarity.damage.carcanet")) && off.equals("starstruck_shield"))) key=off;
        if(!rows.has(key) || !allowed(p)) return;
        var r=rows.getAsJsonObject(key); if(!gear(r)) return;
        if(!meets(p,r)) { e.setCancelled(true); return; }
        boolean melee=type.equals("minecraft:player_attack") || e.getCause()==EntityDamageEvent.DamageCause.ENTITY_SWEEP_ATTACK;
        // Chorus dagger calcula el dano desde attack_damage: ya esta escalado y usa player_attack.
        boolean spectralWisp=key.equals("spectral_fury") && type.equals("minecraft:player_attack") && !e.getEntity().getUniqueId().equals(meleeTargets.get(p.getUniqueId()));
        if(melee && !spectralWisp) return;
        // Prismember obtiene el dano real por atributo ANTES de llamar Kohara (incluida su penetracion).
        if(type.equals("stellarity:prismember") || e.getEntity().getScoreboardTags().contains("stellarity.damage.prismember")) return;
        boolean tierMob=e.getEntity().getScoreboardTags().stream().anyMatch(t -> t.matches("astral\\.mt[1-9][0-9]?"));
        // PvP queda al circuito existente de arenas. Nunca agregar aqui otro divisor.
        if(!tierMob && !(e.getEntity() instanceof Player)) return;
        double factor=val(r,"factor");
        if(type.equals("minecraft:arrow") && List.of("bow","crossbow").contains(str(r,"family")))
            factor*=val(r,"damage")/(9*factor);
        e.setDamage(e.getDamage()*factor);
    }
    @EventHandler public void join(PlayerJoinEvent e) { scan(e.getPlayer()); }
    @EventHandler public void open(InventoryOpenEvent e) { if(e.getPlayer() instanceof Player p) scan(p); }
    @EventHandler public void click(InventoryClickEvent e) { if(e.getWhoClicked() instanceof Player p) Bukkit.getScheduler().runTask(this,()->scan(p)); }
    @EventHandler public void drag(InventoryDragEvent e) { if(e.getWhoClicked() instanceof Player p) Bukkit.getScheduler().runTask(this,()->scan(p)); }
    @EventHandler(priority=EventPriority.HIGHEST,ignoreCancelled=true) public void pickup(EntityPickupItemEvent e) { if(e.getEntity() instanceof Player p) e.getItem().setItemStack(convert(p,e.getItem().getItemStack())); }
    // 30/11: los barriles de las fortalezas de Stellarity sin botin (o con una tabla que no existe, la cerveceria)
    // salian vacios. La primera vez que alguien los abre se llenan una sola vez con la tabla de deposito.
    // Nunca los que puso un jugador (astralprogression:placed) ni los que ya se generaron.
    final NamespacedKey relleno = new NamespacedKey("astralstellarity", "relleno");
    static final NamespacedKey PLACED = NamespacedKey.fromString("astralprogression:placed");
    static final NamespacedKey GENERATED = NamespacedKey.fromString("astralprogression:generated");
    static final String[] TABLAS_BARRIL = {"stellarity:stronghold/storage", "stellarity:stronghold/storage", "stellarity:stronghold/junk", "stellarity:stronghold/farm"};
    static boolean tablaVacia(org.bukkit.loot.LootTable t) {
        return t instanceof org.bukkit.craftbukkit.CraftLootTable c && c.getHandle() == net.minecraft.world.level.storage.loot.LootTable.EMPTY;
    }
    static boolean enFortaleza(org.bukkit.block.Block b) {
        for (var gs : b.getWorld().getStructures(b.getX() >> 4, b.getZ() >> 4)) {
            String key = gs.getStructure().getKey().toString();
            if (key.contains("stronghold") && gs.getBoundingBox().contains(b.getX() + .5, b.getY() + .5, b.getZ() + .5)) return true;
        }
        return false;
    }
    @EventHandler(priority=EventPriority.LOW) public void barril(PlayerInteractEvent e) {
        if (e.getAction() != org.bukkit.event.block.Action.RIGHT_CLICK_BLOCK || e.getClickedBlock() == null || e.getClickedBlock().getType() != Material.BARREL) return;
        if (e.useInteractedBlock() == Event.Result.DENY) return;
        var b = e.getClickedBlock();
        if (!(b.getState() instanceof org.bukkit.block.Barrel barrel)) return;
        var pdc = barrel.getPersistentDataContainer();
        if (pdc.has(relleno) || pdc.has(PLACED) || pdc.has(GENERATED)) return;
        var actual = barrel.getLootTable();
        if (actual != null ? !tablaVacia(actual) : !barrel.getInventory().isEmpty()) return;
        if (!enFortaleza(b)) return;
        String tabla = TABLAS_BARRIL[Math.floorMod(b.getX() * 31 + b.getY() * 17 + b.getZ() * 7, TABLAS_BARRIL.length)];
        var nueva = Bukkit.getLootTable(NamespacedKey.fromString(tabla));
        if (nueva == null || tablaVacia(nueva)) return;
        pdc.set(relleno, PersistentDataType.BYTE, (byte) 1);
        barrel.setLootTable(nueva, new Random().nextLong());
        barrel.update();
    }
    // 30/11: spawners de prueba y bovedas (Stellarity en el End y trial chambers) suman premios Astral.
    // Catalogo = el de cofres de AstralProgression (loot: id -> tier). Tope: End 5, resto 4; ominoso +1 objeto.
    // Spawner: 2 objetos; boveda: 3 (uno del tier tope). Oculto: solo ByTrainx hasta /stellarity spawners si.
    final Random azar = new Random();
    List<String> catalogo(int tier) {
        var prog = Bukkit.getPluginManager().getPlugin("AstralProgression");
        var sec = prog == null ? null : prog.getConfig().getConfigurationSection("loot");
        List<String> out = new ArrayList<>();
        if (sec != null) for (String id : sec.getKeys(false)) if (sec.getInt(id + ".tier") == tier) out.add(id);
        return out;
    }
    ItemStack premio(int tope, boolean exacto, Location loc) {
        int t = tope;
        if (!exacto) { double r = azar.nextDouble(); t = r < .5 ? tope : r < .85 ? tope - 1 : Math.max(1, tope - 2); }
        for (; t >= 1; t--) {
            var ids = catalogo(t);
            if (ids.isEmpty()) continue;
            var tabla = Bukkit.getLootTable(NamespacedKey.fromString("astral:item/" + ids.get(azar.nextInt(ids.size()))));
            if (tabla == null) continue;
            var items = tabla.populateLoot(azar, new org.bukkit.loot.LootContext.Builder(loc).build());
            if (!items.isEmpty()) return items.iterator().next();
        }
        return null;
    }
    @EventHandler(priority=EventPriority.HIGH, ignoreCancelled=true) public void premioSpawner(org.bukkit.event.block.BlockDispenseLootEvent e) {
        Player p = e.getPlayer();
        var b = e.getBlock();
        if (p == null || !(getConfig().getBoolean("spawners-publico", false) || p.getName().equals("ByTrainx"))) return;
        boolean boveda = b.getType() == Material.VAULT;
        if (!boveda && b.getType() != Material.TRIAL_SPAWNER) return;
        boolean ominoso = b.getBlockData() instanceof org.bukkit.block.data.type.TrialSpawner ts ? ts.isOminous()
            : b.getBlockData() instanceof org.bukkit.block.data.type.Vault v && v.isOminous();
        int tope = b.getWorld().getEnvironment() == World.Environment.THE_END ? 5 : 4;
        int cuantos = (boveda ? 3 : 2) + (ominoso ? 1 : 0);
        List<ItemStack> loot = new ArrayList<>(e.getDispensedLoot());
        Location loc = b.getLocation().toCenterLocation();
        for (int i = 0; i < cuantos; i++) { ItemStack it = premio(tope, boveda && i == 0, loc); if (it != null) loot.add(it); }
        e.setDispensedLoot(loot);
        p.sendMessage(Component.text("✦ Premio Astral: ", NamedTextColor.LIGHT_PURPLE).append(Component.text((cuantos) + " objetos extra (hasta Tier " + tope + ").", NamedTextColor.GRAY)));
    }
    // 01/12: los cofres de Stellarity (dungeons del End, fortaleza, capilla...) casi no traian nada Astral:
    // AstralProgression solo mira el Survival y con chances minimas. Aca se suman objetos fijos al generarse.
    // End: hasta Tier 5; fortaleza/dungeon/tesoros: 4; resto 3. Tesoros 3 objetos, basura 1, resto 2.
    // Tambien cofres de Trial Chambers (hasta Tier 4). Oculto: solo ByTrainx hasta /stellarity cofres si.
    @EventHandler(priority=EventPriority.HIGH, ignoreCancelled=true) public void premioCofre(org.bukkit.event.world.LootGenerateEvent e) {
        if (e.isPlugin() || !(e.getEntity() instanceof Player p)) return;
        if (!(getConfig().getBoolean("cofres-publico", false) || p.getName().equals("ByTrainx"))) return;
        String key = e.getLootTable().getKey().toString();
        boolean end = e.getWorld().getEnvironment() == World.Environment.THE_END;
        boolean trial = key.startsWith("minecraft:chests/trial_chambers/");
        if (!key.startsWith("stellarity:") && !trial && !(end && key.startsWith("minecraft:chests/"))) return;
        var holder = e.getInventoryHolder();
        if (!(holder instanceof org.bukkit.block.Container || holder instanceof org.bukkit.entity.minecart.StorageMinecart)) return;
        if (holder instanceof org.bukkit.block.TileState ts && ts.getPersistentDataContainer().has(PLACED)) return;
        String k = key.toLowerCase(Locale.ROOT);
        int tope = end ? 5 : trial ? 4 : (k.contains("stronghold") || k.contains("dungeon") || k.contains("treasure") || k.contains("dragons_den")) ? 4 : 3;
        int cuantos = (k.contains("treasure") || k.contains("dragons_den") || k.contains("dungeon") || k.contains("library") || k.contains("equipment")) ? 3
            : (k.contains("junk") || k.contains("trash") || k.contains("pot") || k.contains("food") || k.contains("farm")) ? 1 : 2;
        Location loc = e.getLootContext().getLocation();
        Collection<ItemStack> loot = e.getLoot();
        for (int i = 0; i < cuantos; i++) { ItemStack it = premio(tope, cuantos == 3 && i == 0, loc); if (it != null) loot.add(it); }
    }
    @Override public boolean onCommand(CommandSender s,Command c,String label,String[] args) {
        if(!s.hasPermission("astral.stellarity.admin")) return true;
        if(args.length==2 && args[0].equalsIgnoreCase("publico") && List.of("si","no").contains(args[1])) {
            getConfig().set("publico",args[1].equals("si")); saveConfig(); Bukkit.getOnlinePlayers().forEach(this::scan);
        } else if(args.length==2 && args[0].equalsIgnoreCase("spawners") && List.of("si","no").contains(args[1])) {
            getConfig().set("spawners-publico",args[1].equals("si")); saveConfig();
            s.sendMessage("Premios Astral de spawners/bovedas: "+(args[1].equals("si")?"PUBLICO":"solo ByTrainx"));
        } else if(args.length==2 && args[0].equalsIgnoreCase("cofres") && List.of("si","no").contains(args[1])) {
            getConfig().set("cofres-publico",args[1].equals("si")); saveConfig();
            s.sendMessage("Premios Astral en cofres de Stellarity: "+(args[1].equals("si")?"PUBLICO":"solo ByTrainx"));
        } else if(args.length==1 && args[0].equalsIgnoreCase("recargar")) { reloadConfig(); loadTable(); Bukkit.getOnlinePlayers().forEach(this::scan); }
        else if(args.length==1 && args[0].equalsIgnoreCase("ver") && s instanceof Player p) {
            scan(p); s.sendMessage("Stellarity: "+id(p.getInventory().getItemInMainHand())+" "+row(p.getInventory().getItemInMainHand()));
        }
        s.sendMessage("Stellarity: "+(getConfig().getBoolean("publico",false)?"PUBLICO":"solo ByTrainx")+". /stellarity publico si|no, spawners si|no, recargar, ver");
        return true;
    }
}
