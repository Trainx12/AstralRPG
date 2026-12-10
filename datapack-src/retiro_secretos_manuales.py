"""Retiro 3: posiciones admin respaldadas, prefabs históricos y ningún terreno supuesto.

La release mundos-2026-12-05 no existe al verificar el 10/12/2026. Esta entrega
implementa exclusivamente el retiro de piezas permitido cuando falta el original.
El inventario completo incluye el fill de aire, no sólo los setblock del prefab.
"""
from collections import defaultdict
from itertools import product
from pathlib import Path
import hashlib
import json
import re

from retiro_secretos_terreno import git_file, material

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / 'datapack-src/data/retiro-secretos-3-posiciones.json'
ART = 'datapack-src/pack-source/arte_sistemas/mazmorras/prefabs'
FILES = dict(palanca_escondida='palanca_escondida', pared_falsa='pared_falsa',
             cofre_parkour='cofre_parkour', memoria_bloques='acertijo_memoria',
             piso_prohibido='acertijo_piso', palancas_orden='acertijo_palancas')
SCOPES = dict(fosa=['fosa', 'fosa_2', 'fosa_3'], nave=['nave', 'nave_2', 'nave_3'],
              santuario=['santuario_azeroth'] + [f'santuario_azeroth_{i}' for i in range(2, 7)])


def piece(state):
    name = material(state).removeprefix('minecraft:')
    return name in ('lever', 'chest', 'trapped_chest') or name.endswith(('_button', '_pressure_plate', '_sign'))


def footprint(raw):
    """Simular exactamente fill/setblock relativos. Rechazar sintaxis desconocida."""
    blocks = {}
    for line in raw.splitlines():
        if not line.strip() or line.startswith('#'):
            continue
        tokens = line.split()
        if tokens[0] not in ('fill', 'setblock'):
            raise ValueError(f'Comando de prefab desconocido: {line}')
        count = 6 if tokens[0] == 'fill' else 3
        if len(tokens) != count + 2 or any(not re.fullmatch(r'~-?\d+', t) for t in tokens[1:1+count]):
            raise ValueError(line)
        coords = list(map(lambda t: int(t[1:]), tokens[1:1+count]))
        positions = [tuple(coords)] if count == 3 else product(*(range(coords[i], coords[i+3]+1) for i in range(3)))
        for pos in positions:
            blocks[pos] = tokens[-1]
    return blocks


def origin(entry, relative):
    offsets = set()
    for field in ('trigger', 'chest', 'start', 'walls', 'nodes', 'red'):
        absolute = entry.get(field, [])
        template = relative.get(field, [])
        if len(absolute) != len(template):
            raise ValueError(f'No coincide {field}: {entry}')
        if not absolute:
            continue
        pairs = zip(absolute, template) if isinstance(absolute[0], list) else [(absolute, template)]
        for a, b in pairs:
            offsets.add(tuple(a[i] - b[i] for i in range(3)))
    if len(offsets) != 1:
        raise ValueError(f'Origen contradictorio: {offsets}')
    return offsets.pop()


def inventory(source=None):
    source = source or json.loads(SOURCE.read_text(encoding='utf8'))
    data = []
    for key, positions in source['positions'].items():
        variants = defaultdict(set)
        placements = []
        for section in ('secrets', 'puzzles'):
            for ident, entry in positions[section].items():
                kind = entry['type']
                at = origin(entry, source['prefabs'][kind])
                path = f'{ART}/prefab_{FILES[kind]}_comandos.txt'
                raw = git_file(source['revision'], path)
                blocks = footprint(raw)
                placements.append(dict(id=ident, origin=list(at), source=path,
                                       source_sha256=hashlib.sha256(raw.encode()).hexdigest(),
                                       coordinates=len(blocks)))
                for pos, state in blocks.items():
                    absolute = tuple(pos[i] + at[i] for i in range(3))
                    variants[absolute].add(material(state))
        rows = [dict(pos=list(pos), expected=sorted(states),
                     action='remove_piece' if all(piece(s) for s in states) else 'pending_original')
                for pos, states in sorted(variants.items())]
        data.append(dict(id=key, dimensions=SCOPES[key], placements=placements, blocks=rows))
    return dict(revision=source['revision'], original_status='unavailable_release_not_found', dungeons=data)


def commands(data):
    lines = ['# Retiro 3: SOLO mecanismos; terreno pendiente por falta de respaldo original.',
             '# Consola sin /. No subir a plugins. Respaldar y bloquear partidas antes.',
             '# Requiere retiro previo de AstralMazSecrets y su reinicio ya completado.',
             '# Cada copia es candidata: el registro NO prueba que se haya pegado el prefab allí.',
             '# Inspeccionar cada copia antes. No crear dimensiones ausentes.',
             '# Al menos 1 tick entre forceload add y mutaciones; esperar carga efectiva.',
             '# No ejecutar esta tanda sobre chunks ya forzados: conservar su estado previo.']
    for dungeon in data['dungeons']:
        chunks = defaultdict(list)
        for row in dungeon['blocks']:
            if row['action'] == 'remove_piece':
                x, _, z = row['pos']
                chunks[x >> 4, z >> 4].append(row)
        for world in dungeon['dimensions']:
            for (cx, cz), rows in sorted(chunks.items()):
                x, z = cx*16, cz*16
                lines += [f'# {world}: chunk {cx},{cz}', f'execute in minecraft:{world} run forceload add {x} {z}']
                for row in rows:
                    xyz = ' '.join(map(str, row['pos']))
                    for state in row['expected']:
                        lines.append(f'execute in minecraft:{world} if block {xyz} {state} run setblock {xyz} minecraft:air')
                lines.append(f'execute in minecraft:{world} run forceload remove {x} {z}')
    return '\n'.join(lines) + '\n'


def delivery(data):
    lines = ['# Retiro 3 — preparado, sin ejecutar en el servidor', '',
             '## Evidencia y límite', '',
             'Respaldo local del 10/12: posiciones/fosa.yml, nave.yml y santuario.yml. Sólo se exportan',
             'sus coordenadas de secretos/acertijos; no datos de jugadores ni configuraciones privadas.',
             'estado.yml no contiene walls: no hay paredes abiertas adicionales registradas en ese respaldo.',
             'Los .bak-0812 están vacíos; esto no demuestra cuándo se colocaron físicamente los prefabs.', '',
             'Contradicción del plan: AstralMazSecrets.command sólo registraba posiciones para todas las copias;',
             'no escribía bloques ni clonaba prefabs. El origen se deduce verificando TODOS los triggers,',
             'paredes, nodos, cofres, inicio y rojos contra la plantilla respaldada.',
             'La huella candidata procede de los comandos de prefab anteriores a 7a65b1c8 (14792f32),',
             'incluido el fill inicial de aire. No demuestra que se haya pegado en cada copia.', '',
             'GitHub: sesión Trainx12 con acceso al repo privado verificada el 10/12/2026.',
             'La consulta de mundos-2026-12-05 devolvió release not found; la lista de releases está vacía.',
             'El árbol completo de main tampoco contiene esos archivos tar.gz/part-* ni regiones de estos mundos.',
             'No es un problema de credenciales. No se descargaron mapas ni se inventaron bloques originales.',
             'Por eso TODOS los mundos quedan con restauración de terreno pendiente; sólo se retiran palancas,',
             'cofres, botones, placas y carteles presentes en la huella y del material esperado.',
             'No se retiran pisos, paredes, lámparas, pilares ni nodos sólidos sin su original.', '',
             '## Archivos y alcance', '',
             '- build/mazmods/retirar-secretos-3.txt → consola de Empower, comandos sin /. No tiene destino en plugins.',
             '- build/mazmods/retiro-manuales-inventario.json → revisión local, no se sube al servidor.',
             '- build/deploy/retirar-secretos-3.md → instrucciones locales.', '',
             'El JSON enumera cada coordenada candidata (incluidos los huecos de fill), material esperado y acción.',
             'pending_original significa que NO existe comando para modificarla. dimensions enumera las copias',
             'a las que se aplica cada lista de coordenadas; remove_piece significa retiro condicional a aire.', '',
             '| Mazmorra | Coordenadas/copia | Piezas/copia | Pendientes/copia | Copias candidatas |',
             '|---|---:|---:|---:|---:|']
    for d in data['dungeons']:
        pieces = sum(r['action'] == 'remove_piece' for r in d['blocks'])
        lines.append(f'| {d["id"]} | {len(d["blocks"])} | {pieces} | {len(d["blocks"])-pieces} | {len(d["dimensions"])} |')
    lines += ['', '## Orígenes y dimensiones', '']
    for d in data['dungeons']:
        lines.append(f'- {d["id"]}: ' + ', '.join('minecraft:' + w for w in d['dimensions']) + '.')
        for p in d['placements']:
            lines.append(f'  - {p["id"]}: origen {p["origin"]}; huella {p["coordinates"]} coordenadas.')
    lines += ['', 'Santuario: instancias.py y docs/SERVIDOR.md identifican santuario_azeroth.._6 como dimensiones;',
              'Bukkit las llama world_minecraft_santuario_azeroth.._6. No usar ese prefijo en execute in.',
              'El config respaldado ya excluye Santuario de E8; posiciones/santuario.yml es un registro residual.',
              'Confirmar las copias realmente intervenidas con inspección remota antes de ejecutar sus secciones.', '',
              '## Ejecución por Claude (pendiente)', '',
              '1. Conservar respaldo de mundos, posiciones y estado. Cerrar entradas y confirmar que no hay partidas.',
              '2. Confirmar que el JAR del retiro anterior está instalado y el servidor reiniciado: no debe quedar',
              '   AstralMazSecrets restaurando paredes. No repetir cambios de JAR/config si ya se instalaron.',
              '3. Inspeccionar las huellas y copias, especialmente Santuario; una coincidencia de material no prueba autoría.',
              '4. Consultar `execute in minecraft:<mundo> run forceload query`. Si un chunk ya estaba forzado,',
              '   omitir su add/remove para conservarlo. Procesar sólo dimensiones existentes y comprobadas.',
              '5. Ejecutar retirar-secretos-3.txt por chunk: add, esperar carga efectiva (mínimo un tick),',
              '   condiciones/setblock, remove. No pegar todo en un mismo tick. Revisar errores de consola.',
              '6. Revisar con cliente cada copia intervenida; los sólidos y huecos seguirán pendientes.', '',
              'Esta tanda sólo usa comandos: no requiere apagar, reiniciar ni recargar por sí misma.',
              'Si falta instalar el JAR anterior, cumplir su apagado/reinicio antes de esta tanda. No usar /reload.',
              'No sustituir mundos, regiones ni Worlds > Upload. Sin R2 ni Discord. No se ejecutó nada remoto.', '',
              '## Completar la restauración', '',
              'Claude debe localizar/publicar la release privada correcta o proporcionar otra copia verificable anterior a E8.',
              'Descargar sólo fosa, nave y la carpeta que contiene las dimensiones santuario_azeroth afectadas',
              'a .local/mapas/server/<mundo>, nunca al repo público. Si hay originales distintos por copia, leer cada uno.',
              'Cruzar TODAS las filas pending_original con esos bloques, incluidos estados de bloque y huecos,',
              'antes de preparar una tanda adicional. No convertir pendientes a aire ni rellenar por paleta supuesta.', '']
    return '\n'.join(lines)


def generate():
    data = inventory()
    out = ROOT / 'build/mazmods'
    (out/'retiro-manuales-inventario.json').write_text(json.dumps(data, ensure_ascii=False, indent=2)+'\n', encoding='utf8')
    (out/'retirar-secretos-3.txt').write_text(commands(data), encoding='utf8')
    (ROOT/'build/deploy/retirar-secretos-3.md').write_text(delivery(data), encoding='utf8')
    print({d['id']: dict(coordinates=len(d['blocks']), pieces=sum(r['action']=='remove_piece' for r in d['blocks'])) for d in data['dungeons']})


if __name__ == '__main__':
    generate()
