from unittest.mock import Mock, patch

from django.core.mail import EmailMessage, EmailMultiAlternatives, get_connection
from django.test import SimpleTestCase, override_settings
from requests import Timeout


@override_settings(
    RESEND_API_KEY="test-api-key",
    DEFAULT_FROM_EMAIL="ChessOracle <mail@example.com>",
    EMAIL_TIMEOUT=5,
)
class ResendEmailBackendTests(SimpleTestCase):
    def backend(self, **kwargs):
        return get_connection("apps.accounts.email_backend.ResendEmailBackend", **kwargs)

    def test_sends_stable_idempotency_key_as_request_header(self):
        message = EmailMessage(to=["recipient@example.com"])
        message.resend_idempotency_key = "oracle-trial/example"
        response = Mock(status_code=201)
        response.json.return_value = {"id": "message-id"}
        with patch("apps.accounts.email_backend.requests.post", return_value=response) as post:
            self.assertEqual(self.backend().send_messages([message]), 1)
        self.assertEqual(post.call_args.kwargs["headers"]["Idempotency-Key"], "oracle-trial/example")
        self.assertNotIn("headers", post.call_args.kwargs["json"])

    def test_sends_a_multipart_message_with_its_envelope_and_attachment(self):
        backend = self.backend()
        message = EmailMultiAlternatives(
            subject="Verify your email",
            body="Your code is 012345",
            to=["recipient@example.com"],
            cc=["copy@example.com"],
            bcc=["private@example.com"],
            reply_to=["help@example.com"],
            headers={"X-Message-Type": "Verification"},
        )
        message.attach_alternative("<p>Your code is <strong>012345</strong></p>", "text/html")
        message.attach("example.txt", "hello", "text/plain")
        response = Mock(status_code=201)
        response.json.return_value = {"id": "test-message-id"}

        with patch("apps.accounts.email_backend.requests.post", return_value=response) as post:
            self.assertEqual(backend.send_messages([message]), 1)

        post.assert_called_once_with(
            "https://api.resend.com/emails",
            headers={"Authorization": "Bearer test-api-key"},
            json={
                "from": "ChessOracle <mail@example.com>",
                "to": ["recipient@example.com"],
                "cc": ["copy@example.com"],
                "bcc": ["private@example.com"],
                "reply_to": ["help@example.com"],
                "subject": "Verify your email",
                "text": "Your code is 012345",
                "html": "<p>Your code is <strong>012345</strong></p>",
                "headers": {"X-Message-Type": "Verification"},
                "attachments": [
                    {"filename": "example.txt", "content": "aGVsbG8=", "content_type": "text/plain"},
                ],
            },
            timeout=5,
            allow_redirects=False,
        )

    def test_delivery_failures_raise_a_safe_error(self):
        from apps.accounts.email_backend import ResendDeliveryError

        message = EmailMessage(body="private-code-012345", to=["recipient@example.com"])
        for status, body in (
            (422, {"message": "private-code-012345 test-api-key"}),
            (302, {"id": "redirect-is-not-success"}),
            (200, {"id": " "}),
            (201, []),
        ):
            with self.subTest(status=status, body_type=type(body)):
                response = Mock(status_code=status)
                response.json.return_value = body
                with (
                    patch("apps.accounts.email_backend.requests.post", return_value=response),
                    self.assertLogs("apps.accounts.email_backend", level="WARNING") as logs,
                    self.assertRaises(ResendDeliveryError) as error,
                ):
                    self.backend().send_messages([message])
                for sensitive in ("private-code-012345", "test-api-key"):
                    self.assertNotIn(sensitive, str(error.exception))
                    self.assertNotIn(sensitive, "\n".join(logs.output))

    def test_unreadable_json_is_a_delivery_failure(self):
        from apps.accounts.email_backend import ResendDeliveryError

        response = Mock(status_code=201)
        response.json.side_effect = ValueError("private response body")
        message = EmailMessage(to=["recipient@example.com"])
        with (
            patch("apps.accounts.email_backend.requests.post", return_value=response),
            self.assertLogs("apps.accounts.email_backend", level="WARNING"),
            self.assertRaises(ResendDeliveryError),
        ):
            self.backend().send_messages([message])

    def test_silent_batch_counts_only_successes_and_skips_empty_recipients(self):
        rejected = Mock(status_code=429)
        accepted = Mock(status_code=201)
        accepted.json.return_value = {"id": "message-id"}
        message = EmailMessage(to=["recipient@example.com"])
        with (
            patch(
                "apps.accounts.email_backend.requests.post",
                side_effect=[Timeout("private-code-012345"), rejected, accepted],
            ) as post,
            self.assertLogs("apps.accounts.email_backend", level="WARNING") as logs,
        ):
            self.assertEqual(
                self.backend(fail_silently=True).send_messages(
                    [EmailMessage(), message, message, message]
                ),
                1,
            )
        self.assertEqual(post.call_count, 3)
        self.assertIn("Timeout", "\n".join(logs.output))
        self.assertIn("429", "\n".join(logs.output))
        self.assertNotIn("private-code-012345", "\n".join(logs.output))
