"""Save a parsed document in the database."""

from api.models import Requirement


def add_requirements(project, document):
    """Create the requirements, then link the ones that depend on each other."""
    parsed = [
        *((Requirement.Kind.FUNCTIONAL, item) for item in document.functional),
        *((Requirement.Kind.NON_FUNCTIONAL, item) for item in document.non_functional),
    ]
    Requirement.objects.bulk_create(
        Requirement(
            project=project, kind=kind, code=item.code, title=item.title, priority=item.priority
        )
        for kind, item in parsed
    )
    # The AI sometimes names a code it never wrote. Such a link is left out.
    ids = dict(project.requirements.values_list("code", "pk"))
    Link = Requirement.depends_on.through
    Link.objects.bulk_create(
        Link(from_requirement_id=ids[item.code], to_requirement_id=ids[code])
        for _, item in parsed
        for code in item.depends_on
        if code in ids and code != item.code
    )
