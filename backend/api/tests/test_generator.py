from unittest.mock import Mock, patch

from django.test import SimpleTestCase, override_settings

from api.services import srs_generator as generator
from api.services.ai_client import GenerationError
from api.services.quality import VAGUE_WORDS, check_text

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


class SampleTests(SimpleTestCase):
    def test_the_sample_passes_the_quality_check(self):
        document = generator.sample_document("School", "detailed")
        for kind in ("functional", "non_functional"):
            for item in getattr(document, kind):
                with self.subTest(item.code):
                    self.assertEqual(list(check_text(Mock(kind=kind, title=item.title))), [])

    def test_every_level_of_detail_is_complete(self):
        for detail, counts in generator.DETAIL_LEVELS.items():
            document = generator.sample_document("School", detail)
            self.assertEqual((len(document.functional), len(document.non_functional)), counts)
            codes = {item.code for item in document.functional}
            for item in document.functional:
                self.assertLessEqual(set(item.depends_on), codes)


@override_settings(AI_DEMO_MODE=False)
class GenerateDocumentTests(SimpleTestCase):
    def answer_with(self, content):
        return patch.object(generator, "request_completion", return_value=content)

    def test_the_prompt_has_the_brief_the_detail_and_the_quality_rules(self):
        with self.answer_with(ANSWER) as request:
            _, is_sample = generator.generate_document("School", "Track attendance", "detailed")
        prompt = request.call_args.args[0]
        for text in ("Track attendance", "about 45 functional and 20 non-functional", *VAGUE_WORDS):
            self.assertIn(text, prompt)
        self.assertFalse(is_sample)

    def test_rejects_an_answer_without_requirements(self):
        with self.answer_with("Sorry, I cannot help."), self.assertLogs(generator.logger):
            with self.assertRaises(GenerationError):
                generator.generate_document("School")

    def test_drops_a_requirement_that_was_written_twice(self):
        repeated = ANSWER.replace(
            "FR-03 | This line was cut o", "FR-03 | parents can view attendance. | Low | -"
        )
        self.assertEqual(len(generator.parse_document(repeated).functional), 2)

    @override_settings(AI_DEMO_MODE=True)
    def test_demo_mode_makes_no_request(self):
        with self.answer_with(ANSWER) as request:
            document, is_sample = generator.generate_document("School")
        request.assert_not_called()
        self.assertTrue(is_sample)
        self.assertIn("School", document.introduction)
