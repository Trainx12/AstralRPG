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
Estado remoto se registra al finalizar.

Diamante III: ampliacion preparada pero no instalada. Su plan exige respaldo del sector en vivo,
ByTrainx conectado para WorldEdit y prueba del dueno antes de abrir la ampliacion.
No se sustituye ningun mundo ni se instala el Skript ampliado sin preparar el pozo y sus moldes.
Los cambios previos ajenos al despliegue permanecen en el workspace.

Discord: avisos pendientes; el pedido actual autoriza el despliegue, no el envio de mensajes.
