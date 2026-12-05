"""Entrega aislada de la correccion de vida; no regenera ni publica el datapack principal."""
import hashlib
import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def generate(report=None):
    jar = 'build/runtime/AstralProgression.jar'
    sha = hashlib.sha256((ROOT / jar).read_bytes()).hexdigest()
    if report:
        result = json.loads(report.read_text(encoding='utf8'))
        if result['failures'] != 0 or result['checks'] < 129:
            raise ValueError('La matriz completa de Paper debe pasar antes de entregar')
        result['jar_sha256'] = sha
        result['baseline_1_9_0'] = {'reproducido': True, 'vida_guardian_antes_de_renacimiento': 4062500000,
                                   'vida_guardian_correcta': 1625000}
        out = ROOT / 'build/vida-guardian/verificacion.json'
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf8')
    (ROOT / 'build/deploy/vida-guardian-05-12.md').write_text(f'''# Vida del Guardian Musgoso — 05/12/2026

Entrega preparada. Servidor y Discord pendientes de Claude; no se accedio al remoto.
Empower es el principal documentado; Aternos es copia. Confirmar el destino.

## Causa y cuenta

`tanda5a.mythic_catalog()` buscaba la palabra `guardian` en el ID para marcar jefes.
Incluia las doce variantes `astral_esq_guardian*`, que son oleadas. Progression
aplicaba el cociente T1→T6 reservado a jefes sobre el tier ya aplicado por mob/roll.
Reproducido en Paper con el JAR 1.9.0 y la definicion real de la oleada sin modelo privado:
650 sin renmaz; 4.062.500.000 con renmaz, antes del multiplicador de renacimiento.

Escala vigente (`escala.py`, `docs/ESCALA_TIERS.md`):

- T6: 312.500 de dano × 4 golpes = 1.250.000 de vida de referencia.
- Guardian (26 base): 26 / 20 × 1.250.000 = **1.625.000**.
- Un renacimiento: ×(1 + 1) = **3.250.000**.
- Error: ×(1.250.000 / 500) = ×2.500 adicional → **8.125.000.000**.
- Los 8.084.967.000 de la captura son compatibles con ese maximo tras recibir dano;
  sin inspeccionar esa entidad remota no se certifica su historial exacto.
- Se conservan factores independientes: elite, x1,5 de Santuario/Nave y dificultad de
  grupo (oleada solo x1,5 si corresponde: 4.875.000 para ese T6 con un renacimiento).
  El azar de oleada puede dar T5/T7: cada uno conserva su escala propia.

## Correccion

AstralProgression **1.9.1** reconoce el atributo `astral:tier` como escala ya aplicada,
aunque el config instalado siga marcando el mob como jefe. El catalogo nuevo excluye
los esqueletos de oleada de los jefes; el Guardian real de Minas conserva su categoria.
Los jefes con vida fija siguen usando su cociente de tier. Sin renmaz no cambia la vida.

Entidades antiguas: al iniciar y al cargar chunks se quita solo `astral:renmaz` si
coexiste con `astral:tier`. Conserva el porcentaje herido, elite, renacimiento y grupo.
Recupera el tier original desde el atributo (incluido +/-1) y actualiza su score,
etiqueta y nombre. La reparacion repetida no acumula cambios ni cura.

## Archivo a instalar y reinicio

| Local | Destino con servidor apagado | SHA256 |
| --- | --- | --- |
| `{jar}` | `plugins/AstralProgression.jar` (reemplazar el JAR existente, sin duplicarlo) | `{sha}` |

1. Descargar respaldo del JAR y config actuales a carpeta privada. Comprobar version:
   esta entrega parte de 1.9.0 (ajuste de tiers del 05/12). Si remoto es posterior,
   comparar antes de reemplazar. Mantener configuracion, datos y todos los mundos.
2. Requiere **apagado y arranque completo** por el JAR. Esperar reinicio programado;
   no reiniciar autonomamente ni activar reiniciopendiente. Si se prepara encendido,
   usar `plugins/update/AstralProgression.jar` para el siguiente arranque.
3. No usar `reload`, `mm reload` ni `skript reload`: no cargan esta correccion.
   No subir Items.zip, configs completas, mapas ni Worlds > Upload en world.
4. Si Aternos impide instalar JAR propio, el despliegue queda bloqueado alli; no
   usar APIs privadas ni eludir restricciones. Claude continuara desde el navegador.
5. Tras arrancar, verificar consola sin errores y `version AstralProgression` = 1.9.1;
   descargar el JAR instalado y comparar SHA256. Confirmar tambien `renmaz ver`.

## Mobs existentes y verificacion en consola

La reparacion es automatica al cargar cada entidad. No hace falta eliminar mobs,
reiniciar salas ni volver a ejecutar mob/roll (esto podria cambiar tier o curar).
Para comprobar un Guardian cercano en una copia concreta, consola:

```text
execute in minecraft:bosque as @e[type=minecraft:skeleton,tag=ad.esq.guardian,distance=0..,limit=1] run data get entity @s UUID
execute as <UUID> run attribute @s minecraft:max_health get
execute as <UUID> run attribute @s minecraft:max_health modifier value get astral:tier
execute as <UUID> run attribute @s minecraft:max_health modifier value get astral:renmaz
execute as <UUID> run data get entity @s Health
execute as <UUID> run data get entity @s Tags
```

Cambiar bosque por la copia real. `astral:renmaz` debe informar modificador inexistente
en una oleada con tier. Para un chunk descargado, entrar/cargar la zona despues del
reinicio basta para repararlo. La vida herida puede ser inferior a la maxima calculada.
Probar una oleada nueva T6, golpear con un renacido y comprobar x2 estable; probar
jugador sin renacer y jefe real. Cliente y consola remota siguen pendientes.

## Regeneracion y pruebas

Compilar con `tanda5a.build(java25, paper_local)` desde Python en datapack-src;
preservar las salidas locales ajenas de `generate()`. Luego ejecutar
`python datapack-src/deploy_vida_guardian.py` para esta entrega y su hash.
No es necesario regenerar datapack, MythicMobs ni resource pack: no cambian.
`build/tanda5a/AstralProgression/config.yml` es referencia regenerada; no sustituir
la configuracion instalada. El JAR funciona con el config antiguo.

Suites: test_renacer_mazmorras (11), test_tanda3b (5), test_tanda5a (7), test_skill_tiers (3).
Se actualizo una expectativa vieja de Creeper nuclear (30%→10%, codigo ya vigente).
Ensayo `tools/probar_renmaz_paper.py --java <java25> --base <Paper-local> --work <banco-nuevo-en-.local>`:
config antiguo, Guardian Mythic real sin modelo, mundos normales/renacidos, x2 repetido,
reparacion conservando 40% de vida, carga repetida y regresiones previas de jefes/XP/cofres.
Incluye Bosque, Minas, Tumba, Cumbre, Forja, Santuario, Nave, Fosa, Oceano, Cavernas y Vacio.
Informe sanitizado: `build/vida-guardian/verificacion.json`. Logs solo en .local.

## Aviso preparado; no publicado

Corregimos la vida desmedida de los Guardianes Musgosos en las mazmorras renacidas.
Ahora respetan la vida de su tier; los que ya aparecieron se corrigen al cargar la zona.
Publicar por Claude cuando confirme que el arreglo esta en vivo.
''', encoding='utf8')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--paper-report', type=Path)
    generate(parser.parse_args().paper_report)
