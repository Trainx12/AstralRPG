"""Genera la única lista de instalación E1–E13 + arte, sin desplegar."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def generate():
    import sys
    sys.path.insert(0, str(ROOT / 'tools'))
    from preparar_expansion_final import MODEL_IDS, menus
    menus()
    rows = []

    def add(local, dest):
        path = ROOT / local
        if not path.is_file():
            raise FileNotFoundError(path)
        rows.append((local, dest, hashlib.sha256(path.read_bytes()).hexdigest()))

    # Una sola versión de cada plugin; E13 recompila las APIs acumuladas.
    for folder, names in [
        ('armaduras-nuevas', ['AstralSets', 'AstralColecciones', 'AstralRaros', 'AstralLore', 'AstralArmadurasNuevas']),
        ('pesca', ['AstralAccesorios', 'AstralPesca']),
        ('clanes', ['AstralClanes', 'AstralEstadisticas']),
        ('cazas', ['AstralCazas']), ('arbol-minero', ['AstralArbolMinero']),
        ('cocina', ['AstralCocina']), ('mazmods', ['AstralMazmods']),
        ('runtime', ['AstralEfectos'])]:
        for name in names:
            add(f'build/{folder}/{name}.jar', f'plugins/update/{name}.jar')
    # No superponer todas las variantes antiguas de menús/scripts.
    for name in ('principal', 'guia_astral'):
        add(f'build/expansion/{name}.yml', f'plugins/DeluxeMenus/gui_menus/{name}.yml')
    add('build/lore/misiones.yml', 'plugins/DeluxeMenus/gui_menus/misiones.yml')
    for folder, name in [('sets-armadura', 'astral_servicios'), ('colecciones', 'astral_colecciones'),
                         ('cazas', 'astral_rankings'), ('accesorios', 'astral_minas'),
                         ('clanes', 'astral_economia'), ('mazmods', 'astral_puntaje')]:
        add(f'build/{folder}/{name}.sk', f'plugins/Skript/scripts/{name}.sk')
    for folder, name in [('sets-armadura', 'zzzzz-AstralRPG-Sets.zip'),
                         ('mazmods', 'zzzzzzzz-AstralRPG-E8.zip')]:
        add(f'build/{folder}/{name}', f'world/datapacks/{name}')
    for folder, name, kind in [('cazas', 'cazas.yml', 'Mobs'), ('cazas', 'cazas-skills.yml', 'Skills'),
                               ('pesca', 'pesca.yml', 'Mobs'), ('pesca', 'pesca-skills.yml', 'Skills'),
                               ('lore', 'lore-skills.yml', 'Skills')]:
        add(f'build/{folder}/{name}', f'plugins/MythicMobs/{kind}/{name}')
    for ids in MODEL_IDS.values():
        for id in ids:
            add(f'build/models/{id}.bbmodel', f'plugins/BetterModel/models/{id}.bbmodel')
    # Las estructuras existentes se entregan como archivos, nunca como mundo entero.
    for folder in ('ruinas', 'mazmorras/prefabs'):
        for p in sorted((ROOT / 'datapack-src/pack-source/arte_sistemas' / folder).glob('*.schem')):
            add(p.relative_to(ROOT).as_posix(), 'plugins/WorldEdit/schematics/' + p.name)
    for folder, plugin in [('cazas', 'AstralCazas'), ('pesca', 'AstralPesca'), ('clanes', 'AstralClanes'),
                            ('lore', 'AstralLore'), ('mazmods', 'AstralMazmods'), ('armaduras-nuevas', 'AstralArmadurasNuevas')]:
        add(f'build/{folder}/config.yml', f'plugins/{plugin}/config.yml (sólo primera instalación)')
    for name in ('bosque', 'mina', 'tumba', 'cumbre', 'forja', 'santuario', 'fosa', 'nave'):
        add(f'build/mazmods/{name}.yml', f'plugins/AstralMazmods/posiciones/{name}.yml (sólo primera instalación)')
    manifest = [dict(local=a, destination=b, sha256=c) for a, b, c in rows]
    (ROOT / 'build/expansion/archivos.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + '\n', encoding='utf8')
    text = '''# Expansión completa E1–E15 + arte — entrega final

Todo OCULTO para ByTrainx; no desplegado, sin R2 ni Discord. Paper 26.1.2,
Java 25, BetterModel 3.6.0 y dependencias actuales (MythicMobs, Skript,
AuraSkills, Vault/Essentials, DeluxeMenus, PlaceholderAPI, TAB, LuckPerms).
E11/E12 fueron las tandas del puente que completaron E4/E5; E15 conecta el
combate sincronizado con animaciones, fases 66%/33%, enrage, `astralfx` privado,
iconos `lore_*` y displays `acertijo_*` sobre los plugins existentes (sin
agregar plugins nuevos). Guerra territorial y raid nueva siguen fuera de implementación.

Seguir esta única lista en orden; no instalar después JAR/menús de entregas
anteriores. Los cinco JAR de E13 y Accesorios de E5 incluyen las APIs acumuladas.

1. Con navegador, confirmar hosting y `resource-pack-sha1` actual del panel. El
   principal documentado es Empower; Aternos conserva copia. Respaldar sólo destinos
   afectados y datos/config de plugins. No sustituir mundos ni Worlds > Upload.
   Si Aternos no admite JAR propios, informar bloqueo del hosting sin eludirlo.
2. Preparar el FINAL privado con TODOS los deltas y los 17 modelos compilados:

   ```text
   python tools/preparar_expansion_final.py --base <FINAL-actual.zip> --sha1 <SHA1-del-panel> --out .local/terceros/AstralRPG-privado/build/entregas/expansion-final/FINAL.zip
   ```

   El combinador corrige las rutas históricas E2/E3 fuera del atlas copiando los
   mismos PNG a item/ y cambiando sólo referencias JSON (sin dibujar ni cambiar píxeles).
   El comando exige SHA correcto y salida nueva en `.local`, conserva las entradas
   ajenas, añade fuentes separadas y rechaza modelos ausentes. No usar el ZIP público
   ni un delta como pack completo. La base del candidato local y su SHA se detallan
   abajo; **confirmar en panel antes de considerarlo listo para instalar**.
   Claude publica el FINAL con `python tools/subir_pack_r2.py <FINAL.zip>`, verifica
   descarga pública/SHA-1 y anota el SHA FINAL para `server.properties`.
3. Instalar todos los JAR de la tabla en `plugins/update/` con sus mismos nombres
   actuales; Paper los mueve a `plugins/` en el siguiente arranque. En primera
   instalación poner los JAR nuevos directamente en `plugins/` durante el apagado
   (Paper sólo actualiza desde update los plugins ya presentes). No dejar duplicados.
   No copiar JAR de prueba. Si hay otro update pendiente, comparar y no sobreescribirlo.
4. Durante el apagado/reinicio diario o autorizado subir los demás archivos de la
   tabla. Requiere **apagado y reinicio completo** por JAR, datapack y SHA del pack.
   No reiniciar automáticamente ni activar reinicio por servidor vacío. Nunca /reload
   ni PlugMan. Poner `resource-pack-sha1=<SHA1-FINAL>` con el servidor apagado.
   Conservar `data.yml`, `estado.yml`, `players/`, journal, PDC, ubicaciones y configs
   existentes. Los catálogos iniciales de E1/E2/E3/E6/E7 están dentro de los JAR.
   En una prueba previa de E5, actualizar sólo `creatures.astral_tentaculo_errante.model`
   a `astral_tentaculo_errante`; no reemplazar el resto de config.
5. Menús: subir sólo los acumulados `build/expansion/`, más misiones de Lore. Comparar
   con cambios remotos posteriores y conservarlos. No regenerar desde menus.py sucio.
   TAB: usar el resumen de E6 en `build/cocina/tab.yml` sólo como referencia y añadirlo
   al formato real actual sin reemplazar la configuración completa. Clanes:
   `python tools/preparar_clanes_formatos.py --tab .local/remoto/TAB/groups.yml --nonchat .local/remoto/nonchat/config.yml --chat-path <ruta-YAML-del-formato> --out .local/expansion-formatos`, usando las copias actuales
   privadas y repitiendo --chat-path por canal público; añadir `%astralclan_tag%` sin perder
   LuckPerms, títulos ni Dueño. Conservar originales. Salidas exactas:
   `.local/expansion-formatos/groups.yml` → `plugins/TAB/groups.yml` y
   `.local/expansion-formatos/config.yml` → `plugins/nonchat/config.yml`;
   estos dos archivos requieren copias remotas actuales y no están preparados aquí.
6. Arrancar y revisar consola: 14 plugins Astral de esta tabla habilitados (13 de la
   expansión + `AstralEfectos` 1.6.0), sin errores
   de dependencias, eventos o Skript. `version <nombre>` por cada JAR de la tabla.
   Mantener estos interruptores (consola, uno por línea):

   ```text
   sets publico no
   ascender publico no
   colecciones publico no
   arbolminero publico no
   cocina publico no
   accesorios publico no
   raros publico no
   mazmods publico no
   clanes publico no
   lore publico no
   cazas publico no
   pesca publico no
   armadurasnuevas publico no
   ```

   Recargas de configuración después del reinicio: `mm reload`, `bettermodel reload`,
   `dm reload`, `papi reload`, `tab reload`; para los seis Skript de la tabla:
   `skript:skript reload <nombre-sin-.sk>`. Comprobar ausencia de errores después
   de cada comando; no usar recargas para instalar JAR nuevos.
   `datapack list enabled`: Sets debe cargar después de Stellarity-Compat,
   ForjarTodo y ReqArmadura; E8 después de Sets. Si hay lista explícita:
   `datapack enable "file/zzzzz-AstralRPG-Sets.zip" last` y después
   `datapack enable "file/zzzzzzzz-AstralRPG-E8.zip" last`, y reinicio autorizado.
   `papi parse ByTrainx %astralclan_tag%`. Otra cuenta OP no debe tener acceso.
7. En `/modo admin`, `/sala`, probar E1 conjuntos/ascender; E2 colecciones y Bestiario;
   E3 nodos/retroactivo; E4 contrato, Maestra, cuatro jefes y armas; E5 seis cañas,
   once criaturas (Tentáculo y Ahogado nuevo), agua/lava/Océano y Mareas;
   E6 comida/poción/buffs; E7 Bolsa, siete nombres/modelos y objetos viejos sin perder
   UUID; E8 modificadores, puntaje, secretos y puzzle individual; E9 banco/cofre,
   misiones y seis iconos; E10 páginas/ruinas/Cronista y Eco con `eco_astral`;
   E13 catálogo “Armaduras especiales”, 32 piezas, bonus y premios retroactivos.
   Probar muerte, reconexión y reinicio, inventario lleno y segunda cuenta OP excluida.
   Revisar escala y animación con cliente real; las pruebas de protocolo no la certifican.
8. Ubicaciones: Maestra según `docs/CAZAS.md`; los 40 marcadores, seis ruinas, dos NPC
   y arena de `docs/LORE.md` siguen a cargo del dueño. Pegar schematics sólo en terreno
   elegido/protegido, no importar mapas ni mundos; conservar las construcciones actuales.
   E8: registrar secretos/prefabs seguros siguiendo `docs/MAZMODS.md`, también por copia.
   No abrir público ni anunciar Discord hasta revisión visual y OK explícito del dueño.

## Archivos exactos (una sola versión por destino)

Los schematics de esta tabla son arte local preexistente conservado, **no publicado
por E14**. Comparar sus hashes locales antes de subir; no incluirlos en su commit.

| Local | Destino | SHA-256 |
|---|---|---|
'''
    text += '\n'.join(f'| `{a}` | `{b}` | `{c}` |' for a, b, c in rows) + '\n'
    receipt = ROOT / '.local/terceros/AstralRPG-privado/build/entregas/expansion-final/FINAL-e15.json'
    if not receipt.exists():
        receipt = ROOT / '.local/terceros/AstralRPG-privado/build/entregas/expansion-final/FINAL-atlas.json'
    text += '\n## Pack FINAL local\n\n'
    if receipt.exists():
        data = json.loads(receipt.read_text(encoding='utf8'))
        zip_rel = receipt.with_suffix('.zip').relative_to(ROOT).as_posix()
        text += f"Candidato privado: `{zip_rel}`.\nBase SHA-1 `{data['base_sha1']}`; FINAL SHA-1 `{data['final_sha1']}`.\nBase coincide con respaldo local de propiedades del 2/12, sin verificar vigencia remota.\nNo publicado en GitHub/R2 ni instalado. Si panel difiere, volver a combinar sobre\nel FINAL real y escribir otra salida nueva. No usar este SHA antes de confirmarlo.\n"
    else:
        text += 'Pendiente: confirmar SHA-1 remoto y ejecutar el combinador. No existe un FINAL certificado.\n'
    text += '\n## Pruebas locales de esta entrega\n\n'
    reports = {}
    for folder in ('cazas', 'pesca', 'clanes', 'lore', 'mazmods', 'armaduras-nuevas', 'accesorios'):
        p = ROOT / f'build/{folder}/pruebas.json'
        r = json.loads(p.read_text(encoding='utf8'))
        primary = dict(cazas='AstralCazas', pesca='AstralPesca', clanes='AstralClanes',
                       lore='AstralLore', mazmods='AstralMazmods', **{'armaduras-nuevas': 'AstralArmadurasNuevas'}, accesorios='AstralAccesorios')[folder]
        hashes = r['sha256'] if isinstance(r['sha256'], dict) else {primary + '.jar': r['sha256']}
        if r['failures'] or any(hashlib.sha256((p.parent / n).read_bytes()).hexdigest() != sha for n, sha in hashes.items()):
            raise ValueError('Pruebas faltantes o desactualizadas: ' + folder)
        reports[folder] = r
        text += f"- `{p.relative_to(ROOT).as_posix()}`: {r.get('runtime_checks')} runtime, {r.get('output_checks')} entrega, fallas {r.get('failures')}; cotejar hash con JAR.\n"
    (ROOT / 'build/expansion/pruebas.json').write_text(json.dumps(reports, ensure_ascii=False, indent=2) + '\n', encoding='utf8')
    text += '''
Sin acceso ni acciones remotas. Pendientes: confirmar base/hosting, R2, subida,
consola, ubicaciones y prueba visual del dueño. Arte, animaciones de los 17 modelos,
combate sincronizado E15 (jefes de caza, Leviatán, criaturas marinas, Tentáculo y Eco),
iconos `lore_*` y displays `acertijo_*` conectados y ocultos.
'''
    (ROOT / 'build/deploy/expansion-entrega-final.md').write_text(text, encoding='utf8')


if __name__ == '__main__':
    generate()
