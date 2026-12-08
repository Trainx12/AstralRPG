# E9 — Clanes · 08/12/2026

Preparado, privado por defecto; no desplegado, sin Discord ni R2. Paper 26.1.2 / Java 25.
Servidor principal documentado: Empower; Aternos es copia. Aternos no permite JARs
propios: si se continúa allí, esta instalación queda bloqueada por el hosting.

| Local | Destino | SHA-256 |
|---|---|---|
| `build/clanes/astral_economia.sk` | `plugins/Skript/scripts/astral_economia.sk` | `a18c63125b815163ed318a16057b4bc53d63796d0bd5666be9063fef31042ddd` |
| `build/clanes/AstralClanes.jar` | `plugins/AstralClanes.jar` | `cafb390e89117e66ca08e83d9ff1e37f432fd56bc777e529275bfcb6ccc11739` |
| `build/clanes/AstralColecciones.jar` | `plugins/AstralColecciones.jar` | `cb56103d545b54e0a387db3e2f739907a279d944069d4e43d722fe6e97726fd6` |
| `build/clanes/AstralEstadisticas.jar` | `plugins/AstralEstadisticas.jar` | `999ec959418cbb28e652b870f6e42c3019bc5fe30366764e34d67aebdf5de986` |
| `build/clanes/config.yml` | `plugins/AstralClanes/config.yml (sólo primera instalación)` | `465d9707f128c6ef3f40c0197b3ae5831f1a1e3edf10fe7764d8853af377a7d4` |
| `build/clanes/guia_astral.yml` | `plugins/DeluxeMenus/gui_menus/guia_astral.yml` | `6b15c65b94b77f2971e7b71023f95af2dcc0c041469e5a7b1a92f647f2a0e02c` |
| `build/clanes/pack-delta.zip` | `SOLO combinar sobre FINAL verificado; no instalar solo` | `692996081a90125bb6f4bc365000b0f3cfdea9d735a578a68a65d6e7349e0ee0` |
| `build/clanes/principal.yml` | `plugins/DeluxeMenus/gui_menus/principal.yml` | `0a61c480afa27fe64ffda89c89593246e444544794c41478ddd4b4965555eb42` |

## Instalación por Claude

1. Confirmar servidor principal y versiones. Respaldar sólo los archivos afectados y
   `plugins/AstralClanes/`; nunca sustituir un mundo ni Worlds > Upload.
2. Detener en el reinicio autorizado/diario; subir los tres JARs de esta entrega juntos.
   AstralColecciones añade ProgressEvent sin resembrar estadísticas; AstralEstadisticas
   conserva E8 y entrega finalizaciones una vez. Conservar sus configs/datos existentes.
3. Subir menús y economía. Mantener los nombres registrados en DeluxeMenus. No instalar
   config.yml de nuevo si ya hay estado; confirmar `publico: false`.
4. Para TAB/nonchat usar `tools/preparar_clanes_formatos.py` con copias actuales de sus
   configs y las rutas exactas del formato (ver docs/CLANES.md). Subir los resultados
   privados, conservando LuckPerms, títulos y Dueño. No sustituir configs completas con ejemplos.
5. Confirmar SHA-1 del FINAL instalado en server.properties. Ejecutar
   `tools/preparar_clanes_final.py --base <FINAL-instalado> --sha1 <sha1-verificado> --out <ruta-privada>`.
   Sólo añade bytes del arte E9 de Antigravity; conserva el resto de esa base. Claude
   publica ese FINAL en R2, verifica descarga y cambia resource-pack-sha1 con el server apagado.
6. Iniciar y revisar consola: sin errores de carga/eventos/Economía/Skript; `skript reload
   astral_economia`, `dm reload`, `papi reload`, `tab reload` sólo verifican configs
   después del reinicio. El JAR nuevo requiere reinicio completo, no /reload ni PlugMan.
7. `papi parse ByTrainx %astralclan_tag%`, `clanes publico no`. No abrir al público
   ni anunciar hasta prueba y OK del dueño.

## Probar en /sala

- ByTrainx puede abrir /menu y Guía → Clanes; otra cuenta OP no ve acceso ni usa /clan.
- Crear (25.000 plata), tag único, invitar/aceptar en piloto público sólo en servidor
  local; en remoto la segunda cuenta necesita apertura autorizada. Rangos, expulsión,
  transferencia, salir y disolver con banco/cofre vacíos.
- Depósito y retiro por rango, registro, cofre (izquierdo stack/derecho uno), sin espacio,
  Shift, hotbar, arrastre, segundo miembro, desconexión y reinicio con ítems de meta/PDC.
- Chat general conserva prefijos/títulos/Dueño; /cc y chat de clan sólo a habilitados.
  Tag en TAB, cambio de color al desbloquearlo. Cliente visual real pendiente.
- XP por minería/pesca con E2 abierto, jefe, final de mazmorra con Estadisticas, misiones,
  nivel, slots, +% plata. E4 y criaturas E5 deben llamar la API al implementarse.
- PvP de compañeros en `world`, flechas incluidas; arena/duelo conserva sus reglas.
- Si hay journal al arrancar: queda bloqueado. Seguir recuperación manual de docs/CLANES.md;
  no borrar journal automáticamente ni repetir operaciones inciertas.

## Arte faltante para Antigravity

No se dibujó arte. Se usan `clan_estandarte`, `clan_cofre`, `clan_banco` y el panel E9.
Misiones, nivel y navegación usan provisionalmente `clan_estandarte` en slots
27/29..31/40/45/48/50/53. Faltan iconos específicos `clan_misiones`, `clan_nivel`,
`clan_ranking`, `clan_anterior`, `clan_siguiente`, `clan_cerrar` si el dueño quiere diferenciarlos.

## Verificaciones locales

Paper 26.1.2 / Java 25: 85 comprobaciones de runtime, 12 de entrega y una de
Skript, sin fallas. Dos clientes, Essentials real vía Vault, cofre con meta/PDC,
reconexión, dos reinicios y bloqueo por journal pendiente. E2/Estadisticas reales.
Supervivencia y flechas recorren eventos Bukkit; la exclusión de arena se comprueba
directamente en el listener E9 para separar la invulnerabilidad de teletransporte
de Essentials. Los comandos del fixture usan PluginCommand síncrono porque Paper
difiere performCommand anidado. No certifica el conjunto remoto ni el cliente visual.

```text
python tools/probar_clanes_paper.py --java <java25.exe> --base .local/testsrv --node <node.exe> --node-modules .local/asw-test/node_modules
```

## Pendientes y límites

Base FINAL remota no verificada; no se armó ni publicó un FINAL sobre una base supuesta.
Sin carga/consola remota ni cliente visual. E4/E5 aún no implementados: API lista,
sin simular cazas/criaturas; pesca vanilla entra por E2. Guerra territorial sólo diseño.
La recuperación de caídas en medio de Vault/inventario es conservadora: journal bloquea
todo hasta reconciliación manual, sin prometer atomicidad distribuida con Essentials.
Progreso de actividades se guarda cada 30 s; movimientos de plata/ítems son sincrónicos.
