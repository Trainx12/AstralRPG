# Mazmorras: retiro de secretos, 10/12/2026

AstralMazmods 1.0.2: modificadores y premios semanales conservados. Sin secretos,
acertijos, pistas ni displays E8; la brujula no devuelve objetivos de mazmorra.
Puntaje: base 94 + hasta 6 por mobs; restan tiempo sobre objetivo, caidas y dano.
S+ desde 95, S desde 85. Sin requisito de secretos.

| Local | Destino/uso |
|---|---|
| `build/mazmods/AstralMazmods.jar` | `plugins/AstralMazmods.jar` |
| `build/mazmods/config.yml` | `plugins/AstralMazmods/config.yml (solo primera instalacion; conservar config actual)` |
| `build/mazmods/retirar-secretos.txt` | `Consola: ejecutar sin partidas activas` |
| `build/mazmods/ruinas-worldguard.txt` | `Consola: seis comandos use allow de WorldGuard` |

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
No existe respaldo por bloque del terreno anterior: quedan pisos y mamposteria
decorativos de las salas viejas. Su restitucion exacta requiere revisar el mapa
original y cualquier prefab colocado manualmente en ubicaciones del servidor.
No excavar ni sustituir mundos para intentar restaurarlos.

Guia y menu principal: instalar exclusivamente los YAML de build/deploy/arreglos-10-12.md.
`dm reload` recarga los menus. Las seis ruinas del Survival mantienen sus acertijos.

Sin despliegue, R2 ni Discord. Ensayo: tools/probar_mazmods_paper.py.
