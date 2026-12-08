"""Entrega aislada de mascotas; no incluye packs privados ni mundos. Ejecutar despues de build.py."""
import hashlib
import json
import zipfile
from pathlib import Path
import yaml
from economia import skript
from mascotas_hypixel import CURVA, ESPECIALES_LEGENDARIAS, GACHA_RAREZAS, RAREZA_XP_NUEVO, XP_PESO_SKILL
from lobby import GACHAS, mount_rewards

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'build/mascotas-hypixel'
STAMP=(2026,12,8,0,0,0)

def main():
    OUT.mkdir(parents=True,exist_ok=True)
    (OUT/'astral_economia.sk').write_text(skript().rstrip()+'\n',encoding='utf8')
    addon=OUT/'zzzz-AstralRPG-Mascotas.zip'
    entries=['data/astral/function/player/def.mcfunction','data/astral/function/gemas/suerte.mcfunction']
    with zipfile.ZipFile(ROOT/'build/AstralRPG-Items.zip') as base,zipfile.ZipFile(addon,'w',zipfile.ZIP_DEFLATED) as z:
        z.writestr(zipfile.ZipInfo('pack.mcmeta',STAMP),json.dumps({'pack':{'min_format':[101,1],
            'max_format':[101,1],'description':'Mascotas: Defensa % y suerte; cargar ultimo, despues de DefensaNivel'}}))
        for n in entries:
            body=base.read(n)
            if '/player/' in n:
                assert b'pet.def' in body and b'pet.defpct' in body,'Regenerar build.py primero'
            else:
                assert b'pet.luck' in body,'Regenerar build.py primero'
            z.writestr(zipfile.ZipInfo(n,STAMP),body)
    rows=[
        (OUT/'AstralMascotas.jar','plugins/AstralMascotas.jar'),
        (OUT/'config.yml','plugins/AstralMascotas/config.yml'),
        (addon,'world/datapacks/'+addon.name),
        (OUT/'astral_economia.sk','plugins/Skript/scripts/astral_economia.sk'),
        (ROOT/'build/minas/Skript/scripts/astral_minas.sk','plugins/Skript/scripts/astral_minas.sk'),
        (ROOT/'build/mythicmobs/mobs/astral.yml','plugins/MythicMobs/mobs/astral.yml'),
    ]
    rows += [(ROOT/f'build/mythicmobs/{sub}/mascotas.yml',f'plugins/MythicMobs/{sub}/mascotas.yml') for sub in ('mobs','skills')]
    rows += [(ROOT/f'build/lobby/CrazyCrates/crates/gacha_monturas{suffix}.yml',f'plugins/CrazyCrates/crates/gacha_monturas{suffix}.yml') for suffix in ('','_suerte','_garantia','_garantia_suerte')]
    manifest=[{'local':p.relative_to(ROOT).as_posix(),'destino':dest,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()} for p,dest in rows]
    (OUT/'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    jar_sha=manifest[0]['sha256']
    text=f'''# Mascotas — Tope de XP urgente (público) + Balance 2b + Rarezas y Fusión 2c (08/12/2026)

> [!CAUTION]
> **AVISO GRANDE — MIGRACIÓN ÚNICA A COMÚN AL ABRIR `balance-nuevo-publico`:**
> Mientras `balance-nuevo-publico: false`, **solo ByTrainx** usa el balance nuevo, las rarezas variables, la fusión y la migración a Común; el resto de los jugadores conserva sus rarezas, niveles y estadísticas actuales (pero **YA recibe el tope de XP por minuto y el peso por skill**, que son públicos y urgentes).
> Cuando el dueño apruebe abrirlo al público con `/mascotasnuevas balance si`:
> 1. **HACER RESPALDO MANUAL PREVIO** de toda la carpeta `plugins/AstralMascotas/jugadores/` antes de ejecutar el comando (el plugin también crea un respaldo automático en `plugins/AstralMascotas/respaldo-pre-rarezas-<fecha>/`).
> 2. Todas las mascotas existentes de los jugadores pasan UNA sola vez a **Común**, convirtiendo su XP total a la curva Común sin bajar jamás de su nivel actual (los niveles ya ganados por Matute u otros jugadores NO se bajan ni se borran).

## Despliegue urgente (Punto 2 — Público)
- **Requiere reinicio** para cargar el nuevo `AstralMascotas.jar` (SHA-256: `{jar_sha}`). Para retoques posteriores de `config.yml` existe `/mascotasnuevas recargar`.
- **IMPORTANTE en vivo:** en el servidor vivo `publico: true` ya está activo; conservar `publico: true` al actualizar `config.yml`, y dejar `ui_nueva_publica: false` y `balance-nuevo-publico: false`.
- No subir mundos ni usar Worlds > Upload en `world`. No tocar `plugins/AstralMascotas/jugadores/`.

## Archivos exactos

| Local | Destino | SHA-256 |
|---|---|---|
'''
    for r in manifest:text+=f'| `{r["local"]}` | `{r["destino"]}` | `{r["sha256"]}` |\n'
    text+='''
## Comandos de recarga y activación
- **Reinicio requerido** por `AstralMascotas.jar` y `zzzz-AstralRPG-Mascotas.zip` (verificar `datapack list enabled` para que quede último después de `AstralStellarity-Compat.zip` y `zzz-AstralRPG-DefensaNivel.zip`).
- Si solo se actualizan YAML/Skript después: `mm reload`, `crates reload`, `skript:skript reload astral_minas`, `skript:skript reload astral_economia`.
- NPC Criadora en el lobby (opcional hasta abrir 2c, si un jugador común la toca dice que está preparando su taller):
  `rg flag -w lobby __global__ mob-spawning allow` → `mm mobs spawn astral_npc_criadora 1 lobby,205.5,100,185.5,90,0` → `rg flag -w lobby __global__ mob-spawning deny`.
- Interruptores admin (solo ByTrainx / OP):
  - `/mascotasnuevas balance si|no` (abre/cierra balance 2b + rarezas/fusión 2c; hace respaldo automático de `jugadores/` al abrir).
  - `/mascotasnuevas ui publico|privado` (abre/cierra la ventana rediseñada de `/mascotas`).
  - `/mascotasnuevas recargar` (recarga `config.yml` sin reiniciar).

## Punto 2 (PÚBLICO y URGENTE): Tope de ritmo de XP por minuto y pesos por skill
- **Aplica a TODOS los jugadores** (esté `balance-nuevo-publico` en `false` o `true`).
- Peso por fuente (`xp-peso-skill`): combate/arquería/defensa/hechicería/alquimia/encantamiento **1.0**, minería/excavación (Minas Astrales y bloques compactos) **0.4**, tala/agricultura/pesca/otras **0.6**.
- Tope por minuto por jugador (ventana de 60 s con presupuesto fraccional compartido entre todas las skills y fuentes):
  - Modo clásico (`balance-nuevo-publico: false`): `xp-tope-por-minuto-viejo: 3749.86` (25 h Común) × peso de skill (minería estrictamente ×0.4 sin margen extra).
  - Modo nuevo (`balance-nuevo-publico: true` / ByTrainx): `xp-tope-por-minuto: 9374.64` (10 h Común, 22 h Rara, 50 h Épica, 110 h Legendaria; `rareza-xp` 1 / 2.2 / 5 / 11) × peso de skill (minería ×0.4 -> mínimo 25 h Común / 55 h Rara / 125 h Épica / 275 h Legendaria).
- Aviso sutil por barra de acción (una vez por minuto, sin spam) y línea en el lore dentro de `/mascotas` cuando se alcanzó el tope del minuto.

## Punto 2b (OCULTO tras `balance-nuevo-publico: false`): Balance de mascotas
1. **Defensa en PORCENTAJE** (`pet.defpct` sobre la Defensa total en `player/def`): Desierto +3%, Cañonero +4%, Nieve +5%, Bombardero +6%, Fénix +8% al Nv 100 en rareza nativa. Lore `+X% Defensa`.
2. **Escala temprana:** atributos y habilidades arrancan en **20%** de su valor final al nivel de desbloqueo y suben linealmente hasta **100%** al Nv 100. Tope de 15% mantenido en daño/vida/magia/flechas (y 25% en velocidad).
3. **Mejoras pedidas y habilidades débiles subidas (al Nv 100 en rareza nativa):**
   - Plata: Sabana 3→8%, Saqueador 5→10%, Botín (Saqueador) 8→15%.
   - Frío (Nieve): 1 s Lentitud I → 2 s Lentitud II con 25% de chance por golpe (sin jefes).
   - Escarcha (Nieve): 5→10% mineral doble en minas.
   - Esporas curativas (Honguito) → **Esporas de oro**: +10% plata al vender minerales de minas (venta manual, tienda `/shop`/`/sellgui` y Núcleo de Venta Automática).
   - Llama (Fénix): 2→4 s fuego (sin jefes). Cosecha (Pradera): 10→25%. Paso firme (Llamita): 30→50%. Esporas (Micelio): 3→5 s veneno mágico (sin jefes).
   - Otras habilidades casi imperceptibles subidas con el mismo criterio: Sol de la sabana (Sabana) 5→12% XP de día; Fotosíntesis (Frondoso) 1→2.5% vida/5 s; Raíces (Frondoso) 10→25% empuje; Munición (Cañonero) 5→10% daño a jefes; Ojo de saqueador (Saqueador) 5→10% duplicar drop Astral; Tiro certero (Hondero) 10→15%; Pantano (Pantano) 10→15% daño en agua/océano; Hongo minero (Honguito) 8→12%; Lágrima (Ghastito) 10→15% y recarga 120→90 s.
4. **Lore con proyección:** muestra valores actuales y proyección a Nv 25 / 50 / 100, más rareza y habilidades bloqueadas/desbloqueadas.

## Punto 2c (OCULTO tras `balance-nuevo-publico: false`): Rarezas, Fusión y 18 Habilidades Legendarias
- **Gacha de Monturas (`lobby.py`):** quitado el `eco give` fijo y texto antiguo; `mascotaadmin premio` sortea rareza (`Común 80% / Rara 17% / Épica 2.9% / Legendaria 0.1%`) y entrega SIEMPRE la mascota para fusionar, salvo si ya tenés esa especie en Legendaria (compensa `$100.000`).
- **Criadora de Mascotas (fusión sin comandos ni plata):** botón en `/mascotas` y NPC `astral_npc_criadora`. Fusiona **4 mascotas iguales** (especie y rareza), toma la de mayor nivel y convierte su XP total a la curva de la rareza siguiente con ventana de confirmación previa.
- **Habilidades por rareza:** Común 1 (Nv 1), Rara 2 (Nv 1/25), Épica 3 (Nv 1/25/50), Legendaria 3 + **1 habilidad especial única** (Nv 50):

| Especie | Habilidad Especial Legendaria | Efecto (al Nv 100) |
|---|---|---|
'''
    for pid,(clave,nombre,val,unidad) in ESPECIALES_LEGENDARIAS.items():
        text+=f'| `{pid}` | **{nombre}** (`{clave}`) | {val} {unidad} |\n'
    path=ROOT/'build/deploy/mascotas-hypixel-07-12.md';path.parent.mkdir(parents=True,exist_ok=True);path.write_text(text,encoding='utf8')
    print(path)

if __name__=='__main__':main()
