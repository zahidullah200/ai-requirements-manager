from unittest.mock import Mock, patch

import requests
from django.test import SimpleTestCase, override_settings

from api.services import srs_generator as generator

ANSWER = """\
# Software Requirements Specification

## **1. Introduction**
A system for schools.
---
## 2. Overall Description
Used by **teachers** and parents.

## 3. Functional Requirements
| ID | Requirement | Priority | Depends on |
|---|---|---|---|
| FR-01 | Teachers can record attendance. | High | - |
FR-02 | Parents can view attendance. | medium | FR-01
FR-03 | This line was cut o

## 4. Non-Functional Requirements
NFR-01 | Pages load within 2 seconds. | High
"""


class ParseDocumentTests(SimpleTestCase):
    def setUp(self):
        self.document = generator.parse_document(ANSWER)

    def test_reads_text_sections_without_markdown(self):
        self.assertEqual(self.document.introduction, "A system for schools.")
        self.assertEqual(self.document.overview, "Used by teachers and parents.")

    def test_skips_table_headers_and_incomplete_lines(self):
        self.assertEqual([item.code for item in self.document.functional], ["FR-01", "FR-02"])

    def test_normalises_priority_and_dependency(self):
        first, second = self.document.functional
        self.assertEqual((first.priority, first.depends_on), ("High", []))
        self.assertEqual((second.priority, second.depends_on), ("Medium", ["FR-01"]))

    def test_reads_non_functional_requirements(self):
        self.assertEqual(self.document.non_functional[0].title, "Pages load within 2 seconds.")


@override_settings(AI_DEMO_MODE=False, TOGETHER_API_KEY="test-key")
class GenerateDocumentTests(SimpleTestCase):
    def answer_with(self, content):
        response = Mock()
        response.json.return_value = {"choices": [{"message": {"content": content}}]}
        return patch.object(generator.requests, "post", return_value=response)

    def test_sends_the_brief_to_the_ai(self):
        with self.answer_with(ANSWER) as post:
            _, is_sample = generator.generate_document("School", "Track attendance by class")
        prompt = post.call_args.kwargs["json"]["messages"][0]["content"]
        self.assertIn("Track attendance by class", prompt)
        self.assertFalse(is_sample)

    def test_rejects_an_answer_without_requirements(self):
        with self.answer_with("Sorry, I cannot help."), self.assertLogs(generator.logger):
            with self.assertRaises(generator.GenerationError):
                generator.generate_document("School")

    def test_network_failure_becomes_a_generation_error(self):
        with patch.object(generator.requests, "post", side_effect=requests.Timeout):
            with self.assertLogs(generator.logger), self.assertRaises(generator.GenerationError):
                generator.generate_document("School")

    @override_settings(TOGETHER_API_KEY="")
    def test_missing_key_is_reported(self):
        with self.assertRaises(generator.GeneratorNotConfigured):
            generator.generate_document("School")

    @override_settings(AI_DEMO_MODE=True)
    def test_demo_mode_makes_no_request(self):
        with patch.object(generator.requests, "post") as post:
            document, is_sample = generator.generate_document("School")
        post.assert_not_called()
        self.assertTrue(is_sample)
        self.assertEqual((len(document.functional), len(document.non_functional)), (12, 8))
        self.assertIn("School", document.introduction)
