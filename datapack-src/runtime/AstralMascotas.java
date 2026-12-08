package astral;

import dev.aurelium.auraskills.api.AuraSkillsApi;
import dev.aurelium.auraskills.api.event.skill.XpGainEvent;
import dev.aurelium.auraskills.api.stat.Stats;
import dev.aurelium.auraskills.api.trait.*;
import dev.aurelium.auraskills.api.util.AuraSkillsModifier;
import io.lumine.mythic.bukkit.MythicBukkit;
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
import java.nio.file.*;
import java.util.*;
import java.util.concurrent.ThreadLocalRandom;

/** Items son la unica representacion transferible. El inventario del menu es una vista, nunca almacen. */
public final class AstralMascotas extends JavaPlugin implements Listener {
    private static final String TAG="astral.pet.new", PREFIX="astral_pet_";
    private final Map<UUID,State> states=new HashMap<>();
    private final Map<UUID,UUID> models=new HashMap<>();
    private final Set<UUID> extraDamage=new HashSet<>();
    private final Map<UUID,Long> combat=new HashMap<>();
    private boolean publico;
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
    }
    private final class View implements InventoryHolder {
        final UUID owner; final int page; Inventory inv;
        View(Player p,int page){this.owner=p.getUniqueId();this.page=page;}
        public Inventory getInventory(){return inv;}
    }
    private NamespacedKey key(String s){return new NamespacedKey(this,s);}
    private static String color(String s){return ChatColor.translateAlternateColorCodes('&',s);}
    private static String fmt(double n){return String.format(Locale.ROOT,"%.2f",n).replaceAll("0+$","").replaceAll("\\.$","");}
    public boolean enabled(Player p){return publico || p.getName().equalsIgnoreCase("ByTrainx");}
    private ConfigurationSection def(String id){return getConfig().getConfigurationSection("mascotas."+id);}
    public String str(ItemStack i,String k){return i.getItemMeta().getPersistentDataContainer().get(key(k),PersistentDataType.STRING);}
    public int level(ItemStack i){return i.getItemMeta().getPersistentDataContainer().getOrDefault(key("nivel"),PersistentDataType.INTEGER,1);}
    public double experience(ItemStack i){return i.getItemMeta().getPersistentDataContainer().getOrDefault(key("xp"),PersistentDataType.DOUBLE,0d);}
    public boolean pet(ItemStack i){
        if(i==null || !i.hasItemMeta())return false;
        var d=i.getItemMeta().getPersistentDataContainer();
        String id=d.get(key("tipo"),PersistentDataType.STRING),r=d.get(key("rareza"),PersistentDataType.STRING),u=d.get(key("uuid"),PersistentDataType.STRING);
        if(id==null || def(id)==null || r==null || !getConfig().contains("rareza-bonus."+r) || u==null)return false;
        try{UUID.fromString(u);}catch(IllegalArgumentException ex){return false;}
        return i.getAmount()==1 && level(i)>=1 && level(i)<=100 && Double.isFinite(experience(i)) && experience(i)>=0;
    }
    public ItemStack create(String id,int lv){
        if(def(id)==null || lv<1 || lv>100)throw new IllegalArgumentException("Mascota/nivel invalido");
        ItemStack i=new ItemStack(Material.PAPER);
        var m=i.getItemMeta();var d=m.getPersistentDataContainer();
        d.set(key("tipo"),PersistentDataType.STRING,id);
        d.set(key("rareza"),PersistentDataType.STRING,def(id).getString("rareza"));
        d.set(key("uuid"),PersistentDataType.STRING,UUID.randomUUID().toString());
        d.set(key("nivel"),PersistentDataType.INTEGER,lv);d.set(key("xp"),PersistentDataType.DOUBLE,0d);
        m.setMaxStackSize(1);i.setItemMeta(m); refresh(i);return i;
    }
    private double mult(ItemStack i){return getConfig().getDouble("rareza-bonus."+str(i,"rareza"),1);}
    public double stat(ItemStack i,String name){
        if(i==null)return 0;
        double n=def(str(i,"tipo")).getDouble("atributos."+name)*level(i)*mult(i);
        if(Set.of("dano","vida","magia","flechas").contains(name))n=Math.min(15,n);
        return Math.max(0,n);
    }
    public double ability(ItemStack i,String name){
        if(i==null)return 0;
        var d=def(str(i,"tipo")).getConfigurationSection("habilidades."+name);
        return d==null || level(i)<d.getInt("desde",1)?0:Math.max(0,d.getDouble("por-nivel")*level(i)*mult(i));
    }
    public double needed(ItemStack i){return level(i)>=100?0:getConfig().getIntegerList("curva").get(level(i)-1)*getConfig().getDouble("rareza-xp."+str(i,"rareza"),1);}
    public void refresh(ItemStack i){
        if(!pet(i))return;
        var d=def(str(i,"tipo"));var m=i.getItemMeta();String rarity=str(i,"rareza");
        String col=switch(rarity){case "rare"->"&9";case "epic"->"&5";case "legendary"->"&6";default->"&f";};
        String rar=switch(rarity){case "rare"->"RARA";case "epic"->"EPICA";case "legendary"->"LEGENDARIA";default->"COMUN";};
        m.setDisplayName(color(col+"[Nv. "+level(i)+"] "+d.getString("nombre")));
        m.setItemModel(NamespacedKey.fromString("astral:mascotas/catalogo_"+str(i,"tipo")));
        List<String> lore=new ArrayList<>(List.of(color("&7"+d.getString("tipo")+" · "+rar),""));
        if(level(i)==100)lore.add(color("&aNIVEL MAXIMO"));
        else {int bars=(int)Math.min(20,20*experience(i)/needed(i));lore.add(color("&a"+"|".repeat(bars)+"&8"+"|".repeat(20-bars)+" &e"+fmt(experience(i))+"/"+fmt(needed(i))+" XP"));}
        for(String name:d.getConfigurationSection("atributos").getKeys(false))lore.add(color("&a+"+fmt(stat(i,name))+(name.equals("defensa")?"":"%")+" "+LABELS.getOrDefault(name,name)));
        lore.add("");
        for(String name:d.getConfigurationSection("habilidades").getKeys(false)){
            var a=d.getConfigurationSection("habilidades."+name);
            double n=ability(i,name);
            if(name.equals("renacer"))n=10-6*(level(i)-1)/99d;
            lore.add(color((level(i)>=a.getInt("desde")?"&e":"&8")+a.getString("nombre")+": "+fmt(n)+" "+a.getString("unidad")+" [Nv. "+a.getInt("desde")+"]"));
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
            var c=y.getConfigurationSection("recargas");if(c!=null)for(String k:c.getKeys(false))s.cooldowns.put(k,c.getLong(k));
        }catch(Exception ex){throw new IllegalStateException("No se pudo leer "+f,ex);}
        return s;
    });}
    public void save(Player p){
        State s=state(p);var y=new YamlConfiguration();y.set("mascotas",s.pets);y.set("activa",s.active);
        y.set("migradas",new ArrayList<>(s.migrated));s.cooldowns.forEach((k,v)->y.set("recargas."+k,v));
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
    public void migrate(Player p){
        if(!enabled(p))return;
        State s=state(p);
        for(String id:getConfig().getConfigurationSection("mascotas").getKeys(false)){
            // OP hasPermission is true for unknown nodes: only effective, explicitly granted permissions count.
            boolean has=p.getEffectivePermissions().stream().anyMatch(v->v.getValue()&&v.getPermission().equals("astral.mascota."+id));
            if(!has || s.migrated.contains(id) || s.pets.size()>=54)continue;
            ItemStack i=create(id,oldLevel(p,id));s.pets.add(i);s.migrated.add(id);
            try{save(p);}catch(RuntimeException ex){s.pets.remove(i);s.migrated.remove(id);throw ex;}
        }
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
        score(p,"pet.def",0);score(p,"pet.luck",0);score(p,"pet.newlv",0);score(p,"petsel",0);
        for(int n=0;n<6;n++)p.removeScoreboardTag("astral.pp"+n);
        for(int n=0;n<12;n++){p.removeScoreboardTag("astral.pm"+n);p.removeScoreboardTag("astral.pr"+n);}
    }
    private void attribute(Player p,Attribute a,String name,double n,AttributeModifier.Operation op){
        var v=p.getAttribute(a);if(v!=null && n!=0)v.addModifier(new AttributeModifier(key(name),n,op));
    }
    private void trait(Player p,Traits t,String name,double n){
        var u=AuraSkillsApi.get().getUser(p.getUniqueId());if(u==null || !u.isLoaded() || n==0)return;
        var m=new TraitModifier(PREFIX+name,t,n,AuraSkillsModifier.Operation.ADD_PERCENT);m.setNonPersistent();u.addTraitModifier(m);
    }
    public void apply(Player p){
        clear(p);ItemStack i=active(p);if(i==null)return;
        attribute(p,Attribute.MAX_HEALTH,"vida",stat(i,"vida")/100,AttributeModifier.Operation.MULTIPLY_SCALAR_1);
        attribute(p,Attribute.MOVEMENT_SPEED,"velocidad",stat(i,"velocidad")/100,AttributeModifier.Operation.MULTIPLY_SCALAR_1);
        attribute(p,Attribute.BLOCK_BREAK_SPEED,"minado",stat(i,"minado")/100,AttributeModifier.Operation.MULTIPLY_SCALAR_1);
        attribute(p,Attribute.JUMP_STRENGTH,"salto",ability(i,"salto")/100,AttributeModifier.Operation.MULTIPLY_SCALAR_1);
        attribute(p,Attribute.KNOCKBACK_RESISTANCE,"raices",ability(i,"raices")/100,AttributeModifier.Operation.ADD_NUMBER);
        trait(p,Traits.MAX_MANA,"mana",stat(i,"mana"));trait(p,Traits.MANA_REGEN,"regen_mana",stat(i,"regen_mana")+ability(i,"simbiosis"));
        trait(p,Traits.LUCK,"suerte",stat(i,"suerte"));
        score(p,"pet.def",(int)Math.round(stat(i,"defensa")));score(p,"pet.newlv",level(i));
        score(p,"pet.luck",(int)Math.round((stat(i,"suerte")+ability(i,"raro"))*100));
        int money=(int)Math.min(63,Math.round(stat(i,"plata")+ability(i,"botin")));
        for(int n=0;n<6;n++)if((money>>n&1)==1)p.addScoreboardTag("astral.pp"+n);
        int discount=(int)Math.min(4000,Math.round(ability(i,"escoba")*100));
        for(int bit=0;bit<12;bit++)if((discount>>bit&1)==1)p.addScoreboardTag("astral.pm"+bit);
        int regen=(int)Math.min(4000,Math.round(stat(i,"regen_vida")*100));
        for(int bit=0;bit<12;bit++)if((regen>>bit&1)==1)p.addScoreboardTag("astral.pr"+bit);
        String id=str(i,"tipo");int n=id.equals("fenix")?6:7+new ArrayList<>(getConfig().getConfigurationSection("mascotas").getKeys(false)).indexOf(id);
        score(p,"petsel",n);
        spawn(p,i);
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
        if(!enabled(p)||!pet(i)||s.pets.size()>=54||s.pets.stream().anyMatch(x->str(x,"uuid").equals(str(i,"uuid"))))return false;
        ItemStack stored=i.clone();refresh(stored);journal(p,stored,"guardar");s.pets.add(stored);p.getInventory().setItem(slot,null);
        try{save(p);p.saveData();}catch(RuntimeException ex){s.pets.remove(stored);p.getInventory().setItem(slot,i);throw ex;}
        finishJournal(p);
        return true;
    }
    public boolean withdraw(Player p,int n){
        State s=state(p);int slot=p.getInventory().firstEmpty();if(!enabled(p)||slot<0||n<0||n>=s.pets.size())return false;
        ItemStack i=s.pets.get(n);journal(p,i,"sacar");String old=s.active;if(str(i,"uuid").equals(s.active))s.active="";
        s.pets.remove(n);refresh(i);p.getInventory().setItem(slot,i.clone());
        try{save(p);p.saveData();}catch(RuntimeException ex){s.pets.add(n,i);s.active=old;p.getInventory().setItem(slot,null);throw ex;}
        finishJournal(p);apply(p);return true;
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
    private static final String R_TITLE="\uf700\uf710\uf718\uf702\uf711\uf719\uf712\uf71a\uf702\uf713\uf71b\uf714\uf71c\uf702\uf715\uf71d\uf701";
    private static final int[] PET_SLOTS={19,20,21,22,23,24,25, 28,29,30,31,32,33,34};
    public void menu(Player p,int page){
        if(!enabled(p))return;migrate(p);State s=state(p);
        int totalPages=Math.max(1,(s.pets.size()+13)/14);
        page=Math.max(0,Math.min(totalPages-1,page));
        View v=new View(p,page);
        v.inv=Bukkit.createInventory(v,54,net.kyori.adventure.text.Component.text(R_TITLE,net.kyori.adventure.text.format.NamedTextColor.WHITE).font(net.kyori.adventure.key.Key.key("astral","r_mascotas")));
        // Ref 18-mascotas: Mascota activa destacada arriba al centro (slot 13)
        ItemStack act=active(p);
        if(act!=null){
            refresh(act);ItemStack shown=act.clone();var m=shown.getItemMeta();
            m.setEnchantmentGlintOverride(true);var lore=m.getLore()==null?new ArrayList<String>():new ArrayList<>(m.getLore());
            lore.add(color("&6&l✦ ACTIVA · Nv. "+level(act)));lore.add(color("&7Clic para guardar"));m.setLore(lore);shown.setItemMeta(m);
            v.inv.setItem(13,shown);
        }else{
            v.inv.setItem(13,uiBtn("astral:ui_r/guardar","&7Sin mascota activa","&7Elegí una mascota de las filas de abajo."));
        }
        // Dos filas de 7 mascotas (slots 19..25 y 28..34)
        for(int n=0;n<PET_SLOTS.length && n+page*14<s.pets.size();n++){
            ItemStack i=s.pets.get(n+page*14);refresh(i);ItemStack shown=i.clone();
            var m=shown.getItemMeta();var lore=m.getLore()==null?new ArrayList<String>():new ArrayList<>(m.getLore());
            if(str(i,"uuid").equals(s.active)){m.setEnchantmentGlintOverride(true);lore.add(color("&a&lACTIVA"));}
            lore.add(color("&7Izq: invocar/guardar · Der/Shift: sacar"));m.setLore(lore);shown.setItemMeta(m);
            v.inv.setItem(PET_SLOTS[n],shown);
        }
        v.inv.setItem(45,uiBtn("astral:ui_r/volver","&e&lVolver","&7Volver al Menú Astral"));
        v.inv.setItem(47,uiBtn("astral:ui_r/guardar","&6&lGuardar","&7Guarda tu mascota activa."));
        v.inv.setItem(49,uiBtn("astral:ui_r/gacha","&d&lGacha de Monturas","&7Conseguí nuevas mascotas y monturas."));
        if(page>0)v.inv.setItem(50,uiBtn("astral:ui_r/anterior","&b&lAnterior","&7Página "+page+"/"+totalPages));
        if(page+1<totalPages)v.inv.setItem(51,uiBtn("astral:ui_r/siguiente","&b&lSiguiente","&7Página "+(page+2)+"/"+totalPages));
        v.inv.setItem(53,uiBtn("astral:ui_r/cerrar","&c&lCerrar"));
        p.openInventory(v.inv);
    }
    private ItemStack uiBtn(String model,String text,String... lore){
        var i=new ItemStack(Material.PAPER);var m=i.getItemMeta();
        m.setDisplayName(color(text));m.setItemModel(NamespacedKey.fromString(model));
        if(lore.length>0)m.setLore(Arrays.stream(lore).map(AstralMascotas::color).toList());
        i.setItemMeta(m);return i;
    }
    private ItemStack button(Material mat,String text){var i=new ItemStack(mat);var m=i.getItemMeta();m.setDisplayName(color(text));i.setItemMeta(m);return i;}
    @EventHandler(priority=EventPriority.LOWEST) public void click(InventoryClickEvent e){
        if(!(e.getView().getTopInventory().getHolder() instanceof View v))return;e.setCancelled(true);
        if(!(e.getWhoClicked() instanceof Player p)||!v.owner.equals(p.getUniqueId())||!enabled(p))return;
        if(e.getClick()!=ClickType.LEFT && e.getClick()!=ClickType.RIGHT && !e.isShiftClick())return;
        int raw=e.getRawSlot();
        if(raw<0)return;
        if(raw>=54){if(e.getClickedInventory()==p.getInventory())deposit(p,e.getSlot());}
        else if(raw==53){p.closeInventory();return;}
        else if(raw==45){p.closeInventory();p.performCommand("menu");return;}
        else if(raw==47||(raw==13&&!state(p).active.isEmpty())){State s=state(p);if(!s.active.isEmpty())select(p,s.active);}
        else if(raw==49){p.closeInventory();Bukkit.dispatchCommand(Bukkit.getConsoleSender(),"dm open gacha_monturas_mas "+p.getName());return;}
        else if(raw==50){Bukkit.getScheduler().runTask(this,()->menu(p,Math.max(0,v.page-1)));return;}
        else if(raw==51){Bukkit.getScheduler().runTask(this,()->menu(p,v.page+1));return;}
        else{
            int idx=-1;for(int k=0;k<PET_SLOTS.length;k++)if(PET_SLOTS[k]==raw){idx=k;break;}
            if(idx>=0){int n=idx+v.page*14;State s=state(p);if(n<s.pets.size()){if(e.isRightClick()||e.isShiftClick())withdraw(p,n);else select(p,str(s.pets.get(n),"uuid"));}}
        }
        Bukkit.getScheduler().runTask(this,()->menu(p,v.page));
    }
    @EventHandler public void drag(InventoryDragEvent e){if(e.getView().getTopInventory().getHolder() instanceof View)e.setCancelled(true);}
    @EventHandler(priority=EventPriority.LOWEST) public void oldMenu(InventoryOpenEvent e){
        if(e.getInventory().getHolder() instanceof View || !(e.getPlayer() instanceof Player p)||!enabled(p))return;
        String title=ChatColor.stripColor(e.getView().getTitle());
        // Titulos reservados del pack existente, tambien al abrir desde el atlas o DM directo.
        if(title.contains("\ue800") || title.startsWith("Mascotas Astrales")){
            e.setCancelled(true);Bukkit.getScheduler().runTask(this,()->menu(p,0));
        }
    }
    @EventHandler(priority=EventPriority.LOWEST) public void command(PlayerCommandPreprocessEvent e){
        String command=e.getMessage().substring(1).split(" ")[0].toLowerCase(Locale.ROOT);
        if(enabled(e.getPlayer()) && (command.equals("mascotas")||command.endsWith(":mascotas"))){e.setCancelled(true);menu(e.getPlayer(),0);}
    }
    @EventHandler public void use(PlayerInteractEvent e){if(pet(e.getItem()))e.setCancelled(true);}
    @EventHandler public void craft(PrepareItemCraftEvent e){
        for(ItemStack i:e.getInventory().getMatrix())if(pet(i)){e.getInventory().setResult(null);return;}
    }
    @EventHandler public void prepare(org.bukkit.event.inventory.PrepareAnvilEvent e){for(ItemStack i:e.getInventory().getContents())if(pet(i)){e.setResult(null);return;}}
    @EventHandler public void grind(org.bukkit.event.inventory.PrepareGrindstoneEvent e){for(ItemStack i:e.getInventory().getContents())if(pet(i)){e.setResult(null);return;}}
    @EventHandler public void smith(org.bukkit.event.inventory.PrepareSmithingEvent e){for(ItemStack i:e.getInventory().getContents())if(pet(i)){e.setResult(null);return;}}
    @EventHandler public void join(PlayerJoinEvent e){Bukkit.getScheduler().runTaskLater(this,()->init(e.getPlayer()),40);}
    private void init(Player p){
        if(!p.isOnline())return;
        if(enabled(p))for(var mob:new ArrayList<>(MythicBukkit.inst().getMobManager().getActiveMobs()))
            if(mob.getType().getInternalName().startsWith("astral_pet_")&&mob.getOwnerUUID().isPresent()&&mob.getOwnerUUID().get().equals(p.getUniqueId()))mob.despawn();
        if(enabled(p)){recover(p);migrate(p);for(ItemStack i:p.getInventory().getContents())if(pet(i))refresh(i);apply(p);}
        else {p.removeScoreboardTag(TAG);}
    }
    @EventHandler public void quit(PlayerQuitEvent e){Player p=e.getPlayer();if(states.containsKey(p.getUniqueId())){clear(p);save(p);states.remove(p.getUniqueId());}combat.remove(p.getUniqueId());}
    @EventHandler public void world(PlayerChangedWorldEvent e){if(enabled(e.getPlayer()))apply(e.getPlayer());}
    @EventHandler public void respawn(PlayerRespawnEvent e){if(enabled(e.getPlayer()))Bukkit.getScheduler().runTaskLater(this,()->apply(e.getPlayer()),2);}
    @EventHandler public void death(PlayerDeathEvent e){if(enabled(e.getEntity()))clear(e.getEntity());}
    public static String category(String skill){return switch(skill.toLowerCase(Locale.ROOT).replace("auraskills:","")){
        case "fighting","archery","defense"->"combate";case "mining","excavation"->"mineria";
        case "sorcery","alchemy","enchanting"->"magia";case "farming","foraging"->"agricultura";case "fishing"->"pesca";default->"otro";};}
    public double xpFactor(ItemStack i,String skill){String type=def(str(i,"tipo")).getString("tipo");return type.equals("todo")||type.equals(category(skill))?1:.33;}
    public void addXp(Player p,double amount,String skill){
        ItemStack i=active(p);if(i==null||!Double.isFinite(amount)||amount<=0||level(i)>=100)return;
        double xp=experience(i)+amount*getConfig().getDouble("xp-multiplicador")*xpFactor(i,skill);int old=level(i),lv=old;
        while(lv<100 && xp>=getConfig().getIntegerList("curva").get(lv-1)*getConfig().getDouble("rareza-xp."+str(i,"rareza"))){xp-=getConfig().getIntegerList("curva").get(lv-1)*getConfig().getDouble("rareza-xp."+str(i,"rareza"));lv++;}
        var m=i.getItemMeta();m.getPersistentDataContainer().set(key("nivel"),PersistentDataType.INTEGER,lv);m.getPersistentDataContainer().set(key("xp"),PersistentDataType.DOUBLE,lv==100?0:xp);i.setItemMeta(m);state(p).dirty=true;
        if(lv!=old){refresh(i);save(p);apply(p);p.sendMessage(color("&aTu "+def(str(i,"tipo")).getString("nombre")+" subio a nivel "+lv));p.playSound(p.getLocation(),Sound.ENTITY_PLAYER_LEVELUP,.7f,1.2f);}
    }
    @EventHandler(priority=EventPriority.HIGHEST,ignoreCancelled=true) public void xpBonus(XpGainEvent e){
        ItemStack i=active(e.getPlayer());if(i!=null&&e.getPlayer().getWorld().getTime()<12300)e.setAmount(e.getAmount()*(1+ability(i,"diaxp")/100));
    }
    @EventHandler(priority=EventPriority.MONITOR,ignoreCancelled=true) public void xp(XpGainEvent e){
        // MONITOR puede ser cancelado por otro listener; leer al proximo tick antes de sumar.
        ItemStack a=active(e.getPlayer());if(a==null)return;String uuid=str(a,"uuid");
        Bukkit.getScheduler().runTask(this,()->{ItemStack now=active(e.getPlayer());if(!e.isCancelled()&&e.getPlayer().isOnline()&&now!=null&&str(now,"uuid").equals(uuid))addXp(e.getPlayer(),e.getAmount(),e.getSkill().getId().getKey());});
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
        combat.put(p.getUniqueId(),System.currentTimeMillis());
        boolean magic=magic(e),ranged=e.getDamager() instanceof Projectile || e.getDamageSource().getDirectEntity() instanceof Projectile;
        double bonus=stat(i,"dano")+(magic?stat(i,"magia"):ranged?stat(i,"flechas"):0);
        if(ranged&&p.getLocation().distanceSquared(victim.getLocation())>100)bonus+=ability(i,"lejano");
        if(boss(victim))bonus+=ability(i,"jefes");
        if(victim.getHealth()>=victim.getAttribute(Attribute.MAX_HEALTH).getValue()-.01)bonus+=ability(i,"emboscada");
        if(p.isInWater()||p.getWorld().getName().startsWith("oceano"))bonus+=ability(i,"agua");
        if(!magic&&!ranged&&p.getFallDistance()>0&&!p.isOnGround()&&victim.getLocation().getDirection().dot(p.getLocation().toVector().subtract(victim.getLocation().toVector()).normalize())<-.3)bonus+=ability(i,"sigilo");
        if(magic){
            double special=ability(i,"estelar");if(special>0&&ready(p,"estelar",60))bonus+=special;
            var u=AuraSkillsApi.get().getUser(p.getUniqueId());
            var skill=AuraSkillsApi.get().getGlobalRegistry().getSkill(dev.aurelium.auraskills.api.registry.NamespacedId.of("auraskills","sorcery"));
            if(skill!=null)bonus+=Math.min(ability(i,"constelacion"),u.getSkillLevel(skill)/10d*level(i)/100d);
        }
        if(state(p).cooldowns.getOrDefault("cenizas",0L)>System.currentTimeMillis())bonus+=ability(i,"cenizas");
        e.setDamage(e.getDamage()*(1+bonus/100));
    }
    @EventHandler(priority=EventPriority.MONITOR,ignoreCancelled=true) public void hitEffects(EntityDamageByEntityEvent e){
        Player p=attacker(e);if(p==null||extraDamage.contains(p.getUniqueId())||!(e.getEntity() instanceof LivingEntity victim)||!target(victim))return;
        ItemStack i=active(p);if(i==null)return;
        if(!immune(victim)){
            double flame=ability(i,"llama");if(flame>0)victim.setFireTicks(Math.max(victim.getFireTicks(),(int)(flame*20)));
            double slow=ability(i,"frio"),poison=magic(e)?ability(i,"esporas"):0;
            if(slow>0)victim.addPotionEffect(new org.bukkit.potion.PotionEffect(org.bukkit.potion.PotionEffectType.SLOWNESS,Math.max(1,(int)(slow*20)),0));
            if(poison>0)victim.addPotionEffect(new org.bukkit.potion.PotionEffect(org.bukkit.potion.PotionEffectType.POISON,Math.max(1,(int)(poison*20)),0));
        }
        double damage=e.getFinalDamage();if(chance(ability(i,"polvora")))Bukkit.getScheduler().runTask(this,()->{if(p.isOnline()&&victim.isValid())area(p,victim,damage*.3);});
    }
    public void incoming(EntityDamageEvent e){
        if(!(e.getEntity() instanceof Player p))return;ItemStack i=active(p);if(i==null)return;
        combat.put(p.getUniqueId(),System.currentTimeMillis());
        double reduction=0;
        if(e.getCause()==EntityDamageEvent.DamageCause.FALL)reduction=Math.max(ability(i,"caida"),ability(i,"nube"));
        if(Set.of(EntityDamageEvent.DamageCause.FIRE,EntityDamageEvent.DamageCause.FIRE_TICK,EntityDamageEvent.DamageCause.LAVA,EntityDamageEvent.DamageCause.HOT_FLOOR).contains(e.getCause()))reduction=ability(i,"fuego");
        if(e instanceof EntityDamageByEntityEvent hit && hit.getDamageSource().getCausingEntity() instanceof LivingEntity mob && !(mob instanceof Player)){
            reduction+=ability(i,"musgo");if(chance(ability(i,"astucia"))){e.setCancelled(true);return;}
        }
        e.setDamage(e.getDamage()*(1-Math.min(100,reduction)/100));
        double max=p.getAttribute(Attribute.MAX_HEALTH).getValue();
        if(p.getHealth()-e.getFinalDamage()<max*.3){
            if(ability(i,"renacer")>0&&ready(p,"renacer",600-360*(level(i)-1)/99d)){
                e.setCancelled(true);heal(p,max*.35);p.setFireTicks(0);p.setNoDamageTicks(60);
                state(p).cooldowns.put("cenizas",System.currentTimeMillis()+10000);save(p);
                p.playSound(p.getLocation(),Sound.ITEM_TOTEM_USE,.8f,1);p.sendMessage(color("&6El Fenix te salvo!"));
            }else if(ability(i,"lagrima")>0&&e.getFinalDamage()<p.getHealth()&&ready(p,"lagrima",120)){
                double h=max*ability(i,"lagrima")/100;Bukkit.getScheduler().runTask(this,()->heal(p,h));
            }
        }
    }
    private boolean chance(double percent){return percent>0&&ThreadLocalRandom.current().nextDouble(100)<Math.min(100,percent);}
    private void heal(Player p,double amount){if(p.isOnline()&&!p.isDead())p.setHealth(Math.min(p.getAttribute(Attribute.MAX_HEALTH).getValue(),p.getHealth()+amount));}
    @EventHandler(priority=EventPriority.MONITOR,ignoreCancelled=true) public void kill(EntityDeathEvent e){
        Player p=e.getEntity().getKiller();if(p==null||!target(e.getEntity()))return;ItemStack i=active(p);if(i==null)return;
        // Suerte y Ojo de saqueador se suman en el hook de drops Astral existente.
        double boom=ability(i,"detonacion");if(boom>0&&!extraDamage.contains(p.getUniqueId()))area(p,e.getEntity(),Math.min(e.getEntity().getAttribute(Attribute.MAX_HEALTH).getValue()*boom/100,p.getAttribute(Attribute.ATTACK_DAMAGE).getValue()*3));
    }
    private String blockKey(org.bukkit.block.Block b){return b.getWorld().getUID()+":"+b.getX()+":"+b.getY()+":"+b.getZ();}
    @EventHandler(priority=EventPriority.MONITOR,ignoreCancelled=true) public void place(BlockPlaceEvent e){
        if(e.getBlock().getType().name().endsWith("_ORE"))e.getBlock().getChunk().getPersistentDataContainer().set(key("placed_"+e.getBlock().getX()+"_"+e.getBlock().getY()+"_"+e.getBlock().getZ()),PersistentDataType.BYTE,(byte)1);
    }
    @EventHandler(priority=EventPriority.MONITOR,ignoreCancelled=true) public void drops(BlockDropItemEvent e){
        Player p=e.getPlayer();ItemStack i=active(p);var data=e.getBlock().getChunk().getPersistentDataContainer();
        var placedKey=key("placed_"+e.getBlock().getX()+"_"+e.getBlock().getY()+"_"+e.getBlock().getZ());
        boolean natural=!data.has(placedKey);data.remove(placedKey);if(i==null||p.getGameMode()!=GameMode.SURVIVAL)return;
        String type=e.getBlockState().getType().name();boolean ore=type.endsWith("_ORE")&&natural;
        boolean crop=e.getBlockState().getBlockData() instanceof Ageable a&&a.getAge()==a.getMaximumAge()&&Set.of("WHEAT","CARROTS","POTATOES","BEETROOTS","NETHER_WART","COCOA").contains(type);
        double chance=ore?ability(i,"mineral")+(p.getWorld().getName().startsWith("mina")?ability(i,"escarcha"):0):crop?ability(i,"cosecha"):0;
        if(chance(chance))for(Item item:new ArrayList<>(e.getItems()))e.getBlock().getWorld().dropItemNaturally(item.getLocation(),item.getItemStack().clone());
        if(ore&&chance(ability(i,"cura_mina")))heal(p,p.getAttribute(Attribute.MAX_HEALTH).getValue()*.05);
    }
    @EventHandler(priority=EventPriority.HIGHEST,ignoreCancelled=true) public void air(EntityAirChangeEvent e){
        if(e.getEntity() instanceof Player p){ItemStack i=active(p);if(i!=null&&e.getAmount()<p.getRemainingAir()&&chance(ability(i,"branquias")))e.setCancelled(true);}
    }
    /** Para el cobro de armas Astral en Skript; aplica ANTES de validar el saldo. */
    public double manaCost(Player p,double amount){return Math.max(0,amount*(1-Math.min(80,ability(active(p),"escoba"))/100));}
    @EventHandler(priority=EventPriority.HIGHEST,ignoreCancelled=true) public void mana(dev.aurelium.auraskills.api.event.mana.ManaAbilityActivateEvent e){e.setManaUsed(manaCost(e.getPlayer(),e.getManaUsed()));}
    private void tick(){
        pulse++;
        for(Player p:Bukkit.getOnlinePlayers()){
            if(!enabled(p))continue;ItemStack i=active(p);if(i==null)continue;
            boolean day=p.getWorld().getTime()<12300;
            if(pulse%5==0&&day)heal(p,p.getAttribute(Attribute.MAX_HEALTH).getValue()*ability(i,"fotosintesis")/100);
            if(pulse%30==0&&state(p).dirty)save(p);
        }
    }
    @Override public void onEnable(){
        saveDefaultConfig();publico=getConfig().getBoolean("publico",false);
        Bukkit.getPluginManager().registerEvents(this,this);Bukkit.getScheduler().runTaskTimer(this,this::tick,20,20);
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
                if(a.length==1&&Set.of("publico","privado").contains(a[0])){
                    publico=a[0].equals("publico");getConfig().set("publico",publico);saveConfig();
                    for(Player p:Bukkit.getOnlinePlayers())if(enabled(p))init(p);else if(states.containsKey(p.getUniqueId())){clear(p);p.removeScoreboardTag(TAG);p.closeInventory();}
                }
                s.sendMessage("Mascotas nuevas: "+(publico?"PUBLICO":"PRIVADO (ByTrainx)"));return true;
            }
            if(a.length>=3&&a[0].equals("dar")){
                Player p=a.length>3?Bukkit.getPlayerExact(a[3]):s instanceof Player pp?pp:null;
                if(p==null||!enabled(p))throw new IllegalArgumentException("Jugador conectado y habilitado requerido");
                ItemStack i=create(a[1],Integer.parseInt(a[2]));if(p.getInventory().firstEmpty()<0)throw new IllegalArgumentException("Inventario lleno");p.getInventory().addItem(i);p.saveData();s.sendMessage("Mascota entregada");return true;
            }
            if(a.length==2&&a[0].equals("xp")&&s instanceof Player p){double n=Double.parseDouble(a[1]);if(!Double.isFinite(n)||n<=0)throw new IllegalArgumentException("XP positiva requerida");
                ItemStack i=Objects.requireNonNull(active(p),"Invoca una mascota primero");
                String skill=switch(def(str(i,"tipo")).getString("tipo")){case "combate"->"fighting";case "magia"->"sorcery";case "agricultura"->"farming";case "pesca"->"fishing";default->"mining";};
                addXp(p,n,skill);save(p);return true;}
            if(a.length==3&&a[0].equals("premio")){
                Player p=Bukkit.getPlayerExact(a[2]);if(p==null)throw new IllegalArgumentException("Jugador desconectado");
                if(def(a[1])==null)throw new IllegalArgumentException("Mascota invalida");
                if(enabled(p)){State st=state(p);ItemStack i=create(a[1],1);if(st.pets.size()<54){st.pets.add(i);save(p);}else if(p.getInventory().firstEmpty()>=0){p.getInventory().addItem(i);p.saveData();}else {p.getWorld().dropItem(p.getLocation(),i).setOwner(p.getUniqueId());}}
                else Bukkit.dispatchCommand(Bukkit.getConsoleSender(),"lp user "+p.getName()+" permission set astral.mascota."+a[1]+" true");return true;
            }
            s.sendMessage("/mascotaadmin dar <id> <nivel> [jugador] | xp <cantidad>");
        }catch(Exception ex){s.sendMessage(color("&cMascotas: "+ex.getMessage()));getLogger().warning(ex.toString());}return true;
    }
}
