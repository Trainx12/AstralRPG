"""Entrega acotada del 10/12/2026. No conecta con servidor, R2 ni Discord."""
from pathlib import Path
import hashlib

ROOT = Path(__file__).resolve().parents[1]
UPLOADS = {
    'build/lore/AstralLore.jar': 'plugins/AstralLore.jar',
    'build/mazmods/AstralMazmods.jar': 'plugins/AstralMazmods.jar',
    'build/mascotas-hypixel/AstralMascotas.jar': 'plugins/AstralMascotas.jar',
    'build/secretos/astral_secretos.sk': 'plugins/Skript/scripts/astral_secretos.sk',
    'build/mapas_exploracion/astral_hologramas.sk': 'plugins/Skript/scripts/astral_hologramas.sk',
    **{f'build/menus/DeluxeMenus/gui_menus/{name}.yml': f'plugins/DeluxeMenus/gui_menus/{name}.yml'
       for name in ('principal', 'principal_nuevo', 'g_guia_exp_mazmods')},
}


def generate():
    rows = '\n'.join(f'| `{src}` | `{dest}` | `{hashlib.sha256((ROOT/src).read_bytes()).hexdigest()}` |'
                     for src, dest in UPLOADS.items())
    text = '''# Arreglos del dueño — 10/12/2026

Preparado sin despliegue, R2 ni Discord. Principal documentado: Empower; Aternos es
copia. Claude debe confirmar el destino y las versiones instaladas desde el panel.
No usar APIs privadas ni sustituir mundos. No ejecutar Worlds > Upload sobre world.

## Archivos que corresponden a esta actualización

| Archivo local | Destino del servidor | SHA-256 |
|---|---|---|
'''+rows+'''

Versiones: AstralLore 1.1.3, AstralMazmods 1.0.2, AstralMascotas 1.1.2.
AstralTrain 1.2.1 es el JAR previo de Claude, conservado sin recompilar. Según el plan
ya está instalado: comparar versión/hash antes de repetirlo. Si faltase:
`build/tren/AstralTrain.jar` → `plugins/AstralTrain.jar` (reinicio completo).
No subir la config de estación genérica ni las configs iniciales de los otros plugins.

Los siete YAML de posiciones/config de build/mazmods se regeneraron vacíos de E8;
son para primera instalación. El JAR ignora las posiciones antiguas aunque se conserven
los archivos actuales. Conservar data.yml, estado.yml, jugadores/, permisos e interruptores.
No cambiar lo privado a público como parte de esta tarea.

## Orden de instalación y consola

1. Respaldar únicamente plugins/configs afectados y los mundos donde se hará limpieza.
2. En el reinicio autorizado/diario, apagar, instalar los tres JAR y los cinco archivos
   de scripts/menús de la tabla, y arrancar. No /reload ni PlugMan para JAR.
3. Comprobar las tres versiones en consola y ausencia de errores al habilitarse.
4. Si se actualizan YAML/Skript después del arranque, ejecutar:

```text
skript reload astral_secretos
skript reload astral_hologramas
dm reload
```

5. Sin partidas activas, ejecutar las líneas sin comentarios de
   `build/mazmods/retirar-secretos.txt` en consola. Son coordenadas exactas para las
   cinco mazmorras conocidas y sus seis copias; condiciona cada retiro al material.
   Retira cofres, palancas, placas, botones, carteles y tres hologramas antiguos.
   No volver a ejecutar listas/prefabs de colocación E8 ni el antiguo acertijos.txt.
6. Para las ruinas del Survival, si WorldGuard aún deniega el uso, ejecutar:

```text
rg flag -w world ruina_cripta use allow
rg flag -w world ruina_observatorio use allow
rg flag -w world ruina_santuario_brasas use allow
rg flag -w world ruina_pozo_mareas use allow
rg flag -w world ruina_jardin_eco use allow
rg flag -w world ruina_umbral_vacio use allow
```

No requiere wg reload para flags aplicados mediante comando. No habilitar build ni
interact en el mundo entero. Lore consume sólo sus puntos indexados en LOWEST y
mantiene bloqueada la acción vanilla. Índice del Jardín con origen (-815,70,1511):
campanas (-810,75,1514), (-806,75,1514), (-812,75,1518), (-804,75,1518), en ese orden.
Conservar placements del servidor; no subir config.yml genérico sobre ellos.

No hay texturas nuevas, combinación de FINAL, subida a R2 ni datapack nuevo que instalar.

## Qué cambió

- Eco: centro por invocación/jugador, radio de 48 bloques; sin despawn natural por
  distancia. ClearLag conserva clearlag_exclude/CUSTOM; ChunkLoad elimina sólo huérfanos.
- Campanas/ruinas: intercepta el clic antes del uso vanilla protegido; misma lógica para
  las seis ruinas. El texto exacto reportado no se encontró en las traducciones locales:
  su emisor remoto debe confirmarse si persiste. No se afirmó acceso a esa consola.
- Mazmorras: retirado motor, pistas, displays, recompensas y registro de nuevos secretos;
  puntuación base 94 + hasta 6 por mobs, penalizaciones originales de tiempo/caídas/daño.
  S+ ≥95 y S ≥85 sin requisito de secretos. Diario de paredes anterior se recupera.
  Se retiraron indicaciones de Guía/menús y la recreación de hologramas de acertijos.
- Mascotas: comando administrativo dar y premios de gacha/drop usan la colección;
  eliminado fallback de colección llena a inventario/suelo y límite de 54. Paginación
  antigua ampliada. Clic derecho y entrada convierten objetos PDC existentes conservando
  UUID/nivel/rareza/XP, con el diario de transferencias. Retiro manual para comerciar se conserva.

Fuentes auditadas de mascotas: CrazyCrates/lobby.py y MASC_GANAR de mobs/mascotas.py ya
usaban mascotaadmin premio; ahora su almacenamiento común siempre usa la colección.
mascotaadmin dar cambió de objeto a colección. Migración de permisos del ranking y
mascotas anteriores dejó de frenarse a 54. No se encontraron loot tables ni otras
fuentes de recompensa que entreguen objetos de mascota. No cambia huevos de monturas.

## Pendientes y límites

- Despliegue completo y consola remota pendientes de Claude. Aternos puede impedir
  JAR propios; no eludirlo. Verificar con cliente real campanas, Eco y mascotas.
- Limpieza interactiva preparada, sin ejecutar. Pisos y mampostería de salas antiguas
  quedan: no hay diario del terreno previo para restaurarlo con seguridad. Hace falta
  revisar mapas originales y coordenadas de prefabs manuales antes de retirar esa obra.
- CrazyAuctions no se ensayó en esta tarea: se conserva el retiro manual existente.
- El test histórico test_menu_principal tiene dos fallos y un error también con los
  archivos de HEAD: título viejo, navegación antigua de mascotas y niveles de efectos.
  Evidencia local en .local/coordination/baseline-menu-10-12.txt. No se publican esos logs.

## Texto para Discord, sólo después de verificar en vivo

Corregimos el duelo del Eco y la interacción con las campanas de las ruinas.
Las mazmorras ya no requieren secretos ni acertijos para obtener S o S+.
Las mascotas ganadas se guardan directamente en /mascotas; los objetos antiguos se
convierten al entrar o al usarlos. El tren elimina los vagones fantasma que lo frenaban.
'''
    (ROOT/'build/deploy/arreglos-10-12.md').write_text(text, encoding='utf8')


if __name__ == '__main__':
    generate()
