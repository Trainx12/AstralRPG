"""Entrega de la tanda 2, aislada del trabajo previo. No publica ni se conecta al servidor."""
import hashlib
import io
import json
from pathlib import Path
import subprocess
import zipfile
import yaml
from encnuevos import generate, NUEVOS

ROOT = Path(__file__).resolve().parents[1]
BASE = 'cb6ccf70'
PUBLIC = ROOT/'.local/encnuevos-tanda2-publicacion'
SECOND = list(NUEVOS)[14:]
ROWS = [
    ('build/AstralRPG-Items.zip', 'world/datapacks/AstralRPG-Items.zip'),
    ('build/mesa/AstralMesa.jar', 'plugins/update/AstralMesa.jar'),
    ('build/mesa/config.yml', 'plugins/AstralMesa/config.yml: integrar nombres/descripciones astral de ambas tandas'),
    ('build/clases/AstralClases.jar', 'plugins/update/AstralClases.jar'),
    ('build/gomera/AstralGomera.jar', 'plugins/update/AstralGomera.jar'),
    ('build/economia/Skript/scripts/astral_economia.sk', 'plugins/Skript/scripts/astral_economia.sk'),
    ('build/minas/Skript/scripts/astral_minas.sk', 'plugins/Skript/scripts/astral_minas.sk'),
    ('build/gameplay/astral_armas_especiales.sk', 'plugins/Skript/scripts/special_weapons.sk'),
    ('build/gameplay/astral_temple.sk', 'plugins/Skript/scripts/astral_temple.sk'),
    ('build/gameplay/astral_regen.sk', 'plugins/Skript/scripts/astral_regen.sk'),
]

def original(path):
    return subprocess.check_output(['git', 'show', BASE+':'+path], cwd=ROOT)

def write(path, content):
    p = PUBLIC/path
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(content)

def prepare():
    with zipfile.ZipFile(io.BytesIO(original('build/AstralRPG-Items.zip'))) as z:
        before = {n: z.read(n).decode('utf8') for n in z.namelist()}
    files = before.copy()
    generate(files)
    changed = {n for n in files if files[n] != before.get(n)}
    allowed = {f'data/astral/enchantment/{key}.json' for key in SECOND} | {'data/astral/tags/item/encnuevos_armas.json'}
    if not changed <= allowed:
        raise ValueError('El ZIP aislado mezcla cambios fuera de la tarea: '+str(changed-allowed))
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, 'w', zipfile.ZIP_DEFLATED) as z:
        for n, data in sorted(files.items()):
            info = zipfile.ZipInfo(n, (2026, 11, 29, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            z.writestr(info, data)
    write('build/AstralRPG-Items.zip', buffer.getvalue())
    cfg = yaml.safe_load(original('build/mesa/config.yml'))
    for section, index in [('nombres', 0), ('descripciones', 3)]:
        for key in SECOND:
            cfg[section]['astral:'+key] = NUEVOS[key][index]
    content = yaml.safe_dump(cfg, sort_keys=False, allow_unicode=True).encode('utf8')
    write('build/mesa/config.yml', content)
    buffer = io.BytesIO()
    with zipfile.ZipFile(ROOT/'build/mesa/AstralMesa.jar') as source, zipfile.ZipFile(buffer, 'w') as target:
        for info in source.infolist():
            target.writestr(info, content if info.filename == 'config.yml' else source.read(info.filename))
    write('build/mesa/AstralMesa.jar', buffer.getvalue())
    # El generador de Economía ya tenía un comentario anterior no regenerado: dejarlo fuera del commit.
    path = 'build/economia/Skript/scripts/astral_economia.sk'
    economy = (ROOT/path).read_text('utf8')
    old_comment = '# pasar como mucho {@pagolim}$ (una tirada del Gacha de Armas) cada hora, sumando todos los que le pasen.'
    new_comment = '# pasar como mucho {@pagolim}$ cada hora, sumando todos los que le pasen.'
    if old_comment in original(path).decode('utf8'):
        economy = economy.replace(new_comment, old_comment)
    write(path, economy.encode('utf8'))
    print(f'ZIP aislado: {len(changed)} registros/tags; config y JAR sin precios ajenos -> {PUBLIC}')

def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def delivery():
    text = '''# Segunda tanda de encantamientos — entrega para Claude

**Implementación local, sin despliegue remoto.** La tabla del plan enumera 14 nuevos (no 15):
28 contando la tanda anterior. Abiertos a todos, sin nuevos requisitos de skill, sin resource pack.
Usan el mismo catálogo `encnuevos.py`, módulo AstralMesaNuevos y score `#pub astral.encnuevos`.

## Archivos locales acumulados (ambas tandas)

| Archivo local | Destino exacto | SHA-256 acumulado |
|---|---|---|
'''
    for source, destination in ROWS:
        text += f'| `{source}` | `{destination}` | `{digest(ROOT/source)}` |\n'
    text += '\n## Publicación aislada\n\n'
    text += 'El ZIP publicado parte de cb6ccf70 y modifica solo 14 registros y un tag de armas.\n'
    text += 'JAR/config de Mesa publicados conservan los precios de esa base. El árbol local conserva los cambios previos.\n'
    text += 'No instalar a ciegas el acumulado: incluye minis y otros pendientes previos del dueño.\n'
    text += '| Ruta publicada | SHA-256 aislado |\n|---|---|\n'
    for source, _ in [*ROWS[:3], ROWS[5]]:
        text += f'| `{source}` | `{digest(PUBLIC/source)}` |\n'
    text += '''
## Instalación conjunta a las 05:00

AstralMesa **1.6.5**, AstralClases **1.3.3**, AstralGomera **1.0.1**.
Confirmar el destino: la documentación señala Empower como principal y Aternos como copia.
Preparar los JAR en plugins/update usando el nombre exacto de cada JAR instalado; no dejar duplicados.
Si el panel no admite update, sustituir los JAR en plugins durante la parada programada.
Instalar datapack y todos los scripts de la tabla durante esa misma parada; conservar una sola copia
activa de special_weapons.sk. Integrar solo las claves de nombres/descripciones en el config remoto.
Conservar AstralMinasLimite, sus datos y su interruptor actuales; no actualizar su JAR en esta tarea.

**Requiere apagar y arrancar: entra en el reinicio diario de las 05:00. No recargar antes.**
No ejecutar reiniciopendiente, /reload ni PlugMan. Nunca sustituir mundos ni usar Worlds > Upload.
No cambiar permisos/interruptores de contenido previo. No publicar Discord antes de confirmar que está en vivo.
Después del arranque: comprobar versiones, datapack habilitado y consola sin errores nuevos.
Solo para correcciones posteriores, con todo el conjunto instalado:
`astralmesa reload` (descripciones), `skript:skript reload astral_economia`,
`skript:skript reload astral_minas`, `skript:skript reload special_weapons`,
`skript:skript reload astral_temple`, `skript:skript reload astral_regen`.
Esas recargas no sustituyen el reinicio inicial.

## Decisiones

- Francotirador captura origen y encantamientos al disparar. Cuenta tramos completos de 10 bloques, tope tres.
- Rebotes: blancos distintos, ordenados por distancia, con línea de visión; fuente de proyectil y protecciones normales.
  No encadenan ni disparan efectos de golpe cuerpo a cuerpo. Jugadores solo en mundos de arena/duelo con PvP activo.
- Nudillos: cuenta el mayor nivel entre manos; no suma ambas. Ráfaga se corta a los 40 ticks y no cuenta barridos internos.
  Puño de Hierro consulta AstralJefesInmunes/astral.sinestados como Escarcha.
- Sombra consume el primer golpe efectivo de cualquier arma por jugador y enemigo, aunque sea frontal;
  guarda la marca en el enemigo. No depende de invisibilidad y no agrega Sangrado.
- Barrido Amplio amplía el radio de AstralClases; Cosecha suma su cura porcentual con recarga de diez ticks.
- Prospector agrega una unidad, no un stack de Fortuna, en picado normal, taladro y Minero de Vetas.
  Comprueba pozo/rango/bloque y entrega todo mediante am_give/AstralMinasLimite; conserva recorte y autoventa.
- Saqueo aumenta solo pagos de mobs; el bono del que mata se aplica antes de repartir a la party.
  Admite nudillos de secundaria; usa el mayor nivel entre armas, sin sumarlas.
  La función de premios de jefes de mazmorra queda intacta, igual que minas, cofres y rankings.
- Experto cuenta solo la pechera. En Tala suma sus puntos porcentuales con Leñador Veloz; no modifica XP vanilla.
- Agilidad usa el atributo Bukkit para poder retirarlo al apagar el interruptor compartido; no modifica la velocidad base.
- No existe tabla de pesca por tier ni tier de Pesca en AstralProgression. Se usa el mayor tier entre
  Combate/Arquería/Hechicería, consultado al pescar. Agrega un material al pez, sin reemplazarlo:
  T1 fragmento_cristal; T2 cristal_arcano; T3 cristal_refinado; T4 netherita_reforzada; T5 nucleo_astral;
  T6 fragmento_ocaso; T7 esquirla_eclipse; T8 nucleo_supernova; T9 esencia_vacio; T10 corazon_fin.
  Son materiales existentes; la caña y el nivel se capturan al lanzar, incluida mano secundaria.

## Catálogo nuevo

'''
    for key in SECOND:
        name, maximum, _, desc = NUEVOS[key]
        text += f'- **{name} I–{maximum}:** {desc}\n'
    text += '''
## Verificación y pendientes

52 pruebas de contrato/regresión aprobadas. Paper 26.1.2/JDK25: 101 comprobaciones aprobadas
con ZIP/JAR/config aislados de publicación; scripts de Economía, Minas, Rankings y ambas tandas cargados.
Incluye Ráfaga en secundaria, Sombra con AstralClases real, Francotirador por distancia,
Agilidad/retiro, Saqueo principal/secundaria/sin sumar manos, XP real por comandos de AuraSkills,
Cosecha/recarga, radio de Barrido, pesca de material T10 y ambos rebotes al 50% sin encadenar.
Las probabilidades se controlan en el ensayo; no se midió su frecuencia estadística.
La auditoría `tools/verificar_terceros.py` pasó sin arte privado en archivos versionados/ZIP.
`test_mesa`: dos aprobados y los mismos dos fallos previos documentados en la tanda 1:
366 filas frente a 368 funciones; espera AstralDecor 1.20.0 frente a 1.25.3 existente.
No se modificó AstralDecor ni su catálogo. No hay fallos nuevos de esas pruebas.
Sigue pendiente probar Prospector picando con cliente, autoventa/inventario lleno en el servidor real,
el PvP con jugadores y la presentación/controles. No se afirma instalación ni revisión de consola remota.

Pruebas reproducibles desde la raíz (JDK25/Python con PyYAML, Pillow y NumPy):
`python -m unittest discover -s datapack-src -p "test_encnuevos*.py"`
`python tools/probar_encnuevos_paper.py --java <java25.exe>`
Para las copias aisladas: agregar `--artifacts .local/encnuevos-tanda2-publicacion` al ensayo Paper.
El ensayo NMS sin cliente no sustituye la prueba visual del dueño ni la revisión de consola remota.
No instalar EncMagiaProbe.jar ni los scripts de prueba.
Generadores: build.py, mesa_encantamientos.py, clases.py, gomera.py, minas.py y economia.py;
los tres plugins requieren `--jdk <java25-bin>`. `deploy_encnuevos_tanda2.py` prepara las variantes aisladas
y regenera este manifiesto. `encnuevos.py` también dirige a esta entrega vigente;
el documento de la tanda 1 queda como antecedente histórico.

## Discord (texto listo; publicar tras confirmar en vivo)

Llegan 14 encantamientos nuevos a la Mesa Astral, disponibles para todos: mejoras para arcos,
nudillos, guadañas, cuchillos y Gomera, más oportunidades de minerales y materiales de pesca,
XP de habilidades, velocidad y plata al derrotar mobs. Todos usan porcentajes pequeños;
los rebotes no se encadenan y Puño de Hierro no aturde jefes. No hay requisitos nuevos de habilidad para encantar.
'''
    (ROOT/'build/deploy/encantamientos-nuevos-2.md').write_text(text, encoding='utf8')

if __name__ == '__main__':
    prepare()
    delivery()
