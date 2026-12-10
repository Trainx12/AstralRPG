"""Entrega E8 vigente: secretos retirados el 10/12/2026."""
import hashlib
import json


def delivery(root, out, cfg):
    from retiro_secretos_mazmorras import generate
    generate()
    from retiro_secretos_terreno import generate as terrain, retire_exports
    terrain()
    retire_exports()
    destinations = {
        'AstralMazmods.jar': 'plugins/AstralMazmods.jar',
        'config.yml': 'plugins/AstralMazmods/config.yml (solo primera instalacion; conservar config actual)',
        'retirar-secretos.txt': 'Consola: ejecutar sin partidas activas',
        'retirar-secretos-2.txt': 'Consola, después del retiro 1; instrucciones en build/deploy/retirar-secretos-2.md',
        'ruinas-worldguard.txt': 'Consola: seis comandos use allow de WorldGuard',
    }
    hashes = {name: hashlib.sha256((out/name).read_bytes()).hexdigest() for name in destinations}
    (out/'archivos.json').write_text(json.dumps(dict(destinations=destinations, sha256=hashes), ensure_ascii=False, indent=2)+'\n', encoding='utf8')
    rows = '\n'.join(f'| `build/mazmods/{name}` | `{dest}` |' for name, dest in destinations.items())
    text = '''# Mazmorras: retiro de secretos, 10/12/2026

AstralMazmods 1.0.3: modificadores y premios semanales conservados. Sin secretos,
acertijos, pistas ni displays E8; la brujula no devuelve objetivos de mazmorra.
Puntaje: base 94 + hasta 6 por mobs; restan tiempo sobre objetivo, caidas y dano.
S+ desde 95, S desde 85. Sin requisito de secretos.

| Local | Destino/uso |
|---|---|
'''+rows+'''

Requiere apagado/reinicio autorizado para el JAR; no usar /reload ni PlugMan.
No necesita resource pack nuevo ni copiar mapas. No instalar las antiguas listas
de colocacion ni prefabs E8. Conservar estado.yml, posiciones y permisos.
Las posiciones existentes quedan inactivas incluso sin reemplazar config.yml.
El diario walls se recupera al habilitarse o cargar cada mundo.

Ademas: build/secretos/astral_secretos.sk -> plugins/Skript/scripts/astral_secretos.sk;
build/mapas_exploracion/astral_hologramas.sk -> plugins/Skript/scripts/astral_hologramas.sk.
Recarga individual: `skript reload astral_secretos` y `skript reload astral_hologramas`.
No ejecutar acertijos.txt viejo: recreaba hologramas retirados.

Tras reiniciar, sin partidas, ejecutar retirar-secretos.txt desde consola.
Solo borra cofres, carteles, botones, placas y palancas documentados si coinciden.
El retiro 2 restaura pisos y mampostería desde los mapas locales anteriores a E8.
Seguir build/deploy/retirar-secretos-2.md para retirar terreno, configs y registros.
Revisar prefabs colocados manualmente antes de borrar configs remotas.

Guia y menu principal: instalar exclusivamente los YAML de build/deploy/arreglos-10-12.md.
`dm reload` recarga los menus. Las seis ruinas del Survival mantienen sus acertijos.

Sin despliegue, R2 ni Discord. Ensayo: tools/probar_mazmods_paper.py.
'''
    (root/'build/deploy/e8-mazmorras.md').write_text(text, encoding='utf8')
