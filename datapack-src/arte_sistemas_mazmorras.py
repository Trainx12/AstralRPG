"""E8 retirado. Las huellas hist?ricas se leen desde Git en retiro_secretos_terreno.

No generar salas ni prefabs nuevos. AstralLore conserva sus ruinas del Survival.
"""
MAPLESS_DUNGEONS = []


def build_prefabs():
    return []


def process_all(render=True):
    return dict(mazmorras_reales=[], prefabs=[], mazmorras_sin_mapa_local=[])


if __name__ == '__main__':
    print('Construcciones E8 retiradas; usar retiro_secretos_terreno.py.')
