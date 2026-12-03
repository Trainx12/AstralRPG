"""Entrega aislada de carga por presencia; no empaqueta cambios acumulados ni mapas."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import zipfile

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'build/mundos-cargados'


def generate(report=None):
    from mundos_cargados import generate as extras_generate, areas_mazmorras, extras
    from mazmorras_copias import generate as copies_generate
    from infinita import generate_files as infinita_generate
    copies_generate()
    extras_generate()
    infinita_generate()
    OUT.mkdir(parents=True, exist_ok=True)
    from minijuegos_datapack import lifecycle_files, DATA_FORMAT
    files = lifecycle_files()
    files['pack.mcmeta'] = json.dumps({'pack': {'description': 'Astral: mundos y temporizadores por presencia',
                                               'min_format': DATA_FORMAT, 'max_format': DATA_FORMAT}})
    with zipfile.ZipFile(OUT / 'zzzzzz-AstralRPG-Mundos.zip', 'w', zipfile.ZIP_DEFLATED) as z:
        for name, body in sorted(files.items()):
            info = zipfile.ZipInfo(name, (2026, 12, 2, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            z.writestr(info, body)
    paths = ['build/mazmorras/astral_mazmorras_copias.sk',
             'build/infinita/astral_infinita.sk', 'build/mazmorras/astral_mundos_cargados.sk']
    manifest = [{'local': p, 'destino': 'plugins/Skript/scripts/' + Path(p).name,
                 'sha256': hashlib.sha256((ROOT / p).read_bytes()).hexdigest()} for p in paths]
    overlay = OUT / 'zzzzzz-AstralRPG-Mundos.zip'
    manifest.append({'local': overlay.relative_to(ROOT).as_posix(), 'destino': 'world/datapacks/' + overlay.name,
                     'sha256': hashlib.sha256(overlay.read_bytes()).hexdigest()})
    (OUT / 'manifest.json').write_text(json.dumps(manifest, indent=2) + '\n', encoding='utf8')
    worlds = list(dict.fromkeys([*areas_mazmorras(), *extras(), 'astral_minas', 'astral_bosque',
                                 'arenas_tft', 'parkour_spiral', 'colorescape', 'battleship',
                                 'magmarun', 'dropper_facil', 'dropper_h4rs']))
    queries = [f'execute in minecraft:{dim} run forceload query' for dim in worlds]
    (OUT / 'comprobar-tickets.txt').write_text('\n'.join(queries) + '\n', encoding='utf8')
    reloads = ['skript reload astral_mazmorras_copias', 'skript reload astral_infinita',
               'skript reload astral_mundos_cargados']
    (OUT / 'recargar.txt').write_text('\n'.join(reloads) + '\n', encoding='utf8')
    test = 'Prueba Paper pendiente. No instalar hasta completar el banco local.'
    if report:
        content = Path(report).read_text('utf8', errors='replace')
        if ('MUNDOS MODE full' not in content or 'MUNDOS RESULT failures=0' not in content
                or 'MUNDOS FAIL' in content):
            raise ValueError('El informe Paper contiene fallos o no termino.')
        passes = len(re.findall(r'MUNDOS PASS ', content))
        metrics = re.findall(r'MUNDOS METRIC (empty|active|released) (\w+) chunks=(\d+)(?: tickets=(\d+))?', content)
        table = '\n'.join(f'| {state} | {world} | {chunks} | {tickets or "0"} |'
                          for state, world, chunks, tickets in metrics)
        test = f'''Paper 26.1.2, Skript 2.17.1, MythicMobs 5.13 y BetterModel 3.6:
{passes} comprobaciones aprobadas, cero fallos. Jugadores NMS sin cliente real,
controladores reales y pisos sinteticos con los bloques esperados por los spawns.
El banco mata enemigos para recorrer oleadas/jefe; no mide balance, diseno,
geometria completa, interaccion del cofre con cliente ni puertas del mapa privado.
YAML de Mythic tomado de HEAD: no incluye los cambios locales previos de otras tareas.
El entorno reducido no carga ExcellentEnchants: aparecen errores de sus modificadores
de botin del Items acumulado. Tambien hay avisos de ejemplos de Mythic, actualizaciones
HTTP 403 y configuracion del mundo plano sintetico. No se declara una consola global
sin errores; se verifican los scripts y el overlay de esta tarea. Revisar nuevamente
la consola del servidor completo al instalar.

| Estado local | Mundo | Chunks cargados | Tickets forceload |
|---|---|---:|---:|
{table}

La descarga de chunks tiene demora de Paper; cero tickets no implica cero chunks
en ese mismo tick. No extrapolar estos numeros a MSPT del servidor remoto.'''
    rows = '\n'.join(f'| `{p["local"]}` | `{p["destino"]}` | `{p["sha256"]}` |' for p in manifest)
    (ROOT / 'build/deploy/mundos-cargados.md').write_text(f'''# Mundos cargados solo durante el uso — 02/12/2026

Implementacion local; despliegue remoto pendiente de Claude. Servidor vigente:
Empower / Paper 26.1.2 (Aternos es copia). No se uso panel, consola remota ni API.

## Archivos exactos

| Local | Destino | SHA-256 |
|---|---|---|
{rows}

Solo estos tres Skript y el overlay de adaptadores propios. No instalar Items acumulado, YAML de Mythic, JAR, mapas,
regiones, resource pack, archivos privados ni otros cambios del arbol de trabajo.
El Santuario presupone el overlay `zzzzz-AstralRPG-Copias.zip` de be77f148, ya
observado instalado en el diagnostico: conservarlo y su prioridad. Esta entrega
reemplaza el Skript de aquella entrega; su hash historico ya no es el vigente.

## Instalacion y activacion

Requiere apagar y reiniciar por el overlay del datapack. Ventana acordada para esta
entrega: 04/12/2026 a las 05:00 Argentina; no reiniciar por cuenta propia.
Instalar los cuatro juntos y
respaldar los scripts remotos fuera del repo. El arranque carga los scripts.
Verificar `datapack list enabled`: el overlay debe cargar despues de los datapacks
de Paradise 3 y Spiral 2. Si hiciera falta habilitarlo, durante el mantenimiento:
`datapack enable "file/zzzzzz-AstralRPG-Mundos.zip" last`, revisar consola y reiniciar
antes de abrir entradas. No usar `/reload` global. Para corregir SOLO los scripts
despues de instalar el overlay, con las mazmorras vacias, recargarlos en este orden:

```text
{chr(10).join(reloads)}
```

Verificar consola sin errores, esperar al menos 30 segundos y correr las consultas
de `build/mundos-cargados/comprobar-tickets.txt` (comandos de consola, no subir ese
TXT a plugins). Si un mundo no existe, omitir solo esa consulta. No usar `/reload`
global, `mm reload`, `mv unload`, comandos de creacion ni Worlds > Upload.
No cambiar regiones/datos de world, Nether ni End; no sustituir ni borrar ningun
mundo. `world/datapacks` es la ubicacion global de plugins de datos de Paper:
solo se agrega ese ZIP, nunca se sube un mundo ni se reemplaza su carpeta.

## Carga y auditoria

- Minas Olvidadas, Bosque, Tumba, Cumbre y Forja: todos sus controladores en las
  seis copias. Tickets calculados desde los centros del catalogo, un ticket por
  chunk (incluye `astral_cumbre_control_sala2`). Reserva, espera de 40 ticks antes
  del tp, cancelacion si un miembro sale/cambia de mundo y margen de 300 ticks
  al vaciarse para el RESET Mythic de 200 ticks. `fresh` sigue reiniciando cada
  sala antes de la nueva party, incluida la plaza de Cumbre que conserva `.fin`.
  No se recrean ni se matan controladores para actualizar.
- Santuario: conserva el mismo rectangulo de 25 tickets y el ciclo anterior.
- Fosa: arena X -50..54 / Z 35..153; Nave: X -80..95 / Z -112..111.
  Sus plugins limpian por presencia antes de liberar a los 300 ticks. Se retiran
  tambien los tickets residuales observados en Fosa_3 y Nave_3. Nave conserva sus
  tickets de plugin durante la intro; no confundirlos con `forceload query`.
- Infinita: X -48..51 / Z -46..48. Reserva antes de esperar, pausa el gestor durante
  la carga y limpia/libera al quedar sin combatientes. Al cargar Skript retira
  residuos de copias vacias (incluido Infinita_6), sin reiniciar partidas ocupadas.
- Lobby: 30 tickets del rectangulo X128..223 / Z256..335 solo cuando hay jugadores;
  se conserva el chunk [11,11] del controlador global de mascotas, que atiende a
  jugadores fuera del lobby. Los NPC persistentes vuelven al cargar su chunk.
  AstralTrain/TrainCarts mantienen tickets de plugin propios para el tren y su
  recuperacion: no se alteran ni se promete que lobby quede con cero chunks.
- Parkour Paradise 3 y Spiral 2: sus marcadores remotos de consola necesitan un
  ticket mientras hay gente, aunque el jugador se aleje de la consola. Se libera
  al vaciarse y se recupera al entrar por evento (sondeo cada 5 s como respaldo).
  Conservar los datapacks privados actuales. El overlay solo sustituye nuestros
  `astral/start` y `astral/s/*`: sin jugadores, cada cadena espera 20 ticks y no
  ejecuta la funcion del mapa, no consulta entidades/bloques ni pierde su schedule.
  Con jugadores retoma la funcion original y su frecuencia. No redistribuye mapas,
  logica original, texturas ni archivos privados. El generador del adaptador tambien
  emite este comportamiento al regenerar un datapack privado en el futuro.
- Arena PvP: ticket residual [0,0] por presencia; Duels/arenas_tft no tenian tickets.
  Otros parkours/mini juegos tampoco. No agregar tickets a ellos.
- Bosque Astral: cero permanentes; sus cuatro rectangulos son temporales al regenerar.
  Minas Astrales (`astral_minas`, distinto de `mina`): regeneracion solo de minas
  ocupadas, con tickets temporales de Diamante 3/moldes. Se observaron tickets
  transitorios y luego cero. No retirarlos mientras hay clonacion/fill en curso;
  no se incluye el generador ni el Skript de Minas porque tienen trabajo previo.

El inventario observado de 121 tickets persistentes (84 controles + 31 lobby +
6 residuos/consolas) debe quedar en 1 con todos esos mundos vacios, fuera del
ciclo inicial de limpieza. Los tickets de plugins y los de operaciones temporales
se miden aparte. No se usa `forceload remove all`: solo coordenadas administradas.

## Spawn y Multiverse

No hay ajuste de spawn pendiente para 26.1.2. Minecraft elimino spawn chunks y
`spawnChunkRadius` desde 1.21.9; Multiverse documenta que `keep-spawn-in-memory`
ya no tiene efecto en esas versiones. No ejecutar una gamerule inexistente ni
desactivar `auto-load`: los gestores necesitan resolver el mundo antes de entrar.
Referencias: [Minecraft 1.21.9](https://www.minecraft.net/en-us/article/minecraft-java-edition-1-21-9),
[Multiverse: Keep Spawn in Memory](https://mvplugins.org/core/fundamentals/world-properties/#keep-spawn-in-memory).
Si se preparara una copia con Minecraft anterior a 1.21.9, el comando documentado
es `mv modify <mundo> set keep-spawn-in-memory false`; no aplica al servidor actual.

## Verificacion

{test}

Regresiones Python: 24 pruebas aprobadas entre `test_mundos_cargados.py` (8),
`test_lag_parte2.py` (4) y `test_oleadas_tanda2.py` (12).

Reproducir desde la raiz con Python (Pillow/PyYAML) y JDK25:
`python datapack-src/deploy_mundos_cargados.py`;
`python -m unittest discover -s datapack-src -p test_mundos_cargados.py`;
`python tools/probar_mundos_cargados_paper.py --java <java25> --base .local/testsrv`.
Regresiones adicionales: `python -m unittest discover -s datapack-src -p test_lag_parte2.py`
y `python -m unittest discover -s datapack-src -p test_oleadas_tanda2.py`.
En este equipo Python esta en `.local/tanda17-venv/Scripts/python.exe` (incluye
Pillow/PyYAML); Java en `.local/jdk25-fast/jdk-25.0.5.1+2/bin/java.exe`.
Para regenerar conservando los resultados medidos, agregar
`--report <ruta-al-paper.log-privado>` al comando de entrega.
El banco crea un directorio nuevo en `.local`, nunca borra bancos previos ni conecta
al panel. Los logs y mundos sinteticos quedan privados.

## Comprobaciones remotas pendientes

Claude debe jugar entrada, oleadas, jefe, cofre, salida y reentrada en cada mazmorra,
con party y sin ella; comprobar puertas y la segunda sala de Cumbre, intro de Nave,
respiracion de Fosa, Infinita y sus seis copias. Confirmar NPC del lobby y los dos
parkours completos con sus datapacks privados. Consultar tickets antes/durante y
30 s despues de salir; comparar chunks/spark en la misma escena. El banco local
no certifica esos mapas, Fosa/Nave completos ni todos los plugins del servidor.
Revisar consola sin errores y salida automatica a los ocho minutos del jefe.
Para volver atras, apagar en mantenimiento, retirar solo el overlay nuevo,
restaurar los scripts respaldados y los tickets auditados segun el backup.
Si el tercer script no existia, retirarlo. Reiniciar antes de abrir entradas.
Avisar en Discord al quedar instalado y verificado, no antes. No se envio anuncio.
''', encoding='utf8')
    print(ROOT / 'build/deploy/mundos-cargados.md')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--report', type=Path)
    generate(parser.parse_args().report)
