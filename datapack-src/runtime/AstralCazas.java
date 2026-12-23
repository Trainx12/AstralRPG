package astral;

import java.io.*;
import java.nio.file.*;
import java.time.*;
import java.time.temporal.TemporalAdjusters;
import java.util.*;
import net.kyori.adventure.text.Component;
import net.kyori.adventure.text.format.NamedTextColor;
import net.kyori.adventure.text.serializer.legacy.LegacyComponentSerializer;
import net.kyori.adventure.bossbar.BossBar;
import net.kyori.adventure.title.Title;
import org.bukkit.*;
import org.bukkit.attribute.Attribute;
import org.bukkit.command.*;
import org.bukkit.configuration.file.YamlConfiguration;
import org.bukkit.entity.*;
import org.bukkit.event.*;
import org.bukkit.event.entity.*;
import org.bukkit.event.player.*;
import org.bukkit.event.inventory.*;
import org.bukkit.event.world.ChunkUnloadEvent;
import org.bukkit.event.world.EntitiesLoadEvent;
import org.bukkit.inventory.*;
import org.bukkit.persistence.PersistentDataType;
import org.bukkit.plugin.java.JavaPlugin;
import org.bukkit.potion.*;
import org.bukkit.util.Vector;
import io.lumine.mythic.bukkit.MythicBukkit;

/** E4: encuentros acotados, un pulso por segundo y tareas sólo para avisos activos. */
public final class AstralCazas extends JavaPlugin implements Listener {
    static final String[] IDS={"colmena","eclipse","brasas","vacio"};
    static final String[] PIECES={"helmet","chestplate","leggings","boots"};
    final Map<UUID,Hunt> hunts=new HashMap<>();
    final Map<UUID,BossBar> shownBars=new HashMap<>();
    final Map<UUID,Set<UUID>> barViewers=new HashMap<>();
    final Map<UUID,org.bukkit.permissions.PermissionAttachment> access=new HashMap<>();
    final Map<UUID,Long> marks=new HashMap<>(),cooldowns=new HashMap<>(),shieldHint=new HashMap<>();
    YamlConfiguration data; boolean publico,healthy=true,extra,dirty;
    long clock;
    static final class Hunt {
        final UUID owner; final String kind; final int level,tier,renac;
        int kills,shield,step,phaseLevel; long born,busy,meleeUntil; int attackToken; UUID boss;
        boolean phase,trial; final Set<UUID> adds=new HashSet<>(); final Set<UUID> fighters=new HashSet<>();
        BossBar bar=BossBar.bossBar(Component.text("Encargo"),0,BossBar.Color.PURPLE,BossBar.Overlay.PROGRESS);
        Hunt(UUID u,String k,int l,int t,int r,int n){owner=u;kind=k;level=l;tier=t;renac=r;kills=n;fighters.add(u);}
    }
    static final class View implements InventoryHolder {
        int level=1; String mode="gremio",kind=""; Inventory inv; public Inventory getInventory(){return inv;}
    }
    NamespacedKey key(String s){return new NamespacedKey(this,s);}
    String path(UUID u){return "players."+u+".";}
    String path(Player p){return path(p.getUniqueId());}
    String cfg(String kind,String field){return getConfig().getString("hunts."+kind+"."+field);}
    @Override public void onEnable(){
        saveDefaultConfig();publico=getConfig().getBoolean("publico",false);
        boolean migrated=false;
        for(String k:IDS){
            String path="armor."+k+".helmet",v=getConfig().getString(path,"");
            if(v.contains("\"asset_id\":\"astral:"+k+"\"")){
                getConfig().set(path,v.replace(",\"asset_id\":\"astral:"+k+"\"",",\"equip_sound\":\"minecraft:item.armor.equip_leather\""));
                migrated=true;
            }
        }
        if(migrated)saveConfig();
        try {data=new YamlConfiguration();File f=new File(getDataFolder(),"data.yml");if(f.exists())data.load(f);}
        catch(Exception ex){healthy=false;getLogger().severe("Datos de cazas inválidos: no se sobrescriben. "+ex.getMessage());}
        var sets=(AstralSets)Bukkit.getPluginManager().getPlugin("AstralSets");
        for(String k:IDS){sets.registerHuntArmor(k,cfg(k,"set-name"),cfg(k,"two"),cfg(k,"four"));((AstralColecciones)Bukkit.getPluginManager().getPlugin("AstralColecciones")).registerHuntBoss(cfg(k,"mob"),cfg(k,"name"));}
        Bukkit.getPluginManager().registerEvents(this,this);
        if(healthy){var rows=data.getConfigurationSection("players");if(rows!=null)for(String u:rows.getKeys(false)){
            String root="players."+u+".contract.";String k=data.getString(root+"kind");
            if(k!=null&&Arrays.asList(IDS).contains(k))try{UUID id=UUID.fromString(u);hunts.put(id,new Hunt(id,k,Math.clamp(data.getInt(root+"level"),1,5),Math.clamp(data.getInt(root+"tier"),1,10),Math.clamp(data.getInt(root+"renac"),0,100),data.getInt(root+"kills")));}catch(IllegalArgumentException ex){healthy=false;}
        }}
        Bukkit.getOnlinePlayers().forEach(this::permission);Bukkit.getScheduler().runTaskLater(this,()->Bukkit.getOnlinePlayers().forEach(this::visibility),20);
        Bukkit.getScheduler().runTaskTimer(this,this::pulse,20,20);
    }
    @Override public void onDisable(){for(Hunt h:new ArrayList<>(hunts.values())){store(h);retreat(h);}for(Player p:Bukkit.getOnlinePlayers()){BossBar b=shownBars.remove(p.getUniqueId());if(b!=null)p.hideBossBar(b);}shownBars.clear();barViewers.clear();if(healthy)save();access.forEach((u,a)->{Player p=Bukkit.getPlayer(u);if(p!=null)p.removeAttachment(a);});}
    boolean save(){if(!healthy)return false;try{
        Path dest=getDataFolder().toPath().resolve("data.yml"),tmp=dest.resolveSibling("data.yml.tmp");
        Files.writeString(tmp,data.saveToString());try{Files.move(tmp,dest,StandardCopyOption.ATOMIC_MOVE,StandardCopyOption.REPLACE_EXISTING);}catch(AtomicMoveNotSupportedException|AccessDeniedException ex){try{Files.move(tmp,dest,StandardCopyOption.REPLACE_EXISTING);}catch(AccessDeniedException ex2){Files.copy(tmp,dest,StandardCopyOption.REPLACE_EXISTING);Files.deleteIfExists(tmp);}}dirty=false;return true;
    }catch(IOException ex){healthy=false;getLogger().severe("Guardado E4 falló; bloqueado: "+ex);return false;}}
    boolean owner(Player p){return p.getName().equalsIgnoreCase("ByTrainx")||getConfig().getStringList("owners").contains(p.getUniqueId().toString());}
    public boolean enabled(Player p){return healthy&&(publico||owner(p));}
    void permission(Player p){var old=access.remove(p.getUniqueId());if(old!=null)p.removeAttachment(old);var a=p.addAttachment(this);a.setPermission("astral.cazas.ver",enabled(p));access.put(p.getUniqueId(),a);}
    int score(Player p,String id,int fallback){var o=Bukkit.getScoreboardManager().getMainScoreboard().getObjective(id);return o==null||!o.getScore(p.getName()).isScoreSet()?fallback:o.getScore(p.getName()).getScore();}
    int tier(Player p){return Math.clamp(score(p,"astral.wt",1),1,10);}
    int hunter(Player p){long xp=data.getLong(path(p)+"xp");int level=1;for(int i=2;i<=9;i++)if(xp>=getConfig().getLong("xp-levels."+i))level=i;return level;}
    int goal(Hunt h){return getConfig().getInt("levels."+h.level+".kills");}
    boolean survival(Player p,String kind){String w=p.getWorld().getName();return getConfig().getStringList("hunts."+kind+".worlds").contains(w);}
    @SuppressWarnings("unchecked") List<Player> party(Player p){var pl=Bukkit.getPluginManager().getPlugin("AstralParty");if(pl==null)return List.of(p);try{return (List<Player>)pl.getClass().getMethod("members",Player.class).invoke(pl,p);}catch(ReflectiveOperationException ex){return List.of(p);}}
    boolean nearby(Player a,Player b,double range){return a.getWorld()==b.getWorld()&&a.getLocation().distanceSquared(b.getLocation())<=range*range;}
    boolean eligible(Player p){return enabled(p)&&!p.isDead()&&(p.getGameMode()==GameMode.SURVIVAL||p.getGameMode()==GameMode.ADVENTURE);}
    void store(Hunt h){if(h.trial)return;dirty=true;String r=path(h.owner)+"contract.";data.set(r+"kind",h.kind);data.set(r+"level",h.level);data.set(r+"tier",h.tier);data.set(r+"renac",h.renac);data.set(r+"kills",h.kills);}
    static String fmt(long n){return String.format(Locale.GERMAN,"%,d",n);}
    void fixHelmets(Player p){
        for(ItemStack it:p.getInventory().getContents()){
            if(it==null||it.getType()!=Material.LEATHER_HELMET||!it.hasItemMeta())continue;
            var m=it.getItemMeta();String cs=m.getAsComponentString();
            if(!cs.contains("caza_")||!cs.contains("_helmet"))continue;
            if(m.hasEquippable()){var eq=m.getEquippable();if(eq.getModel()!=null){eq.setModel(null);m.setEquippable(eq);it.setItemMeta(m);}}
        }
    }
    boolean accept(Player p,String kind,int level){
        if(!eligible(p)||!Arrays.asList(IDS).contains(kind)||level<1||level>5)return false;
        if(hunts.containsKey(p.getUniqueId())){p.sendMessage("§cYa tenés un encargo activo ("+cfg(hunts.get(p.getUniqueId()).kind,"name")+"). Terminalo o usá /cazas cancelar.");return false;}
        if(!data.getList(path(p)+"rewards",List.of()).isEmpty()){p.sendMessage("§cPrimero cobrá tu botín pendiente con /cazas cobrar.");return false;}
        if(!survival(p,kind)){p.sendMessage("§cEsta caza se inicia en: §f"+String.join(", ",getConfig().getStringList("hunts."+kind+".worlds"))+"§c.");return false;}
        int reqHunter=getConfig().getInt("levels."+level+".hunter"),reqTier=getConfig().getInt("levels."+level+".tier");
        if(hunter(p)<reqHunter||tier(p)<reqTier){
            List<String> faltan=new ArrayList<>();
            if(hunter(p)<reqHunter)faltan.add("Cazador Nv "+reqHunter+" (sos Nv "+hunter(p)+")");
            if(tier(p)<reqTier)faltan.add("Tier "+reqTier+" (sos T"+tier(p)+")");
            p.sendMessage("§cPara encargo Nivel "+level+" necesitás: §f"+String.join(" y ",faltan)+"§c.");return false;
        }
        double cost=getConfig().getDouble("levels."+level+".price");
        if(!pay(p,cost)){p.sendMessage("§cNecesitás §f"+fmt((long)cost)+"$ §cpara aceptar este encargo (o falta economía).");return false;}
        Hunt h=new Hunt(p.getUniqueId(),kind,level,tier(p),Math.clamp(score(p,"astral.renac",0),0,100),0);hunts.put(h.owner,h);store(h);
        if(!save()){refund(p,cost);hunts.remove(h.owner);return false;}
        p.sendMessage("§aEncargo aceptado: §6§l"+cfg(kind,"name")+" Nv "+level);
        p.sendMessage("§e① §fMatá §e"+goal(h)+" §f"+presas(kind)+" §7(en "+lugar(kind)+")");
        p.sendMessage("§e② §fAl llegar a "+goal(h)+" aparece el jefe §6"+cfg(kind,"name")+" §fal lado tuyo. Matalo.");
        p.sendMessage("§e③ §fCobrá el botín con §e/cazas cobrar §7(o en el Gremio). §8Abandonar: /cazas cancelar (sin devolución)");
        p.sendMessage("§7El avance se ve abajo de la pantalla mientras cazás.");return true;
    }
    Object economy(){try{Class<?> c=Class.forName("net.milkbowl.vault.economy.Economy");var r=Bukkit.getServicesManager().getRegistration(c);return r==null?null:r.getProvider();}catch(ClassNotFoundException ex){return null;}}
    boolean pay(Player p,double cost){Object eco=economy();if(eco==null)return false;try{Class<?> c=Class.forName("net.milkbowl.vault.economy.Economy");if(!(boolean)c.getMethod("has",OfflinePlayer.class,double.class).invoke(eco,p,cost))return false;Object r=c.getMethod("withdrawPlayer",OfflinePlayer.class,double.class).invoke(eco,p,cost);return (boolean)r.getClass().getMethod("transactionSuccess").invoke(r);}catch(ReflectiveOperationException ex){return false;}}
    void refund(Player p,double cost){Object eco=economy();try{if(eco!=null)Class.forName("net.milkbowl.vault.economy.Economy").getMethod("depositPlayer",OfflinePlayer.class,double.class).invoke(eco,p,cost);}catch(ReflectiveOperationException ex){getLogger().severe("Revisar devolución de "+cost+" a "+p.getUniqueId());}}
    Location safe(Player p,int radius){
        Location from=p.getLocation();World w=p.getWorld();
        for(int i=0;i<24;i++){double a=i*Math.PI/12;int x=from.getBlockX()+(int)Math.round(Math.cos(a)*radius),z=from.getBlockZ()+(int)Math.round(Math.sin(a)*radius);
            if(!w.isChunkLoaded(x>>4,z>>4))continue;
            for(int dy=3;dy>=-4;dy--){Location at=new Location(w,x+.5,from.getBlockY()+dy,z+.5);
                if(at.getY()<w.getMinHeight()+1||at.getY()+6>=w.getMaxHeight()||!w.getWorldBorder().isInside(at))continue;
                boolean ok=true;for(int dx=-2;dx<=2&&ok;dx++)for(int dz=-2;dz<=2&&ok;dz++){
                    var floor=w.getBlockAt(x+dx,at.getBlockY()-1,z+dz);if(!floor.getType().isSolid()||floor.isLiquid()||floor.getType().name().contains("LEAVES")||Set.of(Material.MAGMA_BLOCK,Material.CAMPFIRE,Material.CACTUS).contains(floor.getType())){ok=false;break;}
                    for(int y=0;y<6;y++){var b=w.getBlockAt(x+dx,at.getBlockY()+y,z+dz);if(!b.isPassable()||b.isLiquid()||b.getType()==Material.FIRE){ok=false;break;}}
                }if(ok)return at;
            }
        }return null;
    }
    boolean clearAt(Location at){
        World w=at.getWorld();int x=at.getBlockX(),y=at.getBlockY(),z=at.getBlockZ();
        if(y<=w.getMinHeight()||y+6>=w.getMaxHeight()||!w.getWorldBorder().isInside(at))return false;
        for(int dx=-2;dx<=2;dx++)for(int dz=-2;dz<=2;dz++){
            if(!w.isChunkLoaded((x+dx)>>4,(z+dz)>>4))return false;
            var floor=w.getBlockAt(x+dx,y-1,z+dz);if(!floor.getType().isSolid()||floor.isLiquid()||floor.getType().name().contains("LEAVES")||Set.of(Material.MAGMA_BLOCK,Material.CAMPFIRE,Material.CACTUS).contains(floor.getType()))return false;
            for(int dy=0;dy<6;dy++){var b=w.getBlockAt(x+dx,y+dy,z+dz);if(!b.isPassable()||b.isLiquid()||b.getType()==Material.FIRE)return false;}
        }return true;
    }
    Mob spawn(String id,Location at){var active=MythicBukkit.inst().getMobManager().spawnMob(id,at);if(active==null||!(active.getEntity().getBukkitEntity() instanceof Mob m))return null;return m;}
    boolean summon(Player p,Hunt h){Location at=safe(p,8);if(at==null){p.sendActionBar(Component.text("Buscá un claro amplio con piso seguro para invocar al jefe."));return false;}
        Mob m=spawn(cfg(h.kind,"mob"),at);if(m==null)return false;
        h.boss=m.getUniqueId();h.born=clock;h.step=0;h.phase=false;h.phaseLevel=0;h.busy=0;h.meleeUntil=System.currentTimeMillis()+1800;h.attackToken++;h.shield=0;
        double hp=getConfig().getDouble("health."+h.tier)*getConfig().getDouble("levels."+h.level+".health");
        fijarVida(h,m,hp);m.addScoreboardTag("astral.caza");m.addScoreboardTag("astral.seen");m.getAttribute(Attribute.ATTACK_DAMAGE).setBaseValue(hit(h));
        Bukkit.getScheduler().runTaskLater(this,()->{if(m.isValid())fijarVida(h,m,hp);},3);Bukkit.getScheduler().runTaskLater(this,()->{if(m.isValid())fijarVida(h,m,hp);},20);
        m.setPersistent(false);m.setRemoveWhenFarAway(false);m.addScoreboardTag("astral.jefe");m.addScoreboardTag("astral.sinestados");m.addScoreboardTag("clearlag_exclude");m.getPersistentDataContainer().set(key("encounter"),PersistentDataType.STRING,h.owner.toString());
        m.setTarget(p);h.fighters.clear();h.fighters.add(h.owner);for(Player ally:party(p))if(eligible(ally)&&nearby(p,ally,48))h.fighters.add(ally.getUniqueId());
        for(Player viewer:m.getWorld().getPlayers())if(!h.fighters.contains(viewer.getUniqueId()))viewer.hideEntity(this,m);
        p.showTitle(Title.title(Component.empty(),LegacyComponentSerializer.legacySection().deserialize("§d"+cfg(h.kind,"name")+" §7· ¡El encargo empieza ahora!"),Title.Times.times(Duration.ofMillis(150),Duration.ofMillis(1500),Duration.ofMillis(250))));return true;
    }
    double hit(Hunt h){return getConfig().getDouble("damage."+h.tier)*getConfig().getDouble("levels."+h.level+".damage")*(1+.15*h.phaseLevel)*(Bukkit.getPluginManager().isPluginEnabled("AstralProgression")?1:1+.5*h.renac);}
    // 09/12: la vida del jefe de caza se fija UNA vez (tier x nivel) y se limpian otros escalados
    // (MythicMobs restaura Health, el datapack de tiers y AstralProgression sumaban renacimiento por segunda vez).
    double vidaObjetivo(Hunt h,double hp){return Bukkit.getPluginManager().isPluginEnabled("AstralProgression")?hp:hp*(1+h.renac);}
    void fijarVida(Hunt h,LivingEntity m,double hp){var a=m.getAttribute(Attribute.MAX_HEALTH);if(a==null)return;
        double ratio=a.getValue()>0?Math.clamp(m.getHealth()/a.getValue(),0.01,1):1;
        for(var mod:new ArrayList<>(a.getModifiers())){String k=mod.getKey().toString();if(!k.equals("astral:renac"))a.removeModifier(mod);}var ad=m.getAttribute(Attribute.ATTACK_DAMAGE);if(ad!=null)for(var mod:new ArrayList<>(ad.getModifiers()))ad.removeModifier(mod);
        a.setBaseValue(vidaObjetivo(h,hp));m.setHealth(Math.min(a.getValue(),a.getValue()*ratio));
        var am=MythicBukkit.inst().getMobManager().getActiveMob(m.getUniqueId());
        if(am.isPresent()){am.get().getStatRegistry().putBaseValue(io.lumine.mythic.core.skills.stats.Stats.HEALTH,vidaObjetivo(h,hp));}
    }
    LivingEntity boss(Hunt h){return h.boss==null?null:Bukkit.getEntity(h.boss) instanceof LivingEntity l?l:null;}
    void hideBar(Hunt h){
        if(h==null)return;
        Set<UUID> viewers=new HashSet<>(h.fighters);viewers.add(h.owner);
        Set<UUID> tracked=barViewers.remove(h.owner);if(tracked!=null)viewers.addAll(tracked);
        for(UUID u:viewers){
            Player pl=Bukkit.getPlayer(u);
            if(pl!=null)pl.hideBossBar(h.bar);
            if(shownBars.get(u)==h.bar)shownBars.remove(u);
        }
        shownBars.entrySet().removeIf(en->{if(en.getValue()==h.bar){Player pl=Bukkit.getPlayer(en.getKey());if(pl!=null)pl.hideBossBar(h.bar);return true;}return false;});
    }
    void showBossBar(Hunt h,LivingEntity m){
        if(m==null||m.isDead()||!m.getLocation().isChunkLoaded()){hideBar(h);return;}
        Player p=Bukkit.getPlayer(h.owner);
        if(p==null||!p.isOnline()){hideBar(h);return;}
        BossBar prev=shownBars.put(p.getUniqueId(),h.bar);
        if(prev!=null&&prev!=h.bar)p.hideBossBar(prev);
        barViewers.computeIfAbsent(h.owner,k->new HashSet<>()).add(p.getUniqueId());
        p.showBossBar(h.bar);
    }
    void sweepBars(){
        for(UUID u:new ArrayList<>(shownBars.keySet())){
            BossBar b=shownBars.get(u);
            Player p=Bukkit.getPlayer(u);
            Hunt h=hunts.get(u);
            LivingEntity m=h==null?null:boss(h);
            boolean alive=h!=null&&h.bar==b&&m!=null&&!m.isDead()&&(m.isValid()||clock-h.born<3)&&m.getLocation().isChunkLoaded()&&p!=null&&p.isOnline()&&eligible(p)&&nearbyEntity(p,m,48);
            if(!alive){
                if(p!=null&&b!=null)p.hideBossBar(b);
                shownBars.remove(u);
                if(h!=null){Set<UUID> tv=barViewers.get(h.owner);if(tv!=null)tv.remove(u);}
            }
        }
    }
    void retreat(Hunt h){hideBar(h);LivingEntity m=boss(h);h.boss=null;List<UUID> oldAdds=new ArrayList<>(h.adds);h.adds.clear();if(m!=null)m.remove();for(UUID id:oldAdds){Entity e=Bukkit.getEntity(id);if(e!=null)e.remove();}for(UUID u:h.fighters){Player f=Bukkit.getPlayer(u);if(f!=null)f.resetPlayerTime();marks.remove(u);shieldHint.remove(u);}if(h.trial)hunts.remove(h.owner);}
    void cancel(Player p){Hunt h=hunts.remove(p.getUniqueId());if(h!=null)retreat(h);BossBar b=shownBars.remove(p.getUniqueId());if(b!=null)p.hideBossBar(b);data.set(path(p)+"contract",null);save();}
    void pulse(){clock++;if(clock%5==0&&healthy&&dirty)save();for(Hunt h:new ArrayList<>(hunts.values())){
        Player p=Bukkit.getPlayer(h.owner);if(p==null){if(h.boss!=null||h.trial)retreat(h);continue;}
        if(!eligible(p)||!(h.trial&&p.getWorld().getName().equals("sala_dueno"))&&!survival(p,h.kind)){retreat(h);continue;}
        LivingEntity m=boss(h);
        if(h.boss!=null&&(m==null||m.isDead()||(!m.isValid()&&clock-h.born>=3)||!m.getLocation().isChunkLoaded()||!nearbyEntity(p,m,48)||clock-h.born>600)){boolean wasTrial=h.trial;retreat(h);p.sendMessage(wasTrial?"§7El jefe de prueba se retiró.":"§7El jefe se retiró. /cazas invocar para volver a intentarlo.");continue;}
        if(m==null){hideBar(h);if(!h.trial&&h.kills<goal(h)&&clock%3==0)p.sendActionBar(LegacyComponentSerializer.legacySection().deserialize("§6Caza: §fmatá "+presas(h.kind)+" §e"+h.kills+"/"+goal(h)));}
        else{if(h.shield>0){h.bar.name(Component.text(cfg(h.kind,"name")+" · Nv "+h.level+" · 🛡 ESCUDO ("+h.shield+" golpes cargados)",NamedTextColor.GOLD));h.bar.color(BossBar.Color.RED);}else{h.bar.name(Component.text(cfg(h.kind,"name")+" · Nv "+h.level));h.bar.color(BossBar.Color.PURPLE);}h.bar.progress((float)Math.clamp(m.getHealth()/m.getAttribute(Attribute.MAX_HEALTH).getValue(),0,1));showBossBar(h,m);if(clock%6==0)ability(h,p,m);if(nearbyEntity(p,m,3))basic(h,p);}
    }sweepBars();}
    boolean nearbyEntity(Player p,Entity e,double r){return e!=null&&p.getWorld()==e.getWorld()&&p.getLocation().distanceSquared(e.getLocation())<=r*r;}
    Color bossColor(String kind){return switch(kind){case "colmena"->Color.LIME;case "eclipse"->Color.PURPLE;case "brasas"->Color.ORANGE;default->Color.FUCHSIA;};}
    void ring(Hunt h,Location at,Particle particle,double radius){for(UUID u:h.fighters){Player p=Bukkit.getPlayer(u);if(p!=null&&nearbyEntity(p,at.getWorld().getEntity(h.boss),48))for(int i=0;i<40;i++){double a=i*Math.PI/20;p.spawnParticle(particle,at.clone().add(Math.cos(a)*radius,.2,Math.sin(a)*radius),1,0,0,0,0);}}}
    void warn(Hunt h,Location at,String msg,Particle particle){warn(h,at,msg,particle,4,true);}
    void warn(Hunt h,Location at,String msg,Particle particle,double radius){warn(h,at,msg,particle,radius,true);}
    void warn(Hunt h,Location at,String msg,Particle particle,double radius,boolean showTitle){for(UUID u:h.fighters){Player p=Bukkit.getPlayer(u);if(p!=null&&nearbyEntity(p,at.getWorld().getEntity(h.boss),48)){p.sendActionBar(LegacyComponentSerializer.legacySection().deserialize(showTitle?"§e"+msg+" §7· §cMovete de la zona marcada":"§e"+msg+" §cSalí del círculo"));p.playSound(at,Sound.BLOCK_NOTE_BLOCK_CHIME,.8f,.6f);}}ring(h,at,particle,radius);if(showTitle)later(h,6,()->ring(h,at,particle,radius));}
    void later(Hunt h,int ticks,Runnable action){UUID id=h.boss;Bukkit.getScheduler().runTaskLater(this,()->{if(healthy&&id!=null&&id.equals(h.boss)&&boss(h)!=null&&hunts.get(h.owner)==h)action.run();},ticks);}
    void animate(Hunt h,String state){LivingEntity m=boss(h);if(m!=null)MythicBukkit.inst().getAPIHelper().castSkill(m,"e4_"+state);}
    void area(Hunt h,Location at,double radius,double factor,PotionEffectType effect,boolean pull){LivingEntity m=boss(h);if(m==null)return;AstralExpansionCombat.impactFx(this,at,radius,bossColor(h.kind),h.fighters);for(UUID u:h.fighters){Player p=Bukkit.getPlayer(u);if(p==null||!eligible(p)||p.getWorld()!=at.getWorld()||p.getLocation().distanceSquared(at)>radius*radius)continue;
        if(p.isInvulnerable())continue;p.damage(hit(h)*factor,m);if(p.getLastDamageCause()==null||p.getLastDamageCause().isCancelled())continue;if(effect!=null)p.addPotionEffect(new PotionEffect(effect,60,1));if(pull){Vector v=at.toVector().subtract(p.getLocation().toVector());if(v.lengthSquared()>.01)p.setVelocity(v.normalize().multiply(.8).setY(.2));}p.playSound(at,Sound.ENTITY_GENERIC_EXPLODE,.5f,1.2f);}}
    void add(Hunt h,Location at,EntityType type,int life){
        if(h.adds.size()>=6)return;Entity e=at.getWorld().spawnEntity(at,type);if(!(e instanceof Mob m)){e.remove();return;}m.setPersistent(false);m.setRemoveWhenFarAway(false);m.getPersistentDataContainer().set(key("add"),PersistentDataType.STRING,h.owner.toString());m.addScoreboardTag("astral.no_combat_xp");m.addScoreboardTag("clearlag_exclude");m.getAttribute(Attribute.MAX_HEALTH).setBaseValue(getConfig().getDouble("health."+h.tier)*.1);m.setHealth(m.getAttribute(Attribute.MAX_HEALTH).getValue());m.getAttribute(Attribute.ATTACK_DAMAGE).setBaseValue(hit(h)*.25);Player p=Bukkit.getPlayer(h.owner);m.setTarget(p);h.adds.add(m.getUniqueId());for(Player v:m.getWorld().getPlayers())if(!h.fighters.contains(v.getUniqueId()))v.hideEntity(this,m);
        Bukkit.getScheduler().runTaskLater(this,()->{if(m.isValid()){if(type==EntityType.CAVE_SPIDER&&h.boss!=null){warn(h,m.getLocation(),"¡Cría venenosa!",Particle.WITCH);later(h,20,()->{if(m.isValid()){area(h,m.getLocation(),3,.5,PotionEffectType.POISON,false);m.remove();h.adds.remove(m.getUniqueId());}});}else{m.remove();h.adds.remove(m.getUniqueId());}}},life);
    }
    void ability(Hunt h,Player p,LivingEntity m){
        double ratio=m.getHealth()/m.getAttribute(Attribute.MAX_HEALTH).getValue();int phase=ratio<=.33?2:ratio<=.66?1:0;
        if(phase>h.phaseLevel){h.attackToken++;h.phaseLevel=phase;h.phase=true;animate(h,"enrage");m.getAttribute(Attribute.ATTACK_DAMAGE).setBaseValue(hit(h));
            for(UUID u:h.fighters){Player f=Bukkit.getPlayer(u);if(f!=null){f.sendMessage("§d¡Fase "+(phase+1)+": el jefe enfurece!");f.playSound(m.getLocation(),Sound.ENTITY_RAVAGER_ROAR,1.3f,.7f);if(h.kind.equals("eclipse"))f.setPlayerTime(18000,false);}}
            later(h,h.kind.equals("colmena")?15:16,()->AstralExpansionCombat.impactFx(this,m.getLocation(),5,bossColor(h.kind),h.fighters));
            h.busy=System.currentTimeMillis()+1700;return;
        }
        if(System.currentTimeMillis()<h.busy)return;h.busy=System.currentTimeMillis()+2100;
        h.attackToken++;int step=h.step++%(h.phaseLevel>0?4:3);animate(h,h.kind+"_"+step);Location at=p.getLocation().clone();
        switch(h.kind){
            case "colmena"->{
                if(step==0){warn(h,at,"¡Red de seda!",Particle.WITCH,3);later(h,13,()->area(h,at,3,.4,PotionEffectType.SLOWNESS,false));}
                else if(step==1){warn(h,m.getLocation(),"¡Enjambre!",Particle.WITCH);later(h,16,()->{for(int i=0;i<(h.phase?5:3);i++)add(h,m.getLocation(),EntityType.CAVE_SPIDER,60);});}
                else if(step==2){warn(h,at,"¡Salto aplastante!",Particle.CLOUD);m.setVelocity(new Vector(0,.6,0));later(h,17,()->{Location landing=clearAt(at)?at:safe(p,3);if(landing!=null)m.teleport(landing);area(h,at,4,1.3,null,false);});}
                else{warn(h,at,"¡Lluvia de seda!",Particle.WITCH,5);later(h,16,()->area(h,at,5,.8,PotionEffectType.SLOWNESS,false));}
            }
            case "eclipse"->{
                if(step==0){warn(h,at,"¡El Eclipse te marca!",Particle.SOUL);later(h,12,()->{if(nearbyEntity(p,m,32))marks.put(p.getUniqueId(),System.currentTimeMillis()+8000);});}
                else if(step==1){warn(h,m.getLocation(),"¡Llega la manada!",Particle.SOUL);later(h,12,()->{for(int i=0;i<3;i++)add(h,m.getLocation(),EntityType.WOLF,200);});}
                else if(step==2){warn(h,at,"¡Doble zarpazo!",Particle.SOUL);later(h,10,()->area(h,at,4,.55,null,false));later(h,15,()->area(h,at,4,.55,null,false));}
                else{warn(h,at,"¡Embestida del Eclipse!",Particle.SOUL,3);later(h,13,()->{Vector v=at.toVector().subtract(m.getLocation().toVector());if(v.lengthSquared()>.01)m.setVelocity(v.normalize().multiply(1.1).setY(.2));area(h,at,3,1.3,null,false);});}
            }
            case "brasas"->{
                if(step==0){warn(h,at,"¡Golpe de magma!",Particle.FLAME);later(h,15,()->{area(h,at,4,1.1,null,false);for(int i=1;i<=3;i++)later(h,i*20,()->area(h,at,3,.3,null,false));});}
                else if(step==1){warn(h,m.getLocation(),"¡Escudo de Brasas: 3 golpes cargados para romperlo!",Particle.FLAME);later(h,8,()->{h.shield=3;h.bar.name(Component.text(cfg(h.kind,"name")+" · Nv "+h.level+" · 🛡 ESCUDO (3 golpes cargados)",NamedTextColor.GOLD));h.bar.color(BossBar.Color.RED);for(UUID u:h.fighters){Player f=Bukkit.getPlayer(u);if(f!=null&&nearbyEntity(f,m,48)){f.sendMessage("§6§l🛡 ¡ESCUDO ACTIVO! §eEl jefe es inmune hasta que le rompas el escudo con §f3 golpes cargados cuerpo a cuerpo §7(esperá a que se cargue tu ataque).");f.showTitle(Title.title(Component.text("§6§l🛡 ESCUDO ACTIVO"),Component.text("§eRompelo con 3 golpes cargados cuerpo a cuerpo"),Title.Times.times(Duration.ofMillis(100),Duration.ofMillis(2200),Duration.ofMillis(300))));f.playSound(m.getLocation(),Sound.ITEM_SHIELD_BLOCK,1.2f,.7f);}}});later(h,20,()->area(h,m.getLocation(),5,.5,null,false));}
                else if(step==2){warn(h,at,"¡Lluvia de magma!",Particle.FLAME,3);later(h,16,()->area(h,at,3,.8,null,false));Location second=at.clone().add(3,0,0);warn(h,second,"¡Segunda caída!",Particle.FLAME,3);later(h,21,()->area(h,second,3,.8,null,false));}
                else{Location center=m.getLocation();warn(h,center,"¡Erupción!",Particle.FLAME,7);later(h,15,()->area(h,center,7,1.2,null,false));}
            }
            case "vacio"->{
                if(step==0){warn(h,at,"¡Mirá atrás!",Particle.PORTAL);Vector dir=at.getDirection().setY(0);if(dir.lengthSquared()<1e-4)dir=new Vector(0,0,1);else dir.normalize();Location behind=at.clone().subtract(dir.multiply(3));later(h,11,()->{Location landing=clearAt(behind)?behind:safe(p,3);if(landing!=null){m.teleport(landing);for(UUID u:h.fighters){Player f=Bukkit.getPlayer(u);if(f!=null)f.playSound(landing,Sound.ENTITY_ENDERMAN_TELEPORT,1f,.8f);}}});}
                else if(step==1){warn(h,m.getLocation(),"¡Tres ecos falsos: buscá el real!",Particle.PORTAL);later(h,14,()->{for(int i=0;i<3&&h.adds.size()<6;i++){Location a=m.getLocation().add(Math.cos(i*2.1)*3,0,Math.sin(i*2.1)*3);if(!clearAt(a))continue;Mob clone=spawn(cfg("vacio","mob"),a);if(clone!=null){clone.setAI(false);clone.setPersistent(false);clone.setRemoveWhenFarAway(false);clone.getPersistentDataContainer().set(key("clone"),PersistentDataType.STRING,h.owner.toString());h.adds.add(clone.getUniqueId());for(Player viewer:clone.getWorld().getPlayers())if(!h.fighters.contains(viewer.getUniqueId()))viewer.hideEntity(this,clone);later(h,100,()->{clone.remove();h.adds.remove(clone.getUniqueId());});}}});}
                else{Location center=m.getLocation();warn(h,center,step==2?"¡Pulso del Vacío!":"¡Singularidad!",Particle.PORTAL,step==2?7:9);later(h,15,()->area(h,center,step==2?7:9,step==2?.9:1.2,null,true));}
            }
        }
    }
    Hunt encounter(Entity e){if(e==null)return null;String u=e.getPersistentDataContainer().get(key("encounter"),PersistentDataType.STRING);if(u==null)u=e.getPersistentDataContainer().get(key("add"),PersistentDataType.STRING);if(u==null)u=e.getPersistentDataContainer().get(key("clone"),PersistentDataType.STRING);try{return u==null?null:hunts.get(UUID.fromString(u));}catch(IllegalArgumentException ex){return null;}}
    @EventHandler(priority=EventPriority.MONITOR,ignoreCancelled=true) public void hurtBoss(EntityDamageEvent e){Hunt h=encounter(e.getEntity());if(h!=null&&e.getEntity().getUniqueId().equals(h.boss)&&System.currentTimeMillis()>=h.busy&&e.getFinalDamage()>0)animate(h,"hurt");}
    void basic(Hunt h,Player p){
                if(System.currentTimeMillis()<Math.max(h.busy,h.meleeUntil))return;h.meleeUntil=System.currentTimeMillis()+1200;int token=++h.attackToken;
                animate(h,"attack");Location at=p.getLocation().clone();warn(h,at,"¡Ataque!",Particle.CRIT,3,false);
                later(h,h.kind.equals("eclipse")?9:10,()->{if(h.attackToken!=token)return;strike=true;try{area(h,at,3,1,null,false);}finally{strike=false;}});return;
    }
    boolean strike;
    // 09/12 (dueno): el jefe de caza nunca saca mas de un % de la vida por golpe (Nv1 50% ... Nv5 100%)
    // y tras un golpe fuerte da 3 s sin recibir golpes del jefe para curarse.
    final Map<UUID,Long> respiro=new HashMap<>();
    @EventHandler(priority=EventPriority.MONITOR,ignoreCancelled=true) public void topeGolpe(EntityDamageEvent e){
        if(!(e.getEntity() instanceof Player p))return;Entity src=e.getDamageSource().getCausingEntity();if(src==null)return;
        Hunt h=null;for(Hunt x:hunts.values())if(src.getUniqueId().equals(x.boss)&&x.fighters.contains(p.getUniqueId())){h=x;break;}
        if(h==null)return;long now=System.currentTimeMillis();
        if(respiro.getOrDefault(p.getUniqueId(),0L)>now){e.setCancelled(true);return;}
        double max=p.getAttribute(Attribute.MAX_HEALTH).getValue();double tope=max*new double[]{.5,.5,.6,.7,.85,1.0}[Math.clamp(h.level,1,5)];
        double fin=e.getFinalDamage();
        if(fin>tope&&fin>0){double k=tope/fin;e.setDamage(e.getDamage()*k);}
        if(Math.min(fin,tope)>=max*.3){respiro.put(p.getUniqueId(),now+3000);p.sendActionBar(Component.text("§a¡Golpe fuerte! 3 s para curarte."));}
    }
    @EventHandler(priority=EventPriority.HIGHEST,ignoreCancelled=true) public void damage(EntityDamageByEntityEvent e){
        Entity attacker=e.getDamageSource().getCausingEntity();Hunt h=encounter(e.getEntity());
        if(h!=null){if(!(attacker instanceof Player p)||!h.fighters.contains(p.getUniqueId())||!eligible(p)){e.setCancelled(true);return;}
            if(e.getEntity().getPersistentDataContainer().has(key("clone"))){e.setCancelled(true);e.getEntity().remove();h.adds.remove(e.getEntity().getUniqueId());return;}
            if(h.shield>0&&e.getEntity().getUniqueId().equals(h.boss)){e.setCancelled(true);if(e.getDamager() instanceof Player&&p.getAttackCooldown()>=.9){h.shield--;if(h.shield>0){for(UUID u:h.fighters){Player f=Bukkit.getPlayer(u);if(f!=null&&nearbyEntity(f,e.getEntity(),48)){f.sendMessage("§6🛡 ¡Golpe al escudo! Faltan §e"+h.shield+" §6golpes cargados cuerpo a cuerpo.");f.sendActionBar(Component.text("§6🛡 Escudo: faltan "+h.shield+" golpes cargados"));f.playSound(e.getEntity().getLocation(),Sound.BLOCK_ANVIL_LAND,.7f,1.2f);}}}else{h.bar.name(Component.text(cfg(h.kind,"name")+" · Nv "+h.level));h.bar.color(BossBar.Color.PURPLE);for(UUID u:h.fighters){Player f=Bukkit.getPlayer(u);if(f!=null&&nearbyEntity(f,e.getEntity(),48)){f.sendMessage("§a§l¡ESCUDO ROTO! §eAhora podés hacerle daño al jefe.");f.sendActionBar(Component.text("§a§l¡ESCUDO ROTO! Pegale ahora"));f.playSound(e.getEntity().getLocation(),Sound.ITEM_SHIELD_BREAK,1.2f,.9f);}}}}else{long now=System.currentTimeMillis();if(now-shieldHint.getOrDefault(p.getUniqueId(),0L)>=1200){shieldHint.put(p.getUniqueId(),now);String hint=!(e.getDamager() instanceof Player)?"§c🛡 ¡Tiene escudo! §eAcercate y pegale §f"+h.shield+" golpes cargados cuerpo a cuerpo §7(flechas/habilidades no lo rompen).":"§c🛡 ¡Tiene escudo! §eEsperá a que se cargue tu golpe §7(barra llena) — faltan §f"+h.shield+" §7golpes cargados.";p.sendMessage(hint);p.sendActionBar(Component.text("§c🛡 ¡Rompé el escudo! Faltan "+h.shield+" golpes cargados cuerpo a cuerpo"));p.playSound(e.getEntity().getLocation(),Sound.ITEM_SHIELD_BLOCK,1f,.8f);}}return;}}
        Hunt source=attacker==null?null:encounter(attacker);if(source!=null){if(!(e.getEntity() instanceof Player p)||!eligible(p)||!source.fighters.contains(p.getUniqueId())){e.setCancelled(true);return;}if(!strike&&attacker.getUniqueId().equals(source.boss)&&e.getCause()==EntityDamageEvent.DamageCause.ENTITY_ATTACK){
                e.setCancelled(true);basic(source,p);return;
            }if(marks.getOrDefault(p.getUniqueId(),0L)>System.currentTimeMillis())e.setDamage(e.getDamage()*1.5);}
    }
    @EventHandler(priority=EventPriority.HIGHEST,ignoreCancelled=true) public void otherDamage(EntityDamageEvent e){if(encounter(e.getEntity())!=null&&!(e instanceof EntityDamageByEntityEvent))e.setCancelled(true);}
    @EventHandler(priority=EventPriority.HIGHEST,ignoreCancelled=true) public void target(EntityTargetLivingEntityEvent e){Hunt h=encounter(e.getEntity());if(h!=null&&(!(e.getTarget() instanceof Player p)||!h.fighters.contains(p.getUniqueId())||!eligible(p)))e.setCancelled(true);}
    @EventHandler(priority=EventPriority.MONITOR) public void death(EntityDeathEvent e){
        Hunt active=encounter(e.getEntity());if(active!=null){e.getDrops().clear();e.setDroppedExp(0);if(e.getEntity().getUniqueId().equals(active.boss)){hideBar(active);Player p=Bukkit.getPlayer(active.owner);if(p!=null&&eligible(p)&&nearbyEntity(p,e.getEntity(),48))complete(p,active);else retreat(active);}else active.adds.remove(e.getEntity().getUniqueId());return;}
        Player killer=e.getEntity().getKiller();if(killer==null||!eligible(killer)||e.getEntity() instanceof Tameable t&&t.isTamed()||!Collections.disjoint(e.getEntity().getScoreboardTags(),Set.of("astral.no_combat_xp","astral.mascota","astral.invocacion","asw.protected")))return;
        Set<Player> recipients=new HashSet<>(party(killer));recipients.add(killer);for(Player p:recipients){Hunt h=hunts.get(p.getUniqueId());if(h==null||h.boss!=null||h.kills>=goal(h)||!eligible(p)||!nearby(killer,p,48)||!survival(p,h.kind)||!getConfig().getStringList("hunts."+h.kind+".targets").contains(e.getEntity().getType().name()))continue;
            h.kills++;store(h);p.sendActionBar(LegacyComponentSerializer.legacySection().deserialize("§d"+cfg(h.kind,"name")+" §7· §e"+h.kills+"/"+goal(h)));p.sendMessage(h.kills>=goal(h)?"§6[Caza] §a"+h.kills+"/"+goal(h)+" ¡Listo! Aparece el jefe.":"§6[Caza] §f"+presas(h.kind)+": §e"+h.kills+"/"+goal(h)+" §7(faltan "+(goal(h)-h.kills)+")");if(h.kills>=goal(h)&&save())summon(p,h);
        }
    }
    @EventHandler(priority=EventPriority.MONITOR) public void removed(EntityRemoveEvent e){
        Hunt active=encounter(e.getEntity());if(active==null)return;
        if(e.getEntity().getUniqueId().equals(active.boss)){
            hideBar(active);
            if(e.getCause()==EntityRemoveEvent.Cause.UNLOAD)return;
            active.boss=null;List<UUID> oldAdds=new ArrayList<>(active.adds);active.adds.clear();
            for(UUID id:oldAdds){Entity x=Bukkit.getEntity(id);if(x!=null)x.remove();}
            if(active.trial)hunts.remove(active.owner);
        }
        else active.adds.remove(e.getEntity().getUniqueId());
    }
    @EventHandler(priority=EventPriority.MONITOR) public void chunkUnload(ChunkUnloadEvent e){
        for(Entity x:e.getChunk().getEntities()){Hunt active=encounter(x);if(active!=null&&x.getUniqueId().equals(active.boss))hideBar(active);}
    }
    String week(){return LocalDate.now(ZoneId.of("America/Argentina/Buenos_Aires")).with(TemporalAdjusters.previousOrSame(DayOfWeek.MONDAY)).toString();}
    ItemStack externalItem(String id){var pl=Bukkit.getPluginManager().getPlugin("AstralAccesorios");try{return (ItemStack)pl.getClass().getMethod("item",String.class).invoke(pl,id);}catch(ReflectiveOperationException ex){throw new IllegalStateException("E7 sin item "+id,ex);}}
    String presas(String k){return switch(k){case "colmena"->"arañas";case "eclipse"->"lobos o zombis";case "brasas"->"blazes, cubos de magma o wither esqueletos";default->"endermans, endermites o shulkers";};}
    String lugar(String k){return switch(k){case "brasas"->"el Nether del Survival";case "vacio"->"el End del Survival";default->"el Survival";};}
    static String icono(String k){return "vacio".equals(k)?"coloso":k;}
    static String dondeMat(String k){return switch(k){case "colmena"->"contratos de Colmena (arañas, Survival)";case "eclipse"->"contratos de Eclipse (lobos y zombis, Survival)";case "brasas"->"contratos de Brasas (blazes, magmas y wither esqueletos, Nether)";default->"contratos del Coloso Vacío (endermans, endermites y shulkers, End)";};}
    ItemStack material(String kind,int amount){ItemStack i=new ItemStack(Material.PAPER,amount);var m=i.getItemMeta();m.displayName(Component.text(cfg(kind,"material-name")));m.setItemModel(NamespacedKey.fromString("astral:items_expansion/"+cfg(kind,"material")));m.getPersistentDataContainer().set(key("material"),PersistentDataType.STRING,kind);i.setItemMeta(m);return i;}
    ItemStack armor(String kind,String piece){return Bukkit.getItemFactory().createItemStack(getConfig().getString("armor."+kind+"."+piece));}
    void complete(Player p,Hunt h){
        if(hunts.get(h.owner)!=h)return;if(h.trial){hunts.remove(h.owner);retreat(h);p.sendMessage("§aPrueba terminada, sin premios ni XP.");return;}List<ItemStack> rewards=new ArrayList<>();rewards.add(material(h.kind,2+h.level));
        if(new Random().nextInt(100)<20+h.level*5)rewards.add(armor(h.kind,PIECES[new Random().nextInt(4)]));
        // 09/12: talisman de caza (antes no salia de ningun lado). 25% + 5%/nivel.
        if(new Random().nextInt(100)<25+h.level*5)try{rewards.add(externalItem(h.kind+"_1"));}catch(RuntimeException ex){getLogger().warning(ex.getMessage());}
        if(new Random().nextInt(100)<5+h.level){ItemStack weapon=externalItem(cfg(h.kind,"weapon"));var wm=weapon.getItemMeta();wm.displayName(Component.text(cfg(h.kind,"weapon-name"),NamedTextColor.LIGHT_PURPLE));weapon.setItemMeta(wm);rewards.add(weapon);}
        if(new Random().nextInt(1000)<h.level){ItemStack rare=material(h.kind,1);var meta=rare.getItemMeta();meta.displayName(Component.text(cfg(h.kind,"rare-name")));meta.setItemModel(NamespacedKey.fromString("astral:items_expansion/"+cfg(h.kind,"rare")));meta.getPersistentDataContainer().remove(key("material"));meta.getPersistentDataContainer().set(key("trophy"),PersistentDataType.STRING,h.kind);rare.setItemMeta(meta);rewards.add(rare);}
        data.set(path(p)+"rewards",rewards);data.set(path(p)+"xp",data.getLong(path(p)+"xp")+getConfig().getInt("levels."+h.level+".xp"));
        data.set(path(p)+"name",p.getName());String wr="weeks."+week()+"."+h.owner;data.set(wr,data.getInt(wr)+1);
        data.set(path(p)+"contract",null);hunts.remove(h.owner);retreat(h);if(!save())return;
        p.sendMessage("§a¡Encargo cumplido! Cazador Nv "+hunter(p)+". /cazas cobrar para retirar el botín.");
    }
    @SuppressWarnings("unchecked") void claim(Player p){List<ItemStack> rewards=(List<ItemStack>)(List<?>)data.getList(path(p)+"rewards",List.of());if(rewards.isEmpty())return;
        int free=0;for(ItemStack i:p.getInventory().getStorageContents())if(i==null||i.getType().isAir())free++;if(free<rewards.size()){p.sendMessage("§cLiberá "+rewards.size()+" casillas para cobrar.");return;}
        // Guardar retiro antes de entregar evita duplicación por reconexión; revisar respaldo ante caída justo aquí.
        data.set(path(p)+"rewards",null);if(save())for(ItemStack i:rewards)p.getInventory().addItem(i);
    }
    void craft(Player p,String kind,String piece){piece=Map.of("casco","helmet","pechera","chestplate","pantalones","leggings","botas","boots").getOrDefault(piece,piece);if(!eligible(p)||!Arrays.asList(IDS).contains(kind)||!Arrays.asList(PIECES).contains(piece))return;if(p.getInventory().firstEmpty()<0){p.sendMessage("§cDejá al menos 1 lugar libre en tu inventario para fabricar esa pieza.");return;}int have=0;for(ItemStack i:p.getInventory().getStorageContents())if(i!=null&&kind.equals(i.getItemMeta().getPersistentDataContainer().get(key("material"),PersistentDataType.STRING)))have+=i.getAmount();if(have<32){p.sendMessage("§cTe faltan §f"+(32-have)+" × "+cfg(kind,"material-name")+" §c(tenés "+have+"/32).");return;}int need=32;for(ItemStack i:p.getInventory().getStorageContents())if(i!=null&&kind.equals(i.getItemMeta().getPersistentDataContainer().get(key("material"),PersistentDataType.STRING))){int n=Math.min(need,i.getAmount());i.setAmount(i.getAmount()-n);need-=n;if(need==0)break;}p.getInventory().addItem(armor(kind,piece));p.sendMessage("§a¡Fabricaste una pieza de "+cfg(kind,"set-name")+"!");}
    void rank(Player p){p.sendMessage("§6Cazas semanales · "+week());var rows=data.getConfigurationSection("weeks."+week());if(rows!=null)rows.getKeys(false).stream().sorted(Comparator.comparingInt((String u)->rows.getInt(u)).reversed().thenComparing(u->u)).limit(10).forEach(u->p.sendMessage("§e"+data.getString("players."+u+".name","Cazador")+": "+rows.getInt(u)));}
    private static final String R_TITLE="\uf700\uf710\uf718\uf702\uf711\uf719\uf712\uf71a\uf702\uf713\uf71b\uf714\uf71c\uf702\uf715\uf71d\uf701";
    private static final String[] ROMAN={"","I","II","III","IV","V"};
    Component rTitle(String fontKey){return Component.text(R_TITLE,NamedTextColor.WHITE).font(net.kyori.adventure.key.Key.key("astral",fontKey));}
    ItemStack uiItem(String name,String model,String... lines){ItemStack i=new ItemStack(Material.PAPER);var m=i.getItemMeta();var ser=LegacyComponentSerializer.legacySection();m.displayName(ser.deserialize(name).decoration(net.kyori.adventure.text.format.TextDecoration.ITALIC,false));m.setItemModel(NamespacedKey.fromString(model));m.lore(Arrays.stream(lines).map(s->ser.deserialize(s).decoration(net.kyori.adventure.text.format.TextDecoration.ITALIC,false)).toList());i.setItemMeta(m);return i;}
    ItemStack button(String name,String icon,String... lines){return uiItem("§e"+name,"astral:items_expansion/"+icon,lines);}
    void open(Player p,int level){
        View v=new View();v.level=level;v.mode="gremio";v.inv=Bukkit.createInventory(v,54,rTitle("r_gremio_cazadores"));
        for(int n=0;n<4;n++){
            String k=IDS[n];var c=getConfig().getConfigurationSection("levels."+level);
            v.inv.setItem(10+n*2,uiItem("§6§l"+cfg(k,"name"),"astral:ui_r/"+icono(k),"§7Tu Cazador: §eNv "+hunter(p),"§7Cada pieza de set: §f32 materiales","§e» Clic para fabricar armadura de caza"));
            v.inv.setItem(19+n*2,button("Nivel "+ROMAN[level],cfg(k,"rare"),"§7Plata: §6"+c.getInt("price")+"$","§7Bajas requeridas: §f"+c.getInt("kills"),"§7Requiere Cazador §e"+c.getInt("hunter")+" §7· Tier §b"+c.getInt("tier")));
            v.inv.setItem(28+n*2,button("Aceptar "+cfg(k,"name")+" "+ROMAN[level],"contrato_caza","§a» Clic para aceptar este contrato","§7(Paga e inicia en su Survival correspondiente)"));
            ItemStack arm=armor(k,"helmet");var am=arm.getItemMeta();am.displayName(LegacyComponentSerializer.legacySection().deserialize("§d§lSet "+cfg(k,"set-name")).decoration(net.kyori.adventure.text.format.TextDecoration.ITALIC,false));am.lore(List.of(Component.text(cfg(k,"two")),Component.text(cfg(k,"four")),Component.text("§e» Clic para fabricar piezas")));arm.setItemMeta(am);v.inv.setItem(37+n*2,arm);
        }
        Hunt active=hunts.get(p.getUniqueId());
        v.inv.setItem(4,button("Gremio de Cazadores","contrato_caza","§7Cazador §eNv "+hunter(p)+" §7· XP §f"+data.getLong(path(p)+"xp"),active!=null?"§aContrato activo: "+cfg(active.kind,"name")+" "+ROMAN[active.level]+" (Clic para gestionar)":"§7Sin contrato activo"));
        v.inv.setItem(38,uiItem("§e§l− Nivel","astral:ui_r/menos","§7Bajar nivel seleccionado"));
        v.inv.setItem(40,uiItem("§6§lNivel "+ROMAN[level],"astral:ui_r/bajas","§7Nivel elegido: §e"+level+"/5","§7Usá − y + para cambiar."));
        v.inv.setItem(42,uiItem("§e§l+ Nivel","astral:ui_r/mas","§7Subir nivel seleccionado"));
        v.inv.setItem(45,uiItem("§e§lVolver","astral:ui_r/volver","§7Volver al Menú Astral"));
        v.inv.setItem(48,uiItem("§6§lCobrar botín","astral:ui_r/cobrar","§7Retirá las recompensas de contratos ganados."));
        if(active!=null)v.inv.setItem(49,uiItem("§a§lMi Contrato","astral:items_expansion/contrato_caza","§7Activo: §e"+cfg(active.kind,"name")+" "+ROMAN[active.level],"§fBajas: "+active.kills+"/"+goal(active),"§e» Clic para Invocar / Cobrar / Cancelar"));
        v.inv.setItem(50,uiItem("§e§lRanking semanal","astral:ui_r/ranking","§7Ver top 10 cazadores de esta semana."));
        v.inv.setItem(53,uiItem("§c§lCerrar","astral:ui_r/cerrar"));
        p.openInventory(v.inv);
    }
    @SuppressWarnings("unchecked") void openContract(Player p){
        View v=new View();v.mode="contrato";v.inv=Bukkit.createInventory(v,54,rTitle("r_contrato_caza"));
        Hunt h=hunts.get(p.getUniqueId());
        List<ItemStack> rew=(List<ItemStack>)(List<?>)data.getList(path(p)+"rewards",List.of());
        if(h!=null){
            int g=goal(h);boolean ready=h.kills>=g;
            v.inv.setItem(13,uiItem("§6§l"+cfg(h.kind,"name")+" "+ROMAN[h.level],"astral:ui_r/"+icono(h.kind),"§7Nivel de contrato: §e"+ROMAN[h.level],"§7Estado: "+(h.boss!=null?"§cJefe en combate":ready?"§a¡Listo para invocar!":"§fEn progreso")));
            v.inv.setItem(20,uiItem("§e§lBajas "+h.kills+"/"+g,"astral:ui_r/bajas","§7Matá los objetivos del contrato.","§7Con party las bajas se comparten."));
            int filled=(int)Math.round(Math.min(1.0,(double)h.kills/Math.max(1,g))*3);
            for(int i=0;i<3;i++){ItemStack bar=new ItemStack(i<filled?Material.ORANGE_STAINED_GLASS_PANE:Material.GRAY_STAINED_GLASS_PANE);var bm=bar.getItemMeta();bm.displayName(Component.text("Progreso: "+h.kills+"/"+g));bar.setItemMeta(bm);v.inv.setItem(23+i,bar);}
            v.inv.setItem(29,uiItem(ready?"§a§lInvocar jefe":"§7Invocar jefe (bloqueado)",ready?"astral:ui_r/invocar":"astral:ui_r/candado",ready?"§e» Clic para invocar al jefe ahora":"§7Completá "+g+" bajas primero."));
            v.inv.setItem(31,uiItem(!rew.isEmpty()?"§6§lCobrar botín":"§7Cobrar (sin botín)",!rew.isEmpty()?"astral:ui_r/cobrar":"astral:ui_r/candado",!rew.isEmpty()?"§a» Clic para retirar "+rew.size()+" premio(s)":"§7Derrotá al jefe para cobrar."));
            v.inv.setItem(33,uiItem("§c§lCancelar contrato","astral:ui_r/cancelar_sello","§7Abandoná el contrato activo."));
        }else{
            v.inv.setItem(13,uiItem("§7Sin contrato activo","astral:items_expansion/contrato_caza","§7Elegí un encargo en el Gremio de Cazadores."));
            if(!rew.isEmpty())v.inv.setItem(31,uiItem("§6§lCobrar botín pendiente","astral:ui_r/cobrar","§a» Clic para retirar "+rew.size()+" premio(s)"));
        }
        v.inv.setItem(45,uiItem("§e§lVolver","astral:ui_r/volver","§7Volver al Gremio de Cazadores"));
        v.inv.setItem(53,uiItem("§c§lCerrar","astral:ui_r/cerrar"));
        p.openInventory(v.inv);
    }
    void openCraft(Player p,String kind){
        View v=new View();v.mode="fabricar";v.kind=kind;v.inv=Bukkit.createInventory(v,54,rTitle("r_gremio_cazadores"));
        int have=0;for(ItemStack i:p.getInventory().getStorageContents())if(i!=null&&i.hasItemMeta()&&kind.equals(i.getItemMeta().getPersistentDataContainer().get(key("material"),PersistentDataType.STRING)))have+=i.getAmount();
        v.inv.setItem(4,uiItem("§6§lForjar Set "+cfg(kind,"set-name"),"astral:ui_r/"+icono(kind),"§7Tenés: §e"+have+" §7× "+cfg(kind,"material-name"),"§7Cada pieza cuesta §f32 §7materiales."));
        int[] slots={20,21,23,24};
        for(int i=0;i<4;i++){
            ItemStack arm=armor(kind,PIECES[i]);var m=arm.getItemMeta();
            List<Component> ls=new ArrayList<>(m.lore()==null?List.of():m.lore());
            ls.add(Component.text(have>=32?"§a✓ Tenés "+have+"/32 "+cfg(kind,"material-name")+" · Clic para fabricar":"§c✗ Te faltan "+(32-have)+" "+cfg(kind,"material-name")+" ("+have+"/32)"));ls.add(Component.text("§7Se consigue: "+dondeMat(kind)));
            m.lore(ls);arm.setItemMeta(m);v.inv.setItem(slots[i],arm);
        }
        v.inv.setItem(45,uiItem("§e§lVolver","astral:ui_r/volver","§7Volver al Gremio"));
        v.inv.setItem(53,uiItem("§c§lCerrar","astral:ui_r/cerrar"));
        p.openInventory(v.inv);
    }
    void openRank(Player p){
        View v=new View();v.mode="ranking";v.inv=Bukkit.createInventory(v,54,rTitle("r_gremio_cazadores"));
        v.inv.setItem(4,uiItem("§6§lRanking Semanal · "+week(),"astral:ui_r/ranking","§7Top cazadores de la semana actual."));
        var rows=data.getConfigurationSection("weeks."+week());
        if(rows!=null){
            List<String> top=rows.getKeys(false).stream().sorted(Comparator.comparingInt((String u)->rows.getInt(u)).reversed().thenComparing(u->u)).limit(14).toList();
            for(int i=0;i<top.size();i++){
                String u=top.get(i);int slot=10+(i/7)*9+(i%7);
                v.inv.setItem(slot,uiItem("§e#"+(i+1)+" §f"+data.getString("players."+u+".name","Cazador"),"astral:ui_r/ranking","§7Contratos completados: §a"+rows.getInt(u)));
            }
        }
        v.inv.setItem(45,uiItem("§e§lVolver","astral:ui_r/volver","§7Volver al Gremio"));
        v.inv.setItem(53,uiItem("§c§lCerrar","astral:ui_r/cerrar"));
        p.openInventory(v.inv);
    }
    int pieces(Player p,String k){return ((AstralSets)Bukkit.getPluginManager().getPlugin("AstralSets")).huntPieces(p,k);}
    boolean ready(Player p,String k,long ms){String id=path(p)+"cooldowns."+k;long now=System.currentTimeMillis();if(data.getLong(id)>now)return false;data.set(id,now+ms);dirty=true;return true;}
    void heal(Player p,double amount){if(!p.isDead()){var e=new EntityRegainHealthEvent(p,p.getAttribute(Attribute.MAX_HEALTH).getValue()*amount,EntityRegainHealthEvent.RegainReason.CUSTOM);Bukkit.getPluginManager().callEvent(e);if(!e.isCancelled())p.setHealth(Math.min(p.getAttribute(Attribute.MAX_HEALTH).getValue(),p.getHealth()+e.getAmount()));}}
    boolean enemy(Entity e){return e instanceof Mob&&!(e instanceof AbstractVillager)&&!(e instanceof Tameable t&&t.isTamed())&&!e.isInvulnerable()&&!e.isDead()&&Collections.disjoint(e.getScoreboardTags(),Set.of("astral.mascota","astral.invocacion","astral.no_combat_xp","asw.protected"));}
    @EventHandler(priority=EventPriority.HIGHEST,ignoreCancelled=true) public void setDamage(EntityDamageByEntityEvent e){
        if(extra||!(e.getDamager() instanceof Player p)||!enabled(p)||!enemy(e.getEntity())||!eligible(p))return;
        boolean bonus=pieces(p,"colmena")>=2&&(e.getEntity() instanceof Spider)||pieces(p,"eclipse")>=2&&e.getEntity() instanceof LivingEntity l&&l.getHealth()<l.getAttribute(Attribute.MAX_HEALTH).getValue()*.5||pieces(p,"brasas")>=2&&p.getWorld().getEnvironment()==World.Environment.NETHER||pieces(p,"vacio")>=2&&p.getWorld().getEnvironment()==World.Environment.THE_END;
        if(bonus)e.setDamage(e.getDamage()*1.05);
    }
    @EventHandler(priority=EventPriority.MONITOR,ignoreCancelled=true) public void setAfter(EntityDamageByEntityEvent e){
        if(extra||e.getFinalDamage()<=0||!(e.getDamager() instanceof Player p)||!eligible(p)||!enemy(e.getEntity())||!(e.getEntity() instanceof LivingEntity target))return;
        if(pieces(p,"eclipse")==4&&ready(p,"sangre",1000))heal(p,.02);
        if(pieces(p,"colmena")==4&&ready(p,"plaga",8000))for(int n=1;n<=3;n++)Bukkit.getScheduler().runTaskLater(this,()->{
            if(!eligible(p)||pieces(p,"colmena")!=4||target.isDead()||!nearbyEntity(p,target,16))return;
            extra=true;try{target.damage(getConfig().getDouble("sword."+tier(p))*.15,p);}finally{extra=false;}
        },n*20);
        if(pieces(p,"vacio")==4&&ready(p,"agujero",20000)){
            int n=0;for(Entity x:target.getNearbyEntities(5,5,5))if(enemy(x)&&x instanceof LivingEntity l&&n++<6){Vector v=target.getLocation().toVector().subtract(x.getLocation().toVector());extra=true;try{l.damage(getConfig().getDouble("sword."+tier(p))*.25,p);}finally{extra=false;}if(l.getLastDamageCause()!=null&&!l.getLastDamageCause().isCancelled()&&v.lengthSquared()>.01)x.setVelocity(v.normalize().multiply(.6).setY(.15));}
        }
    }
    @EventHandler(priority=EventPriority.HIGHEST,ignoreCancelled=true) public void phoenix(EntityDamageEvent e){if(e.getEntity() instanceof Player p&&eligible(p)&&pieces(p,"brasas")==4&&e.getFinalDamage()>=p.getHealth()&&e.getCause()!=EntityDamageEvent.DamageCause.VOID&&ready(p,"fenix",300000)){e.setCancelled(true);p.setHealth(p.getAttribute(Attribute.MAX_HEALTH).getValue()*.3);p.sendMessage("§6¡Fénix te devuelve a la pelea! (5 min de recarga)");}}
    @EventHandler public void npc(PlayerInteractEntityEvent e){if(e.getHand()==EquipmentSlot.HAND&&e.getRightClicked().getUniqueId().toString().equals(getConfig().getString("npc"))){e.setCancelled(true);if(enabled(e.getPlayer()))open(e.getPlayer(),1);}}
    @EventHandler public void click(InventoryClickEvent e){
        if(!(e.getView().getTopInventory().getHolder() instanceof View v))return;
        e.setCancelled(true);
        if(!(e.getWhoClicked() instanceof Player p)||!enabled(p)||e.getClickedInventory()!=v.inv||!e.getClick().isLeftClick())return;
        int s=e.getRawSlot();
        if(s==53){p.closeInventory();return;}
        if("gremio".equals(v.mode)){
            if(s==45){p.closeInventory();p.performCommand("menu");return;}
            if(s==38)open(p,Math.max(1,v.level-1));
            else if(s==42)open(p,Math.min(5,v.level+1));
            else if(s==48){claim(p);open(p,v.level);}
            else if(s==49||(s==4&&hunts.containsKey(p.getUniqueId())))openContract(p);
            else if(s==50)openRank(p);
            else for(int i=0;i<4;i++){
                if(s==28+i*2){accept(p,IDS[i],v.level);if(hunts.containsKey(p.getUniqueId()))openContract(p);else p.closeInventory();return;}
                if(s==10+i*2||s==37+i*2){openCraft(p,IDS[i]);return;}
            }
        }else if("contrato".equals(v.mode)){
            if(s==45){open(p,1);return;}
            if(s==29){Hunt h=hunts.get(p.getUniqueId());if(h!=null&&h.boss==null&&h.kills>=goal(h)&&eligible(p)&&survival(p,h.kind)){p.closeInventory();summon(p,h);}else p.sendMessage("§eTodavía no podés invocar al jefe (completá las bajas en su mundo).");}
            else if(s==31){claim(p);openContract(p);}
            else if(s==33){cancel(p);open(p,1);}
        }else if("fabricar".equals(v.mode)){
            if(s==45){open(p,1);return;}
            int[] slots={20,21,23,24};
            for(int i=0;i<4;i++)if(s==slots[i]){craft(p,v.kind,PIECES[i]);openCraft(p,v.kind);return;}
        }else{
            if(s==45)open(p,1);
        }
    }
    @EventHandler public void drag(InventoryDragEvent e){if(e.getView().getTopInventory().getHolder() instanceof View)e.setCancelled(true);}
    void visibility(Player p){
        String npcId=getConfig().getString("npc");if(npcId!=null)try{Entity npc=Bukkit.getEntity(UUID.fromString(npcId));if(npc!=null){if(enabled(p))p.showEntity(this,npc);else p.hideEntity(this,npc);}}catch(IllegalArgumentException ex){getLogger().warning("UUID de Maestra inválido");}
        for(Hunt h:hunts.values()){
            Set<UUID> ids=new HashSet<>(h.adds);if(h.boss!=null)ids.add(h.boss);
            for(UUID id:ids){Entity entity=Bukkit.getEntity(id);if(entity!=null){if(enabled(p)&&h.fighters.contains(p.getUniqueId()))p.showEntity(this,entity);else p.hideEntity(this,entity);}}
        }
    }
    @EventHandler public void join(PlayerJoinEvent e){permission(e.getPlayer());visibility(e.getPlayer());if(enabled(e.getPlayer()))fixHelmets(e.getPlayer());}
    @EventHandler public void quit(PlayerQuitEvent e){Hunt h=hunts.get(e.getPlayer().getUniqueId());if(h!=null)retreat(h);BossBar b=shownBars.remove(e.getPlayer().getUniqueId());if(b!=null)e.getPlayer().hideBossBar(b);var a=access.remove(e.getPlayer().getUniqueId());if(a!=null)e.getPlayer().removeAttachment(a);}
    @EventHandler public void world(PlayerChangedWorldEvent e){Hunt h=hunts.get(e.getPlayer().getUniqueId());if(h!=null)retreat(h);BossBar b=shownBars.remove(e.getPlayer().getUniqueId());if(b!=null)e.getPlayer().hideBossBar(b);e.getPlayer().resetPlayerTime();visibility(e.getPlayer());}
    @EventHandler public void died(PlayerDeathEvent e){Hunt h=hunts.get(e.getEntity().getUniqueId());if(h!=null)retreat(h);BossBar b=shownBars.remove(e.getEntity().getUniqueId());if(b!=null)e.getEntity().hideBossBar(b);}
    @EventHandler(priority=EventPriority.MONITOR,ignoreCancelled=true) public void gameMode(PlayerGameModeChangeEvent e){if(e.getNewGameMode()!=GameMode.SURVIVAL&&e.getNewGameMode()!=GameMode.ADVENTURE){Hunt h=hunts.get(e.getPlayer().getUniqueId());if(h!=null)retreat(h);}}
    @EventHandler public void loaded(EntitiesLoadEvent e){for(Entity npc:e.getEntities())if(npc.getUniqueId().toString().equals(getConfig().getString("npc")))for(Player p:e.getWorld().getPlayers())visibility(p);for(Entity x:e.getEntities())if((x.getPersistentDataContainer().has(key("encounter"))||x.getPersistentDataContainer().has(key("add"))||x.getPersistentDataContainer().has(key("clone"))) ){Hunt h=encounter(x);if(h==null||!x.getUniqueId().equals(h.boss)&&!h.adds.contains(x.getUniqueId()))x.remove();}}
    @EventHandler public void commands(PlayerCommandSendEvent e){if(!enabled(e.getPlayer()))e.getCommands().removeIf(c->c.equals("cazas")||c.equals("astralcazas:cazas"));}
    @Override public boolean onCommand(CommandSender s,Command c,String label,String[] a){
        if(a.length==2&&a[0].equals("publico")&&s.hasPermission("astral.cazas.admin")){if(!Set.of("si","no").contains(a[1]))return true;publico=a[1].equals("si");getConfig().set("publico",publico);saveConfig();for(Player p:Bukkit.getOnlinePlayers()){permission(p);visibility(p);if(!enabled(p)){Hunt h=hunts.get(p.getUniqueId());if(h!=null)retreat(h);if(p.getOpenInventory().getTopInventory().getHolder() instanceof View)p.closeInventory();}}s.sendMessage("Cazas público: "+publico);return true;}
        if(!(s instanceof Player p)||!enabled(p)){s.sendMessage("Este sistema todavía está en preparación.");return true;}
        try{if(a.length==0)open(p,1);else switch(a[0]){
            case "aceptar"->{if(a.length==3)accept(p,a[1],Integer.parseInt(a[2]));else p.sendMessage("§7Uso: /cazas aceptar <colmena|eclipse|brasas|vacio> <1..5>");}
            case "prueba"->{if(a.length==3&&owner(p)&&p.hasPermission("astral.cazas.admin")&&p.getWorld().getName().equals("sala_dueno")&&eligible(p)&&!hunts.containsKey(p.getUniqueId())&&Arrays.asList(IDS).contains(a[1])){int level=Integer.parseInt(a[2]);if(level>=1&&level<=5){Hunt h=new Hunt(p.getUniqueId(),a[1],level,tier(p),Math.clamp(score(p,"astral.renac",0),0,100),0);h.trial=true;h.kills=goal(h);hunts.put(h.owner,h);if(!summon(p,h))hunts.remove(h.owner);}}}
            case "equipo"->{if(a.length==2&&owner(p)&&p.hasPermission("astral.cazas.admin")&&Arrays.asList(IDS).contains(a[1])&&p.getWorld().getName().equals("sala_dueno")){for(String piece:PIECES)p.getInventory().addItem(armor(a[1],piece)).values().forEach(i->p.getWorld().dropItem(p.getLocation(),i));}}
            case "cancelar"->cancel(p);case "cobrar"->claim(p);case "ranking"->rank(p);
            case "invocar"->{Hunt h=hunts.get(p.getUniqueId());if(h!=null&&h.boss==null&&h.kills>=goal(h)&&eligible(p)&&survival(p,h.kind))summon(p,h);}
            case "fabricar"->{if(a.length==3)craft(p,a[1],a[2]);}
            case "maestra"->{if(p.hasPermission("astral.cazas.admin")&&p.getWorld().getName().equals("lobby")&&!getConfig().contains("npc")){Mob npc=spawn("astral_npc_maestra_gremio",p.getLocation());if(npc!=null){getConfig().set("npc",npc.getUniqueId().toString());saveConfig();for(Player viewer:npc.getWorld().getPlayers())if(!enabled(viewer))viewer.hideEntity(this,npc);}}}
            default->p.sendMessage("§7/cazas · aceptar <caza> <1..5> · invocar · cobrar · cancelar · ranking · fabricar");
        }}catch(NumberFormatException ex){p.sendMessage("§cUsá un nivel del 1 al 5.");}return true;
    }
}
