# Ajuste de tiers para renacidos — 05/12/2026

Entrega local; instalacion y anuncio pendientes de Claude. Sustituye las indicaciones
de Nave/Fosa de renacer-mazmorras.md. Empower es el principal documentado y Aternos
es copia: confirmar el servidor de destino. No se uso navegador ni acceso remoto.

## Comportamiento

- +5 sin cambios: Bosque, Mina, Tumba, Cumbre, Forja, Santuario y sus copias; Infinita.
- Nave y Fosa: mayor tier de Combate/Magia/Punteria de los renacidos del grupo al entrar,
  piso T5/T3 y tope T10. Una entrada tardia solo cambia apariciones nuevas.
- Oceano, Cavernas y Vacio: renacido habilitado mas cercano a 128 bloques, con piso
  del lugar (incluye Corazon T5 y zonas T7/T8 del Vacio). Sin uno cerca: comportamiento previo.
- Se conserva la variable publica actual; esta entrega NO cambia renmaz.publico.
  En modo privado solo cuenta ByTrainx. Nave conserva vida x1,5.
- El tier alimenta vida, dano, XP, etiquetas y snapshot del cofre; los cofres Nave/Fosa
  muestran todos los tiers intermedios. Dinero de jefes/oleadas conserva su regla vigente
  de tier normal y multiplicador de renacimiento. No altera recursos mineros/comisiones.
- AstralProgression 1.9.0; AstralVacio 1.1.1 conserva la vida completa del jefe tras su
  restauracion tardia. AstralEncuentros solo gestiona las mazmorras tradicionales: sin cambios.
  AstralCavernas, AstralOceano y AstralNave no fijan otro escalado de tier: sin cambio de JAR.

## Instalacion conjunta, con reinicio completo

1. Descargar los seis destinos actuales y variables.csv de Skript a una carpeta privada.
   Confirmar versiones y comparar mob/roll con el complemento instalado: este se genero
   sobre build.py vigente, conserva sus filtros y arreglos de lag. No subir el ZIP principal.
2. Descargar cofre_nave.yml y cofre_fosa.yml a `.local/renmaz-ajuste/antes/menus/`.
   Ejecutar `python datapack-src/deploy_renmaz_ajuste.py --menus-remotos .local/renmaz-ajuste/antes/menus`.
   Subir los menus de `.local/renmaz-ajuste/menus-subir/`, usando el manifest privado
   `.local/renmaz-ajuste/manifest-subir.json`: conserva modelos/comandos y reemplaza solo
   las variantes de tier. Los menus publicos son referencia, no sustituyen arte remoto.
3. Subir los seis archivos de la tabla (menus parcheados en el paso anterior).
   Los JAR en plugins/update se reemplazan al arrancar. Confirmar que el complemento
   zzzzzz siga despues de los overrides zz/zzzz. Conservar la config de cada plugin.
4. Requiere reinicio completo por ambos JAR y datapack. Esperar el reinicio programado;
   no apagar ni reiniciar por cuenta propia. No usar reload, mm reload, skript reload ni
   reiniciopendiente para esta entrega. No sustituir mundos ni Worlds > Upload en world.
   Si Aternos no admite los JAR, queda bloqueado alli: no eludir sus restricciones.
5. Tras arrancar: revisar consola (ambas versiones, Skript sin errores), `datapack list enabled`,
   `renmaz ver` (debe seguir publico) y SHA256 de los archivos descargados del servidor.
   Probar Nave con T7 (no T10), Cavernas T7/piso T4, Fosa, Oceano, Vacio lejano,
   grupos mixtos, entrada tardia y cofre despues de salir. Los mobs existentes no se retocan.

| Archivo local | Destino | SHA256 |
| --- | --- | --- |
| `build/renacer-mazmorras/zzzzzz-AstralRPG-RenacerMazmorras.zip` | `world/datapacks/zzzzzz-AstralRPG-RenacerMazmorras.zip` | `fd69ececf78c22422a929eeb875c3aeb9fbae6d616d04fe06ec8fee9d32e2cd1` |
| `build/runtime/AstralProgression.jar` | `plugins/update/AstralProgression.jar` | `fce2e093ba5dd93cf47f8a6ca7a3f7eb2db59a872245df076615782132ae9948` |
| `build/vacio/AstralVacio.jar` | `plugins/update/AstralVacio.jar` | `67cc6abfe29f8ec51874e3dbddcca20f122b8812cfbdf103d3d50cdf8e52f3d6` |
| `build/mazmorras/astral_mazmorras_copias.sk` | `plugins/Skript/scripts/astral_mazmorras_copias.sk` | `d1ed05b6f8ae0ad4bfb9bc204d4adf22c63d4d0efbe9865bcde5db0115612058` |
| `build/menus/DeluxeMenus/gui_menus/cofre_nave.yml` | `plugins/DeluxeMenus/gui_menus/cofre_nave.yml` | `7101449314adeac70103ad17f5796a37337107ab7d535f6067b5dfb1e9774916` |
| `build/menus/DeluxeMenus/gui_menus/cofre_fosa.yml` | `plugins/DeluxeMenus/gui_menus/cofre_fosa.yml` | `9b5f53352695dd4b5b0c8048e26def21427789f2758a94a32117116034a02f0c` |

## Regeneracion y pruebas

Generar datapack con build.py; compilar Progression con tanda5a.py --java <java25> --server
<Paper-local>; compilar Vacio con vacio.build_plugin(<bin-Java25>, <Paper-local>).
Finalmente ejecutar `python datapack-src/deploy_renmaz_ajuste.py`.
No publicar el ZIP principal ni las salidas ajenas de los generadores generales.

Pruebas: test_renacer_mazmorras.py, suites de escala/skills, y tools/probar_renmaz_paper.py
con Java25 y un banco NUEVO dentro de .local. El informe del ensayo esta en
build/renacer-mazmorras/verificacion-paper.json; no certifica cliente ni consola remota.

## Discord preparado; NO publicado

Ajustamos la dificultad para los renacidos: la Nave del Vacio, la Fosa, el Oceano Astral,
las Cavernas de Cristal y el Vacio Estelar ahora toman el tier de tus habilidades de combate,
respetando la dificultad minima de cada zona. En grupo, la Nave y la Fosa toman el mayor
tier de sus renacidos. Las demas mazmorras y la Infinita conservan sus cinco tiers extra.
