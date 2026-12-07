# Sets de armadura — E1

Preparado oculto; sin desplegar. `/sets publico si|no` y `/ascender publico si|no`, permiso OP; por defecto solo ByTrainx.

Las seis clases comunes reciben los bonus de esta tanda además de sus bonus históricos. Se sigue el plan E1 específico (el resumen de expansión decía que las comunes no tenían bonus). Los requisitos vigentes son de habilidad de clase: ReqArmadura elimina Defensa antigua; E1 no lo revierte.

| Set | Tiers existentes | 2 piezas | 4 piezas |
|---|---|---|---|
| Berserker | 1, 2, 3, 4, 5, 6, 7, 8, 9, 10 | +5% de daño cuerpo a cuerpo. | cada 8 golpes, onda de 20% de espada del tier, inmoviliza 1 s; +20% daño por 3 s. |
| Mago | 1, 2, 3, 4, 5, 6, 7, 8, 9, 10 | hechizos +5% de daño. | matar con hechizo devuelve 30% del costo del bastón del tier (máximo una vez por segundo). |
| Arquero | 1, 2, 3, 4, 5, 6, 7, 8, 9, 10 | flechas +5% de daño. | cada quinta flecha perfora hasta 3 enemigos y detona al primer impacto: 20% de espada del tier, radio 3. |
| Segador | 1, 3, 5, 7, 10 | al matar un enemigo recuperás 1% de vida. | cada 5 golpes, cosecha de 25% de espada del tier, radio 3. |
| Invocador | 1, 3, 5, 7, 9, 10 | tus invocaciones hacen +10% de daño. | al matar tu invocación, recuperás 2% de vida y 5% de maná máximo (recarga 1 s). |
| Asesino | 1, 2, 3, 4, 5, 6, 7, 8, 9, 10 | ataques por la espalda +10% de daño. | matar por la espalda te da una carga: próximo ataque +25% y velocidad por 3 s (recarga 5 s). |
| Mareas | 3 | bajo agua o lluvia, +10% de daño. | bajo agua o lluvia, +25% de daño total y recuperás aire al atacar o recibir un golpe. |
| Carnívora | 3 | +10% de daño contra enemigos con menos de 35% de vida. | al matar un enemigo recuperás 2% de vida. |
| Minero | 1 | al romper una mena, 10% de recuperar 1% de vida (recarga 2 s). | romper una mena te da Prisa I por 5 s. |
| Talador | 1 | al cortar un tronco, 10% de recuperar 1% de vida (recarga 2 s). | cortar un tronco te da Velocidad I por 5 s. |

Las piezas comunes cuentan solo si son del mismo set **y tier**; los especiales cuentan por set. Dos pares distintos pueden activar ambos 2p. No existe armadura Ender/Danza: son armas. Minero y Talador sí existen y se incluyen como especiales. Daño plano: `DANO[astral.wt]` de escala.py; no se aplica contra jugadores, mascotas ni invocaciones. Máximo 6 objetivos por onda; se respeta cancelación de daño.

Especiales de tier inferior: Defensa por pieza = `round(DEFENSA_SET[wt] × reparto × 0,9)`, vida plana = `VIDA_PIEZA[wt] × 0,9`. Se suma únicamente la diferencia sobre los valores originales, sin reducirlos. No cambia requisitos, objetos ni atributos personales. La Defensa se integra antes de Protección/Talismán/Ópalo; vida usa un modificador temporal del jugador. Las comunes no escalan. Arenas y minijuegos excluidos; contra jugadores no hay bonus de daño/cura por kill.

Equipo leído por eventos (entrada, inventario, equipo, respawn, cambio de mundo). Solo quien lleva especiales tiene una tarea cada segundo que mira el score de tier y refresca si cambió; no hay barrido global por tick. El lore en inventario puede refrescarse al abrirlo. Partículas de activación respetan `astral.fx` y `astral.fx.armadura` por observador.

## Ascender

`/menu` → Guía (clic derecho, privado) → `/sets`; `/ascender` cotiza la pieza de la mano y `/ascender confirmar` confirma durante 30 s. También `/ascender` desde la Forja: no se reemplazan recetas ni `forge/r`, por lo que ForjarTodo no puede pisarlo. Se necesita Vault con economía; sin proveedor no cobra ni transforma. Materiales: 50% de **cada ingrediente** de la receta destino, redondeado hacia arriba, excluyendo la pieza anterior.

| Tier destino | Plata |
|---|---:|
| 2 | 2,500 |
| 3 | 7,500 |
| 4 | 20,000 |
| 5 | 50,000 |
| 6 | 125,000 |
| 7 | 300,000 |
| 8 | 750,000 |
| 9 | 1,800,000 |
| 10 | 4,500,000 |

T6+ exige renacimiento y Santuario para todos, incluso OP. T+1 debe existir: no se inventan T2/T4/T6/T8 de las clases discontinuas. Esos saltos siguen disponibles en la Forja histórica a su costo original. Conserva encantamientos, gemas, reforja/PDC, +N, nombre personalizado, modificadores personales y desgaste absoluto. La receta nueva actualiza base, aspecto, requisitos y estadísticas; por seguridad se rechaza si falta el complemento final o el objeto cambió desde la cotización.

Los efectos temporales de velocidad/minería usan atributos propios, equivalentes a +20%, para poder retirarlos al quitar equipo o entrar en arenas sin borrar pociones ajenas. Los valores mecánicos viven en RULES, en este generador. El menú nativo reutiliza la cabecera y los modelos existentes del Atlas; no cambia assets del pack.
