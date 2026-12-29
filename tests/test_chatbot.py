import json
import sys
import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

from app import app
from services.chatbot import (
    ChatbotConfigurationError,
    ChatbotDependencyError,
    get_response,
)


class ChatbotRouteTests(unittest.TestCase):
    def setUp(self):
        self.client = app.test_client()

    def test_chat_page_is_linked_from_fixed_navigation(self):
        response = self.client.get("/chat")

        self.assertEqual(response.status_code, 200)
        self.assertIn(b'href="/chat">Chatbot</a>', response.data)
        self.assertIn(b"position: fixed", response.data)
        self.assertIn(b"Your conversation will appear here.", response.data)

    @patch("app.get_response")
    def test_chat_keeps_prior_prompts_and_responses(self, get_response):
        get_response.side_effect = ["First answer", "Follow-up answer"]

        first_response = self.client.post(
            "/chat",
            data={"prompt": "First question", "history": "[]"},
        )
        self.assertEqual(first_response.status_code, 200)
        self.assertIn(b"First question", first_response.data)
        self.assertIn(b"First answer", first_response.data)

        history = json.dumps([
            {"role": "user", "content": "First question"},
            {"role": "assistant", "content": "First answer"},
        ])
        second_response = self.client.post(
            "/chat",
            data={"prompt": "Follow-up", "history": history},
        )

        self.assertEqual(second_response.status_code, 200)
        self.assertIn(b"First question", second_response.data)
        self.assertIn(b"First answer", second_response.data)
        self.assertIn(b"Follow-up", second_response.data)
        self.assertIn(b"Follow-up answer", second_response.data)
        self.assertEqual(
            get_response.call_args.args[0],
            [
                {"role": "user", "content": "First question"},
                {"role": "assistant", "content": "First answer"},
                {"role": "user", "content": "Follow-up"},
            ],
        )

    def test_chat_rejects_malformed_conversation(self):
        response = self.client.post(
            "/chat",
            data={"prompt": "Hello", "history": "not-json"},
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn(b"Conversation data is invalid", response.data)

    @patch("app.get_response", side_effect=ChatbotDependencyError)
    def test_chat_shows_setup_message_when_openai_is_missing(self, get_response):
        response = self.client.post(
            "/chat",
            data={"prompt": "Hello", "history": "[]"},
        )

        self.assertEqual(response.status_code, 503)
        self.assertIn(b"The OpenAI SDK is missing from this Python interpreter", response.data)
        self.assertIn(sys.executable.encode(), response.data)

    @patch("app.get_response", return_value="Latest answer")
    def test_chat_limits_history_without_rejecting_the_next_turn(self, get_response):
        history = [
            {
                "role": "user" if index % 2 == 0 else "assistant",
                "content": "Earlier message {}".format(index),
            }
            for index in range(20)
        ]

        response = self.client.post(
            "/chat",
            data={"prompt": "Latest question", "history": json.dumps(history)},
        )

        self.assertEqual(response.status_code, 200)
        self.assertNotIn(b"Earlier message 0", response.data)
        self.assertIn(b"Earlier message 19", response.data)
        self.assertEqual(response.data.count(b'class="chat-message '), 20)
        self.assertEqual(len(get_response.call_args.args[0]), 19)


class ChatbotServiceTests(unittest.TestCase):
    def test_service_sends_conversation_history_to_openai(self):
        messages = [
            {"role": "user", "content": "First question"},
            {"role": "assistant", "content": "First answer"},
            {"role": "user", "content": "Follow-up"},
        ]
        openai_client = Mock()
        completions = openai_client.return_value.chat.completions
        completions.create.return_value = SimpleNamespace(
            choices=[
                SimpleNamespace(
                    message=SimpleNamespace(content="Next answer")
                )
            ]
        )
        fake_openai = SimpleNamespace(OpenAI=openai_client, OpenAIError=Exception)

        with patch.dict("sys.modules", {"openai": fake_openai}):
            with patch("services.chatbot.OPENAI_API_KEY", "test-key"):
                result = get_response(messages)

        self.assertEqual(result, "Next answer")
        openai_client.assert_called_once_with(api_key="test-key")
        self.assertEqual(
            completions.create.call_args.kwargs["messages"],
            [
                {
                    "role": "system",
                    "content": "Answer the user's questions helpfully and clearly.",
                },
                *messages,
            ],
        )

    def test_service_reports_missing_api_key(self):
        with patch("services.chatbot.OPENAI_API_KEY", None):
            with self.assertRaises(ChatbotConfigurationError):
                get_response([])

    @patch("app.get_response", side_effect=ChatbotConfigurationError)
    def test_chat_explains_how_to_configure_missing_api_key(self, get_response):
        response = app.test_client().post(
            "/chat",
            data={"prompt": "Hello", "history": "[]"},
        )

        self.assertEqual(response.status_code, 503)
        self.assertIn(b"OPENAI_API_KEY", response.data)
        self.assertIn(b".env file", response.data)

    def test_service_reports_missing_openai_package(self):
        with patch("services.chatbot.OPENAI_API_KEY", "test-key"):
            with patch.dict("sys.modules", {"openai": None}):
                with self.assertRaises(ChatbotDependencyError):
                    get_response([])
