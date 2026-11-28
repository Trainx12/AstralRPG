# Gacha de Armas y roca en Cavernas (28/11/2026)

Gacha de Armas: 400.000 por tirada; lotes de 10/25/50 por 4M/10M/20M.
Mismas probabilidades, premios y garantia. /pay conserva su tope independiente de 100.000.

El plugin ya descarta bloques comunes en BlockDropItemEvent, pero el taladro en area
usa loot spawn y no pasa por ese evento. cavernas.tool_mine_lines descarta stone,
cobblestone, deepslate y cobbled_deepslate antes de crear entidades, solo en Cavernas.
Conserva el terreno hasta picarlo, vetas, comisiones, minerales y drops de otros mundos.

## Generacion aislada

`python datapack-src/deploy_gacha_cavernas_28_11.py --base-datapack COPIA_INSTALADA.zip --output-datapack DESTINO_DISTINTO.zip`

Regenera solo menu y cuatro cajas de Armas (canonicos y build/gacha-cavernas-28-11).
El ZIP resultante conserva todas las entradas y cambia solo data/astral/function/tool/mine.mcfunction.
No instalar el datapack acumulado del workspace ni regenerar build.py sobre tareas simultaneas.
El ZIP instalado descargado y el parche quedan privados en .local/gacha-cavernas-28-11.

Base instalada SHA-256: 91900f26a9594aa7596ae45383a24a8fa4522721ef01a772c90a75f4ddd36a19.
Parche SHA-256: 3bde156ca62f27e0286f022927470554d25f0b065457fcdcd99ad24f9ada291f.

## Instalacion

- build/gacha-cavernas-28-11/gui_menus/gacha_rpg.yml -> plugins/DeluxeMenus/gui_menus/gacha_rpg.yml.
- build/gacha-cavernas-28-11/crates/*.yml -> plugins/CrazyCrates/crates/ (solo cuatro cajas de Armas).
- ZIP parcheado -> world/datapacks/AstralRPG-Items.zip; conservar copia de base.
- Ejecutar dm reload y crates reload. Ejecutar cartel-armas.txt; actualiza solo el texto existente por coordenadas.
- El datapack entra en el reinicio diario de las 05:00; no reiniciar por cuenta propia ni reemplazar mundos.
- Anunciar Gacha al activarlo; Cavernas al cargar el datapack.

## Verificacion

11 pruebas focalizadas OK: test_gacha_cavernas_28_11, test_cavernas.Vetas y test_cavernas.Datapack.
Paper 26.1.2 local con funcion del ZIP parcheado: 12 comprobaciones OK (bloques retirados y drops),
incluye las cuatro rocas en Cavernas, piedra fuera de Cavernas y mineral de diamante dentro.
Herramienta reproducible: tools/probar_cavernas_roca_paper.py --java JAVA25 --datapack ZIP_PARCHEADO.
La suite amplia de Cavernas/economia no pudo completarse en el Python elegido por faltar numpy;
tambien hay una prueba antigua de slots de portales incompatible con su menu actual.

Estado remoto: pendiente de instalacion y recargas al preparar este documento.
