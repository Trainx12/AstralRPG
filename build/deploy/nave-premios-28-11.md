# Nave: Alas del Vacio combinables (28/11/2026)

Preparado localmente, OCULTO. No instalado; sin R2 ni Discord.
Solo ByTrainx hasta `/navepremios publico`. Receta de alas y Guia desactivadas.

## Archivos y destinos

| Archivo local | Destino | SHA-256 |
| --- | --- | --- |
| `build/navepremios/AstralRPG-NavePremios.zip` | `world/datapacks/AstralRPG-NavePremios.zip` | `75f76befefbe8558cb9659afc6eacb1c9e2ad537364519a86b7c7e544b11276d` |
| `build/navepremios/astral_navepremios.sk` | `plugins/Skript/scripts/astral_navepremios.sk` | `f33c1005df6968efb5ccee0d11930ef4cd738e90f898641d4ed7b136d7f41a4b` |
| `build/navepremios/AstralAlas.jar` | `plugins/AstralAlas.jar` | `e80bb3b322cddcd4ba49ff478f1b96ebf367286447db780739184c8d9231be50` |
| `build/navepremios/astral_gameplay.sk` | `plugins/Skript/scripts/astral_gameplay.sk` | `8fdd88b831a2a8b656529e8761fc89eb0a68e3edd9253ca71ed4aff128547221` |
| `build/navepremios/astral_servicios.sk` | `plugins/Skript/scripts/astral_servicios.sk` | `7c893079c45123d0ba2713fe843e93fad8926d47a37d94c9b61b2749c75f039c` |
| `build/navepremios/astral_puntaje.sk` (parchar copia remota) | `plugins/Skript/scripts/astral_puntaje.sk` | calcular tras el parche |
| `.local/terceros/AstralRPG-privado/build/entregas/nave-premios-28-11/AstralRPG-Textures.zip` | FINAL privado, R2 durante el despliegue autorizado | SHA-1: `034fb33b96029371a01380549dfc95337db07e68` |

Base FINAL exacta `07c430331d9b1a8923b6218d9cb5dece7e461757` (la entrega anterior de Nave, NO 1c8ff48f).
Se conserva como `base-07c43033.zip` junto al FINAL. Conserva todas sus entradas
salvo los tres PNG reemplazados por los finales Gemini y las definiciones propias
de los dos items/equipment. Agrega variantes de pechera: mismas capas humanoid,
humanoid_leggings y dyeable, mas wings. Los derivados privados quedan SOLO en FINAL.
No publicar FINAL, base, cliente, `.local`, mapas ni logs en GitHub.

## Aplicar sobre las copias vigentes

Los dos scripts completos de gameplay/servicios son candidatos generados desde
la base publicada `7122b960` + esta tarea; no contienen cambios previos locales.
Antes de instalar descargar los scripts VIGENTES del servidor y regenerar:

```text
python datapack-src/deploy_navepremios.py --server-script COPIA_PUNTAJE.sk --server-gameplay COPIA_GAMEPLAY.sk --server-services COPIA_SERVICIOS.sk
```

El generador conserva el texto ajeno al parche, es idempotente y rechaza anclas
ambiguas. Revisar los tres diffs antes de subirlos. El ZIP es un complemento:
conservar AstralRPG-Items.zip principal, poner NavePremios despues (`last`).
No subir los ZIP Items/Textures generales del workspace ni build acumulado.
El overlay incluye modificadores de pecheras de `7122b960`; si se instala otra
version posterior de equipo, regenerar e integrar esos modificadores sobre esa
version antes de instalar (no retroceder balances).

## Uso privado y comprobacion con cliente

En la Forja, sostener una pechera en la mano principal y Shift + clic derecho en
mesa de herreria. Tambien `/alasforja`, y boton Alas del Vacio del Herrero (solo
dueno). El objeto sigue en tu inventario; la ventana muestra una copia no extraible.
Combinar consume exactamente unas Alas del Vacio. Rechaza pieza ya combinada o
con glider previo. Conserva atributos/defensa, encantamientos, gemas, nombre,
lore, desgaste y custom_data. Agrega glider, asset variante, marcador y una linea.
Al mejorar/re-forjar conserva las alas y actualiza el asset original al tier nuevo.
Separar muestra 150.000.000 de plata y exige segundo clic; sin dinero o sin espacio
no modifica ni cobra. Devuelve unas alas y conserva la pechera sin glider, con su
asset original y sin la linea de alas. Cerrar/cancelar no consume nada.

Vuelo/Shift: `world`, `world_nether`, `world_the_end`, sin Nether Hub. Recarga 4 s,
impulso 1.6. Resto bloqueado en silencio para alas solas y pechera combinada.
Alas solas no mandan al spawn en mazmorra; elytra vanilla mantiene su castigo.
Los botones/precios son de prueba privada; no abrir al publico sin prueba del dueno.

## Instalacion pendiente de Claude

Servidor principal documentado: Empower; Aternos es copia. No se uso navegador ni
API. Nunca sustituir mundos ni usar Worlds > Upload en world.
Requiere apagado/reinicio completo para AstralAlas.jar + datapack + FINAL; coordinar el reinicio
previsto con el dueno y el horario real del panel. No apagar por cuenta propia.
Claude sube el FINAL solo cuando corresponda, verifica descarga publica y actualiza
`resource-pack-sha1=034fb33b96029371a01380549dfc95337db07e68` conservando URL y demas propiedades.
Subir scripts parchados y complemento juntos. Al iniciar, revisar consola,
`datapack list enabled` y `/navepremios privado`. Si hace falta:
`datapack enable "file/AstralRPG-NavePremios.zip" last` (no sustituye reinicio).
Futuras correcciones solo de scripts: `skript reload astral_navepremios`,
`skript reload astral_gameplay`, `skript reload astral_servicios`,
`skript reload astral_puntaje`. No usar reload global.

## Verificaciones

Unitarios: `python -m unittest test_navepremios test_autoventa test_guia_cofre test_mazmorras_puntaje`
desde datapack-src. Auditor: `python tools/verificar_terceros.py` con rutas explicitas staged.
Ensayo: `python tools/probar_navepremios_paper.py --java JAVA25 --base PAPER_LOCAL --work DIRECTORIO_NUEVO`.
AstralAlas copia el ItemStack completo y modifica unicamente glider, equipment,
marcas y la linea de lore propia. La version instalada de Skript no expone estos
componentes tipados para copiar/restaurar cualquier pechera; el datapack no puede
realizar por si solo una transaccion de inventario con cobro Vault y confirmacion.
El plugin resuelve esa operacion en un evento del hilo principal, sin comandos
vanilla anidados ni objetos en escrow. Skript conserva el control de vuelo/impulso.
El ensayo usa registros/piezas reales y Skript 2.17.1, Paper 26.1.2, Vault y Essentials.

La Guia nueva pertenece a trabajo local previo aun sin publicar. Su pagina de alas
queda conservada localmente, fuera de este commit y de la instalacion aislada;
no habilitar ni registrar esa Guia como parte de esta entrega.
Resultado local 29/11: 35 unitarios OK; Paper limpio, 68 comprobaciones OK y
persistencia tras reinicio OK. Auditoria de terceros OK.
No reemplaza cliente real: faltan revisar dibujo de alas, planeo/Shift con controles
reales, defensa en combate y consola remota con todos los plugins.
Botin anterior intacto: S entrega 2 nucleos, otras notas 1, victoria se consume una
sola vez. Mantener privado; sin Discord hasta apertura autorizada.
