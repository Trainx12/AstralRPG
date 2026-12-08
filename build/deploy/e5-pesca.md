# E5 — Pesca Astral

Preparado local; no instalado ni anunciado. Paper 26.1.2 / Java 25.

| Local | Destino | SHA-256 |
|---|---|---|
| `build/pesca/AstralAccesorios.jar` | `plugins/AstralAccesorios.jar` | `de81657d9449632c49f411de40654c9ed3e796484107915f7c9528ee31c8c4f0` |
| `build/pesca/AstralColecciones.jar` | `plugins/AstralColecciones.jar` | `48c5191c8cbc783da03f4696f91b79d731fb303b7105355b716185d93ff8a500` |
| `build/pesca/AstralPesca.jar` | `plugins/AstralPesca.jar` | `0c6fb730472c47ea124924bb489b313e7d1798dab47e6ddb64331601ab37708f` |
| `build/pesca/config.yml` | `plugins/AstralPesca/config.yml (sólo primera instalación)` | `0595b444bacfff06ad5f56b381acabbc319c7d88034778134aa5fe8072ea95ed` |
| `build/pesca/guia_astral.yml` | `plugins/DeluxeMenus/gui_menus/guia_astral.yml` | `35ec7eba06df689dced0c05c4df12f8102e4e84bacac5174eaefc2cd89a525ef` |
| `build/pesca/model-delta.zip` | `DELTA: combinar con FINAL verificado; no subir solo al servidor` | `e427aa94c504ac97d23b6ae402bdcf3f90fa9b9081133223b55870904230b0e0` |
| `build/pesca/pack-delta.zip` | `DELTA: combinar con FINAL verificado; no subir solo al servidor` | `a79e859d42b3e09446c7639a39891ef731b50886b47a7f35ca288cf62e116df8` |
| `build/pesca/pesca.yml` | `plugins/MythicMobs/Mobs/pesca.yml` | `d8fe505fbcc8b5b79254fbd7b2109e173a6508651621c8da152987293ceb8a12` |
| `build/pesca/principal.yml` | `plugins/DeluxeMenus/gui_menus/principal.yml` | `2ef26df8bc592898dcb6a490c199489a669b2c644e978c3fdabe132b64e703aa` |
| `build/models/astral_calamar_abisal.bbmodel` (Antigravity existente) | `plugins/BetterModel/models/astral_calamar_abisal.bbmodel` | `3a5b5b2c08229ffe34aa8b95b473cfd489aa369336fce386be0bcd80d54cc6ee` |
| `build/models/astral_anguila_electrica.bbmodel` (Antigravity existente) | `plugins/BetterModel/models/astral_anguila_electrica.bbmodel` | `4a3d62b4087f0653485f971e90cf6568862200c65130e8045171f2d0ebb10c90` |
| `build/models/astral_cangrejo_acorazado.bbmodel` (Antigravity existente) | `plugins/BetterModel/models/astral_cangrejo_acorazado.bbmodel` | `632a0013dfc3a8f5a802e9b7afa34339fa5f60ad2aaefbfca289adc03c6aeb46` |
| `build/models/astral_serpiente_marina.bbmodel` (Antigravity existente) | `plugins/BetterModel/models/astral_serpiente_marina.bbmodel` | `08376db5898edaa65d55db2da34d9f33f666a8768e7123f537db86e509ffcb82` |
| `build/models/astral_medusa_tormenta.bbmodel` (Antigravity existente) | `plugins/BetterModel/models/astral_medusa_tormenta.bbmodel` | `8b5c6c3c95de6f1fc20814706e7b3d467d8ac5fb44cb2bd5b46962c27958e2f8` |
| `build/models/astral_ahogado_ancestral.bbmodel` (Antigravity existente) | `plugins/BetterModel/models/astral_ahogado_ancestral.bbmodel` | `35d2718ad6039eda1f90fa9d97fd792fa6d46749e38aae8115084f78ef56b9bc` |
| `build/models/astral_tiburon_astral.bbmodel` (Antigravity existente) | `plugins/BetterModel/models/astral_tiburon_astral.bbmodel` | `c165f6e6306a2cdda738b3c5c381251543f662a5818d22c626a74f79ed6465c7` |
| `build/models/astral_salamandra_magma.bbmodel` (Antigravity existente) | `plugins/BetterModel/models/astral_salamandra_magma.bbmodel` | `bd49a8b808ae5f5d43443eec758769df27bf209e1c20c5130f91234709376df7` |
| `build/models/astral_golem_magma_marino.bbmodel` (Antigravity existente) | `plugins/BetterModel/models/astral_golem_magma_marino.bbmodel` | `e08c2e1c68fdec378cd51efaa35f5b8ac4d82a95532a2801d31132c059643e86` |
| `build/models/astral_leviatan_astral.bbmodel` (Antigravity existente) | `plugins/BetterModel/models/astral_leviatan_astral.bbmodel` | `dc32770b6259b16ca967568d0b38ea6939694891fcfab5146c14cc52f14f198f` |

## Uso y balance E5

Todo privado por defecto, sólo ByTrainx (nombre/UUID), incluso para otro OP.
`/pesca` abre el panel ilustrado existente con objetos reales en casillas 9..35;
las pestañas 37/39/41 muestran trofeos, criaturas y fabricación.
`/pesca publico si|no` requiere `astral.pesca.admin`. No abrir sin prueba del dueño.
No se envían anuncios a Discord. El aviso de Leviatán sólo llega a usuarios habilitados.

Cañas por pares T1–2, T3–4, T5–6, T7–8 y T9–10: velocidad +10/20/30/40/50%,
criaturas +0,5/1/1,5/2/2,5 puntos porcentuales. Lava T5: +30%/+1,5 puntos.
Son `minecraft:fishing_rod` con `item_model` de Antigravity y su condición cast;
no se sustituyen por varas decorativas. Requieren el tier mínimo y son irrompibles.
Las recetas encadenadas y las de armas/carnadas están en `build/pesca/config.yml`
y en la pestaña Equipo. Usar `/pesca fabricar <id>` o clic en la receta.

Base de criatura 2%; carnada de criaturas +5 puntos, Mareas 4p +3 puntos;
API E7 `sea_creature` para futuros accesorios. Tope 50%. Tabla ponderada por zona
(Survival, Océano, lava del Nether). Leviatán: **1/3000 por captura del Océano**,
independiente del 2%; no aparece en otras zonas. Máximo tres criaturas por pescador,
retiro a cinco minutos y al salir; sin persistir encuentros entre reinicios.
Vida y daño usan `escala.VIDA_REF` y `DANO_GOLPE`; vida ×(1+renacimientos), hasta 100.
Las criaturas dan su material propio al dueño que las mata y Bestiario E2 por ID Mythic.
No dañan ni admiten golpes de terceros. No tocan bloques ni sustituyen mundos.

Trofeo 15% por captura, 35% con carnada de trofeos. Doce especies repartidas por zona,
calidad Bronce/Plata/Oro/Diamante = 65/25/9/1%. La calidad se guarda en PDC y lore/nombre;
no se dibujan variantes. Cada pez tiene colección E2 y conteo por calidad en `/pesca`.
Pez del día: rota a medianoche argentina, da tres carnadas de trofeo por captura.
Sin límite diario; el premio es consumible, no plata.
Carnadas: una por lanzamiento que llega al líquido, secundaria primero, después inventario.
Rápida acelera 50%; criaturas/trofeos usan los valores anteriores.

Mareas existente (`agua` en E1), sin Set del Abismo: además de sus bonus actuales,
2p da Respiración acuática y Gracia de delfín; 4p +3 puntos de criaturas y +20% daño
contra criaturas E5. Sólo funciona con E5 y E1 habilitados. Al retirar equipo los
efectos vencen en hasta cinco segundos; no se borran efectos externos.
Armas canónicas E7: `arpon_abisal` y `cana_batalla`, misma escala, maná y recarga E7.
El arpón lanza una representación del objeto y vuelve sin retirar/duplicar el inventario;
la caña atrae al enemigo después de un golpe no cancelado. Sin PvP.

## Compatibilidad y despliegue

Requiere E1/E2/E7, MythicMobs y AuraSkills. E6 opcional: registra materiales y peces
con IDs `e5_<id>`. Conserva configuraciones y datos de Colecciones/Accesorios instalados.
La pesca vanilla conserva sus eventos/XP AuraSkills/FISH_CAUGHT y el bonus independiente
de AstralMesaNuevos. La pesca sumergida y lava usa anzuelos reales, picada a ~15 s
reducida por velocidad y ventana de cuatro segundos. Emite un único CAUGHT_FISH para
AstralMesa/AuraSkills, respeta cancelaciones y suma una sola estadística. Si AuraSkills
no otorga XP por ese evento, usa un respaldo de 10 XP Fishing.
No duplica XP manual sobre capturas vanilla. E6/E7 aplican sus velocidades existentes;
E5 añade la de caña al tick siguiente.

Apagar y reiniciar por los tres JAR. Instalar los archivos de la tabla de la entrega;
**no reemplazar** configs existentes ni datos de jugadores. Instalar pesca.yml en Mythic,
los diez modelos existentes en BetterModel y fusionar accesos de los dos menús preservando
ajustes remotos. `dm reload`, `mm reload`, `bettermodel reload` sólo para YAML/modelos;
no usar recargas para reemplazar JAR.
El Herrero abre pesca desde una mesa de herrería con caña en mano (acceso privado).

Pack: se entrega únicamente delta propio. Claude debe verificar `resource-pack-sha1`
remoto y combinar encima de ese FINAL mediante `tools/preparar_pesca_final.py`,
conservar el resto, subir por el mecanismo autorizado y actualizar SHA-1. No publicar
un delta como pack completo. Base remota pendiente; no se subió a R2 ni al servidor.
Aternos es copia histórica; confirmar servidor objetivo con Claude. Nunca Worlds > Upload.

## Reproducir la entrega

Desde la raíz, con Python, PyYAML y las dependencias locales ya disponibles:

```text
python datapack-src/pesca.py --jdk <bin-Java25> --server .local/testsrv --bettermodel-pack <Paper-local>/plugins/BetterModel/build.zip
python tools/probar_pesca_paper.py --java <Java25.exe> --base .local/testsrv --node <node.exe> --node-modules .local/asw-test/node_modules
```

BetterModel local debe cargar los diez modelos marinos existentes y tener
`pack.use-obfuscation: false`; no se crean modelos ni texturas. El generador toma
los dos modelos de armas del delta E7 existente y conserva también sus animaciones.
`model-delta.zip` es un intermedio; sus recursos ya están dentro de `pack-delta.zip`.
Para preparar el FINAL, sólo después de cotejar la base con el SHA-1 remoto:

```text
python tools/preparar_pesca_final.py --base <FINAL-instalado.zip> --sha1 <resource-pack-sha1-remoto> --out .local/entregas/e5/AstralRPG-Textures-FINAL.zip
```

Este comando es local y rechaza una base distinta o una salida existente. Claude
continúa la publicación del FINAL y la instalación autorizada desde el navegador.
Apagar antes de reemplazar JAR; iniciar de nuevo y revisar consola. No ejecutar
el setup del lobby ni sustituir carpetas de mundos. Conservar los interruptores
de E1/E2/E7 y mantener `/pesca publico no`; abrir E5 no abre sus dependencias.

## Probar en /sala

1. Mantener `/pesca publico no`: ByTrainx ve accesos, otro OP no usa sistema ni ve criaturas.
2. Abrir `/pesca`; revisar grilla, título, doce iconos, pestañas y calidad. Fabricar con/sin materiales,
   tier insuficiente e inventario lleno; comprobar que no se pierden ingredientes.
3. En agua Survival, tirar, esperar picada y recoger cada una de las seis cañas;
   revisar modelo normal/cast con cliente, mano secundaria y encantamiento Pescador Astral.
4. Océano totalmente sumergido: pescar sin superficie; Nether lava con caña correcta,
   bloquear cualquier otra; cerrar sesión/cambiar mundo/morir con anzuelo.
5. Carnadas desde secundaria e inventario, una por lanzamiento; trofeo, cuatro calidades,
   pez del día, colección y reconexión/reinicio sin duplicación histórica.
6. Mareas 0/2/4p: respirar/nadar, daño +20%, chance +3 puntos. Criaturas T1/T5/T10,
   renacimiento, drops, Bestiario, límite tres y retiro. Leviatán cabe y no atasca navegación.
7. Arpón: vuelo/impacto/regreso y recarga; caña: atracción, maná, protecciones y ausencia de PvP.
8. Tras reinicio revisar consola: AstralPesca/AstralColecciones/AstralAccesorios, Mythic,
   BetterModel y AuraSkills. No afirmar despliegue sin comprobar consola y cliente remotos.

## Arte faltante para Antigravity

- Criatura normal `astral_tentaculo_errante`: falta bbmodel; placeholder DROWNED sin modelo.
  Destino `plugins/BetterModel/models/astral_tentaculo_errante.bbmodel`, registro en manifiesto
  arte_sistemas. El manifiesto trae siete normales, dos raras y Leviatán (diez).
- No se generaron renders nuevos: revisar los previews existentes de pesca de Antigravity.
- Calidad usa los iconos base existentes y nombre/PDC; overlays de calidad existentes quedan
  disponibles para una futura variante visual de Antigravity.

Cliente visual, consola remota y prueba final del dueño pendientes. Las pruebas locales
automatizadas no certifican esas comprobaciones.

## Verificación local del 08/12

Paper 26.1.2 / Java 25: **147 controles de runtime y 12 de entrega, sin fallas**.
Dos clientes, seis cañas con paquetes reales de lanzar/picar/recoger, captura totalmente
sumergida y en lava, evento CAUGHT_FISH compatible y estadística única, privacidad
frente a otro OP, recetas, carnadas, Mareas, escala T1/T5/T10, renacimiento sin duplicar
vida, Bestiario y colecciones. Arpón con proyectil, daño, regreso sin duplicación,
interacción denegada; caña con atracción, maná y recarga. Calidad/E2/privacidad persisten
al reiniciar y los encuentros no se duplican. Ver `build/pesca/pruebas.json` para el hash
del JAR ensayado. La prueba de habilidades dispara eventos Bukkit; el recorrido de las
cañas usa dos clientes de protocolo. No es una revisión visual con el cliente Minecraft.

Pasaron también la validación de accesos desde los generadores de `/menu` y Guía,
la auditoría de referencias del delta y `tools/verificar_terceros.py` sobre los archivos
versionados/ZIP. AstralMesa se conserva mediante sus eventos; el premio específico de
Pescador Astral con el conjunto remoto de plugins sigue en la lista de prueba del dueño.

Paper local: 147 controles runtime y 12 de entrega, sin fallas.
