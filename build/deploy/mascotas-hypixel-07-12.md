# Mascotas — Tope de XP urgente (público) + Balance 2b + Rarezas y Fusión 2c (08/12/2026)

> [!CAUTION]
> **AVISO GRANDE — MIGRACIÓN ÚNICA A COMÚN AL ABRIR `balance-nuevo-publico`:**
> Mientras `balance-nuevo-publico: false`, **solo ByTrainx** usa el balance nuevo, las rarezas variables, la fusión y la migración a Común; el resto de los jugadores conserva sus rarezas, niveles y estadísticas actuales (pero **YA recibe el tope de XP por minuto y el peso por skill**, que son públicos y urgentes).
> Cuando el dueño apruebe abrirlo al público con `/mascotasnuevas balance si`:
> 1. **HACER RESPALDO MANUAL PREVIO** de toda la carpeta `plugins/AstralMascotas/jugadores/` antes de ejecutar el comando (el plugin también crea un respaldo automático en `plugins/AstralMascotas/respaldo-pre-rarezas-<fecha>/`).
> 2. Todas las mascotas existentes de los jugadores pasan UNA sola vez a **Común**, convirtiendo su XP total a la curva Común sin bajar jamás de su nivel actual (los niveles ya ganados por Matute u otros jugadores NO se bajan ni se borran).

## Despliegue urgente (Punto 2 — Público)
- **Requiere reinicio** para cargar el nuevo `AstralMascotas.jar` (SHA-256: `7594a0eb86a1a61d319cd996ffb1ce7da5e5a28ad6e96a15d50f442ee9fee04f`). Para retoques posteriores de `config.yml` existe `/mascotasnuevas recargar`.
- **IMPORTANTE en vivo:** en el servidor vivo `publico: true` ya está activo; conservar `publico: true` al actualizar `config.yml`, y dejar `ui_nueva_publica: false` y `balance-nuevo-publico: false`.
- No subir mundos ni usar Worlds > Upload en `world`. No tocar `plugins/AstralMascotas/jugadores/`.

## Archivos exactos

| Local | Destino | SHA-256 |
|---|---|---|
| `build/mascotas-hypixel/AstralMascotas.jar` | `plugins/AstralMascotas.jar` | `7594a0eb86a1a61d319cd996ffb1ce7da5e5a28ad6e96a15d50f442ee9fee04f` |
| `build/mascotas-hypixel/config.yml` | `plugins/AstralMascotas/config.yml` | `af7ba98f4094dd12bdb47966651f2559b3f790e54acb69daaf84a74924cc9404` |
| `build/mascotas-hypixel/zzzz-AstralRPG-Mascotas.zip` | `world/datapacks/zzzz-AstralRPG-Mascotas.zip` | `64691dad9cf97f45f79093e7ce996aefe01ffd38165d173c112afd4eb78af2c5` |
| `build/mascotas-hypixel/astral_economia.sk` | `plugins/Skript/scripts/astral_economia.sk` | `79c1d15626c8ff4aab1422a53fd738550720095cda70f79370e23fd5130318b3` |
| `build/minas/Skript/scripts/astral_minas.sk` | `plugins/Skript/scripts/astral_minas.sk` | `ba49632f51dd3814fdea8a00f685cce02eb7bc59549c0a8c8c77886057aea201` |
| `build/mythicmobs/mobs/astral.yml` | `plugins/MythicMobs/mobs/astral.yml` | `d003da4df0fac56e8d4dfd09ab5d2dfeec4dc93e639e06518204f4b1cb57623e` |
| `build/mythicmobs/mobs/mascotas.yml` | `plugins/MythicMobs/mobs/mascotas.yml` | `4aee75cb9590e87323dc4f9f6755fa3ea86c97efe7fea5e17b1ece49c197209f` |
| `build/mythicmobs/skills/mascotas.yml` | `plugins/MythicMobs/skills/mascotas.yml` | `ac3b91f52429981d972b6808efa18780c0366ae822bee172950a5d37c29aa3d3` |
| `build/lobby/CrazyCrates/crates/gacha_monturas.yml` | `plugins/CrazyCrates/crates/gacha_monturas.yml` | `779d3b9f8e50f1179243e7da086b1be415763a4b641b29be5217a103a8efacfd` |
| `build/lobby/CrazyCrates/crates/gacha_monturas_suerte.yml` | `plugins/CrazyCrates/crates/gacha_monturas_suerte.yml` | `ee697d2a30a6a950dd417eaa7cad63d540376f6b2f6d94416d69d5db313cba0b` |
| `build/lobby/CrazyCrates/crates/gacha_monturas_garantia.yml` | `plugins/CrazyCrates/crates/gacha_monturas_garantia.yml` | `903546478b04e7f4a95ab64110e3a6d901e2451a996a78bee2f3984cd8dbdf06` |
| `build/lobby/CrazyCrates/crates/gacha_monturas_garantia_suerte.yml` | `plugins/CrazyCrates/crates/gacha_monturas_garantia_suerte.yml` | `903546478b04e7f4a95ab64110e3a6d901e2451a996a78bee2f3984cd8dbdf06` |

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
| `llamita` | **Caravana Astral** (`caravana`) | 20 % escudo (45 s) y +15% vel. en movimiento |
| `hondero` | **Rafaga de Guijarros** (`rafaga`) | 60 % golpe extra cada 4o proyectil + vel. |
| `desierto` | **Tormenta de Arena** (`tormenta_arena`) | 25 % reflejo y ceguera en area al recibir golpe (12 s) |
| `pradera` | **Bendicion de la Pradera** (`abundancia`) | 8 % triple cosecha/tala + saciedad y +5% vida |
| `sabana` | **Cenit Eterno** (`zenit`) | 20 % vel. 3 s al matar + bonus solares siempre activos |
| `ghastito` | **Flotacion Celestial** (`aura_nube`) | 40 % onda arcana y hechizo gratis cada 25 s |
| `canonero` | **Salva de Canon** (`salva`) | 50 % bala explosiva segura cada 5o golpe (6 s) |
| `saqueador` | **Boveda del Saqueador** (`tesoro_saqueo`) | 6 % doble oro en mobs (+25% oro garantizado en jefes) |
| `jungla` | **Frenesi de la Selva** (`frenesi_jungla`) | 20 % dano y +15% vel. en racha (hasta 5 cargas) |
| `frondoso` | **Corazon del Bosque** (`brote_eterno`) | 10 % menos dano y +3% vida/2 s bajo 50% vida |
| `nieve` | **Ventisca Cristalina** (`ventisca`) | 35 % explosion helada a ralentizados/jefes (8 s) |
| `pantano` | **Senor del Pantano** (`marea_oscura`) | 20 % pesca doble y +15% reduccion en agua |
| `bombardero` | **Detonacion en Cadena** (`cadena_explosiva`) | 15 % curacion y explosion protectora bajo 25% vida (60 s) |
| `encapuchado` | **Ejecucion Fantasma** (`ejecucion`) | 30 % dano bajo 35% vida (+15% jefes) y sigilo al matar |
| `micelio` | **Nube de Micelio** (`plaga_arcana`) | 30 % esporas arcanas en area + 15% mana (6 s) |
| `honguito` | **Fortuna del Honguito** (`fortuna_total`) | 10 % de TODA la plata ganada (sin /pay ni /ah) |
| `brujita` | **Grimorio Estelar** (`eclipse_arcano`) | 35 % estrella arcana cada 3er hechizo (-5 s Pocion) |
| `fenix` | **Renacer** (`renacer`) | 4 min recarga al 100 (10 min al 50): salva bajo 30% vida |
