package astral;

import io.lumine.mythic.bukkit.MythicBukkit;
import org.bukkit.*;
import org.bukkit.attribute.Attribute;
import org.bukkit.command.*;
import org.bukkit.entity.*;
import org.bukkit.persistence.PersistentDataType;
import org.bukkit.plugin.java.JavaPlugin;
import org.bukkit.scheduler.BukkitRunnable;
import org.bukkit.util.Vector;
import java.util.*;

/** Encuentros por copia. No altera mapas, inventarios ni peleas ya escaladas. */
public final class AstralEncuentros extends JavaPlugin {
    record Grupo(Set<UUID> ids, double vida, double dano, double oleada, boolean oculto) {}
    final Map<UUID, Grupo> grupos = new HashMap<>();
    final Set<UUID> saltando = new HashSet<>();
    org.bukkit.NamespacedKey aplicado;
    int ayudas, sinPiso, sinGrupo, saltos;
    @Override public void onEnable() {
        saveDefaultConfig(); aplicado = new NamespacedKey(this,"aplicado");
        Bukkit.getScheduler().runTaskTimer(this, this::tick, 1, 1);
    }
    static String normal(World w) { return w.getName().replaceFirst("^world_minecraft_", "").replaceFirst("^minecraft:", ""); }
    static int tier(World w) {
        int base=switch(normal(w).replaceFirst("_[2-6]$", "")) {
            case "bosque" -> 1; case "mina" -> 2; case "tumba" -> 3; case "cumbre_hielo" -> 4;
            case "forja_volcano", "santuario_azeroth" -> 5; default -> 0;
        };
        var mark=Bukkit.getScoreboardManager().getMainScoreboard().getObjective("astral.renmaz");
        return base>0 && mark!=null && mark.getScore(normal(w)).getScore()==1 ? Math.min(10,base+5) : base;
    }
    boolean abierto(World w) {
        var o=Bukkit.getScoreboardManager().getMainScoreboard().getObjective("astral.solo");
        return (o!=null && o.getScore("#pub").getScore()==1) || w.getPlayers().stream().anyMatch(p->p.getName().equals("ByTrainx"));
    }
    List<Player> jugadores(World w) {
        return w.getPlayers().stream().filter(p->!p.isDead() && p.getGameMode()!=GameMode.SPECTATOR).toList();
    }
    int equipo(Player p) {
        var o=Bukkit.getScoreboardManager().getMainScoreboard().getObjective("astral.wt");
        return o==null?0:o.getScore(p.getName()).getScore();
    }
    Grupo grupo(World w) {
        var ps=jugadores(w); boolean ok=abierto(w); int n=ps.size();
        double hp=1, dmg=1, wave=1;
        if(ok && n==1 && equipo(ps.getFirst())<=tier(w)) {
            hp=getConfig().getDouble("solo.vida",2); dmg=getConfig().getDouble("solo.dano",1.4);
            wave=getConfig().getDouble("solo.oleada",1.5);
        } else if(ok && n==2) { hp=getConfig().getDouble("duo.vida",1.2); dmg=getConfig().getDouble("duo.dano",1.1); }
        Set<UUID> ids=new HashSet<>(); ps.forEach(p->ids.add(p.getUniqueId()));
        return new Grupo(Set.copyOf(ids), hp,dmg,wave,ok);
    }
    String id(Entity e) {
        var a=MythicBukkit.inst().getMobManager().getActiveMob(e.getUniqueId());
        return a.isPresent()?a.get().getType().getInternalName():"";
    }
    boolean jefe(String id) {
        return id.matches("astral_santuario_(coloso_musgoso|chaman|momia|yeti|golem_forja)_eco") || id.equals("astral_santuario_trainx")
            || Set.of("astral_mina_guardian","astral_bosque_chaman","astral_tumba_momia","astral_cumbre_yeti","astral_forja_golem_forja").contains(id);
    }
    void aplicar(LivingEntity e, Grupo g, boolean boss, String mid) {
        if(e.getPersistentDataContainer().has(aplicado)) return;
        e.getPersistentDataContainer().set(aplicado,PersistentDataType.BYTE,(byte)1);
        grupos.put(e.getUniqueId(),g);
        if(g.ids().size()==1 && g.dano()!=1) e.addScoreboardTag("astral.solo.d140");
        if(g.ids().size()==2 && g.dano()!=1) e.addScoreboardTag("astral.solo.d110");
        if(g.oculto()) e.addScoreboardTag("astral.solo.activo");
        if(g.oculto() && normal(e.getWorld()).startsWith("santuario_azeroth")) {
            if(mid.matches("astral_santuario_(coloso_musgoso|chaman|momia|yeti)_eco")) e.addScoreboardTag("astral.san.damage");
            if(mid.equals("astral_santuario_trainx") || mid.equals("astral_trainx_estrella")) e.addScoreboardTag("astral.san.trainx");
            if(mid.equals("astral_santuario_trainx")) {
                var attack=e.getAttribute(Attribute.ATTACK_DAMAGE);
                if(attack!=null)attack.setBaseValue(getConfig().getDouble("trainx-espada",40));
            }
        }
        var a=e.getAttribute(Attribute.MAX_HEALTH);
        double k=boss?g.vida():g.oleada();
        if(a!=null && k!=1) {
            // Conservar la fraccion de vida: tampoco cura una entidad herida durante el tick de aparicion.
            double ratio=e.getHealth()/a.getValue(); a.setBaseValue(a.getBaseValue()*k);
            e.setHealth(Math.min(a.getValue(),a.getValue()*ratio));
        }
    }
    void tick() {
        grupos.keySet().removeIf(u->Bukkit.getEntity(u)==null);
        for(World w:Bukkit.getWorlds()) {
            if(tier(w)==0) continue;
            var es=w.getLivingEntities();
            for(var e:es) if(e.getScoreboardTags().contains("astral.enc.snapshot")) {
                grupos.put(e.getUniqueId(),grupo(w)); e.removeScoreboardTag("astral.enc.snapshot");
            }
            for(var e:es) {
                if(e instanceof Player || e.getTicksLived()<2 || e.getPersistentDataContainer().has(aplicado)) continue;
                String mid=id(e);
                if(jefe(mid)) {
                    // Instalar/recargar no cambia encuentros que ya estaban en curso.
                    var g=e.getTicksLived()>20?new Grupo(Set.of(),1,1,1,false):grupo(w);
                    aplicar(e,g,true,mid); continue;
                }
                if(mid.equals("astral_trainx_estrella")) {
                    var owner=es.stream().filter(b->id(b).equals("astral_santuario_trainx")).findFirst();
                    aplicar(e,owner.map(b->grupos.getOrDefault(b.getUniqueId(),grupo(w))).orElseGet(()->grupo(w)),false,mid);
                    continue;
                }
                String wave=e.getScoreboardTags().stream().filter(t->t.startsWith("ad.") && t.endsWith(".wave")).findFirst().orElse(null);
                if(wave==null) continue;
                String room=wave.substring(0,wave.length()-5);
                var ctrl=es.stream().filter(c->c instanceof ArmorStand && grupos.containsKey(c.getUniqueId())
                    && c.getScoreboardTags().contains("astral.enc."+room))
                    .min(Comparator.comparingDouble(c->c.getLocation().distanceSquared(e.getLocation())));
                if(ctrl.isPresent()) aplicar(e,grupos.get(ctrl.get().getUniqueId()),false,mid);
            }
        }
    }
    boolean seguro(Location l) {
        return l.getBlock().isPassable() && !l.getBlock().isLiquid()
            && l.clone().add(0,1,0).getBlock().isPassable() && !l.clone().add(0,1,0).getBlock().isLiquid()
            && l.clone().add(0,2,0).getBlock().isPassable()
            && l.clone().subtract(0,1,0).getBlock().getType().isSolid();
    }
    boolean participante(Player p, LivingEntity boss, Grupo g) {
        return p.getWorld()==boss.getWorld() && !p.isDead() && p.getGameMode()!=GameMode.SPECTATOR && g.ids().contains(p.getUniqueId());
    }
    void ayuda(LivingEntity boss,String kind) {
        if(!normal(boss.getWorld()).startsWith("santuario_azeroth")) return;
        Grupo g=grupos.computeIfAbsent(boss.getUniqueId(),u->grupo(boss.getWorld()));
        if(boss.getWorld().getPlayers().stream().noneMatch(p->participante(p,boss,g))) {sinGrupo++;return;}
        long count=boss.getWorld().getLivingEntities().stream().filter(e->id(e).startsWith("astral_santuario_add_")).count();
        if(count>=4) return;
        // Arena fija, varias alternativas de vidrio; el jefe puede estar lejos del centro.
        var puntos=new ArrayList<Location>();
        for(int dx:new int[]{-12,-8,-4,4,8,12}) for(int dz:new int[]{-12,-8,-4,4,8,12})
            puntos.add(new Location(boss.getWorld(),256.5+dx,64,256.5+dz));
        Collections.rotate(puntos,-ayudas%puntos.size());
        for(var l:puntos) if(seguro(l) && l.clone().subtract(0,1,0).getBlock().getType().name().endsWith("GLASS")
                && boss.getWorld().getNearbyEntities(l,2,3,2).stream().noneMatch(e->e instanceof LivingEntity)) {
            try {
                var add=MythicBukkit.inst().getAPIHelper().spawnMythicMob("astral_santuario_add_"+kind,l);
                if(add instanceof LivingEntity living)
                    aplicar(living,new Grupo(g.ids(),1,g.dano(),1,g.oculto()),false,"astral_santuario_add_"+kind);
                ayudas++;
            }
            catch(Exception ex) {getLogger().warning("No se pudo invocar ayudante "+kind+": "+ex.getMessage());}
            return;
        }
        sinPiso++; getLogger().fine("Ayudante sin punto seguro en "+boss.getWorld().getName());
    }
    void salto(LivingEntity boss) {
        Grupo g=grupos.computeIfAbsent(boss.getUniqueId(),u->grupo(boss.getWorld()));
        if(!g.oculto() || !abierto(boss.getWorld()) || !saltando.add(boss.getUniqueId())) return;
        String mid=id(boss);
        if(mid.equals("astral_bosque_chaman")) {saltando.remove(boss.getUniqueId());return;}
        var ps=boss.getWorld().getPlayers().stream().filter(p->participante(p,boss,g))
            .filter(p->p.getLocation().distanceSquared(boss.getLocation())>=25).toList();
        if(ps.isEmpty()) {saltando.remove(boss.getUniqueId());return;}
        Location destino=ps.get(new Random().nextInt(ps.size())).getLocation().clone();
        if(!seguro(destino)) {saltando.remove(boss.getUniqueId());return;}
        Location inicio=boss.getLocation().clone();
        boss.getWorld().playSound(inicio,Sound.ENTITY_RAVAGER_ROAR,2,1);
        new BukkitRunnable() {
            int t=0; boolean ai=boss.hasAI(), grav=boss.hasGravity();
            void fin() {if(boss.isValid()){boss.setAI(ai);boss.setGravity(grav);} saltando.remove(boss.getUniqueId()); cancel();}
            public void run() {
                if(!boss.isValid() || boss.isDead() || boss.getWorld()!=destino.getWorld()
                    || boss.getWorld().getPlayers().stream().noneMatch(p->participante(p,boss,g))) {fin();return;}
                t++;
                if(t<=18) {for(int i=0;i<24;i++){double a=i*Math.PI/12;boss.getWorld().spawnParticle(Particle.CRIT,destino.clone().add(Math.cos(a)*4,.1,Math.sin(a)*4),1,0,0,0,0);}return;}
                double f=Math.min(1,(t-18)/20.0);
                var next=inicio.clone().add(destino.toVector().subtract(inicio.toVector()).multiply(f));
                next.add(0,4*6*f*(1-f),0); boss.setAI(false);boss.setGravity(false);boss.setVelocity(new Vector());
                // Trayectoria determinada por distancia, 20 ticks; las paredes cancelan, no se atraviesan.
                if(!next.getBlock().isPassable() || !next.clone().add(0,1,0).getBlock().isPassable()) {fin();return;}
                boss.teleport(next);
                if(f>=1) {
                    if(seguro(destino)) {
                        boss.getWorld().spawnParticle(Particle.EXPLOSION,destino,4,1,.2,1);
                        var damage=boss.getAttribute(Attribute.ATTACK_DAMAGE);
                        for(Player p:boss.getWorld().getPlayers()) if(participante(p,boss,g) && p.getLocation().distanceSquared(destino)<=25)
                            p.damage(mid.equals("astral_santuario_trainx")?getConfig().getDouble("trainx-tajo",31):(damage==null?10:damage.getValue())*1.6,boss);
                        saltos++;
                    }
                    fin();
                }
            }
        }.runTaskTimer(this,1,1);
    }
    @Override public boolean onCommand(CommandSender s,Command c,String l,String[] args) {
        if(!s.hasPermission("astral.encuentros.admin")) return true;
        try {
            if(args.length==0 || args[0].equals("estado")) {s.sendMessage("Encuentros ayudas="+ayudas+" sinPiso="+sinPiso+" sinGrupo="+sinGrupo+" saltos="+saltos);return true;}
            if(args[0].equals("entrada")) {
                Player p=Bukkit.getPlayer(UUID.fromString(args[1]));
                if(p!=null && abierto(p.getWorld()) && jugadores(p.getWorld()).size()==1 && tier(p.getWorld())>0 && equipo(p)<=tier(p.getWorld()))
                    p.sendMessage("§eEsta mazmorra esta pensada para grupo: los enemigos son mas fuertes si vas solo.");
                return true;
            }
            if(!(s instanceof ConsoleCommandSender)) return true;
            Entity e=Bukkit.getEntity(UUID.fromString(args[1]));
            if(e instanceof LivingEntity boss) {
                if(args[0].equals("ayuda") && Set.of("guardian","momia","arquero","rescoldo","nigromante").contains(args[2])) ayuda(boss,args[2]);
                if(args[0].equals("salto")) salto(boss);
            }
        } catch(Exception ex) {getLogger().warning("Comando de encuentro invalido: "+ex.getMessage());}
        return true;
    }
}
