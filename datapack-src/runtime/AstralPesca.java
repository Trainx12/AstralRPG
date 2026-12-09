package astral;

import java.util.*;
import java.time.*;
import net.kyori.adventure.text.Component;
import net.kyori.adventure.key.Key;
import org.bukkit.*;
import org.bukkit.attribute.Attribute;
import org.bukkit.command.*;
import org.bukkit.entity.*;
import org.bukkit.event.*;
import org.bukkit.event.entity.*;
import org.bukkit.event.inventory.*;
import org.bukkit.event.player.*;
import org.bukkit.inventory.*;
import org.bukkit.persistence.PersistentDataType;
import org.bukkit.plugin.java.JavaPlugin;
import org.bukkit.scheduler.BukkitTask;
import org.bukkit.permissions.PermissionAttachment;
import io.lumine.mythic.bukkit.MythicBukkit;
import dev.aurelium.auraskills.api.AuraSkillsApi;
import dev.aurelium.auraskills.api.skill.Skills;

/** E5: trabajo por anzuelo activo, sin recorridas globales por tick. */
public final class AstralPesca extends JavaPlugin implements Listener {
    AstralExpansionCombat combat;
    boolean publico; final Random random=new Random();
    final Map<UUID,Cast> casts=new HashMap<>();
    final Map<UUID,UUID> creatures=new HashMap<>();
    final Map<UUID,PermissionAttachment> access=new HashMap<>();
    static final String[] QUALITY={"Bronce","Plata","Oro","Diamante"};
    static final Map<String,String> MAT_NAMES=Map.ofEntries(
        Map.entry("FISHING_ROD","Caña común"),Map.entry("IRON_INGOT","Lingote de hierro"),
        Map.entry("COPPER_INGOT","Lingote de cobre"),Map.entry("GOLD_INGOT","Lingote de oro"),
        Map.entry("DIAMOND","Diamante"),Map.entry("NETHERITE_INGOT","Lingote de netherita"),
        Map.entry("STRING","Hilo"),Map.entry("BLAZE_ROD","Vara de blaze"),
        Map.entry("OBSIDIAN","Obsidiana"),Map.entry("WHEAT","Trigo"),
        Map.entry("SUGAR","Azúcar"),Map.entry("ROTTEN_FLESH","Carne podrida"),
        Map.entry("SPIDER_EYE","Ojo de araña"),Map.entry("COD","Bacalao"),
        Map.entry("GOLD_NUGGET","Pepita de oro"));
    String matName(String key){
        if(key.startsWith("e5_")){String raw=key.substring(3);return getConfig().getString("items."+raw+".name",raw.replace('_',' '));}
        return MAT_NAMES.getOrDefault(key,key.toLowerCase(Locale.ROOT).replace('_',' '));
    }
    String recipeDisplayName(String id){
        if(id.equals("arpon_abisal"))return "Arpón Astral";
        if(id.equals("cana_batalla"))return "Caña de Batalla";
        return getConfig().getString("items."+id+".name",id.replace('_',' '));
    }
    int countIngredient(Player p,String ingredient){
        int have=0;
        for(int s=0;s<36;s++){ItemStack it=p.getInventory().getItem(s);if(it==null)continue;boolean match=ingredient.startsWith("e5_")?id(it).equals(ingredient.substring(3)):id(it).isEmpty()&&it.getType().name().equals(ingredient);if(match)have+=it.getAmount();}
        return have;
    }
    static final class Cast { FishHook hook; String rod,bait,zone; boolean ready,completing; int ticks; BukkitTask task; EquipmentSlot hand=EquipmentSlot.HAND; }
    static final class View implements InventoryHolder {
        Inventory inventory; final Map<Integer,String> actions=new HashMap<>();
        public Inventory getInventory(){return inventory;}
    }
    NamespacedKey key(String id){return new NamespacedKey(this,id);}
    Component text(String s){return net.kyori.adventure.text.serializer.legacy.LegacyComponentSerializer.legacySection().deserialize(s);}
    public void onEnable(){
        combat=new AstralExpansionCombat(this);
        saveDefaultConfig();publico=getConfig().getBoolean("publico",false);
        Bukkit.getPluginManager().registerEvents(this,this);
        var e2=(AstralColecciones)Bukkit.getPluginManager().getPlugin("AstralColecciones");
        for(String id:getConfig().getConfigurationSection("fish").getKeys(false))e2.registerFishing("trofeo_"+id,getConfig().getString("fish."+id+".name"),false);
        for(String id:getConfig().getConfigurationSection("creatures").getKeys(false))e2.registerFishing(id,getConfig().getString("creatures."+id+".name"),true);
        var e6=Bukkit.getPluginManager().getPlugin("AstralCocina");
        if(e6!=null)for(String id:getConfig().getStringList("ingredients"))try{e6.getClass().getMethod("registerIngredient",String.class,ItemStack.class).invoke(e6,"e5_"+id,item(id));}catch(ReflectiveOperationException ex){getLogger().warning("Ingrediente E6: "+id+": "+ex);}
        Bukkit.getOnlinePlayers().forEach(this::permission);
        // Bonus acuático E1: sólo jugadores habilitados, una vez cada cuatro segundos.
        Bukkit.getScheduler().runTaskTimer(this,()->Bukkit.getOnlinePlayers().forEach(this::aquatic),1,80);
    }
    public void onDisable(){if(combat!=null)combat.close();new ArrayList<>(casts.keySet()).forEach(this::clear);for(UUID id:creatures.keySet()){Entity e=Bukkit.getEntity(id);if(e!=null)e.remove();}creatures.clear();access.forEach((id,a)->{Player p=Bukkit.getPlayer(id);if(p!=null)p.removeAttachment(a);});access.clear();}
    public boolean enabled(Player p){return (publico||p.getName().equalsIgnoreCase("ByTrainx")||getConfig().getStringList("owners").contains(p.getUniqueId().toString()))&&!getConfig().getStringList("excluded").contains(p.getWorld().getName());}
    void permission(Player p){access.computeIfAbsent(p.getUniqueId(),id->p.addAttachment(this)).setPermission("astral.pesca.ver",enabled(p));for(UUID id:creatures.keySet()){Entity e=Bukkit.getEntity(id);if(e!=null){if(enabled(p))p.showEntity(this,e);else p.hideEntity(this,e);}}}
    int pieces(Player p){var s=(AstralSets)Bukkit.getPluginManager().getPlugin("AstralSets");return s.huntPieces(p,"agua");}
    void aquatic(Player p){if(enabled(p)&&pieces(p)>=2){p.addPotionEffect(new org.bukkit.potion.PotionEffect(org.bukkit.potion.PotionEffectType.WATER_BREATHING,100,0,true,false));p.addPotionEffect(new org.bukkit.potion.PotionEffect(org.bukkit.potion.PotionEffectType.DOLPHINS_GRACE,100,0,true,false));}}
    int score(Player p,String name){var o=Bukkit.getScoreboardManager().getMainScoreboard().getObjective(name);return o==null?0:o.getScore(p.getName()).getScore();}
    int tier(Player p){return Math.clamp(score(p,"astral.wt"),1,10);}
    String id(ItemStack i){return i==null||!i.hasItemMeta()?"":i.getItemMeta().getPersistentDataContainer().getOrDefault(key("id"),PersistentDataType.STRING,"");}
    static String fmt(long n){return String.format(Locale.GERMAN,"%,d",n);}
    long trophyPrice(String fid,int quality){
        int q=Math.clamp(quality,0,3);
        boolean rare=getConfig().getStringList("sell-prices.rare_fish").contains(fid)||Set.of("pez_linterna_abisal","pez_fantasma","pez_cometa","salmon_magma").contains(fid);
        List<Integer> tbl=getConfig().getIntegerList(rare?"sell-prices.trophy_rare":"sell-prices.trophy_normal");
        long[] def=rare?new long[]{50000,250000,1000000,5000000}:new long[]{25000,120000,500000,2500000};
        return q<tbl.size()?tbl.get(q):def[q];
    }
    long materialPrice(String id){
        long cfgVal=getConfig().getLong("sell-prices.materials."+id,-1);
        if(cfgVal>=0)return cfgVal;
        return switch(id){
            case "tinta_abisal"->15000;
            case "bateria_anguila","caparazon_cangrejo","escama_serpiente"->20000;
            case "aguijon_medusa","coral_ahogado","tentaculo_abisal"->25000;
            case "escama_salamandra"->35000;
            case "diente_tiburon"->250000;
            case "nucleo_magma_marino"->350000;
            case "perla_leviatan"->5000000;
            default->0;
        };
    }
    String defaultUseLine(String id){
        if(getConfig().contains("fish."+id))return "§eSirve para: §fColección + vender en /pesca o canjear por premios.";
        return switch(id){
            case "tinta_abisal"->"§eSirve para: §fCaña T3-T4, Carnada de Trofeos o vender en /pesca (15.000$).";
            case "bateria_anguila"->"§eSirve para: §fCaña de Batalla o vender en /pesca (20.000$).";
            case "caparazon_cangrejo"->"§eSirve para: §fCaña de Batalla o vender en /pesca (20.000$).";
            case "escama_serpiente"->"§eSirve para: §fArpón Abisal o vender en /pesca (20.000$).";
            case "aguijon_medusa"->"§eSirve para: §fCaña T7-T8 o vender en /pesca (25.000$).";
            case "coral_ahogado"->"§eSirve para: §fCaña T5-T6, Carnada de Criaturas o vender en /pesca (25.000$).";
            case "tentaculo_abisal"->"§eSirve para: §fCaña T7-T8, Carnada Rápida o vender en /pesca (25.000$).";
            case "diente_tiburon"->"§eSirve para: §fArpón Abisal, Caña T9-T10 o vender en /pesca (250.000$).";
            case "escama_salamandra"->"§eSirve para: §fCaña de Lava o vender en /pesca (35.000$).";
            case "nucleo_magma_marino"->"§eSirve para: §fCaña de Lava, Caña T9-T10 o vender en /pesca (350.000$).";
            case "perla_leviatan"->"§eSirve para: §fCaña T9-T10, canje legendario o vender en /pesca (5.000.000$).";
            case "carnada_rapida"->"§eSirve para: §fpescar más rápido (+50% velocidad al lanzar la caña).";
            case "carnada_criaturas"->"§eSirve para: §f+5% chance de criaturas marinas y accesorios Perla.";
            case "carnada_trofeos"->"§eSirve para: §fsube chance de peces trofeo al 35% para colección y venta.";
            default->"§eSirve para: §fPesca Astral (/pesca).";
        };
    }
    ItemStack item(String id){
        String path=(getConfig().contains("fish."+id)?"fish.":"items.")+id;
        ItemStack i=new ItemStack(Material.valueOf(getConfig().getString(path+".material","PAPER")));var m=i.getItemMeta();
        m.displayName(text("§b"+getConfig().getString(path+".name",id.replace('_',' '))));
        m.setItemModel(NamespacedKey.fromString(getConfig().getString(path+".model","astral:items_expansion/"+id)));
        m.getPersistentDataContainer().set(key("id"),PersistentDataType.STRING,id);
        List<String> rawLore=new ArrayList<>(getConfig().getStringList(path+".lore"));
        if(rawLore.stream().noneMatch(l->l.contains("Sirve para:")))rawLore.add(defaultUseLine(id));
        m.lore(rawLore.stream().map(this::text).toList());if(i.getType()==Material.FISHING_ROD)m.setUnbreakable(true);i.setItemMeta(m);return i;
    }
    boolean payMoney(Player p,double amount){
        if(amount<=0)return false;
        try{
            Class<?> api=Class.forName("net.milkbowl.vault.economy.Economy");
            var reg=Bukkit.getServicesManager().getRegistration(api);
            if(reg==null)return false;
            Object resp=api.getMethod("depositPlayer",OfflinePlayer.class,double.class).invoke(reg.getProvider(),p,amount);
            return (boolean)resp.getClass().getMethod("transactionSuccess").invoke(resp);
        }catch(ReflectiveOperationException ex){return false;}
    }
    long sellAll(Player p,boolean onlyTrophies){
        long total=0;int count=0;
        Map<Integer,Integer> toRemove=new LinkedHashMap<>();
        ItemStack[] inv=p.getInventory().getStorageContents();
        for(int s=0;s<inv.length;s++){
            ItemStack it=inv[s];if(it==null||!it.hasItemMeta())continue;
            String iid=id(it);if(iid.isEmpty())continue;
            long unit=0;
            if(getConfig().contains("fish."+iid)){
                int q=it.getItemMeta().getPersistentDataContainer().getOrDefault(key("quality"),PersistentDataType.INTEGER,0);
                unit=trophyPrice(iid,q);
            }else if(!onlyTrophies){
                unit=materialPrice(iid);
            }
            if(unit>0){total+=unit*it.getAmount();count+=it.getAmount();toRemove.put(s,it.getAmount());}
        }
        if(count==0){p.sendMessage(onlyTrophies?"§eNo tenés peces trofeo en tu inventario para vender.":"§eNo tenés ítems de Pesca vendibles en tu inventario.");return 0;}
        if(!payMoney(p,total)){p.sendMessage("§cLa economía (Vault) no está disponible ahora.");return 0;}
        for(int s:toRemove.keySet())p.getInventory().setItem(s,null);
        p.updateInventory();
        p.sendMessage("§a¡Vendiste §f"+count+" §aítem(s) de Pesca por §6"+fmt(total)+"$§a!");
        p.playSound(p.getLocation(),Sound.ENTITY_EXPERIENCE_ORB_PICKUP,.8f,1.2f);
        return total;
    }
    boolean exchangeTrophies(Player p,boolean highTier){
        if(!enabled(p))return false;
        ItemStack[] inv=p.getInventory().getStorageContents();
        if(!highTier){
            // 3 peces trofeo cualquiera -> 6 Carnada de Trofeos
            int need=3;Map<Integer,Integer> take=new LinkedHashMap<>();
            for(int s=0;s<inv.length&&need>0;s++){
                ItemStack it=inv[s];if(it==null||!getConfig().contains("fish."+id(it)))continue;
                int n=Math.min(need,it.getAmount());take.put(s,n);need-=n;
            }
            if(need>0){p.sendMessage("§cTe faltan "+need+" peces trofeo (necesitás 3 trofeos para canjear 6 Carnadas de Trofeo).");return false;}
            take.forEach((s,n)->p.getInventory().getItem(s).subtract(n));
            ItemStack prize=item("carnada_trofeos");prize.setAmount(6);give(p,prize);
            p.sendMessage("§a¡Canjeaste 3 trofeos por §e6 × Carnada de Trofeos§a!");return true;
        }
        // 1 trofeo Oro/Diamante -> 250.000$ + Accesorio Perla I (si aún no lo tiene) o 10 Carnadas de Criaturas
        for(int s=0;s<inv.length;s++){
            ItemStack it=inv[s];if(it==null||!it.hasItemMeta()||!getConfig().contains("fish."+id(it)))continue;
            int q=it.getItemMeta().getPersistentDataContainer().getOrDefault(key("quality"),PersistentDataType.INTEGER,0);
            if(q>=2){
                it.subtract(1);
                payMoney(p,250000);
                ItemStack bait=item("carnada_criaturas");bait.setAmount(10);give(p,bait);
                var e7=(AstralAccesorios)Bukkit.getPluginManager().getPlugin("AstralAccesorios");
                if(e7!=null)e7.reward(p,"pesca:canje:oro","perla_1");
                p.sendMessage("§a¡Canjeaste un trofeo de alta calidad por §6250.000$ §ay §b10 × Carnada de Criaturas§a!");
                return true;
            }
        }
        p.sendMessage("§cNecesitás al menos 1 pez trofeo calidad §6Oro §co §bDiamante §cpara este canje.");return false;
    }
    boolean rod(String id){return getConfig().isConfigurationSection("rods."+id);}
    boolean canRod(Player p,String id){return !rod(id)||tier(p)>=getConfig().getInt("rods."+id+".tier",1);}
    String zone(Player p,Location at){if(p.getWorld().getName().equals("oceano"))return "oceano";if(p.getWorld().getName().equals("world_nether")&&at.getBlock().getType()==Material.LAVA)return "lava";return p.getWorld().getName().equals("world")?"survival":"";}
    String consumeBait(Player p){for(int slot:new int[]{40,0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,16,17,18,19,20,21,22,23,24,25,26,27,28,29,30,31,32,33,34,35}){ItemStack i=p.getInventory().getItem(slot);String id=id(i);if(getConfig().getStringList("baits").contains(id)){i.subtract();return id;}}return "";}
    void clear(UUID id){Cast c=casts.remove(id);if(c!=null){if(c.task!=null)c.task.cancel();if(c.hook.isValid())c.hook.remove();}}
    void retire(UUID owner){for(var pair:new ArrayList<>(creatures.entrySet()))if(pair.getValue().equals(owner)){Entity mob=Bukkit.getEntity(pair.getKey());if(mob!=null)mob.remove();creatures.remove(pair.getKey());}}
    double chance(Player p,Cast c){return Math.min(.5,.02+getConfig().getDouble("rods."+c.rod+".chance")+(c.bait.equals("carnada_criaturas")?.05:0)+(pieces(p)>=4?.03:0)+AstralAccesorios.externalBonus("AstralAccesorios",p,"sea_creature")/100);}
    @EventHandler(priority=EventPriority.HIGHEST,ignoreCancelled=true) public void fish(PlayerFishEvent e){
        Player p=e.getPlayer();String id=id(e.getHand()==EquipmentSlot.OFF_HAND?p.getInventory().getItemInOffHand():p.getInventory().getItemInMainHand());
        if(e.getState()==PlayerFishEvent.State.FISHING){
            if(rod(id)&&(!enabled(p)||!canRod(p,id))){e.setCancelled(true);int req=getConfig().getInt("rods."+id+".tier",1);p.sendMessage(!enabled(p)?"§cPesca todavía está en prueba privada.":"§cNecesitás Tier "+req+" para usar "+recipeDisplayName(id)+" (sos Tier "+tier(p)+").");return;}
            if(!enabled(p))return;clear(p.getUniqueId());Cast c=new Cast();c.hook=e.getHook();c.rod=id;c.bait="";c.hand=e.getHand();casts.put(p.getUniqueId(),c);
            // Al tick siguiente E6, E7 y AstralMesa ya aplicaron sus propios bonus/PDC.
            Bukkit.getScheduler().runTask(this,()->{if(casts.get(p.getUniqueId())!=c||!c.hook.isValid())return;double speed=getConfig().getDouble("rods."+id+".speed");c.hook.setMinWaitTime(Math.max(1,(int)(c.hook.getMinWaitTime()/(1+speed/100))));c.hook.setMaxWaitTime(Math.max(c.hook.getMinWaitTime(),(int)(c.hook.getMaxWaitTime()/(1+speed/100))));});
            c.task=Bukkit.getScheduler().runTaskTimer(this,()->pulse(p,c),5,5);return;
        }
        Cast c=casts.get(p.getUniqueId());if(c==null||c.completing)return;
        if(e.getState()==PlayerFishEvent.State.CAUGHT_FISH&&enabled(p)&&e.getCaught() instanceof Item caught){c.zone=zone(p,c.hook.getLocation());if(!c.zone.isEmpty()){if(c.bait.isEmpty())c.bait=consumeBait(p);int before=p.getStatistic(Statistic.FISH_CAUGHT);long count=AstralColecciones.count(p,"capturas");catchItem(p,c,caught,false);Bukkit.getScheduler().runTask(this,()->{if(!p.isOnline()||e.isCancelled())return;if(p.getStatistic(Statistic.FISH_CAUGHT)==before)p.incrementStatistic(Statistic.FISH_CAUGHT);if(AstralColecciones.count(p,"capturas")==count)AstralColecciones.add(p,"capturas",1);});}clear(p.getUniqueId());}
        else if(e.getState()==PlayerFishEvent.State.REEL_IN||e.getState()==PlayerFishEvent.State.IN_GROUND&&c.ready&&c.hook.getLocation().getBlock().isLiquid()){if(c.ready&&enabled(p))completeManual(p,c);clear(p.getUniqueId());}
        else if(e.getState()==PlayerFishEvent.State.FAILED_ATTEMPT||e.getState()==PlayerFishEvent.State.IN_GROUND||e.getState()==PlayerFishEvent.State.CAUGHT_ENTITY)clear(p.getUniqueId());
    }
    void completeManual(Player p,Cast c){
        Item caught=p.getWorld().dropItem(p.getLocation(),new ItemStack(Material.COD));
        var user=AuraSkillsApi.get().getUser(p.getUniqueId());double before=user!=null&&user.isLoaded()?user.getSkillXp(Skills.FISHING):0;int level=user!=null&&user.isLoaded()?user.getSkillLevel(Skills.FISHING):0;
        PlayerFishEvent event=new PlayerFishEvent(p,caught,c.hook,c.hand,PlayerFishEvent.State.CAUGHT_FISH);
        c.completing=true;try{Bukkit.getPluginManager().callEvent(event);}finally{c.completing=false;}
        if(event.isCancelled()){caught.remove();return;}
        recordManual(p,user==null||!user.isLoaded()||user.getSkillLevel(Skills.FISHING)==level&&user.getSkillXp(Skills.FISHING)==before);catchItem(p,c,caught,false);
    }
    void recordManual(Player p,boolean grantXp){long count=AstralColecciones.count(p,"capturas");p.incrementStatistic(Statistic.FISH_CAUGHT);if(AstralColecciones.count(p,"capturas")==count)AstralColecciones.add(p,"capturas",1);if(grantXp){var u=AuraSkillsApi.get().getUser(p.getUniqueId());if(u!=null&&u.isLoaded())u.addSkillXp(Skills.FISHING,10);}}
    void pulse(Player p,Cast c){
        c.ticks+=5;if(!p.isOnline()||!enabled(p)||!c.hook.isValid()||c.ticks>2400||p.getWorld()!=c.hook.getWorld()||p.getLocation().distanceSquared(c.hook.getLocation())>1024){clear(p.getUniqueId());return;}
        c.zone=zone(p,c.hook.getLocation());boolean liquid=c.hook.getLocation().getBlock().isLiquid();
        if(c.zone.equals("lava")&&!c.rod.equals("cana_lava")){p.sendMessage("§cPara pescar acá necesitás la Caña de Lava.");clear(p.getUniqueId());return;}
        if(!liquid||c.zone.isEmpty())return;
        if(c.bait.isEmpty()){c.bait=consumeBait(p);if(c.bait.isEmpty())c.bait="ninguna";if(c.bait.equals("carnada_rapida")){c.hook.setMinWaitTime(Math.max(1,c.hook.getMinWaitTime()*2/3));c.hook.setMaxWaitTime(Math.max(c.hook.getMinWaitTime(),c.hook.getMaxWaitTime()*2/3));}}
        if(c.zone.equals("lava")||c.zone.equals("oceano")){
            // La picada vanilla no debe vencer antes del temporizador sumergido/lava.
            c.hook.setWaitTime(1200);
            c.hook.setFireTicks(0);c.hook.setInvulnerable(true);
            int wait=(int)(300/(1+getConfig().getDouble("rods."+c.rod+".speed")/100+(c.bait.equals("carnada_rapida")?.5:0)+AstralAccesorios.externalBonus("AstralAccesorios",p,"fishing")/100+AstralAccesorios.externalBonus("AstralCocina",p,"fishing")/100));
            if(!c.ready&&c.ticks>=wait){c.ready=true;p.sendActionBar(text("§b¡Picó! Recogé la caña."));p.playSound(p.getLocation(),Sound.ENTITY_FISHING_BOBBER_SPLASH,1,1);}
            if(c.ticks>wait+80)clear(p.getUniqueId());
        }
    }
    String dayFish(){List<String> ids=new ArrayList<>(getConfig().getConfigurationSection("fish").getKeys(false));return ids.get(Math.floorMod(LocalDate.now(ZoneId.of("America/Argentina/Buenos_Aires")).toEpochDay(),ids.size()));}
    String selectCreature(Cast c,double roll){if(c.zone.equals("oceano")&&roll<1d/3000)return "astral_leviatan_astral";List<String> ids=getConfig().getStringList("tables."+c.zone);return ids.isEmpty()?"":ids.get(random.nextInt(ids.size()));}
    void catchItem(Player p,Cast c,Item caught,boolean manual){
        if(manual)recordManual(p,true);
        double roll=random.nextDouble();String creature="";
        if(c.zone.equals("oceano")&&roll<1d/3000)creature="astral_leviatan_astral";
        else if(random.nextDouble()<chance(p,c))creature=selectCreature(c,1);
        if(!creature.isEmpty())spawn(p,c,creature);
        if(random.nextDouble()<(c.bait.equals("carnada_trofeos")?.35:.15)){
            List<String> ids=getConfig().getStringList("fish-tables."+c.zone);String fid=ids.get(random.nextInt(ids.size()));double q=random.nextDouble();int quality=q<.01?3:q<.10?2:q<.35?1:0;ItemStack trophy=item(fid);var meta=trophy.getItemMeta();meta.displayName(text("§b"+getConfig().getString("fish."+fid+".name")+" §7["+QUALITY[quality]+"]"));meta.getPersistentDataContainer().set(key("quality"),PersistentDataType.INTEGER,quality);long val=trophyPrice(fid,quality);meta.lore(List.of(text("§7Calidad: §f"+QUALITY[quality]+" §7· Valor: §6"+fmt(val)+"$"),text("§eSirve para: §fColección + vender en /pesca (§6"+fmt(val)+"$§f) o canjear por premios.")));trophy.setItemMeta(meta);caught.setItemStack(trophy);
            AstralColecciones.add(p,"trofeo_"+fid,1);var data=p.getPersistentDataContainer();String path="trofeo_"+fid+"_"+quality;data.set(key(path),PersistentDataType.INTEGER,data.getOrDefault(key(path),PersistentDataType.INTEGER,0)+1);
            if(fid.equals(dayFish())){ItemStack prize=item("carnada_trofeos");prize.setAmount(3);give(p,prize);p.sendMessage("§6¡Pez del día! Ganaste 3 carnadas de trofeo.");}
        }
    }
    boolean spawn(Player p,Cast c,String id){
        long active=creatures.values().stream().filter(p.getUniqueId()::equals).count();if(active>=3)return false;
        Location at=c.hook.getLocation().clone();if(!at.getBlock().isLiquid())return false;
        LivingEntity mob;
        try{var am=MythicBukkit.inst().getMobManager().spawnMob(id,at);if(!(am.getEntity().getBukkitEntity() instanceof LivingEntity e))return false;mob=e;}catch(RuntimeException ex){getLogger().warning("No se pudo invocar "+id+": "+ex);return false;}
        int tier=tier(p);double multiplier=getConfig().getDouble("creatures."+id+".health",1);
        var health=mob.getAttribute(Attribute.MAX_HEALTH);health.setBaseValue(getConfig().getDouble("health."+tier)*multiplier);
        NamespacedKey renac=NamespacedKey.fromString("astral:renac");health.removeModifier(renac);int rebirth=Math.clamp(score(p,"astral.renac"),0,100);
        if(rebirth>0)health.addModifier(new org.bukkit.attribute.AttributeModifier(renac,rebirth,org.bukkit.attribute.AttributeModifier.Operation.MULTIPLY_SCALAR_1));mob.setHealth(health.getValue());
        if(mob.getAttribute(Attribute.ATTACK_DAMAGE)!=null)mob.getAttribute(Attribute.ATTACK_DAMAGE).setBaseValue(getConfig().getDouble("damage."+tier)*getConfig().getDouble("creatures."+id+".damage",1));
        // Mythic Damage positivo pisa el atributo al atacar: mantenerlo en cero.
        mob.getPersistentDataContainer().set(key("creature"),PersistentDataType.STRING,id);mob.addScoreboardTag("astral.marino");mob.addScoreboardTag("astral.sinestados");mob.addScoreboardTag("clearlag_exclude");
        mob.addScoreboardTag("astral.seen");mob.setPersistent(false);mob.setRemoveWhenFarAway(false);
        // 09/12: cartel [T#] Nombre ❤ vida como el resto de los mobs (astral.seen lo salteaba).
        var con=Bukkit.getConsoleSender();Bukkit.dispatchCommand(con,"scoreboard players set #mt astral.tmp "+Math.clamp(tier,1,10));
        Bukkit.dispatchCommand(con,"execute as "+mob.getUniqueId()+" run scoreboard players operation @s astral.mt = #mt astral.tmp");
        Bukkit.dispatchCommand(con,"execute as "+mob.getUniqueId()+" run function astral:mob/nombre");
        if(mob instanceof Mob m)m.setTarget(p);creatures.put(mob.getUniqueId(),p.getUniqueId());
        // Mythic puede volver a poner ATTACK_DAMAGE en cero al tick siguiente.
        // El daño programado usa la misma tabla canónica capturada al pescar.
        double combatDamage=getConfig().getDouble("damage."+tier)*getConfig().getDouble("creatures."+id+".damage",1);
        combat.watch(mob,p,id.replaceFirst("^astral_",""),()->enabled(p)&&p.getUniqueId().equals(creatures.get(mob.getUniqueId())),()->combatDamage,true);
        for(Player viewer:Bukkit.getOnlinePlayers())if(!enabled(viewer))viewer.hideEntity(this,mob);
        Bukkit.getScheduler().runTaskLater(this,()->{creatures.remove(mob.getUniqueId());if(mob.isValid())mob.remove();},6000);
        if(id.equals("astral_leviatan_astral"))for(Player viewer:Bukkit.getOnlinePlayers())if(enabled(viewer))viewer.sendMessage("§d✦ "+p.getName()+" pescó al Leviatán Astral en el Océano.");return true;
    }
    @EventHandler(priority=EventPriority.HIGHEST,ignoreCancelled=true) public void damage(EntityDamageByEntityEvent e){
        Player p=e.getDamager() instanceof Player x?x:e.getDamager() instanceof Projectile pr&&pr.getShooter() instanceof Player x?x:null;
        if(creatures.containsKey(e.getEntity().getUniqueId())){if(p!=null&&(!enabled(p)||!p.getUniqueId().equals(creatures.get(e.getEntity().getUniqueId())))){e.setCancelled(true);return;}if(p!=null&&pieces(p)>=4)e.setDamage(e.getDamage()*1.2);}
        if(creatures.containsKey(e.getDamager().getUniqueId())&&e.getEntity() instanceof Player victim&&!victim.getUniqueId().equals(creatures.get(e.getDamager().getUniqueId())))e.setCancelled(true);
    }
    @EventHandler(priority=EventPriority.HIGHEST,ignoreCancelled=true) public void target(EntityTargetLivingEntityEvent e){UUID owner=creatures.get(e.getEntity().getUniqueId());if(owner!=null&&e.getTarget()!=null&&!owner.equals(e.getTarget().getUniqueId()))e.setCancelled(true);}
    @EventHandler(ignoreCancelled=true) public void split(SlimeSplitEvent e){if(creatures.containsKey(e.getEntity().getUniqueId()))e.setCancelled(true);}
    @EventHandler public void death(EntityDeathEvent e){UUID owner=creatures.remove(e.getEntity().getUniqueId());if(owner==null)return;e.getDrops().clear();e.setDroppedExp(0);Player p=e.getEntity().getKiller();if(p==null||!enabled(p)||!owner.equals(p.getUniqueId()))return;String id=e.getEntity().getPersistentDataContainer().get(key("creature"),PersistentDataType.STRING);give(p,item(getConfig().getString("creatures."+id+".drop")));var d=p.getPersistentDataContainer();int kills=d.getOrDefault(key("kills"),PersistentDataType.INTEGER,0)+1;d.set(key("kills"),PersistentDataType.INTEGER,kills);var e7=(AstralAccesorios)Bukkit.getPluginManager().getPlugin("AstralAccesorios");int stage=0;for(int need:new int[]{10,50,100}){stage++;if(kills>=need)e7.reward(p,"pesca:criaturas:"+stage,"perla_"+stage);}}
    void give(Player p,ItemStack i){p.getInventory().addItem(i).values().forEach(x->{Item d=p.getWorld().dropItem(p.getLocation(),x);d.setOwner(p.getUniqueId());});}
    @EventHandler(priority=EventPriority.HIGHEST,ignoreCancelled=true) public void smith(PlayerInteractEvent e){if(e.getAction().isRightClick()&&e.getClickedBlock()!=null&&e.getClickedBlock().getType()==Material.SMITHING_TABLE&&enabled(e.getPlayer())&&e.getPlayer().getInventory().getItemInMainHand().getType()==Material.FISHING_ROD){e.setUseItemInHand(Event.Result.DENY);e.setUseInteractedBlock(Event.Result.DENY);e.setCancelled(true);e.getPlayer().clearActiveItem();if(e.getHand()==EquipmentSlot.HAND)Bukkit.getScheduler().runTask(this,()->open(e.getPlayer(),"equipo"));}}
    boolean craft(Player p,String id){
        if(!enabled(p)||!getConfig().isConfigurationSection("recipes."+id))return false;
        if(!canRod(p,id)){int req=getConfig().getInt("rods."+id+".tier",1);p.sendMessage("§cNecesitás Tier "+req+" para fabricar "+recipeDisplayName(id)+" (sos Tier "+tier(p)+").");return false;}
        if(p.getInventory().firstEmpty()<0){p.sendMessage("§cDejá al menos 1 lugar libre en tu inventario para fabricar "+recipeDisplayName(id)+".");return false;}
        var recipe=getConfig().getConfigurationSection("recipes."+id);Map<Integer,Integer> used=new HashMap<>();List<String> missing=new ArrayList<>();
        for(String ingredient:recipe.getKeys(false)){int need=recipe.getInt(ingredient);for(int s=0;s<36&&need>0;s++){ItemStack it=p.getInventory().getItem(s);if(it==null)continue;boolean match=ingredient.startsWith("e5_")?id(it).equals(ingredient.substring(3)):id(it).isEmpty()&&it.getType().name().equals(ingredient);if(!match)continue;int n=Math.min(need,it.getAmount()-used.getOrDefault(s,0));if(n>0){used.merge(s,n,Integer::sum);need-=n;}}if(need>0)missing.add(need+" × "+matName(ingredient));}
        if(!missing.isEmpty()){p.sendMessage("§cTe faltan materiales para "+recipeDisplayName(id)+": §f"+String.join(", ",missing)+"§c.");return false;}
        used.forEach((s,n)->p.getInventory().getItem(s).subtract(n));give(p,externalItem(id));p.sendMessage("§a¡Fabricaste "+recipeDisplayName(id)+"!");return true;
    }
    ItemStack externalItem(String id){if(!id.equals("arpon_abisal")&&!id.equals("cana_batalla"))return item(id);var e7=Bukkit.getPluginManager().getPlugin("AstralAccesorios");try{return (ItemStack)e7.getClass().getMethod("item",String.class).invoke(e7,id);}catch(ReflectiveOperationException ex){throw new IllegalStateException("Falta arma E7 "+id,ex);}}
    private static final String R_TITLE="\uf700\uf710\uf718\uf702\uf711\uf719\uf712\uf71a\uf702\uf713\uf71b\uf714\uf71c\uf702\uf715\uf71d\uf701";
    ItemStack uiBtn(String model,String name,String... lore){ItemStack i=new ItemStack(Material.PAPER);var m=i.getItemMeta();m.displayName(text(name).decoration(net.kyori.adventure.text.format.TextDecoration.ITALIC,false));m.setItemModel(NamespacedKey.fromString(model));m.lore(Arrays.stream(lore).map(s->text(s).decoration(net.kyori.adventure.text.format.TextDecoration.ITALIC,false)).toList());i.setItemMeta(m);return i;}
    List<String> recipesByCat(String cat){
        List<String> out=new ArrayList<>();
        for(String id:getConfig().getConfigurationSection("recipes").getKeys(false)){
            boolean isCana=rod(id)||id.contains("cana");
            boolean isCarnada=id.contains("carnada");
            boolean isArpon=id.contains("arpon");
            if(cat.equals("cana")&&isCana&&!isArpon)out.add(id);
            else if(cat.equals("carnada")&&isCarnada)out.add(id);
            else if(cat.equals("arpon")&&(!isCana&&!isCarnada||isArpon))out.add(id);
        }
        return out;
    }
    void openCraft(Player p,String cat,String sel){
        if(!enabled(p))return;
        View v=new View();
        v.inventory=Bukkit.createInventory(v,54,Component.text(R_TITLE,net.kyori.adventure.text.format.NamedTextColor.WHITE).font(Key.key("astral","r_fabricar_pesca")));
        v.inventory.setItem(2,uiBtn("astral:ui_r/canas",(cat.equals("cana")?"§b§l✦ Cañas":"§7Cañas"),"§7Fabricar cañas por tier y caña de lava."));v.actions.put(2,"cat:cana");
        v.inventory.setItem(4,uiBtn("astral:ui_r/carnadas",(cat.equals("carnada")?"§b§l✦ Carnadas":"§7Carnadas"),"§7Fabricar carnadas rápidas, criaturas y trofeos."));v.actions.put(4,"cat:carnada");
        v.inventory.setItem(6,uiBtn("astral:ui_r/arpon",(cat.equals("arpon")?"§b§l✦ Arpón y Armas":"§7Arpón y Armas"),"§7Fabricar Arpón Abisal y armas marinas."));v.actions.put(6,"cat:arpon");
        List<String> list=recipesByCat(cat);
        if(sel==null||!list.contains(sel))sel=list.isEmpty()?null:list.get(0);
        for(int i=0;i<list.size()&&i<7;i++){
            String rid=list.get(i);ItemStack icon=externalItem(rid);var m=icon.getItemMeta();
            List<Component> lore=new ArrayList<>(m.lore()==null?List.of():m.lore());
            lore.add(text(rid.equals(sel)?"§a✦ Seleccionada · mirá los materiales abajo":"§e» Clic para ver receta"));
            m.lore(lore);icon.setItemMeta(m);v.inventory.setItem(10+i,icon);v.actions.put(10+i,"sel:"+cat+":"+rid);
        }
        if(sel!=null&&getConfig().isConfigurationSection("recipes."+sel)){
            int idx=0;boolean ok=canRod(p,sel);
            for(String mat:getConfig().getConfigurationSection("recipes."+sel).getKeys(false)){
                int need=getConfig().getInt("recipes."+sel+"."+mat),have=countIngredient(p,mat);
                if(have<need)ok=false;
                ItemStack ing;
                if(mat.startsWith("e5_"))ing=item(mat.substring(3));
                else{Material mm=Material.matchMaterial(mat);ing=new ItemStack(mm==null?Material.PAPER:mm);}
                ing.setAmount(Math.max(1,Math.min(64,need)));
                var im=ing.getItemMeta();im.displayName(text((have>=need?"§a✓ ":"§c✗ ")+matName(mat)+" §7("+have+"/"+need+")").decoration(net.kyori.adventure.text.format.TextDecoration.ITALIC,false));
                ing.setItemMeta(im);if(idx<4)v.inventory.setItem(19+idx++,ing);
            }
            ItemStack res=externalItem(sel);var rm=res.getItemMeta();List<Component> rl=new ArrayList<>(rm.lore()==null?List.of():rm.lore());
            if(rod(sel)){int req=getConfig().getInt("rods."+sel+".tier",1);rl.add(text(tier(p)>=req?"§aRequiere Tier "+req+" ✓":"§cRequiere Tier "+req+" (sos Tier "+tier(p)+")"));}
            rm.lore(rl);res.setItemMeta(rm);v.inventory.setItem(24,res);
            v.inventory.setItem(40,uiBtn(ok?"astral:ui_r/fabricar":"astral:ui_r/candado",ok?"§a§lFabricar "+recipeDisplayName(sel):"§c§lFaltan requisitos",ok?"§e» Clic para fabricar ahora":"§7Revisá materiales o tier arriba."));
            v.actions.put(40,"craft:"+cat+":"+sel);
        }
        v.inventory.setItem(45,uiBtn("astral:ui_r/volver","§e§lVolver","§7Volver al menú de Pesca"));v.actions.put(45,"inicio");
        v.inventory.setItem(53,uiBtn("astral:ui_r/cerrar","§c§lCerrar"));v.actions.put(53,"cerrar");
        p.openInventory(v.inventory);
    }
    void open(Player p,String tab){
        if(!enabled(p))return;
        if(tab.equals("equipo")){openCraft(p,"cana",null);return;}
        View v=new View();
        v.inventory=Bukkit.createInventory(v,54,Component.text(R_TITLE,net.kyori.adventure.text.format.NamedTextColor.WHITE).font(Key.key("astral","r_pesca")));
        ItemStack day=item(dayFish());var dm=day.getItemMeta();dm.lore(List.of(text("§6Pez del día"),text("§7Pescalo hoy para ganar 3 carnadas de trofeo.")));day.setItemMeta(dm);v.inventory.setItem(4,day);
        if(tab.equals("inicio")){
            // Ref 05-pesca: Fila 1 Cañas(10), Carnadas(12), Arpón(14), Fabricar(16) · Fila 3 Peces(29), Criaturas(31), Trofeos(33)
            v.inventory.setItem(10,uiBtn("astral:ui_r/canas","§b§lCañas","§7Cañas Astrales por tier y caña de lava.","§e» Clic para fabricar"));v.actions.put(10,"cat:cana");
            v.inventory.setItem(12,uiBtn("astral:ui_r/carnadas","§e§lCarnadas","§7Carnada rápida, de criaturas y de trofeos.","§e» Clic para fabricar"));v.actions.put(12,"cat:carnada");
            v.inventory.setItem(14,uiBtn("astral:ui_r/arpon","§3§lArpón y Armas","§7Arpón Abisal y Caña de Batalla.","§e» Clic para fabricar"));v.actions.put(14,"cat:arpon");
            v.inventory.setItem(16,uiBtn("astral:ui_r/fabricar","§a§lFabricar","§7Mesa de fabricación de Pesca.","§e» Clic para abrir"));v.actions.put(16,"equipo");
            v.inventory.setItem(29,uiBtn("astral:ui_r/peces","§b§lPeces","§7Los 12 peces del Océano y ríos.","§e» Clic para ver"));v.actions.put(29,"peces");
            v.inventory.setItem(31,uiBtn("astral:ui_r/criaturas","§d§lCriaturas Marinas","§711 criaturas marinas (incluido el Leviatán).","§e» Clic para ver"));v.actions.put(31,"criaturas");
            v.inventory.setItem(33,uiBtn("astral:ui_r/trofeos","§6§lTrofeos","§7Tus récords Bronce, Plata, Oro y Diamante.","§e» Clic para ver"));v.actions.put(33,"peces");
            v.inventory.setItem(49,uiBtn("astral:ui_r/banco","§6§lMercader de Pesca (Vender / Canjear)","§7Vendé tus peces trofeo (hasta 5M$ en Diamante)","§7y materiales marinos, o canjealos por premios.","§e» Clic para abrir"));v.actions.put(49,"mercado");
            v.inventory.setItem(45,uiBtn("astral:ui_r/volver","§e§lVolver","§7Volver al Menú Astral"));v.actions.put(45,"salir");
            v.inventory.setItem(53,uiBtn("astral:ui_r/cerrar","§c§lCerrar"));v.actions.put(53,"cerrar");
            p.openInventory(v.inventory);return;
        }
        if(tab.equals("mercado")){
            v.inventory.setItem(11,uiBtn("astral:ui_r/banco","§6§lVender todos los Trofeos","§7Bronce: §e25k–50k$ §7· Plata: §e120k–250k$","§7Oro: §e500k–1M$ §7· Diamante: §b2,5M–5M$","§a» Clic para vender tus trofeos del inventario"));v.actions.put(11,"vender_trofeos");
            v.inventory.setItem(13,uiBtn("astral:ui_r/cobrar","§e§lVender Trofeos + Materiales","§7Vende todos los peces trofeo y materiales","§7de criaturas marinas de tu inventario.","§7(Perla del Leviatán vale §d5.000.000$§7)","§a» Clic para vender todo"));v.actions.put(13,"vender_todo");
            v.inventory.setItem(15,uiBtn("astral:ui_r/carnadas","§b§lCanje: 3 Trofeos -> 6 Carnadas","§7Entregá 3 peces trofeo de cualquier calidad","§7y recibí §e6 × Carnada de Trofeos§7.","§e» Clic para canjear"));v.actions.put(15,"canje_basico");
            v.inventory.setItem(31,uiBtn("astral:ui_r/trofeos","§d§lCanje Alto: 1 Trofeo Oro/Diamante","§7Entregá 1 trofeo Oro o Diamante y recibí:","§6+250.000$ §7+ §b10 Carnadas de Criaturas","§7+ §dAccesorio Perla I §7(primera vez).","§e» Clic para canjear"));v.actions.put(31,"canje_alto");
            v.inventory.setItem(45,uiBtn("astral:ui_r/volver","§e§lVolver","§7Volver al menú de Pesca"));v.actions.put(45,"inicio");
            v.inventory.setItem(53,uiBtn("astral:ui_r/cerrar","§c§lCerrar"));v.actions.put(53,"cerrar");
            p.openInventory(v.inventory);return;
        }
        int n=9;
        Collection<String> ids=tab.equals("peces")?getConfig().getConfigurationSection("fish").getKeys(false):getConfig().getConfigurationSection("creatures").getKeys(false);
        for(String id:ids){if(n>35)break;ItemStack icon=tab.equals("criaturas")?item(getConfig().getString("creatures."+id+".drop")):externalItem(id);var m=icon.getItemMeta();List<Component> lore=new ArrayList<>();
            if(tab.equals("peces"))for(int q=0;q<4;q++)lore.add(text("§7"+QUALITY[q]+": "+p.getPersistentDataContainer().getOrDefault(key("trofeo_"+id+"_"+q),PersistentDataType.INTEGER,0)));
            else{m.displayName(text("§b"+getConfig().getString("creatures."+id+".name")));lore.add(text("§7Rareza: "+getConfig().getString("creatures."+id+".rarity")));lore.add(text("§7Drop: "+matName("e5_"+getConfig().getString("creatures."+id+".drop"))));}
            m.lore(lore);icon.setItemMeta(m);v.inventory.setItem(n++,icon);
        }
        v.inventory.setItem(37,uiBtn("astral:ui_r/peces","§b§lPeces y Trofeos","§7Ver tus 12 peces trofeo y calidades"));v.actions.put(37,"peces");
        v.inventory.setItem(39,uiBtn("astral:ui_r/criaturas","§d§lCriaturas Marinas","§7Ver criaturas marinas y sus drops"));v.actions.put(39,"criaturas");
        v.inventory.setItem(41,uiBtn("astral:ui_r/fabricar","§e§lFabricar Equipo","§7Fabricá cañas, carnadas y armas con un clic"));v.actions.put(41,"equipo");
        v.inventory.setItem(43,uiBtn("astral:ui_r/banco","§6§lVender / Canjear","§7Vendé trofeos por plata o canjeá premios"));v.actions.put(43,"mercado");
        v.inventory.setItem(45,uiBtn("astral:ui_r/volver","§e§lVolver","§7Volver al menú de Pesca"));v.actions.put(45,"inicio");
        v.inventory.setItem(53,uiBtn("astral:ui_r/cerrar","§c§lCerrar"));v.actions.put(53,"cerrar");
        p.openInventory(v.inventory);
    }
    @EventHandler(priority=EventPriority.HIGHEST) public void click(InventoryClickEvent e){if(!(e.getView().getTopInventory().getHolder() instanceof View v))return;e.setCancelled(true);if(!(e.getWhoClicked() instanceof Player p)||!enabled(p))return;String a=v.actions.get(e.getRawSlot());if(a==null)return;if(a.equals("cerrar")){p.closeInventory();return;}if(a.equals("vender_trofeos")){sellAll(p,true);open(p,"mercado");return;}if(a.equals("vender_todo")){sellAll(p,false);open(p,"mercado");return;}if(a.equals("canje_basico")){exchangeTrophies(p,false);open(p,"mercado");return;}if(a.equals("canje_alto")){exchangeTrophies(p,true);open(p,"mercado");return;}if(a.startsWith("craft:")){String[] parts=a.split(":");if(parts.length==3){craft(p,parts[2]);openCraft(p,parts[1],parts[2]);}else{craft(p,a.substring(6));openCraft(p,"cana",null);}}else if(a.startsWith("cat:")){openCraft(p,a.substring(4),null);}else if(a.startsWith("sel:")){String[] parts=a.split(":");if(parts.length==3)openCraft(p,parts[1],parts[2]);}else if(a.equals("salir")){p.closeInventory();p.performCommand("menu");}else open(p,a);}
    @EventHandler public void drag(InventoryDragEvent e){if(e.getView().getTopInventory().getHolder() instanceof View)e.setCancelled(true);}
    public boolean onCommand(CommandSender s,Command c,String label,String[] a){if(a.length>0&&a[0].equalsIgnoreCase("publico")){if(!s.hasPermission("astral.pesca.admin"))return true;if(a.length!=2||!Set.of("si","no").contains(a[1])){s.sendMessage("/pesca publico si|no");return true;}publico=a[1].equals("si");getConfig().set("publico",publico);saveConfig();Bukkit.getOnlinePlayers().forEach(this::permission);for(UUID owner:new HashSet<>(creatures.values())){Player player=Bukkit.getPlayer(owner);if(player==null||!enabled(player))retire(owner);}for(UUID id:new ArrayList<>(casts.keySet())){Player p=Bukkit.getPlayer(id);if(p==null||!enabled(p))clear(id);}s.sendMessage("Pesca pública: "+publico);return true;}
        if(s instanceof Player p&&enabled(p)){
            if(a.length>=1&&a[0].equalsIgnoreCase("fabricar")){
                if(a.length==2&&getConfig().isConfigurationSection("recipes."+a[1]))craft(p,a[1]);
                else open(p,"equipo");
            }else if(a.length==1&&a[0].equalsIgnoreCase("vender"))sellAll(p,true);
            else if(a.length==1&&(a[0].equalsIgnoreCase("mercado")||a[0].equalsIgnoreCase("canjear")))open(p,"mercado");
            else if(a.length==1&&(a[0].equalsIgnoreCase("equipo")||a[0].equalsIgnoreCase("criaturas")||a[0].equalsIgnoreCase("peces")))open(p,a[0].toLowerCase(Locale.ROOT));
            else open(p,"inicio");
        }else s.sendMessage("Pesca todavía está en prueba privada.");return true;}
    @EventHandler public void join(PlayerJoinEvent e){permission(e.getPlayer());}
    @EventHandler public void world(PlayerChangedWorldEvent e){clear(e.getPlayer().getUniqueId());retire(e.getPlayer().getUniqueId());permission(e.getPlayer());}
    @EventHandler public void die(PlayerDeathEvent e){clear(e.getEntity().getUniqueId());retire(e.getEntity().getUniqueId());}
    @EventHandler public void quit(PlayerQuitEvent e){UUID id=e.getPlayer().getUniqueId();clear(id);retire(id);access.remove(id);}
}
