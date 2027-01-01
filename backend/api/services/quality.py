"""Find requirements that would be hard to build or test.

These are fixed rules, not AI: the same text always gives the same result, and
each finding can be explained. They catch common problems, not every problem.
"""

import re
from dataclasses import asdict, dataclass

VAGUE_WORDS = (
    "adequate", "appropriate", "easily", "easy to use", "efficient", "efficiently", "etc",
    "fast", "flexible", "if possible", "intuitive", "modern", "quick", "quickly", "reasonable",
    "robust", "seamless", "seamlessly", "simple to use", "sufficient", "user friendly",
    "user-friendly",
)  # fmt: skip
VAGUE = re.compile(rf"\b({'|'.join(map(re.escape, VAGUE_WORDS))})\b", re.I)
NEEDS_NUMBER = re.compile(
    r"\b(available|availability|uptime|concurrent|latency|load(?:s|ing)? (?:time|within)"
    r"|respond|response time|performance)\b",
    re.I,
)
SENTENCE_BREAK = re.compile(r"[.!?;]\s+\S")
MIN_WORDS = 4


@dataclass
class Issue:
    requirement: int
    code: str
    rule: str
    message: str


def check_project(requirements):
    """Return the score and issues for a list of requirements, ignoring rejected ones."""
    active = [item for item in requirements if item.status != "rejected"]
    issues = [
        Issue(item.pk, item.code, rule, message)
        for item in active
        for rule, message in [*check_text(item), *check_dependencies(item)]
    ]
    in_cycle = find_cycles(active)
    issues += [
        Issue(item.pk, item.code, "cycle", "Depends on itself through other requirements.")
        for item in active
        if item.pk in in_cycle
    ]
    flagged = {issue.requirement for issue in issues}
    return {
        "score": round(100 * (1 - len(flagged) / len(active))) if active else None,
        "checked": len(active),
        "issues": [asdict(issue) for issue in issues],
    }


def check_text(item):
    vague = sorted({word.lower() for word in VAGUE.findall(item.title)})
    if vague:
        words = ", ".join(f"“{word}”" for word in vague)
        yield "vague", f"Replace {words} with something that can be tested."
    if (
        item.kind == "non_functional"
        and NEEDS_NUMBER.search(item.title)
        and not re.search(r"\d", item.title)
    ):
        yield "unmeasured", "Add a number, such as a time, a percentage or a user count."
    if SENTENCE_BREAK.search(item.title):
        yield "combined", "Split this into one requirement per sentence."
    if len(item.title.split()) < MIN_WORDS:
        yield "short", "Say who does what, or what the system must do."


def check_dependencies(item):
    for other in item.depends_on.all():
        if other.status == "rejected":
            yield "rejected_dependency", f"Depends on {other.code}, which was rejected."


def find_cycles(requirements):
    """Return the ids that can reach themselves by following dependencies."""
    graph = {item.pk: [other.pk for other in item.depends_on.all()] for item in requirements}
    return {pk for pk in graph if reaches(graph, graph[pk], pk)}


def reaches(graph, start, goal):
    """Tell whether following `graph` from any of the `start` ids leads to `goal`."""
    seen, stack = set(), list(start)
    while stack:
        pk = stack.pop()
        if pk == goal:
            return True
        if pk not in seen:
            seen.add(pk)
            stack.extend(graph.get(pk, ()))
    return False
