"""
WhatsApp notifications via Twilio's WhatsApp Business API.
Requires a Twilio account with WhatsApp enabled (sandbox for dev, approved
sender for production) and the `twilio` package installed.
"""
import logging

from config import settings

logger = logging.getLogger(__name__)

try:
    from twilio.rest import Client
    from twilio.base.exceptions import TwilioRestException
    _TWILIO_AVAILABLE = True
except ImportError:  # pragma: no cover - optional dependency
    _TWILIO_AVAILABLE = False


class WhatsAppNotifier:
    def __init__(self, account_sid: str = None, auth_token: str = None, from_number: str = None):
        self.account_sid = account_sid or settings.TWILIO_ACCOUNT_SID
        self.auth_token = auth_token or settings.TWILIO_AUTH_TOKEN
        self.from_number = from_number or settings.TWILIO_WHATSAPP_FROM
        self._client = None
        if _TWILIO_AVAILABLE and self.account_sid and self.auth_token:
            self._client = Client(self.account_sid, self.auth_token)

    def is_configured(self) -> bool:
        return bool(self._client)

    def send_message(self, to_phone_number: str, message: str) -> dict:
        if not _TWILIO_AVAILABLE:
            return {"success": False, "error": "twilio package not installed"}
        if not self.is_configured():
            logger.warning("Twilio credentials not configured; skipping send")
            return {"success": False, "error": "Twilio credentials not configured"}
        if not to_phone_number:
            return {"success": False, "error": "No phone_number on file for this parent"}

        to_addr = to_phone_number if to_phone_number.startswith("whatsapp:") else f"whatsapp:{to_phone_number}"
        try:
            msg = self._client.messages.create(
                from_=self.from_number,
                to=to_addr,
                body=message,
            )
            return {"success": True, "sid": msg.sid}
        except TwilioRestException as exc:
            logger.exception("Twilio send failed")
            return {"success": False, "error": str(exc)}
