import logging
import requests

API = "https://www.gamerpower.com/api/giveaways"


def fetch_gamerpower(params=None):
    """Consulta el endpoint público de giveaways. Si cambia o limita el acceso, falla sin romper el radar."""
    response = requests.get(API, params=params or {}, timeout=20,
                            headers={"User-Agent": "FreeKeyHunter/0.4 (personal giveaway tracker)"})
    if response.status_code == 404:
        return []
    response.raise_for_status()
    data = response.json()
    # Sin resultados, la API devuelve un objeto {"status": 0, "status_message": ...}, no una lista.
    if isinstance(data, dict):
        if "id" not in data:
            return []
        data = [data]
    if not isinstance(data, list):
        logging.warning("Respuesta inesperada de GamerPower")
        return []
    results = []
    for item in data:
        if not isinstance(item, dict) or "id" not in item:
            continue
        if str(item.get("status", "Active")).lower() == "expired":
            continue
        item = dict(item)
        item["source"] = "GamerPower"
        results.append(item)
    return results
