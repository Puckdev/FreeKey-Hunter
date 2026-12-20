import logging
import requests

API = "https://store-site-backend-static.ak.epicgames.com/freeGamesPromotions"


def fetch_epic(country="ES", locale="es-ES"):
    """Juegos que Epic regala ahora mismo (se quedan en tu biblioteca para siempre)."""
    response = requests.get(API, params={"locale": locale, "country": country, "allowCountries": country},
                            timeout=20, headers={"User-Agent": "FreeKeyHunter/0.4"})
    response.raise_for_status()
    elements = (((response.json().get("data") or {}).get("Catalog") or {}).get("searchStore") or {}).get("elements") or []
    out = []
    with_offers = sum(1 for e in elements if ((e.get('promotions') or {}).get('promotionalOffers')))
    logging.info('Epic diagnóstico: %d elementos, %d con oferta activa (país %s)', len(elements), with_offers, country)
    for e in elements:
        offers = ((e.get("promotions") or {}).get("promotionalOffers")) or []
        price = (e.get("price") or {}).get("totalPrice") or {}
        if not offers or price.get("discountPrice") != 0 or price.get("originalPrice") == 0:
            continue  # solo promociones activas con precio original > 0
        slug = e.get("productSlug") or e.get("urlSlug")
        if not slug:
            slug = next((m.get("pageSlug") for m in (e.get("offerMappings") or []) if m.get("pageSlug")), None)
        slug = (slug or "").replace("/home", "")
        try:
            end = offers[0]["promotionalOffers"][0].get("endDate")
        except (KeyError, IndexError, TypeError):
            end = None
        out.append({
            "id": e.get("id") or slug or e.get("title"),
            "title": e.get("title"),
            "url": f"https://store.epicgames.com/{locale}/p/{slug}" if slug else f"https://store.epicgames.com/{locale}/free-games",
            "platforms": "Epic Games Store", "type": "Game",
            "worth": (price.get("fmtPrice") or {}).get("originalPrice", ""),
            "end_date": end, "description": e.get("description", ""),
            "source": "Epic Games Store",
            "region_status": "likely",  # la API la sirvió para el país configurado; no es una garantía
        })
    return out
