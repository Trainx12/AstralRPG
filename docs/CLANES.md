# Clanes E9

AstralClanes 1.0.0 para Paper 26.1.2 y Java 25. Privado de entrada para ByTrainx
(nombre y UUID de `dueno.DUENOS`); ni OP ajeno tiene acceso. `/clanes publico si|no`
requiere `astral.clanes.admin` (OP). No se anuncia nada durante el piloto.
Entrega: [e9-clanes](../build/deploy/e9-clanes.md). Guerra territorial sigue siendo
sólo el diseño de [Expansión](EXPANSION_12_2026.md#guerra-de-territorios-para-explicar-al-dueño-no-se-implementa-aún).

## Uso y permisos

- `/clan crear <nombre> <tag>`: 25.000 plata Vault, nombre de 3–20 caracteres y tag
  de 2–5, sólo letras/números (nombre permite `_`). Unicidad sin distinguir mayúsculas.
- `/clan invitar <jugador>`, `/clan aceptar` (vence a los dos minutos); sin clan doble.
- Líder (2), Oficial (1), Miembro (0). Líder/Oficial invitan y expulsan rangos menores;
  sólo Líder asciende/desciende y transfiere. Se puede operar sobre miembros offline
  por último nombre conocido. `/clan salir`; Líder debe transferir antes de salir.
- `/clan disolver confirmar` sólo Líder; pide banco y cofre vacíos y cierra vistas.
- `/clan banco depositar|retirar <cantidad>`: enteros positivos hasta 1.000 millones;
  banco máximo 1 billón. Todos depositan, Líder/Oficial retiran. `/clan banco registro`
  conserva últimos 200 movimientos con UUID, importe, fecha y concepto.
- `/clan cofre`: un usuario a la vez, 27/36/45/54 espacios. Click izquierdo o Shift
  transfiere un stack; derecho una unidad, sin cursor. Rechaza si no cabe entero.
  No admite hotbar, doble click ni arrastre; conserva ItemStack completo, meta y PDC.
  Cambiar de mundo, desconectar o deshabilitar piloto cierra y libera el bloqueo.
- `/cc <mensaje>` o `/clan chat <mensaje>`; `/clan chat` alterna canal persistente
  durante esa conexión. Sólo miembros habilitados reciben el mensaje.
- `/clan info|lista|ranking|menu|miembros|misiones|nivel` y `/clan color gris|verde|azul|oro`.

## Nivel y semanas

Nivel 1..20. Umbral total para L: `500*(L-1)*L`. XP por jefe 100, mazmorra 150,
caza 80, pez 5, bloque de minería 1. No cambia daño, Defensa ni escala x5 del tier.
Capacidad `min(20,5+L-1)`; cofre `27+9*min(3,(L-1)/5)`; plata `0,25%*(L-1)`
(máx. 4,75%). Colores se desbloquean al 1/6/11/16. Plata aplica sólo al pago
individual de mobs existente, después de E6; nunca a `/pay`, depósitos o retiros.

Semana desde lunes 05:00 Argentina. Tres actividades distintas elegidas por semilla
clan+semana entre jefes/mazmorras/cazas/pesca/minería, objetivos 10/8/10/100/3000.
Cada misión completa paga 2.000 al banco una vez. Ranking por XP semanal, empate
alfabético; primeros tres reciben 10.000/5.000/3.333 al banco. El cierre es idempotente
y funciona con clanes offline al arrancar o en la tarea de 30 segundos.
El progreso sin transacciones puede perder hasta 30 segundos ante una caída abrupta.

E2 emite `AstralColecciones.ProgressEvent` en `add` (nunca en siembra retroactiva).
Minerales vanilla y `minas_astrales` aportan minería; `capturas`, pesca. E2 también
debe estar habilitado para contar esas actividades. Tags `ad.boss.scaled`/`astral.jefe`
aportan jefes al morir, ignorando mascotas. AstralEstadisticas entrega final de
mazmorra a participantes conectados en la copia; el cierre repetido no da XP.
Infinita excluida. E4 y criaturas marinas E5 aún ausentes: conectar al completarse
con `AstralClanes.activity(player,"cazas"|"pesca",cantidad)` en hilo principal,
una vez, sin duplicar capturas E2. Alternativa interna de consola:
`clanesinternal <jugador> <actividad> <cantidad>`. No otorgar ese comando a jugadores.

Fuego amigo cancelado entre miembros habilitados sólo en `world`. Incluye proyectiles
por causante de DamageSource; arena y duelos quedan excluidos por mundo/tag/metadata.
No instala equipos scoreboard ni cambia prefijos LuckPerms.

## Menús, TAB y chat

Panel E9 de Antigravity, seis filas; slots reales según manifiesto. Iconos de items
reales separados del fondo. Cabecera 4; banco 9/11, miembros 18/20..26 con páginas,
misiones 27/29..31, cofre 38, nivel 40, chat 42, ranking 45, páginas 48/50, cierre 53.
No se dibuja arte nuevo; reservas visuales detalladas en entrega.

Placeholders `%astralclan_tag%`, `%astralclan_nombre%`, `%astralclan_nivel%`,
`%astralclan_banco%`, `%astralclan_miembros%`; vacíos para cuentas no habilitadas.
Tag incluye espacio final y reset; se añade delante del prefijo existente.
Descargar configs actuales en `.local/`, localizar formatos públicos de nonchat y ejecutar:

```text
python tools/preparar_clanes_formatos.py --tab .local/actual/TAB/groups.yml --nonchat .local/actual/nonchat/config.yml --chat-path <ruta/YAML/al/formato> --out .local/e9-formatos-nuevos
```

Repetir `--chat-path` por canal. TAB parchea tabprefix/tagprefix de cada grupo
explícito conservando LuckPerms, títulos, Dueño y customtabname. Aplicar también a
`users.yml` si contiene overrides (misma función `tab_patch`). Revisar diff privado
y probar `/papi parse ByTrainx %astralclan_tag%`. Requiere soporte PAPI de nonchat
activo en la config actual. No se inventan claves de una versión no inspeccionada.

## Integridad y recuperación

Estado único `plugins/AstralClanes/state.yml`, guardado con archivo temporal,
`FileChannel.force(true)` y reemplazo atómico. Si el filesystem no ofrece reemplazo
atómico se bloquea; no se cae silenciosamente a guardados inseguros.
Antes de cobrar/pagar/mover ítems se escribe journal con UUID de operación y jugador,
concepto, saldo anterior, inventario y cofre anteriores. Después se guarda inventario
del jugador, estado del clan, y recién después se limpia journal en otro guardado.
El cofre no usa inventario vanilla mutable: cada transferencia se cancela y aplica
en hilo principal, serializada. Los menús sólo ejecutan acciones tras cancelar clicks.

Una caída intermedia deja journal y el plugin **bloquea el sistema** al arrancar.
Vault/Essentials y playerdata no ofrecen una transacción distribuida: no se promete
recuperación automática ni duplicación cero mediante rollback ciego.
Con servidor apagado, respaldar state.yml, Essentials y playerdata del afectado.
Comparar journal, estado actual, saldo Essentials e inventario/playerdata. Reconciliar
una única vez el movimiento incierto; registrar decisión en respaldo privado y recién
retirar journal manualmente con el server apagado. No repetir `/clan banco` ni entregar
ítems de nuevo hasta resolverlo. No existe comando público para saltar este bloqueo.
Un YAML corrupto impide cargar el plugin y jamás se reemplaza con estado vacío.

Regenerar `clanes.py --jdk <bin Java25>` después de E2/E6/E8. La entrega compila E2
y Estadisticas desde fuentes actuales usando sus configs base existentes; no ejecutar
sus generadores de arte para esta tanda. Prueba aislada: `tools/probar_clanes_paper.py`.
