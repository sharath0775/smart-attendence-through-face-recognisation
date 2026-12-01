"""
Telegram notifications via the plain Bot HTTP API (no extra SDK dependency
beyond `requests`). Parents link their Telegram account by messaging the
bot once and their chat_id is captured (see /api/parents.py for the webhook
or manual-entry flow).
"""
import logging

import requests

from config import settings

logger = logging.getLogger(__name__)


class TelegramNotifier:
    def __init__(self, bot_token: str = None):
        raw_token = settings.TELEGRAM_BOT_TOKEN if bot_token is None else bot_token
        self.bot_token = raw_token.strip()

    @property
    def _base_url(self) -> str:
        return f"{settings.TELEGRAM_API_BASE}{self.bot_token}"

    def _redact(self, text: str) -> str:
        if self.bot_token and self.bot_token in text:
            return text.replace(self.bot_token, "[REDACTED]")
        return text

    def is_configured(self) -> bool:
        return bool(self.bot_token)

    def send_message(self, chat_id: str, message: str) -> dict:
        if not self.is_configured():
            logger.warning("Telegram bot token not configured; skipping send")
            return {"success": False, "error": "Telegram bot token not configured"}
        chat_id = str(chat_id).strip() if chat_id is not None else ""
        if not chat_id:
            return {"success": False, "error": "No telegram_chat_id on file for this parent"}

        try:
            payload = {"chat_id": chat_id, "text": message, "parse_mode": "Markdown"}
            resp = requests.post(f"{self._base_url}/sendMessage", json=payload, timeout=10)
            data = resp.json()
            # Legacy Markdown fails if student name/code contains unescaped '_', '*', or '['.
            if not data.get("ok") and data.get("error_code") == 400 and "parse entities" in data.get("description", "").lower():
                resp = requests.post(
                    f"{self._base_url}/sendMessage",
                    json={"chat_id": chat_id, "text": message},
                    timeout=10,
                )
                data = resp.json()
            if not data.get("ok"):
                logger.error("Telegram send failed: %s", data)
                return {"success": False, "error": data.get("description", "Unknown Telegram error")}
            return {"success": True}
        except (requests.RequestException, ValueError) as exc:
            safe_err = self._redact(str(exc))
            logger.error("Telegram request error: %s", safe_err)
            return {"success": False, "error": safe_err}

    def get_updates(self) -> dict:
        """
        Helper for the onboarding flow: parents send /start to the bot,
        and admins can poll this to discover their chat_id to link to a Parent record.
        """
        if not self.is_configured():
            return {"success": False, "error": "Telegram bot token not configured"}
        try:
            resp = requests.get(f"{self._base_url}/getUpdates", timeout=10)
            return resp.json()
        except (requests.RequestException, ValueError) as exc:
            return {"success": False, "error": self._redact(str(exc))}
