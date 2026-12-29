"""Ensayo local de AstralEspecialesTier con 2 clientes (ByTrainx probador y Otro): escala por tier, oculto,
rayo sin escalar, habilidades nuevas de Carnivora y descripcion. No toca el server real.

python tools/probar_especiales_tier_paper.py --java <java25> --base .local/testsrv --node <node> --node-modules .local/asw-test/node_modules
"""
import argparse
import os
import re
import shutil
import subprocess
import time
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROBE = '''package astraltest;
import org.bukkit.*; import org.bukkit.entity.*; import org.bukkit.attribute.Attribute;
public final class EspProbe extends org.bukkit.plugin.java.JavaPlugin {
  public boolean onCommand(org.bukkit.command.CommandSender s, org.bukkit.command.Command c, String l, String[] a) {
    World w=Bukkit.getWorlds().get(0);
    switch(a[0]) {
      case "spawn" -> { var z=(LivingEntity)w.spawnEntity(new Location(w,Double.parseDouble(a[4]),-60,0),EntityType.HUSK);
        z.setAI(false); z.setSilent(true); z.addScoreboardTag(a[1]); z.getAttribute(Attribute.ARMOR).setBaseValue(0);
        var hp=z.getAttribute(Attribute.MAX_HEALTH); hp.setBaseValue(Double.parseDouble(a[2])); z.setHealth(Double.parseDouble(a[3])); }
      case "hit", "rayo" -> { var p=Bukkit.getPlayerExact(a[1]);
        var type=a[0].equals("rayo")?org.bukkit.damage.DamageType.LIGHTNING_BOLT:org.bukkit.damage.DamageType.PLAYER_ATTACK;
        for(var e:w.getEntitiesByClass(LivingEntity.class)) if(e.getScoreboardTags().contains(a[2])) { e.setNoDamageTicks(0);
          e.damage(Double.parseDouble(a[3]),org.bukkit.damage.DamageSource.builder(type).withCausingEntity(p).withDirectEntity(p).build()); } }
      case "vida" -> { for(var e:w.getEntitiesByClass(LivingEntity.class)) if(e.getScoreboardTags().contains(a[1]))
          getLogger().info("VIDA "+a[1]+" "+Math.round(e.getHealth()*100)/100.0+" lento="+e.hasPotionEffect(org.bukkit.potion.PotionEffectType.SLOWNESS));
        if(w.getEntitiesByClass(LivingEntity.class).stream().noneMatch(e->e.getScoreboardTags().contains(a[1]))) getLogger().info("VIDA "+a[1]+" muerto"); }
      case "mata" -> { var p=Bukkit.getPlayerExact(a[1]);
        for(var e:w.getEntitiesByClass(LivingEntity.class)) if(e.getScoreboardTags().contains(a[2])) { e.setNoDamageTicks(0);
          e.damage(1e6,org.bukkit.damage.DamageSource.builder(org.bukkit.damage.DamageType.PLAYER_ATTACK).withCausingEntity(p).withDirectEntity(p).build()); } }
      case "clic" -> { var p=Bukkit.getPlayerExact(a[1]);
        Bukkit.getPluginManager().callEvent(new org.bukkit.event.player.PlayerInteractEvent(p,org.bukkit.event.block.Action.RIGHT_CLICK_AIR,
          p.getInventory().getItemInMainHand(),null,org.bukkit.block.BlockFace.SELF,org.bukkit.inventory.EquipmentSlot.HAND)); }
      case "bola" -> { var p=Bukkit.getPlayerExact(a[1]); var b=p.launchProjectile(Snowball.class); b.addScoreboardTag("astral.water_sword");
        for(var e:w.getEntitiesByClass(LivingEntity.class)) if(e.getScoreboardTags().contains(a[2])) { e.setNoDamageTicks(0);
          e.damage(Double.parseDouble(a[3]),org.bukkit.damage.DamageSource.builder(org.bukkit.damage.DamageType.THROWN).withCausingEntity(p).withDirectEntity(b).build()); }
        b.remove(); }
      case "atk" -> { var p=Bukkit.getPlayerExact(a[1]); p.getAttribute(Attribute.ATTACK_DAMAGE).setBaseValue(Double.parseDouble(a[2])); }
      case "lore" -> { var it=Bukkit.getPlayerExact(a[1]).getInventory().getItemInMainHand();
        getLogger().info("LORE "+String.join(" | ", it.getItemMeta().lore()==null?java.util.List.of():it.getItemMeta().lore().stream()
          .map(x->net.kyori.adventure.text.serializer.plain.PlainTextComponentSerializer.plainText().serialize(x)).toList())); }
      case "tag" -> { var p=Bukkit.getPlayerExact(a[1]);
        getLogger().info("TAG "+a[1]+" "+a[2]+"="+p.getScoreboardTags().contains(a[2])); }
    }
    return true;
  }
}'''
BOT = '''const mc = require(process.argv[2] + '/minecraft-protocol');
const c = mc.createClient({host:'127.0.0.1',port:25624,username:process.argv[3],auth:'offline',version:'26.1.2'});
c.on('error',e=>console.log('BOT ERROR',e.message));
c.on('position',p=>c.write('teleport_confirm',{teleportId:p.teleportId}));
'''


def arma(iid, tier, base, extra=''):
    return f'minecraft:{base}[minecraft:custom_data={{astral:{{id:"{iid}",tier:{tier}{extra}}}}}]'


def run(args):
    work = ROOT / '.local/especiales-tier-probe'
    server = work / 'paper'
    server.mkdir(parents=True, exist_ok=True)
    for name in ('libraries', 'versions', 'cache'):
        if not (server / name).exists():
            shutil.copytree(args.base / name, server / name)
    shutil.copy2(args.base / 'paper.jar', server / 'paper.jar')
    (server / 'eula.txt').write_text('eula=true\n')
    (server / 'server.properties').write_text('server-ip=127.0.0.1\nserver-port=25624\nonline-mode=false\n'
        'level-name=probe\nlevel-type=minecraft:flat\n'
        'generate-structures=false\nspawn-protection=0\nmanagement-server-enabled=false\nspawn-monsters=false\n')
    shutil.rmtree(server / 'probe', ignore_errors=True)
    plugins = server / 'plugins'
    if plugins.exists():
        shutil.rmtree(plugins)
    plugins.mkdir()
    shutil.copy2(ROOT / 'build/especiales-tier/AstralEspecialesTier.jar', plugins / 'AstralEspecialesTier.jar')
    src = work / 'EspProbe.java'
    src.write_text(PROBE, encoding='utf8')
    deps = [*server.joinpath('libraries').rglob('*.jar'), *server.joinpath('versions').rglob('*.jar')]
    subprocess.run([str(args.java), '-m', 'jdk.compiler/com.sun.tools.javac.Main', '-encoding', 'UTF-8', '-nowarn',
        '-classpath', os.pathsep.join(map(str, deps)), '-d', str(work), str(src)], check=True)
    with zipfile.ZipFile(plugins / 'EspProbe.jar', 'w') as z:
        z.write(work / 'astraltest/EspProbe.class', 'astraltest/EspProbe.class')
        z.writestr('plugin.yml', "name: EspProbe\nversion: 1\nmain: astraltest.EspProbe\napi-version: '26.1.2'\n"
                   "depend: [AstralEspecialesTier]\ncommands:\n  ep: {}\n")
    bot = work / 'bot.cjs'
    bot.write_text(BOT, encoding='utf8')
    log = work / 'paper.log'
    bots, checks = [], 0
    with log.open('w', encoding='utf8') as out:
        process = subprocess.Popen([str(args.java), '-Xms512M', '-Xmx2G', '-jar', 'paper.jar', '--nogui'],
            cwd=server, stdin=subprocess.PIPE, stdout=out, stderr=subprocess.STDOUT, text=True, encoding='utf8')

        def content():
            return re.sub(r'\x1b\[[0-9;]*m', '', log.read_text(encoding='utf8', errors='replace'))

        def cmd(c, delay=.4):
            process.stdin.write(c + '\n')
            process.stdin.flush()
            time.sleep(delay)

        def vida(tag):
            cmd(f'ep vida {tag}', .6)
            found = re.findall(rf'VIDA {tag} (\S+)(?: lento=(\w+))?', content())
            return found[-1] if found else None

        def check(ok, label):
            nonlocal checks
            if not ok:
                raise AssertionError(label + '; ver ' + str(log))
            checks += 1
            print('ESP PASS ' + label, flush=True)

        def golpe(jugador, item, wt, dmg, tag, hp=1000.0, cur=None, tipo='hit'):
            cmd(f'minecraft:item replace entity {jugador} weapon.mainhand with {item}')
            cmd(f'minecraft:scoreboard players set {jugador} astral.wt {wt}')
            cmd(f'ep spawn {tag} {hp} {cur or hp} 3')
            cmd(f'ep {tipo} {jugador} {tag} {dmg}')
            return vida(tag)
        try:
            for _ in range(180):
                if 'For help, type' in content():
                    break
                if process.poll() is not None:
                    raise RuntimeError('Paper termino: ' + str(log))
                time.sleep(1)
            else:
                raise TimeoutError('Paper no arranco')
            check('Error occurred while enabling' not in content(), 'plugin carga')
            for name in ('ByTrainx', 'Otro'):
                botlog = (work / f'{name}.log').open('w', encoding='utf8')
                bots.append(subprocess.Popen([str(args.node), str(bot), str(args.node_modules), name],
                                             stdout=botlog, stderr=subprocess.STDOUT))
            for _ in range(60):
                if 'ByTrainx joined the game' in content() and 'Otro joined the game' in content():
                    break
                time.sleep(1)
            else:
                raise TimeoutError('No conectaron los clientes')
            cmd('minecraft:scoreboard objectives add astral.wt dummy')
            cmd('minecraft:gamemode survival ByTrainx')
            cmd('minecraft:gamemode survival Otro')
            cmd('minecraft:tp ByTrainx 0 -60 0')
            cmd('minecraft:tp Otro 0 -60 0')
            asura = arma('asura_espada', 4, 'diamond_sword')
            check(golpe('ByTrainx', asura, 5, 10, 'a1')[0] == '950.0', 'Asura T4 con jugador T5: x5')
            check(golpe('ByTrainx', asura, 7, 1, 'a2')[0] == '875.0', 'Asura T4 con jugador T7: x125')
            check(golpe('ByTrainx', asura, 3, 10, 'a3')[0] == '990.0', 'jugador de tier menor: sin cambio')
            check(golpe('Otro', asura, 5, 10, 'a4')[0] == '990.0', 'oculto: Otro no escala')
            cmd('ep tag ByTrainx astral.esp_tier', .4)
            cmd('ep tag Otro astral.esp_tier', .4)
            check('TAG ByTrainx astral.esp_tier=true' in content() and 'TAG Otro astral.esp_tier=false' in content(), 'tag astral.esp_tier solo en probadores')
            check(golpe('ByTrainx', arma('espada_3', 3, 'diamond_sword'), 5, 10, 'w1', tipo='bola')[0] == '750.0',
                  'disparo de agua de las Mareas: x25 aunque cambie de arma')
            check(golpe('ByTrainx', arma('espada_sombras', 5, 'netherite_sword'), 7, 10, 'e1')[0] == '750.0',
                  'Danza del Ender / habilidades: T5 con T7 x25')
            check(golpe('ByTrainx', arma('varita_estallido', 4, 'stick'), 5, 10, 'v1')[0] == '950.0',
                  'Varita del Estallido T4 con T5: x5')
            check(golpe('ByTrainx', arma('espada_3', 3, 'diamond_sword'), 5, 10, 'a5')[0] == '990.0', 'espada comun no escala')
            check(golpe('ByTrainx', arma('espada_tormenta', 3, 'netherite_sword'), 5, 10, 'a6', tipo='rayo')[0] == '990.0',
                  'rayo de Tormenta no se escala dos veces')
            check(golpe('ByTrainx', arma('espada_tormenta', 3, 'netherite_sword'), 5, 1, 'a7')[0] == '975.0', 'Tormenta T3 con T5: x25')
            hacha = arma('carnivora_hacha', 3, 'diamond_axe')
            check(golpe('ByTrainx', hacha, 5, 1, 'h1')[0] == '975.0', 'Hacha Carnivora vida llena: x25')
            check(golpe('ByTrainx', hacha, 5, 1, 'h2', cur=300)[0] == '265.0', 'Tajo Voraz: +40% con poca vida')
            # Espinas: golpe principal 10 x25 = 250; dos vecinos reciben 35% = 87,5
            cmd('minecraft:item replace entity ByTrainx weapon.mainhand with ' + arma('carnivora_lanza', 3, 'diamond_spear'))
            cmd('minecraft:kill @e[type=husk]')
            cmd('ep spawn l1 1000 1000 3')
            cmd('ep spawn l2 1000 1000 4')
            cmd('ep spawn l3 1000 1000 5')
            cmd('ep hit ByTrainx l1 10', 1)
            check(vida('l1')[0] == '750.0' and vida('l2')[0] == '912.5' and vida('l3')[0] == '912.5', 'Espinas a 2 vecinos')
            # Cosecha: matar con la guadana -> +30%
            cmd('minecraft:kill @e[type=husk]')
            guad = arma('carnivora_guadana', 3, 'diamond_hoe')
            check(golpe('ByTrainx', guad, 5, 1, 'g1')[0] == '975.0', 'Guadana sin Cosecha: x25')
            cmd('ep spawn g2 1000 1000 3')
            cmd('ep mata ByTrainx g2')
            check(golpe('ByTrainx', guad, 5, 1, 'g3')[0] == '967.5', 'Cosecha: +30% tras matar')
            # Mordida con chance 100%
            cfg = server / 'plugins/AstralEspecialesTier/config.yml'
            cfg.write_text(cfg.read_text(encoding='utf8').replace('chance: 0.2', 'chance: 1.0'), encoding='utf8')
            cmd('especialestier reload')
            r = golpe('ByTrainx', arma('carnivora_espada', 3, 'diamond_sword'), 5, 1, 'm1')
            check(r[0] == '960.0' and r[1] == 'true', 'Mordida: +60% y Lentitud')
            # Raices: 100% del golpe (ataque 2 + 8 del hacha = 10, x25 = 250) y Lentitud IV, recarga
            cmd('minecraft:item replace entity ByTrainx weapon.mainhand with ' + arma('carnivora_martillo', 3, 'diamond_axe'))
            cmd('minecraft:kill @e[type=husk]')
            cmd('ep atk ByTrainx 2')
            cmd('ep spawn r1 1000 1000 2')
            cmd('ep clic ByTrainx', .8)
            r = vida('r1')
            check(r[0] == '750.0' and r[1] == 'true', 'Raices: golpe x25 y Lentitud')
            cmd('ep clic ByTrainx', .8)
            check(vida('r1')[0] == '750.0', 'Raices: respeta la recarga')
            # Descripcion
            cmd('minecraft:item replace entity ByTrainx weapon.mainhand with ' + arma('carnivora_martillo', 3, 'diamond_axe'), 3)
            cmd('ep lore ByTrainx', .6)
            lore = re.findall(r'LORE (.*)', content())[-1]
            check('atrapan a los enemigos' in lore and 'Se adapta a tu tier' in lore, 'descripcion con habilidad y tier')
            cmd('especialestier publico si')
            cmd('ep tag Otro astral.esp_tier', .4)
            check('TAG Otro astral.esp_tier=true' in content(), 'publico: Otro recibe tag astral.esp_tier')
            check(golpe('Otro', asura, 5, 10, 'a8')[0] == '950.0', 'publico: Otro escala')
            check(not re.search(r'(ERROR|WARN)\]: \[AstralEspecialesTier|at astral\.', content()), 'sin errores del plugin')
            print(f'ESP RESULT checks={checks} failures=0', flush=True)
        finally:
            for b in bots:
                if b.poll() is None:
                    b.terminate()
            if process.poll() is None:
                cmd('stop', 0)
                process.wait(timeout=60)


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    for n in ('java', 'base', 'node', 'node-modules'):
        ap.add_argument('--' + n, type=Path, required=True)
    a = ap.parse_args()
    for k, v in vars(a).items():
        setattr(a, k, v.resolve())
    run(a)
