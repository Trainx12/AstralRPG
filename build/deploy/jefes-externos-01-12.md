# Jefes de Incendium y Stellarity con tier (01/12/2026)

Hovering Inferno (Incendium), Empress of Light y Shulking (Stellarity) toman el tier del jugador mas cercano:
cartel `[T#] Nombre`, dano de jefe del Survival de ese tier (astral.jmN) y aguantan como un jefe de su tier.
Conservan su vida original (sus fases dependen de ella); cada golpe se achica x vida_original / (25 x VIDA_REF).
Sin armadura propia, sin remate. Si mob/roll los toma como mob comun, se deshace.

SUBIDO (oculto, solo cerca de ByTrainx):
- /world/datapacks/zz-AstralRPG-JefesExternos.zip (sha1 416542e2...) -> entra con el reinicio 05:00 del 01/12.
- /plugins/Skript/scripts/astral_jefes_externos.sk -> CARGADO en vivo (sin errores).

Prueba del dueno: invocar un jefe (Inferno: estrella del Nether en el altar de las Dunas; Empress: Starlight Soot
en el Altar Sagrado; Shulking: Cuerpo de Shulker en el Altar Sagrado) con `/modo admin` y ver el cartel y cuanto aguanta.
Abrir a todos: `function astral:jext/publico` + Discord. Volver atras: `function astral:jext/apagar`.
Prueba local: `python tools/probar_jefes_externos_paper.py --java <java25> --source .local/testsrv --skript .local/balance-mobs-paper/paper/plugins/skript.jar` (9/9 OK).

Texto para Discord al abrir:
"Jefes del Nether y del End con tier" / "El Hovering Inferno, la Empress of Light y el Shulking ahora aparecen con el tier del jugador mas cercano, como los demas jefes." / "Pegan y aguantan como un jefe de tu tier."
