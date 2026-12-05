"""Entrega aislada del ajuste de tiers del 05/12; no publica el datapack principal.

Antes: build.py, tanda5a.py --java ... --server ... y vacio.build_plugin(...).
--menus-remotos conserva los modelos y comandos de los dos cofres instalados.
"""
import argparse
import hashlib
import json
from pathlib import Path
import zipfile

import yaml
from renacer_mazmorras import mob_roll
from deploy_renacer_mazmorras import menu_patch

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'build/renacer-mazmorras'
PACK = 'zzzzzz-AstralRPG-RenacerMazmorras.zip'


def generate(remote=None):
    import mazmorras_copias
    from cofre_mazmorra import cofre_menu
    from menu_ui import decorate
    import nave
    import oceano_fosa

    mazmorras_copias.generate()
    for module in (nave, oceano_fosa):
        dungeon = module.dungeon()
        path = ROOT / f'build/menus/DeluxeMenus/gui_menus/cofre_{dungeon["key"]}.yml'
        path.write_text(json.dumps(decorate(cofre_menu(dungeon)), ensure_ascii=False, indent=2) + '\n', encoding='utf8')
    OUT.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(ROOT / 'build/AstralRPG-Items.zip') as src:
        path = 'data/astral/function/mob/roll.mcfunction'
        roll = src.read(path)
        if not all(line in roll.decode() for line in mob_roll()):
            raise ValueError('Regenerar primero con build.py; mob/roll no coincide con la fuente vigente')
        with zipfile.ZipFile(OUT / PACK, 'w', zipfile.ZIP_DEFLATED) as dst:
            for name, data in [('pack.mcmeta', src.read('pack.mcmeta')), (path, roll)]:
                dst.writestr(zipfile.ZipInfo(name, (2026, 12, 5, 0, 0, 0)), data)
    rows = [
        (f'build/renacer-mazmorras/{PACK}', f'world/datapacks/{PACK}'),
        ('build/runtime/AstralProgression.jar', 'plugins/update/AstralProgression.jar'),
        ('build/vacio/AstralVacio.jar', 'plugins/update/AstralVacio.jar'),
        ('build/mazmorras/astral_mazmorras_copias.sk', 'plugins/Skript/scripts/astral_mazmorras_copias.sk'),
    ]
    for key in ('nave', 'fosa'):
        local = ROOT / f'build/menus/DeluxeMenus/gui_menus/cofre_{key}.yml'
        if remote:
            original = yaml.safe_load((remote / local.name).read_text(encoding='utf8'))
            patched = menu_patch(original, yaml.safe_load(local.read_text(encoding='utf8')))
            local = ROOT / '.local/renmaz-ajuste/menus-subir' / local.name
            local.parent.mkdir(parents=True, exist_ok=True)
            local.write_text(yaml.safe_dump(patched, allow_unicode=True, sort_keys=False), encoding='utf8')
        rows.append((local.relative_to(ROOT).as_posix(), f'plugins/DeluxeMenus/gui_menus/{local.name}'))
    manifest = [dict(local=local, destino=dest, sha256=hashlib.sha256((ROOT / local).read_bytes()).hexdigest()) for local, dest in rows]
    path = ROOT / ('.local/renmaz-ajuste/manifest-subir.json' if remote else 'build/renacer-mazmorras/manifest-ajuste-05-12.json')
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + '\n', encoding='utf8')
    if not remote:
        table = '\n'.join(f'| `{r["local"]}` | `{r["destino"]}` | `{r["sha256"]}` |' for r in manifest)
        (ROOT / 'build/deploy/renmaz-ajuste-05-12.md').write_text(f'''# Ajuste de tiers para renacidos — 05/12/2026

Entrega local; instalacion y anuncio pendientes de Claude. Sustituye las indicaciones
de Nave/Fosa de renacer-mazmorras.md. Empower es el principal documentado y Aternos
es copia: confirmar el servidor de destino. No se uso navegador ni acceso remoto.

## Comportamiento

- +5 sin cambios: Bosque, Mina, Tumba, Cumbre, Forja, Santuario y sus copias; Infinita.
- Nave y Fosa: mayor tier de Combate/Magia/Punteria de los renacidos del grupo al entrar,
  piso T5/T3 y tope T10. Una entrada tardia solo cambia apariciones nuevas.
- Oceano, Cavernas y Vacio: renacido habilitado mas cercano a 128 bloques, con piso
  del lugar (incluye Corazon T5 y zonas T7/T8 del Vacio). Sin uno cerca: comportamiento previo.
- Se conserva la variable publica actual; esta entrega NO cambia renmaz.publico.
  En modo privado solo cuenta ByTrainx. Nave conserva vida x1,5.
- El tier alimenta vida, dano, XP, etiquetas y snapshot del cofre; los cofres Nave/Fosa
  muestran todos los tiers intermedios. Dinero de jefes/oleadas conserva su regla vigente
  de tier normal y multiplicador de renacimiento. No altera recursos mineros/comisiones.
- AstralProgression 1.9.0; AstralVacio 1.1.1 conserva la vida completa del jefe tras su
  restauracion tardia. AstralEncuentros solo gestiona las mazmorras tradicionales: sin cambios.
  AstralCavernas, AstralOceano y AstralNave no fijan otro escalado de tier: sin cambio de JAR.

## Instalacion conjunta, con reinicio completo

1. Descargar los seis destinos actuales y variables.csv de Skript a una carpeta privada.
   Confirmar versiones y comparar mob/roll con el complemento instalado: este se genero
   sobre build.py vigente, conserva sus filtros y arreglos de lag. No subir el ZIP principal.
2. Descargar cofre_nave.yml y cofre_fosa.yml a `.local/renmaz-ajuste/antes/menus/`.
   Ejecutar `python datapack-src/deploy_renmaz_ajuste.py --menus-remotos .local/renmaz-ajuste/antes/menus`.
   Subir los menus de `.local/renmaz-ajuste/menus-subir/`, usando el manifest privado
   `.local/renmaz-ajuste/manifest-subir.json`: conserva modelos/comandos y reemplaza solo
   las variantes de tier. Los menus publicos son referencia, no sustituyen arte remoto.
3. Subir los seis archivos de la tabla (menus parcheados en el paso anterior).
   Los JAR en plugins/update se reemplazan al arrancar. Confirmar que el complemento
   zzzzzz siga despues de los overrides zz/zzzz. Conservar la config de cada plugin.
4. Requiere reinicio completo por ambos JAR y datapack. Esperar el reinicio programado;
   no apagar ni reiniciar por cuenta propia. No usar reload, mm reload, skript reload ni
   reiniciopendiente para esta entrega. No sustituir mundos ni Worlds > Upload en world.
   Si Aternos no admite los JAR, queda bloqueado alli: no eludir sus restricciones.
5. Tras arrancar: revisar consola (ambas versiones, Skript sin errores), `datapack list enabled`,
   `renmaz ver` (debe seguir publico) y SHA256 de los archivos descargados del servidor.
   Probar Nave con T7 (no T10), Cavernas T7/piso T4, Fosa, Oceano, Vacio lejano,
   grupos mixtos, entrada tardia y cofre despues de salir. Los mobs existentes no se retocan.

| Archivo local | Destino | SHA256 |
| --- | --- | --- |
{table}

## Regeneracion y pruebas

Generar datapack con build.py; compilar Progression con tanda5a.py --java <java25> --server
<Paper-local>; compilar Vacio con vacio.build_plugin(<bin-Java25>, <Paper-local>).
Finalmente ejecutar `python datapack-src/deploy_renmaz_ajuste.py`.
No publicar el ZIP principal ni las salidas ajenas de los generadores generales.

Pruebas: test_renacer_mazmorras.py, suites de escala/skills, y tools/probar_renmaz_paper.py
con Java25 y un banco NUEVO dentro de .local. El informe del ensayo esta en
build/renacer-mazmorras/verificacion-paper.json; no certifica cliente ni consola remota.

## Discord preparado; NO publicado

Ajustamos la dificultad para los renacidos: la Nave del Vacio, la Fosa, el Oceano Astral,
las Cavernas de Cristal y el Vacio Estelar ahora toman el tier de tus habilidades de combate,
respetando la dificultad minima de cada zona. En grupo, la Nave y la Fosa toman el mayor
tier de sus renacidos. Las demas mazmorras y la Infinita conservan sus cinco tiers extra.
''', encoding='utf8')
    return manifest


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--menus-remotos', type=Path)
    for row in generate(parser.parse_args().menus_remotos):
        print(row['local'], '->', row['destino'], row['sha256'])
