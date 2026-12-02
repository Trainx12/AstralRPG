"""Entrega aislada. Verifica los recibos locales de descarga, sin acceder a la red."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PRIVATE = ROOT / '.local/lag-02-12-arreglo'
FILES = [
    ('build/lag-02-12/zzzz-AstralRPG-Lag.zip', '/world/datapacks/zzzz-AstralRPG-Lag.zip'),
    ('build/stellarity/AstralStellarity-Compat.zip', '/world/datapacks/AstralStellarity-Compat.zip'),
    ('.local/incendium/AstralIncendium-Compat.zip', '/world/datapacks/AstralIncendium-Compat.zip'),
    ('build/runtime/AstralDecor.jar', '/plugins/update/AstralDecor.jar'),
]
BENCHMARK = [
    {'funcion': 'incendium', 'antes_ms': .5090, 'despues_ms': .4836},
    {'funcion': 'stellarity', 'antes_ms': .7290, 'despues_ms': .6802},
    {'funcion': 'kohara', 'antes_ms': .1196, 'despues_ms': .1052},
    {'funcion': 'loop/t20 propio', 'antes_ms': 2.8112, 'despues_ms': 2.8201},
]


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def generate():
    rows = []
    for local, remote in FILES:
        path = ROOT / local
        receipt = PRIVATE / 'verificado' / path.name
        rows.append({'local': local, 'remoto': remote, 'sha256': sha(path),
                     'subida_verificada': receipt.is_file() and sha(receipt) == sha(path)})
    verified = all(r['subida_verificada'] for r in rows)
    state = ('Subidos y descargados otra vez con SHA-256 coincidente; activacion pendiente del reinicio diario.'
             if verified else 'Preparados; subida o comprobacion remota pendiente.')
    out = ROOT / 'build/lag-parte3'
    out.mkdir(parents=True, exist_ok=True)
    (out / 'manifest.json').write_text(json.dumps({'estado': state, 'archivos': rows}, indent=2) + '\n', encoding='utf8')
    table = '\n'.join(f"| {r['local']} | `{r['remoto']}` | `{r['sha256']}` |" for r in rows)
    bench = '\n'.join(f"| {r['funcion']} | {r['antes_ms']:.4f} | {r['despues_ms']:.4f} | {100*(1-r['despues_ms']/r['antes_ms']):.1f}% |"
                      for r in BENCHMARK)
    text = f'''# Lag y monturas — parte 3, 02/12/2026

{state}

## Archivos exactos

| Local | Destino remoto | SHA-256 |
|---|---|---|
{table}

Incendium original y Compat son privados: no publicar `.local/incendium`.
No instalar el Items acumulado ni los artefactos de Bazar, economia, Minas,
renacimiento o tanda5a. No hay YAML nuevo de MythicMobs ni resource pack.
El JAR es AstralDecor **1.25.6**; conserva todos los recursos y clases anteriores
excepto monturas y la incorporacion del indice. `player/def` del Compat coincide
byte a byte con la version anterior: DefensaNivel mantiene su prioridad.

## Cambios y limites

Indice por eventos de altas/bajas de entidades, separado por tipo y dimension.
Un grupo sin candidatos no consulta entidades. Con un unico mundo candidato usa
un selector local `x=0` sin radio ni ordenamiento adicional. Con varios mundos
mantiene el selector original: dividirlo en muchos comandos fue mas caro en Paper.
El indice incluye chunks cargados sin jugadores y entidades transportadas; no
fuerza chunks. Si falta un grupo o el latido lleva mas de un tick vencido, usa
la consulta original. Se aplica a las fases compatibles de Kohara/Stellarity y
al descubrimiento propio de sangrado/remate/mobs de `loop/t20`.

Incendium descubre mobs/otras entidades y repara identificadores cada **2 ticks**:
la inicializacion puede esperar como maximo **1 tick (50 ms a 20 TPS)**. No cambia
el ritmo de mobs ya inicializados, escudos, congelamiento ni proyectiles. No se
modifican mobs, drops, loot tables ni funciones internas de los mecanismos.
Asura sigue cada 5 s y endstone conserva sus recompensas; no se agregaron topes
que cambien el juego. `player/def` y `loop/t5` no requieren alteraciones.

Monturas: `astral:mount_last_near` guarda el instante real en el PDC. Un plazo
vencido se comprueba al restaurar las entidades, antes de renovarlo por la llegada
de un jugador. Se mantienen cinco minutos y proximidad de 128 bloques; las
antiguas sin fecha reciben el plazo completo. Se protegen propietario nativo,
PDC Astral, modos/nombres, `astral.dueno`, mascotas/invocaciones, propietario o
padre Mythic, spawners y cualquier pasajero. Solo se retiran candidatas naturales
de `world`; no se descargan ni cargan chunks para buscarlas.

Tope: seis naturales sin adoptar por especie en un radio de 128 bloques; se
cancela solo el nuevo nacimiento NATURAL. Huevos y comandos no quedan limitados.
Las apariciones proceden de RandomSpawns REPLACE en `mobs/mythic.py`; `Despawn:
false` y `Tame:1b` explican la persistencia sin propietario. La cantidad por hora
no puede deducirse de probabilidades: depende de las apariciones vanilla y biomas.
No habia un contador historico verificable; esa tasa sigue pendiente de medir.

## Pruebas y medicion

46 comprobaciones aprobadas: 13 Python, 19 de datapacks y 14 de monturas.
Pruebas Python de parches, generacion y Stellarity. Ensayo local
Paper 26.1.2 / Java 25 con 78 mundos, incluidos objetos en mundos sin jugadores,
indice fresco/respaldo, inicializacion y congelamiento de Incendium dentro/fuera
del Nether, escudo en un mob, Dragonblade, dragon real y animacion de cristal
de End City. Las pruebas de monturas cubren propietarios, mascotas, pasajero,
tope natural y descarga real seguida del regreso del jugador.

Medianas de 500 pares alternados, tras 100 pares de calentamiento, misma JVM,
salida suprimida. Son costos de llamadas, **no MSPT ni TPS de produccion**.
Los perfiles reales posteriores al reinicio son necesarios para evaluar el lag.
La medicion no incluye el mantenimiento por eventos ni el latido del indice.
El bucle propio no mostro una mejora medible; las reducciones de terceros son
modestas (5%, 7% y 12%). No se obtuvo la reduccion fuerte buscada para todo el servidor.

| Funcion | Antes ms | Despues ms | Reduccion |
|---|---:|---:|---:|
{bench}

No se declara resuelto el lag completo. Siguen consultas globales cuando varias
dimensiones tienen candidatos o el selector depende del orden/contexto original.
La equivalencia del combate completo y la percepcion con cliente real requieren
revision posterior; no se simulo una pelea de jugadores en produccion.
La suite completa historica tiene fallos ajenos documentados en
`docs/RENDIMIENTO_DATAPACKS_02_12.md`; esta entrega valida el alcance afectado.
Los originales de pruebas, logs y copias remotas quedan privados.
Se consultaron 234 conteos en los 78 mundos (12:55-12:59 AR): no habia entidades
con `stellarity.item`, `stellarity.marker` ni `in.ticking_entity` en esos instantes.
Esto no demuestra que esos mecanismos solo existan en End/Nether ni que todas
las otras etiquetas estuvieran vacias; se conserva su portabilidad.

## Instalacion y comprobacion despues de las 05:00 del 03/12 (AR)

Se respaldaron los cuatro originales en `.local/lag-02-12-arreglo/antes/`.
**Subida bloqueada:** la revision automatica rechazo la escritura por API porque
la interpreto como una subida a Aternos por fuera del navegador, aunque esta
entrega apunta a la API oficial de Empower prevista en el plan. No se ejecuto
ninguna subida. El navegador tampoco esta disponible: el inventario informa
`The browser access host is unavailable`. Hace falta acceso al panel en navegador
o una aprobacion explicita para completar la subida oficial de Empower.
Los packs conservan nombres y destinos; el JAR se deja en `plugins/update` para
que Paper lo reemplace al arrancar. **No apagar, reiniciar ni recargar ahora**;
no ejecutar `mm reload`, `/reload`, `reiniciopendiente` ni cambiar la programacion.
La activacion requiere el reinicio diario ya existente; no se programo otro.
No sustituir mundos ni usar Worlds > Upload.

Despues del arranque:

1. `version AstralDecor`: debe mostrar 1.25.6. Descargar `/plugins/AstralDecor.jar`
   y comprobar el SHA-256 de la tabla; verificar que Paper consumio `plugins/update`.
2. `datapack list enabled`: conservar orden consultado: Items, originales,
   Stellarity-Compat; luego Incendium-Compat y Lag; DefensaNivel conserva su
   prioridad previa y Copias sigue al final. No deducir prioridad solo del nombre.
3. Revisar consola: ningun error nuevo de funciones, indexado o MythicMobs.
   Comparar `mm mobs listactive` y las lineas `Montura natural abandonada retirada`.
   Las 152 eran una instantanea anterior: todavia no se verifico cuantas quedan.
   No borrar todas por tipo: las adoptadas/protegidas deben permanecer.
4. Verificar montura propia y pasajero; una natural sin fecha espera el plazo
   completo. Las descargadas solo se revisan al volver a cargar, sin forzarlas.
5. `spark tps`, `spark health`, `spark gc`, `paper chunkinfo`; repetir perfiles
   comparables con y sin jugadores en el End. Probar objetos/cristales/dragon,
   efectos, Asura y fragmento de endstone con cliente real.

Reproduccion: `build.py` → `stellarity_balance.py` → `incendium_compat.py` →
`deploy_lag_02_12.py` → `build_runtime.py --mounts-only --jdk <bin-JDK25> --server
<Paper-local>` → ambos ensayos `tools/probar_lag_datapacks_paper.py` y
`tools/probar_monturas_lag_paper.py` → `deploy_lag_parte3.py`.

## Discord, texto preparado (publicar solo despues de verificar la activacion)

Estamos ajustando el servidor para reducir los tirones y evitar que se acumulen
monturas naturales abandonadas. Las monturas que ya tienen dueno o estan siendo
usadas se conservan. Los mobs, sus recompensas y las mecanicas del End y del
Nether siguen iguales.
'''
    (ROOT / 'build/deploy/lag-parte3.md').write_text(text, encoding='utf8')
    print(state)


if __name__ == '__main__':
    generate()
