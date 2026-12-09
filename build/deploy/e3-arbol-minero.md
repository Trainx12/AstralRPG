# E3 — Árbol Minero

Preparado localmente, oculto. No desplegado ni anunciado.

| Archivo local | Destino | SHA-256 |
|---|---|---|
| build/arbol-minero/AstralArbolMinero.jar | plugins/AstralArbolMinero.jar | `a1101d2a6484f7a077d90263f997a5cad0fa93e6b84cb67d45e214af002f25ec` |
| build/arbol-minero/astral_minas.sk | plugins/Skript/scripts/astral_minas.sk | `da6a6067b2b8ec94aa0f96551cf3f7be3d83dda7b1b10bfdc9b717e215da8ce5` |
| build/arbol-minero/principal.yml | plugins/DeluxeMenus/gui_menus/principal.yml | `0307bf64c12a34fa07767ad58484db9ccf924a3fadfd7cfabba5dd1902606e16` |
| build/arbol-minero/guia_astral.yml | plugins/DeluxeMenus/gui_menus/guia_astral.yml | `2b0860c69988a65ae588f88d4a86ae7c8033b0030fc02dc2e0c723f8cb7114a7` |

Requiere Paper 26.1.2 / Java 25, E2 AstralColecciones, AuraSkills, Skript, Vault con
proveedor económico, DeluxeMenus y el AstralMinasLimite vigente. No subir catálogo,
fixtures, reportes ni vistas al servidor. El catálogo/config inicial está dentro del JAR.
Conservar `plugins/AstralArbolMinero/config.yml` y `players/` si existen; respaldarlos.
El script incluye `/subir`, renacer, limpiar piso, recorte 25/11, área y límites actuales.

## Pack (pendiente de base remota)

`build/arbol-minero/pack-delta.zip` NO es un pack instalable. No se verificó el
resource-pack-sha1 remoto. Claude debe leerlo del panel, obtener exactamente ese FINAL
y superponer E2 si aún no está instalado; después aplicar E3:

```text
python datapack-src/arbol_minero.py --jdk <bin-java25> --base-final <FINAL-con-E2.zip> --base-sha1 <sha1-exacto-de-esa-base>
```

El generador exige fuente E2 en la base y hash idéntico; preserva bytes de todas las
entradas fuera del delta E3. Deja FINAL exclusivamente en
`.local/terceros/AstralRPG-privado/build/entregas/e3-arbol-minero/AstralRPG-Textures-FINAL.zip`;
hashes en `build/arbol-minero/pack-base.json`. Claude publica en R2, verifica descarga y
actualiza `resource-pack-sha1`. No usar ZIP público como base ni eliminar componentes previos.

## Instalación y comandos

Confirmar servidor vigente: CLAUDE.md indica Empower, Aternos queda como copia.
No se tocó ninguno. Si Aternos no permite JAR propio, informar bloqueo; sin APIs privadas.
Coordinar apagado/reinicio completo con el dueño (o reinicio diario). Respaldar y subir
los cuatro destinos de la tabla, junto al FINAL y E2 completo si faltaba. No usar PlugMan
ni `/reload` de Bukkit. Nunca sustituir mundos ni Worlds > Upload sobre world.

Tras arrancar, revisar consola, `plugins`, `version AstralArbolMinero`,
`arbolminero publico no`, `colecciones publico no`. No abrir ni anunciar Discord.
Cambios posteriores solo de menús: `dm reload`; script solo: `skript reload astral_minas`
con el JAR E3 ya cargado. El JAR nuevo requiere reinicio. `/arbolminero` abre interfaz.
Admin: `/arbolminero publico si|no` (permiso `astral.arbolminero.admin`).

## Probar en /sala y minas

- `/modo admin`, `/sala`, `/arbolminero`: ver marco, constelación, iconos 72 px y lore.
- `/menu` → Guía, Shift derecho abre árbol; Shift izquierdo E2 y clics E1 siguen funcionando.
- Guía Astral: Shift derecho en primera tarjeta; revisar navegación normal.
- Con otra cuenta incluso OP: sin acceso ni bonus; probar abrir/cerrar y dejar privado.
- Comparar retroactivo y polvo; reconectar/reiniciar: no vuelve a dar la semilla.
- Comprar nodos, dependencias, puntos, costos; seleccionar una activa; Shift clic en reinicio:
  cobra `1000 × nivel` plata y devuelve exactamente el polvo gastado.
- Survival: mina con pico; Pulso 3×3 5 s, Lluvia doble drop 10 s, Ojo 15 s personal.
- Minas: taladros 2×1/2×2/3×3/4×4 en bordes/piso, Pulso nunca reduce área existente;
  Fortuna/Lluvia pasan por am_give y AstralMinasLimite, incluso sobrantes/autoventa.
- Venta rápida: bonus hasta +9% sobre precio recortado y renacer; bosque sin bonus.
- Probar `/subir`, renacer, limpieza de piso y evacuación al reset; no cambian sus reglas.
- Verificar con protecciones remotas de Survival y todos los plugins del servidor.

Balance y límites: `docs/ARBOL_MINERO.md`. Ensayo local: `build/arbol-minero/pruebas.json`.
Revisión visual en cliente y despliegue siguen pendientes; la vista PNG es una composición.

## Verificación reproducible

```text
python tools/probar_arbol_minero_paper.py --java <java25.exe> --base <Paper-local> --node <node.exe> --node-modules <node_modules>
python -m unittest test_minas_diamante3 test_minas_subir test_economia
python tools/verificar_terceros.py
```

El comando unittest se ejecuta con `datapack-src` en PYTHONPATH. Paper: 34 controles
de runtime, tres de Skript y tres de entrega correctos. Incluye conservación de
96 unidades al duplicar una pila de 48, privacidad, reconexión y protecciones de eventos.
Mil eventos de minado: 5 ms en este ensayo; no es una medición del servidor remoto.
Regresiones existentes: 26/27; falla previa `test_economia.Skript.test_generado_al_dia`
por salida de economía desactualizada respecto al bonus de mascotas del generador.
Ambos archivos son ajenos y se conservan sin cambios. Vault usa proveedor de prueba.
