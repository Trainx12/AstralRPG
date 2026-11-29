package astraltest;

import java.util.*;
import org.bukkit.*;
import org.bukkit.entity.Player;
import org.bukkit.inventory.*;
import org.bukkit.plugin.java.JavaPlugin;
import org.bukkit.craftbukkit.*;
import org.bukkit.craftbukkit.entity.CraftPlayer;
import net.minecraft.server.level.*;
import net.minecraft.server.network.*;
import net.minecraft.network.*;
import net.minecraft.network.protocol.PacketFlow;
import com.mojang.authlib.GameProfile;
import net.minecraft.world.inventory.CraftingMenu;
import dev.aurelium.auraskills.api.AuraSkillsApi;
import dev.aurelium.auraskills.api.skill.Skills;


public final class NudillosProbe extends JavaPlugin {
    Player player; int failures; Map<org.bukkit.enchantments.Enchantment,Integer> enchantments;
    void check(boolean ok,String message) {if(!ok)failures++;getLogger().info("NUDILLOS "+(ok?"PASS ":"FAIL ")+message);}
    Player fake() throws Exception {
        var server=((CraftServer)Bukkit.getServer()).getServer();
        var world=((CraftWorld)Bukkit.getWorlds().getFirst()).getHandle();
        var profile=new GameProfile(UUID.nameUUIDFromBytes("AstralNudillosProbe".getBytes()),"NudillosProbe");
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
    ItemStack item(String id) {
        return Bukkit.getLootTable(NamespacedKey.fromString("astral:item/"+id)).populateLoot(new Random(),new org.bukkit.loot.LootContext.Builder(player.getLocation()).build()).iterator().next();
    }

    void cmd(String command) {check(Bukkit.dispatchCommand(Bukkit.getConsoleSender(),command),"comando "+command.split(" ")[0]);}
    public boolean onCommand(org.bukkit.command.CommandSender sender, org.bukkit.command.Command command,String label,String[] args) {
        try {
            if(args[0].equals("start")) {
                player=fake(); player.getInventory().clear();player.setGameMode(GameMode.SURVIVAL);
                AuraSkillsApi.get().getUserManager().loadUser(player.getUniqueId());
                check(Bukkit.getPluginManager().isPluginEnabled("AstralDecor"),"AstralDecor activo");
            }
            if(args[0].equals("test")) {
                var runtime=Bukkit.getPluginManager().getPlugin("AstralNudillos");
                if(runtime==null)runtime=Bukkit.getPluginManager().getPlugin("AstralDecor");
                var hit=runtime.getClass().getMethod("glovesRequirement",org.bukkit.event.entity.EntityDamageByEntityEvent.class);
                var enemy=player.getWorld().spawn(player.getLocation().add(3,0,0),org.bukkit.entity.Zombie.class);enemy.setAI(false);
                for(int level:List.of(15,16)) {
                    AuraSkillsApi.get().getUser(player.getUniqueId()).setSkillLevel(Skills.FIGHTING,level);
                    player.getInventory().setItemInOffHand(item("guantes_meteoro"));
                    var source=org.bukkit.damage.DamageSource.builder(org.bukkit.damage.DamageType.PLAYER_ATTACK).withCausingEntity(player).withDirectEntity(player).build();
                    var event=new org.bukkit.event.entity.EntityDamageByEntityEvent(player,enemy,org.bukkit.event.entity.EntityDamageEvent.DamageCause.ENTITY_ATTACK,source,10);
                    // Validar tambien que el listener independiente este registrado.
                    if(runtime.getName().equals("AstralNudillos"))Bukkit.getPluginManager().callEvent(event);
                    else hit.invoke(runtime,event);
                    check(event.isCancelled()==(level<16),"Combate "+level+" bloqueo="+event.isCancelled());
                }
                player.getInventory().setItemInMainHand(item("espada_3"));player.getInventory().setItemInOffHand(null);
                var handle=((CraftPlayer)player).getHandle();handle.detectEquipmentUpdates();
                double base=player.getAttribute(org.bukkit.attribute.Attribute.ATTACK_DAMAGE).getValue();
                player.getInventory().setItemInOffHand(item("guantes_meteoro"));handle.detectEquipmentUpdates();
                check(Math.abs(player.getAttribute(org.bukkit.attribute.Attribute.ATTACK_DAMAGE).getValue()/base-1.25)<.00001,"dano real x1.25");

                enemy.remove();
            }
            if(args[0].startsWith("migration")) {
                    boolean withOldModifier=args[0].equals("migration1");
                    var old=item("guantes_meteoro");var meta=old.getItemMeta();
                    meta.removeAttributeModifier(org.bukkit.attribute.Attribute.ATTACK_DAMAGE);
                    if(withOldModifier)meta.addAttributeModifier(org.bukkit.attribute.Attribute.ATTACK_DAMAGE,new org.bukkit.attribute.AttributeModifier(new NamespacedKey("astral","guantes_meteoro"),.10,org.bukkit.attribute.AttributeModifier.Operation.MULTIPLY_SCALAR_1,EquipmentSlotGroup.OFFHAND));
                    var pdc=meta.getPersistentDataContainer();
                    var req=pdc.getAdapterContext().newPersistentDataContainer();
                    req.set(new NamespacedKey("auraskills","fighting"),org.bukkit.persistence.PersistentDataType.INTEGER,12);
                    pdc.set(new NamespacedKey("auraskills","item_requirements"),org.bukkit.persistence.PersistentDataType.TAG_CONTAINER,req);
                    pdc.set(new NamespacedKey("probe","conservar"),org.bukkit.persistence.PersistentDataType.INTEGER,42);
                    old.setItemMeta(meta);old.addUnsafeEnchantment(org.bukkit.enchantments.Enchantment.SHARPNESS,3);
                    var gem=org.bukkit.Registry.ENCHANTMENT.get(new NamespacedKey("astral","gema_rubi_arma_1"));
                    if(gem==null)throw new IllegalStateException("gema de prueba ausente");
                    old.addUnsafeEnchantment(gem,1);
                    enchantments=old.getEnchantments();player.getInventory().setItemInOffHand(old);
                    cmd("execute as "+player.getName()+" run function astral:upgrade/guantes_mano_secundaria");
            }
            if(args[0].startsWith("check")) {
                    boolean withOldModifier=args[0].equals("check1");
                    var updated=player.getInventory().getItemInOffHand();var result=updated.getItemMeta();
                    check(updated.getEnchantments().equals(enchantments),"encantamientos y gema conservados old10="+withOldModifier);
                    check(result.getPersistentDataContainer().get(new NamespacedKey("probe","conservar"),org.bukkit.persistence.PersistentDataType.INTEGER)==42,"PDC ajeno conservado");
                    check(result.getPersistentDataContainer().get(new NamespacedKey("auraskills","item_requirements"),org.bukkit.persistence.PersistentDataType.TAG_CONTAINER).get(new NamespacedKey("auraskills","fighting"),org.bukkit.persistence.PersistentDataType.INTEGER)==16,"requisito migrado a 16");
                    check(result.getAttributeModifiers(org.bukkit.attribute.Attribute.ATTACK_DAMAGE).iterator().next().getAmount()==.25,"bonus migrado a .25");
                    var snapshot=updated.clone();cmd("execute as "+player.getName()+" run function astral:upgrade/guantes_mano_secundaria");
                    check(snapshot.equals(player.getInventory().getItemInOffHand()),"segunda migracion no cambia el item");
            }
            if(args[0].equals("result"))getLogger().info("NUDILLOS RESULT failures="+failures);
        } catch(Throwable e) {failures++;e.printStackTrace();getLogger().severe("NUDILLOS FAIL "+e);}
        return true;
    }
}
