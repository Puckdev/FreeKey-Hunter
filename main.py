
from __future__ import annotations
import argparse, json, logging, os
from pathlib import Path
from urllib.parse import urlparse
from typing import Any
from sources.gamerpower import fetch_gamerpower
from sources.rss import fetch_rss
from sources.epic import fetch_epic
from hunter import normalize_giveaway, score_opportunity, merge_opportunities, today
from notifications.telegram import send_telegram, get_commands

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
DB = DATA / "opportunities.json"
CONFIG = ROOT / "config" / "settings.json"
CHUNK = 5          # oportunidades por mensaje de Telegram
MAX_MESSAGES = 4   # mensajes máximos por ejecución
ATTRIBUTION = "Datos de giveaways: GamerPower.com (https://www.gamerpower.com)"

def load_json(path: Path, default: Any):
    if not path.exists():
        return default
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return default

def save_json(path: Path, value: Any):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(path)

def main():
    parser = argparse.ArgumentParser(description="FreeKey Hunter - radar de claves y juegos gratuitos")
    parser.add_argument("--once", action="store_true", help="Ejecuta una búsqueda y termina")
    parser.add_argument("--no-notify", action="store_true", help="No enviar notificaciones Telegram")
    args = parser.parse_args()

    logging.basicConfig(level=os.getenv("LOG_LEVEL", "INFO"),
                        format="%(asctime)s %(levelname)s %(message)s")
    settings = load_json(CONFIG, {})
    previous = load_json(DB, {"items": [], "last_run": None})
    old_items = previous.get("items", [])
    old_ids = {x.get("id") for x in old_items}
    state = {"paused": False, "telegram_offset": 0, **(previous.get("state") or {})}
    manual = os.getenv("GITHUB_EVENT_NAME") == "workflow_dispatch"   # "Run workflow" ignora la pausa

    def write_db(items, last_run):
        # Fecha sin hora: la base solo cambia (y hace commit) cuando hay novedades reales.
        save_json(DB, {"last_run": last_run, "attribution": ATTRIBUTION, "state": state, "items": items[:1000]})

    # 1) Comandos de Telegram desde tu chat: /pausa, /reanudar, /estado, /ayuda
    replies = []
    cmds, state["telegram_offset"] = get_commands(int(state.get("telegram_offset", 0)))
    for cmd in cmds:
        if cmd == "/pausa":
            state["paused"] = True
            replies.append("⏸️ Radar en pausa. No buscaré ni avisaré hasta que escribas /reanudar.")
        elif cmd == "/reanudar":
            state["paused"] = False
            replies.append("▶️ Radar reanudado. Busco cada hora.")
        elif cmd == "/estado":
            active = len([x for x in old_items if x.get("active")])
            replies.append(f"Estado: {'⏸️ EN PAUSA' if state['paused'] else '▶️ ACTIVO'}\n"
                           f"Oportunidades activas guardadas: {active}\n"
                           f"Última búsqueda: {previous.get('last_run') or 'ninguna'}")
        elif cmd in ("/ayuda", "/start", "/help"):
            replies.append("Comandos: /pausa, /reanudar, /estado. Los cambios se aplican en la siguiente revisión (máx. 1 hora).")
    for text in replies:
        send_telegram(text)

    # 2) Pausa: no se busca ni se avisa, pero se anota la fecha para que GitHub no desactive el programa
    if state["paused"] and not manual:
        logging.info("Radar en pausa: no se busca. (Usa /reanudar en Telegram o 'Run workflow' para buscar ahora.)")
        state["last_check"] = today()
        write_db(old_items, previous.get("last_run"))
        return
    state.pop("last_check", None) if not state["paused"] else None

    raw = []
    complete = set()   # fuentes que devolvieron su lista completa en esta ejecución
    src = settings.get("sources", {})
    gp_params = settings.get("gamerpower_params") or {}
    collectors = []
    if src.get("gamerpower", True):
        collectors.append(("GamerPower", "GamerPower", not gp_params, lambda: fetch_gamerpower(gp_params)))
    if src.get("epic", True):
        collectors.append(("Epic", "Epic Games Store", True,
                           lambda: fetch_epic(settings.get("epic_country", "ES"), settings.get("epic_locale", "es-ES"))))
    for name, source_name, is_full_list, fn in collectors:
        try:
            got = fn()
            logging.info("%s: %d resultado(s)", name, len(got))
            raw.extend(got)
            if is_full_list:
                complete.add(source_name)
        except Exception as exc:
            logging.warning("%s no disponible: %s", name, type(exc).__name__)

    # RSS: solo dominios aprobados tras revisar sus condiciones (ver COMPLIANCE.md).
    approved = {d.lower() for d in settings.get("approved_rss_domains", [])}
    for feed in settings.get("rss_feeds", []):
        host = (urlparse(feed).hostname or "").lower()
        if host not in approved:
            logging.warning("RSS omitido (dominio no aprobado en COMPLIANCE.md): %s", host or feed)
            continue
        try:
            raw.extend(fetch_rss(feed))
        except Exception as exc:
            logging.warning("RSS %s no disponible: %s", host, type(exc).__name__)

    if not raw:
        logging.warning("Ninguna fuente devolvió datos; no se modifican las oportunidades.")
        write_db(old_items, previous.get("last_run"))
        return

    normalized = []
    for item in raw:
        try:
            normalized.append(normalize_giveaway(item))
        except Exception as exc:
            logging.debug("Elemento omitido: %s", exc)

    merged = merge_opportunities(old_items, normalized, complete)
    region = os.getenv("TARGET_REGION", settings.get("target_region", "EU")).upper()
    min_score = int(settings.get("minimum_score", 55))
    ignore_kinds = set(settings.get("ignore_kinds", ["demo", "free_to_play"]))
    for item in merged:
        item["score"] = score_opportunity(item)
    merged.sort(key=lambda x: (x.get("active", False), x.get("score", 0), x.get("last_seen", "")), reverse=True)

    write_db(merged, today())

    pending = [x for x in merged if x.get("active") and not x.get("notified")
               and x.get("score", 0) >= min_score and x.get("kind") not in ignore_kinds]
    new_count = len([x for x in merged if x["id"] not in old_ids])
    logging.info("Recogidos: %d | nuevos: %d | pendientes de avisar: %d | total guardado: %d",
                 len(raw), new_count, len(pending), len(merged))
    for item in pending:
        logging.info("PENDIENTE [%s/100] %s (%s) — %s", item["score"], item["title"], item.get("kind"), item["url"])

    if args.no_notify or not pending:
        return

    # Un item solo se marca como notificado si Telegram lo aceptó: si falla, se reintenta.
    sent_any = False
    for i in range(0, min(len(pending), CHUNK * MAX_MESSAGES), CHUNK):
        batch = pending[i:i + CHUNK]
        if not send_telegram(format_telegram(batch, region)):
            logging.info("Telegram no configurado o envío fallido; quedan pendientes para la próxima ejecución.")
            break
        for item in batch:
            item["notified"] = True
        sent_any = True
    if sent_any:
        write_db(merged, today())

KIND_LABEL = {"free_to_keep": "Gratis para quedártelo", "key": "Clave gratuita",
              "giveaway_entry": "Sorteo (hay que participar)", "beta_access": "Beta / acceso anticipado",
              "dlc": "DLC / contenido extra", "free_to_play": "Free to play", "demo": "Demo"}
REGION_LABEL = {"likely": "disponible para el país configurado en Epic (según su API)",
                "global_claimed": "dicen que es global (verifícalo)",
                "check_restrictions": "⚠️ menciona restricciones: léelas antes",
                "confirmed": "confirmada", "unknown": "no verificada"}

def format_telegram(items, region):
    lines = [f"🎮 FreeKey Hunter | {len(items)} oportunidad(es)", ""]
    for x in items:
        lines.append(f"⭐ {x['score']}/100 — {x['title']}")
        lines.append(f"{KIND_LABEL.get(x.get('kind'), '?')} | {x.get('platforms') or 'plataforma no indicada'}")
        if x.get("worth"):
            lines.append(f"Valor habitual: {x['worth']}")
        if x.get("end_date"):
            lines.append(f"Caduca: {x['end_date']}")
        lines.append(f"Región: {REGION_LABEL.get(x.get('region_status'), 'no verificada')}")
        if x.get("kind") in ("key", "giveaway_entry") and x.get("instructions"):
            lines.append(f"Pasos: {x['instructions'][:220]}")
        lines += [x.get("url", ""), ""]
    lines.append(f"Tu región configurada: {region}. Reclama siempre tú, a mano, tras leer las condiciones.")
    if any("GamerPower" in (x.get("sources") or []) for x in items):
        lines.append("Datos de GamerPower.com — https://www.gamerpower.com")
    return "\n".join(lines)

if __name__ == "__main__":
    main()
