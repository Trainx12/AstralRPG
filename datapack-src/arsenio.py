"""Protección individual de Arsenio sin impedir la selección de objetivos."""
from pathlib import Path

SCRIPT = """# Solo el endermite marcado en la granja. No alterar su IA ni la de los endermen.
on damage of endermite with priority highest:
    if name of world of victim is "world_the_end":
        if scoreboard tags of victim contains "astral.arsenio":
            cancel event
"""

if __name__ == "__main__":
    path = Path(__file__).resolve().parents[1] / "build/gameplay/astral_arsenio.sk"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(SCRIPT, encoding="utf-8", newline="\n")
