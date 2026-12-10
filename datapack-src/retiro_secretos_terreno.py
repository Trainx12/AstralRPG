"""Reconstrucción acotada de E8. Lee mapas privados; nunca copia regiones.

El historial es la fuente de las huellas, no una caja elegida a mano. Los mapas
anteriores a E8 son la fuente del bloque de destino. Fallar si falta un chunk.
"""
from collections import defaultdict, Counter
from pathlib import Path
import hashlib
import json
import re
import subprocess

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'build/mazmods'
ART = 'datapack-src/pack-source/arte_sistemas/mazmorras'
REVISIONS = ('fc13cace', '0b49d46e')
WORLDS = dict(mina='mina', bosque='bosque', tumba='tumba',
              cumbre='cumbre_hielo', forja='forja_volcano')
PLACEMENT = re.compile(r'^execute in minecraft:\S+ run setblock (-?\d+) (-?\d+) (-?\d+) (minecraft:\S+)$')


def git_file(rev, path):
    return subprocess.check_output(['git', 'show', f'{rev}:{path}'], cwd=ROOT).decode('utf8')


class Original:
    def __init__(self, world):
        import mapas
        self.mapas = mapas
        self.world = world
        self.chunks = {}
        self.regions = {}

    def get(self, pos):
        x, y, z = pos
        cx, cz = x >> 4, z >> 4
        rx, rz = cx >> 5, cz >> 5
        if (rx, rz) not in self.regions:
            path = ROOT / f'.local/mapas/server/{self.world}/region/r.{rx}.{rz}.mca'
            raw = path.read_bytes()  # No convertir región ausente en aire.
            self.regions[rx, rz] = hashlib.sha256(raw).hexdigest()
            for chunk in self.mapas.chunk_records(raw):
                self.chunks[chunk['xPos'], chunk['zPos']] = chunk
        if (cx, cz) not in self.chunks:
            raise ValueError(f'Falta chunk original: {self.world} {cx} {cz}')
        chunk = self.chunks[cx, cz]
        for section in chunk.get('sections', chunk.get('Sections', [])):
            if section['Y'] != y // 16:
                continue
            state = section.get('block_states', {})
            palette = state.get('palette', section.get('Palette', []))
            if not palette:
                return 'minecraft:air'
            packed = state.get('data', section.get('BlockStates', []))
            index = (y % 16)*256 + (z & 15)*16 + (x & 15)
            entry = palette[self.mapas.packed(packed, index, max(4,(len(palette)-1).bit_length())) if len(palette)>1 else 0]
            properties = entry.get('Properties', {})
            return entry['Name'] + ('[' + ','.join(f'{k}={v}' for k,v in sorted(properties.items())) + ']' if properties else '')
        return 'minecraft:air'


def material(state):
    return state.split('[', 1)[0]


def inventory():
    result = []
    for key, world in WORLDS.items():
        variants = defaultdict(set)
        walls = set()
        for rev in REVISIONS:
            for line in git_file(rev, f'{ART}/{key}_comandos.txt').splitlines():
                m = PLACEMENT.fullmatch(line)
                if m:
                    x, y, z, state = m.groups()
                    variants[int(x), int(y), int(z)].add(material(state))
            meta = json.loads(git_file(rev, f'{ART}/{key}.json'))
            for secret in meta['secretos']:
                walls.update(map(tuple, secret.get('pared_bloques', [])))
        original = Original(world)
        rows = []
        for pos, states in sorted(variants.items()):
            target = original.get(pos)
            # El runtime podía abrir paredes; el retiro 1 ya quitó mecanismos.
            if pos in walls or any(any(t in s for t in ('chest', 'lever', 'button', 'pressure_plate', 'sign')) for s in states):
                states.add('minecraft:air')
            rows.append(dict(pos=list(pos), expected=sorted(states), target=target))
        result.append(dict(id=key, world=world, copies=[world] + [f'{world}_{i}' for i in range(2, 7)],
                           regions={f'r.{rx}.{rz}.mca': sha for (rx, rz), sha in sorted(original.regions.items())},
                           blocks=rows))
    return result


def entity_commands(world, bounds, tag, types=('item_display', 'text_display', 'interaction', 'marker')):
    lo, hi = bounds
    x, y, z = lo
    dx, dy, dz = [hi[i] - lo[i] for i in range(3)]
    return [f'execute in minecraft:{world} run minecraft:kill @e[type=minecraft:{typ},tag={tag},x={x},y={y},z={z},dx={dx},dy={dy},dz={dz}]' for typ in types]


def commands(data):
    lines = ['# Retiro 2: respaldo previo, mazmorras vacías, AstralMazmods actualizado y reiniciado.',
             '# Consola sin /. Ejecutar por bloques de chunk, dejando al menos 1 tick tras forceload add.',
             '# No ejecutar las antiguas colocaciones. No sustituye mundos.',
             '# Cada destino procede del mapa local anterior a E8; sólo cambia materiales conocidos.',
             '# Las entidades efímeras sin tag exclusivo desaparecen al apagar; no matar astral.sincombate.']
    for dungeon in data:
        chunks = defaultdict(list)
        for row in dungeon['blocks']:
            x, y, z = row['pos']
            chunks[x >> 4, z >> 4].append(row)
        for world in dungeon['copies']:
            for (cx, cz), rows in sorted(chunks.items()):
                x0, z0 = cx * 16, cz * 16
                lines += [f'# {world}: chunk {cx},{cz}', f'execute in minecraft:{world} run forceload add {x0} {z0}']
                # Piso/sólidos antes del aire: nunca retirar el soporte primero.
                for row in sorted(rows, key=lambda r: (material(r['target']) in ('minecraft:air', 'minecraft:cave_air', 'minecraft:void_air'), r['pos'][1])):
                    xyz = ' '.join(map(str, row['pos']))
                    for state in row['expected']:
                        if state == row['target']:
                            continue
                        lines.append(f'execute in minecraft:{world} if block {xyz} {state} run setblock {xyz} {row["target"]}')
                lines.append(f'execute in minecraft:{world} run forceload remove {x0} {z0}')
    # Tres hologramas históricos: cajas de 3x3x3, en todos los clones posibles.
    for base, tag, pos in [('forja', 'astral.acertijo.forja', (1530, 228, 1910)),
                            ('exp_santuario', 'astral.acertijo.santuario', (33, 111, -40)),
                            ('oceano', 'astral.acertijo.oceano', (-3, 24, 11))]:
        x, y, z = pos
        for world in [base] + [f'{base}_{i}' for i in range(2, 7)]:
            lines.append(f'execute in minecraft:{world} run forceload add {x-1} {z-1} {x+1} {z+1}')
            lines.extend(entity_commands(world, ([x-1,y-1,z-1], [x+1,y+1,z+1]), tag, types=('text_display',)))
            lines.append(f'execute in minecraft:{world} run forceload remove {x-1} {z-1} {x+1} {z+1}')
    return '\n'.join(lines) + '\n'


def delivery(data):
    lines = ['# Retiro completo del terreno E8 — pendiente de instalación', '',
             'Fuentes de colocación: fc13cace y 0b49d46e (ambas versiones).',
             'Sólo se restauran coordenadas escritas por esas versiones; no se usa relleno supuesto.',
             'Destino: bloques originales de .local/mapas/server, anteriores a E8. Los mapas no se publican.', '',
             '| Mazmorra | Coordenadas por copia | Copias | Estado final |', '|---|---:|---:|---|']
    for d in data:
        counts = Counter(material(r['target']) for r in d['blocks'])
        desc = ', '.join(f'{v} {k.removeprefix("minecraft:")}' for k,v in counts.most_common())
        lines.append(f'| {d["world"]} | {len(d["blocks"])} | 6 | {desc} |')
    lines += ['', 'Se retiran nichos, cámaras, cornisas, pisos, pilares, muretes, escaleras, lámparas y mecanismos.',
              'La pared falsa y la cámara vuelven al mapa original, incluidos los huecos excavados.', '',
              '## Orden de instalación', '',
              '1. Respaldar los archivos afectados y los mundos; bloquear entradas. Inspeccionar config.yml, los ocho YAML de posiciones y estado.yml ANTES de instalar el JAR: si hay posiciones adicionales, conservarlas y preparar su retiro antes de borrar datos.',
              '2. Con servidor apagado: build/mazmods/AstralMazmods.jar → plugins/AstralMazmods.jar.',
              '3. build/mazmods/config.yml → plugins/AstralMazmods/config.yml (conservar publico/sign si fueron personalizados).',
              '4. Eliminar configs obsoletas plugins/AstralMazmods/{mina,bosque,tumba,cumbre,forja,fosa,nave,santuario}.yml tras respaldarlas fuera del repo.',
              '5. build/secretos/astral_secretos.sk → plugins/Skript/scripts/astral_secretos.sk.',
              '6. Conservar la instalación del retiro anterior (build/deploy/arreglos-10-12.md). Arrancar; revisar consola.',
              '7. Ejecutar retirar-secretos.txt y después retirar-secretos-2.txt, sin partidas. Son entradas de consola, no archivos para subir a un plugin.',
              '8. Procesar cada chunk tras su carga (al menos un tick entre add y mutaciones). No pegar todo en el mismo tick.',
              '9. Revisar las cinco mazmorras y sus copias con cliente; confirmar paredes cerradas y pisos originales.', '',
              'Requiere apagado y reinicio por el JAR; no usar /reload. Skript también se puede recargar con `skript reload astral_secretos`.',
              'Sin R2, pack de texturas ni Discord en esta tarea. No usar Worlds > Upload ni reemplazar regiones.', '',
              '## Límites que requieren evidencia remota', '',
              'Los prefabs relativos podían colocarse manualmente en cualquier sitio. Git no guarda esas posiciones;',
              'antes de borrar las configs remotas, inspeccionarlas y contrastar con los cinco registros versionados.',
              'Si contienen colocaciones adicionales, guardar esas posiciones y el diario walls de estado.yml:',
              'no se pueden restaurar sin ese registro o una copia previa del lugar. No inventar coordenadas.',
              'Los displays de AstralPuzzleDisplay eran no persistentes y sólo tenían astral.sincombate (compartido con Lore).',
              'El reinicio los retira sin matar entidades de otros sistemas. No existían objetivos de scoreboard exclusivos de secretos E8;',
              'las notas/afijos E8 y el progreso de las ruinas del Survival se conservan.',
              'No se encontraron spawns persistentes de interaction/marker de E8 ni tags exclusivos para esas entidades; no se inventan selectores de borrado.',
              'Hologramas: mundos/clones ausentes pueden responder dimensión desconocida; no crearlos para ejecutar el retiro.', '',
              'Discord, sólo cuando Claude verifique que está en vivo: “Retiramos las salas secretas y los acertijos de las mazmorras. Las notas S y S+ siguen dependiendo del combate y el tiempo.”', '']
    return '\n'.join(lines)


def generate():
    data = inventory()
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'retiro-terreno-inventario.json').write_text(json.dumps(dict(revisions=REVISIONS, dungeons=data), ensure_ascii=False, indent=2)+'\n', encoding='utf8')
    (OUT / 'retirar-secretos-2.txt').write_text(commands(data), encoding='utf8')
    (ROOT / 'build/deploy/retirar-secretos-2.md').write_text(delivery(data), encoding='utf8')
    print({d['id']:len(d['blocks']) for d in data})


def retire_exports():
    """Eliminar sólo salidas E8 conocidas, nunca mapas ni archivos privados."""
    paths = [ROOT/ART/f'{key}{suffix}' for key in WORLDS for suffix in ('.json', '_comandos.txt')]
    prefabs = ('palanca_escondida', 'pared_falsa', 'cofre_parkour', 'acertijo_palancas',
               'acertijo_placas', 'acertijo_memoria', 'acertijo_piso')
    paths += [ROOT/ART/'prefabs'/f'prefab_{key}{suffix}' for key in prefabs
              for suffix in ('.json', '.schem', '_comandos.txt')]
    paths += [ROOT/'build/models/acertijo_memoria.bbmodel',
              ROOT/'build/previews/arte-mazmorras-secretos.png',
              ROOT/'build/previews/arte-mazmorras-prefabs.png']
    for path in paths:
        path.resolve().relative_to(ROOT.resolve())
        path.unlink(missing_ok=True)
    manifest_path = ROOT/'datapack-src/pack-source/arte_sistemas/manifiesto.json'
    manifest = json.loads(manifest_path.read_text(encoding='utf8'))
    manifest['mazmorras'] = dict(mazmorras_reales=[], prefabs=[], mazmorras_sin_mapa_local=[])
    for key in ('mazmorras_con_secretos_reales', 'secretos_reales_totales', 'salas_acertijo_reales', 'prefabs_mazmorra', 'mazmorras_sin_mapa_local'):
        manifest['resumen'][key] = 0
    manifest['acertijos_display'] = [r for r in manifest['acertijos_display'] if r['id'] != 'acertijo_memoria']
    manifest['resumen']['acertijos_display'] = len(manifest['acertijos_display'])
    for key, value in manifest.items():
        if isinstance(value, list) and value and isinstance(value[0], str):
            manifest[key] = [v for v in value if 'arte-mazmorras-' not in v]
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2)+'\n', encoding='utf8')


if __name__ == '__main__':
    generate()
    retire_exports()
