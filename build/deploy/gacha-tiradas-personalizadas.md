# Gachas: tiradas personalizadas (+50) con confirmacion de precio (29/12/2026)

Preparado y probado en Paper 26.1.2 + CrazyCrates + Vault + AstralDecor (`1.26.1`). Sin desplegar. No cambia el resource pack ni los mundos.

## Como funciona

- En el menu de cada gacha (Armas, Monturas y Cosmeticos, incluidos los accesos desde `/mascotas` y `/cosmeticos`) aparece el boton **Otra cantidad** en el slot 0 (arriba a la izquierda, frente a **Tu saldo**).
- Al hacer clic, se cierra el menu y pide escribir en el chat el numero de tiradas deseado (entre `1` y `10.000`, incluso mas de 50; acepta separador de miles como `1.000` o `cancelar` para salir). El mensaje no sale al chat publico y muestra el precio por tirada y cuantas tiradas te alcanzan con tu saldo.
- Al escribir el numero, se abre una ventana de confirmacion **antes de cobrar** que muestra:
  - Cantidad de tiradas elegida (`Tirar xN`), precio por tirada y **Total a pagar** bien visible.
  - Tu saldo actual y cuanto te quedaria despues (o exactamente cuanto te falta si no alcanza).
  - Ajustes rapidos (`-50`, `-10`, `+10`, `+50`), **Maximo que me alcanza** y **Escribir otro numero** (recalculan el total al instante sin cobrar).
- Solo al tocar **Confirmar y pagar** se valida el saldo en Vault, se cobra una sola vez (protegido contra doble clic) y se encola el lote en la cola persistente (`gacha_pending`).
- Mantiene todo el comportamiento existente: gira 1 ruleta y entrega el resto con progreso en la barra de accion, respeta garantia (pity), suerte, pausa por inventario lleno y el filtro auto-eliminar.

## Archivos exactos

| Archivo local | Destino en el servidor | SHA-256 |
|---|---|---|
| `build/runtime/AstralDecor.jar` | `plugins/AstralDecor.jar` | `54abcc5e92199f6039f92d63a4be07756407a2af348d64399d20b8f40e303117` |
| `build/menus/DeluxeMenus/gui_menus/gacha_rpg.yml` | `plugins/DeluxeMenus/gui_menus/gacha_rpg.yml` | `11b86f37afc0913fb57edd9643c40ee2ccbaa858d88acd90639ceae949d7a426` |
| `build/menus/DeluxeMenus/gui_menus/gacha_monturas.yml` | `plugins/DeluxeMenus/gui_menus/gacha_monturas.yml` | `24d519ed84c49b5b2f557c186e6202e40b7f650b9313558b7ee7cc3ef661f719` |
| `build/menus/DeluxeMenus/gui_menus/gacha_cosmeticos.yml` | `plugins/DeluxeMenus/gui_menus/gacha_cosmeticos.yml` | `fd3af345c48b609082439b5853d16f8465cd413f151f69a1404944054586e5d81` |
| `build/menus/DeluxeMenus/gui_menus/gacha_cosmeticos_cos.yml` | `plugins/DeluxeMenus/gui_menus/gacha_cosmeticos_cos.yml` | `e335de723bad0de9d92e3a295f7ad0fdca7f7e7cecb09c7914813dd7523c4052` |
| `build/menus/DeluxeMenus/gui_menus/gacha_monturas_mas.yml` | `plugins/DeluxeMenus/gui_menus/gacha_monturas_mas.yml` | `7ae84df3f79b589dcc328ab276e3f898685672010b8dd21c65e0e31cc448f6fc` |

## Instalacion

1. Subir los 6 archivos de la tabla (junto con las cajas de CrazyCrates de `gacha-filtro.md` si todavia no estaban subidas).
2. Reinicio completo (por `AstralDecor.jar` 1.26.1) y `dm reload`.
3. Probar en cualquier gacha el boton **Otra cantidad**, ingresar un numero mayor a 50 (ej. `75` o `100`), revisar el precio total y confirmar.
4. Cuando quede en vivo para los jugadores, anunciar el cambio en Discord (`python tools/discord_novedades.py --yes ...`).
