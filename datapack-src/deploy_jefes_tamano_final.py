"""Entrega de YAML de tamanos finales, sin packs, modelos ni mundos."""
import hashlib
import shutil
from pathlib import Path

import yaml
from terceros import ROOT, privado

NAME = 'jefes-tamano-final-02-12'


def generate():
    from mobs import mythic, mazmorra, capitan_vacio, trainx, tanda3a, tanda3b
    import cavernas, vacio, oceano_fosa, correcciones_goblin
    mm = ROOT / 'build/mythicmobs'
    outputs = {}
    def put(sub, name, text):
        path = mm / sub / (name+'.yml')
        path.write_text(text, encoding='utf8')
        outputs[f'plugins/MythicMobs/{sub}/{name}.yml'] = path
    def dump(data):
        return yaml.safe_dump(data, allow_unicode=True, sort_keys=False, width=10000)
    put('skills','astral',mythic.metaskills())
    put('skills','mazmorra',mazmorra.skill_yml())
    put('skills','trainx',trainx.skills_yaml())
    # Los demas dungeons usan AST_MODEL del generador principal; no tienen modelos directos.
    for name, mobs, skills in [('tanda3a',tanda3a.plant() | tanda3a.statues(),tanda3a.plant_skills()),
                               ('tanda3b',*tanda3b.definitions()),
                               ('correcciones-goblin',*correcciones_goblin.definitions())]:
        for sub, data in [('mobs',mobs),('skills',skills)]:
            # Solo salidas que cambian en esta tarea.
            if name == 'tanda3a' and sub == 'mobs': continue
            if name == 'tanda3b' and sub == 'mobs': continue
            if name == 'correcciones-goblin' and sub == 'skills': continue
            put(sub,name,dump(data))
    import nave
    put('mobs','nave',f'# Generado por nave.py: {nave.NOMBRE} (tier 5).\n'+capitan_vacio.mobs_yaml()+nave.premio_block())
    put('skills','nave',capitan_vacio.skills_yaml())
    put('mobs','cavernas',cavernas.mythic_yaml())
    put('mobs','vacio',vacio.mythic_yaml())
    put('mobs','fosa','# Generado por oceano_fosa.py\n'+oceano_fosa.boss_block()+oceano_fosa.premio_block())

    # Base privada de build_privado: conservar NPC y todas las skills ajenas.
    base = privado() / 'build/mythicmobs'
    skills = yaml.safe_load((base/'skills/astral.yml').read_text(encoding='utf8'))
    public = yaml.safe_load((mm/'skills/astral.yml').read_text(encoding='utf8'))
    private_ids = ('astral_goblin','astral_abejorro','astral_abejorro_elite')
    for key, value in public.items():
        if key.startswith('AST_MODEL_') and key.removeprefix('AST_MODEL_') not in private_ids:
            skills[key] = value
    from mobs import tamanos
    old = tamanos.ROOT
    try:
        tamanos.ROOT = privado()
        tamanos.bounds.cache_clear()
        for mid, entity, s in [('astral_goblin','ZOMBIE',1),('astral_abejorro','VEX',1),('astral_abejorro_elite','VEX',1.35)]:
            rows = skills['AST_MODEL_'+mid]['Skills']
            rest = [v for v in rows if not v.startswith('model{') and 'minecraft:scale base set' not in v and 'minecraft:step_height base set' not in v]
            skills['AST_MODEL_'+mid]['Skills'] = tamanos.preset_skills(mid.removesuffix('_elite'),s,entity)+rest
    finally:
        tamanos.ROOT = old
        tamanos.bounds.cache_clear()
    dest = privado() / 'build/entregas' / NAME
    (dest/'skills').mkdir(parents=True,exist_ok=True)
    (dest/'mobs').mkdir(parents=True,exist_ok=True)
    (dest/'skills/astral.yml').write_text(dump(skills),encoding='utf8')
    shutil.copy2(base/'mobs/astral.yml',dest/'mobs/astral.yml')
    outputs['plugins/MythicMobs/skills/astral.yml'] = dest/'skills/astral.yml'
    # mobs/astral no cambia; se conserva y NO se instala el publico.
    rows = ['# Jefes y criaturas: tamano final desde la aparicion', '',
            'Entrega generada por `datapack-src/deploy_jefes_tamano_final.py`. Sin despliegue remoto.', '',
            'Confirmar instancia: docs actuales indican Empower como principal y Aternos como copia. Claude continua desde el navegador.', '',
            '| Archivo local | Destino del servidor | SHA-256 |', '|---|---|---|']
    for server, local in outputs.items():
        rows.append(f'| `{local.relative_to(ROOT).as_posix()}` | `{server}` | `{hashlib.sha256(local.read_bytes()).hexdigest()}` |')
    rows += ['', '## Aplicacion', '',
             '1. Respaldar esos YAML y comparar con los instalados para conservar ajustes posteriores. Esperar salas vacias.',
             '2. Subir solamente los YAML listados. El astral.yml de skills sale del build privado (base build_privado); no usar el publico. No reemplazar mobs/astral.yml: conservar la version privada instalada.',
             '3. Ejecutar `mm reload` una vez y revisar consola: sin errores de YAML, modelos, skills o atributos. Los YAML no requieren apagar ni reiniciar.',
             '4. Probar entidades nuevas y onLoad en chunks descargados/cargados. No garantiza corregir mobs que ya estaban cargados; esperar el ciclo normal de las salas.',
             '5. Consultar `tamanos` antes de aparecer cada jefe y a los 5 segundos: ajustados no debe aumentar para esos mobs. Revisar con dos clientes: uno presente desde spawn y otro que llega despues.', '',
             '## Plugin de respaldo', '',
             '`build/tamanos/AstralTamanos.jar` version 1.3.0 incluye el reenvio hide/show de Claude. Segun el plan, YA estaba subido a `plugins/update/AstralTamanos.jar` para el reinicio diario 03/12 05:00; esta ejecucion no verifica el remoto. No duplicar otra version. Si falta, subir ese JAR a ese destino y esperar el reinicio diario; el JAR requiere reinicio, `mm reload` no lo carga.',
             f'SHA-256 del JAR: `{hashlib.sha256((ROOT/"build/tamanos/AstralTamanos.jar").read_bytes()).hexdigest()}`.', '',
             'No apagar ni reiniciar por cuenta propia. No cambiar mundos, datapacks, modelos o resource pack. Nunca Worlds > Upload sobre world.', '',
             'El Coloso mantiene su alto visible anterior con caja final compensada. Santuario conserva el modelo anterior; Trainx y Capitan conservan ademas su escala especial dentro del Santuario. NPC, mascotas, cofres, monturas, invocaciones y FX quedan fuera.', '',
             'La entrega no certifica la apariencia con clientes reales ni la consola remota. Al quedar en vivo, preparar/anunciar la correccion a jugadores segun CLAUDE.md; no se envia ningun mensaje desde esta tarea.', '']
    rows += ['## Verificaciones', '',
             'Regenerar: `python datapack-src/deploy_jefes_tamano_final.py` (requiere los modelos privados locales para medir sus alturas).',
             'Pruebas de tamanos: desde datapack-src, `python -m unittest test_jefes_tamano_final test_esqueletos_tamano test_tanda3a.Tanda3aTests.test_guardian_keeps_health_phases_and_four_companions`.',
             'Paper aislado: `python tools/probar_jefes_tamano_final_paper.py --java .local/jdk25-win/jdk-25.0.5.1+2/bin/java.exe`. No instalar JefesFinalProbe.jar en remoto.', '']
    log = ROOT/'.local/jefes-final-probe/paper.log'
    if log.exists() and 'JEFES RESULT tested=7 failures=0' in log.read_text(encoding='utf8',errors='replace'):
        rows += ['Ensayo local registrado: Paper 26.1.2, BetterModel 3.6.0, MythicMobs 5.13.0, AstralTamanos 1.3.0. Siete mobs, 28 comprobaciones aprobadas: Coloso de Minas, Trainx, Capitan, Guardian de Amatista, Cangrejo de Fosa, Ojo del Vacio y Arana de Cristal. Escala al nacer = escala seis segundos despues, displays presentes y ajustados 0 -> 0 en todos. Log privado: `.local/jefes-final-probe/paper.log`.', '']
    (ROOT/'build/deploy'/f'{NAME}.md').write_text('\n'.join(rows),encoding='utf8')
    return outputs


if __name__ == '__main__':
    generate()
