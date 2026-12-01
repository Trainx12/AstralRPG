"""Ensayo aislado del Eco de la Estrella con bonos de mago y arquero (01/12). Solo 127.0.0.1.

Carga el datapack y AstralGemas 1.2.0 con AuraSkills, conecta un cliente local y prueba:
- un Eco viejo (sin astral.eco:2) recibe la lore nueva y la marca;
- con el Eco en la mano secundaria AstralGemas pone +20% mana y +10% regeneracion (y los saca al soltarlo);
- la cuenta de flechas: dano 2.0 -> 2.2.
Uso: python tools/probar_eco_estrella_paper.py --java <java25> --base .local/testsrv --node <node>
     --node-modules .local/asw-test/node_modules
"""
import argparse
import os
import re
import shutil
import subprocess
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PORT = 25641
BOT = '''const mc = require(process.argv[2] + '/minecraft-protocol');
const c = mc.createClient({host:'127.0.0.1',port:%d,username:process.argv[3],auth:'offline',version:'26.1.2'});
c.on('error',e=>console.log('BOT ERROR',e.message));
c.on('position',p=>c.write('teleport_confirm',{teleportId:p.teleportId}));
''' % PORT
ECO_VIEJO = ('minecraft:paper[minecraft:custom_data={astral:{id:"eco_estrella",v:32,type:"historia"}},'
             'minecraft:attribute_modifiers=[{type:"minecraft:max_health",id:"astral:eco_estrella_0",amount:0.1,'
             'operation:"add_multiplied_base",slot:"offhand"}]]')


def run(a):
    work = ROOT / '.local/eco-probe'
    srv = work / 'paper'
    srv.mkdir(parents=True, exist_ok=True)
    for n in ('libraries', 'versions', 'cache'):
        if not (srv / n).exists():
            shutil.copytree(a.base / n, srv / n)
    shutil.copy2(a.base / 'paper.jar', srv / 'paper.jar')
    (srv / 'eula.txt').write_text('eula=true\n')
    (srv / 'server.properties').write_text(
        f'server-ip=127.0.0.1\nserver-port={PORT}\nonline-mode=false\nlevel-name=probe\nlevel-type=minecraft:flat\n'
        'generate-structures=false\nspawn-protection=0\nmanagement-server-enabled=false\nspawn-monsters=false\n'
        'view-distance=2\nsimulation-distance=2\n')
    shutil.rmtree(srv / 'probe', ignore_errors=True)
    plugins = srv / 'plugins'
    shutil.rmtree(plugins, ignore_errors=True)
    plugins.mkdir()
    for name in ('auraskills.jar', 'mythicmobs.jar'):
        shutil.copy2(a.base / 'plugins' / name, plugins / name)
    aura = plugins / 'AuraSkills'
    aura.mkdir()
    for p in (a.base / 'plugins/AuraSkills').glob('*.yml'):
        shutil.copy2(p, aura / p.name)
    shutil.copy2(ROOT / 'build/gemas/AstralGemas.jar', plugins / 'AstralGemas.jar')
    packs = srv / 'probe/datapacks'
    packs.mkdir(parents=True)
    shutil.copy2(ROOT / 'build/AstralRPG-Items.zip', packs / 'AstralRPG-Items.zip')
    bot = work / 'bot.cjs'
    bot.write_text(BOT, encoding='utf8')
    log = work / 'paper.log'
    checks = 0
    botp = None
    with log.open('w', encoding='utf8') as out:
        p = subprocess.Popen([str(a.java), '-Xms512M', '-Xmx3G', '-jar', 'paper.jar', '--nogui'], cwd=srv,
                             stdin=subprocess.PIPE, stdout=out, stderr=subprocess.STDOUT, text=True, encoding='utf8')

        def content():
            return re.sub(r'\x1b\[[0-9;]*m', '', log.read_text(encoding='utf8', errors='replace'))

        def cmd(c, delay=.6):
            p.stdin.write(c + '\n')
            p.stdin.flush()
            time.sleep(delay)

        def tras(marca):
            t = content()
            return t[t.rfind(marca):]

        def check(ok, label):
            nonlocal checks
            if not ok:
                raise AssertionError(label + '; ver ' + str(log))
            checks += 1
            print('ECO PASS ' + label, flush=True)
        try:
            for _ in range(300):
                if 'For help, type' in content():
                    break
                if p.poll() is not None:
                    raise RuntimeError('Paper termino: ' + str(log))
                time.sleep(1)
            else:
                raise TimeoutError('Paper no arranco')
            check('Error occurred while enabling' not in content(), 'plugins cargan')
            check(not re.search(r'Failed to load function astral:(upgrade/eco|bow/|spell/cast)', content()),
                  'funciones del datapack cargan')
            botp = subprocess.Popen([str(a.node), str(bot), str(a.node_modules), 'EcoP'],
                                    stdout=(work / 'bot.log').open('w'), stderr=subprocess.STDOUT)
            for _ in range(60):
                if 'EcoP joined the game' in content():
                    break
                time.sleep(1)
            else:
                raise TimeoutError('No conecto el cliente')
            time.sleep(4)
            # 1) Eco viejo en el inventario -> lore nueva + marca
            cmd(f'minecraft:item replace entity EcoP container.5 with {ECO_VIEJO}')
            cmd('minecraft:function astral:upgrade/eco_estrella')
            cmd('say ECO1')
            cmd('minecraft:data get entity EcoP Inventory[{Slot:5b}].components', 1)
            t = tras('ECO1')
            check('eco: 2' in t and 'Mago: +20% de mana maximo' in t and 'Arquero: +10% de dano de flechas' in t,
                  'Eco viejo actualizado (lore y marca)')
            # 2) mana: Eco viejo en la mano secundaria (cuenta por el modificador, aunque no tenga la marca)
            cmd(f'minecraft:item replace entity EcoP weapon.offhand with {ECO_VIEJO}', 3)
            cmd('say ECO2')
            cmd('skills trait list EcoP', 1.5)   # AuraSkills: modificadores de rasgo
            t = tras('ECO2')
            check('astral_gema_max_mana' in t and 'astral_gema_mana_regen' in t, 'mana y regeneracion puestos')
            cmd('minecraft:item replace entity EcoP weapon.offhand with minecraft:air', 3)
            cmd('say ECO3')
            cmd('skills trait list EcoP', 1.5)
            check('astral_gema_max_mana' not in tras('ECO3'), 'se sacan al soltar el Eco')
            # 3) flechas: misma cuenta que bow/norm
            cmd('minecraft:forceload add 0 0')
            cmd('minecraft:summon minecraft:arrow 0 -50 0 {Tags:["ecof"],NoGravity:1b,damage:2.0d}')
            cmd('minecraft:execute as @e[tag=ecof,limit=1] store result entity @s damage double 0.0011 '
                'run data get entity @s damage 1000')
            cmd('say ECO4')
            cmd('minecraft:data get entity @e[tag=ecof,limit=1] damage', 1)
            check(re.search(r'has the following entity data: 2\.2', tras('ECO4')) is not None, 'flecha 2.0 -> 2.2')
            check(not re.search(r'at astral\.AstralGemas', content()), 'sin errores de AstralGemas')
            print(f'ECO RESULT checks={checks} failures=0', flush=True)
        finally:
            if botp and botp.poll() is None:
                botp.terminate()
            if p.poll() is None:
                cmd('stop', 0)
                p.wait(timeout=90)


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    for n in ('java', 'base', 'node', 'node-modules'):
        ap.add_argument('--' + n, type=Path, required=True)
    args = ap.parse_args()
    for k, v in vars(args).items():
        setattr(args, k, v.resolve())
    run(args)
