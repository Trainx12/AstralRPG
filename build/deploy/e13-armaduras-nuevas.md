# E13 — ocho armaduras especiales

Preparado OCULTO, sin desplegar ni R2. Paper 26.1.2 / Java 25.

| Archivo local | Destino | SHA-256 |
|---|---|---|
| `build/armaduras-nuevas/AstralArmadurasNuevas.jar` | `plugins/AstralArmadurasNuevas.jar` | `131144d91c73852f763fffaec70982088bd2b03c8f7dc3fb3aeaafa39b2987f8` |
| `build/armaduras-nuevas/AstralColecciones.jar` | `plugins/AstralColecciones.jar` | `a846f2a3d63b5f2da89b4d3ef09c1212ee2800402269396a1971daea92c9949d` |
| `build/armaduras-nuevas/AstralLore.jar` | `plugins/AstralLore.jar` | `435c53190d490d743322f56c569de46e95084ea74f6d8ce8701b15c9ddb104c8` |
| `build/armaduras-nuevas/AstralRaros.jar` | `plugins/AstralRaros.jar` | `8d6dc5cd527f53daf88c4682156b533e3ace13a7de1547d9c7bf9dbb84dda59a` |
| `build/armaduras-nuevas/AstralSets.jar` | `plugins/AstralSets.jar` | `a88d43c00c508495f8bde28c0140ad5a7c4e563986ea01bbe280dd0ba23a0e62` |
| `build/armaduras-nuevas/config.yml` | `plugins/AstralArmadurasNuevas/config.yml (sólo primera instalación)` | `bca912bd3e63d3cae4c956ec4a5bceb22702b9b7290c30e2ecca9c9aecf217c7` |
| `build/armaduras-nuevas/guia_astral.yml` | `plugins/DeluxeMenus/gui_menus/guia_astral.yml` | `9b2d77d1292501c8c11f83a3ba2cfa636acae0d6cb29e6223c1ff0b212b4fc9e` |
| `build/armaduras-nuevas/pack-delta.zip` | `DELTA: combinar con FINAL verificado; nunca instalar solo` | `e8505914b8563ad1749c59ded07421c48be97b862a0fc3a515e3661dfd78dab2` |
| `build/armaduras-nuevas/principal.yml` | `plugins/DeluxeMenus/gui_menus/principal.yml` | `37e5d9246f2adaacde655e8876b67d0d28459a7e1c4ef81210f75de0edf7e8a0` |

Pruebas: `build/armaduras-nuevas/pruebas.json` (comparar hashes).

# Armaduras nuevas E13

Ocho sets especiales con arte existente de Antigravity E3e. No se dibujó ni modeló.
32 piezas independientes, sin recetas de ascenso. Requisito de Combate T1 canónico,
atributos iniciales T1 x0,9; AstralSets adapta Defensa/vida a `astral.wt` x0,9.
Requiere habilitación de E1 además del interruptor E13 para sus bonus/adaptación.
Ambos privados por defecto. Sólo ByTrainx (nombre/UUID) accede al piloto E13;
ser OP no concede acceso. Admin: `/armadurasnuevas publico si|no`.

| Set | Origen y probabilidad **por pieza** | 2 piezas | 4 piezas |
|---|---|---|---|
| Escarcha Eterna | Yeti de Cumbre, 1/20 | +5% Defensa | Cada 6 golpes marca 1,5 s, ralentiza al máximo; +30% daño al marcado. Jefes sólo reciben la marca, sin estado negativo. |
| Tormenta | Hostiles del Survival con lluvia/tormenta, 1/1000 | +5% daño con lluvia | Cada 5 golpes salta a 3 enemigos adicionales, 6 con lluvia, radio 8; 30% espada del tier por blanco. |
| Paladín Solar | Trainx del Santuario, 1/20 | +5% Defensa | Golpes curan 1% vida máxima al portador/party a 16 bloques; aura +10% Defensa, sin acumular varias auras. |
| Nigromante | Momia de Tumba / Coloso de Minas Olvidadas, 1/40 | +5% Defensa | Cada 3 kills propias, esqueleto aliado 20 s; máximo 3, 20% espada del tier, sin drops ni XP. |
| Reliquia Antigua | Páginas 10/20/30/40; ruinas resueltas 1/8 por pieza, una tirada por ruina | +0,25% estadísticas por página, máximo 5% | +1% estadísticas por página, máximo 40%; reemplaza 2p. |
| Gólem de Hierro | Colección Hierro niveles 3/5/7/10 | +10% Defensa | +30% Defensa total, -15% velocidad; 20% de devolver la mitad del daño efectivo recibido. |
| Espectro | Hostiles del Survival de noche (13000–22999), 1/2000 | +5% velocidad | Invisible para otros jugadores tras agacharse quieto 2 s; primer golpe x2. Moverse, levantarse o recibir daño lo cancela. |
| Dragón Estelar | Dragón del End, 1/200 | +5% daño en el End | Al golpear dispara aliento cada 40 s: cono de 10 bloques, máximo 12 blancos, 80% espada; +10% estadísticas en el End. |

“Estadísticas” significa daño, Defensa, vida máxima, velocidad y maná máximo de
combate. No aumenta economía, botín, minería ni colecciones. Los bonus de daño
2p/4p de Dragón son acumulativos; Reliquia y Gólem reemplazan sus 2p. Defensa usa
el cociente Hypixel sobre `astraldef`, conservando Cocina/Bolsa; no es resistencia
plana. Los porcentajes de vida/velocidad tienen claves propias; maná usa AuraSkills.
Los efectos secundarios no cargan golpes, curas ni invisibilidad. No hay bonus PvP
ni daño a mascotas/NPC/invocaciones; cancelaciones previas se respetan. Cada ola
produce eventos normales de daño. Rareza usa Suerte Mágica de E7/E6 y E8; cada
pieza tira de forma independiente. Raros conserva protección de dueño 60 s y
aviso privado: no anuncios globales ni Discord en esta entrega.

Los hitos entregan casco/pechera/pantalones/botas en ese orden. Se reconocen
páginas/colección anteriores, sin consumirlas. Marca PDC por jugador/pieza;
inventario lleno posterga el premio. No hay fichero paralelo de progreso E13.
Las ruinas resueltas de E10 también se reconocen retroactivamente; una marca por
ruina impide repetir la tirada aunque no salga ninguna pieza. El drop conserva
protección de dueño 60 s. Se registran orígenes en el Bestiario/Colección de Hierro E2 y las tablas en E7;
`/raros armaduras` muestra este catálogo. No se altera el loot histórico.

## Generación y entrega

`python datapack-src/armaduras_nuevas_runtime.py --jdk <bin Java25>` compila los
cinco JAR y genera configuración, delta y variantes de menús desde las salidas
E5 publicadas. No incluye los cambios ajenos pendientes de menus.py/guia_cofre.py.
`/menu` → Armaduras especiales nuevas (slot 40); Guía → Cerrar,
**Shift + clic izquierdo**. Conserva
los clics de pesca/E3 y accesos previos. Catálogo de cofre con panel E8 existente,
fuente separada `astral:e13`, piezas reales; no hay ítems pintados en el fondo.
El tema del panel reutilizado dice Mazmorras: ver arte pendiente.

El aliento conserva su recarga al quitar equipo, cambiar de mundo, reconectar y
reiniciar. Los esqueletos reutilizan la vida canónica de las invocaciones de clase,
con tags/PDC compatibles; siguen al dueño y eligen hostiles cercanos cada segundo.

FINAL: confirmar con el panel el `resource-pack-sha1` efectivamente instalado.
Luego combinar **ese ZIP**, conservando sus entradas ajenas:

```
python datapack-src/armaduras_nuevas_runtime.py --base <FINAL-instalado.zip> --base-sha1 <SHA1-verificado> --final .local/terceros/AstralRPG-privado/build/entregas/e13/AstralRPG-Textures.zip
```

El generador rechaza SHA incorrecto y salida fuera de `.local`. No subir
`pack-delta.zip` como pack completo. Base remota sin confirmar: FINAL pendiente.
Claude sube a R2 al desplegar y verifica descarga/SHA, actualiza
`resource-pack-sha1` en server.properties. No hubo subida a R2 aquí.

Instalar los cinco JAR juntos con el servidor apagado; requiere **reinicio
completo**, coordinado por el dueño/reinicio diario. No `/reload` ni carga de JAR
en caliente. Conservar configs y datos existentes de E1/E2/E7. Sólo copiar config
E13 en primera instalación. Mantener el complemento `zzzzz-AstralRPG-Sets.zip`
instalado según E1 (sin modificar mundos ni reemplazar datapacks ajenos).

Consola al arrancar: `version AstralArmadurasNuevas`, `version AstralSets`,
`version AstralColecciones`, `version AstralRaros`, `version AstralLore`, `armadurasnuevas publico no`,
`sets publico no`, `ascender publico no`, `dm reload`. Revisar errores de carga,
dependencias y eventos; mantener E2/E7/E10 privados. No tocar el servidor en esta
tarea. Si Aternos impide JAR propios, queda bloqueada la instalación en ese hosting;
no usar APIs privadas ni eludir restricciones. Nunca Worlds > Upload ni mundo entero.

## Probar en /sala

- `/modo admin`, `/sala`; `/armadurasnuevas dar <set> <pieza>` para obtener piezas.
  2p/4p, mezclas y requisitos; quitar, morir, reconectar; T1/T5/T10 y lore E1.
- Escarcha sobre mob/jefe inmune, sexto golpe; Tormenta seca/lluvia con 3/6 blancos.
  Daño cancelado por protección no activa procs. Party propia/lejana/PvP.
- Paladín cura y aura sin acumular; Nigromante 3/6/9/12 kills, aliados amigables,
  expiran a 20 s y se retiran al cambiar equipo/mundo/salir.
- Reliquia páginas 0/10/40; Gólem Defensa/penalidad/reflejo; Espectro quieto/movimiento/
  golpe y visibilidad con segundo cliente; Dragón cono, 40 s y bonus sólo en el End.
- Loot de cada jefe y cada condición, protección 60 s/hoppers; hitos con inventario
  lleno, retroactividad y reinicio sin duplicación. Ascender rechaza todas.
- Cliente real: 32 iconos/aspecto puestos, panel/alineación, `/menu` y Guía;
  control fx y requisitos con AuraSkills real. Segundo jugador OP sin acceso privado.

## Arte faltante para Antigravity

Panel propio “Armaduras especiales”, ID de fuente `astral:e13`, para catálogo de
54 slots. Mientras tanto se usa sin modificar el panel E8 de Antigravity. Posiciones
actuales: cada set ocupa dos columnas y dos filas; 10–17/19–26 y 37–44/46–53.
Efectos usan partículas vanilla mínimas; esqueleto aliado vanilla existente, sin
modelo nuevo. Los ocho sets/32 iconos E3e están completos.

## Verificaciones locales

`tools/probar_armaduras_nuevas_paper.py` aprobado en Paper 26.1.2 / Java 25:
149 controles de runtime, 9 de entrega, sin fallas; dos clientes, party real,
E1/E2/E7/E10 reales, reinicio y lectura de datos persistentes. Se verificaron
32 ítems, bonus/Defensa T1/T5/T10, cadenas 3/6, inmunidad por tag, cura/aura cercana
y lejana, esqueletos/expiración, páginas/ruinas/colección, invisibilidad observada
por segundo cliente, aliento/recarga al cambiar equipo, End, arenas, catálogo y
protección de drops. Defensa/gemas: 28/28 regresiones aprobadas.

El progreso inicial del ensayo E10 contiene 39 páginas y una ruina resuelta; la
página 40 se recoge mediante API real. Esto evita cuarenta reemplazos de archivo
seguidos que en un intento Windows bloqueó dentro de E10. No se cambió su sistema
de guardado. Sin errores de plugins en la consola del ensayo final. Hashes exactos
en `build/armaduras-nuevas/pruebas.json`; logs/servidor de prueba sólo en `.local`.

No certifica render con cliente gráfico, el conjunto de plugins remoto completo,
protecciones WorldGuard remotas ni distribución estadística de drops. El reflejo
usa probabilidad 20% de producción: su balance aleatorio queda para la prueba del
dueño. Revisión visual del panel reutilizado y del aspecto puesto, instalación,
consola remota y OK del dueño pendientes. Sin despliegue, R2 ni anuncio público.
