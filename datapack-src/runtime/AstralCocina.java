package astral;

import java.util.*;
import org.bukkit.*;
import org.bukkit.attribute.*;
import org.bukkit.block.*;
import org.bukkit.command.*;
import org.bukkit.entity.*;
import org.bukkit.event.*;
import org.bukkit.event.block.*;
import org.bukkit.event.entity.*;
import org.bukkit.event.inventory.*;
import org.bukkit.event.player.*;
import org.bukkit.inventory.*;
import org.bukkit.persistence.PersistentDataType;
import org.bukkit.permissions.PermissionAttachment;
import org.bukkit.plugin.java.JavaPlugin;
import net.kyori.adventure.text.Component;
import net.kyori.adventure.key.Key;
import dev.aurelium.auraskills.api.AuraSkillsApi;
import dev.aurelium.auraskills.api.trait.*;
import dev.aurelium.auraskills.api.util.AuraSkillsModifier;
import dev.aurelium.auraskills.api.event.skill.XpGainEvent;
import ch.njol.skript.Skript;
import ch.njol.skript.lang.*;
import ch.njol.skript.lang.util.SimpleExpression;
import ch.njol.util.Kleenean;

/** E6. Expiraciones reales en PDC; una comida y una poción por familia. */
public final class AstralCocina extends JavaPlugin implements Listener {
    static AstralCocina instance;
    boolean publico;
    final Map<String,Recipe> recipes=new LinkedHashMap<>();
    final Map<UUID,Map<String,Buff>> states=new HashMap<>();
    final Map<UUID,PermissionAttachment> access=new HashMap<>();
    final Map<UUID,String> signatures=new HashMap<>();
    final Set<NamespacedKey> book=new HashSet<>();
    final Map<NamespacedKey,Recipe> bookRecipes=new HashMap<>();
    final Set<UUID> vision=new HashSet<>();
    record Hud(String line,String small) {}
    final java.util.concurrent.ConcurrentMap<UUID,Hud> hud=new java.util.concurrent.ConcurrentHashMap<>();
    record Buff(String id,long until) {}
    record Recipe(String id,String name,String station,String family,int seconds,String collection,int level,Map<String,Integer> ingredients,Map<String,Double> bonuses) {}
    static final class View implements InventoryHolder {
        final Map<Integer,String> actions=new HashMap<>();
        final String station; final boolean guide;
        View(String s,boolean g){station=s;guide=g;}
        public Inventory getInventory(){return null;}
    }
    NamespacedKey key(String id){return new NamespacedKey(this,id);}
    Component text(String s){return net.kyori.adventure.text.serializer.legacy.LegacyComponentSerializer.legacySection().deserialize(s);}
    public void onEnable(){
        instance=this;saveDefaultConfig();publico=getConfig().getBoolean("publico",false);
        var section=getConfig().getConfigurationSection("recipes");
        for(String id:section.getKeys(false)){
            var c=section.getConfigurationSection(id);Map<String,Integer> ingredients=new LinkedHashMap<>();Map<String,Double> bonuses=new HashMap<>();
            for(String k:c.getConfigurationSection("ingredients").getKeys(false))ingredients.put(k,c.getInt("ingredients."+k));
            for(String k:c.getConfigurationSection("bonuses").getKeys(false))bonuses.put(k,c.getDouble("bonuses."+k));
            recipes.put(id,new Recipe(id,c.getString("name"),c.getString("station"),c.getString("family"),c.getInt("seconds"),c.getString("collection",""),c.getInt("level"),ingredients,bonuses));
        }
        Skript.registerExpression(Value.class,Number.class,ExpressionType.COMBINED,"astral cocina %string% of %player%");
        Bukkit.getPluginManager().registerEvents(this,this);
        stationRecipe("olla",Material.CAULDRON,Material.CAMPFIRE,Material.IRON_INGOT);
        stationRecipe("alquimia",Material.BREWING_STAND,Material.AMETHYST_SHARD,Material.COPPER_INGOT);
        for(Recipe r:recipes.values())registerBook(r);
        Bukkit.getOnlinePlayers().forEach(this::load);
        if(Bukkit.getPluginManager().isPluginEnabled("PlaceholderAPI"))new CocinaPlaceholders(this).register();
        Bukkit.getScheduler().runTaskTimer(this,this::pulse,40,40);
        // El gameplay existente repone daño Mythic en MONITOR. Aplicar E6 después.
        Bukkit.getScheduler().runTaskLater(this,()->Bukkit.getPluginManager().registerEvents(new Listener(){
            @EventHandler(priority=EventPriority.MONITOR,ignoreCancelled=true) public void finalDamage(EntityDamageEvent e){damage(e);}
        },this),60);
    }
    boolean allowed(Player p){return publico||p.getName().equalsIgnoreCase("ByTrainx")||p.getUniqueId().toString().equals("20e59728-e27a-35f1-9062-ab65fa0453b8");}
    boolean arena(Player p){return getConfig().getStringList("arenas").contains(p.getWorld().getName());}
    public boolean enabled(Player p){return allowed(p)&&!arena(p)&&states.containsKey(p.getUniqueId());}
    void load(Player p){
        Map<String,Buff> state=new HashMap<>();String raw=p.getPersistentDataContainer().getOrDefault(key("buffs"),PersistentDataType.STRING,"");
        for(String row:raw.split(";"))try{String[] v=row.split(":");Recipe r=recipes.get(v[0]);long until=Long.parseLong(v[1]);if(r!=null&&until>System.currentTimeMillis())state.put(r.family,new Buff(r.id,until));}catch(RuntimeException ignored){}
        states.put(p.getUniqueId(),state);refresh(p);visibility(p);
    }
    void save(Player p){StringJoiner data=new StringJoiner(";");for(Buff b:states.getOrDefault(p.getUniqueId(),Map.of()).values())data.add(b.id+":"+b.until);p.getPersistentDataContainer().set(key("buffs"),PersistentDataType.STRING,data.toString());}
    public double bonus(Player p,String kind){
        if(!enabled(p))return 0;double n=0;long now=System.currentTimeMillis();
        for(Buff b:states.get(p.getUniqueId()).values())if(b.until>now)n+=recipes.get(b.id).bonuses.getOrDefault(kind,0d);return n;
    }
    /** E5/E7 API: porcentaje, privado y arenas ya filtrados. No genera drops por su cuenta. */
    public static double magicLuck(Player p){return instance==null?0:instance.bonus(p,"luck");}
    public static double fishingSpeed(Player p){return instance==null?0:instance.bonus(p,"fishing");}
    public static double mobSilver(Player p){return instance==null?0:instance.bonus(p,"silver");}
    void attribute(Player p,Attribute a,String id,double n){
        var value=p.getAttribute(a);if(value==null)return;value.removeModifier(key(id));
        if(n!=0)value.addTransientModifier(new AttributeModifier(key(id),n/100,AttributeModifier.Operation.MULTIPLY_SCALAR_1));
    }
    void clear(Player p){
        attribute(p,Attribute.MAX_HEALTH,"health",0);attribute(p,Attribute.ATTACK_SPEED,"fury",0);
        var u=AuraSkillsApi.get().getUser(p.getUniqueId());if(u!=null&&u.isLoaded())for(String k:List.of("e6_mana","e6_mana_regen"))u.removeTraitModifier(k);
        restoreVision(p);
    }
    void clamp(Player p){if(!p.isDead()&&p.getHealth()>p.getAttribute(Attribute.MAX_HEALTH).getValue())p.setHealth(p.getAttribute(Attribute.MAX_HEALTH).getValue());}
    void restoreVision(Player p){if(!vision.remove(p.getUniqueId()))return;var effect=p.getPotionEffect(org.bukkit.potion.PotionEffectType.NIGHT_VISION);if(effect!=null)p.sendPotionEffectChange(p,effect);else p.sendPotionEffectChangeRemove(p,org.bukkit.potion.PotionEffectType.NIGHT_VISION);}
    void refresh(Player p){
        access.computeIfAbsent(p.getUniqueId(),id->p.addAttachment(this)).setPermission("astral.cocina.ver",allowed(p));
        if(allowed(p))p.discoverRecipes(book);else p.undiscoverRecipes(book);
        String summary=summary(p);hud.put(p.getUniqueId(),new Hud(summary.isEmpty()?"":"§8✦ §7"+summary,summary.isEmpty()?"":"§8✦ §7Efectos: "+states.get(p.getUniqueId()).size()+" §8/buffs"));
        String sig=enabled(p)?states.get(p.getUniqueId()).toString():"disabled";
        var u=AuraSkillsApi.get().getUser(p.getUniqueId());sig+="/"+(u!=null&&u.isLoaded());
        if(sig.equals(signatures.put(p.getUniqueId(),sig)))return;
        clear(p);if(!enabled(p)||p.isDead()){clamp(p);return;}
        attribute(p,Attribute.MAX_HEALTH,"health",bonus(p,"health"));attribute(p,Attribute.ATTACK_SPEED,"fury",bonus(p,"fury"));
        if(u!=null&&u.isLoaded())for(var e:Map.of("e6_mana",Traits.MAX_MANA,"e6_mana_regen",Traits.MANA_REGEN).entrySet()){
            double n=bonus(p,e.getKey().equals("e6_mana")?"mana":"mana_regen");if(n!=0){var m=new TraitModifier(e.getKey(),e.getValue(),n,AuraSkillsModifier.Operation.ADD_PERCENT);m.setNonPersistent();u.addTraitModifier(m);}
        }
        clamp(p);
    }
    void pulse(){
        long now=System.currentTimeMillis();for(UUID id:List.copyOf(states.keySet())){Player p=Bukkit.getPlayer(id);if(p==null)continue;
            if(states.get(id).values().removeIf(b->b.until<=now))save(p);refresh(p);if(!enabled(p)||p.isDead())continue;
            double regen=bonus(p,"regen");if(regen>0&&p.getHealth()<p.getAttribute(Attribute.MAX_HEALTH).getValue()){
                double amount=p.getAttribute(Attribute.MAX_HEALTH).getValue()*regen/100;
                var event=new EntityRegainHealthEvent(p,amount,EntityRegainHealthEvent.RegainReason.CUSTOM);Bukkit.getPluginManager().callEvent(event);
                if(!event.isCancelled())p.setHealth(Math.min(p.getAttribute(Attribute.MAX_HEALTH).getValue(),p.getHealth()+event.getAmount()));
            }
            if(bonus(p,"breathing")>0)p.setRemainingAir(p.getMaximumAir());
            if(bonus(p,"vision")>0){vision.add(id);p.sendPotionEffectChange(p,new org.bukkit.potion.PotionEffect(org.bukkit.potion.PotionEffectType.NIGHT_VISION,300,0,false,false));}else restoreVision(p);
        }
    }
    public ItemStack item(String id){
        boolean station=id.equals("olla")||id.equals("alquimia");Recipe r=recipes.get(id);if(!station&&r==null)throw new IllegalArgumentException(id);
        ItemStack i=new ItemStack(station?Material.BARREL:Material.PAPER);var m=i.getItemMeta();m.getPersistentDataContainer().set(key("item"),PersistentDataType.STRING,id);
        m.setItemModel(new NamespacedKey("astral","e6/"+id));m.displayName(text("§6"+(station?(id.equals("olla")?"Olla de Cocina":"Mesa de Alquimia"):r.name)));
        List<Component> lore=new ArrayList<>();
        if(station)lore.add(text("§7Colocá y usá clic derecho. Agachate para retirarla."));
        else {lore.add(text("§7Duración: "+r.seconds/60+" min · "+(r.family.equals("food")?"reemplaza la comida":"una por tipo")));for(var e:new TreeMap<>(r.bonuses).entrySet())lore.add(text("§b"+label(e.getKey())+(Set.of("breathing","vision").contains(e.getKey())?"":": +"+e.getValue()+"%")));lore.add(text("§aClic derecho para consumir. Se mantiene al morir."));}
        m.lore(lore);i.setItemMeta(m);return i;
    }
    String label(String k){return getConfig().getString("labels."+k,k);}
    String id(ItemStack i){return i==null||!i.hasItemMeta()?"":i.getItemMeta().getPersistentDataContainer().getOrDefault(key("item"),PersistentDataType.STRING,"");}
    public boolean consume(Player p,ItemStack i){
        Recipe r=recipes.get(id(i));if(r==null||!enabled(p)||p.isDead()||i.getAmount()<1)return false;
        states.get(p.getUniqueId()).put(r.family,new Buff(r.id,System.currentTimeMillis()+r.seconds*1000L));i.subtract();save(p);refresh(p);p.sendMessage("§aActivaste "+r.name+". Revisá /buffs.");return true;
    }
    ItemStack ingredient(String id){
        if(id.startsWith("e5_")){
            // Integración explícita: E5 registra su objeto canónico por API; nunca coincide por nombre/lore.
            ItemStack i=external.get(id);return i==null?null:i.clone();
        }
        Material m=Material.matchMaterial(id);return m==null?null:new ItemStack(m);
    }
    final Map<String,ItemStack> external=new HashMap<>();
    public void registerIngredient(String id,ItemStack canonical){if(!id.startsWith("e5_")||canonical==null)throw new IllegalArgumentException(id);external.put(id,canonical.asOne());}
    boolean unlocked(Player p,Recipe r){return r.collection.isEmpty()||AstralColecciones.level(p,r.collection)>=r.level;}
    /** Simula todos los cambios en una copia. Si no entra el resultado, no gasta nada. */
    public boolean craft(Player p,String id){
        Recipe r=recipes.get(id);if(r==null||!enabled(p)||!unlocked(p,r))return false;
        Inventory copy=Bukkit.createInventory(null,36);ItemStack[] current=p.getInventory().getStorageContents();
        for(int n=0;n<36;n++)if(current[n]!=null)copy.setItem(n,current[n].clone());
        for(var e:r.ingredients.entrySet()){
            ItemStack wanted=ingredient(e.getKey());if(wanted==null)return false;int remaining=e.getValue();
            for(int n=0;n<36&&remaining>0;n++){ItemStack stack=copy.getItem(n);if(stack!=null&&stack.isSimilar(wanted)){int used=Math.min(remaining,stack.getAmount());stack.subtract(used);remaining-=used;}}
            if(remaining>0)return false;
        }
        List<ItemStack> returns=new ArrayList<>();for(var e:r.ingredients.entrySet())if(e.getKey().equals("MILK_BUCKET")||e.getKey().equals("HONEY_BOTTLE"))returns.add(new ItemStack(e.getKey().equals("MILK_BUCKET")?Material.BUCKET:Material.GLASS_BOTTLE,e.getValue()));
        returns.add(item(id));for(ItemStack result:returns)if(!copy.addItem(result).isEmpty())return false;p.getInventory().setStorageContents(copy.getContents());return true;
    }
    private static final String R_TITLE="\uf700\uf710\uf718\uf702\uf711\uf719\uf712\uf71a\uf702\uf713\uf71b\uf714\uf71c\uf702\uf715\uf71d\uf701";
    private static final int[] OLLA_SLOTS={10,11,19,20,28,29, 15,16,24,25,33,34};
    private static final int[] ALQ_SLOTS={10,11,12,13,14,15,16, 19,20,24,25,28,29,33,34};
    void open(Player p,String station,boolean guide){
        if(!enabled(p)){p.sendMessage("§7Cocina y Alquimia sigue en prueba privada o estás en una arena.");return;}
        View view=new View(station,guide);
        String fk=station.equals("alquimia")?"r_alquimia":"r_cocina";
        Inventory inv=Bukkit.createInventory(view,54,Component.text(R_TITLE,net.kyori.adventure.text.format.NamedTextColor.WHITE).font(Key.key("astral",fk)));
        int[] grid=station.equals("alquimia")?ALQ_SLOTS:OLLA_SLOTS;
        int n=0;for(Recipe r:recipes.values())if(r.station.equals(station)){
            int slot=n<grid.length?grid[n]:10+n;n++;ItemStack i=item(r.id);var m=i.getItemMeta();List<Component> lore=new ArrayList<>(m.lore());
            for(var e:r.ingredients.entrySet())lore.add(text("§7"+e.getValue()+" × "+getConfig().getString("ingredients."+e.getKey(),e.getKey())));
            if(!r.collection.isEmpty()){int cur=AstralColecciones.level(p,r.collection);lore.add(text((unlocked(p,r)?"§a":"§c")+"Colección "+getConfig().getString("ingredients."+r.collection,r.collection)+" Nv "+r.level+(unlocked(p,r)?" ✓":" (tenés Nv "+cur+")")));}
            lore.add(text(guide?"§eRecetario: prepará esto en el mueble.":"§a» Clic para preparar una unidad."));m.lore(lore);i.setItemMeta(m);inv.setItem(slot,i);view.actions.put(slot,r.id);
        }
        inv.setItem(40,buttonModel(station.equals("olla")?"§6§lCocinar en Olla":"§d§lPreparar en Alquimia",
            List.of(guide?"§7Colocá la Olla/Mesa en el suelo y hacé clic derecho para preparar.":"§aHacé clic en cualquier receta arriba para prepararla."),
            station.equals("olla")?"astral:ui_r/cocinar":"astral:ui_r/preparar"));
        inv.setItem(42,buttonModel(station.equals("olla")?"§d§lVer Alquimia":"§6§lVer Cocina",
            List.of("§7Cambiar entre recetas de Cocina y Alquimia.","§e» Clic para cambiar"),
            station.equals("olla")?"astral:ui_r/formulas":"astral:ui_r/recetas"));
        inv.setItem(45,buttonModel("§e§lVolver",List.of("§7Volver al Menú Astral"),"astral:ui_r/volver"));
        inv.setItem(49,buttonModel("§b§lEfectos Activos",List.of(summary(p).isEmpty()?"§7Ningún efecto activo ahora.":"§a"+summary(p),"","§e» Clic para ver tiempos y detalles"),"astral:ui_r/efectos"));
        inv.setItem(53,buttonModel("§c§lCerrar",List.of(),"astral:ui_r/cerrar"));
        p.openInventory(inv);
    }
    void openBuffs(Player p){
        if(!enabled(p)){p.sendMessage("§7Cocina y Alquimia sigue en prueba privada o estás en una arena.");return;}
        View view=new View("buffs",true);
        Inventory inv=Bukkit.createInventory(view,54,Component.text(R_TITLE,net.kyori.adventure.text.format.NamedTextColor.WHITE).font(Key.key("astral","r_efectos_activos")));
        long now=System.currentTimeMillis();
        int[] slots={10,12,14,16,28,30,32,34};
        int idx=0;
        for(Buff b:states.getOrDefault(p.getUniqueId(),Map.of()).values()){
            if(b.until<=now||idx>=slots.length)continue;
            Recipe r=recipes.get(b.id);if(r==null)continue;
            long sec=(b.until-now+999)/1000;
            String mmss=String.format("%02d:%02d",sec/60,sec%60);
            ItemStack i=item(r.id);var m=i.getItemMeta();
            List<Component> lore=new ArrayList<>(m.lore()==null?List.of():m.lore());
            lore.add(text("§a⏱ Tiempo restante: §f"+mmss));
            lore.add(text("§7Origen: "+(r.station.equals("olla")?"Comida (Olla)":"Poción (Alquimia)")));
            m.lore(lore);i.setItemMeta(m);inv.setItem(slots[idx++],i);
        }
        if(idx==0){
            inv.setItem(22,buttonModel("§7Sin efectos activos",List.of("§7Consumí comidas de Cocina o pociones de Alquimia","§7para ver tus bonus y cronómetros acá."),"astral:ui_r/efectos"));
        }
        inv.setItem(45,buttonModel("§e§lVolver",List.of("§7Volver a Cocina"),"astral:ui_r/volver"));
        inv.setItem(53,buttonModel("§c§lCerrar",List.of(),"astral:ui_r/cerrar"));
        p.openInventory(inv);
    }
    ItemStack buttonModel(String title,List<String> lore,String model){ItemStack i=new ItemStack(Material.PAPER);var m=i.getItemMeta();m.displayName(text(title).decoration(net.kyori.adventure.text.format.TextDecoration.ITALIC,false));m.lore(lore.stream().map(s->text(s).decoration(net.kyori.adventure.text.format.TextDecoration.ITALIC,false)).toList());m.setItemModel(NamespacedKey.fromString(model));i.setItemMeta(m);return i;}
    ItemStack button(String title,String lore){return buttonModel(title,List.of(lore),"astral:ui_r/efectos");}
    public String summary(Player p){
        if(!enabled(p))return "";List<String> lines=new ArrayList<>();long now=System.currentTimeMillis();
        for(Buff b:states.get(p.getUniqueId()).values())if(b.until>now)lines.add(recipes.get(b.id).name+" "+(b.until-now+59999)/60000+"m");Collections.sort(lines);return String.join(" · ",lines);
    }
    public void damage(EntityDamageEvent e){
        Entity source=e.getDamageSource().getCausingEntity();
        if(source instanceof Player p&&!(e.getEntity() instanceof Player))e.setDamage(e.getDamage()*(1+bonus(p,"strength")/100));
        if(e.getEntity() instanceof Player p&&!(source instanceof Player)){
            double pct=bonus(p,"defense");if(pct>0){var o=Bukkit.getScoreboardManager().getMainScoreboard().getObjective("astraldef");double d=o==null?0:Math.max(0,o.getScore(p.getName()).getScore());e.setDamage(e.getDamage()*(100+d)/(100+d*(1+pct/100)));}
        }
    }
    @EventHandler(priority=EventPriority.HIGHEST,ignoreCancelled=true) public void xp(XpGainEvent e){e.setAmount(e.getAmount()*(1+bonus(e.getPlayer(),"xp")/100));}
    @EventHandler(priority=EventPriority.HIGHEST,ignoreCancelled=true) public void fish(PlayerFishEvent e){
        if(e.getState()!=PlayerFishEvent.State.FISHING)return;double speed=bonus(e.getPlayer(),"fishing");if(speed<=0)return;
        FishHook h=e.getHook();h.setMinWaitTime(Math.max(1,(int)(h.getMinWaitTime()/(1+speed/100))));h.setMaxWaitTime(Math.max(h.getMinWaitTime(),(int)(h.getMaxWaitTime()/(1+speed/100))));
    }
    @EventHandler(priority=EventPriority.HIGHEST,ignoreCancelled=true) public void drops(BlockDropItemEvent e){
        Player p=e.getPlayer();Material m=e.getBlockState().getType();
        if(p.getWorld().getName().equals("astral_minas")||p.getGameMode()!=GameMode.SURVIVAL||!(m.name().endsWith("_ORE")||m==Material.ANCIENT_DEBRIS||m==Material.AMETHYST_CLUSTER))return;
        double chance=bonus(p,"fortune");if(chance<=0)return;
        for(Item entity:List.copyOf(e.getItems()))if(java.util.concurrent.ThreadLocalRandom.current().nextDouble(100)<chance){
            ItemStack stack=entity.getItemStack();int total=stack.getAmount()*2,limit=stack.getMaxStackSize();stack.setAmount(Math.min(total,limit));entity.setItemStack(stack);total-=stack.getAmount();
            while(total>0){ItemStack extra=stack.clone();extra.setAmount(Math.min(limit,total));total-=extra.getAmount();e.getItems().add(entity.getWorld().dropItem(entity.getLocation(),extra));}
        }
    }
    @EventHandler(priority=EventPriority.HIGHEST,ignoreCancelled=true) public void suffocation(EntityDamageEvent e){if(e.getEntity() instanceof Player p&&e.getCause()==EntityDamageEvent.DamageCause.DROWNING&&bonus(p,"breathing")>0)e.setCancelled(true);}
    @EventHandler public void join(PlayerJoinEvent e){load(e.getPlayer());}
    @EventHandler public void quit(PlayerQuitEvent e){Player p=e.getPlayer();save(p);clear(p);clamp(p);states.remove(p.getUniqueId());signatures.remove(p.getUniqueId());hud.remove(p.getUniqueId());var a=access.remove(p.getUniqueId());if(a!=null)a.remove();}
    @EventHandler public void death(PlayerDeathEvent e){clear(e.getEntity());signatures.remove(e.getEntity().getUniqueId());}
    @EventHandler public void respawn(PlayerRespawnEvent e){Bukkit.getScheduler().runTask(this,()->{signatures.remove(e.getPlayer().getUniqueId());refresh(e.getPlayer());});}
    @EventHandler public void world(PlayerChangedWorldEvent e){refresh(e.getPlayer());visibility(e.getPlayer());if(arena(e.getPlayer())&&e.getPlayer().getOpenInventory().getTopInventory().getHolder() instanceof View)e.getPlayer().closeInventory();}
    String craftFailReason(Player p,String id){
        Recipe r=recipes.get(id);if(r==null)return "§cEsa receta no existe.";
        if(!unlocked(p,r)){
            String col=getConfig().getString("ingredients."+r.collection,r.collection);
            int cur=AstralColecciones.level(p,r.collection);
            long miss=AstralColecciones.missing(p,r.collection,r.level);
            return "§cNecesitás Colección "+col+" nivel "+r.level+" (tenés nivel "+cur+(miss>0?", te faltan "+String.format(Locale.GERMAN,"%,d",miss):"")+").";
        }
        List<String> missing=new ArrayList<>();
        for(var e:r.ingredients.entrySet()){
            ItemStack wanted=ingredient(e.getKey());if(wanted==null){missing.add(e.getValue()+" × "+getConfig().getString("ingredients."+e.getKey(),e.getKey()));continue;}
            int have=0;for(int n=0;n<36;n++){ItemStack stack=p.getInventory().getItem(n);if(stack!=null&&stack.isSimilar(wanted))have+=stack.getAmount();}
            if(have<e.getValue())missing.add((e.getValue()-have)+" × "+getConfig().getString("ingredients."+e.getKey(),e.getKey()));
        }
        if(!missing.isEmpty())return "§cTe faltan ingredientes para "+r.name+": §f"+String.join(", ",missing)+"§c.";
        return "§cNo tenés espacio libre en el inventario para recibir "+r.name+".";
    }
    @EventHandler public void click(InventoryClickEvent e){
        if(!(e.getView().getTopInventory().getHolder() instanceof View v))return;e.setCancelled(true);if(!(e.getWhoClicked() instanceof Player p)||!enabled(p)){e.getWhoClicked().closeInventory();return;}
        int slot=e.getRawSlot();
        if(slot==53){p.closeInventory();return;}
        if(v.station.equals("buffs")){if(slot==45)open(p,"olla",true);return;}
        if(slot==45){p.closeInventory();p.performCommand("menu");return;}
        if(slot==42){open(p,v.station.equals("olla")?"alquimia":"olla",v.guide);return;}
        if(slot==49){openBuffs(p);return;}
        String id=v.actions.get(slot);if(id!=null&&!v.guide)p.sendMessage(craft(p,id)?"§aPreparaste "+recipes.get(id).name+". Usá clic derecho para consumirlo.":craftFailReason(p,id));
    }
    @EventHandler public void drag(InventoryDragEvent e){if(e.getView().getTopInventory().getHolder() instanceof View)e.setCancelled(true);}
    void stationRecipe(String id,Material center,Material base,Material metal){
        var r=new ShapedRecipe(key(id),item(id));r.shape(" M ","MCM","WBW");r.setIngredient('M',new RecipeChoice.ExactChoice(new ItemStack(metal)));r.setIngredient('C',new RecipeChoice.ExactChoice(new ItemStack(center)));r.setIngredient('W',new RecipeChoice.ExactChoice(new ItemStack(Material.OAK_PLANKS)));r.setIngredient('B',new RecipeChoice.ExactChoice(new ItemStack(base)));r.setGroup("astral_e6_"+id);Bukkit.addRecipe(r);book.add(r.getKey());
    }
    void registerBook(Recipe recipe){
        if(recipe.ingredients.values().stream().mapToInt(Integer::intValue).sum()>9)throw new IllegalStateException("Más de nueve ingredientes: "+recipe.id);
        var r=new ShapelessRecipe(key("receta/"+recipe.id),item(recipe.id));r.setGroup("astral_e6_"+recipe.id);
        for(var e:recipe.ingredients.entrySet()){ItemStack canonical=ingredient(e.getKey());if(canonical==null)return;for(int n=0;n<e.getValue();n++)r.addIngredient(new RecipeChoice.ExactChoice(canonical));}
        if(!Bukkit.addRecipe(r))throw new IllegalStateException("Receta duplicada: "+recipe.id);book.add(r.getKey());bookRecipes.put(r.getKey(),recipe);
    }
    boolean nearStation(Player p,String station){
        for(Entity e:p.getWorld().getNearbyEntities(p.getLocation(),4,4,4,entity->entity instanceof ItemDisplay)){
            if(!station.equals(e.getPersistentDataContainer().get(key("furniture"),PersistentDataType.STRING)))continue;
            Block block=e.getLocation().subtract(.5,1,.5).getBlock();if(station.equals(station(block)))return true;
        }return false;
    }
    boolean canBook(Player p,NamespacedKey key){Recipe r=bookRecipes.get(key);return enabled(p)&&(r==null||unlocked(p,r)&&nearStation(p,r.station));}
    @EventHandler public void prepare(PrepareItemCraftEvent e){if(e.getRecipe() instanceof Keyed k&&book.contains(k.getKey())&&e.getView().getPlayer() instanceof Player p&&!canBook(p,k.getKey()))e.getInventory().setResult(null);}
    @EventHandler(priority=EventPriority.HIGHEST,ignoreCancelled=true) public void crafting(CraftItemEvent e){if(e.getRecipe() instanceof Keyed k&&book.contains(k.getKey())&&(!(e.getWhoClicked() instanceof Player p)||!canBook(p,k.getKey())))e.setCancelled(true);}
    String station(Block b){return b!=null&&b.getState() instanceof TileState t?t.getPersistentDataContainer().getOrDefault(key("station"),PersistentDataType.STRING,""):"";}
    @EventHandler(priority=EventPriority.HIGHEST,ignoreCancelled=true) public void canPlace(BlockPlaceEvent e){if(Set.of("olla","alquimia").contains(id(e.getItemInHand()))&&!enabled(e.getPlayer()))e.setCancelled(true);}
    @EventHandler(priority=EventPriority.MONITOR,ignoreCancelled=true) public void place(BlockPlaceEvent e){
        String id=id(e.getItemInHand());if(!Set.of("olla","alquimia").contains(id))return;
        if(!enabled(e.getPlayer()))return;TileState t=(TileState)e.getBlockPlaced().getState();t.getPersistentDataContainer().set(key("station"),PersistentDataType.STRING,id);t.update();
        ItemDisplay display=e.getBlock().getWorld().spawn(e.getBlock().getLocation().add(.5,1,.5),ItemDisplay.class,d->{d.setItemStack(item(id));d.getPersistentDataContainer().set(key("furniture"),PersistentDataType.STRING,id);d.setVisibleByDefault(false);});
        for(Player p:Bukkit.getOnlinePlayers())if(allowed(p))p.showEntity(this,display);
    }
    void visibility(Player p){for(Entity e:p.getWorld().getEntitiesByClass(ItemDisplay.class))if(e.getPersistentDataContainer().has(key("furniture"))) {if(allowed(p))p.showEntity(this,e);else p.hideEntity(this,e);}}
    @EventHandler public void chunk(org.bukkit.event.world.EntitiesLoadEvent e){for(Entity entity:e.getEntities())if(entity instanceof ItemDisplay d&&d.getPersistentDataContainer().has(key("furniture"))){d.setVisibleByDefault(false);for(Player p:Bukkit.getOnlinePlayers())if(allowed(p))p.showEntity(this,d);}}
    @EventHandler(priority=EventPriority.HIGHEST) public void interact(PlayerInteractEvent e){
        if(!e.getAction().isRightClick())return;Player p=e.getPlayer();Block b=e.getClickedBlock();String station=station(b);
        if(!station.isEmpty()){
            if(e.getHand()!=EquipmentSlot.HAND){e.setUseItemInHand(Event.Result.DENY);e.setUseInteractedBlock(Event.Result.DENY);e.setCancelled(true);return;}
            if(e.useInteractedBlock()==Event.Result.DENY)return;
            e.setUseItemInHand(Event.Result.DENY);e.setUseInteractedBlock(Event.Result.DENY);e.setCancelled(true);p.clearActiveItem();
            if(!p.isSneaking())Bukkit.getScheduler().runTask(this,()->open(p,station,false));return;
        }
        if(recipes.containsKey(id(p.getInventory().getItemInMainHand()))){
            if(e.getHand()!=EquipmentSlot.HAND){e.setUseItemInHand(Event.Result.DENY);e.setUseInteractedBlock(Event.Result.DENY);e.setCancelled(true);return;}
            if(e.useItemInHand()==Event.Result.DENY)return;
            e.setUseItemInHand(Event.Result.DENY);e.setUseInteractedBlock(Event.Result.DENY);e.setCancelled(true);p.clearActiveItem();
            consume(p,p.getInventory().getItemInMainHand());p.updateInventory();
        }
    }
    @EventHandler(priority=EventPriority.HIGHEST,ignoreCancelled=true) public void breaking(BlockBreakEvent e){
        String id=station(e.getBlock());if(id.isEmpty())return;if(!enabled(e.getPlayer())||!e.getPlayer().isSneaking()){e.setCancelled(true);return;}
        e.setDropItems(false);
    }
    @EventHandler(priority=EventPriority.MONITOR,ignoreCancelled=true) public void broken(BlockBreakEvent e){
        String id=station(e.getBlock());if(id.isEmpty())return;e.getBlock().getWorld().dropItemNaturally(e.getBlock().getLocation(),item(id));
        for(Entity d:e.getBlock().getWorld().getNearbyEntities(e.getBlock().getLocation().add(.5,1,.5),.2,.2,.2))if(d instanceof ItemDisplay&&d.getPersistentDataContainer().has(key("furniture")))d.remove();
    }
    @EventHandler public void explode(EntityExplodeEvent e){e.blockList().removeIf(b->!station(b).isEmpty());}
    @EventHandler public void explode(BlockExplodeEvent e){e.blockList().removeIf(b->!station(b).isEmpty());}
    @EventHandler public void piston(BlockPistonExtendEvent e){if(e.getBlocks().stream().anyMatch(b->!station(b).isEmpty()))e.setCancelled(true);}
    @EventHandler public void piston(BlockPistonRetractEvent e){if(e.getBlocks().stream().anyMatch(b->!station(b).isEmpty()))e.setCancelled(true);}
    @EventHandler public void hopper(InventoryMoveItemEvent e){if((e.getSource().getLocation()!=null&&!station(e.getSource().getLocation().getBlock()).isEmpty())||(e.getDestination().getLocation()!=null&&!station(e.getDestination().getLocation().getBlock()).isEmpty()))e.setCancelled(true);}
    @EventHandler public void container(InventoryOpenEvent e){var loc=e.getInventory().getLocation();if(loc!=null&&!station(loc.getBlock()).isEmpty())e.setCancelled(true);}
    public boolean onCommand(CommandSender sender,Command cmd,String label,String[] args){
        if(args.length>0&&args[0].equalsIgnoreCase("publico")){
            if(!sender.hasPermission("astral.cocina.admin"))return true;if(args.length!=2||!Set.of("si","no").contains(args[1])){sender.sendMessage("/cocina publico si|no");return true;}
            publico=args[1].equals("si");getConfig().set("publico",publico);saveConfig();for(Player p:Bukkit.getOnlinePlayers()){refresh(p);visibility(p);if(!enabled(p)&&p.getOpenInventory().getTopInventory().getHolder() instanceof View)p.closeInventory();}sender.sendMessage("Cocina: "+(publico?"público":"privado, solo ByTrainx"));return true;
        }
        if(args.length==3&&args[0].equals("dar")&&sender.hasPermission("astral.cocina.admin")){Player target=Bukkit.getPlayerExact(args[2]);if(target!=null&&allowed(target)&&(recipes.containsKey(args[1])||Set.of("olla","alquimia").contains(args[1])))target.getInventory().addItem(item(args[1])).values().forEach(i->target.getWorld().dropItem(target.getLocation(),i));return true;}
        if(!(sender instanceof Player p))return true;if(!enabled(p)){p.sendMessage("§7Cocina sigue en prueba privada o estás en una arena.");return true;}
        if(cmd.getName().equals("buffs")){openBuffs(p);return true;}
        open(p,cmd.getName().equals("alquimia")?"alquimia":"olla",true);return true;
    }
    public void onDisable(){for(Player p:Bukkit.getOnlinePlayers()){save(p);clear(p);clamp(p);}access.values().forEach(PermissionAttachment::remove);book.forEach(Bukkit::removeRecipe);}
    public static final class Value extends SimpleExpression<Number>{Expression<String> kind;Expression<Player> player;
        @SuppressWarnings("unchecked") public boolean init(Expression<?>[] e,int m,Kleenean k,SkriptParser.ParseResult r){kind=(Expression<String>)e[0];player=(Expression<Player>)e[1];return true;}
        protected Number[] get(Event e){Player p=player.getSingle(e);String k=kind.getSingle(e);return new Number[]{p==null||k==null?0:instance.bonus(p,k)};}
        public boolean isSingle(){return true;}public Class<? extends Number> getReturnType(){return Number.class;}public String toString(Event e,boolean d){return "bonus de Cocina";}
    }
}
