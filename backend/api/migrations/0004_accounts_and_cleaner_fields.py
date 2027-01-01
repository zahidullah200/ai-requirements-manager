"""Add project owners and rename fields, keeping the existing data."""

from django.conf import settings
from django.db import migrations, models
from django.utils import timezone

PRIORITIES = {"high": "High", "medium": "Medium", "low": "Low"}


def prepare_existing_rows(apps, schema_editor):
    Project = apps.get_model("api", "Project")
    now = timezone.now()

    Project.objects.filter(name__isnull=True).update(name="Untitled project")
    for field in ("introduction", "overview"):
        Project.objects.filter(**{f"{field}__isnull": True}).update(**{field: ""})

    requirement_models = [
        apps.get_model("api", "FunctionalRequirement"),
        apps.get_model("api", "NonFunctionalRequirement"),
    ]
    for model in requirement_models:
        for field in ("code", "title", "dependency"):
            model.objects.filter(**{f"{field}__isnull": True}).update(**{field: ""})
        for requirement in model.objects.exclude(priority__in=PRIORITIES.values()):
            key = (requirement.priority or "").strip().lower()
            requirement.priority = PRIORITIES.get(key, "Medium")
            requirement.save(update_fields=["priority"])

    for model in [Project, *requirement_models]:
        model.objects.filter(created_at__isnull=True).update(created_at=now)
        model.objects.filter(updated_at__isnull=True).update(updated_at=now)

    # Projects made before accounts existed go to the first administrator.
    User = apps.get_model(settings.AUTH_USER_MODEL)
    admin = User.objects.filter(is_superuser=True).order_by("pk").first()
    if admin:
        Project.objects.filter(owner__isnull=True).update(owner=admin)


def requirement_operations(model_name, code_field):
    return [
        migrations.RenameField(model_name, code_field, "code"),
        migrations.RenameField(model_name, "Priority", "priority"),
        migrations.RenameField(model_name, "Dependency", "dependency"),
    ]


def requirement_constraints(model_name):
    status = [("pending", "Pending"), ("accepted", "Accepted"), ("rejected", "Rejected")]
    fields = {
        "code": models.CharField(blank=True, max_length=255),
        "title": models.TextField(),
        "priority": models.CharField(
            choices=[(p, p) for p in PRIORITIES.values()], default="Medium", max_length=10
        ),
        "dependency": models.CharField(blank=True, max_length=255),
        "status": models.CharField(choices=status, default="pending", max_length=10),
        "created_at": models.DateTimeField(auto_now_add=True),
        "updated_at": models.DateTimeField(auto_now=True),
    }
    return [
        migrations.AlterModelOptions(model_name, {"ordering": ["id"]}),
        *(migrations.AlterField(model_name, name, field) for name, field in fields.items()),
    ]


class Migration(migrations.Migration):
    dependencies = [
        ("api", "0003_alter_project_project_domain_name_and_more"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.RenameField("project", "project_domain_name", "name"),
        migrations.RenameField("project", "description", "introduction"),
        # Never filled in by the application.
        migrations.RemoveField("project", "short_name"),
        migrations.AddField(
            "project",
            "owner",
            models.ForeignKey(
                blank=True,
                null=True,
                on_delete=models.deletion.CASCADE,
                related_name="projects",
                to=settings.AUTH_USER_MODEL,
            ),
        ),
        migrations.AddField(
            "project",
            "brief",
            models.TextField(
                blank=True, default="", help_text="What the user told the AI about the system."
            ),
            preserve_default=False,
        ),
        migrations.AddField(
            "project",
            "is_sample",
            models.BooleanField(
                default=False, help_text="Filled with demo content instead of an AI response."
            ),
        ),
        *requirement_operations("functionalrequirement", "funid"),
        *requirement_operations("nonfunctionalrequirement", "nfunid"),
        migrations.RunPython(prepare_existing_rows, migrations.RunPython.noop),
        migrations.AlterModelOptions("project", {"ordering": ["-created_at", "-id"]}),
        migrations.AlterField("project", "name", models.CharField(max_length=255)),
        migrations.AlterField("project", "introduction", models.TextField(blank=True)),
        migrations.AlterField("project", "overview", models.TextField(blank=True)),
        migrations.AlterField("project", "created_at", models.DateTimeField(auto_now_add=True)),
        migrations.AlterField("project", "updated_at", models.DateTimeField(auto_now=True)),
        *requirement_constraints("functionalrequirement"),
        *requirement_constraints("nonfunctionalrequirement"),
    ]
