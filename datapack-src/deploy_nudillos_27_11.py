"""Documentacion de la entrega aislada (no reutilizar binarios acumulados)."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def generate(manifest=None):
    manifest = manifest or json.loads((ROOT / 'build/nudillos-27-11/manifest.json').read_text('utf8'))
    lines = ['# Nudillos de Rubi +25% / Combate 16 — entrega aislada 27/11/2026', '',
        '**Preparado localmente. Sin commit, push ni despliegue remoto.**', '',
        'Bases instaladas verificadas por SHA-1: AstralDecor 1.24.9 '
        '`26ef423b847e69e0af632fc64be4b2ded173dc08`; datapack '
        '`b36ea13c58a5c1fd39d3259ab09ed83fd21f9753`.', '',
        'AstralDecor 1.24.10 conserva TODAS las clases de 1.24.9: solo cambia plugin.yml '
        'y el requisito de los nudillos en mesa.json (Combate 16). El chequeo de secundaria '
        'vive en AstralNudillos 1.0.0, plugin pequeño independiente que depende de AstralDecor '
        'y AuraSkills. Así no se recompila la clase grande ni se incorpora trabajo 1.25.x.', '',
        'El datapack modifica exclusivamente archivos de guantes_meteoro y su migración: '
        '+25%, Combate 16, conserva gemas, encantamientos y PDC ajenos; segunda pasada sin cambios. '
        'Furia III y todos los demás objetos mantienen los bytes de la base.', '',
        'Los tres menús parten de build/abrir-todo-27-11/gui_menus. La base todavía mostraba '
        '+2.000 y velocidad 2,2: solo el bloque de los nudillos se corrige a +25%, secundaria, '
        'velocidad sin modificación y Combate 16.', '',
        '| Archivo local | Destino remoto | SHA-256 |', '|---|---|---|']
    for n, row in manifest['files'].items():
        lines.append(f'| `build/nudillos-27-11/{n}` | `{row["destination"]}` | `{row["sha256"]}` |')
    lines += ['', '## Instalacion pendiente de Claude', '',
        'Confirmar servidor principal y bases antes de subir: la documentación identifica Empower '
        'como principal y Aternos como copia. Si las bases ya cambiaron, detener esta entrega y reconstruirla.',
        'Preparar AstralDecor.jar en /plugins/update/ para reemplazar el existente al próximo arranque. '
        'AstralNudillos es NUEVO: debe instalarse en /plugins/, no en update/ (no hay JAR anterior que actualizar).',
        'Coordinar el reinicio aprobado de las 05:00; no reiniciar anticipadamente ni activar reinicio por vacío.',
        'Con el servidor APAGADO, instalar el plugin nuevo y reemplazar exclusivamente '
        '/world/datapacks/AstralRPG-Items.zip. No dejar dos copias activas del datapack. '
        'Subir los tres YAML a sus destinos exactos y arrancar con Java 25.',
        'Reinicio completo obligatorio por ambos JAR y datapack. No usar /reload ni PlugMan. '
        'Si los menús se suben después del arranque, ejecutar `dm reload` desde consola '
        '(o `/dm reload` en juego). No requiere `skills reload`.',
        'No subir manifest.json, fuentes, reportes, logs ni archivos .local. '
        'No tocar R2 ni resource pack. Nunca sustituir mundos ni usar Worlds > Upload en world.', '',
        '## Verificacion remota pendiente', '',
        'Consola: confirmar AstralDecor 1.24.10 y AstralNudillos 1.0.0 habilitados, '
        'datapack cargado sin errores de funciones/modificadores. Confirmar que update/AstralDecor.jar '
        'fue aplicado. Comando de consola: `datapack list enabled`.',
        'En juego: Combate 15 bloquea con nudillos en secundaria; 16 permite; daño ×1,25 '
        'con arma principal. Probar nudillos nuevos, antiguos +10% y sin modificador; '
        'gemas y encantamientos conservados. Revisar Guía y fabricación en mesa con nivel 15/16.',
        'La prueba local con jugador simulado no certifica revisión visual ni consola remota.', '',
        'Al quedar en vivo, Claude debe anunciar en Discord: "Nudillos de Rubí: ahora aumentan '
        'un 25% el daño del arma desde la mano secundaria y requieren Combate 16. '
        'Los anteriores se actualizan conservando sus gemas y encantamientos."', '',
        '## Auditoria y reproduccion', '',
        '`datapack-src/deploy_nudillos_aislado_27_11.py --java <java25> --server .local/testsrv`',
        '`tools/probar_nudillos_paper.py --java <java25> --base .local/testsrv '
        '--work .local/nudillos-aislado-probe --decor build/nudillos-27-11/AstralDecor.jar '
        '--pack build/nudillos-27-11/AstralRPG-Items.zip --guard build/nudillos-27-11/AstralNudillos.jar --cycles 2`',
        'Ejecutar ambos con Python. Manifest con SHA-1/SHA-256, bases y lista completa de entradas cambiadas: '
        '`build/nudillos-27-11/manifest.json`.',
        f'Entradas intactas del datapack: {manifest["datapack_unchanged_entries"]}. '
        f'Entradas cambiadas: {len(manifest["datapack_changed"])}. '
        'La lista incluye variantes de mejora y fichas de los nudillos; las recetas y Forja '
        'que usan su loot table quedan intactas.',
        'No usar build/AstralRPG-Items.zip ni build/runtime/AstralDecor.jar para esta instalación: '
        'siguen siendo builds acumulados y se conservaron sin cambios.', '',
        'Resultado del ensayo local: ver `build/nudillos-27-11/verificacion.json` '
        '(se genera tras ejecutar el probe aislado).', '',
        'Commit/push: no realizados por instrucción expresa; no existe hash nuevo de esta tarea.', '']
    path = ROOT / 'build/deploy/nudillos-27-11.md'
    path.write_text('\n'.join(lines), encoding='utf8')
    print(path)


if __name__ == '__main__':
    generate()
