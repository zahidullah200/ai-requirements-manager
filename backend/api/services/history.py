"""Record who changed what in a project."""

from api.models import Activity


def as_text(value):
    return ", ".join(value) if isinstance(value, list) else value


def snapshot(instance, fields):
    """Read the fields now, so they can be compared after a change."""
    return {
        name: as_text(instance.dependency_codes())
        if name == "depends_on"
        else getattr(instance, name)
        for name in fields
    }


def record(project, actor, action, target="", before=None, after=None):
    """Save one line of history. An update that changed nothing is not recorded."""
    changes = {}
    if before is not None and after is not None:
        changes = {
            name: [before[name], after[name]] for name in after if before[name] != after[name]
        }
        if not changes:
            return None
    return Activity.objects.create(
        project=project, actor=actor, action=action, target=target[:255], changes=changes
    )
