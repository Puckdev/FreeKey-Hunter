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


def get_commands(offset=0):
    """Lee los comandos (/pausa, /reanudar, /estado, /ayuda) enviados desde TU chat.
    Ignora cualquier mensaje de otro chat. Devuelve (lista_de_comandos, nuevo_offset)."""
    token = os.getenv("TELEGRAM_BOT_TOKEN")
    chat_id = os.getenv("TELEGRAM_CHAT_ID")
    if not token or not chat_id:
        return [], offset
    try:
        response = requests.get(
            f"https://api.telegram.org/bot{token}/getUpdates",
            params={"offset": offset, "timeout": 0, "allowed_updates": '["message"]'},
            timeout=20,
        )
        if not response.ok:
            logging.warning("Telegram getUpdates: HTTP %s", response.status_code)
            return [], offset
        updates = response.json().get("result", [])
    except (requests.RequestException, ValueError) as exc:
        logging.warning("Telegram getUpdates: error (%s)", type(exc).__name__)
        return [], offset
    commands, new_offset = [], offset
    for u in updates:
        new_offset = max(new_offset, int(u.get("update_id", 0)) + 1)
        msg = u.get("message") or {}
        if str((msg.get("chat") or {}).get("id")) != str(chat_id):
            continue
        text = (msg.get("text") or "").strip().lower()
        if text.startswith("/"):
            commands.append(text.split()[0].split("@")[0])
    return commands, new_offset
