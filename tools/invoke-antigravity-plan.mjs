import { spawnSync } from 'node:child_process';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

// Antigravity CLI (agy): AGY_BIN, el del PATH, o el que deja el instalador en %LOCALAPPDATA%\agy\bin.
function findAgy() {
  if (process.env.AGY_BIN) return process.env.AGY_BIN;
  if (spawnSync('agy', ['--version'], { windowsHide: true }).status === 0) return 'agy';
  const local = path.join(process.env.LOCALAPPDATA || path.join(os.homedir(), 'AppData', 'Local'), 'agy', 'bin', 'agy.exe');
  if (fs.existsSync(local)) return local;
  throw new Error('No se encontro agy. Instala Antigravity CLI o define AGY_BIN con la ruta a agy.exe.');
}

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const args = process.argv.slice(2);
const planIndex = args.indexOf('--plan');
if (planIndex < 0 || !args[planIndex + 1]) throw new Error('Uso: node tools/invoke-antigravity-plan.mjs --plan archivo.md [--publish] [--dry-run] [--model nombre]');
const modelIndex = args.indexOf('--model');
const model = modelIndex >= 0 ? args[modelIndex + 1] : '';
const plan = fs.readFileSync(path.resolve(args[planIndex + 1]), 'utf8');
if (!plan.trim()) throw new Error('El plan esta vacio.');
const initial = spawnSync('git', ['-C', root, 'status', '--short'], { encoding: 'utf8', windowsHide: true });
if (initial.error || initial.status !== 0) throw new Error('No se pudo leer el estado de Git.');
const publish = args.includes('--publish')
  ? 'El dueno autoriza commit y push de ESTA tarea tras pasar las verificaciones. Agrega rutas explicitas. No publiques trabajo previo ajeno. Si no podes separar cambios previos, informa el bloqueo. No fuerces push ni cambies credenciales.'
  : 'Implementa y verifica localmente. No hagas commit ni push.';
const prompt = `Trabajas en AstralRPG como implementador. Claude Code es el arquitecto. Responde en espanol.
Lee CLAUDE.md, docs/GUIA.md y docs/SERVIDOR.md. Edita generadores y regenera salidas cuando corresponda.
Estas siendo invocado POR el puente: no vuelvas a invocar ningun puente (Codex ni Antigravity) ni delegues en Claude. Completa la implementacion aqui.
Conserva todo trabajo previo del usuario. No uses reset, clean, stash ni descartes cambios. El estado inicial esta abajo.
${publish}
No publiques credenciales, archivos privados, .local, logs ni mapas de terceros.
No subas nada al servidor ni al panel de Empower, no uses tools/empower_api.py ni SFTP, no publiques en Discord y no subas a R2. Prepara la lista exacta de archivos locales, destinos y comandos de recarga, y si requiere apagar o reiniciar. Claude continuara esa parte.
Nunca sustituyas mundos ni uses Worlds > Upload en la fila world.
Informa resultado, archivos, verificaciones, commit/push con hash, despliegue pendiente y bloqueos. No afirmes despliegues sin verificar.

ESTADO GIT INICIAL:
${initial.stdout}
PLAN DE CLAUDE:
${plan}`;
if (args.includes('--dry-run')) {
  process.stdout.write(prompt);
} else {
  const runRoot = path.join(root, '.local', 'coordination');
  fs.mkdirSync(runRoot, { recursive: true });
  // Codex y Antigravity no trabajan a la vez: cada uno respeta el bloqueo del otro.
  if (fs.existsSync(path.join(runRoot, 'codex.lock'))) throw new Error('Existe codex.lock: Codex esta trabajando. Espera a que termine.');
  const lock = path.join(runRoot, 'antigravity.lock');
  // No borra bloqueos automaticamente: una interrupcion requiere verificar el proceso anterior.
  let lockHandle;
  try { lockHandle = fs.openSync(lock, 'wx'); }
  catch { throw new Error('Existe antigravity.lock. Espera la otra ejecucion; si hubo una interrupcion, verifica que termino antes de retirar el bloqueo.'); }
  try {
    fs.writeFileSync(lockHandle, String(process.pid));
    const runId = new Date().toISOString().replace(/[:.]/g, '-');
    const promptPath = path.join(runRoot, `${runId}-antigravity-prompt.md`);
    const resultPath = path.join(runRoot, `${runId}-antigravity-result.md`);
    fs.writeFileSync(promptPath, prompt);
    // El pedido completo va en un archivo: la linea de comandos de Windows tiene tope de largo.
    const rel = path.relative(root, promptPath).split(path.sep).join('/');
    const short = `Lee el archivo ${rel} (instrucciones y plan de Claude) y cumplilo completo. Tu respuesta final es el informe que pide.`;
    const agyArgs = ['-p', short, '--output-format', 'json', '--add-dir', root, '--dangerously-skip-permissions', '--print-timeout', '0s'];
    if (model) agyArgs.push('--model', model);
    const run = spawnSync(findAgy(), agyArgs, {
      cwd: root, encoding: 'utf8', stdio: ['ignore', 'pipe', 'inherit'], windowsHide: true, maxBuffer: 64 * 1024 * 1024,
    });
    let out = (run.stdout || '').trim();
    let data = null;
    try { data = JSON.parse(out.slice(out.indexOf('{'))); } catch { /* salida no JSON: se guarda tal cual */ }
    const body = data
      ? `${data.response || ''}\n\n---\nestado: ${data.status} | conversacion: ${data.conversation_id} | ${Math.round(data.duration_seconds || 0)} s | turnos: ${data.num_turns}\n`
      : out;
    fs.writeFileSync(resultPath, body);
    fs.copyFileSync(resultPath, path.join(runRoot, 'latest-result.md'));
    console.log(`\nRESULTADO: ${resultPath}\n${body}`);
    if (run.error) throw run.error;
    if (run.status !== 0) throw new Error(`agy termino con codigo ${run.status}; no se reintento automaticamente.`);
    if (data && data.status !== 'SUCCESS') throw new Error(`agy termino con estado ${data.status}.`);
  } finally {
    fs.closeSync(lockHandle);
    fs.unlinkSync(lock);
  }
}
