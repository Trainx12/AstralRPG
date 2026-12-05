"""Entrega aislada; no publica el ZIP principal que tenia cambios previos.

Despues de build.py y tanda5a.py --java ... --server ...:
python deploy_renacer_mazmorras.py
python deploy_renacer_mazmorras.py --menus-remotos <gui_menus descargados>
"""
import argparse
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import re
import zipfile
import yaml

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'build/renacer-mazmorras'
PACK = 'zzzzzz-AstralRPG-RenacerMazmorras.zip'
MENUS = [f'cofre_{k}' for k in ('bosque', 'mina', 'tumba', 'cumbre', 'forja', 'santuario', 'nave', 'fosa')] + ['infinita_tier', 'infinita_tier_alto']


def menu_patch(original, generated):
    """Conserva modelos, comandos y diseno remoto; solo agrega variantes de tier y sus prioridades."""
    result = deepcopy(original)
    result['items'] = {k: v for k, v in result['items'].items() if '_renacida' not in k}
    for iid, entry in generated['items'].items():
        if '_renacida' not in iid:
            continue
        base = iid.split('_renacida')[0]
        if base not in result['items']:
            raise ValueError('Falta item remoto: ' + base)
        result['items'][base]['priority'] = 2
        new = deepcopy(result['items'][base])
        new.update({key: deepcopy(entry[key]) for key in ('priority', 'display_name', 'lore', 'view_requirement')})
        result['items'][iid] = new
    return result


def gameplay_patch(original, functions):
    for name, body in functions.items():
        pattern = rf'(?m)^function {name}\([^\n]*\n(?:[ \t]+[^\n]*\n|\n)*'
        original, count = re.subn(pattern, lambda _: body, original)
        if count != 1:
            raise ValueError('Funcion ausente/duplicada en gameplay remoto: ' + name)
    return original


def generate(remote=None, gameplay_remote=None):
    import mazmorras_copias as M
    import mazmorras_puntaje as P
    import infinita as I
    import economia as E
    import gameplay as G
    import cofre_mazmorra as C
    import infinita_ui as U
    M.generate()
    P.generate()
    I.generate_files()
    (ROOT / 'build/economia/Skript/scripts/astral_economia.sk').write_text(E.skript(), encoding='utf8')
    (ROOT / 'build/gameplay/astral_gameplay.sk').write_text(G.script(), encoding='utf8')
    C.generate()
    U.write_menus()
    OUT.mkdir(parents=True, exist_ok=True)
    functions = {}
    for name in ('astral_dano_tier', 'astral_duro_factor', 'astral_dano_mundo'):
        pattern = rf'(?m)^function {name}\([^\n]*\n(?:[ \t]+[^\n]*\n|\n)*'
        functions[name] = re.search(pattern, G.vida())[0]
    (OUT / 'gameplay-functions.json').write_text(json.dumps(functions, ensure_ascii=False, indent=2) + '\n', encoding='utf8')
    with zipfile.ZipFile(ROOT / 'build/AstralRPG-Items.zip') as src, zipfile.ZipFile(OUT / PACK, 'w', zipfile.ZIP_DEFLATED) as dst:
        # Un solo override, encima de zz/zzzz: conserva el resultado previo de la tarea de lag.
        dst.writestr(zipfile.ZipInfo('pack.mcmeta', (2026,12,2,0,0,0)), src.read('pack.mcmeta'))
        path = 'data/astral/function/mob/roll.mcfunction'
        data = src.read(path)
        from renacer_mazmorras import mob_roll
        if not all(line in data.decode() for line in mob_roll()):
            raise ValueError('Regenerar primero con python build.py')
        dst.writestr(zipfile.ZipInfo(path, (2026,12,2,0,0,0)), data)
    rows = [(f'build/renacer-mazmorras/{PACK}', f'world/datapacks/{PACK}'),
            ('build/runtime/AstralProgression.jar', 'plugins/update/AstralProgression.jar'),
            ('build/santuario-dificultad/AstralEncuentros.jar', 'plugins/update/AstralEncuentros.jar')]
    for local in ('build/mazmorras/astral_mazmorras_copias.sk', 'build/mazmorras/astral_puntaje.sk',
                  'build/economia/Skript/scripts/astral_economia.sk', 'build/gameplay/astral_gameplay.sk',
                  'build/infinita/astral_infinita.sk'):
        rows.append((local, 'plugins/Skript/scripts/' + Path(local).name))
    if gameplay_remote:
        path = ROOT / '.local/renacer-mazmorras/astral_gameplay.sk'
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(gameplay_patch(gameplay_remote.read_text(encoding='utf8'), functions), encoding='utf8')
        rows = [(path.relative_to(ROOT).as_posix(), dest) if dest.endswith('/astral_gameplay.sk') else (local, dest)
                for local, dest in rows]
    for name in MENUS:
        source = ROOT / f'build/menus/DeluxeMenus/gui_menus/{name}.yml'
        if remote:
            current = yaml.safe_load((remote / f'{name}.yml').read_text(encoding='utf8'))
            generated = yaml.safe_load(source.read_text(encoding='utf8'))
            path = ROOT / '.local/renacer-mazmorras/menus-subir' / f'{name}.yml'
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(yaml.safe_dump(menu_patch(current, generated), allow_unicode=True, sort_keys=False), encoding='utf8')
            source = path
        rows.append((source.relative_to(ROOT).as_posix(), f'plugins/DeluxeMenus/gui_menus/{name}.yml'))
    manifest = [{'local': local, 'destino': dest, 'sha256': hashlib.sha256((ROOT / local).read_bytes()).hexdigest()}
                for local, dest in rows]
    # El manifest publico nunca incluye configs remotas ni archivos privados.
    if not remote and not gameplay_remote:
        (OUT / 'manifest.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + '\n', encoding='utf8')
    else:
        private = ROOT / '.local/renacer-mazmorras/manifest-subir.json'
        private.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + '\n', encoding='utf8')
    table = '\n'.join(f'| `{r["local"]}` | `{r["destino"]}` | `{r["sha256"]}` |' for r in manifest)
    if not remote and not gameplay_remote:
        (ROOT / 'build/deploy/renacer-mazmorras.md').write_text(f'''# Mazmorras renacidas — 02/12/2026

Implementacion local. **No subido ni instalado.** Claude continua por navegador.
Servidor principal documentado: Empower; Aternos es copia. Confirmar el destino real.
No usar APIs privadas, no sustituir mundos ni Worlds > Upload en world.

## Comportamiento

Primera entrada con un renacido: +5 tiers una sola vez por copia. N2/N3 no agregan mas.
Por defecto solo si esta ByTrainx renacido. `/renmaz publico si` abre a grupos con cualquier
renacido; `/renmaz publico no` vuelve al modo privado. `/renmaz ver` muestra todas las copias.
Entrada tardia activa la copia para apariciones nuevas. Copia vacia: marca 0.
Santuario y Nave T10 conservan vida x1,5; Fosa T8. Infinita: elegido +5, excedente sobre10
son niveles de X+ (+25% vida y dano cada uno). VIII -> X con tres niveles (+75%).
Reloj 20/10 min sin cambios; ranking guarda arranque real13 en ese ejemplo.
No se cambian Oceano abierto, Cavernas, Vacio, Survival, minas, arenas ni minijuegos.

Jefes fijos: modificador de vida `astral:renmaz`, separado de `astral:renac` y del tamano.
El tier se captura al aparecer; oleadas y ayudantes vanilla pasan por mob/roll.
XP y dano de jefes usan ese tier; los bonus previos de renacimiento siguen intactos.
AstralEncuentros1.0.1 lee la marca para comparar el equipo del jugador contra el tier real
en su balance de grupo (antes tomaba T1–T5 incluso en una copia renacida).
Resumen de estadisticas no tenia tier fijo: sigue contando dano real, mobs, caidas y curacion.
Cofre guarda tier al ganar, aunque se vacie la copia antes de cobrar; materiales altos,
ruleta segun tier y equipo +1 con tope10. Fragmentos y llaves sin cambio.
Extension tecnica de economia T6–T10: plata de jefe, oleada legacy y mult de ruleta x2 por tier;
oleadas nuevas siguen la mitad de Survival. Santuario conserva x1,5 de ruleta y sus ecos
crecen proporcionalmente al pago de jefe. Extras del pool conservan la tabla de T5.

## Instalacion en el proximo reinicio programado

1. Descargar cada destino vigente a `.local/renacer-mazmorras/antes/`, con su ruta completa.
   Conservar tambien spigot.yml, lista/orden de datapacks, version del JAR y variables.csv de Skript.
2. Verificar JAR instalado 1.7.0 como base y que no exista otra copia activa en update.
   Comparar los Skripts vigentes con las fuentes: esta entrega incluye los cambios previos de
   renacimiento de economia/gameplay/Progression autorizados expresamente en el plan.
   No incluye ni publica Bazar/minas. No reemplazar configs completas de plugins.
3. Verificar `settings.attribute.maxHealth.max` de spigot.yml: **1.0E15** recomendado para T10
   y los factores de grupo/renacimiento. El jefe Forja T10 solo ya llega a 31.250.000.000;
   el viejo minimo1e9 NO alcanza. Cambiar solo ese campo si esta mas bajo; requiere reinicio.
4. Menus: descargar sus10 YAML actuales a `.local/renacer-mazmorras/antes/gui_menus/`.
   Ejecutar `python datapack-src/deploy_renacer_mazmorras.py --menus-remotos .local/renacer-mazmorras/antes/gui_menus`.
   Subir los YAML de `.local/renacer-mazmorras/menus-subir/` y usar su manifest privado:
   conserva el arte/modelos y comandos remotos, modifica solo lore y variantes por tier.
   Los YAML publicos de la tabla son la referencia generada, no reemplazar arte privado con ellos.
   Gameplay tambien tenia PvP Survival previo sin publicar, ajeno a esta tarea: queda local sin
   publicarse. Su salida de la tabla existe en este workspace, pero para instalar conservar
   el script remoto: agregar `--gameplay-remoto .local/renacer-mazmorras/antes/astral_gameplay.sk`
   al comando anterior. Genera `.local/renacer-mazmorras/astral_gameplay.sk` reemplazando SOLO
   las tres funciones de dano con `build/renacer-mazmorras/gameplay-functions.json`.
   El manifest privado resultante da los SHA exactos finales. No subir el gameplay completo
   del repo sobre un remoto distinto sin este paso. El commit incluye solo los hunks nuevos
   de gameplay.py y su Skript; el PvP previo queda sin publicar en ambos archivos locales.
5. Subir el complemento de datapack y los5 Skripts juntos para el proximo arranque.
   No subir el ZIP principal: tenia trabajo previo ajeno. El complemento contiene solo mob/roll,
   con la base de lag vigente; comprobar que cargue DESPUES de los overrides zz/zzzz existentes.
   Comparar el mob/roll instalado con esta base antes de sustituir su prioridad.
6. Ambos JAR a plugins/update para que Paper reemplace sus versiones al arrancar.
   **No ejecutar skript reload, mm reload, reload ni reiniciopendiente. No reiniciar ahora.**
   Requiere reinicio completo. El plan apunta al 03/12 a las 05:00 AR: confirmar horario real
   de la tarea del panel (hay notas historicas con otro horario).
7. Tras el arranque: revisar consola, Progression1.8.0, Encuentros1.0.1, ausencia de errores de Skript y
   `datapack list enabled`. Si el complemento nuevo no esta habilitado o no es el ultimo,
   corregir su orden en el siguiente arranque antes de probar. Conservar un solo Skript de cada nombre.
   Comparar SHA256 de cada archivo descargado del servidor con el manifest que se subio.

Si Aternos no permite instalar este JAR, queda bloqueado alli; continuar con el servidor
principal autorizado desde el panel. No eludir restricciones. No hubo sesion remota en esta tarea.

| Archivo local | Destino | SHA256 local |
| --- | --- | --- |
{table}

## Prueba del dueno, todavia oculto

Anotar primero el renacimiento actual. `/renmaz prueba 1` cambia SOLO el contador real
de ByTrainx y su espejo `astral.renac`; equivale a prepararlo en ambos sitios. Un scoreboard
manual aislado no modifica la variable real que usa `astral_renac(p)`.
Entrar a Bosque: marca1, mobs [T6] (azar habitual +1/-1), vida de zombi T6=1.250.000 antes
de elites y modificadores; jefe vida/dano T6. Salir todos, esperar5s: marca0.
Repetir con `/renmaz prueba 0`: Bosque T1. Restaurar el N original con `/renmaz prueba N`.
Probar N2/N3: sigue +5; otro renacido sin ByTrainx no activa en privado.
Probar Santuario/Nave T10 x1,5, Fosa T8 y VIII en Infinita -> X+3; comprobar t0=13,
premios altos, cofre al salir, una entrada tardia y dos copias independientes.
No abrirlo hasta que el dueno termine la prueba en su circuito de admin.

## Verificaciones reproducibles

`python -m unittest discover -s datapack-src -p test_renacer_mazmorras.py`
y suites test_mazmorras*, test_economia, test_tanda5a, test_infinita y test_oleadas_tanda2.
`python tools/probar_renmaz_paper.py --java <java25.exe> --base .local/testsrv --work .local/renmaz-paper-NUEVO`.
El banco usa jugadores NMS simulados, no mapas privados ni cliente real. No certifica el combate visual remoto.
Resultados concretos de la ejecucion se informan en la entrega de Codex.
`verificacion-unitaria.json` y `verificacion-paper.json` guardan los resultados finales.
Las suites ampliadas antiguas tienen 69 fallos reproducidos de forma identica con las fuentes
de HEAD: 68 subcasos de la VM vieja de oleadas/tamanos y una comparacion de arte privado.
No se tocaron esos tests ni ese arte; no son una regresion introducida por esta tarea.

## Texto preparado para Discord (NO publicado)

Las mazmorras ahora se adaptan a los renacidos: si entra al menos uno en el grupo,
suben cinco tiers y mejoran sus recompensas. La dificultad extra se aplica una sola
vez, aunque tengas varios renacimientos. Tambien incluye Santuario, Nave, Fosa e Infinita.
''', encoding='utf8')
    return manifest


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--menus-remotos', type=Path)
    parser.add_argument('--gameplay-remoto', type=Path)
    args = parser.parse_args()
    for row in generate(args.menus_remotos, args.gameplay_remoto):
        print(row['local'], '->', row['destino'], row['sha256'])
