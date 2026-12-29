"""Genera el arreglo independiente para recargar solo este Skript en Paper."""
from pathlib import Path

SCRIPT = """on vehicle entity collision with an endermite:
    if name of world of event-vehicle is neither "world" nor "world_the_end" nor "world_nether":
        stop
    if event-vehicle is not a minecart:
        stop
    if passengers of event-vehicle is set:
        stop
    if vehicle of event-entity is set:
        stop
    if block at event-vehicle is activator rail:
        stop
    # Skript agrupa las variantes. Minecraft verifica el tipo exacto antes de montar.
    execute console command "minecraft:execute as %uuid of event-vehicle% if entity @s[type=minecraft:minecart] run ride %uuid of event-entity% mount @s"
"""

if __name__ == "__main__":
    target = Path(__file__).resolve().parents[1] / "build/gameplay/astral_endermite.sk"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(SCRIPT, encoding="utf-8", newline="\n")
