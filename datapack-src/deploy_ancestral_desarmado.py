"""Entrega del arreglo de trackers: no contiene modelos ni configuraciones privadas."""
from hashlib import sha256
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main():
    jar = ROOT / 'build/tamanos/AstralTamanos.jar'
    digest = sha256(jar.read_bytes()).hexdigest()
    text = f'''# Jefes ancestrales desarmados — 01/12/2026

Preparado localmente. Despliegue y comprobacion visual remotos pendientes de Claude.
La documentacion identifica Empower como principal y Aternos como copia: confirmar la instancia al instalar.

## Causa medida

Paper 26.1.2, BetterModel 3.6.0 y MythicMobs 5.13.0, con la copia privada de skills del servidor.
Spawn por `mm mobs spawn`, seis chunks activos: los cinco ancestrales y el Yeti comun de control.
Durante los primeros 15 segundos y el teleport, AstralTamanos 1.1.0 no cambia las escalas: `ajustados 0`.
La recarga real del chunk restaura/recrea trackers con el mismo UUID. En ese proceso aparecen trackers
con escala de entidad 1 antes de recuperar el atributo final. Ejemplo Yeti: 2,454302 -> 1 -> 2,454302;
su scaler total pasa de 1,714116 a 0,698413 y vuelve a 1,714116.
La version vieja observa cada 40 ticks y guarda la escala por UUID: puede perder ese ciclo y el tracker
nuevo con la misma escala final. La descarga/recarga depende de la fase de ese reloj: en una corrida
sus redibujados quedaron en 6; en otra llegaron a 12. La regresion determinista cierra cada tracker
y ejecuta su AST_MODEL vigente en el mismo tick (mismo UUID y escala final): 1.1.0 queda en 6 redibujados,
sin actualizar ninguna de las seis identidades nuevas. Esa comprobacion falla con 1.1.0.
Esto reproduce un camino que deja piezas sin actualizar; no demuestra que cada caso visual remoto tenga esta causa.

AstralTamanos 1.2.0 escucha CreateEntityTrackerEvent, registra cada tracker por identidad y vigila su
escala cada tick. Ante un tracker nuevo o cambio, pide forceUpdate(true) y lo repite dos ticks despues.
Retira trackers cerrados y desregistra su listener al apagar. No duplica el atributo de entidad al
leer ModelScaler: scaler().scale(tracker) ya lo incluye.
La formula de tamanos y las skills de modelo conservan el alto visible actual, hasta 6 bloques;
no se modifica vida, dano, fases ni afijos.

## Archivos exactos

| Local | Destino remoto | Aplicacion |
|---|---|---|
| `build/tamanos/AstralTamanos.jar` (1.2.0) | `/plugins/update/AstralTamanos.jar` | Reinicio diario de las 05:00, segun el plan autorizado |

SHA-256 del JAR: `{digest}`.

No requiere cambiar config.yml, datapack, modelos ni resource pack. No requiere subir YAML.
Se ejecuto `python mobs/mythic.py`: sus salidas quedaron sin diferencias.
No corresponde regenerar el pack privado porque no cambia ningun asset.

## Bloques de MythicMobs

**Ningun bloque cambia en esta entrega.** Conservar completos los archivos PRIVADOS vigentes
`plugins/MythicMobs/skills/astral.yml` y `plugins/MythicMobs/mobs/astral.yml`.
No reemplazarlos por los del build publico ni por una entrega privada antigua.
La prueba parte de las cinco skills ya instaladas:

- `AST_MODEL_astral_momia_ancestral_mundo`
- `AST_MODEL_astral_yeti_ancestral_mundo`
- `AST_MODEL_astral_golem_forja_ancestral_mundo`
- `AST_MODEL_astral_cangrejo_ancestral_mundo`
- `AST_MODEL_astral_chaman_ancestral_mundo`

## Instalacion y verificacion

1. Respaldar el JAR vigente y comprobar que hay una sola copia activa de AstralTamanos.
2. Subir exclusivamente el JAR a `/plugins/update/AstralTamanos.jar` con el nombre exacto del JAR activo.
   Paper reemplaza el JAR en el reinicio. Si Aternos no permite subir JAR propios, no eludir la restriccion:
   esta entrega requiere el panel del principal que admita plugins propios.
3. No ejecutar `/reload`, PlugMan ni `mm reload`: no cargan una version nueva del plugin.
   Esperar el reinicio programado de las 05:00 indicado por el plan; confirmar esa tarea en el panel,
   pues hay horarios historicos distintos en la documentacion. No apagar/reiniciar por cuenta propia.
4. Tras arrancar, revisar consola: AstralTamanos v1.2.0 habilitado y modelos leidos, sin errores nuevos
   del plugin. Ejecutar `version AstralTamanos` y `tamanos`.
5. En la sala de administrador y sin abrir el evento al publico, generar cada jefe con
   `mm mobs spawn <ID> 1 <mundo>,<x>,<y>,<z>`; IDs: `astral_momia_ancestral`, `astral_yeti_ancestral`,
   `astral_golem_forja_ancestral`, `astral_cangrejo_ancestral`, `astral_chaman_ancestral`.
   Comparar con `astral_yeti`. Observar al aparecer, a los 3 y 15 s, fases, afijos y teleport;
   alejarse para descargar el chunk y volver. `tamanos` debe contar redibujados nuevos al recrear trackers.
6. Confirmar visualmente cabeza/brazos unidos y tamano conservado con un cliente real.
   No sustituir mundos ni usar Worlds > Upload en world. No hay archivos de mundo que subir.
7. Cuando quede en vivo y comprobado, Claude debe anunciar el arreglo en Discord segun CLAUDE.md.
   Texto preparado: «Corregimos una causa que separaba las piezas de los jefes ancestrales al cargar la zona».

## Prueba repetible

Desde la raiz, con el Paper local apagado y las dependencias Python del proyecto disponibles:

```text
python datapack-src/tamanos_runtime.py --jdk <JDK25/bin>
python tools/probar_ancestrales_paper.py --java <JDK25/bin/java.exe> --server .local/testsrv --label nueva
```

El script requiere `terceros.privado()/build/models` y la copia de skills del servidor en
`.local/ancestral-desarmado-01-12/skills-server-*.yml`. Nunca publicar esa copia ni los logs.
Solo opera dentro de .local; superpone modelos privados, instala el JAR de prueba y restaura los otros
plugins que deshabilita temporalmente. El servidor local de prueba conserva esos modelos/configs.
Mide cada tick, invoca fases y afijos, teletransporta, recrea trackers con igual escala y descarga/recarga los seis chunks.
Exige seis entidades, mas de 2000 muestras, escala final conservada y nuevos redibujados tras la recarga.
`--jar <JAR anterior> --label vieja` ejecuta la misma regresion con 1.1.0: debe fallar porque no
redibuja los trackers nuevos. AncestralScaleProbe.jar es solo de prueba: nunca subirlo al servidor real.

Las medidas sin cliente no certifican el resultado visual remoto. No se desplego esta entrega.
'''
    text += '\n## Resultado local de la entrega\n\n'
    import re
    for label in ('nueva-identidad', 'vieja-identidad'):
        log = ROOT / f'.local/ancestral-probe/{label}.log'
        if not log.exists():
            continue
        content = log.read_text(encoding='utf8', errors='replace')
        for pattern in (r'ANCESTRAL RECREATE[^\r\n]+', r'ANCESTRAL REDRAW[^\r\n]+', r'ANCESTRAL RESULT[^\r\n]+'):
            match = re.search(pattern, content)
            if match:
                text += f'- {label}: `{match[0]}`.\n'
    text += ('\n`test_esqueletos_tamano` conserva dos problemas anteriores a esta entrega: '
             'la tabla historica no incluye ZOGLIN y la comparacion Cumbre/Ancestral espera tamanos '
             'que ya son distintos en el generador vigente. No se modificaron esos tests ni esas escalas.\n')
    dest = ROOT / 'build/deploy/ancestral-desarmado-01-12.md'
    dest.write_text(text, encoding='utf8')
    print(dest)


if __name__ == '__main__':
    main()
