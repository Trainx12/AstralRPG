package astral;
import java.util.*;
import org.bukkit.*;
import org.bukkit.entity.*;
import org.bukkit.inventory.*;
import org.bukkit.persistence.PersistentDataType;
import org.bukkit.event.*;
import org.bukkit.event.entity.*;
import org.bukkit.event.player.*;
import org.bukkit.potion.*;
import dev.aurelium.auraskills.api.AuraSkillsApi;

/** Las seis armas pendientes E4/E5. Su obtención la conectan esas tandas al existir. */
final class AstralAccesoriosWeapons implements Listener {
    final AstralAccesorios plugin;boolean casting;
    final Map<UUID,Long> cooldown=new HashMap<>();
    AstralAccesoriosWeapons(AstralAccesorios p){plugin=p;}
    ItemStack item(String id){
        var c=plugin.getConfig().getConfigurationSection("weapons."+id);if(c==null)return null;
        ItemStack i=new ItemStack(Material.valueOf(c.getString("material")));var m=i.getItemMeta();m.displayName(plugin.text("§d"+c.getString("name")));m.setItemModel(new NamespacedKey("astral","e7/"+id));m.setUnbreakable(true);
        m.getPersistentDataContainer().set(plugin.key("special"),PersistentDataType.STRING,id);m.getPersistentDataContainer().set(plugin.key("serial"),PersistentDataType.STRING,UUID.randomUUID().toString());
        m.lore(List.of(plugin.text("§7Se adapta a tu tier · origen "+c.getString("source")),plugin.text("§eDerecho: "+c.getString("ability")),plugin.text("§720 maná · 8 s de recarga · sin PvP")));i.setItemMeta(m);return i;
    }
    String id(ItemStack i){if(i==null||!i.hasItemMeta())return "";return i.getItemMeta().getPersistentDataContainer().getOrDefault(plugin.key("special"),PersistentDataType.STRING,"");}
    double damage(Player p,String id){var o=Bukkit.getScoreboardManager().getMainScoreboard().getObjective("astral.wt");int tier=o==null?1:Math.clamp(o.getScore(p.getName()).getScore(),1,10);return plugin.getConfig().getDouble("damage."+tier,100)*plugin.getConfig().getDouble("weapons."+id+".factor",1);}
    static boolean enemy(Entity x){return x instanceof LivingEntity&&!(x instanceof Player)&&!(x instanceof ArmorStand)&&!(x instanceof AbstractVillager)&&!(x instanceof Tameable t&&t.isTamed())&&!x.isInvulnerable()&&!x.isDead()&&Collections.disjoint(x.getScoreboardTags(),Set.of("astral.sincombate","astral.mascota","astral.invocacion","asw.protected"));}
    @EventHandler(priority=EventPriority.HIGHEST,ignoreCancelled=true) public void melee(EntityDamageByEntityEvent e){
        if(casting||!(e.getDamager() instanceof Player p))return;String id=id(p.getInventory().getItemInMainHand());if(id.isEmpty())return;
        if(!plugin.enabled(p)||!enemy(e.getEntity())){e.setCancelled(true);return;}
        // Es daño base del tier, con el enfriamiento vanilla. El complemento E7 final suma bonus.
        e.setDamage(damage(p,id)*(.2+.8*Math.pow(p.getAttackCooldown(),2)));
    }
    @EventHandler(priority=EventPriority.HIGHEST) public void interact(PlayerInteractEvent e){
        if(e.getHand()!=EquipmentSlot.HAND||!e.getAction().isRightClick()||e.useItemInHand()==Event.Result.DENY)return;Player p=e.getPlayer();String id=id(p.getInventory().getItemInMainHand());if(id.isEmpty())return;e.setCancelled(true);
        if(!plugin.enabled(p)||cooldown.getOrDefault(p.getUniqueId(),0L)>System.currentTimeMillis())return;
        var hit=p.getWorld().rayTrace(p.getEyeLocation(),p.getEyeLocation().getDirection(),16,FluidCollisionMode.NEVER,true,.5,AstralAccesoriosWeapons::enemy);if(hit==null||!(hit.getHitEntity() instanceof LivingEntity target))return;
        var user=AuraSkillsApi.get().getUser(p.getUniqueId());if(user==null||!user.isLoaded()||user.getMana()<20){p.sendMessage("§cNecesitás 20 de maná.");return;}
        user.setMana(user.getMana()-20);cooldown.put(p.getUniqueId(),System.currentTimeMillis()+8000);
        double factor=id.equals("martillo_brasas")?1.5:id.equals("daga_vacio")?1.8:1;
        casting=true;try{target.damage(damage(p,id)*factor,p);}finally{casting=false;}
        var cause=target.getLastDamageCause();if(cause==null||cause.isCancelled())return;
        switch(id){
            case "aguijon_colmena"->target.addPotionEffect(new PotionEffect(PotionEffectType.POISON,60,0));
            case "colmillo_eclipse"->{var heal=new EntityRegainHealthEvent(p,p.getAttribute(org.bukkit.attribute.Attribute.MAX_HEALTH).getValue()*.02,EntityRegainHealthEvent.RegainReason.CUSTOM);Bukkit.getPluginManager().callEvent(heal);if(!heal.isCancelled())p.setHealth(Math.min(p.getAttribute(org.bukkit.attribute.Attribute.MAX_HEALTH).getValue(),p.getHealth()+heal.getAmount()));}
            case "martillo_brasas"->target.setFireTicks(Math.max(60,target.getFireTicks()));
            case "arpon_abisal"->target.addPotionEffect(new PotionEffect(PotionEffectType.SLOWNESS,60,1));
            case "cana_batalla"->target.addPotionEffect(new PotionEffect(PotionEffectType.WEAKNESS,60,1));
        }
        if(AstralAccesorios.fx(p)>0)p.spawnParticle(Particle.ENCHANT,target.getLocation().add(0,1,0),12,.4,.5,.4,.01);
    }
    @EventHandler public void quit(PlayerQuitEvent e){cooldown.remove(e.getPlayer().getUniqueId());}
}
