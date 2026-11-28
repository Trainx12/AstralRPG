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

## Estado remoto comprobado

Instalado por navegador en Empower el 28/11/2026 (servidor activo; Aternos es copia).
La entrega privada instalar.zip contiene solo el ZIP parcheado, menu y cuatro cajas.
Extraida en la raiz, conservando el resto del mundo y plugins. Menu remoto leido con precio 400.000.
Consola: DeluxeMenus successfully reloaded (835 menus), CrazyCrates confirma Config and Data Files recargados.
Cartel actualizado en lobby 211.5 102.55 191.5; consola confirma Modified entity data of Text Display.
Hay avisos previos de No entity was found y opcion data de teststone; no son causados por este parche.

Gacha activo. La reconciliacion posterior de Combat habia conservado la funcion antigua del taladro.
El 28/11 se repuso el filtro sobre el datapack vigente y se verifico su descarga por SHA-256:
eef61ce6b96fcc703daaff54fc268fa43ebb42c250a6dbecb66bfa5eafb216ea.
Solo cambia tool/mine.mcfunction; las otras 18.637 entradas quedan identicas.
Cargado en el reinicio autorizado, completado a las 19:00:22 Argentina.
Registro de arranque sin entradas ERROR. Detalle: build/deploy/reinicio-28-11.md.
No se verifico aun la huella mediante una descarga posterior (el navegador no completo esa segunda descarga).
Prueba con jugador y anuncio de Cavernas al cargar: pendientes.

Discord: la revision automatica rechazo el anuncio externo del nuevo precio por faltar autorizacion
explicita del mensaje y su audiencia. No se envio. Texto preparado: "Gacha de Armas: cada tirada ahora
cuesta $400.000. Lotes: 10 por $4.000.000, 25 por $10.000.000 y 50 por $20.000.000.
Las probabilidades y la garantia siguen iguales." Solicitar aprobacion del dueno para el canal de novedades.
