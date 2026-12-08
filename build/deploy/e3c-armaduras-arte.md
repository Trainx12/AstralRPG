# E3c — Autoevaluación honesta: 12 Armaduras Nuevas (Segunda Vuelta)

## Resumen técnico
Las 12 armaduras fueron reconstruidas desde cero con la **misma técnica de las T6–T10 actuales** (`Destructor`, `Manto Mortal`, `Absolución`):

1. **Modelos 3D GeckoLib originales (`.geo.json`)** en `datapack-src/pack-source/armaduras_nuevas/modelos/` con jerarquía estándar (`bipedHead`, `bipedBody`, `bipedRightArm`, `bipedLeftArm`, `bipedRightLeg`, `bipedLeftLeg`, `armor*Boot`), entre 28 y 49 cubos esculpidos por set, más hueso `armorDecor` para ornamentos externos amplios (patas de araña, alas de dragón, cristales flotantes, caída baja de capa) que se aprecian en el modelo 3D y en los iconos sin aplastar la caja torácica vanilla durante el horneado.
2. **Texturas originales 256×256 + glowmask 256×256** pintadas con paletas acotadas de 6–7 tonos por material (con desplazamiento de matiz en luces y sombras), biseles suaves, pliegues de tela, pelaje vertical orgánico, escamas, piedra tallada con musgo, grietas de magma conectadas y cero ruido aleatorio.
3. **Horneado exacto con `armaduras_t6_10.py`** (`bake`, `to_img`, `helmet_model`, `K = 4` → texturas `humanoid` y `humanoid_leggings` en **256×128** + casco 100% 3D en `models/item/<id>_helmet_3d.json`).
4. **Cobertura completa sin piel expuesta**: brazos blindados hasta `y = 11.1`, torso `11.4..24.4`, piernas `0.0..12.2` y botas `-0.5..5.3`. Cero piel visible en muñecas, cuello o tobillos.
5. **48 iconos volumétricos 72×72** renderizados directamente desde cada pieza 3D (casco, pechera, pantalones, botas) con contorno oscuro de 2 px y compensación de brillo en sets oscuros.

## Correcciones realizadas tras la primera inspección de esta vuelta
Durante la revisión visual de las 5 hojas de vista previa se detectaron y corrigieron antes de cerrar:
- Se eliminó el borde negro duro en caras externas de los cubos para lograr un sombreado integrado como en `Destructor`/`Manto Mortal`/`Absolución`.
- Se unieron las patas de araña de **Colmena**, los cuernos de **Brasas** y **Dragón Estelar** con segmentos 3D conectados (`add_sym_limb`) sin huecos.
- Se rediseñaron las viseras de **Brasas**, **Vacío**, **Escarcha**, **Tormenta**, **Paladín Solar** y **Reliquia Antigua** con ceja baja y ojos rasgados feroces (evitando la expresión cuadrada/robótica).
- Se reemplazaron los barrotes de las alas en **Tormenta** y **Paladín Solar** por plumas planas anchas solapadas con textura de barbas.
- Se corrigió la caída trasera de las capuchas de **Nigromante** y **Espectro** para que caigan pegadas a la nuca sin separación en la vista de costado.
- Se quitó el patrón en zigzag de humo horizontal de **Espectro** (parecía tejido) y se reemplazó por neblina vertical sutil en los bordes bajos, dejando brillar la máscara de porcelana.
- Se cambió el pelaje de **Eclipse** de patrón en grilla a mechones verticales orgánicos.
- Se ajustó la cámara de los iconos de **botas** (`pitch = -22°`) para mostrar punteras y caña blindada desde arriba en lugar de la suela.

---

## Evaluación honesta set por set frente a las T10 actuales

| # | Set | ¿Al nivel de T10? | Evaluación honesta (fortalezas y límites reales en Minecraft vanilla) |
|---|---|---|---|
| 1 | **Set de la Colmena** | **Sí** | Casco 3D con 6 ojos rubí en relieve, colmillos curvos y antenas quitinosas muy reconocible; paleta violeta/lavanda limpia y espalda con anclajes rubí. *Límite vanilla:* las 6 patas de araña largas lucen completas en el modelo 3D (`armaduras-nuevas-modelo.png`) y en el icono de pechera; en el jugador horneado solo permanecen sus bases dorsales en la espalda por límite de la caja vanilla del torso. |
| 2 | **Set del Eclipse** | **Sí** | Capucha de lobo 3D con hocico, nariz, ojos de la piel, orejas puntiagudas y colmillos muy fiel al concepto; media luna dorada en pecho, capa oscura con borde plateado y cero piel. El pelaje vertical lee bien de frente, costado y espalda. |
| 3 | **Set de las Brasas** | **Sí** | Uno de los más fuertes de la tanda: cuernos curvos gruesos de 3 segmentos con punta incandescente al mismo nivel visual que `Destructor`, visera ardiente agresiva, obsidiana con venas de magma conectadas y espinas dorsales. |
| 4 | **Set del Vacío** | **Sí** | Corona amatista almenada con cristal cian central y ojos feroces muy nítidos; runas cian y arnés en X bien definidos sobre obsidiana. *Límite vanilla:* los cristales flotantes sobre los hombros lucen en el modelo 3D y el icono de pechera, no fuera de la caja del brazo horneado. |
| 5 | **Escarcha Eterna** | **Sí** | Corona de picos de hielo facetados, corazón cristalino brillante, cuello/puños de pelaje escarchado y acero glacial muy legible junto a `Absolución`. Los picos de los hombros se comprimen limpiamente en el horneado K=4 sin romper el brazo. |
| 6 | **Tormenta** | **Sí** | Contraste cobalto/oro/rayo cian muy heroico; las alas de rayo anchas en el casco, la cresta dorada y los rayos en pecho y hombreras lo ponen a la altura de las T10 en silueta y acabado. |
| 7 | **Paladín Solar** | **Sí** | Paleta marfil y oro solar muy limpia (compite directamente en presencia con `Absolución`), yelmo templario con alas de Valquiria planas escalonadas, sol radiante en el pecho y tabardo frontal/trasero dorado. |
| 8 | **Nigromante** | **Sí** | Comparado directamente con `Manto Mortal`, la capucha caída hacia atrás, los ojos esmeralda en sombra profunda, las hombreras de calavera en hueso y la caja torácica esculpida sobre túnica oscura logran el mismo nivel de atmósfera y volumen. |
| 9 | **Reliquia Antigua** | **Sí** | Muy original frente a las T10 existentes: monolito escalonado de piedra en el casco, lianas de musgo 3D colgando, bloques tallados con juntas y runas doradas brillantes bien legibles desde frente, costado y espalda. |
| 10 | **Gólem de Hierro** | **Sí** | Silueta pesada e inconfundible: visor industrial con rendija roja, pernos laterales, placas remachadas, núcleo rojo en el pecho y rejillas de calor rojas en la espalda. |
| 11 | **Espectro** | **Sí** | Tras quitar las bandas horizontales y ajustar la caída de la capucha, la máscara blanca de porcelana esculpida destaca de forma dramática contra el sudario negro-pizarra con pliegues y neblina sutil en los bordes. |
| 12 | **Dragón Estelar** | **Sí** | Cabeza de dragón 3D con hocico, mandíbula y cuernos curvos hacia atrás muy distintiva; escamas índigo/violeta limpias con constelaciones selectivas en pecho y hombros. *Límite vanilla:* las alas chicas se ven completas en el modelo 3D y en el icono de pechera, y como placas plegadas en la espalda horneada. |

---

## Entregables generados y verificados
- Generador: `datapack-src/armaduras_nuevas.py` (reutiliza `armaduras_t6_10.py` y `armaduras_geo.py`).
- Modelos y texturas originales: `datapack-src/pack-source/armaduras_nuevas/modelos/<id>.{geo.json,png}` y `<id>_glowmask.png` (12 sets).
- Salidas horneadas listas para integrar (sin tocar el pack FINAL ni el datapack): `datapack-src/pack-source/armaduras_nuevas/{equipment,items,models,textures}/`.
- Vistas previas:
  - `build/previews/armaduras-nuevas-1.png` (sets 1–6 horneados: frente, costado, espalda)
  - `build/previews/armaduras-nuevas-2.png` (sets 7–12 horneados: frente, costado, espalda)
  - `build/previews/armaduras-nuevas-vs-actuales.png` (comparativa directa contra Destructor, Manto Mortal y Absolución)
  - `build/previews/armaduras-nuevas-modelo.png` (los 12 modelos 3D originales sin hornear)
  - `build/previews/armaduras-nuevas-iconos.png` (48 iconos 72 px volumétricos)

## Despliegue
Esta tanda es **solo arte, modelos originales y vistas previas** (sin ítems, sin recetas, sin plugins, sin cambios en el pack FINAL ni en el servidor). No requiere subida al servidor, ni R2, ni reinicio todavía hasta que el dueño apruebe las vistas previas y Claude indique la integración al pack y al datapack.
