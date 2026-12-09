package astral;

import java.io.File;
import java.time.*;
import java.time.temporal.TemporalAdjusters;
import java.util.*;
import net.kyori.adventure.text.Component;
import org.bukkit.*;
import org.bukkit.attribute.*;
import org.bukkit.command.*;
import org.bukkit.configuration.ConfigurationSection;
import org.bukkit.configuration.file.YamlConfiguration;
import org.bukkit.entity.*;
import org.bukkit.event.*;
import org.bukkit.event.entity.*;
import org.bukkit.event.inventory.*;
import org.bukkit.event.player.*;
import org.bukkit.event.world.WorldLoadEvent;
import org.bukkit.inventory.*;
import org.bukkit.plugin.java.JavaPlugin;

/** E8: eventos y un pulso por segundo sólo sobre copias activas. Sin NBT por golpe. */
public final class AstralMazmods extends JavaPlugin implements Listener {
    static final String[] AFFIX={"explosivos","sangrientos","enjambre","escudados","tormenta","furia_jefe"};
    static final String[] BLESS={"botin_doble","curacion_matar","prisa"};
    static final String[] GRADES={"C","B","A","S","S+"};
    static final UUID OWNER=UUID.fromString("20e59728-e27a-35f1-9062-ab65fa0453b8");
    static class Run {
        final String world,key,week,affix,bless; final long start=System.currentTimeMillis();
        final Set<UUID> members=new HashSet<>(); final Set<String> secrets=new HashSet<>(),solved=new HashSet<>();
        final Map<UUID,LivingEntity> mobs=new HashMap<>(); final Map<UUID,Integer> combo=new HashMap<>();
        final Map<UUID,Long> hit=new HashMap<>(); int tier=1;
        final Map<String,Integer> steps=new HashMap<>(); final Set<String> playing=new HashSet<>();
        final Set<String> hinted=new HashSet<>(); final Map<String,boolean[]> leverStates=new HashMap<>();
        final Map<UUID,Double> received=new HashMap<>();
        int spawns;final Set<UUID> extra=new HashSet<>();
        Run(String w,String k,String week,String a,String b){world=w;key=k;this.week=week;affix=a;bless=b;}
    }
    final Map<String,Run> runs=new HashMap<>(); final Map<String,String> worlds=new HashMap<>();
    final Map<UUID,org.bukkit.permissions.PermissionAttachment> permissions=new HashMap<>();
    YamlConfiguration state; File stateFile; AstralMazSecrets secrets; boolean publico; long pulse;
    String week,affix,bless; Papi papi;
    AstralPuzzleDisplay displays;
    TextDisplay sign;
    static final class View implements InventoryHolder {public Inventory getInventory(){return null;}}
    @Override public void onEnable(){
        displays=new AstralPuzzleDisplay(this);saveDefaultConfig();publico=getConfig().getBoolean("publico",false);
        for(String k:getConfig().getConfigurationSection("dungeons").getKeys(false))
            for(String w:getConfig().getStringList("dungeons."+k+".worlds"))worlds.put(w,k);
        stateFile=new File(getDataFolder(),"estado.yml");state=YamlConfiguration.loadConfiguration(stateFile);
        secrets=new AstralMazSecrets(this);rollover(Instant.now());makeSign();
        Bukkit.getPluginManager().registerEvents(this,this);
        if(Bukkit.getPluginManager().isPluginEnabled("PlaceholderAPI")){papi=new Papi(this);papi.register();}
        for(Player p:Bukkit.getOnlinePlayers())permission(p);
        Bukkit.getScheduler().runTaskTimer(this,this::pulse,20,20);
    }
    @Override public void onDisable(){if(displays!=null)displays.close();for(Run r:new ArrayList<>(runs.values()))abort(r);if(sign!=null)sign.remove();save();if(papi!=null)papi.unregister();}
    void makeSign(){
        if(sign!=null)sign.remove();World w=Bukkit.getWorld(getConfig().getString("sign.world",""));if(w==null)return;
        sign=w.spawn(new Location(w,getConfig().getDouble("sign.x"),getConfig().getDouble("sign.y"),getConfig().getDouble("sign.z")),TextDisplay.class,e->{
            e.setVisibleByDefault(false);e.setPersistent(false);e.setBillboard(Display.Billboard.CENTER);e.setLineWidth(250);
            e.text(Component.text("Mazmorras de la semana\n"+label(affix)+" + "+label(bless)+"\n/mazmods"));
        });
        for(Player p:Bukkit.getOnlinePlayers())if(enabled(p))p.showEntity(this,sign);
    }
    void save(){try{state.save(stateFile);}catch(Exception ex){throw new IllegalStateException("No se pudo guardar E8",ex);}}
    public boolean enabled(Player p){return publico||p.getUniqueId().equals(OWNER)||p.getName().equalsIgnoreCase("ByTrainx");}
    void permission(Player p){var a=permissions.computeIfAbsent(p.getUniqueId(),id->p.addAttachment(this));a.setPermission("astral.mazmods.ver",enabled(p));}
    static String weekAt(Instant instant,ZoneId zone){
        ZonedDateTime now=instant.atZone(zone);
        var monday=now.toLocalDate().with(TemporalAdjusters.previousOrSame(DayOfWeek.MONDAY)).atTime(5,0).atZone(zone);
        return (now.isBefore(monday)?monday.minusWeeks(1):monday).toLocalDate().toString();
    }
    void rollover(Instant now){
        String next=weekAt(now,ZoneId.of(getConfig().getString("timezone")));
        if(next.equals(week))return;
        String old=state.getString("week");
        if(old!=null&&!old.equals(next)){
            var waiting=state.getStringList("unclosed");if(!waiting.contains(old))waiting.add(old);state.set("unclosed",waiting);
        }
        week=next;Random random=new Random(next.hashCode()^0xA57A1L);
        affix=AFFIX[random.nextInt(AFFIX.length)];bless=BLESS[random.nextInt(BLESS.length)];
        state.set("week",week);state.set("affix",affix);state.set("bless",bless);save();
        closeWaiting();
    }
    void closeWaiting(){var waiting=state.getStringList("unclosed");boolean changed=false;
        for(String old:new ArrayList<>(waiting))if(runs.values().stream().noneMatch(r->r.week.equals(old))){closeWeek(old);waiting.remove(old);changed=true;}
        if(changed){state.set("unclosed",waiting);save();}
    }
    void closeWeek(String old){
        ConfigurationSection ranks=state.getConfigurationSection("rank."+old);
        if(ranks==null)return;
        for(String key:ranks.getKeys(false)){
            var top=top(old,key);int pos=0;
            for(String id:top.subList(0,Math.min(3,top.size()))){pos++;
                String path="prizes."+old+"_"+key+"_"+pos;
                if(state.contains(path))continue;
                state.set(path+".owner",id);state.set(path+".position",pos);state.set(path+".next",0);
            }
        }
    }
    List<String> top(String wk,String key){
        var sec=state.getConfigurationSection("rank."+wk+"."+key);if(sec==null)return new ArrayList<>();
        var ids=new ArrayList<>(sec.getKeys(false));ids.sort(Comparator
            .<String>comparingInt(id->sec.getInt(id+".tier",1)).reversed()
            .thenComparing(Comparator.<String>comparingInt(id->sec.getInt(id+".grade")).reversed())
            .thenComparingLong(id->sec.getLong(id+".millis")).thenComparing(id->id));return ids;
    }
    void prizes(Player p){
        if(!enabled(p))return;var sec=state.getConfigurationSection("prizes");if(sec==null)return;
        for(String id:sec.getKeys(false)){
            String path="prizes."+id;if(!p.getUniqueId().toString().equals(state.getString(path+".owner")))continue;
            var commands=getConfig().getStringList("rewards."+state.getInt(path+".position"));
            for(int i=state.getInt(path+".next");i<commands.size();i++){
                // Guarda antes de ejecutar: ante caída abrupta evita duplicar un premio económico.
                state.set(path+".next",i+1);save();Bukkit.dispatchCommand(Bukkit.getConsoleSender(),commands.get(i).replace("{player}",p.getName()));
            }
        }
    }
    public void begin(String world){
        if(!worlds.containsKey(world))return;
        Run previous=runs.get(world);if(previous!=null)abort(previous);
        // mazpuntaje inicio se llama antes del teletransporte del grupo.
        Bukkit.getScheduler().runTaskLater(this,()->{
            World w=Bukkit.getWorld(world);if(w==null||w.getPlayers().isEmpty())return;
            for(Player p:w.getPlayers()){clearGrade(p);state.set("pending."+p.getUniqueId(),null);}
            save();
            if(w.getPlayers().stream().anyMatch(p->!enabled(p)))return;
            Run r=new Run(world,worlds.get(world),week,affix,bless);
            for(Player p:w.getPlayers()){r.members.add(p.getUniqueId());entry(p,r);}
            runs.put(world,r);secrets.reset(r);for(LivingEntity e:w.getLivingEntities())apply(e,r);
        },1);
    }
    void entry(Player p,Run r){
        if(r.affix.equals("enjambre"))p.addScoreboardTag("astral.e8.enjambre");
        p.sendTitle("","§6Semana: §f"+label(r.affix)+" §7+ §a"+label(r.bless),5,35,10);
        p.sendMessage("§7Esta copia: §e"+label(r.affix)+" §7+ §a"+label(r.bless)+"§7. /mazmods para ver el reporte.");
    }
    static String desc(String id){return switch(id){
        case "botin_doble"->"Doble chance de objetos raros.";
        case "curacion_matar"->"Cada mob que matás te cura 3% de tu vida.";
        case "prisa"->"Tenés Prisa: pegás y picás más rápido.";
        case "explosivos"->"Los mobs explotan al morir: alejate de la marca.";
        case "sangrientos"->"Los mobs dejan un charco que daña 5 s.";
        case "enjambre"->"30% más mobs, pero con 20% menos de vida.";
        case "escudados"->"Los mobs casi no reciben daño hasta 3 golpes seguidos.";
        case "tormenta"->"Cada 10 s cae una marca donde estás: movete.";
        case "furia_jefe"->"El jefe corre 25% más rápido.";
        default->"";};}
    int mobTier(LivingEntity e){
        for(int t=10;t>=1;t--)if(e.getScoreboardTags().contains("astral.mt"+t)||e.getScoreboardTags().contains("astral.jm"+t))return t;
        var o=Bukkit.getScoreboardManager().getMainScoreboard().getObjective("astral.mt");
        if(o!=null){var s=o.getScore(e.getUniqueId().toString());if(s.isScoreSet())return Math.clamp(s.getScore(),1,10);}
        return 1;}
    static String label(String id){return switch(id){case "botin_doble"->"Raros x2";case "curacion_matar"->"Curación al matar";
        case "furia_jefe"->"Furia del Jefe";default->id.substring(0,1).toUpperCase(Locale.ROOT)+id.substring(1);};}
    void score(Player p,String obj,int value){var board=Bukkit.getScoreboardManager().getMainScoreboard();var o=board.getObjective(obj);if(o==null)o=board.registerNewObjective(obj,"dummy");o.getScore(p.getName()).setScore(value);}
    public static int points(long millis,int target,int falls,int found,double damageHearts,int mobs){
        return (int)Math.round(Math.max(0,Math.min(100,70+Math.min(3,found)*8+Math.min(6,mobs*.1)
            -Math.min(30,Math.max(0,millis/1000d/target-1)*20)-Math.min(40,falls*10)-Math.min(20,damageHearts*.5))));
    }
    static int grade(int points){return points>=95?4:points>=85?3:points>=70?2:points>=50?1:0;}
    /** AstralEstadisticas entrega su conteo antes de descartar la copia. */
    public void finish(String world,Map<UUID,double[]> stats){
        Run r=runs.get(world);World w=Bukkit.getWorld(world);if(r==null||w==null)return;
        if(w.getPlayers().stream().anyMatch(p->!enabled(p))){abort(r);return;}
        int falls=0,mobs=0;for(UUID id:r.members){double[] n=stats.getOrDefault(id,new double[2]);falls+=(int)n[0];mobs+=(int)n[1];}
        double incoming=r.received.values().stream().mapToDouble(Double::doubleValue).sum()/Math.max(1,r.members.size());
        long millis=Math.max(1,System.currentTimeMillis()-r.start);
        int pts=points(millis,getConfig().getInt("dungeons."+r.key+".target"),falls,r.secrets.size(),incoming,mobs),g=grade(pts);
        for(UUID id:r.members){Player p=Bukkit.getPlayer(id);if(p==null||p.getWorld()!=w||p.getScoreboardTags().contains("astral.sincofre"))continue;
            String path="reports."+id;state.set(path+".key",r.key);state.set(path+".grade",g);state.set(path+".points",pts);
            state.set(path+".millis",millis);state.set(path+".falls",falls);state.set(path+".secrets",r.secrets.size());
            state.set(path+".damage",incoming);state.set(path+".mobs",mobs);
            state.createSection("pending."+id,Map.of("key",r.key,"grade",g));
            clearGrade(p);score(p,"astral.e8nota",Math.min(6,g+3));p.addScoreboardTag("astral.e8.nota."+Math.min(6,g+3));if(!publico)p.addScoreboardTag("astral.e8.piloto");
            String rank="rank."+r.week+"."+r.key+"."+id;
            int ot=state.getInt(rank+".tier",1);
            if(!state.contains(rank)||r.tier>ot||r.tier==ot&&(g>state.getInt(rank+".grade")||g==state.getInt(rank+".grade")&&millis<state.getLong(rank+".millis"))){
                state.set(rank+".grade",g);state.set(rank+".millis",millis);state.set(rank+".name",p.getName());state.set(rank+".tier",r.tier);
            }
            p.sendMessage("§6Reporte E8: §f"+GRADES[g]+" §7· "+pts+" puntos · "+r.secrets.size()+"/3 secretos · "+mobs+" mobs · /mazmods");
            Bukkit.getScheduler().runTaskLater(this,()->{if(p.isOnline()&&enabled(p))p.sendTitle("","§6Nota "+GRADES[g]+" §7· §e"+pts+" pts §7· "+r.secrets.size()+"/3 secretos",5,40,10);},65);
        }
        save();abort(r);
    }
    void claim(Player p,String key){
        String path="pending."+p.getUniqueId();if(!enabled(p)||!key.equals(state.getString(path+".key")))return;
        int g=state.getInt(path+".grade");state.set(path,null);save();
        if(g>0)Bukkit.dispatchCommand(Bukkit.getConsoleSender(),"loot give "+p.getName()+" loot astral:item/gema_luminica");
        if(g>=2)Bukkit.dispatchCommand(Bukkit.getConsoleSender(),"loot give "+p.getName()+" loot astral:item/cristal_refinado");
        if(g>=3)Bukkit.dispatchCommand(Bukkit.getConsoleSender(),"loot give "+p.getName()+" loot astral:item/gema_luminica_perfecta");
        if(g==4)Bukkit.dispatchCommand(Bukkit.getConsoleSender(),"loot give "+p.getName()+" loot astral:item/chispa_astral");
        p.sendMessage("§6Extra del cofre E8: nota "+GRADES[g]+".");
        clearGrade(p);
    }
    void abort(Run r){
        runs.remove(r.world,r);secrets.restore(r);
        for(UUID id:r.members){Player p=Bukkit.getPlayer(id);if(p!=null)p.removeScoreboardTag("astral.e8.enjambre");}
        for(LivingEntity e:r.mobs.values()){remove(e,Attribute.MAX_HEALTH,"swarm");remove(e,Attribute.MOVEMENT_SPEED,"fury");if(r.extra.contains(e.getUniqueId()))e.remove();}
    }
    boolean member(Player p,Run r){return r!=null&&enabled(p)&&r.members.contains(p.getUniqueId())&&!p.getScoreboardTags().contains("astral.sincofre")&&p.getGameMode()!=GameMode.SPECTATOR;}
    boolean hostile(LivingEntity e){return !(e instanceof Player||e instanceof ArmorStand||e instanceof Tameable)&&!e.isInvulnerable()
        &&e.getScoreboardTags().stream().anyMatch(t->t.startsWith("ad.")||t.equals("fosa.mob")||t.equals("nave.mob")||t.endsWith(".jefe"));}
    boolean boss(LivingEntity e){return e.getScoreboardTags().stream().anyMatch(t->t.equals("ad.boss.scaled")||t.endsWith(".jefe"))||Bukkit.getPluginManager().isPluginEnabled("MythicMobs")&&MM.boss(e);}
    void apply(LivingEntity e,Run r){
        if(!e.isValid()||!hostile(e)||r.mobs.putIfAbsent(e.getUniqueId(),e)!=null)return;
        if(r.affix.equals("enjambre")&&!boss(e)){
            // Las cinco mazmorras de tanda2 aumentan su cola con wave_hook; Fosa/Nave usan apariciones por evento.
            if(!e.getScoreboardTags().contains("astral.e8.extra")&&e.getScoreboardTags().stream().noneMatch(t->t.endsWith(".wave"))){
                int before=(int)Math.ceil(r.spawns*.3);r.spawns++;
                if((int)Math.ceil(r.spawns*.3)>before)duplicate(e,r);
            }
            double ratio=e.getHealth()/Math.max(1,e.getMaxHealth());modify(e,Attribute.MAX_HEALTH,"swarm",-.2);e.setHealth(Math.max(.1,Math.min(e.getMaxHealth(),ratio*e.getMaxHealth())));
        }
        if(r.affix.equals("furia_jefe")&&boss(e))modify(e,Attribute.MOVEMENT_SPEED,"fury",.25);
    }
    void duplicate(LivingEntity source,Run r){
        LivingEntity clone;
        if(Bukkit.getPluginManager().isPluginEnabled("MythicMobs"))clone=MM.clone(source);
        else{Entity entity=source.getWorld().spawnEntity(source.getLocation(),source.getType());clone=entity instanceof LivingEntity living?living:null;}
        if(clone==null)return;
        clone.addScoreboardTag("astral.e8.extra");source.getScoreboardTags().forEach(clone::addScoreboardTag);
        for(Attribute attr:List.of(Attribute.MAX_HEALTH,Attribute.ATTACK_DAMAGE,Attribute.ARMOR,Attribute.ARMOR_TOUGHNESS,Attribute.MOVEMENT_SPEED,Attribute.SCALE)){
            var from=source.getAttribute(attr);var to=clone.getAttribute(attr);if(from!=null&&to!=null)to.setBaseValue(from.getValue());
        }
        clone.addScoreboardTag("astral.seen");clone.setHealth(clone.getMaxHealth());
        if(clone.getEquipment()!=null&&source.getEquipment()!=null){clone.getEquipment().setArmorContents(source.getEquipment().getArmorContents());clone.getEquipment().setItemInMainHand(source.getEquipment().getItemInMainHand());}
        if(clone instanceof Mob mob){mob.setRemoveWhenFarAway(false);if(source instanceof Mob from)mob.setTarget(from.getTarget());}
        r.extra.add(clone.getUniqueId());apply(clone,r);
    }
    void modify(LivingEntity e,Attribute attr,String id,double value){var a=e.getAttribute(attr);if(a!=null&&a.getModifier(new NamespacedKey(this,id))==null)a.addTransientModifier(new AttributeModifier(new NamespacedKey(this,id),value,AttributeModifier.Operation.MULTIPLY_SCALAR_1));}
    void remove(LivingEntity e,Attribute attr,String id){var a=e.getAttribute(attr);if(a!=null)a.removeModifier(new NamespacedKey(this,id));}
    @EventHandler(priority=EventPriority.MONITOR,ignoreCancelled=true) public void spawn(CreatureSpawnEvent e){
        Run r=runs.get(e.getEntity().getWorld().getName());if(r!=null)for(int delay:new int[]{5,20})Bukkit.getScheduler().runTaskLater(this,()->{if(runs.get(r.world)==r)apply(e.getEntity(),r);},delay);
    }
    @EventHandler(priority=EventPriority.HIGHEST,ignoreCancelled=true) public void shield(EntityDamageByEntityEvent ev){
        if(!(ev.getEntity() instanceof LivingEntity e)||!hostile(e))return;Run r=runs.get(e.getWorld().getName());
        Entity source=ev.getDamager();if(source instanceof Projectile pr&&pr.getShooter() instanceof Entity a)source=a;
        if(!(source instanceof Player p)||!member(p,r)||!r.affix.equals("escudados"))return;
        long now=System.currentTimeMillis();UUID id=e.getUniqueId();int combo=now-r.hit.getOrDefault(id,0L)>2000?1:r.combo.getOrDefault(id,0)+1;
        r.hit.put(id,now);r.combo.put(id,combo);
        if(combo<3){ev.setDamage(ev.getDamage()*.2);p.sendActionBar(Component.text("Escudo: "+combo+"/3 · seguí el combo"));}
        else if(combo==3)p.sendActionBar(Component.text("¡Escudo roto!"));
    }
    @EventHandler(priority=EventPriority.MONITOR,ignoreCancelled=true) public void damage(EntityDamageEvent ev){
        if(!(ev.getEntity() instanceof Player p))return;Run r=runs.get(p.getWorld().getName());if(member(p,r))r.received.merge(p.getUniqueId(),Math.min(ev.getFinalDamage(),p.getHealth()+p.getAbsorptionAmount())/Math.max(1,p.getMaxHealth()),Double::sum);
    }
    @EventHandler(priority=EventPriority.MONITOR) public void death(EntityDeathEvent ev){
        LivingEntity e=ev.getEntity();Run r=runs.get(e.getWorld().getName());if(r==null||!hostile(e))return;
        r.tier=Math.max(r.tier,mobTier(e));r.mobs.remove(e.getUniqueId());r.combo.remove(e.getUniqueId());r.hit.remove(e.getUniqueId());
        Player p=e.getKiller();if(p!=null&&member(p,r)&&r.bless.equals("curacion_matar"))p.setHealth(Math.min(p.getMaxHealth(),p.getHealth()+p.getMaxHealth()*.03));
        if(r.affix.equals("explosivos"))hazard(r,e.getLocation(),1,1);
        else if(r.affix.equals("sangrientos"))for(int t=1;t<=5;t++)hazard(r,e.getLocation(),t,2);
    }
    void hazard(Run r,Location at,int seconds,int kind){
        World w=at.getWorld();mark(r,at,kind);
        Bukkit.getScheduler().runTaskLater(this,()->{
            if(runs.get(r.world)!=r)return;
            if(kind==2)mark(r,at,kind);
            if(kind==3)w.strikeLightningEffect(at);
            for(Player p:w.getPlayers())if(member(p,r)&&p.getLocation().distanceSquared(at)<=9){p.damage(kind==1?6:2);}
        },seconds*20L);
    }
    void mark(Run r,Location at,int kind){for(Player p:at.getWorld().getPlayers())if(member(p,r)){
        for(int i=0;i<24;i++){double angle=i*Math.PI/12;Location dot=at.clone().add(Math.cos(angle)*3,.1,Math.sin(angle)*3);
            p.spawnParticle(Particle.DUST,dot,1,0,0,0,0,new Particle.DustOptions(kind==2?Color.RED:kind==3?Color.AQUA:Color.ORANGE,1));}
        if(p.getLocation().distanceSquared(at)<49)p.sendActionBar(Component.text(kind==1?"¡Explosión en 1 segundo!":kind==3?"¡Rayo marcado en el piso!":"¡Salí del charco rojo!"));
    }}
    /** E7 Brújula Astral consulta secretos/acertijos pendientes de la copia actual sin cargar chunks. */
    public List<Map.Entry<String,Location>> nearbySecrets(Player p,double range){return secrets==null?List.of():secrets.nearbySecrets(p,range);}
    /** E7 multiplica la probabilidad final; no suma otra tirada ni duplica el objeto. */
    public double rareMultiplier(Player p){Run r=runs.get(p.getWorld().getName());return member(p,r)&&r.bless.equals("botin_doble")?2:1;}
    void pulse(){
        pulse++;rollover(Instant.now());
        for(Run r:new ArrayList<>(runs.values())){
            World w=Bukkit.getWorld(r.world);if(w==null||w.getPlayers().isEmpty()||w.getPlayers().stream().anyMatch(p->!enabled(p))){abort(r);continue;}
            if(System.currentTimeMillis()-r.start>7200000){abort(r);continue;}
            r.mobs.values().removeIf(e->!e.isValid());
            for(Player p:w.getPlayers())if(member(p,r)){
                if(r.bless.equals("prisa"))p.addPotionEffect(new org.bukkit.potion.PotionEffect(org.bukkit.potion.PotionEffectType.HASTE,40,0,true,false));
                if(r.affix.equals("tormenta")&&pulse%10==0)hazard(r,p.getLocation(),1,3);
            }
            secrets.tick(r);
        }
        if(pulse%60==0)for(Player p:Bukkit.getOnlinePlayers())prizes(p);
        closeWaiting();
        if(pulse%60==0&&sign!=null)sign.text(Component.text("Mazmorras de la semana\n"+label(affix)+" + "+label(bless)+"\n/mazmods"));
    }
    String line(Player p){if(!enabled(p))return "";Run r=runs.get(p.getWorld().getName());return "§6Semana: §e"+label(r==null?affix:r.affix)+" §7+ §a"+label(r==null?bless:r.bless);}
    void clearGrade(Player p){score(p,"astral.e8nota",0);for(int n=3;n<=6;n++)p.removeScoreboardTag("astral.e8.nota."+n);p.removeScoreboardTag("astral.e8.piloto");}
    @EventHandler public void join(PlayerJoinEvent e){Player p=e.getPlayer();p.removeScoreboardTag("astral.e8.enjambre");clearGrade(p);permission(p);if(sign!=null&&enabled(p))p.showEntity(this,sign);Bukkit.getScheduler().runTaskLater(this,()->prizes(p),240);}
    @EventHandler public void quit(PlayerQuitEvent e){permissions.remove(e.getPlayer().getUniqueId());}
    @EventHandler public void worldLoaded(WorldLoadEvent e){if(sign==null&&e.getWorld().getName().equals(getConfig().getString("sign.world")))makeSign();}
    @EventHandler public void change(PlayerChangedWorldEvent e){Player p=e.getPlayer();p.removeScoreboardTag("astral.e8.enjambre");Run r=runs.get(p.getWorld().getName());if(r!=null){if(!enabled(p))abort(r);else if(r.members.contains(p.getUniqueId()))entry(p,r);}}
    private static final String R_TITLE="\uf700\uf710\uf718\uf702\uf711\uf719\uf712\uf71a\uf702\uf713\uf71b\uf714\uf71c\uf702\uf715\uf71d\uf701";
    static final class RankView implements InventoryHolder{public Inventory getInventory(){return null;}}
    ItemStack uiBtn(String model,String name,String... lore){ItemStack item=new ItemStack(Material.PAPER);var m=item.getItemMeta();var ser=net.kyori.adventure.text.serializer.legacy.LegacyComponentSerializer.legacySection();m.setItemModel(NamespacedKey.fromString(model));m.displayName(ser.deserialize(name).decoration(net.kyori.adventure.text.format.TextDecoration.ITALIC,false));m.lore(Arrays.stream(lore).map(s->ser.deserialize(s).decoration(net.kyori.adventure.text.format.TextDecoration.ITALIC,false)).toList());item.setItemMeta(m);return item;}
    ItemStack icon(String id,String name,String... lore){return uiBtn("astral:items_expansion/menu/"+id,"§e§l"+name,lore);}
    void open(Player p){
        Inventory inv=Bukkit.createInventory(new View(),54,Component.text(R_TITLE,net.kyori.adventure.text.format.NamedTextColor.WHITE).font(net.kyori.adventure.key.Key.key("astral","r_mazmorras_semana")));
        // Ref 07-mazmorras-semana: Fila 1 Modificadores (10,12,14,16), Fila 3 Secretos(29), Acertijos(31), Ranking(33), Fila 5 Volver(45), Cerrar(53)
        inv.setItem(10,icon("mod_"+bless,"Bendición: "+label(bless),"§a"+desc(bless),"","§7Ayuda activa esta semana en todas","§7las mazmorras (salvo Infinita)."));
        inv.setItem(12,icon("mod_"+affix,"Afijo: "+label(affix),"§c"+desc(affix),"","§7Desafío activo esta semana.","§7Cambia cada lunes 05:00 AR ("+week+")."));
        String path="reports."+p.getUniqueId();
        if(state.contains(path)){
            int g=state.getInt(path+".grade");String id=g==4?"s_plus":GRADES[g].toLowerCase(Locale.ROOT);
            inv.setItem(14,icon("nota_"+id,"Tu Nota: "+GRADES[g],"§f"+state.getInt(path+".points")+" puntos · "+state.getString(path+".key"),
                "§7Tiempo: §f"+state.getLong(path+".millis")/1000+" s · Caídas: §f"+state.getInt(path+".falls"),
                "§7Secretos: §f"+state.getInt(path+".secrets")+"/3 · Mobs: §f"+state.getInt(path+".mobs"),
                "§7Daño recibido: §f"+String.format(Locale.ROOT,"%.2f",state.getDouble(path+".damage"))+" vidas"));
        }else inv.setItem(14,icon("nota_c","Sin reporte todavía","§7Terminá una mazmorra esta semana","§7para ver tu nota S+ a C."));
        inv.setItem(16,uiBtn("astral:ui_r/furia_jefe","§d§lPuntaje y Notas","§7S+ ≥ 95 · S ≥ 85 · A ≥ 70 · B ≥ 50","§7Cuenta tiempo, caídas, secretos, daño y mobs."));
        inv.setItem(29,uiBtn("astral:ui_r/secretos","§6§lSecretos","§7Cada mazmorra esconde 3 secretos:","§7palanca escondida, pared falsa y cofre parkour.","§7Sumarlos mejora tu nota final."));
        inv.setItem(31,uiBtn("astral:ui_r/acertijos","§b§lAcertijos","§7Salas de acertijo: palancas en orden,","§7placas simultáneas, memoria y piso prohibido."));
        inv.setItem(33,uiBtn("astral:ui_r/ranking","§e§lRanking Semanal","§7Mejores notas y tiempos por mazmorra.","§e» Clic para ver el ranking"));
        inv.setItem(45,uiBtn("astral:ui_r/volver","§e§lVolver","§7Volver al Menú Astral"));
        inv.setItem(53,uiBtn("astral:ui_r/cerrar","§c§lCerrar"));
        p.openInventory(inv);
    }
    void openRanking(Player p){
        Inventory inv=Bukkit.createInventory(new RankView(),54,Component.text(R_TITLE,net.kyori.adventure.text.format.NamedTextColor.WHITE).font(net.kyori.adventure.key.Key.key("astral","r_mazmorras_semana")));
        int idx=0;
        for(String key:getConfig().getConfigurationSection("dungeons").getKeys(false)){
            List<String> lore=new ArrayList<>();int n=0;
            for(String id:top(week,key)){if(++n>3)break;String path="rank."+week+"."+key+"."+id;
                lore.add("§e#"+n+" §f"+state.getString(path+".name")+" §7· §bT"+state.getInt(path+".tier",1)+" §7· §a"+GRADES[state.getInt(path+".grade")]+" §7· "+state.getLong(path+".millis")/1000+"s");}
            lore.add("§8Ordena por tier enfrentado, después nota y tiempo.");
            if(lore.isEmpty())lore.add("§7Sin registros esta semana todavía.");
            int slot=10+(idx/7)*9+(idx%7);idx++;
            inv.setItem(slot,uiBtn("astral:ui_r/ranking","§6§l"+getConfig().getString("dungeons."+key+".name"),lore.toArray(String[]::new)));
        }
        inv.setItem(45,uiBtn("astral:ui_r/volver","§e§lVolver","§7Volver a Mazmorras de la Semana"));
        inv.setItem(53,uiBtn("astral:ui_r/cerrar","§c§lCerrar"));
        p.openInventory(inv);
    }
    void ranking(Player p){for(String key:getConfig().getConfigurationSection("dungeons").getKeys(false)){
        p.sendMessage("§6"+getConfig().getString("dungeons."+key+".name"));int n=0;
        for(String id:top(week,key)){if(++n>3)break;String path="rank."+week+"."+key+"."+id;
            p.sendMessage("§e"+n+". §f"+state.getString(path+".name")+" · §bT"+state.getInt(path+".tier",1)+" §f· "+GRADES[state.getInt(path+".grade")]+" · "+state.getLong(path+".millis")/1000+" s");}
    }}
    @EventHandler public void click(InventoryClickEvent e){
        if(e.getView().getTopInventory().getHolder() instanceof RankView){e.setCancelled(true);if(e.getWhoClicked() instanceof Player p&&enabled(p)){if(e.getRawSlot()==45)open(p);else if(e.getRawSlot()==53)p.closeInventory();}return;}
        if(!(e.getView().getTopInventory().getHolder() instanceof View))return;e.setCancelled(true);
        if(e.getWhoClicked() instanceof Player p&&enabled(p)){int s=e.getRawSlot();if(s==33)openRanking(p);else if(s==45){p.closeInventory();p.performCommand("menu");}else if(s==53)p.closeInventory();}
    }
    @EventHandler public void drag(InventoryDragEvent e){if(e.getView().getTopInventory().getHolder() instanceof View||e.getView().getTopInventory().getHolder() instanceof RankView)e.setCancelled(true);}
    @Override public boolean onCommand(CommandSender s,Command c,String label,String[] a){
        if(c.getName().equals("mazmodsinternal")){
            if(!(s instanceof ConsoleCommandSender))return true;
            if(a.length==3&&a[0].equals("cofre")){Player p=Bukkit.getPlayerExact(a[1]);if(p!=null)claim(p,a[2]);}return true;
        }
        if(c.getName().equals("secreto")||c.getName().equals("acertijo"))return secrets.command(s,c.getName(),a);
        if(a.length==1&&a[0].equals("cartel")&&s instanceof Player p&&s.hasPermission("astral.mazmods.admin")){
            Location loc=p.getLocation().add(0,2,0);getConfig().set("sign.world",loc.getWorld().getName());getConfig().set("sign.x",loc.getX());getConfig().set("sign.y",loc.getY());getConfig().set("sign.z",loc.getZ());saveConfig();makeSign();p.sendMessage("§aCartel E8 privado registrado.");return true;
        }
        if(a.length==2&&a[0].equals("publico")){
            if(!s.hasPermission("astral.mazmods.admin"))return true;
            if(!a[1].equals("si")&&!a[1].equals("no")){s.sendMessage("/mazmods publico si|no");return true;}
            publico=a[1].equals("si");getConfig().set("publico",publico);saveConfig();
            // Nunca convertir una partida pública en piloto a mitad de combate.
            for(Run r:new ArrayList<>(runs.values()))abort(r);
            for(Player p:Bukkit.getOnlinePlayers())permission(p);makeSign();s.sendMessage("Mazmods: "+(publico?"público":"sólo ByTrainx"));return true;
        }
        if(s instanceof Player p){if(enabled(p)){if(a.length>0&&a[0].equals("ranking"))ranking(p);else open(p);}return true;}
        s.sendMessage("E8 "+week+": "+affix+" + "+bless+" · publico="+publico+" · copias="+runs.size());return true;
    }
    static class MM {
        static boolean boss(LivingEntity e){if(!Bukkit.getPluginManager().isPluginEnabled("MythicMobs"))return false;return io.lumine.mythic.bukkit.MythicBukkit.inst().getMobManager().getActiveMob(e.getUniqueId()).map(m->m.getType().usesBossBar()).orElse(false);}
        static LivingEntity clone(LivingEntity e){
            if(Bukkit.getPluginManager().isPluginEnabled("MythicMobs")){
                var mythic=io.lumine.mythic.bukkit.MythicBukkit.inst();var mob=mythic.getMobManager().getActiveMob(e.getUniqueId());
                if(mob.isPresent())try{Entity spawned=mythic.getAPIHelper().spawnMythicMob(mob.get().getType().getInternalName(),e.getLocation());return spawned instanceof LivingEntity living?living:null;}
                catch(Exception ex){throw new IllegalStateException("No se pudo duplicar mob E8",ex);}
            }
            Entity spawned=e.getWorld().spawnEntity(e.getLocation(),e.getType());return spawned instanceof LivingEntity living?living:null;
        }
    }
    static class Papi extends me.clip.placeholderapi.expansion.PlaceholderExpansion {
        final AstralMazmods host;Papi(AstralMazmods h){host=h;}public String getIdentifier(){return "astralmazmods";}
        public String getAuthor(){return "AstralRPG";}public String getVersion(){return "1.0.0";}public boolean persist(){return true;}
        public String onPlaceholderRequest(Player p,String id){return p!=null&&id.equals("linea")?host.line(p):"";}
    }
}
