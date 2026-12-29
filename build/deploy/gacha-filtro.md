# Filtro auto-eliminar en gachas (29/12/2026)

Preparado, **OCULTO** (solo `ByTrainx` hasta `/gachafiltro publico si`). Sin desplegar. No cambia el resource pack ni los mundos.

## Como funciona

- Dentro de cualquier gacha, el boton **Premios y Auto-eliminar** (slot 49, y tambien Shift + clic al cofre o `/gachafiltro`) abre la vitrina interactiva de premios de esa gacha.
- Debajo de cada premio hay un indicador (**Guardar** verde / **Auto-eliminar** rojo con `BARRIER`). Un clic en el premio o en su indicador lo marca o desmarca al instante.
- La fila inferior incluye filtros rapidos por rareza (**Basura**, **Comun**, **Poco comun**, **Raro**, **Epico**, **Legendario**) y **Limpiar todo**.
- La eleccion se guarda por jugador y por gacha (PDC con IDs estables, independiente del orden).
- Al tirar (x1, x10, x25, x50 o llaves), todo premio marcado se elimina automaticamente sin entrar al inventario ni ocupar espacio; en tiradas multiples muestra un resumen al terminar.
- La garantia (pity) sigue funcionando igual: cada tirada suma 1 y un Epico/Legendario reinicia el contador aunque estuviera marcado.
- Si sale un premio sin marcar con el inventario lleno, el lote se pausa conservando ese mismo premio hasta liberar espacio (sin re-sortear).
- Mientras este en modo privado (`gacha-filtro-publico: false`), el resto de los jugadores sigue viendo la vitrina clasica de CrazyCrates sin ningun cambio.

## Archivos exactos

| Archivo local | Destino en el servidor | SHA-256 |
|---|---|---|
| `build/runtime/AstralDecor.jar` | `plugins/AstralDecor.jar` | `3b00b3e5eb3e4487fd300b5e643133c7a5e0f49494868f0d867a63dfe2610fa6` |
| `build/mythicmobs/skills/gachas.yml` | `plugins/MythicMobs/skills/gachas.yml` | `7a765e727334e988a094fed93d6a7f44d52d65b001187d60a185da3e7a253ef2` |
| `build/menus/DeluxeMenus/gui_menus/gacha_rpg.yml` | `plugins/DeluxeMenus/gui_menus/gacha_rpg.yml` | `f3fb3c984856f8f8ea241006d25dd59fdce8a08e26f7725b82ef37e048b22cf9` |
| `build/menus/DeluxeMenus/gui_menus/gacha_monturas.yml` | `plugins/DeluxeMenus/gui_menus/gacha_monturas.yml` | `ae18a699c51545aca39cfef2423a60ba5db29d5c9859998570cd2606ca472149` |
| `build/menus/DeluxeMenus/gui_menus/gacha_cosmeticos.yml` | `plugins/DeluxeMenus/gui_menus/gacha_cosmeticos.yml` | `e03c458bdbfa72335ef73126032c4233ddf57f952e5a2468d22fa2d99d265b9c` |
| `build/menus/DeluxeMenus/gui_menus/gacha_cosmeticos_cos.yml` | `plugins/DeluxeMenus/gui_menus/gacha_cosmeticos_cos.yml` | `eac36793e6555eaa237129fcfa888102877f2c5a25b85ccad18c205d8afece65` |
| `build/menus/DeluxeMenus/gui_menus/gacha_monturas_mas.yml` | `plugins/DeluxeMenus/gui_menus/gacha_monturas_mas.yml` | `e38fddf22026dae8ac5f5cb0bf7fe18fceda57ebd94acee2388a348d6d3dd014` |
| `build/lobby/CrazyCrates/crates/gacha_rpg.yml` | `plugins/CrazyCrates/crates/gacha_rpg.yml` | `f517d64164b42425625879b36b5375a77e408ad800be9b98e8815b1389c74ea7` |
| `build/lobby/CrazyCrates/crates/gacha_rpg_garantia.yml` | `plugins/CrazyCrates/crates/gacha_rpg_garantia.yml` | `887b29077c48352b6fae42693e472a0335cdc3c1b0730b86df90124051367c0c` |
| `build/lobby/CrazyCrates/crates/gacha_rpg_suerte.yml` | `plugins/CrazyCrates/crates/gacha_rpg_suerte.yml` | `75e9927671b5a36bd6ae3ac3d1d0f2a11a0dfefd13982affe3a64b9cc620857e` |
| `build/lobby/CrazyCrates/crates/gacha_rpg_garantia_suerte.yml` | `plugins/CrazyCrates/crates/gacha_rpg_garantia_suerte.yml` | `887b29077c48352b6fae42693e472a0335cdc3c1b0730b86df90124051367c0c` |
| `build/lobby/CrazyCrates/crates/gacha_monturas.yml` | `plugins/CrazyCrates/crates/gacha_monturas.yml` | `bee0c7e8308be2231ca7c5bd91d09a84d7a718ee1ea5a7abac270ca57be3c4ca` |
| `build/lobby/CrazyCrates/crates/gacha_monturas_garantia.yml` | `plugins/CrazyCrates/crates/gacha_monturas_garantia.yml` | `8732c3e95e65e6063c7468bf7f08e5a16cb64a160c0514ea9bc0311740c87102` |
| `build/lobby/CrazyCrates/crates/gacha_monturas_suerte.yml` | `plugins/CrazyCrates/crates/gacha_monturas_suerte.yml` | `11dbdb23cfd04ec8b972e93af3a924dccf6ff7b842abdb22590c068badecfbc0` |
| `build/lobby/CrazyCrates/crates/gacha_monturas_garantia_suerte.yml` | `plugins/CrazyCrates/crates/gacha_monturas_garantia_suerte.yml` | `8732c3e95e65e6063c7468bf7f08e5a16cb64a160c0514ea9bc0311740c87102` |
| `build/lobby/CrazyCrates/crates/gacha_cosmeticos.yml` | `plugins/CrazyCrates/crates/gacha_cosmeticos.yml` | `345f253e48918972e34db062b3d4b9d53e50a0202dfb2fbc6b29838ef5c57c35` |
| `build/lobby/CrazyCrates/crates/gacha_cosmeticos_garantia.yml` | `plugins/CrazyCrates/crates/gacha_cosmeticos_garantia.yml` | `8f657a0037893c366f57f3257cbf9858d6c4f20e8ef9371d854b48e09e795595` |
| `build/lobby/CrazyCrates/crates/gacha_cosmeticos_suerte.yml` | `plugins/CrazyCrates/crates/gacha_cosmeticos_suerte.yml` | `c37db9c59cee8effc11013595153469374a4445cce75cc92d4c8060f300617fc` |
| `build/lobby/CrazyCrates/crates/gacha_cosmeticos_garantia_suerte.yml` | `plugins/CrazyCrates/crates/gacha_cosmeticos_garantia_suerte.yml` | `8f657a0037893c366f57f3257cbf9858d6c4f20e8ef9371d854b48e09e795595` |

## Instalacion y pruebas

1. Subir los 19 archivos de la tabla juntos (no mezclar las cajas nuevas con un `AstralDecor.jar` viejo).
2. Reinicio completo (por `AstralDecor.jar` 1.26.0) y luego `crates reload`, `dm reload`, `mm reload`.
3. Comprobar con `/gachafiltro estado` que siga en **PRIVADO**.
4. Probar como `ByTrainx` abriendo cualquier gacha -> **Premios y Auto-eliminar** (o `/gachafiltro`), marcar ítems / rarezas y tirar x1 y x10.
5. Cuando des el OK para abrirlo a todos: ejecutar `/gachafiltro publico si` (no hace falta reiniciar) y anunciar en Discord.
