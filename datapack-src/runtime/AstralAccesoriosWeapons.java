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
    static final Map<String,String> NAMES=Map.ofEntries(
        Map.entry("aguijon_colmena","Colmillo de la Colmena"),
        Map.entry("colmillo_eclipse","Garra del Eclipse"),
        Map.entry("martillo_brasas","Brasa Eterna"),
        Map.entry("daga_vacio","Fragmento del Vacío"),
        Map.entry("arpon_abisal","Arpón Astral"),
        Map.entry("cana_batalla","Caña de Batalla"),
        Map.entry("brujula_astral","Brújula Astral"));
    String name(String id){return NAMES.getOrDefault(id,id);}
    // Sólo cambia el nombre conocido anterior. Conserva nombres personalizados, UUID y PDC.
    void rename(ItemStack item){rename(null,item);}
    void rename(Player p,ItemStack item){
        if(item==null||!item.hasItemMeta())return;
        var m=item.getItemMeta();String id=id(item);
        if(id.isEmpty()&&m.getPersistentDataContainer().has(plugin.key("weapon"),PersistentDataType.BOOLEAN)
            &&new NamespacedKey("astral","e7/brujula_astral").equals(m.getItemModel()))id="brujula_astral";
        String old=switch(id){case "aguijon_colmena"->"Aguijón de la Colmena";case "colmillo_eclipse"->"Colmillo Eclipse";case "martillo_brasas"->"Martillo de las Brasas";case "daga_vacio"->"Daga del Vacío";case "arpon_abisal"->"Arpón Abisal";default->"";};
        boolean changed=false;
        if(!old.isEmpty()&&plugin.text("§d"+old).equals(m.displayName())){m.displayName(plugin.text("§d"+name(id)));changed=true;}
        if(id.equals("brujula_astral")&&m.lore()!=null&&m.lore().stream().anyMatch(c->{String s=net.kyori.adventure.text.serializer.plain.PlainTextComponentSerializer.plainText().serialize(c);return s.contains("Derecho: estrella")||s.contains("rayo estelar");})){m.lore(plugin.compassLore());changed=true;}
        if(p!=null&&!id.isEmpty()&&!id.equals("brujula_astral")&&plugin.getConfig().isConfigurationSection("weapons."+id)){
            int tier=tierOf(p);
            long dmg=Math.round(damage(p,id));
            var loc=Locale.forLanguageTag("es-AR");
            var line=plugin.text("§7Daño: §c+"+String.format(loc,"%,d",dmg)+" §b(Tier "+tier+")");
            var orig=m.lore();
            var lore=orig==null?new ArrayList<net.kyori.adventure.text.Component>():new ArrayList<>(orig);
            var plain=net.kyori.adventure.text.serializer.plain.PlainTextComponentSerializer.plainText();
            int idx=-1;
            for(int k=0;k<lore.size();k++)if(plain.serialize(lore.get(k)).startsWith("Daño: ")){idx=k;break;}
            if(idx>=0)lore.set(idx,line);else lore.add(0,line);
            if(!Objects.equals(orig,lore)){m.lore(lore);changed=true;}
        }
        if(changed)item.setItemMeta(m);
    }
    void renameInventory(Player p){if(plugin.allowed(p))for(ItemStack i:p.getInventory().getContents())rename(p,i);}
    @EventHandler public void joined(PlayerJoinEvent e){renameInventory(e.getPlayer());}
    @EventHandler public void held(PlayerItemHeldEvent e){if(plugin.allowed(e.getPlayer()))rename(e.getPlayer(),e.getPlayer().getInventory().getItem(e.getNewSlot()));}
    @EventHandler public void closed(org.bukkit.event.inventory.InventoryCloseEvent e){if(e.getPlayer() instanceof Player p)renameInventory(p);}
    @EventHandler(priority=EventPriority.MONITOR,ignoreCancelled=true) public void picked(EntityPickupItemEvent e){if(e.getEntity() instanceof Player p&&plugin.allowed(p))rename(p,e.getItem().getItemStack());}
    final AstralAccesorios plugin;boolean casting;
    final Map<UUID,Long> cooldown=new HashMap<>();
    final Map<UUID,Double> harpoons=new HashMap<>();
    AstralAccesoriosWeapons(AstralAccesorios p){
        plugin=p;
        Bukkit.getScheduler().runTaskTimer(p,()->{for(Player pl:Bukkit.getOnlinePlayers())renameInventory(pl);},40,40);
    }
    int tierOf(Player p){var o=Bukkit.getScoreboardManager().getMainScoreboard().getObjective("astral.wt");return o==null?1:Math.clamp(o.getScore(p.getName()).getScore(),1,10);}
    ItemStack item(String id){
        var c=plugin.getConfig().getConfigurationSection("weapons."+id);if(c==null)return null;
        ItemStack i=new ItemStack(Material.valueOf(c.getString("material")));var m=i.getItemMeta();m.displayName(plugin.text("§d"+name(id)));m.setItemModel(new NamespacedKey("astral","e7/"+id));m.setUnbreakable(true);
        m.getPersistentDataContainer().set(plugin.key("special"),PersistentDataType.STRING,id);m.getPersistentDataContainer().set(plugin.key("serial"),PersistentDataType.STRING,UUID.randomUUID().toString());
        m.lore(List.of(plugin.text("§7Se adapta a tu tier · origen "+c.getString("source")),plugin.text("§eDerecho: "+c.getString("ability")),plugin.text("§720 maná · 8 s de recarga · sin PvP")));i.setItemMeta(m);return i;
    }
    String id(ItemStack i){if(i==null||!i.hasItemMeta())return "";return i.getItemMeta().getPersistentDataContainer().getOrDefault(plugin.key("special"),PersistentDataType.STRING,"");}
    boolean fishingAllowed(Player p,String id){if(!Set.of("arpon_abisal","cana_batalla").contains(id))return true;var e5=Bukkit.getPluginManager().getPlugin("AstralPesca");if(e5==null)return true;try{return (boolean)e5.getClass().getMethod("enabled",Player.class).invoke(e5,p);}catch(ReflectiveOperationException ex){return false;}}
    double damage(Player p,String id){var o=Bukkit.getScoreboardManager().getMainScoreboard().getObjective("astral.wt");int tier=o==null?1:Math.clamp(o.getScore(p.getName()).getScore(),1,10);return plugin.getConfig().getDouble("damage."+tier,100)*plugin.getConfig().getDouble("weapons."+id+".factor",1);}
    static boolean enemy(Entity x){return x instanceof LivingEntity&&!(x instanceof Player)&&!(x instanceof ArmorStand)&&!(x instanceof AbstractVillager)&&!(x instanceof Tameable t&&t.isTamed())&&!x.isInvulnerable()&&!x.isDead()&&Collections.disjoint(x.getScoreboardTags(),Set.of("astral.sincombate","astral.mascota","astral.invocacion","asw.protected"));}
    static double gemDamageFactor(ItemStack it){
        if(it==null||!it.hasItemMeta())return 1;
        double f=1;
        for(var ench:it.getEnchantments().keySet()){
            var k=ench.getKey();
            if(!"astral".equals(k.getNamespace()))continue;
            String n=k.getKey();
            if(n.startsWith("gema_rubi_arma_")){int q=n.charAt(n.length()-1)-'0';if(q>=1&&q<=5)f*=1+new double[]{0,.04,.07,.11,.16,.22}[q];}
            else if(n.startsWith("gema_zafiro_arma_")||n.startsWith("gema_opalo_arma_")){int q=n.charAt(n.length()-1)-'0';if(q==4)f*=1.02;else if(q==5)f*=1.03;}
        }
        return f;
    }
    @EventHandler(priority=EventPriority.NORMAL,ignoreCancelled=true) public void melee(EntityDamageByEntityEvent e){
        if(casting||!(e.getDamager() instanceof Player p))return;ItemStack hand=p.getInventory().getItemInMainHand();String id=id(hand);if(id.isEmpty())return;
        if(!plugin.enabled(p)||!fishingAllowed(p,id)||!enemy(e.getEntity())){e.setCancelled(true);return;}
        // Es daño base del tier, con el enfriamiento vanilla y gemas de daño. AstralGemas (HIGH) y E7 (MONITOR) suman sus bonus después.
        e.setDamage(damage(p,id)*gemDamageFactor(hand)*(.2+.8*Math.pow(p.getAttackCooldown(),2)));
    }
    @EventHandler(priority=EventPriority.HIGHEST) public void interact(PlayerInteractEvent e){
        if(!e.getAction().isRightClick())return;
        Player p=e.getPlayer();String id=id(p.getInventory().getItemInMainHand());if(id.isEmpty())return;
        if(e.getHand()!=EquipmentSlot.HAND){e.setUseItemInHand(Event.Result.DENY);e.setUseInteractedBlock(Event.Result.DENY);e.setCancelled(true);return;}
        if(e.useItemInHand()==Event.Result.DENY)return;
        e.setUseItemInHand(Event.Result.DENY);e.setUseInteractedBlock(Event.Result.DENY);e.setCancelled(true);p.clearActiveItem();p.updateInventory();
        if(!plugin.enabled(p)||!fishingAllowed(p,id))return;
        long cdLeft=cooldown.getOrDefault(p.getUniqueId(),0L)-System.currentTimeMillis();
        if(cdLeft>0){p.sendActionBar(plugin.text("§eHabilidad en recarga: "+((cdLeft+999)/1000)+" s"));return;}
        var hit=p.getWorld().rayTrace(p.getEyeLocation(),p.getEyeLocation().getDirection(),16,FluidCollisionMode.NEVER,true,.5,AstralAccesoriosWeapons::enemy);LivingEntity target=hit!=null&&hit.getHitEntity() instanceof LivingEntity entity?entity:null;if(target==null&&!id.equals("arpon_abisal"))return;
        var user=AuraSkillsApi.get().getUser(p.getUniqueId());if(user==null||!user.isLoaded()||user.getMana()<20){p.sendMessage("§cTe faltan "+(user==null||!user.isLoaded()?20:(int)Math.ceil(20-user.getMana()))+" de maná (necesitás 20).");return;}
        user.setMana(user.getMana()-20);cooldown.put(p.getUniqueId(),System.currentTimeMillis()+8000);
        if(id.equals("arpon_abisal")){
            Snowball spear=p.launchProjectile(Snowball.class,p.getEyeLocation().getDirection().multiply(1.6));
            spear.setItem(p.getInventory().getItemInMainHand().asOne());harpoons.put(spear.getUniqueId(),damage(p,id));
            Bukkit.getScheduler().runTaskLater(plugin,()->{if(harpoons.remove(spear.getUniqueId())!=null){spear.remove();returnHarpoon(p,spear.getLocation());}},20);return;
        }
        double factor=id.equals("martillo_brasas")?1.5:id.equals("daga_vacio")?1.8:1;
        casting=true;try{target.damage(damage(p,id)*factor,p);}finally{casting=false;}
        var cause=target.getLastDamageCause();if(cause==null||cause.isCancelled())return;
        switch(id){
            case "aguijon_colmena"->target.addPotionEffect(new PotionEffect(PotionEffectType.POISON,60,0));
            case "colmillo_eclipse"->{var heal=new EntityRegainHealthEvent(p,p.getAttribute(org.bukkit.attribute.Attribute.MAX_HEALTH).getValue()*.02,EntityRegainHealthEvent.RegainReason.CUSTOM);Bukkit.getPluginManager().callEvent(heal);if(!heal.isCancelled())p.setHealth(Math.min(p.getAttribute(org.bukkit.attribute.Attribute.MAX_HEALTH).getValue(),p.getHealth()+heal.getAmount()));}
            case "martillo_brasas"->target.setFireTicks(Math.max(60,target.getFireTicks()));
            case "arpon_abisal"->target.addPotionEffect(new PotionEffect(PotionEffectType.SLOWNESS,60,1));
            case "cana_batalla"->{target.addPotionEffect(new PotionEffect(PotionEffectType.WEAKNESS,60,1));target.setVelocity(p.getLocation().toVector().subtract(target.getLocation().toVector()).normalize().multiply(1.2).setY(.2));}
        }
        if(AstralAccesorios.fx(p)>0)p.spawnParticle(Particle.ENCHANT,target.getLocation().add(0,1,0),12,.4,.5,.4,.01);
    }
    @EventHandler(priority=EventPriority.HIGHEST,ignoreCancelled=true) public void harpoon(ProjectileHitEvent e){
        Double amount=harpoons.remove(e.getEntity().getUniqueId());if(amount==null||!(e.getEntity().getShooter() instanceof Player p))return;
        if(plugin.enabled(p)&&fishingAllowed(p,"arpon_abisal")&&enemy(e.getHitEntity())&&e.getHitEntity() instanceof LivingEntity target){casting=true;try{target.damage(amount,p);}finally{casting=false;}}
        Location at=e.getEntity().getLocation();e.getEntity().remove();returnHarpoon(p,at);
    }
    void returnHarpoon(Player p,Location at){
        if(!p.isOnline()||p.getWorld()!=at.getWorld())return;
        Snowball back=at.getWorld().spawn(at,Snowball.class);back.setGravity(false);back.setItem(item("arpon_abisal"));
        new org.bukkit.scheduler.BukkitRunnable(){int ticks;public void run(){if(!p.isOnline()||p.getWorld()!=back.getWorld()||!back.isValid()||++ticks>25||back.getLocation().distanceSquared(p.getEyeLocation())<1){back.remove();cancel();return;}back.setVelocity(p.getEyeLocation().toVector().subtract(back.getLocation().toVector()).normalize().multiply(1.8));}}.runTaskTimer(plugin,1,1);
    }
    @EventHandler public void quit(PlayerQuitEvent e){cooldown.remove(e.getPlayer().getUniqueId());}
}
