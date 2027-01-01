"""Turn the requirements of a project into a system design.

The flow is: build_prompt -> request_completion -> parse_design -> clean_design.
The result is plain data. The diagrams, the SQL and the Django models are all
made from it, so they always show the same system.
"""

import hashlib
import json
import logging
import re

from django.conf import settings

from .ai_client import GenerationError, request_completion
from .sample_designs import sample_design
from .srs_generator import REQUIREMENT_CODE, sample_document

logger = logging.getLogger(__name__)

PROMPT = """\
You are a software architect. Analyse these requirements and design the system.

System name: {name}
What the user said about it: {brief}

Requirements:
{requirements}

Use exactly these six headings and this layout:

## Summary
Three or four sentences on what the requirements ask for and which data is central.

## Actors
Name | What this kind of user does

## Use cases
Name that starts with a verb | Actor, Actor | FR-01, FR-02

## Components
Name | client, service, database, storage or external | What it does | Component it calls, Component

## Main flow
From | To | What happens in this step

## Tables
TABLE table_name | What one row is
id | integer | pk
email | varchar | unique
team_id | integer | fk teams, null

Rules:
- Put each item on one line, with its fields separated by "|".
- Every functional requirement belongs to at least one use case.
- The main flow has 5 to 9 steps for the most important use case. From and To are actors or components.
- Table names are plural and in snake_case. Every table has the key "id | integer | pk".
- Column types: {types}.
- The last column field holds any of: pk, unique, null, fk table_name. Leave it empty for none.
- Connect a many-to-many relationship with a table that has two fk columns.
- Do not add table headers, bold text, or anything outside the six sections.
"""  # noqa: E501

SECTIONS = ("summary", "actors", "use cases", "components", "main flow", "tables")
COMPONENT_KINDS = ("client", "service", "database", "storage", "external")
COLUMN_TYPES = (
    "integer", "varchar", "text", "boolean", "date", "time", "datetime", "decimal", "float",
    "json", "uuid",
)  # fmt: skip
TYPE_NAMES = {
    "int": "integer", "bigint": "integer", "smallint": "integer", "serial": "integer",
    "bigserial": "integer", "string": "varchar", "char": "varchar", "enum": "varchar",
    "email": "varchar", "url": "varchar", "bool": "boolean", "timestamp": "datetime",
    "timestamptz": "datetime", "numeric": "decimal", "money": "decimal", "double": "float",
    "real": "float", "jsonb": "json",
}  # fmt: skip
MAX_ITEMS = 40


def generate_design(project):
    """Return (content, is_sample) for a project. Raises GenerationError."""
    requirements = active_requirements(project)
    if settings.AI_DEMO_MODE:
        content = parse_design(sample_design(project.name))
        return clean_design(content, sample_codes(requirements)), True

    content = parse_design(request_completion(build_prompt(project, requirements)))
    content = clean_design(content, {item.code for item in requirements})
    if not content["use_cases"] or not content["tables"]:
        logger.error("The AI response did not contain use cases and tables")
        raise GenerationError("The AI returned an incomplete design. Please try again.")
    return content, False


def sample_codes(requirements):
    """Codes that still mean what the sample design thinks they mean."""
    titles = {item.code: item.title for item in sample_document("", "detailed").functional}
    return {item.code for item in requirements if titles.get(item.code) == item.title}


def active_requirements(project):
    return list(project.requirements.exclude(status="rejected").order_by("id"))


def build_prompt(project, requirements):
    return PROMPT.format(
        name=project.name,
        brief=project.brief.strip() or "No extra details were given.",
        requirements="\n".join(f"{item.code}: {item.title}" for item in requirements),
        types=", ".join(COLUMN_TYPES),
    )


def fingerprint(requirements):
    """A short value that changes whenever the text the design was made from changes."""
    text = json.dumps(sorted([item.code, item.title] for item in requirements))
    return hashlib.sha256(text.encode()).hexdigest()


def uncovered_codes(content, requirements):
    """Functional requirements without a use case, or None when no use case names any."""
    covered = {code for item in content["use_cases"] for code in item["requirements"]}
    if not covered:
        return None
    return [
        item.code for item in requirements if item.kind == "functional" and item.code not in covered
    ]


def parse_design(text):
    """Read the six sections out of the AI's answer, ignoring malformed lines."""
    content = {"summary": [], "actors": [], "use_cases": [], "components": [], "flow": []}
    content["tables"] = []
    section = None
    for raw_line in text.splitlines():
        line = raw_line.replace("**", "").replace("`", "").strip()
        heading = line.lstrip("#0123456789. ").rstrip(":").lower()
        if line.startswith("#") and heading in SECTIONS:
            section = heading
            continue
        if not line or not line.strip("-| :") or not section:
            continue
        cells = [cell.strip() for cell in line.removeprefix("|").split("|")]
        cells += [""] * (4 - len(cells))
        if section == "summary":
            content["summary"].append(line)
        elif section == "actors":
            content["actors"].append({"name": cells[0], "description": cells[1]})
        elif section == "use cases":
            content["use_cases"].append(
                {
                    "name": cells[0],
                    "actors": split_names(cells[1]),
                    "requirements": [code.upper() for code in REQUIREMENT_CODE.findall(cells[2])],
                }
            )
        elif section == "components":
            content["components"].append(
                {
                    "name": cells[0],
                    "kind": cells[1].lower(),
                    "description": cells[2],
                    "uses": split_names(cells[3]),
                }
            )
        elif section == "main flow":
            content["flow"].append({"source": cells[0], "target": cells[1], "message": cells[2]})
        elif re.match(r"table\s+\S", line, re.I):
            name = re.sub(r"^table\s+", "", cells[0], flags=re.I)
            content["tables"].append({"name": name, "description": cells[1], "columns": []})
        elif content["tables"] and cells[1]:
            content["tables"][-1]["columns"].append(parse_column(cells))
    content["summary"] = " ".join(content["summary"])
    return content


def split_names(text):
    return [name.strip() for name in text.split(",") if name.strip(" -")]


def parse_column(cells):
    notes = cells[2].lower()
    reference = re.search(r"\bfk\s+(?:to\s+)?(\w+)", notes)
    words = set(re.findall(r"\w+", notes))
    return {
        "name": cells[0],
        "type": cells[1],
        "primary_key": "pk" in words,
        "unique": "unique" in words,
        "nullable": bool(words & {"null", "nullable"}) and "not null" not in notes,
        "references": reference.group(1) if reference else "",
    }


def clean_design(content, codes):
    """Keep only names that exist, so that every diagram can be drawn."""
    actors = unique_names(content["actors"])
    components = unique_names(content["components"])
    actor_names = {item["name"].lower(): item["name"] for item in actors}
    component_names = {item["name"].lower(): item["name"] for item in components}
    for item in components:
        if item["kind"] not in COMPONENT_KINDS:
            item["kind"] = "service"
        item["uses"] = [
            name for name in known(item["uses"], component_names) if name != item["name"]
        ]
    use_cases = unique_names(content["use_cases"])
    for item in use_cases:
        item["actors"] = known(item["actors"], actor_names)
        item["requirements"] = [
            code for code in dict.fromkeys(item["requirements"]) if code in codes
        ]

    participants = {**component_names, **actor_names}
    flow = []
    for step in content["flow"][:MAX_ITEMS]:
        source, target = (participants.get(step[key].lower()) for key in ("source", "target"))
        if source and target and step["message"]:
            flow.append({"source": source, "target": target, "message": step["message"][:200]})
    return {
        "summary": content["summary"],
        "actors": actors,
        "use_cases": use_cases,
        "components": components,
        "flow": flow,
        "tables": clean_tables(content["tables"]),
    }


def unique_names(items):
    found = {}
    for item in items:
        item["name"] = item["name"][:100]
        if item["name"]:
            found.setdefault(item["name"].lower(), item)
    return list(found.values())[:MAX_ITEMS]


def known(names, existing):
    found = (existing.get(name.lower()) for name in names)
    return list(dict.fromkeys(name for name in found if name))


def identifier(text):
    """Make a safe snake_case name, or "" when nothing is left."""
    name = re.sub(r"(?<=[a-z0-9])(?=[A-Z])", "_", text)
    name = re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_")
    return (f"n{name}" if name[:1].isdigit() else name)[:50].strip("_")


def clean_tables(tables):
    """Give each table safe names, one primary key, and references that exist."""
    cleaned = {}
    for table in tables[:MAX_ITEMS]:
        name = identifier(table["name"])
        if name and name not in cleaned:
            cleaned[name] = {
                "name": name,
                "description": table["description"][:255],
                "columns": clean_columns(table["columns"]),
            }

    key_types = {
        name: next(column["type"] for column in table["columns"] if column["primary_key"])
        for name, table in cleaned.items()
    }
    for table in cleaned.values():
        for column in table["columns"]:
            column["references"] = identifier(column["references"])
            if column["references"] not in key_types:
                column["references"] = ""
            if column["references"]:
                column["type"] = key_types[column["references"]]
    return list(cleaned.values())


def clean_columns(columns):
    cleaned = {}
    for column in columns[:MAX_ITEMS]:
        name = identifier(column["name"])
        kind = re.sub(r"\W.*", "", column["type"].lower())
        kind = TYPE_NAMES.get(kind, kind)
        if name:
            cleaned.setdefault(
                name,
                {**column, "name": name, "type": kind if kind in COLUMN_TYPES else "varchar"},
            )

    # One simple key per table. Link tables with a double key get their own id instead.
    keys = [c["name"] for c in cleaned.values() if c["primary_key"] and not c["references"]]
    key = "id" if "id" in cleaned or len(keys) != 1 else keys[0]
    if key not in cleaned:
        row_id = {"name": "id", "type": "integer", "unique": False, "nullable": False}
        cleaned = {"id": {**row_id, "references": ""}, **cleaned}
    for name, column in cleaned.items():
        column["primary_key"] = name == key
        if name == key:
            column.update(unique=False, nullable=False, references="")
    return list(cleaned.values())
