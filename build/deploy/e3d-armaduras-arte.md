# E3d — Autoevaluación honesta: 12 Armaduras Nuevas (Tercera Vuelta)

## Qué cambió de raíz respecto a E3c
Tomando el feedback directo del dueño (*"muy pixeladas, rectas; Nigromante gusta pero mejorar las calaveras; retocar todas y comparar con más armaduras actuales"*), se rehizo el motor de escultura 3D y pintura en `datapack-src/armaduras_nuevas.py` sin tocar `armaduras_geo.py` ni alterar el pipeline de `armaduras_t6_10.py`:

1. **Texturas 4x más densas y degradados continuos (cero ruido, cero bandas duras):**
   - El atlas `256×256` pasó de `PPU = 2` (17–23 % aprovechado en E3c) a **`PPU = 4`** en caras principales (`36–48 %` aprovechado gracias a empaquetado diferido por altura + deduplicación por hash), igualando **1:1** la densidad del horneado `K = 4` (`256×128`) y duplicando la nitidez lineal de los cascos 3D.
   - Se reemplazó el sombreado cuantizado de 5 pasos por **interpolación RGB continua** (luz direccional arriba-izquierda, sombra fría abajo-derecha, curvatura cilíndrica, brillo especular diagonal, bisel limpio y desgaste sutil en aristas).
   - Se eliminaron por completo los patrones ruidosos/rayados de E3c (pelaje tipo código de barras en Eclipse, estática 4×4 en Dragón Estelar, manchas/bloques planos en Gólem y rayas/puntos sueltos en Espectro).
   - **Glowmask selectivo y fino:** únicamente en ojos rasgados, runas grabadas, fisuras finas de magma, rayos, constelaciones y bruma suave de borde — sin bloques sólidos brillantes.
2. **Escultura 3D orgánica (59 a 110 cubos rotados por set vs 28–49 en E3c):**
   - Se descartó el cubo único `9.6×9.6×9.6` con visera genérica repetida de E3c. Cada casco tiene arquitectura propia con cejas inclinadas en V, carrilleras anguladas, coronas en abanico, alas de 5 plumas escalonadas o cuernos curvos continuos de 5 segmentos.
   - Peto en capas reales: cota de malla o tela base interior + placas pectorales anguladas en V + biseles finos (`0.5–0.65` u) + lames abdominales + cinturón en V + hombreras de 3 placas solapadas dentro del margen `CAP = 4.5` para que el horneado proyecte profundidad y sombras reales sin recortar las hombreras.
   - Detalles específicos pedidos:
     - **Nigromante:** **calaveras 3D reales** en ambos hombros (cráneo abovedado, arcos superciliares, cuencas oculares negras hundidas con punto esmeralda, pómulos, fosa nasal, **mandíbula separada y 7 dientes individuales en 3D**), más calavera mini en la hebilla, costillas 3D en relieve y capa con jirones en V.
     - **Espectro:** **máscara 3D de porcelana esculpida** (frente curva, cuencas almendradas hundidas, pómulos en ángulo, tabique nasal y mentón en V) bajo capucha curva continua de 6 segmentos, tiras colgantes 3D en V y bruma fina sólo en los bajos.
     - **Eclipse:** cabeza de lobo 3D integrada (hocico afinado en 2 segmentos, trufa oscura, mejillas peludas en ángulo, colmillos blancos y orejas triangulares con interior oscuro), pelaje en mechones suaves y media luna dorada.
     - **Gólem de Hierro:** acero cepillado limpio sin ruido, 3 placas apiladas por hombrera, **remaches 3D en relieve** en casco, peto y hombreras, y aro de bronce/latón rodeando el núcleo rojo.
     - **Reliquia Antigua:** sillares tallados con grietas finas, runas doradas grabadas y **hilos/lianas de musgo 3D delgados (`0.5–0.65` u)** cayendo alrededor del rostro, hombros y pecho.

## Iteración y correcciones aplicadas tras la inspección visual de E3d
Al revisar la primera pasada de los 6 renders (`armaduras-nuevas-detalle.png`, `armaduras-nuevas-vs-actuales.png`, `armaduras-nuevas-1/2/modelo/iconos.png`), se detectaron y corrigieron antes de cerrar:
- **Nigromante:** en la primera pasada el manto oscuro del hombro cubría la mandíbula de las calaveras 3D; se movió el manto detrás (`z=-1.6`) y se adelantó la calavera (`cz=-2.05`, `PPU=4`) para que cráneo, cuencas, mandíbula separada y dientes queden 100 % visibles tanto en modelo 3D como horneados. También se suavizó la caída trasera de la capucha.
- **Espectro:** se cerró la muesca que se veía en la vista de costado de la capucha picuda, se re-centró la simetría de las cuencas oculares detrás de pómulos/cejas y se eliminaron los puntitos blancos sueltos en el torso dejando una bruma continua suave en el borde inferior.
- **Eclipse:** se bajó e integró el hocico con mejillas peludas anguladas para eliminar el efecto "repisa" en el perfil lateral y se marcó el interior oscuro de las orejas.
- **Dragón Estelar:** se estilizó el hocico y se sumaron ojos de dragón 3D cian bajo cejas amatista prominentes para que la mirada lea de frente y 3/4.
- **Vacío, Escarcha, Reliquia y Gólem:** mayor contraste entre placas oscuras y runas/bronce/pelaje blanco; ajuste de hilos de musgo para no tapar los ojos de Reliquia.
- **Iconos de botas y encuadre de zooms:** cámara de botas ajustada a `pitch=-8°` (muestra punteras y espinilleras sin mostrar suela ni tapa plana) y zoom `scale=12.6` para encuadrar cuernos/coronas altos con aire arriba.

---

## Autoevaluación honesta set por set frente a las 13 armaduras actuales
Comparadas en `build/previews/armaduras-nuevas-vs-actuales.png` contra **Destructor, Manto Mortal, Absolución, Redentor, Justiciero, Embestida, Portador de Luz, Nebulosa, Archievocador, Cultista, Verdugo Dorado, Kintsugi y Señor Oscuro** (mismo render `G.render_view`, mismo tamaño y horneado `K=4`) y en zoom directo contra **Destructor** en `build/previews/armaduras-nuevas-detalle.png`:

| # | Set | Cubos | ¿Compite con las T6–T10 actuales? | Evaluación honesta (fortalezas y límites reales en vanilla) |
|---|---|---|---|---|
| 1 | **Set de la Colmena** | 110 | **Sí** | Gran salto frente a E3c: casco quitinoso facetado con 6 ojos rubí 3D en arco, mandíbulas curvas de 3 segmentos y antenas fluidas de 5 segmentos. La quitina iridiscente lee muy limpia frente a `Nebulosa`. *Límite vanilla:* las 6 patas largas de araña lucen completas en el modelo 3D y en el icono de pechera; en el jugador horneado quedan los anclajes rubí dorsales por límite de caja vanilla. |
| 2 | **Set del Eclipse** | 77 | **Sí** | Pelaje mucho más orgánico (sin rayas), hocico y orejas de lobo bien reconocibles de frente y costado, colmillos nítidos y media luna dorada muy legible sobre acero nocturno. *Punto a vigilar:* la cabeza de lobo sigue siendo voluminosa de costado (propio de una piel de lobo sobre yelmo), pero mantiene buena proporción frente a `Verdugo Dorado` y `Señor Oscuro`. |
| 3 | **Set de las Brasas** | 78 | **Sí (de los más fuertes)** | Compite cara a cara con `Destructor` en el zoom: cuernos curvos de 5 segmentos, yelmo con ceja en V feroz y fisuras de magma delgadas sobre obsidiana biselada. Silueta y contraste muy sólidos en todas las vistas. |
| 4 | **Set del Vacío** | 74 | **Sí** | La corona gótica amatista en abanico con cristal cian y las placas de obsidiana oscura con runas finas superan ampliamente a E3c y se diferencian bien de `Nebulosa`. *Límite vanilla:* los cristales flotantes externos lucen en el modelo 3D y el icono de pechera; el hombro horneado conserva los cristales interiores dentro de `CAP`. |
| 5 | **Escarcha Eterna** | 70 | **Sí** | Corona de 7 agujas de hielo facetadas con silueta majestuosa, acero glacial con brillos limpios y cuello de pelaje blanco escarchado con buen contraste. Se sostiene bien al lado de `Justiciero` y `Absolución`. |
| 6 | **Tormenta** | 74 | **Sí (muy sólido)** | Las alas de 5 plumas escalonadas (oro y cian) y la cresta curva le dan una silueta heroica de primer nivel; contrasta de forma mucho más pulida que `Portador de Luz` y tiene rayos finos legibles sin saturar. |
| 7 | **Paladín Solar** | 77 | **Sí (de los más fuertes)** | Yelmo serafín biselado con cruz dorada, diadema solar y alas de 5 plumas en marfil y oro bruñido; tabardo en V delantero y trasero. Compite directamente con `Absolución` y `Justiciero`. |
| 8 | **Nigromante** | 108 | **Sí (estrella de la tanda)** | Responde al pedido puntual del dueño: **calaveras 3D reales** en ambos hombros con cráneo, cuencas hundidas con brillo esmeralda, nariz, mandíbula separada y dientes 3D visibles incluso en el horneado K=4; costillas en relieve, minicalavera en hebilla, capucha profunda y capa con jirones. A la altura de `Manto Mortal` y `Señor Oscuro`. |
| 9 | **Reliquia Antigua** | 68 | **Sí** | Dejó atrás el aspecto de "bloques apilados": piedra tallada con sillares y grietas finas, runas doradas grabadas y hilos delgados de musgo 3D que enmarcan rostro y hombros. Identidad muy distinta al resto del servidor. |
| 10 | **Gólem de Hierro** | 81 | **Sí** | Uno de los mayores rescates desde E3c: acero cepillado limpio sin ruido ni manchas, placas apiladas en hombros, remaches 3D reales en casco/pecho/hombros y aro de bronce rodeando el núcleo rojo. Comparable en pesadez limpia a `Embestida` y `Redentor`. |
| 11 | **Espectro** | 62 | **Sí** | Rescate completo respecto a E3c: máscara 3D de porcelana con volumen real (cejas, cuencas hundidas, nariz, pómulos y mentón), capucha curva picuda continua sin huecos y sudario con tiras colgantes en V y bruma suave. *Límite vanilla:* la profundidad extrema de las tiras laterales flotantes se aprecia completa en el modelo 3D; en el jugador horneado se proyectan sobre costados y cintura. |
| 12 | **Dragón Estelar** | 88 | **Sí** | Escamas grandes suaves sin estática, cabeza de dragón 3D con hocico estilizado, ojos cian 3D bajo cejas amatista, mandíbula con colmillos y cuernos curvos de 5 segmentos. *Límite vanilla:* las alas chicas de dragón lucen abiertas en el modelo 3D y en el icono de pechera, y como placas plegadas en la espalda horneada. |

---

## Entregables generados y verificados
- Generador: `datapack-src/armaduras_nuevas.py` (`datapack-src/armaduras_geo.py` no necesitó modificaciones).
- Modelos y texturas originales (`256×256`, `PPU=4` + glowmask fino): `datapack-src/pack-source/armaduras_nuevas/modelos/<id>.{geo.json,png}` y `<id>_glowmask.png` (12 sets).
- Salidas horneadas listas para integrar (`K=4`, `256×128` humanoid/leggings + casco 3D + 48 iconos 72×72): `datapack-src/pack-source/armaduras_nuevas/{equipment,items,models,textures}/`.
- 6 hojas de vista previa en `build/previews/`:
  - `build/previews/armaduras-nuevas-1.png` (sets 1–6 horneados: frente, costado, espalda + 4 iconos)
  - `build/previews/armaduras-nuevas-2.png` (sets 7–12 horneados: frente, costado, espalda + 4 iconos)
  - `build/previews/armaduras-nuevas-vs-actuales.png` (comparativa 5×5: **13 armaduras actuales** vs **12 nuevas**, mismo render y tamaño)
  - `build/previews/armaduras-nuevas-detalle.png` (zoom cercano de casco y pechera de cada una de las 12 nuevas al lado de **Destructor**)
  - `build/previews/armaduras-nuevas-modelo.png` (los 12 modelos 3D originales sin hornear: frente y espalda)
  - `build/previews/armaduras-nuevas-iconos.png` (48 iconos volumétricos 72×72)

## Verificaciones
- `python datapack-src/armaduras_nuevas.py`: 12 sets generados sin errores (59–110 cubos por set, atlas 256×256 entre 35.5 % y 47.5 %).
- `python datapack-src/armaduras_t6_10.py`: confirmado sin regresiones ni cambios en las armaduras T6–T10 actuales.
- `python tools/verificar_terceros.py`: repo público limpio, cero arte privado o de terceros en archivos versionados.

## Despliegue pendiente
Esta entrega es **únicamente arte, modelos originales, horneado base en `pack-source/armaduras_nuevas/` y vistas previas** (sin tocar ítems, recetas, plugins, el ZIP FINAL ni R2). No requiere subida al servidor, ni R2, ni reinicio hasta que el dueño apruebe las nuevas vistas previas y Claude indique la integración al resource pack y al datapack.
