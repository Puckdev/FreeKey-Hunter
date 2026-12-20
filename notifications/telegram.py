import logging
import os
import requests


def send_telegram(message):
    """Devuelve True solo si Telegram aceptó el mensaje. Nunca lanza excepciones
    ni registra la URL (contiene el token del bot y los logs de Actions pueden ser públicos)."""
    token = os.getenv("TELEGRAM_BOT_TOKEN")
    chat_id = os.getenv("TELEGRAM_CHAT_ID")
    if not token or not chat_id:
        return False
    try:
        response = requests.post(
            f"https://api.telegram.org/bot{token}/sendMessage",
            json={"chat_id": chat_id, "text": message[:4000], "disable_web_page_preview": True},
            timeout=20,
        )
    except requests.RequestException as exc:
        logging.warning("Telegram: error de red (%s)", type(exc).__name__)
        return False
    if not response.ok:
        logging.warning("Telegram: respuesta HTTP %s", response.status_code)
        return False
    return True
