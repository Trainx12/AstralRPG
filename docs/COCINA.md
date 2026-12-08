# Cocina y Alquimia — E6

AstralCocina 1.0.0, Paper 26.1.2 / Java 25. Privado por defecto: sólo ByTrainx
(nombre o UUID del piloto). Ser OP no da acceso de jugador. El administrador usa
`/cocina publico si|no`; abrir al público requiere la prueba y autorización posterior
del dueño. No hay anuncios de esta entrega privada.

Generar desde la raíz:

```text
python datapack-src/cocina.py --jdk <bin-java25> --server <Paper-local> --papi <PlaceholderAPI.jar>
python tools/probar_cocina_paper.py --java <java25.exe> --base <Paper-local> --node <node.exe> --node-modules <node_modules>
```

Entrega y archivos con SHA-256: [e6-cocina](../build/deploy/e6-cocina.md).
El JAR y los cambios de pack requieren reinicio. Ningún mundo se reemplaza.

`/cocina` y `/alquimia` abren recetarios; los clics ahí sólo muestran recetas.
La fabricación ocurre en la Olla o Mesa colocadas: clic derecho abre el mismo menú
en modo preparación. Una acción prepara una unidad. La colección E2 requerida,
los ingredientes exactos y el espacio se validan antes de gastar. Los ítems vanilla
renombrados, encantados o con datos de otros sistemas no sirven como ingredientes.
No se toca equipo, mano secundaria ni armadura. Los recipientes de ingredientes
(cuenco, balde de leche, frasco de miel) forman parte del costo indicado;
se devuelven el balde vacío y los frascos vacíos, igual que en la mesa vanilla.

Los muebles, las doce comidas y las diez pociones tienen recetas registradas en
el libro vanilla junto a las recetas de AstralDecor, con ingredientes y cantidades
exactos (hasta nueve unidades en la grilla). No se modifica ni reemplaza AstralDecor.
La fabricación desde ese libro requiere la misma colección y una estación del
tipo correcto a cuatro bloques; se vuelve a validar al retirar el resultado,
incluido Shift. La preparación por menú y por mesa produce el mismo objeto.
Olla: ` M /MCM/WBW`, M hierro, C caldero, W tablas de roble, B fogata.
Alquimia: misma forma, M cobre, C soporte para pociones, W roble, B amatista.
Ambos usan un barril marcado por PDC y un ItemDisplay con modelo 3D propio.
Se retiran agachándose al romper; no guardan objetos ni admiten tolvas.
Las protecciones de colocación/rotura canceladas por otros plugins se respetan.

| Comida | Bonus durante 30 minutos | Colección E2 mínima |
|---|---|---|
| Sopa de pescado | +10% vida máxima | Bacalao 1 |
| Papa con hierbas | +10% maná máximo | Papa 1 |
| Tarta de bayas | cura 0,2% de vida máxima cada 2 s | Trigo 1 |
| Guiso de hongos | +15% regeneración de maná | Trigo 2 |
| Pan campesino | +10% XP de habilidades | Trigo 2 |
| Sopa de calabaza | +15% vida máxima | Calabaza 1 |
| Salmón dorado | +15% plata de mobs | Salmón 2 |
| Brocheta tropical | +20% velocidad de pesca | Pez tropical 1 |
| Ensalada de raíz | +10 puntos de probabilidad de duplicar drops minerales | Zanahoria 2 |
| Bacalao con miel | +15% Suerte Mágica | Bacalao 3 |
| Caldo abisal | +15% maná y respirar bajo agua | Pez globo 2 |
| Tarta astral | +8% vida/maná y +5% XP | Trigo 3 |

Una sola comida: consumir otra la reemplaza y reinicia únicamente esa familia.
El catálogo reproducible con cantidades está en `build/cocina/catalogo.yml` y en
el lore del recetario. Se consume con clic derecho, incluso con hambre llena.

| Poción | Bonus | Duración |
|---|---|---|
| Fuerza Astral I / II / III | +10 / 20 / 30% daño contra mobs | 10 / 7 / 3 min |
| Piel de Piedra I / II / III | +10 / 20 / 30% Defensa Astral | 10 / 7 / 3 min |
| Furia | +20% velocidad de ataque | 5 min |
| Regeneración Mayor | cura 1% de vida máxima cada 2 s | 3 min |
| Respiración Abisal | respirar bajo agua | 10 min |
| Visión Astral | visión nocturna | 10 min |

Una poción por tipo; I→III reemplaza, nunca suma niveles. Las seis familias distintas
se combinan con la comida. Se sigue el plan E6 específico, que amplía el resumen
general de la expansión donde decía que las pociones no se apilan entre sí.
Fuerza/Piel requieren Verrugas E2 nivel 1/2/3 y materiales crecientes; las demás nivel 1.

Daño: se multiplica el daño final vigente, ya escalado por `escala.py`, sin aplicar
otra vez x5 por tier ni alterar renacimiento. Fuerza no aumenta daño a jugadores.
Defensa: `D' = D × (1 + bonus/100)`; daño recibido se multiplica por
`(100 + D)/(100 + D')` leyendo `astraldef`. La vida usa modificador proporcional
del atributo, el maná y su regeneración usan TraitModifier de AuraSkills no persistente.
La regeneración respeta EntityRegainHealthEvent y su cancelación.

Minas: E6 suma Fortuna a la expresión E3 antes de `am_give`; conserva recorte,
renacer, área, límites, `/subir` y autoventa. Fuera de Minas, duplica drops minerales
de BlockDropItemEvent, respeta cancelación, tamaños máximos de pila y sobrantes.
Convive con E3 como tirada adicional fuera de Minas. Plata: el multiplicador se
aplica en el pago individual de mobs sobre la parte de cada miembro, preservando
el reparto, gemas, mascotas, Saqueo y renacimiento; no modifica precios de venta.
XP modifica XpGainEvent. Pesca divide la espera por `1 + velocidad/100`.

Los vencimientos absolutos se guardan en el PDC del jugador (`astralcocina:buffs`),
con la persistencia normal de Paper. Morir o reconectar no los borra ni renueva;
el reloj sigue corriendo desconectado o dentro de una arena. Fuera de arenas
funcionan en Survival y mazmorras. Entrar a una arena suspende atributos y efectos;
salir restaura lo que todavía no venció. La Visión se envía sólo al cliente,
conservando y restaurando cualquier efecto real de otra fuente.

No hay recorridos por tick. Cada 2 s se revisan únicamente estados conectados;
atributos se actualizan sólo al cambiar el conjunto activo o cargar AuraSkills.
Por golpe se consulta memoria y un score; nunca NBT de jugador. PlaceholderAPI
lee un caché concurrente de texto, sin recorrer estado mutable desde TAB.
`%astralcocina_linea%` muestra nombres y minutos en TAB; `%astralcocina_corto%`
muestra un resumen pequeño en `/sb`; `/buffs` muestra el detalle.

E5 y E7 aún no existen en este árbol. Las doce recetas usan ingredientes actuales
de pesca, cultivos y drops; no se inventaron IDs futuros. Para E5 se ofrece
`registerIngredient("e5_<id real>", objetoCanónico)`, con coincidencia exacta;
el catálogo podrá exigir esos IDs cuando exista su obtención. `fishingSpeed(player)`
devuelve el porcentaje para mecánicas propias E5; no aplicarlo otra vez a la espera
vanilla ya ajustada por E6. `magicLuck(player)` devuelve el porcentaje para las
tablas E7: una chance base se podrá multiplicar por `1 + suerte/100` una sola vez.
Hasta E7, Suerte Mágica se muestra pero no crea ni modifica drops raros inexistentes.
Estas APIs ya filtran privacidad y arenas.

Arte propio: atlas creado con la herramienta integrada ImageGen, conservado en
`datapack-src/pack-source/art/e6/atlas.png`. Prompt: atlas 6×4 de comida, frascos,
olla y alambique, voxel pintado con madera, cobre, oro y acentos violetas;
edición posterior para transparencia. `cocina.py` corta 24 iconos de 72 px y genera
dos marcos ilustrados reutilizando arte propio, más muebles Java texturizados.
No contiene assets privados ni derivados de terceros. Vista:
`build/cocina/vista.png`; no sustituye revisión con cliente y pack FINAL.

Pendientes remotos: verificar base FINAL instalada, combinar sin perder entradas,
publicar pack por Claude, instalar con reinicio y probar en `/sala` con WorldGuard,
claims y los plugins reales. No se afirma despliegue ni revisión visual en Minecraft.

Verificación local: 86 controles de runtime en Paper 26.1.2, diez de entrega y dos
de integración Skript, sin fallas. Incluye consumo por paquete real de cliente,
muerte real, reconexión y reinicio completo con vencimientos idénticos; pago de
100→115 y Fortuna tanto en Minas como fuera, conservando 96 unidades en pilas
válidas al duplicar 48. El proveedor Vault y la boya de pesca son fixtures;
Fortuna se fuerza a 100% sólo en el ensayo para eliminar azar. Se verificaron
las 24 referencias de texturas del delta y la conservación byte por byte de
entradas ajenas al combinar una base de prueba; base remota todavía sin confirmar.
