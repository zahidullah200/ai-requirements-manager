"""Ask the AI for a requirements document and turn its answer into data.

The flow is: build_prompt -> request_completion -> parse_document.
Nothing here touches the database, so each step can be tested on its own.
"""

import logging
import re
from dataclasses import dataclass, field

import requests
from django.conf import settings

from .sample_document import SAMPLE_DOCUMENT

logger = logging.getLogger(__name__)


class GenerationError(Exception):
    """The AI service failed or returned something unusable."""


class GeneratorNotConfigured(GenerationError):
    """No API key is set and demo mode is off."""


@dataclass
class ParsedRequirement:
    code: str
    title: str
    priority: str
    depends_on: list[str] = field(default_factory=list)


@dataclass
class ParsedDocument:
    introduction: str = ""
    overview: str = ""
    functional: list[ParsedRequirement] = field(default_factory=list)
    non_functional: list[ParsedRequirement] = field(default_factory=list)


PROMPT = """\
Write a software requirements specification based on IEEE 830 for this system.

System name: {name}
What the user said about it: {brief}

Use exactly these four headings and this layout:

## 1. Introduction
Two or three sentences on the purpose and scope.

## 2. Overall Description
Two or three sentences on the users and how the product fits their work.

## 3. Functional Requirements
FR-01 | One clear, testable sentence. | High | -
FR-02 | One clear, testable sentence. | Medium | FR-01

## 4. Non-Functional Requirements
NFR-01 | One measurable sentence. | High

Rules:
- Write about 25 functional and 15 non-functional requirements, specific to this system.
- Put each requirement on one line, with its fields separated by "|".
- Priority is High, Medium or Low.
- The last functional field is the code of a requirement it depends on, or "-".
- Do not add a table header, bold text, or anything outside the four sections.
"""

SECTION_HEADINGS = {
    "introduction": re.compile(r"^1\.?\s+introduction\b", re.I),
    "overview": re.compile(r"^2\.?\s+overall description\b", re.I),
    "functional": re.compile(r"^3\.?\s+functional requirements\b", re.I),
    "non_functional": re.compile(r"^4\.?\s+non-?\s?functional requirements\b", re.I),
}
REQUIREMENT_CODE = re.compile(r"\b(?:FR|NFR)-\d+\b", re.I)
PRIORITIES = {"high": "High", "medium": "Medium", "low": "Low"}


def generate_document(name, brief=""):
    """Return (document, is_sample) for a system. Raises GenerationError."""
    if settings.AI_DEMO_MODE:
        return parse_document(SAMPLE_DOCUMENT.replace("{name}", name)), True

    document = parse_document(request_completion(build_prompt(name, brief)))
    if not document.functional or not document.non_functional:
        logger.error("The AI response did not contain both requirement lists")
        raise GenerationError("The AI returned an incomplete document. Please try again.")
    return document, False


def build_prompt(name, brief=""):
    return PROMPT.format(name=name, brief=brief.strip() or "No extra details were given.")


def request_completion(prompt):
    if not settings.TOGETHER_API_KEY:
        raise GeneratorNotConfigured(
            "AI generation is not set up. Add TOGETHER_API_KEY or turn on AI_DEMO_MODE."
        )
    try:
        response = requests.post(
            settings.TOGETHER_API_URL,
            headers={"Authorization": f"Bearer {settings.TOGETHER_API_KEY}"},
            json={
                "model": settings.TOGETHER_MODEL,
                "messages": [{"role": "user", "content": prompt}],
                "max_tokens": 8000,
                "temperature": 0.5,
            },
            timeout=settings.AI_TIMEOUT_SECONDS,
        )
        response.raise_for_status()
        content = response.json()["choices"][0]["message"]["content"]
    except (requests.RequestException, ValueError, KeyError, IndexError, TypeError) as error:
        logger.exception("The AI request failed")
        raise GenerationError("The AI service could not be reached. Please try again.") from error
    if not content:
        raise GenerationError("The AI returned an empty answer. Please try again.")
    return content


def parse_document(text):
    """Read the four sections out of the AI's answer, ignoring malformed lines."""
    document = ParsedDocument()
    paragraphs = {"introduction": [], "overview": []}
    seen_codes = set()
    section = None

    for raw_line in text.splitlines():
        line = raw_line.replace("**", "").strip().lstrip("#").strip()
        heading = next((key for key, rx in SECTION_HEADINGS.items() if rx.match(line)), None)
        if heading:
            section = heading
        elif section in paragraphs:
            if line.strip("-* "):
                paragraphs[section].append(line)
        elif section:
            requirement = parse_requirement(line, has_dependency=section == "functional")
            # Codes are unique in a project, so a repeated line is dropped.
            if requirement and requirement.code not in seen_codes:
                seen_codes.add(requirement.code)
                getattr(document, section).append(requirement)

    document.introduction = "\n".join(paragraphs["introduction"])
    document.overview = "\n".join(paragraphs["overview"])
    return document


def parse_requirement(line, has_dependency):
    """Parse `FR-01 | Title | High | -`. Return None for headers, rules and cut-off lines."""
    cells = [cell.strip() for cell in line.strip("|").split("|")]
    if len(cells) < (4 if has_dependency else 3) or not REQUIREMENT_CODE.fullmatch(cells[0]):
        return None
    priority = PRIORITIES.get(cells[2].lower())
    if not cells[1] or not priority:
        return None
    codes = REQUIREMENT_CODE.findall(cells[3]) if has_dependency else []
    return ParsedRequirement(
        code=cells[0].upper(),
        title=cells[1],
        priority=priority,
        depends_on=sorted({code.upper() for code in codes}),
    )
