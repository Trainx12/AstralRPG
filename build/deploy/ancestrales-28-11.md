# Ancestrales: vida y XP (28/11/2026)

Pedido: ancestral T2 con 100.000 de vida y 10.000 XP de skill.
Vida de todos los ancestrales a un tercio de la anterior (multiplicador 5/3 sobre jefe normal).
XP = XP del mob normal de su tier x (10.000 / 110). Solo IDs Mythic de jefes terminados en `_ancestral`.
Los jefes normales conservan x8 y los elites x1,5. Se conservan los factores por nivel de skill,
la skill del ataque y las reglas de reparto existentes. Los 10.000 son antes de esos factores.

| Tier | Vida | XP base |
|---|---:|---:|
| T1 | 20,833.33 | 7,681.82 |
| T2 | 100,000.00 | 10,000.00 |
| T3 | 479,166.67 | 13,454.55 |
| T4 | 2,291,666.67 | 15,454.55 |
| T5 | 10,937,500.00 | 17,545.45 |
| T6 | 52,083,333.33 | 19,727.27 |
| T7 | 247,395,833.33 | 21,909.09 |
| T8 | 1,171,875,000.00 | 24,090.91 |
| T9 | 5,533,854,166.67 | 26,272.73 |
| T10 | 26,041,666,666.67 | 28,454.55 |

## Archivos y regeneracion

- `datapack-src/mobs/mythic.py`: multiplicador de vida. Genera `build/mythicmobs/mobs/astral.yml`.
- `datapack-src/escala.py`: XP_ANCESTRAL_T2 = 10000.
- `datapack-src/tanda5a.py`: genera la clave `ancestral-xp-t2` para nuevas configs.
- `datapack-src/runtime/AstralProgression.java`: premio ancestral, con default 10000 si la config instalada no tiene la clave.
- `datapack-src/deploy_ancestrales.py --java <java25.exe> --server <Paper local>`: compila entrega local 1.6.7.
- `tools/probar_ancestral_paper.py --java <java25.exe> --server <Paper local>`: prueba reward real en Paper.

## Validacion

Compilacion Java 25 aprobada. Paper 26.1.2: 122 verificaciones, 0 fallos (50 recompensas ancestrales, jefes normales, elites, mobs comunes, config antigua y valor editable). Vida validada para cinco ancestrales y diez tiers mediante YAML generado y formula de atributos. No hubo prueba de pelea con jugador real.

## Entrega autorizada el 28/11

El dueno autorizo subir todo y adelantar el reinicio si no hay jugadores. Se verifico el remoto
publico Trainx12/AstralRPG y se descargo AstralProgression 1.6.6 instalado en Empower.
El JAR 1.6.7 se regenero con `--installed-base` sobre esa copia, conservando todos sus recursos.
El ensayo repetido con esa entrega aprobo 122 comprobaciones Paper sin fallos.
El YAML reconciliado cambia solamente los cinco modificadores ancestrales de la copia instalada.
Entrega y estado final: `build/deploy/reinicio-28-11.md`. Los respaldos permanecen privados.

Tras publicar: instalar el JAR y los cinco cambios de modificador ancestral del YAML, preservando
cualquier divergencia del servidor. Ambos cargan con el reinicio autorizado por el dueno.
La vida nueva aplica a nuevas apariciones. Nunca reemplazar mundos.
Verificar consola y anunciar en Discord cuando ambos cambios esten en vivo.

SHA256 del JAR local: `3e03ade6e0a73ba4ec8ae71c794686aab27ea735d4da02e4fe55db88757bc4cd`
