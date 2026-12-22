import os
import unittest
from unittest.mock import patch

from api import app as api_app
from api import runtime as api_runtime


class AppTests(unittest.TestCase):
    def setUp(self):
        self.client = api_app.app.test_client()
        api_runtime.known_sessions.clear()

    def test_index_endpoint_renders_template_from_repo_root_import(self):
        response = self.client.get("/")

        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Wash Wiki Chat", response.data)
        self.assertIn(b"quick-reply-btn", response.data)

    @patch.object(api_app, "ensure_session_started")
    @patch.object(api_app, "log_event")
    @patch.object(api_app.flow_manager, "process_message")
    def test_message_endpoint_returns_is_ai_for_ai_handled_reply(
        self,
        mock_process_message,
        mock_log_event,
        mock_ensure_session_started,
    ):
        del mock_ensure_session_started
        mock_process_message.return_value = {
            "short": "AI reply",
            "steps": None,
            "warning": None,
            "follow_up": None,
            "language": "en",
            "intent_id": None,
            "is_fallback": False,
            "is_escalation": False,
            "is_ai": True,
            "topic_menu": None,
        }

        response = self.client.post(
            "/message",
            json={"session_id": "session-ai-api-2", "user_message": "something unrelated"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.get_json()["is_ai"])
        mock_log_event.assert_any_call("intent_not_matched", "session-ai-api-2")
        mock_log_event.assert_any_call("ai_response", "session-ai-api-2", language="en")

    @patch.object(api_app, "ensure_session_started")
    @patch.object(api_app.flow_manager, "process_message")
    def test_message_endpoint_returns_is_disambiguation_flag(
        self,
        mock_process_message,
        mock_ensure_session_started,
    ):
        del mock_ensure_session_started
        mock_process_message.return_value = {
            "short": "Did you mean one of these?",
            "steps": None,
            "warning": None,
            "follow_up": None,
            "language": "en",
            "intent_id": None,
            "is_fallback": False,
            "is_escalation": False,
            "is_ai": False,
            "is_disambiguation": True,
            "topic_menu": ["Question A", "Question B"],
        }

        response = self.client.post(
            "/message",
            json={"session_id": "session-disambiguation", "user_message": "water"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.get_json()["is_disambiguation"])

    def test_index_route_renders_from_api_templates_directory(self):
        response = self.client.get("/")

        self.assertEqual(response.status_code, 200)
        self.assertTrue(os.path.isabs(api_app.app.template_folder))
        self.assertTrue(api_app.app.template_folder.endswith("api/templates"))

    def test_favicon_route_serves_static_icon(self):
        response = self.client.get("/favicon.ico")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.mimetype, "image/svg+xml")
        self.assertIn(b"<svg", response.data)

    @patch.dict(os.environ, {"WASHWIKI_LANG_ID_ENABLED": "false"}, clear=False)
    def test_language_identifier_disabled_by_default(self):
        response = self.client.post(
            "/message",
            json={
                "session_id": "disabled-language-id",
                "user_message": "Please explain how to safely wash our hands",
            },
        )

        self.assertEqual(response.status_code, 200)
        payload = response.get_json()
        self.assertIn("response_text", payload)
        self.assertNotIn("language_suggestion", payload)

    @patch.dict(
        os.environ,
        {"WASHWIKI_LANG_ID_ENABLED": "true", "WASHWIKI_LANG_ID_MODEL": "/missing/joblib"},
        clear=False,
    )
    def test_missing_model_returns_normal_answer_without_suggestion(self):
        response = self.client.post(
            "/message",
            json={
                "session_id": "missing-model",
                "user_message": "Please explain how to safely wash our hands",
            },
        )

        self.assertEqual(response.status_code, 200)
        payload = response.get_json()
        self.assertIsInstance(payload["response_text"], str)
        self.assertIsNone(payload["language_suggestion"])

    @patch.object(api_app, "language_identifier", create=True)
    @patch.dict(os.environ, {"WASHWIKI_LANG_ID_ENABLED": "true"}, clear=False)
    def test_prediction_offers_additive_suggestion_without_change(
        self,
        mock_identifier,
    ):
        mock_identifier.predict.return_value = {"status": "en", "language": "en"}

        response = self.client.post(
            "/message",
            json={
                "session_id": "suggestion-session",
                "user_message": "Please explain how to safely wash our hands",
            },
        )

        payload = response.get_json()
        self.assertIsInstance(payload["response_text"], str)
        self.assertEqual(payload["language_suggestion"]["language"], "en")
        self.assertEqual(payload["language"], "shona")

    @patch.object(api_app, "language_identifier", create=True)
    @patch.dict(os.environ, {"WASHWIKI_LANG_ID_ENABLED": "true"}, clear=False)
    def test_decline_suppresses_repeated_suggestion(
        self,
        mock_identifier,
    ):
        mock_identifier.predict.return_value = {"status": "en", "language": "en"}

        decline = self.client.post(
            "/language-selection",
            json={
                "session_id": "decline-session",
                "language": "en",
                "action": "decline",
            },
        )
        self.assertEqual(decline.status_code, 200)

        response = self.client.post(
            "/message",
            json={
                "session_id": "decline-session",
                "user_message": "Please explain how to safely wash our hands",
            },
        )

        self.assertIsNone(response.get_json()["language_suggestion"])
        mock_identifier.predict.assert_not_called()

    @patch.dict(os.environ, {"WASHWIKI_LANG_ID_ENABLED": "true"}, clear=False)
    def test_explicit_accept_changes_language(self):
        accept = self.client.post(
            "/language-selection",
            json={
                "session_id": "accept-session",
                "language": "en",
                "action": "accept",
            },
        )

        self.assertEqual(accept.status_code, 200)
        self.assertEqual(accept.get_json()["language"], "en")

    @patch.object(api_app, "language_identifier", create=True)
    @patch.dict(os.environ, {"WASHWIKI_LANG_ID_ENABLED": "true"}, clear=False)
    def test_escalation_never_receives_suggestion(
        self,
        mock_identifier,
    ):
        response = self.client.post(
            "/message",
            json={
                "session_id": "escalation-session",
                "user_message": "I am very sick and need emergency hospital help",
            },
        )

        payload = response.get_json()
        self.assertTrue(payload["is_escalation"])
        self.assertIsNone(payload["language_suggestion"])
        mock_identifier.predict.assert_not_called()

    @patch.object(api_app, "language_identifier", create=True)
    @patch.dict(os.environ, {"WASHWIKI_LANG_ID_ENABLED": "true"}, clear=False)
    def test_follow_up_never_receives_suggestion(
        self,
        mock_identifier,
    ):
        mock_identifier.predict.return_value = {"status": "en", "language": "en"}

        first = self.client.post(
            "/message",
            json={
                "session_id": "follow-up-session",
                "user_message": "Can I drink river water?",
            },
        )
        self.assertIn("follow_up", first.get_json())

        second = self.client.post(
            "/message",
            json={
                "session_id": "follow-up-session",
                "user_message": "The water is very cloudy and full of mud right now",
            },
        )

        self.assertIsNone(second.get_json()["language_suggestion"])
        mock_identifier.predict.assert_called_once_with("Can I drink river water?")

    @patch.object(api_app, "log_event")
    def test_decline_does_not_log_predicted_language(
        self,
        mock_log_event,
    ):
        response = self.client.post(
            "/language-selection",
            json={
                "session_id": "decline-privacy-session",
                "language": "en",
                "action": "decline",
            },
        )

        self.assertEqual(response.status_code, 200)
        for call in mock_log_event.call_args_list:
            self.assertNotEqual(call.args[0], "language_selected")


if __name__ == "__main__":
    unittest.main()
