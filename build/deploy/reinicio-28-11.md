# Actualizacion acumulada autorizada — 28/11/2026

El dueno autorizo subir todo, incluidos Combat y XP, y reiniciar si el servidor esta vacio.
Principal: Empower. Aternos sigue como copia historica.

## Comparacion previa con el servidor

Ya activos: AstralProgression 1.6.6 (Combat y bonus x4/x10), AstralClases 1.3.0,
AstralNudillos 1.1.0, AstralDecor 1.24.10, AstralGomera 1.0.0 y AstralTamanos 1.1.0.
Mascotas al reconectar, seguimiento del dueno y Autoventa ya figuran instalados.
El pack configurado es el FINAL privado SHA-1 4ea7ae310735ffafc1e2086830cce2eb7289b31d.
No instalar los builds acumulados antiguos de Items/Decor ni sobrescribir recursos privados.

## Entrega preparada

- AstralProgression 1.6.7: premio ancestral T2 de 10.000 XP base, manteniendo Combat,
  x4/x10, penalizaciones, spawners y reparto. Compilado sobre las fuentes actuales;
  sus recursos proceden del JAR 1.6.6 descargado del servidor.
- MythicMobs: solo cinco modificadores ancestrales pasan de 4 a 0.6666666666666667
  (`add_multiplied_total`); conserva byte por byte el resto del YAML instalado.
- Guia: tres menus y registro aditivo de g_guia_drops en la configuracion vigente.
- Cavernas: se recupera el filtro de roca del taladro que faltaba tras la reconciliacion
  de Combat. Se cambia una funcion del datapack instalado, conservando las otras 18.637 entradas.
- Mochilas: parche 1.0.0-astral.1 ya preparado en plugins/update, verificado por SHA-256.

Generadores:

```text
python datapack-src/deploy_ancestrales.py --java JAVA25 --server PAPER_LOCAL --installed-base COPIA_ACTIVA.jar
python datapack-src/deploy_reinicio_28_11.py --installed RESPALDO --output ENTREGA_PRIVADA
```

Copias instaladas, configuracion reconciliada, ZIP de instalacion y manifest de hashes:
`.local/deploy-all-28/`. No publicar esa carpeta ni el FINAL privado.

## Validacion y pendientes

33 pruebas unitarias aprobadas (Guia, geometria Diamante III, Combat y tiers).
La compilacion de Progression conserva los recursos instalados; cambia solo version,
config ancestral y clases del plugin. Ensayo Paper repetido: 122 comprobaciones y cero fallos.
Pruebas adicionales de Cavernas (3) y suite completa de Minas (10) aprobadas.

## Despliegue verificado

Codigo y fuentes publicados en GitHub Trainx12/AstralRPG. Archivos subidos por el cliente
del proyecto; cada destino fue descargado nuevamente y su SHA-256 coincidio con la entrega.
Reinicio solicitado desde el navegador de Empower con 0 jugadores conectados.
Arranque completado el 28/11 a las 19:00:22 Argentina: `Done (264.796s)`.

- AstralProgression 1.6.7 activo: hash 3e03ade6e0a73ba4ec8ae71c794686aab27ea735d4da02e4fe55db88757bc4cd.
- ExpendableBackpacks 1.0.0-astral.1 activo: hash 82331125472c2e61fc12919c223ab2f10b338838406226c4c08cf38ad8bdc7e7.
- Ambos JAR activos descargados tras reiniciar y comparados. plugins/update quedo vacio.
- DeluxeMenus: 836 menus cargados. Skript: todos los scripts cargados sin errores.
- 21 datapacks activos, incluidos Items, Autoventa, TierSoporte y BalanceMobs.
- Items SHA-256 eef61ce6b96fcc703daaff54fc268fa43ebb42c250a6dbecb66bfa5eafb216ea:
  solo cambia la funcion del taladro, conservando Combat y los demas archivos instalados.
- Registro revisado: cero entradas ERROR y ningun fallo de carga. Permanecen avisos previos
  de opciones antiguas de plugins, condicion constante de Skript y GeoIP de AuthMe.
- No se cambio el pack de R2, no se sustituyeron mundos ni se abrieron funciones privadas.

Evidencia y respaldos privados: `.local/deploy-all-28/verified-final.log`, `active/`, `before/`.
Manifest publico: `build/deploy/reinicio-28-11-manifest.json` (solo rutas y hashes).

Diamante III: ampliacion preparada y publicada en GitHub, pero no instalada. Su plan exige respaldo del sector en vivo,
ByTrainx conectado para WorldEdit y prueba del dueno antes de abrir la ampliacion.
No se sustituye ningun mundo ni se instala el Skript ampliado sin preparar el pozo y sus moldes.
Los cambios previos ajenos al despliegue permanecen en el workspace.

Discord: avisos pendientes; el pedido actual autoriza el despliegue, no el envio de mensajes.
