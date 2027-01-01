"""Ask the AI for a requirements document and turn its answer into data.

The flow is: build_prompt -> request_completion (in ai_client.py) -> parse_document.
Nothing here touches the database, so each step can be tested on its own.
"""

import logging
import re
from dataclasses import dataclass, field

from django.conf import settings

from .ai_client import GenerationError, request_completion
from .quality import VAGUE_WORDS
from .sample_document import SAMPLE_DOCUMENT

logger = logging.getLogger(__name__)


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
You are an experienced business analyst. Write a software requirements specification based on \
IEEE 830 for this system.

System name: {name}
What the user said about it: {brief}

Before you write, work out who uses this system, what each of them needs to finish their work, and
what can go wrong. If the description is short, include what a real system of this kind needs.

Use exactly these four headings and this layout:

## 1. Introduction
Three or four sentences on the purpose, the scope, and what is left out.

## 2. Overall Description
Three or four sentences on each kind of user and how the product fits their work.

## 3. Functional Requirements
FR-01 | One clear, testable sentence. | High | -
FR-02 | One clear, testable sentence. | Medium | FR-01

## 4. Non-Functional Requirements
NFR-01 | One measurable sentence. | High

What to cover:
- Functional: accounts and roles, the main work of every kind of user from start to finish, the
  records and how they change, search, notifications, reports, administration, and what happens
  with wrong input, cancellations and conflicts. Skip an area that this system does not need.
- Non-functional: speed, capacity, security, privacy, availability, backup, accessibility,
  supported devices, and maintenance.

Rules:
- Write about {functional} functional and {non_functional} non-functional requirements. Stop earlier
  if the next one would repeat an idea.
- Use the words of this subject. Say "Librarians can extend a loan by 14 days", not "Users can edit
  records".
- Each requirement says who does what, or what the system does, in one sentence. Join no second
  requirement to it.
- Give a number wherever something is measured, such as a time, a size or a percentage.
- Do not use these words, because they cannot be tested: {vague_words}.
- Put each requirement on one line, with its fields separated by "|".
- Priority is High for what the first release cannot work without, Medium or Low for the rest.
- The last functional field is the code of an earlier requirement it depends on, or "-".
- Do not add a table header, bold text, or anything outside the four sections.
"""

# How many functional and non-functional requirements to ask for.
DETAIL_LEVELS = {"short": (12, 8), "standard": (25, 15), "detailed": (45, 20)}

SECTION_HEADINGS = {
    "introduction": re.compile(r"^1\.?\s+introduction\b", re.I),
    "overview": re.compile(r"^2\.?\s+overall description\b", re.I),
    "functional": re.compile(r"^3\.?\s+functional requirements\b", re.I),
    "non_functional": re.compile(r"^4\.?\s+non-?\s?functional requirements\b", re.I),
}
REQUIREMENT_CODE = re.compile(r"\b(?:FR|NFR)-\d+\b", re.I)
PRIORITIES = {"high": "High", "medium": "Medium", "low": "Low"}


def generate_document(name, brief="", detail="standard"):
    """Return (document, is_sample) for a system. Raises GenerationError."""
    if settings.AI_DEMO_MODE:
        return sample_document(name, detail), True

    document = parse_document(request_completion(build_prompt(name, brief, detail)))
    if not document.functional or not document.non_functional:
        logger.error("The AI response did not contain both requirement lists")
        raise GenerationError("The AI returned an incomplete document. Please try again.")
    return document, False


def sample_document(name, detail="standard"):
    """Return the first part of the sample, as long as the chosen level of detail."""
    functional, non_functional = DETAIL_LEVELS[detail]
    document = parse_document(SAMPLE_DOCUMENT.replace("{name}", name))
    document.functional = document.functional[:functional]
    document.non_functional = document.non_functional[:non_functional]
    return document


def build_prompt(name, brief="", detail="standard"):
    functional, non_functional = DETAIL_LEVELS[detail]
    return PROMPT.format(
        name=name,
        brief=brief.strip() or "No extra details were given.",
        functional=functional,
        non_functional=non_functional,
        # The same list that the quality check uses, so the two never disagree.
        vague_words=", ".join(VAGUE_WORDS),
    )


def parse_document(text):
    """Read the four sections out of the AI's answer, ignoring malformed lines."""
    document = ParsedDocument()
    paragraphs = {"introduction": [], "overview": []}
    seen = set()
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
            # A repeated code cannot be saved, and a repeated sentence adds nothing.
            keys = requirement and {requirement.code, requirement.title.lower()}
            if keys and not keys & seen:
                seen |= keys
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
