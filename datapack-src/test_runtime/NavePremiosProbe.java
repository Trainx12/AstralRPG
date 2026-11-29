package astraltest;
import java.util.*;
import org.bukkit.*;
import org.bukkit.entity.Player;
import org.bukkit.inventory.*;
import org.bukkit.plugin.java.JavaPlugin;
import org.bukkit.craftbukkit.*;
import net.minecraft.server.level.*;
import net.minecraft.server.network.*;
import net.minecraft.network.*;
import net.minecraft.network.protocol.PacketFlow;
import com.mojang.authlib.GameProfile;

/** Jugadores NMS locales, sin red ni cambios remotos. */
public final class NavePremiosProbe extends JavaPlugin {
    int failures, checks; Player owner, other;
    void check(boolean ok,String msg){checks++;if(!ok)failures++;getLogger().info("NAVE "+(ok?"PASS ":"FAIL ")+msg);}
    void cmd(String c){Bukkit.dispatchCommand(Bukkit.getConsoleSender(),c);}
    Player fake(String name) throws Exception {
        var server=((CraftServer)Bukkit.getServer()).getServer();
        var world=((CraftWorld)Bukkit.getWorld("world")).getHandle();
        var profile=new GameProfile(UUID.nameUUIDFromBytes(("OfflinePlayer:"+name).getBytes(java.nio.charset.StandardCharsets.UTF_8)),name);
        var fake=new ServerPlayer(server,world,profile,ClientInformation.createDefault());
        var connection=new Connection(PacketFlow.SERVERBOUND);
        connection.channel=new io.netty.channel.embedded.EmbeddedChannel();
        connection.channel.pipeline().addLast("packet_handler",connection);
        connection.address=new java.net.InetSocketAddress("127.0.0.1",0);
        fake.connection=new ServerGamePacketListenerImpl(server,connection,fake,CommonListenerCookie.createInitial(profile,false));
        world.getWorld().getChunkAt(0,0).setForceLoaded(true);fake.setPos(0,100,0);world.addNewPlayer(fake);
        var list=server.getPlayerList();list.players.add(fake);
        for(String key:List.of("playersByUUID","playersByName")) {
            var field=net.minecraft.server.players.PlayerList.class.getDeclaredField(key);field.setAccessible(true);
            ((Map)field.get(list)).put(key.equals("playersByUUID")?profile.id():profile.name().toLowerCase(Locale.ROOT),fake);
        }
        var p=fake.getBukkitEntity();p.setInvulnerable(true);p.setGravity(false);return p;
    }
    ItemStack item(String id,Player p){return Bukkit.getLootTable(NamespacedKey.fromString("astral:item/"+id)).populateLoot(new Random(),new org.bukkit.loot.LootContext.Builder(p.getLocation()).build()).iterator().next();}
    void identify(Player p){cmd("execute as "+p.getName()+" run function astral:navepremios/identify");}
    void reset(Player p){ch.njol.skript.variables.Variables.setVariable("-np.uso::"+p.getUniqueId(),null,null,false);p.setVelocity(new org.bukkit.util.Vector());}
    void gesture(Player p,boolean starting){p.setSneaking(!starting);Bukkit.getPluginManager().callEvent(new org.bukkit.event.player.PlayerToggleSneakEvent(p,starting));}
    void pending(Player p,String key,int note){
        ch.njol.skript.variables.Variables.setVariable("pz.pend.key::"+p.getUniqueId(),key,null,false);
        ch.njol.skript.variables.Variables.setVariable("pz.pend.nota::"+p.getUniqueId(),note,null,false);
    }
    int cores(Player p){return Arrays.stream(p.getInventory().getContents()).filter(Objects::nonNull).filter(i->i.getType()==Material.ECHO_SHARD).mapToInt(ItemStack::getAmount).sum();}
    boolean starts(Player p){p.setGliding(false);var e=new org.bukkit.event.entity.EntityToggleGlideEvent(p,true);Bukkit.getPluginManager().callEvent(e);return !e.isCancelled();}
    void tests() throws Exception {
        owner=fake("ByTrainx");other=fake("OtroJugador");cmd("datapack list enabled");
        cmd("navepremios privado");
        cmd("scoreboard objectives add astral.nota dummy");
        pending(owner,"nave",6);cmd("astralcofre ByTrainx nave");
        check(cores(owner)==2,"nota S da dos nucleos");
        check(owner.hasMetadata("cofre_previos"),"conserva llamada a premios previos");
        cmd("astralcofre ByTrainx nave");check(cores(owner)==2,"repetir reclamo no duplica");
        pending(owner,"nave",1);cmd("astralcofre ByTrainx nave");check(cores(owner)==3,"nota F da un nucleo");
        pending(owner,"bosque",6);cmd("astralcofre ByTrainx bosque");check(cores(owner)==3,"otra mazmorra sin nucleo");
        pending(other,"nave",6);cmd("astralcofre OtroJugador nave");check(cores(other)==0,"otro no recibe en privado");
        cmd("navepremios publico");pending(other,"nave",6);cmd("astralcofre OtroJugador nave");check(cores(other)==2,"publico recibe nota S");
        cmd("navepremios privado");
        forgeTests(item("alas_vacio",owner));
    }
    void flightTests() throws Exception {
        var wings=item("alas_vacio",owner);var core=item("nucleo_vacio",owner);

        check(wings.getType()==Material.ELYTRA,"elytra real");
        check(wings.getItemMeta().isUnbreakable(),"indestructible");
        check(core.getType()==Material.ECHO_SHARD && core.getMaxStackSize()==64,"material apilable");
        owner.getInventory().setChestplate(wings);identify(owner);
        check(owner.getScoreboardTags().contains("astral.alas_vacio"),"identifica pecho por custom_data");
        owner.getInventory().setChestplate(new ItemStack(Material.ELYTRA));identify(owner);
        check(!owner.getScoreboardTags().contains("astral.alas_vacio"),"retira etiqueta antigua");
        var renamed=new ItemStack(Material.ELYTRA);var meta=renamed.getItemMeta();meta.setDisplayName("Alas del Vacio");renamed.setItemMeta(meta);
        owner.getInventory().setChestplate(renamed);identify(owner);
        check(!owner.getScoreboardTags().contains("astral.alas_vacio"),"renombrar no identifica");
        owner.getInventory().setItemInOffHand(wings);identify(owner);
        check(!owner.getScoreboardTags().contains("astral.alas_vacio"),"secundaria no sirve");
        owner.getInventory().setChestplate(wings);other.getInventory().setChestplate(wings.clone());
        check(starts(owner),"dueno inicia vuelo privado");
        check(!starts(other),"otro no inicia vuelo privado");
        owner.setGliding(true);reset(owner);gesture(owner,true);
        check(Math.abs(owner.getVelocity().length()-1.6)<0.01,"impulso 1.6");
        owner.setVelocity(new org.bukkit.util.Vector());gesture(owner,true);
        check(owner.getVelocity().length()==0,"recarga evita segundo impulso");
        reset(owner);gesture(owner,false);check(owner.getVelocity().length()==0,"soltar Shift no impulsa");
        owner.setGliding(false);gesture(owner,true);check(owner.getVelocity().length()==0,"en suelo no impulsa");
        other.setGliding(true);reset(other);gesture(other,true);check(other.getVelocity().length()==0,"otro sin impulso privado");
        cmd("navepremios publico");check(starts(other),"apertura publica permite vuelo");
        other.setGliding(true);reset(other);gesture(other,true);check(other.getVelocity().length()>1.59,"publico permite impulso");
        var lobby=Bukkit.createWorld(new WorldCreator("lobby").type(WorldType.FLAT).generatorSettings("{\"layers\":[{\"block\":\"minecraft:bedrock\",\"height\":1}],\"biome\":\"minecraft:plains\"}"));
        owner.teleport(new Location(lobby,0,100,0));reset(owner);
        check(!starts(owner),"lobby bloqueado");
        owner.setGliding(true);gesture(owner,true);check(owner.getVelocity().length()==0,"lobby sin impulso");
        owner.teleport(new Location(Bukkit.getWorld("world"),0,100,0));owner.setGliding(true);
        reset(owner);
        ch.njol.skript.variables.Variables.setVariable("-np.uso::"+owner.getUniqueId(),new ch.njol.skript.util.Date(System.currentTimeMillis()-4100),null,false);
        gesture(owner,true);check(owner.getVelocity().length()>1.59,"recarga vencida permite impulso");
        cmd("navepremios privado");
        other.setGliding(true);
        Bukkit.getScheduler().runTaskLater(this,()->{
            check(!other.isGliding(),"cerrar acceso revoca vuelo en curso");
            cmd("navepremios publico");
            getLogger().info("NAVE RESULT checks="+checks+" failures="+failures);
        },7);
    }
    boolean click(Player p,int slot) {
        if(slot==13) {
            var n=org.bukkit.craftbukkit.inventory.CraftItemStack.asNMSCopy(p.getInventory().getItemInMainHand());
            slot=n.getOrDefault(net.minecraft.core.component.DataComponents.CUSTOM_DATA,net.minecraft.world.item.component.CustomData.EMPTY).copyTag().getCompoundOrEmpty("astral").getByteOr("alas_vacio",(byte)0)==1?41:36;
        }
        var e=new org.bukkit.event.inventory.InventoryClickEvent(p.getOpenInventory(),org.bukkit.event.inventory.InventoryType.SlotType.CONTAINER,slot,
            org.bukkit.event.inventory.ClickType.LEFT,org.bukkit.event.inventory.InventoryAction.PICKUP_ALL);
        Bukkit.getPluginManager().callEvent(e);return e.isCancelled();
    }
    void forgeTests(ItemStack wings) {
        owner.getInventory().clear();
        var chest=new ItemStack(Material.DIAMOND_CHESTPLATE);
        var m=chest.getItemMeta();m.setDisplayName("Mi pechera");m.setLore(List.of("Lore original", "Gema intacta"));((org.bukkit.inventory.meta.Damageable)m).setDamage(17);chest.setItemMeta(m);
        chest.addUnsafeEnchantment(org.bukkit.enchantments.Enchantment.PROTECTION,4);
        chest.addUnsafeEnchantment(Registry.ENCHANTMENT.get(NamespacedKey.fromString("astral:gema_amatista_armadura_1")),1);
        owner.getInventory().setItemInMainHand(chest);
        owner.getInventory().addItem(wings.clone());
        Bukkit.getScheduler().runTaskLater(this,()->{try {
        other.getInventory().setItemInMainHand(chest.clone());other.performCommand("alasforja");
        check(!other.getOpenInventory().getTitle().contains("Forja"),"otro jugador no abre en privado");
        owner.performCommand("alasforja");
        var gui=owner.getOpenInventory().getTopInventory();
        check(gui.getSize()==54,"ventana seis filas");
        check(gui.getItem(20).equals(chest),"pechera en slot 20");
        check(gui.getItem(24).getAmount()==1,"alas reales en slot 24");
        for(int slot:new int[]{36,37,38,39,41,42,43,44}) check(gui.getItem(slot).getItemMeta().getItemModel().toString().equals("astral:viajes/blank"),"boton invisible slot "+slot);
        for(int slot:new int[]{41,42,43,44}) click(owner,slot);
        check(owner.getInventory().getItemInMainHand().equals(chest),"boton inactivo no transforma");
        check(click(owner,20),"no extrae la copia de la pechera");click(owner,13);
        check(!org.bukkit.craftbukkit.inventory.CraftItemStack.asNMSCopy(owner.getInventory().getItemInMainHand()).has(net.minecraft.core.component.DataComponents.GLIDER),"primer clic no transforma");
        click(owner,13);
        var combined=owner.getInventory().getItemInMainHand();
        check(org.bukkit.craftbukkit.inventory.CraftItemStack.asNMSCopy(owner.getInventory().getItemInMainHand()).has(net.minecraft.core.component.DataComponents.GLIDER),"combina desde menu");
        check(combined.getType()==Material.DIAMOND_CHESTPLATE,"conserva material y defensa base");
        check(combined.getEnchantments().equals(chest.getEnchantments()),"conserva encantamientos y gema real");
        check(org.bukkit.craftbukkit.inventory.CraftItemStack.asNMSCopy(combined).get(net.minecraft.core.component.DataComponents.ATTRIBUTE_MODIFIERS).equals(org.bukkit.craftbukkit.inventory.CraftItemStack.asNMSCopy(chest).get(net.minecraft.core.component.DataComponents.ATTRIBUTE_MODIFIERS)),"atributos de defensa identicos");
        check(combined.getItemMeta().getDisplayName().equals("Mi pechera") && ((org.bukkit.inventory.meta.Damageable)combined.getItemMeta()).getDamage()==17,"conserva nombre y desgaste");
        check(combined.getItemMeta().getLore().size()==3,"agrega una linea sin borrar lore");
        check(Arrays.stream(owner.getInventory().getContents()).filter(Objects::nonNull).noneMatch(i->i.getType()==Material.ELYTRA),"consume exactamente las alas");
        var nms=org.bukkit.craftbukkit.inventory.CraftItemStack.asNMSCopy(combined);
        check(nms.has(net.minecraft.core.component.DataComponents.GLIDER),"componente glider real");
        check(nms.get(net.minecraft.core.component.DataComponents.EQUIPPABLE).assetId().get().identifier().toString().equals("astral:minecraft_diamond_vacio"),"asset variante real");
        owner.getInventory().setChestplate(combined.clone());check(starts(owner),"pechera combinada inicia planeo en Survival");
        owner.setGliding(true);reset(owner);gesture(owner,true);check(owner.getVelocity().length()>1.59,"pechera combinada impulsa en Survival");
        var dungeon=Bukkit.createWorld(new WorldCreator("mina").type(WorldType.FLAT).generatorSettings("{\"layers\":[{\"block\":\"minecraft:bedrock\",\"height\":1}],\"biome\":\"minecraft:plains\"}"));
        owner.teleport(new Location(dungeon,0,100,0));check(!starts(owner),"mazmorra cancela planeo combinado");
        cmd("npcastigoprobe ByTrainx");check(!owner.hasMetadata("np.spawn"),"pechera combinada no recibe castigo de spawn");
        owner.getInventory().setChestplate(wings.clone());cmd("npcastigoprobe ByTrainx");check(!owner.hasMetadata("np.spawn"),"alas solas no reciben castigo de spawn");
        other.getInventory().setChestplate(new ItemStack(Material.ELYTRA));cmd("npcastigoprobe OtroJugador");check(other.hasMetadata("np.spawn"),"elytra vanilla conserva el castigo previo");
        owner.getInventory().setChestplate(combined.clone());
        owner.setGliding(true);reset(owner);gesture(owner,true);check(owner.getVelocity().length()==0,"mazmorra cancela impulso combinado");
        owner.teleport(new Location(Bukkit.getWorld("world"),0,100,0));owner.setGliding(false);
        var economy=Bukkit.getServicesManager().getRegistration(net.milkbowl.vault.economy.Economy.class).getProvider();
        economy.withdrawPlayer(owner,economy.getBalance(owner));
        owner.performCommand("alasforja");click(owner,13);click(owner,13);
        check(org.bukkit.craftbukkit.inventory.CraftItemStack.asNMSCopy(owner.getInventory().getItemInMainHand()).has(net.minecraft.core.component.DataComponents.GLIDER),"sin plata conserva alas y pechera");
        check(owner.getOpenInventory().getTopInventory().getItem(41).getItemMeta().getLore().toString().contains("insuficiente"),"precio y error visibles en menu");
        owner.closeInventory();economy.depositPlayer(owner,150000000);
        for(int i=1;i<36;i++)owner.getInventory().setItem(i,new ItemStack(Material.STONE,64));
        owner.performCommand("alasforja");click(owner,13);click(owner,13);
        check(economy.getBalance(owner)==150000000,"inventario lleno no cobra");
        check(owner.getOpenInventory().getTopInventory().getItem(41).getItemMeta().getLore().toString().contains("Libera"),"inventario lleno bloquea sin perder alas");
        owner.closeInventory();owner.getInventory().setItem(1,null);
        owner.performCommand("alasforja");click(owner,13);check(economy.getBalance(owner)==150000000,"confirmacion no cobra antes del segundo clic");click(owner,13);
        check(economy.getBalance(owner)==0,"separar cobra 150 millones exactos");
        var separated=owner.getInventory().getItemInMainHand();
        check(!org.bukkit.craftbukkit.inventory.CraftItemStack.asNMSCopy(separated).has(net.minecraft.core.component.DataComponents.GLIDER),"separar quita glider");
        check(separated.equals(chest),"separar restaura todos los componentes originales");
        check(separated.getItemMeta().getLore().equals(chest.getItemMeta().getLore()),"separar restaura lore");
        check(separated.getEnchantments().equals(chest.getEnchantments()) && ((org.bukkit.inventory.meta.Damageable)separated.getItemMeta()).getDamage()==17,"separar conserva defensa encantada y desgaste");
        check(Arrays.stream(owner.getInventory().getContents()).filter(Objects::nonNull).filter(i->i.getType()==Material.ELYTRA).mapToInt(ItemStack::getAmount).sum()==1,"separar devuelve una sola ala");
        owner.performCommand("alasforja");click(owner,13);owner.closeInventory();
        check(owner.getInventory().getItemInMainHand().equals(separated),"cancelar confirmacion conserva pieza");
        owner.performCommand("alasforja");owner.getInventory().setItemInMainHand(new ItemStack(Material.STONE));click(owner,13);
        check(owner.getOpenInventory().getTopInventory().getType()==org.bukkit.event.inventory.InventoryType.CRAFTING && economy.getBalance(owner)==0,"cambio de objeto invalida confirmacion sin cobrar");
        owner.getInventory().clear();owner.getInventory().setChestplate(null);
        owner.getInventory().setItemInMainHand(item("berserker_1_chestplate",owner));owner.getInventory().addItem(wings.clone());
        cmd("minecraft:item modify entity ByTrainx weapon.mainhand {function:\"minecraft:set_enchantments\",enchantments:{\"astral:mejora_armadura\":3,\"astral:gema_amatista_armadura_1\":1},add:true}");
        cmd("minecraft:item modify entity ByTrainx weapon.mainhand {function:\"minecraft:set_custom_data\",tag:{other:{keep:42}}}");
        var before=org.bukkit.craftbukkit.inventory.CraftItemStack.asNMSCopy(owner.getInventory().getItemInMainHand());
        owner.performCommand("alasforja");click(owner,13);click(owner,13);
        var astral=org.bukkit.craftbukkit.inventory.CraftItemStack.asNMSCopy(owner.getInventory().getItemInMainHand());
        check(astral.has(net.minecraft.core.component.DataComponents.GLIDER),"combina pechera Astral");
        check(astral.get(net.minecraft.core.component.DataComponents.ATTRIBUTE_MODIFIERS).equals(before.get(net.minecraft.core.component.DataComponents.ATTRIBUTE_MODIFIERS)),"combinar conserva todos los atributos Astral");
        owner.getInventory().addItem(wings.clone());owner.performCommand("alasforja");
        check(owner.getOpenInventory().getTopInventory().getItem(41).getItemMeta().getDisplayName().contains("Separar") && owner.getInventory().contains(Material.ELYTRA),"pieza combinada solo permite separar, sin consumir otra ala");owner.closeInventory();
        cmd("execute as ByTrainx run function astral:forge/ipl/berserker_2_chestplate/berserker_1_chestplate {slot:\"weapon.mainhand\"}");
        astral=org.bukkit.craftbukkit.inventory.CraftItemStack.asNMSCopy(owner.getInventory().getItemInMainHand());
        check(astral.has(net.minecraft.core.component.DataComponents.GLIDER),"subir tier conserva glider");
        check(astral.get(net.minecraft.core.component.DataComponents.EQUIPPABLE).assetId().get().identifier().toString().equals("astral:astral_berserker_2_vacio"),"subir tier elige variante del tier nuevo");
        var gem=Registry.ENCHANTMENT.get(NamespacedKey.fromString("astral:gema_amatista_armadura_1"));
        check(owner.getInventory().getItemInMainHand().getEnchantmentLevel(gem)==1 && owner.getInventory().getItemInMainHand().getEnchantmentLevel(Registry.ENCHANTMENT.get(NamespacedKey.fromString("astral:mejora_armadura")))==3,"subir tier conserva gema y mejora");
        cmd("execute if items entity ByTrainx weapon.mainhand *[minecraft:custom_data~{other:{keep:42},astral:{alas_vacio:1b,alas_asset:\"astral:berserker_2\"}}] run tag ByTrainx add np.test.keep");
        check(owner.getScoreboardTags().contains("np.test.keep"),"tier conserva custom_data ajeno y guarda asset nuevo");
        cmd("minecraft:item modify entity ByTrainx weapon.mainhand astral:ficha/berserker_2_chestplate/4");
        check(owner.getInventory().getItemInMainHand().getItemMeta().getLore().stream().filter(l->l.contains("Alas del Vacio:")).count()==1,"reforja mantiene exactamente una linea de alas");
        economy.depositPlayer(owner,150000000);owner.performCommand("alasforja");click(owner,13);click(owner,13);
        astral=org.bukkit.craftbukkit.inventory.CraftItemStack.asNMSCopy(owner.getInventory().getItemInMainHand());
        check(!astral.has(net.minecraft.core.component.DataComponents.GLIDER) && astral.get(net.minecraft.core.component.DataComponents.EQUIPPABLE).assetId().get().identifier().toString().equals("astral:berserker_2"),"separar despues del tier restaura asset correcto");
        owner.getInventory().clear();owner.getInventory().setChestplate(null);
        flightTests();
        }catch(Throwable t){failures++;t.printStackTrace();getLogger().info("NAVE EXCEPTION failures="+failures);}},2);
    }
    @Override public void onEnable(){getCommand("naveprobe").setExecutor((s,c,l,a)->{Bukkit.getScheduler().runTask(this,()->{try{
        if(a.length>0 && a[0].equals("persist")){
            check(Boolean.TRUE.equals(ch.njol.skript.variables.Variables.getVariable("navepremios.publico",null,false)),"interruptor persiste tras reinicio");
            cmd("navepremios privado");
            getLogger().info("NAVE PERSIST failures="+failures);
        }else tests();
    }catch(Throwable t){failures++;t.printStackTrace();getLogger().info("NAVE EXCEPTION failures="+failures);}});return true;});}
}
