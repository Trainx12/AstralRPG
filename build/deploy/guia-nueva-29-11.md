# Guia Astral nueva — 29/11/2026

Fuente: `datapack-src/guia_nuevo.py` (+ ganchos en `guia_cofre.py`). Pack: `datapack-src/deploy_guia_nueva.py`.
OCULTO: solo ByTrainx mientras `guia_nuevo.PUBLICO = False`.

## Que hay
- Indice nuevo (`guia_astral_n`, `_2`, `_3`): Mochilas (con Ender) en lugar de Terrenos; Terrenos, Gemas y Novedades en la pag. 3.
- Gemas: 7 gemas x 5 calidades (efecto en arma y armadura), Cavernas de Cristal y Vacio Estelar con sus objetos.
- Novedades: Nucleo de Venta Automatica, Alas del Vacio (recetas, plantilla METODO) y Nucleo del Vacio.
- Materiales T6-T10 (`g_guia_materiales_t6`), boton en Materiales visible solo para ByTrainx.
- Publico (ya en vivo 29/11): "Donde se consiguen" dentro de Materiales 1 y 2; 12 recetas de la Guia al dia con el
  datapack en vivo (Baston III con Gema Luminica).

## Ya en el server (29/11 ~07:45)
17 menus nuevos + `g_atlas_seccion_materiales` + `g_mochilas` subidos, registrados en `config.yml`, `dm reload` sin errores.
Falta el redireccionamiento: `guia_astral.yml` (open_requirement `!string equals ByTrainx` -> `guia_astral_n`).
NO subirlo antes que el pack: sin los dibujos el indice nuevo se ve roto.

## Pack
FINAL `.local/terceros/AstralRPG-privado/build/entregas/guia-nueva-29-11/AstralRPG-Textures.zip`
SHA-1 `9603aa8828fdf2a5240664d2e55221693e01191b`, base `bazar-todo-28-11` 06fbde9c (Gacha 400k + Bazar Todo).
Solo agrega 60 PNG `font/guia_astral/nueva*` y cambia `font/default.json`; saca los PNG `pagina2_publica_*`
(menu `guia_astral_3_publica` huerfano, no registrado). No incluye `nave-premios-28-11` (otra base, oculto).

## En el reinicio
1. Subir el FINAL a R2 (`tools/subir_pack_r2.py`) y poner su sha1 en `server.properties` JUSTO antes del reinicio.
2. Subir `build/menus/DeluxeMenus/gui_menus/guia_astral.yml` (con el redireccionamiento).
3. Reiniciar. ByTrainx prueba: /menu > Guia (indice nuevo), Gemas, Novedades, Materiales T6-T10, Mochilas.
4. Abrir a todos solo con OK del dueno: `PUBLICO = True`, regenerar menus y pack, subir, Discord.
