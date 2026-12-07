# Mascotas estilo Hypixel — 07/12/2026

Entrega PRIVADA: solo ByTrainx. No desplegada ni anunciada. Paper 26.1.2, Java 25,
AuraSkills 2.4.0 y MythicMobs 5.13.0. Principal documentado: Empower; Aternos es copia.
No subir mundos, ni usar Worlds > Upload en world. No usar APIs privadas.

## Archivos exactos

| Local | Destino | SHA-256 |
|---|---|---|
| `build/mascotas-hypixel/AstralMascotas.jar` | `plugins/update/AstralMascotas.jar` | `34fa20a5f74e778be36eeac5bd49fff0da27ad0ac8b600122374417a5b190174` |
| `build/mascotas-hypixel/config.yml` | `plugins/AstralMascotas/config.yml` | `5e52cb8ce09dd9c73c137b7aac24f850802d402493171933ea99703db46de1fe` |
| `build/mascotas-hypixel/zzzz-AstralRPG-Mascotas.zip` | `world/datapacks/zzzz-AstralRPG-Mascotas.zip` | `6e7c46f9915fa9f89609b642e5774644a8966812113bf25b3594d17476bb4745` |
| `build/mascotas-hypixel/astral_economia.sk` | `plugins/Skript/scripts/astral_economia.sk` | `79c1d15626c8ff4aab1422a53fd738550720095cda70f79370e23fd5130318b3` |
| `build/mythicmobs/mobs/mascotas.yml` | `plugins/MythicMobs/mobs/mascotas.yml` | `4aee75cb9590e87323dc4f9f6755fa3ea86c97efe7fea5e17b1ece49c197209f` |
| `build/mythicmobs/skills/mascotas.yml` | `plugins/MythicMobs/skills/mascotas.yml` | `ac3b91f52429981d972b6808efa18780c0366ae822bee172950a5d37c29aa3d3` |
| `build/lobby/CrazyCrates/crates/gacha_monturas.yml` | `plugins/CrazyCrates/crates/gacha_monturas.yml` | `f924229116d03885950d0033fac84650129f94d05018278f3c877cccd2f26db2` |
| `build/lobby/CrazyCrates/crates/gacha_monturas_suerte.yml` | `plugins/CrazyCrates/crates/gacha_monturas_suerte.yml` | `a24aad9c95593b5e78f86a3090e99d013a22de1787a349aec36ac5600db5bab7` |
| `build/lobby/CrazyCrates/crates/gacha_monturas_garantia.yml` | `plugins/CrazyCrates/crates/gacha_monturas_garantia.yml` | `abe9aafa8a089bc1138c535e5643012b422be5f053e42dcc84d6ade6ea93199f` |
| `build/lobby/CrazyCrates/crates/gacha_monturas_garantia_suerte.yml` | `plugins/CrazyCrates/crates/gacha_monturas_garantia_suerte.yml` | `abe9aafa8a089bc1138c535e5643012b422be5f053e42dcc84d6ade6ea93199f` |
| `build/mascotas/astral_mascotas_retiro.sk` | `plugins/Skript/scripts/astral_mascotas_retiro.sk` | `8967ad0cc5dd87cf4e670f375a13467eaf1970eabc85030c906aac8697e5344a` |
| `build/gameplay/astral_armas_especiales.sk` | `plugins/Skript/scripts/astral_armas_especiales.sk` | `0dbdba2dc65e9e5ad7c46ee5f9fbbdf8441c4b1703c2c57436ee4712b870e6dd` |
| `build/gameplay/astral_regen.sk` | `plugins/Skript/scripts/astral_regen.sk` | `27592907caf2ddc9d4ff520679ea436338789a6e2cefe78ce9a71e54c9ad8626` |

Primera instalacion: poner el JAR en `plugins/AstralMascotas.jar` con el servidor apagado.
`plugins/update/` solo sirve si ya existe el plugin. La config se instala inicialmente
con `publico: false`; para futuras versiones combinar cambios sin pisar datos de jugadores.
No subir ninguna carpeta `jugadores`, logs, .local ni plugins de prueba.
No cambia resource pack, BetterModel, menus DeluxeMenus ni arte privado.
El menu nuevo es un cofre propio (45 entradas por pagina, dos paginas, 54 mascotas total),
con los iconos `astral:mascotas/catalogo_<id>` y nombres/lore en colores de rareza.
El marco ilustrado anterior tiene seis retratos por pagina: no sirve para 45 items;
esta ventana funcional queda pendiente de aprobacion visual del dueno.

## Instalacion y recarga

1. Verificar en panel el servidor correcto y respaldo vigente de configs, datos e inventarios.
   Esperar al reinicio diario autorizado: no activar reinicio por vacio ni hacer stop por cuenta propia.
2. Con el servidor apagado instalar el JAR, config y archivos del manifest. Quitar solo
   copias duplicadas de los mismos scripts (incluida una vieja `special_weapons.sk` si existe).
   Conservar el resto de plugins y datapacks instalados.
3. El complemento incluye solo player/def y gemas/suerte, sin reemplazar el datapack principal.
   Debe tener prioridad posterior a `AstralStellarity-Compat.zip` y `zzz-AstralRPG-DefensaNivel.zip`.
4. Iniciar. Consola: `datapack list enabled`. Si no quedo ultimo:
   `datapack disable "file/zzzz-AstralRPG-Mascotas.zip"` y
   `datapack enable "file/zzzz-AstralRPG-Mascotas.zip" last`.
5. Comprobar `mascotasnuevas privado`. Revisar consola: AstralMascotas habilitado,
   sin excepciones, mecanismos invalidos ni errores de Skript. El arranque ya carga todo.
   Si se retocan solo YAML/scripts: `mm reload`, `crates reload`,
   `skript:skript reload astral_economia`, `skript:skript reload astral_mascotas_retiro`,
   `skript:skript reload astral_armas_especiales`, `skript:skript reload astral_regen`.
   Cambiar el JAR necesita reinicio; no usar /reload para plugins Java.

## Prueba del dueno en su sala

1. ByTrainx: `/modo admin`, `/sala`, `/mascotas`. Los permisos anteriores se migran
   una vez: mismo numero de nivel (1..30), XP 0. No se borran permisos, se dejan de usar
   para quienes entran al nuevo sistema. Otro jugador debe seguir viendo el sistema viejo.
2. `/mascotaadmin dar encapuchado 37`, abrir `/mascotas` y clic en el item del inventario
   inferior para guardarlo. Izquierdo invoca/guarda; derecho o Shift lo devuelve como item.
   Inventario lleno debe impedir sacar. No perder ni duplicar al usar numeros, arrastrar o cerrar.
3. Probar `/mascotaadmin dar fenix 100`, guardar/invocar; un solo modelo sigue al dueno,
   sin caja grande ni efectos viejos. Nivel 100: modelo grande y particulas. Reconectar,
   morir, cambiar mundo y alternar: atributos se limpian y se aplica solo la elegida.
4. Ganar XP real de su tipo y de otro: 100% / 33%. `/mascotaadmin xp 100` suma XP de
   Aura simulada del tipo correcto, con el multiplicador global. Reabrir actualiza la lore.
5. Probar nivel 1/25/50/100 para desbloqueos. Fenix rescata bajo 30% incluso ante golpe
   letal: recarga por jugador persiste al guardar/reiniciar. Jefes inmunes no reciben
   fuego, veneno ni lentitud. Nieve/Honguito duplican solo minerales naturales; no bloques
   colocados por jugadores. Cosecha solo plantas maduras; respetar regiones/cancelaciones.
6. Sacar Zorro Nv37, `/ah sell 100`, comprar con otra cuenta: UUID, rareza, nivel, XP y
   lore deben conservarse. El ensayo local usa CrazyAuctions 26.1.2-f6e007a; confirmar
   que sea la misma version en remoto y revisar su PDC-BlackList. El default del JAR
   trae `Sold-Item-Sound: UI_BUTTON_CLICK`, invalido para este Paper: conservar el
   ajuste existente de `traducciones.py` a `entity.experience_orb.pickup` y el clic
   a `ui.button.click`. No reemplazar la config remota por los defaults del JAR.
7. Probar bastones con Brujita: +mana/regen, descuento antes del cobro; dano magico
   y habilidades siguen los eventos normales. Validar tambien Gemas, Defensa, economia,
   PvP y regiones con el conjunto remoto. Infinita solitaria admite mascota como equipo;
   no se borran ni alteran rankings.
8. NO ejecutar `mascotasnuevas publico` hasta diseño aprobado y OK del dueno.

## Integraciones y balance

- Vida/velocidad/minado/salto/empuje: AttributeModifier con clave exclusiva; se retira al guardar,
  desconectar, morir o apagar. AuraSkills: TraitModifier no persistente ADD_PERCENT para
  MAX_MANA/MANA_REGEN/LUCK, mismo camino que AstralGemas (Eco de la Estrella).
- Defensa plana: `pet.def` sumada una vez a `player/def`, despues de porcentajes,
  junto a `astral.dfn`; alimenta `astraldef` y etiquetas `astral.db*` ya usadas por Skript.
- Suerte de drops Astral: `pet.luck` en centesimas de porcentaje se suma a Topacio en
  `gemas/suerte`. Ojo de saqueador duplica un drop Astral existente: no aumenta una tabla
  de rarezas inexistente. La lore lo dice explicitamente. AuraSkills LUCK cubre sus fuentes vanilla.
- Plata: etiquetas independientes `astral.pp0..5`, leidas por `astral_eco_gema`; no pisa
  gemas ni hace depositos paralelos. Se redondea a puntos porcentuales enteros, como Topacio.
- Escoba: `astral.pm0..11` (centesimas de %) en `asw_pay`, antes de comprobar saldo;
  tambien ManaAbilityActivateEvent para las habilidades propias de AuraSkills.
- Frondoso: `astral.pr0..11` en la curacion fuera de pelea existente; Fotosintesis por
  tarea de 1 segundo, solo cura cada cinco segundos. Bonus de Sabana en XpGainEvent de dia.
- Dano general/flechas/magia: eventos Bukkit PvE, sin efectos de pocion en el dueno.
  Habilidades no infligen daño a jugadores ni mascotas/NPC. Explosiones no rompen bloques,
  maximo ocho objetivos, daño limitado a 20% vida de origen; Detonacion tambien a 3 golpes
  base del dueno para que un jefe de vida enorme no limpie una sala entera. No encadena explosiones.
- Atributos por nivel x rareza 1/1.5/2/3; daño/vida/magia/flechas tienen tope +15% cada uno.
  La tabla define valores nativos al 100: no se multiplica dos veces por rareza. Brujita
  conserva +20% mana: el tope del plan afecta daño y vida, no mana.
- Primera habilidad al 1, segunda al 25, tercera al 50. Nube y Branquias llegan al 100%
  al nivel 100: antes reducen proporcionalmente caída/consumo de aire. Renacer 10 a 4 min.
- Persistencia YAML atomica por UUID; transferencias con diario recuperable al reconectar.
  XP se guarda cada 30 segundos, al subir, transferir, salir y apagar. Un corte abrupto
  puede perder hasta 30 s de XP; transferencias se reconcilian por UUID sin duplicar.
  Recargas por jugador, persistidas: cambiar de mascota/objeto no reinicia el rescate.
- Rescate/reduccion se registran en MONITOR despues de la carga de Skript, porque
  gameplay.py repone el da?o de MythicMobs en esa prioridad. Si se recarga el script
  principal de gameplay, reiniciar para mantener ese orden; las recargas de los cuatro
  scripts del manifest no cambian ese handler. Probar con los jefes remotos antes de abrir.

## Ritmo de niveles y probabilidades (sin encarecer)

Curva numerica comun de [NEU pets.json](https://raw.githubusercontent.com/NotEnoughUpdates/NotEnoughUpdates-REPO/master/constants/pets.json),
primeros 99 pasos; factores propios del plan, no offsets de rareza de Hypixel.
- Comun: 5,624,785.0 XP mascota total; 25 h con referencia de 1 XP Aura/s de su tipo.
- Rara: 8,999,656.0 XP mascota total; 40 h con referencia de 1 XP Aura/s de su tipo.
- Epica: 15,186,919.5 XP mascota total; 67.5 h con referencia de 1 XP Aura/s de su tipo.
- Legendaria: 25,311,532.5 XP mascota total; 112.5 h con referencia de 1 XP Aura/s de su tipo.

Multiplicador inicial = 5624785/(25*3600) = 62.49761111.
Las fuentes locales de AuraSkills dan piedra 0.2, carbon 1.0, hierro 1.8 XP/bloque.
Referencia explicita: 5 piedras/s o 1 carbon/s equivalen a 1 XP Aura/s (sin bonificaciones).
Esto es un escenario de calibracion, NO una medicion de 25 h de jugadores reales.
Legendaria resulta 112.5 h (aproxima 110 h). Falta medir XP Aura/min en remoto,
por actividad, y ajustar: multiplicador nuevo = 5624785/(25*3600*XP_Aura_por_segundo).
Otros tipos tardan x(1/0.33). No cambiar fuentes de XP globales ni prometer las horas
sin medir densidad de minas, equipo, pausas y multiplicadores reales.

Monturas por rareza: Basura 55%, Comun 20%, Poco comun 10%, Rara 11%, Epica 3.5%,
Legendaria 0.5%. Con suerte: 51.16279/18.60465/9.30233/15.34884/4.88372/0.69767%.
Garantia: 87.5% Epica, 12.5% Legendaria. Dentro de cada rareza se conservan los pesos.

Probabilidad individual de cada mascota por tirada normal (antes de garantia):
- Mascota 3D: Ghastito de Nube: 1.100000%.
- Mascota 3D: Bombardero Musgoso: 0.567568%.
- Mascota 3D: Canonero de Bolsillo: 1.100000%.
- Mascota 3D: Zorro Encapuchado: 0.567568%.
- Mascota 3D: Llamita Viajera: 1.304348%.
- Mascota 3D: Pequeno Hondero: 1.304348%.
- Mascota 3D: Saqueador Elegante: 1.100000%.
- Mascota 3D: Brujita Estelar: 0.136364%.
- Mascota 3D: Cubito del Desierto: 1.304348%.
- Mascota 3D: Cubito de la Jungla: 1.100000%.
- Mascota 3D: Cubito Frondoso: 1.100000%.
- Mascota 3D: Cubito de Micelio: 0.567568%.
- Mascota 3D: Cubito de Pradera: 1.304348%.
- Mascota 3D: Cubito de Sabana: 1.304348%.
- Mascota 3D: Cubito de Nieve: 1.100000%.
- Mascota 3D: Cubito de Pantano: 1.100000%.
- Mascota 3D: Honguito Errante: 0.567568%.
- Mascota 3D: Fenix: 0.136364%.

## Verificaciones locales

- Compilacion Java 25 contra los JAR locales de Paper 26.1.2, AuraSkills y MythicMobs.
- Ensayo Paper con dos clientes reales de protocolo: migracion unica Nv23/XP0,
  guardar/sacar, PDC, niveles, tipo de XP 100/33, modificadores, limpieza,
  Fenix/cooldown, inmunidad, mineral doble, interruptores privado/publico.
- CrazyAuctions 26.1.2-f6e007a: vender, abrir listado, confirmar compra con otra
  cuenta; conserva UUID, nivel 37 y lore. Se uso el ajuste de sonido ya presente en traducciones.py.
- Reinicio local: persisten niveles y se recupera un deposito con diario pendiente
  sin dejar la copia del inventario.
- 4 contratos nuevos de catalogo/curva/aislamiento/entrega; 3 pruebas existentes de mascotas.
- Pendientes: cliente grafico con los modelos/arte instalados, consola del servidor remoto,
  ritmo real de XP por actividad y prueba del dueno en su sala. No son despliegues verificados.

## Discord (borrador, NO publicar hasta abrir)

Las mascotas ahora te acompañan con atributos y habilidades propias. Entrenalas hasta
nivel 100 con tus actividades favoritas y desbloquea mejoras al 25 y al 50. Podes
guardarlas en /mascotas o sacarlas como objeto para intercambiarlas y venderlas en
Subastas con todo su nivel. Tu coleccion anterior conserva los niveles que ya ganaste.
