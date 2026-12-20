
# FreeKey Hunter

Radar personal para encontrar giveaways, promociones y oportunidades legítimas de juegos gratuitos, con prioridad en Steam. Está diseñado para ejecutarse en GitHub Actions: tu PC y tu conexión doméstica no necesitan estar encendidos.

## Qué incluye esta primera versión
- Consulta de giveaways de varias tiendas (GamerPower y Epic).
- Recolector RSS configurable.
- Deduplicación y base de datos JSON persistida en el repositorio.
- Puntuación inicial de oportunidades.
- Notificaciones opcionales por Telegram.
- Ejecución programada y manual mediante GitHub Actions.

> Esta es una primera versión funcional del radar, no un sistema que garantice keys. Las fuentes externas pueden cambiar y la disponibilidad regional debe verificarse en cada promoción.

## Instalación en GitHub
1. Descarga y descomprime el ZIP.
2. Copia **todo el contenido** de esta carpeta a la raíz de tu repositorio `Freekey-Hunter`.
3. Haz commit y push.
4. En GitHub abre **Actions** y habilita los workflows si GitHub lo solicita.
5. Entra en **FreeKey Hunter Radar** y pulsa **Run workflow** para la primera ejecución.
6. Abre `data/opportunities.json` para ver lo encontrado.

El workflow también se ejecuta automáticamente una vez por hora (minuto 17). GitHub Actions puede retrasar ejecuciones programadas, por lo que no es una garantía de tiempo real.

## Panel web (recomendado)
Carpeta `docs/`: un panel que se abre en el móvil o el PC, con cuenta atrás de cada oferta, filtros, seguimiento de lo que reclamas, modo oscuro y funcionamiento sin conexión (guarda una copia de los últimos datos).
1. En GitHub: **Settings → Pages → Build and deployment → Deploy from a branch → `main` y carpeta `/docs` → Save**.
2. Tu panel quedará en `https://TU-USUARIO.github.io/FreeKey-Hunter/`.
3. Requiere repositorio público (GitHub Pages gratuito no sirve repos privados).
El panel solo lee `data/opportunities.json`; no pide ninguna clave ni inicia sesión en nada.

## Pausar y reanudar
- **Telegram:** `/pausa`, `/reanudar`, `/estado`. Solo obedece a tu chat. Se aplica en la siguiente revisión (máx. 1 hora).
- **GitHub, al momento:** Actions → FreeKey Hunter Radar → `⋯` → *Disable workflow* / *Enable workflow*.
- **Buscar ahora:** *Run workflow*. Funciona aunque esté en pausa.
- En pausa por Telegram, el radar anota la fecha cada día para que GitHub no desactive las tareas por inactividad.

## Notificaciones Telegram (opcional)
1. Crea un bot con `@BotFather` en Telegram y copia el token.
2. Envía un mensaje al bot y obtén tu `chat_id` mediante el método oficial `getUpdates` de Telegram.
3. En el repositorio: **Settings → Secrets and variables → Actions → New repository secret**.
4. Crea `TELEGRAM_BOT_TOKEN` y `TELEGRAM_CHAT_ID`.
5. Ejecuta de nuevo el workflow.

No pongas esos valores en `settings.json`, código, commits ni capturas públicas.

## Ejecutar localmente en Windows
Requiere Python 3.10 o superior:
```powershell
py -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
py main.py --once
```
Los resultados quedan en `data/opportunities.json`.

## Configuración
Edita `config/settings.json`:
- `target_region`: región que se usará como referencia; por defecto `EU`.
- `minimum_score`: umbral de notificación.
- `ignore_kinds`: tipos que se guardan pero no se avisan (por defecto demos y free to play).
- `rss_feeds` + `approved_rss_domains`: un feed solo se usa si su dominio está aprobado (ver `COMPLIANCE.md`).

El radar **no asume** que una key sea global ni que una promoción admita Cuba. Verifica siempre las condiciones de región, plataforma, fecha límite y requisitos en la página oficial antes de reclamar.

## Estructura
```text
.
├── .github/workflows/radar.yml
├── config/settings.json
├── data/opportunities.json
├── notifications/telegram.py
├── sources/gamerpower.py
├── sources/epic.py
├── sources/rss.py
├── hunter.py
├── main.py
├── requirements.txt
├── docs/index.html
├── docs/sw.js
├── COMPLIANCE.md
├── SOURCES.md
└── README.md
```

## Próximas fases
1. Más fuentes oficiales y validación de feeds.
2. Mejor detección de Free to Keep y restricciones regionales.
3. Registro de solicitudes a desarrolladores y seguimiento de respuestas.
4. Panel web y flujo asistido de solicitudes de prensa/creador.

## Licencia
Uso personal. Respeta los términos de cada plataforma y las condiciones de cada promoción.

## Cambios en v0.5
- Panel web en `docs/` (móvil y PC, claro/oscuro, sin conexión, seguimiento de reclamaciones en el navegador).
- Pausa/reanudación por Telegram (`/pausa`, `/reanudar`, `/estado`) y búsqueda manual que ignora la pausa.
- El estado (pausa, offset de Telegram) se guarda en `data/opportunities.json`.

## Cambios en v0.4
- Estado de las oportunidades: solo pasan a inactivas si todas sus fuentes se consultaron bien y ya no las listan, o si caducan por fecha. Una fuente caída o una ventana RSS ya no las desactiva.
- Duplicados entre fuentes fusionados (misma plataforma + mismo título normalizado).
- Clasificación: gratis para quedártelo, clave, sorteo, beta, DLC, free to play, demo. Demos y free to play no se avisan.
- Pistas de región (no es validación) y avisos más claros.
- Atribución a GamerPower.com en avisos, datos y documentación.
- Reddit RSS eliminado (cerrado por Reddit el 13/11/2026). Nuevos feeds RSS solo con dominio aprobado.
- Nuevo `COMPLIANCE.md` con reglas, niveles de actuación y registro de fuentes.

## Cambios en v0.3
- Fuentes generales: GamerPower en todas las plataformas, Epic Games Store y Reddit r/FreeGameFindings. Cada fuente se puede activar/desactivar en `config/settings.json`.
- Steam sigue teniendo prioridad en la puntuación; GOG, Epic, itch.io y Ubisoft puntúan alto; móvil puntúa bajo.

## Cambios en v0.2
- Corregido: GamerPower devuelve un objeto (no una lista) cuando no hay resultados; antes generaba un item falso.
- Corregido: `first_seen` ya no se reinicia en cada ejecución.
- Las notificaciones solo se marcan como enviadas si Telegram las aceptó; si fallan, se reintentan en la siguiente ejecución.
- El token de Telegram ya no puede aparecer en los logs de Actions.
- La base solo cambia (y hace commit) cuando hay novedades reales; las promociones caducadas se marcan `active: false`.
- Avisos con valor habitual y fecha de caducidad. Workflow cada hora en lugar de cada 30 minutos.
