# Santuario: invocaciones de jefes (29/11/2026)

Generado por `datapack-src/mobs/santuario_invocaciones.py`; regenerar con
`python mobs/mazmorra.py` desde `datapack-src/`.
Estado: preparado localmente; instalacion, consola remota y combate real pendientes.
El repositorio identifica Empower como principal y Aternos como copia: confirmar el destino con Claude.
Actualizacion sobre 6b87e6dc y 39b2d47c (base informada en vivo y oculta):
el Chaman invoca dos nigromantes y se retira el tipo espantapajaros del Santuario.
El limite compartido de cuatro, los tiempos y los puntos de los demas tipos se conservan.
El Skript existente no cambia y no requiere subida ni recarga.

## Archivos de esta tarea

| Archivo local | Destino exacto |
| --- | --- |
| `build/mythicmobs/mobs/santuario.yml` | `plugins/MythicMobs/mobs/santuario.yml` |
| `build/mythicmobs/skills/santuario.yml` | `plugins/MythicMobs/skills/santuario.yml` |
| `build/mythicmobs/mobs/santuario_invocaciones.yml` | `plugins/MythicMobs/mobs/santuario_invocaciones.yml` |
| `build/mythicmobs/skills/santuario_invocaciones.yml` | `plugins/MythicMobs/skills/santuario_invocaciones.yml` |

Conservar la capitalizacion de las carpetas MythicMobs ya activas del servidor
(si son `Mobs`/`Skills`, usar esas mismas; nunca crear dos arboles paralelos).
Requiere MythicMobs con los YAML existentes de Astral, mazmorra, Trainx y tanda3b,
sus modelos BetterModel y el Skript de gameplay ya instalado. No cambia esos archivos.
No modifica JAR, resource pack, datapack ni regiones.

## Instalacion (solo con las seis copias vacias, sin jefes activos)

Confirmar que esta instalada la base indicada; respaldar los cuatro destinos existentes
y subir los cuatro archivos de la tabla correspondientes a esta actualizacion.
Antes de recargar, comprobar que no queden ayudantes anteriores en las copias vacias:
la nueva lista de limpieza ya no incluye el tipo retirado. Si quedaron, retirarlos
con `mm mobs kill astral_santuario_add_espantapajaros` antes de `mm reload`.
No ejecutar instaladores historicos de mapas. No sustituir mundos ni usar Worlds > Upload.
No hace falta apagar ni reiniciar por esta tarea: solo cambian configs de MythicMobs.
Desde consola, sin barra inicial:

```text
santuarioadds publico no
mm reload
santuarioadds estado
```

Verificar que la recarga no tenga errores en consola. No abrir pruebas si los hay.
Recrear los controladores vacios para que carguen las listas nuevas de limpieza y espera
(el primer comando afecta las seis copias; nunca ejecutarlo con una partida activa):

```text
mm mobs kill astral_santuario_control_sala1
mm mobs spawn astral_santuario_control_sala1 1 world_minecraft_santuario_azeroth,256.5,64,256.5
mm mobs spawn astral_santuario_control_sala1 1 world_minecraft_santuario_azeroth_2,256.5,64,256.5
mm mobs spawn astral_santuario_control_sala1 1 world_minecraft_santuario_azeroth_3,256.5,64,256.5
mm mobs spawn astral_santuario_control_sala1 1 world_minecraft_santuario_azeroth_4,256.5,64,256.5
mm mobs spawn astral_santuario_control_sala1 1 world_minecraft_santuario_azeroth_5,256.5,64,256.5
mm mobs spawn astral_santuario_control_sala1 1 world_minecraft_santuario_azeroth_6,256.5,64,256.5
```

No crear duplicados: confirmar un solo controlador por copia. Los jefes deben nacer
en una partida nueva despues de recargar; no usar los que ya estuvieran activos.
Si se acumularon muchas recargas y hace falta reiniciar por memoria, coordinarlo
con el dueno o el reinicio diario; esta entrega no programa ni fuerza reinicios.

## Comportamiento e interruptor

Oculto por defecto: solo funciona en la copia donde esta ByTrainx (tambien creativo
para habilitar la copia). Se refresca cada segundo y comprueba jugadores de esa dimension.
El combate necesita un jugador cercano que MythicMobs detecte dentro de 40 bloques.
La variable persistente solo se vuelve publica con `santuarioadds publico si`;
`santuarioadds publico no` vuelve a privado y `santuarioadds estado` informa el estado.
Solo OP/consola; no activar publico antes de la prueba y autorizacion del dueno.
Desactivar impide nuevas invocaciones; los ayudantes presentes se limpian con la muerte
del jefe o el reset de sala. No borrar variables de Skript al instalar.

Dos ayudantes cada 28 s y un arquero/nigromante cada 44 s. Maximo cuatro compartidos,
recontados antes de cada aparicion sincronica. Mantiene el ritmo en todas las fases.
Coloso: guardianes musgosos; Chaman: nigromantes; Momia: HUSK;
Yeti: arqueros de escarcha; Forja: esqueletos de la Forja con brasas;
Trainx: arquero y nigromante. Variantes propias, sin drops ni plata,
vida 60-80% de referencia T5, golpe base 3 con escala T5; nigromante cada 5 s.
Las fases conservan sus demas ataques pero no invocan ayudantes antiguos sin limite.

Aparecen en cuatro posiciones centrales a Y64 (X/Z252.5 o 260.5), sobre vidrio
completo, con pies/cabeza libres. Si el punto no cumple esas condiciones, se omite.
El conteo y retiro por tipos propios usa radio 320 para cubrir toda la arena
aunque el jefe se desplace. Los controladores incluyen los cinco tipos en su reset.

## Verificacion y pendientes

`python -m unittest test_santuario_invocaciones test_santuario_mapa test_mazmorras_copias`

Resultado local de esta actualizacion: 15 pruebas correctas. Generacion aislada
desde HEAD con este generador y copias fisicas de las regiones locales existentes;
solo se trasladaron los cuatro YAML y esta nota. Comparacion YAML contra HEAD:
unicamente cambia el Chaman y se elimina el tipo retirado, sin cambios ajenos.
Comprobar YAML valido, referencias de skills, Chaman con dos nigromantes,
ausencia del tipo retirado y de MINIS en los cuatro YAML, y otras mazmorras iguales a HEAD.
Revisar el diff para confirmar que no cambian jefes, modelos, afijos ni posiciones ajenos.
La busqueda literal `mini` coincide con el drop previo `gema_luminica` del Coloso;
se comprueba ausencia de identificadores MINI con `(?:\bmini|_mini)`, sin retirar ese drop.

Pendiente en servidor: probar primero privado en dos copias a la vez; sin ByTrainx
no debe invocar y su presencia en una copia no debe habilitar la otra. Esperar
al menos 90 s por jefe, contar nunca mas de cuatro, comprobar modelos/arcos/hechizos,
vida y dano razonables, puntos de aparicion, muerte/reset y avance hasta el cofre.
Probar publico si/no unicamente durante la revision autorizada y dejarlo en no.
Revisar consola por condiciones o skills desconocidas y errores de Skript.
No se certifica combate ni despliegue remoto con las pruebas de generacion.
No corresponde anuncio de Discord mientras siga oculto y sin instalar.

Referencias de sintaxis: [mobsinradius](https://wiki.mythiccraft.io/mythicmobs/Skills/conditions/mobsinradius),
[summon](https://wiki.mythiccraft.io/mythicmobs/skills/mechanics/summon) y
[targeters](https://wiki.mythiccraft.io/mythicmobs/Skills/Targeters).
