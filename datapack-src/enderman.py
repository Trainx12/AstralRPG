"""Excepción de persecución para el End de Survival, recargable sin reinicio."""
from pathlib import Path

SCRIPT = """# AstralDecor bloquea los objetivos entre mobs en HIGH. Solo se recupera
# la persecucion natural en el End de Survival, nunca el dano entre mobs.
on cancelled target with priority highest:
    if event-entity is not an enderman:
        stop
    if name of world of event-entity is not "world_the_end":
        stop
    if target is not an endermite:
        stop
    loop scoreboard tags of event-entity:
        if loop-value starts with "nave.":
            stop
    loop scoreboard tags of target:
        if loop-value starts with "nave.":
            stop
    uncancel event
"""

if __name__ == "__main__":
    path = Path(__file__).resolve().parents[1] / "build/gameplay/astral_enderman.sk"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(SCRIPT, encoding="utf-8", newline="\n")
