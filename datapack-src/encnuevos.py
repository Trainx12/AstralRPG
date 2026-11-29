"""Catorce encantamientos públicos; catálogo compartido por datapack y mesa."""
import json

NUEVOS = {
    'crecimiento': ('Crecimiento', 5, 'armadura', '+1% de vida máxima por nivel y pieza; set V: +20%.'),
    'recuperacion': ('Recuperación', 3, 'armadura', 'La curación fuera de pelea empieza 3 s antes por nivel. Cuenta la mejor pieza.'),
    'ultimo_aliento': ('Último Aliento', 1, 'pechera', 'Un golpe mortal te deja con 10% de vida. Recarga: 5 min. No funciona en PvP.'),
    'matagigantes': ('Matagigantes', 3, 'espada', '+3% de daño por nivel contra mobs de tier mayor que tu tier de Combate.'),
    'ejecutor': ('Ejecutor', 4, 'espada', '+4% de daño por nivel contra enemigos con menos del 30% de vida. Solo el mayor entre esto y Temple.'),
    'combo': ('Combo', 3, 'espada', '+1% por golpe seguido al mismo enemigo, máximo 5/10/15%. Se corta al cambiar de blanco o pasar 2 s.'),
    'alcance': ('Alcance', 2, 'lanza', '+0,25 bloques de alcance de ataque por nivel.'),
    'quiebra': ('Quiebra', 3, 'lanza', 'El mob recibe +3/6/9% de daño de cualquier fuente durante 4 s. Renueva, no acumula.'),
    'renuevo': ('Renuevo', 3, 'cura', 'Cada curado recupera 1% de vida máxima por segundo y nivel durante 3 s. Renueva, no acumula.'),
    'purificar': ('Purificar', 1, 'cura', 'Quita un efecto por curado: wither, veneno, lentitud, debilidad o ceguera, en ese orden.'),
    'escudo_sagrado': ('Escudo Sagrado', 3, 'cura', 'Si el curado ya tenía vida llena, absorbe 5% de su vida máxima por nivel durante 10 s. No acumula.'),
    'amplitud': ('Amplitud', 2, 'estallido', '+0,5 bloques de radio por nivel para la Varita de Estallido.'),
    'concentracion': ('Concentración', 5, 'ofensivo', '+2% de daño de hechizo por nivel si no recibiste daño en los últimos 5 s.'),
    'escarcha': ('Escarcha', 3, 'ofensivo', '10% de aplicar lentitud II durante 2 s al acertar un hechizo. Nunca a jefes.'),
}


def generate(files):
    prefix = 'data/astral/function/'
    def fn(name, text):
        files[prefix + name + '.mcfunction'] = text + '\n'
    for key, (name, maximum, kind, _) in NUEVOS.items():
        tag = {'armadura': '#minecraft:enchantable/armor', 'pechera': '#minecraft:enchantable/chest_armor',
               'espada': '#minecraft:enchantable/sharp_weapon', 'lanza': '#minecraft:enchantable/sharp_weapon',
               'cura': '#astral:magia', 'ofensivo': '#astral:magia', 'estallido': '#astral:magia'}[kind]
        files[f'data/astral/enchantment/{key}.json'] = json.dumps(dict(
            description={'text': name, 'color': 'aqua'}, supported_items=tag,
            weight=1, max_level=maximum, min_cost={'base': 999, 'per_level_above_first': 0},
            max_cost={'base': 999, 'per_level_above_first': 0}, anvil_cost=8,
            slots=['armor'] if kind in ('armadura', 'pechera') else ['mainhand'], effects={}), ensure_ascii=False)
    files[prefix + 'load.mcfunction'] += '\nfunction astral:encnuevos/load\n'
    fn('encnuevos/load', 'scoreboard objectives add astral.encnuevos dummy\n'
       'execute unless score #pub astral.encnuevos matches -1..1 run scoreboard players set #pub astral.encnuevos 1')
    for name, value in [('apagar', -1), ('publico', 1)]:
        fn('encnuevos/' + name, f'scoreboard players set #pub astral.encnuevos {value}')
    cast = prefix + 'spell/cast.mcfunction'
    bonus = []
    for level in range(1, 6):
        bonus.append(f'execute unless score #pub astral.encnuevos matches -1 if entity @s[tag=astral.concentrado] if items entity @s weapon.mainhand *[minecraft:enchantments~[{{enchantments:"astral:concentracion",levels:{level}}}]] run scoreboard players add #pct astral.tmp {200*level}')
    anchor = 'scoreboard players set #mej astral.tmp 100'
    assert anchor in files[cast]
    files[cast] = files[cast].replace(anchor, '\n'.join(bonus) + '\n' + anchor)


def delivery():
    import hashlib
    from pathlib import Path
    root=Path(__file__).resolve().parents[1]
    rows=[('build/AstralRPG-Items.zip','world/datapacks/AstralRPG-Items.zip'),
          ('build/mesa/AstralMesa.jar','plugins/update/AstralMesa.jar'),
          ('build/mesa/config.yml','plugins/AstralMesa/config.yml: integrar SOLO nombres y descripciones astral nuevas'),
          ('build/gameplay/astral_armas_especiales.sk','plugins/Skript/scripts/special_weapons.sk'),
          ('build/gameplay/astral_temple.sk','plugins/Skript/scripts/astral_temple.sk'),
          ('build/gameplay/astral_regen.sk','plugins/Skript/scripts/astral_regen.sk')]
    text='''# Catorce encantamientos nuevos — entrega para Claude

Implementados abiertos a todos, sin nuevos requisitos de skill y sin resource pack.
**Sin despliegue remoto realizado.** La documentación identifica Empower como principal y Aternos como copia;
confirmar el destino en el navegador antes de instalar. No usar APIs privadas ni sustituir mundos.

## Archivos locales acumulados

| Local | Destino | SHA-256 |
|---|---|---|
'''
    for source,target in rows:
        digest=hashlib.sha256((root/source).read_bytes()).hexdigest()
        text+=f'| `{source}` | `{target}` | `{digest}` |\n'
    public=root/'.local/encnuevos-publicacion'
    if public.exists():
        text+='\n## Copias aisladas para GitHub\n\nEl commit publica variantes aisladas del ZIP, JAR y config, conservando las versiones acumuladas\n'
        text+='en el árbol local. El ZIP aislado parte del ZIP de HEAD y cambia solo los 14 registros,\n'
        text+='tres funciones encnuevos y los hooks en load/cast (19 archivos). No incluye minis previas ni precios ajenos.\n\n'
        text+='| Ruta en GitHub | SHA-256 publicado |\n|---|---|\n'
        for source in ['build/AstralRPG-Items.zip','build/mesa/AstralMesa.jar','build/mesa/config.yml']:
            text+=f'| `{source}` | `{hashlib.sha256((public/source).read_bytes()).hexdigest()}` |\n'
    text+='''
El ZIP local conserva cambios previos del dueño (minis Invocador y otros pendientes). No confundirlo con
una entrega aislada de esta tarea. No publicar a ciegas el ZIP acumulado. Revisar los pendientes previos
antes de instalarlo. La configuración regenerada también refleja precios de armadura que ya estaban en
el generador: integrar solo las 14 claves nuevas dentro de `nombres` y `descripciones`; no reemplazar
el config remoto completo. No cambia la privacidad de los ocho encantamientos mágicos anteriores.

## Instalación: reinicio diario de las 05:00

Preparar JAR en `plugins/update/` usando exactamente el nombre del JAR instalado; no dejar dos AstralMesa.
Versión interna nueva: **1.6.4**, superior a 1.5.3 del código y a 1.6.3 citada en el plan.
Conservar una sola copia activa de `special_weapons.sk` (el nombre local es distinto).
Instalar los tres scripts, el datapack y el JAR juntos durante la parada programada y arrancar a las 05:00.
**No recargar ninguno de estos scripts antes de ese arranque**: usan registros/tags y funciones del conjunto nuevo.
Si el panel necesita apagar para sustituir el datapack, hacerlo durante esa parada; no adelantar el reinicio.
No ejecutar `reiniciopendiente`, `/reload`, PlugMan ni `Worlds > Upload` en la fila world.

No requiere otros JAR nuevos: se apoya en los ya instalados AuraSkills, AstralProgression y AstralJefesInmunes.
Matagigantes consulta `tier(LivingEntity)` y `playerTier(Player,"fighting")` de AstralProgression,
la misma lógica del reparto de XP. Sin Progression, no concede ese bono. Escarcha consulta el detector
de AstralJefesInmunes, además de `astral.sinestados`; sin detector no aplica estados por precaución.
Temple de ExcellentEnchants debe seguir con `Temper.Damage_Amount.Per_Level: 0.0` y máximo I,
como ya prescribe `ee_descripciones.py`; de lo contrario se superpone el efecto viejo del plugin.

Después del arranque comprobar AstralMesa 1.6.4, datapack habilitado y cero errores nuevos de Skript/consola.
Para correcciones posteriores aisladas de scripts, ya con el conjunto instalado:
`skript:skript reload special_weapons`, `skript:skript reload astral_temple`,
`skript:skript reload astral_regen`. Para solo descripciones: `astralmesa reload`.
Estas recargas no sustituyen el reinicio requerido para esta primera instalación.

## Interruptor único

`function astral:encnuevos/apagar` guarda `#pub astral.encnuevos = -1`.
`function astral:encnuevos/publico` guarda `1` (predeterminado si no había estado).
El load conserva el apagado. El JAR consulta el mismo score antes de ofertas, golpes y curas;
actualiza atributos/tags al tick siguiente. Skript usa esos tags. El cast verifica el score directamente.
No hay excepción para OP ni ByTrainx cuando está apagado. Último Aliento conserva su recarga en PDC
por jugador al salir o reiniciar, usando cinco minutos reales; al vencer avisa al volver a estar conectado.

## Decisiones de implementación

- Crecimiento: un solo multiplicador del total de vida por las piezas; no modifica la base del tier.
- Recuperación: máximo entre piezas, espera 17/14/11 s; conserva el interruptor previo de regen fuera de pelea.
- Último Aliento: excluye daño PvP directo/proyectiles/fuente jugador, mundos con arena/duel, vacío y suicidio.
- Matagigantes/Ejecutor/Combo: espadas, hachas, guadañas y cuchillos Astral, por ID; lanzas excluidas.
- Ejecutor y Temple se comparan en el mismo handler de Skript y solo se aplica el mayor.
- Combo: +1% desde el primer golpe, tope 5/10/15%; memoria Java, reinicia a los 40 ticks o al cambiar blanco.
- Quiebra: +3/6/9% recibido por el mob de cualquier fuente durante 80 ticks; no acumula ni afecta jugadores.
- Alcance: atributo de interacción del jugador, +0,25/+0,5 al sostener una lanza válida; se retira al cambiarla/apagar.
- Renuevo y Purificar se aplican una vez a cada receptor al lanzar la cura, incluidos los receptores de party.
- Escudo Sagrado: exige vida llena antes de la cura; dura 200 ticks y renueva sin sumar. No restaura absorción gastada.
- Amplitud solo en Estallido (radio 2,5/3). Los bastones actuales perforan hasta tres blancos y no hacen daño de área;
  no se ofrece un encantamiento sin efecto en ellos. Si vuelve un bastón de área, deberá integrarse su radio.
- Concentración: +2%/nivel al `#pct` del cast; Estallido usa el mismo porcentaje en su evento de daño.
- Escarcha: chance fija 10% y lentitud II por 40 ticks, en los tres niveles según el pedido; jefes excluidos.

No existe una página dedicada a encantamientos en la Guía vigente. Se deja aquí el texto de los 14,
sin crear otra página. Los nombres/niveles y descripciones quedan en los tooltips de AstralMesa.

## Catálogo para jugadores

'''
    for _,(name,maximum,_,desc) in NUEVOS.items():
        text+=f'- **{name}** ({"I" if maximum==1 else "I–"+str(maximum)}): {desc}\n'
    text+='''
## Pruebas manuales para ByTrainx

En `/modo admin`, `/sala`, entregar con `/loot give ByTrainx loot astral:item/<id>`.
Seleccionar cada objeto antes de ejecutar `/enchant ByTrainx astral:<encantamiento> <nivel>`.
Ejemplos: `espada_1` + `ejecutor 4`, `lanza_1` + `alcance 2`, `baston_1` + `concentracion 5`,
`varita_curacion` + `renuevo 3`, `purificar 1`, `escudo_sagrado 3`, `varita_estallido` + `amplitud 2`.
En cuatro piezas de armadura aplicar `crecimiento 5`: vida máxima = anterior ×1,20; retirarlas debe volver a la anterior.
Repetir después de reaparecer y cambiar tier. Último Aliento en pechera: un golpe mortal deja 10%; otro no salva
durante cinco minutos. Comprobar aviso de recarga, cerrar/abrir y reconectar sin borrar el estado.
En cura comprobar que Wither desaparece primero y Veneno queda para la siguiente cura; no duplicar Renuevo/escudo.
Verificar Amplitud con un mob entre 2 y 3 bloques, y Escarcha en mob normal frente a un jefe real.
Apagar con la función y verificar ofertas/efectos ausentes; volver a público antes de anunciar.

## Reproducción

Desde la raíz (Python con PyYAML/Pillow; JDK 25):
```text
python datapack-src/build.py
python datapack-src/mesa_encantamientos.py --jdk <java25-bin>
python datapack-src/regen_fuera_pelea.py
python datapack-src/encantamientos_balance.py
python datapack-src/encnuevos.py
python -m unittest discover -s datapack-src -p test_encnuevos.py
python tools/probar_encnuevos_paper.py --java <java25.exe>
```
Los tests `test_mesa.py` tienen fallos previos: esperan AstralDecor 1.20.0 y el catálogo viejo de recetas.
El estado inicial ya tenía 368 funciones frente a 366 filas y AstralDecor 1.25.3.
Resultado: 18 tests de contrato/regresión aprobados; test_mesa suma 2 aprobados y esos 2 fallos previos.
Paper 26.1.2/JDK 25: 44 comprobaciones aprobadas tanto con la entrega local acumulada como con el ZIP/JAR
aislados de publicación; carga de los tres Skript sin errores de parseo nuevos.
El harness local no reemplaza una prueba visual con cliente ni la consola remota después de instalar.
El ensayo de esta tarea mide los porcentajes sin los listeners de daño aleatorio de AuraSkills;
su API y niveles siguen activos. Comprueba los tiers con AstralProgression real y el detector real de jefes.
Incluye Crecimiento x4/recalculo/retiro, Recuperación 20→11 s y máximo entre piezas, ambos ganadores
de Ejecutor/Temple, Combo/tope/expiración, Quiebra/expiración, Alcance, cast real de Concentración,
Escarcha con probabilidad controlada y exclusión de jefe, Último Aliento/recarga persistente, curas
reales vía encmagia_interno, Purificar prioritario, Renuevo, escudo renovado y apagar/abrir global.
No mide todavía una reaparición real con cliente, cinco minutos de espera real, el radio de Estallido
con cliente ni el comportamiento visual/remoto. La recarga se comprueba por marca persistente y vencimiento simulado.
No instalar los plugins de prueba. Los logs y servidores de ensayo permanecen en `.local/`.

## Discord — publicar únicamente cuando se confirme en vivo

Llegaron 14 encantamientos nuevos a la Mesa Astral, disponibles para todos: más vida y recuperación,
una segunda oportunidad ante un golpe mortal, mejoras de combate para armas y lanzas, y nuevas mejoras
de curación y magia. Último Aliento tiene cinco minutos de recarga y no funciona en PvP.
Ejecutor usa solo el mayor bono entre su efecto y Temple. Las curas y escudos nuevos se renuevan sin acumularse.
No hay requisitos nuevos de nivel de habilidad para encantar.
'''
    target=root/'build/deploy/encantamientos-nuevos.md'
    target.write_text(text,encoding='utf8')
    print(target)


if __name__=='__main__':
    delivery()
