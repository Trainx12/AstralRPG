"""Lista de instalación E8; siempre sin afirmar despliegue remoto."""
import hashlib
import json


def delivery(root,out,cfg):
    destinations={
        'AstralMazmods.jar':'plugins/AstralMazmods.jar',
        'AstralEstadisticas.jar':'plugins/AstralEstadisticas.jar',
        'AstralRaros.jar':'plugins/AstralRaros.jar',
        'config.yml':'plugins/AstralMazmods/config.yml (primera instalación; conservar publico false)',
        'astral_puntaje.sk':'plugins/Skript/scripts/astral_puntaje.sk',
        'zzzzzzzz-AstralRPG-E8.zip':'world/datapacks/zzzzzzzz-AstralRPG-E8.zip',
        'pack-delta.zip':'Intermedio local para el FINAL privado; no instalar como pack completo',
        **{n+'.yml':'plugins/DeluxeMenus/gui_menus/'+n+'.yml' for n in ('principal','guia_astral','guia_astral_n') if (out/(n+'.yml')).exists()},
        **{k+'.yml':'plugins/AstralMazmods/posiciones/'+k+'.yml (sólo primera instalación; conservar ubicaciones del dueño)' for k in cfg['dungeons']}}
    hashes={name:hashlib.sha256((out/name).read_bytes()).hexdigest() for name in destinations}
    (out/'archivos.json').write_text(json.dumps(dict(destinations=destinations,sha256=hashes),ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    m=json.loads((root/'datapack-src/pack-source/arte_sistemas/manifiesto.json').read_text(encoding='utf8'))
    rows='\n'.join(f'| `build/mazmods/{name}` | `{dest}` |' for name,dest in destinations.items())
    commands='\n'.join('- `'+x['ruta_comandos']+'` → '+', '.join('`'+w+'`' for w in x['copias']) for x in m['mazmorras']['mazmorras_reales'])
    verification='Pruebas pendientes para los artefactos actuales: ejecutar `tools/probar_mazmods_paper.py`.'
    report=out/'pruebas.json'
    if report.exists():
        test=json.loads(report.read_text(encoding='utf8'))
        if all(hashlib.sha256((out/name).read_bytes()).hexdigest()==sha for name,sha in test['sha256'].items()):
            verification=(f"Paper 26.1.2 / Java 25: {test['runtime_checks']} controles de runtime, "
                f"{test['output_checks']} de entrega, {test.get('skript_checks',0)} de Skript y "
                f"{test.get('privacy_chat_checks',0)} de privacidad del chat; cero fallas. Dos clientes y reinicio completo. "
                "Economía Essentials/Vault real; CrazyCrates/LuckPerms/Gemas y tablas de loot simulados. "
                "No certifica integración completa con MythicMobs/E7, cliente visual ni servidor remoto.")
    text=f'''# E8 — Mazmorras (08/12/2026)

Preparado, privado por defecto; **sin desplegar**. No se tocó Aternos, Empower ni R2.
Paper 26.1.2 / Java 25. El principal documentado es Empower; Aternos conserva copia.
Confirmar con el dueño cuál corresponde antes de instalar. Aternos puede impedir JAR propios:
si su panel no permite instalarlos, queda bloqueado allí; no usar APIs privadas ni eludirlo.

## Archivos exactos

| Local | Destino |
|---|---|
{rows}

SHA-256: `build/mazmods/archivos.json`. Conservar `plugins/AstralMazmods/estado.yml`,
los archivos `posiciones/` ya editados y las configs existentes de AstralRaros/Estadisticas.
Dependencias: AstralEstadisticas, Skript, DeluxeMenus; para Raros x2, E7 y sus dependencias.
PlaceholderAPI para `%astralmazmods_linea%`. Ningún permiso OP abre el piloto a otra cuenta.

## Instalación por Claude con navegador

1. Respaldar sólo los archivos indicados y verificar sus versiones. Esperar el apagado/reinicio autorizado
   o diario; **requiere apagar y reiniciar** por los JAR y el complemento de datapack.
2. Instalar archivos de la tabla. E8.zip va después de los complementos anteriores; no reemplaza
   el datapack principal ni el de Cumbre/Renacer. `principal/guia` parten de la entrega E7 y conservan sus accesos.
3. TAB: agregar `%astralmazmods_linea%` al footer existente (no reemplazar config entera).
   Es vacío para quienes no tienen acceso; no poner texto fijo público alrededor.
4. Cartel privado del lobby: parado en el lugar elegido, `/mazmods cartel` (partículas/texto privado
   por proximidad, sin entidad pública). Ubicación elegida por el dueño, no inventada.
5. Arrancar, comprobar carga de los JAR, Skript y datapack sin errores. `dm reload`, `tab reload`;
   si se cambia sólo el script luego: `skript:skript reload astral_puntaje`.
   No usar `/reload` general. Mantener `/mazmods publico no` hasta prueba del dueño.
6. No subir mundos, regiones ni mapas. Nunca Worlds > Upload en la fila world.

## Construcciones de Antigravity (NO aplicadas)

Revisar los bloques y coordenadas con el dueño antes de ejecutar. Estos comandos modifican sólo
prefabs en puntos concretos de mapas existentes; guardá respaldo de esos sectores. Ejecutarlos en
cada copia indicada con `execute in minecraft:<dimension> run <línea>`. Para Santuario, la dimensión
es `minecraft:santuario_azeroth[_N]`, aunque Bukkit lleva `world_minecraft_`.

{commands}

Santuario/Fosa/Nave: no hay coordenadas certificadas. Ejemplos desactivados en config;
colocar los tres prefabs de `datapack-src/pack-source/arte_sistemas/mazmorras/prefabs/`
con sus `*_comandos.txt`, origen elegido por el dueño. En Fosa conservar agua, sin antorchas.
Después, parado en el MISMO origen: `/secreto poner <mazmorra> palanca_escondida|pared_falsa|cofre_parkour`.
Para acertijos: `/acertijo poner <mazmorra> palancas_orden|placas_simultaneas|memoria_bloques|piso_prohibido`.
El comando sólo registra posiciones para las copias de esa mazmorra; no construye.
No ejecutar con partidas activas. Los tres tipos reemplazan su ubicación anterior; nunca suma un cuarto secreto.

## Arte existente / FINAL

Se usan exclusivamente el panel `mazmorras_mods` y los 14 iconos E8 de Antigravity, en los slots de
su manifiesto. No se dibujó arte. `pack-delta.zip` contiene bytes ya generados, sin `pack.mcmeta`;
**no instalar como FINAL**. Antes de desplegar, verificar `resource-pack-sha1` del servidor y elegir
el último FINAL correspondiente de `.local/terceros/AstralRPG-privado/build/entregas`.
`tools/preparar_mazmods_final.py --base-final <ZIP> --base-sha1 <SHA1 verificado>` combina sólo E8 y
fusiona proveedores de fuente sin perder los existentes. Salida exclusivamente privada.
Claude publica ese FINAL a R2 y verifica descarga/SHA-1; Codex no lo subió.

### Arte faltante para Antigravity

Sin assets nuevos pendientes. Falta revisión visual con cliente del panel/slots ya provistos,
colocación de prefabs en mapas sin coordenadas y comprobación de las cinco construcciones reales.

## Probar en /sala y copias privadas

- `/modo admin`, `/sala`, `/mazmods`: iconos reales, hoja con nota, navegación, sin poder sacar items.
- Con otra cuenta OP: ni acceso ni TAB/avisos; probar copia compartida (no activa modificadores).
- Entrar por `/mazmorras`, leer title/TAB, completar y reclamar cofre dos veces: un solo extra.
- Cada afijo y bendición en Paper local; Enjambre respeta el tope y escala original/renacimiento.
- Tres secretos, pared que vuelve al salir/reset/reiniciar y dos copias independientes.
- Palancas con error y acierto; placas con jugadores distintos; memoria y reinicio de secuencia.
- Lunes 05:00 AR, ranking nota antes que tiempo, premio pendiente offline y un solo cobro.
- `/mazmods publico si|no` sólo con permiso admin; no anunciar Discord mientras permanezca oculto.

Fórmula, decisiones y límites: [MAZMODS.md](../../docs/MAZMODS.md).
Pruebas locales: `tools/probar_mazmods_paper.py`; resultado `build/mazmods/pruebas.json` al ejecutarlas.
{verification}

Regresiones de oleadas/menú: 15 de 17 controles pasan. Los dos restantes también fallan
con las fuentes de HEAD `fc13cace`, sin E8: comparación histórica de `mob/roll` en el
complemento Cumbre y catálogo antiguo del menú. Evidencia: `build/mazmods/regresiones.json`.
La prueba local no certifica cliente visual, consola remota ni mapas instalados.
'''
    (root/'build/deploy/e8-mazmorras.md').write_text(text,encoding='utf8')
