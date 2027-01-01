"""Runs the real Anthropic and OpenAI libraries against a small local server.

Nothing leaves the computer and no key is needed. This shows that the requests and the
answers have the documented form. It does not show how good the answers are.
"""

import json
import os
from http.server import BaseHTTPRequestHandler, HTTPServer
from threading import Thread
from unittest.mock import patch

from django.test import SimpleTestCase, override_settings

from api.services import ai_client
from api.services.ai_client import GenerationError, GeneratorNotConfigured, request_completion


class FakeService(BaseHTTPRequestHandler):
    status = 200
    events = []
    received = []

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        self.received.append({"path": self.path, "headers": self.headers, "body": body})
        self.send_response(self.status)
        streaming = self.status == 200
        self.send_header("Content-Type", "text/event-stream" if streaming else "application/json")
        self.end_headers()
        if not streaming:
            self.wfile.write(b'{"error": {"type": "error", "message": "No"}}')
        for event in self.events if streaming else ():
            name = f"event: {event['type']}\n" if "type" in event else ""
            self.wfile.write(f"{name}data: {json.dumps(event)}\n\n".encode())

    def log_message(self, *args):
        pass


def anthropic_events(*texts, stop="end_turn"):
    usage = {"input_tokens": 1, "output_tokens": 1}
    message = {"id": "m", "type": "message", "role": "assistant", "model": "x", "content": []}
    message |= {"stop_reason": None, "stop_sequence": None, "usage": usage}
    yield {"type": "message_start", "message": message}
    yield {"type": "content_block_start", "index": 0, "content_block": {"type": "text", "text": ""}}
    for text in texts:
        delta = {"type": "text_delta", "text": text}
        yield {"type": "content_block_delta", "index": 0, "delta": delta}
    yield {"type": "content_block_stop", "index": 0}
    delta = {"stop_reason": stop, "stop_sequence": None}
    yield {"type": "message_delta", "delta": delta, "usage": {"output_tokens": 5}}
    yield {"type": "message_stop"}


def openai_events(*texts, end="response.completed", **response):
    for text in texts:
        place = {"item_id": "i", "output_index": 0, "content_index": 0, "sequence_number": 1}
        yield {"type": "response.output_text.delta", "delta": text, "logprobs": [], **place}
    yield {"type": end, "sequence_number": 2, "response": {"id": "r", "output": [], **response}}


def together_events(*texts, stop="stop"):
    base = {"id": "c", "object": "chat.completion.chunk", "created": 1, "model": "x"}
    for text in texts:
        yield {**base, "choices": [{"index": 0, "delta": {"content": text}, "finish_reason": None}]}
    yield {**base, "choices": [{"index": 0, "delta": {}, "finish_reason": stop}]}
    yield {**base, "choices": []}


KEYS = {f"{name}_API_KEY": "test-key" for name in ("ANTHROPIC", "OPENAI", "TOGETHER")}


@override_settings(**KEYS)
class RequestCompletionTests(SimpleTestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.server = HTTPServer(("127.0.0.1", 0), FakeService)
        Thread(target=cls.server.serve_forever, daemon=True).start()
        cls.addClassCleanup(cls.server.server_close)
        cls.addClassCleanup(cls.server.shutdown)
        url = f"http://127.0.0.1:{cls.server.server_port}"
        addresses = {"ANTHROPIC_BASE_URL": url, "OPENAI_BASE_URL": f"{url}/v1"}
        cls.enterClassContext(patch.dict(os.environ, addresses))
        cls.enterClassContext(patch.object(ai_client, "TOGETHER_URL", f"{url}/v1"))

    def ask(self, provider, events=(), status=200):
        received = []
        answer = {"events": list(events), "status": status, "received": received}
        with patch.multiple(FakeService, **answer), self.settings(AI_PROVIDER=provider):
            try:
                return request_completion("Write it")
            finally:
                self.requests = received

    def test_each_service_gets_its_own_request_and_returns_the_whole_text(self):
        cases = (
            ("anthropic", anthropic_events, "/v1/messages", "claude-opus-5-6", "max_tokens"),
            ("openai", openai_events, "/v1/responses", "gpt-6.3-astra", "max_output_tokens"),
            (
                "together",
                together_events,
                "/v1/chat/completions",
                "deepseek-ai/DeepSeek-V4.1-Flash",
                "max_tokens",
            ),
        )
        for provider, events, path, model, limit in cases:
            models = {"ANTHROPIC_MODEL": "claude-opus-5-6", "OPENAI_MODEL": "gpt-6.3-astra"}
            models["TOGETHER_MODEL"] = "deepseek-ai/DeepSeek-V4.1-Flash"
            with self.subTest(provider), self.settings(**models):
                self.assertEqual(self.ask(provider, events("FR-01 ", "| One")), "FR-01 | One")
                (request,) = self.requests
                self.assertEqual(request["path"], path)
                self.assertEqual(request["body"]["model"], model)
                self.assertEqual(request["body"][limit], ai_client.MAX_TOKENS)
                self.assertIn("Write it", json.dumps(request["body"]))
                headers = f"{request['headers']['Authorization']} {request['headers']['X-Api-Key']}"
                self.assertIn("test-key", headers)

    def test_an_answer_that_was_cut_off_is_an_error(self):
        incomplete = {"incomplete_details": {"reason": "max_output_tokens"}}
        for provider, events in (
            ("anthropic", anthropic_events("FR-01", stop="max_tokens")),
            ("openai", openai_events("FR-01", end="response.incomplete", **incomplete)),
            ("together", together_events("FR-01", stop="length")),
        ):
            with self.subTest(provider), self.assertRaisesMessage(GenerationError, "cut off"):
                self.ask(provider, events)

    def test_a_declined_request_says_so(self):
        filtered = {"incomplete_details": {"reason": "content_filter"}}
        for provider, events in (
            ("anthropic", anthropic_events(stop="refusal")),
            ("openai", openai_events(end="response.incomplete", **filtered)),
        ):
            with self.subTest(provider), self.assertRaisesMessage(GenerationError, "declined"):
                self.ask(provider, events)

    def test_errors_of_the_service_become_clear_messages(self):
        for provider in ai_client.PROVIDERS:
            for status, kind, message in (
                (401, GeneratorNotConfigured, f"Check {provider.upper()}_API_KEY"),
                (404, GeneratorNotConfigured, f"Check {provider.upper()}_MODEL"),
                (429, GenerationError, "no credit left or reached its limit"),
                (500, GenerationError, "could not answer"),
            ):
                with (
                    self.subTest(provider=provider, status=status),
                    self.assertLogs(ai_client.logger),
                    self.assertRaisesMessage(kind, message),
                ):
                    self.ask(provider, status=status)
                self.assertEqual(len(self.requests), 1)

    def test_an_unreachable_service_becomes_a_clear_message(self):
        with (
            patch.dict(os.environ, ANTHROPIC_BASE_URL="http://127.0.0.1:1"),
            self.assertLogs(ai_client.logger),
            self.assertRaisesMessage(GenerationError, "could not be reached"),
        ):
            self.ask("anthropic")

    def test_an_empty_answer_is_an_error(self):
        with self.assertRaisesMessage(GenerationError, "empty"):
            self.ask("openai", openai_events())

    @override_settings(AI_TIMEOUT_SECONDS=-1)
    def test_stops_after_the_time_limit(self):
        provider = ai_client.Provider(
            lambda *_: iter(["", "FR-01"]), "OPENAI_API_KEY", "OPENAI_MODEL"
        )
        with (
            patch.dict(ai_client.PROVIDERS, openai=provider),
            self.assertRaisesMessage(GenerationError, "too long to answer"),
        ):
            self.ask("openai")

    def test_missing_settings_are_reported_without_a_request(self):
        with (
            self.settings(ANTHROPIC_API_KEY=""),
            self.assertRaisesMessage(GeneratorNotConfigured, "Add ANTHROPIC_API_KEY"),
        ):
            self.ask("anthropic")
        with self.assertRaisesMessage(GeneratorNotConfigured, "anthropic, openai, together"):
            self.ask("chatgpt")
        self.assertEqual(self.requests, [])
