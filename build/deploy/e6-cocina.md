# E6 — Cocina y Alquimia

Preparado local, privado por defecto. Sin despliegue ni anuncios.

| Archivo local | Destino | SHA-256 |
|---|---|---|
| build/cocina/AstralCocina.jar | plugins/AstralCocina.jar | `93160fe2c82b20392c37d62ce142d92b630d94ef85ca840af5b4f5e61cb8af8e` |
| build/cocina/principal.yml | plugins/DeluxeMenus/gui_menus/principal.yml | `7b8d87f5827d1bfbdc5e179a55a0d10a992827a10596e150878003aa5f52fb21` |
| build/cocina/guia_astral.yml | plugins/DeluxeMenus/gui_menus/guia_astral.yml | `44ac21277269c878e478645021ef45d704dbbb48d8e7a529b84678b8325ad8ba` |
| build/cocina/astral_economia.sk | plugins/Skript/scripts/astral_economia.sk | `d8b5bef03af723ad9116fabbb0919898e3f0972a5fe7643fc4ef5d127c7d5b06` |
| build/cocina/astral_minas.sk | plugins/Skript/scripts/astral_minas.sk | `93eb056b8763a4f9c85cedab2a7c58827aaa77c81c290d18cbf6071c1ffb0f03` |
| build/cocina/tab.yml | plugins/TAB/config.yml | `e55d6705329fbbcc0db53cdc0396f55d040d5ae78375fd4c5b74be36a1f3f904` |

Requiere Paper 26.1.2, Java 25, E2 AstralColecciones, E3 AstralArbolMinero,
AuraSkills, Skript, Vault y el proveedor económico vigente. DeluxeMenus/TAB y
PlaceholderAPI para los accesos y el resumen. El JAR incluye el catálogo inicial;
conservar config y datos existentes. No subir vistas, atlas ni pruebas al servidor.

## Pack FINAL

`build/cocina/pack-delta.zip` **no es un pack instalable**. Sólo contiene E6 propio.
No se verificó el SHA-1 remoto. Claude debe leer `resource-pack-sha1` del panel y
obtener exactamente ese FINAL y aplicar primero los deltas E2/E3 si faltan:

```text
python datapack-src/cocina.py --jdk <bin-java25> --base-final <FINAL-vigente.zip> --base-sha1 <sha1-verificado>
```

El hash debe coincidir. FINAL sale únicamente a
`.local/terceros/AstralRPG-privado/build/entregas/e6-cocina/AstralRPG-Textures-FINAL.zip`.
El generador preserva cada entrada fuera de E6 y deja hashes en `build/cocina/pack-base.json`.
Claude sube ese FINAL a R2 y verifica descarga antes de cambiar la propiedad.

## Instalación

Confirmar servidor: CLAUDE.md indica Empower vigente; Aternos es una copia.
No se tocó ninguno. Si Aternos impide JAR propio, queda bloqueado allí; no usar
APIs privadas. Nunca sustituir mundos ni Worlds > Upload sobre world.

Respaldar los seis destinos. Los menús y TAB son salidas completas: cotejar con
la configuración remota actual antes de reemplazar, conservando ajustes remotos.
Instalar también E2/E3 si faltan y sus componentes de pack. Apagar/subir/arrancar
coordinado con el dueño o en el reinicio diario: **el JAR requiere reinicio completo**.
No usar PlugMan ni `/reload`. No activar reinicio por servidor vacío.

Después del arranque: revisar consola, `version AstralCocina`, `cocina publico no`,
`dm reload`, `tab reload`. Sólo cambios de scripts con JAR ya cargado:
`skript:skript reload astral_economia` y `skript:skript reload astral_minas`.
No ejecutar recargas repetidas innecesarias. No abrir al público ni anunciar Discord.

## Probar en /sala

- `/modo admin`, `/sala`, `/cocina`, `/alquimia`: recetario ilustrado, lore e iconos 72 px;
  clic en recetario no fabrica. Ver accesos nuevos en `/menu` y Guía sin pisar E1/E2/E3.
- Fabricar olla/alquimia en mesa vanilla: libro de recetas muestra ambos muebles.
  También muestra las doce comidas y diez pociones con cantidades exactas;
  fabricarlas desde mesa requiere la estación cercana y la misma colección E2.
  Admin: `/cocina dar olla ByTrainx`, `/cocina dar alquimia ByTrainx`.
  Colocar, clic derecho abre preparación; agachado y romper devuelve un mueble.
  Ver alambique, olla, fuego, madera y cristales con cliente real y pack FINAL.
- Probar WorldGuard y claims: colocación/rotura canceladas, explosiones, pistones,
  tolvas; nadie puede usar mueble como cofre ni sacar elementos del menú.
- Reunir ingredientes y colección E2: sin nivel/material/espacio no se consume nada;
  preparar consume exactamente una receta. Shift, doble clic, número y arrastre no duplican.
- Consumir comida A y B: sólo B; pociones I→III de misma familia reemplazan;
  distintas familias se combinan. Duración 30 min comida / 3–10 min pociones.
- Morir, reconectar y reiniciar: se conservan vencimientos reales, no se renuevan;
  pasa tiempo desconectado. Expirar retira sólo modificadores E6.
- `/buffs`, TAB y `/sb`: resumen y tiempo. Arenas: sin efectos, sin acceso ni consumo;
  volver a mazmorra restaura el tiempo restante. Otra cuenta incluso OP: no ve/usa nada.
- Comparar daño T1/T5/T10 (porcentaje del daño vigente), Defensa Hypixel,
  vida/maná, Furia, regeneración, pesca, XP, plata por miembro de party y Fortuna.
- Volver a `/cocina publico no`. Abrir requiere aprobación posterior del dueño.

Límites: E5/E7 todavía no existen en este árbol. No se inventaron sus IDs ni sus
tablas de drops: ingredientes actuales de pesca/cultivos/drops, API canónica E5 y
`magicLuck` para E7 preparadas. Conectar los IDs reales al implementar esas tandas.
Revisión visual con cliente y conjunto remoto de plugins pendiente.
Balance, persistencia y API: `docs/COCINA.md`. Ensayo: `build/cocina/pruebas.json`.

Verificado con este JAR: 86 controles de runtime, 10 de entrega y 2 de Skript sin fallas. Muerte real, consumo desde cliente, reconexión y reinicio completos. Proveedor Vault y boya de pesca simulados; revisión visual y conjunto remoto pendientes.
