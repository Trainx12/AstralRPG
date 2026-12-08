"""Instrucciones de despliegue E7 generadas con hashes de los artefactos reales."""
import hashlib


def write(root,out):
    rows=[('AstralAccesorios.jar','plugins/AstralAccesorios.jar'),('AstralRaros.jar','plugins/AstralRaros.jar'),('principal.yml','plugins/DeluxeMenus/gui_menus/principal.yml'),('guia_astral.yml','plugins/DeluxeMenus/gui_menus/guia_astral.yml'),('guia_astral_n.yml','plugins/DeluxeMenus/gui_menus/guia_astral_n.yml'),('astral_minas.sk','plugins/Skript/scripts/astral_minas.sk')]
    body='# E7 — Accesorios y drops raros\n\nPreparado local. Privado, sin despliegue ni anuncios.\n\n| Archivo local | Destino | SHA-256 |\n|---|---|---|\n'
    for name,dest in rows:
        if (out/name).exists():body+=f'| build/accesorios/{name} | {dest} | `{hashlib.sha256((out/name).read_bytes()).hexdigest()}` |\n'
    body+='''
## Dependencias y pack

Paper 26.1.2 / Java 25; AstralColecciones E2, AuraSkills, Skript, Vault y economía
vigente. E3/E6 requeridos para el script acumulado de Minas. MythicMobs opcional
para tablas por ID. DeluxeMenus para accesos. No instalar el plugin de prueba.
Conservar configs y datos existentes. Los catálogos son referencia del config
incluido en el JAR: primera instalación lo crea automáticamente.

`build/accesorios/pack-delta.zip` NO es un pack instalable. La base instalada
no fue verificada desde el panel. Claude debe leer `resource-pack-sha1`, localizar
ese FINAL exacto y aplicar deltas previos pendientes E2/E3/E6, conservándolos:

```text
python datapack-src/accesorios.py --jdk <bin-java25> --base-final <FINAL-verificado.zip> --base-sha1 <sha1-de-ese-final>
```

El generador verifica SHA-1 y preserva todas las entradas ajenas a E7. Sale a
`.local/terceros/AstralRPG-privado/build/entregas/e7-accesorios/AstralRPG-Textures-FINAL.zip`.
Hashes de base y final: `build/accesorios/pack-base.json`, sólo si se generó.
Claude sube FINAL a R2, verifica la descarga y cambia `resource-pack-sha1`.
No subir el delta como FINAL. No publicar packs privados en GitHub.

## Instalación pendiente

Confirmar destino: CLAUDE.md indica Empower vigente y Aternos como copia.
No se tocó ninguno. Si Aternos no permite estos JAR propios, queda bloqueado allí;
no usar APIs privadas. Nunca sustituir mundos ni Worlds > Upload en world.

Respaldar cada destino. Comparar los menús completos con la configuración remota:
esta entrega conserva E1/E2/E3/E6 locales; no pisar cambios remotos posteriores.
Instalar en un apagado/subida/arranque coordinado con el dueño o reinicio diario.
Los dos JAR requieren REINICIO COMPLETO. No PlugMan ni `/reload`.
No activar reinicio por servidor vacío.

Tras arrancar revisar consola, `version AstralAccesorios`, `version AstralRaros`,
`accesorios publico no`, `raros publico no`, `dm reload`.
Si sólo cambia Minas y el JAR ya está cargado: `skript:skript reload astral_minas`.
No anunciar Discord ni abrir al público durante el piloto.

## Probar en /sala

- `/modo admin`, `/sala`, `/accesorios`, `/accesorios catalogo`, `/raros`;
  ver estantes, iconos, lore, accesos en `/menu` y Guía sin solapamientos.
- `/accesorios dar hierro_1 ByTrainx` (repetir tres veces); depositar/retirar,
  inventario lleno, shift/números/doble clic/arrastre. Sólo cuenta el mejor de la línea.
- `/accesorios mejorar` sosteniendo una de tres piezas iguales: gasta tres y da
  la etapa siguiente; verificar que `/ah sell` permite listar una pieza retirada.
  Objetos singulares con UUID: no van al Bazar de productos fungibles.
- Ampliar con plata y colecciones; sin saldo/nivel no cobra. Alternar las tres
  afinaciones, entrar/salir de arena, morir, reconectar y reiniciar: Bolsa intacta.
- Colecciones nivel 3/6/10: reclamar cada hito una sola vez. E4/E5/E10 usan la API
  documentada cuando existan; no habilitar fuentes ficticias desde comandos.
- Matar mobs con tablas: azar real 1/500–1/10000; suerte de E6 y Bolsa suma.
  Avisos con hover sólo al dueño durante piloto; sonido/title/partículas según
  `/efectos`. Otra cuenta y tolva no levantan por 60 s; luego sí.
- `/accesorios dar brujula_astral ByTrainx`: estrella con daño T1/T5/T10, maná,
  recarga, paredes/PvP/arenas protegidos. Agachado revela señales E10 etiquetadas
  `astral.secreto` + `astral.secreto.descubrible` en chunks ya cargados.
- Probar `aguijon_colmena`, `colmillo_eclipse`, `martillo_brasas`, `daga_vacio`,
  `arpon_abisal` y `cana_batalla` con el mismo comando `dar`: modelos en mano,
  daño por tier, activa, cooldown/maná, mascotas/NPC y protecciones. Su obtención
  natural queda para E4/E5; no simular que ya se completaron esas tandas.
- Otra cuenta incluso OP sin acceso. Terminar con ambos interruptores apagados.

Revisión visual con cliente real, subasta real y conjunto remoto pendientes.
Catálogo/balance/API: `docs/ACCESORIOS.md`. Pruebas: `build/accesorios/pruebas.json`.
'''
    report=out/'pruebas.json'
    if report.exists():
        import json
        data=json.loads(report.read_text(encoding='utf8'))
        if data.get('failures')==0 and all(hashlib.sha256((out/name).read_bytes()).hexdigest()==sha for name,sha in data.get('sha256',{}).items()):
            body+=f"\nVerificado localmente con estos JAR: {data['runtime_checks']} controles de runtime, {data['output_checks']} de entrega y {data['skript_checks']} de Skript; sin fallas. Dos clientes, muerte, reconexión y reinicio completos. Economía Vault simulada. Revisión visual, Subasta real y conjunto remoto pendientes.\n"
    (root/'build/deploy/e7-accesorios.md').write_text(body,encoding='utf8')
