from __future__ import annotations
from datetime import datetime, timezone
import hashlib, re

TRUSTED_SOURCES = ("GamerPower", "Epic Games Store")
STALE_DAYS = 14  # fuentes "por ventana" (RSS): sin verse en 14 días => inactiva

FAMILIES = (("steam", "steam"), ("epic", "epic"), ("gog", "gog"), ("itch", "itch"), ("ubisoft", "ubisoft"),
            ("xbox", "xbox"), ("playstation", "playstation"), ("ps4", "playstation"), ("ps5", "playstation"),
            ("switch", "switch"), ("android", "mobile"), ("ios", "mobile"), ("mobile", "mobile"))

KIND_BONUS = {"free_to_keep": 10, "key": 10, "giveaway_entry": -5, "beta_access": -10,
              "dlc": -10, "free_to_play": -25, "demo": -30}


def today() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d")


def _clean(value):
    return re.sub(r"\s+", " ", str(value or "")).strip()


def platform_family(platforms: str) -> str:
    p = (platforms or "").lower()
    for key, fam in FAMILIES:
        if key in p:
            return fam
    return "pc" if "pc" in p else "unknown"


def title_key(title: str) -> str:
    """Título normalizado para detectar la misma promoción en varias fuentes."""
    t = re.sub(r"\[[^\]]*\]|\([^)]*\)", " ", title.lower())
    t = re.sub(r"100%\s*off|\b(giveaway|free|gratis|steam|epic games store|epic|gog|itch\.io|key|keys)\b", " ", t)
    t = re.sub(r"[^a-z0-9áéíóúñü ]", " ", t)
    return re.sub(r"\s+", " ", t).strip() or title.lower()


def classify(gp_type: str, title: str, text: str) -> str:
    t, ti, s = (gp_type or "").lower(), title.lower(), (title + " " + text).lower()
    if t in ("dlc", "loot") or re.search(r"\b(dlc|loot)\b", ti):
        return "dlc"
    if re.search(r"\bdemo\b", ti):
        return "demo"
    if re.search(r"free[- ]to[- ]play|\bf2p\b|free weekend|play for free", s):
        return "free_to_play"
    if t in ("beta", "early access") or re.search(r"\bbeta\b|early access", ti):
        return "beta_access"
    if re.search(r"sweepstake|raffle|enter to win|sorteo|participa", s):
        return "giveaway_entry"
    if re.search(r"\b(key|keys|clave|claves|code|código)\b", s):
        return "key"
    return "free_to_keep"


def region_hint(text: str) -> str:
    """Pista, NO validación: solo lee lo que dice el texto de la promoción."""
    s = text.lower()
    if re.search(r"\b(global|worldwide)\b|region[- ]free", s):
        return "global_claimed"
    if re.search(r"region|countr(y|ies)|geo-?restrict|(only )?available (only )?in|not available in|\b(us|usa|uk) only\b|excluding", s):
        return "check_restrictions"
    return "unknown"


def _parse_dt(value):
    v = _clean(value)
    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%dT%H:%M:%S.%fZ", "%Y-%m-%dT%H:%M:%SZ", "%Y-%m-%d"):
        try:
            return datetime.strptime(v, fmt).replace(tzinfo=timezone.utc)
        except ValueError:
            continue
    return None


def is_expired(item) -> bool:
    end = _parse_dt(item.get("end_date"))
    return bool(end and end < datetime.now(timezone.utc))


def _age_days(item) -> int:
    seen = _parse_dt(item.get("last_seen"))
    return (datetime.now(timezone.utc) - seen).days if seen else 0


def normalize_giveaway(raw):
    title = _clean(raw.get("title") or raw.get("name") or "Oportunidad sin título")
    url = _clean(raw.get("open_giveaway_url") or raw.get("url") or raw.get("link"))
    source = _clean(raw.get("source") or "unknown")
    platforms = _clean(raw.get("platforms") or raw.get("platform") or "")
    if not platforms:
        m = re.match(r"\[([^\]]{2,30})\]", title)
        if m:
            platforms = m.group(1)
    family = platform_family(platforms)
    # El id depende de la promoción (plataforma + título), no de la fuente: así se fusionan duplicados.
    uid = hashlib.sha256(f"{family}|{title_key(title)}".encode("utf-8")).hexdigest()[:16]
    end_date = raw.get("end_date") or raw.get("ends_at")
    if _clean(end_date).upper() in ("", "N/A"):
        end_date = None
    worth = _clean(raw.get("worth"))
    if worth.upper() == "N/A":
        worth = ""
    description = _clean(raw.get("description") or "")[:1500]
    instructions = _clean(raw.get("instructions") or "")[:600]
    text = f"{description} {instructions}"
    return {
        "id": uid, "title": title, "url": url, "source": source, "sources": [source],
        "platforms": platforms, "platform_family": family,
        "type": _clean(raw.get("type") or "giveaway"),
        "kind": classify(raw.get("type"), title, text),
        "worth": worth, "description": description, "instructions": instructions,
        "end_date": end_date,
        "published_date": raw.get("published_date") or raw.get("published_at"),
        "region_status": raw.get("region_status") or region_hint(text),
        "first_seen": today(), "last_seen": today(),
    }


def score_opportunity(item):
    score = 25
    platforms = item.get("platforms", "").lower()
    text = (item.get("title", "") + " " + item.get("description", "")).lower()
    if "steam" in platforms: score += 35
    elif any(k in platforms for k in ("epic", "gog", "itch", "ubisoft", "ea ", "origin", "battle")): score += 25
    elif any(k in platforms for k in ("android", "ios", "mobile")): score -= 15
    elif not platforms: score += 5
    if any(k in text for k in ["game", "juego", "steam"]): score += 10
    score += KIND_BONUS.get(item.get("kind"), 0)
    if item.get("url", "").startswith("https://"): score += 10
    if any(s in TRUSTED_SOURCES for s in item.get("sources", [item.get("source")])): score += 10
    score += {"likely": 10, "confirmed": 10, "global_claimed": 5, "check_restrictions": -10}.get(item.get("region_status"), 0)
    return max(0, min(score, 100))


def merge_opportunities(existing, incoming, complete_sources=frozenset()):
    """Fusiona resultados. Una oportunidad solo pasa a inactiva si TODAS las fuentes que la listaron
    se consultaron bien en esta ejecución y devuelven listas completas (GamerPower, Epic), o si caducó
    por fecha. Las fuentes parciales (RSS) y las caídas nunca desactivan nada por sí solas."""
    by_id = {x["id"]: x for x in existing if x.get("id")}
    seen_now = set()
    for item in incoming:
        seen_now.add(item["id"])
        old = by_id.get(item["id"])
        if old:
            srcs = set(old.get("sources") or [old.get("source")]) | set(item["sources"])
            old.update({k: v for k, v in item.items()
                        if k not in ("first_seen", "notified", "source", "sources") and v not in (None, "", "unknown")})
            old["sources"] = sorted(s for s in srcs if s)
        else:
            item["notified"] = False
            by_id[item["id"]] = item
    complete_sources = set(complete_sources)
    for uid, x in by_id.items():
        srcs = set(x.get("sources") or [x.get("source")])
        if uid in seen_now:
            x["active"] = True
            x["last_seen"] = today()
        elif srcs and srcs <= complete_sources:
            x["active"] = False
        elif _age_days(x) >= STALE_DAYS:
            x["active"] = False
        else:
            x.setdefault("active", True)
        if is_expired(x):
            x["active"] = False
    return list(by_id.values())
