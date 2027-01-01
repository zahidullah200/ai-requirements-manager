"""Save the document as a numbered version and compare it with a later state."""

from django.db import transaction
from django.db.models import Max

from api.models import Activity, Project, ProjectVersion, SystemDesign

from . import history

DOCUMENT_FIELDS = ["name", "introduction", "overview"]
REQUIREMENT_FIELDS = ["code", "title", "priority", "depends_on", "status"]


def take_snapshot(project):
    """Copy the document into plain data that no later edit can change."""
    design = SystemDesign.objects.filter(project=project).first()
    return {
        **{name: getattr(project, name) for name in [*DOCUMENT_FIELDS, "is_sample"]},
        "requirements": [
            {
                "id": item.pk,
                "kind": item.kind,
                "code": item.code,
                "title": item.title,
                "priority": item.priority,
                "depends_on": item.dependency_codes(),
                "status": item.status,
            }
            for item in project.requirements.prefetch_related("depends_on")
        ],
        "design": {**design.content, "is_sample": design.is_sample} if design else None,
    }


@transaction.atomic
def save_version(project, user, note=""):
    # The lock makes two people who save at once get different numbers.
    Project.objects.select_for_update().get(pk=project.pk)
    last = project.versions.aggregate(last=Max("number"))["last"] or 0
    version = ProjectVersion.objects.create(
        project=project,
        number=last + 1,
        note=note,
        snapshot=take_snapshot(project),
        created_by=user,
    )
    history.record(project, user, Activity.Action.VERSION_SAVED, target=f"version {version.number}")
    return version


def compare(old, new):
    """List what changed between two snapshots. Requirements are matched by id, not by code."""
    before = {item["id"]: item for item in old["requirements"]}
    after = {item["id"]: item for item in new["requirements"]}
    changed = []
    for key in before.keys() & after.keys():
        changes = differences(before[key], after[key], REQUIREMENT_FIELDS)
        if changes:
            changed.append({"code": after[key]["code"], "changes": changes})
    document = list(differences(old, new, DOCUMENT_FIELDS))
    if old.get("design") != new.get("design"):
        document.append("design")
    return {
        "document": document,
        "added": [brief(item) for key, item in after.items() if key not in before],
        "removed": [brief(item) for key, item in before.items() if key not in after],
        "changed": sorted(changed, key=lambda item: item["code"]),
    }


def differences(old, new, fields):
    return {
        name: [history.as_text(old[name]), history.as_text(new[name])]
        for name in fields
        if old[name] != new[name]
    }


def brief(item):
    return {"code": item["code"], "title": item["title"]}
