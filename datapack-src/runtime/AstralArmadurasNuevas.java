package astral;

import java.util.*;
import net.kyori.adventure.text.Component;
import org.bukkit.*;
import org.bukkit.attribute.*;
import org.bukkit.command.*;
import org.bukkit.entity.*;
import org.bukkit.event.*;
import org.bukkit.event.entity.*;
import org.bukkit.event.inventory.*;
import org.bukkit.event.player.*;
import org.bukkit.inventory.*;
import org.bukkit.persistence.PersistentDataType;
import org.bukkit.plugin.java.JavaPlugin;
import org.bukkit.potion.*;
import com.destroystokyo.paper.event.player.PlayerArmorChangeEvent;
import dev.aurelium.auraskills.api.AuraSkillsApi;
import dev.aurelium.auraskills.api.trait.Traits;
import dev.aurelium.auraskills.api.trait.TraitModifier;
import dev.aurelium.auraskills.api.util.AuraSkillsModifier;

/** E13: equipo cacheado por E1. Pulso 1 s sólo para portadores; progreso cada 5 s. */
public final class AstralArmadurasNuevas extends JavaPlugin implements Listener {
    static final List<String> IDS=List.of("escarcha","tormenta","paladin_solar","nigromante","reliquia_antigua","golem_hierro","espectro","dragon_estelar");
    static final List<String> PIECES=List.of("helmet","chestplate","leggings","boots");
    AstralSets sets; AstralRaros raros; boolean publico,secondary; int pulses;
    final Map<UUID,State> states=new HashMap<>();
    final Map<UUID,org.bukkit.permissions.PermissionAttachment> access=new HashMap<>();
    final Map<UUID,Long> frozen=new HashMap<>();
    final Map<UUID,UUID> summons=new HashMap<>();
    final Map<UUID,Long> breaths=new HashMap<>();
    static final class State {int hits,kills;long breath,still;Location anchor;boolean hidden,wasInvisible;
        final Map<String,Integer> pieces=new HashMap<>();final Set<UUID> allies=new HashSet<>();}
    static final class View implements InventoryHolder {Inventory inv;public Inventory getInventory(){return inv;}}
    NamespacedKey key(String s){return new NamespacedKey(this,s);}
    public void onEnable(){
        saveDefaultConfig();publico=getConfig().getBoolean("publico",false);
        boolean migrated=false;
        for(String id:IDS){
            String k="items."+id+"_helmet",v=getConfig().getString(k,"");
            if(v.contains("\"asset_id\":\"astral:"+id+"\"")){
                getConfig().set(k,v.replace(",\"asset_id\":\"astral:"+id+"\"",",\"equip_sound\":\"minecraft:item.armor.equip_leather\""));
                migrated=true;
            }
        }
        if(migrated)saveConfig();
        sets=(AstralSets)Bukkit.getPluginManager().getPlugin("AstralSets");raros=(AstralRaros)Bukkit.getPluginManager().getPlugin("AstralRaros");
        for(String id:IDS)sets.registerSpecialArmor(id,"e13_"+id+"_",cfg(id,"name"),cfg(id,"two"),cfg(id,"four"),this::enabled);
        Map<String,Map<String,Integer>> tables=new LinkedHashMap<>();
        for(String id:IDS){String source=cfg(id,"source");int den=getConfig().getInt("sets."+id+".denominator");if(den==0)continue;
            var row=tables.computeIfAbsent(source,k->new LinkedHashMap<>());for(String piece:PIECES)row.put(id+"_"+piece,den);}
        Map<String,Integer> ruins=new LinkedHashMap<>();for(String piece:PIECES)ruins.put("reliquia_antigua_"+piece,getConfig().getInt("ruin-denominator",8));tables.put("ruinas",ruins);
        raros.registerArmorDrops("e13",this::item,this::enabled,tables);
        var collections=(AstralColecciones)Bukkit.getPluginManager().getPlugin("AstralColecciones");
        var origins=getConfig().getConfigurationSection("bestiary");
        for(String id:origins.getKeys(false))collections.registerArmorSource(id,origins.getString(id));
        Bukkit.getPluginManager().registerEvents(this,this);
        Bukkit.getOnlinePlayers().forEach(this::attach);
        Bukkit.getScheduler().runTaskTimer(this,this::pulse,20,20);
    }
    public void onDisable(){
        raros.unregisterArmorDrops("e13");for(String id:IDS)sets.unregisterSpecialArmor(id);
        ((AstralColecciones)Bukkit.getPluginManager().getPlugin("AstralColecciones")).unregisterArmorSources();
        for(Player p:Bukkit.getOnlinePlayers()){saveBreath(p);clear(p);}
        for(UUID id:new ArrayList<>(summons.keySet())){Entity e=Bukkit.getEntity(id);if(e!=null)e.remove();}summons.clear();
        access.forEach((id,a)->{Player p=Bukkit.getPlayer(id);if(p!=null)p.removeAttachment(a);});access.clear();
    }
    String cfg(String id,String field){return getConfig().getString("sets."+id+"."+field,"");}
    boolean owner(Player p){return p.getName().equalsIgnoreCase("ByTrainx")||getConfig().getStringList("owners").contains(p.getUniqueId().toString());}
    public boolean enabled(Player p){return (publico||owner(p))&&!getConfig().getStringList("excluded-worlds").stream().anyMatch(n->p.getWorld().getName().equals(n)||p.getWorld().getKey().getKey().equals(n)||p.getWorld().getName().equals("world_minecraft_"+n));}
    void attach(Player p){breaths.putIfAbsent(p.getUniqueId(),p.getPersistentDataContainer().getOrDefault(key("aliento_hasta"),PersistentDataType.LONG,0L));var a=access.computeIfAbsent(p.getUniqueId(),k->p.addAttachment(this));a.setPermission("astral.armadurasnuevas.ver",enabled(p));refresh(p);}
    void queue(Player p){Bukkit.getScheduler().runTask(this,()->{if(p.isOnline())refresh(p);});}
    void fixHelmets(Player p){
        ItemStack[] all=p.getInventory().getContents();
        boolean changed=false;
        for(int i=0;i<all.length;i++){
            ItemStack it=all[i];
            if(it==null||it.getType()!=Material.LEATHER_HELMET||!it.hasItemMeta())continue;
            var m=it.getItemMeta();String cs=m.getAsComponentString();
            if(!cs.contains("e13_")||!cs.contains("_helmet"))continue;
            if(m.hasEquippable()){var eq=m.getEquippable();if(eq.getModel()!=null){eq.setModel(null);m.setEquippable(eq);it.setItemMeta(m);p.getInventory().setItem(i,it);changed=true;}}
        }
        if(changed)p.updateInventory();
    }
    void refresh(Player p){
        if(enabled(p))fixHelmets(p);
        Map<String,Integer> pieces=new HashMap<>();if(enabled(p))for(String id:IDS){int n=sets.huntPieces(p,id);if(n>0)pieces.put(id,n);}
        State s=states.get(p.getUniqueId());if(pieces.isEmpty()){clear(p);return;}
        if(s==null){s=new State();s.breath=breaths.getOrDefault(p.getUniqueId(),0L);states.put(p.getUniqueId(),s);}if(!s.pieces.equals(pieces)){
            s.hits=0;s.kills=0;s.still=0;s.anchor=null;unhide(p,s);removeAllies(s);s.pieces.clear();s.pieces.putAll(pieces);
        }stats(p);
    }
    void clear(Player p){State s=states.remove(p.getUniqueId());if(s!=null){unhide(p,s);removeAllies(s);}modifier(p,Attribute.MAX_HEALTH,"health",0);modifier(p,Attribute.MOVEMENT_SPEED,"speed",0);mana(p,0);}
    int pieces(Player p,String id){State s=states.get(p.getUniqueId());return enabled(p)&&s!=null?s.pieces.getOrDefault(id,0):0;}
    boolean has(Player p,String id,int n){return pieces(p,id)>=n;}
    int score(Player p,String id,int fallback){var o=Bukkit.getScoreboardManager().getMainScoreboard().getObjective(id);return o==null||!o.getScore(p.getName()).isScoreSet()?fallback:o.getScore(p.getName()).getScore();}
    int tier(Player p){return Math.clamp(score(p,"astral.wt",1),1,10);}
    double sword(Player p){return getConfig().getDouble("damage."+tier(p));}
    int pages(Player p){var pl=Bukkit.getPluginManager().getPlugin("AstralLore");if(pl==null||!pl.isEnabled())return 0;try{return Math.clamp(((Number)pl.getClass().getMethod("pageCount",Player.class).invoke(pl,p)).intValue(),0,40);}catch(ReflectiveOperationException ex){return 0;}}
    double all(Player p){return (has(p,"reliquia_antigua",4)?pages(p):has(p,"reliquia_antigua",2)?Math.min(5,pages(p)*.25):0)+(has(p,"dragon_estelar",4)&&p.getWorld().getEnvironment()==World.Environment.THE_END?10:0);}
    public double bonus(Player p,String stat){return enabled(p)&&Set.of("damage","health","speed","mana","defense").contains(stat)?all(p):0;}
    void modifier(Player p,Attribute attribute,String name,double pct){var a=p.getAttribute(attribute);if(a==null)return;var k=key(name);var old=a.getModifier(k);if(old!=null&&Math.abs(old.getAmount()-pct/100)<1e-9)return;if(old!=null)a.removeModifier(k);if(pct!=0)a.addModifier(new AttributeModifier(k,pct/100,AttributeModifier.Operation.ADD_SCALAR));}
    void mana(Player p,double pct){if(!Bukkit.getPluginManager().isPluginEnabled("AuraSkills"))return;var u=AuraSkillsApi.get().getUser(p.getUniqueId());if(u==null||!u.isLoaded())return;var old=u.getTraitModifiers().get("e13_mana");if(old!=null&&Math.abs(old.value()-pct)<1e-9)return;u.removeTraitModifier("e13_mana");if(pct!=0){var m=new TraitModifier("e13_mana",Traits.MAX_MANA,pct,AuraSkillsModifier.Operation.ADD_PERCENT);m.setNonPersistent();u.addTraitModifier(m);}}
    void stats(Player p){double all=all(p);modifier(p,Attribute.MAX_HEALTH,"health",all);modifier(p,Attribute.MOVEMENT_SPEED,"speed",all+(has(p,"golem_hierro",4)?-15:0)+(has(p,"espectro",2)?5:0));mana(p,all);var a=p.getAttribute(Attribute.MAX_HEALTH);if(!p.isDead()&&p.getHealth()>a.getValue())p.setHealth(a.getValue());}
    @SuppressWarnings("unchecked") List<Player> party(Player p){var pl=Bukkit.getPluginManager().getPlugin("AstralParty");if(pl!=null)try{return (List<Player>)pl.getClass().getMethod("members",Player.class).invoke(pl,p);}catch(ReflectiveOperationException ex){}return List.of(p);}
    boolean near(Player p,Player q,double radius){return p.getWorld().equals(q.getWorld())&&p.getLocation().distanceSquared(q.getLocation())<=radius*radius;}
    double defense(Player p){double value=all(p)+(has(p,"golem_hierro",4)?30:has(p,"golem_hierro",2)?10:0)+(has(p,"escarcha",2)?5:0)+(has(p,"nigromante",2)?5:0)+(has(p,"paladin_solar",2)?5:0);
        // Un aura por party; nunca se acumulan varios paladines.
        for(Player q:party(p))if(enabled(q)&&has(q,"paladin_solar",4)&&near(p,q,16)){value+=10;break;}return value;}
    void heal(Player p,double fraction){if(!enabled(p)||p.isDead())return;double max=p.getAttribute(Attribute.MAX_HEALTH).getValue();p.setHealth(Math.min(max,p.getHealth()+max*fraction));}
    boolean enemy(Entity e){if(!(e instanceof LivingEntity v)||e instanceof Player||v.isDead()||v.isInvulnerable()||e instanceof Tameable t&&t.isTamed())return false;var tags=e.getScoreboardTags();if(tags.stream().anyMatch(x->Set.of("astral.invocacion","astral.pet","astral.mascota","astral.sincombate","astral.no_combat_xp","asw.protected","astral.mercader").contains(x)))return false;return e instanceof Enemy||e instanceof EnderDragon||tags.contains("astral.jefe")||tags.stream().anyMatch(x->x.startsWith("astral.jm")||x.startsWith("astral.mt"));}
    boolean boss(LivingEntity e){return e instanceof EnderDragon||e.getScoreboardTags().stream().anyMatch(t->t.equals("astral.sinestados")||t.equals("astral.jefe")||t.startsWith("astral.jm"));}
    Player attacker(EntityDamageEvent e){Entity a=e.getDamageSource().getCausingEntity();return a instanceof Player p?p:null;}
    void hit(Player p,LivingEntity target,double amount){if(!enemy(target))return;boolean before=secondary;secondary=true;try{target.damage(amount,p);}finally{secondary=before;}}
    List<LivingEntity> nearby(Player p,Location at,int max,double radius){return at.getWorld().getNearbyLivingEntities(at,radius).stream().filter(this::enemy).sorted(Comparator.comparingDouble(e->e.getLocation().distanceSquared(at))).limit(max).toList();}
    @EventHandler(priority=EventPriority.HIGHEST,ignoreCancelled=true) public void damage(EntityDamageByEntityEvent e){
        Entity cause=e.getDamageSource().getCausingEntity();
        if(cause!=null&&summons.containsKey(cause.getUniqueId())){Player owner=Bukkit.getPlayer(summons.get(cause.getUniqueId()));if(owner==null||!enabled(owner)||!enemy(e.getEntity())){e.setCancelled(true);return;}}
        Player p=attacker(e);if(p==null||!enabled(p)||!enemy(e.getEntity()))return;LivingEntity target=(LivingEntity)e.getEntity();
        double mult=1+all(p)/100;if(has(p,"tormenta",2)&&p.getWorld().hasStorm())mult+=.05;
        if(has(p,"dragon_estelar",2)&&p.getWorld().getEnvironment()==World.Environment.THE_END)mult+=.05;
        if(frozen.getOrDefault(target.getUniqueId(),0L)>System.currentTimeMillis()&&has(p,"escarcha",4))mult+=.3;
        State s=states.get(p.getUniqueId());if(!secondary&&s!=null&&s.hidden&&has(p,"espectro",4))mult*=2;
        e.setDamage(e.getDamage()*mult);
    }
    // Sólo efectos de golpes aceptados. Las ondas secundarias no cargan contadores/cura/invisibilidad.
    @EventHandler(priority=EventPriority.MONITOR,ignoreCancelled=true) public void accepted(EntityDamageByEntityEvent e){
        if(secondary||e.getFinalDamage()<=0)return;Player p=attacker(e);if(p==null||!enabled(p)||!enemy(e.getEntity()))return;
        State s=states.get(p.getUniqueId());if(s==null)return;LivingEntity target=(LivingEntity)e.getEntity();s.hits++;
        if(s.hidden){unhide(p,s);s.still=0;s.anchor=null;}
        if(has(p,"escarcha",4)&&s.hits%6==0){frozen.put(target.getUniqueId(),System.currentTimeMillis()+1500);if(!boss(target))target.addPotionEffect(new PotionEffect(PotionEffectType.SLOWNESS,30,10,false,false));}
        if(has(p,"tormenta",4)&&s.hits%5==0){int count=p.getWorld().hasStorm()?6:3;for(LivingEntity v:nearby(p,target.getLocation(),count+1,8))if(v!=target&&count-->0){hit(p,v,sword(p)*.3);fx(p,v.getLocation(),Particle.ELECTRIC_SPARK);}}
        if(has(p,"paladin_solar",4)){Set<Player> group=new HashSet<>(party(p));group.add(p);for(Player q:group)if(near(p,q,16))heal(q,.01);}
        if(has(p,"dragon_estelar",4)&&System.currentTimeMillis()>=s.breath){s.breath=System.currentTimeMillis()+40000;breaths.put(p.getUniqueId(),s.breath);breath(p);}
        for(UUID id:s.allies){Entity a=Bukkit.getEntity(id);if(a instanceof Mob mob)mob.setTarget(target);}
    }
    void breath(Player p){var direction=p.getEyeLocation().getDirection();for(LivingEntity v:nearby(p,p.getLocation(),12,10)){
        var delta=v.getEyeLocation().toVector().subtract(p.getEyeLocation().toVector());if(delta.lengthSquared()<.01||direction.dot(delta.normalize())>=.75)hit(p,v,sword(p)*.8);
    }fx(p,p.getEyeLocation().add(direction.multiply(2)),Particle.DRAGON_BREATH);}
    @EventHandler(priority=EventPriority.HIGHEST,ignoreCancelled=true) public void incoming(EntityDamageEvent e){
        if(!(e.getEntity() instanceof Player p)||!enabled(p)||e.getDamageSource().getCausingEntity() instanceof Player)return;
        double pct=defense(p);if(pct>0){double d=Math.max(0,score(p,"astraldef",0));double existing=AstralAccesorios.externalBonus("AstralCocina",p,"defense")+AstralAccesorios.externalBonus("AstralAccesorios",p,"defense");e.setDamage(e.getDamage()*(100+d*(1+existing/100))/(100+d*(1+(existing+pct)/100)));}
    }
    @EventHandler(priority=EventPriority.MONITOR,ignoreCancelled=true) public void hurt(EntityDamageEvent e){
        if(!(e.getEntity() instanceof Player p)||!enabled(p)||e.getFinalDamage()<=0)return;State s=states.get(p.getUniqueId());if(s!=null){unhide(p,s);s.still=0;s.anchor=null;}
        Entity cause=e.getDamageSource().getCausingEntity();if(has(p,"golem_hierro",4)&&!secondary&&enemy(cause)&&java.util.concurrent.ThreadLocalRandom.current().nextDouble()<.2){double reflected=e.getFinalDamage()*.5;Bukkit.getScheduler().runTask(this,()->{if(p.isOnline()&&has(p,"golem_hierro",4))hit(p,(LivingEntity)cause,reflected);});}
    }
    void fx(Player p,Location at,Particle type){if(score(p,"astral.fx",1)>0&&score(p,"astral.fx.armadura",1)>0){
        if(type==Particle.DRAGON_BREATH)p.spawnParticle(type,at,8,.3,.4,.3,.02,1f);
        else p.spawnParticle(type,at,8,.3,.4,.3,.02);
    }}
    void pulse(){
        pulses++;frozen.entrySet().removeIf(e->e.getValue()<System.currentTimeMillis());
        for(UUID id:new ArrayList<>(states.keySet())){Player p=Bukkit.getPlayer(id);if(p==null)continue;refresh(p);State s=states.get(id);if(s==null)continue;
            s.allies.removeIf(u->{Entity e=Bukkit.getEntity(u);return e==null||!e.isValid();});
            for(UUID ally:s.allies){Entity a=Bukkit.getEntity(ally);if(a instanceof Mob mob){
                if(!mob.getWorld().equals(p.getWorld())||mob.getLocation().distanceSquared(p.getLocation())>24*24){mob.teleport(p.getLocation());mob.setTarget(null);}
                if(!enemy(mob.getTarget())){var targets=nearby(p,p.getLocation(),1,12);if(!targets.isEmpty()&&mob.hasLineOfSight(targets.getFirst()))mob.setTarget(targets.getFirst());}
            }}
            if(has(p,"espectro",4)&&p.isSneaking()&&!p.isDead()){
                Location at=p.getLocation();if(s.anchor==null||!at.getWorld().equals(s.anchor.getWorld())||at.distanceSquared(s.anchor)>.0025){unhide(p,s);s.anchor=at;s.still=System.currentTimeMillis();}
                else if(!s.hidden&&System.currentTimeMillis()-s.still>=2000){s.hidden=true;s.wasInvisible=p.isInvisible();p.setInvisible(true);for(Player q:p.getWorld().getPlayers())if(q!=p)q.hidePlayer(this,p);}
            }else{unhide(p,s);s.anchor=null;s.still=0;}
        }
        if(pulses%5==0)for(UUID id:new ArrayList<>(access.keySet())){Player p=Bukkit.getPlayer(id);if(p!=null&&enabled(p))rewards(p);}
    }
    void unhide(Player p,State s){if(s.hidden){s.hidden=false;p.setInvisible(s.wasInvisible||p.hasPotionEffect(PotionEffectType.INVISIBILITY));for(Player q:Bukkit.getOnlinePlayers())q.showPlayer(this,p);}}
    void removeAllies(State s){for(UUID id:s.allies){Entity e=Bukkit.getEntity(id);if(e!=null)e.remove();summons.remove(id);}s.allies.clear();}
    void summon(Player p,State s){if(s.allies.size()>=3)return;
        Skeleton mob=p.getWorld().spawn(p.getLocation(),Skeleton.class,m->{m.setPersistent(false);m.setRemoveWhenFarAway(true);m.setShouldBurnInDay(false);m.addScoreboardTag("astral.invocacion");m.addScoreboardTag("astral.pet");m.addScoreboardTag("astral.seen");m.setCanPickupItems(false);m.getPersistentDataContainer().set(new NamespacedKey("astral","invocacion_tier"),PersistentDataType.STRING,String.valueOf(tier(p)));m.getAttribute(Attribute.MAX_HEALTH).setBaseValue(getConfig().getDouble("summon_health."+tier(p),20));m.setHealth(m.getAttribute(Attribute.MAX_HEALTH).getValue());m.addScoreboardTag("astral.no_combat_xp");m.addScoreboardTag("clearlag_exclude");m.getPersistentDataContainer().set(new NamespacedKey("astral","invocacion_dueno"),PersistentDataType.STRING,p.getUniqueId().toString());m.getAttribute(Attribute.ATTACK_DAMAGE).setBaseValue(sword(p)*.2);m.getEquipment().setItemInMainHand(new ItemStack(Material.STONE_SWORD));m.getEquipment().setItemInMainHandDropChance(0);});
        s.allies.add(mob.getUniqueId());summons.put(mob.getUniqueId(),p.getUniqueId());if(!publico)for(Player q:mob.getWorld().getPlayers())if(q!=p)q.hideEntity(this,mob);
        Bukkit.getScheduler().runTaskLater(this,()->{mob.remove();s.allies.remove(mob.getUniqueId());summons.remove(mob.getUniqueId());},400);
    }
    @EventHandler(priority=EventPriority.HIGHEST,ignoreCancelled=true) public void target(EntityTargetLivingEntityEvent e){if(summons.containsKey(e.getEntity().getUniqueId())&&!enemy(e.getTarget()))e.setCancelled(true);}
    @EventHandler(priority=EventPriority.MONITOR) public void death(EntityDeathEvent e){
        if(summons.containsKey(e.getEntity().getUniqueId())){e.getDrops().clear();e.setDroppedExp(0);return;}
        Player p=e.getEntity().getKiller();if(p==null||!enabled(p)||!enemy(e.getEntity()))return;State s=states.get(p.getUniqueId());
        if(s!=null&&has(p,"nigromante",4)&&++s.kills%3==0)summon(p,s);
        for(String source:dropSources(p,e.getEntity()))raros.rollArmor(p,"e13",source,e.getEntity().getLocation());
    }
    List<String> dropSources(Player p,LivingEntity victim){
        List<String> sources=new ArrayList<>();String source=source(victim);if(!source.isEmpty())sources.add(source);
        if(p.getWorld().getName().equals("world")&&!boss(victim)){
            if(p.getWorld().hasStorm())sources.add("lluvia");
            long time=p.getWorld().getTime();if(time>=13000&&time<23000)sources.add("noche");
        }return sources;
    }
    String source(LivingEntity e){String id=raros.mobId(e);for(String source:List.of("cumbre","santuario","tumba","end"))if(getConfig().getStringList("sources."+source).contains(id))return source;return "";}
    void rewards(Player p){
        // PDC del jugador sólo en el pulso de progreso; jamás por golpe. Premio por pieza e idempotente.
        for(int n=0;n<4;n++){
            if(pages(p)>=(n+1)*10)reward(p,"reliquia_antigua",n);
            if(AstralColecciones.level(p,"iron")>=List.of(3,5,7,10).get(n))reward(p,"golem_hierro",n);
        }
        for(String ruin:solvedRuins(p)){var k=key("ruina_"+ruin);if(p.getPersistentDataContainer().has(k))continue;
            p.getPersistentDataContainer().set(k,PersistentDataType.BYTE,(byte)1);raros.rollArmor(p,"e13","ruinas",p.getLocation());}
    }
    @SuppressWarnings("unchecked") Set<String> solvedRuins(Player p){var pl=Bukkit.getPluginManager().getPlugin("AstralLore");if(pl==null||!pl.isEnabled())return Set.of();try{return (Set<String>)pl.getClass().getMethod("solvedRuins",Player.class).invoke(pl,p);}catch(ReflectiveOperationException ex){return Set.of();}}
    void reward(Player p,String id,int piece){var k=key("premio_"+id+"_"+piece);if(p.getPersistentDataContainer().has(k)||p.getInventory().firstEmpty()<0)return;ItemStack result=item(id+"_"+PIECES.get(piece));if(result==null)return;p.getInventory().addItem(result);p.getPersistentDataContainer().set(k,PersistentDataType.BYTE,(byte)1);p.sendMessage("§dGanaste una pieza de "+cfg(id,"name")+". Mirá /armadurasnuevas.");}
    public ItemStack item(String id){String text=getConfig().getString("items."+id);return text==null?null:Bukkit.getItemFactory().createItemStack(text);}
    private static final String R_TITLE="\uf700\uf710\uf718\uf702\uf711\uf719\uf712\uf71a\uf702\uf713\uf71b\uf714\uf71c\uf702\uf715\uf71d\uf701";
    ItemStack navBtn(String model,String name,List<String> lore){ItemStack it=new ItemStack(Material.PAPER);var m=it.getItemMeta();var ser=net.kyori.adventure.text.serializer.legacy.LegacyComponentSerializer.legacySection();m.displayName(ser.deserialize(name).decoration(net.kyori.adventure.text.format.TextDecoration.ITALIC,false));m.lore(lore.stream().map(s->ser.deserialize(s).decoration(net.kyori.adventure.text.format.TextDecoration.ITALIC,false)).toList());m.setItemModel(NamespacedKey.fromString(model));it.setItemMeta(m);return it;}
    void open(Player p){View v=new View();v.inv=Bukkit.createInventory(v,54,Component.text(R_TITLE,net.kyori.adventure.text.format.NamedTextColor.WHITE).font(net.kyori.adventure.key.Key.key("astral","r_armaduras_especiales")));
        // Ref 27-armaduras-especiales-v2: 4 sets arriba en filas 0-1 (cols 0..7), separador fila 2, 4 sets abajo en filas 3-4 (cols 0..7), nav fila 5
        for(int n=0;n<IDS.size();n++){String id=IDS.get(n);for(int x=0;x<4;x++){ItemStack it=item(id+"_"+PIECES.get(x));var m=it.getItemMeta();List<Component> ls=new ArrayList<>(m.lore()==null?List.of():m.lore());ls.add(Component.text("Origen: "+cfg(id,"origin")));int den=getConfig().getInt("sets."+id+".denominator");if(den>0)ls.add(Component.text("Cada pieza: 1/"+den+" · suerte: "+String.format(Locale.ROOT,"%.3f%%",raros.chance(p,den)*100)));ls.add(Component.text(cfg(id,"two")));ls.add(Component.text(cfg(id,"four")));m.lore(ls);it.setItemMeta(m);v.inv.setItem((n/4)*27+(n%4)*2+(x/2)*9+(x%2),it);}}
        v.inv.setItem(45,navBtn("astral:ui_r/volver","§e§lVolver",List.of("§7Volver al Menú Astral")));
        v.inv.setItem(49,navBtn("astral:ui_r/tabla_sets","§d§lTabla de Bonus",List.of("§7Ver resumen visual de bonus de los 8 sets.")));
        v.inv.setItem(53,navBtn("astral:ui_r/cerrar","§c§lCerrar",List.of()));
        p.openInventory(v.inv);
    }
    @EventHandler public void click(InventoryClickEvent e){if(e.getView().getTopInventory().getHolder() instanceof View){e.setCancelled(true);if(e.getWhoClicked() instanceof Player p){int raw=e.getRawSlot();if(raw==45){p.closeInventory();p.performCommand("menu");return;}if(raw==49){p.closeInventory();p.performCommand("sets tabla especiales");return;}if(raw==53){p.closeInventory();return;}}}if(e.getWhoClicked() instanceof Player p)queue(p);}
    @EventHandler public void drag(InventoryDragEvent e){if(e.getView().getTopInventory().getHolder() instanceof View)e.setCancelled(true);if(e.getWhoClicked() instanceof Player p)queue(p);}
    @EventHandler public void armor(PlayerArmorChangeEvent e){queue(e.getPlayer());}
    @EventHandler public void join(PlayerJoinEvent e){attach(e.getPlayer());for(UUID id:summons.keySet()){Entity mob=Bukkit.getEntity(id);if(!publico&&mob!=null&&!e.getPlayer().getUniqueId().equals(summons.get(id)))e.getPlayer().hideEntity(this,mob);}for(var entry:states.entrySet()){Player p=Bukkit.getPlayer(entry.getKey());if(p!=null&&entry.getValue().hidden&&p!=e.getPlayer())e.getPlayer().hidePlayer(this,p);}}
    void saveBreath(Player p){p.getPersistentDataContainer().set(key("aliento_hasta"),PersistentDataType.LONG,breaths.getOrDefault(p.getUniqueId(),0L));}
    @EventHandler public void quit(PlayerQuitEvent e){saveBreath(e.getPlayer());clear(e.getPlayer());breaths.remove(e.getPlayer().getUniqueId());access.remove(e.getPlayer().getUniqueId());}
    @EventHandler public void world(PlayerChangedWorldEvent e){clear(e.getPlayer());attach(e.getPlayer());queue(e.getPlayer());}
    @EventHandler public void playerDeath(PlayerDeathEvent e){clear(e.getEntity());}
    @EventHandler public void respawn(PlayerRespawnEvent e){queue(e.getPlayer());}
    @EventHandler public void move(PlayerMoveEvent e){State s=states.get(e.getPlayer().getUniqueId());if(s!=null&&e.hasChangedPosition()){unhide(e.getPlayer(),s);s.anchor=null;s.still=0;}}
    @EventHandler public void sneak(PlayerToggleSneakEvent e){if(!e.isSneaking()){State s=states.get(e.getPlayer().getUniqueId());if(s!=null){unhide(e.getPlayer(),s);s.anchor=null;s.still=0;}}}
    @EventHandler public void commands(PlayerCommandSendEvent e){if(!enabled(e.getPlayer()))e.getCommands().removeIf(s->s.equals("armadurasnuevas")||s.endsWith(":armadurasnuevas"));}
    public boolean onCommand(CommandSender sender,Command c,String label,String[] a){
        if(a.length>0&&a[0].equalsIgnoreCase("publico")){if(!sender.hasPermission("astral.armadurasnuevas.admin"))return true;if(a.length!=2||!Set.of("si","no").contains(a[1])){sender.sendMessage("/armadurasnuevas publico si|no");return true;}publico=a[1].equals("si");getConfig().set("publico",publico);saveConfig();for(Player p:Bukkit.getOnlinePlayers()){sets.refresh(p);attach(p);p.updateCommands();for(UUID id:summons.keySet()){Entity mob=Bukkit.getEntity(id);if(mob!=null){if(publico||p.getUniqueId().equals(summons.get(id)))p.showEntity(this,mob);else p.hideEntity(this,mob);}}if(!enabled(p)&&p.getOpenInventory().getTopInventory().getHolder() instanceof View)p.closeInventory();}sender.sendMessage("Armaduras nuevas público: "+publico);return true;}
        if(!(sender instanceof Player p)||!enabled(p)){sender.sendMessage("Este sistema todavía está en preparación.");return true;}
        if(a.length==3&&a[0].equals("dar")&&sender.hasPermission("astral.armadurasnuevas.admin")){ItemStack it=item(a[1]+"_"+a[2]);if(it!=null&&p.getInventory().firstEmpty()>=0)p.getInventory().addItem(it);return true;}open(p);return true;
    }
}
