package astral;
import org.bukkit.entity.Player;
/** Sólo se carga si PlaceholderAPI está disponible. */
public final class CocinaPlaceholders extends me.clip.placeholderapi.expansion.PlaceholderExpansion {
    final AstralCocina cocina;
    CocinaPlaceholders(AstralCocina p){cocina=p;}
    public String getIdentifier(){return "astralcocina";}
    public String getAuthor(){return "AstralRPG";}
    public String getVersion(){return "1.0.0";}
    public boolean persist(){return true;}
    public String onPlaceholderRequest(Player p,String id){
        if(p==null)return "";var hud=cocina.hud.get(p.getUniqueId());if(hud==null)return "";
        if(id.equals("linea"))return hud.line();
        if(id.equals("corto"))return hud.small();
        return null;
    }
}
