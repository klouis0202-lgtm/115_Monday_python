import logging
from base64 import b64encode
from email.message import Message

import requests
from django.conf import settings
from django.core.mail.backends.base import BaseEmailBackend

logger = logging.getLogger(__name__)


class ResendDeliveryError(RuntimeError):
    """Resend did not accept the message for delivery."""


class ResendEmailBackend(BaseEmailBackend):
    endpoint = "https://api.resend.com/emails"

    def send_messages(self, email_messages):
        sent = 0
        for message in email_messages or ():
            if not message.recipients():
                continue
            try:
                self._send(message)
            except ResendDeliveryError as error:
                logger.warning("Resend email submission failed: %s", error)
                if not self.fail_silently:
                    raise
            else:
                sent += 1
        return sent

    def _send(self, message):
        headers = {"Authorization": f"Bearer {settings.RESEND_API_KEY}"}
        if idempotency_key := getattr(message, "resend_idempotency_key", None):
            headers["Idempotency-Key"] = idempotency_key
        try:
            response = requests.post(
                self.endpoint,
                headers=headers,
                json=self._payload(message),
                timeout=settings.EMAIL_TIMEOUT,
                allow_redirects=False,
            )
        except requests.RequestException as error:
            raise ResendDeliveryError(type(error).__name__) from None

        if not 200 <= response.status_code < 300:
            raise ResendDeliveryError(f"HTTP {response.status_code}")
        try:
            result = response.json()
        except ValueError:
            raise ResendDeliveryError("Invalid JSON in response") from None
        message_id = result.get("id") if isinstance(result, dict) else None
        if not isinstance(message_id, str) or not message_id.strip():
            raise ResendDeliveryError("Missing message ID in response")

    @staticmethod
    def _payload(message):
        payload = {
            "from": message.from_email,
            "to": message.to,
            "subject": message.subject,
        }
        for field in ("cc", "bcc", "reply_to"):
            values = getattr(message, field)
            if values:
                payload[field] = values
        if message.extra_headers:
            payload["headers"] = message.extra_headers

        body_fields = {"text/plain": "text", "text/html": "html"}
        payload[body_fields[f"text/{message.content_subtype}"]] = message.body
        for content, mimetype in getattr(message, "alternatives", ()):
            if mimetype in body_fields:
                payload[body_fields[mimetype]] = content

        if message.attachments:
            encoding = message.encoding or settings.DEFAULT_CHARSET
            payload["attachments"] = [
                ResendEmailBackend._attachment(attachment, encoding)
                for attachment in message.attachments
            ]
        return payload

    @staticmethod
    def _attachment(attachment, encoding):
        if isinstance(attachment, Message):
            filename = attachment.get_filename()
            content_type = attachment.get_content_type()
            content = attachment.get_payload(decode=True)
            if content is None:
                content = attachment.get_payload(0).as_bytes()
            content_id = attachment.get("Content-ID")
        else:
            filename, content, content_type = attachment
            content_id = None
        if isinstance(content, str):
            content = content.encode(encoding)
        payload = {
            "filename": filename or "attachment",
            "content": b64encode(content).decode("ascii"),
            "content_type": content_type,
        }
        if content_id:
            payload["content_id"] = content_id.strip("<>")
        return payload
