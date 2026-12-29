package astral;

import dev.aurelium.auraskills.api.AuraSkillsApi;
import dev.aurelium.auraskills.api.event.skill.XpGainEvent;
import dev.aurelium.auraskills.api.trait.*;
import dev.aurelium.auraskills.api.util.AuraSkillsModifier;
import io.lumine.mythic.bukkit.MythicBukkit;
import net.kyori.adventure.text.Component;
import net.kyori.adventure.text.format.NamedTextColor;
import org.bukkit.*;
import org.bukkit.attribute.*;
import org.bukkit.block.data.Ageable;
import org.bukkit.command.*;
import org.bukkit.configuration.ConfigurationSection;
import org.bukkit.configuration.file.YamlConfiguration;
import org.bukkit.entity.*;
import org.bukkit.event.*;
import org.bukkit.event.block.*;
import org.bukkit.event.entity.*;
import org.bukkit.event.inventory.*;
import org.bukkit.event.player.*;
import org.bukkit.inventory.*;
import org.bukkit.persistence.PersistentDataType;
import org.bukkit.plugin.java.JavaPlugin;
import java.math.BigDecimal;
import java.math.RoundingMode;
import java.nio.file.*;
import java.time.LocalDateTime;
import java.time.format.DateTimeFormatter;
import java.util.*;
import java.util.concurrent.ThreadLocalRandom;

/** Items son la unica representacion transferible. El inventario del menu es una vista, nunca almacen. */
public final class AstralMascotas extends JavaPlugin implements Listener {
    private static final String TAG="astral.pet.new", PREFIX="astral_pet_";
    private static final List<String> RARITY_ORDER=List.of("common","rare","epic","legendary");
    private static final Set<String> MINE_MINERALS=Set.of(
        "COBBLESTONE","STONE","DEEPSLATE","COBBLED_DEEPSLATE","COAL","COAL_BLOCK",
        "RAW_IRON","IRON_INGOT","IRON_BLOCK","IRON_NUGGET",
        "RAW_COPPER","COPPER_INGOT","COPPER_BLOCK",
        "RAW_GOLD","GOLD_INGOT","GOLD_BLOCK","GOLD_NUGGET",
        "REDSTONE","REDSTONE_BLOCK","LAPIS_LAZULI","LAPIS_BLOCK",
        "DIAMOND","DIAMOND_BLOCK","EMERALD","EMERALD_BLOCK",
        "QUARTZ","QUARTZ_BLOCK","ANCIENT_DEBRIS","NETHERITE_SCRAP","NETHERITE_INGOT","NETHERITE_BLOCK",
        "OBSIDIAN","AMETHYST_SHARD"
    );
    private final Map<UUID,State> states=new HashMap<>();
    private final Map<UUID,UUID> models=new HashMap<>();
    private final Set<UUID> extraDamage=new HashSet<>();
    private final Set<UUID> balanceGuard=new HashSet<>();
    private final Map<UUID,Long> combat=new HashMap<>();
    private final Map<UUID,Integer> hitCount=new HashMap<>();
    private final Map<UUID,Integer> rangedCount=new HashMap<>();
    private final Map<UUID,Integer> magicCount=new HashMap<>();
    private final Map<UUID,Long> sombraUntil=new HashMap<>();
    private final Map<UUID,Integer> frenzyStacks=new HashMap<>();
    private final Map<UUID,Long> frenzyUntil=new HashMap<>();
    private final Map<UUID,Integer> moveSeconds=new HashMap<>();
    private final Map<UUID,Location> lastLoc=new HashMap<>();
    private final Set<UUID> caravanaShield=new HashSet<>();
    private boolean publico, uiNuevaPublica, balanceNuevoPublico;
    private long pulse;
    private static final Map<String,String> LABELS=Map.ofEntries(
        Map.entry("dano","Dano"),Map.entry("vida","Vida"),Map.entry("defensa","Defensa"),
        Map.entry("mana","Mana"),Map.entry("regen_mana","Regen mana"),Map.entry("velocidad","Velocidad"),
        Map.entry("suerte","Suerte"),Map.entry("plata","Plata"),Map.entry("minado","Velocidad de minado"),
        Map.entry("magia","Dano magico"),Map.entry("flechas","Dano de flechas"),Map.entry("regen_vida","Regen fuera de pelea"));

    public static final class State {
        public final List<ItemStack> pets=new ArrayList<>();
        final Set<String> migrated=new HashSet<>();
        final Map<String,Long> cooldowns=new HashMap<>();
        String active="";
        boolean dirty;
        boolean rarityMigrated;
        // Tope de ritmo de XP por minuto (por jugador, todas las skills y fuentes).
        long xpWindowStart;
        double xpWindowUsedFrac;
        long xpCapNotifiedWindow;
    }

    private final class View implements InventoryHolder {
        final UUID owner; final int page; final boolean newUi; final List<String> shownUuids=new ArrayList<>(); Inventory inv;
        View(Player p,int page,boolean newUi){this.owner=p.getUniqueId();this.page=page;this.newUi=newUi;}
        public Inventory getInventory(){return inv;}
    }

    private final class FusionView implements InventoryHolder {
        final UUID owner; final List<String[]> groups=new ArrayList<>(); Inventory inv;
        FusionView(Player p){this.owner=p.getUniqueId();}
        public Inventory getInventory(){return inv;}
    }

    private final class ConfirmView implements InventoryHolder {
        final UUID owner; final String tipo, rarity; Inventory inv;
        ConfirmView(Player p,String tipo,String rarity){this.owner=p.getUniqueId();this.tipo=tipo;this.rarity=rarity;}
        public Inventory getInventory(){return inv;}
    }

    private final class ConfirmAllView implements InventoryHolder {
        final UUID owner; Inventory inv;
        ConfirmAllView(Player p){this.owner=p.getUniqueId();}
        public Inventory getInventory(){return inv;}
    }

    private static final class SimPet {
        final ItemStack real;
        final String tipo;
        String rarity;
        int lv;
        double xp;
        boolean upgraded;
        SimPet(ItemStack real,String tipo,String rarity,int lv,double xp){
            this.real=real;this.tipo=tipo;this.rarity=rarity;this.lv=lv;this.xp=xp;
        }
    }

    public static final class FusionStep {
        public final String tipo, fromRarity, toRarity;
        public final int newLevel;
        FusionStep(String tipo,String fromRarity,String toRarity,int newLevel){
            this.tipo=tipo;this.fromRarity=fromRarity;this.toRarity=toRarity;this.newLevel=newLevel;
        }
    }

    private static final class FusionPlan {
        final List<SimPet> pool;
        final List<SimPet> removed;
        final List<FusionStep> steps;
        final SimPet activePet;
        final int totalFusions;
        final int totalConsumed;
        FusionPlan(List<SimPet> pool,List<SimPet> removed,List<FusionStep> steps,SimPet activePet,int totalFusions,int totalConsumed){
            this.pool=pool;this.removed=removed;this.steps=steps;this.activePet=activePet;
            this.totalFusions=totalFusions;this.totalConsumed=totalConsumed;
        }
        List<SimPet> upgradedPets(){
            List<SimPet> out=new ArrayList<>();
            for(SimPet sp:pool)if(sp.upgraded)out.add(sp);
            out.sort(Comparator.comparingInt((SimPet sp)->rarityRank(sp.rarity)).reversed()
                .thenComparing(Comparator.comparingInt((SimPet sp)->sp.lv).reversed())
                .thenComparing(sp->sp.tipo));
            return out;
        }
    }

    private NamespacedKey key(String s){return new NamespacedKey(this,s);}
    private static String color(String s){return ChatColor.translateAlternateColorCodes('&',s);}
    private static String fmt(double n){return String.format(Locale.ROOT,"%.2f",n).replaceAll("0+$","").replaceAll("\\.$","");}
    public boolean enabled(Player p){return publico || p.getName().equalsIgnoreCase("ByTrainx");}
    public boolean newUi(Player p){return uiNuevaPublica || p.getName().equalsIgnoreCase("ByTrainx");}
    public boolean newBalance(Player p){return balanceNuevoPublico || p.getName().equalsIgnoreCase("ByTrainx");}
    private static int rarityRank(String r){int idx=RARITY_ORDER.indexOf(r==null?"common":r);return Math.max(0,idx);}
    private static String nextRarity(String r){int idx=RARITY_ORDER.indexOf(r);return idx>=0&&idx+1<RARITY_ORDER.size()?RARITY_ORDER.get(idx+1):null;}
    private static String rarityColor(String r){return switch(r==null?"common":r){case "rare"->"&9";case "epic"->"&5";case "legendary"->"&6";default->"&f";};}
    private static String rarityLabel(String r){return switch(r==null?"common":r){case "rare"->"RARA";case "epic"->"EPICA";case "legendary"->"LEGENDARIA";default->"COMUN";};}
    private static Material rarityGlass(String r){return switch(r==null?"common":r){case "rare"->Material.BLUE_STAINED_GLASS_PANE;case "epic"->Material.PURPLE_STAINED_GLASS_PANE;case "legendary"->Material.ORANGE_STAINED_GLASS_PANE;default->Material.WHITE_STAINED_GLASS_PANE;};}

    private ConfigurationSection def(String id){return def(id,true);}
    private ConfigurationSection def(String id,boolean modern){
        if(!modern){
            var old=getConfig().getConfigurationSection("mascotas-viejo."+id);
            if(old!=null)return old;
        }
        return getConfig().getConfigurationSection("mascotas."+id);
    }

    public String str(ItemStack i,String k){return i.getItemMeta().getPersistentDataContainer().get(key(k),PersistentDataType.STRING);}
    public int level(ItemStack i){return i.getItemMeta().getPersistentDataContainer().getOrDefault(key("nivel"),PersistentDataType.INTEGER,1);}
    public double experience(ItemStack i){return i.getItemMeta().getPersistentDataContainer().getOrDefault(key("xp"),PersistentDataType.DOUBLE,0d);}

    public boolean pet(ItemStack i){
        if(i==null || !i.hasItemMeta())return false;
        var d=i.getItemMeta().getPersistentDataContainer();
        String id=d.get(key("tipo"),PersistentDataType.STRING),r=d.get(key("rareza"),PersistentDataType.STRING),u=d.get(key("uuid"),PersistentDataType.STRING);
        if(id==null || def(id,true)==null || r==null || !getConfig().contains("rareza-bonus."+r) || u==null)return false;
        try{UUID.fromString(u);}catch(IllegalArgumentException ex){return false;}
        return i.getAmount()==1 && level(i)>=1 && level(i)<=100 && Double.isFinite(experience(i)) && experience(i)>=0;
    }

    public ItemStack create(String id,int lv){
        var d=def(id,true);
        if(d==null)throw new IllegalArgumentException("Mascota invalida: "+id);
        return create(id,lv,d.getString("rareza","common"));
    }

    public ItemStack create(String id,int lv,String rarity){
        if(def(id,true)==null || lv<1 || lv>100 || !getConfig().contains("rareza-bonus."+rarity))
            throw new IllegalArgumentException("Mascota/nivel/rareza invalido");
        ItemStack i=new ItemStack(Material.PAPER);
        var m=i.getItemMeta();var d=m.getPersistentDataContainer();
        d.set(key("tipo"),PersistentDataType.STRING,id);
        d.set(key("rareza"),PersistentDataType.STRING,rarity);
        d.set(key("uuid"),PersistentDataType.STRING,UUID.randomUUID().toString());
        d.set(key("nivel"),PersistentDataType.INTEGER,lv);d.set(key("xp"),PersistentDataType.DOUBLE,0d);
        m.setMaxStackSize(1);i.setItemMeta(m); refresh(i,balanceNuevoPublico);return i;
    }

    private double mult(ItemStack i){return getConfig().getDouble("rareza-bonus."+str(i,"rareza"),1);}
    private double multForRarity(String rarity){return getConfig().getDouble("rareza-bonus."+rarity,1);}

    public double stat(ItemStack i,String name){return stat(i,name,balanceNuevoPublico);}
    public double stat(ItemStack i,String name,boolean modern){
        if(i==null)return 0;
        return statAt(str(i,"tipo"),str(i,"rareza"),level(i),name,modern);
    }

    public double statAt(String tipo,String rarity,int lv,String name,boolean modern){
        var d=def(tipo,modern);if(d==null)return 0;
        double rate=d.getDouble("atributos."+name,0);if(rate<=0)return 0;
        double n;
        if(modern){
            double max100=rate*100.0*multForRarity(rarity);
            double scale=0.2+0.8*(Math.max(1,Math.min(100,lv))-1)/99.0;
            n=max100*scale;
        }else{
            n=rate*lv*multForRarity(rarity);
        }
        if(Set.of("dano","vida","magia","flechas").contains(name))n=Math.min(15,n);
        if(name.equals("velocidad"))n=Math.min(25,n);
        return Math.max(0,n);
    }

    public double ability(ItemStack i,String name){return ability(i,name,balanceNuevoPublico);}
    public double ability(ItemStack i,String name,boolean modern){
        if(i==null)return 0;
        return abilityAt(str(i,"tipo"),str(i,"rareza"),level(i),name,modern);
    }

    public double abilityAt(String tipo,String rarity,int lv,String name,boolean modern){
        var d=def(tipo,modern);if(d==null)return 0;
        var a=d.getConfigurationSection("habilidades."+name);
        if(a==null)return 0;
        if(modern){
            String minRar=a.getString("rareza-min","common");
            if(rarityRank(rarity)<rarityRank(minRar))return 0;
        }
        int desde=a.getInt("desde",1);
        if(lv<desde)return 0;
        double n;
        if(modern){
            double max100=a.getDouble("por-nivel")*100.0*multForRarity(rarity);
            double scale=desde>=100?1.0:(0.2+0.8*(Math.min(100,lv)-desde)/(100.0-desde));
            n=max100*scale;
        }else{
            n=a.getDouble("por-nivel")*lv*multForRarity(rarity);
        }
        if(name.equals("nube")||name.equals("branquias"))n=Math.min(100,n);
        return Math.max(0,n);
    }

    public double special(ItemStack i,String clave){return special(i,clave,true);}
    public double special(ItemStack i,String clave,boolean modern){
        if(i==null || !modern)return 0;
        if(!"legendary".equals(str(i,"rareza")))return 0;
        var d=def(str(i,"tipo"),true);if(d==null)return 0;
        var sp=d.getConfigurationSection("especial-legendaria");
        if(sp==null || !clave.equals(sp.getString("clave")))return 0;
        int desde=sp.getInt("desde",50), lv=level(i);
        if(lv<desde)return 0;
        if(clave.equals("renacer")){
            return 10.0-6.0*(Math.min(100,lv)-desde)/(100.0-desde);
        }
        double scale=desde>=100?1.0:(0.2+0.8*(Math.min(100,lv)-desde)/(100.0-desde));
        return Math.max(0,sp.getDouble("valor")*scale);
    }

    private double rarezaXp(String rarity,boolean modern){
        if(modern)return getConfig().getDouble("rareza-xp."+rarity,1.0);
        return getConfig().getDouble("rareza-xp-viejo."+rarity,getConfig().getDouble("rareza-xp."+rarity,1.0));
    }

    public double needed(ItemStack i){return needed(i,balanceNuevoPublico);}
    public double needed(ItemStack i,boolean modern){
        return level(i)>=100?0:getConfig().getIntegerList("curva").get(level(i)-1)*rarezaXp(str(i,"rareza"),modern);
    }

    public double totalXp(int lv,double remXp,String rarity,boolean modern){
        var curva=getConfig().getIntegerList("curva");
        double factor=rarezaXp(rarity,modern), sum=0;
        for(int k=0;k<Math.min(lv-1,curva.size());k++)sum+=curva.get(k)*factor;
        return sum+Math.max(0,remXp);
    }

    public double[] fromTotalXp(double total,String rarity,boolean modern){
        var curva=getConfig().getIntegerList("curva");
        double factor=rarezaXp(rarity,modern), xp=Math.max(0,total);
        int lv=1;
        while(lv<100 && xp>=curva.get(lv-1)*factor){xp-=curva.get(lv-1)*factor;lv++;}
        return new double[]{lv,lv==100?0:xp};
    }

    public void refresh(ItemStack i){refresh(i,balanceNuevoPublico);}
    public void refresh(ItemStack i,boolean modern){
        if(!pet(i))return;
        String tipo=str(i,"tipo"), rarity=str(i,"rareza");
        int lv=level(i);
        var d=def(tipo,modern);var m=i.getItemMeta();
        String col=rarityColor(rarity), rar=rarityLabel(rarity);
        m.setDisplayName(color(col+"[Nv. "+lv+"] "+d.getString("nombre")));
        m.setItemModel(NamespacedKey.fromString("astral:mascotas/catalogo_"+tipo));
        List<String> lore=new ArrayList<>(List.of(color("&7"+d.getString("tipo")+" · "+col+rar),""));
        if(lv==100)lore.add(color("&aNIVEL MAXIMO"));
        else {
            double req=needed(i,modern);
            int bars=req>0?(int)Math.min(20,20*experience(i)/req):20;
            lore.add(color("&a"+"|".repeat(bars)+"&8"+"|".repeat(20-bars)+" &e"+fmt(experience(i))+"/"+fmt(req)+" XP"));
        }
        var attrs=d.getConfigurationSection("atributos");
        if(attrs!=null)for(String name:attrs.getKeys(false)){
            double cur=statAt(tipo,rarity,lv,name,modern);
            boolean pct=modern || !name.equals("defensa");
            String unit=pct?"%":"";
            if(modern){
                double v25=statAt(tipo,rarity,25,name,true), v50=statAt(tipo,rarity,50,name,true), v100=statAt(tipo,rarity,100,name,true);
                lore.add(color("&a+"+fmt(cur)+unit+" "+LABELS.getOrDefault(name,name)
                    +" &8(25: "+fmt(v25)+unit+" · 50: "+fmt(v50)+unit+" · 100: "+fmt(v100)+unit+")"));
            }else{
                lore.add(color("&a+"+fmt(cur)+unit+" "+LABELS.getOrDefault(name,name)));
            }
        }
        lore.add("");
        var habs=d.getConfigurationSection("habilidades");
        if(habs!=null)for(String name:habs.getKeys(false)){
            var a=habs.getConfigurationSection(name);
            int desde=a.getInt("desde",1);
            String minRar=a.getString("rareza-min","common");
            boolean rarOk=!modern || rarityRank(rarity)>=rarityRank(minRar);
            boolean unlocked=rarOk && lv>=desde;
            double cur=unlocked?abilityAt(tipo,rarity,lv,name,modern):0;
            if(!modern && name.equals("renacer"))cur=10-6*(lv-1)/99d;
            if(modern){
                double v100=abilityAt(tipo,rarOk?rarity:minRar,100,name,true);
                if(unlocked){
                    lore.add(color("&e"+a.getString("nombre")+": &f"+fmt(cur)+" "+a.getString("unidad")
                        +" &8[Nv."+desde+" · 100: "+fmt(v100)+"]"));
                }else if(!rarOk){
                    lore.add(color("&8"+a.getString("nombre")+": "+fmt(v100)+" "+a.getString("unidad")
                        +" [Requiere "+rarityLabel(minRar)+" · Nv."+desde+"]"));
                }else{
                    double v25=desde<=25?abilityAt(tipo,rarity,25,name,true):abilityAt(tipo,rarity,desde,name,true);
                    lore.add(color("&8"+a.getString("nombre")+": "+fmt(v25)+"→"+fmt(v100)+" "+a.getString("unidad")
                        +" [Desbloquea Nv."+desde+"]"));
                }
            }else{
                lore.add(color((lv>=desde?"&e":"&8")+a.getString("nombre")+": "+fmt(cur)+" "+a.getString("unidad")+" [Nv. "+desde+"]"));
            }
        }
        if(modern){
            var sp=d.getConfigurationSection("especial-legendaria");
            if(sp!=null){
                int desde=sp.getInt("desde",50);
                boolean isLeg="legendary".equals(rarity);
                boolean unlocked=isLeg && lv>=desde;
                String clave=sp.getString("clave");
                double val100=sp.getDouble("valor");
                double cur=unlocked?special(i,clave,true):val100;
                if(unlocked){
                    lore.add(color("&6&l★ "+sp.getString("nombre")+": &e"+fmt(cur)+" "+sp.getString("unidad")));
                }else if(isLeg){
                    lore.add(color("&8★ "+sp.getString("nombre")+": "+fmt(val100)+" "+sp.getString("unidad")+" [Desbloquea Nv."+desde+"]"));
                }else{
                    lore.add(color("&8★ Especial Legendaria · "+sp.getString("nombre")+" [Requiere LEGENDARIA · Nv."+desde+"]"));
                }
            }
        }
        lore.add("");lore.add(color("&eClic en /mascotas para guardar"));lore.add(color(col+rar));
        m.setLore(lore);m.setMaxStackSize(1);i.setItemMeta(m);
    }

    public State state(Player p){return states.computeIfAbsent(p.getUniqueId(),id->{
        State s=new State();Path f=getDataFolder().toPath().resolve("jugadores/"+id+".yml");
        if(Files.exists(f))try{
            var y=new YamlConfiguration();y.load(f.toFile());
            for(Object o:y.getList("mascotas",List.of())){
                if(!(o instanceof ItemStack i) || !pet(i))throw new IllegalStateException("Item de mascota invalido; conservar respaldo");
                s.pets.add(i);
            }
            s.active=y.getString("activa","");s.migrated.addAll(y.getStringList("migradas"));
            s.rarityMigrated=y.getBoolean("migrado-rareza-comun",false);
            var c=y.getConfigurationSection("recargas");if(c!=null)for(String k:c.getKeys(false))s.cooldowns.put(k,c.getLong(k));
        }catch(Exception ex){throw new IllegalStateException("No se pudo leer "+f,ex);}
        return s;
    });}

    public void save(Player p){
        State s=state(p);var y=new YamlConfiguration();y.set("mascotas",s.pets);y.set("activa",s.active);
        y.set("migradas",new ArrayList<>(s.migrated));y.set("migrado-rareza-comun",s.rarityMigrated);
        s.cooldowns.forEach((k,v)->y.set("recargas."+k,v));
        try{Path dir=getDataFolder().toPath().resolve("jugadores");Files.createDirectories(dir);
            Path f=dir.resolve(p.getUniqueId()+".yml"),tmp=dir.resolve(p.getUniqueId()+".tmp");
            Files.writeString(tmp,y.saveToString());
            try{Files.move(tmp,f,StandardCopyOption.ATOMIC_MOVE,StandardCopyOption.REPLACE_EXISTING);}
            catch(AtomicMoveNotSupportedException ex){Files.move(tmp,f,StandardCopyOption.REPLACE_EXISTING);}
            s.dirty=false;
        }catch(Exception ex){throw new IllegalStateException("No se pudo guardar mascota de "+p.getUniqueId(),ex);}
    }

    public ItemStack active(Player p){
        if(!enabled(p) || p.isDead())return null;
        State s=state(p);return s.pets.stream().filter(i->str(i,"uuid").equals(s.active)).findFirst().orElse(null);
    }

    private void score(Player p,String key,int n){
        var b=Bukkit.getScoreboardManager().getMainScoreboard();var o=b.getObjective(key);
        if(o==null)o=b.registerNewObjective(key,"dummy");o.getScore(p.getName()).setScore(n);
    }

    private int oldLevel(Player p,String id){var o=Bukkit.getScoreboardManager().getMainScoreboard().getObjective("plv_"+id);return o==null?1:Math.max(1,Math.min(30,o.getScore(p.getName()).getScore()));}

    /** Migracion unica a Comun para mascotas existentes al activar balance-nuevo-publico (con respaldo previo). */
    public void migrateRarityToCommon(Player p){
        if(!enabled(p) || !newBalance(p))return;
        State s=state(p);
        if(s.rarityMigrated)return;
        // Respaldar archivo de jugador antes de tocar nada.
        Path src=getDataFolder().toPath().resolve("jugadores/"+p.getUniqueId()+".yml");
        if(Files.exists(src)){
            try{
                Path bkDir=getDataFolder().toPath().resolve("jugadores/respaldo-pre-rarezas");
                Files.createDirectories(bkDir);
                Path dst=bkDir.resolve(p.getUniqueId()+".yml");
                if(!Files.exists(dst))Files.copy(src,dst);
            }catch(Exception ex){getLogger().warning("No se pudo respaldar "+src+": "+ex.getMessage());}
        }
        boolean changed=false;
        for(ItemStack i:s.pets)if(convertPetToCommon(i))changed=true;
        for(ItemStack i:p.getInventory().getContents())if(pet(i)&&convertPetToCommon(i))changed=true;
        s.rarityMigrated=true;
        save(p);
        if(changed){
            p.saveData();
            p.sendMessage(color("&eTus mascotas existentes fueron actualizadas a &fCOMUN &econservando tu XP total y niveles."));
        }
    }

    private boolean convertPetToCommon(ItemStack i){
        if(!pet(i))return false;
        String oldRar=str(i,"rareza");
        int oldLv=level(i);
        double oldXp=experience(i);
        if("common".equals(oldRar)){refresh(i,true);return false;}
        double total=totalXp(oldLv,oldXp,oldRar,false);
        double[] conv=fromTotalXp(total,"common",true);
        int newLv=Math.max(oldLv,(int)conv[0]);
        double newXp=newLv>=100?0:(newLv>(int)conv[0]?0:conv[1]);
        var m=i.getItemMeta();var d=m.getPersistentDataContainer();
        d.set(key("rareza"),PersistentDataType.STRING,"common");
        d.set(key("nivel"),PersistentDataType.INTEGER,Math.min(100,newLv));
        d.set(key("xp"),PersistentDataType.DOUBLE,newXp);
        i.setItemMeta(m);
        refresh(i,true);
        return true;
    }

    private int backupAllPlayers(){
        Path dir=getDataFolder().toPath().resolve("jugadores");
        if(!Files.exists(dir))return 0;
        String stamp=LocalDateTime.now().format(DateTimeFormatter.ofPattern("yyyyMMdd-HHmmss"));
        Path bk=getDataFolder().toPath().resolve("respaldo-pre-rarezas-"+stamp);
        int count=0;
        try{
            Files.createDirectories(bk);
            try(var stream=Files.list(dir)){
                for(Path p:stream.toList()){
                    if(Files.isRegularFile(p)&&p.getFileName().toString().endsWith(".yml")){
                        Files.copy(p,bk.resolve(p.getFileName()),StandardCopyOption.REPLACE_EXISTING);
                        count++;
                    }
                }
            }
        }catch(Exception ex){getLogger().warning("Error respaldando jugadores: "+ex.getMessage());}
        return count;
    }

    public void migrate(Player p){
        if(!enabled(p))return;
        State s=state(p);
        boolean modern=newBalance(p);
        for(String id:getConfig().getConfigurationSection("mascotas").getKeys(false)){
            // OP hasPermission is true for unknown nodes: only effective, explicitly granted permissions count.
            boolean has=p.getEffectivePermissions().stream().anyMatch(v->v.getValue()&&v.getPermission().equals("astral.mascota."+id));
            if(!has || s.migrated.contains(id))continue;
            String rar=modern?"common":def(id,false).getString("rareza","common");
            ItemStack i=create(id,oldLevel(p,id),rar);refresh(i,modern);s.pets.add(i);s.migrated.add(id);
            try{save(p);}catch(RuntimeException ex){s.pets.remove(i);s.migrated.remove(id);throw ex;}
        }
        if(modern && !s.rarityMigrated)migrateRarityToCommon(p);
        syncBestQualityLevels(p);
        p.addScoreboardTag(TAG); // permisos viejos se conservan pero no se consumen de nuevo
        score(p,"mascota",0);
    }

    private void clear(Player p){
        UUID model=models.remove(p.getUniqueId());if(model!=null){Entity e=Bukkit.getEntity(model);if(e!=null)e.remove();}
        for(Attribute a:List.of(Attribute.MAX_HEALTH,Attribute.MOVEMENT_SPEED,Attribute.BLOCK_BREAK_SPEED,Attribute.JUMP_STRENGTH,Attribute.KNOCKBACK_RESISTANCE)){
            var v=p.getAttribute(a);if(v!=null)for(var m:new ArrayList<>(v.getModifiers()))if(m.getKey().getNamespace().equals(getName().toLowerCase(Locale.ROOT)))v.removeModifier(m);
        }
        if(p.getHealth()>p.getAttribute(Attribute.MAX_HEALTH).getValue())p.setHealth(p.getAttribute(Attribute.MAX_HEALTH).getValue());
        var u=AuraSkillsApi.get().getUser(p.getUniqueId());
        if(u!=null && u.isLoaded())for(String k:new ArrayList<>(u.getTraitModifiers().keySet()))if(k.startsWith(PREFIX))u.removeTraitModifier(k);
        score(p,"pet.def",0);score(p,"pet.defpct",0);score(p,"pet.luck",0);score(p,"pet.newlv",0);score(p,"petsel",0);
        for(int n=0;n<6;n++){p.removeScoreboardTag("astral.pp"+n);p.removeScoreboardTag("astral.pmv"+n);}
        for(int n=0;n<12;n++){p.removeScoreboardTag("astral.pm"+n);p.removeScoreboardTag("astral.pr"+n);}
        caravanaShield.remove(p.getUniqueId());
    }

    private void attribute(Player p,Attribute a,String name,double n,AttributeModifier.Operation op){
        var v=p.getAttribute(a);if(v==null)return;
        for(var m:new ArrayList<>(v.getModifiers()))if(m.getKey().equals(key(name)))v.removeModifier(m);
        if(n!=0)v.addModifier(new AttributeModifier(key(name),n,op));
    }

    private void trait(Player p,Traits t,String name,double n){
        var u=AuraSkillsApi.get().getUser(p.getUniqueId());if(u==null || !u.isLoaded() || n==0)return;
        var m=new TraitModifier(PREFIX+name,t,n,AuraSkillsModifier.Operation.ADD_PERCENT);m.setNonPersistent();u.addTraitModifier(m);
    }

    public void apply(Player p){
        clear(p);ItemStack i=active(p);if(i==null)return;
        boolean modern=newBalance(p);
        attribute(p,Attribute.MAX_HEALTH,"vida",stat(i,"vida",modern)/100,AttributeModifier.Operation.MULTIPLY_SCALAR_1);
        refreshDynamicSpeed(p,i,modern);
        attribute(p,Attribute.BLOCK_BREAK_SPEED,"minado",stat(i,"minado",modern)/100,AttributeModifier.Operation.MULTIPLY_SCALAR_1);
        attribute(p,Attribute.JUMP_STRENGTH,"salto",ability(i,"salto",modern)/100,AttributeModifier.Operation.MULTIPLY_SCALAR_1);
        attribute(p,Attribute.KNOCKBACK_RESISTANCE,"raices",ability(i,"raices",modern)/100,AttributeModifier.Operation.ADD_NUMBER);
        trait(p,Traits.MAX_MANA,"mana",stat(i,"mana",modern));
        trait(p,Traits.MANA_REGEN,"regen_mana",stat(i,"regen_mana",modern)+ability(i,"simbiosis",modern));
        trait(p,Traits.LUCK,"suerte",stat(i,"suerte",modern));
        if(modern){
            score(p,"pet.def",0);
            score(p,"pet.defpct",(int)Math.round(stat(i,"defensa",true)*100));
        }else{
            score(p,"pet.def",(int)Math.round(stat(i,"defensa",false)));
            score(p,"pet.defpct",0);
        }
        score(p,"pet.newlv",level(i));
        score(p,"pet.luck",(int)Math.round((stat(i,"suerte",modern)+ability(i,"raro",modern))*100));
        boolean solar=p.getWorld().getTime()<12300 || special(i,"zenit",modern)>0;
        double moneyPct=stat(i,"plata",modern)+ability(i,"botin",modern)+(solar?ability(i,"calidez",modern):0);
        int money=(int)Math.min(63,Math.round(moneyPct));
        for(int n=0;n<6;n++)if((money>>n&1)==1)p.addScoreboardTag("astral.pp"+n);
        int mineSell=(int)Math.min(63,Math.round(ability(i,"esporas_oro",modern)));
        for(int n=0;n<6;n++)if((mineSell>>n&1)==1)p.addScoreboardTag("astral.pmv"+n);
        int discount=(int)Math.min(4000,Math.round(ability(i,"escoba",modern)*100));
        for(int bit=0;bit<12;bit++)if((discount>>bit&1)==1)p.addScoreboardTag("astral.pm"+bit);
        int regen=(int)Math.min(4000,Math.round(stat(i,"regen_vida",modern)*100));
        for(int bit=0;bit<12;bit++)if((regen>>bit&1)==1)p.addScoreboardTag("astral.pr"+bit);
        String id=str(i,"tipo");int n=id.equals("fenix")?6:7+new ArrayList<>(getConfig().getConfigurationSection("mascotas").getKeys(false)).indexOf(id);
        score(p,"petsel",n);
        spawn(p,i);
    }

    private void refreshDynamicSpeed(Player p,ItemStack i,boolean modern){
        double sp=stat(i,"velocidad",modern);
        boolean ooc=System.currentTimeMillis()-combat.getOrDefault(p.getUniqueId(),0L)>5000;
        if(ooc)sp+=ability(i,"trote",modern);
        if(caravanaShield.contains(p.getUniqueId()))sp+=15.0;
        if(frenzyUntil.getOrDefault(p.getUniqueId(),0L)>System.currentTimeMillis())
            sp+=frenzyStacks.getOrDefault(p.getUniqueId(),0)*3.0;
        attribute(p,Attribute.MOVEMENT_SPEED,"velocidad",sp/100.0,AttributeModifier.Operation.MULTIPLY_SCALAR_1);
    }

    private void spawn(Player p,ItemStack i){
        try{var mm=MythicBukkit.inst();Entity e=mm.getAPIHelper().spawnMythicMob("astral_pet_"+str(i,"tipo"),p.getLocation());
            mm.getMobManager().getActiveMob(e.getUniqueId()).orElseThrow().setOwnerUUID(p.getUniqueId());
            e.addScoreboardTag("astral.pet");models.put(p.getUniqueId(),e.getUniqueId());
        }catch(Exception ex){getLogger().warning("Modelo no disponible para "+str(i,"tipo")+": "+ex.getMessage());}
    }

    public void select(Player p,String uuid){
        State s=state(p);String old=s.active;s.active=uuid.equals(s.active)?"":uuid;
        try{save(p);}catch(RuntimeException ex){s.active=old;throw ex;}apply(p);
    }

    public boolean deposit(Player p,int slot){
        ItemStack i=p.getInventory().getItem(slot);State s=state(p);
        if(!enabled(p)||!pet(i)||s.pets.stream().anyMatch(x->str(x,"uuid").equals(str(i,"uuid"))))return false;
        ItemStack stored=i.clone();refresh(stored,newBalance(p));journal(p,stored,"guardar");s.pets.add(stored);p.getInventory().setItem(slot,null);
        try{save(p);p.saveData();}catch(RuntimeException ex){s.pets.remove(stored);p.getInventory().setItem(slot,i);throw ex;}
        finishJournal(p);
        syncBestQualityLevels(p);
        return true;
    }

    public boolean withdraw(Player p,int n){
        State s=state(p);int slot=p.getInventory().firstEmpty();if(!enabled(p)||slot<0||n<0||n>=s.pets.size())return false;
        ItemStack i=s.pets.get(n);journal(p,i,"sacar");String old=s.active;if(str(i,"uuid").equals(s.active))s.active="";
        s.pets.remove(n);refresh(i,newBalance(p));p.getInventory().setItem(slot,i.clone());
        try{save(p);p.saveData();}catch(RuntimeException ex){s.pets.add(n,i);s.active=old;p.getInventory().setItem(slot,null);throw ex;}
        finishJournal(p);apply(p);return true;
    }

    /** Fusiona 4 mascotas iguales (misma especie y rareza) en 1 de la rareza siguiente conservando XP total de la mejor. */
    public ItemStack fuse(Player p,String tipo,String rarity){
        if(!enabled(p)||!newBalance(p))throw new IllegalStateException("Fusion no habilitada");
        String targetRar=nextRarity(rarity);
        if(targetRar==null)throw new IllegalArgumentException("Rareza ya es maxima");
        int need=getConfig().getInt("fusion-cantidad",4);
        State s=state(p);
        List<ItemStack> matches=new ArrayList<>();
        for(ItemStack it:s.pets)if(tipo.equals(str(it,"tipo"))&&rarity.equals(str(it,"rareza")))matches.add(it);
        if(matches.size()<need)throw new IllegalStateException("Necesitas "+need+" mascotas iguales");
        // Ordenar por XP total descendente: conservar la de MAS nivel/XP y consumir las 3 de menor nivel.
        matches.sort(Comparator.comparingDouble((ItemStack it)->totalXp(level(it),experience(it),rarity,true)).reversed());
        ItemStack best=matches.getFirst();
        List<ItemStack> consumed=new ArrayList<>();
        for(int k=0;k<need-1;k++)consumed.add(matches.get(matches.size()-1-k));
        double total=totalXp(level(best),experience(best),rarity,true);
        double[] conv=fromTotalXp(total,targetRar,true);
        int newLv=(int)conv[0];
        double newXp=conv[1];
        // Si alguna consumida era la activa, pasar activa a la resultante.
        for(ItemStack c:consumed){
            if(str(c,"uuid").equals(s.active))s.active=str(best,"uuid");
            s.pets.remove(c);
        }
        var m=best.getItemMeta();var d=m.getPersistentDataContainer();
        d.set(key("rareza"),PersistentDataType.STRING,targetRar);
        d.set(key("nivel"),PersistentDataType.INTEGER,newLv);
        d.set(key("xp"),PersistentDataType.DOUBLE,newXp);
        best.setItemMeta(m);
        refresh(best,true);
        save(p);
        apply(p);
        p.playSound(p.getLocation(),Sound.UI_TOAST_CHALLENGE_COMPLETE,.8f,1.1f);
        p.sendMessage(color("&a&l✦ FUSION COMPLETA: "+rarityColor(targetRar)+def(tipo,true).getString("nombre")
            +" ["+rarityLabel(targetRar)+"] &eNv. "+newLv+"&a."));
        return best;
    }

    private FusionPlan planFuseAll(State s){
        int need=Math.max(2,getConfig().getInt("fusion-cantidad",4));
        List<SimPet> pool=new ArrayList<>(s.pets.size());
        SimPet activePet=null;
        for(ItemStack it:s.pets){
            SimPet sp=new SimPet(it,str(it,"tipo"),str(it,"rareza"),level(it),experience(it));
            pool.add(sp);
            if(str(it,"uuid").equals(s.active))activePet=sp;
        }
        List<SimPet> removed=new ArrayList<>();
        List<FusionStep> steps=new ArrayList<>();
        int totalFusions=0, totalConsumed=0;
        for(String rarity:RARITY_ORDER){
            String targetRar=nextRarity(rarity);
            if(targetRar==null)continue;
            Map<String,List<SimPet>> bySpecies=new LinkedHashMap<>();
            for(SimPet sp:pool){
                if(rarity.equals(sp.rarity))bySpecies.computeIfAbsent(sp.tipo,k->new ArrayList<>()).add(sp);
            }
            for(var entry:bySpecies.entrySet()){
                List<SimPet> matches=entry.getValue();
                if(matches.size()<need)continue;
                SimPet curActive=activePet;
                matches.sort(Comparator.comparingDouble((SimPet sp)->totalXp(sp.lv,sp.xp,rarity,true)).reversed()
                    .thenComparingInt(sp->sp==curActive?0:1));
                while(matches.size()>=need){
                    SimPet best=matches.removeFirst();
                    List<SimPet> consumed=new ArrayList<>(need-1);
                    for(int k=0;k<need-1;k++)consumed.add(matches.removeLast());
                    double total=totalXp(best.lv,best.xp,rarity,true);
                    double[] conv=fromTotalXp(total,targetRar,true);
                    best.rarity=targetRar;
                    best.lv=(int)conv[0];
                    best.xp=conv[1];
                    best.upgraded=true;
                    for(SimPet c:consumed){
                        if(c==activePet)activePet=best;
                        pool.remove(c);
                        removed.add(c);
                    }
                    steps.add(new FusionStep(entry.getKey(),rarity,targetRar,best.lv));
                    totalFusions++;
                    totalConsumed+=consumed.size();
                }
            }
        }
        return new FusionPlan(pool,removed,steps,activePet,totalFusions,totalConsumed);
    }

    /** Cuenta cuantas fusiones (incluyendo cadenas) puede hacer el jugador ahora. */
    public int countPossibleFusions(Player p){
        if(!enabled(p)||!newBalance(p))return 0;
        return planFuseAll(state(p)).totalFusions;
    }

    /** Fusiona todas las mascotas posibles en cadena (Comun -> Rara -> Epica -> Legendaria) conservando la mejor XP. */
    public int fuseAll(Player p){
        if(!enabled(p)||!newBalance(p))throw new IllegalStateException("Fusion no habilitada");
        State s=state(p);
        FusionPlan plan=planFuseAll(s);
        if(plan.totalFusions<=0)return 0;
        Set<ItemStack> toRemove=Collections.newSetFromMap(new IdentityHashMap<>());
        for(SimPet c:plan.removed)toRemove.add(c.real);
        s.pets.removeIf(toRemove::contains);
        for(SimPet sp:plan.pool){
            if(!sp.upgraded)continue;
            var m=sp.real.getItemMeta();var d=m.getPersistentDataContainer();
            d.set(key("rareza"),PersistentDataType.STRING,sp.rarity);
            d.set(key("nivel"),PersistentDataType.INTEGER,sp.lv);
            d.set(key("xp"),PersistentDataType.DOUBLE,sp.xp);
            sp.real.setItemMeta(m);
            refresh(sp.real,true);
        }
        if(plan.activePet!=null && !s.active.isEmpty()){
            s.active=str(plan.activePet.real,"uuid");
        }
        syncBestQualityLevels(p);
        save(p);
        apply(p);
        p.playSound(p.getLocation(),Sound.UI_TOAST_CHALLENGE_COMPLETE,.8f,1.1f);
        p.sendMessage(color("&a&l✦ FUSION MASIVA COMPLETA: &e"+plan.totalFusions
            +(plan.totalFusions==1?" fusion":" fusiones")+" &7("+plan.totalConsumed+" copias consumidas)"));
        List<String> summary=summarizeUpgraded(plan.upgradedPets(),8);
        for(String line:summary)p.sendMessage(color(line));
        return plan.totalFusions;
    }

    private List<String> summarizeUpgraded(List<SimPet> upgraded,int maxLines){
        Map<String,int[]> agg=new LinkedHashMap<>();
        for(SimPet sp:upgraded){
            String k=sp.tipo+":"+sp.rarity;
            int[] v=agg.computeIfAbsent(k,x->new int[]{0,0});
            v[0]++;
            if(sp.lv>v[1])v[1]=sp.lv;
        }
        List<String> lines=new ArrayList<>();
        int shown=0;
        for(var entry:agg.entrySet()){
            if(shown>=maxLines){
                int rest=agg.size()-shown;
                lines.add("&8... y "+rest+(rest==1?" resultado mas.":" resultados mas."));
                break;
            }
            String[] parts=entry.getKey().split(":");
            String tipo=parts[0], rar=parts[1];
            int count=entry.getValue()[0], bestLv=entry.getValue()[1];
            String name=def(tipo,true).getString("nombre",tipo);
            String qty=count>1?" &7x"+count:"";
            lines.add("&7• "+rarityColor(rar)+name+" ["+rarityLabel(rar)+"]"+qty+" &e(Nv. "+bestLv+")");
            shown++;
        }
        return lines;
    }

    private ItemStack criadoraMenuButton(State s){
        FusionPlan plan=planFuseAll(s);
        List<String> lore=new ArrayList<>();
        if(plan.totalFusions>0){
            lore.add("&a&l✦ ¡Tenes "+plan.totalFusions+(plan.totalFusions==1?" fusion lista!":" fusiones listas!"));
            lore.add("&7Junta 4 mascotas iguales para subir de rareza.");
            lore.add("");
            lore.add("&eIzq: &7Abrir Criadora");
            lore.add("&aDer / Shift: &7Fusionar todo");
        }else{
            lore.add("&7Junta 4 mascotas iguales");
            lore.add("&7para subir de rareza sin gastar plata.");
        }
        ItemStack btn=button(Material.AMETHYST_CLUSTER,"&d&lCriadora · Fusionar",lore.toArray(String[]::new));
        if(plan.totalFusions>0){
            var m=btn.getItemMeta();m.setEnchantmentGlintOverride(true);btn.setItemMeta(m);
        }
        return btn;
    }

    public String rollGachaRarity(){
        var sec=getConfig().getConfigurationSection("gacha-rarezas");
        if(sec==null)return "common";
        double total=0;
        for(String r:RARITY_ORDER)total+=Math.max(0,sec.getDouble(r,0));
        if(total<=0)return "common";
        double roll=ThreadLocalRandom.current().nextDouble(total), acc=0;
        for(String r:RARITY_ORDER){acc+=Math.max(0,sec.getDouble(r,0));if(roll<acc)return r;}
        return "common";
    }

    private boolean hasSpeciesAtOrAbove(Player p,String id,String minRarity){
        int minRank=rarityRank(minRarity);
        State s=state(p);
        for(ItemStack i:s.pets)if(id.equals(str(i,"tipo"))&&rarityRank(str(i,"rareza"))>=minRank)return true;
        for(ItemStack i:p.getInventory().getContents())if(pet(i)&&id.equals(str(i,"tipo"))&&rarityRank(str(i,"rareza"))>=minRank)return true;
        return false;
    }

    private boolean depositVault(Player p,double amount){
        if(amount<=0)return false;
        balanceGuard.add(p.getUniqueId());
        try{
            Class<?> api=Class.forName("net.milkbowl.vault.economy.Economy");
            var reg=Bukkit.getServicesManager().getRegistration(api);
            if(reg!=null){
                Object r=api.getMethod("depositPlayer",OfflinePlayer.class,double.class).invoke(reg.getProvider(),p,amount);
                return (boolean)r.getClass().getMethod("transactionSuccess").invoke(r);
            }
            Bukkit.dispatchCommand(Bukkit.getConsoleSender(),"eco give "+p.getName()+" "+(long)Math.round(amount));
            return true;
        }catch(Exception ignored){
            Bukkit.dispatchCommand(Bukkit.getConsoleSender(),"eco give "+p.getName()+" "+(long)Math.round(amount));
            return true;
        }finally{balanceGuard.remove(p.getUniqueId());}
    }

    /** Entrega premio de gacha: siempre mascota (para fusionar) salvo que ya tenga Legendaria (100.000$). */
    public String awardGachaPet(Player p,String id){return awardGachaPet(p,id,null);}
    public String awardGachaPet(Player p,String id,String forcedRarity){
        if(def(id,true)==null)throw new IllegalArgumentException("Mascota invalida");
        if(!enabled(p)){
            Bukkit.dispatchCommand(Bukkit.getConsoleSender(),"lp user "+p.getName()+" permission set astral.mascota."+id+" true");
            p.sendMessage(color("&6Nueva mascota: escribi /mascotas para invocarla."));
            return "perm";
        }
        migrate(p);
        boolean modern=newBalance(p);
        long comp=getConfig().getLong("gacha-compensacion-legendaria",100000L);
        String name=def(id,modern).getString("nombre",id);
        if(modern){
            if(hasSpeciesAtOrAbove(p,id,"legendary")){
                depositVault(p,comp);
                p.sendMessage(color("&eYa tenes &6"+name+" LEGENDARIA&e: recibis &6$"+String.format(Locale.ROOT,"%,d",comp).replace(',','.')+"&e en compensacion."));
                return "comp_legendary";
            }
            String rar=forcedRarity!=null?forcedRarity:rollGachaRarity();
            ItemStack item=create(id,1,rar);refresh(item,true);
            storeAwardedPet(p,item);
            p.sendMessage(color("&a✦ ¡Nueva mascota! "+rarityColor(rar)+name+" ["+rarityLabel(rar)+"] &7(guardada en /mascotas; junta 4 iguales para fusionar)."));
            return "pet:"+rar;
        }else{
            String nativeRar=def(id,false).getString("rareza","common");
            if(hasSpeciesAtOrAbove(p,id,nativeRar)){
                depositVault(p,comp);
                p.sendMessage(color("&eYa tenias &f"+name+"&e: recibis &6$"+String.format(Locale.ROOT,"%,d",comp).replace(',','.')+"&e en compensacion."));
                return "comp_dup";
            }
            ItemStack item=create(id,1,nativeRar);refresh(item,false);
            storeAwardedPet(p,item);
            p.sendMessage(color("&6Nueva mascota: &f"+name+"&6. Escribi /mascotas para invocarla."));
            return "pet:"+nativeRar;
        }
    }

    private void storeAwardedPet(Player p,ItemStack item){
        State st=state(p);
        st.pets.add(item);
        try{save(p);}catch(RuntimeException ex){st.pets.remove(item);throw ex;}
        syncBestQualityLevels(p);
    }

    /** Elige la mejor copia de una especie: mayor rareza, luego mayor XP total, luego la activa. */
    private ItemStack bestCopy(List<ItemStack> copies,String activeUuid,boolean modern){
        ItemStack best=copies.getFirst();
        for(int k=1;k<copies.size();k++){
            ItemStack cur=copies.get(k);
            int cmpR=Integer.compare(rarityRank(str(cur,"rareza")),rarityRank(str(best,"rareza")));
            if(cmpR>0){best=cur;continue;}
            if(cmpR<0)continue;
            double xpCur=totalXp(level(cur),experience(cur),str(cur,"rareza"),modern);
            double xpBest=totalXp(level(best),experience(best),str(best,"rareza"),modern);
            if(xpCur>xpBest+1e-6){best=cur;continue;}
            if(Math.abs(xpCur-xpBest)<=1e-6 && str(cur,"uuid").equals(activeUuid))best=cur;
        }
        return best;
    }

    /** Devuelve solo una mascota por especie (la de mejor calidad del jugador). */
    public List<ItemStack> bestPerSpecies(State s,boolean modern){
        Map<String,List<ItemStack>> bySpecies=new LinkedHashMap<>();
        for(ItemStack it:s.pets)bySpecies.computeIfAbsent(str(it,"tipo"),k->new ArrayList<>()).add(it);
        List<ItemStack> out=new ArrayList<>(bySpecies.size());
        for(List<ItemStack> copies:bySpecies.values())out.add(bestCopy(copies,s.active,modern));
        return out;
    }

    /** Adapta el nivel/XP de la copia de mejor calidad de cada especie usando el mayor XP acumulado en esa especie. */
    public boolean syncBestQualityLevels(Player p){
        State s=state(p);
        if(s.pets.isEmpty())return false;
        boolean modern=newBalance(p);
        Map<String,List<ItemStack>> bySpecies=new LinkedHashMap<>();
        for(ItemStack it:s.pets)bySpecies.computeIfAbsent(str(it,"tipo"),k->new ArrayList<>()).add(it);
        boolean changed=false, activeChanged=false;
        for(List<ItemStack> copies:bySpecies.values()){
            if(copies.size()<=1)continue;
            ItemStack best=bestCopy(copies,s.active,modern);
            String bestRar=str(best,"rareza");
            double maxXp=0;
            for(ItemStack it:copies){
                double t=totalXp(level(it),experience(it),str(it,"rareza"),modern);
                if(t>maxXp)maxXp=t;
            }
            double bestXp=totalXp(level(best),experience(best),bestRar,modern);
            if(maxXp>bestXp+1e-6){
                double[] conv=fromTotalXp(maxXp,bestRar,modern);
                var m=best.getItemMeta();var d=m.getPersistentDataContainer();
                d.set(key("nivel"),PersistentDataType.INTEGER,(int)conv[0]);
                d.set(key("xp"),PersistentDataType.DOUBLE,conv[1]);
                best.setItemMeta(m);
                refresh(best,modern);
                changed=true;
                if(str(best,"uuid").equals(s.active))activeChanged=true;
            }
            for(ItemStack it:copies){
                if(it!=best && str(it,"uuid").equals(s.active) && rarityRank(str(it,"rareza"))<rarityRank(bestRar)){
                    s.active=str(best,"uuid");
                    changed=true;activeChanged=true;
                }
            }
        }
        if(changed){
            save(p);
            if(activeChanged)apply(p);
        }
        return changed;
    }

    private Path journalFile(Player p){return getDataFolder().toPath().resolve("jugadores/"+p.getUniqueId()+".transferencia.yml");}
    private void journal(Player p,ItemStack i,String action){
        if(Files.exists(journalFile(p)))throw new IllegalStateException("Hay una transferencia pendiente; reconecta para recuperarla");
        var y=new YamlConfiguration();y.set("item",i);y.set("accion",action);
        try{Files.createDirectories(journalFile(p).getParent());y.save(journalFile(p).toFile());}
        catch(Exception ex){throw new IllegalStateException("No se pudo iniciar la transferencia",ex);}
    }
    private void finishJournal(Player p){try{Files.deleteIfExists(journalFile(p));}catch(Exception ex){throw new IllegalStateException("No se pudo cerrar transferencia",ex);}}
    private void recover(Player p){
        Path path=journalFile(p);if(!Files.exists(path))return;
        try{var y=new YamlConfiguration();y.load(path.toFile());ItemStack i=y.getItemStack("item");if(!pet(i))throw new IllegalStateException("Transferencia invalida");
            State s=state(p);String uuid=str(i,"uuid");
            boolean inMenu=s.pets.stream().anyMatch(x->str(x,"uuid").equals(uuid));
            boolean inHand=false;for(ItemStack x:p.getInventory().getContents())if(pet(x)&&str(x,"uuid").equals(uuid))inHand=true;
            if(y.getString("accion").equals("guardar")){
                if(!inMenu)s.pets.add(i);
                for(int n=0;n<p.getInventory().getSize();n++){ItemStack x=p.getInventory().getItem(n);if(pet(x)&&str(x,"uuid").equals(uuid))p.getInventory().setItem(n,null);}
            }else{
                if(!inHand){int slot=p.getInventory().firstEmpty();if(slot<0)throw new IllegalStateException("Libera un espacio y reconecta para recuperar tu mascota");p.getInventory().setItem(slot,i);}
                s.pets.removeIf(x->str(x,"uuid").equals(uuid));if(s.active.equals(uuid))s.active="";
            }
            save(p);p.saveData();finishJournal(p);
        }catch(Exception ex){throw new IllegalStateException("Recuperacion pendiente: "+path,ex);}
    }

    public boolean isCapped(Player p){
        State s=state(p);
        if(System.currentTimeMillis()-s.xpWindowStart>=60_000L)return false;
        return s.xpWindowUsedFrac>=0.999;
    }

    public int capSecondsLeft(Player p){
        State s=state(p);
        long rem=60_000L-(System.currentTimeMillis()-s.xpWindowStart);
        return rem<=0?0:(int)Math.ceil(rem/1000.0);
    }

    private static final String R_TITLE="\uf700\uf710\uf718\uf702\uf711\uf719\uf712\uf71a\uf702\uf713\uf71b\uf714\uf71c\uf702\uf715\uf71d\uf701";
    private static final int[] PET_SLOTS={19,20,21,22,23,24,25, 28,29,30,31,32,33,34};

    public void menu(Player p,int page){
        if(!enabled(p))return;migrate(p);syncBestQualityLevels(p);State s=state(p);
        boolean modernUi=newUi(p), modernBal=newBalance(p);
        boolean capped=isCapped(p);int capSec=capSecondsLeft(p);
        List<ItemStack> visible=bestPerSpecies(s,modernBal);
        Map<String,Integer> counts=new HashMap<>();
        for(ItemStack it:s.pets)counts.merge(str(it,"tipo"),1,Integer::sum);
        if(!modernUi){
            int pages=Math.max(1,(visible.size()+44)/45);page=Math.max(0,Math.min(pages-1,page));
            View v=new View(p,page,false);
            v.inv=Bukkit.createInventory(v,54,color(getConfig().getString("titulo"))+" "+(page+1)+"/"+pages);
            for(int n=0;n<45 && n+page*45<visible.size();n++){
                ItemStack i=visible.get(n+page*45);refresh(i,modernBal);ItemStack shown=i.clone();
                v.shownUuids.add(str(i,"uuid"));
                var m=shown.getItemMeta();var lore=m.getLore()==null?new ArrayList<String>():new ArrayList<>(m.getLore());
                int cnt=counts.getOrDefault(str(i,"tipo"),1);
                if(cnt>1)lore.add(color("&7Copias totales: &f"+cnt+" &8(fusionables en Criadora)"));
                if(str(i,"uuid").equals(s.active)){
                    m.setEnchantmentGlintOverride(true);lore.add(color("&a&lACTIVA"));
                    if(capped)lore.add(color("&8⏳ Tope de XP de este minuto alcanzado ("+capSec+" s)"));
                }
                m.setLore(lore);shown.setItemMeta(m);
                v.inv.setItem(n,shown);
            }
            v.inv.setItem(45,button(Material.ARROW,"&eAnterior"));
            if(modernBal)v.inv.setItem(48,criadoraMenuButton(s));
            v.inv.setItem(49,button(Material.BONE,"&eIzq: invocar/guardar | Der/Shift: sacar"));
            v.inv.setItem(53,button(Material.ARROW,"&eSiguiente"));
            p.openInventory(v.inv);
            return;
        }
        // 09/12 (dueno): todas las especies a la vista (solo la mejor calidad de cada una); las que no tenes aparecen bloqueadas al final.
        Set<String> tengo=new HashSet<>();for(ItemStack i:visible)tengo.add(str(i,"tipo"));
        List<String> bloqueadas=new ArrayList<>();for(String id:getConfig().getConfigurationSection("mascotas").getKeys(false))if(!tengo.contains(id))bloqueadas.add(id);
        int totalPages=Math.max(1,(visible.size()+bloqueadas.size()+13)/14);
        page=Math.max(0,Math.min(totalPages-1,page));
        View v=new View(p,page,true);
        v.inv=Bukkit.createInventory(v,54,Component.text(R_TITLE,NamedTextColor.WHITE).font(net.kyori.adventure.key.Key.key("astral","r_mascotas")));
        // Mascota activa destacada arriba al centro (slot 13) con borde del color de su rareza.
        ItemStack act=active(p);
        if(act!=null){
            refresh(act,modernBal);ItemStack shown=act.clone();var m=shown.getItemMeta();
            m.setEnchantmentGlintOverride(true);var lore=m.getLore()==null?new ArrayList<String>():new ArrayList<>(m.getLore());
            lore.add(color("&6&l✦ ACTIVA · Nv. "+level(act)));
            if(capped)lore.add(color("&8⏳ Tope de XP de este minuto alcanzado ("+capSec+" s)"));
            lore.add(color("&7Clic para guardar"));m.setLore(lore);shown.setItemMeta(m);
            v.inv.setItem(13,shown);
            if(modernBal){
                String rar=str(act,"rareza");
                ItemStack border=button(rarityGlass(rar),rarityColor(rar)+"✦ "+rarityLabel(rar));
                v.inv.setItem(12,border);v.inv.setItem(14,border);
            }
        }else{
            v.inv.setItem(13,uiBtn("astral:ui_r/guardar","&7Sin mascota activa","&7Elegi una mascota de las filas de abajo."));
        }
        // Dos filas de 7 mascotas (slots 19..25 y 28..34)
        for(int n=0;n<PET_SLOTS.length && n+page*14<visible.size();n++){
            ItemStack i=visible.get(n+page*14);refresh(i,modernBal);ItemStack shown=i.clone();
            v.shownUuids.add(str(i,"uuid"));
            var m=shown.getItemMeta();var lore=m.getLore()==null?new ArrayList<String>():new ArrayList<>(m.getLore());
            int cnt=counts.getOrDefault(str(i,"tipo"),1);
            if(cnt>1)lore.add(color("&7Copias totales: &f"+cnt+" &8(fusionables en Criadora)"));
            if(str(i,"uuid").equals(s.active)){m.setEnchantmentGlintOverride(true);lore.add(color("&a&lACTIVA"));}
            lore.add(color("&7Izq: invocar/guardar · Der/Shift: sacar"));m.setLore(lore);shown.setItemMeta(m);
            v.inv.setItem(PET_SLOTS[n],shown);
        }
        for(int n=0;n<PET_SLOTS.length;n++){int k=n+page*14-visible.size();if(k<0||k>=bloqueadas.size())continue;
            var d=def(bloqueadas.get(k),modernBal);
            v.inv.setItem(PET_SLOTS[n],uiBtn("astral:ui_r/candado","&8🔒 "+(d==null?bloqueadas.get(k):d.getString("nombre")),"&7No la tenés todavía.","&7Se consigue en la &dGacha de Monturas&7."));}
        v.inv.setItem(45,uiBtn("astral:ui_r/volver","&e&lVolver","&7Volver al Menu Astral"));
        v.inv.setItem(47,uiBtn("astral:ui_r/guardar","&6&lGuardar","&7Guarda tu mascota activa."));
        if(modernBal)v.inv.setItem(48,criadoraMenuButton(s));
        v.inv.setItem(49,uiBtn("astral:ui_r/gacha","&d&lGacha de Monturas","&7Consegui nuevas mascotas y monturas."));
        if(page>0)v.inv.setItem(50,uiBtn("astral:ui_r/anterior","&b&lAnterior","&7Pagina "+page+"/"+totalPages));
        if(page+1<totalPages)v.inv.setItem(51,uiBtn("astral:ui_r/siguiente","&b&lSiguiente","&7Pagina "+(page+2)+"/"+totalPages));
        v.inv.setItem(53,uiBtn("astral:ui_r/cerrar","&c&lCerrar"));
        p.openInventory(v.inv);
    }

    public void openCriadora(Player p){
        if(!enabled(p)||!newBalance(p)){
            p.sendMessage(color("&dCriadora de Mascotas: &7Estoy preparando mi taller. ¡Pronto disponible!"));
            return;
        }
        migrate(p);State s=state(p);
        int need=Math.max(2,getConfig().getInt("fusion-cantidad",4));
        FusionView fv=new FusionView(p);
        fv.inv=Bukkit.createInventory(fv,54,color("&5Criadora de Mascotas · Fusionar"));
        ItemStack pane=button(Material.PURPLE_STAINED_GLASS_PANE," ");
        for(int k=0;k<9;k++)fv.inv.setItem(k,pane);
        for(int k=45;k<54;k++)fv.inv.setItem(k,pane);
        fv.inv.setItem(4,button(Material.NETHER_STAR,"&d&lComo funciona la Fusion",
            "&7• Necesitas "+need+" mascotas de igual especie y rareza.",
            "&7• Se conserva la de mayor nivel y su XP total",
            "&7  se convierte a la curva de la nueva rareza.",
            "&7• Las otras "+(need-1)+" copias se consumen.",
            "&7• Gratis: no cuesta plata."));
        // Agrupar por (tipo, rareza) fusionables (common, rare, epic); mostrar primero las listas.
        Map<String,List<ItemStack>> grouped=new LinkedHashMap<>();
        for(ItemStack it:s.pets){
            String rar=str(it,"rareza");
            if(nextRarity(rar)==null)continue;
            grouped.computeIfAbsent(str(it,"tipo")+":"+rar,k->new ArrayList<>()).add(it);
        }
        List<Map.Entry<String,List<ItemStack>>> ordered=new ArrayList<>(grouped.entrySet());
        ordered.sort(Comparator.comparingInt((Map.Entry<String,List<ItemStack>> en)->en.getValue().size()>=need?0:1));
        int slot=9;
        for(var entry:ordered){
            if(slot>=45)break;
            String[] parts=entry.getKey().split(":");
            String tipo=parts[0], rar=parts[1], next=nextRarity(rar);
            List<ItemStack> list=new ArrayList<>(entry.getValue());
            list.sort(Comparator.comparingDouble((ItemStack it)->totalXp(level(it),experience(it),rar,true)).reversed());
            ItemStack best=list.getFirst();
            double total=totalXp(level(best),experience(best),rar,true);
            double[] conv=fromTotalXp(total,next,true);
            ItemStack icon=best.clone();refresh(icon,true);
            var m=icon.getItemMeta();
            boolean ready=list.size()>=need;
            if(ready)m.setEnchantmentGlintOverride(true);
            String name=def(tipo,true).getString("nombre",tipo);
            m.setDisplayName(color((ready?"&a&l✦ ":"&7")+name+" "+rarityColor(rar)+"["+rarityLabel(rar)+"] &7("+list.size()+"/"+need+")"));
            List<String> lore=new ArrayList<>();
            lore.add(color("&7Fusionar "+need+" iguales → "+rarityColor(next)+rarityLabel(next)));
            lore.add(color("&7Mejor copia actual: &eNv. "+level(best)));
            lore.add(color("&7Resultado estimado: "+rarityColor(next)+rarityLabel(next)+" Nv. "+(int)conv[0]));
            lore.add(color("&7Sin costo de plata · conserva tu XP total."));
            lore.add("");
            lore.add(color(ready?"&a&l▶ Clic para revisar y confirmar fusion":"&cTe faltan "+(need-list.size())+" copias iguales"));
            m.setLore(lore);icon.setItemMeta(m);
            fv.inv.setItem(slot,icon);
            fv.groups.add(new String[]{tipo,rar,String.valueOf(slot),ready?"1":"0"});
            slot++;
        }
        if(grouped.isEmpty()){
            fv.inv.setItem(22,button(Material.BOOK,"&eSin mascotas fusionables",
                "&7Guarda tus mascotas en /mascotas.",
                "&7Junta "+need+" de la misma especie y rareza para subirla."));
        }
        fv.inv.setItem(45,button(Material.ARROW,"&e&lVolver a /mascotas"));
        FusionPlan plan=planFuseAll(s);
        if(plan.totalFusions>0){
            List<String> fl=new ArrayList<>();
            fl.add("&7Fusiones posibles ahora: &a&l"+plan.totalFusions);
            fl.add("&7Copias a consumir: &c"+plan.totalConsumed);
            fl.add("&7Incluye fusiones en cadena (Comun → Legendaria).");
            fl.add("");
            fl.addAll(summarizeUpgraded(plan.upgradedPets(),6));
            fl.add("");
            fl.add("&a&l▶ Clic para revisar y fusionar todo");
            ItemStack fuseAllBtn=button(Material.ANVIL,"&a&l✦ Fusionar Todo",fl.toArray(String[]::new));
            var fm=fuseAllBtn.getItemMeta();fm.setEnchantmentGlintOverride(true);fuseAllBtn.setItemMeta(fm);
            fv.inv.setItem(49,fuseAllBtn);
        }else{
            fv.inv.setItem(49,button(Material.GRAY_DYE,"&7Fusionar Todo",
                "&cNo tenes mascotas listas para fusionar.",
                "&7Junta "+need+" copias iguales de la misma rareza."));
        }
        fv.inv.setItem(53,button(Material.BARRIER,"&c&lCerrar"));
        p.openInventory(fv.inv);
    }

    public void openFusionAllConfirm(Player p){
        if(!enabled(p)||!newBalance(p))return;
        State s=state(p);
        FusionPlan plan=planFuseAll(s);
        if(plan.totalFusions<=0){openCriadora(p);return;}
        List<SimPet> upgraded=plan.upgradedPets();
        ConfirmAllView cv=new ConfirmAllView(p);
        cv.inv=Bukkit.createInventory(cv,27,color("&5Confirmar Fusionar Todo · "+plan.totalFusions));
        ItemStack border=button(Material.PURPLE_STAINED_GLASS_PANE," ");
        for(int k=0;k<27;k++)cv.inv.setItem(k,border);
        int maxIcons=upgraded.size()<=7?upgraded.size():6;
        for(int k=0;k<maxIcons;k++){
            SimPet sp=upgraded.get(k);
            ItemStack preview=create(sp.tipo,sp.lv,sp.rarity);
            var pm=preview.getItemMeta();
            pm.getPersistentDataContainer().set(key("xp"),PersistentDataType.DOUBLE,sp.xp);
            preview.setItemMeta(pm);refresh(preview,true);
            pm=preview.getItemMeta();
            var plore=new ArrayList<>(pm.getLore()==null?List.<String>of():pm.getLore());
            plore.add(color("&a&lRESULTADO DE LA FUSION"));
            pm.setEnchantmentGlintOverride(true);pm.setLore(plore);preview.setItemMeta(pm);
            cv.inv.setItem(10+k,preview);
        }
        if(upgraded.size()>7){
            List<String> extra=new ArrayList<>();
            extra.add("&7Resultados totales: &e"+upgraded.size());
            extra.add("");
            extra.addAll(summarizeUpgraded(upgraded.subList(6,upgraded.size()),8));
            cv.inv.setItem(16,button(Material.BOOK,"&e&l+"+(upgraded.size()-6)+" mascotas mas",extra.toArray(String[]::new)));
        }
        cv.inv.setItem(21,button(Material.LIME_WOOL,"&a&lCONFIRMAR FUSIONAR TODO",
            "&7Fusiones a realizar: &a"+plan.totalFusions,
            "&7Copias consumidas: &c"+plan.totalConsumed,
            "&7Mascotas resultantes: &e"+upgraded.size(),
            "&7Conserva siempre la mejor XP total · gratis."));
        cv.inv.setItem(23,button(Material.RED_WOOL,"&c&lCANCELAR","&7Volver a la Criadora."));
        p.openInventory(cv.inv);
    }

    public void openFusionConfirm(Player p,String tipo,String rarity){
        if(!enabled(p)||!newBalance(p))return;
        String next=nextRarity(rarity);if(next==null)return;
        int need=getConfig().getInt("fusion-cantidad",4);
        State s=state(p);
        List<ItemStack> matches=new ArrayList<>();
        for(ItemStack it:s.pets)if(tipo.equals(str(it,"tipo"))&&rarity.equals(str(it,"rareza")))matches.add(it);
        if(matches.size()<need){openCriadora(p);return;}
        matches.sort(Comparator.comparingDouble((ItemStack it)->totalXp(level(it),experience(it),rarity,true)).reversed());
        ItemStack best=matches.getFirst();
        List<ItemStack> shown4=new ArrayList<>();
        shown4.add(best);
        for(int k=0;k<need-1;k++)shown4.add(matches.get(matches.size()-1-k));
        double total=totalXp(level(best),experience(best),rarity,true);
        double[] conv=fromTotalXp(total,next,true);
        ItemStack preview=create(tipo,(int)conv[0],next);
        var pm=preview.getItemMeta();
        pm.getPersistentDataContainer().set(key("xp"),PersistentDataType.DOUBLE,conv[1]);
        preview.setItemMeta(pm);refresh(preview,true);
        var plore=new ArrayList<>(pm.getLore()==null?List.<String>of():preview.getItemMeta().getLore());
        plore.add(color("&a&lRESULTADO DE LA FUSION"));
        pm=preview.getItemMeta();pm.setEnchantmentGlintOverride(true);pm.setLore(plore);preview.setItemMeta(pm);

        ConfirmView cv=new ConfirmView(p,tipo,rarity);
        cv.inv=Bukkit.createInventory(cv,27,color("&5Confirmar Fusion · "+rarityLabel(next)));
        ItemStack border=button(rarityGlass(next)," ");
        for(int k=0;k<27;k++)cv.inv.setItem(k,border);
        for(int k=0;k<4;k++){
            ItemStack copy=shown4.get(k).clone();refresh(copy,true);
            var cm=copy.getItemMeta();var cl=new ArrayList<>(cm.getLore()==null?List.<String>of():cm.getLore());
            cl.add(color(k==0?"&a&lSE CONSERVA (XP total)":"&cSE CONSUME"));
            cm.setLore(cl);copy.setItemMeta(cm);
            cv.inv.setItem(10+k,copy);
        }
        cv.inv.setItem(14,button(Material.ARROW,"&e&l→","&7"+rarityLabel(rarity)+" → "+rarityLabel(next)));
        cv.inv.setItem(15,preview);
        cv.inv.setItem(21,button(Material.LIME_WOOL,"&a&lCONFIRMAR FUSION",
            "&7Resultado: "+rarityColor(next)+def(tipo,true).getString("nombre")+" ["+rarityLabel(next)+"] Nv. "+(int)conv[0],
            "&7Se consumen "+(need-1)+" copias."));
        cv.inv.setItem(23,button(Material.RED_WOOL,"&c&lCANCELAR","&7Volver a la Criadora."));
        p.openInventory(cv.inv);
    }

    private ItemStack uiBtn(String model,String text,String... lore){
        var i=new ItemStack(Material.PAPER);var m=i.getItemMeta();
        m.setDisplayName(color(text));m.setItemModel(NamespacedKey.fromString(model));
        if(lore.length>0)m.setLore(Arrays.stream(lore).map(AstralMascotas::color).toList());
        i.setItemMeta(m);return i;
    }

    private ItemStack button(Material mat,String text,String... lore){
        var i=new ItemStack(mat);var m=i.getItemMeta();m.setDisplayName(color(text));
        if(lore.length>0)m.setLore(Arrays.stream(lore).map(AstralMascotas::color).toList());
        i.setItemMeta(m);return i;
    }

    @EventHandler(priority=EventPriority.LOWEST) public void click(InventoryClickEvent e){
        var holder=e.getView().getTopInventory().getHolder();
        if(holder instanceof FusionView fv){
            e.setCancelled(true);
            if(!(e.getWhoClicked() instanceof Player p)||!fv.owner.equals(p.getUniqueId()))return;
            int raw=e.getRawSlot();
            if(raw==45){Bukkit.getScheduler().runTask(this,()->menu(p,0));return;}
            if(raw==49){
                if(planFuseAll(state(p)).totalFusions>0){
                    Bukkit.getScheduler().runTask(this,()->openFusionAllConfirm(p));
                }else{
                    p.sendMessage(color("&eNo tenes mascotas listas para fusionar."));
                }
                return;
            }
            if(raw==53){p.closeInventory();return;}
            for(String[] g:fv.groups){
                if(Integer.parseInt(g[2])==raw && g[3].equals("1")){
                    String t=g[0], r=g[1];
                    Bukkit.getScheduler().runTask(this,()->openFusionConfirm(p,t,r));
                    return;
                }
            }
            return;
        }
        if(holder instanceof ConfirmAllView cv){
            e.setCancelled(true);
            if(!(e.getWhoClicked() instanceof Player p)||!cv.owner.equals(p.getUniqueId()))return;
            int raw=e.getRawSlot();
            if(raw==23){Bukkit.getScheduler().runTask(this,()->openCriadora(p));return;}
            if(raw==21){
                Bukkit.getScheduler().runTask(this,()->{
                    try{
                        int count=fuseAll(p);
                        if(count==0)p.sendMessage(color("&eNo tenes mascotas listas para fusionar."));
                        openCriadora(p);
                    }catch(Exception ex){p.sendMessage(color("&cNo se pudo fusionar: "+ex.getMessage()));openCriadora(p);}
                });
            }
            return;
        }
        if(holder instanceof ConfirmView cv){
            e.setCancelled(true);
            if(!(e.getWhoClicked() instanceof Player p)||!cv.owner.equals(p.getUniqueId()))return;
            int raw=e.getRawSlot();
            if(raw==23){Bukkit.getScheduler().runTask(this,()->openCriadora(p));return;}
            if(raw==21){
                Bukkit.getScheduler().runTask(this,()->{
                    try{fuse(p,cv.tipo,cv.rarity);openCriadora(p);}
                    catch(Exception ex){p.sendMessage(color("&cNo se pudo fusionar: "+ex.getMessage()));openCriadora(p);}
                });
            }
            return;
        }
        if(!(holder instanceof View v))return;e.setCancelled(true);
        if(!(e.getWhoClicked() instanceof Player p)||!v.owner.equals(p.getUniqueId())||!enabled(p))return;
        if(e.getClick()!=ClickType.LEFT && e.getClick()!=ClickType.RIGHT && !e.isShiftClick())return;
        int raw=e.getRawSlot();
        if(raw<0)return;
        if(raw>=54){if(e.getClickedInventory()==p.getInventory())deposit(p,e.getSlot());}
        else if(!v.newUi){
            if(raw==45||raw==53){Bukkit.getScheduler().runTask(this,()->menu(p,raw==45?0:1));return;}
            if(raw==48&&newBalance(p)){
                boolean quickAll=(e.isRightClick()||e.isShiftClick())&&planFuseAll(state(p)).totalFusions>0;
                Bukkit.getScheduler().runTask(this,()->{if(quickAll)openFusionAllConfirm(p);else openCriadora(p);});
                return;
            }
            if(raw<45){if(raw<v.shownUuids.size()){String uid=v.shownUuids.get(raw);State s=state(p);int real=-1;for(int k=0;k<s.pets.size();k++)if(str(s.pets.get(k),"uuid").equals(uid)){real=k;break;}if(real>=0){if(e.isRightClick()||e.isShiftClick())withdraw(p,real);else select(p,uid);}}}
        }
        else if(raw==53){p.closeInventory();return;}
        else if(raw==45){p.closeInventory();p.performCommand("menu");return;}
        else if(raw==47||(raw==13&&!state(p).active.isEmpty())){State s=state(p);if(!s.active.isEmpty())select(p,s.active);}
        else if(raw==48&&newBalance(p)){
            boolean quickAll=(e.isRightClick()||e.isShiftClick())&&planFuseAll(state(p)).totalFusions>0;
            Bukkit.getScheduler().runTask(this,()->{if(quickAll)openFusionAllConfirm(p);else openCriadora(p);});
            return;
        }
        else if(raw==49){p.closeInventory();Bukkit.dispatchCommand(Bukkit.getConsoleSender(),"dm open gacha_monturas_mas "+p.getName());return;}
        else if(raw==50){Bukkit.getScheduler().runTask(this,()->menu(p,Math.max(0,v.page-1)));return;}
        else if(raw==51){Bukkit.getScheduler().runTask(this,()->menu(p,v.page+1));return;}
        else{
            int idx=-1;for(int k=0;k<PET_SLOTS.length;k++)if(PET_SLOTS[k]==raw){idx=k;break;}
            if(idx>=0 && idx<v.shownUuids.size()){String uid=v.shownUuids.get(idx);State s=state(p);int real=-1;for(int k=0;k<s.pets.size();k++)if(str(s.pets.get(k),"uuid").equals(uid)){real=k;break;}if(real>=0){if(e.isRightClick()||e.isShiftClick())withdraw(p,real);else select(p,uid);}}
        }
        Bukkit.getScheduler().runTask(this,()->menu(p,v.page));
    }

    @EventHandler public void drag(InventoryDragEvent e){
        var h=e.getView().getTopInventory().getHolder();
        if(h instanceof View || h instanceof FusionView || h instanceof ConfirmView || h instanceof ConfirmAllView)e.setCancelled(true);
    }

    static boolean isOldMascotasTitle(String title){
        if(title==null)return false;
        String clean=ChatColor.stripColor(title);
        // \ue800 es un glifo de alineacion compartido por varios menues (Infinita, Parkour, etc.);
        // solo interceptar las paginas viejas del Santuario de Mascotas (\ue810, \ued30, \ued34).
        return clean.contains("\ue800\ue810")
            || clean.contains("\ue800\ued30")
            || clean.contains("\ue800\ued34")
            || clean.startsWith("Mascotas Astrales");
    }

    @EventHandler(priority=EventPriority.LOWEST) public void oldMenu(InventoryOpenEvent e){
        var h=e.getInventory().getHolder();
        if(h instanceof View || h instanceof FusionView || h instanceof ConfirmView || h instanceof ConfirmAllView || !(e.getPlayer() instanceof Player p)||!enabled(p))return;
        if(isOldMascotasTitle(e.getView().getTitle())){
            e.setCancelled(true);Bukkit.getScheduler().runTask(this,()->menu(p,0));
        }
    }

    @EventHandler(priority=EventPriority.LOWEST) public void command(PlayerCommandPreprocessEvent e){
        String command=e.getMessage().substring(1).split(" ")[0].toLowerCase(Locale.ROOT);
        if(enabled(e.getPlayer()) && (command.equals("mascotas")||command.endsWith(":mascotas"))){e.setCancelled(true);menu(e.getPlayer(),0);}
    }

    @EventHandler public void use(PlayerInteractEvent e){
        if(pet(e.getItem())){
            e.setCancelled(true);e.setUseItemInHand(Event.Result.DENY);
            if(e.getAction().isRightClick()&&enabled(e.getPlayer())){
                int slot=e.getHand()==EquipmentSlot.OFF_HAND?40:e.getPlayer().getInventory().getHeldItemSlot();
                deposit(e.getPlayer(),slot);
            }
        }
    }
    @EventHandler public void craft(PrepareItemCraftEvent e){for(ItemStack i:e.getInventory().getMatrix())if(pet(i)){e.getInventory().setResult(null);return;}}
    @EventHandler public void prepare(org.bukkit.event.inventory.PrepareAnvilEvent e){for(ItemStack i:e.getInventory().getContents())if(pet(i)){e.setResult(null);return;}}
    @EventHandler public void grind(org.bukkit.event.inventory.PrepareGrindstoneEvent e){for(ItemStack i:e.getInventory().getContents())if(pet(i)){e.setResult(null);return;}}
    @EventHandler public void smith(org.bukkit.event.inventory.PrepareSmithingEvent e){for(ItemStack i:e.getInventory().getContents())if(pet(i)){e.setResult(null);return;}}
    @EventHandler public void join(PlayerJoinEvent e){Bukkit.getScheduler().runTaskLater(this,()->init(e.getPlayer()),40);}

    private void init(Player p){
        if(!p.isOnline())return;
        if(enabled(p))for(var mob:new ArrayList<>(MythicBukkit.inst().getMobManager().getActiveMobs()))
            if(mob.getType().getInternalName().startsWith("astral_pet_")&&mob.getOwnerUUID().isPresent()&&mob.getOwnerUUID().get().equals(p.getUniqueId()))mob.despawn();
        if(enabled(p)){recover(p);migrate(p);boolean m=newBalance(p);for(int slot=0;slot<p.getInventory().getSize();slot++)if(pet(p.getInventory().getItem(slot)))deposit(p,slot);apply(p);}
        else {p.removeScoreboardTag(TAG);}
    }

    @EventHandler public void quit(PlayerQuitEvent e){
        Player p=e.getPlayer();UUID id=p.getUniqueId();
        if(states.containsKey(id)){clear(p);save(p);states.remove(id);}
        combat.remove(id);hitCount.remove(id);rangedCount.remove(id);magicCount.remove(id);
        sombraUntil.remove(id);frenzyStacks.remove(id);frenzyUntil.remove(id);moveSeconds.remove(id);lastLoc.remove(id);
    }
    @EventHandler public void world(PlayerChangedWorldEvent e){if(enabled(e.getPlayer()))apply(e.getPlayer());}
    @EventHandler public void respawn(PlayerRespawnEvent e){if(enabled(e.getPlayer()))Bukkit.getScheduler().runTaskLater(this,()->apply(e.getPlayer()),2);}
    @EventHandler public void death(PlayerDeathEvent e){if(enabled(e.getEntity()))clear(e.getEntity());}

    public static String category(String skill){return switch(skill.toLowerCase(Locale.ROOT).replace("auraskills:","")){
        case "fighting","archery","defense"->"combate";case "mining","excavation"->"mineria";
        case "sorcery","alchemy","enchanting"->"magia";case "farming","foraging"->"agricultura";case "fishing"->"pesca";default->"otro";};}

    public double skillWeight(String skill){
        String k=skill==null?"default":skill.toLowerCase(Locale.ROOT).replace("auraskills:","");
        return Math.max(0.05,getConfig().getDouble("xp-peso-skill."+k,getConfig().getDouble("xp-peso-skill.default",0.6)));
    }

    public double xpFactor(ItemStack i,String skill){String type=def(str(i,"tipo"),true).getString("tipo");return type.equals("todo")||type.equals(category(skill))?1:.33;}

    public void addXp(Player p,double amount,String skill){addXp(p,amount,skill,true);}

    public void addXp(Player p,double amount,String skill,boolean applyCap){
        ItemStack i=active(p);if(i==null||!Double.isFinite(amount)||amount<=0||level(i)>=100)return;
        boolean modern=newBalance(p);
        String norm=skill==null?"other":skill.toLowerCase(Locale.ROOT).replace("auraskills:","");
        boolean mining=Set.of("mining","excavation").contains(norm);
        double xpMult=getConfig().getDouble(modern?"xp-multiplicador":"xp-multiplicador-viejo",62.5);
        double weight=skillWeight(norm);
        double factor=xpFactor(i,norm);
        double gain=amount*xpMult*weight*factor;
        if(applyCap){
            double capBase=getConfig().getDouble(modern?"xp-tope-por-minuto":"xp-tope-por-minuto-viejo",3750.0);
            if(capBase>0){
                double margin=mining?1.0:getConfig().getDouble("xp-margen-tope",1.05);
                double effectiveCap=Math.max(1e-6,capBase*margin*weight*factor);
                State s=state(p);long now=System.currentTimeMillis();
                if(now-s.xpWindowStart>=60_000L){s.xpWindowStart=now;s.xpWindowUsedFrac=0.0;}
                double remFrac=Math.max(0.0,1.0-s.xpWindowUsedFrac);
                double allowed=remFrac*effectiveCap;
                if(gain>allowed+1e-9){
                    gain=allowed;
                    s.xpWindowUsedFrac=1.0;
                    if(s.xpCapNotifiedWindow!=s.xpWindowStart){
                        s.xpCapNotifiedWindow=s.xpWindowStart;
                        String petName=def(str(i,"tipo"),modern).getString("nombre","Tu mascota");
                        p.sendActionBar(Component.text("⏳ "+petName+" alcanzo el tope de XP de este minuto",NamedTextColor.GRAY));
                    }
                }else{
                    s.xpWindowUsedFrac=Math.min(1.0,s.xpWindowUsedFrac+gain/effectiveCap);
                }
            }
        }
        if(gain<=0)return;
        double xp=experience(i)+gain;int old=level(i),lv=old;
        var curva=getConfig().getIntegerList("curva");
        double rFactor=rarezaXp(str(i,"rareza"),modern);
        while(lv<100 && xp>=curva.get(lv-1)*rFactor){xp-=curva.get(lv-1)*rFactor;lv++;}
        var m=i.getItemMeta();m.getPersistentDataContainer().set(key("nivel"),PersistentDataType.INTEGER,lv);
        m.getPersistentDataContainer().set(key("xp"),PersistentDataType.DOUBLE,lv==100?0:xp);
        i.setItemMeta(m);state(p).dirty=true;
        if(lv!=old){
            refresh(i,modern);save(p);apply(p);
            p.sendMessage(color("&aTu "+def(str(i,"tipo"),modern).getString("nombre")+" subio a nivel "+lv));
            p.playSound(p.getLocation(),Sound.ENTITY_PLAYER_LEVELUP,.7f,1.2f);
        }
    }

    @EventHandler(priority=EventPriority.HIGHEST,ignoreCancelled=true) public void xpBonus(XpGainEvent e){
        Player p=e.getPlayer();ItemStack i=active(p);if(i==null)return;
        boolean modern=newBalance(p);
        String sk=e.getSkill().getId().getKey().toLowerCase(Locale.ROOT);
        double bonus=0;
        if(p.getWorld().getTime()<12300 || special(i,"zenit",modern)>0)bonus+=ability(i,"diaxp",modern);
        bonus+=ability(i,"alforja",modern);
        if(Set.of("farming","foraging").contains(sk))bonus+=ability(i,"brisa",modern);
        if(sk.equals("fishing"))bonus+=ability(i,"anzuelo",modern);
        if(Set.of("mining","excavation").contains(sk))bonus+=ability(i,"vetas",modern);
        if(bonus>0)e.setAmount(e.getAmount()*(1+bonus/100.0));
    }

    @EventHandler(priority=EventPriority.MONITOR,ignoreCancelled=true) public void xp(XpGainEvent e){
        ItemStack a=active(e.getPlayer());if(a==null)return;String uuid=str(a,"uuid");
        Bukkit.getScheduler().runTask(this,()->{
            ItemStack now=active(e.getPlayer());
            if(!e.isCancelled()&&e.getPlayer().isOnline()&&now!=null&&str(now,"uuid").equals(uuid))
                addXp(e.getPlayer(),e.getAmount(),e.getSkill().getId().getKey(),true);
        });
    }

    private boolean ready(Player p,String name,double seconds){
        State s=state(p);long now=System.currentTimeMillis();if(s.cooldowns.getOrDefault(name,0L)>now)return false;
        s.cooldowns.put(name,now+(long)(seconds*1000));save(p);return true;
    }

    private boolean immune(LivingEntity e){return e.getScoreboardTags().contains("astral.sinestados")||boss(e);}
    private boolean boss(LivingEntity e){
        if(e instanceof Boss)return true;
        if(e.getScoreboardTags().stream().anyMatch(t->Set.of("ad.boss.scaled","cav.jefe","nave.jefe","fosa.jefe").contains(t)))return true;
        var mob=MythicBukkit.inst().getMobManager().getActiveMob(e.getUniqueId());return mob.isPresent()&&mob.get().getType().getBossBar().isPresent();
    }
    private boolean target(LivingEntity e){return !(e instanceof Player || e instanceof ArmorStand || e instanceof Villager || e instanceof WanderingTrader) && !e.isInvulnerable() && !e.getScoreboardTags().contains("astral.pet") && !e.getScoreboardTags().contains("astral.no_combat_xp") && (!(e instanceof Tameable t)||t.getOwner()==null);}
    private Player attacker(EntityDamageByEntityEvent e){Entity a=e.getDamageSource().getCausingEntity();return a instanceof Player p?p:null;}
    private boolean magic(EntityDamageEvent e){return e.getDamageSource().getDamageType().getKey().getKey().contains("magic");}

    private void area(Player p,LivingEntity origin,double damage){
        if(damage<=0)return;
        extraDamage.add(p.getUniqueId());try{int count=0;for(Entity e:origin.getNearbyEntities(3,2,3))if(e instanceof LivingEntity l && target(l) && ++count<=8)l.damage(Math.min(damage,origin.getMaxHealth()*.2),p);}
        finally{extraDamage.remove(p.getUniqueId());}
        origin.getWorld().spawnParticle(Particle.EXPLOSION,origin.getLocation(),1);
    }

    @EventHandler(priority=EventPriority.HIGHEST,ignoreCancelled=true) public void outgoing(EntityDamageByEntityEvent e){
        Player p=attacker(e);if(p==null||extraDamage.contains(p.getUniqueId())||!(e.getEntity() instanceof LivingEntity victim)||!target(victim))return;
        ItemStack i=active(p);if(i==null)return;
        boolean modern=newBalance(p);
        combat.put(p.getUniqueId(),System.currentTimeMillis());
        boolean magic=magic(e),ranged=e.getDamager() instanceof Projectile || e.getDamageSource().getDirectEntity() instanceof Projectile;
        double bonus=stat(i,"dano",modern)+(magic?stat(i,"magia",modern):ranged?stat(i,"flechas",modern):0);
        double distSq=p.getLocation().distanceSquared(victim.getLocation());
        if(ranged&&distSq>100)bonus+=ability(i,"lejano",modern);
        if(ranged&&distSq>225)bonus+=ability(i,"punteria",modern);
        if(boss(victim))bonus+=ability(i,"jefes",modern);
        if(victim.getHealth()>=victim.getAttribute(Attribute.MAX_HEALTH).getValue()-.01)bonus+=ability(i,"emboscada",modern);
        if(p.isInWater()||p.getWorld().getName().startsWith("oceano")||p.getWorld().getName().startsWith("fosa"))bonus+=ability(i,"agua",modern);
        if(!magic&&!ranged&&p.isSprinting())bonus+=ability(i,"estampida",modern);
        if(!magic&&!ranged&&p.getFallDistance()>0&&!p.isOnGround()&&victim.getLocation().getDirection().dot(p.getLocation().toVector().subtract(victim.getLocation().toVector()).normalize())<-.3)bonus+=ability(i,"sigilo",modern);
        if(victim.getAttribute(Attribute.MAX_HEALTH).getValue()>p.getAttribute(Attribute.MAX_HEALTH).getValue())bonus+=ability(i,"avaro",modern);
        if(ability(i,"esquirlas",modern)>0){
            long nearby=victim.getNearbyEntities(5,3,5).stream().filter(en->en instanceof LivingEntity l && target(l)).count();
            if(nearby>=1)bonus+=ability(i,"esquirlas",modern);
        }
        if(sombraUntil.getOrDefault(p.getUniqueId(),0L)>System.currentTimeMillis()){
            bonus+=ability(i,"sombra",modern);sombraUntil.remove(p.getUniqueId());
        }
        if(victim.getFireTicks()>0 && ability(i,"pluma_ignea",modern)>0)bonus+=10.0*(ability(i,"pluma_ignea",modern)/35.0);
        if(magic){
            double specialP=ability(i,"estelar",modern);if(specialP>0&&ready(p,"estelar",60))bonus+=specialP;
            var u=AuraSkillsApi.get().getUser(p.getUniqueId());
            if(u!=null && u.isLoaded()){
                var skill=AuraSkillsApi.get().getGlobalRegistry().getSkill(dev.aurelium.auraskills.api.registry.NamespacedId.of("auraskills","sorcery"));
                if(skill!=null)bonus+=Math.min(ability(i,"constelacion",modern),u.getSkillLevel(skill)/10d*level(i)/100d);
                if(ability(i,"vapor",modern)>0 && u.getMaxMana()>0 && u.getMana()>=u.getMaxMana()*0.7)bonus+=ability(i,"vapor",modern);
            }
            if(ability(i,"micorriza",modern)>0 && (victim.getFireTicks()>0 || !victim.getActivePotionEffects().isEmpty()))bonus+=ability(i,"micorriza",modern);
            double eclipse=special(i,"eclipse_arcano",modern);
            if(eclipse>0){
                int c=magicCount.merge(p.getUniqueId(),1,Integer::sum);
                if(c%3==0){
                    bonus+=eclipse;
                    State st=state(p);long cd=st.cooldowns.getOrDefault("estelar",0L);
                    if(cd>System.currentTimeMillis())st.cooldowns.put("estelar",cd-5000L);
                    victim.getWorld().spawnParticle(Particle.END_ROD,victim.getLocation().add(0,1,0),10,.4,.4,.4,.05);
                }
            }
        }
        if(ranged){
            double raf=special(i,"rafaga",modern);
            if(raf>0){
                int c=rangedCount.merge(p.getUniqueId(),1,Integer::sum);
                if(c%4==0){
                    bonus+=raf;
                    p.addPotionEffect(new org.bukkit.potion.PotionEffect(org.bukkit.potion.PotionEffectType.SPEED,80,0,true,false));
                }
            }
        }
        if(frenzyUntil.getOrDefault(p.getUniqueId(),0L)>System.currentTimeMillis() && special(i,"frenesi_jungla",modern)>0){
            bonus+=frenzyStacks.getOrDefault(p.getUniqueId(),0)*(special(i,"frenesi_jungla",modern)/5.0);
        }
        double exec=special(i,"ejecucion",modern);
        if(exec>0 && victim.getHealth()<victim.getAttribute(Attribute.MAX_HEALTH).getValue()*0.35){
            bonus+=boss(victim)?exec*0.5:exec;
        }
        double vent=special(i,"ventisca",modern);
        if(vent>0 && (victim.hasPotionEffect(org.bukkit.potion.PotionEffectType.SLOWNESS)||(boss(victim)&&ready(p,"ventisca",8)))){
            bonus+=vent;
            victim.getWorld().spawnParticle(Particle.SNOWFLAKE,victim.getLocation().add(0,1,0),14,.5,.5,.5,.05);
        }
        if(state(p).cooldowns.getOrDefault("cenizas",0L)>System.currentTimeMillis())bonus+=ability(i,"cenizas",modern);
        e.setDamage(e.getDamage()*(1+bonus/100));
    }

    @EventHandler(priority=EventPriority.MONITOR,ignoreCancelled=true) public void hitEffects(EntityDamageByEntityEvent e){
        Player p=attacker(e);if(p==null||extraDamage.contains(p.getUniqueId())||!(e.getEntity() instanceof LivingEntity victim)||!target(victim))return;
        ItemStack i=active(p);if(i==null)return;
        boolean modern=newBalance(p);
        if(!immune(victim)){
            double flame=ability(i,"llama",modern);if(flame>0)victim.setFireTicks(Math.max(victim.getFireTicks(),(int)(flame*20)));
            double slow=ability(i,"frio",modern);
            if(slow>0){
                if(!modern || chance(25))
                    victim.addPotionEffect(new org.bukkit.potion.PotionEffect(org.bukkit.potion.PotionEffectType.SLOWNESS,Math.max(1,(int)(slow*20)),modern?1:0));
            }
            double poison=magic(e)?ability(i,"esporas",modern):0;
            if(poison>0)victim.addPotionEffect(new org.bukkit.potion.PotionEffect(org.bukkit.potion.PotionEffectType.POISON,Math.max(1,(int)(poison*20)),0));
        }
        double damage=e.getFinalDamage();
        if(chance(ability(i,"polvora",modern)))Bukkit.getScheduler().runTask(this,()->{if(p.isOnline()&&victim.isValid())area(p,victim,damage*.3);});
        double salva=special(i,"salva",modern);
        if(salva>0 && hitCount.merge(p.getUniqueId(),1,Integer::sum)%5==0 && ready(p,"salva",6)){
            Bukkit.getScheduler().runTask(this,()->{if(p.isOnline()&&victim.isValid())area(p,victim,damage*(salva/100.0));});
        }
        double plaga=magic(e)?special(i,"plaga_arcana",modern):0;
        if(plaga>0 && chance(20) && ready(p,"plaga_arcana",6)){
            Bukkit.getScheduler().runTask(this,()->{
                if(p.isOnline()&&victim.isValid()){
                    area(p,victim,damage*(plaga/100.0));
                    var u=AuraSkillsApi.get().getUser(p.getUniqueId());
                    if(u!=null && u.isLoaded())u.setMana(Math.min(u.getMaxMana(),u.getMana()+u.getMaxMana()*0.15));
                }
            });
        }
    }

    public void incoming(EntityDamageEvent e){
        if(!(e.getEntity() instanceof Player p))return;ItemStack i=active(p);if(i==null)return;
        boolean modern=newBalance(p);
        combat.put(p.getUniqueId(),System.currentTimeMillis());
        double max=p.getAttribute(Attribute.MAX_HEALTH).getValue();
        // Escudo Caravana Astral (Llamita Legendaria)
        if(caravanaShield.remove(p.getUniqueId())){
            double absorb=max*(special(i,"caravana",modern)/100.0);
            if(absorb>0){
                e.setDamage(Math.max(0,e.getDamage()-absorb));
                p.playSound(p.getLocation(),Sound.ITEM_SHIELD_BLOCK,.7f,1.2f);
            }
        }
        double reduction=0;
        if(e.getCause()==EntityDamageEvent.DamageCause.FALL)reduction=Math.max(ability(i,"caida",modern),ability(i,"nube",modern));
        if(Set.of(EntityDamageEvent.DamageCause.FIRE,EntityDamageEvent.DamageCause.FIRE_TICK,EntityDamageEvent.DamageCause.LAVA,EntityDamageEvent.DamageCause.HOT_FLOOR).contains(e.getCause()))
            reduction=Math.max(ability(i,"fuego",modern),ability(i,"pluma_ignea",modern));
        if(Set.of(EntityDamageEvent.DamageCause.ENTITY_EXPLOSION,EntityDamageEvent.DamageCause.BLOCK_EXPLOSION,EntityDamageEvent.DamageCause.PROJECTILE).contains(e.getCause()))
            reduction+=ability(i,"blindaje",modern);
        String wn=p.getWorld().getName();
        if(wn.contains("mina")||wn.contains("nether")||wn.contains("forja"))reduction+=ability(i,"dunas",modern);
        if(p.isInWater()||wn.startsWith("oceano")||wn.startsWith("fosa"))if(special(i,"marea_oscura",modern)>0)reduction+=15.0;
        if(p.getHealth()<max*0.5 && special(i,"brote_eterno",modern)>0)reduction+=special(i,"brote_eterno",modern);
        if(e instanceof EntityDamageByEntityEvent hit && hit.getDamageSource().getCausingEntity() instanceof LivingEntity mob && !(mob instanceof Player)){
            reduction+=ability(i,"musgo",modern);
            if(mob.hasPotionEffect(org.bukkit.potion.PotionEffectType.SLOWNESS)||wn.contains("hielo")||wn.contains("cumbre"))reduction+=ability(i,"glaciar",modern);
            if(chance(ability(i,"astucia",modern))){
                e.setCancelled(true);
                if(ability(i,"sombra",modern)>0)sombraUntil.put(p.getUniqueId(),System.currentTimeMillis()+4000L);
                return;
            }
            double storm=special(i,"tormenta_arena",modern);
            if(storm>0 && chance(20) && ready(p,"tormenta_arena",12)){
                double refl=e.getDamage()*(storm/100.0);
                Bukkit.getScheduler().runTask(this,()->{
                    if(!p.isOnline())return;
                    extraDamage.add(p.getUniqueId());
                    try{if(mob.isValid()&&target(mob))mob.damage(Math.min(refl,mob.getMaxHealth()*.15),p);}
                    finally{extraDamage.remove(p.getUniqueId());}
                    for(Entity ne:p.getNearbyEntities(5,3,5))if(ne instanceof LivingEntity l&&target(l)&&!immune(l))
                        l.addPotionEffect(new org.bukkit.potion.PotionEffect(org.bukkit.potion.PotionEffectType.BLINDNESS,60,0));
                });
            }
        }
        e.setDamage(e.getDamage()*(1-Math.min(100,reduction)/100));
        double afterHp=p.getHealth()-e.getFinalDamage();
        if(modern && afterHp<max*0.4 && ability(i,"cenizas",true)>0 && ready(p,"cenizas_proc",30)){
            state(p).cooldowns.put("cenizas",System.currentTimeMillis()+10000);
        }
        double chain=special(i,"cadena_explosiva",modern);
        if(chain>0 && afterHp<max*0.25 && afterHp>0 && ready(p,"cadena_explosiva",60)){
            Bukkit.getScheduler().runTask(this,()->{
                if(!p.isOnline()||p.isDead())return;
                heal(p,max*(chain/100.0));
                area(p,p,p.getAttribute(Attribute.ATTACK_DAMAGE).getValue()*3);
            });
        }
        if(afterHp<max*.3){
            double renacerMin=modern?special(i,"renacer",true):(ability(i,"renacer",false)>0?10-6*(level(i)-1)/99d:0);
            if(renacerMin>0 && ready(p,"renacer",renacerMin*60.0)){
                e.setCancelled(true);heal(p,max*.35);p.setFireTicks(0);p.setNoDamageTicks(60);
                state(p).cooldowns.put("cenizas",System.currentTimeMillis()+10000);save(p);
                p.playSound(p.getLocation(),Sound.ITEM_TOTEM_USE,.8f,1);p.sendMessage(color("&6El Fenix te salvo!"));
            }else if(ability(i,"lagrima",modern)>0 && e.getFinalDamage()<p.getHealth() && ready(p,"lagrima",modern?90:120)){
                double h=max*ability(i,"lagrima",modern)/100;Bukkit.getScheduler().runTask(this,()->heal(p,h));
            }
        }
    }

    private boolean chance(double percent){return percent>0&&ThreadLocalRandom.current().nextDouble(100)<Math.min(100,percent);}
    private void heal(Player p,double amount){if(p.isOnline()&&!p.isDead())p.setHealth(Math.min(p.getAttribute(Attribute.MAX_HEALTH).getValue(),p.getHealth()+amount));}

    @EventHandler(priority=EventPriority.HIGHEST,ignoreCancelled=true) public void shootBow(EntityShootBowEvent e){
        if(!(e.getEntity() instanceof Player p))return;ItemStack i=active(p);if(i==null)return;
        if(chance(ability(i,"carcaj",newBalance(p))) && e.getConsumable()!=null && e.getConsumable().getType()==Material.ARROW){
            e.setConsumeItem(false);
        }
    }

    @EventHandler(priority=EventPriority.HIGHEST,ignoreCancelled=true) public void healBoost(EntityRegainHealthEvent e){
        if(!(e.getEntity() instanceof Player p))return;ItemStack i=active(p);if(i==null)return;
        double savia=ability(i,"savia",newBalance(p));
        if(savia>0)e.setAmount(e.getAmount()*(1+savia/100.0));
    }

    @EventHandler(priority=EventPriority.MONITOR,ignoreCancelled=true) public void fish(PlayerFishEvent e){
        if(e.getState()!=PlayerFishEvent.State.CAUGHT_FISH || !(e.getCaught() instanceof Item caught))return;
        Player p=e.getPlayer();ItemStack i=active(p);if(i==null)return;
        double marea=special(i,"marea_oscura",newBalance(p));
        if(chance(marea)){
            p.getWorld().dropItemNaturally(p.getLocation(),caught.getItemStack().clone());
        }
    }

    @EventHandler(priority=EventPriority.MONITOR,ignoreCancelled=true) public void kill(EntityDeathEvent e){
        Player p=e.getEntity().getKiller();if(p==null||!target(e.getEntity()))return;ItemStack i=active(p);if(i==null)return;
        boolean modern=newBalance(p);
        double boom=ability(i,"detonacion",modern);
        if(boom>0&&!extraDamage.contains(p.getUniqueId()))area(p,e.getEntity(),Math.min(e.getEntity().getAttribute(Attribute.MAX_HEALTH).getValue()*boom/100,p.getAttribute(Attribute.ATTACK_DAMAGE).getValue()*3));
        double dep=ability(i,"depredador",modern);
        if(dep>0 && ready(p,"depredador",3))heal(p,p.getAttribute(Attribute.MAX_HEALTH).getValue()*(dep/100.0));
        if(special(i,"zenit",modern)>0)p.addPotionEffect(new org.bukkit.potion.PotionEffect(org.bukkit.potion.PotionEffectType.SPEED,60,1,true,false));
        if(special(i,"frenesi_jungla",modern)>0){
            int st=Math.min(5,frenzyStacks.getOrDefault(p.getUniqueId(),0)+1);
            frenzyStacks.put(p.getUniqueId(),st);frenzyUntil.put(p.getUniqueId(),System.currentTimeMillis()+8000L);
            refreshDynamicSpeed(p,i,modern);
        }
        if(special(i,"ejecucion",modern)>0){
            if(e.getEntity().getLocation().getDirection().dot(p.getLocation().toVector().subtract(e.getEntity().getLocation().toVector()).normalize())<-.3)
                p.addPotionEffect(new org.bukkit.potion.PotionEffect(org.bukkit.potion.PotionEffectType.INVISIBILITY,60,0,true,false));
        }
        double vaultLuck=special(i,"tesoro_saqueo",modern);
        if(vaultLuck>0){
            boolean isB=boss(e.getEntity());
            if(isB || chance(vaultLuck)){
                double reward=isB?5000.0:1000.0;
                depositVault(p,reward);
                e.getEntity().getWorld().spawnParticle(Particle.HAPPY_VILLAGER,e.getEntity().getLocation().add(0,1,0),10,.4,.4,.4);
                p.playSound(p.getLocation(),Sound.ENTITY_EXPERIENCE_ORB_PICKUP,.7f,1.4f);
            }
        }
    }

    @EventHandler(priority=EventPriority.MONITOR,ignoreCancelled=true) public void place(BlockPlaceEvent e){
        if(e.getBlock().getType().name().endsWith("_ORE"))e.getBlock().getChunk().getPersistentDataContainer().set(key("placed_"+e.getBlock().getX()+"_"+e.getBlock().getY()+"_"+e.getBlock().getZ()),PersistentDataType.BYTE,(byte)1);
    }

    private static Material smelted(Material m){
        return switch(m){case RAW_IRON->Material.IRON_INGOT;case RAW_GOLD->Material.GOLD_INGOT;case RAW_COPPER->Material.COPPER_INGOT;default->null;};
    }

    @EventHandler(priority=EventPriority.MONITOR,ignoreCancelled=true) public void drops(BlockDropItemEvent e){
        Player p=e.getPlayer();ItemStack i=active(p);var data=e.getBlock().getChunk().getPersistentDataContainer();
        var placedKey=key("placed_"+e.getBlock().getX()+"_"+e.getBlock().getY()+"_"+e.getBlock().getZ());
        boolean natural=!data.has(placedKey);data.remove(placedKey);if(i==null||p.getGameMode()!=GameMode.SURVIVAL)return;
        boolean modern=newBalance(p);
        String type=e.getBlockState().getType().name();boolean ore=type.endsWith("_ORE")&&natural;
        boolean crop=e.getBlockState().getBlockData() instanceof Ageable a&&a.getAge()==a.getMaximumAge()&&Set.of("WHEAT","CARROTS","POTATOES","BEETROOTS","NETHER_WART","COCOA").contains(type);
        boolean log=type.endsWith("_LOG")||type.endsWith("_WOOD");
        if(ore && chance(ability(i,"horno",modern))){
            for(Item item:e.getItems()){
                Material sm=smelted(item.getItemStack().getType());
                if(sm!=null)item.setItemStack(new ItemStack(sm,item.getItemStack().getAmount()));
            }
        }
        double chance=ore?ability(i,"mineral",modern)+(p.getWorld().getName().startsWith("mina")?ability(i,"escarcha",modern):0):crop?ability(i,"cosecha",modern):0;
        if(chance(chance))for(Item item:new ArrayList<>(e.getItems()))e.getBlock().getWorld().dropItemNaturally(item.getLocation(),item.getItemStack().clone());
        if(crop && chance(ability(i,"fertil",modern))){
            Material cropMat=e.getBlockState().getType();
            var block=e.getBlock();
            Bukkit.getScheduler().runTask(this,()->{
                if(block.getType()==Material.AIR){
                    block.setType(cropMat);
                    if(block.getBlockData() instanceof Ageable ag){ag.setAge(0);block.setBlockData(ag);}
                }
            });
        }
        if((crop||log) && chance(special(i,"abundancia",modern))){
            for(Item item:new ArrayList<>(e.getItems())){
                e.getBlock().getWorld().dropItemNaturally(item.getLocation(),item.getItemStack().clone());
                e.getBlock().getWorld().dropItemNaturally(item.getLocation(),item.getItemStack().clone());
            }
            p.setFoodLevel(20);p.setSaturation(10f);heal(p,p.getAttribute(Attribute.MAX_HEALTH).getValue()*0.05);
        }
        if(!modern && ore && chance(ability(i,"cura_mina",false)))heal(p,p.getAttribute(Attribute.MAX_HEALTH).getValue()*.05);
    }

    @EventHandler(priority=EventPriority.HIGHEST,ignoreCancelled=true) public void air(EntityAirChangeEvent e){
        if(e.getEntity() instanceof Player p){ItemStack i=active(p);if(i!=null&&e.getAmount()<p.getRemainingAir()&&chance(ability(i,"branquias",newBalance(p))))e.setCancelled(true);}
    }

    /** Para el cobro de armas Astral en Skript; aplica ANTES de validar el saldo. */
    public double manaCost(Player p,double amount){
        ItemStack i=active(p);if(i==null)return amount;
        boolean modern=newBalance(p);
        if(special(i,"aura_nube",modern)>0 && ready(p,"aura_nube",25)){
            p.getWorld().spawnParticle(Particle.CLOUD,p.getLocation().add(0,1,0),12,.4,.4,.4,.05);
            return 0;
        }
        return Math.max(0,amount*(1-Math.min(80,ability(i,"escoba",modern))/100));
    }
    @EventHandler(priority=EventPriority.HIGHEST,ignoreCancelled=true) public void mana(dev.aurelium.auraskills.api.event.mana.ManaAbilityActivateEvent e){e.setManaUsed(manaCost(e.getPlayer(),e.getManaUsed()));}

    private void tick(){
        pulse++;
        long now=System.currentTimeMillis();
        for(Player p:Bukkit.getOnlinePlayers()){
            if(!enabled(p))continue;ItemStack i=active(p);if(i==null)continue;
            boolean modern=newBalance(p);
            boolean day=p.getWorld().getTime()<12300;
            if(pulse%5==0&&day)heal(p,p.getAttribute(Attribute.MAX_HEALTH).getValue()*ability(i,"fotosintesis",modern)/100);
            if(pulse%2==0 && special(i,"brote_eterno",modern)>0 && p.getHealth()<p.getAttribute(Attribute.MAX_HEALTH).getValue()*0.5){
                heal(p,p.getAttribute(Attribute.MAX_HEALTH).getValue()*0.03);
            }
            if(special(i,"caravana",modern)>0 && !caravanaShield.contains(p.getUniqueId())){
                Location prev=lastLoc.put(p.getUniqueId(),p.getLocation());
                if(prev!=null && prev.getWorld()==p.getWorld() && prev.distanceSquared(p.getLocation())>1.0){
                    int sec=moveSeconds.merge(p.getUniqueId(),1,Integer::sum);
                    if(sec>=20 && ready(p,"caravana",45)){
                        caravanaShield.add(p.getUniqueId());moveSeconds.put(p.getUniqueId(),0);
                        refreshDynamicSpeed(p,i,modern);
                    }
                }
            }
            if(pulse%2==0)refreshDynamicSpeed(p,i,modern);
            if(frenzyUntil.getOrDefault(p.getUniqueId(),0L)<=now && frenzyStacks.containsKey(p.getUniqueId())){
                frenzyStacks.remove(p.getUniqueId());refreshDynamicSpeed(p,i,modern);
            }
            if(pulse%30==0&&state(p).dirty)save(p);
        }
    }

    /** Hook opcional por reflexion a EssentialsX (Honguito Legendario: +10% de TODA la plata ganada) y EconomyShopGUI (Esporas de oro). */
    @SuppressWarnings("unchecked")
    private void registerEconomyHooks(){
        try{
            Class<? extends Event> essEvt=(Class<? extends Event>)Class.forName("net.ess3.api.events.UserBalanceUpdateEvent");
            Bukkit.getPluginManager().registerEvent(essEvt,new Listener(){},EventPriority.HIGH,(l,ev)->{
                try{
                    Player p=(Player)essEvt.getMethod("getPlayer").invoke(ev);
                    if(p==null || !p.isOnline() || !enabled(p) || !newBalance(p) || balanceGuard.contains(p.getUniqueId()))return;
                    ItemStack pet=active(p);if(pet==null)return;
                    double pct=special(pet,"fortuna_total",true);
                    if(pct<=0)return;
                    Object cause=essEvt.getMethod("getCause").invoke(ev);
                    if(cause!=null && "COMMAND_PAY".equals(cause.toString()))return;
                    BigDecimal oldB=(BigDecimal)essEvt.getMethod("getOldBalance").invoke(ev);
                    BigDecimal newB=(BigDecimal)essEvt.getMethod("getNewBalance").invoke(ev);
                    if(oldB==null || newB==null)return;
                    BigDecimal delta=newB.subtract(oldB);
                    if(delta.compareTo(BigDecimal.ZERO)<=0)return;
                    for(StackTraceElement st:Thread.currentThread().getStackTrace()){
                        String cn=st.getClassName().toLowerCase(Locale.ROOT);
                        if(cn.contains("crazyauctions")||cn.contains("axtrade")||cn.contains("astralclanes")||cn.contains("astralbazar"))return;
                    }
                    BigDecimal extra=delta.multiply(BigDecimal.valueOf(pct)).divide(BigDecimal.valueOf(100),2,RoundingMode.HALF_UP);
                    if(extra.compareTo(BigDecimal.ZERO)>0){
                        essEvt.getMethod("setNewBalance",BigDecimal.class).invoke(ev,newB.add(extra));
                    }
                }catch(Exception ignored){}
            },this,true);
        }catch(ClassNotFoundException ignored){}

        try{
            Class<? extends Event> shopEvt=(Class<? extends Event>)Class.forName("me.gypopo.economyshopgui.api.events.PostTransactionEvent");
            Bukkit.getPluginManager().registerEvent(shopEvt,new Listener(){},EventPriority.MONITOR,(l,ev)->{
                try{
                    Player p=(Player)shopEvt.getMethod("getPlayer").invoke(ev);
                    if(p==null || !p.isOnline() || !enabled(p) || !newBalance(p))return;
                    ItemStack pet=active(p);if(pet==null)return;
                    double pct=ability(pet,"esporas_oro",true);
                    if(pct<=0)return;
                    Object txType=shopEvt.getMethod("getTransactionType").invoke(ev);
                    if(txType==null || !txType.toString().toUpperCase(Locale.ROOT).contains("SELL"))return;
                    double price=((Number)shopEvt.getMethod("getPrice").invoke(ev)).doubleValue();
                    if(price<=0)return;
                    boolean hasMineral=false;
                    Object item=shopEvt.getMethod("getItemStack").invoke(ev);
                    if(item instanceof ItemStack is && MINE_MINERALS.contains(is.getType().name()))hasMineral=true;
                    if(!hasMineral){
                        try{
                            Object map=shopEvt.getMethod("getItems").invoke(ev);
                            if(map instanceof Map<?,?> m){
                                for(Object k:m.keySet()){
                                    String s=k.toString().toUpperCase(Locale.ROOT);
                                    for(String min:MINE_MINERALS)if(s.contains(min)){hasMineral=true;break;}
                                    if(hasMineral)break;
                                }
                            }
                        }catch(NoSuchMethodException ignored2){}
                    }
                    if(!hasMineral)return;
                    double multLeg=1.0+special(pet,"fortuna_total",true)/100.0;
                    double bonus=price*(pct/100.0)*multLeg;
                    if(bonus>=0.01)depositVault(p,bonus);
                }catch(Exception ignored){}
            },this,true);
        }catch(ClassNotFoundException ignored){}
    }

    @Override public void onEnable(){
        saveDefaultConfig();
        publico=getConfig().getBoolean("publico",false);
        uiNuevaPublica=getConfig().getBoolean("ui_nueva_publica",false);
        balanceNuevoPublico=getConfig().getBoolean("balance-nuevo-publico",false);
        Bukkit.getPluginManager().registerEvents(this,this);
        Bukkit.getScheduler().runTaskTimer(this,this::tick,20,20);
        registerEconomyHooks();
        // gameplay.py repone dano Mythic en MONITOR. Registrar despues de su carga
        // para que el rescate y las reducciones lean ese resultado, no el valor provisional.
        Bukkit.getScheduler().runTaskLater(this,()->Bukkit.getPluginManager().registerEvents(new Listener(){
            @EventHandler(priority=EventPriority.MONITOR,ignoreCancelled=true)
            public void finalDamage(EntityDamageEvent e){incoming(e);}
        },this),40);
        Bukkit.getOnlinePlayers().forEach(this::init);
    }

    @Override public void onDisable(){for(Player p:Bukkit.getOnlinePlayers())if(states.containsKey(p.getUniqueId())){clear(p);save(p);}}

    @Override public boolean onCommand(CommandSender s,Command c,String label,String[] a){
        try{
            if(c.getName().equals("mascotas")){
                if(s instanceof Player p){if(enabled(p))menu(p,0);else Bukkit.dispatchCommand(Bukkit.getConsoleSender(),"dm open mascotas "+p.getName());}return true;
            }
            if(!s.hasPermission("astral.mascotas.admin"))return true;
            if(c.getName().equals("mascotasnuevas")){
                if(a.length==1 && a[0].equals("recargar")){
                    reloadConfig();
                    publico=getConfig().getBoolean("publico",false);
                    uiNuevaPublica=getConfig().getBoolean("ui_nueva_publica",false);
                    balanceNuevoPublico=getConfig().getBoolean("balance-nuevo-publico",false);
                    for(Player p:Bukkit.getOnlinePlayers())if(enabled(p))apply(p);
                    s.sendMessage("Configuracion de AstralMascotas recargada.");return true;
                }
                if(a.length==2&&a[0].equals("ui")&&Set.of("publico","privado","si","no").contains(a[1])){
                    uiNuevaPublica=Set.of("publico","si").contains(a[1]);getConfig().set("ui_nueva_publica",uiNuevaPublica);saveConfig();
                    s.sendMessage("Mascotas UI nueva: "+(uiNuevaPublica?"PUBLICO":"PRIVADO (ByTrainx)"));return true;
                }
                if(a.length==2&&a[0].equals("balance")&&Set.of("publico","privado","si","no").contains(a[1])){
                    boolean next=Set.of("publico","si").contains(a[1]);
                    if(next && !balanceNuevoPublico){
                        int backed=backupAllPlayers();
                        s.sendMessage("Respaldo previo creado de "+backed+" archivos de jugadores antes de activar balance/rarezas.");
                    }
                    balanceNuevoPublico=next;getConfig().set("balance-nuevo-publico",balanceNuevoPublico);saveConfig();
                    for(Player p:Bukkit.getOnlinePlayers())if(enabled(p)){if(balanceNuevoPublico)migrateRarityToCommon(p);for(ItemStack i:state(p).pets)refresh(i,newBalance(p));apply(p);}
                    s.sendMessage("Mascotas balance/rarezas nuevo: "+(balanceNuevoPublico?"PUBLICO":"PRIVADO (ByTrainx)"));return true;
                }
                if(a.length==1&&Set.of("publico","privado").contains(a[0])){
                    publico=a[0].equals("publico");getConfig().set("publico",publico);saveConfig();
                    for(Player p:Bukkit.getOnlinePlayers())if(enabled(p))init(p);else if(states.containsKey(p.getUniqueId())){clear(p);p.removeScoreboardTag(TAG);p.closeInventory();}
                }
                s.sendMessage("Mascotas: "+(publico?"PUBLICO":"PRIVADO")+" | UI: "+(uiNuevaPublica?"PUBLICO":"PRIVADO")+" | Balance/Rarezas: "+(balanceNuevoPublico?"PUBLICO":"PRIVADO"));return true;
            }
            if(a.length>=2&&a[0].equals("criadora")){
                Player p=Bukkit.getPlayerExact(a[1]);if(p!=null)openCriadora(p);return true;
            }
            if(a.length>=3&&a[0].equals("dar")){
                Player p=a.length>3?Bukkit.getPlayerExact(a[3]):s instanceof Player pp?pp:null;
                if(p==null||!enabled(p))throw new IllegalArgumentException("Jugador conectado y habilitado requerido");
                String rar=a.length>4?a[4]:def(a[1],newBalance(p)).getString("rareza","common");
                ItemStack i=create(a[1],Integer.parseInt(a[2]),rar);refresh(i,newBalance(p));
                storeAwardedPet(p,i);s.sendMessage("Mascota guardada en /mascotas ("+rar+")");return true;
            }
            if(a.length>=2&&a[0].equals("xp")&&s instanceof Player p){
                double n=Double.parseDouble(a[1]);if(!Double.isFinite(n)||n<=0)throw new IllegalArgumentException("XP positiva requerida");
                boolean bypass=a.length>2&&a[2].equalsIgnoreCase("sintope");
                ItemStack i=Objects.requireNonNull(active(p),"Invoca una mascota primero");
                String skill=switch(def(str(i,"tipo"),true).getString("tipo")){case "combate"->"fighting";case "magia"->"sorcery";case "agricultura"->"farming";case "pesca"->"fishing";default->"mining";};
                addXp(p,n,skill,!bypass);save(p);return true;
            }
            if(a.length>=3&&a[0].equals("premio")){
                Player p=Bukkit.getPlayerExact(a[2]);if(p==null)throw new IllegalArgumentException("Jugador desconectado");
                awardGachaPet(p,a[1],a.length>3?a[3]:null);
                return true;
            }
            s.sendMessage("/mascotaadmin dar <id> <nivel> [jugador] [rareza] | xp <cantidad> [sintope] | premio <id> <jugador> | criadora <jugador>");
        }catch(Exception ex){s.sendMessage(color("&cMascotas: "+ex.getMessage()));getLogger().warning(ex.toString());}return true;
    }
}
