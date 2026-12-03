"""Entrega limitada al tope y superficie de monturas; no reconstruye Items ni packs."""
from hashlib import sha256
from pathlib import Path
from mobs.mythic import spawns

ROOT = Path(__file__).resolve().parents[1]


def generate():
    random = ROOT / 'build/mythicmobs/randomspawns/astral.yml'
    random.write_text(spawns(), encoding='utf-8')
    files = [('build/runtime/AstralDecor.jar', '/plugins/AstralDecor.jar'),
             ('build/mythicmobs/randomspawns/astral.yml', '/plugins/MythicMobs/randomspawns/astral.yml')]
    rows = '\n'.join(f'| `{src}` | `{dst}` | `{sha256((ROOT / src).read_bytes()).hexdigest()}` |'
                     for src, dst in files)
    note = f"""# Monturas: tope y superficie — 02/12/2026

Preparado, sin instalar ni ejecutar comandos remotos. AstralDecor **1.25.7**.

| Archivo local | Destino | SHA-256 |
|---|---|---|
{rows}

## Instalacion por Claude

1. Confirmar Paper 26.1.2, MythicMobs 5.13.0 y AstralDecor 1.25.6 como base.
   Respaldar solo los dos archivos de destino. Conservar configuraciones y mundos.
2. Se requiere apagar y arrancar para cargar el JAR. Respetar el reinicio diario
   autorizado; no reiniciar por cuenta propia. Alternativa con servidor encendido:
   preparar el JAR en `/plugins/update/AstralDecor.jar` para ese reinicio.
3. Instalar el YAML en su destino. `mm reload` carga solo el YAML; NO carga el JAR.
   Si ambos se instalan con servidor apagado, el arranque carga todo sin recarga.
4. Confirmar en consola `AstralDecor v1.25.7`, sin errores al habilitar MythicMobs.
   Ejecutar `mm mobs listactive`, esperar 5–6 minutos con los chunks afectados
   cargados y repetir. Buscar `Montura natural abandonada retirada`.
   El total global puede superar seis: el limite es por especie y radio de 128.
   Revisar los dos grupos observados y confirmar que adoptadas/pasajeros siguen.
5. Cuando quede verificado en vivo, anunciar el arreglo en Discord segun CLAUDE.md.
   Texto preparado: “Monturas naturales: corregimos la acumulacion de ejemplares
   sin adoptar y las apariciones bajo tierra. Tus monturas conservan su dueno”.

No instalar Items, recursos privados, otros JAR ni mapas. Nunca sustituir mundos
ni usar Worlds > Upload en world. No hay cambios de resource pack.

## Diagnostico y comportamiento

REPLACE real conserva Bukkit NATURAL: la hipotesis de CUSTOM quedo descartada.
El JAR anterior ya cancela el septimo nacimiento en Paper. El fallo comprobado
es que no reduce excedentes existentes cerca de jugadores: el plazo por ausencia
se renueva indefinidamente. El origen historico exacto de los 76 grillos remotos
no se puede atribuir sin inspeccionar sus datos y las configs realmente instaladas.
El log citado tambien contiene retiros de lagarto y chocobo.

El generador ya incluye `outside true` para las seis especies. Se regenera ese
YAML y se entrega para asegurar su instalacion; el runtime agrega una barrera de
altura de superficie que tampoco permite reemplazos bajo un techo solido.
El nuevo plazo PDC `astral:mount_excess_since` dura cinco minutos completos;
retira solo el excedente natural sin adoptar o naturales subterraneas. Se revisa
cada 30 segundos y al cargar chunks, sin forzar cargas. Al quedar seis se detiene
la reduccion por exceso. Se conserva la limpieza por ausencia previa.

Se excluyen dueno nativo/PDC/Mythic, nombre o modo Astral, pasajeros vanilla y
BetterModel, mascotas, invocaciones, padre Mythic, spawners y origen no natural.
Si se adopta una candidata se cancela su plazo. El JAR conserva byte a byte todos
los recursos y clases anteriores excepto AstralMounts y plugin.yml.

## Reproduccion local

Compilar con `python datapack-src/build_runtime.py --mounts-only --jdk <JDK25/bin> --server <Paper-local>`.
Generar esta entrega con `python datapack-src/deploy_monturas_tope.py`.
Ensayos: `python tools/probar_monturas_tope_paper.py --java <java25.exe> --base <Paper-local>`
y `python tools/probar_monturas_lag_paper.py --java <java25.exe> --base <Paper-local>`.
Las pruebas no conectan al servidor remoto; los logs permanecen en `.local/`.
Resultado: 66 comprobaciones del ensayo REPLACE y 14 de limpieza/persistencia,
sin fallos, en Paper 26.1.2 con MythicMobs 5.13.0 y BetterModel 3.6.0.
La prueba REPLACE fuerza probabilidad 1 y seis biomas distintos para cubrir todas
las especies; usa los mobs reales y la condicion `outside true`. La comprobacion
remota de los 76 grillos y la prueba visual del dueno siguen pendientes.
"""
    target = ROOT / 'build/deploy/monturas-tope.md'
    target.write_text(note, encoding='utf-8')
    print(target)


if __name__ == '__main__':
    generate()
