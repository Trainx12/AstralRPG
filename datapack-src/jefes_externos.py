"""Jefes de Incendium y Stellarity con tier (01/12/2026, pedido del dueno).

Hovering Inferno (Incendium), Empress of Light y Shulking (Stellarity) cambian de fase mirando su vida
real (Inferno <200 y <450, Empress <=250, muerte de la Empress 0..10), asi que no se les puede subir la
vida como a los demas mobs. El datapack (build.py, jext/*) les pone el tier del jugador mas cercano
(etiquetas astral.jx + astral.jmN) y este script achica cada golpe que reciben:

    dano x vida_original / jefe_vida(tier)      (jefe_vida = 25 x VIDA_REF, igual que mob/jefe_vida)

Asi aguantan lo mismo que un jefe del Survival de su tier y sus fases siguen andando. El dano que hacen
sale de astral.jmN (astral_gameplay.sk, DANO_JEFE_MUNDO). El remate (fx/exec_15/20, golpe de 1e9 con
astral.nohit) no les hace nada, igual que al Wither.

Oculto: el datapack solo los marca cerca de ByTrainx hasta `function astral:jext/publico`.

    python jefes_externos.py   ->  build/gameplay/astral_jefes_externos.sk  (plugins/Skript/scripts/)
"""
from pathlib import Path

from escala import VIDA_REF

ROOT = Path(__file__).resolve().parent
OUT = ROOT.parent / 'build/gameplay/astral_jefes_externos.sk'
TIER_MAX = max(VIDA_REF)
REMATE = 999999999   # fx/exec_15/20 pegan 1.0E9


def script():
    # Skript mide vida y dano en corazones (vida / 2): vida_original en vida = max health x 2.
    tiers = '\n'.join(f'    if victim has scoreboard tag "astral.jm{t}":\n        set {{_v}} to {25 * VIDA_REF[t]}'
                      for t in range(TIER_MAX, 0, -1))
    # el primero que coincide gana (de mayor a menor): convertir en else-if
    tiers = tiers.replace('\n    if victim', '\n    else if victim')
    return f'''# Generado por datapack-src/jefes_externos.py: no editar a mano.
# Jefes de Incendium y Stellarity con tier (astral.jx + astral.jmN del datapack, jext/jefe):
# conservan su vida original (sus fases dependen de ella) y cada golpe se achica en proporcion.

on damage of living entity with priority highest:
    victim is not a player
    victim has scoreboard tag "astral.jx"
    # remate del datapack (1e9): los jefes no se rematan
    if victim has scoreboard tag "astral.nohit":
        if damage * 2 >= {REMATE}:
            cancel event
            stop
    set {{_v}} to 0
{tiers}
    {{_v}} > 0
    set damage to damage * (max health of victim) * 2 / {{_v}}

# Solo cuerpos de jefe: ni el allay portador del Shulking ni sus ayudantes.
# La Empress muere al finalizar su animacion; no se cuenta al cambiar de fase.
on death of living entity:
    set {{_jefe}} to false
    if victim has scoreboard tag "in.hovering_inferno":
        set {{_jefe}} to true
    if victim has scoreboard tag "stellarity.empress_of_light.death_animation":
        set {{_jefe}} to true
    if victim has scoreboard tag "stellarity.shulking.body":
        set {{_jefe}} to true
    if {{_jefe}} is true:
        loop all players in radius 48 around victim:
            execute console command "execute as %loop-player% at @s run function astral:quest/event/boss"
'''


def main():
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(script(), encoding='utf8', newline='\n')
    print(OUT)


if __name__ == '__main__':
    main()
