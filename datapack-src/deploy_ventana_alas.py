"""Entrega aislada de ventana: no regenera datapacks ni publica R2."""
import hashlib
import json
import zipfile
from pathlib import Path
import deploy_navepremios as D
import alas_forja as A
import ventanas_19_11 as V
from deploy_guia_esc import rewrite
from terceros import privado

ROOT = Path(__file__).resolve().parents[1]
BASE = privado() / 'build/entregas/combinado-29-11/AstralRPG-Textures.zip'
OUT = privado() / 'build/entregas/forja-alas-29-11'
BASE_SHA = '25d32b119bd2834624004d96c94bfd24a0c147ae'
FONT = 'assets/minecraft/font/default.json'

def change(names, z):
    files, providers = {}, []
    for i, (g, v, piece, height, ascent, x, advance) in enumerate(V._tiles_hd('alas')):
        path = f'font/ventanas2011/alas_{i}.png'
        files['assets/astral/textures/' + path] = V.png(piece)
        providers += [dict(type='bitmap', file='astral:'+path, height=height, ascent=ascent, chars=[g]),
                      dict(type='space', advances={v: -(advance+x)})]
    assert not set(files) & set(names)
    font = json.loads(z.read(FONT))
    def chars(ps):
        return {c for p in ps for row in p.get('chars', []) for c in row} | {c for p in ps for c in p.get('advances', {})}
    assert not chars(font['providers']) & chars(providers), 'Colision de glifos'
    assert {V.START, V.END, V.ADELANTE_112} <= chars(font['providers'])
    font['providers'] += providers
    files[FONT] = json.dumps(font, ensure_ascii=False).encode()
    return files

def generate():
    assert hashlib.sha1(BASE.read_bytes()).hexdigest() == BASE_SHA
    OUT.mkdir(parents=True, exist_ok=True)
    final = OUT / 'AstralRPG-Textures.zip'
    rewrite(BASE, final, change)
    # Conservar exactamente el indice de pecheras del JAR vigente.
    with zipfile.ZipFile(ROOT/'build/navepremios/AstralAlas.jar') as z:
        assets = json.loads(z.read('assets.json'))
    D.runtime(assets)
    # Script completo solo en circuito local; no publicar copias remotas.
    source = ROOT/'.local/servidor-29-11/sk/astral_servicios.sk'
    text = source.read_text(encoding='utf8')
    patched = A.patch_services(text)
    assert A.patch_services(patched) == patched
    (OUT/'astral_servicios.sk').write_text(patched, encoding='utf8', newline='\n')
    sha = hashlib.sha1(final.read_bytes()).hexdigest()
    (OUT/'pack.sha1').write_text(sha+'\n')
    with zipfile.ZipFile(BASE) as before, zipfile.ZipFile(final) as after:
        delta = change(before.namelist(), before)
        assert set(after.namelist()) == set(before.namelist()) | set(delta)
        for n in before.namelist():
            if n != FONT:
                assert before.read(n) == after.read(n), n
    print('FINAL SHA-1:', sha)
    manifest(sha)

def manifest(sha):
    private = '.local/terceros/AstralRPG-privado/build/entregas/forja-alas-29-11'
    jar = ROOT/'build/navepremios/AstralAlas.jar'
    script = OUT/'astral_servicios.sk'
    doc = f'''# Forja: Alas del Vacio (29/11/2026)

Implementado y preparado localmente. Sin instalacion remota, sin R2 ni Discord.
AstralAlas 1.1.0; Paper 26.1.2 / Java 25. Solo cambia la ventana y el icono.

## Archivos exactos

| Local | Destino | Huella |
| --- | --- | --- |
| `build/navepremios/AstralAlas.jar` | `plugins/AstralAlas.jar` | SHA-256 `{hashlib.sha256(jar.read_bytes()).hexdigest()}` |
| `{private}/astral_servicios.sk` | `plugins/Skript/scripts/astral_servicios.sk` | SHA-256 `{hashlib.sha256(script.read_bytes()).hexdigest()}` |
| `{private}/AstralRPG-Textures.zip` | Pack FINAL que debe recibir el cliente | SHA-1 `{sha}` |

FINAL base EN VIVO: `25d32b119bd2834624004d96c94bfd24a0c147ae`, ruta
`.local/terceros/AstralRPG-privado/build/entregas/combinado-29-11/AstralRPG-Textures.zip`.
Agrega seis PNG `assets/astral/textures/font/ventanas2011/alas_0.png` a `alas_5.png`
y doce providers en `assets/minecraft/font/default.json`. Conserva todos
los providers anteriores y cada otra entrada byte por byte. Glifos F6C0..F6C5 y F6C8..F6CD,
sin colisiones; tiles de hasta 224 px de alto. El FINAL queda privado.

NO instalar ningun datapack en esta tarea: el NavePremios instalado conserva
sus recetas `data/astral/function/forge/r/367.mcfunction` y `368.mcfunction`.
No regenerar ni subir los ZIP generales Items/NavePremios/Textures del workspace.
No instalar AstralDecor.jar de otra tarea.

## Ventana y permisos

Cofre de seis filas. Pechera copia en 20; alas reales (una copia) en 24 al
combinar, o muestra con modelo astral:alas_vacio al separar. Combinar: 36-39;
separar: 41-44. Todos usan astral:viajes/blank con nombre y lore. El boton
del otro estado no actua. Confirmacion en segundo clic, costo 150.000.000,
validacion de inventario/pechera y transacciones conservadas. ESC cancela.

Herrero: conserva slot 9, en la franja libre a la izquierda del recuadro EQUIPO;
solo cambia el modelo a astral:alas_vacio. La copia remota del 29/11 TODAVIA
contiene el filtro ByTrainx para ese acceso del menu: se conserva porque esta
tarea prohibe cambiar permisos. /alasforja sigue respetando navepremios.publico.
No ejecutar comandos de apertura/cierre publico durante la instalacion.

El script completo se deriva de `.local/servidor-29-11/sk/astral_servicios.sk`;
el unico cambio es el item del slot 9. Si la copia remota cambio, descargarla,
revisar el diff y regenerar el parche; no pisar cambios posteriores.

## Instalacion pendiente de Claude

No se uso navegador ni API. El servidor principal documentado es Empower;
Aternos es copia. Instalar en el servidor que confirme el dueno, con navegador.
No sustituir mundos ni usar Worlds > Upload en world.

1. Comparar con la copia vigente y guardar los tres archivos reemplazados y las
   propiedades actuales para poder volver atras.
2. Preparar el mecanismo autorizado para que el cliente reciba el FINAL privado
   y verificar su SHA-1. Esta tarea NO lo sube a R2. Mientras siga sirviendose el
   pack viejo, NO cambiar el SHA ni instalar el JAR (mostraria glifos sin dibujo).
3. Con el FINAL ya disponible, actualizar justo antes de arrancar:
   `resource-pack-sha1={sha}` en `server.properties`. Conservar la URL existente
   solamente si ya entrega este FINAL; verificar la descarga completa.
4. Apagar para reemplazar `plugins/AstralAlas.jar` y el script indicado, y arrancar.
   Requiere reinicio completo por el JAR. No usar /reload ni recarga de plugins.
   Solo para una correccion posterior del script: `skript reload astral_servicios`.
5. Revisar consola: AstralAlas 1.1.0 y Skript sin errores. Con el pack aceptado,
   abrir /alasforja con pechera en mano, revisar alineacion a distintas escalas
   GUI, ambos botones, confirmar separar, falta de plata/espacio y cerrar con ESC.
6. Cuando este efectivamente en vivo, preparar el aviso de Discord segun las
   reglas del proyecto. Texto: "La Forja tiene una nueva ventana para combinar
   y separar las Alas del Vacio. Separarlas sigue costando 150 millones."

## Regeneracion y verificaciones

Desde raiz, con Python que tenga Pillow y NumPy:

```text
python datapack-src/ventana_alas.py
python datapack-src/deploy_ventana_alas.py
python tools/probar_navepremios_paper.py --java JAVA25 --base PAPER_LOCAL --work DIRECTORIO_NUEVO
python tools/verificar_terceros.py
```

Desde datapack-src: `python -m unittest test_navepremios test_autoventa
test_guia_cofre test_mazmorras_puntaje test_ventana_alas` (una sola linea).
Resultado: 35 unitarios existentes + 4 nuevos OK. Paper aislado: 80 controles
OK, cero fallos; persistencia tras reinicio OK. Incluye cobro exacto, no perdida
de objetos, combinacion, separacion, cancelacion, inventario lleno y botones.
Logs exclusivamente locales: `.local/forja-alas-29-11-probe-2/`.

Vistas generadas: `build/previews/ventana_alas.png` y
`build/previews/ventana_alas_slots.png` (casillas marcadas). Son composiciones
del fondo a escala GUI, como Renacer, NO capturas de un cliente en juego.
Pendiente revision visual con cliente y consola remota despues del despliegue.
'''
    (ROOT/'build/deploy/forja-alas-29-11.md').write_text(doc, encoding='utf8', newline='\n')

if __name__ == '__main__':
    generate()
