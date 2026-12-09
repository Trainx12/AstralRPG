package astral;

import java.util.*;
import java.util.function.*;
import org.bukkit.*;
import org.bukkit.attribute.Attribute;
import org.bukkit.entity.*;
import org.bukkit.event.*;
import org.bukkit.event.entity.*;
import org.bukkit.event.player.*;
import org.bukkit.event.world.ChunkUnloadEvent;
import org.bukkit.plugin.java.JavaPlugin;
import org.bukkit.potion.*;
import org.bukkit.util.Vector;
import net.kyori.adventure.bossbar.BossBar;
import net.kyori.adventure.text.Component;

/** Combate acotado a encuentros registrados por sus controladores privados. */
final class AstralExpansionCombat implements Listener {
    final JavaPlugin host; final Map<UUID,Fight> fights=new HashMap<>(); final Map<UUID,Set<BossBar>> shownBars=new HashMap<>(); long tick; boolean applying;
    static final class Fight {
        LivingEntity mob; UUID ownerId; String id; BooleanSupplier valid; DoubleSupplier damage;
        boolean specials; long busy,next; int phase,step; BossBar bar;
    }
    AstralExpansionCombat(JavaPlugin plugin){host=plugin;Bukkit.getPluginManager().registerEvents(this,host);Bukkit.getScheduler().runTaskTimer(host,this::pulse,1,5);}
    Player owner(Fight f){return f==null?null:Bukkit.getPlayer(f.ownerId);}
    void hideBar(Fight f){
        if(f==null||f.bar==null)return;
        Player p=owner(f);
        if(p!=null)p.hideBossBar(f.bar);
        Set<BossBar> set=shownBars.get(f.ownerId);
        if(set!=null){set.remove(f.bar);if(set.isEmpty())shownBars.remove(f.ownerId);}
        for(UUID u:new ArrayList<>(shownBars.keySet())){
            Set<BossBar> bs=shownBars.get(u);
            if(bs!=null&&bs.remove(f.bar)){
                Player pl=Bukkit.getPlayer(u);
                if(pl!=null)pl.hideBossBar(f.bar);
                if(bs.isEmpty())shownBars.remove(u);
            }
        }
    }
    void endFight(UUID mobId,boolean died){
        Fight f=fights.remove(mobId);
        if(f==null)return;
        if(died)state(f,"death");
        hideBar(f);
    }
    void endForPlayer(Player p){
        if(p==null)return;
        UUID uid=p.getUniqueId();
        for(Fight f:new ArrayList<>(fights.values())){
            if(f.ownerId.equals(uid))endFight(f.mob.getUniqueId(),false);
        }
        Set<BossBar> set=shownBars.remove(uid);
        if(set!=null)for(BossBar b:set)p.hideBossBar(b);
    }
    void watch(LivingEntity mob,Player owner,String id,BooleanSupplier valid,DoubleSupplier damage,boolean specials){
        endFight(mob.getUniqueId(),false);
        Fight f=new Fight();f.mob=mob;f.ownerId=owner.getUniqueId();f.id=id;f.valid=valid;f.damage=damage;f.specials=specials;f.busy=tick+36;f.next=tick+100;
        if(id.equals("leviatan_astral")){
            mob.addScoreboardTag("astral.jefe");
            f.bar=BossBar.bossBar(Component.text("Leviatán Astral"),1,BossBar.Color.BLUE,BossBar.Overlay.PROGRESS);
            owner.showBossBar(f.bar);
            shownBars.computeIfAbsent(f.ownerId,k->new HashSet<>()).add(f.bar);
        }
        fights.put(mob.getUniqueId(),f);state(f,"spawn");
    }
    boolean live(Fight f){
        Player p=owner(f);
        return f.mob!=null&&f.mob.isValid()&&!f.mob.isDead()&&f.mob.getLocation().isChunkLoaded()
            &&p!=null&&p.isOnline()&&!p.isDead()&&p.getGameMode()==GameMode.SURVIVAL
            &&p.getWorld()==f.mob.getWorld()&&p.getLocation().distanceSquared(f.mob.getLocation())<=48*48&&f.valid.getAsBoolean();
    }
    void close(){
        for(Fight f:new ArrayList<>(fights.values()))hideBar(f);
        for(UUID u:new ArrayList<>(shownBars.keySet())){
            Player p=Bukkit.getPlayer(u);
            Set<BossBar> bs=shownBars.remove(u);
            if(p!=null&&bs!=null)for(BossBar b:bs)p.hideBossBar(b);
        }
        fights.clear();shownBars.clear();
    }
    void pulse(){
        tick+=5;
        for(Fight f:new ArrayList<>(fights.values())){
            if(!live(f)){endFight(f.mob.getUniqueId(),false);continue;}
            Player p=owner(f);
            if(f.bar!=null){
                double ratio=f.mob.getHealth()/f.mob.getAttribute(Attribute.MAX_HEALTH).getValue();
                f.bar.progress((float)Math.clamp(ratio,0,1));
                int phase=ratio<=.33?2:ratio<=.66?1:0;
                if(phase>f.phase&&tick>=f.busy){f.phase=phase;state(f,"enrage");f.busy=tick+32;f.next=f.busy;p.playSound(f.mob.getLocation(),Sound.ENTITY_RAVAGER_ROAR,1.2f,.7f);p.sendMessage("§b¡El Leviatán enfurece: fase "+(phase+1)+"!");later(f,16,()->impactFx(host,f.mob.getLocation(),6,color(f.id),List.of(f.ownerId)));}
            }
            if(f.specials&&tick>=f.next&&tick>=f.busy){special(f);f.next=tick+(f.bar==null?140:100-f.phase*20);}
            else if(tick>=f.busy&&p.getLocation().distanceSquared(f.mob.getLocation())<=9)basic(f);
        }
        // Limpieza periódica: toda barra cuyo mob ya no exista o no esté vivo se retira
        Set<BossBar> liveBars=new HashSet<>();
        for(Fight f:fights.values())if(f.bar!=null)liveBars.add(f.bar);
        for(UUID u:new ArrayList<>(shownBars.keySet())){
            Set<BossBar> bs=shownBars.get(u);if(bs==null)continue;
            Player p=Bukkit.getPlayer(u);
            bs.removeIf(b->{if(!liveBars.contains(b)){if(p!=null)p.hideBossBar(b);return true;}return false;});
            if(bs.isEmpty())shownBars.remove(u);
        }
    }
    void state(Fight f,String clip){io.lumine.mythic.bukkit.MythicBukkit.inst().getAPIHelper().castSkill(f.mob,"e15_"+host.getName().toLowerCase(Locale.ROOT)+"_"+clip);}
    void later(Fight f,int delay,Runnable action){Bukkit.getScheduler().runTaskLater(host,()->{if(fights.get(f.mob.getUniqueId())==f&&live(f))action.run();},delay);}
    static Particle particle(String id){return switch(id){
        case "salamandra_magma","golem_magma_marino"->Particle.FLAME;
        case "anguila_electrica","medusa_tormenta"->Particle.ELECTRIC_SPARK;
        case "calamar_abisal"->Particle.SQUID_INK;
        case "eco_primer_guardian"->Particle.END_ROD;
        default->Particle.BUBBLE_POP;
    };}
    static Color color(String id){return switch(id){
        case "salamandra_magma","golem_magma_marino"->Color.ORANGE;
        case "calamar_abisal","tentaculo_errante"->Color.NAVY;
        case "eco_primer_guardian"->Color.YELLOW;
        default->Color.AQUA;
    };}
    void ring(Fight f,Location at,double radius){Player p=owner(f);if(p==null)return;Particle pt=particle(f.id);for(int i=0;i<32;i++){double a=i*Math.PI/16;p.spawnParticle(pt,at.clone().add(Math.cos(a)*radius,.2,Math.sin(a)*radius),1,0,0,0,0);}}
    void warn(Fight f,Location at,double radius,String name){
        Player p=owner(f);if(p==null)return;
        p.sendActionBar(net.kyori.adventure.text.serializer.legacy.LegacyComponentSerializer.legacySection().deserialize("§e¡"+name+"! §cSalí del círculo"));p.playSound(at,Sound.BLOCK_NOTE_BLOCK_CHIME,.8f,.7f);
        ring(f,at,radius);later(f,5,()->ring(f,at,radius));
    }
    static void impactFx(org.bukkit.plugin.java.JavaPlugin host,Location at,double radius,Collection<UUID> viewers){impactFx(host,at,radius,Color.AQUA,viewers);}
    static void impactFx(org.bukkit.plugin.java.JavaPlugin host,Location at,double radius,Color col,Collection<UUID> viewers){
        var fx=Bukkit.getPluginManager().getPlugin("AstralEfectos");if(fx==null||!fx.isEnabled())return;
        try{fx.getClass().getMethod("golpePrivado",Location.class,double.class,Color.class,Collection.class).invoke(fx,at,radius,col,viewers);}
        catch(NoSuchMethodException e){try{fx.getClass().getMethod("golpePrivado",Location.class,double.class,Collection.class).invoke(fx,at,radius,viewers);}catch(ReflectiveOperationException ignored){}}
        catch(ReflectiveOperationException ex){host.getLogger().warning("Impacto privado: "+ex.getMessage());}
    }
    void hit(Fight f,Location at,double radius,double factor,PotionEffectType effect,boolean pull){
        if(!live(f))return;impactFx(host,at,radius,color(f.id),List.of(f.ownerId));Player p=owner(f);if(p==null||p.isInvulnerable()||p.getLocation().distanceSquared(at)>radius*radius)return;
        applying=true;try{p.damage(f.damage.getAsDouble()*factor,f.mob);}finally{applying=false;}
        if(p.getLastDamageCause()==null||p.getLastDamageCause().isCancelled())return;
        if(effect!=null)p.addPotionEffect(new PotionEffect(effect,40,0));
        if(f.id.equals("salamandra_magma"))p.setFireTicks(Math.max(p.getFireTicks(),60));
        if(pull){Vector v=at.toVector().subtract(p.getLocation().toVector());if(v.lengthSquared()>.01)p.setVelocity(v.normalize().multiply(.7).setY(.15));}
        p.playSound(at,Sound.ENTITY_GENERIC_EXPLODE,.5f,1.3f);p.spawnParticle(Particle.CRIT,at,16,1,.3,1,.05);
    }
    int attackTick(String id){return Set.of("anguila_electrica","tiburon_astral","salamandra_magma","lobo_eclipse").contains(id)?9:10;}
    void basic(Fight f){
        Player p=owner(f);if(p==null)return;
        f.busy=tick+24;Location at=p.getLocation().clone();warn(f,at,3,"Ataque");state(f,"attack");
        later(f,attackTick(f.id),()->hit(f,at,3,1,null,false));
    }
    @EventHandler(priority=EventPriority.HIGHEST,ignoreCancelled=true) public void melee(EntityDamageByEntityEvent e){
        Fight f=fights.get(e.getDamager().getUniqueId());if(f==null||applying)return;
        // Sólo reemplaza golpes cuerpo a cuerpo. El daño programado pasa por los mismos eventos.
        if(e.getCause()!=EntityDamageEvent.DamageCause.ENTITY_ATTACK)return;e.setCancelled(true);
        if(e.getEntity()!=owner(f)||!live(f)||tick<f.busy)return;basic(f);
    }
    @EventHandler(priority=EventPriority.MONITOR,ignoreCancelled=true) public void hurt(EntityDamageEvent e){Fight f=fights.get(e.getEntity().getUniqueId());if(f!=null&&tick>=f.busy&&e.getFinalDamage()>0)state(f,"hurt");}
    @EventHandler(priority=EventPriority.MONITOR) public void death(EntityDeathEvent e){endFight(e.getEntity().getUniqueId(),true);}
    @EventHandler(priority=EventPriority.MONITOR) public void removed(EntityRemoveEvent e){endFight(e.getEntity().getUniqueId(),false);}
    @EventHandler(priority=EventPriority.MONITOR) public void chunkUnload(ChunkUnloadEvent e){for(Entity x:e.getChunk().getEntities())if(fights.containsKey(x.getUniqueId()))endFight(x.getUniqueId(),false);}
    @EventHandler public void quit(PlayerQuitEvent e){endForPlayer(e.getPlayer());}
    @EventHandler public void world(PlayerChangedWorldEvent e){endForPlayer(e.getPlayer());}
    @EventHandler public void playerDeath(PlayerDeathEvent e){endForPlayer(e.getEntity());}
    @EventHandler(priority=EventPriority.MONITOR,ignoreCancelled=true) public void gameMode(PlayerGameModeChangeEvent e){if(e.getNewGameMode()!=GameMode.SURVIVAL)endForPlayer(e.getPlayer());}
    void special(Fight f){
        Player p=owner(f);if(p==null)return;
        String clip;int impact;double radius=4,factor=.8;PotionEffectType effect=null;boolean pull=false;int step=f.step++;
        switch(f.id){
            case "calamar_abisal"->{clip="tinta";impact=11;effect=PotionEffectType.BLINDNESS;}
            case "anguila_electrica"->{clip="descarga";impact=12;effect=PotionEffectType.SLOWNESS;}
            case "cangrejo_acorazado"->{clip="pinza";impact=11;factor=1.2;}
            case "serpiente_marina"->{clip="enroscar";impact=14;effect=PotionEffectType.SLOWNESS;pull=true;}
            case "medusa_tormenta"->{clip="pulso";impact=12;effect=PotionEffectType.WEAKNESS;radius=5;}
            case "ahogado_ancestral"->{clip="tridente";impact=11;radius=2;factor=1.2;}
            case "tiburon_astral"->{clip="mordida";impact=10;factor=1.3;}
            case "salamandra_magma"->{clip="fuego";impact=12;}
            case "golem_magma_marino"->{clip="golpe";impact=15;factor=1.3;}
            case "tentaculo_errante"->{clip="latigo";impact=11;radius=5;pull=true;}
            case "eco_primer_guardian"->{clip=step%2==0?"eco_astral":"tajo";impact=step%2==0?15:11;radius=5;}
            case "leviatan_astral"->{
                String[] clips={"mordida","coletazo","torbellino","rugido_astral"};int n=step%(2+f.phase);clip=clips[n];
                impact=new int[]{11,13,14,12}[n];radius=n==2?8:n==3?6:4;factor=1.1+f.phase*.15;pull=n==2;effect=n==3?PotionEffectType.SLOWNESS:null;
            }
            default->{return;}
        }
        f.busy=tick+40;state(f,clip);Location at=p.getLocation().clone();warn(f,at,radius,clip.replace('_',' '));
        final double r=radius,a=factor;final PotionEffectType debuff=effect;final boolean drag=pull;
        later(f,impact,()->hit(f,at,r,a,debuff,drag));
        if(f.id.equals("leviatan_astral")&&clip.equals("torbellino"))for(int n=1;n<=2;n++){int delay=impact+n*10;later(f,delay,()->hit(f,at,r,.4,null,true));}
    }
}
