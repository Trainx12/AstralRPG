package astral;

import java.util.*;
import java.lang.reflect.Array;
import org.bukkit.*;
import org.bukkit.block.*;
import org.bukkit.block.data.type.NoteBlock;
import org.bukkit.entity.*;
import org.bukkit.event.*;
import org.bukkit.event.block.*;
import org.bukkit.event.entity.*;
import org.bukkit.event.player.*;
import org.bukkit.event.world.ChunkLoadEvent;
import org.bukkit.event.inventory.*;
import org.bukkit.inventory.*;
import org.bukkit.persistence.PersistentDataType;
import org.bukkit.plugin.java.JavaPlugin;
import org.joml.Vector3f;
import org.joml.Quaternionf;
import io.lumine.mythic.bukkit.MythicBukkit;
import kr.toxicity.model.api.BetterModel;
import org.bukkit.util.Transformation;
import io.papermc.paper.event.player.PrePlayerAttackEntityEvent;

/** Runtime propio de la tanda 4b. Datos persistentes en entidades/chunks. */
public final class AstralDecor extends JavaPlugin implements Listener {
    private AstralMounts mounts;
    private AstralMerchant merchant;
    private AstralGacha gacha;
    private final Map<String,Integer> consumableXP = new HashMap<>();
    private int luckSeconds;
    private String luckFactor, luckDetail;
    private static final net.kyori.adventure.text.minimessage.MiniMessage MM = net.kyori.adventure.text.minimessage.MiniMessage.miniMessage();
    private int asuraHits=4;
    private double asuraExtra=.5,asuraHeal=.05,carnivoraHeal=.03;
    private record Combo(int count,int tick,UUID target) {}
    private final Map<UUID,Combo> asuraCombo=new HashMap<>();
    private String equipmentId(ItemStack it) {
        if(it==null || !it.hasItemMeta())return "";
        var match=java.util.regex.Pattern.compile("[{,]\\s*id:\\s*\"([a-z0-9_]+)\"").matcher(it.getItemMeta().getAsComponentString());
        return match.find()?match.group(1):"";
    }
    @EventHandler(priority=EventPriority.HIGH,ignoreCancelled=true)
    public void asuraHit(EntityDamageByEntityEvent e) {
        if(!(e.getDamager() instanceof Player p) || !(e.getEntity() instanceof LivingEntity) ||
           e.getCause()!=EntityDamageEvent.DamageCause.ENTITY_ATTACK)return;
        if(!equipmentId(p.getInventory().getItemInMainHand()).equals("asura_espada")) {asuraCombo.remove(p.getUniqueId());return;}
        int tick=Bukkit.getCurrentTick();Combo old=asuraCombo.get(p.getUniqueId());
        int count=old!=null && tick-old.tick()<=100 && old.target().equals(e.getEntity().getUniqueId())?old.count()+1:1;
        if(count==asuraHits) {e.setDamage(e.getDamage()*(1+asuraExtra));}
    }
    @EventHandler(priority=EventPriority.MONITOR,ignoreCancelled=true)
    public void asuraHeal(EntityDamageByEntityEvent e) {
        if(!(e.getDamager() instanceof Player p) || e.getCause()!=EntityDamageEvent.DamageCause.ENTITY_ATTACK || e.getFinalDamage()<=0)return;
        if(!equipmentId(p.getInventory().getItemInMainHand()).equals("asura_espada"))return;
        int tick=Bukkit.getCurrentTick();Combo old=asuraCombo.get(p.getUniqueId());
        int count=old!=null && tick-old.tick()<=100 && old.target().equals(e.getEntity().getUniqueId())?old.count()+1:1;
        asuraCombo.put(p.getUniqueId(),new Combo(count%asuraHits,tick,e.getEntity().getUniqueId()));
        if(count==asuraHits)healFraction(p,asuraHeal);
    }
    // AuraSkills valida la mano principal; los nudillos aportan desde la secundaria.
    private final Map<UUID,Integer> glovesWarning = new HashMap<>();
    private boolean glovesLevel(Player p, ItemStack gloves) {
        int required=16;
        var req=gloves.getItemMeta().getPersistentDataContainer().get(
            NamespacedKey.fromString("auraskills:item_requirements"),PersistentDataType.TAG_CONTAINER);
        if(req!=null) required=Math.max(required,req.getOrDefault(
            NamespacedKey.fromString("auraskills:fighting"),PersistentDataType.INTEGER,16));
        try {
            var plugin=Bukkit.getPluginManager().getPlugin("AuraSkills");
            if(plugin==null || !plugin.isEnabled())return false;
            var loader=plugin.getClass().getClassLoader();
            var api=Class.forName("dev.aurelium.auraskills.api.AuraSkillsApi",true,loader);
            var skills=Class.forName("dev.aurelium.auraskills.api.skill.Skills",true,loader);
            var skill=Class.forName("dev.aurelium.auraskills.api.skill.Skill",true,loader);
            var userType=Class.forName("dev.aurelium.auraskills.api.user.SkillsUser",true,loader);
            Object user=api.getMethod("getUser",UUID.class).invoke(api.getMethod("get").invoke(null),p.getUniqueId());
            return (int)userType.getMethod("getSkillLevel",skill).invoke(user,skills.getField("FIGHTING").get(null))>=required;
        } catch(ReflectiveOperationException | RuntimeException ex) {return false;}
    }
    @EventHandler(priority=EventPriority.LOWEST,ignoreCancelled=true)
    public void glovesRequirement(EntityDamageByEntityEvent e) {
        if(!(e.getDamageSource().getCausingEntity() instanceof Player p))return;
        ItemStack gloves=p.getInventory().getItemInOffHand();
        if(!equipmentId(gloves).equals("guantes_meteoro") || glovesLevel(p,gloves))return;
        e.setCancelled(true);
        int tick=Bukkit.getCurrentTick();
        if(tick-glovesWarning.getOrDefault(p.getUniqueId(),tick-40)>=40) {
            glovesWarning.put(p.getUniqueId(),tick);
            p.sendMessage("Los Nudillos de Rubi requieren Combate 16. Quitalos de la mano secundaria para atacar.");
        }
    }
    @EventHandler public void glovesQuit(PlayerQuitEvent e) {glovesWarning.remove(e.getPlayer().getUniqueId());}
    private void healFraction(Player p,double pct) {
        double max=p.getAttribute(org.bukkit.attribute.Attribute.MAX_HEALTH).getValue();
        p.heal(max*pct,org.bukkit.event.entity.EntityRegainHealthEvent.RegainReason.CUSTOM);
    }
    @EventHandler public void carnivoraKill(EntityDeathEvent e) {
        Player p=e.getEntity().getKiller();if(p==null || e.getEntity() instanceof Player)return;
        for(var it:p.getInventory().getArmorContents())if(!equipmentId(it).matches("carnivora_(helmet|chestplate|leggings|boots)"))return;
        healFraction(p,carnivoraHeal);
    }
    private final NamespacedKey consumableKey = new NamespacedKey("astral","consumible");
    private final NamespacedKey luckUntilKey = new NamespacedKey("astral","suerte_hasta");
    private final NamespacedKey luckTotalKey = new NamespacedKey("astral","suerte_total");
    private final Map<UUID,Integer> xpClickTick = new HashMap<>();
    private String consumable(ItemStack it) {
        return it==null || !it.hasItemMeta()?"":it.getItemMeta().getPersistentDataContainer().getOrDefault(consumableKey,PersistentDataType.STRING,"");
    }
    private void loadConsumables() {
        try(var in=getResource("consumibles.json")) {
            var obj=com.google.gson.JsonParser.parseReader(new java.io.InputStreamReader(in,java.nio.charset.StandardCharsets.UTF_8)).getAsJsonObject();
            obj.getAsJsonObject("xp").entrySet().forEach(e->consumableXP.put(e.getKey(),e.getValue().getAsInt()));
            luckSeconds=obj.get("suerte_segundos").getAsInt();
            luckFactor=obj.get("suerte_factor").getAsString();
            luckDetail=obj.get("suerte_detalle").getAsString();
        } catch(Exception ex) {throw new IllegalStateException("Consumibles sin datos",ex);}
        try(var in=getResource("balance.json")) {
            var b=com.google.gson.JsonParser.parseReader(new java.io.InputStreamReader(in)).getAsJsonObject();
            asuraHits=b.get("asura_golpes").getAsInt();asuraExtra=b.get("asura_extra").getAsDouble();
            asuraHeal=b.get("asura_cura").getAsDouble();carnivoraHeal=b.get("carnivora_cura").getAsDouble();
            plushPrice=b.get("peluche").getAsDouble();
        } catch(Exception ex) {throw new IllegalStateException("Balance sin datos",ex);}
        try(var in=getResource("manzanas.json")) {
            com.google.gson.JsonParser.parseReader(new java.io.InputStreamReader(in,java.nio.charset.StandardCharsets.UTF_8))
                .getAsJsonObject().entrySet().forEach(e->dungeonApples.put(e.getKey(),e.getValue().getAsJsonObject()));
        } catch(Exception ex) {throw new IllegalStateException("Manzanas sin datos",ex);}
        var board=Bukkit.getScoreboardManager().getMainScoreboard();
        if(board.getObjective("astral.suerte")==null)board.registerNewObjective("astral.suerte",org.bukkit.scoreboard.Criteria.DUMMY,net.kyori.adventure.text.Component.text("Suerte"));
    }
    @EventHandler(priority=EventPriority.HIGHEST)
    public void useXP(PlayerInteractEvent e) {
        if(e.getAction()!=Action.RIGHT_CLICK_AIR && e.getAction()!=Action.RIGHT_CLICK_BLOCK)return;
        String key=consumable(e.getItem());
        if(!consumableXP.containsKey(key) || e.getHand()==null)return;
        // El evento de aire puede venir cancelado por defecto; respetar denegacion explicita del item.
        if(e.useItemInHand()==Event.Result.DENY || !authenticated(e.getPlayer()))return;
        e.setCancelled(true);
        Player p=e.getPlayer();
        int tick=Bukkit.getCurrentTick();
        if(Objects.equals(xpClickTick.put(p.getUniqueId(),tick),tick))return;
        ItemStack it=p.getInventory().getItem(e.getHand());
        if(!key.equals(consumable(it)))return;
        int count=p.isSneaking()?it.getAmount():1;
        it.setAmount(it.getAmount()-count);
        int amount=Math.multiplyExact(count,consumableXP.get(key));
        p.giveExp(amount);
        if(p.isOp())p.sendMessage("Recibiste "+amount+" puntos de XP.");
    }
    @EventHandler(priority=EventPriority.MONITOR,ignoreCancelled=true)
    public void eatEmerald(PlayerItemConsumeEvent e) {
        if(!consumable(e.getItem()).equals("manzana_esmeralda"))return;
        Player p=e.getPlayer();var data=p.getPersistentDataContainer();long now=System.currentTimeMillis();
        long old=data.getOrDefault(luckUntilKey,PersistentDataType.LONG,0L);
        boolean active=old>now;
        long end=Math.max(now,old)+luckSeconds*1000L;
        long remaining=(end-now+999)/1000;
        // Denominador persistente: maximo restante alcanzado en esta racha, en milisegundos.
        long total=active?Math.max(data.getOrDefault(luckTotalKey,PersistentDataType.LONG,0L),end-now):end-now;
        data.set(luckUntilKey,PersistentDataType.LONG,end);
        data.set(luckTotalKey,PersistentDataType.LONG,total);
        p.sendMessage(MM.deserialize("<green><bold>✦ "+(active?"Suerte renovada":"Manzana de la Suerte")+" ✦</bold></green>\n"+
            "<white>+"+luckTime(luckSeconds)+" de suerte — te quedan "+luckTime(remaining)+"</white>\n"+
            "<aqua>"+luckDetail+"</aqua>\n<gray>Raro, Epico y Legendario x"+luckFactor+". Cada manzana suma tiempo.</gray>"));
        p.playSound(p.getLocation(),Sound.BLOCK_AMETHYST_BLOCK_CHIME,.6f,1.2f);
        p.spawnParticle(Particle.HAPPY_VILLAGER,p.getLocation().add(0,1,0),12,.35,.5,.35,0);
        updateLuck(p);
    }
    // Manzanas de Mazmorra (manzanas.py): cura fija de su tier, mitad al instante y el resto en unos segundos.
    private final Map<String,com.google.gson.JsonObject> dungeonApples = new HashMap<>();
    @EventHandler(priority=EventPriority.MONITOR,ignoreCancelled=true)
    public void eatDungeonApple(PlayerItemConsumeEvent e) {
        var data=dungeonApples.get(consumable(e.getItem()));
        if(data==null)return;
        Player p=e.getPlayer();
        double total=data.get("cura").getAsDouble(), now=Math.round(total*data.get("instante").getAsDouble());
        int seconds=data.get("segundos").getAsInt(), steps=seconds*4;
        double step=(total-now)/steps;
        healFlat(p,now);
        p.sendActionBar(MM.deserialize("<color:"+data.get("color").getAsString()+">❤ +"+String.format(java.util.Locale.GERMANY,"%,.0f",total)+
            " de vida</color> <gray>("+data.get("nombre").getAsString()+")</gray>"));
        p.playSound(p.getLocation(),Sound.ENTITY_PLAYER_LEVELUP,.5f,1.6f);
        p.spawnParticle(Particle.HEART,p.getLocation().add(0,1.8,0),6,.4,.3,.4,0);
        for(int i=1;i<=steps;i++)Bukkit.getScheduler().runTaskLater(this,()->{
            if(p.isOnline() && !p.isDead())healFlat(p,step);},i*5L);
    }
    private static void healFlat(Player p,double amount) {
        var max=p.getAttribute(org.bukkit.attribute.Attribute.MAX_HEALTH);
        if(max==null || amount<=0)return;
        p.setHealth(Math.min(max.getValue(),p.getHealth()+amount));
    }
    private static String luckTime(long seconds) {return seconds/60+":"+String.format(java.util.Locale.ROOT,"%02d",seconds%60);}
    private void updateLuck(Player p) {
        var data=p.getPersistentDataContainer();
        long until=data.getOrDefault(luckUntilKey,PersistentDataType.LONG,0L);
        long remaining=Math.max(0,(until-System.currentTimeMillis()+999)/1000);
        var objective=Bukkit.getScoreboardManager().getMainScoreboard().getObjective("astral.suerte");
        if(objective!=null)objective.getScore(p.getName()).setScore((int)Math.min(Integer.MAX_VALUE,remaining));
        if(remaining>0) {
            long total=data.getOrDefault(luckTotalKey,PersistentDataType.LONG,luckSeconds*1000L);
            int filled=(int)Math.max(0,Math.min(10,Math.ceil(10.0*remaining*1000/Math.max(1,total))));
            String color=remaining<=30?"yellow":"green";
            p.sendActionBar(MM.deserialize("<"+color+">✦ Suerte x"+luckFactor+"  "+"▮".repeat(filled)+
                "<dark_gray>"+"▯".repeat(10-filled)+"</dark_gray>  <white>"+luckTime(remaining)+"</white></"+color+">"));
        } else if(until!=0) {
            data.remove(luckUntilKey);data.remove(luckTotalKey);
            p.sendMessage(MM.deserialize("<gray>✦ La suerte de las gachas se termino.</gray>"));
            p.sendActionBar(net.kyori.adventure.text.Component.empty());
        }
    }
    private void backpackModels(Player p) {
        var uuid=NamespacedKey.fromString("expendablebackpacks:backpack_uuid");
        var tierKey=NamespacedKey.fromString("expendablebackpacks:backpack_tier");
        String[] materials={"leather","copper","iron","gold","diamond","netherite","ender"};
        for(var it:p.getInventory().getContents()) {
            if(it==null || it.getType()!=Material.PLAYER_HEAD || !it.hasItemMeta())continue;
            var meta=it.getItemMeta();var pdc=meta.getPersistentDataContainer();
            if(!pdc.has(uuid,PersistentDataType.STRING))continue;
            int tier=pdc.getOrDefault(tierKey,PersistentDataType.INTEGER,0);
            if(tier<1 || tier>materials.length)continue;
            var model=NamespacedKey.fromString("astral:mochila_"+materials[tier-1]);
            if(!model.equals(meta.getItemModel())) {meta.setItemModel(model);it.setItemMeta(meta);}
        }
    }
    // 21/11/2026: la mochila es una cabeza de jugador; puesta en el piso se veia como cabeza plana. Ahora no se
    // coloca el bloque: queda el modelo 3D (item_display con la misma mochila) y una caja de clic. Clic del dueno
    // (o de un OP) la devuelve al inventario, con todo lo que tenia.
    private NamespacedKey mochilaKey(String k) {return new NamespacedKey(this,"mochila_"+k);}
    private boolean isBackpack(ItemStack it) {
        return it!=null && it.getType()==Material.PLAYER_HEAD && it.hasItemMeta() && it.getItemMeta().getPersistentDataContainer()
            .has(NamespacedKey.fromString("expendablebackpacks:backpack_uuid"),PersistentDataType.STRING);
    }
    @EventHandler(priority=EventPriority.HIGHEST,ignoreCancelled=true)
    public void mochilaPoner(BlockPlaceEvent e) {
        ItemStack it=e.getItemInHand();
        if(!isBackpack(it))return;
        e.setCancelled(true);
        Player p=e.getPlayer();
        ItemStack copy=it.clone();copy.setAmount(1);
        if(it.getAmount()>1)it.setAmount(it.getAmount()-1); else p.getInventory().setItem(e.getHand(),null);
        Block b=e.getBlockPlaced();
        float yaw=Math.round((p.getLocation().getYaw()+180f)/90f)*90f;
        Location at=b.getLocation().add(.5,.5,.5);at.setYaw(yaw);at.setPitch(0);
        ItemDisplay d=b.getWorld().spawn(at,ItemDisplay.class,x->{
            x.setItemStack(copy);x.setItemDisplayTransform(ItemDisplay.ItemDisplayTransform.NONE);
            // El modelo va de y -2 a 13,6 y de z 6,9 a 15,2 (frente +z): se apoya en el piso y se centra.
            x.setTransformation(new Transformation(new Vector3f(0f,.125f,-.19f),new Quaternionf(),new Vector3f(1f,1f,1f),new Quaternionf()));
            x.getPersistentDataContainer().set(mochilaKey("dueno"),PersistentDataType.STRING,p.getUniqueId().toString());
        });
        b.getWorld().spawn(b.getLocation().add(.5,0,.5),Interaction.class,x->{
            x.setInteractionWidth(.8f);x.setInteractionHeight(.9f);x.setResponsive(true);
            var pdc=x.getPersistentDataContainer();
            pdc.set(mochilaKey("display"),PersistentDataType.STRING,d.getUniqueId().toString());
            pdc.set(mochilaKey("dueno"),PersistentDataType.STRING,p.getUniqueId().toString());
            pdc.set(mochilaKey("nombre"),PersistentDataType.STRING,p.getName());
        });
        b.getWorld().playSound(at,Sound.ITEM_ARMOR_EQUIP_LEATHER,1f,1f);
    }
    private boolean mochilaLevantar(Player p,Entity e) {
        if(!(e instanceof Interaction box))return false;
        var pdc=box.getPersistentDataContainer();
        String id=pdc.get(mochilaKey("display"),PersistentDataType.STRING);
        if(id==null)return false;
        String owner=pdc.get(mochilaKey("dueno"),PersistentDataType.STRING);
        if(!p.getUniqueId().toString().equals(owner) && !p.isOp() && !p.hasPermission("astral.admin.mochilas")) {
            p.sendActionBar(MM.deserialize("<red>Esta mochila es de <white>"+pdc.getOrDefault(mochilaKey("nombre"),PersistentDataType.STRING,"otro jugador")+"</white>.</red>"));
            return true;
        }
        Entity d=Bukkit.getEntity(UUID.fromString(id));
        box.remove();
        if(d instanceof ItemDisplay disp) {
            ItemStack item=disp.getItemStack();disp.remove();
            if(item!=null && !item.getType().isAir())
                p.getInventory().addItem(item).values().forEach(rest->p.getWorld().dropItem(p.getLocation(),rest));
            p.playSound(p.getLocation(),Sound.ENTITY_ITEM_PICKUP,1f,1f);
        }
        return true;
    }
    @EventHandler(priority=EventPriority.LOW)
    public void mochilaClic(PlayerInteractEntityEvent e) {
        if(e.getHand()==EquipmentSlot.HAND && mochilaLevantar(e.getPlayer(),e.getRightClicked()))e.setCancelled(true);
    }
    @EventHandler(priority=EventPriority.LOW)
    public void mochilaGolpe(PrePlayerAttackEntityEvent e) {
        if(mochilaLevantar(e.getPlayer(),e.getAttacked()))e.setCancelled(true);
    }
    // 24/11/2026: ExpendableBackpacks solo frena el clic y el shift-clic; con las teclas 1-9 o la F una mochila
    // entraba en otra (o en si misma, y desaparecia: le paso a PepeMega312). Se frena toda entrada de mochila.
    private boolean backpackView(InventoryView v) {
        String t=v.getTitle();
        return t!=null && (t.contains("Backpack") || t.contains("Enderpack"));
    }
    private boolean mochilaBloqueada(InventoryView view, Player p, ItemStack item) {
        if(!isBackpack(item))return false;
        int tier=item.getItemMeta().getPersistentDataContainer().getOrDefault(
            NamespacedKey.fromString("expendablebackpacks:backpack_tier"),PersistentDataType.INTEGER,-1);
        if(!view.getTitle().contains("Enderpack") || tier<0 || tier>6)return true;
        var objective=Bukkit.getScoreboardManager().getMainScoreboard().getObjective("astral.mochender");
        return !p.getName().equals("ByTrainx") && (objective==null || objective.getScore("#pub").getScore()!=1);
    }
    private void mochilaAviso(Player p) {
        p.sendActionBar(MM.deserialize("<red>No se puede guardar esta mochila aca. Solo Ender habilitada admite mochilas normales; nunca otra de Ender.</red>"));
    }
    @EventHandler(priority=EventPriority.LOWEST)
    public void mochilaEnMochila(InventoryClickEvent e) {
        if(!backpackView(e.getView()) || !(e.getWhoClicked() instanceof Player p)) return;
        Inventory top=e.getView().getTopInventory();
        boolean enTop=top.equals(e.getClickedInventory());
        boolean mete=(e.isShiftClick() && !enTop && mochilaBloqueada(e.getView(),p,e.getCurrentItem()))
            || (enTop && mochilaBloqueada(e.getView(),p,e.getCursor()))
            || (enTop && e.getClick()==ClickType.NUMBER_KEY && mochilaBloqueada(e.getView(),p,p.getInventory().getItem(e.getHotbarButton())))
            || (enTop && e.getClick()==ClickType.SWAP_OFFHAND && mochilaBloqueada(e.getView(),p,p.getInventory().getItemInOffHand()));
        if(!mete) return;
        e.setCancelled(true);
        mochilaAviso(p);
    }
    @EventHandler(priority=EventPriority.LOWEST)
    public void mochilaEnMochila(InventoryDragEvent e) {
        if(!backpackView(e.getView()) || !(e.getWhoClicked() instanceof Player p)
            || !mochilaBloqueada(e.getView(),p,e.getOldCursor())) return;
        int size=e.getView().getTopInventory().getSize();
        if(e.getRawSlots().stream().anyMatch(s->s<size)) {e.setCancelled(true);mochilaAviso(p);}
    }
    @EventHandler public void xpQuit(PlayerQuitEvent e) {xpClickTick.remove(e.getPlayer().getUniqueId());asuraCombo.remove(e.getPlayer().getUniqueId());}
    @EventHandler public void luckJoin(PlayerJoinEvent e) {
        Player p=e.getPlayer(); updateLuck(p);
        Bukkit.getScheduler().runTaskLater(this,()->{if(p.isOnline())checkArmor(p);},100);
    }
    // 24/11: AuraSkills solo frena el clic de equipar; tumbas, dispensadores o plugins podian ponerla igual.
    @EventHandler(priority=EventPriority.MONITOR) public void armorGuard(com.destroystokyo.paper.event.player.PlayerArmorChangeEvent e) {
        Player p=e.getPlayer();
        Bukkit.getScheduler().runTask(this,()->{if(p.isOnline())checkArmor(p);});
    }
    private void checkArmor(Player p) {
        if(p.getGameMode()==GameMode.CREATIVE || p.getGameMode()==GameMode.SPECTATOR)return;
        var inv=p.getInventory();
        ItemStack[] armor=inv.getArmorContents();
        List<ItemStack> removed=new ArrayList<>();
        for(int i=0;i<armor.length;i++) {
            String falta=armorMissing(p,armor[i]);
            if(falta==null)continue;
            removed.add(armor[i]); armor[i]=null;
            p.sendMessage("§cNecesitas "+falta+" para usar esa armadura: volvio a tu inventario.");
        }
        if(removed.isEmpty())return;
        inv.setArmorContents(armor);
        for(ItemStack left:inv.addItem(removed.toArray(ItemStack[]::new)).values())
            p.getWorld().dropItem(p.getLocation(),left).setOwner(p.getUniqueId());
    }
    /** Texto del requisito que falta ("Defensa 10"), o null si la pieza se puede usar. */
    private String armorMissing(Player p,ItemStack item) {
        if(item==null || !item.hasItemMeta())return null;
        var req=item.getItemMeta().getPersistentDataContainer().get(NamespacedKey.fromString("auraskills:armor_requirements"),PersistentDataType.TAG_CONTAINER);
        if(req==null || req.getKeys().isEmpty())return null;
        var names=Map.of("defense","Defensa","fighting","Combate","sorcery","Hechiceria","forging","Forja","mining","Mineria","foraging","Tala","archery","Arqueria");
        for(NamespacedKey key:req.getKeys()) {
            Integer need=req.get(key,PersistentDataType.INTEGER);
            if(need==null || need<=0)continue;
            int have=skillLevel(p,key.getKey());
            if(have<0)return null; // AuraSkills no responde: no sacar nada por error
            if(have<need)return names.getOrDefault(key.getKey(),key.getKey())+" "+need;
        }
        return null;
    }
    private int skillLevel(Player player,String skillName) {
        try {
            var plugin=Bukkit.getPluginManager().getPlugin("AuraSkills");
            if(plugin==null || !plugin.isEnabled())return -1;
            var loader=plugin.getClass().getClassLoader();
            var api=Class.forName("dev.aurelium.auraskills.api.AuraSkillsApi",true,loader);
            Object user=api.getMethod("getUser",UUID.class).invoke(api.getMethod("get").invoke(null),player.getUniqueId());
            var userType=Class.forName("dev.aurelium.auraskills.api.user.SkillsUser",true,loader);
            // Recien conectado AuraSkills todavia no cargo los niveles (darian 0): no sacar nada.
            if(user==null || !(boolean)userType.getMethod("isLoaded").invoke(user))return -1;
            Object skill=Class.forName("dev.aurelium.auraskills.api.skill.Skills",true,loader).getField(skillName.toUpperCase(Locale.ROOT)).get(null);
            var skillType=Class.forName("dev.aurelium.auraskills.api.skill.Skill",true,loader);
            return (int)userType.getMethod("getSkillLevel",skillType).invoke(user,skill);
        } catch(ReflectiveOperationException | RuntimeException ex) {return -1;}
    }
    private static final class TableRecipe {
        NamespacedKey key;
        boolean progression;
        final List<ItemStack> ingredients = new ArrayList<>();
        final Map<String,Integer> requirements = new HashMap<>();
        final List<Integer> questTiers = new ArrayList<>();
    }
    private final Map<NamespacedKey,TableRecipe> tableRecipes = new LinkedHashMap<>();
    private final Map<UUID,Long> craftWarnings = new HashMap<>();
    private final List<ItemStack> tableItems = new ArrayList<>();
    // Instantaneas sin cantidad: cambiar lore/PDC/durabilidad invalida la entrada.
    // Tambien se cachea "no migrar"; no retiene jugadores ni crece sin limite.
    private final Map<ItemStack,org.bukkit.inventory.meta.ItemMeta> tableMigrationCache = new LinkedHashMap<>(128,0.75f,true) {
        @Override protected boolean removeEldestEntry(Map.Entry<ItemStack,org.bukkit.inventory.meta.ItemMeta> entry) {
            return size()>512;
        }
    };
    private ItemStack recipeItem(String id) {
        var table=Bukkit.getLootTable(NamespacedKey.fromString("astral:item/"+id));
        if(table==null)throw new IllegalStateException("Falta loot astral:item/"+id);
        return table.populateLoot(random,new org.bukkit.loot.LootContext.Builder(Bukkit.getWorlds().getFirst().getSpawnLocation()).build()).iterator().next();
    }
    private void loadTableRecipes() {
        tableRecipes.keySet().forEach(Bukkit::removeRecipe); tableRecipes.clear();tableItems.clear();tableMigrationCache.clear();
        try(var in=getResource("mesa.json")) {
            var rows=com.google.gson.JsonParser.parseReader(new java.io.InputStreamReader(in,java.nio.charset.StandardCharsets.UTF_8)).getAsJsonArray();
            for(var element:rows) {
                var row=element.getAsJsonObject();if(!row.get("table").getAsBoolean())continue;
                String output=row.get("output").getAsString();
                TableRecipe data=new TableRecipe();data.key=new NamespacedKey("astral","mesa/"+output);
                data.progression=row.has("progression") && row.get("progression").getAsBoolean();
                var result=recipeItem(output);result.setAmount(row.get("count").getAsInt());
                var recipe=new ShapelessRecipe(data.key,result);
                // Un grupo por resultado: compartir grupo ocultaria alternativas tras una sola tarjeta.
                recipe.setGroup("astral_"+output);recipe.setCategory(org.bukkit.inventory.recipe.CraftingBookCategory.MISC);
                for(var ingredient:row.getAsJsonArray("ingredients")) {
                    var a=ingredient.getAsJsonArray();String kind=a.get(0).getAsString(),id=a.get(1).getAsString();
                    ItemStack item;
                    if(kind.equals("c"))item=recipeItem(id);
                    else if(id.equals("water_bottle")) {
                        item=new ItemStack(Material.POTION);var meta=(org.bukkit.inventory.meta.PotionMeta)item.getItemMeta();
                        meta.setBasePotionType(org.bukkit.potion.PotionType.WATER);item.setItemMeta(meta);
                    } else item=new ItemStack(Objects.requireNonNull(Material.matchMaterial(id)));
                    item.setAmount(1);
                    for(int i=0;i<a.get(2).getAsInt();i++) {recipe.addIngredient(new RecipeChoice.ExactChoice(item));data.ingredients.add(item);}
                }
                row.getAsJsonObject("requirements").entrySet().forEach(e->data.requirements.put(e.getKey(),e.getValue().getAsInt()));
                String custom=result.getItemMeta().getAsString();
                for(int tier:List.of(1,5))if(custom.matches("(?s).*\\btier:"+tier+"[,}].*") || output.equals("baston_"+tier))data.questTiers.add(tier);
                rememberTableItem(result.asOne());
                for(var ingredient:data.ingredients)if(astralIngredient(ingredient))rememberTableItem(ingredient);
                if(!Bukkit.addRecipe(recipe))throw new IllegalStateException("Receta duplicada "+data.key);
                tableRecipes.put(data.key,data);
            }
            discoverTableRecipes();
            getLogger().info("Mesa Astral: "+tableRecipes.size()+" recetas exactas registradas");
        } catch(Exception ex) {
            tableRecipes.keySet().forEach(Bukkit::removeRecipe);tableRecipes.clear();tableItems.clear();tableMigrationCache.clear();
            getLogger().log(java.util.logging.Level.SEVERE,"No se pudieron registrar las recetas Astral",ex);
        }
    }
    private void rememberTableItem(ItemStack item) {
        if(tableItems.stream().noneMatch(item::isSimilar))tableItems.add(item);
    }
    private void migrateTableLore(ItemStack item) {
        if(item==null || !item.hasItemMeta())return;
        // AstralClases mantiene estos numeros desde clases.json. El datapack instalado puede
        // conservar la ficha anterior: no revertir cada segundo la correccion del libro.
        if("libro".equals(item.getItemMeta().getPersistentDataContainer().get(
                new NamespacedKey("astral","clase_arma"),PersistentDataType.STRING))
                && Bukkit.getPluginManager().isPluginEnabled("AstralClases"))return;
        ItemStack snapshot=item.asOne();
        if(!tableMigrationCache.containsKey(snapshot)) {
            org.bukkit.inventory.meta.ItemMeta migrated=null;
            if(astralIngredient(item))for(var canonical:tableItems) {
                if(item.getType()!=canonical.getType())continue;
                if(item.isSimilar(canonical))break;
                var candidate=item.clone();var meta=candidate.getItemMeta();
                meta.lore(canonical.getItemMeta().lore());candidate.setItemMeta(meta);
                if(candidate.isSimilar(canonical)) {migrated=meta;break;}
            }
            tableMigrationCache.put(snapshot,migrated);
        }
        var meta=tableMigrationCache.get(snapshot);
        if(meta!=null)item.setItemMeta(meta);
    }
    private void discoverTableRecipes() {
        for(Player p:Bukkit.getOnlinePlayers()) {
          // Migrar solo lore de items canonicos previos; conservar cantidades y otros componentes.
          for(var item:p.getInventory().getContents())migrateTableLore(item);
          // 24/11: todas las recetas Astral en el libro desde el principio (antes solo con algun material encima:
          // sin materiales no se veia ni que existia la Varita de Curacion). Sin materiales salen en rojo.
          for(var recipe:tableRecipes.values())if(!p.hasDiscoveredRecipe(recipe.key))p.discoverRecipe(recipe.key);
        }
    }
    @EventHandler public void tableReload(org.bukkit.event.server.ServerLoadEvent e) {
        if(e.getType()==org.bukkit.event.server.ServerLoadEvent.LoadType.RELOAD)loadTableRecipes();
    }
    @EventHandler public void tableQuit(PlayerQuitEvent e) {craftWarnings.remove(e.getPlayer().getUniqueId());}
    // HUD: la vida se dibuja como UNA barra de 10 segmentos (hotbar del pack). Solo cambia el dibujo del cliente:
    // la vida real (y lo que muestra AuraSkills arriba: vida, defensa y mana) sigue igual.
    static void vidaEnBarra(Player p) { p.setHealthScale(20.0); p.setHealthScaled(true); }
    @EventHandler(priority=EventPriority.MONITOR) public void hudVida(PlayerJoinEvent e) { vidaEnBarra(e.getPlayer()); }
    @EventHandler(priority=EventPriority.HIGHEST,ignoreCancelled=true) public void protectFuel(FurnaceBurnEvent e) {
        if(astralIngredient(e.getFuel()))e.setCancelled(true);
    }
    @EventHandler(priority=EventPriority.HIGHEST,ignoreCancelled=true) public void protectSmelting(FurnaceSmeltEvent e) {
        if(astralIngredient(e.getSource()))e.setCancelled(true);
    }
    @EventHandler(priority=EventPriority.HIGHEST,ignoreCancelled=true) public void protectCampfire(BlockCookEvent e) {
        if(astralIngredient(e.getSource()))e.setCancelled(true);
    }
    @EventHandler(priority=EventPriority.HIGHEST,ignoreCancelled=true) public void protectBrewing(BrewEvent e) {
        for(var item:e.getContents().getContents())if(astralIngredient(item)) {e.setCancelled(true);return;}
    }
    @EventHandler(priority=EventPriority.HIGHEST,ignoreCancelled=true) public void protectBrewingFuel(BrewingStandFuelEvent e) {
        if(astralIngredient(e.getFuel()))e.setCancelled(true);
    }
    @EventHandler(priority=EventPriority.HIGHEST) public void protectSmithing(PrepareSmithingEvent e) {
        for(var item:e.getInventory().getContents())if(astralIngredient(item)) {e.setResult(null);return;}
    }
    // El dano escalado no aumenta el desgaste: 1 por evento positivo, reparable.
    @EventHandler(ignoreCancelled=true,priority=EventPriority.HIGH)
    public void desgasteAstral(PlayerItemDamageEvent e) {
        if(astralIngredient(e.getItem()))e.setDamage(Math.min(e.getDamage(),1));
    }
    private boolean astralIngredient(ItemStack item) {
        // Incluye materiales sin item_model y objetos Astral de versiones anteriores.
        return item!=null && item.hasItemMeta() && item.getItemMeta().getAsString().contains("astral:");
    }
    private TableRecipe tableRecipe(Recipe recipe) {
        return recipe instanceof Keyed keyed?tableRecipes.get(keyed.getKey()):null;
    }
    private boolean tableLevel(Player player,TableRecipe recipe) {
        if(recipe.requirements.isEmpty())return true;
        try {
            var plugin=Bukkit.getPluginManager().getPlugin("AuraSkills");
            if(plugin==null || !plugin.isEnabled())return false;
            var api=Class.forName("dev.aurelium.auraskills.api.AuraSkillsApi",true,plugin.getClass().getClassLoader());
            Object instance=api.getMethod("get").invoke(null);
            Object user=api.getMethod("getUser",UUID.class).invoke(instance,player.getUniqueId());
            var skills=Class.forName("dev.aurelium.auraskills.api.skill.Skills",true,plugin.getClass().getClassLoader());
            var skillType=Class.forName("dev.aurelium.auraskills.api.skill.Skill",true,plugin.getClass().getClassLoader());
            var userType=Class.forName("dev.aurelium.auraskills.api.user.SkillsUser",true,plugin.getClass().getClassLoader());
            for(var req:recipe.requirements.entrySet()) {
                Object skill=skills.getField(req.getKey().split(":")[1].toUpperCase(Locale.ROOT)).get(null);
                if((int)userType.getMethod("getSkillLevel",skillType).invoke(user,skill)<req.getValue())return false;
            }
            return true;
        } catch(ReflectiveOperationException | RuntimeException ex) {return false;}
    }
    private boolean allowedTable(Player p,CraftingInventory inventory,Recipe recipe) {
        TableRecipe data=tableRecipe(recipe);
        if(data!=null) {
            if(data.progression) {
                var board=Bukkit.getScoreboardManager().getMainScoreboard();
                var renac=board.getObjective("astral.renac");
                var sant=board.getObjective("astral.santuario");
                String denied=renac==null || renac.getScore(p.getName()).getScore()<1
                    ? "Necesitas renacer al menos una vez para forjar equipo de tier 6 o mas."
                    : sant==null || sant.getScore(p.getName()).getScore()!=1
                    ? "Para forjar equipo tier 6 tenes que vencer el Santuario Celestial." : null;
                if(denied!=null) {
                    long now=System.currentTimeMillis();
                    if(now-craftWarnings.getOrDefault(p.getUniqueId(),0L)>2000) {
                        craftWarnings.put(p.getUniqueId(),now);p.sendMessage(denied);
                    }
                    return false;
                }
            }
            if(tableLevel(p,data))return true;
            long now=System.currentTimeMillis();
            if(now-craftWarnings.getOrDefault(p.getUniqueId(),0L)>2000) {
                craftWarnings.put(p.getUniqueId(),now);
                var names=Map.of("defense","Defensa","fighting","Combate","sorcery","Hechiceria","forging","Forja","mining","Mineria","foraging","Tala","archery","Arqueria");
                String needed=String.join(", ",data.requirements.entrySet().stream().map(e->names.getOrDefault(e.getKey().split(":")[1],e.getKey())+" "+e.getValue()).toList());
                p.sendMessage("Para fabricar necesitas "+needed+" de AuraSkills. Consulta la Guia Astral.");
            }
            return false;
        }
        // 24/11: la mochila lleva nuestro item_model (astral:mochila_*) y se tomaba como ingrediente Astral:
        // las mejoras de ExpendableBackpacks (mochila + 8 lingotes) quedaban sin resultado.
        return Arrays.stream(inventory.getMatrix()).noneMatch(i->astralIngredient(i) && !isBackpack(i));
    }
    @EventHandler(priority=EventPriority.HIGHEST) public void prepareTable(PrepareItemCraftEvent e) {
        if(e.getView().getPlayer() instanceof Player p && !allowedTable(p,e.getInventory(),e.getRecipe()))e.getInventory().setResult(null);
    }
    // El libro de recetas cuenta talismanes, monedas, etc. como su material base (papel, palo...)
    // y los mete en la mesa para recetas vanilla. Tras llenar, se devuelven al inventario.
    @EventHandler(priority=EventPriority.MONITOR,ignoreCancelled=true)
    public void recipeBookAstral(com.destroystokyo.paper.event.player.PlayerRecipeBookClickEvent e) {
        if(tableRecipes.containsKey(e.getRecipe()))return;
        Player p=e.getPlayer();
        getServer().getScheduler().runTask(this,()->{
            if(!(p.getOpenInventory().getTopInventory() instanceof CraftingInventory inv))return;
            ItemStack[] matrix=inv.getMatrix();boolean changed=false;
            for(int i=0;i<matrix.length;i++)if(astralIngredient(matrix[i])) {
                ItemStack back=matrix[i];matrix[i]=null;changed=true;
                p.getInventory().addItem(back).values().forEach(rest->p.getWorld().dropItem(p.getLocation(),rest));
            }
            if(changed) {inv.setMatrix(matrix);inv.setResult(null);p.updateInventory();}
        });
    }
    @EventHandler(priority=EventPriority.HIGHEST,ignoreCancelled=true) public void takeTable(CraftItemEvent e) {
        if(e.getWhoClicked() instanceof Player p && !allowedTable(p,e.getInventory(),e.getRecipe())) {e.setCancelled(true);e.getInventory().setResult(null);}
        // Consumo, sobrantes (cubos), inventario lleno y shift-clic quedan a cargo de Paper.
    }
    @EventHandler(priority=EventPriority.MONITOR,ignoreCancelled=true) public void tableQuest(CraftItemEvent e) {
        var data=tableRecipe(e.getRecipe());
        if(data==null || e.getCurrentItem()==null || e.getCurrentItem().getType().isAir() || e.getAction()==InventoryAction.NOTHING)return;
        Player p=(Player)e.getWhoClicked();
        // Registrar solo despues de comprobar que hubo consumo real, sin premios por previsualizar.
        var before=Arrays.stream(e.getInventory().getMatrix()).filter(Objects::nonNull).mapToInt(ItemStack::getAmount).sum();
        getServer().getScheduler().runTask(this,()->{
            int after=Arrays.stream(e.getInventory().getMatrix()).filter(Objects::nonNull).mapToInt(ItemStack::getAmount).sum();
            if(after<before)for(int tier:data.questTiers)Bukkit.dispatchCommand(Bukkit.getConsoleSender(),"execute as "+p.getName()+" run function astral:quest/event/forge"+tier);
        });
    }
    private static final class PlushShop implements InventoryHolder {
        private Inventory inventory;
        public Inventory getInventory() { return inventory; }
    }
    private static final String SHOP_TITLE = "Astral - Peluches";
    private static final List<String> PLUSH_ORDER = List.of("alex","creaking","ocelot","steve","tropical_fish","zombie_horse");
    private boolean isShop(Inventory inventory) { return inventory.getHolder() instanceof PlushShop; }
    private ItemStack plush(String id, World world) {
        var table=Bukkit.getLootTable(NamespacedKey.fromString("astral:item/peluche_"+id));
        if(table==null) throw new IllegalStateException("Falta datapack AstralRPG");
        return table.populateLoot(random,new org.bukkit.loot.LootContext.Builder(world.getSpawnLocation()).build()).iterator().next();
    }
    private void shop(Player p) {
        PlushShop holder=new PlushShop(); holder.inventory=Bukkit.createInventory(holder,9,"Peluches - "+money(plushPrice)+" c/u");
        for(int i=0;i<PLUSH_ORDER.size();i++) holder.inventory.setItem(i,plush(PLUSH_ORDER.get(i),p.getWorld()));
        p.openInventory(holder.inventory);
    }
    @EventHandler(ignoreCancelled=true) public void openShop(InventoryOpenEvent e) {
        // Titulo reservado en la seccion gratuita de EconomyShopGUI. No se mueve ningun item suyo.
        if(e.getView().getTitle().equals(SHOP_TITLE) && e.getPlayer() instanceof Player p)
            getServer().getScheduler().runTask(this,()->{if(p.isOnline() && p.getOpenInventory().getTopInventory()==e.getInventory()) shop(p);});
        // Ropa de oficio (oficios.py): la seccion abre el menu de DeluxeMenus que cobra y entrega.
        if(e.getView().getTitle().equals("Astral - Oficios") && e.getPlayer() instanceof Player p)
            getServer().getScheduler().runTask(this,()->{if(p.isOnline() && p.getOpenInventory().getTopInventory()==e.getInventory()){
                p.closeInventory(); Bukkit.dispatchCommand(Bukkit.getConsoleSender(),"dm open oficios "+p.getName());}});
        if(e.getView().getTitle().equals("Astral - Consumibles") && e.getPlayer() instanceof Player p)
            getServer().getScheduler().runTask(this,()->{if(p.isOnline() && p.getOpenInventory().getTopInventory()==e.getInventory()) {
                p.closeInventory();Bukkit.dispatchCommand(Bukkit.getConsoleSender(),"dm open consumibles "+p.getName());}});
    }
    @EventHandler public void shopDrag(InventoryDragEvent e) { if(isShop(e.getInventory())) e.setCancelled(true); }
    @EventHandler public void buy(InventoryClickEvent e) {
        if(!isShop(e.getView().getTopInventory())) return;
        e.setCancelled(true);
        if(!(e.getWhoClicked() instanceof Player p) || e.getRawSlot()<0 || e.getRawSlot()>=PLUSH_ORDER.size() || !e.isLeftClick()) return;
        if(p.getInventory().firstEmpty()<0) { p.sendMessage("Deja un espacio libre para el peluche."); return; }
        ItemStack item=plush(PLUSH_ORDER.get(e.getRawSlot()),p.getWorld());
        try {
            var vault=getServer().getPluginManager().getPlugin("Vault");
            if(vault==null) throw new IllegalStateException("Falta Vault");
            Class economy=Class.forName("net.milkbowl.vault.economy.Economy",true,vault.getClass().getClassLoader());
            Object registration=getServer().getServicesManager().getRegistration(economy);
            if(registration==null) throw new IllegalStateException("Falta proveedor de economia");
            Object provider=registration.getClass().getMethod("getProvider").invoke(registration);
            Object result=economy.getMethod("withdrawPlayer",OfflinePlayer.class,double.class).invoke(provider,p,plushPrice);
            if(!(boolean)result.getClass().getMethod("transactionSuccess").invoke(result)) { p.sendMessage("No tenes "+money(plushPrice)+" disponibles."); return; }
            p.getInventory().addItem(item); p.sendMessage("Compraste un peluche por "+money(plushPrice)+".");
        } catch(ReflectiveOperationException | IllegalStateException ex) { p.sendMessage("La tienda de peluches no esta disponible."); getLogger().warning(ex.toString()); }
    }
    private double plushPrice;
    static String money(double v) { return "$"+String.format(java.util.Locale.ROOT,"%,.0f",v).replace(',','.'); }
    private NamespacedKey saved, display;
    private final Random random = new Random();
    private static final Set<String> PLUSH = Set.of("alex","creaking","ocelot","steve","tropical_fish","zombie_horse");
    private static final Map<String,Integer> PLANTS = Map.of("swamp",65,"mangrove_swamp",65,"jungle",70,"sparse_jungle",50,"bamboo_jungle",65,"dark_forest",35,"forest",8,"flower_forest",8,"birch_forest",8);
    private final Set<UUID> skinsApplied = new HashSet<>();
    private void loginSkins() {
        if(!getConfig().getBoolean("skins-after-login",true) || !Bukkit.getPluginManager().isPluginEnabled("SkinsRestorer"))return;
        for(Player p:Bukkit.getOnlinePlayers()) {
            if(!authenticated(p)) { skinsApplied.remove(p.getUniqueId());continue; }
            if(skinsApplied.add(p.getUniqueId()))Bukkit.dispatchCommand(Bukkit.getConsoleSender(),"sr applyskin "+p.getName());
        }
    }
    @EventHandler public void packSkin(PlayerResourcePackStatusEvent e) {
        if(e.getStatus()!=PlayerResourcePackStatusEvent.Status.SUCCESSFULLY_LOADED || !authenticated(e.getPlayer()))return;
        skinsApplied.remove(e.getPlayer().getUniqueId());
    }
    private final Set<UUID> hats = new HashSet<>();
    private NamespacedKey selection(String kind) { return new NamespacedKey(this,"cosmetic_"+kind); }
    boolean authenticated(Player p) {
        var auth=Bukkit.getPluginManager().getPlugin("AuthMe");
        if(auth==null || !auth.isEnabled())return true;
        try {
            var api=Class.forName("fr.xephi.authme.api.v3.AuthMeApi",true,auth.getClass().getClassLoader());
            return (boolean)api.getMethod("isAuthenticated",Player.class).invoke(api.getMethod("getInstance").invoke(null),p);
        } catch(ReflectiveOperationException ex) { return false; }
    }
    private ItemStack selected(Player p,String kind) {
        String key=p.getPersistentDataContainer().get(selection(kind),PersistentDataType.STRING);
        if(key==null || !ownsHat(p,key))return null;
        String model=getConfig().getString("cosmetics."+kind+"."+key);
        if(model==null)return null;
        ItemStack item=new ItemStack(Material.PAPER);var meta=item.getItemMeta();
        meta.setItemModel(NamespacedKey.fromString("astral:"+model));item.setItemMeta(meta);return item;
    }
    public boolean onCommand(org.bukkit.command.CommandSender sender,org.bukkit.command.Command command,String label,String[] args) {
        if(command.getName().equals("astralmount") || command.getName().equals("astralchill")) {
            if(!(sender instanceof org.bukkit.command.ConsoleCommandSender))return true;
            try {
                if(command.getName().equals("astralmount") && args.length==2)mounts.interact(UUID.fromString(args[0]),UUID.fromString(args[1]));
                if(command.getName().equals("astralchill") && args.length==1)mounts.chill(UUID.fromString(args[0]));
            } catch(IllegalArgumentException ex) {getLogger().warning("UUID de montura/hielo invalido");}
            return true;
        }
        if(command.getName().equals("astralblink")) {
            // Solo consola: el Skript valida trayectoria, requisitos y mana.
            if(!(sender instanceof org.bukkit.command.ConsoleCommandSender) || args.length!=4)return true;
            try {
                Player p=Bukkit.getPlayer(UUID.fromString(args[0]));
                if(p==null || !authenticated(p))return true;
                double dx=Double.parseDouble(args[1]),dy=Double.parseDouble(args[2]),dz=Double.parseDouble(args[3]);
                if(!Double.isFinite(dx) || !Double.isFinite(dy) || !Double.isFinite(dz)
                    || dx*dx+dy*dy+dz*dz>13*13)return true;
                Location dest=p.getLocation().add(dx,dy,dz);
                p.teleport(dest,PlayerTeleportEvent.TeleportCause.PLUGIN,
                    io.papermc.paper.entity.TeleportFlag.Relative.VELOCITY_X,
                    io.papermc.paper.entity.TeleportFlag.Relative.VELOCITY_Y,
                    io.papermc.paper.entity.TeleportFlag.Relative.VELOCITY_Z,
                    io.papermc.paper.entity.TeleportFlag.Relative.VELOCITY_ROTATION,
                    io.papermc.paper.entity.TeleportFlag.EntityState.RETAIN_PASSENGERS);
            }catch(IllegalArgumentException ex){ /* Entrada invalida: no mover ni gastar desde aqui. */ }
            return true;
        }
        if(command.getName().equals("astralmercader"))return merchant.command(sender,args);
        if(command.getName().equals("gachafiltro"))return gacha.command(sender,args);
        if(command.getName().equals("astralgacha")) {
            while(sender instanceof org.bukkit.command.ProxiedCommandSender proxy)sender=proxy.getCaller();
            if(!(sender instanceof org.bukkit.command.ConsoleCommandSender) || args.length!=4)return true;
            Player target=Bukkit.getPlayerExact(args[0]);
            if(target==null || !Set.of("gacha_rpg","gacha_monturas","gacha_cosmeticos").contains(args[1]))return true;
            if(args[2].equals("ack")){gacha.ack(target,args[1]);return true;}
            if(args[2].equals("deliver")){gacha.deliver(target,args[1],args[3]);return true;}
            if(args[2].equals("preview")){if(authenticated(target))gacha.openPreview(target,args[1],args[3]);return true;}
            if(args[2].equals("custom")){if(authenticated(target))gacha.startCustom(target,args[1],args[3]);return true;}
            if(!authenticated(target))return true;
            int count;
            try {count=Integer.parseInt(args[2]);}catch(NumberFormatException ex){return true;}
            if(count<1 || count>AstralGacha.MAX_CUSTOM_ROLLS)return true;
            gacha.enqueue(target,args[1],count);
            return true;
        }
        if(!(sender instanceof Player p))return true;
        if(!authenticated(p)) { p.sendMessage("Primero inicia sesion.");return true; }
        if(args.length!=2 || !Set.of("sombrero","espalda").contains(args[0]))return false;
        String kind=args[0],key=args[1];
        if(key.equals("quitar"))p.getPersistentDataContainer().remove(selection(kind));
        else {
            if(!getConfig().contains("cosmetics."+kind+"."+key) || !(kind.equals("espalda")?p.hasPermission("astral.cosmetico.espalda."+key):ownsHat(p,key))) {
                p.sendMessage("Todavia no desbloqueaste ese cosmetico.");return true;
            }
            p.getPersistentDataContainer().set(selection(kind),PersistentDataType.STRING,key);
        }
        p.saveData();
        hats();
        p.sendMessage(key.equals("quitar")?"Cosmetico quitado. Conservas tu coleccion.":"Cosmetico equipado.");
        return true;
    }

    /** El rayo del datapack debe danar la entidad duena, no la entidad auxiliar
     * de BetterModel. Solo se marca si es el primer impacto antes de una pared. */
    @EventHandler(ignoreCancelled=true)
    public void spellTraceMarker(EntitySpawnEvent event) {
        if(event.getEntity() instanceof Marker && event.getEntity().getScoreboardTags().contains("astral.spell.trace")) spellModelTarget();
    }
    private void spellModelTarget() {
        for(var world:Bukkit.getWorlds()) for(var e:world.getEntities())
            if(e.getScoreboardTags().contains("astral.spell.model")) e.removeScoreboardTag("astral.spell.model");
        if(!Bukkit.getPluginManager().isPluginEnabled("BetterModel"))return;
        for(Player caster:Bukkit.getOnlinePlayers()) {
            if(!caster.getScoreboardTags().contains("astral.caster"))continue;
            var eye=caster.getEyeLocation();var direction=eye.getDirection();
            double nearest=25; LivingEntity chosen=null;
            var wall=eye.getWorld().rayTraceBlocks(eye,direction,25,FluidCollisionMode.NEVER,true);
            if(wall!=null)nearest=wall.getHitPosition().distance(eye.toVector());
            // Los enemigos vanilla delante tambien tapan el rayo.
            for(var entity:eye.getWorld().getLivingEntities()) {
                if(entity==caster || entity instanceof ArmorStand || entity.isInvulnerable() ||
                   entity.getScoreboardTags().contains("astral.pet") || !entity.hasAI())continue;
                if(entity instanceof Player p && (p.getGameMode()==GameMode.CREATIVE || p.getGameMode()==GameMode.SPECTATOR))continue;
                var registry=BetterModel.registryOrNull(entity.getUniqueId());
                var boxes=new ArrayList<org.bukkit.util.BoundingBox>();
                boxes.add(entity.getBoundingBox());
                boolean modeled=false;
                if(registry!=null)for(var tracker:registry.trackers()) {
                    var bone=tracker.bone("b_astral_hitbox");
                    if(bone==null || bone.getHitBox()==null)continue;
                    var physical=Bukkit.getEntity(bone.getHitBox().uuid());
                    if(physical!=null) {boxes.add(physical.getBoundingBox());modeled=true;}
                }
                for(var box:boxes) {
                    var hit=box.clone().expand(.45).rayTrace(eye.toVector(),direction,25);
                    if(hit==null)continue;
                    double distance=hit.getHitPosition().distance(eye.toVector());
                    if(distance<nearest) {nearest=distance;chosen=modeled?entity:null;}
                }
            }
            if(chosen!=null)chosen.addScoreboardTag("astral.spell.model");
        }
    }
    // 23/11/2026: la skin ya no se vuelve a aplicar al morir ni al cambiar de mundo (SkinsRestorer la refresca
    // con un respawn falso y el cliente recargaba todos los chunks). Solo al entrar y al cargar el pack.
    private void removeCosmetics(UUID id) {
        if(hats.remove(id)) {
            Player p=Bukkit.getPlayer(id);
            if(p!=null)showHead(p,p.getInventory().getHelmet());
        }
    }
    @EventHandler public void leaveCosmetics(PlayerQuitEvent e) { skinsApplied.remove(e.getPlayer().getUniqueId()); removeCosmetics(e.getPlayer().getUniqueId()); }
    @EventHandler public void deathCosmetics(PlayerDeathEvent e) { removeCosmetics(e.getEntity().getUniqueId()); }
    @EventHandler(ignoreCancelled=true, priority=EventPriority.MONITOR)
    public void teleportCosmetics(PlayerTeleportEvent e) {
        if(e.getTo()!=null && !e.getFrom().getWorld().equals(e.getTo().getWorld()))
            removeCosmetics(e.getPlayer().getUniqueId());
    }
    @EventHandler public void changedCosmeticWorld(PlayerChangedWorldEvent e) { removeCosmetics(e.getPlayer().getUniqueId()); }
    private boolean ownsHat(Player p,String key) {
        return p.hasPermission("astral.cosmetico.sombrero."+key)
            || (key.equals("carnivora") && p.hasPermission("astral.cosmetico.alas.carnivora"))
            || (key.equals("diablo") && p.hasPermission("astral.cosmetico.alas.asura"));
    }
    private void showHead(Player p,ItemStack item) {
        ItemStack visual=item==null?new ItemStack(Material.AIR):item;
        // Nunca al propio jugador: el paquete de equipo le pondria el gorro en su casilla de casco
        // (pedido del dueno 13/11: el gorro solo se ve en el personaje y se quita desde /cosmeticos).
        for(Player viewer:p.getWorld().getPlayers())if(viewer!=p && viewer.canSee(p))
            viewer.sendEquipmentChange(p,EquipmentSlot.HEAD,visual);
    }
    // Sombrero sobre el casco (13/11): el casco PUESTO pasa a dibujar el sombrero en la cabeza (definicion
    // astral:cosmeticos/casco_<sombrero> del pack, sombreros_casco.py) y sin la armadura (equippable sin asset).
    // En la casilla, la mano o el suelo sigue viendose el casco (custom_model_data con su modelo original),
    // conserva atributos y Defensa. Se guarda el casco original entero y se devuelve apenas sale de la cabeza.
    private NamespacedKey hatOriginal() { return new NamespacedKey(this,"hat_original"); }
    private NamespacedKey hatWorn() { return new NamespacedKey(this,"hat_worn"); }
    private boolean hatHelmet(ItemStack item) {
        if(wearsHat(item)) return true;
        if(item==null || item.getType().isAir() || !item.hasItemMeta()) return item!=null && item.getType().name().endsWith("_HELMET");
        var model=item.getItemMeta().getItemModel();
        if(model==null) return item.getType().name().endsWith("_HELMET");
        return model.getNamespace().equals("astral") && model.getKey().endsWith("_helmet") && !model.getKey().contains("/");
    }
    private boolean wearsHat(ItemStack item) {
        return item!=null && item.hasItemMeta() && item.getItemMeta().getPersistentDataContainer().has(hatOriginal(),PersistentDataType.BYTE_ARRAY);
    }
    private ItemStack restoreHat(ItemStack item) {
        if(!wearsHat(item)) return item;
        ItemStack original=ItemStack.deserializeBytes(item.getItemMeta().getPersistentDataContainer().get(hatOriginal(),PersistentDataType.BYTE_ARRAY));
        // El desgaste mientras estuvo puesto se conserva.
        if(item.getItemMeta() instanceof org.bukkit.inventory.meta.Damageable worn && original.getItemMeta() instanceof org.bukkit.inventory.meta.Damageable back) {
            back.setDamage(worn.getDamage()); original.setItemMeta(back);
        }
        original.setAmount(item.getAmount());
        return original;
    }
    private ItemStack wearHat(ItemStack helmet,String key) {
        ItemStack original=restoreHat(helmet);
        ItemStack worn=original.clone(); var meta=worn.getItemMeta();
        NamespacedKey model=meta.getItemModel()!=null?meta.getItemModel():original.getType().getKey();
        meta.setItemModel(new NamespacedKey("astral","cosmeticos/casco_"+key));
        var cmd=meta.getCustomModelDataComponent(); cmd.setStrings(List.of(model.toString())); meta.setCustomModelDataComponent(cmd);
        var equip=meta.getEquippable(); equip.setModel(null); meta.setEquippable(equip);
        meta.getPersistentDataContainer().set(hatOriginal(),PersistentDataType.BYTE_ARRAY,original.serializeAsBytes());
        meta.getPersistentDataContainer().set(hatWorn(),PersistentDataType.STRING,key);
        worn.setItemMeta(meta);
        return worn;
    }
    private void restoreHelmet(Player p) {
        ItemStack helmet=p.getInventory().getHelmet();
        if(wearsHat(helmet)) p.getInventory().setHelmet(restoreHat(helmet));
        else if(hatOnly(helmet)) p.getInventory().setHelmet(null);
    }
    // Sin casco (13/11): un objeto propio en la casilla de la cabeza dibuja el sombrero; en el inventario no se
    // ve (definicion astral:cosmeticos/solo_<sombrero>) y nunca sale de la cabeza.
    private NamespacedKey hatOnlyKey() { return new NamespacedKey(this,"hat_only"); }
    private boolean hatOnly(ItemStack item) {
        return item!=null && item.hasItemMeta() && item.getItemMeta().getPersistentDataContainer().has(hatOnlyKey(),PersistentDataType.STRING);
    }
    private ItemStack hatOnlyItem(String key) {
        ItemStack item=new ItemStack(Material.PAPER);var meta=item.getItemMeta();
        meta.setItemModel(new NamespacedKey("astral","cosmeticos/solo_"+key));
        meta.setHideTooltip(true); meta.setMaxStackSize(1);
        meta.getPersistentDataContainer().set(hatOnlyKey(),PersistentDataType.STRING,key);
        item.setItemMeta(meta);return item;
    }
    // Ponerse un casco con clic derecho: primero se libera la cabeza.
    @EventHandler(priority=EventPriority.LOWEST)
    public void hatEquipByHand(org.bukkit.event.player.PlayerInteractEvent e) {
        var item=e.getItem();
        if(item!=null && item.hasItemMeta() && item.getItemMeta().hasEquippable() && item.getItemMeta().getEquippable().getSlot()==EquipmentSlot.HEAD
            && hatOnly(e.getPlayer().getInventory().getHelmet())) e.getPlayer().getInventory().setHelmet(null);
        else if(item!=null && item.getType().name().endsWith("_HELMET") && hatOnly(e.getPlayer().getInventory().getHelmet()))
            e.getPlayer().getInventory().setHelmet(null);
    }
    private void restoreStrays(Player p) {
        var inv=p.getInventory();
        ItemStack[] items=inv.getStorageContents();
        for(int i=0;i<items.length;i++) if(wearsHat(items[i])) inv.setItem(i,restoreHat(items[i]));
        for(int i=0;i<items.length;i++) if(hatOnly(items[i])) inv.setItem(i,null);
        if(wearsHat(inv.getItemInOffHand())) inv.setItemInOffHand(restoreHat(inv.getItemInOffHand()));
        if(hatOnly(inv.getItemInOffHand())) inv.setItemInOffHand(null);
        if(wearsHat(p.getItemOnCursor())) p.setItemOnCursor(restoreHat(p.getItemOnCursor()));
        if(hatOnly(p.getItemOnCursor())) p.setItemOnCursor(null);
    }
    // Antes de cualquier movimiento de inventario, el casco vuelve a ser el original; si sigue en la cabeza,
    // hats() lo vuelve a vestir en el proximo ciclo. Asi nunca sale un casco cambiado de la cabeza.
    @EventHandler(priority=EventPriority.LOWEST)
    public void hatClick(InventoryClickEvent e) {
        if(e.getWhoClicked() instanceof Player p) { restoreHelmet(p); restoreStrays(p); }
        if(wearsHat(e.getCurrentItem())) e.setCurrentItem(restoreHat(e.getCurrentItem()));
        if(hatOnly(e.getCurrentItem())) e.setCurrentItem(null);
    }
    @EventHandler(priority=EventPriority.LOWEST)
    public void hatDrag(InventoryDragEvent e) { if(e.getWhoClicked() instanceof Player p) { restoreHelmet(p); restoreStrays(p); } }
    @EventHandler(priority=EventPriority.LOWEST)
    public void hatDrop(PlayerDropItemEvent e) {
        var item=e.getItemDrop().getItemStack();
        if(wearsHat(item)) e.getItemDrop().setItemStack(restoreHat(item));
        if(hatOnly(item)) e.getItemDrop().remove();
    }
    @EventHandler(priority=EventPriority.LOWEST)
    public void hatDeath(PlayerDeathEvent e) {
        e.getDrops().replaceAll(this::restoreHat);
        e.getDrops().removeIf(this::hatOnly);
        restoreHelmet(e.getEntity());
    }
    @EventHandler(priority=EventPriority.LOWEST)
    public void hatQuit(PlayerQuitEvent e) { restoreHelmet(e.getPlayer()); restoreStrays(e.getPlayer()); }
    private void hats() {
        Set<UUID> active=new HashSet<>();
        for(Player p:Bukkit.getOnlinePlayers()) {
            p.getPersistentDataContainer().remove(selection("alas"));
            restoreStrays(p);
            ItemStack helmet=p.getInventory().getHelmet();
            ItemStack item=selected(p,"sombrero");
            String key=item==null?null:p.getPersistentDataContainer().get(selection("sombrero"),PersistentDataType.STRING);
            boolean on=item!=null && authenticated(p) && !p.isDead() && !p.isInvisible() && p.getGameMode()!=GameMode.SPECTATOR;
            if(on && hatHelmet(helmet) && helmet!=null && !helmet.getType().isAir()) {
                // Casco real con el sombrero: lo ven todos, tambien el propio jugador en F5.
                String current=wearsHat(helmet)?helmet.getItemMeta().getPersistentDataContainer().get(hatWorn(),PersistentDataType.STRING):null;
                if(!key.equals(current)) p.getInventory().setHelmet(wearHat(helmet,key));
                continue;
            }
            if(wearsHat(helmet)) p.getInventory().setHelmet(restoreHat(helmet));
            boolean empty=helmet==null || helmet.getType().isAir();
            // 15/11: ya no se pone un objeto en la casilla de la cabeza sin casco (bloqueaba ponerse el casco,
            // sobre todo en creativo). Los que quedaron se borran; sin casco el sombrero se ve solo a los demas.
            if(hatOnly(helmet)) { p.getInventory().setHelmet(null); empty=true; }
            if(!on)continue;
            // Casco raro (calabaza, cabeza...): el sombrero se muestra a los demas como equipo visual.
            active.add(p.getUniqueId()); showHead(p,item);
        }
        for(UUID id:hats)if(!active.contains(id)) {
            Player p=Bukkit.getPlayer(id);if(p!=null)showHead(p,p.getInventory().getHelmet());
        }
        hats.clear(); hats.addAll(active);
    }
    public void onEnable() {
        new AstralSpell(this); // la Gomera es plugin aparte desde 26/11 (gomera.py)
        gacha=new AstralGacha(this);
        mounts=new AstralMounts(this);
        merchant=new AstralMerchant(this);
        loadConsumables();
        getServer().getScheduler().runTaskTimer(this,()->Bukkit.getOnlinePlayers().forEach(p->{updateLuck(p);backpackModels(p);}),1,20);
        saved = new NamespacedKey(this,"item"); display = new NamespacedKey(this,"display");
        for (Player p : Bukkit.getOnlinePlayers()) vidaEnBarra(p);
        saveDefaultConfig();
        // Integrar solo el catalogo nuevo; conservar configuracion NPC del servidor.
        try(var in=getResource("config.yml")) {
            var defaults=org.bukkit.configuration.file.YamlConfiguration.loadConfiguration(new java.io.InputStreamReader(in,java.nio.charset.StandardCharsets.UTF_8));
            getConfig().set("cosmetics.alas",null);
            var catalog=defaults.getConfigurationSection("cosmetics");
            for(String key:catalog.getKeys(true))if(!catalog.isConfigurationSection(key))getConfig().set("cosmetics."+key,catalog.get(key));
            if(!getConfig().contains("gacha-filtro-publico"))getConfig().set("gacha-filtro-publico",defaults.getBoolean("gacha-filtro-publico",false));
            if(!getConfig().contains("gacha-filtro-probadores"))getConfig().set("gacha-filtro-probadores",defaults.getStringList("gacha-filtro-probadores"));
            saveConfig();
        } catch(java.io.IOException ex) { throw new IllegalStateException(ex); }
        getServer().getPluginManager().registerEvents(this,this);
        getServer().getScheduler().runTask(this,this::loadTableRecipes);
        getServer().getScheduler().runTaskTimer(this,this::discoverTableRecipes,20,20);
        getServer().getScheduler().runTaskTimer(this,this::hats,1,2);
        getServer().getScheduler().runTaskTimer(this,this::loginSkins,20,20);
        getServer().getScheduler().runTaskTimer(this,this::plants,400,400);
        getServer().getScheduler().runTaskTimer(this,this::npcs,40,20);
        getServer().getScheduler().runTaskTimer(this,this::modelNames,45,20);
        getServer().getScheduler().runTaskTimer(this,this::separateMobs,50,4);
        getServer().getScheduler().runTask(this,()->Bukkit.getWorlds().forEach(w->Arrays.stream(w.getLoadedChunks()).forEach(this::repairPlush)));
        getLogger().info("Tanda 4b: peluches, gorros, plantas y mena exterior. WorldGuard obligatorio para construir.");
    }
    public void onDisable() { if(merchant!=null)merchant.close(); tableRecipes.keySet().forEach(Bukkit::removeRecipe); tableRecipes.clear();
        for(UUID id:new HashSet<>(hats))removeCosmetics(id);
        for(Player p:Bukkit.getOnlinePlayers()) { restoreHelmet(p); restoreStrays(p); } }
    private String id(ItemStack item) {
        if(item == null || !item.hasItemMeta()) return "";
        NamespacedKey key = item.getItemMeta().getItemModel();
        return key != null && key.getNamespace().equals("astral") ? key.getKey() : "";
    }
    // API oficial WorldGuard; reflexion mantiene el jar independiente de sus binarios.
    // Si falta WG o cambia su API, construir/recoger queda bloqueado, sin bypass.
    private boolean build(Player p, Location loc) {
        try {
            Object wgPlugin = getServer().getPluginManager().getPlugin("WorldGuard");
            if(wgPlugin == null) return false;
            ClassLoader loader = wgPlugin.getClass().getClassLoader();
            Class<?> wg = Class.forName("com.sk89q.worldguard.WorldGuard",true,loader);
            Object instance = wg.getMethod("getInstance").invoke(null);
            Object platform = wg.getMethod("getPlatform").invoke(instance);
            Object container = platform.getClass().getMethod("getRegionContainer").invoke(platform);
            Object query = container.getClass().getMethod("createQuery").invoke(container);
            Class<?> adapter = Class.forName("com.sk89q.worldedit.bukkit.BukkitAdapter",true,loader);
            Object location = adapter.getMethod("adapt",Location.class).invoke(null,loc);
            Object player = wgPlugin.getClass().getMethod("wrapPlayer",Player.class).invoke(wgPlugin,p);
            Object sessions = platform.getClass().getMethod("getSessionManager").invoke(platform);
            Object world = adapter.getMethod("adapt",World.class).invoke(null,loc.getWorld());
            for(var m:sessions.getClass().getMethods()) if(m.getName().equals("hasBypass") && m.getParameterCount()==2)
                if((boolean)m.invoke(sessions,player,world)) return true;
            Class<?> flag = Class.forName("com.sk89q.worldguard.protection.flags.StateFlag",true,loader);
            Object flags = Array.newInstance(flag,0);
            for(var m:query.getClass().getMethods()) if(m.getName().equals("testBuild") && m.getParameterCount()==3 && m.getParameterTypes()[2].isArray())
                return (boolean)m.invoke(query,location,player,flags);
        } catch(ReflectiveOperationException ex) { getLogger().warning("WorldGuard: no se pudo consultar build: " + ex.getClass().getSimpleName()); }
        return false;
    }
    @EventHandler(priority=EventPriority.HIGHEST)
    public void place(PlayerInteractEvent e) {
        if(e.getAction()!=Action.RIGHT_CLICK_BLOCK || e.getHand()!=EquipmentSlot.HAND) return;
        String id = id(e.getItem());
        if(!id.startsWith("peluche_") || !PLUSH.contains(id.substring(8))) return;
        Player p = e.getPlayer();
        if(p.getWorld().getName().equals("lobby")) { e.setCancelled(true); p.sendMessage("Aca no se pueden poner peluches"); return; }
        // No ignorar DENY ajenos: puede ser una proteccion de Bolt u otro plugin.
        if(e.useInteractedBlock()==Event.Result.DENY || e.useItemInHand()==Event.Result.DENY) {
            p.sendMessage("Aca no se pueden poner peluches: otro plugin bloqueo el clic."); return;
        }
        e.setCancelled(true);
        Block support = e.getClickedBlock();
        if(e.getBlockFace()!=BlockFace.UP) support=support.getRelative(e.getBlockFace()).getRelative(BlockFace.DOWN);
        var shape=support.getCollisionShape().getBoundingBoxes();
        if(shape.isEmpty()) { p.sendMessage("El peluche necesita una superficie firme."); return; }
        double top=shape.stream().filter(b->b.getMinX()<=.5 && b.getMaxX()>=.5 && b.getMinZ()<=.5 && b.getMaxZ()>=.5)
            .mapToDouble(b->b.getMaxY()).max().orElse(0);
        if(top<=0) { p.sendMessage("El peluche necesita apoyo en el centro del bloque."); return; }
        Location loc=support.getLocation().add(.5,top,.5);
        loc.setYaw((float)Math.toDegrees(Math.atan2(p.getX()-loc.getX(),loc.getZ()-p.getZ())));
        if(!build(p,support.getLocation()) || !build(p,loc)) { p.sendMessage("Aca no se pueden poner peluches: no tenes permiso para construir."); return; }
        var occupied=new org.bukkit.util.BoundingBox(loc.getX()-.4,loc.getY()+.01,loc.getZ()-.4,loc.getX()+.4,loc.getY()+.9,loc.getZ()+.4);
        for(int y=loc.getBlockY();y<=Math.floor(loc.getY()+.9);y++) {
            Block b=loc.getWorld().getBlockAt(loc.getBlockX(),y,loc.getBlockZ());
            for(var part:b.getCollisionShape().getBoundingBoxes())
                if(part.clone().shift(b.getX(),b.getY(),b.getZ()).overlaps(occupied)) { p.sendMessage("No hay espacio libre para el peluche."); return; }
        }
        if(!loc.getWorld().getNearbyEntities(loc,.8,1,.8,x->x instanceof Interaction).isEmpty()) { p.sendMessage("Ya hay un peluche demasiado cerca."); return; }
        ItemStack item = e.getItem().clone(); item.setAmount(1);
        ItemDisplay visual = null; Interaction hitbox = null;
        try {
            visual = loc.getWorld().spawn(loc,ItemDisplay.class); visual.setItemStack(item); visual.setInvulnerable(true);
            hitbox = loc.getWorld().spawn(loc,Interaction.class); hitbox.setInteractionWidth(.85f); hitbox.setInteractionHeight(.9f); hitbox.setResponsive(true);
            hitbox.getPersistentDataContainer().set(saved,PersistentDataType.BYTE_ARRAY,item.serializeAsBytes());
            hitbox.getPersistentDataContainer().set(display,PersistentDataType.STRING,visual.getUniqueId().toString());
            upright(visual,hitbox,id.substring(8));
            // Siempre consumir, incluso creativo: recoger devuelve exactamente esa unidad.
            p.getInventory().getItemInMainHand().subtract(1);
        } catch(RuntimeException ex) {
            if(visual!=null) visual.remove(); if(hitbox!=null) hitbox.remove(); throw ex;
        }
    }
    // Medidas normalizadas de los seis modelos. NONE evita el fixed=-90 del pack.
    // s, offset XYZ, alto: la dimension mayor mide .8 bloques, base Y=0.
    private static final Map<String,float[]> PLUSH_LAYOUT=Map.of(
        "alex",new float[]{.9423214f,0,.4711607f,.0249853f,.8f},
        "steve",new float[]{.9423214f,0,.4711607f,.0249853f,.8f},
        "creaking",new float[]{.6167065f,-.0054479f,.328266f,.0114544f,.8f},
        "ocelot",new float[]{.9630682f,0,.4825072f,-.0242436f,.7596946f},
        "tropical_fish",new float[]{1.3099642f,-.0409053f,.3888956f,-.5731094f,.8f},
        "zombie_horse",new float[]{.7000782f,0,.3534775f,.0301098f,.5549313f});
    private void upright(ItemDisplay visual,Interaction hitbox,String id) {
        float[] v=PLUSH_LAYOUT.get(id); if(v==null)return;
        visual.setItemDisplayTransform(ItemDisplay.ItemDisplayTransform.NONE);
        // El pez esta acostado en el JSON original: su cara superior pasa al frente.
        Quaternionf rotation=new Quaternionf().rotationX(id.equals("tropical_fish")?-(float)Math.PI/2:0);
        visual.setTransformation(new Transformation(new Vector3f(v[1],v[2],v[3]),rotation,new Vector3f(v[0]),new Quaternionf()));
        hitbox.setInteractionWidth(1.14f); // diagonal .8 x .8, cubre cualquier yaw
        hitbox.setInteractionHeight(v[4]);
        hitbox.addScoreboardTag("astral.plush.upright.v2");
    }
    private void repairPlush(Chunk chunk) {
        for(Entity e:chunk.getEntities()) {
            if(!(e instanceof Interaction h) || h.getScoreboardTags().contains("astral.plush.upright.v2"))continue;
            String uuid=h.getPersistentDataContainer().get(display,PersistentDataType.STRING);
            if(uuid==null || !h.getPersistentDataContainer().has(saved,PersistentDataType.BYTE_ARRAY))continue;
            Entity linked=Bukkit.getEntity(UUID.fromString(uuid));
            if(!(linked instanceof ItemDisplay d))continue;
            String iid=id(d.getItemStack());if(!iid.startsWith("peluche_"))continue;
            Location loc=d.getLocation();loc.setPitch(0);loc.setYaw(loc.getYaw()+180);d.teleport(loc);
            upright(d,h,iid.substring(8));
        }
    }
    @EventHandler public void loadPlush(ChunkLoadEvent e) {
        getServer().getScheduler().runTask(this,()->{if(e.getChunk().isLoaded())repairPlush(e.getChunk());});
    }
    @EventHandler(priority=EventPriority.HIGHEST)
    public void collect(PrePlayerAttackEntityEvent e) {
        // Interaction puede llegar cancelada por defecto (willAttack=false).
        // Con ataques normales respetar cancelaciones de otros plugins.
        if(e.willAttack() && e.isCancelled()) return;
        Entity entity = e.getAttacked();
        byte[] bytes = entity.getPersistentDataContainer().get(saved,PersistentDataType.BYTE_ARRAY);
        if(bytes==null) return;
        e.setCancelled(true);
        Player p = e.getPlayer();
        if(entity.getLocation().distanceSquared(p.getLocation())>36 || !build(p,entity.getLocation())) { p.sendMessage("Aca no podes recoger peluches."); return; }
        ItemStack item = ItemStack.deserializeBytes(bytes);
        String uuid = entity.getPersistentDataContainer().get(display,PersistentDataType.STRING);
        // Retirar el derecho a devolver antes de emitir items: dos clics nunca cobran dos veces.
        entity.getPersistentDataContainer().remove(saved);
        entity.remove();
        if(uuid!=null) { Entity visual=Bukkit.getEntity(UUID.fromString(uuid)); if(visual!=null) visual.remove(); }
        for(ItemStack overflow:p.getInventory().addItem(item).values()) p.getWorld().dropItemNaturally(p.getLocation(),overflow);
    }
    private void npcs() {
        if(!getServer().getPluginManager().isPluginEnabled("MythicMobs") || !getServer().getPluginManager().isPluginEnabled("BetterModel")) return;
        var models=getConfig().getConfigurationSection("npc-models");
        if(models==null) return;
        for(var mob:MythicBukkit.inst().getMobManager().getActiveMobs()) {
            String mid=mob.getType().getInternalName(), model=models.getString(mid);
            if(model==null) continue;
            Entity entity=mob.getEntity().getBukkitEntity();
            if(!entity.isValid() || entity.isDead()) continue;
            if(mid.endsWith("_guia")) {
                Player nearest=entity.getWorld().getPlayers().stream().filter(p->p.getGameMode()!=GameMode.SPECTATOR && p.getLocation().distanceSquared(entity.getLocation())<1024)
                    .min(java.util.Comparator.comparingDouble(p->p.getLocation().distanceSquared(entity.getLocation()))).orElse(null);
                if(nearest!=null) { Location l=entity.getLocation();l.setDirection(nearest.getLocation().subtract(l).toVector());entity.setRotation(l.getYaw(),0); }
            }
            var renderer=BetterModel.modelOrNull(model);
            if(renderer==null) continue; // BetterModel puede seguir armando su catalogo.
            var registry=BetterModel.registryOrNull(entity.getUniqueId());
            if(registry==null || registry.tracker(model)==null) {
                if(registry!=null) registry.close(); // Reemplazar un tracker obsoleto, nunca apilar modelos.
                MythicBukkit.inst().getAPIHelper().castSkill(entity, getConfig().getString("npc-skills."+mid));
            }
            registry=BetterModel.registryOrNull(entity.getUniqueId());
            if(registry==null) continue;
            var tracker=registry.tracker(model);
            if(tracker==null) continue;
            boolean lobbySign=Set.of("astral_npc_venta","astral_npc_bazar","astral_npc_tienda").contains(mid);
            boolean visible=!lobbySign && !getConfig().getStringList("hidden-npcs").contains(mid);
            if(lobbySign)entity.setCustomNameVisible(false);
            for(var bone:tracker.bones()) if(bone.getNametag()!=null) {
                // BetterModel usa su propio flag, separado de CustomNameVisible de Bukkit.
                bone.getNametag().alwaysVisible(visible);
                if(!visible) bone.getNametag().component(net.kyori.adventure.text.Component.empty());
            }
        }
    }
    // Armaduras Astral: dan la barra de armadura vanilla completa (3/8/6/3) solo como indicador.
    // La proteccion real es la DEFENSA de escala.py (astral_gameplay.sk), asi que la reduccion
    // vanilla por armadura se anula en los jugadores.
    @SuppressWarnings("deprecation")
    @EventHandler(ignoreCancelled=true, priority=EventPriority.HIGHEST)
    public void armorBarOnly(EntityDamageEvent e) {
        if(!(e.getEntity() instanceof Player p) || !e.isApplicable(EntityDamageEvent.DamageModifier.ARMOR)) return;
        var armor=p.getAttribute(org.bukkit.attribute.Attribute.ARMOR);
        if(armor==null) return;
        double bar=0;
        for(var mod:armor.getModifiers()) if(mod.getKey().getKey().endsWith(".barra")) bar+=mod.getAmount();
        if(bar<=0) return;
        // Misma formula vanilla, pero sin la parte de la barra: otros bonus de armadura siguen protegiendo.
        double a=Math.max(0,armor.getValue()-bar), d=e.getDamage(EntityDamageEvent.DamageModifier.BASE);
        var tough=p.getAttribute(org.bukkit.attribute.Attribute.ARMOR_TOUGHNESS);
        double t=tough==null?0:tough.getValue();
        double reduction=Math.min(20,Math.max(a/5,a-d/(2+t/4)))/25;
        e.setDamage(EntityDamageEvent.DamageModifier.ARMOR,-d*reduction);
    }
    // Mobs con modelo 3D: BetterModel oculta la entidad base y con ella su nombre ("[T3] Zombi ❤ 11.500").
    // El hueso mtag_nombre de cada modelo muestra el mismo texto, actualizado cada segundo.
    private void modelNames() {
        if(!getServer().getPluginManager().isPluginEnabled("BetterModel")) return;
        for(var registry:kr.toxicity.model.api.tracker.EntityTrackerRegistry.registries()) {
            Entity entity=Bukkit.getEntity(registry.uuid());
            if(!(entity instanceof LivingEntity) || entity instanceof Player || entity instanceof Villager) continue;
            var name=entity.customName();
            boolean visible=name!=null && entity.isCustomNameVisible() && !entity.isDead();
            for(var tracker:registry.trackers()) for(var bone:tracker.bones()) if(bone.getNametag()!=null) {
                bone.getNametag().alwaysVisible(visible);
                bone.getNametag().component(visible?name:net.kyori.adventure.text.Component.empty());
            }
        }
    }
    // Los mobs no se pelean entre ellos, solo atacan a jugadores (13/11: en el Santuario el Coloso y el Chaman
    // se golpeaban). Los lobos domesticados de un jugador siguen pudiendo pelear.
    private static boolean wildMob(Entity e) {
        return e instanceof Mob && !(e instanceof Tameable t && t.isTamed());
    }
    /** La invocacion es aliada del jugador, pero su cuerpo sigue siendo un Mob vanilla.
     * Solo ella puede intercambiar golpes con enemigos; mascotas/NPC y el resto de mobs conservan la proteccion. */
    private static boolean summonCombat(Entity a, Entity b) {
        if(a==null || b==null)return false;
        boolean invA=a.getScoreboardTags().contains("astral.invocacion");
        boolean invB=b.getScoreboardTags().contains("astral.invocacion");
        if(invA==invB)return false;
        Entity rival=invA?b:a;
        if(!(rival instanceof Mob) || rival instanceof Tameable t && t.isTamed())return false;
        var tags=rival.getScoreboardTags();
        if(tags.stream().anyMatch(t->t.equals("astral.pet") || t.startsWith("astral.pet.")
                || t.equals("astral.npc") || t.equals("astral.no_combat_xp")))return false;
        return rival instanceof Enemy || tags.stream().anyMatch(t->t.matches("astral\\.mt(?:[1-9]|10)"));
    }
    @EventHandler(ignoreCancelled=true, priority=EventPriority.HIGH)
    public void noInfighting(EntityDamageByEntityEvent e) {
        Entity attacker=e.getDamager();
        if(attacker instanceof Projectile pr && pr.getShooter() instanceof Entity shooter) attacker=shooter;
        if(summonCombat(attacker,e.getEntity()))return;
        if(wildMob(attacker) && e.getEntity() instanceof LivingEntity && !(e.getEntity() instanceof Player)
            && !(e.getEntity() instanceof ArmorStand)) e.setCancelled(true);
    }
    @EventHandler(ignoreCancelled=true, priority=EventPriority.HIGH)
    public void noInfightingTarget(EntityTargetLivingEntityEvent e) {
        if(summonCombat(e.getEntity(),e.getTarget()))return;
        if(wildMob(e.getEntity()) && e.getTarget()!=null && !(e.getTarget() instanceof Player)) e.setCancelled(true);
    }
    // Colision entre mobs: si dos cajas se meten una en otra, se empujan suave hacia afuera (no se solapan).
    private void separateMobs() {
        Set<Entity> seen=new HashSet<>();
        for(Player p:Bukkit.getOnlinePlayers()) {
            if(p.getGameMode()==GameMode.SPECTATOR) continue;
            for(Entity e:p.getNearbyEntities(24,12,24)) {
                if(!(e instanceof Mob m) || !seen.add(e) || !m.hasAI() || e instanceof Villager || e.isInsideVehicle()
                    || !wildMob(e)) continue;
                var box=e.getBoundingBox();
                for(Entity o:e.getWorld().getNearbyEntities(box,x->x!=e && x instanceof Mob om && om.hasAI() && !(x instanceof Villager) && wildMob(x))) {
                    var other=o.getBoundingBox();
                    double dx=box.getCenterX()-other.getCenterX(), dz=box.getCenterZ()-other.getCenterZ();
                    double dist=Math.sqrt(dx*dx+dz*dz);
                    double overlap=(box.getWidthX()+other.getWidthX())/2-dist;
                    if(overlap<=0.05) continue;
                    if(dist<0.01) { double a=random.nextDouble()*Math.PI*2; dx=Math.cos(a); dz=Math.sin(a); dist=1; }
                    double push=Math.min(0.25,0.06+overlap*0.08);
                    var v=e.getVelocity();
                    e.setVelocity(v.setX(v.getX()+dx/dist*push).setZ(v.getZ()+dz/dist*push));
                }
            }
        }
    }
    private void plants() {
        Set<String> visited=new HashSet<>();
        for(Player p:Bukkit.getOnlinePlayers()) {
            World world=p.getWorld(); if(!world.getName().equals("world") || p.getGameMode()==GameMode.SPECTATOR) continue;
            int x=p.getLocation().getBlockX()+random.nextInt(65)-32, z=p.getLocation().getBlockZ()+random.nextInt(65)-32;
            if(!world.isChunkLoaded(x>>4,z>>4) || !visited.add((x>>4)+","+(z>>4))) continue;
            Block floor=world.getHighestBlockAt(x,z); Location loc=floor.getLocation().add(.5,1,.5);
            int chance=PLANTS.getOrDefault(floor.getBiome().getKey().getKey(),0);
            if(random.nextInt(100)>=chance || !floor.getType().isSolid() || !floor.getRelative(BlockFace.UP).getType().isAir() || loc.distanceSquared(p.getLocation())<256) continue;
            long chunkCount=Arrays.stream(floor.getChunk().getEntities()).filter(e->e.getScoreboardTags().contains("astral.wildplant")).count();
            long zoneCount=world.getNearbyEntities(loc,48,32,48,e->e.getScoreboardTags().contains("astral.wildplant")).size();
            if(chunkCount>=2 || zoneCount>=6 || !build(p,loc)) continue;
            Bukkit.dispatchCommand(Bukkit.getConsoleSender(),"mm mobs spawn astral_planta_salvaje 1 world,"+loc.getX()+","+loc.getY()+","+loc.getZ());
        }
    }
    private boolean ore(Block b) { return b.getBlockData() instanceof NoteBlock n && n.getNote().getId()==24 && n.getInstrument()==Instrument.BANJO; }
    @EventHandler public void generate(ChunkLoadEvent e) {
        if(!e.isNewChunk() || e.getWorld().getEnvironment()!=World.Environment.THE_END) return;
        Chunk c=e.getChunk(); int x=c.getX()*16+8,z=c.getZ()*16+8;
        if((long)x*x+(long)z*z<1024L*1024 || random.nextInt(8)!=0) return;
        getServer().getScheduler().runTask(this,()->{
            if(!c.isLoaded()) return;
            int y=30+random.nextInt(46);
            // Feature definida por datapack; no modifica biomas ni archivos de Stellarity.
            Bukkit.dispatchCommand(Bukkit.getConsoleSender(),"execute in "+e.getWorld().getKey()+" run place feature astral:asura_ore "+x+" "+y+" "+z);
        });
    }
    @EventHandler(priority=EventPriority.HIGHEST,ignoreCancelled=true) public void tune(PlayerInteractEvent e) {
        Block b=e.getClickedBlock(); if(b==null) return;
        if(ore(b)) { if(e.getAction()==Action.RIGHT_CLICK_BLOCK || e.getAction()==Action.LEFT_CLICK_BLOCK) e.setUseInteractedBlock(Event.Result.DENY); return; }
        // Reservar nota 24: instrumentos normales conservan notas 0..23.
        if(e.getAction()==Action.RIGHT_CLICK_BLOCK && b.getBlockData() instanceof NoteBlock n && n.getInstrument()==Instrument.BANJO && n.getNote().getId()==23) { n.setNote(new Note(0)); b.setBlockData(n,false); e.setCancelled(true); }
    }
    @EventHandler(priority=EventPriority.HIGHEST,ignoreCancelled=true) public void physics(BlockPhysicsEvent e) {
        Block b=e.getBlock(); if(ore(b)) { e.setCancelled(true); return; }
    }
    @EventHandler(priority=EventPriority.HIGHEST,ignoreCancelled=true) public void play(NotePlayEvent e) { if(ore(e.getBlock())) e.setCancelled(true); }
    @EventHandler(priority=EventPriority.HIGHEST,ignoreCancelled=true) public void breakOre(BlockBreakEvent e) {
        if(!ore(e.getBlock())) return;
        if(!e.getPlayer().getInventory().getItemInMainHand().getType().name().endsWith("_PICKAXE")) e.setDropItems(false);
    }
    @EventHandler(priority=EventPriority.HIGHEST,ignoreCancelled=true) public void piston(BlockPistonExtendEvent e) { if(e.getBlocks().stream().anyMatch(this::ore)) e.setCancelled(true); }
    @EventHandler(priority=EventPriority.HIGHEST,ignoreCancelled=true) public void piston(BlockPistonRetractEvent e) { if(e.getBlocks().stream().anyMatch(this::ore)) e.setCancelled(true); }
    @EventHandler(priority=EventPriority.HIGHEST,ignoreCancelled=true) public void blast(EntityExplodeEvent e) { e.blockList().removeIf(this::ore); }
    @EventHandler(priority=EventPriority.HIGHEST,ignoreCancelled=true) public void blast(BlockExplodeEvent e) { e.blockList().removeIf(this::ore); }
}

