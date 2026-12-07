"""Entrega aislada de mascotas; no incluye packs privados ni mundos. Ejecutar despues de build.py."""
import hashlib
import json
import zipfile
from pathlib import Path
import yaml
from economia import skript
from mascotas_hypixel import CURVA
from lobby import GACHAS, mount_rewards

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'build/mascotas-hypixel'
STAMP=(2026,12,7,0,0,0)

def main():
    OUT.mkdir(parents=True,exist_ok=True)
    (OUT/'astral_economia.sk').write_text(skript().rstrip()+'\n',encoding='utf8')
    addon=OUT/'zzzz-AstralRPG-Mascotas.zip'
    entries=['data/astral/function/player/def.mcfunction','data/astral/function/gemas/suerte.mcfunction']
    with zipfile.ZipFile(ROOT/'build/AstralRPG-Items.zip') as base,zipfile.ZipFile(addon,'w',zipfile.ZIP_DEFLATED) as z:
        z.writestr(zipfile.ZipInfo('pack.mcmeta',STAMP),json.dumps({'pack':{'min_format':[101,1],
            'max_format':[101,1],'description':'Mascotas: Defensa y suerte; cargar ultimo, despues de DefensaNivel'}}))
        for n in entries:
            body=base.read(n)
            assert b'pet.def' in body if '/player/' in n else b'pet.luck' in body,'Regenerar build.py primero'
            z.writestr(zipfile.ZipInfo(n,STAMP),body)
    rows=[(OUT/'AstralMascotas.jar','plugins/update/AstralMascotas.jar'),
          (OUT/'config.yml','plugins/AstralMascotas/config.yml'),
          (addon,'world/datapacks/'+addon.name),
          (OUT/'astral_economia.sk','plugins/Skript/scripts/astral_economia.sk')]
    rows += [(ROOT/f'build/mythicmobs/{sub}/mascotas.yml',f'plugins/MythicMobs/{sub}/mascotas.yml') for sub in ('mobs','skills')]
    rows += [(ROOT/f'build/lobby/CrazyCrates/crates/gacha_monturas{suffix}.yml',f'plugins/CrazyCrates/crates/gacha_monturas{suffix}.yml') for suffix in ('','_suerte','_garantia','_garantia_suerte')]
    rows += [(ROOT/'build/mascotas/astral_mascotas_retiro.sk','plugins/Skript/scripts/astral_mascotas_retiro.sk')]
    rows += [(ROOT/f'build/gameplay/{n}.sk',f'plugins/Skript/scripts/{n}.sk') for n in ('astral_armas_especiales','astral_regen')]
    manifest=[{'local':p.relative_to(ROOT).as_posix(),'destino':dest,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()} for p,dest in rows]
    (OUT/'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    text='''# Mascotas estilo Hypixel — 07/12/2026

Entrega PRIVADA: solo ByTrainx. No desplegada ni anunciada. Paper 26.1.2, Java 25,
AuraSkills 2.4.0 y MythicMobs 5.13.0. Principal documentado: Empower; Aternos es copia.
No subir mundos, ni usar Worlds > Upload en world. No usar APIs privadas.

## Archivos exactos

| Local | Destino | SHA-256 |
|---|---|---|
'''
    for r in manifest:text+=f'| `{r["local"]}` | `{r["destino"]}` | `{r["sha256"]}` |\n'
    text+='''
Primera instalacion: poner el JAR en `plugins/AstralMascotas.jar` con el servidor apagado.
`plugins/update/` solo sirve si ya existe el plugin. La config se instala inicialmente
con `publico: false`; para futuras versiones combinar cambios sin pisar datos de jugadores.
No subir ninguna carpeta `jugadores`, logs, .local ni plugins de prueba.
No cambia resource pack, BetterModel, menus DeluxeMenus ni arte privado.
El menu nuevo es un cofre propio (45 entradas por pagina, dos paginas, 54 mascotas total),
con los iconos `astral:mascotas/catalogo_<id>` y nombres/lore en colores de rareza.
El marco ilustrado anterior tiene seis retratos por pagina: no sirve para 45 items;
esta ventana funcional queda pendiente de aprobacion visual del dueno.

## Instalacion y recarga

1. Verificar en panel el servidor correcto y respaldo vigente de configs, datos e inventarios.
   Esperar al reinicio diario autorizado: no activar reinicio por vacio ni hacer stop por cuenta propia.
2. Con el servidor apagado instalar el JAR, config y archivos del manifest. Quitar solo
   copias duplicadas de los mismos scripts (incluida una vieja `special_weapons.sk` si existe).
   Conservar el resto de plugins y datapacks instalados.
3. El complemento incluye solo player/def y gemas/suerte, sin reemplazar el datapack principal.
   Debe tener prioridad posterior a `AstralStellarity-Compat.zip` y `zzz-AstralRPG-DefensaNivel.zip`.
4. Iniciar. Consola: `datapack list enabled`. Si no quedo ultimo:
   `datapack disable "file/zzzz-AstralRPG-Mascotas.zip"` y
   `datapack enable "file/zzzz-AstralRPG-Mascotas.zip" last`.
5. Comprobar `mascotasnuevas privado`. Revisar consola: AstralMascotas habilitado,
   sin excepciones, mecanismos invalidos ni errores de Skript. El arranque ya carga todo.
   Si se retocan solo YAML/scripts: `mm reload`, `crates reload`,
   `skript:skript reload astral_economia`, `skript:skript reload astral_mascotas_retiro`,
   `skript:skript reload astral_armas_especiales`, `skript:skript reload astral_regen`.
   Cambiar el JAR necesita reinicio; no usar /reload para plugins Java.

## Prueba del dueno en su sala

1. ByTrainx: `/modo admin`, `/sala`, `/mascotas`. Los permisos anteriores se migran
   una vez: mismo numero de nivel (1..30), XP 0. No se borran permisos, se dejan de usar
   para quienes entran al nuevo sistema. Otro jugador debe seguir viendo el sistema viejo.
2. `/mascotaadmin dar encapuchado 37`, abrir `/mascotas` y clic en el item del inventario
   inferior para guardarlo. Izquierdo invoca/guarda; derecho o Shift lo devuelve como item.
   Inventario lleno debe impedir sacar. No perder ni duplicar al usar numeros, arrastrar o cerrar.
3. Probar `/mascotaadmin dar fenix 100`, guardar/invocar; un solo modelo sigue al dueno,
   sin caja grande ni efectos viejos. Nivel 100: modelo grande y particulas. Reconectar,
   morir, cambiar mundo y alternar: atributos se limpian y se aplica solo la elegida.
4. Ganar XP real de su tipo y de otro: 100% / 33%. `/mascotaadmin xp 100` suma XP de
   Aura simulada del tipo correcto, con el multiplicador global. Reabrir actualiza la lore.
5. Probar nivel 1/25/50/100 para desbloqueos. Fenix rescata bajo 30% incluso ante golpe
   letal: recarga por jugador persiste al guardar/reiniciar. Jefes inmunes no reciben
   fuego, veneno ni lentitud. Nieve/Honguito duplican solo minerales naturales; no bloques
   colocados por jugadores. Cosecha solo plantas maduras; respetar regiones/cancelaciones.
6. Sacar Zorro Nv37, `/ah sell 100`, comprar con otra cuenta: UUID, rareza, nivel, XP y
   lore deben conservarse. El ensayo local usa CrazyAuctions 26.1.2-f6e007a; confirmar
   que sea la misma version en remoto y revisar su PDC-BlackList. El default del JAR
   trae `Sold-Item-Sound: UI_BUTTON_CLICK`, invalido para este Paper: conservar el
   ajuste existente de `traducciones.py` a `entity.experience_orb.pickup` y el clic
   a `ui.button.click`. No reemplazar la config remota por los defaults del JAR.
7. Probar bastones con Brujita: +mana/regen, descuento antes del cobro; dano magico
   y habilidades siguen los eventos normales. Validar tambien Gemas, Defensa, economia,
   PvP y regiones con el conjunto remoto. Infinita solitaria admite mascota como equipo;
   no se borran ni alteran rankings.
8. NO ejecutar `mascotasnuevas publico` hasta diseño aprobado y OK del dueno.

## Integraciones y balance

- Vida/velocidad/minado/salto/empuje: AttributeModifier con clave exclusiva; se retira al guardar,
  desconectar, morir o apagar. AuraSkills: TraitModifier no persistente ADD_PERCENT para
  MAX_MANA/MANA_REGEN/LUCK, mismo camino que AstralGemas (Eco de la Estrella).
- Defensa plana: `pet.def` sumada una vez a `player/def`, despues de porcentajes,
  junto a `astral.dfn`; alimenta `astraldef` y etiquetas `astral.db*` ya usadas por Skript.
- Suerte de drops Astral: `pet.luck` en centesimas de porcentaje se suma a Topacio en
  `gemas/suerte`. Ojo de saqueador duplica un drop Astral existente: no aumenta una tabla
  de rarezas inexistente. La lore lo dice explicitamente. AuraSkills LUCK cubre sus fuentes vanilla.
- Plata: etiquetas independientes `astral.pp0..5`, leidas por `astral_eco_gema`; no pisa
  gemas ni hace depositos paralelos. Se redondea a puntos porcentuales enteros, como Topacio.
- Escoba: `astral.pm0..11` (centesimas de %) en `asw_pay`, antes de comprobar saldo;
  tambien ManaAbilityActivateEvent para las habilidades propias de AuraSkills.
- Frondoso: `astral.pr0..11` en la curacion fuera de pelea existente; Fotosintesis por
  tarea de 1 segundo, solo cura cada cinco segundos. Bonus de Sabana en XpGainEvent de dia.
- Dano general/flechas/magia: eventos Bukkit PvE, sin efectos de pocion en el dueno.
  Habilidades no infligen daño a jugadores ni mascotas/NPC. Explosiones no rompen bloques,
  maximo ocho objetivos, daño limitado a 20% vida de origen; Detonacion tambien a 3 golpes
  base del dueno para que un jefe de vida enorme no limpie una sala entera. No encadena explosiones.
- Atributos por nivel x rareza 1/1.5/2/3; daño/vida/magia/flechas tienen tope +15% cada uno.
  La tabla define valores nativos al 100: no se multiplica dos veces por rareza. Brujita
  conserva +20% mana: el tope del plan afecta daño y vida, no mana.
- Primera habilidad al 1, segunda al 25, tercera al 50. Nube y Branquias llegan al 100%
  al nivel 100: antes reducen proporcionalmente caída/consumo de aire. Renacer 10 a 4 min.
- Persistencia YAML atomica por UUID; transferencias con diario recuperable al reconectar.
  XP se guarda cada 30 segundos, al subir, transferir, salir y apagar. Un corte abrupto
  puede perder hasta 30 s de XP; transferencias se reconcilian por UUID sin duplicar.
  Recargas por jugador, persistidas: cambiar de mascota/objeto no reinicia el rescate.
- Rescate/reduccion se registran en MONITOR despues de la carga de Skript, porque
  gameplay.py repone el da?o de MythicMobs en esa prioridad. Si se recarga el script
  principal de gameplay, reiniciar para mantener ese orden; las recargas de los cuatro
  scripts del manifest no cambian ese handler. Probar con los jefes remotos antes de abrir.

## Ritmo de niveles y probabilidades (sin encarecer)

Curva numerica comun de [NEU pets.json](https://raw.githubusercontent.com/NotEnoughUpdates/NotEnoughUpdates-REPO/master/constants/pets.json),
primeros 99 pasos; factores propios del plan, no offsets de rareza de Hypixel.
'''
    for rarity,factor in [('Comun',1),('Rara',1.6),('Epica',2.7),('Legendaria',4.5)]:
        text+=f'- {rarity}: {sum(CURVA)*factor:,.1f} XP mascota total; {25*factor:g} h con referencia de 1 XP Aura/s de su tipo.\n'
    text+=f'''
Multiplicador inicial = {sum(CURVA)}/(25*3600) = {sum(CURVA)/(25*3600):.8f}.
Las fuentes locales de AuraSkills dan piedra 0.2, carbon 1.0, hierro 1.8 XP/bloque.
Referencia explicita: 5 piedras/s o 1 carbon/s equivalen a 1 XP Aura/s (sin bonificaciones).
Esto es un escenario de calibracion, NO una medicion de 25 h de jugadores reales.
Legendaria resulta 112.5 h (aproxima 110 h). Falta medir XP Aura/min en remoto,
por actividad, y ajustar: multiplicador nuevo = {sum(CURVA)}/(25*3600*XP_Aura_por_segundo).
Otros tipos tardan x(1/0.33). No cambiar fuentes de XP globales ni prometer las horas
sin medir densidad de minas, equipo, pausas y multiplicadores reales.

Monturas por rareza: Basura 55%, Comun 20%, Poco comun 10%, Rara 11%, Epica 3.5%,
Legendaria 0.5%. Con suerte: 51.16279/18.60465/9.30233/15.34884/4.88372/0.69767%.
Garantia: 87.5% Epica, 12.5% Legendaria. Dentro de cada rareza se conservan los pesos.

Probabilidad individual de cada mascota por tirada normal (antes de garantia):
'''
    rewards=mount_rewards();sums={r:sum(w for rr,w,*_ in rewards if rr==r) for r in GACHAS['gacha_monturas']['rarity_weight']}
    for r,w,name,cmds in rewards:
        if cmds[0].startswith('mascotaadmin premio '):text+=f'- {name}: {GACHAS["gacha_monturas"]["rarity_weight"][r]*w/sums[r]:.6f}%.\n'
    text+='''
## Verificaciones locales

- Compilacion Java 25 contra los JAR locales de Paper 26.1.2, AuraSkills y MythicMobs.
- Ensayo Paper con dos clientes reales de protocolo: migracion unica Nv23/XP0,
  guardar/sacar, PDC, niveles, tipo de XP 100/33, modificadores, limpieza,
  Fenix/cooldown, inmunidad, mineral doble, interruptores privado/publico.
- CrazyAuctions 26.1.2-f6e007a: vender, abrir listado, confirmar compra con otra
  cuenta; conserva UUID, nivel 37 y lore. Se uso el ajuste de sonido ya presente en traducciones.py.
- Reinicio local: persisten niveles y se recupera un deposito con diario pendiente
  sin dejar la copia del inventario.
- 4 contratos nuevos de catalogo/curva/aislamiento/entrega; 3 pruebas existentes de mascotas.
- Pendientes: cliente grafico con los modelos/arte instalados, consola del servidor remoto,
  ritmo real de XP por actividad y prueba del dueno en su sala. No son despliegues verificados.

## Discord (borrador, NO publicar hasta abrir)

Las mascotas ahora te acompañan con atributos y habilidades propias. Entrenalas hasta
nivel 100 con tus actividades favoritas y desbloquea mejoras al 25 y al 50. Podes
guardarlas en /mascotas o sacarlas como objeto para intercambiarlas y venderlas en
Subastas con todo su nivel. Tu coleccion anterior conserva los niveles que ya ganaste.
'''
    path=ROOT/'build/deploy/mascotas-hypixel-07-12.md';path.parent.mkdir(parents=True,exist_ok=True);path.write_text(text,encoding='utf8')
    print(path)

if __name__=='__main__':main()
