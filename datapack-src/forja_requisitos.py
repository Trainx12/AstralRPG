"""Regla publica de fabricacion T6+ compartida por Forja, altar y mesa."""
import re

MENSAJE_RENACER = 'Necesitas renacer al menos una vez para forjar equipo de tier 6 o mas.'
LORE = 'Tier 6+: requiere renacer al menos una vez y vencer el Santuario.'


def pide_progreso(item):
    tier = re.search(r'\btier:(\d+)[,}]', item['components']['minecraft:custom_data'])
    return item['kind'] in ('weapon', 'armor') and tier is not None and int(tier[1]) >= 6
