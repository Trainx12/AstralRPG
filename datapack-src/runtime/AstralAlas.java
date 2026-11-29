package astral;

import java.io.InputStreamReader;
import java.util.*;
import com.google.gson.JsonParser;
import ch.njol.skript.variables.Variables;
import net.minecraft.core.component.DataComponents;
import net.minecraft.resources.Identifier;
import net.minecraft.resources.ResourceKey;
import net.minecraft.world.item.component.CustomData;
import net.minecraft.world.item.component.ItemLore;
import net.minecraft.world.item.equipment.Equippable;
import net.minecraft.network.chat.Component;
import net.minecraft.ChatFormatting;
import net.minecraft.util.Unit;
import net.milkbowl.vault.economy.Economy;
import org.bukkit.*;
import org.bukkit.entity.Player;
import org.bukkit.craftbukkit.inventory.CraftItemStack;
import org.bukkit.event.*;
import org.bukkit.event.block.Action;
import org.bukkit.event.inventory.*;
import org.bukkit.event.player.PlayerInteractEvent;
import org.bukkit.inventory.*;
import org.bukkit.plugin.java.JavaPlugin;

/** Paper 26.1.2: transacciones locales, sin comandos vanilla anidados ni escrow. */
public final class AstralAlas extends JavaPlugin implements Listener {
    static final double COST = 150_000_000;
    static final String LINE = "Alas del Vacio: planeo + impulso (Shift)";
    final Set<String> assets = new HashSet<>();
    static net.minecraft.world.item.ItemStack nms(ItemStack item) { return CraftItemStack.asNMSCopy(item); }
    static net.minecraft.nbt.CompoundTag data(net.minecraft.world.item.ItemStack item) {
        return item.getOrDefault(DataComponents.CUSTOM_DATA, CustomData.EMPTY).copyTag();
    }
    static boolean combined(ItemStack item) {return data(nms(item)).getCompoundOrEmpty("astral").getByteOr("alas_vacio",(byte)0)==1;}
    static boolean wing(ItemStack item) {return item!=null && data(nms(item)).getCompoundOrEmpty("astral").getStringOr("id","").equals("alas_vacio");}
    static boolean chest(ItemStack item) {return item!=null && item.getAmount()==1 && item.getType().name().endsWith("_CHESTPLATE");}
    boolean allowed(Player p) {return p.getName().equals("ByTrainx") || Boolean.TRUE.equals(Variables.getVariable("navepremios.publico",null,false));}
    static Equippable asset(Equippable eq,String id) {
        return new Equippable(eq.slot(),eq.equipSound(),Optional.of(ResourceKey.create(eq.assetId().orElseThrow().registryKey(),Identifier.parse(id))),
                eq.cameraOverlay(),eq.allowedEntities(),eq.dispensable(),eq.swappable(),eq.damageOnHurt(),eq.equipOnInteract(),eq.canBeSheared(),eq.shearingSound());
    }
    static String variant(String id) {return "astral:"+id.replace(':','_')+"_vacio";}
    @Override public void onEnable() {
        try(var in=getResource("assets.json")) {
            for(var v:JsonParser.parseReader(new InputStreamReader(in)).getAsJsonArray()) assets.add(v.getAsString());
        } catch(Exception ex) {throw new IllegalStateException("Falta indice de equipment",ex);}
        try(var in=getResource("title.txt")) {title=new String(Objects.requireNonNull(in).readAllBytes(),java.nio.charset.StandardCharsets.UTF_8);}
        catch(Exception ex) {throw new IllegalStateException("Falta titulo de ventana",ex);}
        Bukkit.getPluginManager().registerEvents(this,this);
        getCommand("naveidentify").setExecutor((sender,command,label,args)->{
            if(sender instanceof Player && !sender.isOp()) return true;
            if(args.length==1) {var p=Bukkit.getPlayerExact(args[0]);if(p!=null) identify(p);}
            return true;
        });
        getCommand("alasforja").setExecutor((sender,command,label,args)->{if(sender instanceof Player p) open(p);return true;});
    }
    void identify(Player p) {
        var item=p.getInventory().getChestplate();
        if(item!=null && (wing(item)||combined(item))) p.addScoreboardTag("astral.alas_vacio");
        else p.removeScoreboardTag("astral.alas_vacio");
    }
    static ItemStack icon(Material material,String name,String... lore) {
        var i=new ItemStack(material);var m=i.getItemMeta();m.setDisplayName(name);m.setLore(Arrays.asList(lore));i.setItemMeta(m);return i;
    }
    static final class Session implements InventoryHolder {
        Inventory inventory;final ItemStack before;final int slot;final boolean separate;boolean confirm,done;
        Session(Player p) {before=p.getInventory().getItemInMainHand().clone();slot=p.getInventory().getHeldItemSlot();separate=combined(before);}
        public Inventory getInventory(){return inventory;}
    }
    void open(Player p) {
        if(!allowed(p)) return;
        if(!chest(p.getInventory().getItemInMainHand())) {p.sendMessage("§eSostene una pechera en la mano principal.");return;}
        var s=new Session(p);
        s.inventory=Bukkit.createInventory(s,54,net.kyori.adventure.text.Component.text(title).color(net.kyori.adventure.text.format.NamedTextColor.WHITE));
        s.inventory.setItem(20,s.before.clone());
        ItemStack wings=null;
        for(int i=0;i<36;i++) if(wing(p.getInventory().getItem(i))) {wings=p.getInventory().getItem(i).clone();break;}
        if(wings==null && wing(p.getInventory().getItemInOffHand())) wings=p.getInventory().getItemInOffHand().clone();
        if(s.separate) {
            wings=icon(Material.ELYTRA,"§dAlas del Vacio","§7Muestra: recibiras unas alas al separar.");
            var m=wings.getItemMeta();m.setItemModel(NamespacedKey.fromString("astral:alas_vacio"));wings.setItemMeta(m);
        }
        if(wings!=null) {wings.setAmount(1);s.inventory.setItem(24,wings);}
        buttons(s,null);p.openInventory(s.inventory);
    }
    String title;
    void buttons(Session s,String error) {
        for(boolean separate: new boolean[]{false,true}) {
            boolean active=separate==s.separate;
            String reason=separate?"La pechera no tiene alas combinadas.":"La pechera ya tiene alas combinadas.";
            var button=icon(Material.PAPER,active?(s.confirm?"§aConfirmar (segundo clic)":separate?"§dSeparar Alas del Vacio":"§dCombinar Alas del Vacio"):"§8No disponible",
                active?(error!=null?error:separate?"§7Precio: §f150.000.000 de plata":"§7Consume 1 Alas del Vacio de tu inventario."):"§7No disponible: "+reason,
                active?"§eSegundo clic para confirmar. ESC para cancelar.":"§7ESC para cerrar.");
            var m=button.getItemMeta();m.setItemModel(NamespacedKey.fromString("astral:viajes/blank"));button.setItemMeta(m);
            for(int i=separate?41:36;i<=(separate?44:39);i++) s.inventory.setItem(i,button.clone());
        }
    }
    void error(Session s,String message) {s.confirm=false;buttons(s,message);}
    @EventHandler(priority=EventPriority.HIGHEST) public void click(InventoryClickEvent e) {
        if(!(e.getView().getTopInventory().getHolder() instanceof Session s)) return;
        e.setCancelled(true);
        if(!(e.getWhoClicked() instanceof Player p)||s.done) return;
        int slot=e.getRawSlot();
        if(!(s.separate?slot>=41&&slot<=44:slot>=36&&slot<=39)) return;
        if(!allowed(p)||p.getInventory().getHeldItemSlot()!=s.slot||!s.before.equals(p.getInventory().getItemInMainHand())) {p.closeInventory();return;}
        if(!s.confirm) {s.confirm=true;buttons(s,null);return;}
        if(s.separate) separate(p,s);else combine(p,s);
        if(s.done) p.closeInventory();
    }
    @EventHandler(priority=EventPriority.HIGHEST) public void drag(InventoryDragEvent e) {
        if(e.getView().getTopInventory().getHolder() instanceof Session) e.setCancelled(true);
    }
    @EventHandler(ignoreCancelled=true) public void table(PlayerInteractEvent e) {
        if(e.getAction()==Action.RIGHT_CLICK_BLOCK && e.getHand()==EquipmentSlot.HAND && e.getClickedBlock()!=null
                && e.getClickedBlock().getType()==Material.SMITHING_TABLE && e.getPlayer().isSneaking() && allowed(e.getPlayer()) && chest(e.getPlayer().getInventory().getItemInMainHand())) {
            e.setCancelled(true);open(e.getPlayer());
        }
    }
    void combine(Player p,Session s) {
        var item=nms(s.before);var eq=item.get(DataComponents.EQUIPPABLE);
        if(combined(s.before)||item.has(DataComponents.GLIDER)||eq==null||eq.assetId().isEmpty()) {error(s,"§cEsta pechera no admite combinar alas.");return;}
        String original=eq.assetId().get().identifier().toString();
        if(!assets.contains(original)) {error(s,"§cFalta la variante visual de esta pechera.");return;}
        int index=-1;
        for(int n=0;n<36;n++) if(wing(p.getInventory().getItem(n))) {index=n;break;}
        if(index<0 && wing(p.getInventory().getItemInOffHand())) index=40;
        if(index<0) {error(s,"§cFalta 1 Alas del Vacio en tu inventario.");return;}
        var cd=data(item);var astral=cd.getCompoundOrEmpty("astral");
        astral.putByte("alas_vacio",(byte)1);astral.putString("alas_asset",original);astral.putBoolean("alas_lore_absent",!item.has(DataComponents.LORE));
        cd.put("astral",astral);item.set(DataComponents.CUSTOM_DATA,CustomData.of(cd));
        item.set(DataComponents.GLIDER,Unit.INSTANCE);item.set(DataComponents.EQUIPPABLE,asset(eq,variant(original)));
        var lore=new ArrayList<>(item.getOrDefault(DataComponents.LORE,ItemLore.EMPTY).lines());
        lore.add(Component.literal(LINE).withStyle(ChatFormatting.LIGHT_PURPLE).withStyle(style->style.withItalic(false)));item.set(DataComponents.LORE,new ItemLore(lore));
        var result=CraftItemStack.asBukkitCopy(item);var wings=p.getInventory().getItem(index).clone();wings.setAmount(wings.getAmount()-1);
        // Nada puede intercalarse: ambos cambios ocurren en este mismo evento.
        p.getInventory().setItem(s.slot,result);p.getInventory().setItem(index,wings);s.done=true;
    }
    void separate(Player p,Session s) {
        var item=nms(s.before);var cd=data(item);var a=cd.getCompoundOrEmpty("astral");var eq=item.get(DataComponents.EQUIPPABLE);
        String original=a.getStringOr("alas_asset","");
        if(!combined(s.before)||original.isEmpty()||eq==null||eq.assetId().isEmpty()||!assets.contains(original)) {error(s,"§cFaltan los datos originales de la pechera.");return;}
        int empty=p.getInventory().firstEmpty();if(empty<0) {error(s,"§cLibera un espacio del inventario.");return;}
        var registration=Bukkit.getServicesManager().getRegistration(Economy.class);
        if(registration==null) {error(s,"§cEconomia no disponible. No se cobro nada.");return;}
        var economy=registration.getProvider();
        if(!economy.has(p,COST)) {error(s,"§cPlata insuficiente: necesitas 150.000.000.");return;}
        var table=Bukkit.getLootTable(NamespacedKey.fromString("astral:item/alas_vacio"));
        if(table==null) {error(s,"§cFalta cargar el datapack de las alas.");return;}
        var drops=table.populateLoot(new Random(),new org.bukkit.loot.LootContext.Builder(p.getLocation()).build());
        if(drops.size()!=1||!wing(drops.iterator().next())) {error(s,"§cPremio de alas no valido. No se cobro nada.");return;}
        boolean absent=a.getBooleanOr("alas_lore_absent",false);
        for(String key:List.of("alas_vacio","alas_asset","alas_lore_absent")) a.remove(key);
        if(a.isEmpty()) cd.remove("astral");else cd.put("astral",a);
        if(cd.isEmpty()) item.remove(DataComponents.CUSTOM_DATA);else item.set(DataComponents.CUSTOM_DATA,CustomData.of(cd));
        item.remove(DataComponents.GLIDER);item.set(DataComponents.EQUIPPABLE,asset(eq,original));
        var lore=new ArrayList<>(item.getOrDefault(DataComponents.LORE,ItemLore.EMPTY).lines());
        for(int n=lore.size()-1;n>=0;n--) if(lore.get(n).getString().equals(LINE)) {lore.remove(n);break;}
        if(absent&&lore.isEmpty()) item.remove(DataComponents.LORE);else item.set(DataComponents.LORE,new ItemLore(lore));
        var result=CraftItemStack.asBukkitCopy(item);var reward=drops.iterator().next();
        if(!economy.withdrawPlayer(p,COST).transactionSuccess()) {error(s,"§cNo se pudo cobrar. Conservas tu pechera y alas.");return;}
        p.getInventory().setItem(s.slot,result);p.getInventory().setItem(empty,reward);s.done=true;
    }
    @Override public void onDisable() {for(var p:Bukkit.getOnlinePlayers()) if(p.getOpenInventory().getTopInventory().getHolder() instanceof Session) p.closeInventory();}
}
